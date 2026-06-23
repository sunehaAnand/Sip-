import json
from functools import cache
from pathlib import Path
from typing import Any

import httpx
import yaml

from app.core.config import settings

# foundation/ lives at the repo root, two levels above backend/.
_PROMPTS_DIR = Path(__file__).resolve().parents[3] / "foundation" / "f6-ai-service" / "prompts"


class PromptNotFoundError(Exception):
    pass


class AIResponseValidationError(Exception):
    pass


@cache
def load_prompt(prompt_id: str) -> dict[str, Any]:
    path = _PROMPTS_DIR / f"{prompt_id}.yaml"
    if not path.exists():
        raise PromptNotFoundError(f"No prompt definition found for {prompt_id} at {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _validate_against_schema(
    payload: dict[str, Any], schema: dict[str, Any], *, label: str
) -> None:
    required = schema.get("required", [])
    missing = [field for field in required if field not in payload]
    if missing:
        raise AIResponseValidationError(f"{label} missing required fields: {missing}")

    properties = schema.get("properties", {})
    for field, value in payload.items():
        spec = properties.get(field)
        if spec is None:
            continue
        enum = spec.get("enum")
        if enum is not None and value not in enum:
            raise AIResponseValidationError(
                f"{label} field '{field}' value {value!r} not in {enum}"
            )


async def ai_call(
    *,
    prompt_id: str,
    inputs: dict[str, Any],
    priority: str = "normal",
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """SIP's F6 AI Service Layer entry point.

    Every AI feature in this app must call through here rather than hitting an
    LLM provider directly (CLAUDE.md §6) so prompt versioning, schema
    validation, and (eventually) cost/budget enforcement live in one place.
    """
    prompt = load_prompt(prompt_id)
    _validate_against_schema(inputs, prompt["input_schema"], label=f"{prompt_id} input")

    request_body: dict[str, Any] = {
        "model": settings.ai_model,
        "max_tokens": settings.ai_max_tokens,
        "system": prompt["system_prompt"],
        "messages": [{"role": "user", "content": json.dumps(inputs)}],
    }
    if correlation_id:
        request_body["metadata"] = {"user_id": correlation_id}

    async with httpx.AsyncClient(base_url=settings.anthropic_base_url) as client:
        response = await client.post(
            "/v1/messages",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=request_body,
        )
        response.raise_for_status()
        body = response.json()

    text = body["content"][0]["text"]
    try:
        output = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIResponseValidationError(f"{prompt_id} returned non-JSON output: {text!r}") from exc

    _validate_against_schema(output, prompt["output_schema"], label=f"{prompt_id} output")
    return output
