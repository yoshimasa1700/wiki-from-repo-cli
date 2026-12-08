"""Select bounded, line-addressable evidence from an already pinned snapshot."""

import math
import re
from collections import Counter
from itertools import zip_longest


MAX_CHARS = 40_000
MAX_SNIPPETS = 48
CHUNK_CHARS = 2_000
CHUNK_LINES = 32
ROLE_ORDER = {"readme": 0, "entry": 1, "core": 2, "tests": 3}
PUBLIC_ENTRY = re.compile(
    r"^\s*(?:export\s+default\b|(?:async\s+)?def\s+main\b|"
    r"if\s+__name__\s*==|(?:pub\s+)?fn\s+main\b|func\s+main\b)",
    re.MULTILINE,
)
ASCII_WORD = re.compile(r"[a-z0-9]+")
JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]+")
STOPWORDS = {"a", "an", "and", "are", "does", "for", "how", "in", "is", "of", "the", "to", "what"}


def _chunks(file):
    lines = file["text"].splitlines()
    start = 0
    while start < len(lines):
        pieces = []
        size = 0
        end = start
        while end < len(lines) and end - start < CHUNK_LINES:
            line = lines[end]
            if len(line) > CHUNK_CHARS:
                marker = " … [line truncated]"
                line = line[:CHUNK_CHARS - len(marker)] + marker
            cost = len(line) + (1 if pieces else 0)
            if pieces and size + cost > CHUNK_CHARS:
                break
            pieces.append(line)
            size += cost
            end += 1
        content = "\n".join(pieces)
        if content.strip():
            yield {"path": file["path"], "role": file["role"], "start": start + 1,
                   "end": end, "text": content}
        start = end


def _representatives(chunks):
    """Start with an orientation sample, a public entry, and other regions."""
    entry_indexes = [i for i, chunk in enumerate(chunks) if PUBLIC_ENTRY.search(chunk["text"])]
    first_entry = entry_indexes[:1]
    indexes = [0, *first_entry]
    if first_entry and first_entry[0] + 1 < len(chunks):
        indexes.append(first_entry[0] + 1)
    indexes.extend([len(chunks) - 1, len(chunks) // 2, *range(len(chunks))])
    return [chunks[i] for i in dict.fromkeys(indexes)]


def _query_terms(question):
    # ASCII identifiers and numbers are useful even inside a Japanese question.
    query = question.casefold()
    terms = [w for w in ASCII_WORD.findall(query) if w not in STOPWORDS]
    # Use overlapping pairs so inflected Japanese phrases can match prose
    # without a tokenizer. Ignore single kana common to nearly all sentences.
    for phrase in JAPANESE.findall(query):
        terms.extend(phrase[i:i + 2] for i in range(len(phrase) - 1))
    return list(dict.fromkeys(terms))[:64]


def _matches(candidates, question):
    terms = _query_terms(question)
    if not terms:
        return []
    matches = []
    frequency = Counter()
    for chunk in candidates:
        text = chunk["text"].casefold()
        path = chunk["path"].casefold()
        hits = {term: (1 if term in text else 0) + (1 if term in path else 0)
                for term in terms if term in text or term in path}
        if hits:
            matches.append((chunk, hits))
            frequency.update(hits.keys())
    # Adjacent Japanese bigrams overlap and are weaker evidence than a whole
    # identifier (e.g. "指定すると" should not outrank "rareFlag" + "1337").
    weights = {term: (1 if term.isascii() else 0.3)
               * (1 + math.log((1 + len(candidates)) / (1 + count)))
               for term, count in frequency.items()}
    ranked = sorted(matches, key=lambda pair: sum(weights[t] * n for t, n in pair[1].items()),
                    reverse=True)
    return [chunk for chunk, _ in ranked]


def select(files, question=""):
    """Return evidence IDs and inclusive one-based line ranges, without I/O."""
    by_file = []
    for file in sorted(files, key=lambda f: (ROLE_ORDER.get(f["role"], 4), f["path"])):
        chunks = list(_chunks(file))
        if chunks:
            by_file.append(_representatives(chunks))

    # Round-robin keeps a large implementation or test suite from crowding
    # out the entry point, tests, and shorter documents.
    representatives = [chunk for row in zip_longest(*by_file) for chunk in row if chunk]
    selected = []
    seen = set()
    total = 0

    def take(candidates, budget, limit):
        nonlocal total
        for chunk in candidates:
            if len(selected) >= limit:
                break
            key = (chunk["path"], chunk["start"], chunk["end"])
            size = len(chunk["text"])
            if key in seen or total + size > budget:
                continue
            selected.append(dict(chunk, id="S{}".format(len(selected) + 1)))
            total += size
            seen.add(key)

    if question:
        # Leave room for context, including Japanese questions about English
        # source code that share only a single keyword or no words at all.
        take(_matches(representatives, question), MAX_CHARS * 2 // 3, MAX_SNIPPETS * 2 // 3)
    take(representatives, MAX_CHARS, MAX_SNIPPETS)
    return selected
