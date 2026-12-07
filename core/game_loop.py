import bisect

from core import physics
from core import collision
from core.player import Player, form_class, make_form


def value_of(item):
    if hasattr(item, "value"):
        return item.value
    return str(item)


def find_speed(level):
    objects = list(level.obstacles) + list(level.portals)

    for obj in objects:
        if obj.time > 0 and obj.x > 0:
            return obj.x / obj.time

    return physics.DEFAULT_SPEED


def find_floor(level):
    # Пол — фиксированная координата игровой сцены.
    # Не вычисляем его по препятствиям: иначе перевёрнутые секции
    # и уровни без обычных шипов могут сдвинуть пол вверх.
    return physics.DEFAULT_FLOOR


class LevelObject:
    __slots__ = (
        "kind", "x", "y", "time",
        "target", "used", "flip", "props"
    )

    def __init__(
        self,
        kind,
        x,
        y,
        time,
        target=None,
        props=None,
    ):
        self.kind = kind
        self.x = x
        self.y = y
        self.time = time
        self.target = target
        self.used = False
        self.props = props or {}
        self.flip = bool(self.props.get("flip", False))


class Checkpoint:
    """Контрольная точка режима практики: снимок всего, что меняется по ходу забега."""

    __slots__ = (
        "time", "x", "y", "vy", "angle",
        "on_ground", "gravity", "form", "used"
    )

    def __init__(self, session):
        player = session.player
        self.time = session.time
        self.x = player.x
        self.y = player.y
        self.vy = player.vy
        self.angle = player.angle
        self.on_ground = player.on_ground
        self.gravity = player.gravity
        self.form = player.form.name
        # Какие порталы, батуты и кольца уже сработали: после возврата
        # к точке те, что дальше неё, должны сработать снова.
        self.used = [obj.used for obj in session.objects]


