from __future__ import annotations

import html
from datetime import UTC, datetime
from pathlib import Path

from .failure_analysis import Analysis


def render_site(analysis: Analysis, markdown: str, generated_at: str | None = None) -> str:
    stamp = generated_at or datetime.now(UTC).isoformat(timespec="seconds")
    escaped_markdown = html.escape(markdown)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AI MCP QA Agent — executed test report</title>
<style>
:root {{
  color-scheme: dark;
  font-family: system-ui, sans-serif;
  --border: #293752;
  --muted: #9aa9c0;
}}
body {{ margin: 0; background: #0b1120; color: #e8eef8; }}
main {{ width: min(1040px, calc(100% - 40px)); margin: 0 auto; padding: 52px 0 80px; }}
h1 {{ font-size: 42px; margin: 0 0 8px; letter-spacing: -0.03em; }}
p.intro {{ color: var(--muted); font-size: 17px; line-height: 1.6; }}
.cards {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 14px;
  margin: 30px 0;
}}
.card {{
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 18px;
  background: #111a2c;
}}
.card span {{ display: block; color: var(--muted); font-size: 13px; }}
.card strong {{ display: block; margin-top: 6px; font-size: 30px; }}
pre {{ white-space: pre-wrap; word-break: break-word; border: 1px solid var(--border);
       border-radius: 14px; background: #111a2c; padding: 20px; color: #dbeafe; }}
footer {{ margin-top: 36px; color: var(--muted); font-size: 13px; }}
code {{ color: #7dd3fc; }}
a {{ color: #7dd3fc; }}
</style>
</head>
<body>
<main>
<h1>Playwright AI MCP Agent</h1>
<p class="intro">Deterministic QA evidence parsed from an executed JUnit run. The AI
workflow is opt-in, and no generated file is applied without a matching approval hash.</p>
<div class="cards">
  <div class="card"><span>Tests</span><strong>{analysis.total}</strong></div>
  <div class="card"><span>Failures</span><strong>{analysis.failures}</strong></div>
  <div class="card"><span>Errors</span><strong>{analysis.errors}</strong></div>
  <div class="card"><span>Skipped</span><strong>{analysis.skipped}</strong></div>
</div>
<pre>{escaped_markdown}</pre>
<footer>Generated {html.escape(stamp)} ·
<a href="https://github.com/ManikandanK-QA/playwright-ai-mcp-agent">Source repository</a>
</footer>
</main>
</body>
</html>
"""


def write_site(
    output_dir: Path,
    analysis: Analysis,
    markdown: str,
    generated_at: str | None = None,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "index.html"
    target.write_text(render_site(analysis, markdown, generated_at), encoding="utf-8")
    return target
