import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent.parent / "config.json"
DEFAULTS = {
    "len": 4,
    "guess_delay": 3,
    "port": 2026,
    "web_port": 5000,
    "server_web_port": 80,
    "last_target": "127.0.0.1:2026",
}


def read_file(file: Path) -> dict:
    with open(file, "r", encoding="utf-8") as jsonfile:
        return json.load(jsonfile)


def load_json(file: Path = CONFIG) -> dict:
    return DEFAULTS | read_file(file)


def save_json(data: dict, file: Path = CONFIG) -> None:
    with open(file, "w", encoding="utf-8") as jsonfile:
        json.dump(data, jsonfile, ensure_ascii=False, indent=4)


def update_json(changes: dict, file: Path = CONFIG) -> None:
    save_json(read_file(file) | changes, file)
