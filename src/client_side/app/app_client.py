import threading

from client_side.client_session import ClientSession
from env.lang import other_lang, remember_lang
from game.names import NAME_COMMAND
from input.app.app_input import AppInput
from output import terminal_log
from output.app.app_window import AppWindow
from output.labels import timer_label


def run(lang: str) -> None:
    session = ClientSession(on_log=terminal_log.show)
    state = session.state
    seen_version, seen_round, seen_timer = -1, 0, ""

    def in_background(task, *args) -> None:
        threading.Thread(target=task, args=args, daemon=True).start()

    def redraw() -> None:
        with session.lock:
            window.render(state, keys.typed, keys.view, keys.marks, keys.confirm.armed_keys(), keys.rules)

    def close() -> None:
        session.close()
        window.destroy()

    window = AppWindow(on_action=lambda action: keys.on_action(action), default_target=session.default_target,
                       lang=lang)

    def switch_lang() -> None:
        window.lang = other_lang(window.lang)
        remember_lang(window.lang)
    keys = AppInput(window.root, state,
                    on_submit=lambda text: in_background(session.send, text),
                    on_connect=lambda: in_background(session.connect, window.target_text()),
                    on_exit=close,
                    on_change=redraw,
                    on_rename=lambda: in_background(session.send, f"{NAME_COMMAND} {window.name_text()}"),
                    on_lang=switch_lang)

    def poll_session() -> None:
        nonlocal seen_version, seen_round, seen_timer
        with session.lock:
            timer = timer_label(state, window.lang)
            if session.version == seen_version and timer == seen_timer:
                return
            seen_version, seen_timer = session.version, timer
            if state.round != seen_round:
                seen_round = state.round
                keys.clear()
        redraw()

    window.on_close(close)
    window.every(100, poll_session)
    redraw()
    window.run()
