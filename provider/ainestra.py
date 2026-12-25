"""Dify ModelProvider implementation for Ainestra Cloud."""

from __future__ import annotations

from typing import Any, Dict

from .client import AinestraCredentialError, validate_ainestra_credentials

try:
    from dify_plugin import ModelProvider as _BaseModelProvider
    from dify_plugin.errors.model import CredentialsValidateFailedError
except ImportError:
    class _BaseModelProvider:  # type: ignore[no-redef]
        pass

    class CredentialsValidateFailedError(Exception):  # type: ignore[no-redef]
        pass


class AinestraProvider(_BaseModelProvider):
    """Validates Ainestra Cloud credentials against GET /v1/models."""

    def validate_provider_credentials(self, credentials: Dict[str, Any]) -> None:
        try:
            validate_ainestra_credentials(credentials)
        except AinestraCredentialError as exc:
            raise CredentialsValidateFailedError(str(exc)) from exc
