import bisect
import os
import random
import time as clock
import zlib
import arcade

NEON = {
    "name": "neon",
    "title": "NEON",
    "fx": True,
    "background": (24, 10, 66),
    "bg_top": (22, 8, 60),
    "bg_bottom": (88, 20, 146),
    "blobs": [(120, 30, 170), (20, 60, 175), (80, 20, 130)],
    "panel": (34, 18, 84),
    "glass": (255, 255, 255, 24),
    "glass_line": (255, 255, 255, 70),
    "text": (255, 255, 255),
    "text_soft": (200, 190, 245),
    "accent": (0, 229, 255),
    "accent2": (255, 60, 200),
    "good": (140, 255, 90),
    "line": (255, 255, 255),
    "bar_back": (255, 255, 255, 30),
    "locked": (120, 100, 170),
    "ground_top": (70, 16, 130),
    "ground_bottom": (26, 10, 80),
    "object_fill": (12, 6, 34),
    "object_inner": (60, 30, 120),
    "object_line": (255, 255, 255),
    "block_line": (0, 229, 255),
}

SWISS = {
    "name": "swiss",
    "title": "SWISS",
    "fx": False,
    "background": (245, 243, 238),
    "bg_top": (245, 243, 238),
    "bg_bottom": (245, 243, 238),
    "blobs": [],
    "panel": (255, 255, 255),
    "glass": (255, 255, 255, 255),
    "glass_line": (17, 17, 17, 255),
    "text": (17, 17, 17),
    "text_soft": (110, 110, 110),
    "accent": (225, 29, 42),
    "accent2": (225, 29, 42),
    "good": (30, 150, 60),
    "line": (17, 17, 17),
    "bar_back": (220, 218, 212),
    "locked": (190, 190, 190),
    "ground_top": (255, 255, 255),
    "ground_bottom": (255, 255, 255),
    "object_fill": (17, 17, 17),
    "object_inner": (17, 17, 17),
    "object_line": (225, 29, 42),
    "block_line": (17, 17, 17),
}

NOIR = {
    "name": "noir",
    "title": "NOIR",
    "fx": False,
    "background": (14, 14, 16),
    "bg_top": (14, 14, 16),
    "bg_bottom": (14, 14, 16),
    "blobs": [],
    "panel": (28, 28, 32),
    "glass": (28, 28, 32, 255),
    "glass_line": (240, 236, 226, 255),
    "text": (240, 236, 226),
    "text_soft": (150, 146, 138),
    "accent": (212, 175, 55),
    "accent2": (212, 175, 55),
    "good": (150, 200, 90),
    "line": (240, 236, 226),
    "bar_back": (50, 50, 56),
    "locked": (80, 80, 86),
    "ground_top": (28, 28, 32),
    "ground_bottom": (28, 28, 32),
    "object_fill": (240, 236, 226),
    "object_inner": (240, 236, 226),
    "object_line": (212, 175, 55),
    "block_line": (240, 236, 226),
}

THEMES = [NEON, SWISS, NOIR]

FORM_COLORS = {
    "cube": (255, 150, 20),
    "ship": (40, 140, 255),
    "ball": (255, 50, 90),
    "wave": (0, 230, 180),
    "ufo": (180, 90, 255),
}

FORM_NAMES = {
    "cube": "Куб",
    "ship": "Корабль",
    "ball": "Шар",
    "wave": "Волна",
    "ufo": "НЛО",
}

FORM_CONTROLS = {
    "cube": "Пробел — прыжок",
    "ship": "Зажать пробел — вверх",
    "ball": "Пробел — сменить гравитацию",
    "wave": "Зажать пробел — вверх",
    "ufo": "Пробел — подскок",
}

FORM_ORDER = ["cube", "ship", "ball", "wave", "ufo"]

AVAILABLE_FORMS = ["cube", "ship", "ball", "wave", "ufo"]

FONT_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")
FONT = "Arial"
FONT_TITLE = "Arial"


def load_fonts():
    global FONT, FONT_TITLE
    try:
        for name in ("RussoOne-Regular.ttf", "Montserrat-Regular.ttf", "Montserrat-Bold.ttf"):
            arcade.load_font(os.path.join(FONT_FOLDER, name))
        FONT = "Montserrat"
        FONT_TITLE = "Russo One"
    except Exception:
        FONT = "Arial"
        FONT_TITLE = "Arial"


load_fonts()

current = NEON


def get_theme():
    """Текущая тема; в неоновой теме на уровне — с палитрой этого уровня."""
    if palette is None:
        return current
    return scene_theme()


def set_theme(name):
    global current
    for t in THEMES:
        if t["name"] == name:
            current = t
            return
    current = NEON


