
"""Генератор музыкальных уровней Musically Geometry.

Поддерживаемые секции:
- cube   — куб;
- ship   — корабль;
- ball   — шар;
- wave   — волна;
- ufo    — НЛО;
- upside — куб с перевёрнутой гравитацией.

Уровень строится по музыкальным битам. Тяжёлая проверка ботом
автоматически не запускается.
"""

import bisect
import hashlib
import math
import random
from pathlib import Path

from core import physics
from generator.level_format import (
    Level,
    Obstacle,
    Portal,
    Section,
    ObjectType,
    FormType,
    PortalType,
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

# Расстояние между группами препятствий.
DIFFICULTIES = {
    "easy": {
        "cube_interval": 1.05,
        "ship_interval": 0.95,
        "ship_gap": 8,
        "wave_interval": 1.0,
        "wave_gap": 7,
        "ball_interval": 1.8,
        "ufo_interval": 1.25,
        "patterns": {
            "single": 75,
            "double": 25,
        },
    },
    "normal": {
        "cube_interval": 0.85,
        "ship_interval": 0.78,
        "ship_gap": 7,
        "wave_interval": 0.85,
        "wave_gap": 6,
        "ball_interval": 1.55,
        "ufo_interval": 1.05,
        "patterns": {
            "single": 45,
            "double": 40,
            "triple": 15,
        },
    },
    "hard": {
        "cube_interval": 0.72,
        "ship_interval": 0.68,
        "ship_gap": 6,
        "wave_interval": 0.72,
        "wave_gap": 5,
        "ball_interval": 1.35,
        "ufo_interval": 0.9,
        "patterns": {
            "single": 25,
            "double": 45,
            "triple": 30,
        },
    },
}

# Последовательность секций. Она повторяется для длинных треков.
SECTION_SEQUENCE = [
    ("cube", 9.0),
    ("ship", 8.0),
    ("cube", 8.0),
    ("ball", 8.0),
    ("wave", 8.0),
    ("ufo", 8.0),
    ("upside", 6.0),
    ("cube", 8.0),
]

# Максимальный размер группы шипов в клетках.
PATTERN_LENGTH = {
    "single": 0.0,
    "double": 0.75,
    "triple": 1.36,
}


def get_file_hash(filepath):
    digest = hashlib.sha256()

    with open(filepath, "rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def snap_to_beat(time, beat_times, limit=0.14):
    """Переносит время к ближайшему биту, если он достаточно близко."""
    if not beat_times:
        return time

    index = bisect.bisect_left(beat_times, time)
    candidates = beat_times[max(0, index - 1):index + 1]

    if not candidates:
        return time

    nearest = min(candidates, key=lambda value: abs(value - time))

    if abs(nearest - time) <= limit:
        return nearest

    return time


def make_sections(duration, beats=None):
    """Создаёт последовательность игровых секций."""
    beat_times = sorted(float(value) for value in beats) if beats is not None else []

    end = max(INTRO, float(duration) - OUTRO)
    current = snap_to_beat(INTRO, beat_times)

    sections = []
    index = 0

    while current < end:
        kind, length = SECTION_SEQUENCE[index % len(SECTION_SEQUENCE)]
        remaining = end - current

        # Не оставляем слишком короткие секции сложных форм.
        minimum = {
            "ship": 5.0,
            "ball": 5.0,
            "wave": 5.0,
            "ufo": 5.0,
            "upside": 5.0,
        }.get(kind, 3.0)

        if remaining < minimum:
            kind = "cube"

        stop = min(end, current + length)
        stop = snap_to_beat(stop, beat_times)

        if stop <= current:
            stop = min(end, current + length)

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
    """Создаёт времена событий с привязкой к ближайшим битам."""
    if end - start < 1.0:
        return []

    beat_times = sorted(float(value) for value in beats)
    result = []

    current = start + 0.7
    last = -100.0

    while current < end - 0.7:
        event_time = snap_to_beat(current, beat_times)

        if event_time - last >= interval * 0.8:
            result.append(event_time)
            last = event_time

        current += interval

    return result


class LevelBuilder:
    def __init__(self, seed, difficulty):
        self.rng = random.Random(seed)

        self.difficulty = (
            difficulty if difficulty in DIFFICULTIES else "normal"
        )

        self.cfg = DIFFICULTIES[self.difficulty]

        self.obstacles = []
        self.portals = []
        self.sections = []

        self.used_positions = set()

    # ---------------------------------------------------------
    # Добавление объектов
    # ---------------------------------------------------------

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
                x=float(time) * SPEED,
                y=FLOOR_Y + 200,
                time=float(time),
                target_form=form,
                type=portal_type,
            )
        )

    def add_form_portal(self, time, form):
        self.add_portal(
            time,
            PortalType.FORM,
            FormType(form),
        )

    def add_gravity_portal(self, time, inverted):
        portal_type = (
            PortalType.GRAVITY_FLIP
            if inverted
            else PortalType.GRAVITY_NORMAL
        )

        self.add_portal(time, portal_type)

    def add_spike(self, x, upside=False):
        if upside:
            y = CEILING_Y - BLOCK
        else:
            y = FLOOR_Y

        self.add_obstacle(
            "spike",
            x,
            y,
            flip=upside,
        )

    def add_block(self, x, cell):
        y = FLOOR_Y + BLOCK * cell

        self.add_obstacle(
            "block",
            x,
            y,
        )

    # ---------------------------------------------------------
    # Переходы между секциями
    # ---------------------------------------------------------

    def enter_section(self, kind, start, previous_kind):
        """Ставит порталы на границе секций."""
        if previous_kind is None:
            return

        # После шара гравитация могла измениться.
        # Перед обычной секцией возвращаем её в нормальное состояние.
        if kind != "upside":
            self.add_gravity_portal(start, inverted=False)

        target_form = "cube" if kind == "upside" else kind
        previous_form = "cube" if previous_kind == "upside" else previous_kind

        if target_form != previous_form:
            self.add_form_portal(start, target_form)

        if kind == "upside":
            self.add_gravity_portal(start, inverted=True)

    # ---------------------------------------------------------
    # Куб
    # ---------------------------------------------------------

    def choose_cube_pattern(self):
        patterns = self.cfg["patterns"]

        return self.rng.choices(
            list(patterns.keys()),
            weights=list(patterns.values()),
            k=1,
        )[0]

    def cube_pattern(self, time, upside=False, section_end=None):
        x = time * SPEED

        pattern = self.choose_cube_pattern()

        # Не разрешаем конструкции выходить за границу секции.
        if section_end is not None:
            pattern_end = (
                x + PATTERN_LENGTH[pattern] * BLOCK
            )

            if pattern_end > section_end * SPEED - BLOCK:
                pattern = "single"

        if upside:
            count = 2 if pattern in ("double", "triple") else 1

            for index in range(count):
                self.add_spike(
                    x + index * BLOCK * 0.75,
                    upside=True,
                )

            return

        if pattern == "single":
            self.add_spike(x)

        elif pattern == "double":
            self.add_spike(x)
            self.add_spike(x + BLOCK * 0.75)

        elif pattern == "triple":
            # Три шипа стоят компактно.
            # Это уменьшает общую ширину прыжка.
            self.add_spike(x)
            self.add_spike(x + BLOCK * 0.68)
            self.add_spike(x + BLOCK * 1.36)

    def cube_section(self, start, end, beats, upside=False):
        interval = self.cfg["cube_interval"]

        times = make_event_times(
            start,
            end,
            interval,
            beats,
        )

        for event_time in times:
            self.cube_pattern(
                event_time,
                upside=upside,
                section_end=end,
            )

    # ---------------------------------------------------------
    # Корабль
    # ---------------------------------------------------------

    def corridor_gate(self, x, low, gap, leave_floor=True):
        """Создаёт одну пару стен коридора."""
        bottom_start = 1 if leave_floor else 0
        top_end = SHIP_CELLS - 1

        for cell in range(bottom_start, low):
            self.add_block(x, cell)

        for cell in range(low + gap, top_end + 1):
            self.add_block(x, cell)

    def ship_section(self, start, end):
        gap = self.cfg["ship_gap"]
        interval = self.cfg["ship_interval"]

        first_gate = start + 1.0
        last_gate = end - 1.0

        if last_gate <= first_gate:
            return

        max_low = max(2, SHIP_CELLS - gap - 2)
        phase = self.rng.uniform(0, math.tau)

        # Небольшая амплитуда не даёт коридору резко менять высоту.
        amplitude = max(1.0, (max_low - 2) / 2)

        gate_time = first_gate
        gate_index = 0
        previous_low = None

        while gate_time < last_gate:
            wave = math.sin(phase + gate_index * 0.65)

            low = round(2 + amplitude + wave * amplitude)
            low = max(2, min(max_low, low))

            if previous_low is not None:
                low = max(
                    previous_low - 1,
                    min(previous_low + 1, low),
                )

            self.corridor_gate(
                gate_time * SPEED,
                low,
                gap,
                leave_floor=True,
            )

            previous_low = low
            gate_index += 1
            gate_time += interval

    # ---------------------------------------------------------
    # Волна
    # ---------------------------------------------------------

    def wave_section(self, start, end):
        """Коридор для волны с более широким проходом и плавными поворотами."""
        gap = self.cfg["wave_gap"]
        interval = self.cfg["wave_interval"]

        first_gate = start + 1.0
        last_gate = end - 1.0

        if last_gate <= first_gate:
            return

        max_low = max(2, SHIP_CELLS - gap - 2)
        phase = self.rng.uniform(0, math.tau)

        amplitude = max(1.0, (max_low - 2) / 2)

        gate_time = first_gate
        gate_index = 0
        previous_low = None

        while gate_time < last_gate:
            wave = math.sin(phase + gate_index * 0.55)

            low = round(2 + amplitude + wave * amplitude)
            low = max(2, min(max_low, low))

            # Волна не должна резко менять высоту между воротами.
            if previous_low is not None:
                low = max(
                    previous_low - 1,
                    min(previous_low + 1, low),
                )

            self.corridor_gate(
                gate_time * SPEED,
                low,
                gap,
                leave_floor=True,
            )

            previous_low = low
            gate_index += 1
            gate_time += interval

    # ---------------------------------------------------------
    # Шар
    # ---------------------------------------------------------

    def ball_section(self, start, end):
        """Препятствия чередуются между полом и потолком.

        Между ними достаточно времени, чтобы шар успел сменить гравитацию.
        """
        interval = self.cfg["ball_interval"]

        times = make_event_times(
            start + 0.5,
            end,
            interval,
            [],
        )

        for index, event_time in enumerate(times):
            # Первый шип находится сверху: шар начинает на полу.
            # Затем стороны чередуются.
            upside = index % 2 == 0

            self.add_spike(
                event_time * SPEED,
                upside=upside,
            )

    # ---------------------------------------------------------
    # НЛО
    # ---------------------------------------------------------

    def ufo_section(self, start, end):
        """Одиночные и компактные группы шипов для коротких подскоков НЛО."""
        interval = self.cfg["ufo_interval"]

        times = make_event_times(
            start,
            end,
            interval,
            [],
        )

        for event_time in times:
            x = event_time * SPEED

            # НЛО может подскочить повторно в воздухе,
            # но не должен получать длинные серии препятствий.
            if self.difficulty == "hard" and self.rng.random() < 0.25:
                self.add_spike(x)
                self.add_spike(x + BLOCK * 0.65)
            else:
                self.add_spike(x)

    # ---------------------------------------------------------
    # Перевёрнутая гравитация
    # ---------------------------------------------------------

    def upside_section(self, start, end, beats):
        self.cube_section(
            start + PORTAL_CLEARANCE,
            end - PORTAL_CLEARANCE,
            beats,
            upside=True,
        )

    # ---------------------------------------------------------
    # Сборка уровня
    # ---------------------------------------------------------

    def build(self, beats, duration, name, bpm, track_name, track_hash):
        section_data = make_sections(duration, beats)

        previous_kind = None

        for kind, start, end in section_data:
            self.enter_section(
                kind,
                start,
                previous_kind,
            )

            self.sections.append(
                Section(
                    kind=kind,
                    start=float(start),
                    end=float(end),
                )
            )

            if kind == "cube":
                self.cube_section(start, end, beats)

            elif kind == "ship":
                self.ship_section(start, end)

            elif kind == "ball":
                self.ball_section(start, end)

            elif kind == "wave":
                self.wave_section(start, end)

            elif kind == "ufo":
                self.ufo_section(start, end)

            elif kind == "upside":
                self.upside_section(start, end, beats)

            previous_kind = kind

        self.obstacles.sort(
            key=lambda obj: (obj.x, obj.y)
        )

        self.portals.sort(
            key=lambda portal: portal.x
        )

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
    builder = LevelBuilder(
        seed,
        difficulty,
    )

    return builder.build(
        beats,
        duration,
        name,
        bpm,
        track_name,
        track_hash,
    )


