"""Shapes, colours and layout shared by the explainer scenes."""

from __future__ import annotations

import itertools
import textwrap

import numpy as np
from manim import (
    DOWN,
    LEFT,
    PI,
    RIGHT,
    UP,
    Arc,
    ArcBetweenPoints,
    Circle,
    Dot,
    Line,
    MarkupText,
    Rectangle,
    RegularPolygon,
    RoundedRectangle,
    Text,
    Triangle,
    VGroup,
)

# A neutral charcoal ground; each idea keeps one colour all the way through.
BG = "#0F0F11"
AMBER = "#FB923C"  # the secret, readable (orange)
CYAN = "#2DD4BF"  # locked bits, the spot and the window (teal)
MAGENTA = "#F472B6"  # the fingerprint
PURPLE = "#A78BFA"  # the AI model
GOLD = "#FACC15"  # the password and its key stream
GREEN = "#4ADE80"
RED = "#F87171"
INK = "#F4F4F5"
SOFT = "#A1A1AA"
MUTED = "#71717A"
FREE = "#8B8B93"  # words that carry nothing
PANEL = "#1B1B1F"
PANEL_ALT = "#24242A"
EDGE = "#3F3F46"

SANS = "Avenir Next"
MONO = "Menlo"

CAPTION_Y = 3.45
BITS_Y = 2.7
MAP_Y = 2.0
LINE_LEFT, LINE_RIGHT = -6.0, 6.0
LINE_W = LINE_RIGHT - LINE_LEFT
BAR_Y, BAR_H = 0.85, 0.85
CHIPS_Y = -0.55
MODEL_AT = np.array([-6.05, CHIPS_Y, 0])
BUBBLE_TOP = -1.35
BUBBLE_LEFT, BUBBLE_W = -6.4, 12.8
PHONE_X = 4.6


def caption(markup: str) -> MarkupText:
    text = MarkupText(markup, font=SANS, font_size=30, color=INK)
    if text.width > 13.2:
        text.scale_to_fit_width(13.2)
    return text.move_to([0, CAPTION_Y, 0])


def tint(text: str, color: str) -> str:
    return f'<span foreground="{color}">{text}</span>'


def label(text: str, color: str = SOFT, size: int = 20) -> Text:
    return Text(text, font=SANS, font_size=size, color=color)


def bits_text(bits: str, color: str, size: int = 30) -> Text:
    return Text(bits, font=MONO, font_size=size, color=color)


def x_of(point: float) -> float:
    """Where a number between 0 and 1 sits on the long line."""
    return LINE_LEFT + point * LINE_W


def key_icon(color: str = GOLD) -> VGroup:
    ring = Circle(radius=0.2, color=color, stroke_width=7)
    start = ring.get_right()
    shaft = Line(start, start + RIGHT * 0.62, color=color, stroke_width=7)
    end = shaft.get_end()
    teeth = VGroup(
        Line(end, end + DOWN * 0.18, color=color, stroke_width=7),
        Line(end + LEFT * 0.16, end + LEFT * 0.16 + DOWN * 0.13, color=color, stroke_width=7),
    )
    return VGroup(ring, shaft, teeth)


def password_pill(password: str) -> VGroup:
    key = key_icon().scale(0.7)
    text = Text(password, font=MONO, font_size=24, color=GOLD).next_to(key, RIGHT, buff=0.2)
    box = RoundedRectangle(
        width=key.width + text.width + 0.7, height=0.62, corner_radius=0.31, color=GOLD, stroke_width=2
    ).set_fill(GOLD, 0.08)
    box.move_to(VGroup(key, text))
    pill = VGroup(box, key, text)
    pill.key = key  # type: ignore[attr-defined]
    return pill


def model_icon(color: str = PURPLE, scale: float = 1.0) -> VGroup:
    """A small network: three layers of nodes, every node joined to the next layer."""
    layers = []
    for x, count in zip((-0.6, 0, 0.6), (3, 4, 3)):
        ys = np.linspace(-(count - 1) * 0.28, (count - 1) * 0.28, count)
        layers.append(VGroup(*[Dot([x, y, 0], radius=0.085, color=color) for y in ys]))
    links = VGroup(
        *[
            Line(a.get_center(), b.get_center(), stroke_width=1.6, color=color, stroke_opacity=0.45)
            for left, right in itertools.pairwise(layers)
            for a in left
            for b in right
        ]
    )
    halo = Circle(radius=1.05, color=color, stroke_width=2, stroke_opacity=0.35)
    icon = VGroup(halo, links, *layers)
    icon.layers = layers  # type: ignore[attr-defined]
    return icon.scale(scale)


def eye_icon() -> VGroup:
    left, right = np.array([-0.55, 0, 0]), np.array([0.55, 0, 0])
    lids = VGroup(
        ArcBetweenPoints(left, right, angle=-PI / 2.1, color=INK, stroke_width=4),
        ArcBetweenPoints(left, right, angle=PI / 2.1, color=INK, stroke_width=4),
    )
    iris = Circle(radius=0.19, color=INK, stroke_width=3)
    pupil = Dot(radius=0.09, color=INK)
    eye = VGroup(lids, iris, pupil)
    eye.iris, eye.pupil = iris, pupil  # type: ignore[attr-defined]
    return eye


def phone(width: float = 3.7, height: float = 6.6) -> VGroup:
    body = RoundedRectangle(
        width=width, height=height, corner_radius=0.42, color=EDGE, stroke_width=4
    ).set_fill(PANEL, 0.55)
    notch = RoundedRectangle(width=0.9, height=0.16, corner_radius=0.08, stroke_width=0)
    notch.set_fill(EDGE, 1).move_to(body.get_top() + DOWN * 0.25)
    # Behind whatever is shown on it, or its glass would dim the messages.
    return VGroup(body, notch).set_z_index(-1)


