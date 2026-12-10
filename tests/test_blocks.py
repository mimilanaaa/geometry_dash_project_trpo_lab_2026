"""Блоки форм: уровень делится на участки по формам и переставляется под выбранную форму."""

from core.blocks import block_order, find_sections, forms_in_level
from core.demo import make_demo_level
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
