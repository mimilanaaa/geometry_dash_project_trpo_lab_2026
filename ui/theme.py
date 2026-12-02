import bisect
import os
import random
import time as clock
import zlib
import arcade

NEON = {
    "name": "neon",
    "title": "ARCADE",
    "fx": True,
    "scene": (40, 70, 210),
    "background": (40, 70, 210),
    "bg_top": (30, 50, 160),
    "bg_bottom": (40, 70, 210),
    "blobs": [],
    "panel": (20, 20, 40),
    "glass": (0, 0, 0, 90),
    "glass_line": (0, 0, 0, 0),
    "text": (255, 255, 255),
    "text_soft": (235, 235, 245),
    "accent": (120, 240, 40),
    "accent2": (0, 220, 255),
    "good": (110, 255, 70),
    "line": (255, 255, 255),
    "bar_back": (0, 0, 0, 110),
    "locked": (150, 150, 165),
    "ground_top": (14, 22, 70),
    "ground_bottom": (6, 10, 40),
    "object_fill": (0, 0, 0),
    "object_inner": (40, 40, 60),
    "object_line": (255, 255, 255),
    "block_line": (255, 255, 255),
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


# --- цвета сцены ---
# В основной теме фон меню медленно переливается по радуге (как в Geometry Dash),
# а у каждого уровня свой насыщенный цвет; участки корабля и перевёрнутой
# гравитации подсвечиваются следующими цветами уровня.

PALETTES = {
    "violet": {"title": "Фиолетовая", "color": (100, 30, 190)},
    "ocean": {"title": "Океан", "color": (25, 70, 210)},
    "sunset": {"title": "Закат", "color": (215, 75, 40)},
    "toxic": {"title": "Токсик", "color": (35, 160, 55)},
    "inferno": {"title": "Инферно", "color": (195, 25, 45)},
    "candy": {"title": "Конфета", "color": (210, 40, 165)},
    "ice": {"title": "Лёд", "color": (30, 145, 215)},
    "gold": {"title": "Золото", "color": (205, 145, 15)},
}

PALETTE_ORDER = ["violet", "ocean", "sunset", "toxic", "inferno", "candy", "ice", "gold"]
FADE_TIME = 0.8
MENU_CYCLE = 48.0
# цвета, которые плавно перетекают при смене палитры
BLEND_KEYS = ["scene", "background", "bg_top", "bg_bottom", "ground_top", "ground_bottom", "panel"]

palette = None          # имя активной палитры уровня или None (меню)
palette_from = None     # палитра, из которой идёт переход
palette_start = 0.0
_palette_themes = {}
_blended = {}


def hsv(h, s, v):
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return int(r * 255), int(g * 255), int(b * 255)


def scene_colors(color):
    """Все цвета сцены из одного основного: фон, его верх, земля."""
    return {
        "scene": tuple(color),
        "background": tuple(color),
        "bg_top": darker(color, 0.72),
        "bg_bottom": tuple(color),
        "ground_top": darker(color, 0.32),
        "ground_bottom": darker(color, 0.16),
        "panel": darker(color, 0.25),
    }


def menu_color():
    """Цвет фона меню: медленный круг по радуге."""
    return hsv(clock.perf_counter() / MENU_CYCLE + 0.62, 0.88, 0.86)


def scene_color():
    t = get_theme()
    if palette is None and t["fx"]:
        return menu_color()
    return t.get("scene", t["background"])


def palette_theme(name):
    """Основная тема, перекрашенная в палитру name. Имя темы остаётся "neon"."""
    if name not in _palette_themes:
        p = PALETTES.get(name, PALETTES["violet"])
        t = dict(NEON)
        t.update(scene_colors(p["color"]))
        t["palette"] = name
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
    step = int(k * 32)
    key = (old["palette"], palette, step)
    if key not in _blended:
        if len(_blended) > 200:
            _blended.clear()
        t = dict(target)
        for name in BLEND_KEYS:
            t[name] = mix(old[name], target[name], step / 32)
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