class GameSession:
    def __init__(self, level, form="cube"):
        self.level = level
        self.speed = find_speed(level)
        self.floor = find_floor(level)
        self.ceiling = self.floor + physics.SHIP_CEILING
        self.duration = max(float(level.duration), 1.0)

        self.lead = physics.JUMP_LEAD_TIME * self.speed

        objects = []

        for obstacle in level.obstacles:
            objects.append(
                LevelObject(
                    value_of(obstacle.type),
                    obstacle.x,
                    obstacle.y,
                    obstacle.time,
                    props=getattr(obstacle, "properties", None),
                )
            )

        for portal in level.portals:
            kind = value_of(
                getattr(portal, "type", "form")
            )

            if kind == "gravity_flip":
                objects.append(
                    LevelObject(
                        "gravity",
                        portal.x,
                        self.floor,
                        portal.time,
                        -1,
                    )
                )

            elif kind == "gravity_normal":
                objects.append(
                    LevelObject(
                        "gravity",
                        portal.x,
                        self.floor,
                        portal.time,
                        1,
                    )
                )

            else:
                objects.append(
                    LevelObject(
                        "portal",
                        portal.x,
                        self.floor,
                        portal.time,
                        value_of(portal.target_form),
                    )
                )

        objects.sort(key=lambda obj: obj.x)

        self.objects = objects
        self.xs = [obj.x for obj in objects]

        self.player = Player(
            form,
            self.floor,
            self.speed,
        )

        self.player.x = -self.lead

        self.gravity_marks = [
            (obj.x, obj.target)
            for obj in objects
            if obj.kind == "gravity"
        ]

        self.ceiling_spans = self.find_ceiling_spans()

        self.time = 0.0
        self.state = "playing"

        self.holding = False
        self.orb_buffer = 0.0
        self.accum = 0.0
        self.events = []

        # Режим практики: после смерти забег продолжается
        # с последней контрольной точки, а без них — с начала.
        self.checkpoints = []
        self.start = Checkpoint(self)

    def find_ceiling_spans(self):
        spans = []

        form = self.player.form.name
        gravity = 1
        # Если начальная форма с потолком, он есть с самого начала уровня.
        start = (
            float("-inf")
            if self.player.form.has_ceiling
            else None
        )

        for obj in self.objects:
            if obj.kind == "portal":
                form = obj.target

            elif obj.kind == "gravity":
                gravity = obj.target

            else:
                continue

            enabled = (
                form_class(form).has_ceiling
                or gravity < 0
            )

            if enabled and start is None:
                start = obj.x

            elif not enabled and start is not None:
                spans.append((start, obj.x))
                start = None

        if start is not None:
            spans.append((start, float("inf")))

        return spans

    def has_ceiling(self):
        return (
            self.player.form.has_ceiling
            or self.player.gravity < 0
        )

    def gravity_at(self, x):
        """Гравитация, которую задают гравитационные порталы до точки x."""
        gravity = 1

        for mark_x, target in self.gravity_marks:
            if mark_x > x:
                break
            gravity = target

        return gravity

    def percent(self):
        return max(
            0.0,
            min(100.0, self.time / self.duration * 100),
        )

    def press(self):
        # Новое нажатие помнится недолго: его берут шар, НЛО и кольца ORB.
        self.orb_buffer = physics.PRESS_BUFFER

    def update(self, dt, holding):
        if self.state != "playing":
            return

        self.holding = holding

        dt = max(0.0, dt)
        dt = min(dt, physics.MAX_FRAME)

        self.accum += dt

        while (
            self.accum >= physics.STEP
            and self.state == "playing"
        ):
            self.accum -= physics.STEP
            self.step(physics.STEP)

    def step(self, dt):
        if self.state != "playing":
            return

        player = self.player

        self.time += dt

        if self.orb_buffer > 0:
            self.orb_buffer = max(
                0.0,
                self.orb_buffer - dt,
            )

        # Форма использует состояние опоры с предыдущего шага.
        if (
            self.orb_buffer > 0
            and player.form.click(player)
        ):
            self.orb_buffer = 0.0

        player.form.update(
            player,
            self.holding,
            dt,
        )

        player.on_ground = False

        player.y += player.vy * dt

        player.x = (
            self.time * self.speed
            - self.lead
        )

        # Пол.
        if player.y <= self.floor:
            player.y = self.floor

            if player.vy < 0:
                player.vy = 0

            if player.gravity > 0:
                player.on_ground = True

        # Потолок.
        if (
            self.has_ceiling()
            and player.y + player.height >= self.ceiling
        ):
            player.y = self.ceiling - player.height

            if player.vy > 0:
                player.vy = 0

            if player.gravity < 0:
                player.on_ground = True

        reach = physics.BLOCK * 1.5

        lo = bisect.bisect_left(
            self.xs,
            player.x - reach,
        )
        hi = bisect.bisect_right(
            self.xs,
            player.x + reach,
        )

        for obj in self.objects[lo:hi]:
            self.touch(obj)

            if self.state != "playing":
                return

        if self.time >= self.duration:
            self.state = "complete"
            self.events.append(("complete", None))

    def touch(self, obj):
        player = self.player
        kind = obj.kind

        if kind == "spike":
            if collision.overlaps(
                player.hitbox(),
                collision.spike_box(obj),
            ):
                self.die()

        elif kind == "block":
            result = collision.resolve_block(
                player,
                obj,
            )

            if result == "dead":
                self.die()

        elif kind == "portal":
            if not obj.used and player.x >= obj.x:
                obj.used = True
                player.change_form(obj.target)
                # Шар сам переворачивает гравитацию; дальше уровень
                # рассчитан на ту, что задали гравитационные порталы.
                player.change_gravity(self.gravity_at(obj.x))
                self.events.append(("portal", obj.target))

        elif kind == "gravity":
            if not obj.used and player.x >= obj.x:
                obj.used = True
                player.change_gravity(obj.target)
                self.events.append(("gravity", obj.target))

        elif kind == "pad":
            if (
                not obj.used
                and player.form.name == "cube"
                and collision.overlaps(
                    player.hitbox(),
                    collision.pad_box(obj),
                )
            ):
                obj.used = True
                player.vy = physics.PAD_SPEED * player.gravity
                player.on_ground = False
                self.events.append(("pad", None))

        elif kind == "orb":
            if (
                not obj.used
                and self.orb_buffer > 0
                and player.form.name == "cube"
                and collision.touches_orb(player, obj)
            ):
                obj.used = True
                self.orb_buffer = 0.0
                player.vy = physics.ORB_SPEED * player.gravity
                player.on_ground = False
                self.events.append(("orb", None))

    def die(self):
        if self.state != "playing":
            return

        self.state = "dead"
        self.player.alive = False
        self.events.append(("death", None))

    # --- режим практики ---

    def add_checkpoint(self):
        """Ставит контрольную точку там, где сейчас игрок. Мёртвому — нельзя."""
        if self.state != "playing":
            return False

        self.checkpoints.append(Checkpoint(self))
        return True

    def remove_checkpoint(self):
        """Убирает последнюю точку: после смерти вернёт к предыдущей."""
        if not self.checkpoints:
            return False

        self.checkpoints.pop()
        return True

    def respawn(self):
        """Возвращает забег к последней контрольной точке, а если её нет — к началу."""
        if self.checkpoints:
            point = self.checkpoints[-1]
        else:
            point = self.start

        player = self.player

        self.time = point.time
        player.x = point.x
        player.y = point.y
        player.vy = point.vy
        player.angle = point.angle
        player.on_ground = point.on_ground
        player.gravity = point.gravity
        player.form = make_form(point.form)
        player.alive = True

        for obj, used in zip(self.objects, point.used):
            obj.used = used

        self.accum = 0.0
        self.orb_buffer = 0.0
        self.events.clear()
        self.state = "playing"