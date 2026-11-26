from __future__ import annotations

import pytest

from playwright_ai_mcp_agent.planner.schema import PlanError, parse_scenario

VALID = {
    "id": "login-happy-path",
    "goal": "Sign in and open the order ledger",
    "steps": [
        {"action": "navigate", "path": "/"},
        {"action": "fill", "selector": "data-test=username", "value": "demo"},
        {"action": "click", "selector": "data-test=login-submit"},
        {"action": "expect_text", "text": "OpsBoard dashboard"},
    ],
}


def test_valid_scenario_is_accepted() -> None:
    scenario = parse_scenario(VALID)
    assert scenario.id == "login-happy-path"
    assert len(scenario.steps) == 4
    assert scenario.steps[0].action.value == "navigate"


def test_valid_scenario_accepts_json_string() -> None:
    import json

    scenario = parse_scenario(json.dumps(VALID))
    assert scenario.goal == VALID["goal"]


@pytest.mark.parametrize(
    "mutation",
    [
        {"steps": [{"action": "navigate", "path": "https://example.com"}]},
        {"steps": [{"action": "navigate", "path": "//example.com"}]},
        {"steps": [{"action": "navigate", "path": "/../../etc/passwd"}]},
        {"steps": [{"action": "click", "selector": "[data-test=username]"}]},
        {"steps": [{"action": "click", "selector": "javascript:alert(1)"}]},
        {"steps": [{"action": "fill", "selector": "data-test=username"}]},
        {"steps": [{"action": "expect_text", "text": "line one\nline two"}]},
        {"steps": [{"action": "navigate", "path": "/", "shell": "ls"}]},
    ],
)
def test_unsafe_or_invalid_steps_are_rejected(mutation: dict[str, object]) -> None:
    payload = dict(VALID)
    payload.update(mutation)
    with pytest.raises(PlanError):
        parse_scenario(payload)


def test_too_many_steps_are_rejected() -> None:
    payload = dict(VALID)
    payload["steps"] = [{"action": "navigate", "path": "/"}] * 21
    with pytest.raises(PlanError):
        parse_scenario(payload)


def test_malformed_json_is_rejected() -> None:
    with pytest.raises(PlanError):
        parse_scenario("{not json")
