from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from playwright_ai_mcp_agent import mcp_server
from playwright_ai_mcp_agent.config import ROOT
from playwright_ai_mcp_agent.mcp_server import (
    analyze_failures_core,
    generate_proposal_core,
    get_report_core,
    run_mcp_server,
    run_tests_core,
)
from playwright_ai_mcp_agent.reporting.failure_analysis import Analysis


@pytest.mark.security
def test_run_tests_uses_fixed_argv_and_no_shell(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured: dict[str, Any] = {}
    monkeypatch.setattr(mcp_server, "REPORTS", tmp_path)
    monkeypatch.setattr(mcp_server, "JUNIT", tmp_path / "latest-junit.xml")
    monkeypatch.setattr(mcp_server, "ANALYSIS", tmp_path / "failure-analysis.md")
    monkeypatch.setattr(
        mcp_server,
        "analyse_junit",
        lambda path: Analysis(1, 0, 0, 0, ()),
    )
    monkeypatch.setattr(mcp_server, "render_markdown", lambda analysis, path: "bounded markdown")

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        captured["command"] = command
        captured["kwargs"] = kwargs
        xml = Path(command[-1].split("=", 1)[1])
        xml.write_text("<testsuite />", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = run_tests_core("unit")

    command = captured["command"]
    assert command[:4] == [mcp_server.sys.executable, "-m", "pytest", "-m"]
    assert command[4] == "unit"
    assert command[5].startswith("--junitxml=")
    assert len(command) == 6
    assert captured["kwargs"]["cwd"] == ROOT
    assert captured["kwargs"]["timeout"] == mcp_server.TEST_TIMEOUT_SECONDS
    assert captured["kwargs"].get("shell") in (None, False)
    assert result["tests"] == 1
    assert result["exit_code"] == 0


@pytest.mark.security
def test_unknown_marker_never_spawns_a_process(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("subprocess must not be called for an invalid marker")

    monkeypatch.setattr(subprocess, "run", forbidden)
    with pytest.raises(ValueError):
        run_tests_core("-p malicious_plugin")


@pytest.mark.security
def test_report_kind_is_allowlisted() -> None:
    with pytest.raises(ValueError):
        get_report_core("../../.env")


@pytest.mark.security
def test_proposal_requirement_is_allowlisted() -> None:
    with pytest.raises(ValueError):
        generate_proposal_core("../../secrets")


@pytest.mark.security
def test_transport_is_allowlisted() -> None:
    with pytest.raises(ValueError):
        run_mcp_server("bash")  # type: ignore[arg-type]


@pytest.mark.security
def test_analyze_without_report_reports_no_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(mcp_server, "JUNIT", tmp_path / "missing.xml")
    assert analyze_failures_core()["status"] == "no_report"
