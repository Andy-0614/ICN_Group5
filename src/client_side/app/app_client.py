import threading

from client_side.client_session import ClientSession
from input.app.app_input import AppInput
from output import terminal_log
from output.app.app_window import AppWindow


def run() -> None:
    session = ClientSession(on_log=terminal_log.show)
    state = session.state
    seen_version, seen_round = -1, 0

    def in_background(task, *args) -> None:
        threading.Thread(target=task, args=args, daemon=True).start()

    def redraw() -> None:
        with session.lock:
            window.render(state, keys.typed, keys.view, keys.marks, keys.menu_open, keys.rules)

    def close() -> None:
        session.close()
        window.destroy()

    def on_action(action: str) -> None:
        if action == "lang" and not keys.rules:
            window.toggle_lang()
            redraw()
        elif action != "lang":
            keys.on_action(action)

    window = AppWindow(on_action=on_action, default_target=session.default_target)
    keys = AppInput(window.root, state,
                    on_submit=lambda text: in_background(session.send, text),
                    on_connect=lambda: in_background(session.connect, window.target_text()),
                    on_exit=close,
                    on_change=redraw)

    def poll_session() -> None:
        nonlocal seen_version, seen_round
        with session.lock:
            if session.version == seen_version:
                return
            seen_version = session.version
            if state.round != seen_round:
                seen_round = state.round
                keys.clear()
        redraw()

    window.on_close(close)
    window.every(100, poll_session)
    redraw()
    window.run()
