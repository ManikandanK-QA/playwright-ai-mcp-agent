from __future__ import annotations

import json
from pathlib import Path

from .config import ROOT
from .planner.schema import PlanError, Scenario, Step

REQUIREMENTS = ROOT / "scenarios" / "requirements.json"

TEMPLATES: dict[str, tuple[str, tuple[dict[str, str], ...]]] = {
    "LOGIN_001": (
        "A standard operator can sign in and reach the order ledger",
        (
            {"action": "navigate", "path": "/"},
            {"action": "fill", "selector": "data-test=username", "value": "demo"},
            {"action": "fill", "selector": "data-test=password", "value": "demo-pass"},
            {"action": "click", "selector": "data-test=login-submit"},
            {"action": "expect_text", "text": "OpsBoard dashboard"},
            {"action": "click", "selector": "data-test=orders-link"},
            {"action": "expect_text", "text": "Order ledger"},
        ),
    ),
    "LOGIN_002": (
        "An invalid password is rejected with a readable message",
        (
            {"action": "navigate", "path": "/"},
            {"action": "fill", "selector": "data-test=username", "value": "demo"},
            {"action": "fill", "selector": "data-test=password", "value": "wrong-password"},
            {"action": "click", "selector": "data-test=login-submit"},
            {"action": "expect_text", "text": "Invalid username or password"},
        ),
    ),
    "ORDERS_001": (
        "The order ledger can be filtered by shipped status",
        (
            {"action": "navigate", "path": "/"},
            {"action": "fill", "selector": "data-test=username", "value": "demo"},
            {"action": "fill", "selector": "data-test=password", "value": "demo-pass"},
            {"action": "click", "selector": "data-test=login-submit"},
            {"action": "click", "selector": "data-test=orders-link"},
            {"action": "expect_text", "text": "Order ledger"},
            {"action": "click", "selector": "data-test=apply-filter"},
            {"action": "expect_text", "text": "ORD-1001"},
        ),
    ),
}


class RequirementError(ValueError):
    pass


def list_requirements() -> tuple[str, ...]:
    return tuple(TEMPLATES)


def generate_scenario(requirement_id: str) -> Scenario:
    if requirement_id not in TEMPLATES:
        raise RequirementError(
            f"Unknown requirement {requirement_id!r}; allowed: {', '.join(list_requirements())}"
        )
    goal, raw_steps = TEMPLATES[requirement_id]
    return Scenario.model_validate(
        {
            "id": requirement_id.lower(),
            "goal": goal,
            "steps": [Step.model_validate(step) for step in raw_steps],
        }
    )


def load_requirement_catalogue() -> dict[str, object]:
    payload = json.loads(Path(REQUIREMENTS).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise PlanError("Requirement catalogue must be an object")
    return payload
