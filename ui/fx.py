import os
import math
import random
from collections import OrderedDict

import arcade
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ui import theme
from ui import scale as ui_scale


class Cache:
    def __init__(self, limit):
        self.limit = limit
        self.items = OrderedDict()

    def get(self, key, make):
        if key in self.items:
            self.items.move_to_end(key)
            return self.items[key]
        value = make()
        self.items[key] = value
        if len(self.items) > self.limit:
            self.items.popitem(last=False)
        return value


textures = Cache(400)
GLOW_POWER = 2.4
texts = Cache(800)


def window():
    return arcade.get_window()


def additive(on=True):
    ctx = window().ctx
    ctx.blend_func = ctx.BLEND_ADDITIVE if on else ctx.BLEND_DEFAULT


def make_texture(img, key):
    # Контур столкновений нашим картинкам не нужен, а по умолчанию arcade считает его
    # попиксельно — это заметно тормозило создание каждой надписи и кнопки.
    img = img.convert("RGBA")
    w, h = img.size
    return arcade.Texture(img, hash=str(key), hit_box_points=((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2),
                                                               (-w / 2, h / 2)))


def ease_out_cubic(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 3


def ease_out_back(k):
    k = max(0.0, min(1.0, k))
    c = 1.70158
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


def smoothstep(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    k = max(0.0, min(1.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


def approach(current, target, dt, speed=12.0):
    return current + (target - current) * (1 - math.exp(-speed * dt))


def appear(time, delay, length=0.45):
    return ease_out_cubic((time - delay) / length)


def pulse(time, bpm=120.0):
    k = (time * bpm / 60.0) % 1.0
    return (1 - k) ** 3


def with_alpha(color, alpha):
    return arcade.types.Color(color[0], color[1], color[2], max(0, min(255, int(alpha))))


def rounded_points(l, b, w, h, r, seg=6):
    r = max(0.0, min(r, w / 2, h / 2))
    if r < 1:
        return [(l, b), (l + w, b), (l + w, b + h), (l, b + h)]
    pts = []
    corners = ((l + w - r, b + h - r, 0), (l + r, b + h - r, 90), (l + r, b + r, 180), (l + w - r, b + r, 270))
    for cx, cy, a0 in corners:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def shape_texture(w, h, r, width=0):
    """Белый скруглённый прямоугольник (или рамка толщиной width) — красится при выводе.

    Раньше такие фигуры каждый кадр собирались из многоугольника, и это съедало
    больше половины времени кадра. Теперь фигура рисуется один раз и кэшируется.
    """
    qw = max(4, int(round(w / 4)) * 4)
    qh = max(4, int(round(h / 4)) * 4)
    qr = int(round(min(r, qw / 2, qh / 2)))
    qwidth = round(width * 2) / 2
    key = ("shape", qw, qh, qr, qwidth)

    def make():
        s = 2
        img = Image.new("L", (qw * s, qh * s), 0)
        d = ImageDraw.Draw(img)
        box = [0, 0, qw * s - 1, qh * s - 1]
        if qwidth:
            d.rounded_rectangle(box, qr * s, outline=255, width=max(1, int(qwidth * s)))
        else:
            d.rounded_rectangle(box, qr * s, fill=255)
        white = Image.new("L", img.size, 255)
        return make_texture(Image.merge("RGBA", (white, white, white, img)), key)

    return textures.get(key, make)


def _color(color):
    if isinstance(color, arcade.types.Color):
        return color
    if len(color) == 4:
        return arcade.types.Color(*color)
    return arcade.types.Color(color[0], color[1], color[2], 255)


def rounded(l, b, w, h, r, color):
    if w <= 0 or h <= 0:
        return
    arcade.draw_texture_rect(shape_texture(w, h, r), arcade.LBWH(l, b, w, h), color=_color(color))


def rounded_outline(l, b, w, h, r, color, width=2):
    if w <= 0 or h <= 0:
        return
    arcade.draw_texture_rect(shape_texture(w, h, r, width), arcade.LBWH(l, b, w, h), color=_color(color))


def blur_shape(kind, w, h, r, spread):
    w = int(w)
    h = int(h)
    key = ("blur", kind, w, h, int(r), int(spread))

    def make():
        pad = int(spread * 2.4)
        img = Image.new("L", (w + pad * 2, h + pad * 2), 0)
        d = ImageDraw.Draw(img)
        box = [pad, pad, pad + w, pad + h]
        if kind == "circle":
            d.ellipse(box, fill=255)
        elif kind == "tri":
            d.polygon([(pad, pad + h), (pad + w, pad + h), (pad + w / 2, pad)], fill=255)
        elif kind == "tri_down":
            d.polygon([(pad, pad), (pad + w, pad), (pad + w / 2, pad + h)], fill=255)
        else:
            d.rounded_rectangle(box, int(min(r, w / 2, h / 2)), fill=255)
        img = img.filter(ImageFilter.GaussianBlur(spread * 0.75))
        rgba = Image.merge("RGBA", (img, img, img, img))
        return make_texture(rgba, key)

    return textures.get(key, make), int(spread * 2.4)


def glow(l, b, w, h, r, color, alpha=90, spread=18, kind="rect"):
    if not theme.get_theme()["fx"] or alpha <= 0:
        return
    tex, pad = blur_shape(kind, w, h, r, spread)
    k = max(0.0, min(1.0, alpha * GLOW_POWER / 255))
    tint = arcade.types.Color(int(color[0] * k), int(color[1] * k), int(color[2] * k), 255)
    additive(True)
    arcade.draw_texture_rect(tex, arcade.LBWH(l - pad, b - pad, w + pad * 2, h + pad * 2), color=tint)
    additive(False)


def glow_circle(x, y, radius, color, alpha=120, spread=16):
    glow(x - radius, y - radius, radius * 2, radius * 2, radius, color, alpha, spread, "circle")


def soft_shadow(l, b, w, h, r, alpha=110, spread=16, dy=-10):
    tex, pad = blur_shape("rect", w, h, r, spread)
    arcade.draw_texture_rect(tex, arcade.LBWH(l - pad, b - pad + dy, w + pad * 2, h + pad * 2),
                             color=with_alpha((0, 0, 0), alpha))


def text(value, x, y, color, size, font=None, bold=False, anchor_x="left", anchor_y="baseline",
         width=None, multiline=False, align="left"):
    size = size * ui_scale.factor
    font = font or theme.FONT
    key = (value, size, font, bold, anchor_x, anchor_y, width, multiline, align)

    def make():
        return arcade.Text(value, 0, 0, color, size, font_name=font, bold=bold, anchor_x=anchor_x,
                           anchor_y=anchor_y, width=width, multiline=multiline, align=align)

    t = texts.get(key, make)
    t.x = x
    t.y = y
    if t.color != color:
        t.color = color
    t.draw()
    return t


def measure(value, size, font=None, bold=False):
    size = size * ui_scale.factor
    font = font or theme.FONT
    key = ("m", value, size, font, bold)
    return texts.get(key, lambda: arcade.Text(value, 0, 0, (0, 0, 0), size, font_name=font, bold=bold)).content_width


def rounded_gradient(l, b, w, h, r, c1, c2, vertical=False, alpha=255):
    if w <= 2 or h <= 2:
        return
    qw = int(w) // 2 * 2
    qh = int(h) // 2 * 2
    key = ("rgrad", qw, qh, int(r), tuple(c1[:3]), tuple(c2[:3]), vertical)

    def make():
        n = qh if vertical else qw
        k = np.linspace(0, 1, n)
        arr = np.zeros((qh, qw, 4), dtype="uint8")
        for i in range(3):
            line = (c1[i] * (1 - k) + c2[i] * k).astype("uint8")
            arr[:, :, i] = line[:, None] if vertical else line[None, :]
        mask = Image.new("L", (qw, qh), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, qw - 1, qh - 1], int(min(r, qw / 2, qh / 2)), fill=255)
        arr[:, :, 3] = np.asarray(mask)
        return make_texture(Image.fromarray(arr), key)

    arcade.draw_texture_rect(textures.get(key, make), arcade.LBWH(l, b, w, h), color=with_alpha((255, 255, 255), alpha))


labels = Cache(700)


def font_file(font):
    name = "RussoOne-Regular.ttf" if font in (None, theme.FONT_TITLE, "Russo One") else "Montserrat-Bold.ttf"
    return os.path.join(theme.FONT_FOLDER, name)


def label_texture(value, size, color, outline, stroke, font, fill_to=None):
    """Картинка надписи: заливка (или градиент сверху вниз) и толстая обводка."""
    size = round(size * 2) / 2
    key = ("label", value, size, tuple(color[:3]), tuple(outline[:3]) if outline else None, stroke, font,
           tuple(fill_to[:3]) if fill_to else None)

    def make():
        s = 2
        try:
            pil_font = ImageFont.truetype(font_file(font), max(4, int(size * 1.333 * s)))
        except OSError:
            pil_font = ImageFont.load_default()
        sw = int(round(stroke * s)) if outline else 0
        ascent, descent = pil_font.getmetrics()
        dummy = ImageDraw.Draw(Image.new("L", (1, 1)))
        width = int(dummy.textlength(value, font=pil_font)) + sw * 2 + 4
        height = ascent + descent + sw * 2
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if outline:
            d.text((sw + 2, sw), value, font=pil_font, fill=tuple(outline[:3]) + (255,), stroke_width=sw,
                   stroke_fill=tuple(outline[:3]) + (255,))
            d.text((sw + 2, sw + max(1, sw // 2)), value, font=pil_font, fill=tuple(outline[:3]) + (255,),
                   stroke_width=sw, stroke_fill=tuple(outline[:3]) + (255,))
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).text((sw + 2, sw), value, font=pil_font, fill=255)
        if fill_to:
            k = np.linspace(0, 1, height)[:, None]
            arr = np.zeros((height, width, 4), dtype="uint8")
            for i in range(3):
                arr[:, :, i] = (color[i] * (1 - k) + fill_to[i] * k).astype("uint8")
            arr[:, :, 3] = 255
            fill = Image.fromarray(arr)
        else:
            fill = Image.new("RGBA", (width, height), tuple(color[:3]) + (255,))
        img.paste(fill, (0, 0), mask)
        return make_texture(img, key), width / s, height / s, (descent + sw) / s

    return labels.get(key, make)


def label(value, x, y, size, color=(255, 255, 255), outline=(0, 0, 0), anchor_x="left", anchor_y="baseline",
          alpha=255, stroke=None, font=None, fill_to=None, scale=1.0):
    """Надпись в стиле Geometry Dash: белая с чёрной обводкой. Возвращает ширину."""
    size = size * ui_scale.factor
    if not value:
        return 0
    value = plain(value)
    if stroke is None:
        stroke = max(1.5, size * 0.11)
    if len(color) == 4:
        alpha = alpha * color[3] / 255
    tex, w, h, base = label_texture(value, size, color, outline, round(stroke * 2) / 2, font, fill_to)
    w *= scale
    h *= scale
    base *= scale
    l = x - (w / 2 if anchor_x == "center" else w if anchor_x == "right" else 0)
    if anchor_y == "center":
        b = y - h / 2
    elif anchor_y == "top":
        b = y - h
    elif anchor_y == "bottom":
        b = y
    else:
        b = y - base
    arcade.draw_texture_rect(tex, arcade.LBWH(l, b, w, h), alpha=int(max(0, min(255, alpha))))
    return w


ARROWS = {"← →": "стрелки", "↑ ↓": "стрелки", "←": "<", "→": ">", "↑": "вверх", "↓": "вниз"}


def plain(value):
    """В шрифтах игры нет стрелок — заменяем их словами, чтобы не было пустых квадратиков."""
    for a, b in ARROWS.items():
        value = value.replace(a, b)
    return value


def label_width(value, size, stroke=None, font=None):
    size = size * ui_scale.factor
    value = plain(value)
    if stroke is None:
        stroke = max(1.5, size * 0.11)
    return label_texture(value, size, (255, 255, 255), (0, 0, 0), round(stroke * 2) / 2, font)[1]


def title(value, x, y, color, size, glow_color=None, anchor_x="left", anchor_y="baseline", spread=3):
    t = theme.get_theme()
    if t["fx"]:
        label(value, x, y, size, color, (0, 0, 0), anchor_x=anchor_x, anchor_y=anchor_y)
        return
    text(value, x + 3, y - 3, with_alpha(theme.darker(t["text"], 0.3), 60), size, theme.FONT_TITLE,
         anchor_x=anchor_x, anchor_y=anchor_y)
    text(value, x, y, color, size, theme.FONT_TITLE, anchor_x=anchor_x, anchor_y=anchor_y)


def gradient_texture(c1, c2):
    key = ("grad", tuple(c1[:3]), tuple(c2[:3]))

    def make():
        arr = np.zeros((2, 256, 4), dtype="uint8")
        k = np.linspace(0, 1, 256)
        for i in range(3):
            arr[:, :, i] = (c1[i] * (1 - k) + c2[i] * k).astype("uint8")
        arr[:, :, 3] = 255
        return make_texture(Image.fromarray(arr), key)

    return textures.get(key, make)


def gradient_rect(l, b, w, h, c1, c2, alpha=255):
    if w <= 0 or h <= 0:
        return
    arcade.draw_texture_rect(gradient_texture(c1, c2), arcade.LBWH(l, b, w, h), color=with_alpha((255, 255, 255), alpha))


def vertical_texture(top, bottom):
    key = ("vgrad", tuple(top[:3]), tuple(bottom[:3]))

    def make():
        arr = np.zeros((256, 2, 4), dtype="uint8")
        k = np.linspace(0, 1, 256)
        for i in range(3):
            arr[:, :, i] = (top[i] * (1 - k) + bottom[i] * k).astype("uint8")[:, None]
        arr[:, :, 3] = 255
        return make_texture(Image.fromarray(arr), key)

    return textures.get(key, make)


def vertical_gradient(l, b, w, h, top, bottom, alpha=255):
    if w <= 0 or h <= 0:
        return
    arcade.draw_texture_rect(vertical_texture(top, bottom), arcade.LBWH(l, b, w, h), alpha=int(alpha))


def shade(l, b, w, h, color, alpha=255):
    """Вертикальный градиент одного цвета (снизу светлее). Не создаёт новых картинок при смене цвета."""
    if w <= 0 or h <= 0:
        return
    from ui import art
    arcade.draw_texture_rect(art.vertical_shade(), arcade.LBWH(l, b, w, h),
                             color=arcade.types.Color(int(color[0]), int(color[1]), int(color[2]), int(alpha)))


def progress_bar(l, b, w, h, value, c1, c2):
    t = theme.get_theme()
    r = h / 2
    value = max(0.0, min(1.0, value))
    fill = w * value
    if t["fx"]:
        rounded(l - 3, b - 3, w + 6, h + 6, r + 3, (0, 0, 0, 160))
        rounded(l, b, w, h, r, (255, 255, 255, 30))
        if fill > 0:
            fw = max(h, fill)
            rounded(l, b, fw, h, r, c1)
            rounded(l + 3, b + h * 0.5, max(0, fw - 6), h * 0.35, h * 0.18, (255, 255, 255, 70))
        return
    rounded(l, b, w, h, r, t["bar_back"] if len(t["bar_back"]) == 4 else t["bar_back"] + (255,))
    if fill > 0:
        rounded(l, b, max(fill, h), h, r, c1)


class Background:
    """Фон основной темы: цвет сцены с мягким градиентом и узор из крупных плит.

    Цвет меняется каждый кадр (радуга в меню, палитры на уровне), но картинки
    при этом не пересоздаются: серые заготовки просто окрашиваются при выводе.
    """

    def warm(self, names):
        """Оставлено для совместимости: фон больше не нужно строить заранее."""

    def draw(self, time=0.0, offset=0.0, dim=0):
        from ui import art
        t = theme.get_theme()
        win = window()
        w = win.width
        h = win.height
        if not t["fx"]:
            win.clear(color=t["background"])
            return
        color = theme.scene_color()
        shade(0, 0, w, h, color)
        tiles = art.sky_tiles()
        tw = tiles.width / 2
        th = tiles.height / 2
        x = -((offset * 0.22 + time * 10) % tw)
        while x < w:
            arcade.draw_texture_rect(tiles, arcade.LBWH(x, h - th + 60, tw, th))
            x += tw
        if dim:
            arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (0, 0, 0, int(dim * 0.6)))


background = Background()


def glass(l, b, w, h, r=18, border=None, fill_alpha=None, shadow=True):
    """Панель. В основной теме — тёмная полупрозрачная плашка, как карточка уровня в Geometry Dash."""
    t = theme.get_theme()
    if w <= 2 or h <= 2:
        return
    if not t["fx"]:
        if shadow:
            arcade.draw_lrbt_rectangle_filled(l + 7, l + w + 7, b - 7, b + h - 7,
                                              (0, 0, 0, 60) if t["name"] == "swiss" else (0, 0, 0, 170))
        arcade.draw_lrbt_rectangle_filled(l, l + w, b, b + h, t["panel"])
        arcade.draw_lrbt_rectangle_outline(l, l + w, b, b + h, border or t["line"], 2)
        return
    rounded(l, b, w, h, r, (0, 0, 0, 95 if fill_alpha is None else min(255, fill_alpha + 70)))
    if border is not None and len(border) == 4 and border[3] > 0:
        rounded_outline(l, b, w, h, r, border, 2.5)


def overlay(alpha=170):
    t = theme.get_theme()
    win = window()
    color = (0, 0, 0, min(220, int(alpha * 0.95))) if t["fx"] else with_alpha(t["background"], min(235, alpha + 40))
    arcade.draw_lrbt_rectangle_filled(0, win.width, 0, win.height, color)


class Sparkles:
    def __init__(self, count=40, seed=11):
        rnd = random.Random(seed)
        self.items = [[rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(2, 5), rnd.uniform(0.02, 0.07),
                       rnd.uniform(0, math.tau)] for _ in range(count)]

    def draw(self, time):
        t = theme.get_theme()
        if not t["fx"]:
            return
        win = window()
        additive(True)
        for x, y, s, v, ph in self.items:
            yy = ((y + time * v) % 1.1 - 0.05) * win.height
            xx = x * win.width + math.sin(time * 0.8 + ph) * 12
            a = int(60 + 60 * math.sin(time * 2 + ph))
            arcade.draw_lrbt_rectangle_filled(xx, xx + s, yy, yy + s, (255, 255, 255, max(10, a)))
        additive(False)


class Burst:
    def __init__(self, x, y, color, count=22, seed=None):
        rnd = random.Random(seed)
        self.parts = []
        for _ in range(count):
            a = rnd.uniform(0, math.tau)
            sp = rnd.uniform(160, 560)
            self.parts.append([x, y, math.cos(a) * sp, math.sin(a) * sp + 160, rnd.uniform(5, 13), 1.0])
        self.color = color

    def update(self, dt):
        for p in self.parts:
            p[3] -= 1300 * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[5] = max(0.0, p[5] - dt * 1.1)

    def draw(self):
        fx_on = theme.get_theme()["fx"]
        for x, y, vx, vy, s, life in self.parts:
            if life <= 0:
                continue
            h = s * (0.5 + 0.5 * life) / 2
            if fx_on:
                glow_circle(x, y, h, self.color, int(90 * life), 8)
            arcade.draw_lrbt_rectangle_filled(x - h, x + h, y - h, y + h, with_alpha(self.color, 255 * life))
