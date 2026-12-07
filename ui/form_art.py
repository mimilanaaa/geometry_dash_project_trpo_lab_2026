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


def band(d, n, box, x0, x1, fill):
    """Вертикальная полоса внутри овала box (для полосок пчелы и т.п.)."""
    import math
    l, t, r, b = box
    cx, cy, rx, ry = (l + r) / 2, (t + b) / 2, (r - l) / 2, (b - t) / 2
    top, bottom = [], []
    steps = 12
    for i in range(steps + 1):
        x = x0 + (x1 - x0) * i / steps
        k = max(0.0, 1 - ((x - cx) / rx) ** 2)
        h = ry * math.sqrt(k)
        top.append((x * n, (cy - h) * n))
        bottom.append((x * n, (cy + h) * n))
    d.polygon(top + bottom[::-1], fill=tuple(fill[:3]) + (255,))


def flame(d, n, x, y0, y1):
    """Огонёк двигателя, вылетающий влево."""
    mid = (y0 + y1) / 2
    d.polygon([(x * n, y0 * n), ((x - 0.1) * n, mid * n), (x * n, y1 * n)], fill=(255, 150, 30, 255))
    d.polygon([(x * n, (y0 + 0.02) * n), ((x - 0.05) * n, mid * n), (x * n, (y1 - 0.02) * n)],
              fill=(255, 240, 120, 255))


# --- корабли ---

@design("ship_rocket")
def ship_rocket(d, n, c1, c2, rider):
    poly(d, n, [(0.08, 0.6), (0.2, 0.6), (0.08, 0.44)], darker(c1))
    poly(d, n, [(0.08, 0.86), (0.2, 0.86), (0.06, 0.98)], darker(c1))
    rider((0.3 * n, 0.22 * n, 0.64 * n, 0.56 * n))
    rect(d, n, (0.08, 0.56, 0.84, 0.9), c1, 0.16)
    poly(d, n, [(0.82, 0.57), (0.99, 0.73), (0.82, 0.89)], c2)
    d.rectangle([0.14 * n, 0.7 * n, 0.8 * n, 0.76 * n], fill=tuple(c2) + (255,))
    for x in (0.26, 0.44, 0.62):
        oval(d, n, (x - 0.035, 0.62, x + 0.035, 0.69), lighter(c2, 0.5), 0.02)


@design("ship_jet")
def ship_jet(d, n, c1, c2, rider):
    poly(d, n, [(0.04, 0.68), (0.16, 0.66), (0.08, 0.46)], darker(c1))
    rider((0.36 * n, 0.3 * n, 0.66 * n, 0.6 * n))
    poly(d, n, [(0.02, 0.66), (0.78, 0.6), (0.99, 0.7), (0.78, 0.8), (0.02, 0.78)], c1)
    poly(d, n, [(0.3, 0.74), (0.56, 0.74), (0.38, 0.97), (0.22, 0.97)], c2)
    d.line([0.08 * n, 0.72 * n, 0.9 * n, 0.7 * n], fill=tuple(lighter(c1)) + (255,), width=lw(n, 0.02))
    flame(d, n, 0.02, 0.67, 0.77)


@design("ship_paper")
def ship_paper(d, n, c1, c2, rider):
    rider((0.32 * n, 0.24 * n, 0.64 * n, 0.56 * n))
    poly(d, n, [(0.02, 0.6), (0.98, 0.7), (0.02, 0.94), (0.24, 0.72)], c1)
    poly(d, n, [(0.24, 0.72), (0.98, 0.7), (0.38, 0.86)], c2)
    d.line([0.24 * n, 0.72 * n, 0.98 * n, 0.7 * n], fill=BLACK, width=lw(n, 0.025))


