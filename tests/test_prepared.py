"""Готовые уровни из levels/prepared: открываются и проходятся ботом."""

import json

import pytest

from generator.bot_check import check_level
from generator.prepared import DIFFICULTIES, PREPARED_DIR, ROOT, list_tracks

LEVELS = [(track, d) for track in list_tracks() for d in track.difficulties()]


def test_every_prepared_folder_is_valid():
    for info in PREPARED_DIR.glob("*/track.json"):
        data = json.loads(info.read_text(encoding="utf-8"))
        assert data["title"]
        assert data["audio"].startswith("assets/audio/"), "трек должен лежать в проекте, путь от корня"
        assert (info.parent / "easy.json").is_file() or (info.parent / "normal.json").is_file() \
            or (info.parent / "hard.json").is_file()


def test_list_tracks_skips_broken_folders(tmp_path):
    (tmp_path / "empty").mkdir()
    (tmp_path / "empty" / "track.json").write_text('{"title": "Без уровней", "audio": "a.mp3"}', encoding="utf-8")
    (tmp_path / "broken").mkdir()
    (tmp_path / "broken" / "track.json").write_text("{", encoding="utf-8")
    assert list_tracks(tmp_path) == []


@pytest.mark.parametrize("track, difficulty", LEVELS,
                         ids=[track.folder.name + "-" + d for track, d in LEVELS])
def test_prepared_level_is_passable(track, difficulty):
    assert difficulty in DIFFICULTIES
    level = track.load_level(difficulty)
    assert level.obstacles
    assert level.portals
    result = check_level(level)
    assert result.passed, result
    if track.has_audio():
        from generator.level_builder import get_file_hash
        assert level.track_hash == get_file_hash(str(ROOT / track.audio)), "уровень построен под другой файл трека"
