"""Store immutable source snapshots and publish the current wiki atomically."""
import hashlib
import json
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import quote

from . import evidence, model, sources


SCHEMA = """# Wikiの運用ルール

- raw/ に取り込み時点の原資料を保存し、Wikiから変更しない。
- 概要には入力、入口、主要な処理、出力、テストの根拠を記す。文書集は目的と主要なテーマを扱う。
- 使用した原資料のファイルと行を示し、資料同士の矛盾や未確認の事項を明記する。
- 質問は現在のスナップショットを対象とし、保存を指定された回答だけをQ&Aへ追加する。
- 改訂時は旧版の原資料とQ&Aを保持し、現行のページと区別する。
"""
POINTER = re.compile(r"<!-- wiki-ledger: ([0-9a-f]{64}) -->")
DIGEST = re.compile(r"[0-9a-f]{64}")


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def packed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def atomic_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(text)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def locked(root, create=False):
    # flock follows the process lifetime, including interruption during a model call.
    import fcntl
    if create:
        root.mkdir(parents=True, exist_ok=True)
    if not root.is_dir():
        raise ValueError("Wikiがありません。先に build を実行してください。")
    state = root / ".wikiledger"
    if create and not state.exists():
        existing = {p.name for p in root.iterdir()}
        if existing - {"SCHEMA.md"}:
            raise ValueError("出力先には空のディレクトリか既存のWikiを指定してください。")
        state.mkdir(exist_ok=True)
    if not state.is_dir():
        raise ValueError("Wikiがありません。先に build を実行してください。")
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def current(root):
    index = root / "index.md"
    if not index.is_file():
        raise ValueError("現行版がありません。先に build を実行してください。")
    match = POINTER.fullmatch(index.read_text(encoding="utf-8").split("\n", 1)[0])
    if not match:
        raise ValueError("index.md のスナップショット識別子を読み取れません。")
    return match[1]


def source_config_id(config, base):
    source = dict(config["source"])
    loc = source["location"]
    if "://" not in loc:
        source["location"] = str((base / Path(loc).expanduser()).resolve())
    return digest(packed(source))


def manifest_for(snapshot):
    return {
        "kind": snapshot["kind"], "name": snapshot["name"], "revision": snapshot["revision"],
        "files": [{k: f.get(k) for k in ("role", "path", "url")} | {"sha256": digest(f["text"])}
                  for f in snapshot["files"]],
    }


def checked_path(name):
    p = PurePosixPath(name)
    if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in name or "\n" in name:
        raise ValueError(f"原資料に不正なパスがあります: {name!r}")
    return p


def save_raw(root, key, manifest, files):
    raw = root / "raw"
    raw.mkdir(exist_ok=True)
    target = raw / key
    if target.exists():
        if json.loads((target / "manifest.json").read_text(encoding="utf-8")) != manifest:
            raise ValueError("保存済み原資料の目録が一致しません。")
        read_files(root, key, manifest)
        return
    pending = Path(tempfile.mkdtemp(prefix=".partial-", dir=raw))
    try:
        for file in files:
            dst = pending / "files" / checked_path(file["path"])
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(file["text"].encode("utf-8"))
        (pending / "manifest.json").write_text(packed(manifest) + "\n", encoding="utf-8")
        pending.rename(target)
    finally:
        if pending.exists():
            shutil.rmtree(pending)


def read_files(root, key, manifest):
    files = []
    for record in manifest["files"]:
        path = root / "raw" / key / "files" / checked_path(record["path"])
        text = path.read_bytes().decode("utf-8")
        if digest(text) != record["sha256"]:
            raise ValueError(f"保存時と内容が違います: {record['path']}")
        files.append(dict(record, text=text))
    return files


def escape_markdown(text):
    return re.sub(r"([\\\[\]<>])", r"\\\1", text)


def md_label(text):
    return escape_markdown(str(text).replace("\n", " "))


