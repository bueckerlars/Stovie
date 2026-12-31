"""ModelRegistry: turns `MODEL_SPECIFICATION` and `DECISION_MODEL_SPECIFICATION` into a Pydantic AI
model, failing fast (SPEC 5.5).

`check_specification` runs in every process and never imports `pydantic_ai`; `build_model` runs only
where models are called (the worker).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

from pydantic import SecretStr

from stovie.platform.kernel.errors import ModuleConfigError

if TYPE_CHECKING:
    from pydantic_ai.models import Model

_PREFIXES = {
    r"gemini-": "google",
    r"gpt-|o\d": "openai",
    r"claude-": "anthropic",
    r"deepseek-": "deepseek",
}
# Those whose SDK is installed. Checked in every process, as only the worker loads the SDKs.
_PROVIDERS = ("google", "openai", "anthropic", "deepseek", "openrouter", "ollama")
_KEYLESS = {"ollama"}  # need a base URL instead of a key
# DECISION_MODEL_SPECIFICATION: provider to Pydantic AI's name for its decisions endpoint.
_DECISIONS = {"google": "google-decisions", "openai": "openai-decisions", "typesafe": "typesafe"}
_VARIABLE = {False: "MODEL_SPECIFICATION", True: "DECISION_MODEL_SPECIFICATION"}


def _split(entry: str) -> tuple[str, str] | None:
    """`provider/model`, `provider:model` or a model name with a known prefix."""
    explicit = re.match(r"([A-Za-z0-9_-]+)[/:](.+)", entry)
    if explicit:
        return explicit[1].lower(), explicit[2]
    return next(((p, entry) for rx, p in _PREFIXES.items() if re.match(rx, entry)), None)


def check_specification(
    specification: Sequence[str],
    api_keys: Mapping[str, SecretStr],
    base_urls: Mapping[str, str],
    *,
    decisions: bool = False,
) -> list[tuple[str, str]]:
    """(provider, model) per entry. Raises ModuleConfigError naming the entry and the missing variable."""
    parsed: list[tuple[str, str]] = []
    for i, entry in enumerate(specification):
        where = f'{_VARIABLE[decisions]}[{i}] "{entry}"'
        parts = _split(entry)
        if parts is None:
            raise ModuleConfigError(f"{where}: unknown provider, write it as provider/model")
        name = parts[0]
        if decisions and name not in _DECISIONS:
            raise ModuleConfigError(f"{where}: no decision models there, use {', '.join(_DECISIONS)}")
        if not decisions and name not in _PROVIDERS:
            raise ModuleConfigError(
                f"{where}: provider '{name}' is not supported, use {', '.join(_PROVIDERS)}"
            )
        env = name.upper()
        if name in _KEYLESS and not base_urls.get(name):
            raise ModuleConfigError(f"{where}: PROVIDER_BASE_URL__{env} is missing")
        if name not in _KEYLESS and not (name in api_keys and api_keys[name].get_secret_value()):
            raise ModuleConfigError(f"{where}: PROVIDER_API_KEY__{env} is missing")
        parsed.append(parts)
    return parsed


def build_model(
    specification: Sequence[str],
    api_keys: Mapping[str, SecretStr],
    base_urls: Mapping[str, str],
    *,
    decisions: bool = False,
) -> Model:
    """One model, or a FallbackModel over all entries in order. Raises ModuleConfigError."""
    from pydantic_ai.models import infer_model
    from pydantic_ai.models.fallback import FallbackModel
    from pydantic_ai.providers import Provider, infer_provider_class

    models: list[Model] = []
    checked = check_specification(specification, api_keys, base_urls, decisions=decisions)
    for i, (name, model) in enumerate(checked):
        key = api_keys[name].get_secret_value() if name in api_keys else ""
        url = base_urls.get(name, "")

        def provider(_: str, name: str = name, key: str = key, url: str = url) -> Provider[object]:
            kwargs = {k: v for k, v in (("api_key", key), ("base_url", url)) if v}
            return infer_provider_class(name)(**kwargs)

        kind = _DECISIONS[name] if decisions else name
        try:
            models.append(infer_model(f"{kind}:{model}", provider_factory=provider))
        except Exception as e:  # unknown provider, missing extra, unsupported base URL
            where = f'{_VARIABLE[decisions]}[{i}] "{specification[i]}"'
            raise ModuleConfigError(f"{where}: provider '{name}' cannot be used: {e}") from e
    return models[0] if len(models) == 1 else FallbackModel(models[0], *models[1:])
