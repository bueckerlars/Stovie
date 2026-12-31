import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from logfire.testing import TestExporter
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from pydantic import SecretStr
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.models.decision import ChoiceAnswer, DecisionResponse
from pydantic_ai.models.fallback import FallbackModel
from pydantic_ai.models.google_decisions import GoogleDecisionsModel
from pydantic_ai.models.openai_decisions import OpenAIDecisionsModel
from pydantic_ai.providers.google import GoogleProvider
from structlog.testing import capture_logs

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import AiSettings
from stovie.bootstrap.telemetry import configure_telemetry
from stovie.modules.ai import api
from stovie.modules.ai.adapters.outbound.decision import PydanticDecisionModel
from stovie.modules.ai.adapters.outbound.registry import build_model, check_specification
from stovie.modules.ai.api import Answer, DecisionFailed, Question
from stovie.modules.ai.application.ingredient_mapping import MapIngredients, map_names
from stovie.modules.ingredients.api import Food
from stovie.modules.recipes.api import IngredientInput, RecipeDraft, RecipeService
from stovie.platform.kernel.errors import ModuleConfigError
from test_recipes_http import make_app

KEYS = {"google": SecretStr("k"), "openai": SecretStr("k")}


# Specification


def test_specification_uses_the_decision_endpoints():
    model = build_model(["gemini-decision-1", "openai/gpt-x"], KEYS, {}, decisions=True)
    assert isinstance(model, FallbackModel)
    assert [type(m) for m in model.models] == [GoogleDecisionsModel, OpenAIDecisionsModel]


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ("typesafe/jev", "PROVIDER_API_KEY__TYPESAFE is missing"),
        ("ollama/x", "no decision models there"),
        ("claude-x", "no decision models there"),
        ("x", "unknown provider"),
    ],
)
def test_bad_specifications_name_the_variable(entry, message):
    with pytest.raises(ModuleConfigError, match=rf"^DECISION_MODEL_SPECIFICATION\[0\].*{message}"):
        check_specification([entry], KEYS, {}, decisions=True)


def test_settings_message_names_the_variable(monkeypatch):
    monkeypatch.setenv("DECISION_MODEL_SPECIFICATION", "gemini")
    with pytest.raises(ValueError, match="DECISION_MODEL_SPECIFICATION must be a JSON list"):
        AiSettings(_env_file=None)


def test_no_specification_means_no_model_and_no_job(settings):
    def runners():
        return [r.name for m in build(settings).modules for r in m.jobs()]

    settings.ai = AiSettings(_env_file=None, provider_api_key={"google": "k"})
    assert "map_ingredients" not in runners() and api.decision_model() is None
    settings.ai.decision_model_specification = ["gemini-decision-1"]
    assert "map_ingredients" in runners()
    assert api.decision_model() is api.decision_model() is not None


# Adapter


class Stub(GoogleDecisionsModel):
    """Answers each question with `pick(options)`, no network."""

    def __init__(self, pick, error=None):
        super().__init__("gemini-decision-1", provider=GoogleProvider(api_key="x"))
        self.pick, self.error, self.requests = pick, error, []

    async def decide(self, request, model_settings):
        self.requests.append(request)
        if self.error:
            raise self.error
        answers = {}
        for name, q in request.questions.items():
            key, p = self.pick(list(q.criteria))
            rest = (1 - p) / (len(q.criteria) - 1)
            shares = {k: p if k == key else rest for k in q.criteria}
            answers[name] = ChoiceAnswer(choice=key, confidence=p, probabilities=shares)
        return DecisionResponse(answers=answers, model_name="m")


def test_adapter_asks_everything_in_one_request():
    stub = Stub(lambda keys: ("carrot", 0.95) if "carrot" in keys else ("none", 0.8))
    model = PydanticDecisionModel(stub)
    questions = [Question("a?", {"carrot": "Möhre", "milk": "Milch"}), Question("b?", {"egg": "Ei"})]
    assert model.choose_many("t", "background", questions) == [Answer("carrot", 0.95), Answer(None, 0.8)]
    assert model.choose_many("t", "background", questions)[0].key == "carrot"  # the loop is reusable
    assert len(stub.requests) == 2 and model.choose_many("t", "b", []) == []


