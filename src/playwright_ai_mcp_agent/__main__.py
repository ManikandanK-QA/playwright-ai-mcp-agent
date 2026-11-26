from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from threading import Thread
from typing import Any

from playwright.sync_api import sync_playwright

from .approval import ApprovalError, assert_approved
from .config import REPORTS, ROOT, ConfigError, Settings
from .demo_app.server import create_server
from .executor.browser import run_scenario
from .generator import RequirementError, generate_scenario, load_requirement_catalogue
from .mcp_server import ALLOWED_TRANSPORTS, Transport, run_mcp_server
from .planner.schema import PlanError, parse_scenario
from .proposals import Proposal, load_proposal, promote
from .providers.openai_compatible import build_provider
from .reporting.failure_analysis import analyse_junit, render_markdown
from .reporting.site import write_site


@contextmanager
def started_demo(settings: Settings) -> Iterator[str]:
    server = create_server(settings.demo_host, settings.demo_port)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield settings.demo_url
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def output(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2))


def resolve_path(raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else ROOT / path


def command_plan(args: argparse.Namespace, settings: Settings) -> dict[str, Any]:
    if args.provider:
        settings = Settings(
            ai_enabled=settings.ai_enabled,
            provider=args.provider,
            llm_base_url=settings.llm_base_url,
            llm_model=settings.llm_model,
            llm_timeout_seconds=settings.llm_timeout_seconds,
            api_key=settings.api_key,
            demo_host=settings.demo_host,
            demo_port=settings.demo_port,
        )
        settings.validate()
    provider = build_provider(settings)
    scenario = parse_scenario(provider.plan(args.goal))
    proposal = Proposal.create(scenario, source=f"provider:{provider.name}")
    result: dict[str, Any] = {
        "provider": provider.name,
        "scenario": scenario.model_dump(mode="json"),
        "approval_hash": proposal.hash,
        "saved": False,
    }
    if args.save:
        path = proposal.save()
        result["saved"] = True
        result["path"] = str(path.relative_to(ROOT))
    return result


def command_generate(args: argparse.Namespace) -> dict[str, Any]:
    scenario = generate_scenario(args.requirement)
    proposal = Proposal.create(scenario, source="curated:requirements.json")
    path = proposal.save()
    return {
        "requirement": args.requirement,
        "scenario": scenario.model_dump(mode="json"),
        "approval_hash": proposal.hash,
        "path": str(path.relative_to(ROOT)),
    }


def command_run_plan(args: argparse.Namespace) -> dict[str, Any]:
    base, proposal = load_proposal(args.proposal)
    assert_approved(base, args.confirm)

    def execute(base_url: str) -> dict[str, Any]:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page()
                steps = run_scenario(page, proposal.scenario, base_url)
            finally:
                browser.close()
        return {"id": proposal.id, "executed_steps": steps}

    if args.base_url:
        return execute(args.base_url.rstrip("/"))
    settings = Settings.from_env()
    with started_demo(settings) as base_url:
        return execute(base_url)


def command_analyze(args: argparse.Namespace) -> dict[str, Any]:
    junit = resolve_path(args.junit)
    if not junit.exists():
        raise FileNotFoundError(f"JUnit report not found: {junit}")
    analysis = analyse_junit(junit)
    REPORTS.mkdir(parents=True, exist_ok=True)
    markdown = render_markdown(analysis, junit)
    markdown_path = REPORTS / "failure-analysis.md"
    markdown_path.write_text(markdown, encoding="utf-8")
    site = write_site(resolve_path(args.site), analysis, markdown)
    return {
        "junit": str(junit),
        "tests": analysis.total,
        "failures": analysis.failures,
        "errors": analysis.errors,
        "skipped": analysis.skipped,
        "markdown": str(markdown_path.relative_to(ROOT)),
        "site": str(site.relative_to(ROOT)),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="playwright-ai-mcp-agent",
        description="Guarded Playwright QA agent with deterministic tests and opt-in AI workflows.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="Serve the local OpsBoard demo on loopback.")
    demo.set_defaults(handler="demo")

    reqs = sub.add_parser("requirements", help="List curated requirements.")
    reqs.set_defaults(handler="requirements")

    plan = sub.add_parser("plan", help="Produce a validated plan from a provider.")
    plan.add_argument(
        "--goal", required=True, help="Natural-language goal, treated as untrusted data."
    )
    plan.add_argument("--provider", choices=("mock", "openai-compatible"))
    plan.add_argument(
        "--save", action="store_true", help="Write a proposal to artifacts/proposals/."
    )
    plan.set_defaults(handler="plan")

    generate = sub.add_parser("generate", help="Generate a proposal from a curated requirement.")
    generate.add_argument("--requirement", required=True, help="Example: LOGIN_001")
    generate.set_defaults(handler="generate")

    run_plan = sub.add_parser("run-plan", help="Execute an approved proposal in Chromium.")
    run_plan.add_argument("--proposal", required=True)
    run_plan.add_argument("--confirm", help="Approval hash printed when the proposal was created.")
    run_plan.add_argument(
        "--base-url", help="Use an already running target instead of the demo app."
    )
    run_plan.set_defaults(handler="run-plan")

    promote_cmd = sub.add_parser(
        "promote", help="Promote an approved proposal into scenarios/approved/."
    )
    promote_cmd.add_argument("--proposal", required=True)
    promote_cmd.add_argument(
        "--confirm", help="Approval hash printed when the proposal was created."
    )
    promote_cmd.set_defaults(handler="promote")

    analyze = sub.add_parser(
        "analyze", help="Render a redacted report from an executed JUnit file."
    )
    analyze.add_argument("--junit", default="artifacts/reports/latest-junit.xml")
    analyze.add_argument("--site", default="site")
    analyze.set_defaults(handler="analyze")

    mcp = sub.add_parser("mcp", help="Start the MCP tool server.")
    mcp.add_argument("--transport", choices=ALLOWED_TRANSPORTS, default="stdio")
    mcp.set_defaults(handler="mcp")

    return parser


def dispatch(args: argparse.Namespace) -> dict[str, Any] | None:
    handler = args.handler
    if handler == "demo":
        settings = Settings.from_env()
        server = create_server(settings.demo_host, settings.demo_port)
        print(f"OpsBoard demo listening on {settings.demo_url}", flush=True)
        try:
            server.serve_forever()
        finally:
            server.server_close()
        return None
    if handler == "requirements":
        return load_requirement_catalogue()
    if handler == "plan":
        return command_plan(args, Settings.from_env())
    if handler == "generate":
        return command_generate(args)
    if handler == "run-plan":
        return command_run_plan(args)
    if handler == "promote":
        target = promote(args.proposal, args.confirm)
        return {"promoted": str(target.relative_to(ROOT))}
    if handler == "analyze":
        return command_analyze(args)
    if handler == "mcp":
        transport: Transport = args.transport
        run_mcp_server(transport)
        return None
    raise ValueError(f"Unknown command: {handler}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = dispatch(args)
        if result is not None:
            output(result)
        return 0
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except (
        ApprovalError,
        ConfigError,
        FileNotFoundError,
        OSError,
        PlanError,
        RequirementError,
        RuntimeError,
        ValueError,
    ) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
