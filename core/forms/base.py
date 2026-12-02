from core import physics


class Form:
    """Форма персонажа: свой хитбокс и своя вертикальная физика."""

    name = "base"
    width = physics.BLOCK
    height = physics.BLOCK
    can_bonk = False      # можно ли безопасно удариться о низ блока
    can_land = True       # можно ли стоять на блоке; волна разбивается о любой блок
    has_ceiling = False   # есть ли потолок, пока игрок в этой форме

    def enter(self, player):
        """Вызывается при переходе в эту форму через портал."""

    def click(self, player):
        """Новое нажатие (оно помнится physics.PRESS_BUFFER секунд).

        Возвращает True, если форма его использовала, — тогда оно забывается.
        Куб, корабль и волна управляются зажатой кнопкой и нажатия не берут.
        """
        return False

    def update(self, player, holding, dt):
        """Меняет player.vy (и угол) за один шаг симуляции."""
        raise NotImplementedError
