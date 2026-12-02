import math
import arcade
from ui import theme
from ui import settings
from ui import fx
from ui import form_view
from ui.widgets import Button, Menu, header, hint, chip, chip_width


class PlayButton(Button):
    def draw(self, time):
        t = theme.get_theme()
        k = fx.appear(time, self.delay, 0.6)
        if k <= 0:
            return
        beat = fx.pulse(time)
        s = self.w * (0.9 + 0.1 * fx.ease_out_back(k)) * (1 + 0.05 * self.hover - 0.06 * self.press)
        l = self.x - s / 2
        b = self.y - s / 2
        r = s * 0.22
        if t["fx"]:
            fx.glow(l, b, s, s, r, t["good"], int(60 + 50 * beat + 60 * self.hover), 34)
            fx.soft_shadow(l, b, s, s, r, 120, 18, -14)
            fx.rounded(l, b, s, s, r, (12, 50, 30))
            fx.rounded_gradient(l + 6, b + 6, s - 12, s - 12, r - 4, (40, 190, 90), (160, 255, 120), vertical=True)
            fx.rounded_outline(l + 6, b + 6, s - 12, s - 12, r - 4, (255, 255, 255, 90), 2)
            tri = [(self.x - s * 0.16, self.y - s * 0.24), (self.x - s * 0.16, self.y + s * 0.24),
                   (self.x + s * 0.26, self.y)]
            arcade.draw_polygon_filled([(px + 4, py - 5) for px, py in tri], (0, 70, 30, 120))
            arcade.draw_polygon_filled(tri, (255, 228, 40))
            arcade.draw_polygon_outline(tri, (150, 100, 0), 4)
            ring = s / 2 + 18 + 26 * (1 - beat)
            arcade.draw_circle_outline(self.x, self.y, ring, fx.with_alpha(t["good"], 90 * beat), 2)
        else:
            arcade.draw_lrbt_rectangle_filled(l + 8, l + s + 8, b - 8, b + s - 8, (0, 0, 0, 60))
            arcade.draw_lrbt_rectangle_filled(l, l + s, b, b + s, t["accent"])
            tri = [(self.x - s * 0.16, self.y - s * 0.24), (self.x - s * 0.16, self.y + s * 0.24),
                   (self.x + s * 0.26, self.y)]
            arcade.draw_polygon_filled(tri, t["background"])
        fx.text("ИГРАТЬ", self.x, b - 40, fx.with_alpha(t["text"], 255 * k), 22, theme.FONT_TITLE,
                anchor_x="center")


