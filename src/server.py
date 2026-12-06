import sys

sys.dont_write_bytecode = True

from importlib import import_module

from server_side.game_server import GameServer

MODES = {"cli": "server_side.cli.cli_monitor", "web": "server_side.web.web_monitor", "app": "server_side.app.app_monitor"}
WEB_TUNNELS = ("local", "cloudflare", "ngrok")
USAGE = "usage: uv run src/server.py [cli|web|app]  or  uv run src/server.py web [local|cloudflare|ngrok]"


def main(args: list[str]) -> None:
    mode, extra = (args[0], args[1:]) if args else ("cli", [])
    if mode not in MODES or (extra and (mode != "web" or extra[0] not in WEB_TUNNELS)) or len(extra) > 1:
        print(USAGE)
        return
    show = import_module(MODES[mode]).run
    GameServer().serve(lambda server: show(server, *extra))


if __name__ == "__main__":
    main(sys.argv[1:])