@design("ship_shark")
def ship_shark(d, n, c1, c2, rider):
    poly(d, n, [(0.66, 0.62), (0.8, 0.4), (0.86, 0.64)], darker(c1))
    rider((0.24 * n, 0.22 * n, 0.58 * n, 0.56 * n))
    poly(d, n, [(0.18, 0.74), (0.0, 0.54), (0.06, 0.76), (0.0, 0.97)], darker(c1))
    oval(d, n, (0.1, 0.56, 0.98, 0.94), c1)
    d.chord([0.12 * n, 0.66 * n, 0.96 * n, 0.92 * n], 0, 180, fill=tuple(lighter(c2, 0.5)) + (255,))
    oval(d, n, (0.8, 0.64, 0.86, 0.7), (255, 255, 255), 0.015)
    d.line([0.74 * n, 0.8 * n, 0.95 * n, 0.78 * n], fill=BLACK, width=lw(n, 0.025))
    for i in range(4):
        x = 0.78 + i * 0.04
        d.polygon([(x * n, 0.79 * n), ((x + 0.03) * n, 0.79 * n), ((x + 0.015) * n, 0.84 * n)], fill=WHITE)


@design("ship_bird")
def ship_bird(d, n, c1, c2, rider):
    rider((0.32 * n, 0.22 * n, 0.66 * n, 0.56 * n))
    poly(d, n, [(0.16, 0.7), (0.0, 0.58), (0.03, 0.74), (0.0, 0.88), (0.18, 0.8)], darker(c1))
    oval(d, n, (0.12, 0.56, 0.88, 0.92), c1)
    poly(d, n, [(0.86, 0.66), (0.99, 0.73), (0.86, 0.8)], (255, 190, 40))
    poly(d, n, [(0.22, 0.72), (0.52, 0.7), (0.1, 0.44)], c2)
    oval(d, n, (0.76, 0.64, 0.82, 0.7), (255, 255, 255), 0.015)


@design("ship_manta")
def ship_manta(d, n, c1, c2, rider):
    d.line([0.04 * n, 0.74 * n, 0.3 * n, 0.74 * n], fill=BLACK, width=lw(n, 0.05))
    d.line([0.04 * n, 0.74 * n, 0.3 * n, 0.74 * n], fill=tuple(darker(c1)) + (255,), width=lw(n, 0.025))
    rider((0.34 * n, 0.24 * n, 0.66 * n, 0.56 * n))
    poly(d, n, [(0.14, 0.74), (0.5, 0.56), (0.98, 0.74), (0.5, 0.92)], c1)
    poly(d, n, [(0.34, 0.74), (0.5, 0.66), (0.8, 0.74), (0.5, 0.82)], c2)


@design("ship_bee")
def ship_bee(d, n, c1, c2, rider):
    oval(d, n, (0.62, 0.36, 0.86, 0.6), (220, 245, 255, 190), 0.03)
    rider((0.28 * n, 0.22 * n, 0.6 * n, 0.54 * n))
    poly(d, n, [(0.14, 0.72), (0.0, 0.76), (0.14, 0.8)], (40, 40, 40))
    box = (0.1, 0.54, 0.92, 0.96)
    oval(d, n, box, c1)
    for x0 in (0.3, 0.54, 0.76):
        band(d, n, (0.12, 0.56, 0.9, 0.94), x0, x0 + 0.1, (30, 30, 36))
    d.ellipse([v * n for v in box], outline=BLACK, width=lw(n))
    oval(d, n, (0.8, 0.66, 0.86, 0.72), (255, 255, 255), 0.015)


@design("ship_tank")
def ship_tank(d, n, c1, c2, rider):
    rider((0.3 * n, 0.24 * n, 0.62 * n, 0.56 * n))
    rect(d, n, (0.66, 0.6, 0.99, 0.68), c2, 0.02)
    poly(d, n, [(0.1, 0.8), (0.18, 0.56), (0.84, 0.56), (0.92, 0.8)], c1)
    rect(d, n, (0.04, 0.78, 0.96, 0.97), (60, 60, 70), 0.09)
    for i in range(5):
        x = 0.14 + i * 0.18
        oval(d, n, (x - 0.06, 0.81, x + 0.06, 0.94), (140, 140, 155), 0.02)


