import bisect
import math
import random
import arcade

from ui import theme
from ui import settings
from ui import form_view
from ui import object_view
from ui import shadow
from ui import fx
from ui.widgets import chip, chip_width
from ui import skins
from ui import sounds
from core import physics
from core.game_loop import GameSession
from core.player import form_class
from music.loader import TrackPlayer

# опорный размер, от которого считаются позиции: на других экранах мир растягивается
BASE_WIDTH = 1280
BASE_HEIGHT = 720
PLAYER_SCREEN_X = 320
GROUND_SCREEN_Y = 110

PORTAL_SIZE = 110
JUMP_KEYS = (arcade.key.SPACE, arcade.key.UP, arcade.key.W)
DEATH_DELAY = 0.7
# в практике возврат к точке быстрее: игрок повторяет одно трудное место
PRACTICE_DELAY = 0.45
# Волна рисуется меньше остальных: у неё маленький хитбокс.
DRAW_SIZE = {"wave": 36}


class Piece:
    def __init__(self, x, y, color):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(150, 520)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed + 200
        self.size = random.uniform(6, 14)
        self.color = color

    def update(self, dt):
        self.vy -= 1400 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt


class GameView(arcade.View):
    """Забег по уровню: рисует GameSession, передаёт ей нажатия и ведёт музыку.

    В режиме практики (practice=True) смерть не заканчивает попытку: игрок
    возвращается к последней контрольной точке (Z — поставить, X — убрать),
    музыка перематывается туда же, рекорд не засчитывается.
    """

    def __init__(self, level, form, track_path, attempt, hud, on_pause, on_death, on_complete, practice=False):
        super().__init__()
        self.session = GameSession(level, form)
        self.music = TrackPlayer(track_path, settings.values.get("music_volume", 80) / 100)
        self.practice = practice
        self.attempt = attempt
        self.hud = hud
        self.on_pause = on_pause
        self.on_death = on_death
        self.on_complete = on_complete
        self.keys = set()
        self.mouse = False
        self.started = False
        self.finished = False
        self.death_timer = 0.0
        # рекорд до этой попытки: окна смерти больше нет, новый рекорд показываем прямо в забеге
        self.best_before = hud.best_percent
        self.new_record = False
        self.record_sound = False
        self.pieces = []
        self.flash = 0.0
        self.flash_color = (255, 255, 255)
        self.trail = []
        self.colors = theme.level_plan(level)
        self.start_x = self.session.player.x
        if theme.current["fx"]:
            fx.background.warm(set(self.colors[1]))

    # --- жизненный цикл ---

    def on_show_view(self):
        if not self.started:
            theme.set_palette(theme.palette_at(self.colors, self.session.player.x), smooth=False)
        self.keys.clear()
        self.mouse = False
        if not self.started:
            self.started = True
            self.music.start()
        elif self.session.state == "playing":
            self.music.resume()

    def stop_music(self):
        self.music.stop()

    def pause(self):
        self.music.pause()
        self.on_pause()

    def percent(self):
        return self.session.percent()

    # --- обновление ---

    def holding(self):
        return bool(self.keys) or self.mouse

    def game_step(self, dt):
        """
        Синхронизация с музыкой без резких скачков времени.

        Большую разницу не пытаемся компенсировать одним кадром:
        это могло бы заставить персонажа пролететь через препятствия.
        Вместо этого постепенно корректируем скорость симуляции.
        """
        pos = self.music.position()

        if pos is None or pos <= 0.05:
            return min(dt, physics.MAX_FRAME)

        expected = self.session.time + dt
        difference = pos - expected

        # Коррекция не больше 25% от текущего кадра.
        correction = max(
            -dt * 0.25,
            min(dt * 0.25, difference * 0.1),
        )

        result = dt + correction

        return max(
            0.0,
            min(result, physics.MAX_FRAME),
        )

    def on_update(self, delta_time):
        s = self.session

        if s.state == "playing":
            step = self.game_step(delta_time)
            s.update(step, self.holding())

        for kind, value in s.events:
            if kind == "portal":
                self.flash = 0.35
                self.flash_color = theme.get_form_color(value)
                sounds.play("portal", 0.7)

            elif kind == "gravity":
                self.flash = 0.35
                self.flash_color = object_view.gravity_color(value)
                sounds.play("portal", 0.7)

            elif kind == "death":
                if self.practice:
                    # музыка ждёт возврата к точке и продолжится оттуда
                    self.music.pause()
                else:
                    self.music.stop()
                    self.new_record = int(s.percent()) > int(self.best_before)
                sounds.play("death")

                p = s.player
                color = theme.get_form_color(p.form_name)
                sx, sy = self.to_screen(p.x, p.center_y())

                self.pieces = [
                    Piece(sx, sy, color)
                    for _ in range(18)
                ]

        s.events.clear()

        self.flash = max(
            0.0,
            self.flash - delta_time,
        )

        for piece in self.pieces:
            piece.update(delta_time)

        if s.state == "dead":
            self.death_timer += delta_time
            # звук рекорда — чуть позже взрыва, когда появляется надпись «Новый рекорд»
            if self.new_record and not self.record_sound and self.death_timer > 0.3:
                self.record_sound = True
                sounds.play("record")

            if self.practice:
                if self.death_timer >= PRACTICE_DELAY:
                    self.respawn()

            elif (
                self.death_timer >= DEATH_DELAY
                and not self.finished
            ):
                self.finished = True
                self.on_death()

        elif s.state == "complete" and not self.finished:
            self.finished = True
            self.music.stop()
            sounds.play("complete")
            self.on_complete()

    def respawn(self):
        """Практика: забег продолжается с последней контрольной точки (без точек — с начала)."""
        s = self.session
        s.respawn()
        self.attempt += 1
        self.death_timer = 0.0
        self.pieces = []
        self.trail = []
        self.flash = 0.0
        theme.set_palette(theme.palette_at(self.colors, s.player.x), smooth=False)
        # если трек не перематывается, музыку лучше выключить: иначе подстройка
        # под неё будет тормозить забег, догоняя застывшую позицию трека
        if not self.music.seek(s.time):
            self.music.stop()
        self.music.resume()

    # --- отрисовка ---

    def player_x(self):
        return self.window.width * PLAYER_SCREEN_X / BASE_WIDTH

    def ground_y(self):
        return self.window.height * GROUND_SCREEN_Y / BASE_HEIGHT

    def to_screen(self, x, y):
        s = self.session
        return x - s.player.x + self.player_x(), y - s.floor + self.ground_y()

    def on_draw(self):
        self.clear()
        s = self.session
        p = s.player
        theme.set_palette(theme.palette_at(self.colors, p.x))
        t = theme.get_theme()
        fx.background.draw(s.time, p.x)
        w = self.window.width
        h = self.window.height

        ceil_y = s.ceiling - s.floor + self.ground_y()
        for start, end in s.ceiling_spans:
            left = max(0, self.to_screen(start, 0)[0])
            right = min(w, self.to_screen(end, 0)[0])
            if left < right:
                object_view.draw_ceiling(left, right, ceil_y, h)
        object_view.draw_ground(w, self.ground_y(), p.x)
        if t["fx"] and self.window.current_view is self:
            # как в Geometry Dash: номер попытки висит в мире у старта и уезжает вместе с уровнем
            ax = self.to_screen(self.start_x + 520, 0)[0]
            if ax > -400:
                fx.label("Попытка " + str(self.attempt), ax, self.ground_y() + 330, 40, anchor_x="center",
                         anchor_y="center")

        if self.flash > 0:
            alpha = int(120 * self.flash / 0.35)
            arcade.draw_lrbt_rectangle_filled(0, w, self.ground_y(), h, self.flash_color + (alpha,))

        left = p.x - self.player_x() - physics.BLOCK * 3
        right = left + w + physics.BLOCK * 6
        lo = bisect.bisect_left(s.xs, left)
        hi = bisect.bisect_right(s.xs, right)
        for obj in s.objects[lo:hi]:
            sx, sy = self.to_screen(obj.x, obj.y)
            if obj.kind == "portal":
                object_view.draw_portal(sx, self.ground_y(), PORTAL_SIZE, obj.target)
            elif obj.kind == "gravity":
                if obj.target < 0:
                    object_view.draw_portal(sx, self.ground_y(), PORTAL_SIZE, kind="gravity_flip")
                else:
                    # к голубому порталу игрок подходит вверх ногами, поэтому он висит на потолке
                    object_view.draw_portal(sx, ceil_y - PORTAL_SIZE * 2.4, PORTAL_SIZE,
                                            kind="gravity_normal")
            elif not (obj.used and obj.kind == "orb"):
                object_view.draw_object(obj.kind, sx, sy, physics.BLOCK, obj.props)

        if self.practice:
            self.draw_checkpoints(left, right)

        if p.alive:
            sx, sy = self.to_screen(p.x, p.center_y())
            if p.gravity > 0:
                height = p.y - s.floor
                if height < 200:
                    shadow.ground(sx, self.ground_y() + 2, 60 * (1 - height / 300))
            else:
                height = s.ceiling - p.y - p.height
                if height < 200:
                    shadow.ground(sx, ceil_y - 2, 60 * (1 - height / 300))
            color = skins.current()[1] if t["fx"] else theme.get_form_color(p.form_name)
            if t["fx"]:
                self.trail.append((sx, sy))
                self.trail = self.trail[-12:]
                for i, (tx, ty) in enumerate(self.trail[:-1]):
                    k = (i + 1) / len(self.trail)
                    size = 14 * k
                    back = (len(self.trail) - 1 - i) * 9
                    arcade.draw_lrbt_rectangle_filled(sx - back - size / 2, sx - back + size / 2,
                                                      ty - size / 2, ty + size / 2, fx.with_alpha(color, 150 * k))
                fx.glow(sx - 25, sy - 25, 50, 50, 6, color, 55, 18)
            size = DRAW_SIZE.get(p.form_name, physics.BLOCK)
            form_view.draw_form(p.form_name, sx, sy, size, p.angle)

        for piece in self.pieces:
            half = piece.size / 2
            if t["fx"]:
                fx.glow_circle(piece.x, piece.y, half, piece.color, 60, 8)
            arcade.draw_lrbt_rectangle_filled(piece.x - half, piece.x + half,
                                              piece.y - half, piece.y + half, piece.color)

        self.hud.draw(s.percent(), self.attempt, p.form_name, self.practice)
        if self.new_record:
            self.draw_record(w, h)
        controls = theme.FORM_CONTROLS.get(p.form_name, "Пробел — прыжок") + "   Esc — пауза"
        if self.practice:
            controls += "   Z — точка   X — убрать точку"
        fx.text(controls, 24, 22, fx.with_alpha(t["text_soft"], 170), 11, theme.FONT, bold=True)
        if self.music.error:
            arcade.draw_text(self.music.error, w - 24, 24, t["accent"], 12, font_name=theme.FONT,
                             bold=True, anchor_x="right")

    def draw_checkpoints(self, left, right):
        """Практика: контрольные точки — зелёные ромбы там, где стоял игрок; последняя крупнее."""
        t = theme.get_theme()
        points = self.session.checkpoints
        for i, point in enumerate(points):
            if not left <= point.x <= right:
                continue
            sx, sy = self.to_screen(point.x, point.y + form_class(point.form).height / 2)
            last = i == len(points) - 1
            r = 16 if last else 12
            diamond = [(sx, sy + r), (sx + r * 0.7, sy), (sx, sy - r), (sx - r * 0.7, sy)]
            if t["fx"] and last:
                fx.glow_circle(sx, sy, r, t["good"], 60, 10)
            arcade.draw_polygon_filled(diamond, fx.with_alpha(t["good"], 255 if last else 150))
            arcade.draw_polygon_outline(diamond, (255, 255, 255, 230 if last else 120), 2)

    def draw_record(self, w, h):
        """Пока фигура разлетается, по центру видно, что попытка дала новый рекорд."""
        t = theme.get_theme()
        k = fx.appear(self.death_timer, 0.0, 0.25)
        if k <= 0:
            return
        size = 40 + 24 * fx.ease_out_back(k)
        fx.title(str(int(self.session.percent())) + "%", w / 2, h / 2 + 24, fx.with_alpha(t["text"], 255 * k),
                 size, t["good"], anchor_x="center")
        label = "НОВЫЙ РЕКОРД"
        chip(w / 2 - chip_width(label) / 2, h / 2 - 12, label, t["good"], True)

    # --- ввод ---

    def on_key_press(self, key, modifiers):
        if key in JUMP_KEYS:
            if key not in self.keys:
                self.keys.add(key)
                self.session.press()
        elif key == arcade.key.ESCAPE and self.session.state == "playing":
            self.pause()
        elif key == arcade.key.Z and self.practice:
            if self.session.add_checkpoint():
                sounds.play("tick")
        elif key == arcade.key.X and self.practice:
            if self.session.remove_checkpoint():
                sounds.play("back", 0.7)
        elif key == arcade.key.T:
            theme.toggle_theme()

    def on_key_release(self, key, modifiers):
        self.keys.discard(key)

    def on_mouse_press(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            self.mouse = True
            self.session.press()

    def on_mouse_release(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            self.mouse = False
