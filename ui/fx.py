import math
import random
from collections import OrderedDict

import arcade
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ui import theme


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
    return arcade.Texture(img.convert("RGBA"), hash=str(key))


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


def rounded(l, b, w, h, r, color):
    arcade.draw_polygon_filled(rounded_points(l, b, w, h, r), color)


def rounded_outline(l, b, w, h, r, color, width=2):
    arcade.draw_polygon_outline(rounded_points(l, b, w, h, r), color, width)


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


def title(value, x, y, color, size, glow_color=None, anchor_x="left", anchor_y="baseline", spread=3):
    t = theme.get_theme()
    if t["fx"] and glow_color is not None:
        additive(True)
        g = with_alpha(glow_color, 46)
        for dx, dy in ((-spread, 0), (spread, 0), (0, -spread), (0, spread),
                       (-spread, -spread), (spread, spread), (-spread, spread), (spread, -spread)):
            text(value, x + dx, y + dy, g, size, theme.FONT_TITLE, anchor_x=anchor_x, anchor_y=anchor_y)
        additive(False)
    elif not t["fx"]:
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


def progress_bar(l, b, w, h, value, c1, c2):
    t = theme.get_theme()
    r = h / 2
    rounded(l, b, w, h, r, t["bar_back"] if len(t["bar_back"]) == 4 else t["bar_back"] + (255,))
    fill = w * max(0.0, min(1.0, value))
    if fill <= 0:
        return
    if t["fx"]:
        end_color = theme.mix(c1, c2, value)
        gradient_rect(l + r, b, max(0, fill - 2 * r), h, c1, end_color)
        arcade.draw_circle_filled(l + r, b + r, r, c1)
        arcade.draw_circle_filled(l + max(r, fill - r), b + r, r, end_color)
        glow(l, b, fill, h, r, end_color, 50, 12)
    else:
        rounded(l, b, max(fill, h), h, r, c1)


