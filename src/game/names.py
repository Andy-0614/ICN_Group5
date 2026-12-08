import re
import unicodedata
from collections.abc import Iterable

NAME_MAX = 12
NAME_COMMAND = "n"
DEFAULT_LABEL = re.compile(r"^(\d+\s*號\s*玩家|player\s*\d+)$", re.IGNORECASE)


def clean_name(text: str) -> str:
    return " ".join(text.split())


def name_key(name: str) -> str:
    return clean_name(name).casefold()


# 回傳錯誤種類 名字可以用時回傳 None 空字串代表清除名字
def name_error(name: str, taken: Iterable[str]) -> str | None:
    if not name:
        return None
    if len(name) > NAME_MAX:
        return "name_too_long"
    if any(unicodedata.category(char).startswith("C") for char in name):
        return "name_invalid"
    if DEFAULT_LABEL.match(name):
        return "name_reserved"
    if name_key(name) in {name_key(other) for other in taken}:
        return "name_taken"
    return None


def parse_name_command(text: str) -> str | None:
    head, _, rest = text.strip().partition(" ")
    if head.lower() != NAME_COMMAND:
        return None
    return clean_name(rest)


def player_label(number: int, name: str, zh: bool) -> str:
    if name:
        return name
    return f"{number} 號玩家" if zh else f"player {number}"