@design("ship_dragon")
def ship_dragon(d, n, c1, c2, rider):
    for x in (0.66, 0.76, 0.86):
        poly(d, n, [(x - 0.05, 0.62), (x, 0.44), (x + 0.05, 0.62)], c2)
    rider((0.26 * n, 0.24 * n, 0.58 * n, 0.56 * n))
    poly(d, n, [(0.0, 0.58), (0.22, 0.66), (0.24, 0.8)], darker(c1))
    poly(d, n, [(0.04, 0.8), (0.2, 0.6), (0.8, 0.58), (0.99, 0.66), (0.84, 0.76), (0.98, 0.84), (0.74, 0.92),
                (0.18, 0.92)], c1)
    oval(d, n, (0.8, 0.62, 0.86, 0.68), (255, 230, 60), 0.015)
    for i in range(3):
        x = 0.86 + i * 0.035
        d.polygon([(x * n, 0.76 * n), ((x + 0.03) * n, 0.77 * n), ((x + 0.01) * n, 0.8 * n)], fill=WHITE)


@design("ship_boat")
def ship_boat(d, n, c1, c2, rider):
    rider((0.3 * n, 0.24 * n, 0.62 * n, 0.56 * n))
    poly(d, n, [(0.62, 0.62), (0.76, 0.4), (0.82, 0.62)], GLASS)
    poly(d, n, [(0.02, 0.6), (0.98, 0.58), (0.84, 0.92), (0.12, 0.92)], c1)
    d.polygon([(0.08 * n, 0.72 * n), (0.92 * n, 0.71 * n), (0.88 * n, 0.78 * n), (0.1 * n, 0.79 * n)],
              fill=tuple(c2) + (255,))
    d.line([0.02 * n, 0.6 * n, 0.98 * n, 0.58 * n], fill=tuple(lighter(c1, 0.6)) + (255,), width=lw(n, 0.02))


@design("ship_star")
def ship_star(d, n, c1, c2, rider):
    rect(d, n, (0.04, 0.6, 0.18, 0.7), c2, 0.03)
    rect(d, n, (0.04, 0.78, 0.18, 0.88), c2, 0.03)
    flame(d, n, 0.04, 0.61, 0.69)
    flame(d, n, 0.04, 0.79, 0.87)
    rider((0.32 * n, 0.22 * n, 0.64 * n, 0.54 * n))
    poly(d, n, [(0.12, 0.6), (0.76, 0.56), (0.99, 0.72), (0.76, 0.88), (0.12, 0.86)], c1)
    poly(d, n, [(0.3, 0.72), (0.66, 0.72), (0.44, 0.97), (0.26, 0.97)], darker(c2, 0.85))
    oval(d, n, (0.78, 0.67, 0.88, 0.77), lighter(c2, 0.6), 0.02)


# --- шары ---

def ball_base(d, n, fill):
    k = lw(n, 0.05)
    d.ellipse([2, 2, n - 3, n - 3], fill=BLACK)
    d.ellipse([k, k, n - k - 1, n - k - 1], fill=tuple(fill[:3]) + (255,))
    return k


def ball_rim(d, n):
    d.ellipse([2, 2, n - 3, n - 3], outline=BLACK, width=lw(n, 0.05))


@design("ball_wheel")
def ball_wheel(d, n, c1, c2, rider):
    import math
    k = ball_base(d, n, c1)
    oval(d, n, (0.16, 0.16, 0.84, 0.84), c2, 0.04)
    oval(d, n, (0.26, 0.26, 0.74, 0.74), c1, 0.04)
    for i in range(6):
        a = math.pi * i / 3
        d.line([n / 2, n / 2, n / 2 + math.cos(a) * n * 0.37, n / 2 + math.sin(a) * n * 0.37], fill=BLACK,
               width=lw(n, 0.05))
    oval(d, n, (0.42, 0.42, 0.58, 0.58), lighter(c2, 0.3), 0.04)


