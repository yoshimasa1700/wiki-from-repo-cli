import io
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from wikiledger import model


EVIDENCE = [{"id": "S1", "path": "src/main.py", "start": 3, "end": 7,
             "text": "def run(): return 5", "role": "code"}]


def response(text="run() は5を返す。", citations=None):
    ids = ["S1"] if citations is None else citations
    return {"paragraphs": [{"heading": "戻り値", "text": text, "citations": ids}]}


class ModelTests(unittest.TestCase):
    def test_codex_uses_only_stdin_payload_and_validates_final_message(self):
        kwargs = {"question": "戻り値は？", "wiki": "昨日の版では4"}

        def codex(command, **call):
            self.assertTrue(Path(call["cwd"]).is_dir())
            self.assertEqual(command[command.index("--cd") + 1], call["cwd"])
            self.assertNotIn(kwargs["question"], " ".join(command))
            self.assertIn("--ignore-user-config", command)
            self.assertIn("--ephemeral", command)
            self.assertIn("read-only", command)
            self.assertIn("shell_tool", command)
            self.assertIn("mcp_servers={}", command)
            self.assertEqual(command[-1], "-")
            data = json.loads(call["input"])
            self.assertEqual(data["question"], kwargs["question"])
            self.assertEqual(data["wiki"], kwargs["wiki"])
            self.assertEqual(data["source_type"], "git")
            self.assertEqual(data["editorial_conventions"], "Use headings.")
            self.assertEqual(data["snippets"], EVIDENCE)
            schema = Path(command[command.index("--output-schema") + 1])
            self.assertIn("paragraphs", json.loads(schema.read_text())["properties"])
            output = Path(command[command.index("--output-last-message") + 1])
            output.write_text(json.dumps(response()), encoding="utf-8")
            return subprocess.CompletedProcess(command, 0)

        with patch.object(model.subprocess, "run", side_effect=codex):
            result = model.synthesize({"schema": "Use headings."}, "ask", EVIDENCE, **kwargs)
        self.assertEqual(result, response()["paragraphs"])

    def test_remote_uses_key_from_environment_and_returns_structured_result(self):
        config = {"backend": "openai-compatible", "model": "example-model",
                  "base_url": "https://test.invalid/v1/", "api_key_env": "WIKI_TEST_TOKEN",
                  "source_type": "docs", "language": "English", "schema": "Find decisions."}
        envelope = {"choices": [{"message": {"content": json.dumps(response())}}]}
        with patch.dict(os.environ, {"WIKI_TEST_TOKEN": "mock-token"}), patch.object(model.request, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(envelope).encode())
            result = model.synthesize(config, "overview", EVIDENCE)
            req = opener.return_value.open.call_args[0][0]
            self.assertEqual(req.full_url, "https://test.invalid/v1/chat/completions")
            self.assertEqual(req.get_header("Authorization"), "Bearer mock-token")
            self.assertEqual(json.loads(req.data)["model"], "example-model")
            payload = json.loads(json.loads(req.data)["messages"][1]["content"])
            self.assertEqual(payload["language"], "English")
            self.assertEqual(payload["source_type"], "docs")
            self.assertEqual(payload["editorial_conventions"], "Find decisions.")
            self.assertNotIn("mock-token", req.data.decode())
        self.assertEqual(result, response()["paragraphs"])

    def test_local_backend_without_key_and_ungrounded_paragraph(self):
        envelope = {"choices": [{"message": {"content": json.dumps(response("invented claim", []))}}]}
        config = {"backend": "openai-compatible", "model": "local", "base_url": "http://127.0.0.1:8000/v1"}
        with patch.dict(os.environ, {}, clear=True), patch.object(model.request, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(envelope).encode())
            rows = model.synthesize(config, "overview", EVIDENCE)
            req = opener.return_value.open.call_args[0][0]
            self.assertIsNone(req.get_header("Authorization"))
        self.assertEqual(rows, [{"heading": "未確認", "text": model.UNKNOWN, "citations": []}])

    def test_remote_error_never_discloses_credentials_or_response_body(self):
        config = {"backend": "openai-compatible", "model": "test", "api_key_env": "WIKI_TEST_TOKEN"}
        exc = HTTPError("https://test.invalid", 403, "mock-secret", {}, io.BytesIO(b"mock-secret"))
        with patch.dict(os.environ, {"WIKI_TEST_TOKEN": "mock-secret"}), patch.object(model.request, "build_opener") as opener:
            opener.return_value.open.side_effect = exc
            with self.assertRaisesRegex(model.ModelError, "HTTP 403") as caught:
                model.synthesize(config, "overview", EVIDENCE)
        self.assertNotIn("mock-secret", str(caught.exception))

    def test_invalid_response_does_not_fall_back_to_unverified_content(self):
        for bad in [response(citations=["S1", "S99"]), response("See [this](file.txt)."),
                    response("See https://invented.example."), {"bad_key": []},
                    {"paragraphs": []}, {"paragraphs": ["invented"]}, "not-json"]:
            with self.subTest(bad=bad), patch.object(model, "_codex", return_value=json.dumps(bad)):
                with self.assertRaises(model.ModelError):
                    model.synthesize({}, "overview", EVIDENCE)

    def test_wiki_without_any_evidence_cannot_support_an_answer(self):
        with patch.object(model, "_codex") as codex:
            rows = model.synthesize({}, "ask", [], "What value?", wiki="Invented value")
        codex.assert_not_called()
        self.assertEqual(rows[0]["text"], model.UNKNOWN)

    def test_invalid_remote_settings_fail_before_connecting(self):
        configs = [
            {"base_url": "http://remote.example/v1"},
            {"base_url": "https://name:key@remote.example/v1"},
            {"base_url": "https://remote.example/v1", "api_key_env": "WIKI_TEST_TOKEN"},
            {"base_url": "https://remote.example/v1?token=secret"},
        ]
        with patch.dict(os.environ, {}, clear=True), patch.object(model.request, "build_opener") as opener:
            for config in configs:
                with self.subTest(config=config), self.assertRaises(model.ModelError):
                    model.synthesize(dict(config, backend="openai-compatible", model="local"), "overview", EVIDENCE)
            opener.assert_not_called()

    def test_codex_timeout_is_reported(self):
        with patch.object(model.subprocess, "run", side_effect=subprocess.TimeoutExpired(["codex"], 1)):
            with self.assertRaisesRegex(model.ModelError, "タイムアウト"):
                model.synthesize({"timeout": 1}, "overview", EVIDENCE)

    def test_claude_reads_structured_output_with_isolated_native_login(self):
        answer = {"type": "result", "subtype": "success", "is_error": False,
                  "structured_output": response(), "result": "unstructured summary to ignore"}
        def fake_cli(command, **call):
            self.assertEqual(command[0], "claude")
            self.assertIn("--no-session-persistence", command)
            self.assertIn("--strict-mcp-config", command)
            self.assertIn("--safe-mode", command)
            self.assertNotIn("--bare", command)
            self.assertEqual(command[command.index("--tools") + 1], "")
            self.assertEqual(command[command.index("--permission-prompts") + 1], "none")
            self.assertEqual(command[command.index("--permission-mode") + 1], "dontAsk")
            self.assertNotIn("--dangerously-skip-permissions", command)
            self.assertEqual(command[command.index("--model") + 1], "sonnet")
            self.assertEqual(json.loads(command[command.index("--json-schema") + 1]),
                             model._SCHEMA)
            data = json.loads(call["input"])
            self.assertEqual(data["question"], "秘密の質問")
            self.assertNotIn("秘密の質問", " ".join(command))
            self.assertEqual(data["snippets"], EVIDENCE)
            self.assertEqual(data["wiki"], "旧版の記述")
            self.assertEqual(list(Path(call["cwd"]).iterdir()), [])
            call["stdout"].write(json.dumps(answer).encode())
            return subprocess.CompletedProcess(command, 0)

        config = {"backend": "claude", "model": "sonnet"}
        with patch.object(model.subprocess, "run", side_effect=fake_cli):
            sections = model.synthesize(config, "ask", EVIDENCE, "秘密の質問", "旧版の記述")
        self.assertEqual(sections, response()["paragraphs"])

    def test_claude_text_result_and_validation_of_unknown_ids(self):
        for field, content, valid in [
            ("result", json.dumps(response()), True),
            ("structured_output", response(citations=["S2"]), False),
            ("result", json.dumps(response(citations=["S2"])), False),
            ("result", "plain text without structured data", False),
        ]:
            envelope = {"type": "result", "subtype": "success", "is_error": False, field: content}
            def fake_cli(command, **call):
                call["stdout"].write(json.dumps(envelope).encode())
                return subprocess.CompletedProcess(command, 0)
            with self.subTest(field=field, valid=valid), patch.object(model.subprocess, "run", side_effect=fake_cli):
                if valid:
                    sections = model.synthesize({"backend": "claude"}, "overview", EVIDENCE)
                    self.assertEqual(sections, response()["paragraphs"])
                else:
                    with self.assertRaises(model.ModelError):
                        model.synthesize({"backend": "claude"}, "overview", EVIDENCE)

    def test_claude_failure_envelopes_and_exit_errors_are_private(self):
        for code, output in [
            (1, b"authentication failed: secret-demo"),
            (0, b'{"type":"result","subtype":"error_during_execution","errors":["secret-demo"]}'),
            (0, b'{"type":"result","subtype":"success","is_error":true,"result":"secret-demo"}'),
            (0, b"invalid output secret-demo"),
        ]:
            def fake_cli(command, **call):
                call["stdout"].write(output)
                return subprocess.CompletedProcess(command, code)
            with self.subTest(code=code, body=output), patch.object(model.subprocess, "run", side_effect=fake_cli):
                with self.assertRaises(model.ModelError) as caught:
                    model.synthesize({"backend": "claude"}, "overview", EVIDENCE)
                self.assertNotIn("secret-demo", str(caught.exception))

    def test_claude_not_found_and_timeout(self):
        for exc, message in [(FileNotFoundError(), "PATH"),
                             (subprocess.TimeoutExpired(["claude"], 1), "タイムアウト")]:
            with self.subTest(exc=exc), patch.object(model.subprocess, "run", side_effect=exc):
                with self.assertRaisesRegex(model.ModelError, message):
                    model.synthesize({"backend": "claude", "timeout": 1}, "overview", EVIDENCE)
