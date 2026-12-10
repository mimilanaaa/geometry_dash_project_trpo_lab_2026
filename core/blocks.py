"""Блоки форм: уровень — цепочка участков «куб», «корабль», «перевёрнутый куб» и т. д.

Генератор записывает блоки в уровень (Level.sections). У старых уровней без них
(сохранённые раньше, демо) блоки восстанавливаются по порталам: новый блок
начинается на каждом портале, который меняет форму или гравитацию.

Перед забегом игрок выбирает форму, и уровень переставляется (arrange) так, чтобы
начаться с первого блока этой формы, — иначе, например, корабль просто летел бы
над шипами кубического блока. Блоки идут по кругу и сдвигаются на целое число
битов, поэтому формы чередуются как задумал генератор, а препятствия остаются
в ритме музыки.
"""

import bisect
import math
from dataclasses import replace

from core.game_loop import find_speed
from core.player import FORMS
from generator.level_format import Level, Portal, Section, FormType, PortalType

UPSIDE = "upside"      # куб при перевёрнутой гравитации
INTRO = 1.5            # как у генератора: раньше этого первый блок не начинается
LEAD_IN = 0.7          # пустое место до первого объекта и после последнего у восстановленных блоков
EDGE = 0.05            # портал ближе этого к границе блока — портал стыка, он строится заново
PORTAL_Y = 300.0       # высота портала как у генератора; в игре не используется


def form_of(kind):
    """Форма, которой играется блок."""
    return "cube" if kind == UPSIDE else kind


def gravity_of(kind):
    """Гравитация в блоке: 1 — обычная, -1 — перевёрнутая."""
    return -1 if kind == UPSIDE else 1


def _value(item):
    return getattr(item, "value", item)


def find_sections(level):
    """Блоки уровня по порядку: записанные генератором или восстановленные по порталам."""
    if level.sections:
        return list(level.sections)
    return infer_sections(level)


def infer_sections(level):
    times = [obj.time for obj in level.obstacles] + [portal.time for portal in level.portals]
    if not times:
        return []

    start = max(0.0, min(INTRO, min(times) - LEAD_IN))
    end = min(max(times) + LEAD_IN, max(float(level.duration), max(times)))

    sections = []
    kind = "cube"          # уровень без блоков начинается кубом
    form = "cube"
    gravity = 1

    for portal in sorted(level.portals, key=lambda p: p.time):
        portal_type = _value(portal.type)
        if portal_type == "gravity_flip":
            gravity = -1
        elif portal_type == "gravity_normal":
            gravity = 1
        else:
            form = _value(portal.target_form)

        new_kind = UPSIDE if form == "cube" and gravity < 0 else form
        if new_kind == kind:
            continue
        if portal.time > start:
            sections.append(Section(kind, start, portal.time))
            start = portal.time
        kind = new_kind

    sections.append(Section(kind, start, max(end, start)))
    return sections


def first_block(sections, form):
    """Номер первого блока формы form; перевёрнутый куб блоком куба не считается."""
    for index, section in enumerate(sections):
        if section.kind == form:
            return index
    return None


def forms_in_level(level):
    """Формы, с которых можно начать уровень: у каждой есть свой блок.

    В пустом уровне переставлять нечего — подходит любая форма.
    """
    sections = find_sections(level)
    if not sections:
        return list(FORMS)
    kinds = {section.kind for section in sections}
    return [form for form in FORMS if form in kinds]


def block_order(level, form):
    """Виды блоков в том порядке, в каком их пройдёт игрок, начав формой form.

    Блоки идут по кругу с первого блока этой формы; одинаковые соседи склеиваются.
    """
    sections = find_sections(level)
    index = first_block(sections, form) or 0
    order = []
    for section in sections[index:] + sections[:index]:
        if not order or order[-1] != section.kind:
            order.append(section.kind)
    return order


def arrange(level, form):
    """Уровень, который начинается с первого блока формы form.

    Блоки идут по кругу: всё, что было до этого блока, уезжает в конец. Если уровень
    и так начинается с него или такого блока нет, возвращается сам level.
    """
    sections = find_sections(level)
    index = first_block(sections, form)
    if not index:
        return level

    order = sections[index:] + sections[:index]
    shifts = block_shifts(level, sections, order)
    speed = find_speed(level)
    starts = [section.start for section in sections]

    def shift_of(time):
        # объект принадлежит блоку, в который попадает его время
        original = max(0, min(len(sections) - 1, bisect.bisect_right(starts, time) - 1))
        return shifts[(original - index) % len(sections)]

    obstacles = []
    for obstacle in level.obstacles:
        shift = shift_of(obstacle.time)
        obstacles.append(replace(obstacle, x=obstacle.x + shift * speed, time=obstacle.time + shift,
                                 properties=dict(obstacle.properties)))

    # Порталы на стыках блоков строятся заново, остальные едут вместе со своим блоком.
    edges = starts + [sections[-1].end]
    portals = []
    for portal in level.portals:
        if any(abs(portal.time - edge) <= EDGE for edge in edges):
            continue
        shift = shift_of(portal.time)
        portals.append(replace(portal, x=portal.x + shift * speed, time=portal.time + shift))

    moved = [Section(s.kind, s.start + shift, s.end + shift) for s, shift in zip(order, shifts)]
    portals += joint_portals(moved, form, speed)

    obstacles.sort(key=lambda obj: (obj.x, obj.y))
    portals.sort(key=lambda portal: portal.x)

    return Level(
        name=level.name,
        bpm=level.bpm,
        duration=level.duration,
        author=level.author,
        track_name=level.track_name,
        track_hash=level.track_hash,
        obstacles=obstacles,
        portals=portals,
        sections=merge_sections(moved),
    )


def block_shifts(level, sections, order):
    """На сколько секунд сдвинуть каждый блок из order, чтобы они встали подряд.

    Блоки генератора стоят на битах, и сдвиг между ними уже кратен биту. У
    восстановленных блоков сдвиг округляется вверх до целого числа битов по BPM
    уровня: так препятствия остаются в ритме, а блоки не наезжают друг на друга.
    """
    beat = 60.0 / level.bpm if level.bpm > 0 else 0.0
    aligned = bool(level.sections)
    shifts = []
    cursor = sections[0].start
    for section in order:
        shift = cursor - section.start
        if not aligned and beat > 0:
            shift = math.ceil(shift / beat - 1e-6) * beat
        shifts.append(shift)
        cursor = section.end + shift
    return shifts


def joint_portals(moved, form, speed):
    """Порталы, которые переводят игрока в форму и гравитацию каждого блока."""
    portals = []
    state = (form, 1)

    def switch(new, time):
        x = time * speed
        if new[1] != state[1]:
            kind = PortalType.GRAVITY_FLIP if new[1] < 0 else PortalType.GRAVITY_NORMAL
            portals.append(Portal(x=x, y=PORTAL_Y, time=time, type=kind))
        if new[0] != state[0]:
            portals.append(Portal(x=x, y=PORTAL_Y, time=time, target_form=FormType(new[0])))

    for section in moved:
        new = (form_of(section.kind), gravity_of(section.kind))
        switch(new, section.start)
        state = new

    # Как у генератора: после последнего блока игрок снова обычный куб.
    switch(("cube", 1), moved[-1].end)
    return portals


def merge_sections(sections):
    merged = []
    for section in sections:
        if merged and merged[-1].kind == section.kind:
            merged[-1] = Section(section.kind, merged[-1].start, section.end)
        else:
            merged.append(section)
    return merged
