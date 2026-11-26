from __future__ import annotations

import pytest

from playwright_ai_mcp_agent.generator import (
    RequirementError,
    generate_scenario,
    list_requirements,
    load_requirement_catalogue,
)
from playwright_ai_mcp_agent.providers.mock import MockProvider


def test_catalogue_and_templates_agree() -> None:
    catalogue = load_requirement_catalogue()
    items = catalogue["items"]
    assert isinstance(items, list)
    assert {item["id"] for item in items} == set(list_requirements())


def test_generated_scenarios_are_valid() -> None:
    for requirement_id in list_requirements():
        scenario = generate_scenario(requirement_id)
        assert scenario.id == requirement_id.lower()
        assert 1 <= len(scenario.steps) <= 20


def test_unknown_requirement_is_rejected() -> None:
    with pytest.raises(RequirementError):
        generate_scenario("DROP_TABLE")


def test_mock_provider_is_deterministic() -> None:
    provider = MockProvider()
    first = provider.plan("Login and open the order ledger")
    second = provider.plan("Login and open the order ledger")
    assert first == second
    assert first["id"] == "mock-login-and-open-the-order-ledger"


def test_mock_provider_adds_invalid_login_branch() -> None:
    plan = MockProvider().plan("Invalid login should show an error")
    steps = plan["steps"]
    assert isinstance(steps, list)
    assert any(step.get("value") == "wrong-password" for step in steps)


def test_mock_provider_fingerprint_is_stable() -> None:
    assert MockProvider.fingerprint("goal") == MockProvider.fingerprint("goal")
