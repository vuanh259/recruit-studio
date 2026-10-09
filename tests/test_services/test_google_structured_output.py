from unittest.mock import Mock

import pytest
from langchain_core.runnables import RunnableLambda
from pydantic import ValidationError

from src.models.cv import StructuredCV
from src.services.google_structured_output import GeminiProvider, response_schema


def test_provider_schema_keeps_types_without_large_length_bounds():
    original = StructuredCV.model_json_schema()
    reduced = response_schema(original)
    assert reduced["properties"]["skills"]["type"] == "array"
    assert "maxItems" not in reduced["properties"]["skills"]
    assert original["properties"]["skills"]["maxItems"] == 512


@pytest.mark.asyncio
async def test_google_structured_output_retains_pydantic_validation():
    raw = Mock()
    raw.with_structured_output.return_value = RunnableLambda(lambda _: {"skills": [{"name": "Python"}]})
    result = await GeminiProvider(raw).with_structured_output(StructuredCV).ainvoke("CV")
    assert isinstance(result, StructuredCV)
    assert result.skills[0].name == "Python"
    raw.with_structured_output.return_value = RunnableLambda(lambda _: {"skills": [{"name": "Python"}] * 513})
    with pytest.raises(ValidationError):
        await GeminiProvider(raw).with_structured_output(StructuredCV).ainvoke("CV")
