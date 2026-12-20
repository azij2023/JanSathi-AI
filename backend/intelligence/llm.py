"""Provider adapter for asynchronous, strictly structured Groq inference."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
from time import perf_counter

from groq import (
    APIConnectionError,
    APIResponseValidationError,
    APITimeoutError,
    AsyncGroq,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    RateLimitError,
)

from backend import config
from backend.api.schemas import LanguageId
from backend.intelligence.extraction import normalize_explicit_facts
from backend.intelligence.prompts import build_system_prompt, build_user_prompt
from backend.intelligence.schemas import StructuredReply, strict_json_schema

logger = logging.getLogger("jansathi.llm")
_client: AsyncGroq | None = None
_client_key: str | None = None


class LLMServiceError(Exception):
    """Provider error with a safe internal category, never provider response text."""

    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


@dataclass(frozen=True)
class GenerationResult:
    analysis: StructuredReply
    model: str
    latency_ms: int
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None


def has_groq_credentials() -> bool:
    """Return only whether a key exists; never return or log the key itself."""

    return bool(config.GROQ_API_KEY)


def get_groq_client() -> AsyncGroq:
    global _client, _client_key
    key = config.GROQ_API_KEY
    if not key:
        raise LLMServiceError("not_configured")
    if _client is None or _client_key != key:
        _client = AsyncGroq(
            api_key=key,
            timeout=config.GROQ_TIMEOUT_SECONDS,
            max_retries=0,
        )
        _client_key = key
    return _client


async def close_groq_client() -> None:
    global _client, _client_key
    if _client is not None:
        await _client.close()
    _client = None
    _client_key = None


async def generate_reply(
    message: str,
    language: LanguageId,
    *,
    client: AsyncGroq | None = None,
) -> GenerationResult:
    """Run one strict-schema inference call with one transient transport retry."""

    client = client or get_groq_client()
    model = config.GROQ_MODEL
    started = perf_counter()
    response = None

    for attempt in range(2):
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": build_system_prompt(language)},
                    {"role": "user", "content": build_user_prompt(message)},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "jansathi_citizen_response",
                        "strict": True,
                        "schema": strict_json_schema(),
                    },
                },
                temperature=0.2,
                max_completion_tokens=config.GROQ_MAX_OUTPUT_TOKENS,
            )
            break
        except APITimeoutError:
            logger.warning("Groq request timed out")
            raise LLMServiceError("timeout") from None
        except (APIConnectionError, InternalServerError) as error:
            if attempt == 0:
                await asyncio.sleep(0.2)
                continue
            logger.warning("Groq transient request failed (type=%s)", type(error).__name__)
            raise LLMServiceError("unavailable") from None
        except AuthenticationError:
            logger.error("Groq authentication was rejected")
            raise LLMServiceError("authentication") from None
        except RateLimitError:
            logger.warning("Groq rate limit reached")
            raise LLMServiceError("rate_limit") from None
        except APIResponseValidationError:
            logger.error("Groq SDK response validation failed")
            raise LLMServiceError("invalid_output") from None
        except BadRequestError:
            logger.error("Groq rejected the configured model or structured request")
            raise LLMServiceError("provider_request") from None

    if response is None:
        raise LLMServiceError("unavailable")

    try:
        content = response.choices[0].message.content
        if not content:
            raise ValueError("empty structured response")
        analysis = StructuredReply.model_validate_json(content)
        if not analysis.citizen_response.strip() or len(analysis.citizen_response) > 700:
            raise ValueError("invalid citizen response length")
    except (IndexError, AttributeError, TypeError, ValueError):
        logger.error("Groq returned an unusable structured response")
        raise LLMServiceError("invalid_output") from None

    analysis = normalize_explicit_facts(message, analysis)
    usage = response.usage
    latency_ms = round((perf_counter() - started) * 1000)
    prompt_tokens = getattr(usage, "prompt_tokens", None) if usage else None
    completion_tokens = getattr(usage, "completion_tokens", None) if usage else None
    total_tokens = getattr(usage, "total_tokens", None) if usage else None
    logger.info(
        "Groq request completed model=%s latency_ms=%d prompt_tokens=%s completion_tokens=%s",
        model,
        latency_ms,
        prompt_tokens,
        completion_tokens,
    )
    return GenerationResult(
        analysis=analysis,
        model=model,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
    )