def toggle_theme():
    global current
    i = THEMES.index(current) if current in THEMES else 0
    current = THEMES[(i + 1) % len(THEMES)]


def get_form_color(form):
    return FORM_COLORS.get(form, (128, 128, 128))


def darker(color, k=0.6):
    return (int(color[0] * k), int(color[1] * k), int(color[2] * k))


def mix(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


# --- палитры уровней (как в Geometry Dash: у каждого уровня свои цвета) ---
# Работают только в неоновой теме. У уровня есть основной цвет, а участки
# корабля и перевёрнутой гравитации подсвечиваются следующими палитрами.

PALETTES = {
    "violet": {"title": "Фиолетовая", "bg_top": (22, 8, 60), "bg_bottom": (88, 20, 146),
               "blobs": [(120, 30, 170), (20, 60, 175), (80, 20, 130)],
               "ground_top": (70, 16, 130), "ground_bottom": (26, 10, 80),
               "block_line": (0, 229, 255), "accent": (0, 229, 255), "accent2": (255, 60, 200)},
    "ocean": {"title": "Океан", "bg_top": (4, 14, 52), "bg_bottom": (8, 70, 160),
              "blobs": [(10, 90, 190), (0, 130, 170), (30, 40, 150)],
              "ground_top": (14, 60, 140), "ground_bottom": (4, 18, 64),
              "block_line": (0, 255, 200), "accent": (0, 255, 200), "accent2": (255, 200, 40)},
    "sunset": {"title": "Закат", "bg_top": (44, 6, 44), "bg_bottom": (170, 40, 70),
               "blobs": [(200, 70, 30), (150, 20, 90), (210, 110, 30)],
               "ground_top": (140, 26, 70), "ground_bottom": (50, 8, 34),
               "block_line": (255, 210, 60), "accent": (255, 200, 60), "accent2": (255, 80, 150)},
    "toxic": {"title": "Токсик", "bg_top": (4, 28, 22), "bg_bottom": (16, 110, 60),
              "blobs": [(30, 150, 50), (0, 110, 100), (100, 160, 0)],
              "ground_top": (18, 100, 50), "ground_bottom": (6, 36, 22),
              "block_line": (200, 255, 40), "accent": (190, 255, 40), "accent2": (0, 255, 180)},
    "inferno": {"title": "Инферно", "bg_top": (34, 4, 6), "bg_bottom": (150, 28, 12),
                "blobs": [(190, 50, 0), (130, 10, 20), (210, 100, 0)],
                "ground_top": (130, 28, 12), "ground_bottom": (46, 8, 6),
                "block_line": (255, 160, 40), "accent": (255, 150, 40), "accent2": (255, 70, 70)},
    "candy": {"title": "Конфета", "bg_top": (48, 8, 60), "bg_bottom": (180, 36, 140),
              "blobs": [(210, 50, 160), (110, 40, 190), (230, 90, 130)],
              "ground_top": (150, 28, 120), "ground_bottom": (56, 10, 60),
              "block_line": (120, 245, 255), "accent": (120, 240, 255), "accent2": (255, 240, 120)},
    "ice": {"title": "Лёд", "bg_top": (8, 22, 50), "bg_bottom": (36, 110, 160),
            "blobs": [(70, 160, 210), (30, 80, 160), (120, 190, 230)],
            "ground_top": (36, 100, 160), "ground_bottom": (10, 36, 76),
            "block_line": (225, 250, 255), "accent": (150, 235, 255), "accent2": (200, 160, 255)},
    "gold": {"title": "Золото", "bg_top": (32, 18, 4), "bg_bottom": (140, 92, 10),
             "blobs": [(190, 130, 20), (150, 70, 10), (210, 170, 40)],
             "ground_top": (130, 84, 10), "ground_bottom": (48, 28, 4),
             "block_line": (255, 236, 150), "accent": (255, 220, 80), "accent2": (255, 120, 40)},
}

PALETTE_ORDER = ["violet", "ocean", "sunset", "toxic", "inferno", "candy", "ice", "gold"]
FADE_TIME = 0.8
# цвета, которые плавно смешиваются при смене палитры; фон и земля смешиваются слоями (см. fading)
BLEND_KEYS = ["background", "panel", "text_soft", "accent", "accent2", "locked", "object_inner", "block_line"]

palette = None          # имя активной палитры уровня или None (меню)
palette_from = None     # палитра, из которой идёт переход
palette_start = 0.0
_palette_themes = {}
_blended = {}


# предельная яркость слоёв фона — как у фиолетовой палитры, чтобы все уровни были одинаково «глубокими»
BRIGHTNESS = {"bg_top": 26, "bg_bottom": 72, "blobs": 92, "ground_top": 61, "ground_bottom": 33}


def brightness(c):
    return 0.3 * c[0] + 0.45 * c[1] + 0.25 * c[2]


def limit(c, top):
    b = brightness(c)
    if b <= top:
        return tuple(c)
    return tuple(int(v * top / b) for v in c)


def palette_theme(name):
    """Неоновая тема, перекрашенная в палитру name. Имя темы остаётся "neon"."""
    if name not in _palette_themes:
        p = dict(PALETTES.get(name, PALETTES["violet"]))
        for key, top in BRIGHTNESS.items():
            p[key] = [limit(c, top) for c in p[key]] if key == "blobs" else limit(p[key], top)
        t = dict(NEON)
        t.update({k: v for k, v in p.items() if k != "title"})
        t["palette"] = name
        t["background"] = p["bg_top"]
        t["panel"] = mix(p["bg_top"], p["bg_bottom"], 0.25)
        t["text_soft"] = mix((255, 255, 255), p["bg_bottom"], 0.25)
        t["locked"] = mix(p["bg_bottom"], (255, 255, 255), 0.35)
        t["object_inner"] = mix(p["ground_top"], p["bg_bottom"], 0.4)
        _palette_themes[name] = t
    return _palette_themes[name]


def set_palette(name, smooth=True):
    """Включает палитру уровня; при smooth старая плавно перетекает в новую."""
    global palette, palette_from, palette_start
    if name == palette:
        return
    old = palette or "violet"
    palette = name
    palette_from = old if smooth and current is NEON else None
    palette_start = clock.perf_counter()


def clear_palette():
    global palette, palette_from
    palette = None
    palette_from = None


def fading():
    """(тема, из которой идёт переход, доля новой палитры 0..1) или (None, 1.0)."""
    if palette_from is None or current is not NEON:
        return None, 1.0
    k = (clock.perf_counter() - palette_start) / FADE_TIME
    if k >= 1:
        return None, 1.0
    return palette_theme(palette_from), k


def scene_theme():
    if palette is None or current is not NEON:
        return current
    target = palette_theme(palette)
    old, k = fading()
    if old is None:
        return target
    step = int(k * 24)
    key = (old["palette"], palette, step)
    if key not in _blended:
        if len(_blended) > 200:
            _blended.clear()
        t = dict(target)
        for name in BLEND_KEYS:
            t[name] = mix(old[name], target[name], step / 24)
        _blended[key] = t
    return _blended[key]


def palette_sequence(seed_text):
    """Порядок палитр уровня: первая — основная, дальше — для особых участков."""
    seed = zlib.crc32(str(seed_text).encode("utf-8"))
    names = list(PALETTE_ORDER)
    base = names.pop(seed % len(names))
    random.Random(seed).shuffle(names)
    return [base] + names


def level_seed(level):
    return str(_value(level, "track_hash", "") or "") + str(_value(level, "name", "") or "")


def section_palettes(sections, sequence):
    """sections — [(start, end, mode)]: обычный куб — основной цвет, остальное — по очереди."""
    result = []
    special = 0
    for i, (start, end, mode) in enumerate(sections):
        if mode == "cube" or i == 0:
            result.append(sequence[0])
        else:
            result.append(sequence[1 + special % (len(sequence) - 1)])
            special += 1
    return result


def find_sections(portals, length):
    """portals — [(x, тип, форма)], тип: form / gravity_flip / gravity_normal."""
    sections = []
    mode = "cube"
    form = "cube"
    start = 0.0
    for x, ptype, target in sorted(portals, key=lambda p: p[0]):
        if ptype == "gravity_flip":
            new_mode = "gravity"
        elif ptype == "gravity_normal":
            new_mode = form
        else:
            form = target
            new_mode = form
        if new_mode != mode:
            sections.append((start, x, mode))
            start = x
            mode = new_mode
    sections.append((start, max(length, start), mode))
    return sections


def _value(obj, key, default=None):
    v = obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)
    return getattr(v, "value", v)


def level_plan(level):
    """Где на уровне какая палитра: ([начало участка по x], [имя палитры])."""
    portals = []
    for p in _value(level, "portals", []) or []:
        portals.append((float(_value(p, "x", 0.0)), _value(p, "type", "form"), _value(p, "target_form", "cube")))
    sections = find_sections(portals, 0.0)
    names = section_palettes(sections, palette_sequence(level_seed(level)))
    return [s[0] for s in sections], names


def palette_at(plan, x):
    starts, names = plan
    return names[max(0, bisect.bisect_right(starts, x) - 1)]
