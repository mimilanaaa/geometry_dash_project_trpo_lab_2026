import arcade
from ui import theme
from ui import scale as ui_scale
from ui import fx
from ui import form_view
from ui import art
from ui import sounds

GREEN = (110, 225, 30)
BACK_LABELS = ("НАЗАД", "В МЕНЮ", "ОТМЕНА", "ВЫХОД")
CYAN = (0, 190, 255)


def chunky(l, b, w, h, r, color, alpha=255, press=0.0):
    """Кнопка-«кирпичик» как в Geometry Dash: чёрная обводка, градиент, блик и тень."""
    a = alpha / 255
    fx.rounded(l, b - 6 + 3 * press, w, h, r, (0, 0, 0, int(90 * a)))
    fx.rounded(l - 3, b - 3, w + 6, h + 6, r + 3, (0, 0, 0, int(255 * a)))
    top = theme.mix(color, (255, 255, 255), 0.35)
    bottom = theme.darker(color, 0.7)
    fx.rounded_gradient(l, b, w, h, r, top, bottom, vertical=True, alpha=int(alpha))
    if r >= min(w, h) / 2 - 1:
        fx.rounded(l + w * 0.2, b + h * 0.6, w * 0.6, h * 0.28, h * 0.14, (255, 255, 255, int(60 * a)))
    else:
        fx.rounded(l + 5, b + h * 0.56, w - 10, h * 0.36, max(2, r * 0.6), (255, 255, 255, int(55 * a)))


