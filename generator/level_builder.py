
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
        "ball_interval": 2.0,
        "ufo_interval": 1.35,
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
        "wave_gap": 5,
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
        "wave_gap": 4,
        "ball_interval": 1.25,
        "ufo_interval": 0.78,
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

    def add_block_at(self, x, y):
        self.add_obstacle("block", x, y)

    def add_spike_at(self, x, y, upside=False):
        self.add_obstacle(
            "spike",
            x,
            y,
            flip=upside,
        )

    def add_platform(self, start_x, length, cell):
        """Создаёт цельную горизонтальную платформу."""
        count = max(2, int(length))

        y = FLOOR_Y + BLOCK * cell

        for index in range(count):
            x = start_x + index * BLOCK
            self.add_block_at(x, y)

        return y, count

    def add_ceiling_platform(self, start_x, length, depth=2):
        """Создаёт платформу, подвешенную к потолку."""
        count = max(2, int(length))
        y = CEILING_Y - BLOCK * depth

        for index in range(count):
            x = start_x + index * BLOCK
            self.add_block_at(x, y)

        return y, count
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

    def corridor_gate(self, x, low, gap):
        """
        Создаёт сечение коридора.

        Нижняя стена всегда соединена с полом.
        Верхняя стена всегда соединена с потолком.
        Между ними остаётся проход.
        """

        # Нижняя стена — от самого пола.
        for cell in range(0, low):
            self.add_block(x, cell)

        # Верхняя стена — до самого потолка.
        upper_start = low + gap

        for cell in range(upper_start, SHIP_CELLS):
            self.add_block(x, cell)

    def ship_section(self, start, end):
        """
        Непрерывные коридоры для корабля:
        - подъёмы и спуски;
        - сужения и расширения;
        - чередование верхних и нижних шипов;
        - плавные S-образные участки.
        """

        gap = self.cfg["ship_gap"]
        interval = self.cfg["ship_interval"]

        first_x = (start + 0.8) * SPEED
        last_x = (end - 0.8) * SPEED

        if last_x <= first_x:
            return

        step = BLOCK * 0.8

        min_low = 2
        max_low = max(min_low, SHIP_CELLS - gap - 1)

        current_low = self.rng.randint(min_low, max_low)
        target_low = current_low

        change_after = self.rng.randint(5, 9)
        columns_since_change = 0

        phase = self.rng.uniform(0, math.tau)

        x = first_x
        column_index = 0

        while x <= last_x:
            columns_since_change += 1

            # Периодически меняем направление коридора.
            if columns_since_change >= change_after:
                possible = [
                    value
                    for value in range(min_low, max_low + 1)
                    if abs(value - current_low) <= 2
                ]

                if possible:
                    target_low = self.rng.choice(possible)

                columns_since_change = 0
                change_after = self.rng.randint(5, 9)

            # Плавно перемещаем коридор вверх или вниз.
            if current_low < target_low:
                current_low += 1
            elif current_low > target_low:
                current_low -= 1

            low = current_low

            self.corridor_gate(
                x,
                low,
                gap,
            )

            # Дополнительные опасности внутри коридора.
            # Не ставим их в каждую колонну.
            if column_index > 4 and column_index % 11 == 0:
                if (column_index // 11) % 2 == 0:
                    # Шип на верхней границе нижней стены.
                    self.add_spike_at(
                        x,
                        FLOOR_Y + low * BLOCK,
                    )
                else:
                    # Шип, свисающий с верхней стены.
                    upper_y = FLOOR_Y + (low + gap) * BLOCK

                    self.add_spike_at(
                        x,
                        upper_y - BLOCK,
                        upside=True,
                    )

            # Редкие участки с дополнительным сужением.
            if column_index % 37 == 0 and column_index > 0:
                narrow_gap = max(3, gap - 1)

                for cell in range(0, low):
                    self.add_block(
                        x + step * 0.5,
                        cell,
                    )

                for cell in range(
                    low + narrow_gap,
                    SHIP_CELLS,
                ):
                    self.add_block(
                        x + step * 0.5,
                        cell,
                    )

            x += step
            column_index += 1
    # ---------------------------------------------------------
    # Волна
    # ---------------------------------------------------------

    def wave_section(self, start, end):
        """Создаёт непрерывный коридор для волны."""

        gap = self.cfg["wave_gap"]

        first_x = (start + 0.8) * SPEED
        last_x = (end - 0.8) * SPEED

        if last_x <= first_x:
            return

        # Нижняя граница прохода в клетках.
        min_low = 2
        max_low = max(min_low, SHIP_CELLS - gap - 2)

        # Начальная и конечная высота прохода.
        current_low = self.rng.randint(min_low, max_low)
        target_low = current_low

        # Меняем направление коридора через несколько колонн.
        change_after = self.rng.randint(3, 6)
        columns_since_change = 0

        x = first_x

        while x <= last_x:
            columns_since_change += 1

            if columns_since_change >= change_after:
                possible = [
                    value
                    for value in range(min_low, max_low + 1)
                    if abs(value - current_low) <= 2
                ]

                if possible:
                    target_low = self.rng.choice(possible)

                columns_since_change = 0
                change_after = self.rng.randint(3, 6)

            # Плавное изменение высоты.
            if current_low < target_low:
                current_low += 1
            elif current_low > target_low:
                current_low -= 1

            low = current_low
            upper_start = low + gap

            # Нижняя стена начинается непосредственно от пола.
            for cell in range(0, low):
                self.add_block(x, cell)

            # Верхняя стена.
            for cell in range(low + gap, SHIP_CELLS + 1):
                self.add_block(x, cell)

            # Соседние колонны стоят вплотную друг к другу.
            x += BLOCK
    # ---------------------------------------------------------
    # Шар
    # ---------------------------------------------------------

    def ball_section(self, start, end):
        """Секция шара с платформами и чередованием гравитации."""

        interval = self.cfg["ball_interval"]

        times = make_event_times(
            start + 0.5,
            end - 0.5,
            interval,
            [],
        )

        for index, event_time in enumerate(times):
            x = event_time * SPEED

            if self.difficulty == "easy":
                platform_length = self.rng.randint(4, 6)
                platform_cell = self.rng.choice([2, 3])
                spike_chance = 0.35

            elif self.difficulty == "normal":
                platform_length = self.rng.randint(3, 5)
                platform_cell = self.rng.choice([2, 3, 4])
                spike_chance = 0.65

            else:
                platform_length = self.rng.randint(2, 4)
                platform_cell = self.rng.choice([3, 4, 5])
                spike_chance = 0.85

            pattern = index % 4

            # 1. Препятствие на полу.
            if pattern == 0:
                self.add_spike(x)

                # После него — платформа, на которую можно попасть
                # после перелёта с потолка.
                platform_x = x + BLOCK * 3

                platform_y, count = self.add_platform(
                    platform_x,
                    platform_length,
                    platform_cell,
                )

                if self.rng.random() < spike_chance:
                    self.add_spike_at(
                        platform_x + (count - 1) * BLOCK,
                        platform_y + BLOCK,
                    )

            # 2. Платформа и препятствие сверху.
            elif pattern == 1:
                platform_y, count = self.add_platform(
                    x,
                    platform_length,
                    platform_cell,
                )

                if self.rng.random() < spike_chance:
                    self.add_spike_at(
                        x + BLOCK * (count - 1),
                        platform_y + BLOCK,
                    )

                # Следом — препятствие на потолке.
                self.add_spike(
                    x + BLOCK * (count + 2),
                    upside=True,
                )

            # 3. Подвешенная платформа.
            elif pattern == 2:
                ceiling_y, count = self.add_ceiling_platform(
                    x,
                    platform_length,
                    depth=2,
                )

                if self.rng.random() < spike_chance:
                    self.add_spike_at(
                        x + BLOCK * (count - 1),
                        ceiling_y - BLOCK,
                        upside=True,
                    )

                # После платформы — шип снизу.
                self.add_spike(
                    x + BLOCK * (count + 2),
                )

            # 4. Чередование нижнего и верхнего препятствия.
            else:
                self.add_spike(x)

                self.add_spike(
                    x + BLOCK * 4,
                    upside=True,
                )

                # На Normal и Hard добавляем промежуточную платформу.
                if self.difficulty != "easy":
                    platform_y, count = self.add_platform(
                        x + BLOCK * 6,
                        platform_length,
                        platform_cell,
                    )

                    if self.difficulty == "hard":
                        self.add_spike_at(
                            x + BLOCK * (6 + count - 1),
                            platform_y + BLOCK,
                        )
    # ---------------------------------------------------------
    # НЛО
    # ---------------------------------------------------------

    def ufo_section(self, start, end):
        """Динамичная секция НЛО с платформами и сериями прыжков."""

        interval = self.cfg["ufo_interval"]

        times = make_event_times(
            start + 0.5,
            end - 0.5,
            interval,
            [],
        )

        if not times:
            return

        for index, event_time in enumerate(times):
            x = event_time * SPEED

            if self.difficulty == "easy":
                platform_length = self.rng.randint(4, 6)
                platform_cell = self.rng.choice([2, 3])
                spike_chance = 0.35
                ceiling_chance = 0.10

            elif self.difficulty == "normal":
                platform_length = self.rng.randint(3, 5)
                platform_cell = self.rng.choice([2, 3, 4])
                spike_chance = 0.60
                ceiling_chance = 0.30

            else:
                platform_length = self.rng.randint(2, 4)
                platform_cell = self.rng.choice([2, 3, 4, 5])
                spike_chance = 0.80
                ceiling_chance = 0.55

            # Платформа.
            platform_y, count = self.add_platform(
                x,
                platform_length,
                platform_cell,
            )

            # Шипы на платформе. Оставляем место для приземления
            # в начале платформы.
            if self.rng.random() < spike_chance:
                spike_index = self.rng.randint(
                    1,
                    max(1, count - 1),
                )

                self.add_spike_at(
                    x + spike_index * BLOCK,
                    platform_y + BLOCK,
                )

            # Дополнительный шип на полу перед платформой.
            if self.difficulty != "easy" and index % 2 == 0:
                self.add_spike(
                    x - BLOCK * 2,
                )

            # Иногда добавляем потолочную платформу.
            if self.rng.random() < ceiling_chance:
                ceiling_x = x + count * BLOCK + BLOCK * 2

                ceiling_length = (
                    2 if self.difficulty == "hard" else 3
                )

                ceiling_y, ceiling_count = self.add_ceiling_platform(
                    ceiling_x,
                    ceiling_length,
                    depth=2,
                )

                # Шипы под потолочной платформой.
                if self.rng.random() < 0.65:
                    spike_x = ceiling_x + BLOCK

                    self.add_spike_at(
                        spike_x,
                        ceiling_y - BLOCK,
                        upside=True,
                    )

            # Дополнительные препятствия между платформами.
            if self.difficulty == "hard" and index % 2 == 0:
                self.add_spike(
                    x + BLOCK * (count + 1),
                )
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