class Background:
    def __init__(self):
        self.images = {}
        rnd = random.Random(7)
        self.squares = []
        for i in range(34):
            layer = i % 3
            self.squares.append({
                "x": rnd.uniform(0, 1500),
                "y": rnd.uniform(-50, 760),
                "s": rnd.choice([40, 60, 90, 120, 160]) * (0.6 + 0.3 * layer),
                "layer": layer,
                "a": rnd.randint(12, 30),
                "phase": rnd.uniform(0, math.tau),
            })

    def build(self, t, w, h):
        key = (t["name"], t.get("palette", ""), w, h)
        if key in self.images:
            return self.images[key]
        top = t["bg_top"]
        bottom = t["bg_bottom"]
        k = np.linspace(1, 0, h)[:, None]
        arr = np.zeros((h, w, 3), dtype="float32")
        for i in range(3):
            arr[:, :, i] = top[i] * (1 - k) + bottom[i] * k
        if t["blobs"]:
            # пятна света считаем в четверть размера — так в 10 раз быстрее, а после размытия не видно разницы
            sw, sh = max(1, w // 4), max(1, h // 4)
            glow_img = Image.new("RGB", (sw, sh), (0, 0, 0))
            g = ImageDraw.Draw(glow_img)
            spots = [(0.64, -0.28, 0.53, 0.86), (-0.23, 0.53, 0.62, 0.86), (0.31, 0.35, 0.39, 0.55)]
            for (sx, sy, sw2, sh2), c in zip(spots, t["blobs"]):
                g.ellipse([sw * sx, sh * sy, sw * (sx + sw2), sh * (sy + sh2)], fill=tuple(c))
            glow_img = glow_img.filter(ImageFilter.GaussianBlur(min(sw, sh) / 6)).resize((w, h), Image.BILINEAR)
            arr += np.asarray(glow_img, dtype="float32")
            arr += self.noise(w, h)
        img = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))
        small = img.resize((max(1, w // 2), max(1, h // 2)), Image.BILINEAR)
        blurred = small.filter(ImageFilter.GaussianBlur(11)).resize((w, h), Image.BILINEAR)
        result = (make_texture(img, ("bg",) + key), blurred)
        self.images[key] = result
        return result

    def noise(self, w, h):
        key = ("noise", w, h)
        if key not in self.images:
            rnd = np.random.default_rng(3)
            self.images[key] = rnd.normal(0, 2.2, (h, w)).astype("float32")[:, :, None]
        return self.images[key]

    def warm(self, names):
        """Заранее строит фоны палитр уровня, чтобы смена цвета в игре не подтормаживала."""
        win = window()
        for name in names:
            self.build(theme.palette_theme(name), win.width, win.height)

    def draw(self, time=0.0, offset=0.0, dim=0):
        t = theme.get_theme()
        win = window()
        w = win.width
        h = win.height
        if not t["fx"]:
            win.clear(color=t["background"])
            return
        old, k = theme.fading()
        if old is not None:
            arcade.draw_texture_rect(self.build(old, w, h)[0], arcade.LBWH(0, 0, w, h))
        tex, _ = self.build(t, w, h)
        arcade.draw_texture_rect(tex, arcade.LBWH(0, 0, w, h), alpha=int(255 * k))
        speeds = (0.08, 0.18, 0.34)
        span = w + 400
        for sq in self.squares:
            x = (sq["x"] - offset * speeds[sq["layer"]] - time * 6 * (sq["layer"] + 1)) % span - 200
            y = sq["y"] + math.sin(time * 0.6 + sq["phase"]) * 8 * (sq["layer"] + 1)
            s = sq["s"]
            arcade.draw_lrbt_rectangle_outline(x, x + s, y, y + s, (255, 255, 255, sq["a"]), 2)
        if dim:
            arcade.draw_lrbt_rectangle_filled(0, w, 0, h, theme.darker(t["bg_top"], 0.5) + (dim,))

    def blurred(self, t=None):
        win = window()
        return self.build(t or theme.get_theme(), win.width, win.height)[1]


background = Background()


def glass_texture(l, b, w, h, r, t=None):
    t = t or theme.get_theme()
    win = window()
    ql = int(l) // 3 * 3
    qb = int(b) // 3 * 3
    key = ("glass", t["name"], t.get("palette", ""), win.width, win.height, ql, qb, int(w), int(h), int(r))

    def make():
        src = background.blurred(t)
        top = win.height - qb - int(h)
        crop = src.crop((ql, top, ql + int(w), top + int(h))).convert("RGBA")
        mask = Image.new("L", crop.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, crop.size[0] - 1, crop.size[1] - 1], int(r), fill=255)
        crop.putalpha(mask)
        return make_texture(crop, key)

    return textures.get(key, make)


def glass(l, b, w, h, r=18, border=None, fill_alpha=None, shadow=True):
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
    if shadow:
        soft_shadow(l, b, w, h, r, 90, 14, -10)
    old, k = theme.fading()
    if old is not None:
        arcade.draw_texture_rect(glass_texture(l, b, w, h, r, old), arcade.LBWH(l, b, w, h))
    arcade.draw_texture_rect(glass_texture(l, b, w, h, r), arcade.LBWH(l, b, w, h), alpha=int(255 * k))
    glass_fill = t["glass"] if fill_alpha is None else with_alpha(t["glass"], fill_alpha)
    rounded(l, b, w, h, r, glass_fill)
    rounded_outline(l, b, w, h, r, border or t["glass_line"], 1.5)
    arcade.draw_line(l + r, b + h - 1.5, l + w - r, b + h - 1.5, (255, 255, 255, 110), 1.5)


def overlay(alpha=170):
    t = theme.get_theme()
    win = window()
    color = theme.darker(t["bg_top"], 0.5) + (alpha,) if t["fx"] else with_alpha(t["background"], min(235, alpha + 40))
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
