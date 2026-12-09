import json
import os
import time
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent.parent / "config.json"
STATS = CONFIG.with_name("stats.json")
DEFAULTS = {
    "len": 4,
    "guess_delay": 3,
    "port": 2026,
    "web_port": 5000,
    "server_web_port": 80,
    "reconnect_grace": 60,
    "time_limit": 600,
    "last_target": "127.0.0.1:2026",
    "lang": "zh",
}
REPLACE_RETRIES, REPLACE_WAIT_SECONDS = 20, 0.05


def read_file(file: Path) -> dict:
    if not file.exists():
        return {}
    with open(file, "r", encoding="utf-8") as jsonfile:
        return json.load(jsonfile)


def load_json(file: Path = CONFIG) -> dict:
    return DEFAULTS | read_file(file)


def save_json(data: dict, file: Path = CONFIG) -> None:
    temp = file.with_name(f"{file.name}.{os.getpid()}.tmp")
    with open(temp, "w", encoding="utf-8") as jsonfile:
        json.dump(data, jsonfile, ensure_ascii=False, indent=4)
    for _ in range(REPLACE_RETRIES):
        try:
            os.replace(temp, file)
            return
        except PermissionError:
            time.sleep(REPLACE_WAIT_SECONDS)
    os.replace(temp, file)


def load_stats() -> dict:
    return read_file(STATS)


def save_stats(data: dict) -> None:
    save_json(data, STATS)


def update_json(changes: dict, file: Path = CONFIG) -> None:
    save_json(read_file(file) | changes, file)
