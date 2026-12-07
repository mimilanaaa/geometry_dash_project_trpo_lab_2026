"""Скины игрока: лица и узоры кубика, два цвета, условия открытия.

Магазина пока нет, поэтому часть скинов открыта сразу, а остальные
открываются за попытки и пройденные уровни (как замки в Geometry Dash).
Картинки рисуются через PIL один раз и кэшируются.
"""

import math
from PIL import Image, ImageDraw
from ui import fx
from ui import settings

COLORS = [
    (255, 150, 20), (255, 225, 0), (140, 255, 40), (0, 200, 80), (0, 230, 200), (0, 200, 255),
    (40, 110, 255), (130, 60, 255), (200, 90, 255), (255, 80, 200), (255, 40, 70), (180, 30, 30),
    (160, 95, 45), (255, 190, 150), (255, 255, 255), (170, 170, 185), (90, 90, 105), (30, 30, 40),
]

# (id, название, лицо, узор, условие открытия: None или (что считать, сколько))
SKINS = [
    ("classic", "Классика", "classic", "inner", None),
    ("smile", "Улыбка", "smile", "plain", None),
    ("wow", "Удивление", "wow", "frame", None),
    ("cool", "Очки", "cool", "band", None),
    ("wink", "Подмигивание", "wink", "split", None),
    ("angry", "Злюка", "angry", "inner", None),
    ("happy", "Радость", "happy", "dots", None),
    ("pixel", "Пиксель", "pixel", "checker", None),
    ("diamond", "Ромб", "smile", "diamond", None),
    ("target", "Мишень", "wow", "target", None),
    ("sleepy", "Соня", "sleepy", "plain", ("attempts", 10)),
    ("robot", "Робот", "robot", "frame", ("attempts", 25)),
    ("cat", "Котик", "cat", "inner", ("attempts", 50)),
    ("vampire", "Вампир", "vampire", "split", ("attempts", 75)),
    ("tongue", "Дразнилка", "tongue", "stripes", ("attempts", 100)),
    ("hearts", "Влюблён", "hearts", "plain", ("attempts", 150)),
    ("dizzy", "Кружится", "dizzy", "checker", ("attempts", 200)),
    ("mustache", "Усач", "mustache", "band", ("attempts", 300)),
    ("star", "Звезда", "star", "corners", ("completed", 1)),
    ("cyclops", "Циклоп", "cyclops", "frame", ("completed", 2)),
    ("ninja", "Ниндзя", "ninja", "plain", ("completed", 3)),
    ("alien", "Пришелец", "alien", "dots", ("completed", 4)),
    ("visor", "Визор", "visor", "stripes", ("completed", 5)),
    ("skull", "Череп", "skull", "corners", ("completed", 7)),
    ("teeth", "Оскал", "teeth", "split", ("completed", 10)),
    ("king", "Король", "king", "inner", ("completed", 15)),
    ("bricks", "Кирпич", "angry", "bricks", ("attempts", 20)),
    ("circuit", "Схема", "robot", "circuit", ("attempts", 35)),
    ("zigzag", "Зигзаг", "happy", "zigzag", ("attempts", 60)),
    ("cross", "Плюс", "cool", "cross", ("attempts", 90)),
    ("halves", "Пополам", "wink", "halves", ("attempts", 125)),
    ("grid", "Сетка", "pixel", "grid", ("attempts", 175)),
    ("sly", "Хитрец", "sly", "split", ("attempts", 250)),
    ("sad", "Грустный", "sad", "band", ("completed", 6)),
    ("bear", "Мишка", "bear", "plain", ("completed", 8)),
    ("frog", "Лягушка", "frog", "dots", ("completed", 12)),
]

SKIN_IDS = [s[0] for s in SKINS]
WHAT = {"attempts": "Сделай {n} попыток", "completed": "Пройди уровней: {n}"}
FORMS = ["cube", "ship", "ball", "wave", "ufo"]

