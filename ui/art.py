"""Готовые картинки для основной темы: блоки, шипы, сферы, порталы, значки.

Каждая картинка рисуется один раз (через PIL, в двойном разрешении, чтобы была
чёткой на Retina) и дальше выводится одной командой. Это в разы быстрее, чем
собирать каждый объект из многоугольников в каждом кадре.
"""

import math
from PIL import Image, ImageDraw, ImageFilter
from ui import fx

S = 2          # во сколько раз картинка крупнее, чем на экране
GLOW = 10      # запас по краям под свечение, в точках экрана


def _cached(key, make):
    return fx.textures.get(("art",) + key, lambda: fx.make_texture(make(), ("art",) + key))


def _glow_layer(size, draw_shape, blur, strength, color=(255, 255, 255)):
    mask = Image.new("L", size, 0)
    draw_shape(ImageDraw.Draw(mask))
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    mask = mask.point(lambda v: min(255, int(v * strength)))
    layer = Image.new("RGBA", size, color + (0,))
    layer.putalpha(mask)
    return layer


def _over(base, draw):
    """Рисует полупрозрачное поверх картинки с честным смешиванием (ImageDraw сам заменяет пиксели)."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw(ImageDraw.Draw(layer))
    return Image.alpha_composite(base, layer)


def block():
    """Блок: тёмный, с узором из треугольников и белой светящейся рамкой."""
    def make():
        n = 50 * S
        g = GLOW * S
        w = n + g * 2
        box = [g, g, g + n - 1, g + n - 1]
        img = _glow_layer((w, w), lambda d: d.rectangle(box, outline=255, width=3 * S), 4 * S, 0.9)
        body = Image.new("RGBA", (w, w), (0, 0, 0, 0))
        ImageDraw.Draw(body).rectangle(box, fill=(0, 0, 0, 225))
        l, t, r, b = g, g, g + n, g + n

        def shine(d):
            for i in range(int(n * 0.4)):
                a = int(34 * (1 - i / (n * 0.4)))
                d.line([l + 3 * S, t + 3 * S + i, r - 3 * S, t + 3 * S + i], fill=(255, 255, 255, a))
            q = n * 0.2
            d.rectangle([l + q, t + q, r - q, b - q], outline=(255, 255, 255, 40), width=S)
        body = _over(body, shine)
        ImageDraw.Draw(body).rectangle(box, outline=(255, 255, 255, 255), width=int(2.5 * S))
        return Image.alpha_composite(img, body)
    return _cached(("block",), make)


def spike():
    """Шип остриём вверх: чёрный с белым контуром и мягким свечением."""
    def make():
        n = 50 * S
        g = GLOW * S
        w = n + g * 2
        pts = [(g + 2 * S, g + n - 1), (g + n - 2 * S, g + n - 1), (g + n / 2, g + 1)]
        img = _glow_layer((w, w), lambda d: d.polygon(pts, outline=255, width=3 * S), 4 * S, 0.9)
        body = Image.new("RGBA", (w, w), (0, 0, 0, 0))
        ImageDraw.Draw(body).polygon(pts, fill=(0, 0, 0, 240))
        inner = [(g + n * 0.32, g + n - 4 * S), (g + n * 0.68, g + n - 4 * S), (g + n / 2, g + n * 0.42)]
        body = _over(body, lambda d: d.polygon(inner, fill=(255, 255, 255, 34)))
        ImageDraw.Draw(body).line(pts + [pts[0]], fill=(255, 255, 255, 255), width=int(2.5 * S), joint="curve")
        return Image.alpha_composite(img, body)
    return _cached(("spike",), make)


def ring(color, ring_width=5):
    """Кольцо сферы прыжка (рисуется размером 1×1, масштабируется при выводе)."""
    def make():
        n = 64 * S
        g = 12 * S
        w = n + g * 2
        box = [g, g, g + n, g + n]
        img = _glow_layer((w, w), lambda d: d.ellipse(box, outline=255, width=ring_width * S * 2), 6 * S, 1.2, color)
        d = ImageDraw.Draw(img)
        d.ellipse(box, outline=color + (255,), width=ring_width * S)
        c = g + n / 2
        k = n * 0.2
        d.ellipse([c - k, c - k, c + k, c + k], fill=(255, 250, 220, 255))
        return img
    return _cached(("ring", tuple(color), ring_width), make)


def pad(color):
    """Батут: полукруг с подсветкой."""
    def make():
        n = 50 * S
        g = GLOW * S
        w = n + g * 2
        h = int(n * 0.45) + g * 2
        box = [g, g, g + n, g + n * 0.9]
        img = _glow_layer((w, h), lambda d: d.pieslice(box, 180, 360, fill=255), 4 * S, 1.0, color)
        d = ImageDraw.Draw(img)
        d.pieslice(box, 180, 360, fill=color + (255,))
        d.rectangle([g, h - g - 3 * S, g + n, h - g], fill=(255, 255, 255, 230))
        return img
    return _cached(("pad", tuple(color)), make)


def portal(color):
    """Портал: вытянутое кольцо с полупрозрачной серединой."""
    def make():
        w0 = 44 * S
        h0 = 132 * S
        g = 14 * S
        size = (w0 + g * 2, h0 + g * 2)
        box = [g, g, g + w0, g + h0]
        img = _glow_layer(size, lambda d: d.ellipse(box, outline=255, width=6 * S), 6 * S, 0.9, color)
        d = ImageDraw.Draw(img)
        d.ellipse(box, fill=color + (40,))
        d.ellipse(box, outline=color + (255,), width=7 * S)
        d.ellipse([g + 9 * S, g + 14 * S, g + w0 - 9 * S, g + h0 - 14 * S], outline=(255, 255, 255, 150), width=2 * S)
        return img
    return _cached(("portal", tuple(color)), make)


def arrow():
    """Белая стрелка вверх для порталов гравитации."""
    def make():
        n = 40 * S
        img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.polygon([(n / 2, 0), (n, n * 0.5), (0, n * 0.5)], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
        d.rectangle([n * 0.34, n * 0.48, n * 0.66, n - 1], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
        return img
    return _cached(("arrow",), make)


def line_glow():
    """Светящаяся горизонтальная линия (край земли и потолка)."""
    def make():
        w = 64
        h = 24 * S
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rectangle([0, h / 2 - S, w, h / 2 + S], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(4 * S))
        mask = mask.point(lambda v: min(255, int(v * 1.6)))
        img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        img.putalpha(mask)
        return img
    return _cached(("line_glow",), make)


def ground_tiles():
    """Плитка земли 4 клетки шириной: тёмные швы и светлая верхняя кромка."""
    def make():
        cell = 120 * S
        h = 120 * S
        w = cell * 4
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for i in range(4):
            l = i * cell
            d.rectangle([l + 2 * S, 2 * S, l + cell - 2 * S, h], outline=(0, 0, 0, 70), width=3 * S)
            d.line([l + 6 * S, 8 * S, l + cell - 6 * S, 8 * S], fill=(255, 255, 255, 26), width=2 * S)
        return img
    return _cached(("ground_tiles",), make)


def sky_tiles():
    """Узор фона как в Geometry Dash: крупные квадратные плиты со швами. Повторяется по горизонтали."""
    def make():
        import random
        cell = 128
        cols = 8
        rows = 7
        w = cell * cols
        h = cell * rows
        img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        rnd = random.Random(5)
        taken = set()
        for row in range(rows):
            for col in range(cols):
                if (col, row) in taken:
                    continue
                size = 2 if rnd.random() < 0.3 and col < cols - 1 and row < rows - 1 \
                    and not {(col + 1, row), (col, row + 1), (col + 1, row + 1)} & taken else 1
                for dx in range(size):
                    for dy in range(size):
                        taken.add((col + dx, row + dy))
                l = col * cell * S
                t = row * cell * S
                r = l + cell * size * S
                b = t + cell * size * S
                shade = rnd.choice([(0, 0, 0, 0), (0, 0, 0, 0), (255, 255, 255, 7), (0, 0, 0, 14)])
                d.rounded_rectangle([l + 5 * S, t + 5 * S, r - 5 * S, b - 5 * S], radius=6 * S,
                                    fill=shade, outline=(0, 0, 0, 34), width=4 * S)
                d.line([l + 12 * S, t + 10 * S, r - 12 * S, t + 10 * S], fill=(255, 255, 255, 14), width=2 * S)
        return img
    return _cached(("sky_tiles",), make)


def vertical_shade():
    """Градиент из серого в белый — красится в нужный цвет при выводе."""
    def make():
        img = Image.new("RGBA", (2, 256), (0, 0, 0, 255))
        px = img.load()
        for y in range(256):
            v = int(255 * (0.7 + 0.3 * (y / 255)))
            px[0, y] = px[1, y] = (v, v, v, 255)
        return img
    return _cached(("vertical_shade",), make)


def lock():
    """Замок для закрытых скинов."""
    def make():
        n = 48 * S
        img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.arc([n * 0.25, n * 0.06, n * 0.75, n * 0.62], 180, 360, fill=(30, 30, 36, 255), width=int(n * 0.16))
        d.arc([n * 0.25, n * 0.06, n * 0.75, n * 0.62], 180, 360, fill=(200, 200, 210, 255), width=int(n * 0.09))
        d.rounded_rectangle([n * 0.14, n * 0.4, n * 0.86, n * 0.96], radius=6 * S, fill=(200, 200, 210, 255),
                            outline=(30, 30, 36, 255), width=3 * S)
        d.ellipse([n * 0.44, n * 0.56, n * 0.56, n * 0.68], fill=(30, 30, 36, 255))
        d.rectangle([n * 0.47, n * 0.62, n * 0.53, n * 0.8], fill=(30, 30, 36, 255))
        return img
    return _cached(("lock",), make)


def icon(name):
    """Белые значки для круглых кнопок: gear, cross, back, map, shapes, palette."""
    def make():
        n = 64 * S
        img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        white = (255, 255, 255, 255)
        dark = (0, 0, 0, 255)
        c = n / 2
        if name == "gear":
            pts = []
            for i in range(16):
                a = math.tau * i / 16
                rad = n * (0.44 if i % 2 == 0 else 0.33)
                pts.append((c + math.cos(a) * rad, c + math.sin(a) * rad))
            d.polygon(pts, fill=white, outline=dark, width=3 * S)
            d.ellipse([c - n * 0.14, c - n * 0.14, c + n * 0.14, c + n * 0.14], fill=dark)
        elif name == "cross":
            for a in (45, -45):
                rad = math.radians(a)
                dx = math.cos(rad) * n * 0.32
                dy = math.sin(rad) * n * 0.32
                d.line([c - dx, c - dy, c + dx, c + dy], fill=dark, width=int(n * 0.2))
                d.line([c - dx, c - dy, c + dx, c + dy], fill=white, width=int(n * 0.12))
        elif name == "back":
            pts = [(n * 0.2, c), (n * 0.62, n * 0.16), (n * 0.62, n * 0.84)]
            d.polygon(pts, fill=white, outline=dark, width=3 * S)
        elif name == "next":
            pts = [(n * 0.8, c), (n * 0.38, n * 0.16), (n * 0.38, n * 0.84)]
            d.polygon(pts, fill=white, outline=dark, width=3 * S)
        elif name == "map":
            for i, h in enumerate((0.3, 0.55, 0.42, 0.7)):
                l = n * (0.14 + i * 0.19)
                d.rectangle([l, n * (0.86 - h), l + n * 0.14, n * 0.86], fill=white, outline=dark, width=2 * S)
        elif name == "shapes":
            d.rectangle([n * 0.1, n * 0.48, n * 0.46, n * 0.84], fill=white, outline=dark, width=3 * S)
            d.ellipse([n * 0.52, n * 0.48, n * 0.88, n * 0.84], fill=white, outline=dark, width=3 * S)
            d.polygon([(c, n * 0.08), (n * 0.7, n * 0.42), (n * 0.3, n * 0.42)], fill=white, outline=dark, width=3 * S)
        elif name == "list":
            for i in range(3):
                y = n * (0.2 + i * 0.27)
                d.rectangle([n * 0.1, y, n * 0.28, y + n * 0.18], fill=white, outline=dark, width=3 * S)
                d.rectangle([n * 0.36, y + n * 0.02, n * 0.9, y + n * 0.16], fill=white, outline=dark, width=3 * S)
        elif name == "trash":
            d.rectangle([n * 0.24, n * 0.3, n * 0.76, n * 0.9], fill=white, outline=dark, width=3 * S)
            d.rectangle([n * 0.14, n * 0.18, n * 0.86, n * 0.3], fill=white, outline=dark, width=3 * S)
            d.rectangle([n * 0.4, n * 0.08, n * 0.6, n * 0.18], fill=white, outline=dark, width=3 * S)
            for fx_ in (0.38, 0.5, 0.62):
                d.line([n * fx_, n * 0.42, n * fx_, n * 0.8], fill=dark, width=3 * S)
        elif name == "music":
            d.ellipse([n * 0.14, n * 0.58, n * 0.42, n * 0.84], fill=white, outline=dark, width=3 * S)
            d.ellipse([n * 0.56, n * 0.5, n * 0.84, n * 0.76], fill=white, outline=dark, width=3 * S)
            d.polygon([(n * 0.36, n * 0.7), (n * 0.36, n * 0.18), (n * 0.84, n * 0.1), (n * 0.84, n * 0.62),
                       (n * 0.78, n * 0.62), (n * 0.78, n * 0.26), (n * 0.42, n * 0.32), (n * 0.42, n * 0.7)],
                      fill=white, outline=dark)
        return img
    return _cached(("icon", name), make)
