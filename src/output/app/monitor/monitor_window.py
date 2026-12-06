import tkinter as tk
from collections.abc import Callable

from interface import theme
from output.app.monitor.qr_panel import draw_qr_panel
from output.app.monitor.rank_panel import draw_rank
from output.app.monitor.stats_panel import draw_stats
from output.app.painter import Painter, prepare_windows, set_window_icon

WIDTH, HEIGHT = 980, 580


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

    def render(self, data: dict, show_answer: bool) -> None:
        self.canvas.delete("all")
        self.paint.text(28, 40, "1A2B Monitor", 28, theme.TEXT, anchor="w", bold=True)
        draw_stats(self.paint, data, show_answer)
        draw_rank(self.paint, data)
        draw_qr_panel(self.paint, data, self.target_entry)

    def every(self, ms: int, task: Callable[[], None]) -> None:
        def tick() -> None:
            task()
            self.root.after(ms, tick)
        self.root.after(0, tick)

    def run(self) -> None:
        self.root.mainloop()