def bubble_around(mob, color: str, fill: float = 0.12, buff: float = 0.24) -> RoundedRectangle:
    box = RoundedRectangle(
        width=mob.width + 2 * buff,
        height=mob.height + 2 * buff,
        corner_radius=0.22,
        color=color,
        stroke_width=2.5,
    )
    return box.set_fill(color, fill).move_to(mob)


def secret_bubble(secret: str, size: int = 40) -> VGroup:
    words = Text(secret, font=SANS, font_size=size, color=AMBER, weight="SEMIBOLD")
    return VGroup(bubble_around(words, AMBER), words)


def cover_text(text: str, width: int, size: int = 30) -> Text:
    """The visible text in lines of about ``width`` letters; every glyph is its own piece."""
    lines = "\n".join(textwrap.wrap(" ".join(text.split()), width))
    return Text(lines, font=SANS, font_size=size, line_spacing=0.85, color=INK)


def glyph_ranges(pieces: list[str]) -> list[range]:
    """Which glyphs of the laid-out text each piece is (glyphs skip spaces)."""
    ranges, at = [], 0
    for piece in pieces:
        size = len("".join(piece.split()))
        ranges.append(range(at, at + size))
        at += size
    return ranges


def chip(token: str, color: str = INK, size: int = 26) -> VGroup:
    text = Text(token.strip() or "·", font=SANS, font_size=size, color=color)
    box = RoundedRectangle(
        width=max(text.width + 0.34, 0.55), height=0.5, corner_radius=0.14, color=EDGE, stroke_width=2
    ).set_fill(PANEL, 0.95)
    text.move_to(box)
    return VGroup(box, text)


def line_bar() -> Rectangle:
    bar = Rectangle(width=LINE_W, height=BAR_H, color=INK, stroke_width=2.5)
    return bar.set_fill(PANEL, 1).move_to([0, BAR_Y, 0])


def slice_boxes(tokens: list[str], size: int = 26) -> VGroup:
    """The window shared out equally among ``tokens``, each slice labelled with its word."""
    width = LINE_W / len(tokens)
    parts = VGroup()
    for i, token in enumerate(tokens):
        box = Rectangle(width=width, height=BAR_H, stroke_width=2, color=EDGE)
        box.set_fill(PANEL_ALT if i % 2 else PANEL, 1).move_to([LINE_LEFT + (i + 0.5) * width, BAR_Y, 0])
        text = Text(token.strip(), font=SANS, font_size=size, color=INK)
        if text.width > width - 0.15:
            text.scale_to_fit_width(width - 0.15)
        # Labels above the boxes, whatever order they come on screen in.
        parts.add(VGroup(box.set_z_index(1), text.move_to(box).set_z_index(2)))
    return parts


def spot_marker(x: float) -> VGroup:
    tip = Triangle(color=CYAN, fill_opacity=1, stroke_width=0).scale(0.14).rotate(PI)
    tip.move_to([x, BAR_Y + BAR_H / 2 + 0.17, 0])
    beam = Line([x, BAR_Y - BAR_H / 2, 0], [x, BAR_Y + BAR_H / 2, 0], color=CYAN, stroke_width=4)
    glow = beam.copy().set_stroke(CYAN, width=14, opacity=0.25)
    return VGroup(glow, beam, tip)


def hasher(color: str = MAGENTA) -> VGroup:
    outer = RegularPolygon(6, color=color, stroke_width=4).scale(0.36)
    inner = RegularPolygon(6, color=color, stroke_width=2).scale(0.19).rotate(PI / 6)
    return VGroup(outer, inner)


def check_mark(color: str = GREEN) -> VGroup:
    a, b, c = np.array([-0.22, 0.0, 0]), np.array([-0.06, -0.17, 0]), np.array([0.25, 0.2, 0])
    return VGroup(Line(a, b, color=color, stroke_width=8), Line(b, c, color=color, stroke_width=8))


def lock_icon(color: str = CYAN) -> VGroup:
    body = RoundedRectangle(width=0.5, height=0.4, corner_radius=0.07, stroke_width=0).set_fill(color, 1)
    shackle = Arc(radius=0.16, start_angle=0, angle=PI, color=color, stroke_width=6)
    shackle.next_to(body, UP, buff=-0.02)
    return VGroup(shackle, body)


def letter_tile(char: str, size: int = 34) -> VGroup:
    """One character of the secret in a little box; a space shows as ␣."""
    text = Text("␣" if char == " " else char, font=MONO, font_size=size, color=AMBER)
    box = RoundedRectangle(width=0.62, height=0.72, corner_radius=0.1, color=AMBER, stroke_width=2)
    box.set_fill(AMBER, 0.1)
    return VGroup(box, text.move_to(box))


def masks() -> VGroup:
    """Background-coloured covers either side of the line: what slides past its ends is out of view."""
    height = BAR_H + 0.12
    left = Rectangle(width=2.0, height=height, stroke_width=0).set_fill(BG, 1)
    right = left.copy()
    left.move_to([LINE_LEFT - 1.0 - 0.02, BAR_Y, 0])
    right.move_to([LINE_RIGHT + 1.0 + 0.02, BAR_Y, 0])
    outline = Rectangle(width=LINE_W, height=BAR_H, color=INK, stroke_width=2.5).move_to([0, BAR_Y, 0])
    return VGroup(left, right, outline).set_z_index(4)