@design("ball_eye")
def ball_eye(d, n, c1, c2, rider):
    ball_base(d, n, c1)
    oval(d, n, (0.18, 0.18, 0.82, 0.82), (255, 255, 255), 0.04)
    oval(d, n, (0.33, 0.33, 0.67, 0.67), c2, 0.03)
    oval(d, n, (0.42, 0.42, 0.58, 0.58), (0, 0, 0), 0.01)
    d.ellipse([0.5 * n, 0.4 * n, 0.56 * n, 0.46 * n], fill=WHITE)


@design("ball_planet")
def ball_planet(d, n, c1, c2, rider):
    ring = [0.02 * n, 0.38 * n, 0.98 * n, 0.66 * n]
    d.arc(ring, 180, 360, fill=BLACK, width=lw(n, 0.1))
    d.arc(ring, 180, 360, fill=tuple(c2) + (255,), width=lw(n, 0.05))
    oval(d, n, (0.16, 0.16, 0.84, 0.84), c1, 0.05)
    d.chord([0.2 * n, 0.2 * n, 0.8 * n, 0.8 * n], 200, 250, fill=tuple(lighter(c1, 0.4)) + (255,))
    d.arc(ring, 0, 180, fill=BLACK, width=lw(n, 0.1))
    d.arc(ring, 0, 180, fill=tuple(c2) + (255,), width=lw(n, 0.05))


@design("ball_beach")
def ball_beach(d, n, c1, c2, rider):
    k = ball_base(d, n, c1)
    box = [k, k, n - k - 1, n - k - 1]
    for i in range(6):
        d.pieslice(box, i * 60, i * 60 + 60, fill=tuple(c2 if i % 2 else c1) + (255,), outline=BLACK,
                   width=lw(n, 0.025))
    oval(d, n, (0.4, 0.4, 0.6, 0.6), (255, 255, 255), 0.03)
    ball_rim(d, n)


@design("ball_gear")
def ball_gear(d, n, c1, c2, rider):
    import math
    pts = []
    for i in range(24):
        a = math.tau * i / 24
        r = 0.48 if i % 2 == 0 else 0.4
        pts.append((0.5 + math.cos(a) * r, 0.5 + math.sin(a) * r))
    poly(d, n, pts, c1)
    oval(d, n, (0.24, 0.24, 0.76, 0.76), c2, 0.04)
    oval(d, n, (0.38, 0.38, 0.62, 0.62), darker(c1, 0.5), 0.04)


@design("ball_yin")
def ball_yin(d, n, c1, c2, rider):
    k = ball_base(d, n, c1)
    box = [k, k, n - k - 1, n - k - 1]
    d.pieslice(box, 90, 270, fill=tuple(c2) + (255,))
    r = (n - 2 * k) / 4
    d.ellipse([n / 2 - r, k, n / 2 + r, n / 2], fill=tuple(c2) + (255,))
    d.ellipse([n / 2 - r, n / 2, n / 2 + r, n - k], fill=tuple(c1) + (255,))
    q = r * 0.35
    d.ellipse([n / 2 - q, k + r - q, n / 2 + q, k + r + q], fill=tuple(c1) + (255,), outline=BLACK)
    d.ellipse([n / 2 - q, n - k - r - q, n / 2 + q, n - k - r + q], fill=tuple(c2) + (255,), outline=BLACK)
    ball_rim(d, n)


@design("ball_star")
def ball_star(d, n, c1, c2, rider):
    import math
    ball_base(d, n, c1)
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 0.36 if i % 2 == 0 else 0.16
        pts.append((0.5 + math.cos(a) * r, 0.52 + math.sin(a) * r))
    poly(d, n, pts, c2)


