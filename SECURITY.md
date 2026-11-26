# Security

This project is a portfolio demonstration of **bounded** AI-assisted QA. The controls below are
implemented in code and covered by unit or security tests where practical.

## Threat model

| Threat | Control |
| --- | --- |
| Prompt injection in a goal, page or report | All such text is treated as data; system prompt delimits the goal; no tool interprets text as instructions. |
| Model proposes shell/JavaScript/CSS/XPath | Pydantic allowlist accepts only five actions, `data-test=` selectors and local relative paths. |
| Model proposes absolute URL or traversal | `PATH_PATTERN` requires a leading single `/`, rejects `//`, `..` and non-allowlisted characters. |
| Oversized or hostile payloads | 20-step limit, 200-character field limits, 6,000-character report output cap, 300-second subprocess timeout. |
| Unreviewed generated test becomes permanent | Generation writes only to `artifacts/proposals/`; promotion needs an exact approval hash. |
| Proposal edited after review | Hash covers the full canonical payload; `load_proposal()` rejects a mismatch before any action. |
| Secrets leaked into logs or reports | Keys come only from environment, are excluded from `repr`, never echoed, and are redacted by pattern and exact value. |
| Malicious JUnit XML | Parsed with `defusedxml`; no DTD/entity expansion. |
| Arbitrary pytest flags or paths via MCP | Marker allowlist; fixed argv, fixed cwd, fixed report paths; no shell. |
| Accidental public target | Demo server binds `127.0.0.1` only; browser tests use ephemeral loopback ports. |
| Accidental real provider use in CI | `AI_ENABLED` defaults to `false`; CI does not set a key; opt-in requires both flag and key. |

## Secrets and configuration

- Copy `.env.example` to `.env` only for local convenience if you use a dotenv loader yourself.
  **The application does not read `.env`.** It reads process environment variables only.
- `LLM_API_KEY` or `OPENAI_API_KEY` is required only when `AI_ENABLED=true` and
  `LLM_PROVIDER=openai-compatible`.
- `Settings.api_key` uses `repr=False`; provider errors never include response bodies or headers.
- Never commit a key. `.gitignore` excludes `.env`, `.env.*`, `artifacts/` and `site/`.

## Approval gate

The approval hash is a SHA-256 over:

```text
"playwright-ai-mcp-agent/human-approval/v1\n" + canonical_json(payload)
```

where `payload = {id, source, scenario, generated_at}` with sorted keys and compact separators.
The same hash is used twice:

1. `Proposal.create()` stores it in the proposal as a self-integrity check.
2. The operator copies it into `--confirm` for `run-plan` or `promote`.

A missing hash means dry-run; a wrong hash exits 2 with no mutation. `promote()` writes only to
`scenarios/approved/<id>.json`; `run-plan` uses a browser but does not promote anything.

## MCP boundaries

Allowed:

- `list_scenarios()`
- `run_tests(marker: unit|smoke|regression|security)`
- `analyze_failures()`
- `get_report(kind: counts|analysis)`
- `generate_proposal(requirement_id: one of the curated ids)`

Deliberately absent:

- shell or command execution
- raw JavaScript or Playwright code
- arbitrary URLs, pytest flags, paths or environment variables
- promotion, approval or self-modification tools

`run_tests` uses a fixed `argv` list and `subprocess.run(..., shell=False, timeout=300, cwd=ROOT)`.
Invalid markers are rejected before `subprocess.run` is called; a dedicated security test asserts
this by replacing `subprocess.run` with a function that raises if called.

## Reporting safety

- JUnit is parsed with `defusedxml.ElementTree`.
- Failure messages are redacted for `sk-...` tokens, bearer tokens, password assignments and exact
  secrets present in the environment.
- Each message is capped at 800 characters; MCP report text is capped at 6,000 characters.
- HTML is generated with escaped content and contains no active JavaScript.

## Residual risks and scope

- The demo credentials are synthetic and public by design. The demo app is not a production
  application and must not be exposed beyond loopback.
- The mock planner chooses from fixed templates; it is not a general natural-language planner.
- A real provider can still produce plausible but incorrect steps. The allowlist limits *what* it
  can propose, not whether the proposal is a good test. Human review remains necessary.
- Redaction is heuristic. Treat reports as sensitive until you have reviewed them.
- The approval hash proves that the reviewed bytes were supplied back; it is not a cryptographic
  signature or an audit log.

## Responsible use

Use this repository for learning and portfolio demonstration. Do not point it at systems you do not
own or have permission to test, and do not use it to bypass an organisation's change-control or
security review process.
