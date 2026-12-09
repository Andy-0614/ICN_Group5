import tkinter as tk
from collections.abc import Callable

from env.config_file import load_json, update_json
from interface import theme
from interface.ui_text import next_lang, pick_lang, ui
from output.app.monitor.qr_panel import draw_qr_panel
from output.app.monitor.rank_panel import draw_rank
from output.app.monitor.stats_panel import draw_stats
from output.app.painter import Painter, prepare_windows, set_window_icon

WIDTH, HEIGHT = 980, 580
LANG_BUTTON = (514, 40, 80, 34)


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
        self.lang = pick_lang(str(load_json().get("lang", "")))
        self.target_entry = tk.Entry(self.root, font=(theme.FONT_FAMILY, 12), bg=theme.PANEL, fg=theme.TEXT,
                                     insertbackground=theme.TEXT, relief="flat")
        self.target_entry.bind("<Return>", lambda _: on_action("target"))

    def toggle_lang(self) -> None:
        self.lang = next_lang(self.lang)
        update_json({"lang": self.lang})

    def take_target(self) -> str:
        text = self.target_entry.get().strip()
        self.target_entry.delete(0, "end")
        return text

    def render(self, data: dict, show_answer: bool) -> None:
        self.canvas.delete("all")
        self.paint.text(28, 40, "1A2B Monitor", 28, theme.TEXT, anchor="w", bold=True)
        self._lang_button()
        draw_stats(self.paint, data, show_answer, self.lang)
        draw_rank(self.paint, data, self.lang)
        draw_qr_panel(self.paint, data, self.target_entry, self.lang)

    def _lang_button(self) -> None:
        center_x, center_y, width, height = LANG_BUTTON
        tag = self.paint.new_tag()
        self.paint.rect(center_x - width / 2, center_y - height / 2, width, height, theme.PANEL, tag, radius=8)
        self.paint.icon_text(center_x, center_y, "globe", ui("lang_button", self.lang), 13, theme.MUTED, tag=tag)
        self.paint.bind(tag, "lang")

    def every(self, ms: int, task: Callable[[], None]) -> None:
        def tick() -> None:
            task()
            self.root.after(ms, tick)
        self.root.after(0, tick)

    def run(self) -> None:
        self.root.mainloop()
