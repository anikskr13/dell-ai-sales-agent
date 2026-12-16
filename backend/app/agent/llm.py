import json
import time
from decimal import Decimal

from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    Groq,
    RateLimitError,
)
from pydantic import ValidationError

from ..config import settings

RATES = {
    "openai/gpt-oss-120b": ("0.33", "0.71"),
    "openai/gpt-oss-20b": ("0.17", "0.36"),
}


class ProviderFailure(Exception):
    pass


def meter():
    return {"model": settings.llm_model, "tokens_in": 0, "tokens_out": 0}


def cost(usage):
    rates = RATES.get(usage["model"])
    if rates:
        return (
            Decimal(rates[0]) * usage["tokens_in"]
            + Decimal(rates[1]) * usage["tokens_out"]
        ) / 1000000


def response_format(schema):
    if settings.llm_model not in RATES:
        return {"type": "json_object"}
    spec = schema.model_json_schema()
    # Groq's constrained decoder needs every field present, including nullable fields.
    for obj in [spec, *spec.get("$defs", {}).values()]:
        obj["additionalProperties"] = False
        obj["required"] = list(obj["properties"])
        for field in obj["properties"].values():
            field.pop("default", None)
    return {
        "type": "json_schema",
        "json_schema": {"name": schema.__name__, "strict": True, "schema": spec},
    }


def complete(prompt, data, schema, usage):
    if not settings.groq_api_key:
        raise ProviderFailure("configuration")
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps(data, default=str)},
    ]
    with Groq(api_key=settings.groq_api_key, timeout=15, max_retries=0) as client:
        for attempt in range(2):
            try:
                result = client.chat.completions.create(
                    model=settings.llm_model,
                    messages=messages,
                    temperature=0,
                    max_completion_tokens=1500,
                    response_format=response_format(schema),
                    extra_body={"reasoning_effort": "low"},
                )
                usage["model"] = result.model
                usage["tokens_in"] += result.usage.prompt_tokens
                usage["tokens_out"] += result.usage.completion_tokens
                return schema.model_validate_json(
                    result.choices[0].message.content or ""
                )
            except ValidationError:
                error = "invalid_output"
                messages.append(
                    {
                        "role": "user",
                        "content": "Repair the JSON to match: "
                        + json.dumps(schema.model_json_schema()),
                    }
                )
            except APITimeoutError:
                error = "timeout"
            except APIConnectionError:
                error = "connection"
            except RateLimitError:
                error = "rate_limit"
            except APIStatusError as exc:
                error = "provider_" + str(exc.status_code)
                if exc.status_code in (401, 403, 404):
                    break
            if not attempt:
                time.sleep(0.6)
    raise ProviderFailure(error)
