"""Блоки форм: уровень делится на участки по формам и переставляется под выбранную форму."""

import pytest

from core.blocks import arrange, block_order, find_sections, forms_in_level
from core.demo import make_demo_level
from generator.bot_check import check_level
from generator.level_format import Level, Obstacle, Portal, Section, ObjectType, FormType, PortalType


def small_level():
    level = Level(name="Блоки", bpm=120.0, duration=20.0)
    level.obstacles.append(Obstacle(x=1000.0, y=100.0, time=2.0, type=ObjectType.SPIKE))
    level.portals.append(Portal(x=3000.0, y=300.0, time=6.0, target_form=FormType.SHIP))
    level.sections = [Section("cube", 1.5, 6.0), Section("ship", 6.0, 18.0)]
    return level


def test_sections_survive_json(tmp_path):
    path = tmp_path / "level.json"
    small_level().to_json(str(path))
    loaded = Level.from_json(str(path))
    assert [(s.kind, s.start, s.end) for s in loaded.sections] == [("cube", 1.5, 6.0), ("ship", 6.0, 18.0)]


def test_old_level_without_sections_still_opens():
    data = small_level().to_dict()
    del data["sections"]
    level = Level.from_dict(data)
    assert level.sections == []
    assert len(level.obstacles) == 1 and len(level.portals) == 1


# --- какие блоки есть в уровне ---

def test_written_sections_are_used_as_is():
    assert [s.kind for s in find_sections(small_level())] == ["cube", "ship"]


def test_sections_of_old_level_are_found_by_portals():
    sections = find_sections(make_demo_level())
    assert [s.kind for s in sections] == ["cube", "ship", "ball", "wave", "ufo", "cube"]
    for left, right in zip(sections, sections[1:]):
        assert left.end == right.start


def test_gravity_portals_make_upside_block():
    level = small_level()
    level.sections = []
    level.portals = [Portal(x=2000.0, y=300.0, time=4.0, type=PortalType.GRAVITY_FLIP),
                     Portal(x=4000.0, y=300.0, time=8.0, type=PortalType.GRAVITY_NORMAL)]
    assert [s.kind for s in find_sections(level)] == ["cube", "upside", "cube"]


def test_forms_in_level():
    assert forms_in_level(small_level()) == ["cube", "ship"]
    assert forms_in_level(make_demo_level()) == ["cube", "ship", "ball", "wave", "ufo"]
    assert forms_in_level(Level(name="Пусто", bpm=120.0, duration=30.0)) == ["cube", "ship", "ball", "wave", "ufo"]


def test_block_order_goes_round():
    level = make_demo_level()
    assert block_order(level, "cube") == ["cube", "ship", "ball", "wave", "ufo", "cube"]
    # два куба на стыке конца и начала склеиваются
    assert block_order(level, "wave") == ["wave", "ufo", "cube", "ship", "ball"]


# --- перестановка под форму ---

def test_cube_level_is_not_changed_for_cube():
    level = small_level()
    assert arrange(level, "cube") is level


def test_form_without_block_keeps_level():
    level = small_level()
    assert arrange(level, "ball") is level


def test_level_starts_with_chosen_block():
    level = arrange(small_level(), "ship")
    assert [(s.kind, s.start, s.end) for s in level.sections] == [("ship", 1.5, 13.5), ("cube", 13.5, 18.0)]
    # шип кубического блока уехал в конец вместе с блоком: на длину блока корабля
    spike = level.obstacles[0]
    assert spike.time == pytest.approx(14.0)
    assert spike.x == pytest.approx(14.0 * 500)
    # портал в корабль больше не нужен: игрок им начинает; на стыке — портал в куб
    assert [(p.time, p.type.value, p.target_form.value) for p in level.portals] == [(13.5, "form", "cube")]


@pytest.mark.parametrize("form", ["ship", "ball", "wave", "ufo"])
def test_arranged_demo_keeps_objects_and_rhythm(form):
    level = make_demo_level()
    arranged = arrange(level, form)
    sections = find_sections(arranged)
    assert sections[0].kind == form
    for left, right in zip(sections, sections[1:]):
        assert left.end == pytest.approx(right.start)
        assert left.kind != right.kind
    assert len(arranged.obstacles) == len(level.obstacles)
    # блоки сдвинуты на целое число битов: доли бита у всех препятствий те же
    beat = 60 / level.bpm
    def phases(lvl):
        return sorted(round(o.time % beat, 3) % round(beat, 3) for o in lvl.obstacles)
    assert phases(arranged) == phases(level)


def test_arranged_demo_has_portal_on_every_joint():
    arranged = arrange(make_demo_level(), "ship")
    forms = [p.target_form.value for p in arranged.portals if p.type.value == "form"]
    assert forms == ["ball", "wave", "ufo", "cube"]


@pytest.mark.parametrize("form", ["cube", "ship", "ball", "wave", "ufo"])
def test_bot_passes_demo_started_with_any_form(form):
    result = check_level(arrange(make_demo_level(), form), form)
    assert result.passed, result
