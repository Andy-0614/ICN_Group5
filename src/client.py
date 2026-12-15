import sys

sys.dont_write_bytecode = True

from importlib import import_module

from env.lang import pick_lang, split_lang_arg
from env.net_config import remember_mode, split_mode_arg

MODES = {"cli": "client_side.cli.cli_client", "web": "client_side.web.web_client", "app": "client_side.app.app_client"}
USAGE = "usage: uv run src/client.py [cli|web|app] [web_port] [--lang zh|en] [--mode tcp|udp]"


# 網頁介面的語言跟著瀏覽器 cli 與 app 用 --lang 或上次的選擇 都沒有就跟系統
def main(args: list[str]) -> None:
    args, choice = split_lang_arg(args)
    args, net_mode = split_mode_arg(args)
    mode, extra = (args[0], args[1:]) if args else ("cli", [])
    bad_extra = extra and (mode != "web" or len(extra) > 1 or not extra[0].isdigit())
    if mode not in MODES or bad_extra or choice == "" or net_mode == "":
        print(USAGE)
        return
    if net_mode:
        remember_mode(net_mode)
    client = import_module(MODES[mode])
    lang = pick_lang(choice)
    client.run(lang, *map(int, extra))


if __name__ == "__main__":
    main(sys.argv[1:])
