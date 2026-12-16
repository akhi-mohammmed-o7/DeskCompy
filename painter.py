"""Draw the buddy, its little desk, and the plate beneath it.

Eight characters are drawn in vectors, so the app stays image-free and every
one of them can blink, breathe, slump, and bounce. A dropped image in
``assets`` still replaces the body and leaves the glow, focus ring, dew drop,
mirror particles, and caption in place.
"""

from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)

from activity import AWAY, CHILL, GAMING, STUDY, WORK
from characters import Character, get as get_character
from reactions import Mirror
from rewards import BY_KEY as ACCESSORY_BY_KEY
from states import CALM, FOCUS, SCATTER, SLEEPING, WORKING
from theme import PALETTES, NATURAL, recolour, tinted_palette

CANVAS_W = 196
CANVAS_H = 232
BODY_Y = 86
PLATE_MARGIN = 14


def _mood(visual: str, activity: str, phase: float, typing: float) -> str:
    """Choose a face that follows the buddy's pace instead of staying fixed."""
    if visual == SLEEPING:
        return "sleep"
    if visual == FOCUS:
        return "serious"
    if activity in (STUDY, WORK):
        return "serious"
    if activity == GAMING or visual == SCATTER:
        return "excited" if math.sin(phase * 1.7) > 0.0 else "happy"
    if typing > 0.55 or math.sin(phase * 0.16) > 0.94:
        return "curious"
    return "happy"


