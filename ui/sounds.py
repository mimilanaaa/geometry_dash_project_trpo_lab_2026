"""Звуковые эффекты: кнопки, смерть, прохождение, рекорд, порталы.

Все звуки синтезируются в коде (синусы, гармоники, отфильтрованный шум),
поэтому чужих аудиофайлов и проблем с правами нет. При первом запуске они
записываются в WAV в папку настроек и дальше просто загружаются.
Громкость — ползунок «Эффекты» в настройках.
"""

import math
import os
import time
import wave
import numpy as np
from ui import settings

RATE = 44100
VERSION = 1
FOLDER = os.path.join(settings.FOLDER, "sounds", "v%d" % VERSION)

_loaded = {}
_last = {}
_broken = False


# --- синтез ---

def _time(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def _fade(x, seconds=0.012):
    """Плавный конец звука: без него в динамиках слышен щелчок."""
    n = min(len(x), int(RATE * seconds))
    if n > 1:
        x = x.copy()
        x[-n:] *= np.linspace(1.0, 0.0, n)
    return x


def _tone(f0, f1, seconds, harmonics=(1.0,), decay=0.1, attack=0.004):
    """Нота с плавным изменением частоты от f0 до f1, набором гармоник и затуханием."""
    t = _time(seconds)
    freq = f0 + (f1 - f0) * (t / max(seconds, 1e-6))
    phase = 2 * math.pi * np.cumsum(freq) / RATE
    wave_ = np.zeros_like(t)
    for i, amp in enumerate(harmonics):
        wave_ += amp * np.sin(phase * (i + 1))
    env = np.minimum(1.0, t / attack) * np.exp(-t / decay)
    return _fade(wave_ * env)


def _bell(freq, seconds, decay=0.25):
    """Колокольчик: основной тон и негармоничные обертоны, которые гаснут быстрее."""
    t = _time(seconds)
    out = np.sin(2 * math.pi * freq * t) * np.exp(-t / decay)
    out += 0.45 * np.sin(2 * math.pi * freq * 2.01 * t) * np.exp(-t / (decay * 0.6))
    out += 0.2 * np.sin(2 * math.pi * freq * 3.02 * t) * np.exp(-t / (decay * 0.35))
    return _fade(out * np.minimum(1.0, t / 0.003))


def _noise(seconds, seed=1):
    return np.random.default_rng(seed).uniform(-1, 1, int(RATE * seconds))


def _lowpass(x, tau):
    """Сглаживание экспонентой длиной tau секунд (чем больше, тем глуше звук)."""
    n = max(2, int(RATE * tau * 5))
    kernel = np.exp(-np.arange(n) / max(1.0, RATE * tau))
    kernel /= kernel.sum()
    return np.convolve(x, kernel)[:len(x)]


def _place(total, parts):
    """Складывает куски звука, каждый со своим сдвигом во времени (в секундах)."""
    out = np.zeros(int(RATE * total))
    for start, part in parts:
        i = int(RATE * start)
        j = min(len(out), i + len(part))
        out[i:j] += part[:j - i]
    return out


def _normalize(x, peak=0.9):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def synth(name):
    """Возвращает звук name как массив float от -1 до 1."""
    if name == "click":
        x = _tone(1100, 700, 0.08, (1.0, 0.25), decay=0.025)
        x[:150] += _noise(150 / RATE, 2) * np.linspace(0.5, 0, 150)
        return _normalize(x, 0.6)
    if name == "back":
        return _normalize(_tone(700, 430, 0.09, (1.0, 0.3), decay=0.03), 0.55)
    if name == "tick":
        return _normalize(_tone(1500, 1500, 0.03, (1.0,), decay=0.008), 0.35)
    if name == "select":
        x = _place(0.16, [(0.0, _tone(880, 880, 0.08, (1.0, 0.3), decay=0.03)),
                          (0.055, _tone(1320, 1320, 0.1, (1.0, 0.3), decay=0.04))])
        return _normalize(x, 0.55)
    if name == "save":
        x = _place(0.6, [(0.0, _bell(784, 0.4, 0.18)), (0.1, _bell(1047, 0.5, 0.22))])
        return _normalize(x, 0.6)
    if name == "delete":
        x = _place(0.32, [(0.0, _tone(330, 320, 0.14, (1.0, 0.0, 0.3), decay=0.06)),
                          (0.12, _tone(220, 200, 0.2, (1.0, 0.0, 0.3), decay=0.08))])
        return _normalize(x, 0.6)
    if name == "death":
        n = _noise(0.55, 7)
        t = _time(0.55)
        bright = _lowpass(n, 0.00008)
        dark = _lowpass(n, 0.0012)
        k = np.exp(-t / 0.05)
        boom = (bright * k + dark * (1 - k) * 3.0) * np.minimum(1.0, t / 0.002) * np.exp(-t / 0.15)
        thump = _tone(130, 40, 0.3, (1.0, 0.2), decay=0.09)
        return _normalize(_fade(_place(0.55, [(0.0, boom), (0.0, thump * 0.9)]), 0.05), 0.85)
    if name == "complete":
        notes = [523.25, 659.25, 783.99]
        parts = [(i * 0.11, _tone(f, f, 0.3, (1.0, 0.45, 0.2), decay=0.12, attack=0.01)) for i, f in enumerate(notes)]
        parts.append((0.33, _tone(1046.5, 1046.5, 0.9, (1.0, 0.45, 0.2), decay=0.35, attack=0.01)))
        parts.append((0.33, _tone(783.99, 783.99, 0.9, (0.6, 0.2), decay=0.35, attack=0.01)))
        for i, f in enumerate((2093, 2637, 3136)):
            parts.append((0.42 + i * 0.09, _bell(f, 0.3, 0.08) * 0.35))
        return _normalize(_place(1.3, parts), 0.75)
    if name == "record":
        parts = [(i * 0.07, _bell(f, 0.35, 0.12)) for i, f in enumerate((880, 1108.7, 1318.5, 1760))]
        return _normalize(_place(0.6, parts), 0.6)
    if name == "portal":
        t = _time(0.32)
        n = _noise(0.32, 3)
        band = _lowpass(n, 0.00015) - _lowpass(n, 0.0009)
        env = np.sin(np.pi * np.minimum(1.0, t / 0.32)) ** 2
        glide = _tone(260, 820, 0.32, (1.0,), decay=1.0, attack=0.05) * env
        return _normalize(_fade(band * env * 2.5 + glide * 0.35), 0.5)
    raise KeyError(name)


NAMES = ["click", "back", "tick", "select", "save", "delete", "death", "complete", "record", "portal"]


# --- файлы ---

def write_wav(path, samples):
    data = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())


def file_of(name, folder=None):
    folder = folder or FOLDER
    path = os.path.join(folder, name + ".wav")
    if not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        write_wav(path + ".tmp", synth(name))
        os.replace(path + ".tmp", path)
    return path


# --- проигрывание ---

def volume():
    return max(0, min(100, settings.values.get("sfx_volume", 80))) / 100


def play(name, gain=1.0):
    """Проигрывает звук. Если звука на компьютере нет, игра просто идёт дальше молча."""
    global _broken
    if _broken:
        return
    v = volume() * gain
    if v <= 0:
        return
    now = time.perf_counter()
    if now - _last.get(name, -1.0) < 0.04:
        return
    _last[name] = now
    try:
        if name not in _loaded:
            import arcade
            _loaded[name] = arcade.load_sound(file_of(name))
        _loaded[name].play(volume=v)
    except Exception:
        _broken = True