# Скины остальных форм: (id, название, условие открытия). Рисунки — в ui/form_art.py.
# Каждый список начинается с классического варианта, он открыт всегда.
FORM_SKINS = {
    "ship": [
        ("ship_classic", "Классика", None),
        ("ship_rocket", "Ракета", None),
        ("ship_jet", "Истребитель", None),
        ("ship_paper", "Бумажный", None),
        ("ship_boat", "Катер", ("attempts", 15)),
        ("ship_bird", "Птица", ("attempts", 40)),
        ("ship_shark", "Акула", ("attempts", 80)),
        ("ship_manta", "Скат", ("attempts", 120)),
        ("ship_bee", "Пчела", ("completed", 1)),
        ("ship_tank", "Танк", ("completed", 3)),
        ("ship_star", "Звездолёт", ("completed", 6)),
        ("ship_dragon", "Дракон", ("completed", 9)),
    ],
    "ball": [
        ("ball_classic", "Классика", None),
        ("ball_wheel", "Колесо", None),
        ("ball_beach", "Мячик", None),
        ("ball_smile", "Колобок", None),
        ("ball_eye", "Глаз", ("attempts", 20)),
        ("ball_gear", "Шестерня", ("attempts", 60)),
        ("ball_spiral", "Спираль", ("attempts", 100)),
        ("ball_planet", "Планета", ("completed", 2)),
        ("ball_star", "Звезда", ("completed", 4)),
        ("ball_yin", "Две половинки", ("completed", 8)),
    ],
    "wave": [
        ("wave_classic", "Классика", None),
        ("wave_arrow", "Стрела", None),
        ("wave_plane", "Самолётик", None),
        ("wave_diamond", "Ромб", None),
        ("wave_fish", "Рыбка", ("attempts", 30)),
        ("wave_bolt", "Молния", ("attempts", 90)),
        ("wave_comet", "Комета", ("completed", 1)),
        ("wave_rocket", "Ракетка", ("completed", 3)),
        ("wave_swallow", "Ласточка", ("completed", 5)),
        ("wave_blade", "Полумесяц", ("completed", 9)),
    ],
    "ufo": [
        ("ufo_classic", "Классика", None),
        ("ufo_disc", "Диск", None),
        ("ufo_bell", "Колокол", None),
        ("ufo_orb", "Пузырь", None),
        ("ufo_drone", "Дрон", ("attempts", 25)),
        ("ufo_eye", "Глазастик", ("attempts", 70)),
        ("ufo_crab", "Краб", ("completed", 2)),
        ("ufo_jelly", "Медуза", ("completed", 4)),
        ("ufo_lamp", "Лампа", ("completed", 6)),
        ("ufo_crown", "Корона", ("completed", 12)),
    ],
}

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)


# --- выбор игрока ---

def items(form="cube"):
    """Скины формы как (id, название, условие открытия)."""
    if form == "cube":
        return [(s[0], s[1], s[4]) for s in SKINS]
    return FORM_SKINS.get(form, [])


def ids(form="cube"):
    return [i[0] for i in items(form)]


def setting_key(form):
    return "skin" if form == "cube" else "skin_" + form


def stats():
    return settings.values.setdefault("stats", {"attempts": 0, "completed": 0})


def add_stat(name, amount=1):
    s = stats()
    s[name] = s.get(name, 0) + amount
    settings.save()


def skin_info(skin_id):
    for s in SKINS:
        if s[0] == skin_id:
            return s
    return SKINS[0]


def form_of(skin_id):
    for form in FORMS:
        if skin_id in ids(form):
            return form
    return "cube"


def rule_of(skin_id):
    for form in FORMS:
        for i in items(form):
            if i[0] == skin_id:
                return i[2]
    return None


def name_of(skin_id):
    for form in FORMS:
        for i in items(form):
            if i[0] == skin_id:
                return i[1]
    return ""


def is_open(skin_id):
    rule = rule_of(skin_id)
    if rule is None:
        return True
    return stats().get(rule[0], 0) >= rule[1]


def lock_text(skin_id):
    rule = rule_of(skin_id)
    if rule is None:
        return ""
    have = stats().get(rule[0], 0)
    return WHAT[rule[0]].format(n=rule[1]) + "  (" + str(min(have, rule[1])) + "/" + str(rule[1]) + ")"


def current(form="cube"):
    """(id скина формы, цвет 1, цвет 2) с учётом того, что скин мог оказаться закрыт."""
    v = settings.values
    known = ids(form) or ids("cube")
    skin_id = v.get(setting_key(form), known[0])
    if skin_id not in known or not is_open(skin_id):
        skin_id = known[0]
    c1 = COLORS[v.get("color1", 0) % len(COLORS)]
    c2 = COLORS[v.get("color2", 1) % len(COLORS)]
    return skin_id, c1, c2


def choose(skin_id=None, color1=None, color2=None, form=None):
    if skin_id is not None:
        settings.values[setting_key(form or form_of(skin_id))] = skin_id
    if color1 is not None:
        settings.values["color1"] = color1
    if color2 is not None:
        settings.values["color2"] = color2
    settings.save()


# --- рисование ---

