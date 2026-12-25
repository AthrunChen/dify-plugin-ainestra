"""Core HTTP/SSE client and credential validation helpers for dify-plugin-ainestra."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional

DEFAULT_BASE_URL = "https://api.ainestracloud.com/v1"
USER_AGENT = "dify-plugin-ainestra/1.0.0 (+https://github.com/AthrunChen/dify-plugin-ainestra)"


class AinestraCredentialError(ValueError):
    """Raised when Ainestra Cloud credentials fail validation."""


class AinestraInvokeError(RuntimeError):
    """Raised when an Ainestra Cloud LLM request fails."""

    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def normalize_endpoint(endpoint_url: Optional[str]) -> str:
    raw = (endpoint_url or DEFAULT_BASE_URL).strip()
    return (raw or DEFAULT_BASE_URL).rstrip("/")


def _default_http_json(
    method: str,
    url: str,
    payload: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: float = 60.0,
) -> Dict[str, Any]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")[:400]
        except Exception:
            pass
        if exc.code in (401, 403):
            raise AinestraCredentialError(f"Authentication failed (HTTP {exc.code}): {body}") from exc
        raise AinestraInvokeError(f"HTTP {exc.code} from {url}: {body}", status_code=exc.code) from exc
    except urllib.error.URLError as exc:
        raise AinestraInvokeError(f"Network error calling {url}: {exc.reason}") from exc


def parse_sse_lines(lines: Iterable[str]) -> Iterator[Dict[str, Any]]:
    """Parse OpenAI-compatible Server-Sent Events lines into normalized chunk dicts."""
    for raw_line in lines:
        line = raw_line.strip()
        if not line or not line.startswith("data:"):
            continue
        data_str = line[5:].strip()
        if data_str == "[DONE]":
            break
        chunk = json.loads(data_str)
        choice = (chunk.get("choices") or [{}])[0]
        delta = choice.get("delta") or {}
        yield {
            "content": delta.get("content") or "",
            "tool_calls": delta.get("tool_calls") or [],
            "finish_reason": choice.get("finish_reason"),
            "usage": chunk.get("usage"),
        }


def validate_ainestra_credentials(
    credentials: Dict[str, Any],
    http_json: Callable[..., Dict[str, Any]] = _default_http_json,
) -> Dict[str, Any]:
    """Validate API key against authenticated GET /v1/models."""
    api_key = str((credentials or {}).get("api_key") or "").strip()
    if not api_key:
        raise AinestraCredentialError("API Key is required.")
    base = normalize_endpoint((credentials or {}).get("endpoint_url"))
    resp = http_json(
        "GET",
        f"{base}/models",
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=20.0,
    )
    models = resp.get("data")
    if not isinstance(models, list):
        raise AinestraCredentialError("Unexpected /models response from gateway.")
    return {"ok": True, "endpoint": base, "model_count": len(models)}


def invoke_chat_completion(
    model: str,
    credentials: Dict[str, Any],
    messages: List[Dict[str, Any]],
    parameters: Optional[Dict[str, Any]] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
    http_json: Callable[..., Dict[str, Any]] = _default_http_json,
) -> Dict[str, Any]:
    """Invoke OpenAI-compatible /v1/chat/completions and normalize text, tool calls & usage."""
    api_key = str((credentials or {}).get("api_key") or "").strip()
    if not api_key:
        raise AinestraCredentialError("API Key is required.")
    base = normalize_endpoint((credentials or {}).get("endpoint_url"))
    payload: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": False,
    }
    if parameters:
        for key in ("temperature", "top_p", "max_tokens", "presence_penalty", "frequency_penalty", "response_format"):
            if key in parameters and parameters[key] is not None:
                payload[key] = parameters[key]
    if tools:
        payload["tools"] = tools

    resp = http_json(
        "POST",
        f"{base}/chat/completions",
        payload=payload,
        headers={"Authorization": f"Bearer {api_key}"},
    )
    choices = resp.get("choices") or []
    if not choices:
        raise AinestraInvokeError("Empty choices returned by /chat/completions")
    msg = choices[0].get("message") or {}
    usage = resp.get("usage") or {}
    return {
        "model": resp.get("model") or model,
        "content": msg.get("content") or "",
        "tool_calls": msg.get("tool_calls") or [],
        "finish_reason": choices[0].get("finish_reason") or "stop",
        "usage": {
            "prompt_tokens": int(usage.get("prompt_tokens") or 0),
            "completion_tokens": int(usage.get("completion_tokens") or 0),
            "total_tokens": int(usage.get("total_tokens") or 0),
        },
    }
