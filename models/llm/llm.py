"""Dify OAICompatLargeLanguageModel adapter for Ainestra Cloud.

Adds three production gateway capabilities beyond a plain OpenAI-compatible proxy:
  1. Automatic Multi-Group route_slug/model resolution (single-group & aggregated keys).
  2. Idempotent pre-commit retries (0-3) honoring Retry-After with a 30s ceiling.
  3. Automatic fallback_model failover with plugin-parameter sanitization and thought stripping.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from provider.client import (
    DEFAULT_BASE_URL,
    MAX_RETRY_WAIT_SECONDS,
    PLUGIN_ONLY_PARAMS,
    AinestraCredentialError,
    invoke_chat_completion,
    normalize_endpoint,
    resolve_route_model,
    validate_ainestra_credentials,
)

logger = logging.getLogger(__name__)

try:
    from dify_plugin import OAICompatLargeLanguageModel as _BaseLLM
    from dify_plugin.errors.model import (
        CredentialsValidateFailedError,
        InvokeConnectionError,
        InvokeError,
        InvokeRateLimitError,
        InvokeServerUnavailableError,
    )

    _HAS_DIFY_SDK = True
except ImportError:
    _HAS_DIFY_SDK = False

    class _BaseLLM:  # type: ignore[no-redef]
        pass

    class CredentialsValidateFailedError(Exception):  # type: ignore[no-redef]
        pass

    class InvokeError(Exception):  # type: ignore[no-redef]
        pass

    class InvokeConnectionError(InvokeError):  # type: ignore[no-redef]
        pass

    class InvokeRateLimitError(InvokeError):  # type: ignore[no-redef]
        pass

    class InvokeServerUnavailableError(InvokeError):  # type: ignore[no-redef]
        pass


def _prepare_dify_credentials(credentials: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize endpoint_url and ensure OpenAI-compatible wire settings for Dify SDK."""
    creds = dict(credentials or {})
    creds["endpoint_url"] = normalize_endpoint(creds.get("endpoint_url") or DEFAULT_BASE_URL)
    return creds


class AinestraLargeLanguageModel(_BaseLLM):
    """Ainestra Cloud resilient LLM adapter for Dify."""

    def validate_credentials(self, model: str, credentials: Dict[str, Any]) -> None:
        del model
        try:
            validate_ainestra_credentials(credentials)
        except AinestraCredentialError as exc:
            raise CredentialsValidateFailedError(str(exc)) from exc

    def _invoke(
        self,
        model: str,
        credentials: Dict[str, Any],
        prompt_messages: List[Any],
        model_parameters: Dict[str, Any],
        tools: Optional[List[Any]] = None,
        stop: Optional[List[str]] = None,
        stream: bool = True,
        user: Optional[str] = None,
    ) -> Any:
        del user  # Privacy: never forward Dify end-user IDs to external gateway.
        creds = _prepare_dify_credentials(credentials)
        params = dict(model_parameters or {})
        route_slug = params.pop("route_slug", None) or creds.get("route_slug")
        retries = max(0, min(3, int(params.pop("retries", 0) or 0)))
        fallback_model = str(params.pop("fallback_model", "") or "").strip()
        for key in PLUGIN_ONLY_PARAMS:
            params.pop(key, None)

        primary_target = resolve_route_model(model, route_slug=route_slug)

        def _invoke_sdk(target_model: str, max_retries: int) -> Any:
            waited = 0.0
            for attempt in range(max_retries + 1):
                try:
                    return super(AinestraLargeLanguageModel, self)._invoke(
                        model=target_model,
                        credentials=creds,
                        prompt_messages=prompt_messages,
                        model_parameters=params,
                        tools=tools,
                        stop=stop,
                        stream=stream,
                        user=None,
                    )
                except (InvokeRateLimitError, InvokeServerUnavailableError, InvokeConnectionError) as exc:
                    if attempt >= max_retries:
                        raise
                    delay = min(1.0 * (2**attempt), 8.0)
                    remaining = MAX_RETRY_WAIT_SECONDS - waited
                    if remaining <= 0:
                        raise
                    actual = min(delay, remaining)
                    waited += actual
                    logger.info("ainestra retry attempt=%d model=%s wait=%.1fs", attempt + 1, target_model, actual)
                    time.sleep(actual)
            raise InvokeServerUnavailableError("Ainestra Cloud retry budget exhausted.")

        try:
            return _invoke_sdk(primary_target, retries)
        except (InvokeRateLimitError, InvokeServerUnavailableError, InvokeConnectionError):
            if not fallback_model or fallback_model == model:
                raise
            fallback_target = resolve_route_model(fallback_model, route_slug=route_slug)
            logger.info("ainestra failover primary=%s fallback=%s", primary_target, fallback_target)
            return _invoke_sdk(fallback_target, 0)

    def invoke_simple(
        self,
        model: str,
        credentials: Dict[str, Any],
        messages: List[Dict[str, Any]],
        parameters: Optional[Dict[str, Any]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        result = invoke_chat_completion(
            model=model,
            credentials=credentials,
            messages=messages,
            parameters=parameters,
            tools=tools,
        )
        return result