def _mood_mouth(
    painter: QPainter,
    cx: float,
    cy: float,
    mood: str,
    trim: tuple[int, int, int],
    accent: tuple[int, int, int],
    width: float = 14.0,
) -> None:
    """A tiny mouth (and tears) for the current mood."""
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if mood == "happy":
        painter.setPen(QPen(_qc(trim, 220), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(QRectF(cx - width / 2, cy - 2, width, 8), 200 * 16, 140 * 16)
    elif mood == "excited":
        painter.setPen(QPen(_qc(trim, 220), 1.0))
        painter.setBrush(_qc(accent, 245))
        painter.drawEllipse(QRectF(cx - width * 0.28, cy - 2, width * 0.56, 7.0))
    elif mood == "curious":
        painter.setPen(QPen(_qc(trim, 225), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(QRectF(cx - width / 2, cy - 2, width * 0.75, 6), 205 * 16, 120 * 16)
    elif mood == "sleep":
        painter.setPen(QPen(_qc(trim, 180), 1.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(QRectF(cx - width * 0.28, cy - 1, width * 0.56, 4), 195 * 16, 145 * 16)
    elif mood == "serious":
        painter.setPen(QPen(_qc(trim, 220), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(cx - width / 2 + 1, cy), QPointF(cx + width / 2 - 1, cy))
    elif mood in ("sad", "cry"):
        painter.setPen(QPen(_qc(trim, 220), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(QRectF(cx - width / 2, cy - 6, width, 8), 20 * 16, 140 * 16)
        if mood == "cry":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_qc(accent, 190))
            for sign in (-1, 1):
                painter.drawEllipse(QPointF(cx + sign * (width / 2 - 1), cy + 5), 1.4, 2.4)


def _qc(rgb: tuple[int, int, int], alpha: int) -> QColor:
    return QColor(rgb[0], rgb[1], rgb[2], max(0, min(255, alpha)))


def paint_scene(
    painter: QPainter,
    width: int,
    height: int,
    *,
    character: Character | str,
    visual: str,
    phase: float,
    glow: float,
    focus_progress: float,
    water_level: float | None,
    intention: str,
    sprite: QPixmap | None,
    palette: str,
    celebrate: float,
    clock_text: str | None,
    activity_label: str,
    activity: str = CHILL,
    mirror_typing: float = 0.0,
    mirror_clicking: float = 0.0,
    look_x: float = 0.0,
    look_y: float = 0.0,
    mirror: Mirror | None = None,
    history: list[tuple[str, float, bool]] | None = None,
    display_name: str | None = None,
    animate: bool = True,
    spin: float = 0.0,
    sparkle: float = 0.0,
    gesture: str = "",
    gesture_t: float = 0.0,
    coat: str = NATURAL,
    accessory: str = "",
    perf_line: str = "",
) -> None:
    buddy = get_character(character if isinstance(character, str) else character.key)
    colors = PALETTES.get(palette, PALETTES["amber"])
    if coat != NATURAL:
        buddy = recolour(buddy, coat)
        colors = tinted_palette(colors, coat)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    cx = width / 2
    cy = float(BODY_Y)
    if visual == SCATTER:
        cx += math.sin(phase * 5.0) * 1.4

    breath = 1.0 + 0.016 * math.sin(phase * 0.65)
    if visual == SLEEPING:
        breath = 1.0 + 0.008 * math.sin(phase * 0.45)
    squash_x = 1.0 + 0.07 * mirror_clicking
    squash_y = 1.0 - 0.05 * mirror_clicking

    painter.save()
    painter.translate(cx, cy)
    painter.scale(breath * squash_x, breath * squash_y)
    painter.translate(-cx, -cy)

    _draw_shadow(painter, cx, cy + 46, visual)
    _draw_halo(painter, cx, cy + 4, colors, visual, glow, celebrate)
    shift_x, shift_y, opacity = _idle_motion(buddy.body_shape, phase, visual, animate)
    gesture_tilt, gesture_dip = _gesture_body(gesture, gesture_t)
    shift_y += gesture_dip
    painter.save()
    painter.translate(shift_x, shift_y)
    if spin:
        # A somersault or a shimmy turns the body, never the plate beneath it.
        painter.translate(cx, cy)
        painter.rotate(spin)
        painter.translate(-cx, -cy)
    if gesture_tilt:
        painter.translate(cx, cy + 20)
        painter.rotate(gesture_tilt)
        painter.translate(-cx, -(cy + 20))
    if gesture == "flicker":
        # A ghost mid-haunt fades in and out of the room.
        opacity *= 0.55 + 0.45 * abs(math.sin(gesture_t * math.tau * 2.5))
    if opacity < 1.0:
        painter.setOpacity(opacity)
    show_prop = visual != FOCUS and activity in (STUDY, WORK, GAMING)
    # Neckwear would otherwise draw straight across the book or laptop.
    neckwear = accessory in ("scarf", "bow_tie", "medal")
    if sprite is not None and not sprite.isNull():
        _draw_sprite(painter, cx, cy, sprite)
    else:
        if accessory and _accessory_style(accessory) == "back":
            _draw_accessory(painter, buddy, colors, cx, cy, accessory, phase)
        if buddy.body_shape == "moth":
            _draw_flight_trail(painter, buddy, colors, cx, cy, phase, animate, visual)
        # A flutter really does beat the wings faster, not just wobble the perch.
        body_phase = phase
        if gesture == "flutter" and buddy.body_shape in ("moth", "owl"):
            body_phase = phase * 2.8
        _draw_character(
            painter,
            buddy,
            colors,
            cx,
            cy + 2,
            visual,
            body_phase,
            glow,
            mirror_typing,
            _mood(visual, activity, phase, mirror_typing),
            look_x=look_x,
            look_y=look_y,
        )
        if neckwear and show_prop:
            # Lift the collar to the neck and tuck its lower half behind the prop.
            _draw_accessory(
                painter,
                buddy,
                colors,
                cx,
                cy,
                accessory,
                phase,
                lift=18.0 if accessory == "medal" else 14.0,
            )
        if show_prop:
            _draw_prop(painter, activity, buddy, colors, cx, cy + 32, phase)
        _draw_idle_extras(painter, buddy, colors, cx, cy, phase, animate, visual)
        if gesture:
            _draw_gesture(painter, buddy, colors, cx, cy, gesture, gesture_t, phase)
        if accessory and _accessory_style(accessory) != "back":
            if not (neckwear and show_prop):
                _draw_accessory(painter, buddy, colors, cx, cy, accessory, phase)
        if visual == FOCUS:
            # Locked in: a held pocket watch instead of the usual desk prop.
            _draw_focus_watch(painter, buddy, colors, cx, cy, focus_progress, phase)
    painter.restore()
    if sparkle > 0.02:
        _draw_trick_sparkles(painter, cx, cy, colors, sparkle, phase)
    if visual == FOCUS or focus_progress > 0:
        _draw_ring(painter, cx, cy, colors, focus_progress, celebrate)
    elif celebrate > 0:
        _draw_burst(painter, cx, cy, colors, celebrate)
    if water_level is not None:
        _draw_dew(painter, cx, cy, water_level, phase)
    painter.restore()

    if mirror is not None:
        mirror.draw(painter, cx, cy + 10, buddy.accent, colors["text"])

    _draw_caption(
        painter,
        width,
        height,
        colors,
        buddy,
        activity_label,
        intention,
        clock_text,
        history,
        display_name or buddy.name,
        perf_line=perf_line,
    )


# --------------------------------------------------------------------------
# Idle business
# --------------------------------------------------------------------------


# One short "something happens" window per slow cycle. The phase already moves
# at a different speed per mood, so this reads as an occasional fidget rather
# than a metronome.
def _gesture_rise(progress: float) -> float:
    return math.sin(math.pi * min(1.0, max(0.0, progress)))


def _gesture_body(gesture: str, progress: float) -> tuple[float, float]:
    """Small whole-body travel that makes a gesture read as an action.

    Returns ``(tilt_degrees, dip_pixels)``. The character-specific overlay is
    drawn by :func:`_draw_gesture`; this part just leans the body into it.
    """
    if not gesture:
        return 0.0, 0.0
    rise = _gesture_rise(progress)
    beat = progress * math.tau
    if gesture == "flutter":
        # Hovering: a little lift plus a fast wing beat.
        return 0.0, -6.0 * rise - 1.6 * rise * math.sin(beat * 8.0)
    if gesture == "groom":
        # Head down to the paw, in three unhurried licks.
        return 5.5 * math.sin(beat * 3.0) * rise, 1.8 * rise
    if gesture == "splash":
        return 0.0, -2.0 * abs(math.sin(beat * 2.0)) * rise
    if gesture == "croak":
        return 0.0, 1.2 * abs(math.sin(beat * 3.0)) * rise
    if gesture == "binky":
        # A bunny's happy twist-hop: up, flick, down again.
        return 8.0 * math.sin(beat) * rise, -9.0 * abs(math.sin(beat * 2.0)) * rise
    if gesture == "groove":
        # A continuous two-beat sway, not a one-shot trick envelope.
        return 3.2 * math.sin(beat), -2.6 * abs(math.sin(beat * 2.0))
    return 0.0, 0.0


# --------------------------------------------------------------------------
# Accessories (earned in the wardrobe)
# --------------------------------------------------------------------------

# Where a hat sits, as (dy from the body centre, scale).
_HEAD_ANCHOR: dict[str, tuple[float, float]] = {
    "moth": (-30.0, 0.70),
    "cat": (-40.0, 0.95),
    "dog": (-38.0, 0.95),
    "bunny": (-26.0, 0.84),
    "owl": (-36.0, 1.0),
    "frog": (-36.0, 0.76),
    "ghost": (-38.0, 0.78),
    "axolotl": (-34.0, 0.78),
}

# Eye line, as (dy from centre, half the distance between the eyes).
_EYE_LINE: dict[str, tuple[float, float]] = {
    "moth": (-14.5, 5.5),
    "cat": (-24.0, 12.0),
    "dog": (-17.0, 14.0),
    "bunny": (-4.0, 13.0),
    "owl": (-11.0, 14.0),
    "frog": (-28.0, 16.0),
    "ghost": (-22.0, 11.0),
    "axolotl": (-23.0, 12.0),
}

_GOLD = (244, 198, 96)
_CREAM = (252, 246, 232)
_RED = (216, 92, 92)
_INK = (38, 30, 44)


def _accessory_style(key: str) -> str:
    item = ACCESSORY_BY_KEY.get(key)
    return item.style if item is not None else ""


def _draw_accessory(
    painter: QPainter,
    buddy: Character,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    key: str,
    phase: float,
    lift: float = 0.0,
) -> None:
    """Hats, glasses, neckwear and capes, anchored to the body shape."""
    item = ACCESSORY_BY_KEY.get(key)
    if item is None or item.key == "none":
        return
    shape = buddy.body_shape
    head_dy, head_scale = _HEAD_ANCHOR.get(shape, (-30.0, 0.9))
    eye_dy, eye_gap = _EYE_LINE.get(shape, (-18.0, 12.0))
    accent = buddy.accent
    glow = colors["edge"]

    if item.key == "streak_cape":
        painter.setPen(QPen(_qc(_GOLD, 150), 1.0))
        painter.setBrush(_qc((46, 52, 104), 240))
        cape = QPainterPath()
        cape.moveTo(cx - 27, cy - 8)
        cape.lineTo(cx + 27, cy - 8)
        cape.lineTo(cx + 44, cy + 40)
        for step in range(4):
            x = cx + 44 - step * 22
            cape.quadTo(x - 5.5, cy + 45, x - 11, cy + 40)
        cape.closeSubpath()
        painter.drawPath(cape)
        painter.setPen(Qt.PenStyle.NoPen)
        for x, y, size in ((-14, 10, 1.3), (6, 18, 1.0), (22, 6, 1.2), (-2, 32, 0.9), (18, 31, 1.1)):
            painter.setBrush(_qc(_CREAM, 210))
            painter.drawEllipse(QPointF(cx + x, cy + y), size, size)
            painter.drawEllipse(QPointF(cx + x, cy + y), size * 0.4, size * 2.0)
        painter.setPen(QPen(_qc(_GOLD, 140), 0.9))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(cx - 26, cy - 10, 52, 12), 200 * 16, 140 * 16)
        return

    if item.key == "cape":
        painter.setPen(QPen(_qc(buddy.trim, 170), 1.1))
        painter.setBrush(_qc(_mix(buddy.accent, _RED, 0.55), 235))
        cape = QPainterPath()
        cape.moveTo(cx - 27, cy - 8)
        cape.lineTo(cx + 27, cy - 8)
        cape.lineTo(cx + 44, cy + 40)
        for step in range(4):
            x = cx + 44 - step * 22
            cape.quadTo(x - 5.5, cy + 45, x - 11, cy + 40)
        cape.closeSubpath()
        painter.drawPath(cape)
        painter.setPen(QPen(_qc(_CREAM, 150), 0.9))
        painter.drawArc(QRectF(cx - 26, cy - 10, 52, 12), 200 * 16, 140 * 16)
        return

    if item.key == "halo":
        pulse = 0.6 + 0.4 * math.sin(phase * 2.4)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(_GOLD, int(40 + 30 * pulse)))
        painter.drawEllipse(QRectF(cx - 26, cy - 62, 52, 16))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(_qc(_GOLD, int(190 + 50 * pulse)), 3.0))
        painter.drawEllipse(QRectF(cx - 20, cy - 60, 40, 10))
        return

    if item.style == "face":
        y = cy + eye_dy
        # Small faces (the moth) need small lenses; broad faces take wide ones.
        lens = max(5.4, min(9.0, eye_gap * 0.74))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if item.key == "glasses":
            painter.setPen(QPen(_qc(_INK, 210), 1.5))
            painter.setBrush(_qc(_CREAM, 34))
            for sign in (-1, 1):
                painter.drawEllipse(
                    QRectF(cx + sign * eye_gap - lens, y - lens, lens * 2, lens * 2)
                )
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(_qc(_INK, 200), 1.1))
            painter.drawLine(
                QPointF(cx - eye_gap + lens, y), QPointF(cx + eye_gap - lens, y)
            )
            for sign in (-1, 1):
                painter.drawLine(
                    QPointF(cx + sign * (eye_gap + lens), y - 1),
                    QPointF(cx + sign * (eye_gap + lens + 7), y - 5),
                )
        elif item.key == "monocle":
            painter.setPen(QPen(_qc(_GOLD, 240), 1.8))
            painter.setBrush(_qc(_CREAM, 45))
            painter.drawEllipse(
                QRectF(cx + eye_gap - lens - 1, y - lens - 1, (lens + 1) * 2, (lens + 1) * 2)
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(_qc(_GOLD, 160), 0.9))
            chain = QPainterPath()
            chain.moveTo(cx + eye_gap + lens + 1, y + 4)
            chain.cubicTo(cx + eye_gap + 16, y + 18, cx + 12, cy + 30, cx + 4, cy + 34)
            painter.drawPath(chain)
        elif item.key == "sunglasses":
            painter.setPen(QPen(_qc(_INK, 235), 1.3))
            painter.setBrush(_qc(_INK, 218))
            for sign in (-1, 1):
                shade = QPainterPath()
                shade.addRoundedRect(
                    QRectF(cx + sign * eye_gap - lens - 1.5, y - lens * 0.8, (lens + 1.5) * 2, lens * 1.55),
                    lens * 0.55,
                    lens * 0.55,
                )
                painter.drawPath(shade)
                painter.setPen(QPen(_qc(_INK, 230), 1.6))
                painter.drawLine(
                    QPointF(cx + sign * (eye_gap + lens + 1), y - lens * 0.4),
                    QPointF(cx + sign * (eye_gap + lens + 7), y - 5),
                )
            painter.setBrush(_qc(_CREAM, 40))
            painter.setPen(Qt.PenStyle.NoPen)
            for sign in (-1, 1):
                painter.drawEllipse(
                    QPointF(cx + sign * eye_gap - lens * 0.35, y - lens * 0.25),
                    1.2,
                    1.2,
                )
        return

    if item.style == "neck":
        neck = cy + 24 - lift
        if item.key == "bow_tie":
            painter.setPen(QPen(_qc(buddy.trim, 150), 0.9))
            painter.setBrush(_qc(_RED, 245))
            for sign in (-1, 1):
                wing = QPainterPath()
                wing.moveTo(cx, neck)
                wing.lineTo(cx + sign * 15, neck - 7)
                wing.lineTo(cx + sign * 15, neck + 7)
                wing.closeSubpath()
                painter.drawPath(wing)
            painter.setBrush(_qc(_mix(_RED, _INK, 0.3), 250))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QRectF(cx - 4, neck - 3.5, 8, 7))
        elif item.key == "scarf":
            painter.setPen(QPen(_qc(buddy.trim, 150), 0.9))
            painter.setBrush(_qc(_mix(_RED, glow, 0.25), 242))
            painter.drawRoundedRect(QRectF(cx - 28, neck - 7, 56, 9), 4.5, 4.5)
            tail = QPainterPath()
            tail.moveTo(cx + 16, neck)
            tail.lineTo(cx + 34, neck + 10)
            tail.quadTo(cx + 37, neck + 18, cx + 28, neck + 20)
            tail.lineTo(cx + 15, neck + 6)
            tail.closeSubpath()
            painter.setBrush(_qc(_mix(_RED, glow, 0.4), 238))
            painter.drawPath(tail)
            painter.setPen(QPen(_qc(_CREAM, 120), 0.8))
            for row in range(2):
                painter.drawLine(
                    QPointF(cx + 18, neck + 6 + row * 5),
                    QPointF(cx + 28, neck + 13 + row * 5),
                )
        elif item.key == "medal":
            painter.setPen(QPen(_qc(_GOLD, 200), 0.9))
            ribbon = QPainterPath()
            ribbon.moveTo(cx - 9, neck - 2)
            ribbon.lineTo(cx + 9, neck - 2)
            ribbon.lineTo(cx + 4, neck + 6)
            ribbon.lineTo(cx, neck + 3)
            ribbon.lineTo(cx - 4, neck + 6)
            ribbon.closeSubpath()
            painter.setBrush(_qc(_mix(_RED, glow, 0.25), 240))
            painter.drawPath(ribbon)
            painter.setPen(QPen(_qc(_GOLD, 240), 1.4))
            painter.setBrush(_qc(_GOLD, 250))
            painter.drawEllipse(QPointF(cx, neck + 8), 6.2, 6.2)
            painter.setBrush(_qc(_mix(_GOLD, _CREAM, 0.5), 250))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx, neck + 8), 3.4, 3.4)
        elif item.key == "headphones":
            top = cy + head_dy
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(_qc(_INK, 235), 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawArc(QRectF(cx - 30, top - 6, 60, 44), 20 * 16, 140 * 16)
            for sign in (-1, 1):
                painter.setPen(QPen(_qc(_INK, 235), 1.2))
                painter.setBrush(_qc(glow, 240))
                painter.drawRoundedRect(QRectF(cx + sign * 30 - 6, top + 12, 12, 20), 5, 5)
                painter.setBrush(_qc(buddy.trim, 200))
                painter.drawRoundedRect(QRectF(cx + sign * 30 - 3.4, top + 16, 6.8, 12), 3, 3)
        return

    # Hats. Anchored to the top of the head, scaled for the body.
    painter.save()
    painter.translate(cx, cy + head_dy)
    painter.scale(head_scale, head_scale)
    painter.setPen(Qt.PenStyle.NoPen)
    if item.key == "beanie":
        painter.setBrush(_qc(glow, 245))
        painter.drawChord(QRectF(-18, -16, 36, 34), 0, 180 * 16)
        painter.setBrush(_qc(_mix(glow, _INK, 0.25), 250))
        painter.drawRoundedRect(QRectF(-19, -1, 38, 6), 3, 3)
        painter.setBrush(_qc(_CREAM, 240))
        painter.drawEllipse(QPointF(0, -20), 4.4, 4.2)
    elif item.key == "party_hat":
        painter.setBrush(_qc(_mix(_RED, glow, 0.3), 248))
        hat = QPainterPath()
        hat.moveTo(-14, 1)
        hat.lineTo(0, -32)
        hat.lineTo(14, 1)
        hat.closeSubpath()
        painter.drawPath(hat)
        painter.setPen(QPen(_qc(_CREAM, 210), 1.5))
        for row in (0.58, 0.34):
            painter.drawLine(QPointF(-14 * row, -32 * (1 - row) + 1), QPointF(14 * row, -32 * (1 - row) + 1))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(_GOLD, 250))
        painter.drawEllipse(QPointF(0, -34), 4.0, 4.0)
    elif item.key == "top_hat":
        painter.setBrush(_qc(_INK, 246))
        painter.drawRoundedRect(QRectF(-13, -26, 26, 26), 2, 2)
        painter.setBrush(_qc(_GOLD, 250))
        painter.drawRect(QRectF(-13, -8, 26, 4))
        painter.setBrush(_qc(_INK, 250))
        painter.drawRoundedRect(QRectF(-22, -3, 44, 5), 2.5, 2.5)
    elif item.key == "circlet":
        # A band, not a halo: sit it down onto the forehead of the small flyer.
        painter.translate(0, 9 if shape == "moth" else 3)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(_qc(_GOLD, 245), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(QRectF(-18, -9, 36, 20), 0, 180 * 16)
        for x, size in ((-9, 1.5), (0, 2.1), (9, 1.5)):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_qc(_mix((255, 138, 92), _GOLD, 0.3), 250))
            painter.drawEllipse(QPointF(x, -8), size, size)
            painter.setBrush(_qc(_CREAM, 190))
            painter.drawEllipse(QPointF(x, -8.6), size * 0.35, size * 0.35)
    elif item.key == "wizard_hat":
        painter.setBrush(_qc(_mix(glow, _INK, 0.55), 250))
        hat = QPainterPath()
        hat.moveTo(-17, 0)
        hat.quadTo(-6, -14, 2, -22)
        hat.quadTo(13, -32, 15, -35)
        hat.quadTo(15, -20, 17, 0)
        hat.closeSubpath()
        painter.drawPath(hat)
        painter.setBrush(_qc(_mix(glow, _INK, 0.45), 250))
        painter.drawEllipse(QRectF(-23, -3, 46, 8))
        painter.setBrush(_qc(_GOLD, 235))
        for px, py, size in ((-6, -8, 1.6), (7, -14, 1.2), (0, -24, 1.1)):
            painter.drawEllipse(QPointF(px, py), size, size)
    elif item.key in ("crown", "crown_jewel"):
        painter.setBrush(_qc(_GOLD, 250))
        crown = QPainterPath()
        crown.moveTo(-16, 0)
        crown.lineTo(-16, -12)
        crown.lineTo(-8, -5)
        crown.lineTo(0, -15)
        crown.lineTo(8, -5)
        crown.lineTo(16, -12)
        crown.lineTo(16, 0)
        crown.closeSubpath()
        painter.drawPath(crown)
        painter.setBrush(_qc(_mix(_RED, glow, 0.2), 245))
        painter.drawEllipse(QPointF(0, -5), 2.6, 2.6)
        if item.key == "crown_jewel":
            painter.setBrush(_qc(_CREAM, 245))
            for sign in (-1, 1):
                painter.drawEllipse(QPointF(sign * 9, -5.5), 1.7, 1.7)
            painter.setBrush(_qc((120, 190, 255), 245))
            painter.drawEllipse(QPointF(0, -12), 2.2, 2.2)
    elif item.key == "propeller":
        painter.setBrush(_qc(_RED, 246))
        painter.drawChord(QRectF(-16, -12, 32, 26), 0, 180 * 16)
        painter.setBrush(_qc(_GOLD, 245))
        painter.drawRoundedRect(QRectF(-16, -1, 32, 5), 2.5, 2.5)
        painter.setPen(QPen(_qc(_INK, 220), 1.6))
        painter.drawLine(QPointF(0, -13), QPointF(0, -19))
        painter.setPen(QPen(_qc(_RED, 240), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        spin = math.sin(phase * 7.0) * 8.0
        painter.drawLine(QPointF(-11, -20 + spin * 0.2), QPointF(11, -20 - spin * 0.2))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(_GOLD, 250))
        painter.drawEllipse(QPointF(0, -20), 2.0, 2.0)
    elif item.key == "flower":
        painter.translate(15, -7)
        painter.setBrush(_qc(_mix(glow, _CREAM, 0.35), 246))
        for index in range(5):
            angle = math.tau * index / 5.0
            painter.drawEllipse(
                QPointF(math.cos(angle) * 5.6, math.sin(angle) * 5.6), 3.0, 3.0
            )
        painter.setBrush(_qc(_GOLD, 250))
        painter.drawEllipse(QPointF(0, 0), 2.2, 2.2)
    painter.restore()


def _mix(
    first: tuple[int, int, int], second: tuple[int, int, int], amount: float
) -> tuple[int, int, int]:
    amount = max(0.0, min(1.0, amount))
    return (
        int(round(first[0] + (second[0] - first[0]) * amount)),
        int(round(first[1] + (second[1] - first[1]) * amount)),
        int(round(first[2] + (second[2] - first[2]) * amount)),
    )


def _draw_focus_watch(
    painter: QPainter,
    buddy: Character,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    progress: float,
    phase: float,
) -> None:
    """A pocket watch held in front: the vigil's one visible possession."""
    progress = max(0.0, min(1.0, progress))
    wx, wy, radius = cx, cy + 25.0, 14.0

    # Chain from the buddy's chest down to the watch.
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(_qc(_GOLD, 190), 1.2))
    chain = QPainterPath()
    chain.moveTo(cx + 9, cy + 3)
    chain.cubicTo(cx + 22, cy + 10, cx + 20, cy + 18, wx + 7, wy - 8)
    painter.drawPath(chain)

    # The case, with a pulse that tightens as the session nears its end.
    pulse = 0.5 + 0.5 * math.sin(phase * (2.0 + 3.0 * progress))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(colors["edge"], int(30 + 45 * pulse)))
    painter.drawEllipse(QPointF(wx, wy), radius + 6, radius + 6)
    painter.setPen(QPen(_qc(_GOLD, 250), 2.4))
    painter.setBrush(_qc(_CREAM, 252))
    painter.drawEllipse(QPointF(wx, wy), radius, radius)
    painter.setPen(QPen(_qc(_GOLD, 210), 1.8))
    painter.drawEllipse(QPointF(wx, wy), radius - 3.4, radius - 3.4)

    # Crown and a little bow at the top.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(_GOLD, 250))
    painter.drawRoundedRect(QRectF(wx - 3.2, wy - radius - 5.4, 6.4, 4.6), 1.6, 1.6)
    painter.setBrush(_qc(colors["edge"], 240))
    painter.drawEllipse(QPointF(wx, wy - radius - 6.0), 2.4, 2.0)

    # Tick marks.
    painter.setPen(QPen(_qc(_INK, 170), 1.0))
    for index in range(12):
        angle = math.tau * index / 12.0
        inner = radius - 5.0 if index % 3 == 0 else radius - 4.2
        painter.drawLine(
            QPointF(wx + math.sin(angle) * inner, wy - math.cos(angle) * inner),
            QPointF(wx + math.sin(angle) * (radius - 2.2), wy - math.cos(angle) * (radius - 2.2)),
        )

    # The hand sweeps the whole dial across the session: time you can see go.
    angle = -math.pi / 2 + math.tau * progress
    painter.setPen(QPen(_qc(colors["edge"], 245), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(
        QPointF(wx, wy),
        QPointF(wx + math.cos(angle) * (radius - 4.0), wy + math.sin(angle) * (radius - 4.0)),
    )
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(_GOLD, 255))
    painter.drawEllipse(QPointF(wx, wy), 1.9, 1.9)

    # Tiny studs beside the watch, so it reads as gripped.
    painter.setBrush(_qc(buddy.body, 255))
    painter.setPen(QPen(_qc(buddy.trim, 200), 1.0))
    painter.drawEllipse(QPointF(wx - radius - 3.5, wy + 1), 4.2, 3.4)
    painter.drawEllipse(QPointF(wx + radius + 3.5, wy + 1), 4.2, 3.4)


def _draw_gesture(
    painter: QPainter,
    buddy: Character,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    gesture: str,
    progress: float,
    phase: float,
) -> None:
    """Per-character flourishes: wing blur, a tongue, splashes, a throat puff."""
    if gesture == "groove":
        # Looping dance accompaniment.  Shape-agnostic on purpose: notes and
        # soft beat ticks read on every body, including custom buddies.
        beat = progress * math.tau
        painter.save()
        for index, (glyph, side, lift, size) in enumerate(
            (("♪", -1, -4.0, 10), ("♫", 1, -16.0, 8))
        ):
            bob = math.sin(beat * 2.0 + index * 1.7)
            alpha = int(90 + 90 * abs(math.sin(beat + index * 0.8)))
            font = QFont("Segoe UI Symbol", size)
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(_qc(colors["core"], alpha))
            painter.drawText(
                QRectF(
                    cx + side * (30 + 3.0 * bob) - 9,
                    cy + lift + 4.0 * bob,
                    18,
                    18,
                ),
                Qt.AlignmentFlag.AlignCenter,
                glyph,
            )
        painter.setPen(Qt.PenStyle.NoPen)
        for index in range(2):
            pulse = (progress + index * 0.5) % 1.0
            radius = 12.0 + 20.0 * pulse
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(
                QPen(_qc(colors["ring"], int(55 * (1.0 - pulse))), 1.0)
            )
            painter.drawEllipse(
                QPointF(cx, cy + 38), radius, radius * 0.28
            )
        painter.restore()
        return
    rise = _gesture_rise(progress)
    if rise <= 0.02:
        return
    shape = buddy.body_shape
    if gesture == "flutter":
        if shape == "moth":
            path = _wing_path()
            for sign in (-1, 1):
                for frame in range(3):
                    blur = abs(math.sin((progress * 9.0 + frame * 0.3) * math.pi))
                    alpha = int(60 * rise * blur)
                    if alpha <= 2:
                        continue
                    painter.save()
                    painter.translate(cx, cy - 6)
                    painter.rotate(sign * (-24 + frame * 15))
                    painter.scale(sign * 0.66, 0.66)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(_qc(colors["core"], alpha))
                    painter.drawPath(path)
                    painter.restore()
        else:
            # An owl's wide, slow wingbeats.
            for sign in (-1, 1):
                for frame in range(2):
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.setPen(
                        QPen(_qc(buddy.trim, int(70 * rise * (1.0 - frame * 0.4))), 1.4)
                    )
                    spread = 34 + frame * 7
                    painter.drawArc(
                        QRectF(cx + sign * 12 - spread / 2, cy - 30, spread, 34),
                        (200 if sign < 0 else 320) * 16,
                        60 * 16,
                    )
        # Motes shake loose from the wings.
        painter.setPen(Qt.PenStyle.NoPen)
        for index in range(5):
            drift = (progress * 26.0 + index * 7.0) % 30.0
            alpha = int(120 * rise * (1.0 - drift / 30.0))
            x = cx + math.sin(phase * 1.7 + index * 1.9) * 30
            painter.setBrush(_qc(colors["core"], alpha))
            painter.drawEllipse(QPointF(x, cy + 22 - drift), 1.5, 1.5)
        return

    if gesture == "groom" and shape in ("cat", "dog"):
        lick = (math.sin(progress * math.tau * 3.0 - math.pi / 2) + 1.0) / 2.0
        mouth_y = cy - (14.0 if shape == "cat" else 4.0)
        # A raised paw, arriving at the muzzle.
        painter.setPen(QPen(_qc(buddy.trim, 200), 1.3))
        painter.setBrush(_qc(buddy.body, 250))
        painter.drawEllipse(QRectF(cx - 17, mouth_y + 2 - 5 * lick, 13, 8))
        # The tongue itself, out and back.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc((240, 120, 145), 240))
        painter.drawEllipse(QPointF(cx - 1, mouth_y + 2 + 3.2 * lick), 2.3, 2.7 + 1.2 * lick)
        # Clean-fur twinkles.
        for index in range(3):
            angle = progress * 5.0 + index * 2.1
            painter.setBrush(_qc(buddy.accent, int(120 * rise * (0.4 + 0.6 * abs(math.sin(angle))))))
            painter.drawEllipse(
                QPointF(cx + 30 + 6 * math.cos(angle), cy - 18 + 8 * math.sin(angle)), 1.3, 1.3
            )
        return

    if gesture == "splash":
        # Rings on the water and a fan of droplets.
        for ring in range(2):
            radius = 20 + ring * 11 + rise * 9
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(168, 220, 255, int(110 * rise * (1.0 - ring * 0.35))), 1.0))
            painter.drawEllipse(QPointF(cx, cy + 34), radius, radius * 0.3)
        painter.setPen(Qt.PenStyle.NoPen)
        for index in range(8):
            angle = -math.pi * (0.15 + 0.7 * index / 7.0)
            distance = (16 + 24 * rise) * (0.65 + 0.35 * math.sin(index * 2.1))
            x = cx + math.cos(angle) * distance
            y = cy + 32 + math.sin(angle) * distance * 0.7 - rise * 8
            painter.setBrush(QColor(186, 228, 255, int(200 * rise)))
            painter.drawEllipse(QPointF(x, y), 2.0, 2.6)
        return

    if gesture == "croak":
        puff = abs(math.sin(progress * math.tau * 2.0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(buddy.accent, int(120 + 100 * puff)))
        painter.drawEllipse(QPointF(cx, cy + 15), 9 + 5 * puff, 5 + 3 * puff)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for index in range(2):
            painter.setPen(QPen(_qc(buddy.trim, int(90 * rise * (1.0 - index * 0.5))), 1.0))
            painter.drawArc(
                QRectF(cx - 30 - index * 6, cy - 26 - index * 3, 60 + index * 12, 22),
                200 * 16,
                140 * 16,
            )
        return

    if gesture == "flicker":
        # Cold wisps peel off the sheet; the fade itself is in paint_scene.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for index in range(3):
            painter.setPen(QPen(_qc(colors["ring"], int(45 * rise * (1.0 - index * 0.25))), 1.0))
            painter.drawEllipse(
                QPointF(cx + math.sin(phase + index) * 9, cy + 2 + index * 8), 24 - index * 4, 26 - index * 4
            )
        return

    if gesture == "binky":
        # Little puffs of dust where the feet left the desk.
        for sign in (-1, 1):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_qc(buddy.accent, int(110 * (1.0 - rise) + 30)))
            painter.drawEllipse(QPointF(cx + sign * (24 + 10 * rise), cy + 34), 5 - 1.5 * rise, 2.0)


