import wave
import numpy as np
from ui import sounds


def test_every_sound_is_loud_enough_and_does_not_clip():
    for name in sounds.NAMES:
        x = sounds.synth(name)
        assert len(x) > sounds.RATE * 0.02, name
        assert len(x) < sounds.RATE * 2, name
        peak = np.max(np.abs(x))
        assert 0.2 < peak <= 0.91, name
        assert not np.isnan(x).any(), name


def test_sounds_are_the_same_every_time():
    for name in sounds.NAMES:
        assert np.array_equal(sounds.synth(name), sounds.synth(name)), name


def test_wav_files_are_written_once(tmp_path):
    path = sounds.file_of("click", str(tmp_path))
    with wave.open(path) as f:
        assert f.getnchannels() == 1
        assert f.getframerate() == sounds.RATE
        assert f.getnframes() == len(sounds.synth("click"))
    first = (tmp_path / "click.wav").stat().st_mtime_ns
    sounds.file_of("click", str(tmp_path))
    assert (tmp_path / "click.wav").stat().st_mtime_ns == first


def test_silent_when_volume_is_zero(monkeypatch):
    monkeypatch.setitem(sounds.settings.values, "sfx_volume", 0)
    sounds._loaded.clear()
    sounds.play("click")
    assert "click" not in sounds._loaded
