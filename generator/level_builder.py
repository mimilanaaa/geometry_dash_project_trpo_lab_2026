"""Быстрый генератор уровней Geometry Dash.

Анализирует трек один раз, затем строит уровень по битам.
Проверка ботом не запускается автоматически: это отдельная операция.
"""

import hashlib
import math
import random
import bisect
from pathlib import Path

from core import physics
from generator.level_format import (
    Level, Obstacle, Portal, Section,
    ObjectType, FormType, PortalType,
)
from music.beat_detect import analyze_track


FLOOR_Y = physics.DEFAULT_FLOOR
BLOCK = physics.BLOCK
SPEED = physics.DEFAULT_SPEED
CEILING_Y = FLOOR_Y + physics.SHIP_CEILING
SHIP_CELLS = int(physics.SHIP_CEILING // BLOCK)

INTRO = 1.5
OUTRO = 1.0
PORTAL_CLEARANCE = 0.8

# Профили намеренно различаются не только интервалами,
# но и разрешёнными типами конструкций.
DIFFICULTIES = {
    "easy": {
        "interval": 1.0,
        "ship_interval": 0.85,
        "ship_gap": 8,
        "patterns": {
            "single": 70,
            "double": 25,
            "safe_pad": 5,
        },
    },
    "normal": {
        "interval": 0.72,
        "ship_interval": 0.65,
        "ship_gap": 7,
        "patterns": {
            "single": 35,
            "double": 35,
            "triple": 5,
            "orb": 10,
            "safe_pad": 15,
        },
    },
    "hard": {
        "interval": 0.62,
        "ship_interval": 0.52,
        "ship_gap": 6,
        "patterns": {
            "single": 15,
            "double": 35,
            "triple": 15,
            "orb": 15,
            "safe_pad": 20,
        },
    },
}

# Длина конструкции в клетках от первого объекта до последнего.
PATTERN_LENGTH = {
    "single": 0.0,
    "double": 0.9,
    "triple": 1.64,
    "orb": 5.0,
    "safe_pad": 8.0,
}

def get_file_hash(filepath):
    digest = hashlib.sha256()
    with open(filepath, "rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snap_to_beat(time, beat_times, limit=0.5):
    """Ближайший бит к time, если он не дальше limit секунд, иначе само time."""
    if not beat_times:
        return time

    index = bisect.bisect_left(beat_times, time)
    candidates = beat_times[max(0, index - 1):index + 1]
    nearest = min(candidates, key=lambda value: abs(value - time))

    if abs(nearest - time) <= limit:
        return nearest
    return time


def make_sections(duration, beats=None):
    """Создаёт последовательность игровых режимов.

    Если известны биты, границы блоков ставятся на них: тогда блок можно
    переставить на другое место уровня, и его препятствия останутся в ритме.
    """
    beat_times = sorted(float(value) for value in beats) if beats is not None else []
    end = snap_to_beat(max(INTRO, duration - OUTRO), beat_times)
    sections = []
    current = snap_to_beat(INTRO, beat_times)

    sequence = [
        ("cube", 10.0),
        ("ship", 9.0),
        ("cube", 10.0),
        ("upside", 6.0),
        ("cube", 10.0),
        ("ship", 9.0),
        ("cube", 10.0),
    ]

    index = 0

    while current < end:
        kind, length = sequence[index % len(sequence)]
        remaining = end - current

        # Не создаём короткую секцию корабля или перевёрнутой гравитации.
        if kind == "ship" and remaining < 7.0:
            kind = "cube"
        elif kind == "upside" and remaining < 5.0:
            kind = "cube"

        length = min(length, remaining)
        if length <= 0:
            break

        stop = min(end, snap_to_beat(current + length, beat_times))
        # Не оставляем в конце обрывок короче секунды.
        if end - stop < 1.0:
            stop = end

        if sections and sections[-1][0] == kind:
            sections[-1] = (kind, sections[-1][1], stop)
        else:
            sections.append((kind, current, stop))

        current = stop
        index += 1

    return sections


def make_event_times(start, end, interval, beats):
    """Подбирает ближайшие биты без полного перебора массива для каждого события."""
    if end - start < 1.0:
        return []

    beat_times = sorted(float(value) for value in beats)
    result = []
    current = start + 0.7
    last = -100.0

    while current < end - 0.7:
        event_time = current

        if beat_times:
            index = bisect.bisect_left(beat_times, current)
            candidates = []

            if index < len(beat_times):
                candidates.append(beat_times[index])
            if index > 0:
                candidates.append(beat_times[index - 1])

            if candidates:
                nearest = min(candidates, key=lambda value: abs(value - current))
                if abs(nearest - current) <= 0.14:
                    event_time = nearest

        if event_time - last >= interval * 0.8:
            result.append(event_time)
            last = event_time

        current += interval

    return result


class LevelBuilder:
    def __init__(self, seed, difficulty):
        self.rng = random.Random(seed)
        self.difficulty = difficulty if difficulty in DIFFICULTIES else "normal"
        self.cfg = DIFFICULTIES[self.difficulty]
        self.obstacles = []
        self.portals = []
        self.sections = []
        self.used_positions = set()

    def add_obstacle(self, kind, x, y, flip=False):
        x = float(x)
        y = float(y)

        key = (round(x, 2), round(y, 2), kind)
        if key in self.used_positions:
            return

        self.used_positions.add(key)
        properties = {"flip": True} if flip else {}

        self.obstacles.append(
            Obstacle(
                x=x,
                y=y,
                time=x / SPEED,
                type=ObjectType(kind),
                properties=properties,
            )
        )

    def add_portal(self, time, portal_type, form=FormType.CUBE):
        self.portals.append(
            Portal(
                x=time * SPEED,
                y=FLOOR_Y + 200,
                time=time,
                target_form=form,
                type=portal_type,
            )
        )

    def add_spike(self, x, upside=False):
        y = CEILING_Y - BLOCK if upside else FLOOR_Y
        self.add_obstacle("spike", x, y, flip=upside)

    def add_block(self, x, height=0, upside=False):
        if upside:
            y = CEILING_Y - BLOCK * (height + 1)
        else:
            y = FLOOR_Y + BLOCK * height
        self.add_obstacle("block", x, y)

    def choose_pattern(self):
        patterns = self.cfg["patterns"]
        names = list(patterns)
        weights = list(patterns.values())
        return self.rng.choices(names, weights=weights, k=1)[0]

    def cube_pattern(self, time, upside=False, end=None):
        x = time * SPEED
        pattern = self.choose_pattern()

        # Конструкция целиком остаётся внутри своего блока: блоки переставляются,
        # и хвост, залезший в соседний блок, уехал бы вместе с ним.
        if end is not None and x + PATTERN_LENGTH[pattern] * BLOCK > end * SPEED - BLOCK:
            pattern = "single"

        if upside:
            count = 2 if pattern == "double" else 1

            for index in range(count):
                self.add_spike(
                    x + index * BLOCK * 0.85,
                    upside=True,
                )
            return

        if pattern == "single":
            self.add_spike(x)

        elif pattern == "double":
            self.add_spike(x)
            self.add_spike(x + BLOCK * 0.9)

        elif pattern == "triple":
            # Компактная группа из трёх шипов.
            # Общая ширина меньше, чем у прежней конструкции.
            self.add_spike(x)
            self.add_spike(x + BLOCK * 0.82)
            self.add_spike(x + BLOCK * 1.64)

        elif pattern == "orb":
            self.add_spike(x)

            self.add_obstacle(
                "orb",
                x + BLOCK * 1.5,
                FLOOR_Y + BLOCK * 1.4,
            )

            # Увеличиваем расстояние после ORB,
            # чтобы игрок успевал приземлиться.
            self.add_spike(x + BLOCK * 5.0)

        elif pattern == "safe_pad":
            self.add_obstacle("pad", x, FLOOR_Y)

            # Поднимаем блок выше: под ним должно оставаться
            # место для прохода куба.
            self.add_block(
                x + BLOCK * 3.2,
                height=3,
            )

            # Шип не должен стоять сразу за блоком.
            self.add_spike(x + BLOCK * 8.0)

    def cube_section(self, start, end, beats, upside=False):
        interval = self.cfg["interval"]

        # Минимальный промежуток между началами конструкций.
        # Учитываем длину самой крупной конструкции.
        min_spacing = (9.0 * BLOCK) / SPEED
        interval = max(interval, min_spacing)

        times = make_event_times(
            start,
            end,
            interval,
            beats,
        )

        for event_time in times:
            self.cube_pattern(event_time, upside, end)

    def ship_section(self, start, end):
        self.add_portal(start, PortalType.FORM, FormType.SHIP)

        gap = self.cfg["ship_gap"]
        interval = self.cfg["ship_interval"]

        first_gate = start + 1.0
        last_gate = end - 1.0

        if last_gate <= first_gate:
            self.add_portal(end, PortalType.FORM, FormType.CUBE)
            return

        max_low = max(1, SHIP_CELLS - gap - 1)
        phase = self.rng.uniform(0, math.tau)
        amplitude = max(1.0, (max_low - 1) / 2)

        gate_time = first_gate
        gate_index = 0
        previous_low = None

        while gate_time < last_gate:
            wave = math.sin(phase + gate_index * 0.85)
            low = round(1 + amplitude + wave * amplitude)
            low = max(1, min(max_low, low))

            # Не допускаем резкого скачка высоты прохода между воротами.
            if previous_low is not None:
                low = max(previous_low - 1, min(previous_low + 1, low))

            x = gate_time * SPEED

            for cell in range(low):
                self.add_block(x, cell)

            for cell in range(low + gap, SHIP_CELLS):
                self.add_block(x, cell)

            previous_low = low
            gate_index += 1
            gate_time += interval

        self.add_portal(end, PortalType.FORM, FormType.CUBE)

    def upside_section(self, start, end, beats):
        self.add_portal(start, PortalType.GRAVITY_FLIP)

        self.cube_section(
            start + PORTAL_CLEARANCE,
            end - PORTAL_CLEARANCE,
            beats,
            upside=True,
        )

        self.add_portal(end, PortalType.GRAVITY_NORMAL)

    def build(self, beats, duration, name, bpm, track_name, track_hash):
        for kind, start, end in make_sections(duration, beats):
            # Уровень делится на блоки форм: перед забегом их можно переставить
            # так, чтобы он начался с блока выбранной игроком формы.
            self.sections.append(Section(kind, float(start), float(end)))

            if kind == "cube":
                self.cube_section(start, end, beats)
            elif kind == "ship":
                self.ship_section(start, end)
            elif kind == "upside":
                self.upside_section(start, end, beats)

        self.obstacles.sort(key=lambda obj: (obj.x, obj.y))
        self.portals.sort(key=lambda portal: portal.x)

        return Level(
            name=name,
            bpm=float(bpm),
            duration=float(duration),
            author="Musically Geometry Generator",
            track_name=track_name,
            track_hash=track_hash,
            obstacles=self.obstacles,
            portals=self.portals,
            sections=self.sections,
        )


def build_level(
    beats,
    bpm,
    duration,
    seed=42,
    difficulty="normal",
    name="Level",
    track_name="",
    track_hash="",
):
    builder = LevelBuilder(seed, difficulty)
    return builder.build(
        beats,
        duration,
        name,
        bpm,
        track_name,
        track_hash,
    )


def generate_level(audio_path, seed=42, difficulty="normal"):
    """Быстрая генерация: анализ трека + построение карты, без поиска ботом."""
    audio_path = str(audio_path)
    print(f"[*] Анализ аудио: {audio_path}")

    try:
        audio = analyze_track(audio_path)
    except Exception as error:
        raise RuntimeError(f"Не удалось обработать аудио: {error}") from error

    print(
        f"[*] Анализ завершён. BPM: {audio['bpm']:.1f}, "
        f"битов: {len(audio['beat_times'])}"
    )

    return build_level(
        beats=audio["beat_times"],
        bpm=audio["bpm"],
        duration=audio["duration"],
        seed=seed,
        difficulty=difficulty,
        name=f"Auto_{Path(audio_path).stem}_{difficulty}",
        track_name=audio.get("file_name", Path(audio_path).name),
        track_hash=get_file_hash(audio_path),
    )


def save_level_to_file(level, output_dir="levels"):
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(
        char for char in level.name
        if char.isalnum() or char in " _-"
    ).strip() or "level"

    output_path = folder / f"{safe_name}.json"
    level.to_json(str(output_path))

    print(f"[+] Сохранён уровень: {output_path}")
    print(f"    Препятствий: {len(level.obstacles)}")
    print(f"    Порталов: {len(level.portals)}")
    print("    Блоки: " + " → ".join(section.kind for section in level.sections))

    return output_path


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Использование: python -m generator.level_builder <audio> [easy|normal|hard]")
        raise SystemExit(1)

    audio_path = sys.argv[1]
    difficulty = sys.argv[2] if len(sys.argv) > 2 else "normal"

    try:
        generated = generate_level(audio_path, difficulty=difficulty)
        save_level_to_file(generated)
    except Exception as error:
        print(f"[!] Ошибка: {error}")
        raise SystemExit(1)