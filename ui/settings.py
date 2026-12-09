import json
import os
from ui import theme

FOLDER = os.path.join(os.path.expanduser("~"), ".musically_geometry")
FILE = os.path.join(FOLDER, "settings.json")

# версия 2 — неоновая тема по умолчанию. В файлах версии 1 всегда записана старая
# тема "swiss" (она была по умолчанию), поэтому при переходе тему сбрасываем на неон.
VERSION = 2

values = {
    "version": VERSION,
    "theme": "neon",
    "music_volume": 80,
    "sfx_volume": 80,
    "skin": "classic",
    "color1": 0,
    "color2": 1,
    "stats": {"attempts": 0, "completed": 0},
    "fullscreen": False,
}


def load():
    if os.path.exists(FILE):
        try:
            with open(FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for key in values:
                if key in data:
                    values[key] = data[key]
            if data.get("version", 1) < VERSION:
                values["version"] = VERSION
                values["theme"] = "neon"
                theme.set_theme("neon")
                save()
        except Exception:
            pass
    theme.set_theme(values["theme"])


def save():
    values["theme"] = theme.current["name"]
    values["version"] = VERSION
    try:
        os.makedirs(FOLDER, exist_ok=True)
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(values, f, ensure_ascii=False, indent=4)
    except Exception:
        pass


def change_volume(key, step):
    values[key] = max(0, min(100, values[key] + step))


def set_fullscreen(window, on):
    """Включает или выключает полный экран и запоминает выбор."""
    try:
        window.set_fullscreen(bool(on))
    except Exception:
        pass
    values["fullscreen"] = bool(window.fullscreen)
    save()