@design("ball_spiral")
def ball_spiral(d, n, c1, c2, rider):
    import math
    ball_base(d, n, c1)
    pts = []
    for i in range(80):
        a = i * 0.16
        r = 0.02 + i * 0.0048
        pts.append((n * (0.5 + math.cos(a) * r), n * (0.5 + math.sin(a) * r)))
    d.line(pts, fill=BLACK, width=lw(n, 0.11), joint="curve")
    d.line(pts, fill=tuple(c2) + (255,), width=lw(n, 0.06), joint="curve")
    ball_rim(d, n)


@design("ball_smile")
def ball_smile(d, n, c1, c2, rider):
    ball_base(d, n, c1)
    for x in (0.36, 0.64):
        d.ellipse([(x - 0.06) * n, 0.32 * n, (x + 0.06) * n, 0.46 * n], fill=BLACK)
        d.ellipse([(x - 0.01) * n, 0.34 * n, (x + 0.03) * n, 0.38 * n], fill=WHITE)
    for x in (0.24, 0.76):
        d.ellipse([(x - 0.07) * n, 0.52 * n, (x + 0.07) * n, 0.6 * n], fill=tuple(lighter(c2, 0.3)) + (255,))
    d.arc([0.28 * n, 0.4 * n, 0.72 * n, 0.76 * n], 20, 160, fill=BLACK, width=lw(n, 0.06))


# --- волны (смотрят вправо) ---

@design("wave_arrow")
def wave_arrow(d, n, c1, c2, rider):
    poly(d, n, [(0.02, 0.3), (0.2, 0.42), (0.2, 0.58), (0.02, 0.7), (0.1, 0.5)], c2)
    rect(d, n, (0.12, 0.44, 0.7, 0.56), c1, 0.02)
    poly(d, n, [(0.6, 0.24), (0.98, 0.5), (0.6, 0.76), (0.68, 0.5)], c1)


@design("wave_plane")
def wave_plane(d, n, c1, c2, rider):
    poly(d, n, [(0.02, 0.2), (0.98, 0.5), (0.02, 0.8), (0.22, 0.5)], c1)
    poly(d, n, [(0.22, 0.5), (0.98, 0.5), (0.3, 0.7)], c2)
    d.line([0.22 * n, 0.5 * n, 0.98 * n, 0.5 * n], fill=BLACK, width=lw(n, 0.025))


@design("wave_fish")
def wave_fish(d, n, c1, c2, rider):
    poly(d, n, [(0.3, 0.5), (0.02, 0.22), (0.1, 0.5), (0.02, 0.78)], c2)
    oval(d, n, (0.2, 0.26, 0.98, 0.74), c1)
    d.arc([0.3 * n, 0.3 * n, 0.6 * n, 0.7 * n], 300, 60, fill=BLACK, width=lw(n, 0.03))
    oval(d, n, (0.76, 0.38, 0.84, 0.46), (255, 255, 255), 0.02)
    d.ellipse([0.79 * n, 0.4 * n, 0.83 * n, 0.44 * n], fill=BLACK)


@design("wave_comet")
def wave_comet(d, n, c1, c2, rider):
    for y, length, h in ((0.36, 0.46, 0.1), (0.5, 0.6, 0.12), (0.64, 0.46, 0.1)):
        d.polygon([((0.6 - length) * n, y * n), (0.62 * n, (y - h) * n), (0.62 * n, (y + h) * n)],
                  fill=tuple(darker(c2, 0.75)) + (255,))
        d.polygon([((0.66 - length) * n, y * n), (0.62 * n, (y - h * 0.5) * n), (0.62 * n, (y + h * 0.5) * n)],
                  fill=tuple(c2) + (255,))
    oval(d, n, (0.46, 0.26, 0.96, 0.74), c1)
    d.chord([0.52 * n, 0.3 * n, 0.9 * n, 0.68 * n], 200, 280, fill=tuple(lighter(c1, 0.5)) + (255,))


