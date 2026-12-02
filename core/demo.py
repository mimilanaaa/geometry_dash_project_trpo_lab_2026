"""Встроенный демо-уровень: все пять форм по очереди, без музыки.

Открывается через `python main.py --demo` и на карте, пока трек не выбран.
Координаты — как у генератора: пол y=100, потолок на 550 выше, 500 px/с.
"""

from core import physics
from generator.level_format import Level, Obstacle, Portal, ObjectType, FormType

SPEED = physics.DEFAULT_SPEED
FLOOR = physics.DEFAULT_FLOOR
BLOCK = physics.BLOCK
CELLS = int(physics.SHIP_CEILING // BLOCK)   # клеток между полом и потолком
CEILING = FLOOR + physics.SHIP_CEILING

# (время портала, форма); уровень начинается кубом
SECTIONS = [
    (5.0, FormType.SHIP),
    (9.0, FormType.BALL),
    (13.0, FormType.WAVE),
    (17.0, FormType.UFO),
    (21.0, FormType.CUBE),
]
DURATION = 25.0


class DemoBuilder:
    def __init__(self):
        self.level = Level(name="Демо-уровень", bpm=120.0, duration=DURATION, track_name="Без трека")

    def add(self, kind, time, y, flip=False):
        props = {"flip": True} if flip else {}
        self.level.obstacles.append(Obstacle(x=time * SPEED, y=y, time=time, type=kind, properties=props))

    def spike(self, time, ceiling=False):
        if ceiling:
            self.add(ObjectType.SPIKE, time, CEILING - BLOCK, flip=True)
        else:
            self.add(ObjectType.SPIKE, time, FLOOR)

    def block(self, time, cell):
        self.add(ObjectType.BLOCK, time, FLOOR + cell * BLOCK)

    def gate(self, time, low, gap):
        """Стена во всю высоту с проходом в клетках [low, low + gap)."""
        for cell in range(CELLS):
            if not low <= cell < low + gap:
                self.block(time, cell)

    def portal(self, time, form):
        self.level.portals.append(Portal(x=time * SPEED, y=FLOOR, time=time, target_form=form))

    def build(self):
        # куб: шипы, блок, двойной шип
        self.spike(1.5)
        self.spike(2.5)
        self.block(3.3, 0)
        self.spike(4.1)
        self.spike(4.1 + 0.09)

        # корабль: ворота то ниже, то выше
        for i, low in enumerate((2, 4, 6, 4, 2)):
            self.gate(5.9 + i * 0.6, low, 5)

        # шар: шипы то на полу, то на потолке — надо перекатываться
        self.spike(10.0)
        self.spike(10.1)
        self.spike(11.3, ceiling=True)
        self.spike(11.4, ceiling=True)
        self.spike(12.5)

        # волна: узкие ворота змейкой
        for i, low in enumerate((1, 4, 6, 3, 1, 4)):
            self.gate(13.8 + i * 0.5, low, 4)

        # НЛО: ворота, через которые надо подпрыгивать
        for i, low in enumerate((1, 3, 5, 3, 1)):
            self.gate(17.9 + i * 0.65, low, 4)

        # снова куб
        self.spike(22.0)
        self.block(23.0, 0)
        self.spike(23.9)

        for time, form in SECTIONS:
            self.portal(time, form)

        self.level.obstacles.sort(key=lambda o: (o.x, o.y))
        return self.level


def make_demo_level():
    return DemoBuilder().build()
