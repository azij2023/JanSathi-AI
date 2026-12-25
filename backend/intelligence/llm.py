"""Provider adapter for asynchronous, strictly structured Groq inference."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
import logging
import re
from time import perf_counter

import httpx
from groq import (
    APIConnectionError,
    APIResponseValidationError,
    APITimeoutError,
    APIStatusError,
    AsyncGroq,
    AuthenticationError,
    InternalServerError,
    RateLimitError,
)

from backend import config
from backend.api.schemas import LanguageId
from backend.intelligence.semantics import Percentage
from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.fact_merger import MergedFacts, merge_facts, values_from_merged
from backend.intelligence.prompts import build_system_prompt, build_user_prompt
from backend.intelligence.response_templates import ResponseDecision, build_response_decision
from backend.intelligence.schemas import ProviderSemanticReply, StructuredReply, strict_json_schema

logger = logging.getLogger("jansathi.llm")
_client: AsyncGroq | None = None
_client_key: str | None = None


class LLMServiceError(Exception):
    """Provider error with a safe internal category, never provider response text."""

    def __init__(self, kind: str, diagnostic: dict[str, object] | None = None) -> None:
        super().__init__(kind)
        self.kind = kind
        self.diagnostic = diagnostic


def _safe_diagnostic_identifier(
    value: object,
    *,
    max_length: int = 80,
    sensitive_values: tuple[str, ...] = (),
) -> str | None:
    """Keep provider metadata only when it is a short identifier, never free text."""

    if not isinstance(value, str):
        return None
    candidate = value.strip()
    if not candidate or len(candidate) > max_length:
        return None
    if not re.fullmatch(r"[A-Za-z0-9_.:-]+", candidate):
        return None
    if re.search(r"(?:gsk_|sk-)[A-Za-z0-9_-]{12,}", candidate, flags=re.IGNORECASE):
        return None
    candidate_folded = candidate.casefold()
    if any(
        sensitive and (
            sensitive.casefold() in candidate_folded
            or (len(candidate) >= 5 and candidate_folded in sensitive.casefold())
        )
        for sensitive in sensitive_values
    ):
        return None
    return candidate


def safe_provider_diagnostic(
    error: APIStatusError,
    *,
    sensitive_values: tuple[str, ...] = (),
) -> dict[str, object]:
    """Extract bounded provider metadata without retaining messages or request data."""

    body = error.body
    provider_error: Mapping[str, object] = {}
    if isinstance(body, Mapping):
        nested = body.get("error")
        provider_error = nested if isinstance(nested, Mapping) else body

    status = error.status_code if isinstance(error.status_code, int) else None
    error_type = _safe_diagnostic_identifier(
        provider_error.get("type"), sensitive_values=sensitive_values
    )
    error_code = _safe_diagnostic_identifier(
        provider_error.get("code"), sensitive_values=sensitive_values
    )
    parameter = _safe_diagnostic_identifier(
        provider_error.get("param") or provider_error.get("parameter"),
        sensitive_values=sensitive_values,
    )
    request_id = None
    for header_name in ("x-request-id", "x-groq-request-id", "request-id"):
        request_id = _safe_diagnostic_identifier(
            error.response.headers.get(header_name),
            max_length=128,
            sensitive_values=sensitive_values,
        )
        if request_id:
            break

    if status == 400:
        if parameter and ("schema" in parameter.casefold() or "response_format" in parameter.casefold()):
            explanation = "The provider rejected the structured response schema or its configuration."
        elif parameter:
            explanation = f"The provider rejected request parameter '{parameter}'."
        elif error_code == "json_validate_failed":
            explanation = "The provider reported JSON/schema validation failure; no safe schema path was available."
        elif error_code and "model" in error_code.casefold():
            explanation = "The provider rejected the selected model or its availability for this request."
        else:
            explanation = "The provider rejected the request syntax or parameter configuration."
    elif status in {401, 403}:
        explanation = "The provider rejected authentication or model permissions."
    elif status == 429:
        explanation = "The provider rate limit was reached."
    elif status is not None and status >= 500:
        explanation = "The provider could not complete the request because of a server-side failure."
    else:
        explanation = "The provider rejected the request."

    return {
        "http_status": status,
        "provider_error_type": error_type,
        "provider_error_code": error_code,
        "invalid_parameter": parameter,
        "explanation": explanation[:240],
        "request_id": request_id,
    }


@dataclass(frozen=True)
class GenerationResult:
    analysis: StructuredReply
    response_decision: ResponseDecision
    model: str | None
    latency_ms: int
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    is_mock: bool
    current_stage: str
    provider_error_kind: str | None = None
    conflict_fields: tuple[str, ...] = ()
    percentages: tuple[Percentage, ...] = ()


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
            base_url="https://api.groq.com",
            http_client=httpx.AsyncClient(trust_env=False, follow_redirects=False),
            timeout=min(20, config.GROQ_TIMEOUT_SECONDS),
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
    retry_transient: bool = True,
    allow_provider: bool = True,
) -> GenerationResult:
    """Run rules first, use Groq only for ambiguous intent, then merge evidence."""

    deterministic = extract_deterministic_facts(message)
    semantic_intent = None
    provider_used = False
    provider_error_kind = None
    model: str | None = None
    latency_ms = 0
    prompt_tokens = completion_tokens = total_tokens = None

    should_query_provider = (
        deterministic.intent_decision.intent == "unknown"
        and not deterministic.conflicts
    )
    if allow_provider and should_query_provider and (client is not None or has_groq_credentials()):
        try:
            inferred = await _infer_semantics(
                message,
                language,
                client=client,
                retry_transient=retry_transient,
            )
            semantic_intent = inferred[0].intent
            # Unknown input cannot justify a correction, official outcome or
            # specific pathway from the semantic classifier alone.
            if semantic_intent in {"correct_information", "official_approval_request", "education_financial_assistance"}:
                semantic_intent = "clarification"
            latency_ms = inferred[1]
            usage = inferred[2]
            prompt_tokens = getattr(usage, "prompt_tokens", None) if usage else None
            completion_tokens = getattr(usage, "completion_tokens", None) if usage else None
            total_tokens = getattr(usage, "total_tokens", None) if usage else None
            provider_used = True
            model = config.GROQ_MODEL
        except LLMServiceError as error:
            # The deterministic result remains explicit; no AI success is implied.
            provider_error_kind = error.kind
            logger.warning("Groq semantic inference unavailable; deterministic fallback used (kind=%s)", error.kind)

    merged = merge_facts(deterministic, semantic_intent)
    stage = "conversation" if provider_used else "deterministic_fallback" if provider_error_kind else "deterministic"
    processing_route = "groq_semantic_intent" if provider_used else stage
    analysis, response_decision = _to_structured_reply(merged, language, processing_route)
    return GenerationResult(
        analysis=analysis,
        response_decision=response_decision,
        model=model,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        is_mock=not provider_used,
        current_stage=stage,
        provider_error_kind=provider_error_kind,
        conflict_fields=tuple(merged.conflicts),
        percentages=deterministic.percentages,
    )


async def _infer_semantics(
    message: str,
    language: LanguageId,
    *,
    client: AsyncGroq | None,
    retry_transient: bool,
) -> tuple[ProviderSemanticReply, int, object | None]:
    # Legacy classifier remains available to explicit library clients only.
    # HTTP callers must use the separately authorized citizen experiment.
    if client is None:
        raise LLMServiceError("not_configured")
    started = perf_counter()
    response = None
    attempts = 2 if retry_transient else 1
    for attempt in range(attempts):
        try:
            request_parameters: dict[str, object] = {
                "model": config.GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": build_system_prompt(language)},
                    {"role": "user", "content": build_user_prompt(message)},
                ],
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "jansathi_semantic_intent",
                        "strict": True,
                        "schema": strict_json_schema(),
                    },
                },
                "max_completion_tokens": config.GROQ_MAX_COMPLETION_TOKENS,
            }
            if config.GROQ_REASONING_EFFORT and "gpt-oss" in config.GROQ_MODEL.casefold():
                request_parameters["reasoning_effort"] = config.GROQ_REASONING_EFFORT
            response = await client.chat.completions.create(
                **request_parameters,  # type: ignore[arg-type]
            )
            break
        except APITimeoutError:
            logger.warning("Groq semantic request timed out")
            raise LLMServiceError("timeout") from None
        except (APIConnectionError, InternalServerError) as error:
            if attempt + 1 < attempts:
                await asyncio.sleep(0.2)
                continue
            logger.warning("Groq transient semantic request failed (type=%s)", type(error).__name__)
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
        except APIStatusError as error:
            diagnostic = safe_provider_diagnostic(
                error,
                sensitive_values=(
                    message,
                    build_system_prompt(language),
                    build_user_prompt(message),
                    config.GROQ_API_KEY or "",
                ),
            )
            status = diagnostic["http_status"]
            kind = (
                "rate_limit" if status == 429
                else "authentication" if status in {401, 403}
                else "unavailable" if isinstance(status, int) and status >= 500
                else "provider_request"
            )
            logger.error(
                "Groq API status error http_status=%s provider_type=%s provider_code=%s parameter=%s request_id=%s",
                diagnostic["http_status"], diagnostic["provider_error_type"],
                diagnostic["provider_error_code"], diagnostic["invalid_parameter"],
                diagnostic["request_id"],
            )
            raise LLMServiceError(kind, diagnostic=diagnostic) from None

    if response is None:
        raise LLMServiceError("unavailable")
    try:
        content = response.choices[0].message.content
        if not content:
            raise ValueError("empty structured response")
        semantic = ProviderSemanticReply.model_validate_json(content)
    except (IndexError, AttributeError, TypeError, ValueError):
        logger.error("Groq returned unusable semantic output")
        raise LLMServiceError("invalid_output") from None
    usage = response.usage
    latency_ms = round((perf_counter() - started) * 1000)
    logger.info("Groq semantic request completed model=%s latency_ms=%d", config.GROQ_MODEL, latency_ms)
    return semantic, latency_ms, usage


def _to_structured_reply(
    merged: MergedFacts,
    language: LanguageId,
    processing_route: str,
) -> tuple[StructuredReply, ResponseDecision]:
    values = values_from_merged(merged)
    decision = build_response_decision(merged, language, processing_route)
    payload: dict[str, object] = {
        "intent": values.get("intent", "unknown"),
        "detected_language": values.get("detected_language", language),
        "requested_service": values.get("requested_service"),
        "beneficiary": values.get("beneficiary"),
        "education_level": values.get("education_level"),
        **{k: values.get(k) for k in ("education_stage", "academic_year", "semester", "course",
                                    "student_status", "previous_exam_level", "previous_class",
                                    "intended_education_level", "age", "cgpa")},
        "completed_education_level": (values.get("completed_education_level")
            if "completed_education_level" in values and not merged.fields["completed_education_level"].requires_confirmation
            else None),
        "marks_percentage": values.get("marks_percentage"),
        "income_amount": values.get("income_amount"),
        "income_period": values.get("income_period"),
        "income_owner": values.get("income_owner"),
        "income_approximate": values.get("income_approximate"),
        "available_documents": values.get("available_documents", []),
        "missing_documents": values.get("missing_documents", []),
        "document_states": values.get("document_states", {}),
        "correction_detected": values.get("correction_detected", False),
        "corrected_field": values.get("corrected_field"),
        "previous_value": values.get("previous_value"),
        "corrected_value": values.get("corrected_value"),
        "clarification_required": decision.clarification_required,
        "clarification_question": decision.clarification_question,
        "citizen_response": decision.response,
    }
    return StructuredReply.model_validate(payload), decision
