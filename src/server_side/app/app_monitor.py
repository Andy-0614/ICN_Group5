from typing import TYPE_CHECKING

from env.lang import other_lang, remember_lang
from input.app.monitor_input import MonitorInput
from interface.messages import ZH
from output.app.monitor.monitor_window import MonitorWindow

if TYPE_CHECKING:
    from server_side.game_server import GameServer


def run(server: GameServer, lang: str = ZH) -> None:
    shown: dict = {}

    def redraw() -> None:
        shown["data"] = server.snapshot()
        shown["view"] = keys.view()
        window.render(shown["data"], *shown["view"])

    def refresh_if_changed() -> None:
        if server.snapshot() != shown.get("data") or keys.view() != shown.get("view"):
            redraw()

    window = MonitorWindow(on_action=lambda action: keys.on_action(action), lang=lang)

    def switch_lang() -> None:
        window.lang = other_lang(window.lang)
        remember_lang(window.lang)
    keys = MonitorInput(window.take_target, server.set_target, server.force_end, server.kick, on_change=redraw,
                        set_time_limit=server.set_time_limit, clear_board=server.clear_leaderboard,
                        on_lang=switch_lang, kick_all=server.kick_all, set_mode=server.set_mode)
    window.every(500, refresh_if_changed)
    window.run()