# One short "something happens" window per slow cycle. The phase already moves
# at a different speed per mood, so this reads as an occasional fidget rather
# than a metronome.
def _action_envelope(
    phase: float, start: float = 0.70, span: float = 0.16, period: float = 42.0
) -> float:
    cycle = (max(0.0, phase) % period) / period
    if cycle < start or cycle > start + span:
        return 0.0
    return math.sin(math.pi * (cycle - start) / span)


def _idle_motion(shape: str, phase: float, visual: str, animate: bool) -> tuple[float, float, float]:
    """A little body travel for the flyers, hoppers, and drifters."""
    if not animate or visual != CALM:
        return 0.0, 0.0, 1.0
    envelope = _action_envelope(phase)
    if shape == "moth":
        return envelope * 19.0, -envelope * 9.0, 1.0 - 0.10 * envelope
    if shape == "frog":
        return 0.0, -envelope * 13.0, 1.0
    if shape == "ghost":
        return math.sin(phase * 0.9) * 2.2 + envelope * 6.0, 0.0, 1.0 - 0.18 * envelope
    if shape == "axolotl":
        return math.sin(phase * 1.6) * 2.2, 0.0, 1.0
    if shape == "cat":
        # A small pounce toward the yarn, then back to the loaf.
        return -envelope * 5.0, -envelope * 2.0, 1.0
    if shape == "dog":
        return -envelope * 4.0, -envelope * 5.0, 1.0
    if shape == "bunny":
        return 0.0, -envelope * 12.0, 1.0
    if shape == "owl":
        return math.sin(phase * 0.6) * 1.5, -envelope * 3.0, 1.0
    return 0.0, 0.0, 1.0


