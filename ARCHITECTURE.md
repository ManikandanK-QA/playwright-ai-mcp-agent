# Architecture

This document explains the design boundaries of the Playwright AI MCP Agent. The goal is to show
how AI assistance can be useful without giving it unrestricted control over a test environment.

## Design principles

1. **Deterministic evidence first.** The Playwright suite, the demo app and the report pipeline are
   ordinary code. They pass without AI, without keys and without network access.
2. **Untrusted output stays untrusted.** A goal, a requirement description, page text, tool output
   and provider output are all data. None of them can become instructions, shell commands or code.
3. **Generation is not execution.** A provider can only create a proposal in
   `artifacts/proposals/`. Execution and promotion require a separate human confirmation.
4. **Narrow tools, fixed argv.** MCP exposes five operations with allowlisted arguments. No tool
   accepts a shell string, JavaScript, raw pytest flags, a URL or a filesystem path.
5. **Bounded, redacted reporting.** JUnit is parsed with `defusedxml`; messages are truncated and
   redacted before a human or model reads them.

## End-to-end flow

```text
[1] Requirement catalogue or natural-language goal
        |
        |  curated id lookup / delimited untrusted goal
        v
[2] Provider
        |  mock (default, deterministic, offline)
        |  OpenAI-compatible (opt-in: AI_ENABLED=true + env key)
        v
[3] Candidate JSON  --  untrusted
        |
        v
[4] Pydantic allowlist: Scenario + Step + Action
        |  extra="forbid", 1..20 steps, selector/path/value/text validation
        |  failure -> PlanError, nothing is written or executed
        v
[5] Proposal
        |  {id, source, scenario, generated_at} + SHA-256 approval_hash
        |  saved only under artifacts/proposals/
        v
[6] Human review
        |  reviewer copies the printed hash after reading the proposal
        v
[7a] run-plan --confirm <hash>          [7b] promote --confirm <hash>
        |  hash must match exact bytes        |  hash must match exact bytes
        |  executes in Chromium               |  writes scenarios/approved/<id>.json
        v                                    v
[8] Validated Playwright executor       Approved scenario (versioned artefact)
        |  only navigate/click/fill/expect_*
        v
[9] JUnit XML -> defusedxml -> redaction -> Markdown -> static HTML
        |
        v
[10] MCP get_report / analyze_failures return bounded, redacted views
```

## Component responsibilities

| Component | Responsibility | What it must not do |
| --- | --- | --- |
| `config.py` | Read environment, enforce provider opt-in and key rules. | Read `.env`, print keys, accept unknown providers. |
| `planner/schema.py` | Validate candidate plans into an allowlisted `Scenario`. | Permit extra fields, CSS/XPath/JS, absolute URLs, traversal or oversized text. |
| `providers/mock.py` | Produce stable plans for offline development and CI. | Make network calls or read secrets. |
| `providers/openai_compatible.py` | Delimit the goal, call an opt-in endpoint, parse JSON. | Log response bodies/headers or bypass validation. |
| `proposals.py` | Save/load proposals, verify self-integrity, promote on approval. | Promote without a matching hash or accept path traversal. |
| `executor/browser.py` | Translate validated steps into Playwright locators/assertions. | Interpret raw selectors or execute arbitrary code. |
| `mcp_server.py` | Expose five bounded tools and run fixed pytest argv. | Spawn shells, accept arbitrary flags, follow arbitrary paths. |
| `reporting/` | Parse executed JUnit safely, redact, bound and render. | Trust XML entity expansion or unbounded model/page text. |
| `demo_app/server.py` | Serve a small loopback target with stable `data-test` hooks. | Bind a public interface or use real credentials. |

## Trust boundaries

### Boundary 1: goal/provider output to schema

Provider JSON is parsed by Pydantic with `extra="forbid"`. `Step` permits only five actions:

| Action | Allowed fields | Validation |
| --- | --- | --- |
| `navigate` | `path` | Local relative path beginning with `/`; no `//`, no `..`, allowlisted characters, max 120 chars. |
| `click` | `selector` | Matches `data-test=[A-Za-z0-9_-]{1,64}`. |
| `fill` | `selector`, `value` | Same selector rule; value max 200 chars, no newlines. |
| `expect_text` | `text` | Max 200 chars, no newlines. |
| `expect_visible` | `selector` | Same selector rule. |

The executor converts `data-test=name` to a literal `[data-test="name"]` locator. CSS, XPath,
JavaScript URLs, event handlers and shell syntax cannot survive this boundary.

### Boundary 2: proposal to execution/promotion

A proposal's hash covers `id`, `source`, `scenario` and `generated_at`, serialised as canonical
JSON (sorted keys, compact separators). `load_proposal()` recomputes the hash before returning a
proposal; editing the file invalidates it. `assert_approved()` then requires a separate exact hash
argument from the operator. Missing or wrong hashes exit with code 2 and no mutation.

This makes review meaningful: the hash the human copies is bound to the precise scenario that will
run or be promoted.

### Boundary 3: MCP client to host

`run_tests_core()` builds this argv itself:

```text
<sys.executable> -m pytest -m <allowlisted marker> --junitxml=<fixed report path>
```

`subprocess.run` is called with `shell=False`, a fixed working directory, captured output and a
300-second timeout. The marker is checked against `unit|smoke|regression|security` before the
subprocess call. Other tools only read fixed report paths or look up requirement ids from a curated
catalogue. MCP tool descriptions state that page, report and provider content is untrusted data.

### Boundary 4: JUnit to report

JUnit is parsed with `defusedxml` (no DTD/entity expansion). Each failure message is redacted,
limited to 800 characters, and rendered into bounded Markdown. `get_report` truncates analysis text
to 6,000 characters. The static site HTML-escapes the Markdown before embedding it.

## State model

```text
candidate JSON (ephemeral)
    -> artifacts/proposals/<id>.json   untrusted, unreviewed, ignored by git
    -> scenarios/approved/<id>.json    reviewed, hash-confirmed, versioned in git
```

`artifacts/` and `site/` are generated and ignored. `scenarios/requirements.json` is the small
curated catalogue of three reviewed requirements. The application never edits its own schema,
tests, tools or instructions.

## Why no self-modifying AI jobs

A model proposing a test should not be able to change the test runner, add pytest plugins, choose a
target URL, or promote its own output. Those powers are not needed to demonstrate useful AI-assisted
QA: generation is the only AI-owned step, and it ends at a proposal file. Everything after that is
deterministic code plus a human decision.

## Dependency rationale

| Dependency | Why |
| --- | --- |
| `pydantic` | Declarative validation with strict extra-field rejection. |
| `playwright` | Deterministic browser execution with stable locators. |
| `mcp` | Standards-based tool exposure; `mcp 2.x` `MCPServer` API used directly. |
| `httpx` | Small, explicit HTTP client for the opt-in provider. |
| `defusedxml` | Safe parsing of JUnit produced by external test runners. |

No reference repository source was vendored. See [NOTICE.md](NOTICE.md).
