import math
import arcade
from ui import theme
from ui import settings
from ui import fx
from ui import scale as ui_scale
from ui import form_view
from ui import object_view
from ui import sounds
from ui import records
from ui import art
from ui.widgets import Button, Menu, header, hint, chip, chip_width, chunky, GREEN


class PlayButton(Button):
    def draw(self, time):
        t = theme.get_theme()
        k = fx.appear(time, self.delay, 0.6)
        if k <= 0:
            return
        beat = fx.pulse(time)
        if t["fx"]:
            s = self.w * (0.85 + 0.15 * fx.ease_out_back(k)) * (1 + 0.06 * self.hover - 0.06 * self.press + 0.025 * beat)
            l = self.x - s / 2
            b = self.y - s / 2
            ring = s / 2 + 14 + 30 * (1 - beat)
            fx.rounded_outline(self.x - ring, self.y - ring, ring * 2, ring * 2, ring, (255, 255, 255, int(110 * beat)), 3)
            chunky(l, b, s, s, s / 2, GREEN, 255 * k, self.press)
            fx.rounded_outline(l + s * 0.1, b + s * 0.1, s * 0.8, s * 0.8, s * 0.4, (0, 0, 0, 60), 4)
            tri = [(self.x - s * 0.15, self.y - s * 0.22), (self.x - s * 0.15, self.y + s * 0.22),
                   (self.x + s * 0.24, self.y)]
            arcade.draw_polygon_filled([(px + 2, py - 6) for px, py in tri], (0, 0, 0, 90))
            arcade.draw_polygon_filled(tri, (255, 225, 30))
            arcade.draw_polygon_outline(tri, (0, 0, 0), 5)
            return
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
            self.layout()
        else:
            self.menu.on_key_press(key)

    def parallax(self):
        w = self.window.width
        return (self.mouse[0] - w / 2) * 0.6