def _draw_flight_trail(
    painter: QPainter,
    buddy: Character,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    phase: float,
    animate: bool,
    visual: str,
) -> None:
    if not animate or visual != CALM:
        return
    envelope = _action_envelope(phase)
    if envelope <= 0.04:
        return
    painter.setPen(Qt.PenStyle.NoPen)
    for index in range(3):
        alpha = int(70 * envelope * (1.0 - index / 3.2))
        painter.setBrush(_qc(colors["core"], alpha))
        painter.drawEllipse(
            QPointF(cx - 24 - index * 8, cy + 18 - index * 3 - envelope * 4),
            2.4 - index * 0.4,
            2.4 - index * 0.4,
        )


def _draw_bubbles(
    painter: QPainter,
    cx: float,
    cy: float,
    envelope: float,
) -> None:
    height = 10 + envelope * 10
    for index in range(3):
        alpha = int(150 * envelope * (1.0 - index / 3.0))
        painter.setPen(QPen(QColor(190, 230, 255, alpha), 0.8))
        painter.setBrush(QColor(170, 218, 255, int(alpha * 0.35)))
        painter.drawEllipse(
            QPointF(cx + 18 + index * 7, cy - 8 - height - index * 9),
            2.6 - index * 0.4,
            2.6 - index * 0.4,
        )


def _draw_idle_extras(
    painter: QPainter,
    buddy: Character,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    phase: float,
    animate: bool,
    visual: str,
) -> None:
    """Small continuous behaviours: grooming, ripples, yarn, drifting feathers."""
    if not animate or visual != CALM:
        return
    shape = buddy.body_shape
    envelope = _action_envelope(phase)
    accent = buddy.accent
    # Self-care runs on its own slow cycle, offset from the play envelope.
    groom = _action_envelope(phase, start=0.18, span=0.17, period=27.0)

    if shape in ("cat", "dog"):
        if groom > 0.05:
            # A raised paw, a pink tongue, three unhurried licks.
            mouth_y = cy - 16 if shape == "cat" else cy - 4
            lick = (math.sin(phase * 7.5) + 1.0) / 2.0
            painter.setPen(QPen(_qc(buddy.trim, 205), 1.1))
            painter.setBrush(_qc(buddy.body, 252))
            painter.drawEllipse(QRectF(cx - 18, mouth_y + 6 - 7 * groom, 12, 8))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_qc((242, 128, 152), 238))
            painter.drawEllipse(
                QPointF(cx - 3, mouth_y + 4 + 3.2 * lick), 2.2, 2.5 + 1.1 * lick
            )
            for index in range(3):
                angle = phase * 3.0 + index * 2.1
                painter.setBrush(_qc(accent, int(110 * groom * abs(math.sin(angle)))))
                painter.drawEllipse(
                    QPointF(cx + 26 + 5 * math.cos(angle), cy - 16 + 7 * math.sin(angle)),
                    1.2,
                    1.2,
                )
            return
        if shape == "cat" and envelope > 0.05:
            # A yarn ball gets batted around, then rolls back out of reach.
            roll = envelope * 8.0 + math.sin(phase * 6.0) * envelope * 2.0
            bx, by = cx + 34 + roll, cy + 34
            painter.setPen(QPen(_qc(buddy.trim, 220), 1.2))
            painter.setBrush(_qc(accent, 245))
            painter.drawEllipse(QPointF(bx, by), 6.2, 6.2)
            painter.setPen(QPen(_qc(buddy.trim, 150), 0.8))
            painter.drawArc(QRectF(bx - 5, by - 4, 10, 8), 30 * 16, 120 * 16)
            painter.drawArc(QRectF(bx - 5, by - 1, 10, 6), 210 * 16, 110 * 16)
            string = QPainterPath()
            string.moveTo(bx + 5, by + 2)
            string.cubicTo(bx + 14, by + 8, cx + 12, cy + 26, cx + 4, cy + 24)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(_qc(accent, 150), 1.0))
            painter.drawPath(string)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_qc(buddy.body, 255))
            painter.drawEllipse(QRectF(bx - 13, by - 1, 9, 6))
        elif shape == "dog" and envelope > 0.05:
            # A tiny tennis ball that bounces when the dog gets the zoomies.
            bounce = abs(math.sin(phase * 3.0)) * envelope * 8.0
            bx, by = cx + 43, cy + 35 - bounce
            painter.setPen(QPen(_qc(buddy.trim, 190), 0.8))
            painter.setBrush(_qc((155, 211, 128), 235))
            painter.drawEllipse(QPointF(bx, by), 5.0, 5.0)
            painter.setPen(QPen(_qc((245, 250, 220), 190), 0.8))
            painter.drawArc(QRectF(bx - 3, by - 4, 6, 8), 70 * 16, 220 * 16)
        return

    if shape == "axolotl":
        # The water is never completely still around Nori.
        for ring in range(2):
            wave = (phase * 0.26 + ring * 0.5) % 1.0
            alpha = int(62 * (1.0 - wave))
            if alpha <= 1:
                continue
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(172, 222, 255, alpha), 0.9))
            radius = 16 + wave * 24
            painter.drawEllipse(QPointF(cx, cy + 34), radius, radius * 0.3)
        if envelope > 0.05:
            _draw_bubbles(painter, cx, cy, envelope)
        return

    if shape == "frog":
        pulse = 0.5 + 0.5 * math.sin(phase * 2.2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(accent, int(60 + 55 * pulse)))
        painter.drawEllipse(QPointF(cx, cy + 15), 8 + pulse, 4.4 + 0.7 * pulse)
        if envelope > 0.05:
            _draw_bubbles(painter, cx, cy, envelope)
        return

    if shape == "bunny" and envelope > 0.05:
        # Two carrot-like twinkles pop up beside the ears on a happy hop.
        for sign in (-1, 1):
            x, y = cx + sign * 42, cy - 47 - envelope * 8
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(_qc((255, 190, 105), int(210 * envelope)))
            painter.drawEllipse(QPointF(x, y), 2.0, 3.2)
            painter.setPen(QPen(_qc((111, 154, 91), int(190 * envelope)), 0.8))
            painter.drawLine(QPointF(x, y - 3), QPointF(x + sign * 2, y - 5))
    elif shape == "owl" and envelope > 0.05:
        # A drifting feather makes the owl's slow, floaty idle visibly its own.
        x = cx + 45 + math.sin(phase * 1.2) * 4
        y = cy - 17 - envelope * 7
        feather = QPainterPath()
        feather.moveTo(x, y - 5)
        feather.quadTo(x + 8, y, x, y + 6)
        feather.quadTo(x - 5, y, x, y - 5)
        painter.setPen(QPen(_qc(buddy.trim, int(130 * envelope)), 0.8))
        painter.setBrush(_qc(buddy.accent, int(160 * envelope)))
        painter.drawPath(feather)
    elif shape == "ghost" and envelope > 0.05:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(_qc(colors["ring"], int(80 * envelope)), 0.9))
        painter.drawEllipse(QPointF(cx, cy + 4), 33 + envelope * 5, 37 + envelope * 5)


# --------------------------------------------------------------------------
# Character bodies
# --------------------------------------------------------------------------


def _draw_character(
    painter: QPainter,
    buddy: Character,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    glow: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    shape = buddy.body_shape
    if shape == "moth":
        _draw_moth(painter, colors, cx, cy, visual, phase, glow, mood, typing, look_x, look_y)
    elif shape == "cat":
        _draw_cat(painter, buddy, cx, cy, visual, phase, typing, mood, look_x, look_y)
    elif shape == "dog":
        _draw_dog(painter, buddy, cx, cy, visual, phase, typing, mood, look_x, look_y)
    elif shape == "bunny":
        _draw_bunny(painter, buddy, cx, cy, visual, phase, typing, mood, look_x, look_y)
    elif shape == "owl":
        _draw_owl(painter, buddy, cx, cy, visual, phase, typing, mood, look_x, look_y)
    elif shape == "frog":
        _draw_frog(painter, buddy, cx, cy, visual, phase, typing, mood, look_x, look_y)
    elif shape == "ghost":
        _draw_ghost(painter, buddy, cx, cy, visual, phase, typing, mood, look_x, look_y)
    elif shape == "axolotl":
        _draw_axolotl(painter, buddy, cx, cy, visual, phase, typing, mood, look_x, look_y)
    else:
        _draw_moth(painter, colors, cx, cy, visual, phase, glow, mood, typing, look_x, look_y)


def _blink(phase: float, rate: float = 0.38) -> bool:
    return math.sin(phase * rate) > 0.945


def _draw_sleep_marks(
    painter: QPainter,
    x: float,
    y: float,
    accent: tuple[int, int, int],
    phase: float,
) -> None:
    font = QFont("Segoe UI", 8)
    font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font)
    for index in range(2):
        drift = (phase * 0.5 + index * 1.7) % 3.0
        alpha = int(150 * max(0.0, 1.0 - drift / 3.0))
        painter.setPen(QColor(accent[0], accent[1], accent[2], alpha))
        painter.drawText(QPointF(x + 6 + index * 4 + drift * 1.2, y - index * 7 - drift * 2.4), "z")


def _draw_shadow(painter: QPainter, cx: float, y: float, visual: str) -> None:
    alpha = 26 if visual == SLEEPING else 46
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(10, 6, 18, alpha))
    painter.drawEllipse(QPointF(cx, y), 40, 8)


