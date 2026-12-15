import tkinter as tk
from collections.abc import Callable

from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from input.app.monitor_input import BOARD_TAB, PLAYERS_TAB, RANK_TAB
from output.app.monitor.board_panel import draw_board
from output.app.monitor.controls import draw_end_button, draw_kick_all_button, draw_tabs, draw_time_limit
from output.app.monitor.players_panel import draw_players
from output.app.monitor.qr_panel import CENTER as QR_CENTER, QR_SIZE, draw_qr_panel
from output.app.monitor.rank_panel import draw_rank
from output.app.monitor.stats_panel import draw_stats
from output.app.painter import Painter, prepare_windows, set_window_icon

WIDTH, HEIGHT = 980, 620
TABS = ((RANK_TAB, "tab_rank"), (PLAYERS_TAB, "tab_players"), (BOARD_TAB, "tab_board"))
TITLE, TITLE_X, TITLE_Y, TITLE_SIZE = "1A2B Monitor", 28, 40, 28
# 語言按鈕在右上角 和 QR code 右緣對齊 標題旁邊放的是強制結束與讓所有人斷線
LANG_W, LANG_H = 56, 28
LANG_LEFT, LANG_Y = QR_CENTER + QR_SIZE / 2 - LANG_W, TITLE_Y


class MonitorWindow:
    def __init__(self, on_action: Callable[[str], None], lang: str = ZH) -> None:
        prepare_windows()
        self.lang = lang
        self.root = tk.Tk()
        self.root.title(TITLE)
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
        self.paint.trim()
        self.paint.text(TITLE_X, TITLE_Y, TITLE, TITLE_SIZE, theme.TEXT, anchor="w", bold=True)
        self._lang_button()
        draw_end_button(self.paint, data["on"], "end" in armed, self.lang)
        draw_kick_all_button(self.paint, data["connected"], "kick_all" in armed, self.lang)
        draw_stats(self.paint, data, show_answer, self.lang, armed)
        draw_tabs(self.paint, tuple((name, ui(key, self.lang)) for name, key in TABS), tab)
        draw_time_limit(self.paint, data["time_limit"], self.lang)
        if tab == PLAYERS_TAB:
            draw_players(self.paint, data, armed, self.lang)
        elif tab == BOARD_TAB:
            draw_board(self.paint, data, armed, self.lang)
        else:
            draw_rank(self.paint, data, self.lang)
        draw_qr_panel(self.paint, data, self.target_entry, self.lang)
        self.paint.show_tip()

    # 右上角切換語言 顯示的是另一種語言的名稱
    def _lang_button(self) -> None:
        tag = self.paint.new_tag()
        self.paint.rect(LANG_LEFT, LANG_Y - LANG_H / 2, LANG_W, LANG_H, theme.PANEL, tag, radius=8)
        self.paint.text(LANG_LEFT + LANG_W / 2, LANG_Y, ui("lang_toggle", self.lang), 13, theme.TEXT, bold=True, tag=tag)
        self.paint.bind(tag, "lang")

    def every(self, ms: int, task: Callable[[], None]) -> None:
        def tick() -> None:
            task()
            self.root.after(ms, tick)
        self.root.after(0, tick)

    def run(self) -> None:
        self.root.mainloop()
