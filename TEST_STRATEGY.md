# Test strategy and verification evidence

This project separates deterministic verification from AI-assisted proposal generation. A green run
never depends on a provider key.

## Layers

| Layer | Location | What it proves | Marker |
| --- | --- | --- | --- |
| Schema/unit | `tests/unit/test_schema.py` | Allowlist rejects absolute URLs, traversal, CSS, JS, extra fields, oversized values and malformed JSON. | `unit` |
| Config/unit | `tests/unit/test_config.py` | Offline defaults work; real provider needs opt-in plus key; invalid provider/timeout fail. | `unit` |
| Approval/unit | `tests/unit/test_approval.py` | Canonical hash is stable; missing/wrong hashes and traversal ids are rejected. | `unit` |
| Generator/unit | `tests/unit/test_generator_and_provider.py` | Catalogue and templates agree; unknown requirement rejected; mock provider is deterministic. | `unit` |
| Redaction/unit | `tests/unit/test_redaction.py` | Tokens, bearer values, passwords and environment secrets are removed. | `unit` |
| Reporting/unit | `tests/unit/test_failure_analysis.py` | JUnit counts parsed, messages redacted/bounded, Markdown triage rendered. | `unit` |
| Security | `tests/security/` | Prompt injection treated as data; unsafe selectors rejected; MCP argv/path/marker allowlists; tampered proposals rejected; validated plan stays local. | `security` |
| Browser integration | `tests/integration/test_demo_app.py` | Valid/invalid login, orders filter, logout and health endpoint on a loopback demo. | `smoke`, `regression` |
| Generated-plan execution | `tests/integration/test_plan_execution.py` | All three curated scenarios execute in Chromium and reach the expected state. | `regression` |

## Commands

```powershell
# All layers, with executed JUnit evidence
.\.venv\Scripts\python.exe -m pytest --junitxml=artifacts/reports/latest-junit.xml -q

# A single marker
.\.venv\Scripts\python.exe -m pytest -m "unit or security" -q
.\.venv\Scripts\python.exe -m pytest -m smoke -q
.\.venv\Scripts\python.exe -m pytest -m regression -q

# Static gates
.\.venv\Scripts\python.exe -m ruff format --check src tests
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m mypy

# Turn the executed JUnit file into the published site
.\.venv\Scripts\python.exe -m playwright_ai_mcp_agent analyze
```

## Local verification record

Executed locally on Python 3.15.2, pytest 9.2.0, Playwright 1.65.1 and mypy 1.18.2:

| Check | Command | Observed result |
| --- | --- | --- |
| Formatting | `python -m ruff format --check src tests` | clean |
| Lint | `python -m ruff check src tests` | `All checks passed!` |
| Types | `python -m mypy` | `Success: no issues found in 21 source files` |
| Full suite | `python -m pytest --junitxml=artifacts/reports/latest-junit.xml -q` | `52 passed`, 0 failures, 0 errors, 0 skipped |
| Report build | `python -m playwright_ai_mcp_agent analyze` | 52 tests / 0 failures / 0 errors, `site/index.html` written |
| Screenshot | Playwright screenshot of the generated site | `docs/sample-report.png` |

The pytest run emits one `PytestRemovedIn10Warning` from the installed `pytest-playwright`
plugin's `base_url` fixture. It is a plugin deprecation notice, not a test failure, and does not
affect results.

### Negative controls actually executed

| Negative control | Observed behaviour |
| --- | --- |
| `run-plan --proposal login_001` with no `--confirm` | `ERROR: An approval hash is required; this operation is dry-run by default`, exit 2. |
| `run-plan --proposal login_001 --confirm 000...0` | `ERROR: Approval hash does not match the proposal; nothing was changed`, exit 2. |
| `promote` with no/wrong hash | Same two errors, exit 2; no approved file written before the correct hash. |
| Correct hash on `run-plan` | 7 executed steps, exit 0. |
| Correct hash on `promote` | `scenarios/approved/login_001.json` written, exit 0. |
| Edited proposal file | Unit/security test confirms `hash mismatch` rejection. |
| `AI_ENABLED=true`, `LLM_PROVIDER=openai-compatible`, no key | Explicit configuration error, exit 2. |
| Real provider while `AI_ENABLED` is unset | `ERROR: AI_ENABLED must be true before using a real provider`, exit 2. |
| MCP `run_tests("bash")` | `Marker must be one of: unit, smoke, regression, security`; no process spawned. |
| MCP `get_report("../../.env")` | `Report must be one of: counts, analysis`. |
| MCP `generate_proposal("../secrets")` | `Unknown requirement ...; allowed: LOGIN_001, LOGIN_002, ORDERS_001`. |
| MCP stdio `initialize` + `tools/list` | Five tools returned with allowlisted argument enums. |
| MCP `run_tests("smoke")` (real subprocess, not mocked) | exit code 0, 3 tests, 0 failures, 0 errors. |

## CI verification record

The workflow is `.github/workflows/ci.yml`. It installs the package with dev extras, installs
Chromium, runs format/lint/type/full-test gates, builds the report from the executed JUnit file,
uploads evidence and publishes Pages on `main`.

| Run | Commit | Outcome | Evidence |
| --- | --- | --- | --- |
| [45887032765](https://github.com/ManikandanK-QA/playwright-ai-mcp-agent/actions/runs/45887032765) | `e373858` | Initial push: format, lint, type and test gates passed; Pages step failed because the token was read-only. | Step log showed `Permission ... denied to github-actions[bot]`; fixed by granting `contents: write`. |
| [45887231155](https://github.com/ManikandanK-QA/playwright-ai-mcp-agent/actions/runs/45887231155) | `7b39e1b` | **Success** in 1m9s; every step including Pages publication green. | Downloaded `qa-evidence` artifact: `<testsuite ... errors="0" failures="0" skipped="0" tests="52" time="5.159">`. |

The published report is at
<https://manikandank-qa.github.io/playwright-ai-mcp-agent/> and is built from the JUnit file
uploaded by the successful run. A docs-only verification push follows this evidence update; its
result is visible on the Actions badge and in the workflow run list.

## Why the report is trustworthy

The HTML report is not a hand-written mock. It is generated from the JUnit XML produced by the
pytest run immediately before it. If a test fails, the analysis lists the real failure message
(redacted and bounded) and the Pages publish step is skipped because the job is not successful.