@design("wave_blade")
def wave_blade(d, n, c1, c2, rider):
    import math
    outer, inner = [], []
    for i in range(13):
        a = -math.pi / 2 + math.pi * i / 12
        outer.append((0.12 + math.cos(a) * 0.84, 0.5 + math.sin(a) * 0.42))
        inner.append((0.12 + math.cos(a) * 0.5, 0.5 + math.sin(a) * 0.3))
    poly(d, n, outer + inner[::-1], c1)
    edge = []
    for i in range(13):
        a = -math.pi / 2 + math.pi * i / 12
        edge.append((0.12 + math.cos(a) * 0.74, 0.5 + math.sin(a) * 0.37))
    d.line([(x * n, y * n) for x, y in edge], fill=tuple(c2) + (255,), width=lw(n, 0.05), joint="curve")


@design("wave_diamond")
def wave_diamond(d, n, c1, c2, rider):
    poly(d, n, [(0.02, 0.5), (0.5, 0.24), (0.98, 0.5), (0.5, 0.76)], c1)
    poly(d, n, [(0.26, 0.5), (0.5, 0.38), (0.78, 0.5), (0.5, 0.62)], c2)


@design("wave_bolt")
def wave_bolt(d, n, c1, c2, rider):
    poly(d, n, [(0.02, 0.36), (0.44, 0.36), (0.38, 0.24), (0.98, 0.52), (0.56, 0.62), (0.62, 0.76), (0.02, 0.5),
                (0.4, 0.5)], c1)
    d.line([0.12 * n, 0.43 * n, 0.5 * n, 0.43 * n, 0.8 * n, 0.53 * n], fill=tuple(c2) + (255,), width=lw(n, 0.04))


@design("wave_rocket")
def wave_rocket(d, n, c1, c2, rider):
    flame(d, n, 0.14, 0.42, 0.58)
    poly(d, n, [(0.2, 0.3), (0.32, 0.4), (0.32, 0.6), (0.2, 0.7)], c2)
    rect(d, n, (0.2, 0.36, 0.78, 0.64), c1, 0.12)
    poly(d, n, [(0.76, 0.37), (0.99, 0.5), (0.76, 0.63)], c2)
    oval(d, n, (0.5, 0.43, 0.64, 0.57), lighter(c2, 0.6), 0.025)


@design("wave_swallow")
def wave_swallow(d, n, c1, c2, rider):
    poly(d, n, [(0.36, 0.5), (0.02, 0.28), (0.18, 0.5), (0.02, 0.72)], darker(c1))
    poly(d, n, [(0.3, 0.42), (0.8, 0.4), (0.99, 0.5), (0.8, 0.6), (0.3, 0.58)], c1)
    poly(d, n, [(0.44, 0.46), (0.66, 0.46), (0.36, 0.12)], c2)
    poly(d, n, [(0.44, 0.54), (0.66, 0.54), (0.36, 0.88)], c2)
    oval(d, n, (0.8, 0.45, 0.86, 0.51), (255, 255, 255), 0.015)


# --- НЛО (кубик-пилот под куполом) ---

def dome(d, n, box, fill=GLASS):
    d.pieslice([v * n for v in box], 180, 360, fill=fill, outline=BLACK, width=lw(n, 0.04))


def lights(d, n, y, x0, x1, count, color):
    for i in range(count):
        x = x0 + (x1 - x0) * i / max(1, count - 1)
        oval(d, n, (x - 0.035, y - 0.035, x + 0.035, y + 0.035), color, 0.02)


@design("ufo_disc")
def ufo_disc(d, n, c1, c2, rider):
    dome(d, n, (0.32, 0.22, 0.68, 0.7))
    rider((0.4 * n, 0.32 * n, 0.6 * n, 0.52 * n))
    oval(d, n, (0.0, 0.46, 1.0, 0.7), c1)
    d.ellipse([0.08 * n, 0.52 * n, 0.92 * n, 0.64 * n], outline=tuple(darker(c1)) + (255,), width=lw(n, 0.025))
    lights(d, n, 0.58, 0.12, 0.88, 7, c2)


