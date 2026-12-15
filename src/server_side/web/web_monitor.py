import threading
import webbrowser
from typing import TYPE_CHECKING

from flask import Flask

from env.server_token import load_token
from env.tool_dir import TOOL_DIR
from input.web.monitor_routes import MonitorActions, register_monitor
from input.web.remote_routes import register_remote
from input.web.web_routes import register
from interface import theme
from output import terminal_log
from output.qr_code import qr_svg
from output.web.monitor.monitor_page import build_auto_login, build_login_page, build_monitor_page
from output.web.web_view import build_page
from server_side.cli import cli_monitor
from server_side.web.tunnel import public_url, start_tunnel
from server_side.web.web_players import WebPlayers

if TYPE_CHECKING:
    from server_side.game_server import GameServer

HTTP_PORT = 80
AUTO_LOGIN_FILE = TOOL_DIR / "monitor_login.html"
LOCAL = "local"
FIREWALL_RULE = "netsh advfirewall firewall add rule name=1A2B-web dir=in action=allow protocol=TCP localport={port}"


def web_url(host: str, port: int) -> str:
    return f"http://{host}/" if port == HTTP_PORT else f"http://{host}:{port}/"


def open_monitor(monitor_url: str, token: str) -> None:
    TOOL_DIR.mkdir(exist_ok=True)
    AUTO_LOGIN_FILE.write_text(build_auto_login(f"{monitor_url}/login", token), encoding="utf-8")
    webbrowser.open(AUTO_LOGIN_FILE.as_uri())


def run(server: GameServer, tunnel: str = LOCAL) -> None:
    tunnel = "" if tunnel == LOCAL else tunnel
    port = int(server.config["server_web_port"])
    token = load_token()
    players = WebPlayers(server)
    app = Flask(__name__, static_folder=str(theme.ASSETS), static_url_path="/assets")
    register(app, build_page(), players.view_for, players.leave)
    register_remote(app, players.view_for)
    actions = MonitorActions(server.snapshot, server.set_target, server.force_end, server.kick, server.set_time_limit,
                             server.clear_leaderboard, server.kick_all, server.set_mode)
    register_monitor(app, build_monitor_page(), build_login_page, token, actions, qr_svg)
    threading.Thread(target=app.run, kwargs={"host": "0.0.0.0", "port": port, "threaded": True}, daemon=True).start()
    threading.Thread(target=players.sweep_forever, daemon=True).start()

    public = start_tunnel(tunnel, port) if tunnel else public_url()
    if tunnel and not public:
        terminal_log.info("server", f"{tunnel} failed, using LAN address; fix it and restart the server")
    server.set_target(f"{public}/" if public else web_url(server.local_ip, port))
    monitor_url = f"{web_url('127.0.0.1', port)}monitor"
    terminal_log.info("server", f"player page {server.target}")
    terminal_log.info("server", f"monitor {monitor_url}  (log in with server_token in .env)")
    if not public:
        terminal_log.info("server", f"if phones cannot connect, run as administrator: {FIREWALL_RULE.format(port=port)}")
    open_monitor(monitor_url, token)
    cli_monitor.run(server)
