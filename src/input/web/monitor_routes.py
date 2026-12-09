import secrets
from collections.abc import Callable

from flask import Flask, Response, abort, jsonify, redirect, request

COOKIE = "monitor_token"
LOGIN_PATH = "/monitor/login"
UNAUTHORIZED, FORBIDDEN, SEE_OTHER = 401, 403, 303
# 錯誤訊息用 ui_text 的 key 由登入頁依語言顯示
WRONG_TOKEN = "m_wrong_token"


def register_monitor(app: Flask, page: str, login_page: Callable[[str], str], token: str,
                     snapshot: Callable[[], dict], set_target: Callable[[str], None],
                     qr_svg: Callable[[str], str], stop_round: Callable[[], None],
                     kick_all: Callable[[], None]) -> None:
    def signed_in() -> bool:
        return secrets.compare_digest(request.cookies.get(COOKIE, ""), token)

    @app.before_request
    def check_monitor_token():
        if not request.path.startswith("/monitor") or request.path == LOGIN_PATH or signed_in():
            return None
        if request.path == "/monitor":
            return login_page(""), UNAUTHORIZED
        abort(FORBIDDEN)

    @app.post(LOGIN_PATH)
    def monitor_login():
        if not secrets.compare_digest(request.form.get("token", ""), token):
            return login_page(WRONG_TOKEN), FORBIDDEN
        response = redirect("/monitor", SEE_OTHER)
        response.set_cookie(COOKIE, token, httponly=True, samesite="Lax")
        return response

    @app.get("/monitor")
    def monitor_index():
        return page

    @app.get("/monitor/state")
    def monitor_state():
        return jsonify(snapshot())

    @app.get("/monitor/qr.svg")
    def monitor_qr():
        return Response(qr_svg(snapshot()["target"]), mimetype="image/svg+xml")

    @app.post("/monitor/stop")
    def monitor_stop():
        stop_round()
        return jsonify(on=snapshot()["on"])

    @app.post("/monitor/kick")
    def monitor_kick():
        kick_all()
        return jsonify(ok=True)

    @app.post("/monitor/target")
    def monitor_target():
        value = str((request.get_json(silent=True) or {}).get("target", "")).strip()
        if value:
            set_target(value)
        return jsonify(target=snapshot()["target"])
