from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .config import PROPOSALS

APPROVAL_SALT = "playwright-ai-mcp-agent/human-approval/v1"


class ApprovalError(RuntimeError):
    """Raised when a mutation is attempted without the matching human confirmation."""


def canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def approval_hash(payload: dict[str, Any]) -> str:
    material = f"{APPROVAL_SALT}\n{canonical_json(payload)}".encode()
    return hashlib.sha256(material).hexdigest()


def assert_approved(payload: dict[str, Any], supplied: str | None) -> None:
    if not supplied:
        raise ApprovalError("An approval hash is required; this operation is dry-run by default")
    if supplied.strip() != approval_hash(payload):
        raise ApprovalError("Approval hash does not match the proposal; nothing was changed")


def proposal_path(proposal_id: str) -> Path:
    if not proposal_id or not proposal_id.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Invalid proposal id")
    return PROPOSALS / f"{proposal_id}.json"
