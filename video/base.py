"""What every part of the explainer shares: captions, the long line, the AI, the text bubble."""

from __future__ import annotations

import itertools
import os
import textwrap
from pathlib import Path

import numpy as np
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    WHITE,
    AnimationGroup,
    Create,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    Line,
    Rectangle,
    ReplacementTransform,
    Scene,
    SurroundingRectangle,
    Transform,
    VGroup,
    smooth,
)
from parts import (
    BAR_H,
    BAR_Y,
    BG,
    BUBBLE_LEFT,
    BUBBLE_TOP,
    BUBBLE_W,
    CYAN,
    INK,
    LINE_LEFT,
    LINE_RIGHT,
    LINE_W,
    MAP_Y,
    PANEL,
    bubble_around,
    caption,
    cover_text,
    glyph_ranges,
    spot_marker,
    x_of,
)
from story import OPENING, build

LOG = Path(os.environ["EXPLAINER_LOG"]) if os.environ.get("EXPLAINER_LOG") else None
COVER_LINE = 66  # letters a line of the visible text
COVER_HEIGHT = 1.75  # so four lines still fit above the bottom of the frame
MAP_MIN = 0.07  # the window on the little line never gets thinner than this


def _first_half(t: float) -> float:
    return smooth(min(1.0, 2 * t))


def _second_half(t: float) -> float:
    return smooth(max(0.0, 2 * t - 1))


class Base(Scene):
    def setup(self) -> None:
        self.camera.background_color = BG
        self.story = build()
        self.caption = None
        self.ranges = glyph_ranges([OPENING, *[s.token for s in self.story.steps]])

    def remove(self, *mobjects):
        # Cairo's remove drops only the very objects named. Pieces animated one by
        # one also sit in the scene through the groups those animations made, so
        # take whole families out, or old glyphs stay on screen.
        return super().remove(*[member for m in mobjects for member in m.get_family()])

    def mark(self, act: str) -> None:
        if LOG:
            with LOG.open("a") as log:
                log.write(f"{act} {self.renderer.time:.1f}\n")

    # ---------------------------------------------------------------- captions

    def say(self, markup: str, *also, run_time: float = 0.5, hold: float = 0.0) -> None:
        """Show a caption (replacing the last one), with any other animations alongside."""
        new = caption(markup)
        # The old caption is gone before the new one comes, so they never overlap.
        swap = [FadeIn(new, shift=DOWN * 0.12, rate_func=_second_half)]
        if self.caption is not None:
            swap.append(FadeOut(self.caption, shift=UP * 0.12, rate_func=_first_half))
        self.play(*swap, *also, run_time=run_time)
        self.caption = new
        if hold:
            self.wait(hold)

    def unsay(self, *also, run_time: float = 0.4) -> None:
        if self.caption is not None:
            self.play(FadeOut(self.caption), *also, run_time=run_time)
            self.caption = None

    # ------------------------------------------------------------------ the AI

    def think(self, run_time: float = 0.5) -> LaggedStart:
        return LaggedStart(
            *[
                AnimationGroup(*[Indicate(node, color=WHITE, scale_factor=1.5) for node in layer])
                for layer in self.model.layers
            ],
            lag_ratio=0.35,
            run_time=run_time,
        )

    # ------------------------------------------------------- the visible text

    def make_cover(self) -> None:
        """The visible text laid out for the wide bubble, every glyph its own piece."""
        self.cover = cover_text(self.story.text, width=COVER_LINE).scale_to_fit_width(BUBBLE_W - 0.6)
        if self.cover.height > COVER_HEIGHT:
            self.cover.scale_to_fit_height(COVER_HEIGHT)
        self.cover.move_to([BUBBLE_LEFT + 0.3 + self.cover.width / 2, BUBBLE_TOP - 0.28 - self.cover.height / 2, 0])
        lines = textwrap.wrap(" ".join(self.story.text.split()), COVER_LINE)
        self.line_ends = list(itertools.accumulate(len(line.replace(" ", "")) for line in lines))

    def glyphs(self, piece: int) -> VGroup:
        """The glyphs of piece ``piece`` of the text (0 = the opening)."""
        return VGroup(*[self.cover[i] for i in self.ranges[piece]])

    def bubble_for(self, glyph_end: int):
        lines = next(n for n, end in enumerate(self.line_ends, 1) if end >= glyph_end)
        shown = VGroup(*self.cover[: self.line_ends[lines - 1]])
        box = bubble_around(shown, INK, fill=0.05)
        box.stretch_to_fit_width(BUBBLE_W).align_to([BUBBLE_LEFT, 0, 0], LEFT)
        box.stretch_to_fit_height(BUBBLE_TOP - shown.get_bottom()[1] + 0.28)
        return box.align_to([0, BUBBLE_TOP, 0], UP)

    # ------------------------------------------------- the line and its window

    def map_window(self, low: float, high: float) -> Rectangle:
        """The current window, drawn on the little line that stands for the whole 0..1."""
        left, right = x_of(low), x_of(high)
        if right - left < MAP_MIN:
            middle = x_of(self.story.spot)
            left, right = middle - MAP_MIN / 2, middle + MAP_MIN / 2
        box = Rectangle(width=right - left, height=0.3, color=CYAN, stroke_width=2.5)
        return box.set_fill(CYAN, 0.35).move_to([(left + right) / 2, MAP_Y, 0])

    def magnifier(self, window: Rectangle) -> VGroup:
        """Two lines from the window on the little line out to the ends of the big one."""
        top = BAR_Y + BAR_H / 2
        return VGroup(
            Line(window.get_corner(DOWN + LEFT), [LINE_LEFT, top, 0], color=CYAN, stroke_width=1.5, stroke_opacity=0.5),
            Line(window.get_corner(DOWN + RIGHT), [LINE_RIGHT, top, 0], color=CYAN, stroke_width=1.5, stroke_opacity=0.5),
        )

    def zoomed(self, slices: VGroup, slot: int) -> list:
        """The chosen slice grows to the whole line; the others are pushed out past its ends."""
        moves = []
        for n, part in enumerate(slices):
            box = part[0].copy()
            if n == slot:
                box.stretch_to_fit_width(LINE_W).move_to([0, BAR_Y, 0]).set_fill(PANEL, 1)
            else:
                edge = LINE_LEFT if n < slot else LINE_RIGHT
                box.stretch_to_fit_width(0.001).move_to([edge, BAR_Y, 0]).set_opacity(0)
            moves.append(Transform(part[0], box))
            moves.append(FadeOut(part[1]))
        return moves

    def spot_at(self, point: float) -> VGroup:
        return spot_marker(x_of(point))

    def _flip(self, top, stream, result, slow: int) -> None:
        """Column by column: the result is the top bit, flipped where the key stream has a 1."""
        for j in range(slow):
            box = SurroundingRectangle(VGroup(top[j], stream[j]), color=INK, buff=0.06, corner_radius=0.05, stroke_width=2)
            flipped = self.story.stream[j] == "1"
            self.play(Create(box), run_time=0.15)
            self.play(
                ReplacementTransform(top[j].copy(), result[j], path_arc=np.pi if flipped else 0),
                Indicate(stream[j], color=WHITE, scale_factor=1.5 if flipped else 1.0),
                run_time=0.45,
            )
            self.play(FadeOut(box), run_time=0.1)
        rest = range(slow, len(top))
        self.play(
            LaggedStart(
                *[
                    ReplacementTransform(top[j].copy(), result[j], path_arc=np.pi if self.story.stream[j] == "1" else 0)
                    for j in rest
                ],
                lag_ratio=0.06,
            ),
            run_time=1.6,
        )
