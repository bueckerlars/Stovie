import json
from uuid import uuid4

import pytest
from logfire.testing import TestExporter
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from pydantic import SecretStr
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.models.function import FunctionModel

from stovie.bootstrap.telemetry import configure_telemetry
from stovie.modules.ai.adapters.outbound.extractor import LlmTextExtractor
from stovie.modules.importing.api import ExtractionFailed
from test_ai_extractor import GOOD, Clock, answering


def test_spans_name_the_use_case_but_carry_no_content():
    exporter, user = TestExporter(), uuid4()
    configure_telemetry(
        SecretStr("t"), send_to_logfire=False, additional_span_processors=[SimpleSpanProcessor(exporter)]
    )
    try:
        LlmTextExtractor(answering(**GOOD), Clock()).extract("geheimes Familienrezept", user)
    finally:
        Agent.instrument_all(False)
    spans = exporter.exported_spans_as_dict()
    dump = json.dumps(spans, default=str)
    assert "import.text" in dump and str(user) in dump and len(spans) > 1
    assert "Familienrezept" not in dump and "200 g Mehl" not in dump
    ids = {s["context"]["trace_id"] for s in spans}
    assert len(ids) == 1  # the model call is a child of our span


def test_model_errors_do_not_leak_content():
    def fail(_, __):
        raise ModelHTTPError(400, "m", "echo: geheimes Familienrezept")

    exporter = TestExporter()
    configure_telemetry(
        SecretStr("t"), send_to_logfire=False, additional_span_processors=[SimpleSpanProcessor(exporter)]
    )
    try:
        with pytest.raises(ExtractionFailed):
            LlmTextExtractor(FunctionModel(fail), Clock()).extract("geheimes Familienrezept", uuid4())
    finally:
        Agent.instrument_all(False)
    assert "Familienrezept" not in json.dumps(exporter.exported_spans_as_dict(), default=str)
