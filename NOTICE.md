# Notice and references

This repository is an original implementation created for a QA portfolio. No source
file, report, logo or personal portfolio page was copied from the repositories below.
They were reviewed only to understand common patterns and risks.

- [C187/playwright-mcp-agent](https://github.com/C187/playwright-mcp-agent) — reviewed
  for the idea of separating deterministic navigation from optional LLM planning. Its
  README states MIT, but the reviewed clone did not include a `LICENSE` file, so no
  source was reused. Credit is by link only.
- [gilkalman-portfolio/automation](https://github.com/gilkalman-portfolio/automation) —
  reviewed for the ideas of MCP-exposed test tools, artifact directories and JUnit
  based failure analysis. The repository carries no explicit license grant and
  contains personal branding; no source, report or documentation text was reused.
- [Model Context Protocol Python SDK](https://github.com/modelcontextprotocol/python-sdk)
  — used as a dependency under its own license. The `MCPServer` API in mcp 2.x is
  used directly; no SDK source is vendored.
- [Playwright](https://github.com/microsoft/playwright) — browser automation
  dependency, Apache-2.0.
- [Pydantic](https://github.com/pydantic/pydantic) — schema validation dependency,
  MIT.

The local OpsBoard demo, allowlist schema, approval gate, MCP tools, reports and
tests in this repository were written from scratch for this portfolio.

"Playwright", "MCP" and "OpenAI" are trademarks of their respective owners. This
project is not affiliated with or endorsed by those organisations.
