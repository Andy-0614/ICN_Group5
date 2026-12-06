from collections.abc import Callable

from flask import Flask, jsonify, request

from input.web.web_routes import SESSION_COOKIE, client_addr
from interface.types import Addr
from output.web.web_view import WebView


def register_remote(app: Flask, view_for: Callable[[str, Addr], WebView]) -> None:
    @app.get("/events")
    def remote_events():
        since = request.args.get("since", default=0, type=int)
        player = view_for(request.cookies.get(SESSION_COOKIE, ""), client_addr()).session
        events, total = player.events_since(since)
        return jsonify(events=events, next=total, closed=player.state.closed)