class Button:
    def __init__(self, label, x=0, y=0, w=260, h=56, style="glass", action=None,
                 icon=None, sub="", color=None, delay=0.0, size=16, sound=None):
        self.label = label
        # звук нажатия: «назад» у кнопок возврата, обычный щелчок у остальных; "" — без звука
        if sound is None:
            sound = "back" if icon == "back" or label in BACK_LABELS else "click"
        self.sound = sound
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.style = style
        self.action = action
        self.icon = icon
        self.sub = sub
        self.color = color
        self.delay = delay
        self.size = size
        self.hover = 0.0
        self.press = 0.0
        self.hot = False
        self.focus = False
        self.enabled = True

    def contains(self, px, py):
        return abs(px - self.x) <= self.w * ui_scale.factor / 2 and abs(py - self.y) <= self.h * ui_scale.factor / 2

    def update(self, dt):
        target = 1.0 if (self.hot or self.focus) and self.enabled else 0.0
        self.hover = fx.approach(self.hover, target, dt, 14)
        self.press = fx.approach(self.press, 0.0, dt, 10)

    def click(self):
        if not self.enabled:
            return False
        self.press = 1.0
        if self.sound:
            sounds.play(self.sound)
        if self.action:
            self.action()
        return True

    def accent(self):
        t = theme.get_theme()
        return self.color or t["accent"]

    def draw(self, time):
        t = theme.get_theme()
        k = fx.appear(time, self.delay)
        if k <= 0:
            return
        if t["fx"]:
            self.draw_arcade(time, k)
            return
        scale = 1 - 0.05 * self.press
        w = self.w * scale * ui_scale.factor
        h = self.h * scale * ui_scale.factor
        x = self.x
        y = self.y - 30 * (1 - k) + 4 * self.hover
        l = x - w / 2
        b = y - h / 2
        alpha = 255 * k
        if self.style == "primary":
            arcade.draw_lrbt_rectangle_filled(l + 6, l + w + 6, b - 6, b + h - 6, (0, 0, 0, 50))
            arcade.draw_lrbt_rectangle_filled(l, l + w, b, b + h, fx.with_alpha(t["accent"], alpha))
            text_color = fx.with_alpha(t["background"], alpha)
        elif self.style == "ghost":
            r = min(18, h / 2)
            fx.rounded_outline(l, b, w, h, r, fx.with_alpha(t["text_soft"], (90 + 120 * self.hover) * k), 1.5)
            if self.hover > 0.02:
                fx.rounded(l, b, w, h, r, fx.with_alpha(t["text"], 18 * self.hover * k))
            text_color = fx.with_alpha(t["text"], alpha)
        else:
            active = self.hover > 0.5
            fx.glass(l, b, w, h, 18, border=t["accent"] if active else t["line"])
            if active and self.style not in ("card", "round"):
                arcade.draw_lrbt_rectangle_filled(l, l + w, b, b + h, t["accent"])
                text_color = t["background"]
            else:
                text_color = t["text"]
        if self.style == "card":
            self.draw_card(l, b, w, h, time, text_color, k)
        elif self.style == "round":
            self.draw_icon(x, y, min(w, h) * 0.55, k)
            fx.text(self.label, x, b - 18, text_color, 10, theme.FONT, bold=True, anchor_x="center")
        else:
            fx.text(self.label, x, y, text_color, self.size * scale, theme.FONT_TITLE,
                    anchor_x="center", anchor_y="center")

    def draw_icon(self, x, y, size, k):
        if self.icon in ("cube", "ship", "ball", "wave", "ufo"):
            form_view.draw_form(self.icon, x, y, size)
        elif self.icon:
            arcade.draw_texture_rect(art.icon(self.icon), arcade.LBWH(x - size / 2, y - size / 2, size, size),
                                     alpha=int(255 * k))

    def draw_arcade(self, time, k):
        """Основная тема: пухлые кнопки с обводкой, при наведении чуть увеличиваются."""
        scale = (1 + 0.07 * self.hover - 0.06 * self.press) * (0.85 + 0.15 * fx.ease_out_back(k))
        w = self.w * scale * ui_scale.factor
        h = self.h * scale * ui_scale.factor
        x = self.x
        y = self.y - 24 * (1 - k)
        l = x - w / 2
        b = y - h / 2
        alpha = 255 * k
        if self.style == "round":
            chunky(l, b, w, h, w / 2, (self.color or GREEN) if self.enabled else (125, 125, 140), alpha, self.press)
            self.draw_icon(x, y, w * 0.56, k)
            if self.label and self.sub != "-":
                fx.label(self.label, x, b - 16, 10, anchor_x="center", alpha=alpha)
            return
        if self.style == "ghost":
            fx.rounded(l, b, w, h, min(14, h / 2), (0, 0, 0, int((90 + 50 * self.hover) * k)))
            fx.rounded_outline(l, b, w, h, min(14, h / 2), (255, 255, 255, int((60 + 150 * self.hover) * k)), 2)
            fx.label(self.label, x, y, self.size, anchor_x="center", anchor_y="center", alpha=alpha, scale=scale)
            return
        if self.style == "card":
            r = 22 * scale
            chunky(l, b, w, h, r, self.color or CYAN, alpha, self.press)
            self.draw_icon(x, y + 4, min(w, h) * 0.5, k)
            fx.label(self.label, x, b - 22, 15, anchor_x="center", alpha=alpha)
            if self.sub:
                fx.label(self.sub, x, b - 42, 10, color=(235, 235, 245), anchor_x="center", alpha=alpha)
            return
        color = self.color or (GREEN if self.style == "primary" else CYAN)
        if not self.enabled:
            color = (125, 125, 140)
        chunky(l, b, w, h, min(16, h / 2) * scale, color, alpha, self.press)
        fx.label(self.label, x, y, self.size * 1.05, anchor_x="center", anchor_y="center", alpha=alpha, scale=scale)

    def draw_card(self, l, b, w, h, time, text_color, k):
        t = theme.get_theme()
        color = self.accent()
        icon = 64
        il = l + 20
        ib = b + h - 20 - icon
        arcade.draw_lrbt_rectangle_outline(il, il + icon, ib, ib + icon, t["line"], 2)
        if self.icon:
            self.draw_icon(il + icon / 2, ib + icon / 2, 34, k)
        fx.text(self.label, l + 20, b + 46, text_color, 17, theme.FONT_TITLE)
        if self.sub:
            fx.text(self.sub, l + 20, b + 24, fx.with_alpha(t["text_soft"], 255 * k), 12, theme.FONT, bold=True)
        arrow_x = l + w - 30 + 6 * self.hover
        fx.text("→", arrow_x, b + 46, fx.with_alpha(color if t["fx"] else t["text"], (120 + 135 * self.hover) * k),
                18, theme.FONT_TITLE)


