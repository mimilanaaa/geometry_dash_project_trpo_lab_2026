"""Справочные экраны, которые открываются из настроек."""

import arcade
from ui import theme
from ui import fx
from ui.screens import BaseView
from ui.widgets import Button, Menu, header, hint, chip, chip_width

# клавиши и что они делают
KEYS = [
    (["ПРОБЕЛ", "↑", "W", "ЛКМ"], "Прыжок или полёт — зависит от формы"),
    (["ESC"], "Пауза в забеге, назад на остальных экранах"),
    (["ENTER"], "Подтвердить выбор"),
    (["←", "→"], "Выбрать форму, изменить настройку"),
    (["1", "2", "3"], "Сложность на экране трека"),
    (["P", "Z", "X"], "Практика: включить, поставить, убрать точку"),
    # короче, чем раньше: с практикой строк семь, и длинная подпись вылезала за панель
    (["T"], "Сменить тему"),
]

# частые проблемы и что с ними делать
PROBLEMS = [
    ("Файл не открывается", "Подходят MP3, WAV, OGG и FLAC длиной от 30 секунд до 10 минут"),
    ("Уровень строится долго", "Анализ ритма занимает время. «Готовый трек» открывается сразу"),
    ("Не слышно музыки", "Проверьте громкость музыки в настройках и что файл трека на месте"),
    ("Игра подтормаживает", "В темах SWISS и NOIR нет свечения, с ними игра идёт быстрее"),
]


class InfoView(BaseView):
    """Экран со справкой: заголовок, панели с текстом и кнопка «Назад»."""

    title = ""
    subtitle = ""

    def __init__(self, on_back):
        super().__init__()
        self.on_back = on_back
        self.back = Button("НАЗАД", w=200, h=52, style="primary", action=on_back, delay=0.3)
        self.menu = Menu([self.back])

    def layout(self):
        self.back.x = self.window.width / 2
        self.back.y = 64

    def panels(self):
        """Две панели рядом: (left, bottom, width, height) для каждой."""
        w = self.window.width
        h = self.window.height
        gap = 32
        pw = (w - 128 - gap) / 2
        b = 116
        ph = h - 148 - b
        return (64, b, pw, ph), (64 + pw + gap, b, pw, ph)

    def draw_panel(self, rect, title, delay):
        """Рисует панель с заголовком и возвращает, насколько она уже появилась (0..1)."""
        t = theme.get_theme()
        l, b, w, h = rect
        k = fx.appear(self.time, delay)
        if k <= 0:
            return 0
        fx.glass(l, b - 20 * (1 - k), w, h, 24)
        fx.text(title, l + 28, b + h - 44, fx.with_alpha(t["accent"], 255 * k), 15, theme.FONT_TITLE)
        return k

    def draw_content(self):
        pass

    def on_draw(self):
        self.clear()
        fx.background.draw(self.time, self.parallax(), 60)
        header(self, self.title, self.subtitle, self.time)
        self.draw_content()
        self.menu.draw(self.time)
        hint(self, "Esc — назад")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.on_back()
        else:
            super().on_key_press(key, modifiers)


class HelpView(InfoView):
    title = "ПОМОЩЬ"
    subtitle = "Клавиши и ответы на частые вопросы"

    def draw_content(self):
        t = theme.get_theme()
        left, right = self.panels()

        k = self.draw_panel(left, "КЛАВИШИ", 0.1)
        if k > 0:
            l, b, w, h = left
            y = b + h - 96
            # текст начинается сразу за самой длинной строкой клавиш
            tx = l + 28 + max(sum(chip_width(key) + 8 for key in keys) for keys, _ in KEYS) + 14
            for keys, text in KEYS:
                x = l + 28
                for key in keys:
                    x += chip(x, y, key, t["accent"], True) + 8
                fx.text(text, tx, y, fx.with_alpha(t["text"], 255 * k), 13, theme.FONT, bold=True,
                        anchor_y="center", width=int(l + w - 24 - tx), multiline=True)
                y -= 56

        k = self.draw_panel(right, "ЕСЛИ ЧТО-ТО НЕ ТАК", 0.18)
        if k > 0:
            l, b, w, h = right
            y = b + h - 94
            for problem, answer in PROBLEMS:
                arcade.draw_circle_filled(l + 34, y + 6, 4, fx.with_alpha(t["accent2"], 255 * k))
                fx.text(problem, l + 50, y, fx.with_alpha(t["text"], 255 * k), 15, theme.FONT_TITLE)
                fx.text(answer, l + 50, y - 12, fx.with_alpha(t["text_soft"], 255 * k), 12, theme.FONT,
                        bold=True, anchor_y="top", width=int(w - 78), multiline=True)
                y -= 84