def _lighter(c, k):
    return tuple(int(c[i] + (255 - c[i]) * k) for i in range(3))


def _darker(c, k):
    return tuple(int(c[i] * k) for i in range(3))


def _gradient_square(d, box, c1):
    l, t, r, b = box
    top = _lighter(c1, 0.25)
    bottom = _darker(c1, 0.72)
    h = int(b - t)
    for i in range(h + 1):
        k = i / max(1, h)
        c = tuple(int(top[j] * (1 - k) + bottom[j] * k) for j in range(3))
        d.line([l, t + i, r, t + i], fill=c + (255,))


def _pattern(d, box, kind, c2):
    l, t, r, b = box
    n = r - l
    c = c2 + (255,)
    if kind == "inner":
        q = n * 0.1
        w = max(3, int(n * 0.07))
        d.rectangle([l + q, t + q, r - q, b - q], outline=BLACK, width=w + max(2, int(n * 0.03)))
        d.rectangle([l + q + 1, t + q + 1, r - q - 1, b - q - 1], outline=c, width=w)
    elif kind == "frame":
        w = int(n * 0.12)
        d.rectangle([l, t, r, b], outline=c, width=w)
        d.rectangle([l + w, t + w, r - w, b - w], outline=BLACK, width=max(2, int(n * 0.025)))
    elif kind == "band":
        d.rectangle([l, t + n * 0.72, r, b], fill=c)
        d.line([l, t + n * 0.72, r, t + n * 0.72], fill=BLACK, width=max(2, int(n * 0.03)))
    elif kind == "split":
        d.polygon([(r, t), (r, b), (l, b)], fill=c)
        d.line([(r, t), (l, b)], fill=BLACK, width=max(2, int(n * 0.03)))
    elif kind == "dots":
        for fx_, fy in ((0.18, 0.18), (0.82, 0.18), (0.18, 0.82), (0.82, 0.82)):
            k = n * 0.08
            d.ellipse([l + n * fx_ - k, t + n * fy - k, l + n * fx_ + k, t + n * fy + k], fill=c, outline=BLACK,
                      width=max(1, int(n * 0.02)))
    elif kind == "checker":
        h = n / 2
        d.rectangle([l, t, l + h, t + h], fill=c)
        d.rectangle([l + h, t + h, r, b], fill=c)
    elif kind == "stripes":
        step = n / 4
        for i in range(-4, 5):
            x0 = l + i * step
            d.polygon([(x0, b), (x0 + step * 0.5, b), (x0 + step * 0.5 + n, t), (x0 + n, t)], fill=c)
    elif kind == "diamond":
        cx, cy, k = (l + r) / 2, (t + b) / 2, n * 0.4
        d.polygon([(cx, cy - k), (cx + k, cy), (cx, cy + k), (cx - k, cy)], fill=c, outline=BLACK,
                  width=max(2, int(n * 0.03)))
    elif kind == "target":
        for q, w in ((0.08, 0.07), (0.24, 0.05)):
            d.rectangle([l + n * q, t + n * q, r - n * q, b - n * q], outline=c, width=max(2, int(n * w)))
    elif kind == "bricks":
        lw_ = max(2, int(n * 0.035))
        for i in range(1, 4):
            y = t + n * i / 4
            d.line([l, y, r, y], fill=c, width=lw_)
        for row in range(4):
            off = 0.25 if row % 2 else 0.5
            for x in (off, off + 0.5):
                if x < 1:
                    d.line([l + n * x, t + n * row / 4, l + n * x, t + n * (row + 1) / 4], fill=c, width=lw_)
    elif kind == "circuit":
        lw_ = max(2, int(n * 0.04))
        traces = [[(0.0, 0.2), (0.25, 0.2), (0.35, 0.1)], [(1.0, 0.85), (0.7, 0.85), (0.6, 0.95)],
                  [(0.0, 0.88), (0.18, 0.88), (0.18, 1.0)], [(0.82, 0.0), (0.82, 0.14), (1.0, 0.14)]]
        for tr in traces:
            pts = [(l + n * x, t + n * y) for x, y in tr]
            d.line(pts, fill=c, width=lw_)
            ex, ey = pts[-1]
            k = n * 0.045
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=c, outline=BLACK)
    elif kind == "zigzag":
        pts = [(l, t + n * 0.86)]
        for i in range(9):
            pts.append((l + n * i / 8, t + n * (0.76 if i % 2 else 0.88)))
        pts += [(r, b), (l, b)]
        d.polygon(pts, fill=c)
    elif kind == "cross":
        k = n * 0.16
        cx, cy = (l + r) / 2, (t + b) / 2
        d.rectangle([cx - k, t, cx + k, b], fill=c)
        d.rectangle([l, cy - k, r, cy + k], fill=c)
    elif kind == "halves":
        d.rectangle([l, t, (l + r) / 2, b], fill=c)
        d.line([(l + r) / 2, t, (l + r) / 2, b], fill=BLACK, width=max(2, int(n * 0.03)))
    elif kind == "grid":
        k = n * 0.07
        for fx_ in (0.14, 0.5, 0.86):
            for fy in (0.14, 0.86):
                d.rectangle([l + n * fx_ - k, t + n * fy - k, l + n * fx_ + k, t + n * fy + k], fill=c)
        for fy in (0.5,):
            for fx_ in (0.14, 0.86):
                d.rectangle([l + n * fx_ - k, t + n * fy - k, l + n * fx_ + k, t + n * fy + k], fill=c)
    elif kind == "corners":
        k = n * 0.24
        for cx, cy in ((l, t), (r - k, t), (l, b - k), (r - k, b - k)):
            d.rectangle([cx, cy, cx + k, cy + k], fill=c, outline=BLACK, width=max(1, int(n * 0.025)))


