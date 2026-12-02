from core import physics
from core.forms.base import Form


class Ufo(Form):
    """НЛО: каждое нажатие — подскок, даже в воздухе. Зажатая кнопка ничего не делает.

    Удар о низ блока не убивает. При перевёрнутой гравитации подскок идёт вниз.
    """

    name = "ufo"
    height = physics.UFO_HEIGHT
    can_bonk = True
    has_ceiling = True

    def enter(self, player):
        player.vy *= 0.4
        player.angle = 0

    def click(self, player):
        player.vy = physics.UFO_JUMP_SPEED * player.gravity
        player.on_ground = False
        return True

    def update(self, player, holding, dt):
        g = player.gravity
        up = player.vy * g - physics.UFO_GRAVITY * dt
        player.vy = max(up, -physics.UFO_MAX_FALL) * g
