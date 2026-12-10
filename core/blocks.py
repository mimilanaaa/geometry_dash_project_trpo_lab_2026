"""Блоки форм: уровень — цепочка участков «куб», «корабль», «перевёрнутый куб» и т. д.

Генератор записывает блоки в уровень (Level.sections). У старых уровней без них
(сохранённые раньше, демо) блоки восстанавливаются по порталам: новый блок
начинается на каждом портале, который меняет форму или гравитацию.
"""

from core.player import FORMS
from generator.level_format import Section

UPSIDE = "upside"      # куб при перевёрнутой гравитации
INTRO = 1.5            # как у генератора: раньше этого первый блок не начинается
LEAD_IN = 0.7          # пустое место до первого объекта и после последнего у восстановленных блоков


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
