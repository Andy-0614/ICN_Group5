from typing import TYPE_CHECKING

from input.app.monitor_input import MonitorInput
from output.app.monitor.monitor_window import MonitorWindow

if TYPE_CHECKING:
    from server_side.game_server import GameServer


def run(server: "GameServer") -> None:
    shown: dict = {}

    def redraw() -> None:
        shown["data"] = server.snapshot()
        shown["view"] = keys.view()
        window.render(shown["data"], *shown["view"])

    def refresh_if_changed() -> None:
        if server.snapshot() != shown.get("data") or keys.view() != shown.get("view"):
            redraw()

    window = MonitorWindow(on_action=lambda action: keys.on_action(action))
    keys = MonitorInput(window.take_target, server.set_target, server.force_end, server.kick, on_change=redraw,
                        set_time_limit=server.set_time_limit, clear_board=server.clear_leaderboard)
    window.every(500, refresh_if_changed)
    window.run()
