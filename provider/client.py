"""Core HTTP/SSE client, multi-group routing, pre-commit retries, and fallback helpers."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional

DEFAULT_BASE_URL = "https://api.ainestracloud.com/v1"
USER_AGENT = "dify-plugin-ainestra/1.1.0 (+https://github.com/AthrunChen/dify-plugin-ainestra)"

RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503})
FAILOVER_STATUS_CODES = frozenset({404, 429, 500, 502, 503})
MAX_RETRY_WAIT_SECONDS = 30.0
PLUGIN_ONLY_PARAMS = frozenset({"retries", "fallback_model", "route_slug", "strip_history_thoughts"})
SUPPORTED_CHAT_PARAMS = frozenset(
    {
        "temperature",
        "top_p",
        "max_tokens",
        "presence_penalty",
        "frequency_penalty",
        "response_format",
        "stop",
        "seed",
    }
)
_THINK_BLOCK_RE = re.compile(r"\A\s*<think>.*?</think>\s*", re.DOTALL)


class AinestraCredentialError(ValueError):
    """Raised when Ainestra Cloud credentials fail validation."""


class AinestraInvokeError(RuntimeError):
    """Raised when an Ainestra Cloud LLM request fails."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        retry_after: Optional[float] = None,
        is_connection_error: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after
        self.is_connection_error = is_connection_error


def normalize_endpoint(endpoint_url: Optional[str]) -> str:
    raw = (endpoint_url or DEFAULT_BASE_URL).strip()
    return (raw or DEFAULT_BASE_URL).rstrip("/")


def resolve_route_model(model: str, route_slug: Optional[str] = None) -> str:
    """Apply optional Ainestra multi-group route_slug prefix without double-prefixing."""
    clean_model = str(model or "").strip()
    if not clean_model:
        raise ValueError("Model name is required.")
    slug = str(route_slug or "").strip().strip("/")
    if not slug or "/" in clean_model:
        return clean_model
    return f"{slug}/{clean_model}"


def strip_thought_blocks(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Strip leading <think>...</think> blocks from prior assistant messages."""
    cleaned: List[Dict[str, Any]] = []
    for msg in messages:
        copy = dict(msg)
        if copy.get("role") == "assistant" and isinstance(copy.get("content"), str):
            copy["content"] = _THINK_BLOCK_RE.sub("", copy["content"])
        cleaned.append(copy)
    return cleaned


def sanitize_parameters_for_model(parameters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Keep only standard chat-completion parameters and strip plugin-only control keys."""
    if not parameters:
        return {}
    return {
        k: v
        for k, v in parameters.items()
        if k in SUPPORTED_CHAT_PARAMS and k not in PLUGIN_ONLY_PARAMS and v is not None
    }


def parse_retry_after(header_val: Optional[str], now_ts: Optional[float] = None) -> Optional[float]:
    """Parse HTTP Retry-After header (seconds or IMF-fixdate) capped to MAX_RETRY_WAIT_SECONDS."""
    if not header_val:
        return None
    raw = str(header_val).strip()
    if not raw:
        return None
    try:
        secs = float(raw)
        if secs >= 0:
            return min(secs, MAX_RETRY_WAIT_SECONDS)
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = now_ts if now_ts is not None else datetime.now(timezone.utc).timestamp()
        delta = dt.timestamp() - now
        return min(max(delta, 0.0), MAX_RETRY_WAIT_SECONDS)
    except Exception:
        return None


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
        retry_after = parse_retry_after(exc.headers.get("Retry-After") if exc.headers else None)
        if exc.code in (401, 403):
            raise AinestraCredentialError(f"Authentication failed (HTTP {exc.code}): {body}") from exc
        if exc.code == 402:
            raise AinestraInvokeError(
                f"Insufficient gateway balance (HTTP 402): {body}", status_code=402
            ) from exc
        raise AinestraInvokeError(
            f"HTTP {exc.code} from {url}: {body}",
            status_code=exc.code,
            retry_after=retry_after,
        ) from exc
    except urllib.error.URLError as exc:
        raise AinestraInvokeError(
            f"Network error calling {url}: {exc.reason}",
            is_connection_error=True,
        ) from exc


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
    """Validate API key against authenticated GET /v1/models (zero cost)."""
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
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Invoke /v1/chat/completions with multi-group slug routing, bounded pre-commit retries, and fallback failover."""
    api_key = str((credentials or {}).get("api_key") or "").strip()
    if not api_key:
        raise AinestraCredentialError("API Key is required.")
    base = normalize_endpoint((credentials or {}).get("endpoint_url"))
    params = dict(parameters or {})
    route_slug = params.get("route_slug") or (credentials or {}).get("route_slug")
    retries = max(0, min(3, int(params.get("retries") or 0)))
    fallback_model = str(params.get("fallback_model") or "").strip()
    strip_thoughts = bool(params.get("strip_history_thoughts", True))

    safe_messages = strip_thought_blocks(messages) if strip_thoughts else list(messages)
    safe_params = sanitize_parameters_for_model(params)

    def _call_once(target_model: str) -> Dict[str, Any]:
        routed = resolve_route_model(target_model, route_slug=route_slug)
        payload: Dict[str, Any] = {
            "model": routed,
            "messages": safe_messages,
            "stream": False,
        }
        payload.update(safe_params)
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
            "model": resp.get("model") or routed,
            "content": msg.get("content") or "",
            "tool_calls": msg.get("tool_calls") or [],
            "finish_reason": choices[0].get("finish_reason") or "stop",
            "usage": {
                "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                "completion_tokens": int(usage.get("completion_tokens") or 0),
                "total_tokens": int(usage.get("total_tokens") or 0),
            },
        }

    def _call_with_retries(target_model: str, max_retries: int) -> Dict[str, Any]:
        waited = 0.0
        for attempt in range(max_retries + 1):
            try:
                return _call_once(target_model)
            except AinestraInvokeError as exc:
                retryable = exc.is_connection_error or (exc.status_code in RETRYABLE_STATUS_CODES)
                if not retryable or attempt >= max_retries:
                    raise
                delay = exc.retry_after if exc.retry_after is not None else min(1.0 * (2**attempt), 8.0)
                remaining = MAX_RETRY_WAIT_SECONDS - waited
                if remaining <= 0:
                    raise
                actual_wait = min(delay, remaining)
                waited += actual_wait
                sleep_fn(actual_wait)
        raise AinestraInvokeError("Exhausted retry budget")

    try:
        return _call_with_retries(model, retries)
    except AinestraInvokeError as primary_exc:
        can_failover = bool(fallback_model) and fallback_model != model and (
            primary_exc.is_connection_error or (primary_exc.status_code in FAILOVER_STATUS_CODES)
        )
        if not can_failover:
            raise
        result = _call_with_retries(fallback_model, 0)
        result["failover_from"] = model
        return result
