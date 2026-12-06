import sys

sys.dont_write_bytecode = True

from importlib import import_module

MODES = {"cli": "client_side.cli.cli_client", "web": "client_side.web.web_client", "app": "client_side.app.app_client"}
USAGE = "usage: uv run src/client.py [cli|web|app] [web_port]"


def main(args: list[str]) -> None:
    mode = args[0] if args else "cli"
    if mode not in MODES:
        print(USAGE)
        return
    client = import_module(MODES[mode])
    if mode == "web":
        client.run(int(args[1]) if len(args) > 1 else None)
    else:
        client.run()


if __name__ == "__main__":
    main(sys.argv[1:])
