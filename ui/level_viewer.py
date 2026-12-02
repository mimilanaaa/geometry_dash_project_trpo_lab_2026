import sys
import math
import bisect
import arcade
from PIL import Image, ImageDraw, ImageFilter
from ui import theme
from ui import settings
from ui import fx
from ui import object_view
from ui.widgets import chip, chip_width, hint
from generator.level_format import Level
from core.demo import make_demo_level

WIDTH = 1280
HEIGHT = 720
GROUND = 150
SIZE = 50
LEFT_PAD = 80
TOP_SPACE = 150
MINIMAP_H = 50
CLUSTER_PX = 46
MIN_ZOOM = 0.003
MAX_ZOOM = 2.0

KIND_NAMES = {"spike": "Шип", "block": "Блок", "orb": "Орб", "pad": "Батут", "portal": "Портал"}
MODE_NAMES = {"cube": "КУБ", "ship": "КОРАБЛЬ", "gravity": "ГРАВИТАЦИЯ", "ball": "ШАР", "wave": "ВОЛНА", "ufo": "НЛО"}


def value_of(item):
    if hasattr(item, "value"):
        return item.value
    return str(item)


def format_time(seconds):
    seconds = max(0.0, seconds)
    return str(int(seconds // 60)) + ":" + ("%05.2f" % (seconds % 60))


def kind_color(kind, target="cube"):
    t = theme.get_theme()
    if kind == "spike":
        return t["accent2"]
    if kind == "block":
        return t["accent"]
    if kind == "orb":
        return object_view.ORB_COLOR
    if kind == "pad":
        return object_view.PAD_COLOR
    if kind == "portal":
        return theme.get_form_color(target)
    return t["text"]


def mode_color(mode):
    if mode == "gravity":
        return object_view.GRAVITY_FLIP_COLOR
    return theme.get_form_color(mode)


class Item:
    __slots__ = ("kind", "x", "y", "time", "props", "target", "ptype", "speed")

    def __init__(self, kind, x, y, time, props=None, target="cube", ptype="form", speed=1.0):
        self.kind = kind
        self.x = x
        self.y = y
        self.time = time
        self.props = props or {}
        self.target = target
        self.ptype = ptype
        self.speed = speed


def marker_texture(hollow):
    """Белый кружок кластера со свечением; при выводе красится в цвет типа объекта."""
    key = ("marker", hollow)

    def make():
        n = 96
        img = Image.new("RGBA", (n, n), (255, 255, 255, 0))
        glow = Image.new("L", (n, n), 0)
        ImageDraw.Draw(glow).ellipse([n * 0.16, n * 0.16, n * 0.84, n * 0.84], fill=150)
        glow = glow.filter(ImageFilter.GaussianBlur(n * 0.06))
        img.putalpha(glow)
        d = ImageDraw.Draw(img, "RGBA")
        box = [n * 0.19, n * 0.19, n * 0.81, n * 0.81]
        d.ellipse(box, fill=(70, 70, 70, 235), outline=(255, 255, 255, 255), width=max(3, int(n * 0.05)))
        if not hollow:
            k = n * 0.11
            d.ellipse([n / 2 - k, n / 2 - k, n / 2 + k, n / 2 + k], fill=(255, 255, 255, 255))
        return fx.make_texture(img, key)

    return fx.textures.get(key, make)


class LevelViewerView(arcade.View):
    def __init__(self, level, on_back=None):
        super().__init__()
        self.level = level
        self.on_back = on_back
        items = []
        for obs in level.obstacles:
            items.append(Item(value_of(obs.type), obs.x, obs.y, obs.time, obs.properties))
        for p in level.portals:
            items.append(Item("portal", p.x, p.y, p.time, None, value_of(p.target_form),
                              value_of(getattr(p, "type", "form")), p.speed_multiplier))
        items.sort(key=lambda i: i.x)
        self.items = items
        self.xs = [i.x for i in items]
        self.floor = self.find_floor()
        self.speed = self.find_speed()
        self.length = self.find_length()
        self.sections = self.find_sections()
        self.density = self.find_density(160)
        self.height_px = self.find_height()
        self.zoom = self.fit_zoom() if self.length > WIDTH * 3 else 1.0
        self.zoom_target = self.zoom
        self.cam = 0.0
        self.cam_target = 0.0
        self.velocity = 0.0
        self.anchor = None
        self.drag = False
        self.drag_minimap = False
        self.mouse = (0, 0)
        self.time = 0.0
        self.seen = {}
        self.playing = False
        self.playhead = 0.0
        self.scroll = 0.0
        self.colors = theme.level_plan(level)
        self.palette = self.colors[1][0]
        if theme.current["fx"]:
            fx.background.warm(set(self.colors[1]))

    def find_floor(self):
        if len(self.level.obstacles) == 0:
            return 0
        return min(obs.y for obs in self.level.obstacles)

    def find_speed(self):
        for obj in self.items:
            if obj.time > 0 and obj.x > 0:
                return obj.x / obj.time
        return 300

    def find_length(self):
        last = self.level.duration * self.speed
        for obj in self.items:
            last = max(last, obj.x)
        return max(last, 1.0)

    def find_sections(self):
        sections = []
        mode = "cube"
        form = "cube"
        start = 0.0
        for item in self.items:
            if item.kind != "portal":
                continue
            if item.ptype == "gravity_flip":
                new_mode = "gravity"
            elif item.ptype == "gravity_normal":
                new_mode = form
            else:
                form = item.target
                new_mode = form
            if new_mode != mode:
                sections.append((start, item.x, mode))
                start = item.x
                mode = new_mode
        sections.append((start, self.length, mode))
        return sections

    def find_density(self, bins):
        counts = [0] * bins
        for item in self.items:
            if item.kind == "portal":
                continue
            i = min(bins - 1, int(item.x / self.length * bins))
            counts[i] += 1
        top = max(counts) if counts and max(counts) > 0 else 1
        return [c / top for c in counts]

    def fit_zoom(self):
        w = self.window.width if self.window else WIDTH
        return max(MIN_ZOOM, (w - LEFT_PAD - 40) / self.length)

    def find_height(self):
        top = SIZE
        for item in self.items:
            extra = SIZE * 2.4 if item.kind == "portal" else SIZE
            top = max(top, item.y - self.floor + extra)
        return top

    def vzoom(self):
        h = self.window.height if self.window else HEIGHT
        fit = (h - TOP_SPACE - GROUND - 30) / self.height_px
        return min(1.0, fit, max(self.zoom, 0.35))

    def to_screen(self, x):
        return LEFT_PAD + (x - self.cam) * self.zoom

    def to_world(self, sx):
        return self.cam + (sx - LEFT_PAD) / self.zoom

    def to_screen_y(self, y):
        return GROUND + (y - self.floor) * self.vzoom()

    def visible(self):
        w = self.window.width
        return self.to_world(-SIZE * 3), self.to_world(w + SIZE * 3)

    def clamp_cam(self, value):
        view = (self.window.width - LEFT_PAD) / self.zoom
        return max(-view * 0.3, min(self.length - view * 0.5, value))

    def on_update(self, delta_time):
        self.time += delta_time
        old_zoom = self.zoom
        self.zoom = math.exp(fx.approach(math.log(self.zoom), math.log(self.zoom_target), delta_time, 12))
        if self.anchor is not None:
            world, sx = self.anchor
            self.cam = world - (sx - LEFT_PAD) / self.zoom
            self.cam_target = self.cam
            if abs(self.zoom - self.zoom_target) < self.zoom_target * 0.002:
                self.anchor = None
        elif self.playing:
            self.playhead += delta_time
            px = self.playhead * self.speed
            self.cam_target = px - (self.window.width * 0.35 - LEFT_PAD) / self.zoom
            self.cam = fx.approach(self.cam, self.cam_target, delta_time, 8)
            if self.playhead * self.speed > self.length:
                self.playing = False
        elif not self.drag:
            if abs(self.velocity) > 1:
                self.cam_target += self.velocity * delta_time
                self.velocity *= math.exp(-4 * delta_time)
            self.cam_target = self.clamp_cam(self.cam_target)
            self.cam = fx.approach(self.cam, self.cam_target, delta_time, 14)
        if old_zoom != self.zoom:
            self.seen = {k: v for k, v in self.seen.items() if self.time - v < 0.4}

    def detail_amount(self):
        return fx.smoothstep(0.22, 0.42, self.zoom)

    def draw_sections(self):
        t = theme.get_theme()
        w = self.window.width
        h = self.window.height
        top = h - TOP_SPACE
        for start, end, mode in self.sections:
            l = max(0, self.to_screen(start))
            r = min(w, self.to_screen(end))
            if r <= l:
                continue
            color = mode_color(mode)
            arcade.draw_lrbt_rectangle_filled(l, r, GROUND, top, fx.with_alpha(color, 16 if t["fx"] else 22))
            arcade.draw_lrbt_rectangle_filled(l, r, top - 4, top, fx.with_alpha(color, 200))
            if r - l > 90:
                label_x = max(l + 10, 10)
                fx.text(MODE_NAMES.get(mode, mode.upper()), label_x, top - 22, fx.with_alpha(color, 230), 11,
                        theme.FONT_TITLE)

    def draw_beats(self):
        t = theme.get_theme()
        if self.level.bpm <= 0:
            return
        h = self.window.height
        w = self.window.width
        beat = 60 / self.level.bpm
        px_per_beat = beat * self.speed * self.zoom
        step = 1
        while px_per_beat * step < 14:
            step *= 2
        label_every = 4
        while px_per_beat * step * label_every < 110:
            label_every *= 2
        left, right = self.visible()
        first = max(0, int(left / self.speed / beat / step) * step)
        n = first
        top = h - TOP_SPACE - 4
        strong_lines = []
        weak_lines = []
        while True:
            time = n * beat
            x = time * self.speed
            if x > right or time > self.level.duration + beat:
                break
            sx = self.to_screen(x)
            strong = (n // step) % 4 == 0
            (strong_lines if strong else weak_lines).extend([(sx, GROUND), (sx, top)])
            if (n // step) % label_every == 0:
                fx.text(format_time(time)[:-3], sx + 4, GROUND - 22, t["text_soft"], 10, theme.FONT, bold=True)
            n += step
        # все линии сетки одной командой вместо отдельной команды на каждую
        if strong_lines:
            arcade.draw_lines(strong_lines, fx.with_alpha(t["text"], 40), 1)
        if weak_lines:
            arcade.draw_lines(weak_lines, fx.with_alpha(t["text"], 16), 1)

    def item_scale(self, index):
        if index not in self.seen:
            self.seen[index] = self.time
        return fx.ease_out_back((self.time - self.seen[index]) / 0.35)

    def draw_details(self, alpha):
        if alpha <= 0.01:
            return
        left, right = self.visible()
        lo = bisect.bisect_left(self.xs, left)
        hi = bisect.bisect_right(self.xs, right)
        size_base = SIZE * self.vzoom()
        play_x = self.playhead * self.speed if self.playing else None
        for i in range(lo, hi):
            item = self.items[i]
            sx = self.to_screen(item.x)
            k = self.item_scale(i) * (0.6 + 0.4 * alpha)
            size = size_base * k
            if play_x is not None and abs(item.x - play_x) < SIZE:
                size *= 1.15
            sy = self.to_screen_y(item.y)
            if item.kind == "portal":
                kind = item.ptype if item.ptype != "form" else "form"
                object_view.draw_portal(sx, sy, size, item.target, item.speed, kind)
            else:
                object_view.draw_object(item.kind, sx, sy, size, item.props)

    def clusters(self):
        left, right = self.visible()
        lo = bisect.bisect_left(self.xs, left)
        hi = bisect.bisect_right(self.xs, right)
        bins = {}
        for i in range(lo, hi):
            item = self.items[i]
            sx = self.to_screen(item.x)
            high = (item.y - self.floor) > SIZE * 1.5
            key = (int(sx // CLUSTER_PX), high)
            bins.setdefault(key, []).append(item)
        result = []
        for (col, high), group in bins.items():
            counts = {}
            for it in group:
                counts[it.kind] = counts.get(it.kind, 0) + 1
            main = max(counts, key=counts.get)
            target = next((it.target for it in group if it.kind == "portal"), "cube")
            if "portal" in counts:
                main = "portal"
            x = sum(self.to_screen(it.x) for it in group) / len(group)
            result.append({"key": (col, high), "x": x, "high": high, "items": group, "kind": main,
                           "target": target, "counts": counts})
        return result

    def cluster_y(self, cluster):
        return GROUND + (110 if cluster["high"] else 34)

    def draw_clusters(self, alpha):
        if alpha <= 0.01:
            return
        t = theme.get_theme()
        play_x = self.playhead * self.speed if self.playing else None
        for c in self.clusters():
            n = len(c["items"])
            k = self.item_scale(("c",) + c["key"])
            r = min(CLUSTER_PX / 2 - 3, 8 + math.sqrt(n) * 3) * k * (0.7 + 0.3 * alpha)
            if play_x is not None and c["items"][0].x <= play_x <= c["items"][-1].x + SIZE:
                r *= 1.25
            color = kind_color(c["kind"], c["target"])
            x = c["x"]
            y = self.cluster_y(c)
            if t["fx"]:
                d = r * 2 * 1.6
                tex = marker_texture(n > 1 and r > 11)
                arcade.draw_texture_rect(tex, arcade.LBWH(x - d / 2, y - d / 2, d, d),
                                         color=fx.with_alpha(color, 255 * alpha))
            else:
                arcade.draw_circle_filled(x, y, r, fx.with_alpha(t["panel"], 230 * alpha))
                arcade.draw_circle_outline(x, y, r, fx.with_alpha(color, 255 * alpha), 2.5)
                if not (n > 1 and r > 11):
                    arcade.draw_circle_filled(x, y, max(2, r * 0.35), fx.with_alpha(color, 255 * alpha))
            if n > 1 and r > 11:
                fx.text(str(n), x, y, fx.with_alpha(t["text"], 255 * alpha), 10 if n < 100 else 9, theme.FONT_TITLE,
                        anchor_x="center", anchor_y="center")

    def hovered(self):
        mx, my = self.mouse
        if my < GROUND - 30 or my > self.window.height - TOP_SPACE:
            return None
        if self.detail_amount() > 0.5:
            world = self.to_world(mx)
            radius = SIZE * 0.8 / self.zoom
            lo = bisect.bisect_left(self.xs, world - radius)
            hi = bisect.bisect_right(self.xs, world + radius)
            best = None
            for i in range(lo, hi):
                item = self.items[i]
                sy = self.to_screen_y(item.y) + SIZE * self.vzoom() / 2
                d = abs(self.to_screen(item.x) - mx) + abs(sy - my) * 0.6
                if d < 50 and (best is None or d < best[0]):
                    best = (d, item)
            return ("item", best[1]) if best else None
        best = None
        for c in self.clusters():
            d = math.hypot(c["x"] - mx, self.cluster_y(c) - my)
            if d < 30 and (best is None or d < best[0]):
                best = (d, c)
        return ("cluster", best[1]) if best else None

    def draw_tooltip(self):
        h = self.hovered()
        if not h:
            return
        t = theme.get_theme()
        beat = 60 / self.level.bpm if self.level.bpm > 0 else 0
        if h[0] == "item":
            it = h[1]
            title = KIND_NAMES.get(it.kind, it.kind)
            if it.kind == "portal":
                if it.ptype == "gravity_flip":
                    title = "Портал гравитации ↑"
                elif it.ptype == "gravity_normal":
                    title = "Портал гравитации ↓"
                else:
                    title = "Портал → " + theme.FORM_NAMES.get(it.target, it.target)
            lines = [format_time(it.time) + ("  ·  бит " + str(int(round(it.time / beat)) + 1) if beat else ""),
                     "высота " + str(int(round((it.y - self.floor) / SIZE))) + " кл."]
            color = kind_color(it.kind, it.target)
        else:
            c = h[1]
            items = c["items"]
            title = str(len(items)) + " объект" + ("" if len(items) == 1 else ("а" if len(items) < 5 else "ов"))
            parts = [KIND_NAMES.get(k, k).lower() + " " + str(v) for k, v in sorted(c["counts"].items(),
                                                                                    key=lambda kv: -kv[1])]
            lines = [", ".join(parts[:3]), format_time(items[0].time) + " – " + format_time(items[-1].time)]
            color = kind_color(c["kind"], c["target"])
        w = max(fx.measure(title, 14, theme.FONT_TITLE), max(fx.measure(s, 11, theme.FONT, True) for s in lines)) + 36
        hgt = 30 + 20 * len(lines)
        x = min(self.mouse[0] + 18, self.window.width - w - 12)
        y = min(self.mouse[1] + 18, self.window.height - TOP_SPACE - hgt)
        fx.glass(x, y, w, hgt, 14, border=fx.with_alpha(color, 200) if t["fx"] else color)
        arcade.draw_circle_filled(x + 16, y + hgt - 20, 5, color)
        fx.text(title, x + 28, y + hgt - 25, t["text"], 14, theme.FONT_TITLE)
        for i, line in enumerate(lines):
            fx.text(line, x + 16, y + hgt - 48 - i * 20, t["text_soft"], 11, theme.FONT, bold=True)

    def draw_playhead(self):
        if not (self.playing or self.playhead > 0):
            return
        t = theme.get_theme()
        sx = self.to_screen(self.playhead * self.speed)
        top = self.window.height - TOP_SPACE
        if t["fx"]:
            fx.glow(sx - 1, GROUND, 2, top - GROUND, 0, t["good"], 90, 10)
        arcade.draw_line(sx, GROUND - 10, sx, top, t["good"], 2)
        arcade.draw_polygon_filled([(sx - 7, top + 2), (sx + 7, top + 2), (sx, top - 8)], t["good"])

    def density_texture(self, w, h, t):
        """Столбики плотности мини-карты одной картинкой: они не меняются, пока открыт уровень."""
        key = ("density", id(self), int(w), int(h), t["name"])

        def make():
            s = 2
            img = Image.new("RGBA", (int(w) * s, int(h) * s), (0, 0, 0, 0))
            d = ImageDraw.Draw(img, "RGBA")
            n = len(self.density)
            bw = w / max(1, n)
            for i, v in enumerate(self.density):
                if v <= 0:
                    continue
                bh = 4 + (h - 10) * v
                color = theme.mix(t["accent"], t["accent2"], v) if t["fx"] else t["text_soft"]
                x = i * bw
                d.rectangle([x * s, (h - bh) * s, (x + max(1, bw - 1)) * s, h * s], fill=tuple(color[:3]) + (200,))
            return fx.make_texture(img, key)

        return fx.textures.get(key, make)

    def minimap_rect(self):
        w = self.window.width
        return 40, 20, w - 80, MINIMAP_H

    def draw_minimap(self):
        t = theme.get_theme()
        l, b, w, h = self.minimap_rect()
        fx.glass(l, b, w, h, 14, shadow=False)
        n = len(self.density)
        bw = (w - 24) / n
        for start, end, mode in self.sections:
            sl = l + 12 + (w - 24) * start / self.length
            sr = l + 12 + (w - 24) * end / self.length
            arcade.draw_lrbt_rectangle_filled(sl, sr, b + 6, b + 9, fx.with_alpha(mode_color(mode), 220))
        arcade.draw_texture_rect(self.density_texture(w - 24, h - 12, t), arcade.LBWH(l + 12, b + 12, w - 24, h - 12))
        vl, vr = self.to_world(LEFT_PAD), self.to_world(self.window.width)
        a = l + 12 + (w - 24) * max(0, vl) / self.length
        z = l + 12 + (w - 24) * min(self.length, vr) / self.length
        if z > a:
            if t["fx"]:
                fx.glow(a, b + 3, z - a, h - 6, 8, t["accent"], 40, 10)
            fx.rounded(a, b + 3, z - a, h - 6, 8, fx.with_alpha(t["text"], 30))
            fx.rounded_outline(a, b + 3, z - a, h - 6, 8, t["accent"], 2)
        if self.playhead > 0:
            px = l + 12 + (w - 24) * min(1, self.playhead * self.speed / self.length)
            arcade.draw_line(px, b + 4, px, b + h - 4, t["good"], 2)

    def draw_header(self):
        t = theme.get_theme()
        w = self.window.width
        h = self.window.height
        k = fx.appear(self.time, 0.0)
        fx.glass(24, h - 112 + 20 * (1 - k), w - 48, 90, 20)
        fx.title(self.level.name.upper()[:28], 48, h - 62, t["text"], 24, t["accent"])
        info = (self.level.track_name or "без трека")[:40]
        if t["fx"]:
            info += "   ·   цвет: " + theme.PALETTES[self.palette]["title"].lower()
        fx.text(info, 50, h - 90, t["text_soft"], 12, theme.FONT, bold=True)
        chips = [("BPM " + str(round(self.level.bpm)), t["accent"]),
                 (format_time(self.level.duration)[:-3], t["text"]),
                 ("ОБЪЕКТОВ " + str(len(self.level.obstacles)), t["accent2"]),
                 ("ПОРТАЛОВ " + str(len(self.level.portals)), t["good"]),
                 ("ЗУМ " + ("%.2f" % self.zoom).rstrip("0").rstrip(".") + "x", t["text_soft"])]
        x = w - 48 - sum(chip_width(c[0]) + 10 for c in chips) + 10
        for label, color in chips:
            x += chip(x, h - 56, label, color, label.startswith("ЗУМ") and self.detail_amount() < 0.5) + 10
        mode = "кластеры" if self.detail_amount() < 0.5 else "объекты"
        fx.text("Режим: " + mode, w - 48, h - 92, t["text_soft"], 11, theme.FONT, bold=True, anchor_x="right")

    def focus_x(self):
        """Точка уровня, по которой выбираются цвета: курсор воспроизведения или центр экрана."""
        if self.playing or self.playhead > 0:
            return self.playhead * self.speed
        return self.to_world(self.window.width / 2)

    def on_draw(self):
        self.clear()
        self.palette = theme.palette_at(self.colors, self.focus_x())
        theme.set_palette(self.palette, smooth=theme.palette is not None)
        t = theme.get_theme()
        fx.background.draw(self.time * 0.3, self.cam * 0.2, 50)
        object_view.draw_ground(self.window.width, GROUND, self.cam * self.zoom)
        self.draw_sections()
        self.draw_beats()
        detail = self.detail_amount()
        self.draw_clusters(1 - detail)
        self.draw_details(detail)
        self.draw_playhead()
        self.draw_header()
        self.draw_minimap()
        self.draw_tooltip()
        hint_text = "Колесо — зум   Мышь — двигать   Пробел — проиграть   F — весь уровень   Esc — назад"
        fx.text(hint_text, self.window.width / 2, GROUND - 46, fx.with_alpha(t["text_soft"], 170), 10, theme.FONT,
                bold=True, anchor_x="center")

    def zoom_at(self, factor, sx):
        target = max(MIN_ZOOM, min(MAX_ZOOM, self.zoom_target * factor))
        if target == self.zoom_target:
            return
        self.anchor = (self.to_world(sx), sx)
        self.zoom_target = target
        self.velocity = 0

    def fit(self):
        self.anchor = None
        self.zoom_target = self.fit_zoom()
        self.cam_target = 0.0

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if scroll_y:
            self.zoom_at(1.18 ** scroll_y, x)
        elif scroll_x:
            self.anchor = None
            self.cam_target -= scroll_x * 80 / self.zoom

    def in_minimap(self, x, y):
        l, b, w, h = self.minimap_rect()
        return l <= x <= l + w and b <= y <= b + h

    def jump_minimap(self, x):
        l, b, w, h = self.minimap_rect()
        world = (x - l - 12) / (w - 24) * self.length
        view = (self.window.width - LEFT_PAD) / self.zoom
        self.anchor = None
        self.cam_target = self.clamp_cam(world - view / 2)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.in_minimap(x, y):
            self.drag_minimap = True
            self.playing = False
            self.jump_minimap(x)
        else:
            self.drag = True
            self.anchor = None
            self.velocity = 0

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.mouse = (x, y)
        if self.drag_minimap:
            self.jump_minimap(x)
        elif self.drag:
            self.playing = False
            self.cam -= dx / self.zoom
            self.cam_target = self.cam
            self.velocity = fx.approach(self.velocity, -dx / self.zoom * 60, 1 / 60, 20)

    def on_mouse_release(self, x, y, button, modifiers):
        self.drag = False
        self.drag_minimap = False

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = (x, y)

    def on_key_press(self, key, modifiers):
        step = 600 if modifiers & arcade.key.MOD_SHIFT else 160
        if key == arcade.key.RIGHT:
            self.anchor = None
            self.cam_target += step / self.zoom
        elif key == arcade.key.LEFT:
            self.anchor = None
            self.cam_target -= step / self.zoom
        elif key == arcade.key.HOME:
            self.anchor = None
            self.cam_target = 0
        elif key == arcade.key.END:
            self.anchor = None
            self.cam_target = self.length
        elif key in (arcade.key.PLUS, arcade.key.EQUAL, arcade.key.NUM_ADD):
            self.zoom_at(1.4, self.window.width / 2)
        elif key in (arcade.key.MINUS, arcade.key.NUM_SUBTRACT):
            self.zoom_at(1 / 1.4, self.window.width / 2)
        elif key == arcade.key.F:
            self.fit()
        elif key == arcade.key.SPACE:
            self.playing = not self.playing
            if self.playing:
                self.anchor = None
                if self.playhead * self.speed >= self.length or self.playhead == 0:
                    self.playhead = max(0.0, self.to_world(self.window.width * 0.35) / self.speed)
        elif key == arcade.key.T:
            theme.toggle_theme()
            settings.save()
        elif key == arcade.key.ESCAPE:
            if self.on_back:
                self.on_back()
            else:
                arcade.exit()


def main():
    if len(sys.argv) > 1:
        level = Level.from_json(sys.argv[1])
    else:
        level = make_demo_level()
    window = arcade.Window(WIDTH, HEIGHT, "Musically Geometry — карта генераций")
    window.show_view(LevelViewerView(level))
    arcade.run()


if __name__ == "__main__":
    main()
