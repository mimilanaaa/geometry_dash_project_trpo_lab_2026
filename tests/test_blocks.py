"""Блоки форм: уровень делится на участки по формам и переставляется под выбранную форму."""

from generator.level_format import Level, Obstacle, Portal, Section, ObjectType, FormType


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
