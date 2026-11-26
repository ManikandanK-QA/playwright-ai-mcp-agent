from __future__ import annotations

import pytest

from playwright_ai_mcp_agent.approval import (
    ApprovalError,
    approval_hash,
    assert_approved,
    canonical_json,
    proposal_path,
)

PAYLOAD = {"id": "login-001", "source": "test", "generated_at": "2026-01-01T00:00:00Z"}


def test_hash_is_stable_and_order_independent() -> None:
    first = approval_hash(PAYLOAD)
    reordered = approval_hash(
        {"generated_at": PAYLOAD["generated_at"], "source": "test", "id": "login-001"}
    )
    assert first == reordered
    assert len(first) == 64


def test_canonical_json_is_compact_and_sorted() -> None:
    assert canonical_json({"b": 1, "a": 2}) == '{"a":2,"b":1}'


def test_missing_and_wrong_hashes_are_rejected() -> None:
    with pytest.raises(ApprovalError):
        assert_approved(PAYLOAD, None)
    with pytest.raises(ApprovalError):
        assert_approved(PAYLOAD, "0" * 64)


def test_matching_hash_is_accepted() -> None:
    assert_approved(PAYLOAD, approval_hash(PAYLOAD))


def test_proposal_path_rejects_traversal() -> None:
    with pytest.raises(ValueError):
        proposal_path("../secret")
