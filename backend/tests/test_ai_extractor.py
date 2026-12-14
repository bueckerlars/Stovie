from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import FunctionModel

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import AiSettings
from stovie.modules.ai.adapters.outbound.extractor import CALLS_PER_HOUR, MAX_TEXT_CHARS, LlmExtractor
from stovie.modules.ai.module import LazyExtractor
from stovie.modules.importing.api import ExtractionFailed, ImportService, NoRecipeFound, NoVisionModel
from stovie.platform.kernel.errors import RateLimitedError, ValidationFailed


class Clock:
    t = datetime(2026, 1, 1, tzinfo=UTC)

    def now(self):
        return self.t


NO_NUMBERS = {"servings": 0, "prep_min": 0, "cook_min": 0}


def answering(**output):
    output = NO_NUMBERS | output

    def reply(_, info):
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, output)])

    return FunctionModel(reply)


GOOD = {
    "is_recipe": True,
    "title": "T" * 300,
    "servings": -1,
    "prep_min": 5,
    "cook_min": 0,
    "ingredients": [{"name": " Mehl ", "quantity": 200.0, "unit": "g"}, {"name": " "}],
}


def test_maps_and_clamps_the_answer():
    x = LlmExtractor(answering(**GOOD), Clock())
    for _ in range(2):  # the shared event loop survives repeated calls
        draft = x.extract("text", uuid4(), [])
    assert len(draft.title) == 200 and draft.servings is None
    assert [(i.raw_text, i.name, i.quantity) for i in draft.ingredients] == [("200 g Mehl", "Mehl", 200)]


@pytest.mark.parametrize(
    "output", [{"is_recipe": False, "title": ""}, {"is_recipe": True, "title": "ohne Zutaten"}]
)
def test_no_recipe(output):
    with pytest.raises(NoRecipeFound):
        LlmExtractor(answering(**output), Clock()).extract("text", uuid4(), [])


def test_model_error_is_reported_without_details():
    def fail(_, __):
        raise ModelHTTPError(500, "m", "secret input")

    with pytest.raises(ExtractionFailed) as e:
        LlmExtractor(FunctionModel(fail), Clock()).extract("text", uuid4(), [])
    assert "secret" not in e.value.detail


def test_limits():
    clock, user = Clock(), uuid4()
    x = LlmExtractor(answering(**GOOD), clock)
    with pytest.raises(ValidationFailed):
        x.extract("a" * (MAX_TEXT_CHARS + 1), user, [])
    for _ in range(CALLS_PER_HOUR):
        x.extract("text", user, [])
    with pytest.raises(RateLimitedError):
        x.extract("text", user, [])
    x.extract("text", uuid4(), [])  # other users are not affected
    clock.t += timedelta(hours=1)
    x.extract("text", user, [])


def test_wired_into_importing_only_with_a_model(settings):
    settings.ai = AiSettings(_env_file=None)
    assert build(settings).container.get(ImportService).model_extractor is None
    settings.ai = AiSettings(_env_file=None, model_specification=["gpt-x"], provider_api_key={"openai": "k"})
    lazy = build(settings).container.get(ImportService).model_extractor
    assert isinstance(lazy, LazyExtractor) and isinstance(lazy.get(), LlmExtractor)


def test_images_are_read_first_and_then_written():
    seen = []

    def reply(messages, info):
        seen.append(messages[0].parts[-1].content)
        source = {"is_recipe": True, "text": "200 g Mehl"}
        return ModelResponse(
            parts=[ToolCallPart(info.output_tools[0].name, source if len(seen) == 1 else GOOD)]
        )

    vision = FunctionModel(reply)
    LlmExtractor(answering(**GOOD), Clock(), vision).extract_images([b"a", b"b"], uuid4(), ["Suppe"])
    images, written = seen
    assert [(c.data, c.media_type) for c in images] == [(b"a", "image/webp"), (b"b", "image/webp")]
    assert written == [*images, "200 g Mehl", "Existing tags: Suppe"]


def test_images_without_a_recipe_stop_after_reading():
    model = answering(is_recipe=False, text="")
    with pytest.raises(NoRecipeFound):
        LlmExtractor(model, Clock(), model).extract_images([b"a"], uuid4(), [])


def test_images_need_a_vision_model():
    with pytest.raises(NoVisionModel):
        LlmExtractor(answering(**GOOD), Clock()).extract_images([b"a"], uuid4(), [])