def md_body(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Keep inline code and escaped table-cell pipes verbatim.
    pieces = []
    end = 0
    for span in re.finditer(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)|\\\|", text):
        pieces.extend((escape_markdown(text[end:span.start()]), span[0]))
        end = span.end()
    pieces.append(escape_markdown(text[end:]))
    return "".join(pieces)


def cite(file, snippet, prefix, key):
    path = file["path"]
    start, end = snippet["start"], snippet["end"]
    anchor = f"#L{start}" if start == end else f"#L{start}-L{end}"
    link = file.get("url") or f"{prefix}raw/{key}/files/{quote(path, safe='/')}"
    return f"[{md_label(path)} L{start}–{end}]({link}{anchor})"


def render(sections, snippets, files, prefix, key):
    by_id = {s["id"]: s for s in snippets}
    by_path = {f["path"]: f for f in files}
    blocks = []
    for section in sections:
        refs = []
        for ref in section["citations"]:
            s = by_id[ref]
            refs.append(cite(by_path[s["path"]], s, prefix, key))
        body = md_body(section["text"])
        if section.get("mermaid") and refs:
            body += "\n\n```mermaid\n" + section["mermaid"] + "\n```"
        if refs:
            body += "\n\n" + " · ".join(dict.fromkeys(refs))
        blocks.append(f"## {md_label(section['heading'])}\n\n{body}")
    return "\n\n".join(blocks) + "\n"


def active_data(root, config, base):
    key = current(root)
    version = root / "wiki" / key
    info = json.loads((version / "build.json").read_text(encoding="utf-8"))
    if source_config_id(config, base) != info["source_config_id"]:
        raise ValueError("設定の入力元と現行版が異なります。先に build を実行してください。")
    manifest = json.loads((root / "raw" / key / "manifest.json").read_text(encoding="utf-8"))
    if digest(packed(manifest)) != key:
        raise ValueError("原資料の目録とスナップショット識別子が一致しません。")
    return key, version, manifest


def question_name(path):
    return path.read_text(encoding="utf-8").split("\n", 1)[0].removeprefix("# ")


QA_START = "<!-- wiki-ledger-qa:start -->"
EDIT_START = "<!-- wiki-ledger-prose:start -->"
EDIT_END = "<!-- wiki-ledger-prose:end -->"
EDIT_BLOCK = re.compile(r"\n" + re.escape(EDIT_START) + r"\n.*?^" + re.escape(EDIT_END) + r"\n", re.M | re.S)


def revised_body(body, version, exclude=None):
    """Place saved editorial paragraphs inside their sections, including after a rebuild."""
    body = EDIT_BLOCK.sub("", body)
    by_heading = {}
    for path in sorted((version / "revisions").glob("*.json")):
        if path.stem == exclude:
            continue
        for item in json.loads(path.read_text(encoding="utf-8"))["additions"]:
            paragraphs = by_heading.setdefault(item["heading"], [])
            if item["body"] not in paragraphs:
                paragraphs.append(item["body"])

    def block(content):
        return f"\n{EDIT_START}\n{content}\n{EDIT_END}\n"

    # Keep the original headings, citations, diagrams, and any author's notes verbatim.
    parts = re.split(r"(?m)(^## [^\n]+\n)", body)
    for i in range(1, len(parts), 2):
        additions = by_heading.pop(parts[i].rstrip("\n"), [])
        if additions:
            parts[i + 1] += block("\n\n".join(additions))
    for heading, additions in by_heading.items():
        parts.append(block("\n\n".join([heading, *additions])))
    return "".join(parts)


def plan_revision(version, page, answer, question, files, key, options):
    record = version / "revisions" / (page.stem + ".json")
    answer_hash = digest(answer)
    if record.exists() and json.loads(record.read_text(encoding="utf-8"))["answer_hash"] == answer_hash:
        return None
    overview = (version / "overview.md").read_text(encoding="utf-8").partition(QA_START)[0]
    context = {"overview": revised_body(overview, version, exclude=page.stem), "answer": answer}
    # Identifiers found in an answer can locate implementation code beyond the initial snippets.
    symbols = dict.fromkeys(re.findall(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b", answer))
    snippets = evidence.select(files, question + " " + " ".join(list(symbols)[:32]))
    rows = model.synthesize(options, "revise", snippets, question=question, wiki=packed(context))
    additions = []
    for row in rows:
        if row["citations"]:
            markdown = render([row], snippets, files, "../../", key)
            heading, body = markdown.rstrip().split("\n\n", 1)
            additions.append({"heading": heading, "body": body})
    return {"answer_hash": answer_hash, "additions": additions}


def write_index(root, key, manifest):
    version = root / "wiki" / key
    lines = [f"<!-- wiki-ledger: {key} -->", f"# {md_label(manifest['name'])}", "",
             f"対象版 `{manifest['revision']}`", "",
             f"- [概要](wiki/{key}/overview.md)", f"- [原資料](raw/{key}/files/)",
             "- [運用ルール](SCHEMA.md)", "- [更新履歴](log.md)"]
    saved = sorted((version / "qa").glob("*.md"))
    questions = [(question_name(page), page.name) for page in saved]
    if questions:
        lines += ["", "## この版のQ&A", ""]
        lines.extend(f"- [{title}](wiki/{key}/qa/{name})" for title, name in questions)

    overview = version / "overview.md"
    original = overview.read_text(encoding="utf-8")
    end = "<!-- wiki-ledger-qa:end -->"
    section = ""
    if questions:
        links = [f"- [{title}](qa/{name})" for title, name in questions]
        section = "\n".join([QA_START, "## この版のQ&A", "", *links, end])
    before, marker, rest = original.partition(QA_START)
    if section and not marker:
        before += "\n" if before.endswith("\n") else "\n\n"
    before = revised_body(before, version)
    if marker:
        _, closing, after = rest.partition(end)
        if not closing:
            raise ValueError("概要のQ&A欄の終了マーカーが見つかりません。")
        updated = before + section + after
    elif section:
        updated = before + section + "\n"
    else:
        updated = before
    if updated != original:
        atomic_text(overview, updated)
    atomic_text(root / "index.md", "\n".join(lines) + "\n")


def wiki_context(version, question):
    """Prior Q&A can orient a new answer; only the raw snippets can support it."""
    overview = (version / "overview.md").read_text(encoding="utf-8")
    words = set(re.findall(r"[a-z0-9_]+|[\u3040-\u9fff]{2}", question.casefold()))
    saved = list((version / "qa").glob("*.md"))
    def overlap(path):
        title = question_name(path).casefold()
        return sum(term in title for term in words)
    related = sorted(saved, key=lambda p: (-overlap(p), p.name))[:3]
    parts = [overview[:14000]]
    parts.extend(p.read_text(encoding="utf-8")[:2500] for p in related if overlap(p))
    return "\n\n".join(parts)


def log(root, event, dest):
    path = root / "log.md"
    previous = path.read_text(encoding="utf-8") if path.exists() else "# 更新履歴\n"
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    atomic_text(path, previous + f"\n- {stamp} [{md_label(event)}]({dest})\n")


def model_options(config, root):
    settings = config.get("model", {})
    return {**settings, "backend": settings.get("provider", "codex"), "model": settings.get("name"),
            "language": config.get("language", "日本語"), "source_type": config["source"]["type"],
            "schema": (root / "SCHEMA.md").read_text(encoding="utf-8")}


def settings_id(config, root):
    return digest(packed(["mermaid-v1", config.get("model", {}), config.get("language", "日本語"),
                          (root / "SCHEMA.md").read_text(encoding="utf-8")]))


def build(config, base, root, refresh=False):
    with locked(root, create=True):
        schema = root / "SCHEMA.md"
        if not schema.exists():
            atomic_text(schema, SCHEMA)
        snapshot = sources.collect(config, base, root / ".wikiledger")
        manifest = manifest_for(snapshot)
        key = digest(packed(manifest))
        version = root / "wiki" / key
        overview = version / "overview.md"
        save_raw(root, key, manifest, snapshot["files"])
        old = current(root) if (root / "index.md").exists() else None
        signature = settings_id(config, root)
        info_path = version / "build.json"
        last = json.loads(info_path.read_text(encoding="utf-8")) if info_path.is_file() else {}
        regenerate = refresh or not overview.is_file() or last.get("signature") != signature
        if regenerate:
            snippets = evidence.select(snapshot["files"])
            result = model.synthesize(model_options(config, root), "overview", snippets)
            document = render(result, snippets, snapshot["files"], "../../", key)
            intro = f"# {md_label(snapshot['name'])} の概要\n\n対象版 `{snapshot['revision']}`\n\n"
            if manifest["kind"] == "git":
                roles = {f["role"] for f in snapshot["files"]}
                names = {"readme": "README", "entry": "入口", "core": "主要処理", "tests": "テスト"}
                missing = [name for role, name in names.items() if role not in roles]
                if missing:
                    intro += "専用の根拠ファイルを選定できていない項目: " + "、".join(missing) + "。\n\n"
            atomic_text(overview, intro + document)
        atomic_text(info_path, packed({"signature": signature, "source_config_id": source_config_id(config, base)}) + "\n")
        if regenerate or old != key:
            log(root, f"取り込み {snapshot['revision'][:12]}", f"wiki/{key}/overview.md")
        write_index(root, key, manifest)
        return overview


def ask(config, base, root, question, save=False):
    if not question.strip() or len(question) > 4000:
        raise ValueError("質問は1〜4000文字で入力してください。")
    with locked(root):
        key, version, manifest = active_data(root, config, base)
        files = read_files(root, key, manifest)
        page = version / "qa" / (digest(question.strip()) + ".md")
        marker = f"<!-- wiki-ledger-settings: {settings_id(config, root)} -->"
        previous = page.read_text(encoding="utf-8") if page.is_file() else ""
        cached = marker in previous.splitlines()[:5]
        options = model_options(config, root)
        if cached:
            text = previous
        else:
            snippets = evidence.select(files, question)
            sections = model.synthesize(options, "ask", snippets, question=question, wiki=wiki_context(version, question))
            text = (f"# {md_label(question.strip())}\n{marker}\n\n対象版 `{manifest['revision']}`\n\n"
                    + render(sections, snippets, files, "../../../", key))
            if not any(s["citations"] for s in sections):
                return text, None
        if not save:
            return text, page if cached else None

        revision = plan_revision(version, page, text, question, files, key, options)
        if not cached:
            atomic_text(page, text)
        if revision is not None:
            atomic_text(version / "revisions" / (page.stem + ".json"), packed(revision) + "\n")
        dest = page.relative_to(root).as_posix()
        if not cached or f"]({dest})" not in (root / "log.md").read_text(encoding="utf-8"):
            log(root, question.strip(), dest)
        write_index(root, key, manifest)
        return text, page


def lint(config, base, root):
    with locked(root):
        key, version, manifest = active_data(root, config, base)
        files = read_files(root, key, manifest)
        for required in (root / "SCHEMA.md", root / "log.md", version / "overview.md"):
            if not required.is_file():
                raise ValueError(f"必要なファイルがありません: {required.name}")
        index = (root / "index.md").read_text(encoding="utf-8")
        pages = list((version / "qa").glob("*.md"))
        for page in [version / "overview.md", *pages]:
            if page.relative_to(root).as_posix() not in index:
                raise ValueError(f"目次にリンクがありません: {page.name}")
            targets = {}
            for file in files:
                saved = root / "raw" / key / "files" / file["path"]
                link = file["url"] or quote(os.path.relpath(saved, page.parent), safe="/")
                targets[link] = len(file["text"].splitlines())
            for url, start, end in re.findall(r"\]\(([^)\n]+?)#L(\d+)(?:-L(\d+))?\)",
                                               page.read_text(encoding="utf-8")):
                if not 1 <= int(start) <= int(end or start) <= targets.get(url, 0):
                    raise ValueError(f"原資料と引用範囲が一致しません: {page.name}: {url}#L{start}")
        return f"OK: {manifest['revision']} / 原資料 {len(files)} 件 / 保存Q&A {len(pages)} 件"
