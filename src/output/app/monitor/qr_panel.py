import tkinter as tk

from interface import theme
from interface.messages import ZH
from interface.ui_text import ui
from output.app.painter import Painter
from output.qr_code import qr_image

# 上緣和左邊的統計卡片對齊 上方留給語言按鈕
CENTER, TOP, QR_SIZE = 772, 76, 340


def draw_qr_panel(paint: Painter, data: dict, entry: tk.Entry, lang: str = ZH) -> None:
    target = data["target"]
    paint.rect(CENTER - QR_SIZE / 2, TOP, QR_SIZE, QR_SIZE, "#ffffff")
    paint.image(CENTER, TOP + QR_SIZE / 2, ("qr", target), lambda: qr_image(target, QR_SIZE - 8))
    paint.text(CENTER, TOP + QR_SIZE + 30, target, 18, theme.TEXT, bold=True, max_width=QR_SIZE + 20)
    paint.text(CENTER, TOP + QR_SIZE + 62, ui("qr_app_hint", lang), 12, theme.MUTED)
    paint.rect(CENTER - 140, TOP + QR_SIZE + 84, 200, 40, theme.PANEL)
    paint.canvas.create_window(CENTER - 40, TOP + QR_SIZE + 104, window=entry, width=184, height=28)
    tag = paint.new_tag()
    paint.rect(CENTER + 70, TOP + QR_SIZE + 84, 70, 40, theme.BOX, tag)
    paint.text(CENTER + 105, TOP + QR_SIZE + 104, ui("update", lang), 15, theme.BOX_TEXT, bold=True, tag=tag)
    paint.bind(tag, "target")
