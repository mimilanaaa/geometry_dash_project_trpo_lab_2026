"""Общий масштаб интерфейса: шрифты и кнопки растягиваются вместе с окном.

Опорный размер — 1280x720. Коэффициент берётся по меньшей стороне, чтобы текст
и кнопки не вылезали за края на непропорциональном экране.
"""

BASE_WIDTH = 1280
BASE_HEIGHT = 720
factor = 1.0


def update(width, height):
    global factor
    if width > 0 and height > 0:
        factor = min(width / BASE_WIDTH, height / BASE_HEIGHT)
