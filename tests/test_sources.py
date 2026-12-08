"""Source selection, immutable revisions and repeatable collections."""
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from wikiledger import cli, sources


def git(cwd, *args):
    return subprocess.check_output(
        ["git", *args], cwd=cwd, stderr=subprocess.PIPE,
        env=dict(os.environ, GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
                 GIT_AUTHOR_EMAIL="example@example.org", GIT_COMMITTER_EMAIL="example@example.org"),
    ).decode().strip()


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "demo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        for path in ("README.md", "src/main.py", "src/engine.py", "tests/test_engine.py"):
            file = self.repo / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(path + " original\n", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", "initial")
        self.first = git(self.repo, "rev-parse", "HEAD")

    def collect(self, kind, location, **options):
        return sources.collect({"source": dict(type=kind, location=location, **options)},
                               self.root, self.root / "state")

    def test_git_roles_read_only_committed_content_and_pinned_links(self):
        (self.repo / "src" / "engine.py").write_text("local edits\n")
        data = self.collect("git", "demo", web_url="https://github.com/example/demo.git")
        roles = {f["role"]: f for f in data["files"]}
        self.assertEqual(set(roles), {"readme", "entry", "core", "tests"})
        self.assertEqual(data["revision"], self.first)
        self.assertEqual(roles["core"]["text"], "src/engine.py original\n")
        self.assertEqual(roles["core"]["url"],
                         f"https://github.com/example/demo/blob/{self.first}/src/engine.py")

    def test_git_tag_explicit_roles_and_missing_files(self):
        git(self.repo, "tag", "-a", "v1", "-m", "annotated")
        (self.repo / "README.md").write_text("changed\n")
        git(self.repo, "commit", "-qam", "v2")
        data = self.collect("git", "demo", ref="v1", files={"readme": ["README.md"]})
        self.assertEqual(data["revision"], self.first)
        self.assertEqual(len(data["files"]), 1)
        self.assertIsNone(data["files"][0]["url"])
        with self.assertRaisesRegex(ValueError, "Not a regular file in commit"):
            self.collect("git", "demo", ref=self.first, files={"core": "missing.py"})

    def test_local_origin_links_are_canonical_and_configuration_takes_precedence(self):
        git(self.repo, "remote", "add", "origin", "https://github.com/acme/demo.git")
        expected = "https://github.com/acme/demo"
        for origin in (expected + ".git", "git@github.com:acme/demo.git",
                       "ssh://git@github.com/acme/demo.git",
                       "https://user:example-only@github.com/acme/demo.git?token=example-only"):
            with self.subTest(origin=origin):
                git(self.repo, "remote", "set-url", "origin", origin)
                data = self.collect("git", "demo", files={"readme": "README.md"})
                self.assertEqual(data["web_url"], expected)
                self.assertEqual(data["files"][0]["url"], f"{expected}/blob/{self.first}/README.md")
        override = "https://github.com/example/fork"
        self.assertEqual(self.collect("git", "demo", web_url=override)["web_url"], override)
        git(self.repo, "remote", "set-url", "origin", "/some/local/origin")
        self.assertIsNone(self.collect("git", "demo")["web_url"])

    def test_infer_single_file_test_names(self):
        for filename in ("test.js", "tests.py", "spec.js", "specs.ts", "slug_spec.rb"):
            with self.subTest(filename=filename):
                entries = {"readme.md": 20, "index.js": 400, "lib/core.js": 100, filename: 200}
                self.assertIn(("tests", filename), sources._choose_git(entries))

    def test_init_freezes_git_selection_and_preserves_existing_config(self):
        cfg_path = self.root / "configs" / "camera.json"
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["-c", str(cfg_path), "init", str(self.repo)]), 0)
        cfg, base, root = cli.load_config(cfg_path)
        self.assertEqual(cfg["source"]["ref"], self.first)
        self.assertEqual(cfg["source"]["files"]["entry"], "src/main.py")
        self.assertEqual(root, base / "camera-wiki")
        self.assertEqual(sources.collect(cfg, base, self.root / "cache")["revision"], self.first)
        with self.assertRaisesRegex(ValueError, "既に存在"):
            cli.init_config(cfg_path, str(self.repo), "HEAD", "claude")

    def test_library_demo_and_named_test_beat_helper(self):
        entries = dict.fromkeys(["README.md", "vision.c", "aux.c", "example/vision_demo.c",
                                 "example/other_demo.c", "test/getline.c", "test/test_detect.c"], 1)
        self.assertEqual(dict(sources._choose_git(entries, "vision")), {
            "readme": "README.md", "entry": "example/vision_demo.c",
            "core": "vision.c", "tests": "test/test_detect.c"})

    def test_declared_entries_point_to_library_implementation(self):
        for manifest, target, data in [
            ("package.json", "lib/public.js", json.dumps({"exports": {".": {"import": "./lib/public.js"}}})),
            ("pyproject.toml", "src/camera/__init__.py", '[project.scripts]\ncam = "camera:main"'),
        ]:
            entries = dict.fromkeys([manifest, target, "main.py"], 100)
            with self.subTest(manifest=manifest):
                self.assertEqual(dict(sources._choose_git(entries, "demo", lambda _: data.encode())),
                                 {"entry": manifest, "core": target})

    def test_remote_fetch_resolves_branch_default_head_and_tag_again(self):
        # Exercise the actual fetch/refspec logic against an offline Git fixture.
        # Production accepts HTTPS GitHub only; the test replaces the transport.
        original = sources._git
        def fixture_transport(args, cwd=None):
            if args[0] != "fetch":
                return original(args, cwd)
            replaced = [str(self.repo) if a == "https://github.com/example/demo" else a for a in args]
            return subprocess.check_output(
                ["git", *replaced], cwd=cwd, stderr=subprocess.PIPE,
                env=dict(os.environ, GIT_ALLOW_PROTOCOL="file"),
            )
        git(self.repo, "tag", "-a", "v1", "-m", "annotated")
        with patch.object(sources, "_git", fixture_transport):
            url = "https://github.com/example/demo.git"
            self.assertEqual(self.collect("git", url)["revision"], self.first)
            (self.repo / "README.md").write_text("changed\n")
            git(self.repo, "commit", "-qam", "v2")
            second = git(self.repo, "rev-parse", "HEAD")
            self.assertEqual(self.collect("git", url, ref="main")["revision"], second)
            self.assertEqual(self.collect("git", url, ref="v1")["revision"], self.first)
            self.assertEqual(self.collect("git", url, ref="refs/tags/v1")["revision"], self.first)
            git(self.repo, "checkout", "-qb", "next")
            git(self.repo, "commit", "--allow-empty", "-qm", "next")
            self.assertEqual(self.collect("git", url)["revision"],
                             git(self.repo, "rev-parse", "HEAD"))
            self.assertEqual(self.collect("git", url, ref=self.first)["revision"], self.first)
        self.assertEqual(len(list((self.root / "state" / "git").iterdir())), 1)

    def test_docs_fingerprint_and_unicode_explicit_selection(self):
        docs = self.root / "docs"
        docs.mkdir()
        for path, value in [("一.md", "日本語\n"), ("b.txt", "B"), ("pic.bin", "ignore")]:
            (docs / path).write_text(value, encoding="utf-8")
        first = self.collect("docs", "docs")
        again = self.collect("docs", "docs", files={"doc": ["一.md", "b.txt"]})
        self.assertEqual(first["revision"], again["revision"])
        self.assertEqual([f["path"] for f in first["files"]], ["b.txt", "一.md"])
        (docs / "b.txt").write_text("update")
        self.assertNotEqual(first["revision"], self.collect("docs", "docs")["revision"])
        self.assertEqual([f["text"] for f in self.collect("docs", "docs", files={"doc": "一.md"})["files"]],
                         ["日本語\n"])

    def test_never_follow_outside_docs_or_accept_url_and_ref_flags(self):
        (self.repo / "link.md").symlink_to(self.root / "secret")
        (self.root / "secret").write_text("outside")
        with self.assertRaisesRegex(ValueError, "inside the document directory"):
            self.collect("docs", "demo", files={"readme": "link.md"})
        for path in ("../secret", "/etc/passwd", ".git/config"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.collect("docs", "demo", files={"doc": path})
        for location in ["file:///tmp/repo", "https://github.com.fake/user/repo", "https://user@github.com/org/rep"]:
            with self.subTest(location=location), self.assertRaises(ValueError):
                self.collect("git", location)
        with self.assertRaisesRegex(ValueError, "Invalid Git ref"):
            self.collect("git", "demo", ref="--upload-pack=other")

    def test_empty_and_binary_inputs_explain_failure(self):
        with self.assertRaisesRegex(ValueError, "No eligible source"):
            self.collect("docs", "demo", files={})
        (self.repo / "wrong.txt").write_bytes(b"a\x00b")
        with self.assertRaisesRegex(ValueError, "Binary source file"):
            self.collect("docs", "demo", files={"doc": "wrong.txt"})
        with patch.object(sources, "_MAX_FILE", 1), self.assertRaisesRegex(ValueError, "size limit"):
            self.collect("docs", "demo", files={"doc": "README.md"})
