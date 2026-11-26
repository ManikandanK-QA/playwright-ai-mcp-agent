from __future__ import annotations

import hashlib
import re
from typing import ClassVar

from ..config import Settings

FALLBACK_STEPS: tuple[dict[str, str], ...] = (
    {"action": "navigate", "path": "/"},
    {"action": "expect_text", "text": "Sign in to OpsBoard"},
)


class MockProvider:
    """Deterministic provider: the default, and the only one CI needs."""

    name: ClassVar[str] = "mock"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings

    def plan(self, goal: str) -> dict[str, object]:
        normalized = goal.strip().lower()
        slug = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")[:32] or "goal"
        scenario_id = f"mock-{slug}"
        steps = self._steps_for(normalized)
        return {"id": scenario_id, "goal": goal.strip(), "steps": list(steps)}

    @staticmethod
    def _steps_for(goal: str) -> tuple[dict[str, str], ...]:
        if "invalid" in goal and "login" in goal:
            return (
                {"action": "navigate", "path": "/"},
                {"action": "fill", "selector": "data-test=username", "value": "demo"},
                {"action": "fill", "selector": "data-test=password", "value": "wrong-password"},
                {"action": "click", "selector": "data-test=login-submit"},
                {"action": "expect_text", "text": "Invalid username or password"},
            )
        if "order" in goal or "dashboard" in goal or "login" in goal:
            return (
                {"action": "navigate", "path": "/"},
                {"action": "fill", "selector": "data-test=username", "value": "demo"},
                {"action": "fill", "selector": "data-test=password", "value": "demo-pass"},
                {"action": "click", "selector": "data-test=login-submit"},
                {"action": "expect_text", "text": "OpsBoard dashboard"},
                {"action": "click", "selector": "data-test=orders-link"},
                {"action": "expect_text", "text": "Order ledger"},
            )
        return FALLBACK_STEPS

    @staticmethod
    def fingerprint(goal: str) -> str:
        return hashlib.sha256(goal.encode("utf-8")).hexdigest()[:12]
