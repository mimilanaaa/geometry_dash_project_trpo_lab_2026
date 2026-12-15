"""Musically Geometry — запуск игры.

    python main.py          главное меню → трек → генерация уровня → выбор формы → игра
    python main.py --demo   то же, но со встроенным демо-уровнем без музыки
"""

import sys
import arcade

from core import blocks
from ui import settings
from ui import scale as ui_scale
from ui.hud import Hud
from ui.menu import FormSelectView
from ui.track_screen import TrackLoadView
from ui.screens import MainMenuView, PauseView, CompleteView, SettingsView
from ui.help import HelpView
from ui.how_to_play import HowToPlayView
from ui.level_viewer import LevelViewerView, make_demo_level
from ui.game_view import GameView
from ui.skins_view import SkinsView
from ui import skins
from ui import library
from ui import records
from ui.levels_view import LevelsView

WIDTH = 1280
HEIGHT = 720
TITLE = "Musically Geometry"

class App:
    def __init__(self, demo=False):
        settings.load()
        # окно можно растягивать: экраны сами читают размер окна, а в оконном режиме
        # игра не обязана занимать весь монитор
        self.window = arcade.Window(WIDTH, HEIGHT, TITLE, fullscreen=True, resizable=True)
        self.window.set_minimum_size(960, 540)
        # шрифты и кнопки масштабируются вместе с окном
        ui_scale.update(self.window.width, self.window.height)
        self.window.push_handlers(on_resize=lambda w, h: ui_scale.update(w, h))
        self.demo = demo
        self.track_view = None
        self.track_path = None
        self.track_title = None
        self.level = None
        # уровень забега: те же блоки, но начиная с блока выбранной формы
        self.run_level = None
        # откуда уровень: сложность и вариант генерации нужны, чтобы его сохранить
        self.level_info = {"difficulty": "normal", "seed": 1, "prepared": True}
        self.form = "cube"
        # режим практики: включается на экране выбора формы клавишей P
        self.practice = False
        self.attempt = 1
        self.hud = Hud(WIDTH, HEIGHT)
        self.game = None
        # F11 (на Mac ещё Ctrl+Cmd+F) переключает полный экран на любом экране игры
        self.window.push_handlers(on_key_press=self.global_keys)
        if settings.values.get("fullscreen"):
            settings.set_fullscreen(self.window, True)

    def global_keys(self, key, modifiers):
        mac = key == arcade.key.F and modifiers & arcade.key.MOD_COMMAND and modifiers & arcade.key.MOD_CTRL
        if key == arcade.key.F11 or mac:
            settings.set_fullscreen(self.window, not self.window.fullscreen)
            return True
        return False

    # --- меню ---

    def show_menu(self):
        self.end_attempt()
        self.stop_game()
        self.window.show_view(MainMenuView(self.play, self.show_forms_only, self.show_settings, arcade.exit,
                                           on_map=self.open_map, last_track=self.last_track(),
                                           on_skins=self.show_skins, on_levels=self.show_levels))

    def show_skins(self):
        self.window.show_view(SkinsView(self.show_menu))

    def last_track(self):
        if self.level is None or not self.track_title:
            return None
        return {"name": self.track_title, "bpm": self.level.bpm}

    def open_map(self):
        level = self.level if self.level is not None else make_demo_level()
        self.window.show_view(LevelViewerView(level, self.show_menu))

    def show_settings(self):
        self.window.show_view(SettingsView(self.show_menu, on_help=self.show_help, on_rules=self.show_rules))

    def show_help(self):
        self.window.show_view(HelpView(self.show_settings))

    def show_rules(self):
        self.window.show_view(HowToPlayView(self.show_settings))

    def show_forms_only(self):
        def chosen(form):
            self.form = form
            self.show_menu()
        self.window.show_view(FormSelectView(chosen, self.show_menu, self.form))

    # --- трек и уровень ---

    def play(self):
        if self.demo:
            self.level_ready(make_demo_level(), None)
        else:
            self.show_track()

    def show_track(self):
        if self.track_view is None:
            self.track_view = TrackLoadView(self.track_ready, self.show_menu, on_map=self.show_map)
        self.window.show_view(self.track_view)

    def show_map(self, level):
        self.window.show_view(LevelViewerView(level, self.show_track))

    def track_ready(self, path, result):
        self.level_info = {"difficulty": result.get("difficulty", "normal"), "seed": result.get("seed", 1),
                           "prepared": result.get("prepared", False)}
        self.level_ready(result["level"], path, result["file_name"])

    def level_ready(self, level, track_path, title=None, back=None):
        self.level = level
        self.track_path = track_path
        self.track_title = title
        self.hud.reset()
        # отметка рекорда на полоске прогресса и «новый рекорд» — с учётом прошлых запусков игры
        self.hud.best_percent = records.best(level)
        if back is None:
            back = self.show_menu if self.demo else self.show_track
        # начать можно только с формы, для которой в уровне есть блок
        self.window.show_view(FormSelectView(self.form_chosen, back, self.form, practice=self.practice,
                                             on_practice=self.set_practice,
                                             level_forms=blocks.forms_in_level(level),
                                             order=lambda form: blocks.block_order(level, form)))

    def set_practice(self, value):
        self.practice = value

    # --- сохранённые уровни ---

    def show_levels(self):
        self.stop_game()
        self.window.show_view(LevelsView(self.show_menu, self.play_saved, self.map_saved,
                                         on_tracks=None if self.demo else self.show_track))

    def play_saved(self, entry):
        self.level_info = {"difficulty": entry.get("difficulty", "normal"), "seed": entry.get("seed", 1),
                           "prepared": False}
        self.level_ready(library.load_level(entry), library.track_of(entry), entry.get("title"),
                         back=self.show_levels)

    def map_saved(self, entry):
        self.window.show_view(LevelViewerView(library.load_level(entry), self.show_levels))

    def can_save(self):
        return not self.demo and self.level is not None and not self.level_info.get("prepared")

    def is_saved(self):
        return self.can_save() and library.is_saved(self.level, self.level_info["difficulty"],
                                                    self.level_info["seed"])

    def save_current(self):
        try:
            library.save(self.level, self.track_path, self.level_info["difficulty"], self.level_info["seed"],
                         self.track_title)
            return True
        except OSError:
            return False

    def form_chosen(self, form):
        self.form = form
        self.attempt = 1
        # уровень начинается с блока выбранной формы, остальные блоки идут за ним по кругу;
        # рекорды по-прежнему пишутся на исходный уровень (self.level)
        self.run_level = blocks.arrange(self.level, form)
        self.start_game()

    # --- забег ---

    def start_game(self):
        self.stop_game()
        if not self.practice:
            skins.add_stat("attempts")
        self.recorded = False
        self.game = GameView(self.run_level, self.form, self.track_path, self.attempt, self.hud,
                             on_pause=self.show_pause, on_death=self.restart,
                             on_complete=self.show_complete, practice=self.practice)
        self.window.show_view(self.game)

    def stop_game(self):
        if self.game is not None:
            self.game.stop_music()

    def end_attempt(self, completed=False):
        """Записывает рекорд закончившейся попытки (смерть, перезапуск, выход в меню или финиш)."""
        if self.game is None or getattr(self, "recorded", True):
            return
        if self.practice:
            # забег с контрольными точками — тренировка, в рекорды он не идёт
            self.recorded = True
            return
        self.recorded = True
        records.finish(self.level, self.game.session.percent(), completed)

    def resume(self):
        # громкость могли поменять в настройках из паузы
        self.game.music.set_volume(settings.values.get("music_volume", 80) / 100)
        self.window.show_view(self.game)

    def show_pause_settings(self):
        self.window.show_view(SettingsView(self.show_pause, can_reset=False, game_view=self.game))

    def restart(self):
        # и после проигрыша, и из паузы новая попытка начинается сразу, без промежуточного окна;
        # в практике попытки считает сам забег: каждый возврат к точке — попытка
        self.end_attempt()
        if self.game is not None:
            self.attempt = self.game.attempt
        self.attempt += 1
        self.start_game()

    def show_pause(self):
        self.window.show_view(PauseView(self.game, self.resume, self.restart, self.show_menu,
                                        on_save=self.save_current if self.can_save() else None,
                                        saved=self.is_saved(), on_settings=self.show_pause_settings))

    def show_complete(self):
        name = self.track_title or self.level.name
        if self.practice:
            # пройти уровень с контрольными точками — ещё не пройти: счётчик для скинов не растёт
            name += " — практика"
        else:
            skins.add_stat("completed")
        self.end_attempt(completed=True)
        self.window.show_view(CompleteView(name, self.game.attempt,
                                           lambda: self.form_chosen(self.form), self.show_menu,
                                           on_save=self.save_current if self.can_save() else None,
                                           saved=self.is_saved()))

    def run(self):
        self.show_menu()
        arcade.run()


if __name__ == "__main__":
    App(demo="--demo" in sys.argv[1:]).run()
