from client_side.client_session import ClientSession
from input.cli.cli_input import ask_target, read_lines
from input.confirm_guard import CONFIRM_SECONDS, LEAVE_COMMANDS, ConfirmGuard
from interface.messages import EN, render_kind
from interface.ui_text import ui
from output import terminal_log
from output.cli.cli_view import CliView


def connect_with_prompt(session: ClientSession, lang: str = EN) -> bool:
    while True:
        target = ask_target(session.default_target, lang)
        if target is None:
            return False
        if session.connect(target):
            return True


# x 與 q 要在時限內輸入兩次才會送出 避免手滑
def confirmed_sender(session: ClientSession, lang: str = EN):
    guard = ConfirmGuard()

    def on_line(text: str) -> bool:
        command = text.strip().lower()
        if command in LEAVE_COMMANDS and not guard.confirm(command):
            terminal_log.show("  " + render_kind(f"confirm_{command}", {"seconds": CONFIRM_SECONDS}, lang))
            return True
        return session.send(text)

    return on_line


def run(lang: str = EN) -> None:
    view = CliView(lang)
    session = ClientSession(on_log=terminal_log.show, on_change=view.show)
    if not connect_with_prompt(session, lang):
        return
    terminal_log.info("client", ui("cli_help", lang))
    try:
        read_lines(confirmed_sender(session, lang))
    finally:
        session.close()