class Menu:
    def __init__(self, buttons):
        self.buttons = buttons
        self.index = 0
        self.keyboard = False
        self.refresh()

    def refresh(self):
        for i, b in enumerate(self.buttons):
            b.focus = self.keyboard and i == self.index

    def update(self, dt):
        for b in self.buttons:
            b.update(dt)

    def draw(self, time):
        for b in self.buttons:
            b.draw(time)

    def on_mouse_motion(self, x, y):
        for i, b in enumerate(self.buttons):
            b.hot = b.contains(x, y)
            if b.hot:
                self.index = i
                self.keyboard = False
        self.refresh()

    def on_mouse_press(self, x, y):
        for b in self.buttons:
            if b.contains(x, y):
                return b.click()
        return False

    def on_key_press(self, key):
        if not self.buttons:
            return False
        if key in (arcade.key.UP, arcade.key.LEFT):
            self.keyboard = True
            self.index = (self.index - 1) % len(self.buttons)
        elif key in (arcade.key.DOWN, arcade.key.RIGHT, arcade.key.TAB):
            self.keyboard = True
            self.index = (self.index + 1) % len(self.buttons)
        elif key in (arcade.key.ENTER, arcade.key.SPACE):
            self.buttons[self.index].click()
            return True
        else:
            return False
        sounds.play("tick", 0.6)
        self.refresh()
        return True


def header(view, title, subtitle, time):
    t = theme.get_theme()
    h = view.window.height
    k = fx.appear(time, 0.0, 0.5)
    x = 64 - 40 * (1 - k)
    if t["fx"]:
        cx = view.window.width / 2
        fx.label(title, cx, h - 74 + 20 * (1 - k), 34, anchor_x="center", alpha=255 * k, stroke=4)
        fx.label(subtitle, cx, h - 108 + 20 * (1 - k), 12, color=(240, 240, 250), anchor_x="center",
                 alpha=255 * k, font=theme.FONT)
        return
    arcade.draw_polygon_filled([(0, h), (200, h), (110, h - 80), (0, h - 80)], t["accent"])
    fx.title(title, x + 24, h - 88, fx.with_alpha(t["text"], 255 * k), 34, t["accent"])
    fx.text(subtitle, x + 26, h - 118, fx.with_alpha(t["text_soft"], 255 * k), 13, theme.FONT, bold=True)


def hint(view, value):
    t = theme.get_theme()
    if t["fx"]:
        fx.label(value, view.window.width - 24, 18, 10, anchor_x="right", font=theme.FONT, stroke=2)
        return
    fx.text(value, view.window.width - 32, 26, fx.with_alpha(t["text_soft"], 200), 11, theme.FONT,
            bold=True, anchor_x="right")


def chip_width(label):
    return fx.measure(label, 11, theme.FONT, True) + 26


def chip(x, y, label, color, active=False):
    t = theme.get_theme()
    w = chip_width(label)
    h = 28
    l = x
    b = y - h / 2
    if t["fx"]:
        fx.rounded(l, b, w, h, h / 2, (0, 0, 0, 120 if active else 70))
        if active:
            fx.rounded(l + 2, b + 2, w - 4, h - 4, h / 2 - 2, fx.with_alpha(color, 200))
        fx.rounded_outline(l, b, w, h, h / 2, (0, 0, 0, 255) if active else (255, 255, 255, 70), 2)
        fx.label(label, l + w / 2, y, 10, anchor_x="center", anchor_y="center", font=theme.FONT, stroke=2)
        return w
    else:
        if active:
            arcade.draw_lrbt_rectangle_filled(l, l + w, b, b + h, t["accent"])
        arcade.draw_lrbt_rectangle_outline(l, l + w, b, b + h, t["line"], 2)
        text_color = t["background"] if active else t["text"]
    fx.text(label, l + w / 2, y, text_color, 11, theme.FONT, bold=True, anchor_x="center", anchor_y="center")
    return w
