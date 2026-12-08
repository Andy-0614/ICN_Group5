import sys

sys.dont_write_bytecode = True

from importlib import import_module

from env.lang import pick_lang, split_lang_arg

MODES = {"cli": "client_side.cli.cli_client", "web": "client_side.web.web_client", "app": "client_side.app.app_client"}
USAGE = "usage: uv run src/client.py [cli|web|app] [web_port] [--lang zh|en]"


# 網頁介面的語言跟著瀏覽器 cli 與 app 用 --lang 或上次的選擇 都沒有就跟系統
def main(args: list[str]) -> None:
    args, choice = split_lang_arg(args)
    mode = args[0] if args else "cli"
    if mode not in MODES or choice == "":
        print(USAGE)
        return
    client = import_module(MODES[mode])
    lang = pick_lang(choice)
    if mode == "web":
        client.run(int(args[1]) if len(args) > 1 else None)
    else:
        client.run(lang)


if __name__ == "__main__":
    main(sys.argv[1:])
