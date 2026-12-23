"""Structured single-line JSON logging with request_id and deterministic masking.

DERIVED / MANDATORY (SEC-001, SEC-011, FROM PDF §9, P.6).
Ensures no secret, token, cookie, email, raw subject, approval token, question
text, ticket text, document excerpt, or photo bytes are emitted in logs.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import logging
import re
import sys
from typing import Any, TextIO

from maintidoc.observability import ACTIVE, correlation_id, pseudonymize_subject


@dataclass(frozen=True)
class MaskingRule:
    category: str
    fields: tuple[str, ...]
    replacement: str
    description: str


MASKING_TABLE: tuple[MaskingRule, ...] = (
    MaskingRule(
        category="tokens",
        fields=(
            "token", "access_token", "refresh_token", "id_token", "session_token",
            "jwt", "authorization", "api_key", "client_secret", "password",
            "passwd", "secret", "private_key", "hmac_key", "encryption_key",
        ),
        replacement="[REDACTED_TOKEN]",
        description="JWTs, Bearer tokens, OAuth tokens, passwords, API keys and private keys.",
    ),
    MaskingRule(
        category="cookies",
        fields=("cookie", "cookies", "set_cookie", "session_cookie"),
        replacement="[REDACTED_COOKIE]",
        description="HTTP Cookie and Set-Cookie headers and opaque session cookies.",
    ),
    MaskingRule(
        category="emails",
        fields=("email", "mail", "user_email", "contact_email"),
        replacement="[REDACTED_EMAIL]",
        description="Personal or corporate email addresses.",
    ),
    MaskingRule(
        category="subjects",
        fields=("subject", "sub", "user_id", "username", "owner", "actor_raw"),
        replacement="sub_<hmac_sha256_16>|[REDACTED_SUBJECT]",
        description="User identity subjects replaced by deterministic HMAC-SHA256 pseudonym.",
    ),
    MaskingRule(
        category="approval_tokens",
        fields=("approval_token", "approval_tok"),
        replacement="[REDACTED_APPROVAL_TOKEN]",
        description="Server-side MCP ticket approval tokens (ADR-034).",
    ),
    MaskingRule(
        category="question_text",
        fields=("question", "query", "prompt", "user_message", "conversation_context", "raw_question"),
        replacement="[REDACTED_QUESTION]",
        description="Operator free-text questions and conversational context.",
    ),
    MaskingRule(
        category="ticket_text",
        fields=("title", "description", "ticket_title", "ticket_description", "ticket_body", "draft_text", "ticket_payload"),
        replacement="[REDACTED_TICKET_TEXT]",
        description="Ticket draft or created ticket title and description content.",
    ),
    MaskingRule(
        category="document_content",
        fields=("excerpt", "chunk_text", "evidence_text", "raw_text", "ocr_text", "answer_text", "body", "payload", "manual_text", "quote", "statement"),
        replacement="[REDACTED_CONTENT]",
        description="Technical manual passages, OCR text, quotes, and generated answer text.",
    ),
    MaskingRule(
        category="photo_bytes",
        fields=("photo_bytes", "image_bytes", "raw_image", "photo_data"),
        replacement="[REDACTED_BINARY:<bytes>B]",
        description="Raw binary field photographs or rendered manual pages.",
    ),
)

_FIELD_REPLACEMENT: dict[str, tuple[str, str]] = {}
for _rule in MASKING_TABLE:
    for _field in _rule.fields:
        _FIELD_REPLACEMENT[_field] = (_rule.category, _rule.replacement)

_RE_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{8,}\b")
_RE_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{6,}")
_RE_APPROVAL_KV = re.compile(r"(?i)\b(approval_token)\s*[:=]\s*[^\s,;\"'&}]+")
_RE_COOKIE_KV = re.compile(r"(?i)\b(set-cookie|cookie|maintidoc_session|session_id)\s*[:=]\s*[^\r\n;\"'}]+")
_RE_SECRET_KV = re.compile(
    r"(?i)\b(access_token|refresh_token|id_token|session_token|api_key|client_secret|password|passwd|secret|private_key)\s*[:=]\s*[^\s,;\"'&}]+"
)
_RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_RE_SUBJECT_KV = re.compile(r"(?i)\b(subject|sub)\s*[:=]\s*[^\s,;\"'&}]+")

_MAX_DEPTH = 6
_MAX_ITEMS = 64
_MAX_STRING = 512


def _normalize_key(key: str) -> str:
    return key.strip().lower().replace("-", "_")


def _mask_subject(value: Any, hmac_key: str | bytes | None) -> str:
    if not isinstance(value, str) or not value:
        return "[REDACTED_SUBJECT]"
    if hmac_key:
        try:
            digest = pseudonymize_subject(value, hmac_key)
            return f"sub_{digest[:16]}"
        except ValueError:
            return "[REDACTED_SUBJECT]"
    return "[REDACTED_SUBJECT]"


def sanitize_text(text: str, *, hmac_key: str | bytes | None = None) -> str:
    if not isinstance(text, str):
        return "[REDACTED_CONTENT]"
    out = _RE_JWT.sub("[REDACTED_TOKEN]", text)
    out = _RE_BEARER.sub("Bearer [REDACTED_TOKEN]", out)
    out = _RE_APPROVAL_KV.sub(r"\1=[REDACTED_APPROVAL_TOKEN]", out)
    out = _RE_COOKIE_KV.sub(r"\1=[REDACTED_COOKIE]", out)
    out = _RE_SECRET_KV.sub(r"\1=[REDACTED_TOKEN]", out)
    out = _RE_EMAIL.sub("[REDACTED_EMAIL]", out)
    out = _RE_SUBJECT_KV.sub(r"\1=[REDACTED_SUBJECT]", out)
    if len(out) > _MAX_STRING:
        out = out[:_MAX_STRING] + "...[TRUNCATED]"
    return out


def sanitize_value(
    value: Any,
    *,
    key: str | None = None,
    hmac_key: str | bytes | None = None,
    depth: int = 0,
) -> Any:
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"[REDACTED_BINARY:{len(value)}B]"

    if key is not None:
        norm = _normalize_key(key)
        entry = _FIELD_REPLACEMENT.get(norm)
        if entry is not None:
            category, replacement = entry
            if category == "subjects":
                return _mask_subject(value, hmac_key)
            if category == "photo_bytes":
                return "[REDACTED_BINARY:0B]"
            return replacement

    if depth >= _MAX_DEPTH:
        return "[TRUNCATED_DEPTH]"

    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for idx, (k, v) in enumerate(value.items()):
            if idx >= _MAX_ITEMS:
                result["_truncated"] = True
                break
            sk = str(k)
            result[sk] = sanitize_value(v, key=sk, hmac_key=hmac_key, depth=depth + 1)
        return result

    if isinstance(value, (list, tuple, set)):
        items = list(value)[:_MAX_ITEMS]
        return [sanitize_value(item, hmac_key=hmac_key, depth=depth + 1) for item in items]

    if isinstance(value, str):
        return sanitize_text(value, hmac_key=hmac_key)

    if isinstance(value, (int, float, bool)) or value is None:
        return value

    return sanitize_text(str(value), hmac_key=hmac_key)


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line masked JSON with request_id."""

    def __init__(self, *, service: str = "maintidoc", hmac_key: str | bytes | None = None) -> None:
        super().__init__()
        self.service = service
        self._hmac_key = hmac_key

    def format(self, record: logging.LogRecord) -> str:
        active = ACTIVE.get()
        req_id = getattr(record, "request_id", None) or correlation_id() or "none"
        raw_msg = record.getMessage()
        event = sanitize_text(raw_msg, hmac_key=self._hmac_key)

        raw_meta = getattr(record, "metadata", None)
        metadata: dict[str, Any] = {}
        if isinstance(raw_meta, dict):
            metadata = sanitize_value(raw_meta, hmac_key=self._hmac_key)

        # Also capture any safe extra fields not part of standard LogRecord attributes.
        if record.exc_info and record.exc_info[0] is not None:
            metadata["error_class"] = record.exc_info[0].__name__

        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "level": record.levelname,
            "service": self.service,
            "logger": record.name,
            "request_id": sanitize_text(str(req_id), hmac_key=self._hmac_key),
            "trace_id": active.trace_id if active is not None else None,
            "span_id": active.run_id if active is not None else None,
            "event": event,
            "metadata": metadata,
        }
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_structured_logging(
    logger: logging.Logger | None = None,
    *,
    stream: TextIO | None = None,
    level: int = logging.INFO,
    service: str = "maintidoc",
    hmac_key: str | bytes | None = None,
) -> logging.Logger:
    target = logger or logging.getLogger("maintidoc")
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(StructuredJsonFormatter(service=service, hmac_key=hmac_key))
    target.setLevel(level)
    target.addHandler(handler)
    return target