def _draw_halo(
    painter: QPainter,
    cx: float,
    cy: float,
    colors: dict[str, tuple[int, int, int]],
    visual: str,
    glow: float,
    celebrate: float,
) -> None:
    strength = glow + 0.35 * celebrate
    radius = 62 if visual != SLEEPING else 42
    halo = QRadialGradient(cx, cy, radius)
    halo.setColorAt(0.0, _qc(colors["edge"], int(80 + 100 * strength)))
    halo.setColorAt(0.45, _qc(colors["edge"], int(24 + 36 * strength)))
    halo.setColorAt(1.0, _qc(colors["edge"], 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(halo)
    painter.drawEllipse(QPointF(cx, cy), radius, radius * 0.92)


def _wing_path() -> QPainterPath:
    path = QPainterPath()
    path.moveTo(0, 6)
    path.cubicTo(26, -18, 62, -58, 96, -28)
    path.cubicTo(118, -4, 104, 36, 70, 48)
    path.cubicTo(40, 44, 16, 28, 0, 6)
    path.closeSubpath()
    return path


def _flap(visual: str, phase: float) -> float:
    if visual == SLEEPING:
        return 46 + math.sin(phase) * 2.2
    if visual == SCATTER:
        return 14 + math.sin(phase * 2.15) * 16 + math.sin(phase * 3.4) * 4
    amplitude = {CALM: 13, WORKING: 20, FOCUS: 10}.get(visual, 13)
    rest = {CALM: 18, WORKING: 12, FOCUS: 16}.get(visual, 16)
    return rest + math.sin(phase) * amplitude


def _draw_moth(
    painter: QPainter,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    glow: float,
    mood: str = "happy",
    typing: float = 0.0,
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    wing_rgb = colors["wing"] if visual in (WORKING, FOCUS, SCATTER) else colors["wing_calm"]
    if visual == SLEEPING:
        wing_rgb = colors["wing_calm"]
    membrane_alpha = 70 if visual == SLEEPING else 118
    angle = _flap(visual, phase)
    path = _wing_path()
    painter.save()
    painter.translate(cx, cy + 2)
    painter.scale(0.66, 0.66)
    painter.translate(-cx, -cy)
    for sign in (-1, 1):
        painter.save()
        painter.translate(cx, cy - 6)
        painter.rotate(sign * angle)
        painter.scale(sign, 1)
        painter.setPen(QPen(_qc(colors["edge"], 175), 1.3))
        painter.setBrush(_qc(wing_rgb, membrane_alpha))
        painter.drawPath(path)
        vein = QPainterPath()
        vein.moveTo(8, 4)
        vein.cubicTo(36, -8, 70, -16, 92, -6)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(_qc(colors["vein"], 115), 1.15))
        painter.drawPath(vein)
        painter.restore()
    painter.restore()

    # The head and lantern keep their own, larger scale so the face reads at
    # this small size instead of disappearing between the wings.
    painter.save()
    painter.translate(cx, cy + 4)
    painter.scale(0.82, 0.82)
    painter.translate(-cx, -cy)
    core = colors["core"]
    edge = colors["edge"]
    if visual == SCATTER:
        core = (214, 252, 255)
        edge = (90, 198, 214)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(colors["body"], 235 if visual != SLEEPING else 200))
    painter.drawEllipse(QRectF(cx - 15, cy - 30, 30, 62))
    lantern = QRadialGradient(cx, cy + 10, 26)
    light = 0.15 + 0.85 * max(0.12, min(1.0, glow))
    lantern.setColorAt(0.0, _qc(core, int(230 * light)))
    lantern.setColorAt(0.55, _qc(edge, int(150 * light)))
    lantern.setColorAt(1.0, _qc(edge, 0))
    painter.setBrush(lantern)
    painter.drawEllipse(QRectF(cx - 17, cy - 3, 34, 37))

    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(_qc(colors["vein"], 150), 1.15, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(cx - 5, cy - 26), QPointF(cx - 14, cy - 48))
    painter.drawLine(QPointF(cx + 5, cy - 26), QPointF(cx + 14, cy - 48))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(core, 220))
    painter.drawEllipse(QPointF(cx - 14, cy - 48), 2.3, 2.3)
    painter.drawEllipse(QPointF(cx + 14, cy - 48), 2.3, 2.3)

    if visual == SLEEPING or _blink(phase):
        painter.setPen(QPen(_qc(colors["text"], 190), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(QRectF(cx - 9, cy - 20, 6, 5), 200 * 16, 140 * 16)
        painter.drawArc(QRectF(cx + 3, cy - 20, 6, 5), 200 * 16, 140 * 16)
        if visual == SLEEPING:
            _draw_sleep_marks(painter, cx + 20, cy - 24, colors["ring"], phase)
    else:
        painter.setBrush(QColor(12, 8, 18, 230))
        painter.drawEllipse(QRectF(cx - 8, cy - 18, 4.2, 5.0))
        painter.drawEllipse(QRectF(cx + 3.6, cy - 18, 4.2, 5.0))
        painter.setBrush(_qc(core, 220))
        painter.drawEllipse(QPointF(cx - 6.2 + look_x * 1.6, cy - 16.6 + look_y * 1.2), 0.9, 0.9)
        painter.drawEllipse(QPointF(cx + 5.4 + look_x * 1.6, cy - 16.6 + look_y * 1.2), 0.9, 0.9)
    if mood != "sleep":
        _mood_mouth(painter, cx, cy - 12, mood, colors["text"], colors["core"], 10.0)
    painter.restore()


def _draw_prop(
    painter: QPainter,
    activity: str,
    buddy: Character,
    colors: dict[str, tuple[int, int, int]],
    cx: float,
    cy: float,
    phase: float,
) -> None:
    """The thing the buddy is doing with you: book, laptop, or gamepad."""
    if activity not in (STUDY, WORK, GAMING):
        return
    bob = math.sin(phase * 3.2) * 0.6
    painter.save()
    painter.translate(cx, cy + bob)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    if activity == STUDY:
        painter.rotate(-3)
        painter.setPen(QPen(_qc(buddy.trim, 220), 1.3))
        painter.setBrush(_qc(buddy.trim, 245))
        painter.drawRoundedRect(QRectF(-20, -9, 40, 18), 2.5, 2.5)
        painter.setBrush(QColor(250, 246, 235, 250))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(-18, -7, 16.5, 14), 1.6, 1.6)
        painter.drawRoundedRect(QRectF(1.5, -7, 16.5, 14), 1.6, 1.6)
        painter.setPen(QPen(_qc(colors["text"], 110), 0.8))
        for row in range(3):
            y = -3.4 + row * 3.4
            painter.drawLine(QPointF(-15.5, y), QPointF(-4.0, y))
            painter.drawLine(QPointF(4.0, y), QPointF(15.5, y))
    elif activity == WORK:
        painter.setPen(QPen(_qc(buddy.trim, 230), 1.1))
        painter.setBrush(_qc(buddy.trim, 245))
        screen = QPainterPath()
        screen.moveTo(-16, -2)
        screen.lineTo(-13, -17)
        screen.lineTo(13, -17)
        screen.lineTo(16, -2)
        screen.closeSubpath()
        painter.drawPath(screen)
        painter.setBrush(QColor(18, 14, 26, 245))
        painter.drawPath(screen)
        painter.setPen(QPen(_qc(buddy.accent, 235), 1.1))
        painter.drawLine(QPointF(-9, -12.5), QPointF(-6, -10.0))
        painter.drawLine(QPointF(-9, -7.5), QPointF(-6, -10.0))
        painter.drawLine(QPointF(-1, -10.0), QPointF(8, -10.0))
        painter.drawLine(QPointF(0, -6.6), QPointF(6, -6.6))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(buddy.trim, 245))
        painter.drawRoundedRect(QRectF(-20, -2, 40, 5), 1.8, 1.8)
        painter.setPen(QPen(_qc(buddy.accent, 140), 0.7))
        for col in range(5):
            painter.drawLine(QPointF(-15 + col * 7, 0.4), QPointF(-12 + col * 7, 0.4))
    else:
        painter.setPen(QPen(_qc(buddy.trim, 235), 1.2))
        painter.setBrush(_qc(buddy.trim, 240))
        painter.drawRoundedRect(QRectF(-17, -6, 34, 13), 6, 6)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(buddy.accent, 245))
        painter.drawRoundedRect(QRectF(-12, -3.5, 4, 8), 1.2, 1.2)
        painter.drawRoundedRect(QRectF(-14, -1.5, 8, 4), 1.2, 1.2)
        painter.setBrush(QColor(255, 255, 255, 235))
        painter.drawEllipse(QPointF(10, -2.0), 1.8, 1.8)
        painter.drawEllipse(QPointF(6.5, 1.5), 1.8, 1.8)
    painter.restore()


