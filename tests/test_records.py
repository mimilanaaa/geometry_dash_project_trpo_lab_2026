from generator.level_format import Level
from ui import records


def level(name="normal"):
    return Level.from_json("levels/prepared/цуефа_я_тебя_могну/%s.json" % name)


def use_tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(records, "FILE", str(tmp_path / "records.json"))
    monkeypatch.setattr(records, "_data", None)


def test_best_attempts_and_completions(tmp_path, monkeypatch):
    use_tmp(tmp_path, monkeypatch)
    lvl = level()
    assert records.get(lvl) == {"best": 0, "attempts": 0, "completed": 0}
    assert records.finish(lvl, 23.7)
    assert not records.finish(lvl, 10)
    assert records.finish(lvl, 100, completed=True)
    assert records.get(lvl) == {"best": 100, "attempts": 3, "completed": 1}


def test_records_survive_restart(tmp_path, monkeypatch):
    use_tmp(tmp_path, monkeypatch)
    records.finish(level(), 42)
    monkeypatch.setattr(records, "_data", None)
    assert records.best(level()) == 42


def test_same_level_from_file_dict_has_same_key():
    lvl = level()
    assert records.level_key(lvl) == records.level_key(lvl.to_dict())


def test_different_levels_have_different_records(tmp_path, monkeypatch):
    use_tmp(tmp_path, monkeypatch)
    records.finish(level("easy"), 80)
    assert records.best(level("easy")) == 80
    assert records.best(level("hard")) == 0
    assert records.level_key(level("easy")) != records.level_key(level("hard"))


def test_broken_file_is_ignored(tmp_path, monkeypatch):
    use_tmp(tmp_path, monkeypatch)
    (tmp_path / "records.json").write_text("{сломано", encoding="utf-8")
    assert records.best(level()) == 0
    records.finish(level(), 5)
    assert records.best(level()) == 5


def test_reset_progress_clears_records_and_counters(tmp_path, monkeypatch):
    use_tmp(tmp_path, monkeypatch)
    monkeypatch.setattr(records.settings, "save", lambda: None)
    monkeypatch.setitem(records.settings.values, "stats", {"attempts": 50, "completed": 3})
    monkeypatch.setitem(records.settings.values, "color1", 7)
    records.finish(level(), 64)
    records.reset_progress()
    assert records.best(level()) == 0
    assert records.settings.values["stats"] == {"attempts": 0, "completed": 0}
    assert records.settings.values["color1"] == 7
