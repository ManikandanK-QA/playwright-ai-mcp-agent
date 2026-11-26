from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest
from playwright.sync_api import Locator, Page, expect


@pytest.mark.smoke
def test_valid_login_reaches_dashboard(
    page: Page, demo_server: str, hook: Callable[[str], Locator]
) -> None:
    page.goto(demo_server)
    hook("username").fill("demo")
    hook("password").fill("demo-pass")
    hook("login-submit").click()
    expect(hook("dashboard-heading")).to_have_text("OpsBoard dashboard")
    expect(hook("welcome")).to_be_visible()


@pytest.mark.smoke
def test_invalid_login_shows_readable_error(
    page: Page, demo_server: str, hook: Callable[[str], Locator]
) -> None:
    page.goto(demo_server)
    hook("username").fill("demo")
    hook("password").fill("wrong-password")
    hook("login-submit").click()
    expect(hook("login-error")).to_contain_text("Invalid username or password")
    expect(hook("dashboard-heading")).to_have_count(0)


@pytest.mark.regression
def test_orders_filter_returns_only_shipped_rows(
    login: Page, hook: Callable[[str], Locator]
) -> None:
    hook("orders-link").click()
    expect(hook("orders-heading")).to_be_visible()
    expect(hook("order-row")).to_have_count(3)

    hook("status-filter").select_option("shipped")
    hook("apply-filter").click()

    expect(hook("order-row")).to_have_count(2)
    expect(hook("order-status")).to_have_text(["shipped", "shipped"])


@pytest.mark.regression
def test_logout_returns_to_login(login: Page, hook: Callable[[str], Locator]) -> None:
    hook("logout-link").click()
    expect(hook("login-heading")).to_be_visible()


@pytest.mark.smoke
def test_demo_health_endpoint(demo_server: str) -> None:
    response = httpx.get(f"{demo_server}/api/health", timeout=5)
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "opsboard-demo"}