def generate_level(audio_path, seed=42, difficulty="normal"):
    """Анализирует аудио и строит уровень без автоматического запуска бота."""
    audio_path = str(audio_path)

    print(f"[*] Анализ аудио: {audio_path}")

    try:
        audio = analyze_track(audio_path)
    except Exception as error:
        raise RuntimeError(
            f"Не удалось обработать аудио: {error}"
        ) from error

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
        track_name=audio.get(
            "file_name",
            Path(audio_path).name,
        ),
        track_hash=get_file_hash(audio_path),
    )


def save_level_to_file(level, output_dir="levels"):
    folder = Path(output_dir)
    folder.mkdir(
        parents=True,
        exist_ok=True,
    )

    safe_name = "".join(
        char for char in level.name
        if char.isalnum() or char in " _-"
    ).strip() or "level"

    output_path = folder / f"{safe_name}.json"

    level.to_json(str(output_path))

    print(f"[+] Сохранён уровень: {output_path}")
    print(f"    Препятствий: {len(level.obstacles)}")
    print(f"    Порталов: {len(level.portals)}")
    print(
        "    Секции: "
        + " → ".join(section.kind for section in level.sections)
    )

    return output_path


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print(
            "Использование: "
            "python -m generator.level_builder "
            "<audio> [easy|normal|hard]"
        )
        raise SystemExit(1)

    audio_path = sys.argv[1]
    difficulty = (
        sys.argv[2]
        if len(sys.argv) > 2
        else "normal"
    )

    try:
        generated = generate_level(
            audio_path,
            difficulty=difficulty,
        )

        save_level_to_file(generated)

    except Exception as error:
        print(f"[!] Ошибка: {error}")
        raise SystemExit(1)
