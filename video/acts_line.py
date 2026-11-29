"""The line: the AI's words turn into equal slices, a slice is picked, and the line zooms into it.

Writer and reader both use these moves; the writer follows the spot, the
reader follows the words of the text, and they zoom the very same way.
"""

from __future__ import annotations

from base import Base
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    WHITE,
    Create,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    Line,
    Rectangle,
    ReplacementTransform,
    Transform,
    VGroup,
)
from parts import (
    BAR_H,
    BAR_Y,
    CHIPS_Y,
    CYAN,
    FREE,
    INK,
    LINE_LEFT,
    LINE_RIGHT,
    LINE_W,
    MAP_Y,
    MODEL_AT,
    PANEL,
    SOFT,
    chip,
    label,
    line_bar,
    masks,
    model_icon,
    slice_boxes,
    tint,
    x_of,
)


class LineActs(Base):
    # ------------------------------------------------------------- the stage

    def line_scene(self) -> list:
        """The AI, the long line, its clipping and the little map, ready for reading."""
        self.model = model_icon(scale=0.48).move_to(MODEL_AT)
        self.bar = line_bar()
        self.clip = masks()
        little = Line([LINE_LEFT, MAP_Y, 0], [LINE_RIGHT, MAP_Y, 0], color=SOFT, stroke_width=3)
        ends = VGroup(
            label("0", SOFT, 20).next_to(little, LEFT, buff=0.15), label("1", SOFT, 20).next_to(little, RIGHT, buff=0.15)
        )
        self.little = VGroup(little, ends)
        self.window = self.map_window(0.0, 1.0)
        self.lens = self.magnifier(self.window)
        return [FadeIn(m) for m in (self.model, self.bar, self.clip, self.little, self.window, self.lens)]

    # ------------------------------------------------------ words to slices

    def offer(self, step) -> VGroup:
        """The AI's suggestions as chips, likeliest first, each with its probability."""
        chips = VGroup()
        for option in step.shown:
            c = chip(option.token)
            pct = label(f"{option.p:.0%}", SOFT, 20).next_to(c, DOWN, buff=0.1)
            chips.add(VGroup(c, pct))
        chips.arrange(RIGHT, buff=0.3)
        return chips.move_to([0, CHIPS_Y, 0]).align_to([MODEL_AT[0] + 0.9, 0, 0], LEFT)

    def explain_slices(self, step, text: dict, run: float = 1.0) -> VGroup:
        """Suggest; drop the unlikely; the rest glide up and widen into equal slices."""
        chips = self.offer(step)
        self.say(
            text["suggest"],
            self.think(0.8 * run),
            LaggedStart(*[FadeIn(c, target_position=self.model, scale=0.4) for c in chips], lag_ratio=0.12),
            run_time=1.1 * run,
            hold=1.0 * run,
        )
        kept = [c for c, o in zip(chips, step.shown) if o.kept]
        dropped = [c for c, o in zip(chips, step.shown) if not o.kept]
        closed = VGroup(*[c.copy() for c in kept]).arrange(RIGHT, buff=0.3)
        closed.align_to(chips, LEFT).align_to(chips, UP)
        # First the unlikely ones fall away, then the rest close up: nothing passes over anything.
        self.say(text["drop"], *[c.animate.shift(DOWN * 0.7).set_opacity(0) for c in dropped], run_time=0.8)
        self.remove(*dropped)
        self.play(*[c.animate.move_to(target) for c, target in zip(kept, closed)], run_time=0.5)
        self.wait(0.6 * run)
        by_token = {o.token: c for c, o in zip(chips, step.shown) if o.kept}
        slices = slice_boxes(list(step.slices))
        moves = []
        for n, token in enumerate(step.slices):
            (box, word), pct = by_token[token]
            moves += [
                ReplacementTransform(box, slices[n][0]),
                ReplacementTransform(word, slices[n][1]),
                pct.animate.move_to(slices[n]).set_opacity(0),
            ]
        self.say(text["split"], *moves, run_time=1.5 * max(run, 0.7), hold=1.0 * run)
        self.remove(*[c[1] for c in kept])
        return slices

    def emerge(self, step, run_time: float) -> VGroup:
        """Quick version: the AI's kept words fly out and settle into their slices."""
        slices = slice_boxes(list(step.slices), size=24)
        moves = []
        for part in slices:
            start = chip(part[1].text).scale(0.45).move_to(self.model)
            moves.append(ReplacementTransform(start[0], part[0]))
            moves.append(ReplacementTransform(start[1], part[1]))
        self.play(self.think(run_time), LaggedStart(*moves, lag_ratio=0.04), run_time=run_time)
        return slices

    # ---------------------------------------------------------- writing it

    def place_word(self, i: int, source, run_time: float, *also) -> None:
        """A word goes into the visible text; the bubble grows when a line is begun."""
        glyphs = self.glyphs(i + 1)
        if self.story.steps[i].free:
            glyphs.set_color(FREE)
        box = self.bubble_for(self.ranges[i + 1].stop)
        grow = [Transform(self.bubble, box)] if box.height > self.bubble.height + 1e-3 else []
        self.play(ReplacementTransform(source, glyphs), *grow, *also, run_time=run_time)

    # ------------------------------------------------------------- zooming

    def next_spot(self, i: int) -> float:
        return self.story.steps[i].after

    def zoom_moves(self, slices: VGroup, slot: int, gone: int | None = None) -> list:
        """Stretch the line so slice ``slot`` fills it: the others slide out past its ends.

        A true zoom: every point moves away from the chosen slice in proportion,
        and what passes the ends of the line is hidden by the clipping covers.
        ``gone`` is a slice whose word has already flown off.
        """
        count = len(slices)
        left = LINE_LEFT + slot * LINE_W / count

        def mapped(x: float) -> float:
            return LINE_LEFT + (x - left) * count

        moves = []
        for n, (box, word) in enumerate(slices):
            target = box.copy().stretch(count, 0).move_to([mapped(box.get_x()), BAR_Y, 0])
            if n == slot:
                target.set_fill(PANEL, 1)
            moves.append(Transform(box, target))
            if n != gone:
                moves.append(word.animate.move_to([mapped(word.get_x()), BAR_Y, 0]))
        return moves

    def settled(self, i: int, reading: bool = False) -> list:
        steps = self.story.steps
        before = steps[i - 1].pinned if i else 0
        found = range(before, steps[i].pinned)
        lit = [self.row[b].animate.set_opacity(1) for b in found]
        return lit + ([FadeOut(self.holes[b]) for b in found] if reading else [])

    def zoom(self, i: int, slices: VGroup, run_time: float, gone: int | None = None, reading: bool = False) -> None:
        """Zoom into the chosen slice, update the little map, light the settled bits."""
        step = self.story.steps[i]
        moves = self.zoom_moves(slices, step.slot, gone)
        window = self.map_window(*step.window)
        moves += [Transform(self.window, window), Transform(self.lens, self.magnifier(window)), *self.settled(i, reading)]
        if not reading:
            moves.append(self.spot.animate.set_x(x_of(self.next_spot(i))))
        self.play(*moves, run_time=run_time)
        self.remove(slices)

    def zoom_explained(self, i: int, slices: VGroup, gone: int | None, reading: bool) -> None:
        """The first zoom, slowly: brackets ride the slice edges out to the ends of the line."""
        step = self.story.steps[i]
        count, slot = len(slices), step.slot
        word = tint(step.token.strip(), CYAN)
        box = slices[slot][0]
        brackets = VGroup(*[
            Line([x, BAR_Y - BAR_H / 2 - 0.18, 0], [x, BAR_Y + BAR_H / 2 + 0.18, 0], color=CYAN, stroke_width=7)
            for x in (box.get_left()[0], box.get_right()[0])
        ]).set_z_index(6)  # fmt: skip
        self.say(f"Now zoom in: stretch the {word} slice until it fills the whole line", Create(brackets), hold=0.9)
        moves = self.zoom_moves(slices, slot, gone)
        if not reading:
            moves.append(self.spot.animate.set_x(x_of(self.next_spot(i))))
        badge = label(f"×{count}", CYAN, 34).move_to([LINE_RIGHT - 0.45, BAR_Y - BAR_H / 2 - 0.4, 0])
        self.play(
            *moves,
            brackets[0].animate.set_x(LINE_LEFT),
            brackets[1].animate.set_x(LINE_RIGHT),
            FadeIn(badge, scale=0.5),
            run_time=2.6,
        )
        self.remove(slices)
        inside = "The spot is still inside it." if not reading else "The writer's spot must be in here."
        self.say(
            f"The line now shows only the {word} part, {count}× bigger. {inside}",
            FadeOut(brackets),
            hold=1.8,
        )
        window = self.map_window(*step.window)
        self.say(
            "The little line on top is still the whole 0 to 1: we now look at just this piece of it",
            Transform(self.window, window),
            Transform(self.lens, self.magnifier(window)),
            FadeOut(badge),
            run_time=1.2,
        )
        self.play(Indicate(self.window, color=WHITE, scale_factor=1.4), run_time=0.8)
        self.wait(0.6)
        self.explain_bits(i, reading)

    def explain_bits(self, i: int, reading: bool) -> None:
        """Why the window fixes bits, asked the way step 5 built the spot: which half, then which half of that."""
        step = self.story.steps[i]
        bits = self.story.payload[: step.pinned]
        side = {"0": "left", "1": "right"}
        questions = (
            "Is this piece in the left half (0) or the right half (1) of the whole line? {Side} → bit {bit}",
            "And inside that half? The {side} part → next bit {bit}",
        )
        low, high, shown = 0.0, 1.0, VGroup()
        for depth, bit in enumerate(bits):
            middle = (low + high) / 2
            tick = Line([x_of(middle), MAP_Y - 0.22, 0], [x_of(middle), MAP_Y + 0.22, 0], color=INK, stroke_width=3)
            names = VGroup(
                label("0", INK, 24).move_to([x_of((low + middle) / 2), MAP_Y + 0.38, 0]),
                label("1", INK, 24).move_to([x_of((middle + high) / 2), MAP_Y + 0.38, 0]),
            )
            low, high = (low, middle) if bit == "0" else (middle, high)
            shade = Rectangle(width=x_of(high) - x_of(low), height=0.34, stroke_width=0).set_fill(INK, 0.16)
            shade.move_to([(x_of(low) + x_of(high)) / 2, MAP_Y, 0])
            text = questions[min(depth, 1)].format(Side=side[bit].capitalize(), side=side[bit], bit=bit)
            self.say(text, FadeOut(shown), FadeIn(tick), FadeIn(names), run_time=0.8, hold=0.6)
            lit = [self.row[depth].animate.set_opacity(1)] + ([FadeOut(self.holes[depth])] if reading else [])
            self.play(FadeIn(shade), Indicate(names[int(bit)], color=CYAN, scale_factor=1.6), *lit, run_time=0.9)
            self.wait(1.0)
            shown = VGroup(tick, names, shade)
        spaced = " ".join(bits)
        self.say(
            f"So every spot in this piece starts with {spaced}: those bits are fixed. Every zoom fixes a few more.",
            FadeOut(shown),
            hold=1.6,
        )

    def pick(self, step, slices: VGroup, text: str, hold: float = 0.6) -> None:
        self.say(
            text,
            slices[step.slot][0].animate.set_fill(CYAN, 0.45),
            Indicate(self.spot, color=WHITE),
            run_time=0.8,
            hold=hold,
        )
