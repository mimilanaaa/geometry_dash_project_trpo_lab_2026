import arcade
from ui import theme
from ui import skins

# Во сколько раз картинка формы больше её «клетки»: корабль и НЛО шире кубика.
SCALE = {"cube": 1.0, "ship": 1.25, "ball": 1.0, "wave": 1.0, "ufo": 1.3}


def draw_form(form, x, y, size, angle=0, color=None, skin_id=None):
    """Рисует форму игрока выбранным скином.

    color — если задан, форма красится этим цветом (например, серым у закрытых
    форм или цветом формы на порталах); иначе берутся цвета игрока.
    skin_id — скин этой формы (для кубика — скин кубика); без него — выбранный игроком.
    """
    form = form if form in SCALE else "cube"
    if color is not None:
        c1 = tuple(color[:3])
        c2 = theme.mix(c1, (255, 255, 255), 0.55)
        tex = skins.form_texture(form, skin_id, c1, c2)
    else:
        tex = skins.form_texture(form, skin_id)
    s = size * SCALE.get(form, 1.0)
    arcade.draw_texture_rect(tex, arcade.LBWH(x - s / 2, y - s / 2, s, s), angle=-angle)
