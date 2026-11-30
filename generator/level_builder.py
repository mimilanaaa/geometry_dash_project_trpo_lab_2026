import hashlib
import math
import random
import sys
from pathlib import Path

from core import physics
from generator.level_format import (
    Level,
    Obstacle,
    Portal,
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
SHIP_DURATION = 11.0
UPSIDE_DURATION = 7.0
CUBE_DURATION = 8.0

APEX_SHIFT = (
    physics.CUBE_JUMP_SPEED / physics.CUBE_GRAVITY
    - physics.JUMP_LEAD_TIME
)

DIFFICULTIES = {
    "easy": {
        "interval": 0.72,
        "ship_interval": 0.62,
        "ship_gap": 6,
        "pattern_weights": {
            "spike": 12,
            "double": 15,
            "triple": 2,
            "stairs": 10,
            "platforms": 10,
            "tunnel": 8,
            "orb": 5,
            "pad": 8,
        },
    },
    "normal": {
        "interval": 0.56,
        "ship_interval": 0.48,
        "ship_gap": 5,
        "pattern_weights": {
            "spike": 8,
            "double": 20,
            "triple": 8,
            "stairs": 14,
            "platforms": 12,
            "tunnel": 12,
            "orb": 8,
            "pad": 10,
        },
    },
    "hard": {
        "interval": 0.46,
        "ship_interval": 0.40,
        "ship_gap": 4,
        "pattern_weights": {
            "spike": 5,
            "double": 20,
            "triple": 15,
            "stairs": 16,
            "platforms": 14,
            "tunnel": 12,
            "orb": 8,
            "pad": 10,
        },
    },
}


def get_file_hash(filepath):
    digest = hashlib.sha256()

    with open(filepath, "rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def make_sections(duration):
    """
    Создаёт временную последовательность игровых режимов.
    Длительность корабля не зависит от количества препятствий.
    """
    sections = []
    time = INTRO
    end = max(INTRO, duration - OUTRO)

    sequence = (
        ("cube", CUBE_DURATION),
        ("ship", SHIP_DURATION),
        ("cube", CUBE_DURATION),
        ("upside", UPSIDE_DURATION),
        ("cube", CUBE_DURATION),
        ("ship", SHIP_DURATION),
        ("cube", CUBE_DURATION),
    )

    index = 0

    while time < end:
        kind, length = sequence[index % len(sequence)]
        remaining = end - time

        if kind == "ship" and remaining < 9.0:
            kind = "cube"
            length = remaining

        elif kind == "upside" and remaining < 5.0:
            kind = "cube"
            length = remaining

        length = min(length, remaining)

        if length <= 0:
            break

        if sections and sections[-1][0] == kind:
            previous = sections[-1]
            sections[-1] = (kind, previous[1], time + length)
        else:
            sections.append((kind, time, time + length))

        time += length
        index += 1

    return sections


def make_event_times(start, end, interval, beats):
    """
    Создаёт равномерную сетку событий.
    Ближайшие музыкальные биты используются как точки привязки.
    """
    if end - start < 1.0:
        return []

    beat_times = sorted(float(x) for x in beats)
    result = []
    current = start + 0.75
    last = -100.0

    while current < end - 0.75:
        nearest = current

        if beat_times:
            index = min(
                range(len(beat_times)),
                key=lambda i: abs(beat_times[i] - current),
            )

            candidate = beat_times[index]

            if abs(candidate - current) <= 0.12:
                nearest = candidate

        if nearest - last >= interval * 0.72:
            result.append(nearest)
            last = nearest

        current += interval

    return result


class LevelBuilder:
    def __init__(self, seed, difficulty):
        self.rng = random.Random(seed)
        self.cfg = DIFFICULTIES.get(
            difficulty,
            DIFFICULTIES["normal"],
        )

        self.obstacles = []
        self.portals = []

        self.used_positions = set()

    def add_obstacle(self, kind, x, y, flip=False):
        x = float(x)
        y = float(y)

        key = (round(x, 2), round(y, 2), kind)

        if key in self.used_positions:
            return

        self.used_positions.add(key)

        properties = {}

        if flip:
            properties["flip"] = True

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
        if upside:
            self.add_obstacle(
                "spike",
                x,
                CEILING_Y - BLOCK,
                flip=True,
            )
        else:
            self.add_obstacle(
                "spike",
                x,
                FLOOR_Y,
            )

    def add_block(self, x, height=0, upside=False):
        if upside:
            y = CEILING_Y - BLOCK * (height + 1)
        else:
            y = FLOOR_Y + BLOCK * height

        self.add_obstacle("block", x, y)

    def choose_pattern(self):
        weights = self.cfg["pattern_weights"]
        names = list(weights)

        return self.rng.choices(
            names,
            weights=[weights[name] for name in names],
            k=1,
        )[0]

    def cube_pattern(self, time, upside=False):
        x = time * SPEED
        pattern = self.choose_pattern()

        if upside:
            if pattern in ("spike", "double", "triple"):
                count = {
                    "spike": 1,
                    "double": 2,
                    "triple": 3,
                }[pattern]

                for i in range(count):
                    self.add_spike(
                        x + i * BLOCK * 0.9,
                        upside=True,
                    )

            elif pattern == "stairs":
                for i, height in enumerate((0, 1, 2)):
                    self.add_block(
                        x + i * BLOCK * 1.5,
                        height,
                        upside=True,
                    )

            elif pattern == "platforms":
                for dx, height in (
                    (0.0, 0),
                    (1.5, 1),
                    (3.0, 2),
                    (4.5, 1),
                ):
                    self.add_block(
                        x + dx * BLOCK,
                        height,
                        upside=True,
                    )

            else:
                self.add_spike(x, upside=True)
                self.add_spike(x + BLOCK * 2, upside=True)

            return

        if pattern == "spike":
            self.add_spike(x)

        elif pattern == "double":
            self.add_spike(x)
            self.add_spike(x + BLOCK * 0.9)

        elif pattern == "triple":
            for i in range(3):
                self.add_spike(x + i * BLOCK * 0.85)

        elif pattern == "stairs":
            # Три последовательные ступени.
            for i, height in enumerate((0, 1, 2)):
                self.add_block(
                    x + i * BLOCK * 1.5,
                    height,
                )

            self.add_spike(x + BLOCK * 5)

        elif pattern == "platforms":
            for dx, height in (
                (0.0, 1),
                (1.5, 1),
                (3.0, 2),
                (4.5, 2),
            ):
                self.add_block(
                    x + dx * BLOCK,
                    height,
                )

            self.add_spike(x + BLOCK * 6)

        elif pattern == "tunnel":
            # Потолок расположен достаточно высоко для прыжка.
            for i in range(6):
                self.add_obstacle(
                    "block",
                    x + i * BLOCK,
                    FLOOR_Y + BLOCK * 4,
                )

            self.add_spike(x + BLOCK * 1.5)
            self.add_spike(x + BLOCK * 3.5)

        elif pattern == "orb":
            self.add_spike(x)

            self.add_obstacle(
                "orb",
                x + BLOCK * 1.15,
                FLOOR_Y + BLOCK,
            )

            self.add_spike(x + BLOCK * 3.5)

        elif pattern == "pad":
            self.add_obstacle(
                "pad",
                x,
                FLOOR_Y,
            )

            self.add_block(
                x + BLOCK * 2.7,
                2,
            )

            self.add_spike(x + BLOCK * 5)

    def cube_section(self, start, end, beats, upside=False):
        times = make_event_times(
            start,
            end,
            self.cfg["interval"],
            beats,
        )

        for time in times:
            self.cube_pattern(time, upside)

    def ship_section(self, start, end):
        """
        Корабль получает полноценную секцию фиксированной длительности.
        Ворота перемещаются вверх-вниз, формируя волнообразный коридор.
        """
        self.add_portal(
            start,
            PortalType.FORM,
            FormType.SHIP,
        )

        gap = self.cfg["ship_gap"]
        interval = self.cfg["ship_interval"]

        first_gate = start + 0.9
        last_gate = end - 0.9

        if last_gate <= first_gate:
            self.add_portal(
                end,
                PortalType.FORM,
                FormType.CUBE,
            )
            return

        gate_times = []
        time = first_gate

        while time < last_gate:
            gate_times.append(time)
            time += interval

        max_low = SHIP_CELLS - gap - 1
        max_low = max(1, max_low)

        phase = self.rng.uniform(0, math.tau)
        amplitude = max(1.0, (max_low - 1) / 2)

        for index, gate_time in enumerate(gate_times):
            wave = math.sin(
                phase + index * 0.9
            )

            low = round(
                1 + amplitude + wave * amplitude
            )

            low = max(1, min(max_low, low))

            x = gate_time * SPEED

            # Нижняя стена.
            for cell in range(low):
                self.add_obstacle(
                    "block",
                    x,
                    FLOOR_Y + cell * BLOCK,
                )

            # Верхняя стена.
            for cell in range(low + gap, SHIP_CELLS):
                self.add_obstacle(
                    "block",
                    x,
                    FLOOR_Y + cell * BLOCK,
                )

            # Редкие дополнительные выступы на стенках.
            if index % 5 == 3:
                if low > 1:
                    self.add_spike(
                        x + BLOCK * 0.45,
                    )

        self.add_portal(
            end,
            PortalType.FORM,
            FormType.CUBE,
        )

    def upside_section(self, start, end, beats):
        self.add_portal(
            start,
            PortalType.GRAVITY_FLIP,
        )

        self.cube_section(
            start + PORTAL_CLEARANCE,
            end - PORTAL_CLEARANCE,
            beats,
            upside=True,
        )

        self.add_portal(
            end,
            PortalType.GRAVITY_NORMAL,
        )

    def build(self, beats, duration, name, bpm, track_name, track_hash):
        sections = make_sections(duration)

        for kind, start, end in sections:
            if kind == "cube":
                self.cube_section(
                    start,
                    end,
                    beats,
                )

            elif kind == "ship":
                self.ship_section(
                    start,
                    end,
                )

            elif kind == "upside":
                self.upside_section(
                    start,
                    end,
                    beats,
                )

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


def repair_level_at_failure(level, result, repair_number=0):
    """
    Удаляет препятствия только около места, где бот перестал проходить.
    Порталы и остальные части уровня сохраняются.
    """
    speed = SPEED

    # GameSession задаёт координату игрока с учётом временного упреждения.
    player_x = (
        result.time * speed
        - physics.JUMP_LEAD_TIME * speed
    )

    # Постепенно расширяем окно, если предыдущего исправления оказалось мало.
    before = 0.45
    after = 1.8 + repair_number * 0.35

    left = player_x - before * speed
    right = player_x + after * speed

    old_count = len(level.obstacles)

    level.obstacles = [
        obj
        for obj in level.obstacles
        if not (left <= obj.x <= right)
    ]

    removed = old_count - len(level.obstacles)

    # Если рядом ничего не оказалось, ищем ближайшие препятствия впереди.
    if removed == 0:
        upcoming = [
            obj
            for obj in level.obstacles
            if player_x < obj.x <= player_x + 5.0 * speed
        ]

        if upcoming:
            nearest_x = min(obj.x for obj in upcoming)
            right = nearest_x + 1.5 * speed

            old_count = len(level.obstacles)

            level.obstacles = [
                obj
                for obj in level.obstacles
                if not (nearest_x - 0.5 * speed <= obj.x <= right)
            ]

            removed = old_count - len(level.obstacles)

    level.obstacles.sort(key=lambda obj: obj.x)

    print(
        f"[Исправление {repair_number + 1}] "
        f"точка {result.time:.2f} сек., "
        f"удалено препятствий: {removed}"
    )

    return removed


def repair_level_until_passed(
    level,
    max_repairs=30,
    max_states=240,
):
    """
    Проверяет одну и ту же карту и постепенно исправляет её
    от места первой недоступной для бота области.
    """
    from generator.bot_check import check_level

    for repair_number in range(max_repairs + 1):
        result = check_level(
            level,
            form="cube",
            max_states=max_states,
        )

        print(
            f"[Проверка {repair_number + 1}] {result}"
        )

        if result.passed:
            print(
                "[+] Бот прошёл карту после "
                f"{repair_number} исправлений."
            )
            return True

        if repair_number == max_repairs:
            break

        removed = repair_level_at_failure(
            level,
            result,
            repair_number,
        )

        if removed == 0:
            print(
                "[!] Не удалось найти препятствия "
                "для локального исправления."
            )
            return False

    return False


def generate_checked_level(
    beats,
    bpm,
    duration,
    seed=42,
    difficulty="normal",
    name="Level",
    track_name="",
    track_hash="",
    max_attempts=10,
    max_repairs=30,
    max_states=240,
):
    """
    1. Генерирует карту.
    2. Проверяет её ботом.
    3. Исправляет места, где бот погибает.
    4. Повторяет проверку.
    5. Делает отдельную итоговую проверку.
    """
    from generator.bot_check import check_level

    for attempt in range(max_attempts):
        current_seed = seed + attempt

        print()
        print("=" * 55)
        print(f"[Генерация] seed={current_seed}")
        print("=" * 55)

        level = build_level(
            beats=beats,
            bpm=bpm,
            duration=duration,
            seed=current_seed,
            difficulty=difficulty,
            name=name,
            track_name=track_name,
            track_hash=track_hash,
        )

        repaired = repair_level_until_passed(
            level,
            max_repairs=max_repairs,
            max_states=max_states,
        )

        if not repaired:
            print(
                f"[!] seed={current_seed} "
                "не удалось исправить."
            )
            continue

        print()
        print("[Финальная проверка]")

        final_result = check_level(
            level,
            form="cube",
            max_states=max_states * 2,
        )

        print(f"[Итог] {final_result}")

        if final_result.passed and final_result.percent >= 100.0:
            print(
                f"[+] Уровень готов. "
                f"seed={current_seed}"
            )

            return level

        print(
            "[!] Финальная проверка не пройдена. "
            "Пробуем следующую генерацию."
        )

    raise RuntimeError(
        f"Не удалось создать проверенный уровень "
        f"за {max_attempts} генераций."
    )


def generate_level(
    audio_path,
    seed=42,
    difficulty="normal",
    max_attempts=100,
):
    print(f"[*] Анализ аудио: {audio_path}")

    try:
        audio = analyze_track(audio_path)
    except Exception as error:
        raise RuntimeError(
            f"Не удалось обработать аудио: {error}"
        ) from error

    return generate_checked_level(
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
        max_attempts=max_attempts,
    )


def save_level_to_file(level, output_dir="levels"):
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(
        char
        for char in level.name
        if char.isalnum() or char in " _-"
    ).strip()

    if not safe_name:
        safe_name = "level"

    output_path = folder / f"{safe_name}.json"
    level.to_json(str(output_path))

    print(f"[+] Сохранён уровень: {output_path}")
    print(f"    Препятствий: {len(level.obstacles)}")
    print(f"    Порталов: {len(level.portals)}")

    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(
            "Использование: "
            "python -m generator.level_builder "
            "<audio.mp3> [easy|normal|hard]"
        )
        raise SystemExit(1)

    audio_path = sys.argv[1]
    difficulty = (
        sys.argv[2]
        if len(sys.argv) > 2
        else "normal"
    )

    try:
        level = generate_level(
            audio_path,
            seed=42,
            difficulty=difficulty,
        )

        save_level_to_file(level)

    except RuntimeError as error:
        print(f"[!] {error}")
        raise SystemExit(1)