class MainMenuView(BaseView):
    # высота земли на опорном экране 1280x720, дальше она растягивается вместе с окном
    GROUND = 118

    def ground_y(self):
        return self.window.height * self.GROUND / 720

    def __init__(self, on_play, on_forms, on_settings, on_exit, on_map=None, last_track=None, on_skins=None,
                 on_levels=None):
        super().__init__()
        self.last_track = last_track
        self.sparkles = fx.Sparkles()
        t = theme
        self.play = PlayButton("ИГРАТЬ", w=210, h=210, action=on_play, delay=0.15)
        self.side = []
        if on_skins:
            self.side.append(Button("СКИНЫ", w=150, h=150, style="card", action=on_skins, icon="cube",
                                    sub="Лица и цвета", color=(0, 190, 255), delay=0.25))
        if on_levels:
            self.side.append(Button("УРОВНИ", w=150, h=150, style="card", action=on_levels, icon="list",
                                    sub="Сохранённые", color=(255, 160, 0), delay=0.3))
        self.round = [
            Button("НАСТРОЙКИ", w=64, h=64, style="round", action=on_settings, icon="gear", delay=0.4),
            Button("ФОРМЫ", w=64, h=64, style="round", action=on_forms, icon="shapes", delay=0.45),
        ]
        if on_map:
            self.round.append(Button("КАРТА", w=64, h=64, style="round", action=on_map, icon="map", delay=0.5,
                                     color=(0, 190, 255)))
        self.exit = Button("ВЫХОД", w=52, h=52, style="round", action=on_exit, icon="cross", delay=0.5,
                           color=(255, 70, 70), sub="-")
        self.cards = self.side
        self.menu = Menu([self.play] + self.side + self.round + [self.exit])
        self.runner_x = -60.0

    def layout(self):
        w = self.window.width
        h = self.window.height
        t = theme.get_theme()
        cy = h * 0.5 + 20 if t["fx"] else h * 0.53
        self.play.x = w / 2
        self.play.y = cy
        for i, c in enumerate(self.side):
            c.x = w / 2 + (-1 if i == 0 else 1) * 250
            c.y = cy + 10
        for i, b in enumerate(self.round):
            b.x = w / 2 + (i - (len(self.round) - 1) / 2) * 110
            b.y = 64
        self.exit.x = 44
        self.exit.y = h - 44
        for c in self.side:
            c.w, c.h = (150, 150) if t["fx"] else (196, 210)
        if not t["fx"]:
            self.play.x = w * 0.72
            for i, c in enumerate(self.side):
                c.x = 64 + c.w / 2 + i * (c.w + 18)
                c.y = h * 0.36
            for i, b in enumerate(self.round):
                b.x = 64 + len(self.side) * (196 + 18) + 40 + i * 96
                b.y = h * 0.36 + 40
            self.exit.x = w - 60

    def on_update(self, delta_time):
        super().on_update(delta_time)
        self.runner_x += delta_time * 260
        if self.runner_x > self.window.width + 80:
            self.runner_x = -80.0

    def draw_runner(self):
        """Кубик игрока бежит по земле и подпрыгивает, как в меню Geometry Dash."""
        period = 0.9
        k = (self.time % period) / period
        jump = 4 * k * (1 - k) if (int(self.time / period) % 3) else 0
        y = self.ground_y() + 22 + jump * 90
        angle = -90 * k if jump else 0
        form_view.draw_form("cube", self.runner_x, y, 44, angle)

    def draw_track_bar(self):
        t = theme.get_theme()
        k = fx.appear(self.time, 0.55)
        if k <= 0 or not self.last_track:
            return
        w = 300
        l = self.window.width - w - 24
        b = 34
        fx.glass(l, b, w, 58, 14)
        fx.label("ПОСЛЕДНИЙ ТРЕК", l + 16, b + 38, 9, color=(230, 230, 240), font=theme.FONT, stroke=2, alpha=255 * k)
        fx.label(self.last_track.get("name", "")[:26], l + 16, b + 14, 13, alpha=255 * k)
        info = str(round(self.last_track.get("bpm", 0))) + " BPM"
        fx.label(info, l + w - 16, b + 14, 12, color=(140, 255, 90), anchor_x="right", alpha=255 * k)

    def draw_classic(self):
        t = theme.get_theme()
        h = self.window.height
        k = fx.appear(self.time, 0.0, 0.6)
        x = 64 - 40 * (1 - k)
        fx.title("MUSICALLY", x, h - 130, fx.with_alpha(t["text"], 255 * k), 50, t["accent2"])
        fx.title("GEOMETRY", x, h - 192, fx.with_alpha(t["accent"], 255 * k), 50, t["accent"])
        fx.text("Уровни, которые строятся из твоей музыки", x + 4, h - 228, fx.with_alpha(t["text_soft"], 255 * k),
                15, theme.FONT, bold=True)
        self.menu.draw(self.time)
        hint(self, "T — тема: " + t["title"])

    def on_draw(self):
        self.clear()
        t = theme.get_theme()
        w = self.window.width
        h = self.window.height
        fx.background.draw(self.time, self.time * 120)
        if not t["fx"]:
            self.draw_classic()
            return
        object_view.draw_ground(w, self.ground_y(), self.time * 260)
        self.draw_runner()
        k = fx.appear(self.time, 0.0, 0.7)
        bob = math.sin(self.time * 1.6) * 4
        fx.label("MUSICALLY GEOMETRY", w / 2, h - 96 + bob + 30 * (1 - k), 54, color=(190, 255, 60),
                 fill_to=(40, 190, 30), anchor_x="center", anchor_y="center", stroke=6, alpha=255 * k)
        fx.label("уровни, которые строятся из твоей музыки", w / 2, h - 150 + 30 * (1 - k), 14,
                 anchor_x="center", anchor_y="center", alpha=255 * k, font=theme.FONT, stroke=2.5)
        self.menu.draw(self.time)
        self.draw_track_bar()
        fx.label("T — тема: " + t["title"], 24, 18, 10, font=theme.FONT, stroke=2)


def save_button(on_save, saved, w, delay):
    """Кнопка «Сохранить уровень». После нажатия становится серой «Сохранено»."""
    button = Button("СОХРАНЕНО" if saved else "СОХРАНИТЬ", w=w, h=50, color=(255, 190, 0), delay=delay, sound="")

    def press():
        if on_save():
            button.label = "СОХРАНЕНО"
            button.enabled = False
            sounds.play("save")

    button.action = press
    button.enabled = not saved
    return button


class PauseView(BaseView):
    keeps_level_colors = True

    def __init__(self, game_view, on_resume, on_restart, on_menu, on_save=None, saved=False, on_settings=None):
        super().__init__()
        self.game_view = game_view
        self.on_resume = on_resume
        buttons = [
            Button("ПРОДОЛЖИТЬ", w=300, h=58, style="primary", action=on_resume, delay=0.05, size=17),
            Button("ЗАНОВО", w=300, h=52, action=on_restart, delay=0.1),
        ]
        if on_save:
            buttons.append(save_button(on_save, saved, 300, 0.12))
        if on_settings:
            buttons.append(Button("НАСТРОЙКИ", w=300, h=48, action=on_settings, delay=0.13, color=(150, 120, 255)))
        buttons.append(Button("В МЕНЮ", w=300, h=46, style="ghost", action=on_menu, delay=0.15, size=13))
        self.menu = Menu(buttons)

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
        extra = 70 * (len(self.menu.buttons) - 3)
        pw = 380 * (0.9 + 0.1 * fx.ease_out_back(k))
        ph = (360 + extra) * (0.9 + 0.1 * fx.ease_out_back(k))
        fx.glass(cx - pw / 2, cy - ph / 2 - 30 - extra / 2, pw, ph, 24)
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


