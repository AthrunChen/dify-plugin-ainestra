"""Offline deterministic unit tests for dify-plugin-ainestra v1.1.0 (zero external deps, zero network)."""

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
    parse_retry_after,
    parse_sse_lines,
    resolve_route_model,
    sanitize_parameters_for_model,
    strip_thought_blocks,
    validate_ainestra_credentials,
)


class TestManifestAndSchemas(unittest.TestCase):
    def test_required_dify_plugin_files_exist(self) -> None:
        required = [
            "manifest.yaml",
            "PRIVACY.md",
            "requirements.txt",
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
        self.assertEqual(len(pos_lines), 20)
        for must_have in (
            "claude-opus-5-6",
            "claude-sonnet-5-6",
            "gpt-6.3-astra",
            "gpt-6.2-sol",
            "gemini-4-carbon",
            "gemini-3.8-flash",
            "gemini-3.1-pro",
            "deepseek-v4-pro",
            "deepseek-v4.1-flash",
            "glm-5.3-flash",
            "kimi-k3",
            "kimi-k2.7-code",
            "qwen-3.8-max",
            "minimax-m3",
        ):
            self.assertIn(must_have, pos_lines)
        for model_id in pos_lines:
            yaml_path = ROOT / "models/llm" / f"{model_id}.yaml"
            self.assertTrue(yaml_path.exists(), f"Missing YAML for {model_id}")
            text = yaml_path.read_text(encoding="utf-8")
            self.assertRegex(text, re.compile(rf"^model:\s+{re.escape(model_id)}$", re.MULTILINE), msg=model_id)
            self.assertIn("model_type: llm", text)
            self.assertIn("context_size:", text)

    def test_manifest_marketplace_fields_and_requirements(self) -> None:
        manifest = (ROOT / "manifest.yaml").read_text(encoding="utf-8")
        for needle in (
            "type: plugin",
            "author: athrunchen",
            "privacy: PRIVACY.md",
            "repo: https://github.com/AthrunChen/dify-plugin-ainestra",
            "contact: support@ainestracloud.com",
            "api.ainestracloud.com",
            "- provider/ainestra.yaml",
            "minimum_dify_version:",
        ):
            self.assertIn(needle, manifest)
        reqs = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("dify_plugin>=0.10.2,<0.11.0", reqs)
        prov = (ROOT / "provider/ainestra.yaml").read_text(encoding="utf-8")
        self.assertIn("provider: ainestra", prov)
        self.assertIn("model_credential_schema:", prov)
        self.assertIn("provider_source: provider/ainestra.py", prov)
        self.assertIn("- models/llm/llm.py", prov)


class TestRoutingResilienceAndStreaming(unittest.TestCase):
    def test_normalize_endpoint_and_route_model(self) -> None:
        self.assertEqual(normalize_endpoint(""), DEFAULT_BASE_URL)
        self.assertEqual(normalize_endpoint("https://api.ainestracloud.com/v1/"), DEFAULT_BASE_URL)
        self.assertEqual(resolve_route_model("claude-opus-4-8"), "claude-opus-4-8")
        self.assertEqual(resolve_route_model("claude-opus-4-8", "claude-max"), "claude-max/claude-opus-4-8")
        self.assertEqual(resolve_route_model("claude-max/claude-opus-4-8", "other"), "claude-max/claude-opus-4-8")

    def test_strip_thought_blocks_and_sanitize_parameters(self) -> None:
        msgs = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "<think>internal chain</think>\nFinal answer"},
        ]
        cleaned = strip_thought_blocks(msgs)
        self.assertEqual(cleaned[1]["content"], "Final answer")
        self.assertEqual(cleaned[0]["content"], "Hello")

        safe = sanitize_parameters_for_model(
            {"temperature": 0.4, "retries": 2, "fallback_model": "glm-5.2", "route_slug": "claude-max"}
        )
        self.assertEqual(safe, {"temperature": 0.4})

    def test_parse_retry_after_numeric_and_http_date(self) -> None:
        self.assertEqual(parse_retry_after("5"), 5.0)
        self.assertEqual(parse_retry_after("120"), 30.0)
        self.assertEqual(parse_retry_after("Fri, 25 Dec 2026 00:00:10 GMT", now_ts=1798156800.0), 10.0)
        self.assertIsNone(parse_retry_after("invalid"))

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

    def test_invoke_chat_completion_normalizes_tool_calls_and_usage(self) -> None:
        captured: Dict[str, Any] = {}

        def fake_post(method: str, url: str, payload=None, headers=None, timeout=60.0):
            captured["url"] = url
            captured["payload"] = payload
            return {
                "model": "claude-max/claude-fable-5",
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
            credentials={"api_key": "unit-test-token", "route_slug": "claude-max"},
            messages=[{"role": "user", "content": "ping"}],
            parameters={"temperature": 0.2, "max_tokens": 128, "retries": 2},
            tools=[{"type": "function", "function": {"name": "ping", "parameters": {"type": "object"}}}],
            http_json=fake_post,
        )
        self.assertEqual(captured["payload"]["model"], "claude-max/claude-fable-5")
        self.assertNotIn("retries", captured["payload"])
        self.assertEqual(out["content"], "PONG")
        self.assertEqual(out["usage"]["total_tokens"], 16)

    def test_precommit_retry_honors_retry_after_and_succeeds(self) -> None:
        calls: List[str] = []
        sleeps: List[float] = []

        def flaky_post(method: str, url: str, payload=None, headers=None, timeout=60.0):
            calls.append(payload["model"])
            if len(calls) == 1:
                raise AinestraInvokeError("rate limited", status_code=429, retry_after=2.5)
            return {
                "model": payload["model"],
                "choices": [{"message": {"content": "RECOVERED"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
            }

        out = invoke_chat_completion(
            model="deepseek-v4-pro",
            credentials={"api_key": "unit-test-token"},
            messages=[{"role": "user", "content": "hi"}],
            parameters={"retries": 2},
            http_json=flaky_post,
            sleep_fn=sleeps.append,
        )
        self.assertEqual(out["content"], "RECOVERED")
        self.assertEqual(len(calls), 2)
        self.assertEqual(sleeps, [2.5])

    def test_fallback_model_failover_after_primary_503(self) -> None:
        models_tried: List[str] = []

        def failover_post(method: str, url: str, payload=None, headers=None, timeout=60.0):
            models_tried.append(payload["model"])
            if payload["model"] == "claude-opus-4-8":
                raise AinestraInvokeError("overloaded", status_code=503)
            return {
                "model": payload["model"],
                "choices": [{"message": {"content": "FALLBACK_OK"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 4, "completion_tokens": 3, "total_tokens": 7},
            }

        out = invoke_chat_completion(
            model="claude-opus-4-8",
            credentials={"api_key": "unit-test-token"},
            messages=[{"role": "user", "content": "hi"}],
            parameters={"retries": 1, "fallback_model": "deepseek-v4-pro"},
            http_json=failover_post,
            sleep_fn=lambda _: None,
        )
        self.assertEqual(out["content"], "FALLBACK_OK")
        self.assertEqual(out["failover_from"], "claude-opus-4-8")
        self.assertEqual(models_tried, ["claude-opus-4-8", "claude-opus-4-8", "deepseek-v4-pro"])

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
