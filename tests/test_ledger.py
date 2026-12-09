import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from wikiledger import cli, ledger, model


class LedgerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.docs = self.base / "sources"
        self.docs.mkdir()
        self.file = self.docs / "撮影 条件.md"
        self.file.write_text("撮影距離は2 m。\n")
        self.cfg = {"source": {"type": "docs", "location": "sources"}, "output": "wiki"}
        self.root = self.base / "wiki"

    def respond(self, cfg, mode, sources, **kwargs):
        return [{"heading": "条件", "text": sources[0]["text"], "citations": [sources[0]["id"]]}]

    def build(self):
        return ledger.build(self.cfg, self.base, self.root)

    def ask(self, save=True):
        return ledger.ask(self.cfg, self.base, self.root, "撮影距離は？", save=save)

    def test_render_preserves_literals_inside_inline_code_only(self):
        body = r"Use `\x2d` and `\\x2d` or ``[a`b]\path``. Read [x]<y>\z. Unmatched `[x]."
        expected = r"Use `\x2d` and `\\x2d` or ``[a`b]\path``. Read \[x\]\<y\>\\z. Unmatched `\[x\]."
        path = "example[1].md"
        section = {"heading": "Example", "text": body, "citations": ["s1"]}
        snippet = {"id": "s1", "path": path, "start": 1, "end": 1}
        result = ledger.render([section], [snippet], [{"path": path}], "", "key")
        self.assertIn(expected, result)
        self.assertIn(r"[example\[1\].md L1–1](raw/key/files/example%5B1%5D.md#L1)", result)

    def test_render_keeps_table_rows_and_escaped_cell_pipes(self):
        table = "| 名前 | 用途 |\n| --- | --- |\n| `nthreads` | A \\| B |"
        section = {"heading": "設定", "text": "導入。\n\n" + table + "\n\n補足。",
                   "citations": ["S1"]}
        result = ledger.render([section], [{"id": "S1", "path": "config.h", "start": 1, "end": 1}],
                               [{"path": "config.h"}], "../../", "key")
        self.assertIn("導入。\n\n" + table + "\n\n補足。\n\n[config.h L1–1]", result)

    def test_revision_switch_keeps_old_qa_and_reuses_current_overview(self):
        with patch.object(model, "synthesize", side_effect=self.respond) as llm:
            overview = self.build()
            self.assertIn("2 m", overview.read_text())
            first_key = ledger.current(self.root)
            self.build()
            self.assertEqual(llm.call_count, 1)
            first, page = self.ask()
            self.assertIn("撮影距離は2 m", first)
            overview.write_text(overview.read_text() + "\n手書きのメモ\n")
            self.assertEqual(self.ask()[1], page)
            self.assertEqual(overview.read_text().count(f"[撮影距離は？](qa/{page.name})"), 1)
            self.assertTrue(overview.read_text().endswith("手書きのメモ\n"))
            self.assertEqual(llm.call_count, 2)
            self.file.write_text("改訂後の撮影距離は3 m。\n")
            revised = self.build()
            self.assertNotIn("この版のQ&A", revised.read_text())
            self.assertNotIn(page.name, revised.read_text())
            self.assertNotEqual(ledger.current(self.root), first_key)
            self.assertNotIn(page.name, (self.root / "index.md").read_text())
            self.assertTrue(page.exists())
            second, new_page = self.ask()
            self.assertIn("3 m", second)
            self.assertNotIn("2 m", second)
            self.assertNotEqual(new_page, page)
            self.assertIn("保存Q&A 1", ledger.lint(self.cfg, self.base, self.root))
            self.cfg["language"] = "English"
            self.ask()
            self.assertEqual(llm.call_count, 5)

    def test_failed_build_preserves_published_page_and_tamper_is_detected(self):
        with patch.object(model, "synthesize", side_effect=self.respond):
            self.build()
        before = (self.root / "index.md").read_bytes()
        self.file.write_text("変更\n")
        with patch.object(model, "synthesize", side_effect=model.ModelError("unavailable")):
            with self.assertRaises(model.ModelError):
                self.build()
        self.assertEqual((self.root / "index.md").read_bytes(), before)
        key = ledger.current(self.root)
        (self.root / "raw" / key / "files" / self.file.name).write_text("違う内容")
        with self.assertRaisesRegex(ValueError, "内容が違います"):
            ledger.lint(self.cfg, self.base, self.root)

    def test_cli_links_unknown_answer_and_bad_line_range(self):
        path = self.base / "config.json"
        path.write_text(json.dumps(self.cfg))
        cmd = ["-c", str(path)]
        with patch.object(model, "synthesize", side_effect=self.respond):
            overview = self.build()
            output = io.StringIO()
            status = io.StringIO()
            with redirect_stdout(output), redirect_stderr(status):
                self.assertEqual(cli.main(cmd + ["ask", "距離は？"]), 0)
            self.assertIn("未保存", status.getvalue())
            self.assertIn(self.root.resolve().as_uri() + "/raw/", output.getvalue())
            self.assertNotIn("../../../raw/", output.getvalue())
        unknown = [{"heading": "未確認", "text": model.UNKNOWN, "citations": []}]
        with patch.object(model, "synthesize", return_value=unknown):
            self.assertIsNone(self.ask()[1])
            self.assertNotIn("この版のQ&A", (self.root / "index.md").read_text())
        overview.write_text(overview.read_text().replace("#L1)", "#L999)"))
        with self.assertRaisesRegex(ValueError, "引用範囲"):
            ledger.lint(self.cfg, self.base, self.root)

    def test_no_writes_over_unrelated_directory(self):
        self.root.mkdir()
        index = self.root / "index.md"
        index.write_text("本人のノート")
        with self.assertRaisesRegex(ValueError, "空のディレクトリ"):
            self.build()
        self.assertEqual(index.read_text(), "本人のノート")


if __name__ == "__main__":
    unittest.main()
