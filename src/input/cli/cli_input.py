from collections.abc import Callable

from interface.messages import EN
from interface.ui_text import ui


def ask_target(default: str, lang: str = EN) -> str | None:
    try:
        text = input(ui("cli_target", lang, default=default)).strip()
    except (KeyboardInterrupt, EOFError):
        return None
    return text or default


def read_lines(on_line: Callable[[str], bool]) -> None:
    try:
        while True:
            text = input().strip()
            if text and not on_line(text):
                return
    except (KeyboardInterrupt, EOFError):
        return
