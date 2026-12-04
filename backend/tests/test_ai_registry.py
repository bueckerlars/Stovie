import pytest
from pydantic import SecretStr
from pydantic_ai.models import Model
from pydantic_ai.models.fallback import FallbackModel

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import AiSettings
from stovie.modules.ai.adapters.outbound.registry import build_model
from stovie.modules.ai.module import AiModule
from stovie.platform.kernel.errors import ModuleConfigError

KEYS = {p: SecretStr("k") for p in ("google", "openai", "anthropic", "openrouter", "deepseek")}


def test_env_is_read(monkeypatch):
    monkeypatch.setenv("MODEL_SPECIFICATION", '["gemini-x"]')
    monkeypatch.setenv("PROVIDER_API_KEY__GOOGLE", "secret-key")
    s = AiSettings(_env_file=None)
    assert s.model_specification == ["gemini-x"]
    assert s.provider_api_key["google"].get_secret_value() == "secret-key"
    assert "secret-key" not in repr(s)
    monkeypatch.setenv("MODEL_SPECIFICATION", "")
    assert AiSettings(_env_file=None).model_specification == []
    monkeypatch.setenv("MODEL_SPECIFICATION", "gemini-x")
    with pytest.raises(ValueError, match="JSON list"):
        AiSettings(_env_file=None)


@pytest.mark.parametrize(
    ("entry", "system", "model"),
    [
        ("gemini-x", "google", "gemini-x"),
        ("gpt-x", "openai", "gpt-x"),
        ("claude-x", "anthropic", "claude-x"),
        ("anthropic:claude-x", "anthropic", "claude-x"),
        ("openrouter/vendor/m", "openrouter", "vendor/m"),
        ("deepseek-x", "deepseek", "deepseek-x"),
    ],
)
def test_resolution(entry, system, model):
    m = build_model([entry], KEYS, {})
    assert m.system.startswith(system) and m.model_name == model


def test_ollama_needs_only_a_base_url_and_several_entries_fall_back():
    m = build_model(["ollama/llama3:8b", "gpt-x"], KEYS, {"ollama": "http://ollama:11434/v1"})
    assert isinstance(m, FallbackModel) and [x.model_name for x in m.models] == ["llama3:8b", "gpt-x"]


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ("llama3", "provider/model"),
        ("openai/gpt-x", r'MODEL_SPECIFICATION\[0\] "openai/gpt-x": PROVIDER_API_KEY__OPENAI is missing'),
        ("ollama/x", "PROVIDER_BASE_URL__OLLAMA is missing"),
        ("nope/x", "PROVIDER_API_KEY__NOPE"),
    ],
)
def test_errors(entry, message):
    with pytest.raises(ModuleConfigError, match=message):
        build_model([entry], {}, {})


@pytest.mark.parametrize("spec", [[], ["gpt-x"]])
def test_capability_follows_configuration(settings, spec):
    settings.ai = AiSettings(_env_file=None, model_specification=spec, provider_api_key={"openai": "k"})
    c = build(settings).container  # also proves the wiring accepts the module
    assert AiModule().capabilities(settings) == {"ai.import_text": bool(spec)}
    if spec:
        assert c.get(Model).model_name == "gpt-x"
    else:
        with pytest.raises(LookupError):
            c.get(Model)
