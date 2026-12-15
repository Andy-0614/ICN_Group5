import secrets
from collections.abc import Callable
from dataclasses import dataclass

from flask import Flask, Response, abort, jsonify, redirect, request

from game.time_limit import parse_minutes

COOKIE = "monitor_token"
LOGIN_PATH = "/monitor/login"
UNAUTHORIZED, FORBIDDEN, SEE_OTHER = 401, 403, 303
WRONG_TOKEN = "wrong_token"


@dataclass(frozen=True)
class MonitorActions:
    snapshot: Callable[[], dict]
    set_target: Callable[[str], None]
    end_round: Callable[[], bool]
    kick: Callable[[str], bool]
    set_time_limit: Callable[[int], bool] = lambda _: False
    clear_leaderboard: Callable[[], bool] = lambda: False
    kick_all: Callable[[], bool] = lambda: False
    set_mode: Callable[[str], bool] = lambda _: False


def register_monitor(app: Flask, page: str, login_page: Callable[[str], str], token: str,
                     actions: MonitorActions, qr_svg: Callable[[str], str]) -> None:
    snapshot, set_target = actions.snapshot, actions.set_target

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

    @app.post("/monitor/target")
    def monitor_target():
        value = str((request.get_json(silent=True) or {}).get("target", "")).strip()
        if value:
            set_target(value)
        return jsonify(target=snapshot()["target"])

    @app.post("/monitor/end")
    def monitor_end():
        return jsonify(ok=actions.end_round())

    @app.post("/monitor/time_limit")
    def monitor_time_limit():
        minutes = parse_minutes((request.get_json(silent=True) or {}).get("minutes", ""))
        return jsonify(ok=minutes is not None and actions.set_time_limit(minutes))

    @app.post("/monitor/leaderboard/clear")
    def monitor_clear_leaderboard():
        return jsonify(ok=actions.clear_leaderboard())

    @app.post("/monitor/kick_all")
    def monitor_kick_all():
        return jsonify(ok=actions.kick_all())

    @app.post("/monitor/mode")
    def monitor_mode():
        mode = str((request.get_json(silent=True) or {}).get("mode", ""))
        return jsonify(ok=actions.set_mode(mode))

    @app.post("/monitor/kick")
    def monitor_kick():
        player = str((request.get_json(silent=True) or {}).get("id", ""))
        return jsonify(ok=bool(player) and actions.kick(player))
