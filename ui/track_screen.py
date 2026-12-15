import os
import sys
import math
import subprocess
import threading
import arcade
from ui import theme
from ui import settings
from ui import fx
from ui import scale as ui_scale
from ui import library
from ui import records
from ui import sounds
from ui.widgets import Button, Menu, header, hint, chip, chip_width

FORMATS = [".mp3", ".wav", ".ogg", ".flac"]
MIN_SECONDS = 30
MAX_SECONDS = 600

DIFFICULTIES = ["easy", "normal", "hard"]
DIFFICULTY_NAMES = {"easy": "ЛЁГКИЙ", "normal": "ОБЫЧНЫЙ", "hard": "СЛОЖНЫЙ"}

DIALOG_CODE = (
    "import tkinter as tk\n"
    "from tkinter import filedialog\n"
    "root = tk.Tk()\n"
    "root.withdraw()\n"
    "root.attributes('-topmost', True)\n"
    "path = filedialog.askopenfilename(title='Выберите трек', "
    "filetypes=[('Аудио', '*.mp3 *.wav *.ogg *.flac'), ('Все файлы', '*.*')])\n"
    "print(path)\n"
)


def check_file(path):
    if not os.path.exists(path):
        return "Файл не найден"
    ext = os.path.splitext(path)[1].lower()
    if ext not in FORMATS:
        return "Формат не поддерживается. Нужен MP3, WAV, OGG или FLAC"
    return ""


def check_duration(seconds):
    if seconds < MIN_SECONDS:
        return "Трек слишком короткий: нужно не меньше 30 секунд"
    if seconds > MAX_SECONDS:
        return "Трек слишком длинный: нужно не больше 10 минут"
    return ""


