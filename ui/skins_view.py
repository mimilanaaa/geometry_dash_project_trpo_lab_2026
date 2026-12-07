"""Экран скинов: выбор лица и узора кубика и двух цветов игрока.

Магазина пока нет: закрытые скины открываются за попытки и пройденные уровни.
"""

import math
import arcade
from PIL import Image, ImageDraw
from ui import theme
from ui import fx
from ui import art
from ui import skins
from ui import form_view
from ui import sounds
from ui.widgets import Button, Menu, chunky, GREEN

PER_PAGE = 16
COLUMNS = 8
CELL = 76
GAP = 20
SWATCH = 34
SWATCH_GAP = 7


class SkinsView(arcade.View):
    def __init__(self, on_back):
        super().__init__()
        self.on_back = on_back
        self.time = 0.0
        self.form = "cube"
        # у каждой формы свой список скинов и своя позиция выбора
        self.indices = {f: skins.ids(f).index(skins.current(f)[0]) for f in skins.FORMS}
        self.index = self.indices["cube"]
        self.page = self.index // PER_PAGE
        self.hover = -1
        self.message = ""
        self.message_time = -10.0
        self.back = Button("", w=56, h=56, style="round", action=on_back, icon="back", sub="-")
        self.prev = Button("", w=50, h=50, style="round", action=lambda: self.turn(-1), icon="back", sub="-")
        self.next = Button("", w=50, h=50, style="round", action=lambda: self.turn(1), icon="next", sub="-")
        self.menu = Menu([self.back, self.prev, self.next])

    def list(self):
        return skins.items(self.form)

    def set_form(self, form):
        self.indices[self.form] = self.index
        self.form = form
        self.index = self.indices.get(form, 0)
        self.page = self.index // PER_PAGE
        self.hover = -1
        sounds.play("tick")

    def pages(self):
        return (len(self.list()) + PER_PAGE - 1) // PER_PAGE

    def turn(self, step):
        self.page = (self.page + step) % self.pages()

    def on_show_view(self):
        theme.clear_palette()
        self.time = 0.0
        self.layout()

    def on_resize(self, width, height):
        self.layout()

    def layout(self):
        w = self.window.width
        h = self.window.height
        self.back.x, self.back.y = 48, h - 48
        gl, gb, gw, gh = self.grid_rect()
        self.prev.x, self.prev.y = gl - 44, gb + gh / 2
        self.next.x, self.next.y = gl + gw + 44, gb + gh / 2

    # --- геометрия ---

    def grid_rect(self):
        w = self.window.width
        gw = COLUMNS * CELL + (COLUMNS - 1) * GAP + 40
        gh = 2 * CELL + GAP + 40
        return (w - gw) / 2, 206, gw, gh

    def cell_center(self, slot):
        gl, gb, gw, gh = self.grid_rect()
        col = slot % COLUMNS
        row = slot // COLUMNS
        x = gl + 20 + CELL / 2 + col * (CELL + GAP)
        y = gb + gh - 20 - CELL / 2 - row * (CELL + GAP)
        return x, y

    def tab_center(self, i):
        return self.window.width / 2 + (i - 2) * 76, self.window.height - 236

    def swatch_center(self, row, i):
        w = self.window.width
        total = len(skins.COLORS) * (SWATCH + SWATCH_GAP) - SWATCH_GAP
        x = (w - total) / 2 + 40 + SWATCH / 2 + i * (SWATCH + SWATCH_GAP)
        return x, 140 - row * 48

    def slot_skin(self, slot):
        i = self.page * PER_PAGE + slot
        return i if i < len(self.list()) else -1

    # --- обновление и ввод ---

    def on_update(self, delta_time):
        self.time += delta_time
        self.menu.update(delta_time)
        self.prev.enabled = self.next.enabled = self.pages() > 1

    def hit_slot(self, x, y):
        for slot in range(PER_PAGE):
            if self.slot_skin(slot) < 0:
                continue
            cx, cy = self.cell_center(slot)
            if abs(x - cx) <= CELL / 2 and abs(y - cy) <= CELL / 2:
                return slot
        return -1

    def on_mouse_motion(self, x, y, dx, dy):
        self.menu.on_mouse_motion(x, y)
        self.hover = self.hit_slot(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.menu.on_mouse_press(x, y):
            return
        slot = self.hit_slot(x, y)
        if slot >= 0:
            self.pick(self.slot_skin(slot))
            return
        for i, form in enumerate(theme.FORM_ORDER):
            tx, ty = self.tab_center(i)
            if math.hypot(x - tx, y - ty) <= 30:
                if form != self.form:
                    self.set_form(form)
                return
        for row in range(2):
            for i in range(len(skins.COLORS)):
                sx, sy = self.swatch_center(row, i)
                if abs(x - sx) <= SWATCH / 2 + 2 and abs(y - sy) <= SWATCH / 2 + 2:
                    if row == 0:
                        skins.choose(color1=i)
                    else:
                        skins.choose(color2=i)
                    sounds.play("select")
                    return

    def pick(self, i):
        self.index = i
        skin_id = self.list()[i][0]
        if skins.is_open(skin_id):
            skins.choose(skin_id=skin_id, form=self.form)
            self.message = ""
            sounds.play("select")
        else:
            self.message = skins.lock_text(skin_id)
            self.message_time = self.time
            sounds.play("back")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.on_back()
        elif key in (arcade.key.LEFT, arcade.key.RIGHT, arcade.key.UP, arcade.key.DOWN):
            step = {arcade.key.LEFT: -1, arcade.key.RIGHT: 1, arcade.key.UP: -COLUMNS, arcade.key.DOWN: COLUMNS}[key]
            self.index = (self.index + step) % len(self.list())
            self.page = self.index // PER_PAGE
            sounds.play("tick", 0.6)
        elif key in (arcade.key.ENTER, arcade.key.SPACE):
            self.pick(self.index)
        elif key == arcade.key.TAB:
            i = theme.FORM_ORDER.index(self.form)
            self.set_form(theme.FORM_ORDER[(i + 1) % len(theme.FORM_ORDER)])

    # --- рисование ---

    def on_draw(self):
        self.clear()
        w = self.window.width
        h = self.window.height
        fx.background.draw(self.time, self.time * 60)
        fx.label("СКИНЫ", w / 2, h - 52, 38, anchor_x="center", anchor_y="center", stroke=4.5)
        self.draw_preview()
        self.draw_tabs()
        self.draw_grid()
        self.draw_colors()
        self.menu.draw(self.time + 1)
        st = skins.stats()
        fx.label("Попыток: " + str(st.get("attempts", 0)) + "     Пройдено уровней: " + str(st.get("completed", 0)),
                 w / 2, 26, 11, anchor_x="center", font=theme.FONT, stroke=2)
        fx.label("Esc — назад   Tab — форма", w - 20, 26, 10, anchor_x="right", font=theme.FONT, stroke=2)

    def draw_preview(self):
        w = self.window.width
        h = self.window.height
        skin_id, c1, c2 = skins.current(self.form)
        info = self.list()[self.index]
        shown = info[0] if skins.is_open(info[0]) else skin_id
        cy = h - 140
        bob = math.sin(self.time * 2) * 3
        size = 96 if self.form != "wave" else 80
        form_view.draw_form(self.form, w / 2, cy + bob, size, skin_id=shown)
        name = info[1]
        fx.label(name, w / 2 + 120, cy + 14, 22, anchor_y="center")
        if skins.is_open(info[0]):
            state = "выбран" if info[0] == skin_id else "нажми, чтобы выбрать"
            fx.label(state, w / 2 + 120, cy - 16, 11, color=(160, 255, 110), anchor_y="center", font=theme.FONT,
                     stroke=2)
        else:
            fx.label(skins.lock_text(info[0]), w / 2 + 120, cy - 16, 11, color=(255, 210, 90), anchor_y="center",
                     font=theme.FONT, stroke=2)

    def draw_tabs(self):
        for i, form in enumerate(theme.FORM_ORDER):
            x, y = self.tab_center(i)
            active = form == self.form
            color = GREEN if active else (130, 130, 150)
            chunky(x - 27, y - 27, 54, 54, 27, color)
            form_view.draw_form(form, x, y, 28 if form != "wave" else 24)
        x0 = self.window.width / 2 - 330
        y = self.tab_center(0)[1] - 40
        arcade.draw_lrbt_rectangle_filled(x0, x0 + 660, y, y + 2, (255, 255, 255, 120))
        opened = sum(1 for i in self.list() if skins.is_open(i[0]))
        fx.label("открыто " + str(opened) + " из " + str(len(self.list())), x0 + 660, y + 12, 11,
                 anchor_x="right", font=theme.FONT, stroke=2)
        fx.label(theme.FORM_NAMES[self.form].upper(), x0, y + 12, 13)

    def static_texture(self):
        """Неподвижная часть экрана (подложка сетки, клетки, ряды цветов) одной картинкой —
        вместо сотни отдельных команд рисования в каждом кадре."""
        w = self.window.width
        h = self.window.height
        key = ("skins_static", w, h)

        def make():
            s = 2
            img = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
            d = ImageDraw.Draw(img, "RGBA")

            def box(l, b, bw, bh):
                return [l * s, (h - b - bh) * s, (l + bw) * s, (h - b) * s]

            gl, gb, gw, gh = self.grid_rect()
            d.rounded_rectangle(box(gl, gb, gw, gh), 22 * s, fill=(0, 0, 0, 90))
            for slot in range(PER_PAGE):
                x, y = self.cell_center(slot)
                d.rounded_rectangle(box(x - CELL / 2, y - CELL / 2, CELL, CELL), 10 * s, fill=(0, 0, 0, 70))
            for row in range(2):
                for i, c in enumerate(skins.COLORS):
                    x, y = self.swatch_center(row, i)
                    d.rounded_rectangle(box(x - SWATCH / 2 - 2, y - SWATCH / 2 - 2, SWATCH + 4, SWATCH + 4), 8 * s,
                                        fill=(0, 0, 0, 255))
                    d.rounded_rectangle(box(x - SWATCH / 2, y - SWATCH / 2, SWATCH, SWATCH), 7 * s,
                                        fill=tuple(c) + (255,))
            return fx.make_texture(img, key)

        return fx.textures.get(key, make)

    def draw_grid(self):
        gl, gb, gw, gh = self.grid_rect()
        arcade.draw_texture_rect(self.static_texture(), arcade.LBWH(0, 0, self.window.width, self.window.height))
        skin_id, c1, c2 = skins.current(self.form)
        items = self.list()
        grow = 1.15 if self.form in ("ship", "ufo") else 1.0
        for slot in range(PER_PAGE):
            i = self.slot_skin(slot)
            if i < 0:
                continue
            x, y = self.cell_center(slot)
            sid = items[i][0]
            opened = skins.is_open(sid)
            hv = 1.0 if slot == self.hover else 0.0
            s = min(CELL - 4, (CELL - 14 + 6 * hv) * grow)
            tex = skins.form_texture(self.form, sid, c1, c2)
            arcade.draw_texture_rect(tex, arcade.LBWH(x - s / 2, y - s / 2, s, s), alpha=255 if opened else 80)
            if not opened:
                k = 36
                arcade.draw_texture_rect(art.lock(), arcade.LBWH(x - k / 2, y - k / 2, k, k))
            if sid == skin_id:
                self.brackets(x, y, CELL + 8, (255, 255, 255))
            elif i == self.index:
                self.brackets(x, y, CELL + 8, (255, 210, 90))
        if self.pages() > 1:
            for p in range(self.pages()):
                cx = gl + gw / 2 + (p - (self.pages() - 1) / 2) * 26
                r = 7
                fx.rounded(cx - r, gb - 22 - r, r * 2, r * 2, r, (0, 0, 0, 255))
                fx.rounded(cx - r + 2, gb - 22 - r + 2, r * 2 - 4, r * 2 - 4, r - 2,
                           (0, 230, 255) if p == self.page else (160, 160, 175))

    def brackets(self, x, y, size, color):
        h = size / 2
        k = 16
        t = 4
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx = x + sx * h
                cy = y + sy * h
                arcade.draw_lrbt_rectangle_filled(min(cx, cx - sx * k), max(cx, cx - sx * k), cy - t / 2, cy + t / 2,
                                                  color)
                arcade.draw_lrbt_rectangle_filled(cx - t / 2, cx + t / 2, min(cy, cy - sy * k), max(cy, cy - sy * k),
                                                  color)

    def draw_colors(self):
        v = skins.settings.values
        chosen = (v.get("color1", 0), v.get("color2", 1))
        for row in range(2):
            x0, y = self.swatch_center(row, 0)
            fx.label("ЦВЕТ " + str(row + 1), x0 - SWATCH / 2 - 14, y, 12, anchor_x="right", anchor_y="center",
                     font=theme.FONT, stroke=2)
            i = chosen[row] % len(skins.COLORS)
            x, y = self.swatch_center(row, i)
            s = SWATCH + 6
            fx.rounded(x - s / 2 - 2, y - s / 2 - 2, s + 4, s + 4, 8, (0, 0, 0, 255))
            fx.rounded(x - s / 2, y - s / 2, s, s, 7, skins.COLORS[i])
            fx.rounded_outline(x - s / 2 - 5, y - s / 2 - 5, s + 10, s + 10, 10, (255, 255, 255), 3)
