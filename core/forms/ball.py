from core import physics
from core.forms.base import Form


class Ball(Form):
    """Шар: катится по опоре; нажатие, пока он на опоре, переворачивает гравитацию.

    Опора — пол при обычной гравитации и потолок при перевёрнутой (player.gravity = -1),
    поэтому после нажатия шар перелетает на противоположную сторону. Нажатие чуть
    раньше касания не теряется: оно помнится physics.PRESS_BUFFER секунд.
    """

    name = "ball"
    height = physics.BLOCK
    can_bonk = True
    has_ceiling = True

    def enter(self, player):
        player.vy *= 0.5

    def click(self, player):
        if not player.on_ground:
            return False
        player.gravity = -player.gravity
        # сразу двигаемся к новой опоре, чтобы шар не «завис» на старой
        player.vy = -physics.BALL_FLIP_SPEED * player.gravity
        player.on_ground = False
        return True

    def update(self, player, holding, dt):
        g = player.gravity
        up = player.vy * g - physics.BALL_GRAVITY * dt
        player.vy = max(up, -physics.BALL_MAX_FALL) * g
        # катится вправо: по полу — по часовой стрелке, по потолку — против
        player.angle -= physics.BALL_SPIN * dt * g
