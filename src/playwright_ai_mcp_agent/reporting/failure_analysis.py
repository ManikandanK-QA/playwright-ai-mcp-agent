from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from defusedxml import ElementTree as SafeET

from .redaction import Redactor

MAX_MESSAGE_CHARS = 800


@dataclass(frozen=True)
class Failure:
    test: str
    kind: str
    message: str


@dataclass(frozen=True)
class Analysis:
    total: int
    failures: int
    errors: int
    skipped: int
    items: tuple[Failure, ...]


def analyse_junit(path: Path, redactor: Redactor | None = None) -> Analysis:
    redactor = redactor or Redactor.from_env()
    parsed = SafeET.parse(path).getroot()
    if parsed is None:
        raise ValueError(f"JUnit report has no root element: {path}")
    root = parsed
    suites = root.findall(".//testsuite") or ([root] if root.tag == "testsuite" else [])
    items: list[Failure] = []
    total = failures = errors = skipped = 0

    for suite in suites:
        total += int(suite.get("tests", "0"))
        failures += int(suite.get("failures", "0"))
        errors += int(suite.get("errors", "0"))
        skipped += int(suite.get("skipped", "0"))
        for case in suite.findall("testcase"):
            for kind in ("failure", "error"):
                node = case.find(kind)
                if node is None:
                    continue
                raw = " ".join(filter(None, [node.get("message"), (node.text or "").strip()]))
                message = redactor.redact(raw)[:MAX_MESSAGE_CHARS]
                items.append(
                    Failure(
                        test=f"{case.get('classname', 'unknown')}::{case.get('name', 'unknown')}",
                        kind=kind,
                        message=message or "(no message)",
                    )
                )

    return Analysis(total, failures, errors, skipped, tuple(items))


def render_markdown(analysis: Analysis, source: Path) -> str:
    lines = [
        "# Failure analysis",
        "",
        f"Source: `{source.name}` (parsed from an executed JUnit run).",
        "",
        "| Metric | Count |",
        "| --- | ---: |",
        f"| Tests | {analysis.total} |",
        f"| Failures | {analysis.failures} |",
        f"| Errors | {analysis.errors} |",
        f"| Skipped | {analysis.skipped} |",
        "",
    ]
    if not analysis.items:
        lines.extend(["No failure or error elements were found.", ""])
        return "\n".join(lines)

    lines.extend(["## Failure details", ""])
    for item in analysis.items:
        lines.extend(
            [
                f"### {item.test}",
                "",
                f"Kind: `{item.kind}`",
                "",
                "```text",
                item.message,
                "```",
                "",
            ]
        )
    lines.extend(
        [
            "## Suggested triage order",
            "",
            "1. Reproduce the failing test locally with the documented command.",
            "2. Check the generated screenshot and trace before changing application code.",
            "3. Only then propose a fix; generated patches are never applied automatically.",
            "",
        ]
    )
    return "\n".join(lines)