class BaseView(arcade.View):
    # экраны поверх забега (пауза, смерть, финиш) оставляют цвета уровня, остальные — цвета меню
    keeps_level_colors = False

    def __init__(self):
        super().__init__()
        self.time = 0.0
        self.menu = Menu([])
        self.mouse = (0, 0)

    def on_show_view(self):
        if not self.keeps_level_colors:
            theme.clear_palette()
        self.time = 0.0
        self.layout()

    def on_resize(self, width, height):
        self.layout()

    def layout(self):
        pass

    def on_update(self, delta_time):
        self.time += delta_time
        self.menu.update(delta_time)

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = (x, y)
        self.menu.on_mouse_motion(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        self.menu.on_mouse_press(x, y)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.T:
            theme.toggle_theme()
            settings.save()
        else:
            self.menu.on_key_press(key)

    def parallax(self):
        w = self.window.width
        return (self.mouse[0] - w / 2) * 0.6


class MainMenuView(BaseView):
    def __init__(self, on_play, on_forms, on_settings, on_exit, on_map=None, last_track=None):
        super().__init__()
        self.last_track = last_track
        self.sparkles = fx.Sparkles()
        t = theme
        self.play = PlayButton("ИГРАТЬ", w=210, h=210, action=on_play, delay=0.15)
        cards = [Button("ФОРМЫ", w=196, h=210, style="card", action=on_forms, icon="cube",
                        sub="Пять форм", color=t.FORM_COLORS["cube"], delay=0.25)]
        if on_map:
            cards.append(Button("КАРТА", w=196, h=210, style="card", action=on_map, icon="ship",
                                sub="Генерации уровня", color=t.FORM_COLORS["ship"], delay=0.32))
        cards.append(Button("НАСТРОЙКИ", w=196, h=210, style="card", action=on_settings, icon="ball",
                            sub="Тема · Звук", color=t.FORM_COLORS["ball"], delay=0.39))
        self.cards = cards
        self.exit = Button("ВЫХОД", w=120, h=40, style="ghost", action=on_exit, delay=0.5, size=12)
        self.menu = Menu([self.play] + cards + [self.exit])

    def layout(self):
        w = self.window.width
        h = self.window.height
        self.play.x = w * 0.72
        self.play.y = h * 0.53
        for i, c in enumerate(self.cards):
            c.x = 64 + c.w / 2 + i * (c.w + 18)
            c.y = h * 0.36 + (10 if i % 2 else 0)
        self.exit.x = w - 96
        self.exit.y = h - 52

    def draw_decor(self):
        t = theme.get_theme()
        w = self.window.width
        h = self.window.height
        mx = (self.mouse[0] - w / 2) / w
        my = (self.mouse[1] - h / 2) / h
        items = [("cube", 0.9, 0.82, 64, 0.6), ("ball", 0.95, 0.2, 90, 0.35), ("wave", 0.55, 0.9, 40, 0.9),
                 ("ship", 0.6, 0.15, 46, 0.5)]
        for i, (form, fxp, fyp, size, depth) in enumerate(items):
            x = w * fxp - mx * 60 * depth
            y = h * fyp - my * 40 * depth + math.sin(self.time * 0.9 + i) * 10
            color = theme.get_form_color(form) if not t["fx"] else (255, 255, 255)
            if t["fx"]:
                fx.glow_circle(x, y, size / 2, theme.get_form_color(form), 30, 22)
            form_view.draw_form(form, x, y, size, self.time * 25 * (1 if i % 2 else -1), color)

    def draw_track_bar(self):
        t = theme.get_theme()
        k = fx.appear(self.time, 0.55)
        if k <= 0:
            return
        l = 64
        b = 52 - 20 * (1 - k)
        w = len(self.cards) * 214 - 18
        h = 64
        fx.glass(l, b, w, h, 16)
        if self.last_track:
            fx.text("ПОСЛЕДНИЙ ТРЕК", l + 22, b + 40, t["text_soft"], 10, theme.FONT, bold=True)
            fx.text(self.last_track.get("name", "")[:34], l + 22, b + 16, t["text"], 15, theme.FONT_TITLE)
            info = str(round(self.last_track.get("bpm", 0))) + " BPM"
            fx.text(info, l + w - 22, b + 24, t["good"], 13, theme.FONT_TITLE, anchor_x="right")
            bars_x = l + w - 200
        else:
            fx.text("Выбери трек — уровень построится под его ритм", l + 22, b + 26, t["text_soft"], 13,
                    theme.FONT, bold=True)
            bars_x = l + w - 140
        for i in range(14):
            level = abs(math.sin(self.time * 3 + i * 0.7)) * (0.4 + 0.6 * fx.pulse(self.time + i * 0.02))
            bh = 6 + 26 * level
            if t["fx"]:
                fx.vertical_gradient(bars_x + i * 8, b + 16, 5, bh, t["accent2"], t["accent"])
            else:
                arcade.draw_lrbt_rectangle_filled(bars_x + i * 8, bars_x + i * 8 + 5, b + 16, b + 16 + bh,
                                                  t["accent"])

    def on_draw(self):
        self.clear()
        t = theme.get_theme()
        h = self.window.height
        fx.background.draw(self.time, self.parallax())
        self.sparkles.draw(self.time)
        self.draw_decor()
        k = fx.appear(self.time, 0.0, 0.6)
        x = 64 - 40 * (1 - k)
        fx.title("MUSICALLY", x, h - 130, fx.with_alpha(t["text"], 255 * k), 50, t["accent2"])
        fx.title("GEOMETRY", x, h - 192, fx.with_alpha(t["accent"], 255 * k), 50, t["accent"])
        fx.text("Уровни, которые строятся из твоей музыки", x + 4, h - 228, fx.with_alpha(t["text_soft"], 255 * k),
                15, theme.FONT, bold=True)
        self.menu.draw(self.time)
        self.draw_track_bar()
        hint(self, "T — тема: " + t["title"])


class PauseView(BaseView):
    keeps_level_colors = True

    def __init__(self, game_view, on_resume, on_restart, on_menu):
        super().__init__()
        self.game_view = game_view
        self.on_resume = on_resume
        self.menu = Menu([
            Button("ПРОДОЛЖИТЬ", w=300, h=58, style="primary", action=on_resume, delay=0.05, size=17),
            Button("ЗАНОВО", w=300, h=52, action=on_restart, delay=0.1),
            Button("В МЕНЮ", w=300, h=46, style="ghost", action=on_menu, delay=0.15, size=13),
        ])

    def layout(self):
        cx = self.window.width / 2
        cy = self.window.height / 2
        for i, b in enumerate(self.menu.buttons):
            b.x = cx
            b.y = cy + 20 - i * 70

    def on_draw(self):
        self.clear()
        if self.game_view:
            self.game_view.on_draw()
        t = theme.get_theme()
        k = fx.appear(self.time, 0.0, 0.3)
        fx.overlay(int(170 * k))
        cx = self.window.width / 2
        cy = self.window.height / 2
        pw = 380 * (0.9 + 0.1 * fx.ease_out_back(k))
        ph = 360 * (0.9 + 0.1 * fx.ease_out_back(k))
        fx.glass(cx - pw / 2, cy - ph / 2 - 30, pw, ph, 24)
        fx.title("ПАУЗА", cx, cy + 92, t["text"], 34, t["accent"], anchor_x="center")
        if self.game_view:
            percent = int(self.game_view.percent())
            fx.text(str(percent) + "% пройдено", cx, cy + 66, t["text_soft"], 13, theme.FONT, bold=True,
                    anchor_x="center")
        self.menu.draw(self.time)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.on_resume()
        else:
            super().on_key_press(key, modifiers)


class DeathView(BaseView):
    keeps_level_colors = True

    def __init__(self, attempt, percent, best, on_retry, on_menu, game_view=None):
        super().__init__()
        self.attempt = attempt
        self.percent = int(percent)
        self.best = int(best)
        self.game_view = game_view
        self.record = self.percent >= self.best and self.percent > 0
        self.menu = Menu([
            Button("ЕЩЁ РАЗ", w=260, h=58, style="primary", action=on_retry, delay=0.25, size=18),
            Button("В МЕНЮ", w=260, h=46, style="ghost", action=on_menu, delay=0.32, size=13),
        ])

    def layout(self):
        cx = self.window.width / 2
        cy = self.window.height / 2
        self.menu.buttons[0].x = cx
        self.menu.buttons[0].y = cy - 90
        self.menu.buttons[1].x = cx
        self.menu.buttons[1].y = cy - 156

    def on_draw(self):
        self.clear()
        if self.game_view:
            self.game_view.on_draw()
        t = theme.get_theme()
        fx.overlay(int(180 * fx.appear(self.time, 0, 0.3)))
        cx = self.window.width / 2
        cy = self.window.height / 2
        shown = int(self.percent * fx.ease_out_cubic(self.time / 0.7))
        fx.title(str(shown) + "%", cx, cy + 70, t["text"], 96, t["accent2"], anchor_x="center", spread=4)
        fx.text("ПОПЫТКА " + str(self.attempt), cx, cy + 30, t["text_soft"], 15, theme.FONT_TITLE,
                anchor_x="center")
        if self.record and self.time > 0.6:
            chip(cx - chip_width("НОВЫЙ РЕКОРД") / 2, cy - 2, "НОВЫЙ РЕКОРД", t["good"], True)
        else:
            fx.text("ЛУЧШЕЕ  " + str(self.best) + "%", cx, cy - 6, t["good"], 13, theme.FONT, bold=True,
                    anchor_x="center")
        self.menu.draw(self.time)


class CompleteView(BaseView):
    keeps_level_colors = True

    def __init__(self, level_name, attempts, on_retry, on_menu):
        super().__init__()
        self.level_name = level_name
        self.attempts = attempts
        self.bursts = []
        self.next_burst = 0.0
        self.menu = Menu([
            Button("СЫГРАТЬ ЕЩЁ", w=280, h=58, style="primary", action=on_retry, delay=0.5, size=17),
            Button("В МЕНЮ", w=280, h=46, style="ghost", action=on_menu, delay=0.58, size=13),
        ])

    def layout(self):
        cx = self.window.width / 2
        cy = self.window.height / 2
        self.menu.buttons[0].x = cx
        self.menu.buttons[0].y = cy - 120
        self.menu.buttons[1].x = cx
        self.menu.buttons[1].y = cy - 186

    def on_update(self, delta_time):
        super().on_update(delta_time)
        if self.time >= self.next_burst and len(self.bursts) < 6:
            w = self.window.width
            h = self.window.height
            i = len(self.bursts)
            colors = list(theme.FORM_COLORS.values())
            x = w * (0.2 + 0.6 * ((i * 0.37) % 1))
            self.bursts.append(fx.Burst(x, h * 0.7, colors[i % len(colors)], 26, i))
            self.next_burst = self.time + 0.35
        for b in self.bursts:
            b.update(delta_time)

    def on_draw(self):
        self.clear()
        t = theme.get_theme()
        fx.background.draw(self.time, self.parallax())
        for b in self.bursts:
            b.draw()
        cx = self.window.width / 2
        cy = self.window.height / 2
        k = fx.ease_out_back(self.time / 0.6)
        fx.glow_circle(cx, cy + 200, 50, theme.FORM_COLORS["cube"], 70, 30)
        form_view.draw_form("cube", cx, cy + 200 + math.sin(self.time * 3) * 6, 80 * max(0.01, k), -self.time * 90)
        fx.title("УРОВЕНЬ ПРОЙДЕН", cx, cy + 70, t["text"], 46, t["good"], anchor_x="center")
        fx.text(self.level_name, cx, cy + 36, t["text_soft"], 15, theme.FONT, bold=True, anchor_x="center")
        ka = fx.appear(self.time, 0.35)
        bw = 220
        fx.glass(cx - bw / 2, cy - 54 - 12 * (1 - ka), bw, 58, 16)
        fx.text("ПОПЫТОК", cx - bw / 2 + 20, cy - 32, t["text_soft"], 11, theme.FONT, bold=True)
        fx.text(str(self.attempts), cx + bw / 2 - 20, cy - 36, t["accent"], 22, theme.FONT_TITLE, anchor_x="right")
        self.menu.draw(self.time)


class SettingsView(BaseView):
    def __init__(self, on_back, on_help=None, on_rules=None):
        super().__init__()
        self.on_back = on_back
        self.on_help = on_help
        self.rows = ["theme", "music_volume", "sfx_volume"]
        self.names = {"theme": "Тема", "music_volume": "Музыка", "sfx_volume": "Эффекты"}
        self.index = 0
        self.drag = None
        self.back = Button("ГОТОВО", w=200, h=52, style="primary", action=self.close, delay=0.3)
        buttons = []
        if on_rules:
            buttons.append(Button("КАК ИГРАТЬ", w=200, h=52, action=lambda: self.leave(on_rules), delay=0.16))
        if on_help:
            buttons.append(Button("ПОМОЩЬ", w=200, h=52, action=lambda: self.leave(on_help), delay=0.22))
        self.menu = Menu(buttons + [self.back])
        self.menu.index = len(self.menu.buttons) - 1

    def close(self):
        settings.save()
        self.on_back()

    def leave(self, action):
        # уходим на другой экран: сохраняем то, что уже поменяли
        settings.save()
        action()

    def layout(self):
        buttons = self.menu.buttons
        total = sum(b.w for b in buttons) + 20 * (len(buttons) - 1)
        x = self.window.width / 2 - total / 2
        for b in buttons:
            b.x = x + b.w / 2
            b.y = self.window.height / 2 - 190
            x += b.w + 20

    def row_y(self, i):
        return self.window.height / 2 + 90 - i * 90

    def slider_box(self):
        l = self.window.width / 2 - 60
        return l, l + 300

    def on_draw(self):
        self.clear()
        t = theme.get_theme()
        fx.background.draw(self.time, self.parallax(), 60)
        header(self, "НАСТРОЙКИ", "Тема и громкость сохраняются между запусками", self.time)
        cx = self.window.width / 2
        k = fx.appear(self.time, 0.1)
        fx.glass(cx - 330, self.row_y(2) - 60 - 20 * (1 - k), 660, 300, 24)
        for i, row in enumerate(self.rows):
            y = self.row_y(i)
            active = i == self.index
            if active:
                if t["fx"]:
                    fx.glow(cx - 306, y - 3 - 14, 4, 34, 2, t["accent"], 100, 10)
                arcade.draw_lrbt_rectangle_filled(cx - 306, cx - 302, y - 17, y + 17, t["accent"])
            fx.text(self.names[row], cx - 286, y, t["text"] if active else t["text_soft"], 18, theme.FONT_TITLE,
                    anchor_y="center")
            if row == "theme":
                x = cx - 60
                for th in theme.THEMES:
                    x += chip(x, y, th["title"], t["accent"], th is t) + 10
            else:
                l, r = self.slider_box()
                value = settings.values[row] / 100
                fx.progress_bar(l, y - 6, r - l, 12, value, t["accent"], t["accent2"])
                knob = l + (r - l) * value
                if t["fx"]:
                    fx.glow_circle(knob, y, 10, t["accent"], 80, 12)
                arcade.draw_circle_filled(knob, y, 11, t["text"])
                fx.text(str(settings.values[row]) + "%", r + 24, y, t["text"], 15, theme.FONT_TITLE,
                        anchor_y="center")
        self.menu.draw(self.time)
        keys = "↑ ↓ — пункт   ← → — изменить   Tab — кнопки"
        if self.on_help:
            keys += "   F1 — помощь"
        hint(self, keys + "   Esc — назад")

    def change(self, step):
        row = self.rows[self.index]
        if row == "theme":
            if step > 0:
                theme.toggle_theme()
            else:
                for _ in range(len(theme.THEMES) - 1):
                    theme.toggle_theme()
        else:
            settings.change_volume(row, step * 10)

    def set_from_mouse(self, x):
        l, r = self.slider_box()
        value = int(round(max(0, min(1, (x - l) / (r - l))) * 100))
        settings.values[self.rows[self.index]] = value

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.UP, arcade.key.DOWN):
            step = -1 if key == arcade.key.UP else 1
            self.index = (self.index + step) % len(self.rows)
            # стрелками снова выбираем пункты, а не кнопки внизу
            self.menu.keyboard = False
            self.menu.refresh()
        elif key == arcade.key.LEFT:
            self.change(-1)
        elif key == arcade.key.RIGHT:
            self.change(1)
        elif key == arcade.key.TAB:
            self.menu.on_key_press(key)
        elif key == arcade.key.ENTER and self.menu.keyboard:
            self.menu.on_key_press(key)
        elif key == arcade.key.F1 and self.on_help:
            self.leave(self.on_help)
        elif key in (arcade.key.ESCAPE, arcade.key.ENTER):
            self.close()

    def on_mouse_press(self, x, y, button, modifiers):
        if self.menu.on_mouse_press(x, y):
            return
        for i, row in enumerate(self.rows):
            if abs(y - self.row_y(i)) < 30:
                self.index = i
                if row == "theme":
                    cx = self.window.width / 2
                    px = cx - 60
                    for th in theme.THEMES:
                        w = chip_width(th["title"])
                        if px <= x <= px + w:
                            theme.set_theme(th["name"])
                        px += w + 10
                else:
                    self.drag = row
                    self.set_from_mouse(x)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.drag:
            self.set_from_mouse(x)

    def on_mouse_release(self, x, y, button, modifiers):
        self.drag = None
