from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ICONS = ASSETS / "icons"
FONTS = ASSETS / "fonts"
FONT_FILE = FONTS / "NotoSansTC-VF.ttf"
FONT_FAMILY = "Noto Sans TC"
FONT_WEIGHT = {False: 400, True: 700}

OUTER = "#efe5d6"
BG = "#fbf7f0"
PANEL = "#f3eadd"
LINE = "#e5d7c5"
TEXT = "#4a3a2e"
MUTED = "#9c8775"
BOX = "#e8c7a2"
BOX_DISABLED = "#ece2d5"
BOX_TEXT = "#4a3a2e"
KEY = "#f1e5d5"
PLAYER = "#b0643a"
ACCENT = "#d9915c"
MAYBE = "#6f9a5a"
EXCLUDED = "#cf6a45"
WARN = "#b97a35"
ERROR = "#c25640"
# 選單後面半透明的遮罩
SHADE = "#4a3a2e66"
