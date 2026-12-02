import math

from core import physics
from core.forms.base import Form


class Wave(Form):
    """Волна: летит по диагонали под 45°, зажатая кнопка — вверх, отпущенная — вниз.

    Хитбокс маленький. Пол и потолок не убивают — по ним волна скользит,
    а о любой блок разбивается. При перевёрнутой гравитации управление зеркальное.
    """

    name = "wave"
    width = physics.WAVE_SIZE
    height = physics.WAVE_SIZE
    can_land = False
    has_ceiling = True

    def enter(self, player):
        player.angle = 0

    def update(self, player, holding, dt):
        # vy с прошлого шага уже обнулён, если волна упёрлась в пол или потолок,
        # тогда она скользит горизонтально и нос смотрит прямо
        player.angle = math.degrees(math.atan2(player.vy, player.speed))
        direction = 1 if holding else -1
        player.vy = direction * player.speed * player.gravity
