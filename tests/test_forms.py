"""Шар, волна и НЛО: физика форм, порталы и демо-уровень со всеми формами."""

from core import physics
from core.demo import make_demo_level
from core.game_loop import GameSession
from core.player import FORMS
from generator.bot_check import check_level
from generator.level_format import Level, Obstacle, Portal, ObjectType, FormType, PortalType

FLOOR = physics.DEFAULT_FLOOR
CEILING = FLOOR + physics.SHIP_CEILING


def make_session(form, obstacles=(), portals=(), duration=10.0):
    level = Level(name="test", bpm=120, duration=duration)
    level.obstacles = list(obstacles)
    level.portals = list(portals)
    return GameSession(level, form)


def run(session, seconds, hold=False):
    for _ in range(round(seconds / physics.STEP)):
        session.holding = hold
        session.step(physics.STEP)


def block_at(time, cell=0):
    return Obstacle(x=time * physics.DEFAULT_SPEED, y=FLOOR + cell * physics.BLOCK, time=time,
                    type=ObjectType.BLOCK)


def portal_at(time, form):
    return Portal(x=time * physics.DEFAULT_SPEED, y=FLOOR, time=time, target_form=form)


def test_all_forms_from_menu_are_playable():
    for form in ("cube", "ship", "ball", "wave", "ufo"):
        assert FORMS[form].name == form


def test_ball_flips_to_ceiling_and_back():
    s = make_session("ball")
    run(s, 0.2)
    assert s.player.on_ground and s.player.gravity == 1

    s.press()
    run(s, 0.6)
    assert s.player.gravity == -1
    assert s.player.y + s.player.height == CEILING

    s.press()
    run(s, 0.6)
    assert s.player.gravity == 1
    assert s.player.y == FLOOR
    assert s.state == "playing"


def test_ball_remembers_press_just_before_landing():
    s = make_session("ball")
    s.press()
    run(s, 0.1)
    s.press()   # ещё в воздухе, до потолка ~0.3 с
    run(s, 0.3)
    assert s.player.gravity == -1, "шар ещё не долетел — нажатие не должно сработать раньше времени"
    run(s, physics.PRESS_BUFFER)
    s.press()   # коснётся потолка в пределах буфера
    run(s, 0.1)
    assert s.player.gravity == 1


def test_ball_holding_does_not_flip_again():
    s = make_session("ball")
    s.press()
    run(s, 1.5, hold=True)
    assert s.player.gravity == -1


def test_ball_gravity_resets_after_form_portal():
    s = make_session("cube", portals=[portal_at(1.0, FormType.BALL), portal_at(3.0, FormType.CUBE)])
    run(s, 1.5)
    assert s.player.form_name == "ball"
    s.press()
    run(s, 1.0)
    assert s.player.gravity == -1
    run(s, 1.5)
    assert s.player.form_name == "cube"
    assert s.player.gravity == 1
    assert s.player.y == FLOOR


def test_wave_moves_at_45_degrees():
    s = make_session("wave")
    run(s, 0.3, hold=True)
    assert abs(s.player.y - (FLOOR + 0.3 * s.speed)) < 1
    assert abs(s.player.angle - 45) < 1
    run(s, 0.1, hold=False)
    assert abs(s.player.angle + 45) < 1


def test_wave_slides_on_floor_and_ceiling():
    s = make_session("wave")
    run(s, 1.5, hold=True)
    assert s.player.y + s.player.height == CEILING
    assert s.player.angle == 0
    run(s, 2.0, hold=False)
    assert s.player.y == FLOOR
    assert s.player.angle == 0
    assert s.state == "playing"


def test_wave_crashes_into_block_even_from_above():
    s = make_session("wave", obstacles=[block_at(1.0)])
    run(s, 1.5)
    assert s.state == "dead"

    # куб на тот же блок запрыгивает
    s = make_session("cube", obstacles=[block_at(1.0)])
    run(s, 0.75)
    run(s, 0.05, hold=True)
    run(s, 1.0)
    assert s.state == "playing"


def test_wave_hitbox_is_small():
    left, right, bottom, top = make_session("wave").player.hitbox()
    assert right - left < physics.BLOCK
    assert top - bottom < physics.BLOCK


def test_ufo_jumps_on_every_press_even_in_air():
    s = make_session("ufo")
    heights = []
    for _ in range(4):
        s.press()
        run(s, 0.15)
        heights.append(s.player.y)
    assert heights == sorted(heights) and heights[-1] > FLOOR + 200


def test_ufo_holding_does_not_lift():
    s = make_session("ufo")
    run(s, 1.0, hold=True)
    assert s.player.y == FLOOR


def test_ufo_can_bump_block_from_below():
    roof = [block_at(i * 0.1, cell=3) for i in range(20)]   # низ на 150 px над полом
    s = make_session("ufo", obstacles=roof)
    for _ in range(6):
        s.press()
        run(s, 0.15)
        assert s.player.y + s.player.height <= roof[0].y
    run(s, 1.0)
    assert s.state == "playing"


def test_ceiling_from_start_for_forms_that_have_it():
    for form in ("ship", "ball", "wave", "ufo"):
        s = make_session(form)
        assert s.ceiling_spans and s.ceiling_spans[0][0] < 0, form
    assert make_session("cube").ceiling_spans == []


def test_gravity_portal_mirrors_wave_controls():
    flip = Portal(x=250, y=FLOOR, time=0.5, type=PortalType.GRAVITY_FLIP)
    s = make_session("wave", portals=[flip])
    run(s, 2.0)
    assert s.player.gravity == -1
    assert s.player.y + s.player.height == CEILING, "без нажатия волна при -1 уходит к потолку"


def test_demo_level_has_every_form_and_bot_passes_it():
    level = make_demo_level()
    forms = {p.target_form.value for p in level.portals}
    assert {"ship", "ball", "wave", "ufo", "cube"} <= forms
    result = check_level(level)
    assert result.passed, result
