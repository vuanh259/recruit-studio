"""Keep Gemini response schemas small; enforce bounds locally with Pydantic."""
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel

from src.services.security_controls import GuardedProvider


def response_schema(value):
    if isinstance(value, dict):
        return {key: response_schema(item) for key, item in value.items()
                if key not in {"minItems", "maxItems", "minLength", "maxLength"}}
    if isinstance(value, list):
        return [response_schema(item) for item in value]
    return value


class GeminiProvider(GuardedProvider):
    def with_structured_output(self, schema, *args, **kwargs):
        if not isinstance(schema, type) or not issubclass(schema, BaseModel):
            return super().with_structured_output(schema, *args, **kwargs)
        runnable = self._provider.with_structured_output(
            response_schema(schema.model_json_schema()), *args, **kwargs,
        )

        def validate(result):
            if kwargs.get("include_raw"):
                result = dict(result)
                if result.get("parsed") is not None:
                    try:
                        result["parsed"] = schema.model_validate(result["parsed"])
                    except ValueError as exc:
                        result.update(parsed=None, parsing_error=exc)
                return result
            return schema.model_validate(result)

        return GuardedProvider(runnable | RunnableLambda(validate))
