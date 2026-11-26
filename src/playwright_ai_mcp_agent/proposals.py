from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .approval import approval_hash, proposal_path
from .config import APPROVED, PROPOSALS
from .planner.schema import PlanError, Scenario, parse_scenario


@dataclass(frozen=True)
class Proposal:
    id: str
    source: str
    scenario: Scenario
    generated_at: str
    hash: str

    @classmethod
    def create(cls, scenario: Scenario, source: str) -> Proposal:
        generated_at = datetime.now(UTC).isoformat(timespec="seconds")
        base = {
            "id": scenario.id,
            "source": source,
            "scenario": scenario.model_dump(mode="json"),
            "generated_at": generated_at,
        }
        return cls(
            id=scenario.id,
            source=source,
            scenario=scenario,
            generated_at=generated_at,
            hash=approval_hash(base),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "scenario": self.scenario.model_dump(mode="json"),
            "generated_at": self.generated_at,
            "approval_hash": self.hash,
        }

    def save(self) -> Path:
        PROPOSALS.mkdir(parents=True, exist_ok=True)
        target = proposal_path(self.id)
        target.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return target


def load_proposal(proposal_id: str) -> tuple[dict[str, Any], Proposal]:
    path = proposal_path(proposal_id)
    if not path.exists():
        raise FileNotFoundError(f"Unknown proposal: {proposal_id}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    try:
        scenario = parse_scenario(payload["scenario"])
    except KeyError as exc:
        raise PlanError("Proposal is missing its scenario") from exc
    supplied_hash = payload.get("approval_hash")
    expected_base = {
        "id": payload.get("id"),
        "source": payload.get("source"),
        "scenario": scenario.model_dump(mode="json"),
        "generated_at": payload.get("generated_at"),
    }
    if supplied_hash != approval_hash(expected_base):
        raise PlanError("Proposal was modified after generation; hash mismatch")
    return expected_base, Proposal(
        id=str(payload.get("id")),
        source=str(payload.get("source")),
        scenario=scenario,
        generated_at=str(payload.get("generated_at")),
        hash=str(supplied_hash),
    )


def promote(proposal_id: str, supplied_hash: str | None) -> Path:
    from .approval import assert_approved

    base, proposal = load_proposal(proposal_id)
    assert_approved(base, supplied_hash)
    APPROVED.mkdir(parents=True, exist_ok=True)
    target = APPROVED / f"{proposal.id}.json"
    target.write_text(
        json.dumps(
            {
                "id": proposal.id,
                "source": proposal.source,
                "scenario": proposal.scenario.model_dump(mode="json"),
                "approved_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "approval_hash": proposal.hash,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return target
