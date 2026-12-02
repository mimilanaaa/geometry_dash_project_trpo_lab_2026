"""Сохранённые уровни игрока («Мои уровни»).

Каждый уровень — отдельный JSON в ~/.musically_geometry/levels: сам уровень
плюс путь к треку, сложность, номер варианта и дата сохранения. Так уровень
можно открыть снова, не генерируя его заново.
"""

import json
import os
import zlib
from datetime import datetime
from ui import settings
from generator.level_format import Level

FOLDER = os.path.join(settings.FOLDER, "levels")
DIFFICULTY_NAMES = {"easy": "Лёгкий", "normal": "Обычный", "hard": "Сложный"}


def level_id(level, difficulty, seed):
    base = level.track_hash or str(zlib.crc32((level.name + level.track_name).encode("utf-8")))
    return "%s_%s_%s" % (base[:16], difficulty or "normal", seed or 1)


def path_of(entry_id):
    return os.path.join(FOLDER, entry_id + ".json")


def is_saved(level, difficulty, seed):
    return os.path.exists(path_of(level_id(level, difficulty, seed)))


def save(level, track_path, difficulty, seed, title=None):
    """Сохраняет уровень и возвращает его запись. Повторное сохранение того же варианта перезаписывает файл."""
    entry_id = level_id(level, difficulty, seed)
    entry = {
        "version": 1,
        "id": entry_id,
        "title": title or level.track_name or level.name,
        "track_path": os.path.abspath(track_path) if track_path else "",
        "difficulty": difficulty or "normal",
        "seed": seed or 1,
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "level": level.to_dict(),
    }
    os.makedirs(FOLDER, exist_ok=True)
    tmp = path_of(entry_id) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False)
    os.replace(tmp, path_of(entry_id))
    return entry


def entries():
    """Все сохранённые уровни, новые сверху. Повреждённые файлы пропускаются."""
    result = []
    if not os.path.isdir(FOLDER):
        return result
    for name in os.listdir(FOLDER):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(FOLDER, name), "r", encoding="utf-8") as f:
                entry = json.load(f)
            data = entry["level"]
            entry["objects"] = len(data.get("obstacles", [])) + len(data.get("portals", []))
            entry["bpm"] = data.get("bpm", 0)
            entry["duration"] = data.get("duration", 0)
            entry["id"] = name[:-5]
            result.append(entry)
        except Exception:
            continue
    result.sort(key=lambda e: e.get("saved_at", ""), reverse=True)
    return result


def load_level(entry):
    return Level.from_dict(entry["level"])


def track_of(entry):
    """Путь к треку, если файл всё ещё на месте; иначе None (уровень играется без музыки)."""
    path = entry.get("track_path") or ""
    return path if path and os.path.exists(path) else None


def delete(entry):
    try:
        os.remove(path_of(entry["id"]))
        return True
    except OSError:
        return False


def difficulty_name(entry):
    return DIFFICULTY_NAMES.get(entry.get("difficulty"), "Обычный")
