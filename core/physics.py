"""Физические константы игры. Единицы: пиксели и секунды.

Координаты мира совпадают с форматом уровня (generator/level_format.py):
x объекта — его центр, y — нижняя грань. Скорость прокрутки берётся
из самого уровня (x / time), у генератора это 500 px/с.
"""

STEP = 1 / 240
MAX_FRAME = 1 / 20

BLOCK = 50
DEFAULT_SPEED = 500.0
DEFAULT_FLOOR = 100.0

JUMP_LEAD_TIME = 0.20

CUBE_GRAVITY = 5000.0
CUBE_JUMP_SPEED = 1050.0
CUBE_MAX_FALL = 1500.0
CUBE_SPIN = 430.0

SHIP_HEIGHT = 30
SHIP_LIFT = 2400.0
SHIP_GRAVITY = 2000.0
SHIP_MAX_SPEED = 700.0
SHIP_CEILING = 550.0

BALL_GRAVITY = 4500.0
BALL_FLIP_SPEED = 350.0
BALL_MAX_FALL = 1500.0
BALL_SPIN = 900.0

WAVE_SIZE = 24

UFO_HEIGHT = 40
UFO_GRAVITY = 2800.0
UFO_JUMP_SPEED = 700.0
UFO_MAX_FALL = 800.0

PRESS_BUFFER = 0.12

GRAVITY_PORTAL_DAMP = 0.5

SNAP = 12
SPIKE_HALF_WIDTH = 10
SPIKE_HEIGHT = 30
PAD_SPEED = 1400.0
ORB_SPEED = 1050.0
ORB_RADIUS = 30
