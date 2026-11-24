"""How llm-encryptor hides a message, as a wordless animation.

Every token, probability, slice and bit on screen comes from one real run of
the app (video/trace.json, made by video/capture.py with qwen2.5:0.5b at the
default short density). The story:

1. Two phones share a password (the key) and a model.
2. Each word of the secret is a dot in the 4096-word list: 12 bits of position.
3. The password seals those bits: a tag (pink) and encrypted bits (blue).
4. The bits, read as a binary fraction, are one point on a bar from 0 to 1.
5. The model offers next tokens. Every likely enough one gets an equal slice
   of the bar; the token whose slice holds the point is written, and that
   slice becomes the whole bar. As the bar zooms in, the bits get settled.
6. The text travels; an onlooker sees an ordinary message.
7. The reader replays the same model over the same text, zooms the same way,
   reads the bits back, checks the tag, decrypts, and finds the words.

    uv run --python 3.12 --with manim manim -qh video/explainer.py Explainer
"""

from __future__ import annotations

import os
import random
import sys
from pathlib import Path

import numpy as np
from manim import (
    DOWN,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    WHITE,
    AnimationGroup,
    Circle,
    Create,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    Indicate,
    LaggedStart,
    Line,
    ReplacementTransform,
    Rotate,
    Scene,
    Succession,
    Text,
    Transform,
    VGroup,
    there_and_back,
)

sys.path.insert(0, str(Path(__file__).parent))
from parts import (
    AMBER,
    BAR_H,
    BAR_TOP,
    BAR_W,
    BAR_X,
    BG,
    BITS_Y,
    BUBBLE_LEFT,
    BUBBLE_TOP,
    BUBBLE_W,
    CHIP_RIGHT,
    CYAN,
    EDGE,
    GREEN,
    INK,
    MAGENTA,
    MODEL_AT,
    MONO,
    MUTED,
    PANEL,
    PURPLE,
    bar_frame,
    bit_row,
    bubble_around,
    check_mark,
    chip,
    cover_text,
    eye_icon,
    glyph_ranges,
    grid_cell,
    hasher,
    key_icon,
    lines_of,
    load_trace,
    marker,
    model_icon,
    phone,
    secret_bubble,
    slice_center,
    slices,
    word_grid,
    y_of,
)

FREE = "#8A93A6"  # words that carry nothing
PHONE_X = 4.6
PHONE_Y = -0.2
PROB_ANCHOR = -2.85  # probability bars grow left from here
PROB_MAX = 1.45
SLOW_STEPS = 2  # shown in full: offered, filtered, shared out, chosen, zoomed
MEDIUM_STEPS = 6
random.seed(7)
LOG = Path(os.environ["EXPLAINER_LOG"]) if os.environ.get("EXPLAINER_LOG") else None


def bits_text(bits: str, color: str, width: float | None = None) -> Text:
    row = Text(bits, font=MONO, font_size=30, color=color)
    return row.scale_to_fit_width(width) if width else row


def scrambled(row: Text) -> Text:
    noise = "".join(random.choice("01") for _ in range(len(row)))
    return bits_text(noise, INK).match_width(row).move_to(row)


