import os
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

FORM_ORDER = ["cube", "ship", "ball", "wave", "ufo"]

FIRST_VERSION_FORMS = ["cube", "ship"]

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
    return current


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
