import time as clock
import math
import arcade
from ui import theme
from ui import fx
from ui import form_view
from ui import shadow
from ui import art

ORB_COLOR = (255, 210, 0)
PAD_COLOR = (255, 90, 200)
GRAVITY_FLIP_COLOR = (255, 190, 0)      # жёлтый портал: гравитация вверх
GRAVITY_NORMAL_COLOR = (0, 190, 255)    # голубой портал: обычная гравитация


def gravity_color(gravity):
    return GRAVITY_FLIP_COLOR if gravity < 0 else GRAVITY_NORMAL_COLOR


def now():
    return clock.perf_counter()


def draw_spike(x, y, size, flip=False):
    """Шип в клетке [y, y + size]; перевёрнутый висит основанием на верхней грани клетки."""
    t = theme.get_theme()
    h = size / 2
    if flip:
        top = y + size
        points = [(x - h, top), (x + h, top), (x, y)]
        inner = [(x - h * 0.5, top - 5), (x + h * 0.5, top - 5), (x, y + size * 0.38)]
    else:
        points = [(x - h, y), (x + h, y), (x, y + size)]
        inner = [(x - h * 0.5, y + 5), (x + h * 0.5, y + 5), (x, y + size * 0.62)]
    if t["fx"]:
        g = art.GLOW * size / 50
        arcade.draw_texture_rect(art.spike(), arcade.LBWH(x - h - g, y - g, size + g * 2, size + g * 2),
                                 angle=180 if flip else 0)
        return
    if flip:
        arcade.draw_polygon_filled([(x - h, y + size), (x + h, y + size), (x + h + size * 0.5, y + size * 0.65)],
                                   shadow.color())
    else:
        arcade.draw_polygon_filled([(x - h, y), (x + h, y), (x + h + size * 0.5, y + size * 0.35)], shadow.color())
    arcade.draw_polygon_filled(points, t["object_fill"])
    arcade.draw_polygon_outline(points, t["object_line"], 2)


def draw_block(x, y, size):
    t = theme.get_theme()
    h = size / 2
    if t["fx"]:
        g = art.GLOW * size / 50
        arcade.draw_texture_rect(art.block(), arcade.LBWH(x - h - g, y - g, size + g * 2, size + g * 2))
        return
    arcade.draw_polygon_filled([(x + h, y), (x + h + size * 0.4, y + size * 0.3),
                                (x + h + size * 0.4, y + size * 1.1), (x + h, y + size)], shadow.color())
    arcade.draw_lrbt_rectangle_filled(x - h, x + h, y, y + size, t["panel"])
    arcade.draw_lrbt_rectangle_outline(x - h, x + h, y, y + size, t["line"], 3)
    q = size / 4
    arcade.draw_lrbt_rectangle_outline(x - q, x + q, y + q, y + size - q, t["text_soft"], 2)


def draw_orb(x, y, size):
    t = theme.get_theme()
    r = size / 2.5
    cy = y + size / 2
    if t["fx"]:
        p = 0.5 + 0.5 * math.sin(now() * 6)
        d = (r + 3 * p) * 2 * (88 / 64)
        arcade.draw_texture_rect(art.ring(ORB_COLOR), arcade.LBWH(x - d / 2, cy - d / 2, d, d))
        return
    shadow.ground(x, y + 2, size * 0.6)
    arcade.draw_circle_outline(x, cy, r, ORB_COLOR, 5)
    arcade.draw_circle_filled(x, cy, r / 2.5, ORB_COLOR)


def draw_pad(x, y, size):
    t = theme.get_theme()
    h = size / 2
    if t["fx"]:
        g = art.GLOW * size / 50
        arcade.draw_texture_rect(art.pad(PAD_COLOR), arcade.LBWH(x - h - g, y - g, size + g * 2, size * 0.45 + g * 2))
        return
    arcade.draw_arc_filled(x, y, size, size * 0.8, PAD_COLOR, 0, 180)
    arcade.draw_lrbt_rectangle_filled(x - h, x + h, y, y + 3, theme.darker(PAD_COLOR))


def draw_arrow(x, y, size, up, color):
    """Стрелка гравитационного портала: наконечник и древко."""
    d = 1 if up else -1
    tip = y + size * 0.5 * d
    base = y
    arcade.draw_polygon_filled([(x, tip), (x - size * 0.45, base), (x + size * 0.45, base)], color)
    tail = y - size * 0.5 * d
    arcade.draw_lrbt_rectangle_filled(x - size * 0.15, x + size * 0.15, min(base, tail), max(base, tail), color)


