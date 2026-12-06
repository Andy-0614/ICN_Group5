import webbrowser

from flask import Flask

from client_side.client_session import ClientSession
from env.config_file import load_json
from input.web.web_routes import register
from interface import theme
from output import terminal_log
from output.web.web_view import WebView, build_page


def run(web_port: int | None = None) -> None:
    config = load_json()
    web_port = web_port or int(config["web_port"])
    session = ClientSession(on_log=terminal_log.show)
    view = WebView(session)
    app = Flask(__name__, static_folder=str(theme.ASSETS), static_url_path="/assets")
    register(app, build_page(), lambda *_: view)

    url = f"http://127.0.0.1:{web_port}"
    terminal_log.info("client", f"open browser {url}")
    webbrowser.open(url)
    try:
        app.run(host="127.0.0.1", port=web_port, threaded=True)
    finally:
        session.close()
