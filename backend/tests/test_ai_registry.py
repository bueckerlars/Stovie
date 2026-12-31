import subprocess
import sys

import pytest
from pydantic import SecretStr
from pydantic_ai.models.fallback import FallbackModel
from structlog.testing import capture_logs

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import AiSettings
from stovie.modules.ai.adapters.outbound.capabilities import capabilities_of, vision_entries
from stovie.modules.ai.adapters.outbound.extractor import LlmExtractor
from stovie.modules.ai.adapters.outbound.registry import build_model
from stovie.modules.ai.module import AiModule, LazyExtractor
from stovie.modules.importing.api import ImportService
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


@pytest.mark.parametrize(
    ("entry", "vision"),
    [
        ("gemini-2.5-flash", True),
        ("openrouter/google/gemini-2.5-pro", True),
        ("openai/gpt-4o-mini", True),
        ("gpt-4.1", True),
        ("gpt-5.1", True),
        ("gpt-3.5-turbo", False),
        ("anthropic/claude-sonnet-4-5", True),
        ("claude-3-haiku", True),
        ("claude-2.1", False),
        ("mistral/pixtral-large-latest", True),
        ("mistral-small-latest", True),
        ("mistral-large-latest", False),
        ("ollama/llava:13b", True),
        ("ollama/qwen2.5vl:7b", True),
        ("ollama/gemma3:12b", True),
        ("ollama/llama3:8b", False),
        ("deepseek-chat", False),
        ("ollama/my-model", False),
    ],
)
def test_vision_table(entry, vision):
    assert ("vision" in capabilities_of(entry, {})) is vision


def test_overrides_replace_the_table(monkeypatch):
    monkeypatch.setenv("MODEL_CAPABILITIES", '{"ollama/my-model": ["vision"], "gpt-4o": []}')
    overrides = AiSettings(_env_file=None).model_capabilities
    assert vision_entries(["gpt-4o", "ollama/my-model", "gemini-x"], overrides) == [
        "ollama/my-model",
        "gemini-x",
    ]


def ai_settings(spec, **kw):
    keys = {"openai": "k", "deepseek": "k"}
    return AiSettings(_env_file=None, model_specification=spec, provider_api_key=keys, **kw)


@pytest.mark.parametrize("spec", [[], ["gpt-x"], ["deepseek-chat", "gpt-4o"]])
def test_capabilities_follow_configuration(settings, spec):
    settings.ai = ai_settings(spec)
    build(settings)  # also proves the wiring accepts the module
    assert AiModule().capabilities(settings) == {
        "ai.generate": bool(spec),
        "ai.import_text": bool(spec),
        "ai.import_image": "gpt-4o" in spec,
        "ai.import_pdf": bool(spec),
    }


def test_images_go_to_the_vision_entries_only(settings):
    settings.ai = ai_settings(["deepseek-chat", "gpt-4o", "gpt-4.1"])
    lazy = build(settings).container.get(ImportService).model_extractor
    assert isinstance(lazy, LazyExtractor)
    x = lazy.get()
    assert isinstance(x, LlmExtractor) and isinstance(x._vision, FallbackModel)
    assert [m.model_name for m in x._vision.models] == ["gpt-4o", "gpt-4.1"]


def test_no_vision_is_logged_at_start(settings):
    settings.ai = ai_settings(["deepseek-chat"])
    with capture_logs() as logs:
        build(settings)
    assert any(e["event"] == "ai_no_vision_model" for e in logs)
    assert build(settings).container.get(ImportService).model_extractor.get()._vision is None


def test_a_bad_specification_fails_at_start(settings):
    settings.ai = AiSettings(_env_file=None, model_specification=["openai/gpt-x"])
    with pytest.raises(ModuleConfigError, match="PROVIDER_API_KEY__OPENAI is missing"):
        build(settings)


def test_the_api_process_never_imports_pydantic_ai(tmp_path):
    code = (
        "import sys\n"
        "from stovie.bootstrap.api_main import create_api_app\n"
        "from stovie.bootstrap.settings import AiSettings, Settings\n"
        f"s = Settings(app_secret_key='x' * 32, data_dir='{tmp_path}', frontend_dir=None)\n"
        "s.ai = AiSettings(_env_file=None, model_specification=['gpt-4o'], provider_api_key={'openai': 'k'})\n"
        "create_api_app(s)\n"
        "assert 'pydantic_ai' not in sys.modules, 'pydantic_ai imported'\n"
        "assert 'pypdfium2' not in sys.modules, 'pypdfium2 imported'\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)  # noqa: S603  (fixed code)