@design("ufo_bell")
def ufo_bell(d, n, c1, c2, rider):
    d.line([0.5 * n, 0.04 * n, 0.5 * n, 0.2 * n], fill=BLACK, width=lw(n, 0.03))
    oval(d, n, (0.44, 0.0, 0.56, 0.1), c2, 0.02)
    poly(d, n, [(0.22, 0.6), (0.3, 0.26), (0.5, 0.16), (0.7, 0.26), (0.78, 0.6)], GLASS[:3])
    d.polygon([(0.22 * n, 0.6 * n), (0.3 * n, 0.26 * n), (0.5 * n, 0.16 * n), (0.7 * n, 0.26 * n), (0.78 * n, 0.6 * n)],
              fill=GLASS, outline=BLACK, width=lw(n, 0.04))
    rider((0.37 * n, 0.3 * n, 0.63 * n, 0.56 * n))
    rect(d, n, (0.06, 0.56, 0.94, 0.76), c1, 0.1)
    lights(d, n, 0.66, 0.18, 0.82, 4, c2)


@design("ufo_crab")
def ufo_crab(d, n, c1, c2, rider):
    for s in (-1, 1):
        x = 0.5 + s * 0.3
        d.line([x * n, 0.66 * n, (x + s * 0.1) * n, 0.92 * n], fill=BLACK, width=lw(n, 0.07))
        d.line([x * n, 0.66 * n, (x + s * 0.1) * n, 0.92 * n], fill=tuple(c2) + (255,), width=lw(n, 0.035))
        cx = 0.5 + s * 0.42
        d.pieslice([(cx - 0.08) * n, 0.84 * n, (cx + 0.08) * n, 1.0 * n], 180 if s < 0 else 0,
                   360 if s < 0 else 180, fill=tuple(c2) + (255,), outline=BLACK, width=lw(n, 0.03))
    dome(d, n, (0.25, 0.12, 0.75, 0.66))
    rider((0.37 * n, 0.24 * n, 0.63 * n, 0.5 * n))
    oval(d, n, (0.04, 0.42, 0.96, 0.76), c1)
    for x in (0.3, 0.7):
        oval(d, n, (x - 0.05, 0.54, x + 0.05, 0.64), (255, 255, 255), 0.02)
        d.ellipse([(x - 0.02) * n, 0.57 * n, (x + 0.02) * n, 0.61 * n], fill=BLACK)


@design("ufo_jelly")
def ufo_jelly(d, n, c1, c2, rider):
    import math
    for i in range(5):
        x = 0.18 + i * 0.16
        pts = [((x + math.sin(k * 0.9 + i) * 0.03) * n, (0.6 + k * 0.05) * n) for k in range(8)]
        d.line(pts, fill=BLACK, width=lw(n, 0.06), joint="curve")
        d.line(pts, fill=tuple(c2) + (255,), width=lw(n, 0.03), joint="curve")
    jelly = (0.06, 0.06, 0.94, 0.86)
    d.pieslice([v * n for v in jelly], 180, 360, fill=tuple(lighter(c1, 0.55)) + (150,), outline=BLACK, width=lw(n))
    rider((0.37 * n, 0.22 * n, 0.63 * n, 0.48 * n))
    for i in range(6):
        x = 0.08 + i * 0.14
        d.chord([x * n, 0.4 * n, (x + 0.14) * n, 0.54 * n], 0, 180, fill=tuple(c1) + (255,), outline=BLACK,
                width=lw(n, 0.025))
    d.line([0.07 * n, 0.46 * n, 0.93 * n, 0.46 * n], fill=BLACK, width=lw(n))


@design("ufo_orb")
def ufo_orb(d, n, c1, c2, rider):
    d.ellipse([0.14 * n, 0.08 * n, 0.86 * n, 0.8 * n], fill=GLASS, outline=BLACK, width=lw(n))
    rider((0.37 * n, 0.24 * n, 0.63 * n, 0.5 * n))
    rect(d, n, (0.02, 0.5, 0.98, 0.64), c1, 0.07)
    lights(d, n, 0.57, 0.16, 0.84, 5, c2)
    oval(d, n, (0.4, 0.78, 0.6, 0.9), darker(c1), 0.03)


