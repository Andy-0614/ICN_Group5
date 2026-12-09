from client_side.client_session import ClientSession
from input.cli.cli_input import ask_target, read_lines
from output import terminal_log
from output.cli.cli_view import CliView


def connect_with_prompt(session: ClientSession) -> bool:
    while True:
        target = ask_target(session.default_target)
        if target is None:
            return False
        if session.connect(target):
            return True


def run() -> None:
    view = CliView()
    session = ClientSession(on_log=terminal_log.show, on_change=view.show)
    if not connect_with_prompt(session):
        return
    terminal_log.info("client", "s ready (again to cancel) | digits guess | x leave round | r rejoin | q quit")
    try:
        read_lines(session.send)
    finally:
        session.close()