def test_adapter_falls_back_to_the_next_entry():
    broken = Stub(None, ModelHTTPError(503, "m"))
    model = PydanticDecisionModel(FallbackModel(broken, Stub(lambda keys: (keys[0], 0.95))))
    assert model.choose_many("t", "b", [Question("a?", {"egg": "Ei"})]) == [Answer("egg", 0.95)]


def test_a_question_has_a_limited_number_of_options():
    with pytest.raises(ValueError, match="254"):
        Question("?", {str(n): "x" for n in range(255)})
    with pytest.raises(ValueError, match="254"):
        Question("?", {})


@pytest.mark.parametrize("error", [None, ModelHTTPError(400, "m", "echo: Geheimzutat")])
def test_names_reach_neither_logs_nor_traces(error):
    exporter = TestExporter()
    configure_telemetry(
        SecretStr("t"), send_to_logfire=False, additional_span_processors=[SimpleSpanProcessor(exporter)]
    )
    model = PydanticDecisionModel(Stub(lambda keys: (keys[0], 0.95), error))
    try:
        with capture_logs() as logs:
            try:
                model.choose_many("ingredients.map", "b", [Question("Geheimzutat?", {"egg": "Geheimzutat"})])
            except DecisionFailed as e:
                assert error and e.__cause__ is None
    finally:
        Agent.instrument_all(False)
    dump = json.dumps(exporter.exported_spans_as_dict(), default=str)
    assert "ingredients.map" in dump and "Geheimzutat" not in dump + str(logs)


# Mapping


class FakeModel:
    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def choose_many(self, use_case, background, questions):
        self.calls.append(questions)
        return [self.answer(q) for q in questions]


FOODS = [Food(f"food_{n}", f"Essen {n}") for n in range(501)]


def test_every_part_is_asked_and_the_winners_meet_in_a_final():
    def answer(q):
        if len(q.options) == 2:
            return Answer("food_300", 0.97)
        return next((Answer(k, 0.5) for k in ("food_7", "food_300") if k in q.options), Answer(None, 0.9))

    model = FakeModel(answer)
    assert map_names(["Ding"], FOODS, model) == {"Ding": "food_300"}
    assert [len(q.options) for q in model.calls[0]] == [250, 250, 1]
    assert list(model.calls[1][0].options) == ["food_7", "food_300"]


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (Answer("food_7", 0.9), "food_7"),
        (Answer("food_7", 0.89), None),
        (Answer(None, 0.99), None),
        (Answer("invented", 0.99), None),
    ],
)
def test_only_a_likely_known_entry_counts(reply, expected):
    model = FakeModel(lambda q: reply if "food_7" in q.options else Answer(None, 1))
    assert map_names(["Ding"], FOODS, model) == {"Ding": expected}
    assert len(model.calls) == 1  # one winner needs no final


class Clock:
    t = datetime(2026, 1, 1, tzinfo=UTC)

    def now(self):
        return self.t


def test_runner_links_the_recipes_and_asks_each_name_once(tmp_path):
    w, _ = make_app(tmp_path)
    recipes, me, clock = w.container.get(RecipeService), uuid4(), Clock()
    lines = [IngredientInput(name=n) for n in ("Wurzelgemüse orange", "Krams", "Milch")]
    rid = recipes.create(RecipeDraft("Test", ingredients=lines), me)

    def answer(q):
        fits = "orange" in q.text and "carrot" in q.options
        return Answer("carrot", 0.95) if fits else Answer(None, 0.95)

    model, broken = FakeModel(answer), FakeModel(lambda q: (_ for _ in ()).throw(DecisionFailed()))
    current = [broken]
    job = MapIngredients(lambda: current[0], clock)

    assert not job.run_next()  # the provider failed: nothing stored
    current[0] = model
    assert not job.run_next() and not model.calls  # at most one pass a minute
    clock.t += timedelta(minutes=1)
    assert job.run_next()
    clock.t += timedelta(minutes=1)
    assert not job.run_next() and len(model.calls) == 1  # "no match" is an answer too
    assert "Milch" not in str([q.text for q in model.calls[0]])
    with recipes._uow() as u:
        linked = [bool(i.ingredient_id) for i in u.recipes.get(rid, me).version.content.ingredients]
    assert linked == [True, False, True]
