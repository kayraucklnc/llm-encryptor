"""Shapes, colours and layout shared by the explainer scene."""

from __future__ import annotations

import itertools
import json
import textwrap
from dataclasses import dataclass
from pathlib import Path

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
    ImageMobject,
    Line,
    Rectangle,
    RegularPolygon,
    RoundedRectangle,
    Text,
    Triangle,
    VGroup,
)
from manim.constants import RESAMPLING_ALGORITHMS

BG = "#0A0E1A"
AMBER = "#FFB547"  # the secret, readable
CYAN = "#3DDCFF"  # encrypted bits, and the point they make
MAGENTA = "#FF4FA0"  # the tag
PURPLE = "#A78BFA"  # the model
GOLD = "#FFD166"  # the password
GREEN = "#4ADE80"
INK = "#E8ECF4"
MUTED = "#6B7280"
PANEL = "#141B2D"
PANEL_ALT = "#1A2338"
EDGE = "#2C3752"

SANS = "Avenir Next"
MONO = "Menlo"

# Where things sit while the model writes (and, later, reads).
BITS_Y = 3.4
BAR_X, BAR_W = -0.35, 0.8
BAR_TOP, BAR_BOT = 2.45, -3.05
BAR_H = BAR_TOP - BAR_BOT
MODEL_AT = np.array([-5.65, -0.3, 0])
CHIP_RIGHT = -1.25
BUBBLE_LEFT, BUBBLE_TOP, BUBBLE_W = 0.75, 2.45, 5.9
GRID_SIDE = 64  # 64 x 64 = the 4096 listed words


@dataclass(frozen=True)
class Trace:
    secret: str
    text: str
    opening: str
    packed: str
    sealed: str
    tag_bits: int
    words: list[dict]
    steps: list[dict]

    @property
    def tokens(self) -> list[str]:
        return [next(o["token"] for o in s["options"] if o["chosen"]) for s in self.steps]


def load_trace() -> Trace:
    raw = json.loads(Path(__file__).with_name("trace.json").read_text())
    keys = Trace.__dataclass_fields__
    trace = Trace(**{k: v for k, v in raw.items() if k in keys})
    assert " ".join((trace.opening + "".join(trace.tokens)).split()) == " ".join(trace.text.split())
    return trace


def y_of(point: float) -> float:
    """Height on the bar of a point in [0, 1): 0 at the top."""
    return BAR_TOP - point * BAR_H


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


def phone(width: float = 3.7, height: float = 6.9) -> VGroup:
    body = RoundedRectangle(
        width=width, height=height, corner_radius=0.42, color=EDGE, stroke_width=4
    ).set_fill(PANEL, 0.55)
    notch = RoundedRectangle(width=0.9, height=0.16, corner_radius=0.08, stroke_width=0)
    notch.set_fill(EDGE, 1).move_to(body.get_top() + DOWN * 0.25)
    # Behind whatever is shown on it, or its glass would dim the messages.
    return VGroup(body, notch).set_z_index(-1)


def bubble_around(mob, color: str, fill: float = 0.14, buff: float = 0.26) -> RoundedRectangle:
    box = RoundedRectangle(
        width=mob.width + 2 * buff,
        height=mob.height + 2 * buff,
        corner_radius=0.22,
        color=color,
        stroke_width=2.5,
    )
    return box.set_fill(color, fill).move_to(mob)


def secret_bubble(secret: str) -> VGroup:
    words = Text(secret, font=SANS, font_size=40, color=AMBER, weight="SEMIBOLD")
    return VGroup(bubble_around(words, AMBER), words)


def lines_of(text: str, width: int = 25) -> str:
    return "\n".join(textwrap.wrap(" ".join(text.split()), width))


def cover_text(text: str) -> Text:
    """The visible text laid out in lines, every glyph its own piece."""
    cover = Text(lines_of(text), font=SANS, font_size=34, line_spacing=0.9, color=INK)
    cover.scale_to_fit_width(BUBBLE_W - 0.55)
    return cover.move_to(
        [BUBBLE_LEFT + 0.28 + cover.width / 2, BUBBLE_TOP - 0.3 - cover.height / 2, 0]
    )


def glyph_ranges(pieces: list[str]) -> list[range]:
    """Which glyphs of the laid-out text each piece of it is (glyphs skip spaces)."""
    ranges, at = [], 0
    for piece in pieces:
        size = len("".join(piece.split()))
        ranges.append(range(at, at + size))
        at += size
    return ranges