def _draw_cat(
    painter: QPainter,
    buddy: Character,
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    bob = math.sin(phase * 1.5) * 1.2 + typing * math.sin(phase * 9) * 1.4
    if visual == SLEEPING:
        bob = math.sin(phase * 0.4) * 0.8
    body = buddy.body
    trim = buddy.trim
    accent = buddy.accent

    # Tail, behind everything.
    swing = math.sin(phase * (4.0 if visual == SCATTER else 1.1)) * (10 if visual != SLEEPING else 3)
    tail = QPainterPath()
    tail.moveTo(cx + 28, cy + 28 + bob)
    tail.cubicTo(cx + 58, cy + 34, cx + 56 + swing, cy + 2, cx + 42 + swing, cy - 8)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(_qc(trim, 220), 5.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawPath(tail)

    painter.setPen(QPen(_qc(trim, 235), 1.8))
    painter.setBrush(_qc(body, 255))
    # Loaf and head.
    painter.drawEllipse(QRectF(cx - 33, cy - 4 + bob, 66, 40))
    painter.drawEllipse(QRectF(cx - 25, cy - 40 + bob, 50, 44))

    # Ears.
    for sign in (-1, 1):
        ear = QPainterPath()
        ear.moveTo(cx + sign * 23, cy - 30 + bob)
        ear.lineTo(cx + sign * 25, cy - 54 + bob)
        ear.lineTo(cx + sign * 7, cy - 39 + bob)
        ear.closeSubpath()
        painter.setBrush(_qc(body, 255))
        painter.drawPath(ear)
        inner = QPainterPath()
        inner.moveTo(cx + sign * 20, cy - 33 + bob)
        inner.lineTo(cx + sign * 21, cy - 47 + bob)
        inner.lineTo(cx + sign * 12, cy - 39 + bob)
        inner.closeSubpath()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(accent, 210))
        painter.drawPath(inner)
        painter.setPen(QPen(_qc(trim, 235), 1.8))

    # Paws, tapping in alternation while you type.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(body, 255))
    for sign in (-1, 1):
        lift = 0.0
        if typing > 0.05 and visual != SLEEPING:
            lift = max(0.0, math.sin(phase * 9 + (0 if sign < 0 else math.pi))) * 3.5 * typing
        painter.drawEllipse(QRectF(cx + sign * 17 - 7, cy + 26 + bob - lift, 14, 9))

    # Face.
    painter.setPen(QPen(_qc(trim, 240), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    if visual == SLEEPING or _blink(phase):
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(cx - 16, cy - 26 + bob, 10, 6), 200 * 16, 140 * 16)
        painter.drawArc(QRectF(cx + 6, cy - 26 + bob, 10, 6), 200 * 16, 140 * 16)
    else:
        eye_h = 6.0 if visual != SCATTER else 7.0
        painter.setBrush(QColor(46, 32, 40, 245))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QRectF(cx - 15, cy - 28 + bob, 5.5, eye_h))
        painter.drawEllipse(QRectF(cx + 9.5, cy - 28 + bob, 5.5, eye_h))
        painter.setBrush(QColor(255, 255, 255, 220))
        painter.drawEllipse(QPointF(cx - 13.4 + look_x * 2.2, cy - 26.6 + bob + look_y * 1.6), 1.1, 1.1)
        painter.drawEllipse(QPointF(cx + 11.1 + look_x * 2.2, cy - 26.6 + bob + look_y * 1.6), 1.1, 1.1)

    # Nose and a tiny omega mouth.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 255))
    painter.drawEllipse(QPointF(cx, cy - 17 + bob), 2.0, 1.5)
    _mood_mouth(painter, cx, cy - 16 + bob, mood, trim, accent, 7.2)

    # Whiskers.
    painter.setPen(QPen(_qc(trim, 110), 0.9))
    for sign in (-1, 1):
        for offset in (-2.0, 3.0):
            painter.drawLine(
                QPointF(cx + sign * 11, cy - 14 + offset + bob),
                QPointF(cx + sign * 30, cy - 16 + offset * 1.3 + bob),
            )

    if visual == SLEEPING:
        _draw_sleep_marks(painter, cx + 18, cy - 34, accent, phase)


def _draw_dog(
    painter: QPainter,
    buddy: Character,
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    """A floppy-eared pup with a wagging tail, chest patch, and tiny tongue."""
    bob = math.sin(phase * 1.8) * 1.0 + typing * math.sin(phase * 7.0) * 1.4
    if visual == SLEEPING:
        bob = math.sin(phase * 0.45) * 0.6
    wag = math.sin(phase * 5.2) * (5.5 if visual != SLEEPING else 1.0)
    body, trim, accent = buddy.body, buddy.trim, buddy.accent

    painter.setPen(QPen(_qc(trim, 220), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.setBrush(_qc(body, 255))
    tail = QPainterPath()
    tail.moveTo(cx + 24, cy + 13 + bob)
    tail.cubicTo(cx + 46, cy + 3 + wag, cx + 51, cy - 8 + wag, cx + 43, cy - 15 + wag)
    painter.drawPath(tail)
    painter.setPen(Qt.PenStyle.NoPen)

    # Soft floppy ears frame a broad puppy head.
    for sign in (-1, 1):
        ear = QPainterPath()
        ear.moveTo(cx + sign * 22, cy - 31 + bob)
        ear.cubicTo(cx + sign * 43, cy - 45 + bob, cx + sign * 44, cy - 6 + bob, cx + sign * 31, cy + 1 + bob)
        ear.cubicTo(cx + sign * 22, cy + 2 + bob, cx + sign * 19, cy - 13 + bob, cx + sign * 22, cy - 31 + bob)
        painter.setPen(QPen(_qc(trim, 225), 1.5))
        painter.setBrush(_qc(body, 255))
        painter.drawPath(ear)
        inner = QPainterPath()
        inner.moveTo(cx + sign * 25, cy - 27 + bob)
        inner.cubicTo(cx + sign * 36, cy - 34 + bob, cx + sign * 37, cy - 9 + bob, cx + sign * 30, cy - 5 + bob)
        inner.cubicTo(cx + sign * 24, cy - 8 + bob, cx + sign * 23, cy - 18 + bob, cx + sign * 25, cy - 27 + bob)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(accent, 175))
        painter.drawPath(inner)

    # Body and cream chest patch.
    painter.setPen(QPen(_qc(trim, 225), 1.7))
    painter.setBrush(_qc(body, 255))
    painter.drawEllipse(QRectF(cx - 32, cy + 2 + bob, 64, 42))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 190))
    painter.drawEllipse(QRectF(cx - 15, cy + 8 + bob, 30, 29))
    painter.setPen(QPen(_qc(trim, 210), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawArc(QRectF(cx - 28, cy - 3 + bob, 56, 30), 205 * 16, 130 * 16)
    painter.setPen(QPen(_qc((250, 214, 132), 240), 0.8))
    painter.setBrush(_qc((250, 214, 132), 240))
    painter.drawEllipse(QPointF(cx, cy + 11 + bob), 3.2, 4.2)
    for sign in (-1, 1):
        painter.setBrush(_qc(body, 255))
        painter.drawEllipse(QRectF(cx + sign * 21 - 8, cy + 31 + bob, 17, 9))
        painter.setPen(QPen(_qc(trim, 110), 0.8))
        painter.drawLine(QPointF(cx + sign * 21, cy + 35 + bob), QPointF(cx + sign * 21, cy + 39 + bob))

    # Head, blaze, brows, and soft puppy eyes.
    painter.setPen(QPen(_qc(trim, 235), 1.8))
    painter.setBrush(_qc(body, 255))
    painter.drawEllipse(QRectF(cx - 34, cy - 38 + bob, 68, 58))
    blaze = QPainterPath()
    blaze.moveTo(cx - 5, cy - 33 + bob)
    blaze.quadTo(cx + 1, cy - 22 + bob, cx + 2, cy - 10 + bob)
    blaze.quadTo(cx, cy - 4 + bob, cx - 6, cy - 8 + bob)
    blaze.quadTo(cx - 8, cy - 22 + bob, cx - 5, cy - 33 + bob)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 155))
    painter.drawPath(blaze)

    blink = visual == SLEEPING or _blink(phase, 0.31)
    for sign in (-1, 1):
        ex = cx + sign * 14
        painter.setPen(QPen(_qc(trim, 205), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        if blink:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(ex - 5, cy - 18 + bob, 10, 5), 200 * 16, 140 * 16)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 250, 243, 250))
            painter.drawEllipse(QRectF(ex - 5, cy - 22 + bob, 10, 12))
            painter.setBrush(QColor(58, 39, 30, 255))
            shift = max(-1.5, min(1.5, look_x * 1.8))
            painter.drawEllipse(QPointF(ex + shift, cy - 16 + bob + look_y), 2.7, 3.3)
            painter.setBrush(QColor(255, 255, 255, 240))
            painter.drawEllipse(QPointF(ex - 0.8 + shift, cy - 17.5 + bob), 0.9, 1.0)
        # Friendly raised brows make this face read as a dog, not a cat.
        painter.setPen(QPen(_qc(trim, 190), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(ex - 4, cy - 25 + bob), QPointF(ex + 3, cy - 27 + bob))

    # Wide muzzle, shiny nose, and a little panting tongue.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 240))
    painter.drawEllipse(QRectF(cx - 15, cy - 9 + bob, 30, 16))
    nose = QPainterPath()
    nose.moveTo(cx - 4, cy - 12 + bob)
    nose.quadTo(cx, cy - 15 + bob, cx + 4, cy - 12 + bob)
    nose.quadTo(cx + 3, cy - 6 + bob, cx, cy - 6 + bob)
    nose.quadTo(cx - 3, cy - 6 + bob, cx - 4, cy - 12 + bob)
    painter.setBrush(_qc(trim, 255))
    painter.drawPath(nose)
    _mood_mouth(painter, cx, cy - 4 + bob, mood, trim, accent, 10.0)
    if visual != SLEEPING and mood != "serious":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc((241, 111, 137), 235))
        painter.drawEllipse(QRectF(cx - 3.5, cy - 1 + bob, 7, 7))
    painter.setBrush(_qc(accent, 185))
    painter.drawEllipse(QPointF(cx - 23, cy - 5 + bob), 4.2, 2.6)
    painter.drawEllipse(QPointF(cx + 23, cy - 5 + bob), 4.2, 2.6)
    if visual == SLEEPING:
        _draw_sleep_marks(painter, cx + 21, cy - 36, accent, phase)


def _draw_bunny(
    painter: QPainter,
    buddy: Character,
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    """A round little rabbit with long ears, pink nose, and a cotton tail."""
    hop = math.sin(phase * 1.8) * 1.0 + typing * math.sin(phase * 8.0) * 1.2
    if visual == SLEEPING:
        hop = math.sin(phase * 0.4) * 0.6
    ear_wiggle = math.sin(phase * 2.0) * (3.5 if visual != SLEEPING else 1.0)
    body, trim, accent = buddy.body, buddy.trim, buddy.accent

    # Two upright ears, one cheerfully tilted.
    for sign in (-1, 1):
        painter.save()
        painter.translate(cx + sign * 12, cy - 28 + hop)
        painter.rotate(sign * (9 + ear_wiggle))
        ear = QRectF(-9, -45, 18, 51)
        painter.setPen(QPen(_qc(trim, 220), 1.6))
        painter.setBrush(_qc(body, 255))
        painter.drawRoundedRect(ear, 9, 9)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_qc(accent, 190))
        painter.drawRoundedRect(QRectF(-4.3, -39, 8.6, 39), 4.3, 4.3)
        painter.restore()

    # Cotton tail peeks out to the right.
    painter.setPen(QPen(_qc(trim, 130), 1.0))
    painter.setBrush(_qc((255, 255, 255), 250))
    painter.drawEllipse(QPointF(cx + 35, cy + 21 + hop), 9, 9)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc((255, 255, 255), 225))
    for dx, dy in ((-3, -2), (3, -2), (0, 3)):
        painter.drawEllipse(QPointF(cx + 35 + dx, cy + 21 + hop + dy), 3.3, 3.3)

    # Round body, tucked paws, and little feet.
    painter.setPen(QPen(_qc(trim, 220), 1.6))
    painter.setBrush(_qc(body, 255))
    painter.drawEllipse(QRectF(cx - 30, cy + 7 + hop, 60, 41))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 125))
    painter.drawEllipse(QRectF(cx - 13, cy + 14 + hop, 26, 27))
    for sign in (-1, 1):
        painter.setPen(QPen(_qc(trim, 150), 1.0))
        painter.setBrush(_qc(body, 255))
        painter.drawEllipse(QRectF(cx + sign * 20 - 9, cy + 35 + hop, 18, 9))

    # Large head and bright, curious eyes.
    painter.setPen(QPen(_qc(trim, 230), 1.7))
    painter.setBrush(_qc(body, 255))
    painter.drawEllipse(QRectF(cx - 34, cy - 27 + hop, 68, 58))
    blink = visual == SLEEPING or _blink(phase, 0.35)
    for sign in (-1, 1):
        ex = cx + sign * 13
        painter.setPen(QPen(_qc(trim, 220), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        if blink:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(ex - 4.8, cy - 7 + hop, 9.6, 5), 200 * 16, 140 * 16)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 252, 247, 250))
            painter.drawEllipse(QRectF(ex - 5.3, cy - 12 + hop, 10.6, 13))
            painter.setBrush(QColor(48, 36, 44, 255))
            shift = max(-1.5, min(1.5, look_x * 1.7))
            painter.drawEllipse(QPointF(ex + shift, cy - 5 + hop + look_y), 2.5, 3.0)
            painter.setBrush(QColor(255, 255, 255, 235))
            painter.drawEllipse(QPointF(ex - 1 + shift, cy - 7 + hop), 0.9, 1.1)

    # A tiny heart-shaped nose, smile, whiskers, and blush.
    nose = QPainterPath()
    nose.moveTo(cx, cy + 1 + hop)
    nose.cubicTo(cx - 6, cy - 5 + hop, cx - 8, cy + 3 + hop, cx, cy + 8 + hop)
    nose.cubicTo(cx + 8, cy + 3 + hop, cx + 6, cy - 5 + hop, cx, cy + 1 + hop)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 255))
    painter.drawPath(nose)
    painter.setPen(QPen(_qc(trim, 200), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawLine(QPointF(cx, cy + 7 + hop), QPointF(cx, cy + 10 + hop))
    painter.drawArc(QRectF(cx - 7, cy + 6 + hop, 7, 6), 200 * 16, 140 * 16)
    painter.drawArc(QRectF(cx, cy + 6 + hop, 7, 6), 200 * 16, 140 * 16)
    painter.setPen(QPen(_qc(trim, 115), 0.8))
    for sign in (-1, 1):
        painter.drawLine(QPointF(cx + sign * 8, cy + 7 + hop), QPointF(cx + sign * 22, cy + 4 + hop))
        painter.drawLine(QPointF(cx + sign * 8, cy + 9 + hop), QPointF(cx + sign * 21, cy + 12 + hop))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 150))
    painter.drawEllipse(QPointF(cx - 24, cy + 2 + hop), 4.2, 2.7)
    painter.drawEllipse(QPointF(cx + 24, cy + 2 + hop), 4.2, 2.7)
    if visual == SLEEPING:
        _draw_sleep_marks(painter, cx + 23, cy - 26, accent, phase)


