import bisect
import sys

from core import physics
from core.game_loop import GameSession
from core.player import make_form


STEPS_PER_DECISION = 4
MAX_STATES = 240
BAND = 8
WINDOW = physics.BLOCK * 3
# Формы, которые летают между полом и потолком, а не бегают по опоре.
FLYING_FORMS = ("ship", "wave", "ufo")


class BotResult:
    def __init__(self, passed, time, percent, reason=""):
        self.passed = passed
        self.time = time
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
    ):
        self.session = GameSession(level, form)
        self.max_states = max_states
        self.forms = {}

    def get_form(self, name):
        if name not in self.forms:
            self.forms[name] = make_form(name)

        return self.forms[name]

    def object_window(self):
        session = self.session
        x = session.player.x

        lo = bisect.bisect_left(
            session.xs,
            x - WINDOW,
        )

        hi = bisect.bisect_right(
            session.xs,
            x + WINDOW,
        )

        return lo, hi

    def snapshot(self, held):
        session = self.session
        player = session.player

        return {
            "time": session.time,
            "x": player.x,
            "y": player.y,
            "vy": player.vy,
            "angle": player.angle,
            "on_ground": player.on_ground,
            "form": player.form.name,
            "gravity": player.gravity,
            "orb_buffer": session.orb_buffer,
            "held": held,
            "used": tuple(
                obj.used
                for obj in session.objects
            ),
        }

    def restore(self, state):
        session = self.session
        player = session.player

        session.time = state["time"]
        player.x = state["x"]
        player.y = state["y"]
        player.vy = state["vy"]
        player.angle = state["angle"]
        player.on_ground = state["on_ground"]
        player.gravity = state["gravity"]
        player.form = self.get_form(state["form"])
        player.alive = True

        session.orb_buffer = state["orb_buffer"]
        session.state = "playing"
        session.events.clear()

        for obj, used in zip(
            session.objects,
            state["used"],
        ):
            obj.used = used

        return state["held"]

    def advance(self, state, hold):
        session = self.session

        previous_hold = self.restore(state)

        # Новое нажатие. Это важно для ORB.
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
            return {
                "complete": True,
                "time": session.time,
            }

        return self.snapshot(hold)

    @staticmethod
    def state_key(state):
        return (
            state["form"],
            state["gravity"],
            state["on_ground"],
            round(state["y"] / 4),
            round(state["vy"] / 20),
            state["held"],
            round(state["orb_buffer"] / 0.02),
            state["used"],
        )

    def target_height(self, state):
        session = self.session

        if state["form"] in FLYING_FORMS:
            # Для летающих форм сохраняем состояния в разных частях коридора.
            return (
                session.floor
                + physics.SHIP_CEILING / 2
            )

        if state["gravity"] < 0:
            return (
                session.floor
                + physics.SHIP_CEILING
                - state["y"]
            )

        return session.floor

    def reduce_states(self, states):
        if len(states) <= self.max_states:
            return states

        groups = {}

        for state in states:
            key = (
                state["form"],
                state["gravity"],
                state["on_ground"],
                int(state["y"] // BAND),
                state["used"],
                state["held"],
            )

            low, high = groups.get(
                key,
                (state, state),
            )

            if state["vy"] < low["vy"]:
                low = state

            if state["vy"] > high["vy"]:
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
                    abs(
                        state["y"]
                        - self.target_height(state)
                    ),
                    abs(state["vy"]),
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
        )

        if not nearby:
            nearby = "пустой участок"

        gravity = (
            "обычная"
            if player.gravity > 0
            else "перевёрнутая"
        )

        return (
            f"форма={player.form.name}, "
            f"гравитация={gravity}, "
            f"рядом={nearby}"
        )

    def run(self):
        initial = self.snapshot(False)
        frontier = [initial]

        farthest = initial

        while frontier:
            found = {}

            for state in frontier:
                for hold in (False, True):
                    new_state = self.advance(
                        state,
                        hold,
                    )

                    if new_state is None:
                        continue

                    if new_state.get("complete"):
                        return BotResult(
                            True,
                            new_state["time"],
                            100.0,
                        )

                    if new_state["time"] > farthest["time"]:
                        farthest = new_state

                    key = self.state_key(new_state)

                    old = found.get(key)

                    if old is None:
                        found[key] = new_state

            if not found:
                return BotResult(
                    False,
                    farthest["time"],
                    min(
                        100.0,
                        farthest["time"]
                        / self.session.duration
                        * 100,
                    ),
                    self.describe(farthest),
                )

            frontier = self.reduce_states(
                list(found.values())
            )

        return BotResult(
            False,
            farthest["time"],
            farthest["time"] / self.session.duration * 100,
            "нет доступных состояний",
        )


def check_level(
    level,
    form="cube",
    max_states=MAX_STATES,
):
    return Bot(
        level,
        form=form,
        max_states=max_states,
    ).run()


def main():
    from generator.level_format import Level

    if len(sys.argv) < 2:
        print(
            "Использование: "
            "python -m generator.bot_check "
            "<level.json> [cube|ship|ball|wave|ufo]"
        )
        raise SystemExit(1)

    level = Level.from_json(sys.argv[1])

    form = (
        sys.argv[2]
        if len(sys.argv) > 2
        else "cube"
    )

    result = check_level(level, form)

    if result.passed:
        print(f"[+] {level.name}: {result}")
    else:
        print(f"[!] {level.name}: {result}")
        raise SystemExit(2)


if __name__ == "__main__":
    main()