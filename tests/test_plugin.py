"""Offline deterministic unit tests for dify-plugin-ainestra (zero external deps, zero network)."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from provider.client import (  # noqa: E402
    DEFAULT_BASE_URL,
    AinestraCredentialError,
    AinestraInvokeError,
    invoke_chat_completion,
    normalize_endpoint,
    parse_sse_lines,
    validate_ainestra_credentials,
)


class TestManifestAndSchemas(unittest.TestCase):
    def test_required_dify_plugin_files_exist(self) -> None:
        required = [
            "manifest.yaml",
            "main.py",
            "LICENSE",
            "provider/ainestra.yaml",
            "provider/ainestra.py",
            "models/llm/llm.py",
            "models/llm/_position.yaml",
            "_assets/icon.svg",
            "_assets/icon-dark.svg",
        ]
        for rel in required:
            self.assertTrue((ROOT / rel).exists(), f"Missing required Dify plugin file: {rel}")

    def test_position_yaml_matches_all_model_yamls(self) -> None:
        pos_lines = [
            line.strip()[2:].strip()
            for line in (ROOT / "models/llm/_position.yaml").read_text(encoding="utf-8").splitlines()
            if line.strip().startswith("- ")
        ]
        self.assertEqual(len(pos_lines), 8)
        for model_id in pos_lines:
            yaml_path = ROOT / "models/llm" / f"{model_id}.yaml"
            self.assertTrue(yaml_path.exists(), f"Missing YAML for {model_id}")
            text = yaml_path.read_text(encoding="utf-8")
            self.assertRegex(text, re.compile(rf"^model:\s+{re.escape(model_id)}$", re.MULTILINE), msg=model_id)
            self.assertIn("model_type: llm", text)
            self.assertIn("context_size:", text)

    def test_manifest_and_provider_yaml_reference_valid_paths(self) -> None:
        manifest = (ROOT / "manifest.yaml").read_text(encoding="utf-8")
        self.assertIn("type: plugin", manifest)
        self.assertIn("- provider/ainestra.yaml", manifest)
        prov = (ROOT / "provider/ainestra.yaml").read_text(encoding="utf-8")
        self.assertIn("provider_source: provider/ainestra.py", prov)
        self.assertIn("- models/llm/llm.py", prov)
        self.assertIn("https://api.ainestracloud.com/v1", prov)


class TestClientAndStreaming(unittest.TestCase):
    def test_normalize_endpoint(self) -> None:
        self.assertEqual(normalize_endpoint(""), DEFAULT_BASE_URL)
        self.assertEqual(normalize_endpoint("https://api.ainestracloud.com/v1/"), DEFAULT_BASE_URL)

    def test_validate_credentials_success_and_missing_key(self) -> None:
        with self.assertRaises(AinestraCredentialError):
            validate_ainestra_credentials({})

        seen: List[Dict[str, Any]] = []

        def fake_http(method: str, url: str, payload=None, headers=None, timeout=20.0):
            seen.append({"method": method, "url": url, "headers": headers})
            return {"data": [{"id": "deepseek-v4-pro"}, {"id": "claude-fable-5"}]}

        res = validate_ainestra_credentials({"api_key": "unit-test-token"}, http_json=fake_http)
        self.assertTrue(res["ok"])
        self.assertEqual(res["model_count"], 2)
        self.assertEqual(seen[0]["url"], "https://api.ainestracloud.com/v1/models")
        self.assertEqual(seen[0]["headers"]["Authorization"], "Bearer unit-test-token")

    def test_invoke_chat_completion_normalizes_tool_calls_and_usage(self) -> None:
        captured: Dict[str, Any] = {}

        def fake_post(method: str, url: str, payload=None, headers=None, timeout=60.0):
            captured["url"] = url
            captured["payload"] = payload
            return {
                "model": "claude-fable-5",
                "choices": [
                    {
                        "message": {
                            "content": "PONG",
                            "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": "ping", "arguments": "{}"}}],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 4, "total_tokens": 16},
            }

        out = invoke_chat_completion(
            model="claude-fable-5",
            credentials={"api_key": "unit-test-token"},
            messages=[{"role": "user", "content": "ping"}],
            parameters={"temperature": 0.2, "max_tokens": 128},
            tools=[{"type": "function", "function": {"name": "ping", "parameters": {"type": "object"}}}],
            http_json=fake_post,
        )
        self.assertEqual(captured["url"], "https://api.ainestracloud.com/v1/chat/completions")
        self.assertEqual(captured["payload"]["temperature"], 0.2)
        self.assertEqual(out["content"], "PONG")
        self.assertEqual(len(out["tool_calls"]), 1)
        self.assertEqual(out["usage"]["total_tokens"], 16)

    def test_invoke_raises_on_empty_choices(self) -> None:
        with self.assertRaises(AinestraInvokeError):
            invoke_chat_completion(
                model="deepseek-v4-pro",
                credentials={"api_key": "unit-test-token"},
                messages=[{"role": "user", "content": "hi"}],
                http_json=lambda *a, **kw: {"choices": []},
            )

    def test_parse_sse_lines_streams_deltas_and_stops_at_done(self) -> None:
        lines = [
            f"data: {json.dumps({'choices': [{'delta': {'content': 'Hel'}, 'finish_reason': None}]})}",
            "",
            f"data: {json.dumps({'choices': [{'delta': {'content': 'lo!'}, 'finish_reason': 'stop'}], 'usage': {'total_tokens': 9}})}",
            "data: [DONE]",
            f"data: {json.dumps({'choices': [{'delta': {'content': 'IGNORED'}}]})}",
        ]
        chunks = list(parse_sse_lines(lines))
        self.assertEqual(len(chunks), 2)
        self.assertEqual("".join(c["content"] for c in chunks), "Hello!")
        self.assertEqual(chunks[-1]["finish_reason"], "stop")
        self.assertEqual(chunks[-1]["usage"]["total_tokens"], 9)


if __name__ == "__main__":
    unittest.main()
