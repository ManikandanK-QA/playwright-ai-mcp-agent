from __future__ import annotations

from playwright_ai_mcp_agent.reporting.redaction import Redactor


def test_pattern_secrets_are_redacted() -> None:
    redactor = Redactor()
    text = "key=sk-abcdefgh1234 Authorization: Bearer tokenabc123 password: hunter2"
    result = redactor.redact(text)
    assert "sk-abcdefgh1234" not in result
    assert "Bearer tokenabc123" not in result
    assert "hunter2" not in result
    assert result.count("[REDACTED]") == 3


def test_environment_secrets_are_redacted_exactly() -> None:
    redactor = Redactor(extra_secrets=("super-secret-value",))
    result = redactor.redact("url https://api?token=super-secret-value done")
    assert "super-secret-value" not in result
    assert "[REDACTED]" in result


def test_plain_text_is_unchanged() -> None:
    text = "AssertionError: expected 'Order ledger' to be visible"
    assert Redactor().redact(text) == text
