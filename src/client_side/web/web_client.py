import webbrowser

from flask import Flask

from client_side.client_session import ClientSession
from env.config_file import load_json
from input.web.web_routes import register
from interface import theme
from interface.messages import EN
from interface.ui_text import ui
from mysocket import MySocket, winsock
from mysocket.s00_constants import INADDR_LOOPBACK
from output import terminal_log
from output.web.web_view import WebView, build_page

# port 不能用時提示的替代 port 跟失敗的那個不同就好
EXAMPLE_PORTS = (8080, 8000)


# 先用 mysocket 試綁一次 被別的程式佔用或被 Windows 保留的 port 會綁不到
def port_free(port: int) -> bool:
    try:
        with winsock(), MySocket() as probe:
            probe.bind(INADDR_LOOPBACK, port, exclusive=False)
    except (OSError, ValueError):
        return False
    return True


def run(lang: str = EN, web_port: int | None = None) -> None:
    web_port = web_port or int(load_json()["web_port"])
    if not port_free(web_port):
        example = next(port for port in EXAMPLE_PORTS if port != web_port)
        terminal_log.info("client", ui("web_port_busy", lang, port=web_port, example=example))
        return
    session = ClientSession(on_log=terminal_log.show)
    view = WebView(session)
    app = Flask(__name__, static_folder=str(theme.ASSETS), static_url_path="/assets")
    register(app, build_page(), lambda *_: view)

    url = f"http://{INADDR_LOOPBACK}:{web_port}"
    terminal_log.info("client", f"open browser {url}")
    webbrowser.open(url)
    try:
        app.run(host=INADDR_LOOPBACK, port=web_port, threaded=True)
    finally:
        session.close()