class CompleteView(BaseView):
    keeps_level_colors = True

    def __init__(self, level_name, attempts, on_retry, on_menu, on_save=None, saved=False):
        super().__init__()
        self.level_name = level_name
        self.attempts = attempts
        self.bursts = []
        self.next_burst = 0.0
        buttons = [Button("СЫГРАТЬ ЕЩЁ", w=280, h=58, style="primary", action=on_retry, delay=0.5, size=17)]
        if on_save:
            buttons.append(save_button(on_save, saved, 280, 0.54))
        buttons.append(Button("В МЕНЮ", w=280, h=46, style="ghost", action=on_menu, delay=0.58, size=13))
        self.menu = Menu(buttons)

    def layout(self):
        cx = self.window.width / 2
        cy = self.window.height / 2
        for i, b in enumerate(self.menu.buttons):
            b.x = cx
            b.y = cy - (120 + i * 62) * ui_scale.factor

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
    def __init__(self, on_back, on_help=None, on_rules=None, can_reset=True, game_view=None):
        super().__init__()
        self.on_back = on_back
        # открыты из паузы: позади виден замерший забег, цвета уровня остаются
        self.game_view = game_view
        self.keeps_level_colors = game_view is not None
        self.on_help = on_help
        self.rows = ["theme", "music_volume", "sfx_volume", "fullscreen"] + (["reset"] if can_reset else [])
        self.names = {"theme": "Тема", "music_volume": "Музыка", "sfx_volume": "Эффекты",
                      "fullscreen": "Полный экран", "reset": "Прогресс"}
        self.confirm = False
        self.confirm_time = 0.0
        self.done_time = -10.0
        self.yes = Button("СБРОСИТЬ", w=200, h=52, color=(255, 70, 70), action=self.reset_confirmed, sound="")
        self.no = Button("ОТМЕНА", w=170, h=48, style="ghost", action=self.cancel_reset)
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

    def ask_reset(self):
        self.confirm = True
        self.confirm_time = self.time
        sounds.play("click")

    def cancel_reset(self):
        self.confirm = False

    def reset_confirmed(self):
        records.reset_progress()
        self.confirm = False
        self.done_time = self.time
        sounds.play("delete")

    def leave(self, action):
        # уходим на другой экран: сохраняем то, что уже поменяли
        settings.save()
        action()

    def layout(self):
        buttons = self.menu.buttons
        # кнопки рисуются с масштабом окна, поэтому и раскладываем по их реальной ширине
        total = sum(b.w * ui_scale.factor for b in buttons) + 20 * (len(buttons) - 1)
        x = self.window.width / 2 - total / 2
        for b in buttons:
            b.x = x + b.w * ui_scale.factor / 2
            b.y = self.row_y(len(self.rows) - 1) - 90
            x += b.w * ui_scale.factor + 20

    def row_y(self, i):
        return self.window.height / 2 + 150 - i * 66

    def slider_box(self):
        l = self.window.width / 2 - 60
        return l, l + 300

    def on_draw(self):
        self.clear()
        t = theme.get_theme()
        if self.game_view is not None:
            self.game_view.on_draw()
            fx.overlay(200)
            header(self, "НАСТРОЙКИ", "Забег на паузе — изменения применятся, когда продолжишь", self.time)
        else:
            fx.background.draw(self.time, self.parallax(), 60)
            header(self, "НАСТРОЙКИ", "Тема и громкость сохраняются между запусками", self.time)
        cx = self.window.width / 2
        k = fx.appear(self.time, 0.1)
        top = self.row_y(0) + 40
        bottom = self.row_y(len(self.rows) - 1) - 40
        fx.glass(cx - 330, bottom - 20 * (1 - k), 660, top - bottom, 24)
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
                    x += chip(x, y, th["title"], t["accent"], th is theme.current) + 10
            elif row == "reset":
                x = cx - 60
                x += chip(x, y, "СБРОСИТЬ", (255, 70, 70), True) + 12
                fx.text("рекорды и открытые скины", x, y, t["text_soft"], 11, theme.FONT, bold=True,
                        anchor_y="center")
            elif row == "fullscreen":
                x = cx - 60
                on = bool(self.window.fullscreen)
                for label, value in (("ВЫКЛ", False), ("ВКЛ", True)):
                    x += chip(x, y, label, t["accent"], on == value) + 10
                fx.text("или F11", x + 8, y, t["text_soft"], 11, theme.FONT, bold=True, anchor_y="center")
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
        if self.time - self.done_time < 2.5:
            a = 255 * min(1.0, 2.5 - (self.time - self.done_time))
            fx.text("Прогресс сброшен", cx, self.row_y(0) + 62, fx.with_alpha(t["good"], a), 14,
                    theme.FONT_TITLE, anchor_x="center", anchor_y="center")
        if self.confirm:
            self.draw_confirm()
            return
        keys = "↑ ↓ — пункт   ← → — изменить   Tab — кнопки"
        if self.on_help:
            keys += "   F1 — помощь"
        hint(self, keys + "   Esc — назад")

    def draw_confirm(self):
        t = theme.get_theme()
        w = self.window.width
        h = self.window.height
        k = fx.appear(self.time, self.confirm_time, 0.25)
        fx.overlay(int(230 * k))
        cw, ch = 560, 250
        l, b = w / 2 - cw / 2, h / 2 - ch / 2
        if t["fx"]:
            fx.rounded(l - 3, b - 3, cw + 6, ch + 6, 27, (0, 0, 0, 255))
            fx.rounded(l, b, cw, ch, 24, theme.darker(theme.scene_color(), 0.35))
        else:
            fx.glass(l, b, cw, ch, 24)
        fx.title("Сбросить прогресс?", w / 2, h / 2 + 74, t["text"], 24, t["accent"], anchor_x="center",
                 anchor_y="center")
        fx.text("Рекорды и счётчики попыток обнулятся, скины за попытки и уровни снова закроются.", w / 2,
                h / 2 + 30, t["text"], 12, theme.FONT, bold=True, anchor_x="center", anchor_y="center",
                width=cw - 60, multiline=True, align="center")
        fx.text("Сохранённые уровни, цвета и настройки останутся.", w / 2, h / 2 - 8, t["text_soft"], 11,
                theme.FONT, bold=True, anchor_x="center", anchor_y="center")
        self.yes.x, self.yes.y = w / 2 - 100, h / 2 - 66
        self.no.x, self.no.y = w / 2 + 100, h / 2 - 66
        self.yes.draw(self.time + 1)
        self.no.draw(self.time + 1)

    def change(self, step):
        row = self.rows[self.index]
        if row == "reset":
            self.ask_reset()
            return
        if row == "theme":
            if step > 0:
                theme.toggle_theme()
            else:
                for _ in range(len(theme.THEMES) - 1):
                    theme.toggle_theme()
            sounds.play("select")
        elif row == "fullscreen":
            settings.set_fullscreen(self.window, step > 0)
            sounds.play("select")
        else:
            settings.change_volume(row, step * 10)
            # у ползунка «Эффекты» сразу слышно новую громкость
            sounds.play("click" if row == "sfx_volume" else "tick")

    def set_from_mouse(self, x):
        l, r = self.slider_box()
        value = int(round(max(0, min(1, (x - l) / (r - l))) * 100))
        settings.values[self.rows[self.index]] = value

    def on_key_press(self, key, modifiers):
        if self.confirm:
            if key in (arcade.key.ESCAPE, arcade.key.N):
                self.cancel_reset()
            elif key in (arcade.key.ENTER, arcade.key.Y):
                self.reset_confirmed()
            return
        if key == arcade.key.ENTER and not self.menu.keyboard and self.rows[self.index] == "reset":
            self.ask_reset()
            return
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
        if self.confirm:
            for b in (self.yes, self.no):
                if b.contains(x, y):
                    b.click()
            return
        if self.menu.on_mouse_press(x, y):
            return
        for i, row in enumerate(self.rows):
            if abs(y - self.row_y(i)) < 30:
                self.index = i
                if row == "reset":
                    px = self.window.width / 2 - 60
                    if px <= x <= px + chip_width("СБРОСИТЬ"):
                        self.ask_reset()
                elif row == "theme":
                    cx = self.window.width / 2
                    px = cx - 60
                    for th in theme.THEMES:
                        w = chip_width(th["title"])
                        if px <= x <= px + w:
                            theme.set_theme(th["name"])
                            sounds.play("select")
                        px += w + 10
                elif row == "fullscreen":
                    px = self.window.width / 2 - 60
                    for label, value in (("ВЫКЛ", False), ("ВКЛ", True)):
                        w = chip_width(label)
                        if px <= x <= px + w and bool(self.window.fullscreen) != value:
                            settings.set_fullscreen(self.window, value)
                            sounds.play("select")
                        px += w + 10
                else:
                    self.drag = row
                    self.set_from_mouse(x)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.drag:
            self.set_from_mouse(x)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.drag:
            sounds.play("click" if self.drag == "sfx_volume" else "tick")
        self.drag = None
