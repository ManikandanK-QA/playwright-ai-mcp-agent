from __future__ import annotations

from collections.abc import Callable

import pytest
from playwright.sync_api import Locator, Page, expect

from playwright_ai_mcp_agent.executor.browser import run_scenario
from playwright_ai_mcp_agent.generator import generate_scenario


@pytest.mark.regression
@pytest.mark.parametrize("requirement_id", ["LOGIN_001", "LOGIN_002", "ORDERS_001"])
def test_generated_scenario_executes_in_chromium(
    page: Page,
    demo_server: str,
    hook: Callable[[str], Locator],
    requirement_id: str,
) -> None:
    scenario = generate_scenario(requirement_id)
    executed = run_scenario(page, scenario, demo_server)
    assert len(executed) == len(scenario.steps)
    expected = "login-error" if requirement_id == "LOGIN_002" else "orders-heading"
    expect(hook(expected)).to_be_visible()
