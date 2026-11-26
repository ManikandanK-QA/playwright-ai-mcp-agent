from __future__ import annotations

import json
from pathlib import Path

import pytest

from playwright_ai_mcp_agent import approval, proposals
from playwright_ai_mcp_agent.generator import generate_scenario
from playwright_ai_mcp_agent.planner.schema import PlanError
from playwright_ai_mcp_agent.proposals import Proposal, load_proposal


@pytest.mark.security
def test_tampered_proposal_is_rejected(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(approval, "PROPOSALS", tmp_path)
    monkeypatch.setattr(proposals, "PROPOSALS", tmp_path)

    proposal = Proposal.create(generate_scenario("LOGIN_001"), "curated:test")
    path = proposal.save()
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["scenario"]["steps"][0]["path"] = "/escape"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(PlanError, match="hash mismatch"):
        load_proposal(proposal.id)