def format_time(seconds):
    seconds = int(seconds)
    return str(seconds // 60) + ":" + str(seconds % 60).zfill(2)


def load_prepared_tracks():
    try:
        from generator.prepared import list_tracks
        return list_tracks()
    except Exception:
        return []


class TrackLoadView(arcade.View):
    def __init__(self, on_ready, on_back=None, generate=None, on_map=None, prepared=None):
        super().__init__()
        self.on_ready = on_ready
        self.on_back = on_back
        self.on_map = on_map
        self.generate = generate
        self.prepared = load_prepared_tracks() if prepared is None else prepared
        self.prepared_index = -1
        self.track = None  # готовый трек, если выбран он, а не свой файл
        self.state = "empty"
        self.path = ""
        self.error = ""
        self.result = None
        self.thread_result = None
        self.thread_error = ""
        self.picked_path = None
        self.time = 0.0
        self.state_time = 0.0
        self.mouse = (0, 0)
        self.difficulty = "normal"
        self.seed = 1
        self.choose_button = Button("ВЫБРАТЬ ФАЙЛ", w=230, h=54, action=self.open_dialog, delay=0.2)
        self.prepared_button = Button("ГОТОВЫЙ ТРЕК", w=220, h=54, action=self.choose_prepared,
                                      color=theme.FORM_COLORS["cube"])
        self.variant_button = Button("ЕЩЁ ВАРИАНТ", w=210, h=54, action=self.next_variant)
        self.map_button = Button("КАРТА", w=170, h=54, action=self.open_map, color=theme.FORM_COLORS["ship"])
        self.save_button = Button("СОХРАНИТЬ", w=200, h=54, action=self.save_level, color=(255, 190, 0), sound="")
        self.play_button = Button("ИГРАТЬ", w=210, h=60, style="primary", action=self.play, size=19)
        self.saved_time = -10.0
        self.menu = Menu([self.choose_button])

    def place_buttons(self):
        w = self.window.width
        done = self.state == "done"
        row = [self.choose_button]
        if self.prepared and (self.track is None or len(self.prepared) > 1):
            row.append(self.prepared_button)
        if done:
            if self.track is None:
                row.append(self.variant_button)
            if self.on_map:
                row.append(self.map_button)
            if self.track is None:
                self.update_save_button()
                row.append(self.save_button)
            row.append(self.play_button)
        for b in row:
            if not hasattr(b, "base_w"):
                b.base_w = b.w
        widths = {b: b.base_w * ui_scale.factor for b in row}
        total = sum(widths.values()) + 20 * (len(row) - 1)
        k = min(1.0, (w - 60 - 20 * (len(row) - 1)) / max(1, total - 20 * (len(row) - 1)))
        total = sum(widths.values()) * k + 20 * (len(row) - 1)
        x = w / 2 - total / 2
        for b in row:
            bw = widths[b] * k
            b.w = bw / ui_scale.factor
            b.x = x + bw / 2
            b.y = 96
            x += bw + 20
        old = self.menu.buttons
        self.menu.buttons = row
        if row != old:
            self.menu.index = len(row) - 1 if done else 0
            for b in row:
                if b not in old:
                    b.delay = self.time + 0.05
        self.menu.refresh()

    def on_show_view(self):
        theme.clear_palette()
        if self.state == "empty" and self.prepared:
            self.choose_prepared()
        self.place_buttons()

    def on_resize(self, width, height):
        self.place_buttons()

    def busy(self):
        return self.state in ("dialog", "working")

    def set_state(self, state):
        self.state = state
        self.state_time = self.time
        self.place_buttons()

    def open_dialog(self):
        if self.busy():
            return

        def worker():
            try:
                out = subprocess.run([sys.executable, "-c", DIALOG_CODE],
                                     capture_output=True, text=True)
                self.picked_path = out.stdout.strip()
            except Exception:
                self.picked_path = ""
        self.set_state("dialog")
        threading.Thread(target=worker, daemon=True).start()

    def choose_prepared(self):
        if self.busy() or not self.prepared:
            return
        self.prepared_index = (self.prepared_index + 1) % len(self.prepared)
        self.track = self.prepared[self.prepared_index]
        self.path = self.track.audio_path() if self.track.has_audio() else ""
        self.seed = 1
        self.load_prepared()

    def load_prepared(self):
        """Готовый уровень читается из JSON сразу, без анализа трека."""
        track = self.track
        self.result = None
        if self.difficulty not in track.difficulties():
            self.error = "Для сложности «" + DIFFICULTY_NAMES[self.difficulty].lower() + \
                         "» готового уровня нет. Выберите другую: 1 2 3"
            self.set_state("error")
            return
        try:
            level = track.load_level(self.difficulty)
        except Exception as e:
            self.error = "Не удалось открыть готовый уровень: " + str(e)
            self.set_state("error")
            return
        self.error = ""
        self.result = {"bpm": level.bpm, "duration": level.duration, "file_name": track.title, "level": level,
                       "difficulty": self.difficulty, "prepared": True}
        self.set_state("done")

    def set_file(self, path):
        self.track = None
        self.path = path
        self.result = None
        self.seed = 1
        self.error = check_file(path)
        if self.error:
            self.set_state("error")
            return
        self.start_generation()

    def start_generation(self):
        generate = self.generate
        if generate is None:
            try:
                from generator.level_builder import generate_level
                generate = generate_level
            except Exception:
                self.error = "Генератор не запустился. Установите библиотеки: pip install -r requirements.txt"
                self.set_state("error")
                return

        path = self.path
        seed = self.seed
        difficulty = self.difficulty

        def worker():
            try:
                level = generate(path, seed=seed, difficulty=difficulty)
                self.thread_result = {
                    "bpm": level.bpm,
                    "duration": level.duration,
                    "file_name": os.path.basename(path),
                    "level": level,
                    "difficulty": difficulty,
                    "seed": seed,
                }
            except Exception as e:
                self.thread_error = "Не удалось построить уровень: " + str(e)

        self.thread_result = None
        self.thread_error = ""
        self.set_state("working")
        threading.Thread(target=worker, daemon=True).start()

    def on_update(self, delta_time):
        self.time += delta_time
        self.menu.update(delta_time)
        if self.state == "dialog" and self.picked_path is not None:
            path = self.picked_path
            self.picked_path = None
            if path:
                self.set_file(path)
            else:
                self.set_state("error" if self.error else ("done" if self.result else "empty"))
        if self.state == "working":
            if self.thread_error:
                self.error = self.thread_error
                self.set_state("error")
            elif self.thread_result is not None:
                self.error = check_duration(self.thread_result["duration"])
                if self.error:
                    self.set_state("error")
                else:
                    self.result = self.thread_result
                    self.set_state("done")

    def set_difficulty(self, difficulty):
        if difficulty == self.difficulty or self.busy():
            return
        self.difficulty = difficulty
        sounds.play("select")
        if self.track is not None:
            self.load_prepared()
        elif self.result is not None:
            self.start_generation()

    def next_variant(self):
        if self.busy() or self.result is None or self.track is not None:
            return
        self.seed += 1
        self.start_generation()

    def update_save_button(self):
        level = self.result["level"] if self.result else None
        saved = level is not None and library.is_saved(level, self.difficulty, self.seed)
        self.save_button.label = "СОХРАНЕНО" if saved else "СОХРАНИТЬ"
        self.save_button.enabled = not saved

    def save_level(self):
        """Сохраняет сгенерированный уровень в «Мои уровни», чтобы не генерировать его заново."""
        if self.state != "done" or self.track is not None or not self.result:
            return
        try:
            library.save(self.result["level"], self.path, self.difficulty, self.seed, self.result["file_name"])
        except OSError as e:
            self.error = "Не удалось сохранить уровень: " + str(e)
            self.set_state("error")
            return
        self.saved_time = self.time
        self.update_save_button()
        sounds.play("save")

    def open_map(self):
        if self.state == "done" and self.on_map:
            self.on_map(self.result["level"])

    def play(self):
        if self.state == "done":
            self.on_ready(self.path, self.result)

    def difficulty_rects(self):
        cx = self.window.width / 2
        y = self.window.height - 196
        total = sum(chip_width(DIFFICULTY_NAMES[d]) for d in DIFFICULTIES) + 12 * (len(DIFFICULTIES) - 1)
        x = cx - total / 2
        rects = []
        for d in DIFFICULTIES:
            w = chip_width(DIFFICULTY_NAMES[d])
            rects.append((d, x, y, w))
            x += w + 12
        return rects

    def draw_stat(self, l, b, w, label, value, color, delay):
        t = theme.get_theme()
        k = fx.appear(self.time - self.state_time, delay)
        if k <= 0:
            return
        b -= 16 * (1 - k)
        fx.glass(l, b, w, 92, 18, shadow=False)
        fx.text(label, l + 18, b + 64, fx.with_alpha(t["text_soft"], 255 * k), 10, theme.FONT, bold=True)
        fx.text(value, l + 18, b + 24, fx.with_alpha(color, 255 * k), 26, theme.FONT_TITLE)

    def draw_wave(self, cx, cy, width, strength):
        t = theme.get_theme()
        bars = 48
        bw = width / bars
        for i in range(bars):
            x = cx - width / 2 + i * bw
            phase = self.time * 4 + i * 0.45
            level = (0.25 + 0.75 * abs(math.sin(phase) * math.sin(phase * 0.37 + 1.3))) * strength
            level *= 0.6 + 0.4 * fx.pulse(self.time + i * 0.01)
            h = 8 + 70 * level
            if t["fx"]:
                fx.vertical_gradient(x, cy - h / 2, bw - 3, h, t["accent2"], t["accent"])
            else:
                arcade.draw_lrbt_rectangle_filled(x, x + bw - 3, cy - h / 2, cy + h / 2, t["accent"])

    def on_draw(self):
        self.clear()
        t = theme.get_theme()
        w = self.window.width
        h = self.window.height
        fx.background.draw(self.time, (self.mouse[0] - w / 2) * 0.6, 40)
        header(self, "ТРЕК", "MP3, WAV, OGG, FLAC · от 30 секунд до 10 минут", self.time)

        for d, x, y, cw in self.difficulty_rects():
            chip(x, y, DIFFICULTY_NAMES[d], t["accent"], d == self.difficulty)

        pl = w / 2 - 360
        pw = 720
        pb = 150
        ph = h - 380
        k = fx.appear(self.time, 0.1)
        fx.glass(pl, pb - 20 * (1 - k), pw, ph, 26)
        cx = w / 2
        cy = pb + ph / 2
        since = self.time - self.state_time

        if self.state in ("empty", "dialog"):
            r = 46 + 4 * fx.pulse(self.time)
            if t["fx"]:
                fx.glow_circle(cx, cy + 30, r, t["accent"], 50, 24)
            arcade.draw_circle_outline(cx, cy + 30, r, t["accent"], 3)
            arcade.draw_line(cx, cy + 12, cx, cy + 50, t["text"], 4)
            arcade.draw_polygon_filled([(cx - 14, cy + 38), (cx + 14, cy + 38), (cx, cy + 56)], t["text"])
            label = "Выберите файл в открывшемся окне" if self.state == "dialog" else "Выберите трек"
            fx.text(label, cx, cy - 40, t["text"], 18, theme.FONT_TITLE, anchor_x="center")
            fx.text("Уровень построится под его ритм", cx, cy - 64, t["text_soft"], 12, theme.FONT, bold=True,
                    anchor_x="center")
        elif self.state == "working":
            self.draw_wave(cx, cy + 20, pw - 120, 1.0)
            dots = "." * (int(self.time * 3) % 4)
            fx.text("Анализ ритма и генерация уровня" + dots, cx, cy - 56, t["text"], 16, theme.FONT_TITLE,
                    anchor_x="center")
            fx.text(os.path.basename(self.path) + "  ·  вариант " + str(self.seed), cx, cy - 80, t["text_soft"], 12,
                    theme.FONT, bold=True, anchor_x="center")
        elif self.state == "done":
            r = self.result
            level = r["level"]
            fx.title(r["file_name"][:40], cx, pb + ph - 56, t["text"], 20, t["accent"], anchor_x="center")
            if self.track is None:
                info = DIFFICULTY_NAMES[self.difficulty] + "  ·  вариант " + str(self.seed)
            elif self.path:
                info = DIFFICULTY_NAMES[self.difficulty] + "  ·  готовый уровень"
            else:
                info = DIFFICULTY_NAMES[self.difficulty] + "  ·  без музыки: нет файла " + self.track.audio
            fx.text(info, cx, pb + ph - 80, t["text_soft"], 12, theme.FONT, bold=True, anchor_x="center")
            sw = (pw - 60 - 4 * 14) / 5
            rec = records.get(level)
            stats = [("ТЕМП", str(round(r["bpm"])), t["accent"]),
                     ("ДЛИНА", format_time(r["duration"]), t["text"]),
                     ("ПРЕПЯТСТВИЙ", str(len(level.obstacles)), t["accent2"]),
                     ("ПОРТАЛОВ", str(len(level.portals)), t["good"]),
                     ("РЕКОРД", str(rec["best"]) + "%", (255, 210, 40) if rec["best"] >= 100 else t["text"])]
            for i, (label, value, color) in enumerate(stats):
                self.draw_stat(pl + 30 + i * (sw + 14), cy - 70, sw, label, value, color, 0.05 + i * 0.07)
            self.draw_wave(cx, pb + 46, pw - 120, 0.35)
            if self.time - self.saved_time < 2.5:
                a = 255 * min(1.0, 2.5 - (self.time - self.saved_time))
                fx.label("Уровень сохранён — он в «Мои уровни» в главном меню", cx, 136, 13, color=(255, 215, 80),
                         anchor_x="center", anchor_y="center", font=theme.FONT, stroke=2.5, alpha=a)
        elif self.state == "error":
            if t["fx"]:
                fx.glow_circle(cx, cy + 34, 30, t["accent2"], 70, 20)
            arcade.draw_circle_outline(cx, cy + 34, 30, t["accent2"], 3)
            fx.text("!", cx, cy + 34, t["accent2"], 26, theme.FONT_TITLE, anchor_x="center", anchor_y="center")
            fx.text(self.error, cx, cy - 20, t["text"], 14, theme.FONT, bold=True, anchor_x="center",
                    width=600, multiline=True, align="center")

        self.menu.draw(self.time)
        hint(self, "1 2 3 — сложность   " + ("S — сохранить   " if self.track is None else "") + "Esc — назад")

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = (x, y)
        self.menu.on_mouse_motion(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.busy():
            return
        for d, l, cy, cw in self.difficulty_rects():
            if l <= x <= l + cw and abs(y - cy) <= 14:
                self.set_difficulty(d)
                return
        self.menu.on_mouse_press(x, y)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.T:
            theme.toggle_theme()
            settings.save()
        elif key == arcade.key.KEY_1:
            self.set_difficulty("easy")
        elif key == arcade.key.KEY_2:
            self.set_difficulty("normal")
        elif key == arcade.key.KEY_3:
            self.set_difficulty("hard")
        elif key == arcade.key.S:
            self.save_level()
        elif key == arcade.key.ESCAPE and self.on_back and not self.busy():
            self.on_back()
        elif not self.busy():
            self.menu.on_key_press(key)
