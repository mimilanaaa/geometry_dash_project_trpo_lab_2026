from generator.level_format import Level
from ui import library


def make_level():
    return Level.from_json("levels/prepared/цуефа_я_тебя_могну/easy.json")


def test_save_list_load_delete(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "FOLDER", str(tmp_path))
    level = make_level()
    assert library.entries() == []
    assert not library.is_saved(level, "easy", 3)

    library.save(level, None, "easy", 3, "мой трек.mp3")
    assert library.is_saved(level, "easy", 3)
    assert not library.is_saved(level, "hard", 3)

    entries = library.entries()
    assert len(entries) == 1
    entry = entries[0]
    assert entry["title"] == "мой трек.mp3"
    assert entry["difficulty"] == "easy"
    assert entry["objects"] == len(level.obstacles) + len(level.portals)
    assert library.track_of(entry) is None

    loaded = library.load_level(entry)
    assert len(loaded.obstacles) == len(level.obstacles)
    assert loaded.bpm == level.bpm

    assert library.delete(entry)
    assert library.entries() == []


def test_same_variant_is_saved_once(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "FOLDER", str(tmp_path))
    level = make_level()
    library.save(level, None, "normal", 1)
    library.save(level, None, "normal", 1)
    library.save(level, None, "normal", 2)
    assert len(library.entries()) == 2


def test_broken_file_is_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "FOLDER", str(tmp_path))
    (tmp_path / "broken.json").write_text("{не json", encoding="utf-8")
    library.save(make_level(), None, "hard", 1)
    assert len(library.entries()) == 1
