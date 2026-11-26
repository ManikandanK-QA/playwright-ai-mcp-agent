from __future__ import annotations

from collections.abc import Callable, Iterator
from threading import Thread

import pytest
from playwright.sync_api import Locator, Page

from playwright_ai_mcp_agent.config import Settings
from playwright_ai_mcp_agent.demo_app.server import create_server

Hook = Callable[[str], Locator]


@pytest.fixture(scope="session")
def demo_server() -> Iterator[str]:
    settings = Settings()
    server = create_server(settings.demo_host, 0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[0], server.server_address[1]
    try:
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


@pytest.fixture
def hook(page: Page) -> Hook:
    """Resolve the demo app's stable data-test hooks as Playwright locators."""
    return lambda name: page.locator(f'[data-test="{name}"]')


@pytest.fixture
def login(page: Page, demo_server: str, hook: Hook) -> Page:
    page.goto(demo_server)
    hook("username").fill("demo")
    hook("password").fill("demo-pass")
    hook("login-submit").click()
    return page
