import io

import segno
from PIL import Image

QUIET_ZONE = 4
DARK, LIGHT = "#000000", "#ffffff"


def make_qr(text: str) -> segno.QRCode:
    return segno.make_qr(text, error="m")


def qr_svg(text: str) -> str:
    buffer = io.BytesIO()
    make_qr(text).save(buffer, kind="svg", scale=12, border=QUIET_ZONE, dark=DARK, light=LIGHT)
    return buffer.getvalue().decode("utf-8")


def qr_image(text: str, max_size: int) -> Image.Image:
    qr = make_qr(text)
    scale = max(1, max_size // qr.symbol_size(border=QUIET_ZONE)[0])
    buffer = io.BytesIO()
    qr.save(buffer, kind="png", scale=scale, border=QUIET_ZONE, dark=DARK, light=LIGHT)
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")
