"""Быстрая проверка проходимости уровня ботом."""

import bisect
import sys
import time

from core import physics
from core.game_loop import GameSession
from core.player import make_form


STEPS_PER_DECISION = 4
MAX_STATES = 64
BAND = 12
WINDOW = physics.BLOCK * 3
DEFAULT_TIMEOUT = 3.0


class BotResult:
    def __init__(self, passed, time_value, percent, reason=""):
        self.passed = passed
        self.time = time_value
        self.percent = percent
        self.reason = reason

    def __repr__(self):
        if self.passed:
            return "BotResult(пройден)"
        return (
            f"BotResult(не пройден на {self.time:.2f} с, "
            f"{self.percent:.1f}%: {self.reason})"
        )


class Bot:
    def __init__(
        self,
        level,
        form="cube",
        max_states=MAX_STATES,
        timeout=DEFAULT_TIMEOUT,
    ):
        self.session = GameSession(level, form)
        self.max_states = max(8, int(max_states))
        self.timeout = max(0.1, float(timeout))
        self.forms = {}
        self.used_mask = 0

    def get_form(self, name):
        if name not in self.forms:
            self.forms[name] = make_form(name)
        return self.forms[name]

    def object_window(self):
        session = self.session
        x = session.player.x

        lo = bisect.bisect_left(session.xs, x - WINDOW)
        hi = bisect.bisect_right(session.xs, x + WINDOW)

        return lo, hi

    def sync_used_mask(self):
        """Обновляет битовую маску только для объектов около игрока."""
        lo, hi = self.object_window()

        for index in range(lo, hi):
            bit = 1 << index

            if self.session.objects[index].used:
                self.used_mask |= bit
            else:
                self.used_mask &= ~bit

        # Старые объекты уже не могут снова попасть в область столкновения.
        if lo:
            self.used_mask &= ~((1 << lo) - 1)

        # Будущие объекты ещё не могли быть использованы.
        self.used_mask &= (1 << hi) - 1 if hi else 0

    def snapshot(self, held):
        self.sync_used_mask()

        session = self.session
        player = session.player

        return (
            session.time,
            player.x,
            player.y,
            player.vy,
            player.angle,
            player.on_ground,
            player.form.name,
            player.gravity,
            session.orb_buffer,
            held,
            self.used_mask,
        )

    def restore(self, state):
        session = self.session
        player = session.player

        (
            session.time,
            player.x,
            player.y,
            player.vy,
            player.angle,
            player.on_ground,
            form_name,
            player.gravity,
            session.orb_buffer,
            held,
            target_mask,
        ) = state

        player.form = self.get_form(form_name)
        player.alive = True

        session.state = "playing"
        session.events.clear()

        # Меняем только те флаги, которые отличаются от текущего состояния.
        changed = self.used_mask ^ target_mask

        while changed:
            lowest_bit = changed & -changed
            index = lowest_bit.bit_length() - 1

            if index < len(session.objects):
                session.objects[index].used = bool(target_mask & lowest_bit)

            changed ^= lowest_bit

        self.used_mask = target_mask
        return held

    def advance(self, state, hold):
        session = self.session
        previous_hold = self.restore(state)

        if hold and not previous_hold:
            session.press()

        session.holding = hold

        for _ in range(STEPS_PER_DECISION):
            session.step(physics.STEP)

            if session.state != "playing":
                break

        if session.state == "dead":
            return None

        if session.state == "complete":
            return ("complete", session.time)

        return self.snapshot(hold)

    @staticmethod
    def state_key(state):
        return (
            state[6],                   # форма
            state[7],                   # гравитация
            state[5],                   # на земле
            round(state[2] / 6),        # высота
            round(state[3] / 25),       # скорость по Y
            state[9],                   # кнопка удерживается
            round(state[8] / 0.025),    # буфер ORB
            state[10],                  # использованные объекты
        )

    def reduce_states(self, states):
        """Сокращает число похожих состояний, сохраняя крайние скорости."""
        if len(states) <= self.max_states:
            return states

        groups = {}

        for state in states:
            key = (
                state[6],
                state[7],
                state[5],
                int(state[2] // BAND),
                state[9],
                state[10],
            )

            low, high = groups.get(key, (state, state))

            if state[3] < low[3]:
                low = state
            if state[3] > high[3]:
                high = state

            groups[key] = (low, high)

        result = []

        for low, high in groups.values():
            result.append(low)
            if high is not low:
                result.append(high)

        if len(result) > self.max_states:
            result.sort(
                key=lambda state: (
                    abs(state[2] - self.session.floor),
                    abs(state[3]),
                )
            )
            result = result[:self.max_states]

        return result

    def describe(self, state):
        self.restore(state)

        session = self.session
        player = session.player
        lo, hi = self.object_window()

        kinds = {}

        for obj in session.objects[lo:hi]:
            kinds[obj.kind] = kinds.get(obj.kind, 0) + 1

        nearby = ", ".join(
            f"{kind}×{count}"
            for kind, count in sorted(kinds.items())
        ) or "пустой участок"

        gravity = "обычная" if player.gravity > 0 else "перевёрнутая"

        return (
            f"форма={player.form.name}, "
            f"гравитация={gravity}, рядом={nearby}"
        )

    def run(self):
        started = time.perf_counter()

        initial = self.snapshot(False)
        frontier = [initial]
        farthest = initial

        while frontier:
            if time.perf_counter() - started >= self.timeout:
                percent = min(
                    100.0,
                    farthest[0] / self.session.duration * 100,
                )
                return BotResult(
                    False,
                    farthest[0],
                    percent,
                    "превышено время проверки",
                )

            found = {}

            for state in frontier:
                for hold in (False, True):
                    new_state = self.advance(state, hold)

                    if new_state is None:
                        continue

                    if new_state[0] == "complete":
                        return BotResult(
                            True,
                            new_state[1],
                            100.0,
                        )

                    if new_state[0] > farthest[0]:
                        farthest = new_state

                    key = self.state_key(new_state)

                    if key not in found:
                        found[key] = new_state

                if time.perf_counter() - started >= self.timeout:
                    break

            if not found:
                percent = min(
                    100.0,
                    farthest[0] / self.session.duration * 100,
                )
                return BotResult(
                    False,
                    farthest[0],
                    percent,
                    self.describe(farthest),
                )

            frontier = self.reduce_states(list(found.values()))

        percent = min(
            100.0,
            farthest[0] / self.session.duration * 100,
        )

        return BotResult(
            False,
            farthest[0],
            percent,
            "нет доступных состояний",
        )


def check_level(
    level,
    form="cube",
    max_states=MAX_STATES,
    timeout=DEFAULT_TIMEOUT,
):
    return Bot(
        level,
        form=form,
        max_states=max_states,
        timeout=timeout,
    ).run()


def main():
    from generator.level_format import Level

    if len(sys.argv) < 2:
        print(
            "Использование: "
            "python -m generator.bot_check <level.json> [cube|ship]"
        )
        raise SystemExit(1)

    level = Level.from_json(sys.argv[1])
    form = sys.argv[2] if len(sys.argv) > 2 else "cube"

    result = check_level(level, form=form)

    if result.passed:
        print(f"[+] {level.name}: {result}")
    else:
        print(f"[!] {level.name}: {result}")
        raise SystemExit(2)


if __name__ == "__main__":
    main()