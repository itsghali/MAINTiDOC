"""TDD tests for P06 structured JSON logging and masking table."""
from __future__ import annotations

import io
import json
import logging

from maintidoc.observability import Config, Observer, span, use_observer
from maintidoc.structured_logging import (
    MASKING_TABLE,
    StructuredJsonFormatter,
    configure_structured_logging,
    sanitize_text,
    sanitize_value,
)


def test_masking_table_covers_required_categories():
    categories = {rule.category for rule in MASKING_TABLE}
    required = {
        "tokens",
        "cookies",
        "emails",
        "subjects",
        "approval_tokens",
        "question_text",
        "ticket_text",
        "document_content",
        "photo_bytes",
    }
    assert required <= categories


def test_structured_json_log_includes_request_id_and_trace_context(tmp_path):
    stream = io.StringIO()
    logger = logging.getLogger("maintidoc.test.structured.ctx")
    logger.handlers.clear()
    logger.propagate = False
    configure_structured_logging(logger, stream=stream, service="maintidoc-api", hmac_key="test-hmac-key")

    observer = Observer(Config(mode="local", directory=tmp_path))
    with use_observer(observer), span("request.documentary") as current:
        logger.info("request_completed", extra={"metadata": {"route": "documentary", "duration_ms": 123}})

    lines = [line for line in stream.getvalue().splitlines() if line.strip()]
    assert len(lines) == 1
    row = json.loads(lines[0])
    assert row["level"] == "INFO"
    assert row["service"] == "maintidoc-api"
    assert row["request_id"] == current.correlation_id
    assert row["trace_id"] == current.trace_id
    assert row["span_id"] == current.run_id
    assert row["event"] == "request_completed"
    assert row["metadata"]["route"] == "documentary"
    assert row["metadata"]["duration_ms"] == 123
    assert row["timestamp"].endswith("Z")


def test_no_secret_question_or_ticket_text_logged_at_info():
    stream = io.StringIO()
    logger = logging.getLogger("maintidoc.test.structured.masking")
    logger.handlers.clear()
    logger.propagate = False
    configure_structured_logging(logger, stream=stream, service="maintidoc-api", hmac_key="test-hmac-key-secret")

    jwt_canary = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyMTIzIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    bearer_canary = "Bearer super-secret-bearer-token-999"
    cookie_canary = "maintidoc_session=opaque-cookie-secret-abc123; HttpOnly"
    email_canary = "alice.technician@industrial-plant.example"
    subject_canary = "kc-subject-raw-alice-42"
    approval_canary = "appr-tok-secret-9876543210"
    password_canary = "P@ssw0rdSecret99!"
    question_canary = "Quelle est la tension du detecteur Searchline CANARY_Q?"
    ticket_title_canary = "Fuite capteur gaz zone B CANARY_TICKET_TITLE"
    ticket_desc_canary = "Remplacer joint torique suite alarme CANARY_TICKET_DESC"
    excerpt_canary = "Manual page 19 confidential schematic text CANARY_EXCERPT"

    logger.info(
        "auth check failed for %s with %s cookie=%s approval_token=%s password=%s",
        email_canary,
        bearer_canary,
        cookie_canary,
        approval_canary,
        password_canary,
        extra={
            "request_id": "req-1234",
            "metadata": {
                "token": jwt_canary,
                "access_token": bearer_canary,
                "cookie": cookie_canary,
                "set-cookie": cookie_canary,
                "email": email_canary,
                "subject": subject_canary,
                "approval_token": approval_canary,
                "password": password_canary,
                "question": question_canary,
                "title": ticket_title_canary,
                "description": ticket_desc_canary,
                "excerpt": excerpt_canary,
                "photo_bytes": b"\xff\xd8\xff\xe0CANARY_JPEG_BYTES",
                "nested": {
                    "ticket_description": ticket_desc_canary,
                    "user_message": question_canary,
                    "sub": subject_canary,
                },
                "safe_count": 3,
            },
        },
    )

    raw_output = stream.getvalue()
    row = json.loads(raw_output.strip())

    forbidden_canaries = [
        jwt_canary,
        "super-secret-bearer-token-999",
        "opaque-cookie-secret-abc123",
        email_canary,
        subject_canary,
        approval_canary,
        password_canary,
        question_canary,
        ticket_title_canary,
        ticket_desc_canary,
        excerpt_canary,
        "CANARY_JPEG_BYTES",
        "test-hmac-key-secret",
    ]
    for canary in forbidden_canaries:
        assert canary not in raw_output, f"Canary leaked in INFO log: {canary}"

    meta = row["metadata"]
    assert row["request_id"] == "req-1234"
    assert meta["safe_count"] == 3
    # Subject is pseudonymized deterministically (not raw, starts with sub_).
    assert meta["subject"].startswith("sub_")
    assert meta["subject"] == meta["nested"]["sub"]
    assert len(meta["subject"]) > 12
    assert meta["approval_token"] == "[REDACTED_APPROVAL_TOKEN]"
    assert meta["question"] == "[REDACTED_QUESTION]"
    assert meta["title"] == "[REDACTED_TICKET_TEXT]"
    assert meta["description"] == "[REDACTED_TICKET_TEXT]"
    assert meta["excerpt"] == "[REDACTED_CONTENT]"
    assert meta["photo_bytes"].startswith("[REDACTED_BINARY:")


def test_sanitize_helpers_are_idempotent_and_redact_inline_patterns():
    cleaned = sanitize_text(
        "Authorization: Bearer abcdef1234567890 Cookie: maintidoc_session=xyz987 mail=bob@corp.org approval_token=tok123"
    )
    assert "abcdef1234567890" not in cleaned
    assert "xyz987" not in cleaned
    assert "bob@corp.org" not in cleaned
    assert "tok123" not in cleaned
    assert sanitize_value({"api_key": "sk-secret-123", "ok": 42}) == {"api_key": "[REDACTED_TOKEN]", "ok": 42}
