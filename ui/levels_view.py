"""Экран «Мои уровни»: сохранённые уровни — играть, открыть карту, удалить."""

import arcade
from ui import theme
from ui import fx
from ui import library
from ui import records
from ui import form_view
from ui import sounds
from ui.widgets import Button, Menu, chunky

ROW_H = 92
ROW_GAP = 14
LIST_W = 880
RED = (255, 70, 70)


def format_time(seconds):
    seconds = int(seconds)
    return "%d:%02d" % (seconds // 60, seconds % 60)


def level_color(entry):
    """Основной цвет уровня — тот же, что у фона при игре."""
    data = entry["level"]
    name = theme.palette_sequence(str(data.get("track_hash", "")) + str(data.get("name", "")))[0]
    return theme.PALETTES[name]["color"]


class LevelsView(arcade.View):
    def __init__(self, on_back, on_play, on_map, on_tracks=None):
        super().__init__()
        self.on_back = on_back
        self.on_play = on_play
        self.on_map = on_map
        self.on_tracks = on_tracks
        self.time = 0.0
        self.scroll = 0.0
        self.scroll_target = 0.0
        self.index = 0
        self.confirm = None  # запись, которую спрашиваем «удалить?»
        self.back = Button("", w=56, h=56, style="round", action=on_back, icon="back", sub="-")
        self.tracks = Button("К ТРЕКАМ", w=240, h=56, style="primary", action=on_tracks, delay=0.2)
        self.yes = Button("УДАЛИТЬ", w=190, h=52, color=RED, action=self.delete_confirmed, sound="")
        self.no = Button("ОТМЕНА", w=170, h=48, style="ghost", action=self.cancel_delete)
        self.rows = []
        self.menu = Menu([self.back])
        self.reload()

    # --- данные ---

    def reload(self):
        self.rows = []
        for i, entry in enumerate(library.entries()):
            row = {
                "entry": entry,
                "record": records.get(entry["level"]),
                "play": Button("ИГРАТЬ", w=130, h=50, style="primary", action=lambda e=entry: self.on_play(e),
                               delay=0.1 + i * 0.05),
                "map": Button("КАРТА", w=110, h=50, action=lambda e=entry: self.on_map(e), delay=0.12 + i * 0.05),
                "delete": Button("", w=46, h=46, style="round", icon="trash", color=RED, sub="-",
                                 action=lambda e=entry: self.ask_delete(e), delay=0.14 + i * 0.05),
            }
            self.rows.append(row)
        self.index = max(0, min(self.index, len(self.rows) - 1))

    def ask_delete(self, entry):
        self.confirm = entry
        self.confirm_time = self.time

    def cancel_delete(self):
        self.confirm = None

    def delete_confirmed(self):
        if self.confirm is not None:
            library.delete(self.confirm)
            sounds.play("delete")
        self.confirm = None
        self.reload()

    # --- геометрия ---

    def list_box(self):
        w = self.window.width
        h = self.window.height
        return w / 2 - LIST_W / 2, 64, LIST_W, h - 64 - 140

    def row_rect(self, i):
        l, b, w, h = self.list_box()
        top = b + h
        y = top - i * (ROW_H + ROW_GAP) + self.scroll
        return l, y - ROW_H, w, ROW_H

    def max_scroll(self):
        l, b, w, h = self.list_box()
        total = len(self.rows) * (ROW_H + ROW_GAP) - ROW_GAP
        return max(0.0, total - h)

    def visible(self, i):
        l, b, w, h = self.list_box()
        rl, rb, rw, rh = self.row_rect(i)
        return rb + rh > b and rb < b + h

    def place(self):
        w = self.window.width
        h = self.window.height
        self.back.x, self.back.y = 48, h - 48
        self.tracks.x, self.tracks.y = w / 2, h / 2 - 90
        self.yes.x, self.yes.y = w / 2 - 100, h / 2 - 60
        self.no.x, self.no.y = w / 2 + 100, h / 2 - 60
        buttons = [self.back]
        if self.confirm is not None:
            buttons = [self.yes, self.no]
        elif not self.rows:
            if self.on_tracks:
                buttons.append(self.tracks)
        else:
            l, b, lw, lh = self.list_box()
            for i, row in enumerate(self.rows):
                rl, rb, rw, rh = self.row_rect(i)
                cy = rb + rh / 2
                row["delete"].x, row["delete"].y = rl + rw - 40, cy
                row["map"].x, row["map"].y = rl + rw - 40 - 46 - 70, cy
                row["play"].x, row["play"].y = rl + rw - 40 - 46 - 140 - 76, cy
                inside = b + 10 < cy < b + lh - 10
                for key in ("play", "map", "delete"):
                    row[key].enabled = inside
                    if inside:
                        buttons.append(row[key])
        if [id(x) for x in buttons] != [id(x) for x in self.menu.buttons]:
            self.menu.buttons = buttons
            self.menu.index = min(self.menu.index, len(buttons) - 1)
            self.menu.refresh()

    # --- цикл ---

    def on_show_view(self):
        theme.clear_palette()
        self.time = 0.0
        self.reload()

    def on_update(self, delta_time):
        self.time += delta_time
        self.scroll_target = max(0.0, min(self.max_scroll(), self.scroll_target))
        self.scroll = fx.approach(self.scroll, self.scroll_target, delta_time, 14)
        self.place()
        self.menu.update(delta_time)

    def follow(self):
        """Прокрутка так, чтобы выбранный уровень был виден."""
        l, b, w, h = self.list_box()
        top = self.index * (ROW_H + ROW_GAP)
        if top < self.scroll_target:
            self.scroll_target = top
        elif top + ROW_H > self.scroll_target + h:
            self.scroll_target = top + ROW_H - h

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        self.scroll_target -= scroll_y * 60

    def on_mouse_motion(self, x, y, dx, dy):
        self.menu.on_mouse_motion(x, y)
        if self.confirm is None:
            for i in range(len(self.rows)):
                rl, rb, rw, rh = self.row_rect(i)
                if self.visible(i) and rl <= x <= rl + rw and rb <= y <= rb + rh:
                    self.index = i

    def on_mouse_press(self, x, y, button, modifiers):
        self.menu.on_mouse_press(x, y)

    def on_key_press(self, key, modifiers):
        if self.confirm is not None:
            if key in (arcade.key.ESCAPE, arcade.key.N):
                self.cancel_delete()
            elif key in (arcade.key.ENTER, arcade.key.Y):
                self.delete_confirmed()
            else:
                self.menu.on_key_press(key)
            return
        if key == arcade.key.ESCAPE:
            self.on_back()
        elif not self.rows:
            if key in (arcade.key.ENTER, arcade.key.SPACE) and self.on_tracks:
                self.on_tracks()
        elif key in (arcade.key.UP, arcade.key.DOWN):
            self.index = max(0, min(len(self.rows) - 1, self.index + (1 if key == arcade.key.DOWN else -1)))
            self.follow()
            sounds.play("tick", 0.6)
        elif key in (arcade.key.ENTER, arcade.key.SPACE):
            self.on_play(self.rows[self.index]["entry"])
        elif key == arcade.key.M:
            self.on_map(self.rows[self.index]["entry"])
        elif key in (arcade.key.DELETE, arcade.key.BACKSPACE):
            self.ask_delete(self.rows[self.index]["entry"])

    # --- рисование ---

    def on_draw(self):
        self.clear()
        w = self.window.width
        h = self.window.height
        fx.background.draw(self.time, self.time * 60)
        fx.label("МОИ УРОВНИ", w / 2, h - 52, 36, anchor_x="center", anchor_y="center", stroke=4.5)
        count = len(self.rows)
        sub = "сохранено: " + str(count) if count else "здесь будут уровни, которые ты сохранишь"
        fx.label(sub, w / 2, h - 92, 12, anchor_x="center", anchor_y="center", font=theme.FONT, stroke=2)
        if not self.rows:
            self.draw_empty()
        else:
            self.draw_list()
        self.back.draw(self.time + 1)
        if self.confirm is not None:
            self.draw_confirm()
        else:
            fx.label("↑ ↓ — выбор   Enter — играть   M — карта   Delete — удалить   Esc — назад", w - 20, 22, 10,
                     anchor_x="right", font=theme.FONT, stroke=2)

    def draw_empty(self):
        w = self.window.width
        h = self.window.height
        k = fx.appear(self.time, 0.05)
        fx.glass(w / 2 - 330, h / 2 - 140, 660, 260, 26)
        form_view.draw_form("cube", w / 2, h / 2 + 70, 58)
        fx.label("Сохранённых уровней пока нет", w / 2, h / 2 + 10, 20, anchor_x="center", anchor_y="center",
                 alpha=255 * k)
        fx.label("Сгенерируй уровень из своего трека и нажми «Сохранить» — он появится здесь",
                 w / 2, h / 2 - 26, 12, anchor_x="center", anchor_y="center", font=theme.FONT, stroke=2,
                 alpha=255 * k)
        if self.on_tracks:
            self.tracks.draw(self.time)

    def draw_list(self):
        l, b, lw, lh = self.list_box()
        ctx = self.window.ctx
        ratio = self.window.get_pixel_ratio()
        ctx.scissor = (int((l - 20) * ratio), int(b * ratio), int((lw + 40) * ratio), int(lh * ratio))
        for i, row in enumerate(self.rows):
            if self.visible(i):
                self.draw_row(i, row)
        ctx.scissor = None
        if self.max_scroll() > 0:
            track_h = lh
            bar_h = max(40, track_h * lh / (lh + self.max_scroll()))
            y = b + (track_h - bar_h) * (1 - self.scroll / self.max_scroll())
            fx.rounded(l + lw + 14, b, 6, track_h, 3, (0, 0, 0, 80))
            fx.rounded(l + lw + 14, y, 6, bar_h, 3, (255, 255, 255, 200))

    def draw_row(self, i, row):
        entry = row["entry"]
        l, b, w, h = self.row_rect(i)
        k = fx.appear(self.time, 0.05 + i * 0.05)
        if k <= 0:
            return
        l += 40 * (1 - k)
        selected = i == self.index
        fx.rounded(l, b, w, h, 18, (0, 0, 0, 120 if selected else 90))
        if selected:
            fx.rounded_outline(l, b, w, h, 18, (255, 255, 255, 220), 2.5)
        color = level_color(entry)
        chunky(l + 16, b + 14, 64, 64, 14, color, 255 * k)
        form_view.draw_form("cube", l + 48, b + 46, 34)
        title = entry.get("title") or "Без названия"
        room = row["play"].x - row["play"].w / 2 - (l + 100) - 16
        if fx.label_width(title, 18) > room:
            while len(title) > 4 and fx.label_width(title + "...", 18) > room:
                title = title[:-1]
            title = title.rstrip() + "..."
        fx.label(title, l + 100, b + 58, 18, anchor_y="center", alpha=255 * k)
        info = "   ".join([library.difficulty_name(entry), str(round(entry.get("bpm", 0))) + " BPM",
                           format_time(entry.get("duration", 0)), "вариант " + str(entry.get("seed", 1))])
        fx.label(info, l + 100, b + 32, 11, color=(235, 235, 245), anchor_y="center", font=theme.FONT, stroke=2,
                 alpha=255 * k)
        when = entry.get("saved_at", "")
        if len(when) >= 16:
            when = when[8:10] + "." + when[5:7] + " " + when[11:16]
        rec = row["record"]
        bar = 110
        fx.rounded(l + 100, b + 9, bar, 8, 4, (0, 0, 0, 130))
        if rec["best"] > 0:
            fx.rounded(l + 100, b + 9, max(8, bar * rec["best"] / 100), 8, 4,
                       (110, 230, 40) if rec["best"] < 100 else (255, 210, 40))
        note = str(rec["best"]) + "%   попыток " + str(rec["attempts"])
        note_color = (200, 200, 215)
        if library.track_of(entry) is None:
            note += "   ·   трек не найден, будет без музыки"
            note_color = (255, 200, 90)
        else:
            note += "   ·   сохранён " + when
        fx.label(note, l + 100 + bar + 10, b + 13, 9, color=note_color, anchor_y="center", font=theme.FONT, stroke=2,
                 alpha=255 * k)
        for key in ("play", "map", "delete"):
            row[key].draw(self.time)

    def draw_confirm(self):
        w = self.window.width
        h = self.window.height
        k = fx.appear(self.time, self.confirm_time, 0.25)
        fx.overlay(int(230 * k))
        cw = 520
        ch = 230
        fx.rounded(w / 2 - cw / 2 - 3, h / 2 - ch / 2 - 3, cw + 6, ch + 6, 27, (0, 0, 0, 255))
        fx.rounded(w / 2 - cw / 2, h / 2 - ch / 2, cw, ch, 24, theme.darker(theme.scene_color(), 0.35))
        fx.label("Удалить уровень?", w / 2, h / 2 + 62, 24, anchor_x="center", anchor_y="center")
        title = self.confirm.get("title") or ""
        fx.label(title[:40], w / 2, h / 2 + 24, 13, anchor_x="center", anchor_y="center", font=theme.FONT,
                 stroke=2, color=(255, 215, 120))
        fx.label("Вернуть его не получится", w / 2, h / 2 - 4, 11, anchor_x="center", anchor_y="center",
                 font=theme.FONT, stroke=2, color=(220, 220, 230))
        self.yes.draw(self.time + 1)
        self.no.draw(self.time + 1)
