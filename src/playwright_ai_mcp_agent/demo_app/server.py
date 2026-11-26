from __future__ import annotations

import html
import json
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

USERNAME = "demo"
PASSWORD = "demo-pass"  # noqa: S105 - synthetic local demo credential, not a secret

ORDERS = (
    {"id": "ORD-1001", "item": "Keyboard", "status": "shipped", "total": "49.00"},
    {"id": "ORD-1002", "item": "Monitor", "status": "processing", "total": "189.00"},
    {"id": "ORD-1003", "item": "Headset", "status": "shipped", "total": "79.00"},
)

CSS = """
:root { color-scheme: dark; font-family: system-ui, sans-serif; }
body { margin: 0; background: #0b1120; color: #e8eef8; }
header { padding: 20px 40px; border-bottom: 1px solid #273349; }
.brand { font-weight: 700; font-size: 20px; }
main { width: min(880px, calc(100% - 40px)); margin: 0 auto; padding: 48px 0; }
h1 { font-size: 38px; margin: 0 0 12px; }
.muted { color: #9aa9c0; }
form { display: grid; gap: 12px; max-width: 420px; margin-top: 28px; }
label { display: grid; gap: 6px; }
input, select, button {
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid #334155;
  font: inherit;
}
button { background: #0284c7; color: white; border: 0; cursor: pointer; font-weight: 700; }
.error { color: #fca5a5; margin-top: 16px; }
nav { display: flex; gap: 18px; margin-top: 24px; }
a { color: #7dd3fc; }
table { width: 100%; border-collapse: collapse; margin-top: 20px; }
th, td { text-align: left; padding: 12px; border-bottom: 1px solid #273349; }
.badge { border-radius: 999px; padding: 4px 10px; background: #164e63; }
"""


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(title)}</title><link rel="stylesheet" href="/assets/app.css" />
</head><body><header><span class="brand" data-test="brand">OpsBoard</span></header>
<main>{body}</main></body></html>"""


def login_page(error: str = "") -> str:
    error_html = (
        f'<p class="error" data-test="login-error">{html.escape(error)}</p>' if error else ""
    )
    return page(
        "Sign in to OpsBoard",
        """
<h1 data-test="login-heading">Sign in to OpsBoard</h1>
<p class="muted">Use the deterministic lab credentials shown in the repository README.</p>
<form method="post" action="/login">
  <label>Username<input name="username" data-test="username" autocomplete="off" /></label>
  <label>Password<input name="password" type="password" data-test="password" /></label>
  <button type="submit" data-test="login-submit">Sign in</button>
</form>"""
        + error_html,
    )


def dashboard_page() -> str:
    return page(
        "OpsBoard dashboard",
        """
<h1 data-test="dashboard-heading">OpsBoard dashboard</h1>
<p class="muted" data-test="welcome">Welcome, demo operator.</p>
<nav>
  <a href="/orders" data-test="orders-link">Order ledger</a>
  <a href="/logout" data-test="logout-link">Sign out</a>
</nav>
<p class="muted" data-test="service-status">All local services are reporting normally.</p>""",
    )


def orders_page(selected: str) -> str:
    rows = []
    for order in ORDERS:
        if selected != "all" and order["status"] != selected:
            continue
        status = html.escape(order["status"])
        rows.append(
            '<tr data-test="order-row">'
            f'<td data-test="order-id">{html.escape(order["id"])}</td>'
            f"<td>{html.escape(order['item'])}</td>"
            f'<td><span class="badge" data-test="order-status">{status}</span></td>'
            f"<td>{html.escape(order['total'])}</td></tr>"
        )
    options = "".join(
        f'<option value="{value}"{" selected" if value == selected else ""}>{label}</option>'
        for value, label in (("all", "All"), ("shipped", "Shipped"), ("processing", "Processing"))
    )
    return page(
        "Order ledger",
        f"""
<h1 data-test="orders-heading">Order ledger</h1>
<form method="get" action="/orders" data-test="order-filter-form">
  <label>Status<select name="status" data-test="status-filter">{options}</select></label>
  <button type="submit" data-test="apply-filter">Apply filter</button>
</form>
<table><thead><tr><th>Order</th><th>Item</th><th>Status</th><th>Total</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table>""",
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "OpsBoardDemo/1.0"

    def log_message(self, fmt: str, *args: object) -> None:
        return

    def send_html(self, status: int, body: str, headers: dict[str, str] | None = None) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(encoded)

    def send_json(self, status: int, payload: dict[str, object]) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def redirect(self, location: str, headers: dict[str, str] | None = None) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()

    def has_session(self) -> bool:
        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))
        return cookie.get("session") is not None and cookie["session"].value == "demo"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlsplit(self.path)
        if parsed.path == "/assets/app.css":
            encoded = CSS.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)
            return
        if parsed.path == "/api/health":
            self.send_json(200, {"status": "ok", "service": "opsboard-demo"})
            return
        if parsed.path == "/":
            self.send_html(200, login_page())
            return
        if parsed.path == "/login":
            self.redirect("/")
            return
        if parsed.path == "/logout":
            self.redirect(
                "/", {"Set-Cookie": "session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"}
            )
            return
        if parsed.path == "/dashboard":
            if not self.has_session():
                self.redirect("/")
                return
            self.send_html(200, dashboard_page())
            return
        if parsed.path == "/orders":
            if not self.has_session():
                self.redirect("/")
                return
            query = parse_qs(parsed.query)
            selected = query.get("status", ["all"])[0]
            if selected not in {"all", "shipped", "processing"}:
                selected = "all"
            self.send_html(200, orders_page(selected))
            return
        self.send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if urlsplit(self.path).path != "/login":
            self.send_json(404, {"error": "not_found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        username = form.get("username", [""])[0]
        password = form.get("password", [""])[0]
        if username == USERNAME and password == PASSWORD:
            self.redirect(
                "/dashboard",
                {"Set-Cookie": "session=demo; Path=/; HttpOnly; SameSite=Lax"},
            )
            return
        self.send_html(401, login_page("Invalid username or password"))


def create_server(host: str, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)
