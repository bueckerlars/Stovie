"""Optional Logfire tracing of model calls: tokens and cost, never prompts or answers (SPEC 5.5)."""

from __future__ import annotations

from typing import Any

from pydantic import SecretStr


def configure_telemetry(token: SecretStr, **options: Any) -> None:
    import logfire  # only with a token: the SDK is not worth its memory otherwise

    logfire.configure(token=token.get_secret_value(), service_name="stovie", console=False, **options)
    logfire.instrument_pydantic_ai(include_content=False, include_binary_content=False)
