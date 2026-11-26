from __future__ import annotations

from pathlib import Path

from playwright_ai_mcp_agent.reporting.failure_analysis import analyse_junit, render_markdown
from playwright_ai_mcp_agent.reporting.redaction import Redactor

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites>
  <testsuite name="pytest" tests="2" failures="1" errors="0" skipped="1">
    <testcase classname="tests.test_login" name="test_ok" />
    <testcase classname="tests.test_login" name="test_skip">
      <skipped />
    </testcase>
    <testcase classname="tests.test_login" name="test_bad">
      <failure message="AssertionError token=sk-abc1234567890">very long body {body}</failure>
    </testcase>
  </testsuite>
</testsuites>
""".replace("{body}", "x" * 4000)


def test_junit_is_parsed_counts_and_redacted(tmp_path: Path) -> None:
    path = tmp_path / "junit.xml"
    path.write_text(JUNIT, encoding="utf-8")
    analysis = analyse_junit(path, Redactor())

    assert analysis.total == 2
    assert analysis.failures == 1
    assert analysis.skipped == 1
    assert len(analysis.items) == 1
    assert "sk-abc1234567890" not in analysis.items[0].message
    assert len(analysis.items[0].message) <= 800


def test_markdown_report_is_bounded_and_triageable(tmp_path: Path) -> None:
    path = tmp_path / "junit.xml"
    path.write_text(JUNIT, encoding="utf-8")
    markdown = render_markdown(analyse_junit(path, Redactor()), path)
    assert "# Failure analysis" in markdown
    assert "tests.test_login::test_bad" in markdown
    assert "Suggested triage order" in markdown
    assert "sk-abc1234567890" not in markdown