class Explainer(Scene):
    def remove(self, *mobjects):
        # Cairo's remove drops only the very objects named. Pieces animated one by
        # one also sit in the scene through the groups those animations made, so
        # take whole families out, or old glyphs stay on screen.
        return super().remove(*[member for m in mobjects for member in m.get_family()])

    def mark(self, act: str) -> None:
        if LOG:
            with LOG.open("a") as log:
                log.write(f"{act} {self.renderer.time:.1f}\n")

    def construct(self) -> None:
        self.camera.background_color = BG
        self.trace = load_trace()
        self.tag_bits = self.trace.tag_bits
        self.cover = cover_text(self.trace.text)
        self.ranges = glyph_ranges([self.trace.opening, *self.trace.tokens])
        self.line_ends = self._line_ends()
        self.intro()
        self.mark("intro")
        packed = self.pack_words()
        self.mark("pack")
        self.row = self.seal(packed)
        self.mark("seal")
        self.to_point()
        self.mark("point")
        self.write()
        self.mark("write")
        self.send()
        self.mark("send")
        self.read()
        self.mark("read")
        self.unseal()
        self.mark("unseal")
        self.reveal()
        self.mark("end")

    # ---------------------------------------------------------------- helpers

    def _line_ends(self) -> list[int]:
        ends, at = [], 0
        for line in lines_of(self.trace.text).split("\n"):
            at += len(line.replace(" ", ""))
            ends.append(at)
        return ends

    def glyphs(self, step: int) -> VGroup:
        """The glyphs of the visible text that piece ``step`` (0 = the opening) is."""
        return VGroup(*[self.cover[i] for i in self.ranges[step]])

    def bubble_for(self, glyph_end: int):
        lines = next(n for n, end in enumerate(self.line_ends, 1) if end >= glyph_end)
        shown = VGroup(*self.cover[: self.line_ends[lines - 1]])
        box = bubble_around(shown, INK, fill=0.06)
        box.stretch_to_fit_width(BUBBLE_W).align_to([BUBBLE_LEFT, 0, 0], LEFT)
        box.stretch_to_fit_height(BUBBLE_TOP - shown.get_bottom()[1] + 0.3)
        return box.align_to([0, BUBBLE_TOP, 0], UP)

    def think(self, run_time: float = 0.5) -> LaggedStart:
        return LaggedStart(
            *[
                AnimationGroup(*[Indicate(node, color=WHITE, scale_factor=1.5) for node in layer])
                for layer in self.model.layers
            ],
            lag_ratio=0.35,
            run_time=run_time,
        )

    def phones(self) -> VGroup:
        """Two phones, each with the same key and the same model."""
        group = VGroup()
        for side in (-1, 1):
            body = phone().move_to([side * PHONE_X, PHONE_Y, 0])
            key = key_icon().scale(0.75).move_to(body.get_bottom() + UP * 0.62 + LEFT * 0.75)
            brain = model_icon(scale=0.36).move_to(body.get_bottom() + UP * 0.62 + RIGHT * 0.8)
            group.add(VGroup(body, key, brain))
        return group

    def in_phone(self, mob, side: int, top: float, width: float = 3.1):
        return mob.scale_to_fit_width(width).move_to([side * PHONE_X, 0, 0]).align_to([0, top, 0], UP)

    # ------------------------------------------------------------ 1. the setup

    def intro(self) -> None:
        phones = self.phones()
        bodies = [p[0] for p in phones]
        self.play(*[FadeIn(b, shift=UP * 0.3) for b in bodies], run_time=0.9)
        # One key and one model, the same on both sides.
        key = key_icon().scale(1.3).move_to(DOWN * 0.3)
        brain = model_icon(scale=0.7).move_to(DOWN * 2.2)
        self.play(GrowFromCenter(key), FadeIn(brain, scale=0.5), run_time=0.7)
        self.play(
            *[ReplacementTransform(key.copy(), p[1]) for p in phones],
            *[ReplacementTransform(brain.copy(), p[2]) for p in phones],
            FadeOut(key),
            FadeOut(brain),
            run_time=1.0,
        )
        self.remove(key, brain)
        eye = eye_icon().move_to(UP * 2.75)
        self.play(FadeIn(eye, scale=0.6), run_time=0.5)
        self.eye = eye

        secret = secret_bubble(self.trace.secret)
        self.in_phone(secret, -1, 2.75, width=2.9)
        self.play(GrowFromCenter(secret[0]), run_time=0.4)
        self.play(
            LaggedStart(*[FadeIn(g, scale=1.6) for g in secret[1]], lag_ratio=0.25), run_time=1.1
        )
        self.wait(0.4)
        self.secret = secret
        self.phone_group = phones
        self.play(
            FadeOut(phones),
            FadeOut(eye),
            secret.animate.scale(1.35).move_to(UP * 2.75),
            run_time=1.0,
        )

    # ------------------------------------------------- 2. words become numbers

    def pack_words(self) -> Text:
        words = self.trace.words
        text = self.secret[1]
        spans, at = [], 0
        for piece in words:
            spans.append(VGroup(*text[at : at + len(piece["word"])]))
            at += len(piece["word"])
        self.play(FadeOut(self.secret[0]), run_time=0.4)
        for span, x in zip(spans, (-4.2, 0, 4.2)):
            span.generate_target().scale(1.05).move_to([x, 2.85, 0])
        self.play(*[ReplacementTransform(s, s.target) for s in spans], run_time=0.6)
        spans = [s.target for s in spans]

        grid = word_grid().move_to(DOWN * 0.15)
        self.play(FadeIn(grid, scale=0.9), run_time=0.7)
        groups = bits_text("1 " + " ".join(p["bits"] for p in words), AMBER, width=11.5)
        groups.move_to(DOWN * 2.95)
        starts = [1, 14, 27]
        for n, (piece, span) in enumerate(zip(words, spans)):
            pace = 1.0 if n == 0 else 0.55
            cell = grid_cell(grid, piece["index"])
            row_line = Line(
                [grid.get_left()[0], cell[1], 0], [grid.get_right()[0], cell[1], 0],
                color=AMBER, stroke_width=2, stroke_opacity=0.7,
            )  # fmt: skip
            col_line = Line(
                [cell[0], grid.get_top()[1], 0], [cell[0], grid.get_bottom()[1], 0],
                color=AMBER, stroke_width=2, stroke_opacity=0.7,
            )  # fmt: skip
            traveller = span.copy()
            self.play(
                traveller.animate.scale(0.15).move_to(cell),
                span.animate.set_opacity(0.35),
                Create(row_line),
                Create(col_line),
                run_time=0.8 * pace,
            )
            ping = Circle(radius=0.06, color=AMBER, stroke_width=4).move_to(cell)
            target = VGroup(*groups[starts[n] : starts[n] + 13])
            source = bits_text(piece["bits"], AMBER).scale(0.2).move_to(cell)
            self.play(
                ping.animate.scale(6).set_stroke(opacity=0),
                FadeOut(traveller),
                run_time=0.35 * pace,
            )
            self.play(
                ReplacementTransform(source, target),
                FadeOut(row_line),
                FadeOut(col_line),
                run_time=0.75 * pace,
            )
            self.remove(ping)
        self.play(FadeIn(groups[0], shift=RIGHT * 0.3), FadeOut(grid), *[FadeOut(s) for s in spans])
        row = bits_text(self.trace.packed, AMBER, width=8.4)
        self.play(ReplacementTransform(groups, row), run_time=0.7)
        return row

    # ------------------------------------------------------------ 3. the seal

    def seal(self, packed: Text) -> Text:
        sealed = bit_row(self.trace.sealed, self.tag_bits).move_to(ORIGIN)
        tag = VGroup(*sealed[: self.tag_bits])
        cipher = VGroup(*sealed[self.tag_bits :])
        key = key_icon().scale(1.2).next_to(packed, LEFT, buff=0.6)
        self.play(FadeIn(key, shift=RIGHT * 0.4), run_time=0.5)
        self.play(packed.animate.match_width(cipher).move_to(cipher), key.animate.next_to(cipher, LEFT, buff=0.5))

        # The tag: a keyed hash of the bits.
        mixer = hasher().move_to(UP * 1.7)
        self.play(GrowFromCenter(mixer), run_time=0.4)
        feed = VGroup(packed.copy(), key.copy())
        self.play(
            LaggedStart(*[m.animate.scale(0.05).move_to(mixer) for m in [*feed[0], feed[1]]], lag_ratio=0.02),
            Rotate(mixer, angle=2 * np.pi),
            run_time=1.1,
        )
        self.remove(feed)
        source = bits_text(self.trace.sealed[: self.tag_bits], MAGENTA).scale(0.1).move_to(mixer)
        self.play(ReplacementTransform(source, tag), Rotate(mixer, angle=np.pi), run_time=0.8)
        self.play(FadeOut(mixer, scale=0.5), run_time=0.3)

        # Encryption: the key runs over the bits and leaves noise behind.
        noise = [scrambled(packed), scrambled(packed)]
        self.play(key.animate.next_to(cipher, UP, buff=0.15).align_to(cipher, LEFT), run_time=0.4)
        self.play(
            key.animate.align_to(cipher, RIGHT),
            LaggedStart(
                *[
                    Succession(
                        Transform(glyph, noise[0][i], run_time=0.12),
                        Transform(glyph, noise[1][i], run_time=0.12),
                        Transform(glyph, cipher[i], run_time=0.16),
                    )
                    for i, glyph in enumerate(packed)
                ],
                lag_ratio=0.06,
            ),
            run_time=1.8,
        )
        self.remove(packed, tag)
        self.add(sealed)
        self.play(FadeOut(key, shift=RIGHT * 0.4), run_time=0.4)
        return sealed

    # ------------------------------------------------- 4. the bits are a point

    def to_point(self) -> None:
        row = self.row
        frame = bar_frame()
        self.play(row.animate.move_to([0, BITS_Y, 0]), FadeIn(frame, shift=UP * 0.3), run_time=0.9)
        self.frame = frame
        low, high = 0.0, 1.0
        span = frame.copy().set_fill(CYAN, 0.28).set_stroke(CYAN, 2)
        self.play(FadeIn(span), run_time=0.3)
        shown = 7
        for i, bit in enumerate(self.trace.sealed[:shown]):
            middle = (low + high) / 2
            low, high = (low, middle) if bit == "0" else (middle, high)
            cut = Line(
                [BAR_X - BAR_W / 2, y_of(middle), 0], [BAR_X + BAR_W / 2, y_of(middle), 0],
                color=WHITE, stroke_width=3,
            )  # fmt: skip
            drop = row[i].copy()
            pace = max(0.22, 0.7 * 0.8**i)
            target = span.copy().stretch_to_fit_height(max((high - low) * frame.height, 0.012))
            target.move_to([BAR_X, (y_of(low) + y_of(high)) / 2, 0])
            self.play(
                drop.animate.scale(1.6).move_to(cut).set_opacity(0),
                Indicate(row[i], color=WHITE, scale_factor=1.6),
                FadeIn(cut),
                Transform(span, target),
                run_time=pace,
            )
            self.remove(drop, cut)
        point = marker().shift(UP * y_of(self.trace.steps[0]["point"]))
        rest = list(row[shown:])
        self.play(
            LaggedStart(*[Indicate(g, color=WHITE, scale_factor=1.4) for g in rest], lag_ratio=0.05),
            ReplacementTransform(span, point),
            run_time=1.1,
        )
        self.point = point
        self.play(row.animate.set_opacity(0.16), run_time=0.5)

    # -------------------------------------------------- 5. the model writes it

    def write(self) -> None:
        self.model = model_icon(scale=0.85).move_to(MODEL_AT)
        for g in self.glyphs(0):
            g.set_color(FREE)
        self.bubble = self.bubble_for(len(self.ranges[0]))
        self.play(FadeIn(self.model, scale=0.7), GrowFromCenter(self.bubble), run_time=0.7)
        # The opening is written freely and carries nothing.
        self.play(
            self.think(1.2),
            LaggedStart(*[FadeIn(g, shift=UP * 0.1) for g in self.glyphs(0)], lag_ratio=0.08),
            run_time=1.2,
        )
        steps = self.trace.steps
        for i, step in enumerate(steps):
            if i < SLOW_STEPS:
                self.step_slow(i, step)
            elif i < MEDIUM_STEPS:
                self.step_medium(i, step)
            else:
                pace = max(0.3, 0.75 - 0.04 * (i - MEDIUM_STEPS))
                self.step_fast(i, step, pace)
        self.play(
            LaggedStart(*[Indicate(g, color=WHITE, scale_factor=1.35) for g in self.row], lag_ratio=0.02),
            Indicate(self.point, color=WHITE),
            run_time=1.0,
        )
        self.wait(0.5)

    def _next_point(self, i: int) -> float | None:
        steps = self.trace.steps
        return steps[i + 1]["point"] if i + 1 < len(steps) else None

    def _light(self, i: int) -> list:
        before = self.trace.steps[i - 1]["agreed"] if i else 0
        return [self.row[b].animate.set_opacity(1) for b in range(before, self.trace.steps[i]["agreed"])]

    def _place_chips(self, survivors: list[dict], count: int, size: int = 22) -> VGroup:
        chips = VGroup()
        for n, option in enumerate(survivors):
            c = chip(option["token"], size=size)
            chips.add(c.move_to([CHIP_RIGHT - c.width / 2, slice_center(count, n), 0]))
        return chips

    def _write_token(self, i: int, label, run_time: float, extra: list) -> None:
        """The chosen token flies into the text; the bubble grows when a line is begun."""
        glyphs = self.glyphs(i + 1)
        if self.trace.steps[i]["free"]:
            glyphs.set_color(FREE)
        bubble = self.bubble_for(self.ranges[i + 1].stop)
        grow = [Transform(self.bubble, bubble)] if bubble.height > self.bubble.height + 1e-3 else []
        self.play(ReplacementTransform(label, glyphs), *grow, *extra, run_time=run_time)

    def zoomed(self, parts: VGroup, slot: int) -> list:
        """The chosen slice grows to the whole bar; the others are pushed out past its ends."""
        moves = []
        for n, part in enumerate(parts):
            target = part.copy()
            if n == slot:
                target.stretch_to_fit_height(BAR_H).move_to(self.frame).set_fill(PANEL, 1)
            else:
                edge = BAR_TOP if n < slot else BAR_TOP - BAR_H
                target.stretch_to_fit_height(0.001).move_to([BAR_X, edge, 0]).set_opacity(0)
            moves.append(Transform(part, target))
        return moves

    def _zoom(self, i: int, parts: VGroup, run_time: float) -> None:
        step = self.trace.steps[i]
        count, slot = step["slices"], step["slot"]
        following = self._next_point(i)
        moves = []
        if following is not None and not step["free"]:
            moves.append(self.point.animate.move_to([self.point.get_center()[0], y_of(following), 0]))
        if count > 1:
            self.play(
                *self.zoomed(parts, slot),
                *moves,
                *self._light(i),
                run_time=run_time,
            )
        else:
            # The model was sure: one slice, the whole bar. Nothing narrows, no bit is gained.
            self.play(parts[slot].animate.set_fill(PANEL, 1), *moves, run_time=run_time * 0.6)
        self.remove(parts)

    def step_slow(self, i: int, step: dict) -> None:
        options = step["options"]
        survivors = [o for o in options if o["share"]]
        count, slot = step["slices"], step["slot"]
        assert len(survivors) == count
        top = max(o["p"] for o in options)
        ranked = sorted(options, key=lambda o: -o["p"])
        offered = VGroup()
        for n, option in enumerate(ranked):
            c = chip(option["token"], size=24)
            c.move_to([PROB_ANCHOR + 0.15 + c.width / 2, 0.45 * (len(ranked) - 1) / 2 - 0.45 * n - 0.3, 0])
            prob = (
                Line(ORIGIN, LEFT * max(PROB_MAX * option["p"] / top, 0.04), color=PURPLE, stroke_width=10)
                .shift([PROB_ANCHOR, c.get_center()[1], 0])
            )  # fmt: skip
            offered.add(VGroup(c, prob))
        self.play(
            self.think(0.6),
            LaggedStart(*[FadeIn(o, target_position=self.model) for o in offered], lag_ratio=0.08),
            run_time=0.9,
        )
        self.wait(0.2)
        # Too unlikely: dropped. All the others count the same.
        kept = [offered[ranked.index(o)] for o in survivors]
        dropped = [o for o in offered if o not in kept]
        self.play(
            *[o.animate.set_opacity(0.15).shift(LEFT * 0.4) for o in dropped],
            *[k[1].animate.put_start_and_end_on(
                [PROB_ANCHOR, k[1].get_y(), 0], [PROB_ANCHOR - 0.7, k[1].get_y(), 0]
            ).set_color(INK) for k in kept],
            run_time=0.6,
        )  # fmt: skip
        parts = slices(count)
        places = self._place_chips(survivors, count, size=24)
        links = VGroup(
            *[
                Line(c.get_right(), [BAR_X - BAR_W / 2, c.get_y(), 0], color=EDGE, stroke_width=2)
                for c in places
            ]
        )
        self.play(
            *[FadeOut(o) for o in dropped],
            *[ReplacementTransform(k[0], c) for k, c in zip(kept, places)],
            *[FadeOut(k[1], shift=RIGHT) for k in kept],
            FadeIn(parts),
            run_time=0.7,
        )
        self.play(Create(links), run_time=0.25)
        # The point decides.
        self.play(
            parts[slot].animate.set_fill(CYAN, 0.45),
            places[slot][0].animate.set_stroke(CYAN, 3),
            Indicate(self.point, color=WHITE, scale_factor=1.3),
            run_time=0.45,
        )
        label = places[slot][1].copy().set_color(INK)
        self._write_token(i, label, 0.7, [FadeOut(places), FadeOut(links)])
        self._zoom(i, parts, 0.8)

    def step_medium(self, i: int, step: dict) -> None:
        survivors = [o for o in step["options"] if o["share"]]
        count, slot = step["slices"], step["slot"]
        parts = slices(count)
        places = self._place_chips(survivors, count, size=20)
        self.play(
            self.think(0.45),
            FadeIn(parts),
            LaggedStart(*[FadeIn(c, target_position=self.model) for c in places], lag_ratio=0.05),
            run_time=0.5,
        )
        self.play(
            parts[slot].animate.set_fill(CYAN, 0.45), places[slot][0].animate.set_stroke(CYAN, 3), run_time=0.25
        )
        label = places[slot][1].copy().set_color(INK)
        self._write_token(i, label, 0.4, [FadeOut(places)])
        self._zoom(i, parts, 0.4)

    def step_fast(self, i: int, step: dict, pace: float) -> None:
        count, slot = step["slices"], step["slot"]
        parts = slices(count)
        parts[slot].set_fill(CYAN, 0.45)
        self.play(FadeIn(parts), self.think(0.3 * pace), run_time=0.22 * pace)
        label = Text(self.trace.tokens[i].strip(), font="Avenir Next", font_size=22, color=CYAN)
        label.move_to([CHIP_RIGHT - label.width / 2, slice_center(count, slot), 0])
        self._write_token(i, label, 0.25 * pace, [])
        self._zoom(i, parts, 0.25 * pace)

    # ------------------------------------------------------------- 6. send it

    def send(self) -> None:
        message = VGroup(self.bubble, *self.cover)
        self.layout = message.copy()
        self.play(
            FadeOut(self.model), FadeOut(self.frame), FadeOut(self.point), FadeOut(self.row), run_time=0.6
        )
        phones = self.phones()
        self.secret = secret_bubble(self.trace.secret)
        self.in_phone(self.secret, -1, 2.75, width=2.6)
        self.play(
            FadeIn(phones),
            FadeIn(self.secret),
            message.animate.scale_to_fit_width(3.1).move_to([-PHONE_X, 0, 0]).align_to([0, 1.75, 0], UP),
            run_time=1.0,
        )
        eye = eye_icon().move_to(UP * 2.75)
        self.play(FadeIn(eye, scale=0.6), run_time=0.4)
        flying = message.copy()
        landing = message.copy().move_to([PHONE_X, 0, 0]).align_to([0, 2.75, 0], UP)

        middle = eye.get_center()

        def watch(pupil):
            towards = flying.get_center() - middle
            towards /= max(np.linalg.norm(towards), 1e-6)
            pupil.move_to(middle + towards * 0.1)

        eye.pupil.add_updater(watch)
        eye.iris.add_updater(lambda iris: iris.move_to(eye.pupil))
        self.play(flying.animate(path_arc=0.5).move_to(landing), run_time=1.8)
        eye.pupil.clear_updaters()
        eye.iris.clear_updaters()
        # Nothing to see: an ordinary message.
        self.play(eye[0].animate(rate_func=there_and_back).stretch(0.1, 1), run_time=0.35)
        self.wait(0.4)
        self.received = flying
        self.sent = VGroup(message, self.secret)
        self.phone_group, self.eye = phones, eye

    # --------------------------------------------------------- 7. read it back

    def read(self) -> None:
        self.play(
            FadeOut(self.phone_group), FadeOut(self.eye), FadeOut(self.sent),
            Transform(self.received, self.layout),
            run_time=1.0,
        )  # fmt: skip
        self.bubble = self.received[0]
        self.cover = VGroup(*self.received[1:])
        self.model = model_icon(scale=0.85).move_to(MODEL_AT)
        self.frame = bar_frame()
        self.row = bit_row(self.trace.sealed, self.tag_bits).move_to([0, BITS_Y, 0])
        self.row.set_opacity(0)
        holes = VGroup(*[
            Line(LEFT * 0.07, RIGHT * 0.07, color=MUTED, stroke_width=3).move_to(g.get_bottom())
            for g in self.row
        ])  # fmt: skip
        self.add(self.row)
        self.play(FadeIn(self.model, scale=0.7), FadeIn(self.frame), FadeIn(holes), run_time=0.7)
        self.play(
            LaggedStart(*[Indicate(g, color=FREE, scale_factor=1.2) for g in self.glyphs(0)], lag_ratio=0.05),
            self.think(0.8),
            run_time=0.8,
        )
        steps = self.trace.steps
        for i, step in enumerate(steps):
            count, slot = step["slices"], step["slot"]
            parts = slices(count)
            pace = 1.0 if i == 0 else max(0.25, 0.6 - 0.04 * i)
            glyphs = self.glyphs(i + 1)
            if i == 0:
                survivors = [o for o in step["options"] if o["share"]]
                places = self._place_chips(survivors, count, size=24)
                self.play(
                    glyphs.animate.set_color(CYAN),
                    FadeIn(parts),
                    LaggedStart(*[FadeIn(c, target_position=self.model) for c in places], lag_ratio=0.1),
                    self.think(0.6),
                    run_time=0.9,
                )
                probe = glyphs.copy()
                self.play(probe.animate.move_to(places[slot][1]).match_height(places[slot][1]), run_time=0.7)
                self.play(
                    FadeOut(probe),
                    places[slot][0].animate.set_stroke(CYAN, 3),
                    parts[slot].animate.set_fill(CYAN, 0.45),
                    run_time=0.4,
                )
                self.play(FadeOut(places), run_time=0.25)
            else:
                parts[slot].set_fill(CYAN, 0.45)
                self.play(glyphs.animate.set_color(CYAN), FadeIn(parts), run_time=0.22 * pace)
            before = steps[i - 1]["agreed"] if i else 0
            found = range(before, step["agreed"])
            self.play(
                *self.zoomed(parts, slot),
                glyphs.animate.set_color(FREE if step["free"] else INK),
                *[self.row[b].animate.set_opacity(1) for b in found],
                *[FadeOut(holes[b]) for b in found],
                run_time=(0.7 if i == 0 else 0.25) * pace,
            )
            self.remove(parts)
        self.play(
            LaggedStart(*[Indicate(g, color=WHITE, scale_factor=1.35) for g in self.row], lag_ratio=0.02),
            run_time=0.9,
        )

    def unseal(self) -> None:
        row = self.row
        tag = VGroup(*row[: self.tag_bits])
        cipher = VGroup(*row[self.tag_bits :])
        self.received_view = VGroup(self.bubble, *self.cover)
        self.received_copy = self.received_view.copy()
        self.play(
            FadeOut(self.model), FadeOut(self.frame), FadeOut(self.received_view),
            row.animate.move_to(ORIGIN),
            run_time=0.9,
        )  # fmt: skip
        key = key_icon().scale(1.2).next_to(cipher, UP, buff=0.15).align_to(cipher, RIGHT)
        self.play(FadeIn(key, shift=DOWN * 0.3), run_time=0.4)
        packed = bits_text(self.trace.packed, AMBER).match_width(cipher).move_to(cipher)
        noise = [scrambled(packed), scrambled(packed)]
        self.play(
            key.animate.align_to(cipher, LEFT),
            LaggedStart(
                *[
                    Succession(
                        Transform(cipher[j], noise[0][j], run_time=0.12),
                        Transform(cipher[j], noise[1][j], run_time=0.12),
                        Transform(cipher[j], packed[j], run_time=0.16),
                    )
                    for j in reversed(range(len(cipher)))
                ],
                lag_ratio=0.06,
            ),
            run_time=1.8,
        )
        # The tag is worked out again and must match the one that came.
        mixer = hasher().move_to(UP * 1.7)
        self.play(GrowFromCenter(mixer), FadeOut(key), run_time=0.4)
        feed = cipher.copy()
        self.play(
            LaggedStart(*[m.animate.scale(0.05).move_to(mixer) for m in feed], lag_ratio=0.02),
            Rotate(mixer, angle=2 * np.pi),
            run_time=1.0,
        )
        self.remove(feed)
        again = bits_text(self.trace.sealed[: self.tag_bits], MAGENTA).match_width(tag)
        again.next_to(tag, DOWN, buff=0.35)
        source = again.copy().scale(0.1).move_to(mixer)
        self.play(ReplacementTransform(source, again), Rotate(mixer, angle=np.pi), run_time=0.8)
        tick = check_mark().scale(1.3).next_to(tag, UP, buff=0.3)
        self.play(
            tag.animate.set_color(GREEN), again.animate.set_color(GREEN), FadeOut(mixer), Create(tick), run_time=0.6
        )
        self.wait(0.2)
        self.play(FadeOut(tag), FadeOut(again), FadeOut(tick), run_time=0.4)
        self.remove(cipher)
        self.add(packed)
        self.unpack_words(packed)

    def unpack_words(self, packed: Text) -> None:
        words = self.trace.words
        groups = bits_text("1 " + " ".join(p["bits"] for p in words), AMBER, width=11.5).move_to(DOWN * 2.95)
        grid = word_grid().move_to(DOWN * 0.15)
        self.play(
            ReplacementTransform(packed, groups), FadeIn(grid, scale=0.9), run_time=0.7
        )
        self.play(FadeOut(groups[0]), run_time=0.2)
        secret = secret_bubble(self.trace.secret).scale(1.35).move_to(UP * 2.75)
        letters = secret[1]
        cells = [grid_cell(grid, piece["index"]) for piece in words]
        chunks = [VGroup(*groups[start : start + 13]) for start in (1, 14, 27)]
        # All three words are looked up at once: bits in, words out.
        self.play(
            LaggedStart(
                *[c.animate.scale(0.15).move_to(cell).set_opacity(0.2) for c, cell in zip(chunks, cells)],
                lag_ratio=0.2,
            ),
            run_time=0.8,
        )
        self.remove(*chunks)
        pings, found, at = [], [], 0
        for piece, cell in zip(words, cells):
            word = VGroup(*letters[at : at + len(piece["word"])])
            at += len(piece["word"])
            ping = Circle(radius=0.06, color=AMBER, stroke_width=4).move_to(cell)
            pings.append(ping.animate.scale(6).set_stroke(opacity=0))
            found.append(ReplacementTransform(word.copy().scale(0.15).move_to(cell), word))
        self.play(LaggedStart(*[AnimationGroup(p, f) for p, f in zip(pings, found)], lag_ratio=0.2), run_time=1.0)
        self.play(FadeOut(grid), GrowFromCenter(secret[0]), run_time=0.6)
        self.remove(*[p.mobject for p in pings])
        self.secret = secret

    # ------------------------------------------------------------ 8. the end

    def reveal(self) -> None:
        phones = self.phones()
        sent = self.received_copy.copy()
        mine = self.received_copy.copy()
        self.in_phone(sent, -1, 1.75)
        self.in_phone(mine, 1, 2.75)
        theirs = secret_bubble(self.trace.secret)
        self.in_phone(theirs, -1, 2.75, width=2.6)
        eye = eye_icon().move_to(UP * 2.75)
        self.play(
            FadeIn(phones), FadeIn(sent), FadeIn(theirs), FadeIn(mine), FadeIn(eye),
            self.secret.animate.scale_to_fit_width(2.6).move_to([PHONE_X, 0, 0]).align_to(
                [0, mine.get_bottom()[1] - 0.35, 0], UP
            ),
            run_time=1.4,
        )  # fmt: skip
        self.play(
            Indicate(self.secret, color=AMBER, scale_factor=1.08),
            eye[0].animate(rate_func=there_and_back).stretch(0.1, 1),
            run_time=0.8,
        )
        self.wait(1.6)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.8)