def bit_row(bits: str, tag_bits: int, width: float = 12.6) -> Text:
    row = Text(bits[:tag_bits] + " " + bits[tag_bits:], font=MONO, font_size=30)
    row.scale_to_fit_width(width)
    for i, glyph in enumerate(row):
        glyph.set_color(MAGENTA if i < tag_bits else CYAN)
    return row


def chip(token: str, color: str = INK, size: int = 24) -> VGroup:
    label = Text(token.strip() or "·", font=SANS, font_size=size, color=color)
    box = RoundedRectangle(
        width=max(label.width + 0.32, 0.5),
        height=0.4,
        corner_radius=0.12,
        color=EDGE,
        stroke_width=2,
    ).set_fill(PANEL, 0.95)
    label.move_to(box)
    return VGroup(box, label)


def bar_frame() -> Rectangle:
    frame = Rectangle(width=BAR_W, height=BAR_H, color=INK, stroke_width=2.5)
    return frame.set_fill(PANEL, 1).move_to([BAR_X, (BAR_TOP + BAR_BOT) / 2, 0])


def slices(count: int) -> VGroup:
    """The bar shared out equally among ``count`` tokens (every token on offer counts the same)."""
    height = BAR_H / count
    parts = VGroup()
    for i in range(count):
        part = Rectangle(width=BAR_W, height=height, stroke_width=1.6, color=EDGE)
        part.set_fill(PANEL_ALT if i % 2 else PANEL, 1)
        parts.add(part.move_to([BAR_X, BAR_TOP - (i + 0.5) * height, 0]))
    return parts


def slice_center(count: int, index: int) -> float:
    return BAR_TOP - (index + 0.5) * BAR_H / count


def zoom_pivot(count: int, index: int) -> np.ndarray:
    """The point a stretch by ``count`` keeps still while slice ``index`` grows to the whole bar."""
    top = BAR_TOP - index * BAR_H / count
    return np.array([BAR_X, (BAR_TOP - count * top) / (1 - count), 0])


def marker() -> VGroup:
    tip = Triangle(color=CYAN, fill_opacity=1, stroke_width=0).scale(0.13).rotate(-PI / 2)
    tip.move_to([BAR_X - BAR_W / 2 - 0.16, 0, 0])
    beam = Line([BAR_X - BAR_W / 2, 0, 0], [BAR_X + BAR_W / 2, 0, 0], color=CYAN, stroke_width=3)
    glow = beam.copy().set_stroke(CYAN, width=12, opacity=0.25)
    return VGroup(glow, beam, tip)


def hasher() -> VGroup:
    outer = RegularPolygon(6, color=MAGENTA, stroke_width=4).scale(0.34)
    inner = RegularPolygon(6, color=MAGENTA, stroke_width=2).scale(0.18).rotate(PI / 6)
    return VGroup(outer, inner)


def lock_icon(color: str = GOLD) -> VGroup:
    body = RoundedRectangle(width=0.62, height=0.5, corner_radius=0.08, color=color, stroke_width=0)
    body.set_fill(color, 1)
    shackle = Arc(radius=0.2, start_angle=0, angle=PI, color=color, stroke_width=7)
    shackle.next_to(body, UP, buff=-0.02)
    return VGroup(shackle, body)


def check_mark(color: str = GREEN) -> VGroup:
    a, b, c = np.array([-0.22, 0.0, 0]), np.array([-0.06, -0.17, 0]), np.array([0.25, 0.2, 0])
    return VGroup(Line(a, b, color=color, stroke_width=8), Line(b, c, color=color, stroke_width=8))


def word_grid(side: float = 3.3) -> ImageMobject:
    """The 4096-word list as a 64 x 64 field of dots."""
    cell = 8
    image = np.zeros((GRID_SIDE * cell, GRID_SIDE * cell, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:cell, 0:cell]
    dot = ((yy - 3.5) ** 2 + (xx - 3.5) ** 2) <= 4.0
    tile = np.zeros((cell, cell, 4), dtype=np.uint8)
    tile[dot] = (92, 110, 150, 255)
    image[:] = np.tile(tile, (GRID_SIDE, GRID_SIDE, 1))
    grid = ImageMobject(image).set_resampling_algorithm(RESAMPLING_ALGORITHMS["bilinear"])
    return grid.set_height(side)


def grid_cell(grid: ImageMobject, index: int) -> np.ndarray:
    row, col = divmod(index, GRID_SIDE)
    step = grid.height / GRID_SIDE
    corner = grid.get_corner(UP + LEFT)
    return corner + np.array([(col + 0.5) * step, -(row + 0.5) * step, 0])
