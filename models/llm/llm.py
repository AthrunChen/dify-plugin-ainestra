"""Dify LargeLanguageModel adapter for Ainestra Cloud."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from provider.client import (
    AinestraCredentialError,
    invoke_chat_completion,
    validate_ainestra_credentials,
)

try:
    from dify_plugin import LargeLanguageModel as _BaseLLM
    from dify_plugin.errors.model import CredentialsValidateFailedError
except ImportError:
    class _BaseLLM:  # type: ignore[no-redef]
        pass

    class CredentialsValidateFailedError(Exception):  # type: ignore[no-redef]
        pass


class AinestraLargeLanguageModel(_BaseLLM):
    """OpenAI-compatible LLM invocation adapter for Dify."""

    def validate_credentials(self, model: str, credentials: Dict[str, Any]) -> None:
        try:
            validate_ainestra_credentials(credentials)
        except AinestraCredentialError as exc:
            raise CredentialsValidateFailedError(str(exc)) from exc

    def invoke_simple(
        self,
        model: str,
        credentials: Dict[str, Any],
        messages: List[Dict[str, Any]],
        parameters: Optional[Dict[str, Any]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        return invoke_chat_completion(
            model=model,
            credentials=credentials,
            messages=messages,
            parameters=parameters,
            tools=tools,
        )