def _eye(d, cx, cy, r, look=0.0):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=BLACK, width=max(2, int(r * 0.35)))
    p = r * 0.5
    d.ellipse([cx - p + look * r * 0.4, cy - p, cx + p + look * r * 0.4, cy + p], fill=BLACK)


def _heart(d, cx, cy, r, color):
    d.ellipse([cx - r, cy - r * 0.8, cx, cy + r * 0.2], fill=color)
    d.ellipse([cx, cy - r * 0.8, cx + r, cy + r * 0.2], fill=color)
    d.polygon([(cx - r * 0.98, cy - r * 0.15), (cx + r * 0.98, cy - r * 0.15), (cx, cy + r)], fill=color)


def _star(d, cx, cy, r, color):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=color, outline=BLACK)


def _face(d, box, face, c2):
    l, t, r, b = box
    n = r - l
    lw = max(2, int(n * 0.06))
    ex1, ex2, ey = l + n * 0.3, l + n * 0.7, t + n * 0.4
    my = t + n * 0.7
    if face == "classic":
        k = n * 0.09
        for ex in (ex1, ex2):
            d.rectangle([ex - k, ey - k, ex + k, ey + k], fill=BLACK)
        d.rectangle([l + n * 0.28, my - n * 0.035, l + n * 0.72, my + n * 0.035], fill=BLACK)
    elif face == "smile":
        k = n * 0.085
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=BLACK)
        d.arc([l + n * 0.27, t + n * 0.45, l + n * 0.73, t + n * 0.78], 20, 160, fill=BLACK, width=lw)
    elif face == "wow":
        _eye(d, ex1, ey, n * 0.13)
        _eye(d, ex2, ey, n * 0.13)
        k = n * 0.07
        d.ellipse([l + n / 2 - k, my - k * 1.2, l + n / 2 + k, my + k * 1.2], fill=BLACK)
    elif face == "cool":
        d.rectangle([l + n * 0.14, ey - n * 0.03, r - n * 0.14, ey + n * 0.02], fill=BLACK)
        for ex in (ex1, ex2):
            d.rounded_rectangle([ex - n * 0.15, ey - n * 0.06, ex + n * 0.15, ey + n * 0.13], n * 0.05, fill=BLACK)
        d.line([l + n * 0.36, my, l + n * 0.66, my - n * 0.05], fill=BLACK, width=lw)
    elif face == "wink":
        k = n * 0.085
        d.ellipse([ex1 - k, ey - k, ex1 + k, ey + k], fill=BLACK)
        d.arc([ex2 - k * 1.4, ey - k, ex2 + k * 1.4, ey + k * 1.6], 200, 340, fill=BLACK, width=lw)
        d.arc([l + n * 0.3, t + n * 0.48, l + n * 0.72, t + n * 0.78], 20, 160, fill=BLACK, width=lw)
    elif face == "angry":
        k = n * 0.08
        for ex, s in ((ex1, 1), (ex2, -1)):
            d.rectangle([ex - k, ey - k * 0.4, ex + k, ey + k * 1.2], fill=BLACK)
            d.line([ex - n * 0.13 * s, ey - n * 0.15, ex + n * 0.12 * s, ey - n * 0.06], fill=BLACK, width=lw)
        d.arc([l + n * 0.3, my - n * 0.02, l + n * 0.7, my + n * 0.2], 200, 340, fill=BLACK, width=lw)
    elif face == "happy":
        k = n * 0.1
        for ex in (ex1, ex2):
            d.arc([ex - k, ey - k * 0.6, ex + k, ey + k * 1.4], 200, 340, fill=BLACK, width=lw)
        d.chord([l + n * 0.28, t + n * 0.5, l + n * 0.72, t + n * 0.84], 0, 180, fill=BLACK)
        d.chord([l + n * 0.38, t + n * 0.66, l + n * 0.62, t + n * 0.82], 0, 180, fill=(255, 90, 110, 255))
    elif face == "pixel":
        k = n * 0.1
        for ex in (ex1, ex2):
            d.rectangle([ex - k, ey - k, ex + k, ey + k], fill=BLACK)
            d.rectangle([ex - k, ey - k, ex, ey], fill=WHITE)
        for i, dy in enumerate((0, 1, 1, 1, 1, 0)):
            x0 = l + n * (0.22 + i * 0.093)
            d.rectangle([x0, my - n * 0.05 + dy * n * 0.06, x0 + n * 0.093, my + dy * n * 0.06], fill=BLACK)
    elif face == "sleepy":
        k = n * 0.1
        for ex in (ex1, ex2):
            d.arc([ex - k, ey - k, ex + k, ey + k], 20, 160, fill=BLACK, width=lw)
        k = n * 0.05
        d.ellipse([l + n / 2 - k, my - k, l + n / 2 + k, my + k], outline=BLACK, width=lw // 2 + 1)
        z = n * 0.1
        zx, zy = r - n * 0.24, t + n * 0.1
        d.line([(zx, zy), (zx + z, zy), (zx, zy + z), (zx + z, zy + z)], fill=BLACK, width=max(2, lw // 2))
    elif face == "robot":
        d.rounded_rectangle([l + n * 0.14, ey - n * 0.13, r - n * 0.14, ey + n * 0.13], n * 0.06, fill=BLACK)
        k = n * 0.06
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=c2 + (255,))
        d.rectangle([l + n * 0.3, my - n * 0.06, r - n * 0.3, my + n * 0.08], fill=BLACK)
        for i in range(1, 4):
            x0 = l + n * (0.3 + i * 0.1)
            d.line([x0, my - n * 0.06, x0, my + n * 0.08], fill=c2 + (255,), width=max(1, lw // 2))
    elif face == "cat":
        d.polygon([(l + n * 0.06, t + n * 0.04), (l + n * 0.3, t + n * 0.08), (l + n * 0.08, t + n * 0.3)], fill=BLACK)
        d.polygon([(r - n * 0.06, t + n * 0.04), (r - n * 0.3, t + n * 0.08), (r - n * 0.08, t + n * 0.3)], fill=BLACK)
        k = n * 0.08
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k * 1.3, ex + k, ey + k * 1.3], fill=BLACK)
        cx = l + n / 2
        d.polygon([(cx - n * 0.06, my - n * 0.1), (cx + n * 0.06, my - n * 0.1), (cx, my - n * 0.03)], fill=BLACK)
        d.arc([cx - n * 0.12, my - n * 0.08, cx, my + n * 0.06], 0, 180, fill=BLACK, width=max(2, lw // 2))
        d.arc([cx, my - n * 0.08, cx + n * 0.12, my + n * 0.06], 0, 180, fill=BLACK, width=max(2, lw // 2))
        for s in (-1, 1):
            for dy in (-0.04, 0.03):
                d.line([cx + s * n * 0.2, my + dy * n - n * 0.06, cx + s * n * 0.38, my + dy * n * 2 - n * 0.06],
                       fill=BLACK, width=max(1, lw // 3))
    elif face == "vampire":
        k = n * 0.08
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=(200, 0, 30, 255), outline=BLACK, width=lw // 2)
        d.line([l + n * 0.26, my, r - n * 0.26, my], fill=BLACK, width=lw)
        for fxp in (0.38, 0.62):
            x0 = l + n * fxp
            d.polygon([(x0 - n * 0.05, my), (x0 + n * 0.05, my), (x0, my + n * 0.12)], fill=WHITE, outline=BLACK)
    elif face == "tongue":
        k = n * 0.085
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=BLACK)
        d.line([l + n * 0.28, my - n * 0.04, r - n * 0.28, my - n * 0.04], fill=BLACK, width=lw)
        d.chord([l + n * 0.44, my - n * 0.1, l + n * 0.66, my + n * 0.16], 0, 180, fill=(255, 90, 120, 255),
                outline=BLACK, width=max(2, lw // 2))
    elif face == "hearts":
        for ex in (ex1, ex2):
            _heart(d, ex, ey, n * 0.12, (255, 40, 90, 255))
        d.arc([l + n * 0.3, t + n * 0.5, l + n * 0.7, t + n * 0.78], 20, 160, fill=BLACK, width=lw)
    elif face == "dizzy":
        k = n * 0.08
        for ex in (ex1, ex2):
            d.line([ex - k, ey - k, ex + k, ey + k], fill=BLACK, width=lw)
            d.line([ex - k, ey + k, ex + k, ey - k], fill=BLACK, width=lw)
        pts = [(l + n * (0.26 + i * 0.06), my + (n * 0.04 if i % 2 else -n * 0.04)) for i in range(9)]
        d.line(pts, fill=BLACK, width=max(2, lw // 2 + 1), joint="curve")
    elif face == "mustache":
        k = n * 0.085
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=BLACK)
        cx = l + n / 2
        d.chord([cx - n * 0.3, my - n * 0.12, cx, my + n * 0.08], 0, 180, fill=BLACK)
        d.chord([cx, my - n * 0.12, cx + n * 0.3, my + n * 0.08], 0, 180, fill=BLACK)
    elif face == "star":
        for ex in (ex1, ex2):
            _star(d, ex, ey, n * 0.13, (255, 230, 40, 255))
        d.chord([l + n * 0.32, t + n * 0.56, l + n * 0.68, t + n * 0.8], 0, 180, fill=BLACK)
    elif face == "cyclops":
        _eye(d, l + n / 2, ey, n * 0.18)
        pts = [(l + n * (0.24 + i * 0.065), my + (n * 0.07 if i % 2 else -n * 0.02)) for i in range(9)]
        d.line(pts, fill=BLACK, width=max(2, lw // 2 + 1))
    elif face == "ninja":
        d.rectangle([l, ey - n * 0.12, r, ey + n * 0.12], fill=BLACK)
        for ex, s in ((ex1, 1), (ex2, -1)):
            d.polygon([(ex - n * 0.1, ey - n * 0.02 * s), (ex + n * 0.1, ey + n * 0.02 * s), (ex, ey + n * 0.05)],
                      fill=WHITE)
        d.polygon([(r, ey), (r - n * 0.02, ey + n * 0.3), (r - n * 0.12, ey + n * 0.12)], fill=BLACK)
    elif face == "alien":
        k = n * 0.075
        for ex, eyy in ((ex1, ey + n * 0.04), (l + n / 2, ey - n * 0.1), (ex2, ey + n * 0.04)):
            d.ellipse([ex - k, eyy - k, ex + k, eyy + k], fill=(150, 255, 80, 255), outline=BLACK, width=lw // 2)
            d.ellipse([ex - k * 0.4, eyy - k * 0.4, ex + k * 0.4, eyy + k * 0.4], fill=BLACK)
        d.ellipse([l + n * 0.42, my - n * 0.03, l + n * 0.58, my + n * 0.07], fill=BLACK)
    elif face == "visor":
        d.rounded_rectangle([l + n * 0.1, ey - n * 0.08, r - n * 0.1, ey + n * 0.08], n * 0.08, fill=BLACK)
        d.rounded_rectangle([l + n * 0.16, ey - n * 0.035, r - n * 0.16, ey + n * 0.035], n * 0.03,
                            fill=c2 + (255,))
        d.line([l + n * 0.38, my, r - n * 0.38, my], fill=BLACK, width=lw)
    elif face == "skull":
        k = n * 0.12
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k * 1.1], fill=BLACK)
        cx = l + n / 2
        d.polygon([(cx, ey + n * 0.1), (cx - n * 0.05, ey + n * 0.2), (cx + n * 0.05, ey + n * 0.2)], fill=BLACK)
        d.rectangle([l + n * 0.3, my, r - n * 0.3, my + n * 0.1], fill=WHITE, outline=BLACK, width=max(1, lw // 3))
        for i in range(1, 4):
            x0 = l + n * (0.3 + i * 0.1)
            d.line([x0, my, x0, my + n * 0.1], fill=BLACK, width=max(1, lw // 3))
    elif face == "teeth":
        k = n * 0.08
        for ex, s in ((ex1, 1), (ex2, -1)):
            d.polygon([(ex - k * s, ey - k), (ex + k * s, ey), (ex - k * s, ey + k)], fill=BLACK)
        d.rounded_rectangle([l + n * 0.2, my - n * 0.08, r - n * 0.2, my + n * 0.12], n * 0.05, fill=BLACK)
        for i in range(5):
            x0 = l + n * (0.24 + i * 0.105)
            d.polygon([(x0, my - n * 0.06), (x0 + n * 0.09, my - n * 0.06), (x0 + n * 0.045, my + n * 0.03)],
                      fill=WHITE)
    elif face == "sly":
        k = n * 0.1
        for ex in (ex1, ex2):
            d.chord([ex - k, ey - k, ex + k, ey + k], 0, 180, fill=BLACK)
            d.line([ex - k * 1.2, ey, ex + k * 1.2, ey - k * 0.25], fill=BLACK, width=lw)
        d.arc([l + n * 0.4, t + n * 0.52, l + n * 0.74, t + n * 0.76], 10, 120, fill=BLACK, width=lw)
    elif face == "sad":
        k = n * 0.085
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=BLACK)
        d.arc([l + n * 0.3, my - n * 0.02, l + n * 0.7, my + n * 0.22], 200, 340, fill=BLACK, width=lw)
        tx, ty = ex2 + n * 0.02, ey + n * 0.12
        d.polygon([(tx, ty - n * 0.06), (tx - n * 0.04, ty + n * 0.02), (tx + n * 0.04, ty + n * 0.02)],
                  fill=(120, 200, 255, 255))
        d.ellipse([tx - n * 0.04, ty - n * 0.01, tx + n * 0.04, ty + n * 0.07], fill=(120, 200, 255, 255))
    elif face == "bear":
        for cx in (l + n * 0.12, r - n * 0.12):
            d.ellipse([cx - n * 0.12, t - n * 0.0, cx + n * 0.12, t + n * 0.24], fill=BLACK)
            d.ellipse([cx - n * 0.06, t + n * 0.06, cx + n * 0.06, t + n * 0.18], fill=c2 + (255,))
        k = n * 0.07
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k, ex + k, ey + k], fill=BLACK)
        cx = l + n / 2
        d.ellipse([cx - n * 0.18, my - n * 0.14, cx + n * 0.18, my + n * 0.12], fill=(255, 235, 210, 255),
                  outline=BLACK, width=max(2, lw // 2))
        d.ellipse([cx - n * 0.06, my - n * 0.1, cx + n * 0.06, my - n * 0.02], fill=BLACK)
        d.line([cx, my - n * 0.02, cx, my + n * 0.05], fill=BLACK, width=max(2, lw // 2))
    elif face == "frog":
        for ex in (ex1, ex2):
            _eye(d, ex, t + n * 0.24, n * 0.15)
        d.arc([l + n * 0.14, t + n * 0.4, r - n * 0.14, t + n * 0.82], 20, 160, fill=BLACK, width=lw)
        for x in (l + n * 0.42, l + n * 0.58):
            d.ellipse([x - n * 0.025, t + n * 0.5, x + n * 0.025, t + n * 0.55], fill=BLACK)
    elif face == "king":
        cx = l + n / 2
        crown = [(l + n * 0.22, t + n * 0.24), (l + n * 0.22, t + n * 0.04), (l + n * 0.36, t + n * 0.15),
                 (cx, t + n * 0.02), (r - n * 0.36, t + n * 0.15), (r - n * 0.22, t + n * 0.04),
                 (r - n * 0.22, t + n * 0.24)]
        d.polygon(crown, fill=(255, 215, 0, 255), outline=BLACK, width=max(2, lw // 2))
        k = n * 0.075
        for ex in (ex1, ex2):
            d.ellipse([ex - k, ey - k + n * 0.04, ex + k, ey + k + n * 0.04], fill=BLACK)
        d.arc([l + n * 0.32, t + n * 0.5, l + n * 0.68, t + n * 0.76], 20, 160, fill=BLACK, width=lw)


def _cube(d, box, skin_id, c1, c2):
    info = skin_info(skin_id)
    l, t, r, b = box
    n = r - l
    border = max(3, int(n * 0.07))
    d.rectangle(box, fill=BLACK)
    inner = (l + border, t + border, r - border, b - border)
    _gradient_square(d, inner, c1)
    _pattern(d, inner, info[3], c2)
    d.rectangle(inner, outline=_lighter(c1, 0.45) + (255,), width=max(1, int(n * 0.02)))
    _face(d, inner, info[2], c2)


def _outlined(d, points, fill, n):
    d.polygon(points, fill=fill + (255,), outline=BLACK, width=max(3, int(n * 0.045)))


def _classic(form, d, n, c1, c2, rider):
    """Первые, классические рисунки форм."""
    if form == "ship":
        _outlined(d, [(n * 0.04, n * 0.6), (n * 0.16, n * 0.34), (n * 0.3, n * 0.62)], _darker(c1, 0.75), n)
        rider((n * 0.3, n * 0.2, n * 0.68, n * 0.58))
        body = [(n * 0.03, n * 0.6), (n * 0.72, n * 0.56), (n * 0.98, n * 0.7), (n * 0.76, n * 0.9),
                (n * 0.12, n * 0.9)]
        _outlined(d, body, c1, n)
        d.polygon([(n * 0.14, n * 0.76), (n * 0.86, n * 0.73), (n * 0.76, n * 0.83), (n * 0.16, n * 0.84)],
                  fill=c2 + (255,), outline=BLACK)
    elif form == "ball":
        lw = max(3, int(n * 0.05))
        d.ellipse([2, 2, n - 3, n - 3], fill=BLACK)
        d.ellipse([lw, lw, n - lw - 1, n - lw - 1], fill=c1 + (255,))
        d.pieslice([lw, lw, n - lw - 1, n - lw - 1], 0, 90, fill=c2 + (255,))
        d.pieslice([lw, lw, n - lw - 1, n - lw - 1], 180, 270, fill=c2 + (255,))
        d.line([n / 2, lw, n / 2, n - lw], fill=BLACK, width=lw)
        d.line([lw, n / 2, n - lw, n / 2], fill=BLACK, width=lw)
        k = n * 0.22
        d.ellipse([n / 2 - k, n / 2 - k, n / 2 + k, n / 2 + k], fill=c1 + (255,), outline=BLACK, width=lw)
        k = n * 0.08
        d.ellipse([n / 2 - k, n / 2 - k, n / 2 + k, n / 2 + k], fill=BLACK)
    elif form == "wave":
        _outlined(d, [(n * 0.04, n * 0.14), (n * 0.96, n * 0.5), (n * 0.04, n * 0.86), (n * 0.26, n * 0.5)], c1, n)
        d.polygon([(n * 0.28, n * 0.34), (n * 0.7, n * 0.5), (n * 0.28, n * 0.66), (n * 0.38, n * 0.5)],
                  fill=c2 + (255,), outline=BLACK)
    elif form == "ufo":
        dome = [n * 0.24, n * 0.08, n * 0.76, n * 0.62]
        d.pieslice(dome, 180, 360, fill=(190, 240, 255, 200), outline=BLACK, width=max(3, int(n * 0.04)))
        rider((n * 0.37, n * 0.2, n * 0.63, n * 0.46))
        d.ellipse([n * 0.02, n * 0.4, n * 0.98, n * 0.78], fill=c1 + (255,), outline=BLACK,
                  width=max(3, int(n * 0.045)))
        d.rectangle([n * 0.12, n * 0.56, n * 0.88, n * 0.62], fill=_darker(c1, 0.7))
        for i in range(5):
            cx = n * (0.2 + i * 0.15)
            k = n * 0.04
            d.ellipse([cx - k, n * 0.59 - k, cx + k, n * 0.59 + k], fill=c2 + (255,), outline=BLACK)


def form_image(form, design, c1, c2, rider_id="classic", n=128):
    """Картинка формы: design — скин этой формы, rider_id — скин кубика, который сидит в корабле и НЛО."""
    from ui import form_art
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def rider(box):
        _cube(d, box, rider_id, c1, c2)

    if form == "cube":
        _cube(d, (0, 0, n - 1, n - 1), design, c1, c2)
    elif design.endswith("_classic") or design not in form_art.DRAW:
        _classic(form, d, n, c1, c2, rider)
    else:
        form_art.DRAW[design](d, n, c1, c2, rider)
    return img


def form_texture(form, skin_id=None, c1=None, c2=None, rider_id=None):
    """Готовая картинка формы. Без аргументов — выбранный игроком скин этой формы и его цвета."""
    cur = current(form)
    skin_id = skin_id or cur[0]
    c1 = tuple((c1 or cur[1])[:3])
    c2 = tuple((c2 or cur[2])[:3])
    if form == "cube":
        rider_id = skin_id
    else:
        rider_id = rider_id or current("cube")[0]
        if skin_id in SKIN_IDS:
            # старый вызов: передали скин кубика — значит, рисуем выбранный скин формы с этим пилотом
            rider_id, skin_id = skin_id, cur[0]
    key = ("form", form, skin_id, rider_id, c1, c2)
    return fx.textures.get(key, lambda: fx.make_texture(form_image(form, skin_id, c1, c2, rider_id), key))
