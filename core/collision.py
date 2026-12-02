from core import physics

HALF = physics.BLOCK / 2


def overlaps(a, b):
    return (
        a[0] < b[1]
        and a[1] > b[0]
        and a[2] < b[3]
        and a[3] > b[2]
    )


def block_box(obj):
    return (
        obj.x - HALF,
        obj.x + HALF,
        obj.y,
        obj.y + physics.BLOCK,
    )


def spike_box(obj):
    width = physics.SPIKE_HALF_WIDTH

    if obj.flip:
        top = obj.y + physics.BLOCK
        return (
            obj.x - width,
            obj.x + width,
            top - physics.SPIKE_HEIGHT,
            top,
        )

    return (
        obj.x - width,
        obj.x + width,
        obj.y,
        obj.y + physics.SPIKE_HEIGHT,
    )


def pad_box(obj):
    return (
        obj.x - HALF,
        obj.x + HALF,
        obj.y,
        obj.y + physics.BLOCK * 0.3,
    )


def touches_orb(player, obj):
    left, right, bottom, top = player.hitbox()

    cx = obj.x
    cy = obj.y + physics.BLOCK / 2

    nearest_x = max(left, min(cx, right))
    nearest_y = max(bottom, min(cy, top))

    dx = nearest_x - cx
    dy = nearest_y - cy

    return dx * dx + dy * dy <= physics.ORB_RADIUS ** 2


def stand_on_top(player, box):
    player.y = box[3]

    if player.vy < 0:
        player.vy = 0

    if player.gravity > 0:
        player.on_ground = True


def stand_under(player, box):
    player.y = box[2] - player.height

    if player.vy > 0:
        player.vy = 0

    if player.gravity < 0:
        player.on_ground = True


def resolve_block(player, obj):
    box = block_box(obj)
    hb = player.hitbox()

    if not overlaps(hb, box):
        return None

    # Волна не стоит на блоках и не скользит по ним.
    if not player.form.can_land:
        return "dead"

    # Куб может приземлиться на верх блока только при движении вниз.
    on_top = (
        hb[2] >= box[3] - physics.SNAP
        and player.vy <= 0
    )

    # При перевёрнутой гравитации опора находится снизу блока.
    under = (
        hb[3] <= box[2] + physics.SNAP
        and player.vy >= 0
    )

    if player.gravity > 0:
        if on_top:
            stand_on_top(player, box)
            return "land"

        if player.form.can_bonk and player.vy > 0:
            # Корабль может удариться о нижнюю сторону блока.
            if hb[3] <= box[2] + physics.SNAP:
                stand_under(player, box)
                return "bonk"

    else:
        if under:
            stand_under(player, box)
            return "land"

        if player.form.can_bonk and player.vy < 0:
            if hb[2] >= box[3] - physics.SNAP:
                stand_on_top(player, box)
                return "bonk"

    return "dead"