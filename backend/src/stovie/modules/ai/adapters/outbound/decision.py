"""DecisionModel on a Pydantic AI agent: each question becomes a field of one structured output."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

import structlog
from opentelemetry import trace
from pydantic import BaseModel, Field, create_model
from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.output import Choices

from stovie.modules.ai.application.decisions import Answer, DecisionFailed, Question

log = structlog.get_logger()

TIMEOUT_S = 60


class PydanticDecisionModel:
    """For one thread (the worker's): the provider's HTTP client is bound to this object's event loop."""

    def __init__(self, model: Model) -> None:
        self._model = model
        self._loop = asyncio.new_event_loop()

    def choose_many(self, use_case: str, background: str, questions: Sequence[Question]) -> list[Answer]:
        if not questions:
            return []
        fields: dict[str, Any] = {
            f"q{n}": (Choices(dict(q.options)) | None, Field(description=q.text))
            for n, q in enumerate(questions)
        }
        output: type[BaseModel] = create_model("Answers", **fields)
        agent = Agent(self._model, output_type=output, retries=0)
        agent.instrument = False  # its spans always carry the output schema, and that holds the questions
        run = agent.run(background, model_settings={"timeout": TIMEOUT_S})
        with trace.get_tracer("stovie").start_as_current_span(
            "llm", attributes={"use_case": use_case}
        ) as span:
            try:
                result, error = self._loop.run_until_complete(asyncio.wait_for(run, TIMEOUT_S)), None
            except Exception as e:
                result, error = None, e
            if result is not None:
                span.set_attribute("gen_ai.response.model", result.response.model_name or "")
                span.set_attribute("gen_ai.usage.input_tokens", result.usage.input_tokens)
                span.set_attribute("gen_ai.usage.output_tokens", result.usage.output_tokens)
        if result is None:
            status = getattr(error, "status_code", None)
            log.warning("decision_failed", use_case=use_case, error=type(error).__name__, status=status)
            raise DecisionFailed from None  # the cause can quote the input
        probabilities = (result.response.provider_details or {}).get("probabilities", {})
        answers = []
        for n, question in enumerate(questions):
            key = getattr(result.output, f"q{n}")
            if key not in question.options:
                key = None
            answers.append(Answer(key, float(probabilities.get(f"q{n}", {}).get(key or "none", 0.0))))
        return answers
