"""Предварительная подготовка уровней для готовых треков."""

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
        self.audio = audio

    def audio_path(self):
        return str(ROOT / self.audio)

    def has_audio(self):
        return (ROOT / self.audio).is_file()

    def level_path(self, difficulty):
        return self.folder / f"{difficulty}.json"

    def difficulties(self):
        return [
            difficulty
            for difficulty in DIFFICULTIES
            if self.level_path(difficulty).is_file()
        ]

    def load_level(self, difficulty):
        return Level.from_json(str(self.level_path(difficulty)))


def list_tracks(folder=PREPARED_DIR):
    tracks = []

    for info in sorted(Path(folder).glob("*/track.json")):
        try:
            data = json.loads(info.read_text(encoding="utf-8"))
            track = PreparedTrack(
                info.parent,
                data["title"],
                data["audio"],
            )
        except (OSError, ValueError, KeyError):
            continue

        if track.difficulties():
            tracks.append(track)

    return tracks


def make_slug(title):
    slug = re.sub(
        r"[^0-9a-zа-яё]+",
        "_",
        title.lower(),
    ).strip("_")

    return slug or "track"


def prepare_track(
    audio_path,
    title,
    difficulties=None,
    seed=1,
):
    """Анализирует трек один раз и создаёт выбранные сложности."""
    from generator.level_builder import build_level, get_file_hash
    from music.beat_detect import analyze_track

    if difficulties is None:
        difficulties = DIFFICULTIES

    wrong = [
        difficulty
        for difficulty in difficulties
        if difficulty not in DIFFICULTIES
    ]

    if wrong:
        raise ValueError(
            "Неизвестная сложность: " + ", ".join(wrong)
        )

    source = Path(audio_path).resolve()

    if not source.is_file():
        raise FileNotFoundError(
            "Файл не найден: " + str(source)
        )

    slug = make_slug(title)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    PREPARED_DIR.mkdir(parents=True, exist_ok=True)

    audio = AUDIO_DIR / (slug + source.suffix.lower())

    if source != audio.resolve():
        shutil.copy2(source, audio)
        print(
            "[+] Трек скопирован:",
            audio.relative_to(ROOT).as_posix(),
        )

    folder = PREPARED_DIR / slug
    folder.mkdir(parents=True, exist_ok=True)

    track_info = {
        "title": title,
        "audio": audio.relative_to(ROOT).as_posix(),
    }

    (folder / "track.json").write_text(
        json.dumps(
            track_info,
            ensure_ascii=False,
            indent=4,
        ) + "\n",
        encoding="utf-8",
    )

    print("[*] Анализ трека выполняется один раз...")

    start_analysis = time.perf_counter()

    try:
        audio_data = analyze_track(str(audio))
    except Exception as error:
        raise RuntimeError(
            f"Не удалось обработать аудио: {error}"
        ) from error

    beats = audio_data["beat_times"]
    bpm = audio_data["bpm"]
    duration = audio_data["duration"]
    track_name = audio_data.get("file_name", audio.name)
    track_hash = get_file_hash(audio)

    print(
        f"[+] Анализ завершён за "
        f"{time.perf_counter() - start_analysis:.1f} сек."
    )

    for difficulty in difficulties:
        started = time.perf_counter()

        level = build_level(
            beats=beats,
            bpm=bpm,
            duration=duration,
            seed=seed,
            difficulty=difficulty,
            name=f"Auto_{slug}_{difficulty}",
            track_name=track_name,
            track_hash=track_hash,
        )

        output = folder / f"{difficulty}.json"
        level.to_json(str(output))

        print(
            f"[+] {difficulty}: {output.relative_to(ROOT).as_posix()} — "
            f"{len(level.obstacles)} препятствий, "
            f"{len(level.portals)} порталов, "
            f"{time.perf_counter() - started:.2f} сек."
        )

    return folder


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    if len(sys.argv) < 3:
        print(
            'Использование: python -m generator.prepared '
            '<трек.mp3> "Название" [easy normal hard]'
        )
        raise SystemExit(1)

    chosen = sys.argv[3:] or DIFFICULTIES

    try:
        prepare_track(
            sys.argv[1],
            sys.argv[2],
            difficulties=chosen,
        )
    except Exception as error:
        print(f"[!] Ошибка: {error}")
        raise SystemExit(1)