def draw_portal(x, y, size, target_form="cube", speed=1.0, kind="form"):
    """Портал высотой size * 2.4 от y. kind: form, gravity_flip (жёлтый) или gravity_normal (голубой)."""
    t = theme.get_theme()
    if kind == "gravity_flip":
        color = GRAVITY_FLIP_COLOR
    elif kind == "gravity_normal":
        color = GRAVITY_NORMAL_COLOR
    else:
        color = theme.get_form_color(target_form)
    w = size * 0.8
    h = size * 2.4
    cy = y + h / 2
    if t["fx"]:
        p = 0.5 + 0.5 * math.sin(now() * 4)
        k = 1 + 0.04 * p
        tw = w * (72 / 44) * k
        th = h * (160 / 132) * k
        arcade.draw_texture_rect(art.portal(color), arcade.LBWH(x - tw / 2, cy - th / 2, tw, th))
    else:
        if kind != "gravity_normal":
            shadow.ground(x, y + 2, size)
        arcade.draw_ellipse_filled(x, cy, w, h, color + (60,))
        arcade.draw_ellipse_outline(x, cy, w, h, color, 6)
        arcade.draw_ellipse_outline(x, cy, w * 0.6, h * 0.8, theme.darker(color), 2)
    if kind == "form":
        form_view.draw_form(target_form, x, cy, size * 0.45)
    elif t["fx"]:
        a = size * 0.55
        arcade.draw_texture_rect(art.arrow(), arcade.LBWH(x - a / 2, cy - a / 2, a, a),
                                 angle=0 if kind == "gravity_flip" else 180)
    else:
        draw_arrow(x, cy, size * 0.6, kind == "gravity_flip", theme.darker(color))
    if speed != 1.0:
        fx.text("x" + str(speed), x, y + h + 8, t["text"], 12, theme.FONT_TITLE, anchor_x="center")


def draw_object(obj_type, x, y, size=50, properties=None):
    if obj_type == "spike":
        draw_spike(x, y, size, bool(properties and properties.get("flip")))
    elif obj_type == "block":
        draw_block(x, y, size)
    elif obj_type == "orb":
        draw_orb(x, y, size)
    elif obj_type == "pad":
        draw_pad(x, y, size)
    elif obj_type == "portal":
        target = "cube"
        if properties:
            target = properties.get("target_form", "cube")
        draw_portal(x, y, size, target)
    else:
        t = theme.get_theme()
        h = size / 2
        arcade.draw_lrbt_rectangle_outline(x - h, x + h, y, y + size, t["accent"], 2)
        fx.text("?", x, y + h, t["accent"], 16, theme.FONT_TITLE, anchor_x="center", anchor_y="center")


def draw_ground(width, ground_y, offset=0.0):
    t = theme.get_theme()
    if t["fx"]:
        scene = theme.scene_color()
        fx.shade(0, 0, width, ground_y, theme.darker(scene, 0.3))
        tiles = art.ground_tiles()
        tw = tiles.width / 2
        th = tiles.height / 2
        x = -(offset % tw)
        while x < width:
            arcade.draw_texture_rect(tiles, arcade.LBWH(x, ground_y - th, tw, th))
            x += tw
        _edge(0, width, ground_y)
        return
    arcade.draw_lrbt_rectangle_filled(0, width, 0, ground_y, t["panel"])
    arcade.draw_line(0, ground_y, width, ground_y, t["line"], 3)


def _edge(left, right, y):
    glow = art.line_glow()
    arcade.draw_texture_rect(glow, arcade.LBWH(left, y - 12, right - left, 24))
    arcade.draw_lrbt_rectangle_filled(left, right, y - 1, y + 1, (255, 255, 255))


def draw_ceiling(left, right, ceiling_y, top):
    """Потолок корабля и перевёрнутой гравитации на участке экрана [left, right]."""
    t = theme.get_theme()
    if t["fx"]:
        scene = theme.scene_color()
        fx.shade(left, ceiling_y, right - left, top - ceiling_y, theme.darker(scene, 0.3))
        _edge(left, right, ceiling_y)
        return
    arcade.draw_lrbt_rectangle_filled(left, right, ceiling_y, top, t["panel"])
    arcade.draw_line(left, ceiling_y, right, ceiling_y, t["line"], 3)
