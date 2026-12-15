import ctypes
import sys
import tkinter as tk
from collections.abc import Callable
from itertools import count

from PIL import Image, ImageTk

from interface import theme
from output.app.raster import rounded_rect, text_image
from output.app.svg_icons import render as render_icon
from output.app_icon import APP_SIZES, app_icon


CLICK_SLOP, SWIPE_PX = 10, 60
# 按下去往下沉 2 px 放開回彈 只動位置不改顏色
PRESS_DROP = 2
ICON_SCALE, ICON_GAP = 1.2, 0.5
TEXT_ALIGN = {"w": "left", "e": "right"}
TIP_PREFIX, TIP_BOX = "tip_", "tipbox"
TIP_SIZE, TIP_PAD, TIP_H, TIP_LINE, TIP_OFFSET_X, TIP_OFFSET_Y = 11, 8, 22, 15, 12, 16


def prepare_windows() -> None:
    if sys.platform != "win32":
        return
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    ctypes.windll.gdi32.AddFontResourceExW(str(theme.FONT_FILE), 0x10, 0)


def set_window_icon(root: tk.Tk) -> None:
    root.icon_photos = [ImageTk.PhotoImage(app_icon(size), master=root) for size in APP_SIZES]
    root.iconphoto(True, *reversed(root.icon_photos))


class Painter:
    def __init__(self, canvas: tk.Canvas, on_action: Callable[[str], None]) -> None:
        self.canvas = canvas
        self.on_action = on_action
        self.photos: dict[tuple, ImageTk.PhotoImage] = {}
        self.tags = count()
        self.press = (0, 0)
        self.pressed_tag = ""
        canvas.bind("<ButtonPress-1>", self._remember_press)
        canvas.bind("<ButtonRelease-1>", self._release_press, add="+")
        # 滑鼠停在帶有 tip_ 開頭 tag 的項目上 就在旁邊浮出 tag 後面的名稱
        self.pointer: tuple[int, int] | None = None
        self.tips: dict[str, str] = {}
        canvas.bind("<Motion>", self._on_motion)
        canvas.bind("<Leave>", self._on_leave)

    def _on_motion(self, event: tk.Event) -> None:
        self.pointer = (event.x, event.y)
        self.show_tip()

    def _on_leave(self, _: tk.Event) -> None:
        self.pointer = None
        self.canvas.delete(TIP_BOX)

    # 重畫後也要呼叫 因為畫面清空時浮出的字也被清掉了 但滑鼠可能還停在原處
    def show_tip(self) -> None:
        self.canvas.delete(TIP_BOX)
        if self.pointer is None:
            return
        x, y = self.pointer
        names = [tag[len(TIP_PREFIX):] for item in self.canvas.find_overlapping(x, y, x, y)
                 for tag in self.canvas.gettags(item) if tag.startswith(TIP_PREFIX)]
        if not names:
            return
        label = self.tips.get(names[-1], names[-1])
        width = text_image(label, TIP_SIZE, theme.BG).width + 2 * TIP_PAD
        height = TIP_H + (label.count("\n")) * TIP_LINE
        left = min(x + TIP_OFFSET_X, self.canvas.winfo_width() - width - 4)
        top = y + TIP_OFFSET_Y
        self.rect(left, top, width, height, theme.TEXT, TIP_BOX, radius=6)
        self.text(left + width / 2, top + height / 2, label, TIP_SIZE, theme.BG, tag=TIP_BOX)

    def text_width(self, text: str, size: int) -> int:
        return text_image(text, size, theme.MUTED, False, "left").width

    def _remember_press(self, event: tk.Event) -> None:
        self.press = (event.x, event.y)

    def drag(self, event: tk.Event) -> tuple[int, int]:
        return event.x - self.press[0], event.y - self.press[1]

    def on_swipe(self, callback: Callable[[], None]) -> None:
        def release(event: tk.Event) -> None:
            dx, dy = self.drag(event)
            if abs(dx) >= SWIPE_PX and abs(dx) > abs(dy):
                callback()
        self.canvas.bind("<ButtonRelease-1>", release, add="+")

    def _sink(self, tag: str) -> None:
        self._release_press()
        self.canvas.move(tag, 0, PRESS_DROP)
        self.pressed_tag = tag

    def _release_press(self, _: tk.Event | None = None) -> None:
        if not self.pressed_tag:
            return
        self.canvas.move(self.pressed_tag, 0, -PRESS_DROP)
        self.pressed_tag = ""

    def _click(self, event: tk.Event, action: str) -> None:
        dx, dy = self.drag(event)
        if abs(dx) < CLICK_SLOP and abs(dy) < CLICK_SLOP:
            self.on_action(action)

    def icon_button(self, x: float, y: float, icon: str, size: int, color: str, action: str) -> None:
        tag = self.new_tag()
        self.image(x, y, ("icon", icon, size, color), lambda: render_icon(icon, size, color), tag=tag)
        self.bind(tag, action)

    def text(self, x: float, y: float, text: str, size: int, color: str, anchor: str = "center",
             bold: bool = False, tag: str = "", max_width: float = 0) -> None:
        if not text:
            return
        align = TEXT_ALIGN.get(anchor[-1], "center")
        while max_width and size > 9 and text_image(text, size, color, bold, align).width > max_width:
            size -= 1
        self.image(x, y, ("text", text, size, color, bold, align), lambda: text_image(text, size, color, bold, align),
                   anchor=anchor, tag=tag)

    def icon_text(self, x: float, y: float, icon: str, text: str, size: int, color: str,
                  bold: bool = True, tag: str = "") -> None:
        icon_size = round(size * ICON_SCALE)
        gap = round(size * ICON_GAP)
        total = icon_size + gap + text_image(text, size, color, bold).width
        left = x - total / 2
        self.image(left + icon_size / 2, y, ("icon", icon, icon_size, color),
                   lambda: render_icon(icon, icon_size, color), tag=tag)
        self.text(left + icon_size + gap, y, text, size, color, anchor="w", bold=bold, tag=tag)

    def rect(self, x: float, y: float, width: int, height: int, color: str, tag: str = "", radius: int = 12) -> None:
        self.image(x, y, ("rect", width, height, color, radius), lambda: rounded_rect(width, height, radius, color),
                   anchor="nw", tag=tag)

    def image(self, x: float, y: float, key: tuple, make: Callable[[], Image.Image],
              anchor: str = "center", tag: str = "") -> None:
        if key not in self.photos:
            self.photos[key] = ImageTk.PhotoImage(make())
        self.canvas.create_image(x, y, image=self.photos[key], anchor=anchor, tags=tag)

    def line(self, x1: float, y: float, x2: float, color: str) -> None:
        self.canvas.create_line(x1, y, x2, y, fill=color)

    # 延遲文字常常換 圖片快取會一直變大 在畫面清空後超過上限就整批丟掉 因為這時沒有東西在用它們
    def trim(self, limit: int = 1500) -> None:
        if len(self.photos) > limit:
            self.photos.clear()

    def new_tag(self) -> str:
        return f"item{next(self.tags)}"

    def bind(self, tag: str, action: str) -> None:
        self.canvas.tag_bind(tag, "<ButtonPress-1>", lambda _: self._sink(tag))
        self.canvas.tag_bind(tag, "<ButtonRelease-1>", lambda event: self._click(event, action))
        self.canvas.tag_bind(tag, "<Enter>", lambda _: self.canvas.config(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>", lambda _: self.canvas.config(cursor=""))