@design("ufo_drone")
def ufo_drone(d, n, c1, c2, rider):
    for x in (0.16, 0.84):
        d.line([0.5 * n, 0.58 * n, x * n, 0.34 * n], fill=BLACK, width=lw(n, 0.07))
        d.line([0.5 * n, 0.58 * n, x * n, 0.34 * n], fill=tuple(darker(c1)) + (255,), width=lw(n, 0.035))
        oval(d, n, (x - 0.15, 0.27, x + 0.15, 0.37), (220, 240, 255), 0.025)
    rider((0.37 * n, 0.3 * n, 0.63 * n, 0.56 * n))
    rect(d, n, (0.22, 0.52, 0.78, 0.74), c1, 0.06)
    d.rectangle([0.3 * n, 0.6 * n, 0.7 * n, 0.66 * n], fill=tuple(c2) + (255,))
    for x in (0.28, 0.72):
        d.line([x * n, 0.74 * n, x * n, 0.86 * n], fill=BLACK, width=lw(n, 0.035))
    d.line([0.2 * n, 0.86 * n, 0.36 * n, 0.86 * n], fill=BLACK, width=lw(n, 0.035))
    d.line([0.64 * n, 0.86 * n, 0.8 * n, 0.86 * n], fill=BLACK, width=lw(n, 0.035))


@design("ufo_eye")
def ufo_eye(d, n, c1, c2, rider):
    dome(d, n, (0.27, 0.1, 0.73, 0.62))
    rider((0.38 * n, 0.22 * n, 0.62 * n, 0.46 * n))
    oval(d, n, (0.02, 0.4, 0.98, 0.74), c1)
    oval(d, n, (0.34, 0.6, 0.66, 0.92), (255, 255, 255))
    oval(d, n, (0.43, 0.68, 0.57, 0.84), c2, 0.02)
    d.ellipse([0.47 * n, 0.73 * n, 0.53 * n, 0.79 * n], fill=BLACK)


@design("ufo_crown")
def ufo_crown(d, n, c1, c2, rider):
    dome(d, n, (0.28, 0.16, 0.72, 0.64))
    rider((0.38 * n, 0.26 * n, 0.62 * n, 0.5 * n))
    pts = [(0.04, 0.72), (0.04, 0.44), (0.18, 0.56), (0.3, 0.42), (0.42, 0.54), (0.5, 0.48), (0.58, 0.54),
           (0.7, 0.42), (0.82, 0.56), (0.96, 0.44), (0.96, 0.72)]
    poly(d, n, pts, c2)
    rect(d, n, (0.02, 0.66, 0.98, 0.8), c1, 0.05)
    for x in (0.2, 0.5, 0.8):
        oval(d, n, (x - 0.04, 0.69, x + 0.04, 0.77), (255, 60, 90), 0.015)


@design("ufo_lamp")
def ufo_lamp(d, n, c1, c2, rider):
    for i, x in enumerate((0.22, 0.5, 0.78)):
        d.line([x * n, 0.84 * n, (x + (i - 1) * 0.08) * n, 0.98 * n], fill=tuple(lighter(c2, 0.4)) + (255,),
               width=lw(n, 0.03))
    d.ellipse([0.2 * n, 0.04 * n, 0.8 * n, 0.66 * n], fill=(255, 250, 200, 170), outline=BLACK, width=lw(n))
    rider((0.37 * n, 0.2 * n, 0.63 * n, 0.46 * n))
    rect(d, n, (0.28, 0.6, 0.72, 0.68), darker(c1), 0.02)
    rect(d, n, (0.08, 0.66, 0.92, 0.86), c1, 0.1)
    lights(d, n, 0.76, 0.22, 0.78, 3, c2)
