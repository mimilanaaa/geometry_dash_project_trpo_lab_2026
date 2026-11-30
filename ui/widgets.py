import arcade
from ui import theme
from ui import fx
from ui import form_view


class Button:
    def __init__(self, label, x=0, y=0, w=260, h=56, style="glass", action=None,
                 icon=None, sub="", color=None, delay=0.0, size=16):
        self.label = label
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
        return abs(px - self.x) <= self.w / 2 and abs(py - self.y) <= self.h / 2

    def update(self, dt):
        target = 1.0 if (self.hot or self.focus) and self.enabled else 0.0
        self.hover = fx.approach(self.hover, target, dt, 14)
        self.press = fx.approach(self.press, 0.0, dt, 10)

    def click(self):
        if not self.enabled:
            return False
        self.press = 1.0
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
        scale = 1 - 0.05 * self.press
        w = self.w * scale
        h = self.h * scale
        x = self.x
        y = self.y - 30 * (1 - k) + 4 * self.hover
        l = x - w / 2
        b = y - h / 2
        alpha = 255 * k
        color = self.accent()
        r = min(18, h / 2) if self.style != "card" else 22

        if self.style == "primary":
            if t["fx"]:
                fx.glow(l, b, w, h, r, color, int((45 + 60 * self.hover) * k), 26)
                fx.soft_shadow(l, b, w, h, r, int(80 * k), 12, -8)
                fx.rounded_gradient(l, b, w, h, r, theme.mix(color, (255, 255, 255), 0.15 * self.hover),
                                    t["accent2"], alpha=int(alpha))
                fx.rounded_outline(l, b, w, h, r, fx.with_alpha((255, 255, 255), 120 * k), 2)
                text_color = fx.with_alpha((255, 255, 255), alpha)
            else:
                arcade.draw_lrbt_rectangle_filled(l + 6, l + w + 6, b - 6, b + h - 6, (0, 0, 0, 50))
                arcade.draw_lrbt_rectangle_filled(l, l + w, b, b + h, fx.with_alpha(t["accent"], alpha))
                text_color = fx.with_alpha(t["background"], alpha)
        elif self.style == "ghost":
            fx.rounded_outline(l, b, w, h, r, fx.with_alpha(t["text_soft"], (90 + 120 * self.hover) * k), 1.5)
            if self.hover > 0.02:
                fx.rounded(l, b, w, h, r, fx.with_alpha(t["text"], 18 * self.hover * k))
            text_color = fx.with_alpha(t["text"], alpha)
        else:
            if t["fx"]:
                fx.glow(l, b, w, h, r, color, int(60 * self.hover * k), 22)
                border = fx.with_alpha(theme.mix((255, 255, 255), color, self.hover), 70 + 150 * self.hover)
                fx.glass(l, b, w, h, r, border=border)
                text_color = fx.with_alpha(t["text"], alpha)
            else:
                active = self.hover > 0.5
                fx.glass(l, b, w, h, r, border=t["accent"] if active else t["line"])
                if active and self.style != "card":
                    arcade.draw_lrbt_rectangle_filled(l, l + w, b, b + h, t["accent"])
                    text_color = t["background"]
                else:
                    text_color = t["text"]

        if self.style == "card":
            self.draw_card(l, b, w, h, time, text_color, k)
        else:
            fx.text(self.label, x, y, text_color, self.size * scale, theme.FONT_TITLE,
                    anchor_x="center", anchor_y="center")

    def draw_card(self, l, b, w, h, time, text_color, k):
        t = theme.get_theme()
        color = self.accent()
        icon = 64
        il = l + 20
        ib = b + h - 20 - icon
        if t["fx"]:
            fx.glow(il, ib, icon, icon, 16, color, int((35 + 55 * self.hover) * k), 16)
            fx.rounded(il, ib, icon, icon, 16, (20, 10, 52, int(220 * k)))
            fx.rounded_outline(il, ib, icon, icon, 16, fx.with_alpha(color, 200 * k), 1.5)
        else:
            arcade.draw_lrbt_rectangle_outline(il, il + icon, ib, ib + icon, t["line"], 2)
        if self.icon:
            angle = -time * 120 * self.hover if self.icon in ("cube", "ball") else 0
            form_view.draw_form(self.icon, il + icon / 2, ib + icon / 2, 34, angle, color)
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
        self.refresh()
        return True


def header(view, title, subtitle, time):
    t = theme.get_theme()
    h = view.window.height
    k = fx.appear(time, 0.0, 0.5)
    x = 64 - 40 * (1 - k)
    if t["fx"]:
        fx.glow(x, h - 92, 6, 44, 3, t["accent"], 110, 14)
        arcade.draw_lrbt_rectangle_filled(x, x + 6, h - 92, h - 48, t["accent"])
    else:
        arcade.draw_polygon_filled([(0, h), (200, h), (110, h - 80), (0, h - 80)], t["accent"])
    fx.title(title, x + 24, h - 88, fx.with_alpha(t["text"], 255 * k), 34, t["accent"])
    fx.text(subtitle, x + 26, h - 118, fx.with_alpha(t["text_soft"], 255 * k), 13, theme.FONT, bold=True)


def hint(view, value):
    t = theme.get_theme()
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
        if active:
            fx.glow(l, b, w, h, h / 2, color, 60, 12)
        fx.rounded(l, b, w, h, h / 2, fx.with_alpha(color, 70 if active else 26))
        fx.rounded_outline(l, b, w, h, h / 2, fx.with_alpha(color, 230 if active else 110), 1.5)
        text_color = t["text"]
    else:
        if active:
            arcade.draw_lrbt_rectangle_filled(l, l + w, b, b + h, t["accent"])
        arcade.draw_lrbt_rectangle_outline(l, l + w, b, b + h, t["line"], 2)
        text_color = t["background"] if active else t["text"]
    fx.text(label, l + w / 2, y, text_color, 11, theme.FONT, bold=True, anchor_x="center", anchor_y="center")
    return w
