import copy
import unittest

from wikiledger.evidence import CHUNK_CHARS, MAX_CHARS, MAX_SNIPPETS, select


def source(path, role, lines):
    return {"path": path, "role": role, "text": "\n".join(lines), "url": None}


class EvidenceTest(unittest.TestCase):
    def test_overview_balances_roles_and_reaches_public_entry(self):
        code = ["// implementation " + str(i) * 10 for i in range(1800)]
        code[-150] = "export default function formatBytes(input) {"
        files = [
            source("test.js", "tests", ["assert(example)"] * 2800),
            source("index.js", "core", code),
            source("package.json", "entry", ['"main": "index.js"']),
            source("readme.md", "readme", ["formatBytes example"]),
        ]
        original = copy.deepcopy(files)
        result = select(files)
        self.assertEqual({r["role"] for r in result}, {"readme", "entry", "core", "tests"})
        self.assertTrue(any("export default function" in r["text"] for r in result))
        self.assertLessEqual(sum(len(r["text"]) for r in result), MAX_CHARS)
        self.assertLessEqual(len(result), MAX_SNIPPETS)
        self.assertEqual([r["id"] for r in result], [f"S{i}" for i in range(1, len(result) + 1)])
        self.assertEqual(result, select(list(reversed(files))))
        self.assertEqual(files, original)
        for r in result:
            text = next(f["text"] for f in files if f["path"] == r["path"])
            self.assertEqual(r["text"], "\n".join(text.splitlines()[r["start"] - 1:r["end"]]))

    def test_query_finds_remote_lines_and_japanese_terms(self):
        lines = ["no special case"] * 4500
        lines[2937] = "assert(rareFlag(1337));"
        files = [source("notes.md", "doc", ["閾値を設定するときは起動時に指定する。"]),
                 source("test.js", "tests", lines)]
        match = select(files, "rareFlag に 1337 を指定すると？")[0]
        self.assertLessEqual(match["start"], 2938)
        self.assertGreaterEqual(match["end"], 2938)
        self.assertEqual(match["path"], "test.js")
        self.assertEqual(select(files, "閾値の設定方法")[0]["path"], "notes.md")

    def test_blank_inputs_long_line_and_unmatched_question(self):
        self.assertEqual(select([source("empty", "doc", ["", "\t"])]), [])
        files = [source("code", "core", ["a" * 10000, "pass"]), source("README", "readme", ["hello"])]
        result = select(files, "撮影条件は？")
        self.assertEqual(result, select(files))
        long_line = next(r for r in result if r["path"] == "code" and r["start"] == 1)
        self.assertEqual(long_line["end"], 1)
        self.assertLessEqual(len(long_line["text"]), CHUNK_CHARS)
        self.assertIn("truncated", long_line["text"])
        self.assertTrue(any(r["path"] == "code" and r["start"] == 2 for r in result))


if __name__ == "__main__":
    unittest.main()
