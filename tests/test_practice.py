"""Режим практики: контрольные точки и возврат к ним после смерти."""

from core import physics
from core.game_loop import GameSession
from generator.level_format import Level, Obstacle, Portal, ObjectType, FormType

FLOOR = physics.DEFAULT_FLOOR
SPEED = physics.DEFAULT_SPEED


def make_session(form="cube", obstacles=(), portals=(), duration=10.0):
    level = Level(name="test", bpm=120, duration=duration)
    level.obstacles = list(obstacles)
    level.portals = list(portals)
    return GameSession(level, form)


def run(session, seconds, hold=False):
    for _ in range(round(seconds / physics.STEP)):
        session.holding = hold
        session.step(physics.STEP)


def portal_at(time, form):
    return Portal(x=time * SPEED, y=FLOOR, time=time, target_form=form)


def state_of(session):
    p = session.player
    return (round(session.time, 6), round(p.x, 3), round(p.y, 3), round(p.vy, 3), round(p.angle, 3),
            p.form.name, p.gravity, p.on_ground)


def test_without_checkpoints_respawn_starts_level_over():
    s = make_session()
    run(s, 1.0)
    s.die()
    s.respawn()

    assert s.state == "playing" and s.player.alive
    assert s.time == 0
    assert s.player.x == -s.lead
    assert s.percent() == 0


def test_respawn_returns_to_checkpoint_even_in_the_air():
    s = make_session()
    run(s, 1.0)
    run(s, 0.1, hold=True)
    assert not s.player.on_ground

    before = state_of(s)
    assert s.add_checkpoint()
    run(s, 1.0)
    s.die()
    s.respawn()

    assert state_of(s) == before


def test_after_respawn_run_repeats_exactly():
    s = make_session()
    run(s, 0.5)
    s.add_checkpoint()
    run(s, 0.3, hold=True)
    run(s, 0.4)
    first = state_of(s)

    s.die()
    s.respawn()
    run(s, 0.3, hold=True)
    run(s, 0.4)

    assert state_of(s) == first


def test_portal_after_checkpoint_works_again():
    s = make_session(portals=[portal_at(2.0, FormType.SHIP)])
    run(s, 1.0)
    s.add_checkpoint()
    run(s, 1.5)
    assert s.player.form.name == "ship"

    s.die()
    s.respawn()
    assert s.player.form.name == "cube"

    run(s, 1.5)
    assert s.player.form.name == "ship"


def test_portal_before_checkpoint_is_not_repeated():
    s = make_session(portals=[portal_at(0.5, FormType.SHIP)])
    run(s, 1.0)
    assert s.player.form.name == "ship"

    s.add_checkpoint()
    run(s, 1.0)
    s.die()
    s.respawn()

    assert s.player.form.name == "ship"
    assert all(obj.used for obj in s.objects if obj.kind == "portal")


def test_removed_checkpoint_returns_to_previous():
    s = make_session()
    assert not s.remove_checkpoint()

    run(s, 0.5)
    s.add_checkpoint()
    run(s, 0.5)
    s.add_checkpoint()
    run(s, 0.5)

    assert s.remove_checkpoint()
    s.die()
    s.respawn()

    assert round(s.time, 6) == 0.5
    assert len(s.checkpoints) == 1


def test_no_checkpoint_while_dead():
    s = make_session()
    run(s, 0.5)
    s.die()

    assert not s.add_checkpoint()
    assert s.checkpoints == []


def test_after_spike_death_player_tries_again_from_checkpoint():
    spike = Obstacle(x=1.0 * SPEED, y=FLOOR, time=1.0, type=ObjectType.SPIKE)
    s = make_session(obstacles=[spike])
    run(s, 0.5)
    s.add_checkpoint()

    run(s, 1.0)
    assert s.state == "dead"

    s.respawn()
    run(s, 0.5)
    run(s, 0.05, hold=True)
    run(s, 1.0)

    assert s.state == "playing"
    assert s.time > 1.9
