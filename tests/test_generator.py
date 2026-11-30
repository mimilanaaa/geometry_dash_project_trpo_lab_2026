"""Генератор целиком: трек → анализ битов (librosa) → уровень → JSON → бот проходит уровень."""

import numpy as np
import pytest
import soundfile as sf

from generator.bot_check import check_level
from generator.level_builder import generate_level, save_level_to_file
from generator.level_format import Level

BPM = 120
SECONDS = 40
SAMPLE_RATE = 22050


@pytest.fixture(scope="module")
def click_track(tmp_path_factory):
    """Трек-метроном: короткий щелчок на каждый бит, чтобы не хранить музыку в репозитории."""
    n = int(0.03 * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    click = np.sin(2 * np.pi * 1000 * t) * np.exp(-t / 0.005)
    audio = np.zeros(SECONDS * SAMPLE_RATE)
    for beat in np.arange(0.5, SECONDS, 60 / BPM):
        i = int(beat * SAMPLE_RATE)
        audio[i:i + n] += click
    path = tmp_path_factory.mktemp("audio") / "click.wav"
    sf.write(path, audio, SAMPLE_RATE)
    return str(path)


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_generated_level_is_passable(click_track, tmp_path, difficulty):
    level = generate_level(click_track, difficulty=difficulty)
    assert abs(level.bpm - BPM) < 10
    assert level.obstacles
    assert level.portals

    save_level_to_file(level, str(tmp_path))
    saved = Level.from_json(str(next(tmp_path.glob("*.json"))))
    assert len(saved.obstacles) == len(level.obstacles)
    assert len(saved.portals) == len(level.portals)

    result = check_level(saved)
    assert result.passed, result
