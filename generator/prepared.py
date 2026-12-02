"""Готовые треки: уровни построены заранее и лежат в levels/prepared.

Генерация уровня под трек идёт долго, поэтому для готового трека уровни всех
трёх сложностей строятся один раз этим скриптом и сохраняются в JSON.
Экран трека загружает их сразу, без анализа музыки и проверки ботом.

Подготовить трек (из корня проекта):

    python -m generator.prepared путь/к/треку.mp3 "Название трека"

Скрипт скопирует трек в assets/audio/<название>.mp3 и создаст папку
levels/prepared/<название>/ с файлами track.json, easy.json, normal.json, hard.json.
Можно построить не все сложности: в конце команды перечислить нужные, например hard.
"""

import json
import re
import shutil
import sys
import time
from pathlib import Path

from generator.level_format import Level

ROOT = Path(__file__).resolve().parent.parent
PREPARED_DIR = ROOT / "levels" / "prepared"
AUDIO_DIR = ROOT / "assets" / "audio"
DIFFICULTIES = ["easy", "normal", "hard"]


class PreparedTrack:
    def __init__(self, folder, title, audio):
        self.folder = Path(folder)
        self.title = title
        self.audio = audio  # путь к треку от корня проекта, через /

    def audio_path(self):
        return str(ROOT / self.audio)

    def has_audio(self):
        return (ROOT / self.audio).is_file()

    def level_path(self, difficulty):
        return self.folder / (difficulty + ".json")

    def difficulties(self):
        return [d for d in DIFFICULTIES if self.level_path(d).is_file()]

    def load_level(self, difficulty):
        return Level.from_json(str(self.level_path(difficulty)))


def list_tracks(folder=PREPARED_DIR):
    """Готовые треки, у которых есть хотя бы один уровень."""
    tracks = []
    for info in sorted(Path(folder).glob("*/track.json")):
        try:
            data = json.loads(info.read_text(encoding="utf-8"))
            track = PreparedTrack(info.parent, data["title"], data["audio"])
        except (OSError, ValueError, KeyError):
            continue
        if track.difficulties():
            tracks.append(track)
    return tracks


def make_slug(title):
    slug = re.sub(r"[^0-9a-zа-яё]+", "_", title.lower()).strip("_")
    return slug or "track"


def prepare_track(audio_path, title, difficulties=DIFFICULTIES, seed=1):
    from generator.level_builder import generate_level

    source = Path(audio_path).resolve()
    if not source.is_file():
        raise FileNotFoundError("Файл не найден: " + str(audio_path))

    slug = make_slug(title)
    audio = AUDIO_DIR / (slug + source.suffix.lower())
    if source != audio.resolve():
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, audio)
        print("[+] Трек скопирован:", audio.relative_to(ROOT).as_posix())

    folder = PREPARED_DIR / slug
    folder.mkdir(parents=True, exist_ok=True)
    info = {"title": title, "audio": audio.relative_to(ROOT).as_posix()}
    (folder / "track.json").write_text(json.dumps(info, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")

    for difficulty in difficulties:
        start = time.time()
        level = generate_level(str(audio), seed=seed, difficulty=difficulty)
        out = folder / (difficulty + ".json")
        level.to_json(str(out))
        print(f"[+] {difficulty}: {out.relative_to(ROOT).as_posix()} — "
              f"препятствий {len(level.obstacles)}, порталов {len(level.portals)}, "
              f"{time.time() - start:.0f} сек.")
    return folder


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # генератор печатает символы, которых нет в cp1251
    if len(sys.argv) < 3:
        print('Использование: python -m generator.prepared <трек.mp3> "Название" [easy normal hard]')
        raise SystemExit(1)
    chosen = sys.argv[3:] or DIFFICULTIES
    wrong = [d for d in chosen if d not in DIFFICULTIES]
    if wrong:
        print("Неизвестная сложность:", ", ".join(wrong), "— можно easy, normal, hard")
        raise SystemExit(1)
    prepare_track(sys.argv[1], sys.argv[2], chosen)
