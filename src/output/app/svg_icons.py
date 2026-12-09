import math
import re
import xml.etree.ElementTree as ET
from functools import lru_cache

from PIL import Image, ImageDraw

from interface.theme import ICONS


_TOKEN = re.compile(r"[MmLlHhVvAaCcZz]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _arc(x1, y1, rx, ry, phi, large, sweep, x2, y2, steps=16):
    if rx == 0 or ry == 0:
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    p = math.radians(phi)
    c, s = math.cos(p), math.sin(p)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = c * dx + s * dy, -s * dx + c * dy
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2

    def angle(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)

    ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    t1, dt = angle(1, 0, ux, uy), angle(ux, uy, vx, vy)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    points = []
    for k in range(1, steps + 1):
        t = t1 + dt * k / steps
        px, py = rx * math.cos(t), ry * math.sin(t)
        points.append((c * px - s * py + cx, s * px + c * py + cy))
    return points


# 三次貝茲曲線 切成幾段直線來畫
def _cubic(x0, y0, x1, y1, x2, y2, x3, y3, steps=16):
    points = []
    for k in range(1, steps + 1):
        t = k / steps
        u = 1 - t
        points.append((u ** 3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3,
                       u ** 3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3))
    return points


def _path(d: str) -> list[list[tuple[float, float]]]:
    tokens = _TOKEN.findall(d)
    i, cmd = 0, ""
    x = y = sx = sy = 0.0
    subpaths, current = [], []

    def num() -> float:
        nonlocal i
        value = float(tokens[i])
        i += 1
        return value

    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                if current:
                    current.append((sx, sy))
                    subpaths.append(current)
                    current = []
                x, y = sx, sy
                continue
        rel, c = cmd.islower(), cmd.upper()
        if c == "M":
            nx, ny = num(), num()
            if rel:
                nx, ny = nx + x, ny + y
            if current:
                subpaths.append(current)
            current = [(nx, ny)]
            x, y = sx, sy = nx, ny
            cmd = "l" if rel else "L"
        elif c == "L":
            nx, ny = num(), num()
            x, y = (nx + x, ny + y) if rel else (nx, ny)
            current.append((x, y))
        elif c == "H":
            nx = num()
            x = nx + x if rel else nx
            current.append((x, y))
        elif c == "V":
            ny = num()
            y = ny + y if rel else ny
            current.append((x, y))
        elif c == "A":
            rx, ry, rot, large, sweep, nx, ny = (num() for _ in range(7))
            if rel:
                nx, ny = nx + x, ny + y
            current += _arc(x, y, rx, ry, rot, large, sweep, nx, ny)
            x, y = nx, ny
        elif c == "C":
            x1, y1, x2, y2, nx, ny = (num() for _ in range(6))
            if rel:
                x1, y1, x2, y2, nx, ny = x1 + x, y1 + y, x2 + x, y2 + y, nx + x, ny + y
            current += _cubic(x, y, x1, y1, x2, y2, nx, ny)
            x, y = nx, ny
        else:
            raise ValueError(f"unsupported path command {cmd}")
    if current:
        subpaths.append(current)
    return subpaths


def _rect(el: ET.Element) -> str:
    x, y = float(el.get("x", 0)), float(el.get("y", 0))
    w, h = float(el.get("width")), float(el.get("height"))
    r = float(el.get("rx", 0))
    return (f"M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}"
            f"A{r} {r} 0 0 1 {x + w - r} {y + h}H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}"
            f"V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z")


# 圓形 用兩段半圓弧畫
def _circle(el) -> str:
    cx, cy, r = float(el.get("cx")), float(el.get("cy")), float(el.get("r"))
    return f"M{cx - r} {cy}A{r} {r} 0 1 0 {cx + r} {cy}A{r} {r} 0 1 0 {cx - r} {cy}Z"


@lru_cache
def _shapes(name: str) -> list[list[tuple[float, float]]]:
    root = ET.parse(ICONS / f"{name}.svg").getroot()
    shapes = []
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "path":
            shapes += _path(el.get("d"))
        elif tag == "rect":
            shapes += _path(_rect(el))
        elif tag == "circle":
            shapes += _path(_circle(el))
    return shapes


@lru_cache
def render(name: str, size: int, color: str) -> Image.Image:
    scale = 8
    px = size * scale
    k = px / 24
    image = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    width = 2 * k
    r = width / 2
    for shape in _shapes(name):
        points = [(sx * k, sy * k) for sx, sy in shape]
        if len(points) > 1:
            draw.line(points, fill=color, width=round(width))
        for cx, cy in points:
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    return image.resize((size, size), Image.LANCZOS)

