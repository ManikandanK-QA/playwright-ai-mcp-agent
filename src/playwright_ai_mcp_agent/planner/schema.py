from __future__ import annotations

import json
import re
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

SELECTOR_PATTERN = re.compile(r"^data-test=[A-Za-z0-9_-]{1,64}$")
PATH_PATTERN = re.compile(r"^/(?!/)[A-Za-z0-9/_?=&-]{0,120}$")


class Action(StrEnum):
    NAVIGATE = "navigate"
    CLICK = "click"
    FILL = "fill"
    EXPECT_TEXT = "expect_text"
    EXPECT_VISIBLE = "expect_visible"


class PlanError(ValueError):
    """Raised when a proposed plan violates the allowlist."""


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Action
    selector: str | None = None
    value: str | None = None
    path: str | None = None
    text: str | None = None

    @model_validator(mode="after")
    def validate_step(self) -> Step:
        if self.selector is not None and not SELECTOR_PATTERN.fullmatch(self.selector):
            raise PlanError(
                "selector must be a data-test hook such as 'data-test=username'; "
                "CSS, XPath and JavaScript selectors are not allowed"
            )

        if self.action is Action.NAVIGATE:
            if self.path is None or not PATH_PATTERN.fullmatch(self.path):
                raise PlanError("navigate requires a local relative path beginning with '/'")
            if ".." in self.path:
                raise PlanError("navigate paths may not contain '..'")
        if self.action in {Action.CLICK, Action.EXPECT_VISIBLE} and self.selector is None:
            raise PlanError(f"{self.action.value} requires an allowlisted selector")
        if self.action is Action.FILL and (self.selector is None or self.value is None):
            raise PlanError("fill requires selector and value")
        if self.action is Action.EXPECT_TEXT and self.text is None:
            raise PlanError("expect_text requires text")
        if self.value is not None and (len(self.value) > 200 or "\n" in self.value):
            raise PlanError("value must be at most 200 characters without newlines")
        if self.text is not None and (len(self.text) > 200 or "\n" in self.text):
            raise PlanError("text must be at most 200 characters without newlines")
        return self


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=3, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    goal: str = Field(min_length=3, max_length=300)
    steps: list[Step] = Field(min_length=1, max_length=20)


def parse_scenario(payload: str | dict[str, object]) -> Scenario:
    """Parse untrusted provider output into a validated Scenario."""
    try:
        data = json.loads(payload) if isinstance(payload, str) else payload
        return Scenario.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise PlanError(f"Invalid plan: {exc}") from exc
