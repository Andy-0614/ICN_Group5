import secrets
from collections.abc import Callable

from flask import Flask, jsonify, make_response, request

from interface.types import Addr
from output.web.web_view import WebView

SESSION_COOKIE = "sid"
LOOPBACK = ("127.0.0.1", "::1")


def read_field(name: str) -> str:
    return str((request.get_json(silent=True) or {}).get(name, "")).strip()


def client_addr() -> Addr:
    ip = request.remote_addr or ""
    if ip in LOOPBACK:
        forwarded = request.headers.get("CF-Connecting-IP") or request.headers.get("X-Forwarded-For", "")
        ip = forwarded.split(",")[0].strip() or ip
    return ip, int(request.environ.get("REMOTE_PORT", 0))


def register(app: Flask, page: str, view_for: Callable[[str, Addr], WebView],
             on_leave: Callable[[str], None] = lambda _: None) -> None:
    def sid() -> str:
        return request.cookies.get(SESSION_COOKIE, "")

    def current() -> WebView:
        return view_for(sid(), client_addr())

    @app.get("/")
    def index():
        response = make_response(page)
        if not sid():
            response.set_cookie(SESSION_COOKIE, secrets.token_hex(16), samesite="Lax")
        return response

    @app.get("/state")
    def state():
        return jsonify(current().snapshot(request.args.get("lang", "")))

    @app.post("/send")
    def send():
        text = read_field("text")
        if text:
            current().session.send(text)
        return jsonify(ok=True)

    @app.post("/connect")
    def connect():
        return jsonify(ok=current().session.connect(read_field("target")))

    @app.post("/leave")
    def leave():
        on_leave(sid())
        return jsonify(ok=True)