def _draw_owl(
    painter: QPainter,
    buddy: Character,
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    """A little round owl with feather tufts, facial discs, and a beak."""
    bob = math.sin(phase * 1.1) * 1.0 + typing * math.sin(phase * 6.0) * 0.8
    if visual == SLEEPING:
        bob = math.sin(phase * 0.35) * 0.5
    body, trim, accent = buddy.body, buddy.trim, buddy.accent

    # Folded wings stick out at the sides; the tips flap on a busy desk.
    flap = math.sin(phase * 4.0) * min(1.0, typing + (0.35 if visual == SCATTER else 0.0)) * 5.0
    if visual != SLEEPING:
        # Even a folded wing breathes; the owl reads as alive when you look over.
        flap += math.sin(phase * 2.1) * 2.4
    for sign in (-1, 1):
        wing = QPainterPath()
        wing.moveTo(cx + sign * 22, cy - 2 + bob)
        wing.cubicTo(cx + sign * 45, cy - 18 + bob - flap, cx + sign * 48, cy + 16 + bob + flap, cx + sign * 28, cy + 29 + bob)
        wing.cubicTo(cx + sign * 20, cy + 19 + bob, cx + sign * 19, cy + 8 + bob, cx + sign * 22, cy - 2 + bob)
        painter.setPen(QPen(_qc(trim, 220), 1.5))
        painter.setBrush(_qc(body, 255))
        painter.drawPath(wing)
        painter.setPen(QPen(_qc(accent, 135), 1.0))
        painter.drawLine(QPointF(cx + sign * 29, cy + 5 + bob), QPointF(cx + sign * 40, cy + 17 + bob))
        painter.drawLine(QPointF(cx + sign * 28, cy + 12 + bob), QPointF(cx + sign * 38, cy + 22 + bob))

    # Ear tufts, unmistakably owl-shaped rather than moth wings.
    painter.setPen(QPen(_qc(trim, 225), 1.4))
    painter.setBrush(_qc(body, 255))
    left_tuft = QPainterPath()
    left_tuft.moveTo(cx - 29, cy - 27 + bob)
    left_tuft.lineTo(cx - 38, cy - 48 + bob)
    left_tuft.quadTo(cx - 22, cy - 43 + bob, cx - 11, cy - 29 + bob)
    left_tuft.closeSubpath()
    right_tuft = QPainterPath()
    right_tuft.moveTo(cx + 29, cy - 27 + bob)
    right_tuft.lineTo(cx + 38, cy - 48 + bob)
    right_tuft.quadTo(cx + 22, cy - 43 + bob, cx + 11, cy - 29 + bob)
    right_tuft.closeSubpath()
    painter.drawPath(left_tuft)
    painter.drawPath(right_tuft)

    # Round body and cream feathered bib.
    painter.setPen(QPen(_qc(trim, 235), 1.8))
    painter.setBrush(_qc(body, 255))
    painter.drawEllipse(QRectF(cx - 37, cy - 34 + bob, 74, 83))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 205))
    bib = QPainterPath()
    bib.moveTo(cx - 24, cy + 3 + bob)
    bib.quadTo(cx, cy - 7 + bob, cx + 24, cy + 3 + bob)
    bib.quadTo(cx + 27, cy + 33 + bob, cx, cy + 39 + bob)
    bib.quadTo(cx - 27, cy + 33 + bob, cx - 24, cy + 3 + bob)
    painter.drawPath(bib)
    painter.setPen(QPen(_qc(trim, 80), 0.8))
    for row, y in enumerate((12, 19, 26, 32)):
        width = 11 + row * 3
        painter.drawArc(QRectF(cx - width, cy + y + bob, width * 2, 11), 205 * 16, 130 * 16)

    # Pale face disks frame the very large golden eyes.
    blink = visual == SLEEPING or _blink(phase, 0.28)
    for sign in (-1, 1):
        ex = cx + sign * 14
        painter.setPen(QPen(_qc(trim, 100), 0.8))
        painter.setBrush(QColor(255, 239, 205, 240))
        painter.drawEllipse(QRectF(ex - 14, cy - 25 + bob, 28, 29))
        if blink:
            painter.setPen(QPen(_qc(trim, 230), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(ex - 7, cy - 12 + bob, 14, 6), 200 * 16, 140 * 16)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 250, 255))
            painter.drawEllipse(QRectF(ex - 8.5, cy - 21 + bob, 17, 20))
            painter.setBrush(_qc((202, 139, 54), 255))
            painter.drawEllipse(QPointF(ex + look_x * 1.4, cy - 11 + bob + look_y), 5.7, 6.5)
            painter.setBrush(QColor(35, 29, 29, 255))
            painter.drawEllipse(QPointF(ex + look_x * 1.6, cy - 10 + bob + look_y), 2.6, 4.1)
            painter.setBrush(QColor(255, 255, 255, 235))
            painter.drawEllipse(QPointF(ex - 2 + look_x, cy - 15 + bob), 1.4, 1.4)
        # Fine round frames give Hoot a thoughtful, bookish silhouette.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(_qc((232, 195, 127), 210), 1.0))
        painter.drawEllipse(QRectF(ex - 9.2, cy - 22 + bob, 18.4, 21.5))
    painter.setPen(QPen(_qc((232, 195, 127), 210), 1.0))
    painter.drawLine(QPointF(cx - 1.8, cy - 13 + bob), QPointF(cx + 1.8, cy - 13 + bob))

    # Small golden beak and feet.
    beak = QPainterPath()
    beak.moveTo(cx - 5, cy - 1 + bob)
    beak.lineTo(cx + 5, cy - 1 + bob)
    beak.lineTo(cx, cy + 7 + bob)
    beak.closeSubpath()
    painter.setPen(QPen(_qc(trim, 160), 0.7))
    painter.setBrush(_qc((242, 174, 73), 255))
    painter.drawPath(beak)
    painter.setPen(QPen(_qc((221, 153, 68), 255), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for sign in (-1, 1):
        x = cx + sign * 13
        painter.drawLine(QPointF(x, cy + 43 + bob), QPointF(x, cy + 47 + bob))
        painter.drawLine(QPointF(x, cy + 46 + bob), QPointF(x - sign * 4, cy + 48 + bob))
        painter.drawLine(QPointF(x, cy + 46 + bob), QPointF(x + sign * 4, cy + 48 + bob))
    if visual == SLEEPING:
        _draw_sleep_marks(painter, cx + 24, cy - 36, accent, phase)


def _draw_frog(
    painter: QPainter,
    buddy: Character,
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    bob = math.sin(phase * 1.7) * 1.1 + typing * math.sin(phase * 8) * 1.2
    if visual == SLEEPING:
        bob = math.sin(phase * 0.4) * 0.7
    body = buddy.body
    trim = buddy.trim
    accent = buddy.accent

    # Back feet.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(body, 255))
    for sign in (-1, 1):
        painter.drawEllipse(QRectF(cx + sign * 28 - 10, cy + 25 + bob, 20, 10))

    painter.setPen(QPen(_qc(trim, 225), 1.7))
    painter.setBrush(_qc(body, 255))
    painter.drawEllipse(QRectF(cx - 35, cy - 4 + bob, 70, 40))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 150))
    painter.drawEllipse(QRectF(cx - 21, cy + 3 + bob, 42, 27))

    # Eye bumps.
    painter.setBrush(_qc(body, 255))
    painter.setPen(QPen(_qc(trim, 225), 1.6))
    for sign in (-1, 1):
        painter.drawEllipse(QRectF(cx + sign * 16 - 13, cy - 38 + bob, 26, 26))

    # Front toes.
    painter.setPen(QPen(_qc(trim, 190), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for sign in (-1, 1):
        for toe in (-1, 0, 1):
            painter.drawLine(
                QPointF(cx + sign * 18 + toe * 3.5, cy + 30 + bob),
                QPointF(cx + sign * 18 + toe * 5.0, cy + 35 + bob),
            )

    # Eyes.
    blink = visual == SLEEPING or _blink(phase, 0.33)
    for sign in (-1, 1):
        ex = cx + sign * 16
        if blink:
            painter.setPen(QPen(_qc(trim, 235), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(ex - 7, cy - 31 + bob, 14, 7), 200 * 16, 140 * 16)
            continue
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(250, 252, 246, 250))
        painter.drawEllipse(QRectF(ex - 8, cy - 34 + bob, 16, 16))
        painter.setBrush(QColor(34, 48, 38, 250))
        shift = 0.0
        if visual == SCATTER:
            shift = math.sin(phase * 6.0) * 2.4
        shift += look_x * 2.0
        painter.drawEllipse(QRectF(ex - 3.6 + shift, cy - 29 + bob + look_y * 1.2, 7.2, 7.2))
        painter.setBrush(QColor(255, 255, 255, 235))
        painter.drawEllipse(QPointF(ex - 1.6 + shift, cy - 27 + bob + look_y * 1.2), 1.5, 1.5)

    # Mouth.
    width = 18 if visual != SCATTER else 22
    _mood_mouth(painter, cx, cy - 10 + bob, mood, trim, accent, float(width))

    # Cheek dots.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(buddy.accent, 170))
    painter.drawEllipse(QRectF(cx - 29, cy - 14 + bob, 7, 4))
    painter.drawEllipse(QRectF(cx + 22, cy - 14 + bob, 7, 4))

    if visual == SLEEPING:
        _draw_sleep_marks(painter, cx + 22, cy - 30, accent, phase)


def _draw_ghost(
    painter: QPainter,
    buddy: Character,
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    bob = math.sin(phase * 1.3) * 2.2 + typing * math.sin(phase * 7) * 1.0
    body = buddy.body
    trim = buddy.trim
    accent = buddy.accent
    top = cy - 38 + bob
    bottom = cy + 28 + bob

    path = QPainterPath()
    path.moveTo(cx - 26, bottom)
    path.lineTo(cx - 26, cy - 10 + bob)
    path.cubicTo(cx - 26, top - 8, cx + 26, top - 8, cx + 26, cy - 10 + bob)
    path.lineTo(cx + 26, bottom)
    scallops = 4
    step = 52.0 / scallops
    for index in range(scallops):
        x0 = cx + 26 - index * step
        path.quadTo(x0 - step / 2, bottom - 7, x0 - step, bottom)
    path.closeSubpath()

    painter.setPen(QPen(_qc(accent, 210), 1.5))
    painter.setBrush(_qc(body, 228))
    painter.drawPath(path)

    # Little arms.
    painter.setPen(QPen(_qc(body, 235), 5.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(cx - 25, cy + 2 + bob), QPointF(cx - 34, cy + 8 + bob))
    painter.drawLine(QPointF(cx + 25, cy + 2 + bob), QPointF(cx + 34, cy + 8 + bob))

    # Face.
    painter.setPen(Qt.PenStyle.NoPen)
    if visual == SLEEPING or _blink(phase, 0.3):
        painter.setPen(QPen(_qc(trim, 235), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(cx - 15, cy - 24 + bob, 10, 6), 200 * 16, 140 * 16)
        painter.drawArc(QRectF(cx + 5, cy - 24 + bob, 10, 6), 200 * 16, 140 * 16)
    else:
        painter.setBrush(QColor(48, 38, 68, 245))
        eye_w = 6.0 if visual != SCATTER else 7.0
        painter.drawEllipse(QRectF(cx - 13, cy - 26 + bob, eye_w, 8.0))
        painter.drawEllipse(QRectF(cx + 7, cy - 26 + bob, eye_w, 8.0))
        painter.setBrush(QColor(255, 255, 255, 235))
        painter.drawEllipse(QPointF(cx - 11 + 1 + look_x * 2.0, cy - 24 + bob + look_y * 1.4), 1.2, 1.2)
        painter.drawEllipse(QPointF(cx + 9 + 1 + look_x * 2.0, cy - 24 + bob + look_y * 1.4), 1.2, 1.2)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        mouth_w = 10 if visual != SCATTER else 13
        _mood_mouth(painter, cx, cy - 12 + bob, mood, trim, accent, float(mouth_w))

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(buddy.accent, 120))
    painter.drawEllipse(QRectF(cx - 21, cy - 16 + bob, 7, 4))
    painter.drawEllipse(QRectF(cx + 14, cy - 16 + bob, 7, 4))

    if visual == SLEEPING:
        _draw_sleep_marks(painter, cx + 18, cy - 34, accent, phase)


def _draw_axolotl(
    painter: QPainter,
    buddy: Character,
    cx: float,
    cy: float,
    visual: str,
    phase: float,
    typing: float,
    mood: str = "happy",
    look_x: float = 0.0,
    look_y: float = 0.0,
) -> None:
    bob = math.sin(phase * 1.5) * 1.2 + typing * math.sin(phase * 9) * 1.3
    if visual == SLEEPING:
        bob = math.sin(phase * 0.42) * 0.7
    body = buddy.body
    trim = buddy.trim
    accent = buddy.accent

    # Tail.
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(_qc(body, 240), 7.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    tail = QPainterPath()
    tail.moveTo(cx - 26, cy + 28 + bob)
    tail.cubicTo(cx - 48, cy + 26, cx - 52, cy + 6, cx - 40, cy + 2)
    painter.drawPath(tail)

    # Gills: three fronds each side.
    for sign in (-1, 1):
        for index, angle in enumerate((-28, -4, 20)):
            length = 13 + index * 2
            base = QPointF(cx + sign * 24, cy - 22 + bob + index * 5)
            tip = QPointF(
                base.x() + sign * (length * math.cos(math.radians(angle))),
                base.y() + length * math.sin(math.radians(angle)),
            )
            painter.setPen(QPen(_qc(buddy.accent, 245), 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(base, tip)
            painter.setPen(QPen(_qc(trim, 150), 1.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(tip, QPointF(tip.x() + sign * 3, tip.y() - 3))

    painter.setPen(QPen(_qc(trim, 220), 1.7))
    painter.setBrush(_qc(body, 255))
    painter.drawEllipse(QRectF(cx - 31, cy - 8 + bob, 62, 42))
    painter.drawEllipse(QRectF(cx - 27, cy - 38 + bob, 54, 46))

    # Belly.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(accent, 135))
    painter.drawEllipse(QRectF(cx - 16, cy + 4 + bob, 32, 24))

    # Feet.
    painter.setBrush(_qc(body, 255))
    for sign in (-1, 1):
        painter.drawEllipse(QRectF(cx + sign * 20 - 7, cy + 28 + bob, 14, 8))

    # Face.
    blink = visual == SLEEPING or _blink(phase, 0.36)
    for sign in (-1, 1):
        ex = cx + sign * 12
        if blink:
            painter.setPen(QPen(_qc(trim, 235), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(ex - 6, cy - 24 + bob, 12, 6), 200 * 16, 140 * 16)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(52, 34, 48, 245))
            painter.drawEllipse(QRectF(ex - 3.4, cy - 27 + bob, 6.8, 7.6))
            painter.setBrush(QColor(255, 255, 255, 230))
            painter.drawEllipse(QPointF(ex - 1.4 + look_x * 1.8, cy - 25 + bob + look_y * 1.2), 1.2, 1.2)
    # Smile.
    _mood_mouth(painter, cx, cy - 12 + bob, mood, trim, accent, 14.0)

    # Blush.
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_qc(buddy.accent, 210))
    painter.drawEllipse(QRectF(cx - 23, cy - 14 + bob, 7, 4))
    painter.drawEllipse(QRectF(cx + 16, cy - 14 + bob, 7, 4))

    if visual == SLEEPING:
        _draw_sleep_marks(painter, cx + 20, cy - 32, trim, phase)


# --------------------------------------------------------------------------
# Scene furniture
# --------------------------------------------------------------------------


def _draw_sprite(painter: QPainter, cx: float, cy: float, sprite: QPixmap) -> None:
    max_h = 112.0
    max_w = 120.0
    # Fit in both directions. A small hand-drawn buddy should still be visible
    # instead of arriving as a twenty-pixel dot.
    scale = min(max_h / max(1, sprite.height()), max_w / max(1, sprite.width()))
    width = sprite.width() * scale
    height = sprite.height() * scale
    painter.drawPixmap(
        QRectF(cx - width / 2, cy - height / 2 + 2, width, height),
        sprite,
        QRectF(0, 0, sprite.width(), sprite.height()),
    )


def _draw_ring(
    painter: QPainter,
    cx: float,
    cy: float,
    colors: dict[str, tuple[int, int, int]],
    progress: float,
    celebrate: float,
) -> None:
    radius = 68
    rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(_qc(colors["ring"], 50), 2.6))
    painter.drawEllipse(rect)
    span = int(-max(0.02, progress) * 360 * 16)
    painter.setPen(QPen(_qc(colors["ring"], 230), 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawArc(rect, 90 * 16, span)
    if celebrate > 0:
        _draw_burst(painter, cx, cy, colors, celebrate)


def _draw_trick_sparkles(
    painter: QPainter,
    cx: float,
    cy: float,
    colors: dict[str, tuple[int, int, int]],
    sparkle: float,
    phase: float,
) -> None:
    """Four-point twinkles orbiting the buddy while a trick is running."""
    painter.setPen(Qt.PenStyle.NoPen)
    for index in range(6):
        angle = phase * 1.7 + index * math.tau / 6.0
        radius = 42.0 + 15.0 * math.sin(phase * 2.1 + index)
        x = cx + math.cos(angle) * radius
        y = cy + math.sin(angle) * radius * 0.78
        size = 1.2 + 1.7 * abs(math.sin(phase * 3.0 + index))
        alpha = int(210 * sparkle * (0.45 + 0.55 * abs(math.sin(phase * 2.0 + index))))
        painter.setBrush(_qc(colors["core"], alpha))
        painter.drawEllipse(QPointF(x, y), size, size * 0.34)
        painter.drawEllipse(QPointF(x, y), size * 0.34, size)


def _draw_burst(
    painter: QPainter,
    cx: float,
    cy: float,
    colors: dict[str, tuple[int, int, int]],
    celebrate: float,
) -> None:
    radius = 48 + (1.0 - celebrate) * 32
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(_qc(colors["ring"], int(200 * celebrate)), 1.8))
    painter.drawEllipse(QPointF(cx, cy), radius, radius * 0.92)


def _draw_dew(painter: QPainter, cx: float, cy: float, level: float, phase: float) -> None:
    pulse = 0.5 + 0.5 * math.sin(phase * 1.4)
    height = 10 + 12 * level
    alpha = int(130 + 90 * level * (0.65 + 0.35 * pulse))
    drop = QPainterPath()
    top_y = cy + 44 - height
    drop.moveTo(cx + 42, top_y)
    drop.quadTo(cx + 54, top_y + height * 0.55, cx + 42, top_y + height)
    drop.quadTo(cx + 30, top_y + height * 0.55, cx + 42, top_y)
    painter.setPen(QPen(QColor(210, 236, 255, alpha), 0.9))
    painter.setBrush(QColor(150, 206, 255, int(alpha * 0.7)))
    painter.drawPath(drop)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 180))
    painter.drawEllipse(QPointF(cx + 38, top_y + height * 0.38), 1.3, 1.8)


def _draw_caption(
    painter: QPainter,
    width: int,
    height: int,
    colors: dict[str, tuple[int, int, int]],
    buddy: Character,
    activity_label: str,
    intention: str,
    clock_text: str | None,
    history: list[tuple[str, float, bool]] | None,
    display_name: str,
    *,
    perf_line: str = "",
) -> None:
    plate_h = 44 + (14 if intention else 0) + (13 if perf_line else 0)
    plate = QRectF(PLATE_MARGIN, height - plate_h - 12, width - PLATE_MARGIN * 2, plate_h)
    painter.setPen(QPen(_qc(buddy.accent, 55), 1.0))
    painter.setBrush(_qc(colors["plate"], 140))
    painter.drawRoundedRect(plate, 13, 13)

    painter.setPen(_qc(colors["text"], 240))
    title_font = QFont("Segoe UI", 11)
    title_font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(title_font)
    painter.drawText(
        QRectF(plate.x(), plate.y() + 5, plate.width(), 18),
        Qt.AlignmentFlag.AlignHCenter,
        display_name,
    )

    status = clock_text or activity_label
    sub_font = QFont("Segoe UI", 8)
    painter.setFont(sub_font)
    painter.setPen(_qc(buddy.accent, 245))
    painter.drawText(
        QRectF(plate.x(), plate.y() + 23, plate.width(), 15),
        Qt.AlignmentFlag.AlignHCenter,
        status,
    )
    row_y = plate.y() + 39
    if intention:
        line_font = QFont("Segoe UI", 7)
        line_font.setItalic(True)
        painter.setFont(line_font)
        painter.setPen(_qc(colors["text"], 190))
        shown = QFontMetrics(line_font).elidedText(
            intention, Qt.TextElideMode.ElideRight, int(plate.width()) - 16
        )
        painter.drawText(
            QRectF(plate.x() + 6, row_y, plate.width() - 12, 14),
            Qt.AlignmentFlag.AlignHCenter,
            shown,
        )
        row_y += 14
    if perf_line:
        perf_font = QFont("Segoe UI", 7)
        perf_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(perf_font)
        painter.setPen(_qc(colors["ring"], 215))
        perf_shown = QFontMetrics(perf_font).elidedText(
            perf_line, Qt.TextElideMode.ElideRight, int(plate.width()) - 16
        )
        painter.drawText(
            QRectF(plate.x() + 6, row_y, plate.width() - 12, 12),
            Qt.AlignmentFlag.AlignHCenter,
            perf_shown,
        )
    if history:
        _draw_sparkline(painter, plate, colors, history)


def _draw_sparkline(
    painter: QPainter,
    plate: QRectF,
    colors: dict[str, tuple[int, int, int]],
    history: list[tuple[str, float, bool]],
) -> None:
    """Seven tiny bars in the plate's top-right corner: six days and today."""
    values = [seconds for _day, seconds, _today in history]
    if not values or max(values) <= 0:
        return
    bar_w, gap, height = 2.5, 2.0, 9.0
    total = len(history) * bar_w + (len(history) - 1) * gap
    x0 = plate.right() - 9 - total
    base = plate.y() + 6 + height
    peak = max(values)
    painter.setPen(Qt.PenStyle.NoPen)
    for index, (_day, seconds, is_today) in enumerate(history):
        share = seconds / peak if peak > 0 else 0.0
        bar_h = 2.2 + (height - 2.2) * share
        alpha = 235 if is_today else 90
        painter.setBrush(_qc(colors["ring"], alpha))
        painter.drawRoundedRect(
            QRectF(x0 + index * (bar_w + gap), base - bar_h, bar_w, bar_h),
            1.1,
            1.1,
        )


def build_tray_icon(
    palette: str, character: Character | str = "moth", coat: str = NATURAL
) -> QIcon:
    """A small buddy, scaled down from the same body the window paints."""
    buddy = get_character(character if isinstance(character, str) else character.key)
    if coat != NATURAL:
        buddy = recolour(buddy, coat)
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    colors = PALETTES.get(palette, PALETTES["amber"])
    if coat != NATURAL:
        colors = tinted_palette(colors, coat)
    painter.translate(32, 36)
    painter.scale(0.44, 0.44)
    painter.translate(-CANVAS_W / 2, -BODY_Y)
    _draw_halo(painter, CANVAS_W / 2, BODY_Y + 4, colors, CALM, 0.85, 0)
    _draw_character(painter, buddy, colors, CANVAS_W / 2, BODY_Y + 2, CALM, 0.7, 0.85, 0.0)
    painter.end()
    return QIcon(pix)
