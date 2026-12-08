import tkinter as tk
from collections.abc import Callable

from interface import theme
from input.app.monitor_input import BOARD_TAB, PLAYERS_TAB, RANK_TAB
from output.app.monitor.board_panel import draw_board
from output.app.monitor.controls import draw_end_button, draw_tabs, draw_time_limit
from output.app.monitor.players_panel import draw_players
from output.app.monitor.qr_panel import draw_qr_panel
from output.app.monitor.rank_panel import draw_rank
from output.app.monitor.stats_panel import draw_stats
from output.app.painter import Painter, prepare_windows, set_window_icon

WIDTH, HEIGHT = 980, 620
TABS = ((RANK_TAB, "本局排名"), (PLAYERS_TAB, "連線玩家"), (BOARD_TAB, "累積排行"))


class MonitorWindow:
    def __init__(self, on_action: Callable[[str], None]) -> None:
        prepare_windows()
        self.root = tk.Tk()
        self.root.title("1A2B Monitor")
        set_window_icon(self.root)
        self.root.configure(bg=theme.BG)
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=WIDTH, height=HEIGHT, bg=theme.BG, highlightthickness=0)
        self.canvas.pack()
        self.paint = Painter(self.canvas, on_action)
        self.target_entry = tk.Entry(self.root, font=(theme.FONT_FAMILY, 12), bg=theme.PANEL, fg=theme.TEXT,
                                     insertbackground=theme.TEXT, relief="flat")
        self.target_entry.bind("<Return>", lambda _: on_action("target"))

    def take_target(self) -> str:
        text = self.target_entry.get().strip()
        self.target_entry.delete(0, "end")
        return text

    def render(self, data: dict, show_answer: bool, tab: str, armed: frozenset[str]) -> None:
        self.canvas.delete("all")
        self.paint.text(28, 40, "1A2B Monitor", 28, theme.TEXT, anchor="w", bold=True)
        draw_end_button(self.paint, data["on"], "end" in armed)
        draw_stats(self.paint, data, show_answer)
        draw_tabs(self.paint, TABS, tab)
        draw_time_limit(self.paint, data["time_limit"])
        if tab == PLAYERS_TAB:
            draw_players(self.paint, data, armed)
        elif tab == BOARD_TAB:
            draw_board(self.paint, data, armed)
        else:
            draw_rank(self.paint, data)
        draw_qr_panel(self.paint, data, self.target_entry)

    def every(self, ms: int, task: Callable[[], None]) -> None:
        def tick() -> None:
            task()
            self.root.after(ms, tick)
        self.root.after(0, tick)

    def run(self) -> None:
        self.root.mainloop()
