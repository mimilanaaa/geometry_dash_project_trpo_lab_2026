"""Экран «Как играть»: цель, формы и объекты уровня."""

from ui import theme
from ui import fx
from ui import form_view
from ui import object_view
from ui.help import InfoView

# что делает каждая форма; управление берётся из theme.FORM_CONTROLS
FORM_TIPS = {
    "cube": "Прыгает через шипы и встаёт на блоки",
    "ship": "Летит: держишь — вверх, отпускаешь — вниз",
    "ball": "Катится и перескакивает с пола на потолок",
    "wave": "Летит зигзагом, блоков касаться нельзя",
    "ufo": "Подлетает в воздухе на каждое нажатие",
}

# уровень делится на блоки форм (core/blocks.py) и переставляется под выбранную форму
FORMS_NOTE = "Забег начнётся с блока выбранной формы"

# объекты уровня: вид, название, подсказка
OBJECTS = [
    ("spike", "Шип", "Касаться нельзя"),
    ("block", "Блок", "Можно стоять сверху, врезаться сбоку нельзя"),
    ("orb", "Орб", "Нажми, пока касаешься его, — прыжок в воздухе"),
    ("pad", "Батут", "Подбрасывает сам, нажимать не нужно"),
    ("portal", "Портал формы", "Меняет фигуру на форму, нарисованную внутри"),
    ("gravity", "Порталы гравитации", "Жёлтый — вверх ногами, голубой — обратно"),
]

ICON = 34
ROW_FORMS = 70
ROW_OBJECTS = 58


class HowToPlayView(InfoView):
    title = "КАК ИГРАТЬ"
    subtitle = "Дойди до конца уровня — препятствия стоят в ритм твоей музыки"

    def draw_icon(self, kind, x, y):
        if kind == "portal":
            object_view.draw_portal(x, y - 21, 18, "ship")
        elif kind == "gravity":
            object_view.draw_portal(x - 11, y - 19, 16, kind="gravity_flip")
            object_view.draw_portal(x + 11, y - 19, 16, kind="gravity_normal")
        else:
            object_view.draw_object(kind, x, y - ICON / 2, ICON)

    def draw_content(self):
        t = theme.get_theme()
        left, right = self.panels()

        k = self.draw_panel(left, "ФОРМЫ", 0.1)
        if k > 0:
            l, b, w, h = left
            y = b + h - 100
            for form in theme.FORM_ORDER:
                color = theme.get_form_color(form)
                if t["fx"]:
                    fx.glow_circle(l + 52, y, ICON / 2, color, 40, 14)
                form_view.draw_form(form, l + 52, y, ICON, 0, color)
                name = theme.FORM_NAMES[form]
                fx.text(name, l + 90, y + 4, fx.with_alpha(t["text"], 255 * k), 15, theme.FONT_TITLE)
                fx.text(theme.FORM_CONTROLS.get(form, ""), l + 100 + fx.measure(name, 15, theme.FONT_TITLE), y + 5,
                        fx.with_alpha(color, 255 * k), 12, theme.FONT, bold=True)
                fx.text(FORM_TIPS.get(form, ""), l + 90, y - 18, fx.with_alpha(t["text_soft"], 255 * k), 12,
                        theme.FONT, bold=True)
                y -= ROW_FORMS
            fx.text(FORMS_NOTE, l + 28, b + 24, fx.with_alpha(t["text"], 255 * k), 13, theme.FONT, bold=True)

        k = self.draw_panel(right, "ОБЪЕКТЫ", 0.18)
        if k > 0:
            l, b, w, h = right
            y = b + h - 96
            for kind, name, text in OBJECTS:
                self.draw_icon(kind, l + 52, y)
                fx.text(name, l + 90, y + 4, fx.with_alpha(t["text"], 255 * k), 15, theme.FONT_TITLE)
                fx.text(text, l + 90, y - 16, fx.with_alpha(t["text_soft"], 255 * k), 12, theme.FONT, bold=True)
                y -= ROW_OBJECTS
