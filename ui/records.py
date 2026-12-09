"""Рекорды по уровням: лучший процент, число попыток и прохождений.

Хранятся в ~/.musically_geometry/records.json. Уровень узнаётся по своему
содержимому (трек и расположение препятствий), поэтому один и тот же уровень
находит свой рекорд и после перезапуска игры, и когда его открыли из
«Моих уровней», а другой вариант того же трека получает свой рекорд.
"""

import json
import os
import zlib
from ui import settings

FILE = os.path.join(settings.FOLDER, "records.json")

_data = None


def _value(obj, key, default=None):
    v = obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)
    return getattr(v, "value", v)


def level_key(level):
    """Ключ уровня; level — объект Level или словарь из файла уровня."""
    if not isinstance(level, dict):
        cached = getattr(level, "_record_key", None)
        if cached:
            return cached
        key = _make_key(level)
        try:
            level._record_key = key
        except AttributeError:
            pass
        return key
    return _make_key(level)


def _make_key(level):
    parts = [str(_value(level, "track_hash", "") or "")]
    for o in _value(level, "obstacles", []) or []:
        parts.append("%.1f:%s" % (float(_value(o, "x", 0.0)), _value(o, "type", "")))
    for p in _value(level, "portals", []) or []:
        parts.append("%.1f:%s:%s" % (float(_value(p, "x", 0.0)), _value(p, "type", ""), _value(p, "target_form", "")))
    text = "|".join(parts)
    return "%s_%08x" % (parts[0][:12] or "level", zlib.crc32(text.encode("utf-8")))


def _load():
    global _data
    if _data is None:
        _data = {}
        try:
            with open(FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                _data = loaded
        except (OSError, ValueError):
            pass
    return _data


def _save():
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        tmp = FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, FILE)
    except OSError:
        pass


def get(level):
    """Рекорд уровня: {"best": лучший %, "attempts": попыток, "completed": прохождений}."""
    r = _load().get(level_key(level), {})
    return {"best": r.get("best", 0), "attempts": r.get("attempts", 0), "completed": r.get("completed", 0)}


def best(level):
    return get(level)["best"]


def finish(level, percent, completed=False):
    """Записывает законченную попытку. Возвращает True, если это новый рекорд."""
    data = _load()
    key = level_key(level)
    r = data.setdefault(key, {"best": 0, "attempts": 0, "completed": 0})
    percent = 100 if completed else max(0, min(100, int(percent)))
    r["attempts"] = r.get("attempts", 0) + 1
    if completed:
        r["completed"] = r.get("completed", 0) + 1
    record = percent > r.get("best", 0)
    if record:
        r["best"] = percent
    _save()
    return record


def reset():
    """Стирает все рекорды (для будущей кнопки «Сбросить прогресс»)."""
    global _data
    _data = {}
    _save()


def reset_progress():
    """«Сбросить прогресс»: рекорды и счётчики, по которым открываются скины.
    Сохранённые уровни, цвета и настройки не трогаются."""
    reset()
    settings.values["stats"] = {"attempts": 0, "completed": 0}
    settings.save()
