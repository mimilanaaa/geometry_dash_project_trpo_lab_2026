import arcade
from ui import theme
from ui import fx
from ui import form_view


class Hud:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.bar_width = width * 0.44
        self.best_percent = 0
        self.shown = 0.0

    def resize(self, width, height):
        self.width = width
        self.height = height
        self.bar_width = width * 0.44

    def draw(self, percent, attempt=1, form="cube", practice=False):
        t = theme.get_theme()
        win = arcade.get_window()
        if win is not None:
            # окно могло развернуться на весь экран
            self.width, self.height = win.width, win.height
            self.bar_width = self.width * 0.44
        percent = max(0, min(100, percent))
        # в практике рекорд не засчитывается: игрок возвращается к контрольным точкам
        if percent > self.best_percent and not practice:
            self.best_percent = percent
        self.shown = percent if percent < self.shown else fx.approach(self.shown, percent, 1 / 60, 20)

        if t["fx"]:
            self.draw_arcade(percent, practice)
            return
        bw = self.bar_width
        l = (self.width - bw) / 2
        top = self.height - 22
        fx.glass(l - 14, top - 38, bw + 28, 38, 19, shadow=False)
        fx.progress_bar(l, top - 25, bw, 12, self.shown / 100, t["accent"], t["accent2"])
        best_x = l + bw * self.best_percent / 100
        if self.best_percent > 0:
            arcade.draw_line(best_x, top - 31, best_x, top - 7, t["good"], 2)
        fx.title(str(int(percent)) + "%", self.width / 2, top - 74, t["text"], 22, t["accent2"],
                 anchor_x="center")

        fx.glass(22, self.height - 82, 186, 60, 16, shadow=False)
        form_view.draw_form(form, 52, self.height - 52, 26)
        fx.text("ПОПЫТКА " + str(attempt), 76, self.height - 46, t["text"], 13, theme.FONT_TITLE)
        fx.text("ЛУЧШЕЕ " + str(int(self.best_percent)) + "%", 76, self.height - 68, t["good"], 11, theme.FONT,
                bold=True)

        if practice:
            fx.text("ПРАКТИКА", self.width - 30, self.height - 52, t["accent2"], 13, theme.FONT_TITLE,
                    anchor_x="right")

    def draw_arcade(self, percent, practice):
        """Полоска прогресса сверху и процент справа от неё, как в Geometry Dash."""
        from ui import skins
        bw = self.width * 0.4
        l = (self.width - bw) / 2
        b = self.height - 34
        fx.progress_bar(l, b, bw, 16, self.shown / 100, skins.current()[1], None)
        if self.best_percent > 0:
            bx = l + bw * self.best_percent / 100
            arcade.draw_lrbt_rectangle_filled(bx - 1.5, bx + 1.5, b - 5, b + 21, (255, 255, 255, 220))
        fx.label(str(int(percent)) + "%", l + bw + 18, b + 8, 20, anchor_y="center")
        if self.best_percent > 0:
            fx.label("рекорд " + str(int(self.best_percent)) + "%", l + bw / 2, b - 16, 10, anchor_x="center",
                     anchor_y="center", font=theme.FONT, stroke=2, color=(235, 235, 245))
        if practice:
            fx.label("ПРАКТИКА", self.width - 24, b + 8, 14, color=(0, 230, 255), anchor_x="right",
                     anchor_y="center")

    def reset(self):
        self.best_percent = 0
        self.shown = 0.0
