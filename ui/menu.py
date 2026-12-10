import math
import arcade
from core.blocks import UPSIDE, form_of
from ui import theme
from ui import settings
from ui import fx
from ui import sounds
from ui import form_view
from ui.widgets import header, hint, chip, chip_width

PRACTICE_Y = 112
ORDER_SHOWN = 6     # сколько блоков показывать в полоске порядка, дальше — «ещё N»
BLOCK_NAMES = {UPSIDE: "КУБ НА ПОТОЛКЕ"}


class FormSelectView(arcade.View):
    def __init__(self, on_choose, on_back=None, selected="cube", practice=None, on_practice=None,
                 level_forms=None, order=None):
        super().__init__()
        self.on_choose = on_choose
        self.on_back = on_back
        # practice: None — переключателя нет (выбор формы из главного меню),
        # иначе включён ли режим практики; on_practice узнаёт о каждом переключении
        self.practice = practice
        self.on_practice = on_practice
        self.forms = theme.FORM_ORDER
        # level_forms: формы, для которых в уровне есть свой блок (core/blocks.py);
        # None — выбор формы без уровня, из главного меню
        self.level_forms = level_forms
        # order(form) — виды блоков в том порядке, в каком их пройдёт игрок, начав этой формой
        self.order = order
        self.orders = {}
        self.index = self.forms.index(selected) if selected in self.forms else 0
        if not self.is_open(self.forms[self.index]):
            self.index = next((i for i, f in enumerate(self.forms) if self.is_open(f)), 0)
        self.hover = [0.0] * len(self.forms)
        self.hot = -1
        self.message = ""
        self.message_time = 0.0
        self.time = 0.0
        self.mouse = (0, 0)

    def on_show_view(self):
        theme.clear_palette()
        self.time = 0.0

    def card_rect(self, i):
        w = self.window.width
        card_w = 176
        gap = 22
        total = len(self.forms) * card_w + (len(self.forms) - 1) * gap
        left = (w - total) / 2 + i * (card_w + gap)
        bottom = self.window.height / 2 - 200
        return left, bottom, card_w, 220

    def is_open(self, form):
        return form in theme.AVAILABLE_FORMS and not self.no_block(form)

    def no_block(self, form):
        """Форма есть в игре, но в этом уровне нет её блока — начать с неё нельзя."""
        return self.level_forms is not None and form not in self.level_forms

    def on_update(self, delta_time):
        self.time += delta_time
        for i in range(len(self.forms)):
            target = 1.0 if i == self.index or i == self.hot else 0.0
            self.hover[i] = fx.approach(self.hover[i], target, delta_time, 12)

    def draw_preview(self):
        t = theme.get_theme()
        form = self.forms[self.index]
        cx = self.window.width / 2
        cy = self.window.height / 2 + 140
        color = theme.get_form_color(form) if self.is_open(form) else t["locked"]
        bob = math.sin(self.time * 2.4) * 8
        if t["fx"]:
            fx.glow_circle(cx, cy + bob, 70, color, 60 + 30 * fx.pulse(self.time), 40)
        form_view.draw_form(form, cx, cy + bob, 110, -self.time * 60 if form in ("cube", "ball") else 0, color)
        fx.title(theme.FORM_NAMES[form].upper(), cx + 170, cy + 10, t["text"], 30, color, anchor_x="left")
        if self.is_open(form):
            state = theme.FORM_CONTROLS.get(form, "Доступна")
        elif self.no_block(form):
            state = "В этом уровне нет блока этой формы"
        else:
            state = "В следующей версии"
        fx.text(state, cx + 172, cy - 20, t["good"] if self.is_open(form) else t["text_soft"], 13, theme.FONT,
                bold=True)

    def on_draw(self):
        self.clear()
        t = theme.get_theme()
        fx.background.draw(self.time, (self.mouse[0] - self.window.width / 2) * 0.6, 40)
        if self.level_forms is None:
            subtitle = "С этой формы начнётся уровень, дальше её меняют порталы"
        else:
            subtitle = "Уровень начнётся с блока этой формы, дальше её меняют порталы"
        header(self, "ВЫБОР ФОРМЫ", subtitle, self.time)
        self.draw_preview()
        self.draw_order()
        for i, form in enumerate(self.forms):
            k = fx.appear(self.time, 0.1 + i * 0.06)
            if k <= 0:
                continue
            l, b, w, h = self.card_rect(i)
            hv = self.hover[i]
            b += 10 * hv - 40 * (1 - k)
            opened = self.is_open(form)
            color = theme.get_form_color(form) if opened else t["locked"]
            selected = i == self.index
            if t["fx"]:
                fx.glow(l, b, w, h, 22, color, int(70 * hv * (1 if opened else 0.4)), 22)
            fx.glass(l, b, w, h, 22, border=fx.with_alpha(color, 120 + 135 * hv) if t["fx"] else
                     (t["accent"] if selected else t["line"]))
            cx = l + w / 2
            angle = -self.time * 120 * hv if opened and form in ("cube", "ball") else 0
            form_view.draw_form(form, cx, b + 130, 60 + 8 * hv, angle, color)
            fx.text(theme.FORM_NAMES[form].upper(), cx, b + 58, t["text"] if opened else t["text_soft"], 16,
                    theme.FONT_TITLE, anchor_x="center")
            if opened:
                fx.text("ENTER — играть" if selected else "", cx, b + 30, t["text_soft"], 10, theme.FONT,
                        bold=True, anchor_x="center")
            else:
                label = "НЕТ БЛОКА" if self.no_block(form) else "СКОРО"
                chip(cx - chip_width(label) / 2, b + 32, label, t["text_soft"])
                self.draw_lock(l + w - 30, b + h - 30)
        if self.practice is not None:
            l, _, _, _ = self.practice_rect()
            chip(l, PRACTICE_Y, self.practice_label(), t["accent2"], self.practice)
        if self.message and self.time - self.message_time < 2.2:
            a = 255 * min(1, 2.2 - (self.time - self.message_time))
            fx.text(self.message, self.window.width / 2, 60, fx.with_alpha(t["accent2"], a), 15, theme.FONT,
                    bold=True, anchor_x="center")
        if self.practice is None:
            hint(self, "← → — выбор   Enter — подтвердить   Esc — назад")
        else:
            hint(self, "← → — выбор   P — практика   Enter — подтвердить   Esc — назад")

    # --- порядок блоков ---

    def block_order(self, form):
        if form not in self.orders:
            self.orders[form] = self.order(form)
        return self.orders[form]

    def draw_order(self):
        """Полоска блоков уровня: с какого начнётся забег выбранной формой и что пойдёт дальше."""
        form = self.forms[self.index]
        if self.order is None or not self.is_open(form):
            return
        kinds = self.block_order(form)
        if not kinds:
            return
        t = theme.get_theme()
        items = [(BLOCK_NAMES.get(k, theme.FORM_NAMES.get(k, k).upper()), theme.get_form_color(form_of(k)))
                 for k in kinds[:ORDER_SHOWN]]
        if len(kinds) > ORDER_SHOWN:
            items.append(("ЕЩЁ " + str(len(kinds) - ORDER_SHOWN), None))
        caption = "БЛОКИ:"
        gap = 26
        caption_w = fx.measure(caption, 11, theme.FONT, True) + 12
        total = caption_w + sum(chip_width(label) for label, _ in items) + gap * (len(items) - 1)
        x = self.window.width / 2 - total / 2
        y = self.window.height / 2 + 52
        fx.text(caption, x, y, t["text_soft"], 11, theme.FONT, bold=True, anchor_y="center")
        x += caption_w
        for i, (label, color) in enumerate(items):
            chip(x, y, label, color or t["text_soft"], color is not None)
            x += chip_width(label)
            if i < len(items) - 1:
                ax = x + gap / 2
                arcade.draw_polygon_filled([(ax - 4, y - 6), (ax - 4, y + 6), (ax + 5, y)], t["text"])
                x += gap

    # --- режим практики ---

    def practice_label(self):
        return "P — ПРАКТИКА: " + ("ВКЛ" if self.practice else "ВЫКЛ")

    def practice_rect(self):
        w = chip_width(self.practice_label())
        return self.window.width / 2 - w / 2, PRACTICE_Y - 14, w, 28

    def toggle_practice(self):
        self.practice = not self.practice
        sounds.play("tick")
        if self.on_practice:
            self.on_practice(self.practice)
        if self.practice:
            self.message = "Практика: Z ставит точку, после смерти забег идёт с неё. Рекорд не засчитывается"
        else:
            self.message = "Практика выключена"
        self.message_time = self.time

    def draw_lock(self, x, y):
        t = theme.get_theme()
        c = t["text_soft"]
        arcade.draw_arc_outline(x, y + 4, 14, 16, c, 0, 180, 3)
        fx.rounded(x - 9, y - 9, 18, 14, 3, c)

    def choose(self):
        form = self.forms[self.index]
        if self.is_open(form):
            sounds.play("select")
            self.on_choose(form)
        else:
            sounds.play("back")
            if self.no_block(form):
                self.message = "В этом уровне нет блока для формы «" + theme.FORM_NAMES[form] + "» — выберите другую"
            else:
                self.message = theme.FORM_NAMES[form] + " появится в следующей версии"
            self.message_time = self.time

    def on_key_press(self, key, modifiers):
        if key == arcade.key.LEFT:
            self.index = (self.index - 1) % len(self.forms)
            sounds.play("tick", 0.6)
        elif key == arcade.key.RIGHT:
            self.index = (self.index + 1) % len(self.forms)
            sounds.play("tick", 0.6)
        elif key in (arcade.key.ENTER, arcade.key.SPACE):
            self.choose()
        elif key == arcade.key.P and self.practice is not None:
            self.toggle_practice()
        elif key == arcade.key.T:
            theme.toggle_theme()
            settings.save()
        elif key == arcade.key.ESCAPE and self.on_back:
            self.on_back()

    def hit(self, x, y):
        for i in range(len(self.forms)):
            l, b, w, h = self.card_rect(i)
            if l <= x <= l + w and b <= y <= b + h:
                return i
        return -1

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = (x, y)
        self.hot = self.hit(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.practice is not None:
            l, b, w, h = self.practice_rect()
            if l <= x <= l + w and b <= y <= b + h:
                self.toggle_practice()
                return
        i = self.hit(x, y)
        if i < 0:
            return
        if i == self.index:
            self.choose()
        else:
            self.index = i
            sounds.play("tick")
