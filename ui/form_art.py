"""Рисунки скинов корабля, шара, волны и НЛО.

Каждый рисунок — функция (d, n, c1, c2, rider): d — ImageDraw холста n×n,
c1 и c2 — цвета игрока, rider(box) — рисует кубик-пилота в рамке box.
Все рисунки придуманы для этой игры; чёрная обводка — как у кубиков.
"""

from PIL import Image, ImageDraw

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
GLASS = (190, 240, 255, 200)

DRAW = {}


def design(name):
    def register(func):
        DRAW[name] = func
        return func
    return register


def lw(n, k=0.045):
    return max(3, int(n * k))


def poly(d, n, pts, fill):
    d.polygon([(x * n, y * n) for x, y in pts], fill=tuple(fill[:3]) + (255,), outline=BLACK, width=lw(n))


def oval(d, n, box, fill, k=0.045):
    d.ellipse([v * n for v in box], fill=tuple(fill[:3]) + (255,) if len(fill) == 3 else fill, outline=BLACK,
              width=lw(n, k))


def rect(d, n, box, fill, r=0.0):
    d.rounded_rectangle([v * n for v in box], radius=r * n, fill=tuple(fill[:3]) + (255,), outline=BLACK,
                        width=lw(n))


def darker(c, k=0.7):
    return tuple(int(v * k) for v in c[:3])


def lighter(c, k=0.4):
    return tuple(int(v + (255 - v) * k) for v in c[:3])
