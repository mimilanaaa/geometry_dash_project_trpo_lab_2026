"""Генератор уровня по битам трека.

Уровень собирается из секций, которые сменяют друг друга по кругу:
    куб → корабль → куб → перевёрнутая гравитация → куб → ...
Генератор чередует ритмические препятствия с геометрическими мотивами:
лестницами, платформенными сериями, низкими тоннелями и крышами с проёмами.
Секция корабля строит волнообразные коридоры с меняющейся шириной прохода.
Профили сложности задают темп, плотность и частоту структурных мотивов.

Все паттерны рассчитаны на прыжок ровно в бит: игрок доходит до центра
паттерна через physics.JUMP_LEAD_TIME после бита, на вершине прыжка.
Проверить, что уровень проходим: python -m generator.bot_check <уровень.json>
"""

import random
import sys
import hashlib
from pathlib import Path

from core import physics
from generator.level_format import Level, Obstacle, Portal, ObjectType, FormType, PortalType
from music.beat_detect import analyze_track

SCROLL_SPEED = 500.0          # базовая скорость; у каждой сложности своя, см. DIFFICULTIES
FLOOR_Y = 100.0
BLOCK = physics.BLOCK
CEILING_Y = FLOOR_Y + physics.SHIP_CEILING     # потолок корабля и перевёрнутой гравитации
CELLS = int(physics.SHIP_CEILING // BLOCK)     # клеток между полом и потолком (11)
MIN_SAFE_GAP = 0.45
PORTAL_HEIGHT = 300.0

INTRO = 2.0                   # первые секунды без препятствий
OUTRO = 1.0                   # последние секунды без препятствий
CLEAR_BEFORE_PORTAL = 0.6     # от последнего препятствия до портала
SETTLE_AFTER_PORTAL = 1.0     # от портала до первого препятствия: долететь до пола или потолка
MIN_SPECIAL_BEATS = 8         # короче этого секция корабля или гравитации не ставится

# Вершина прыжка наступает чуть позже, чем игрок доходит до объекта бита (JUMP_LEAD_TIME).
# Паттерны куба сдвигаются на эту разницу, чтобы прыжок ровно в бит был в середине окна.
APEX_SHIFT = physics.CUBE_JUMP_SPEED / physics.CUBE_GRAVITY - physics.JUMP_LEAD_TIME

# Паттерны куба: (сдвиг по x в клетках от бита, тип, высота в клетках над опорой).
# Блок не начинается раньше чем за полклетки до бита — иначе прыжок в бит врезается в его бок.
PATTERNS = {
    "spike":          [(0, "spike", 0)],
    "spike2":         [(-0.5, "spike", 0), (0.5, "spike", 0)],
    "spike3":         [(-1, "spike", 0), (0, "spike", 0), (1, "spike", 0)],
    "block":          [(0, "block", 0)],
    "block2":         [(0, "block", 0), (1, "block", 0)],
    "block_spike":    [(0, "block", 0), (1, "spike", 0)],
    "spike_block":    [(-0.5, "spike", 0), (0.5, "block", 0)],
    "spike_on_block": [(0, "block", 0), (0, "spike", 1)],
}

# После паттернов с блоками игрок может приземлиться на блок и сойти с него позже,
# поэтому следующий паттерн ставится не раньше чем через столько секунд.
RECOVERY = {
    "block": 0.6,
    "block2": 0.7,
    "block_spike": 0.65,
    "spike_block": 0.65,
    "spike_on_block": 0.6,
}

# Профили сложности.
#   speed     — скорость прокрутки, px/с. Чем быстрее, тем шире окно у тройного шипа:
#               при 500 — около 20 мс (почти нереально), при 550 — около 45, при 600 — около 80
#   step      — препятствие ставится на каждый step-й бит
#   min_gap   — но не чаще, чем раз в столько секунд
#   cube      — веса паттернов в обычной секции куба
#   upside    — веса паттернов в перевёрнутой секции (шипы на потолке)
#   ship      — ворота корабля: высота прохода в клетках, на сколько клеток проход
#               может сместиться между воротами, шаг по битам и доля ворот с шипами
#   lengths   — длина секций в битах
DIFFICULTIES = {
    "easy": {
        "speed": 500.0, "step": 2, "min_gap": 0.72,
        "cube": {"spike": 38, "spike2": 24, "block": 12, "block2": 10,
                 "block_spike": 8, "spike_block": 8},
        "upside": {"spike": 48, "spike2": 28, "block": 14, "block_spike": 10},
        "ship": {"gap": 6, "shift": 1, "step": 2, "min_gap": 0.72, "spikes": 0.0},
        "lengths": {"cube": 24, "ship": 12, "upside": 12}, "motif_chance": 0.18,
    },
    "normal": {
        "speed": 550.0, "step": 1, "min_gap": 0.58,
        "cube": {"spike": 18, "spike2": 27, "spike3": 4, "block": 8, "block2": 8,
                 "block_spike": 9, "spike_block": 9, "spike_on_block": 5},
        "upside": {"spike": 27, "spike2": 34, "spike3": 4, "block": 9,
                   "block_spike": 12, "spike_on_block": 6},
        "ship": {"gap": 5, "shift": 2, "step": 1, "min_gap": 0.52, "spikes": 0.12},
        "lengths": {"cube": 18, "ship": 16, "upside": 12}, "motif_chance": 0.32,
    },
    "hard": {
        "speed": 600.0, "step": 1, "min_gap": MIN_SAFE_GAP,
        "cube": {"spike": 7, "spike2": 23, "spike3": 14, "block2": 8,
                 "block_spike": 10, "spike_block": 10, "spike_on_block": 8},
        "upside": {"spike2": 30, "spike3": 18, "block_spike": 16, "spike_on_block": 10},
        "ship": {"gap": 4, "shift": 2, "step": 1, "min_gap": 0.46, "spikes": 0.28},
        "lengths": {"cube": 14, "ship": 16, "upside": 14}, "motif_chance": 0.42,
    },
}

SECTION_ORDER = ["cube", "ship", "cube", "upside"]
SECTION_NAMES = {"cube": "куб", "ship": "корабль", "upside": "перевёрнутая гравитация"}


def get_file_hash(filepath: str) -> str:
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(65536), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def plan_sections(beats, cfg):
    """Делит биты на секции по SECTION_ORDER; хвост, где секция не помещается, отдаётся кубу."""
    sections = []
    i = 0
    k = 0
    while i < len(beats):
        kind = SECTION_ORDER[k % len(SECTION_ORDER)]
        n = cfg["lengths"][kind]
        chunk = beats[i:i + n]
        if kind != "cube" and len(chunk) < MIN_SPECIAL_BEATS:
            kind = "cube"
        if sections and sections[-1][0] == kind:
            sections[-1][1].extend(chunk)
        else:
            sections.append((kind, list(chunk)))
        i += n
        k += 1
    return sections


class LevelPlan:
    """Расставляет объекты секция за секцией и помнит, где игрок и что было последним."""

    def __init__(self, cfg, rng):
        self.cfg = cfg
        self.rng = rng
        self.speed = cfg["speed"]
        self.obstacles = []
        self.portals = []
        self.mode = "cube"          # cube / ship / upside
        self.last = -10.0           # бит последнего препятствия
        self.free_from = INTRO      # раньше этого времени препятствия не ставим
        self.gate_lo = 1            # нижняя клетка прохода у прошлых ворот корабля

    # --- объекты ---

    def add(self, kind, x, y, flip=False):
        props = {"flip": True} if flip else {}
        self.obstacles.append(Obstacle(x=x, y=y, time=x / self.speed,
                                       type=ObjectType(kind), properties=props))

    def add_portal(self, time, portal_type, form=FormType.CUBE):
        if portal_type == PortalType.GRAVITY_NORMAL:
            y = CEILING_Y - BLOCK * 2.4      # игрок подходит к нему по потолку
        elif portal_type == PortalType.GRAVITY_FLIP:
            y = FLOOR_Y
        else:
            y = PORTAL_HEIGHT
        self.portals.append(Portal(x=time * self.speed, y=y, time=time,
                                   target_form=form, type=portal_type))

    def pick(self, weights):
        names = list(weights)
        return self.rng.choices(names, weights=[weights[n] for n in names])[0]

    # --- переходы ---

    def switch_to(self, kind, beats):
        """Ставит портал на первый бит, до которого успели закончиться препятствия.

        Возвращает биты секции после портала.
        """
        for i, beat in enumerate(beats):
            if beat - self.last < CLEAR_BEFORE_PORTAL or beat < self.free_from:
                continue
            if self.mode == "ship":
                self.add_portal(beat, PortalType.FORM, FormType.CUBE)
            elif self.mode == "upside":
                self.add_portal(beat, PortalType.GRAVITY_NORMAL)
            if kind == "ship":
                self.add_portal(beat, PortalType.FORM, FormType.SHIP)
                self.gate_lo = 1
            elif kind == "upside":
                self.add_portal(beat, PortalType.GRAVITY_FLIP)
            self.mode = kind
            self.free_from = beat + SETTLE_AFTER_PORTAL
            print(f"  [+] Портал: {SECTION_NAMES[kind]} на {beat:.2f} сек.")
            return beats[i + 1:]
        return []

    # --- секции ---

    def section(self, kind, beats):
        if kind != self.mode:
            if self.mode != "cube" and kind != "cube":
                beats = self.switch_to("cube", beats)
            beats = self.switch_to(kind, beats)
        if kind == "ship":
            self.ship_section(beats)
        else:
            self.cube_section(beats, upside=(kind == "upside"))

    def add_motif(self, beat, upside=False):
        """Добавляет цельную геометрию на несколько клеток, а не одиночный объект на бит.

        Мотивы используют существующие block/spike, поэтому формат уровня и игровой цикл
        остаются обратно совместимыми.
        """
        if upside:
            return 0.0
        r = self.rng
        x = (beat + APEX_SHIFT) * self.speed
        floor = FLOOR_Y
        cell = BLOCK
        motif = r.choice(("stair_up", "stair_down", "tunnel", "platform_run", "roof_gap"))

        if motif == "stair_up":
            # Невысокая лестница: три ступени, каждая следующая на одну клетку выше.
            for i in range(3):
                self.add("block", x + i * cell * 1.35, floor + i * cell)
            # Шип после выхода с лестницы задаёт цель прыжка, но оставляет место на приземление.
            self.add("spike", x + 4.8 * cell, floor + 3 * cell)
            return 0.95

        if motif == "stair_down":
            # Обратная лестница. Ступени дают несколько вариантов траектории.
            for i in range(3):
                self.add("block", x + i * cell * 1.35, floor + (2 - i) * cell)
            self.add("spike", x + 4.8 * cell, floor)
            return 0.95

        if motif == "tunnel":
            # Потолок на высоте 2 клеток: по земле можно пробежать, прыгать внутри нельзя.
            # Оставляем открытый вход и выход, чтобы тоннель читался визуально.
            for i in range(4):
                self.add("block", x + (i + 1) * cell, floor + 2 * cell)
            # Низкий наземный шип за выходом требует немедленного прыжка.
            self.add("spike", x + 6.4 * cell, floor)
            return 1.25

        if motif == "platform_run":
            # Разорванные платформы: короткий ритм «прыжок — приземление — прыжок».
            self.add("block", x + 1.4 * cell, floor + cell)
            self.add("block", x + 3.1 * cell, floor + cell)
            self.add("spike", x + 4.8 * cell, floor)
            return 1.05

        # Короткая крыша с проёмом в центре: меняется высота безопасного маршрута.
        self.add("block", x + cell, floor + 2 * cell)
        self.add("block", x + 2 * cell, floor + 2 * cell)
        self.add("block", x + 4 * cell, floor + 2 * cell)
        self.add("block", x + 5 * cell, floor + 2 * cell)
        return 1.10

    def cube_section(self, beats, upside):
        cfg = self.cfg
        weights = cfg["upside"] if upside else cfg["cube"]
        gap = cfg["min_gap"]
        motif_cooldown = 0.0
        for i, beat in enumerate(beats):
            if i % cfg["step"] != 0 or beat < self.free_from or beat - self.last < gap:
                continue

            # Структурные мотивы появляются не на каждом бите: они создают узнаваемые
            # игровые фразы между обычными ритмическими препятствиями.
            if (not upside and beat >= motif_cooldown
                    and self.rng.random() < cfg.get("motif_chance", 0.0)):
                span = self.add_motif(beat, upside=False)
                self.last = beat
                motif_cooldown = beat + span
                gap = max(cfg["min_gap"], span)
                continue

            name = self.pick(weights)
            x0 = (beat + APEX_SHIFT) * self.speed
            for dx, kind, dy in PATTERNS[name]:
                if upside:
                    self.add(kind, x0 + dx * BLOCK, CEILING_Y - BLOCK * (dy + 1), flip=(kind == "spike"))
                else:
                    self.add(kind, x0 + dx * BLOCK, FLOOR_Y + BLOCK * dy)
            self.last = beat
            gap = max(cfg["min_gap"], RECOVERY.get(name, 0.0))

    def ship_section(self, beats):
        """Ворота корабля формируют коридор с волнообразным маршрутом и сменой ширины."""
        ship = self.cfg["ship"]
        gate = 0
        direction = 1
        for i, beat in enumerate(beats):
            if i % ship["step"] != 0 or beat < self.free_from or beat - self.last < ship["min_gap"]:
                continue

            # Ширина прохода слегка меняется блоками по секции, а не остаётся одинаковой.
            base_gap = ship["gap"]
            if gate and gate % 5 == 0:
                base_gap = min(CELLS - 2, base_gap + 1)
            elif gate and gate % 5 == 3:
                base_gap = max(3, base_gap - 1)
            top_lo = CELLS - base_gap - 1

            if gate == 0:
                lo = 1
            else:
                # Чередуем направление смещения, чтобы коридор образовывал волну,
                # но не прыгал случайно на всю высоту за одни ворота.
                delta = self.rng.randint(1, max(1, ship["shift"])) * direction
                lo = self.gate_lo + delta
                if lo < 1 or lo > top_lo:
                    direction *= -1
                    lo = self.gate_lo + self.rng.randint(1, max(1, ship["shift"])) * direction
            lo = max(1, min(top_lo, lo))
            x = beat * self.speed
            for cell in range(lo):
                self.add("block", x, FLOOR_Y + cell * BLOCK)
            for cell in range(lo + base_gap, CELLS):
                self.add("block", x, FLOOR_Y + cell * BLOCK)

            # Шипы — только на более высоких сложностях и не на каждом препятствии.
            if gate > 1 and self.rng.random() < ship["spikes"]:
                if self.rng.random() < 0.5:
                    self.add("spike", x, FLOOR_Y + lo * BLOCK)
                else:
                    self.add("spike", x, FLOOR_Y + (lo + base_gap - 1) * BLOCK, flip=True)
            self.gate_lo = lo
            self.last = beat
            gate += 1


def build_level(beats, bpm, duration, seed=42, difficulty="normal", name="Level",
                track_name="", track_hash=""):
    """Строит уровень по готовым битам. Без анализа аудио — удобно для проверок."""
    cfg = DIFFICULTIES.get(difficulty, DIFFICULTIES["normal"])
    plan = LevelPlan(cfg, random.Random(seed))
    usable = [b for b in beats if INTRO <= b <= duration - OUTRO]
    for kind, section_beats in plan_sections(usable, cfg):
        plan.section(kind, section_beats)
    plan.obstacles.sort(key=lambda o: o.x)
    plan.portals.sort(key=lambda p: p.x)
    return Level(
        name=name,
        bpm=bpm,
        duration=duration,
        author="Automatic Generator",
        track_name=track_name,
        track_hash=track_hash,
        obstacles=plan.obstacles,
        portals=plan.portals,
    )


def generate_level(audio_path: str, seed: int = 42, difficulty: str = "normal") -> Level:
    print(f"[*] Запуск анализа аудиофайла: {audio_path}")
    try:
        audio_data = analyze_track(audio_path)
    except Exception as e:
        raise RuntimeError(f"Не удалось обработать аудиофайл {audio_path}: {e}") from e

    beats = audio_data["beat_times"]
    bpm = audio_data["bpm"]
    duration = audio_data["duration"]

    print(f"[*] Анализ завершен. BPM: {bpm:.2f}, Всего битов: {len(beats)}")

    return build_level(
        beats, bpm, duration, seed=seed, difficulty=difficulty,
        name=f"Auto_{Path(audio_path).stem}_{difficulty}",
        track_name=audio_data["file_name"],
        track_hash=get_file_hash(audio_path),
    )


def save_level_to_file(level: Level, output_dir: str = "levels"):
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    safe_name = "".join([c for c in level.name if c.isalpha() or c.isdigit() or c==' ']).rstrip()
    filename = out_path / f"{safe_name}.json"

    level.to_json(str(filename))
    print(f"\n[+] Уровень успешно сохранен: {filename}")
    print(f"    Всего препятствий: {len(level.obstacles)}")
    print(f"    Всего порталов: {len(level.portals)}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Ошибка: Не указан путь к аудиофайлу.")
        print("Использование: python -m generator.level_builder <путь_к_музыке.mp3> [сложность]")
        sys.exit(1)

    audio_path = sys.argv[1]
    diff = sys.argv[2] if len(sys.argv) > 2 else "normal"

    try:
        generated_level = generate_level(audio_path, seed=42, difficulty=diff)
        save_level_to_file(generated_level)
    except RuntimeError as e:
        print(f"[!] Ошибка: {e}")
        sys.exit(1)
