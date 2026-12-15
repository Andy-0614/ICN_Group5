import sys

sys.dont_write_bytecode = True

from importlib import import_module

from env.lang import pick_lang, split_lang_arg
from env.net_config import remember_mode, split_mode_arg
from server_side.game_server import GameServer

MODES = {"cli": "server_side.cli.cli_monitor", "web": "server_side.web.web_monitor", "app": "server_side.app.app_monitor"}
WEB_TUNNELS = ("local", "cloudflare", "ngrok")
USAGE = ("usage: uv run src/server.py [cli|web|app] [--lang zh|en] [--mode tcp|udp]  "
         "or  uv run src/server.py web [local|cloudflare|ngrok]")


# 網頁監控頁的語言跟著瀏覽器 cli 與 app 用 --lang 或上次的選擇 都沒有就跟系統
def main(args: list[str]) -> None:
    args, choice = split_lang_arg(args)
    args, net_mode = split_mode_arg(args)
    mode, extra = (args[0], args[1:]) if args else ("cli", [])
    bad_extra = extra and (mode != "web" or extra[0] not in WEB_TUNNELS)
    if mode not in MODES or bad_extra or len(extra) > 1 or choice == "" or net_mode == "":
        print(USAGE)
        return
    if net_mode:
        remember_mode(net_mode)
    show = import_module(MODES[mode]).run
    if mode == "web":
        GameServer().serve(lambda server: show(server, *extra))
        return
    lang = pick_lang(choice)
    GameServer().serve(lambda server: show(server, lang))


if __name__ == "__main__":
    main(sys.argv[1:])
