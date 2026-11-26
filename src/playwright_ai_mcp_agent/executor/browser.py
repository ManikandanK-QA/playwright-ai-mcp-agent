from __future__ import annotations

from playwright.sync_api import Page, expect

from ..planner.schema import Action, Scenario, Step


class StepExecutionError(RuntimeError):
    pass


def selector_for(data_test: str) -> str:
    """Schema validation guarantees this is a plain data-test identifier."""
    return f'[data-test="{data_test.removeprefix("data-test=")}"]'


def execute_step(page: Page, step: Step, base_url: str) -> str:
    if step.action is Action.NAVIGATE:
        assert step.path is not None
        page.goto(f"{base_url}{step.path}", wait_until="domcontentloaded")
        return f"navigate {step.path}"
    if step.action is Action.FILL:
        assert step.selector is not None and step.value is not None
        page.locator(selector_for(step.selector)).fill(step.value)
        return f"fill {step.selector}"
    if step.action is Action.CLICK:
        assert step.selector is not None
        page.locator(selector_for(step.selector)).click()
        return f"click {step.selector}"
    if step.action is Action.EXPECT_TEXT:
        assert step.text is not None
        expect(page.locator("body")).to_contain_text(step.text)
        return f"expect_text {step.text}"
    if step.action is Action.EXPECT_VISIBLE:
        assert step.selector is not None
        expect(page.locator(selector_for(step.selector))).to_be_visible()
        return f"expect_visible {step.selector}"
    raise StepExecutionError(f"Unsupported action: {step.action}")


def run_scenario(page: Page, scenario: Scenario, base_url: str) -> list[str]:
    executed: list[str] = []
    for step in scenario.steps:
        try:
            executed.append(execute_step(page, step, base_url))
        except Exception as exc:
            raise StepExecutionError(
                f"Step {len(executed) + 1} ({step.action.value}) failed: {type(exc).__name__}"
            ) from exc
    return executed
