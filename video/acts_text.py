"""Part two: the AI writes toward the spot, the text travels, the friend replays it and unlocks."""

from __future__ import annotations

import numpy as np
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
    GrowFromCenter,
    Indicate,
    LaggedStart,
    Line,
    ReplacementTransform,
    Rotate,
    Transform,
    VGroup,
    there_and_back,
)
from parts import (
    AMBER,
    BITS_Y,
    CHIPS_Y,
    CYAN,
    FREE,
    GOLD,
    GREEN,
    INK,
    LINE_LEFT,
    LINE_RIGHT,
    MAGENTA,
    MAP_Y,
    MODEL_AT,
    MUTED,
    PHONE_X,
    PURPLE,
    SOFT,
    bits_text,
    bubble_around,
    check_mark,
    chip,
    cover_text,
    eye_icon,
    hasher,
    key_icon,
    label,
    line_bar,
    model_icon,
    password_pill,
    phone,
    secret_bubble,
    slice_boxes,
    tint,
    x_of,
)
from story import FINGERPRINT_BITS, INDEX_BITS, OPENING, PASSWORD, SECRET, WORDS

FIRST = {
    "suggest": "The AI suggests likely next words, each with a probability",
    "drop": "Words that are too unlikely are dropped, so the text stays natural",
    "split": "Each remaining word gets an equal slice of the line, in A–Z order",
    "pick": "The spot falls inside {w} → write {w}",
    "zoom": "Zoom in: {w} becomes the whole line. Every spot left starts with {bits} → {n} bits settled",
}
SECOND = {
    "suggest": "Next word: the AI suggests again…",
    "drop": "…the unlikely ones are dropped…",
    "split": "…and the rest share the line equally",
    "pick": "The spot is in {w} → write {w}",
    "zoom": "Zoom in again → {n} bits settled",
}
WORD_X = (-5.2, -1.95, 1.3)


class TextActs(Base):
    # ----------------------------------------------------------- shared bits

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
        """Suggest, drop the unlikely, share the line out among the rest."""
        chips = self.offer(step)
        self.say(
            text["suggest"],
            self.think(0.8 * run),
            LaggedStart(*[FadeIn(c, target_position=self.model) for c in chips], lag_ratio=0.1),
            run_time=1.0 * run,
            hold=0.9 * run,
        )
        dropped = [c for c, o in zip(chips, step.shown) if not o.kept]
        kept = {o.token: c for c, o in zip(chips, step.shown) if o.kept}
        self.say(
            text["drop"], *[c.animate.set_opacity(0.12).shift(DOWN * 0.25) for c in dropped], run_time=0.7, hold=0.7 * run
        )
        slices = slice_boxes(list(step.slices))
        self.say(
            text["split"],
            *[FadeOut(c) for c in dropped],
            *[ReplacementTransform(kept[t][0][1], slices[n][1]) for n, t in enumerate(step.slices)],
            *[FadeOut(kept[t][0][0]) for t in step.slices],
            *[FadeOut(kept[t][1]) for t in step.slices],
            *[FadeIn(s[0]) for s in slices],
            run_time=1.0,
            hold=0.9 * run,
        )
        return slices

    def place_word(self, i: int, source, run_time: float) -> None:
        """A word goes into the visible text; the bubble grows when a line is begun."""
        glyphs = self.glyphs(i + 1)
        if self.story.steps[i].free:
            glyphs.set_color(FREE)
        box = self.bubble_for(self.ranges[i + 1].stop)
        grow = [Transform(self.bubble, box)] if box.height > self.bubble.height + 1e-3 else []
        self.play(ReplacementTransform(source, glyphs), *grow, run_time=run_time)

    def next_spot(self, i: int) -> float:
        steps = self.story.steps
        if i + 1 < len(steps) and not steps[i + 1].free:
            return steps[i + 1].spot
        low, high = steps[i].window
        return (self.story.spot - low) / (high - low)

    def settled(self, i: int, reading: bool = False) -> list:
        steps = self.story.steps
        before = steps[i - 1].pinned if i else 0
        found = range(before, steps[i].pinned)
        lit = [self.row[b].animate.set_opacity(1) for b in found]
        return lit + ([FadeOut(self.holes[b]) for b in found] if reading else [])

    def zoom_step(self, i: int, slices: VGroup, run_time: float, text: str | None = None, reading=False) -> None:
        step = self.story.steps[i]
        window = self.map_window(*step.window)
        moves = [
            *self.zoomed(slices, step.slot),
            Transform(self.window, window),
            Transform(self.lens, self.magnifier(window)),
            *self.settled(i, reading),
        ]
        if not reading:
            moves.append(self.spot.animate.set_x(x_of(self.next_spot(i))))
        if text:
            self.say(text, *moves, run_time=run_time)
        else:
            self.play(*moves, run_time=run_time)
        self.remove(slices)

    def line_scene(self) -> list:
        """The AI, the long line and the little map, ready for writing or reading."""
        self.model = model_icon(scale=0.48).move_to(MODEL_AT)
        self.bar = line_bar()
        little = Line([LINE_LEFT, MAP_Y, 0], [LINE_RIGHT, MAP_Y, 0], color=SOFT, stroke_width=3)
        ends = VGroup(label("0", SOFT, 20).next_to(little, LEFT, buff=0.15), label("1", SOFT, 20).next_to(little, RIGHT, buff=0.15))
        self.little = VGroup(little, ends)
        self.window = self.map_window(0.0, 1.0)
        self.lens = self.magnifier(self.window)
        return [FadeIn(m) for m in (self.model, self.bar, self.little, self.window, self.lens)]

    # ------------------------------------------------------------ 6. writing

    def write(self) -> None:
        story = self.story
        self.make_cover()
        self.model = model_icon(scale=0.48).move_to(MODEL_AT)
        for g in self.glyphs(0):
            g.set_color(FREE)
        self.bubble = self.bubble_for(len(self.ranges[0]))
        self.spot.set_z_index(5)
        self.say(
            f"{tint('6', PURPLE)} · You pick a topic, say whales, and the AI starts writing",
            FadeIn(self.model, scale=0.7), GrowFromCenter(self.bubble),
            run_time=0.7,
        )  # fmt: skip
        self.play(
            self.think(1.0), LaggedStart(*[FadeIn(g, shift=UP * 0.1) for g in self.glyphs(0)], lag_ratio=0.06), run_time=1.0
        )
        self.say(f"The first words ({tint('grey', FREE)}) are written freely: they carry no bits", hold=1.3)

        for i, step in enumerate(story.steps):
            if step.free:
                break
            word = tint(step.token.strip(), CYAN)
            if i < 2:
                text = FIRST if i == 0 else SECOND
                run = 1.0 if i == 0 else 0.5
                slices = self.explain_slices(step, text, run)
                self.say(
                    text["pick"].format(w=word),
                    slices[step.slot][0].animate.set_fill(CYAN, 0.4),
                    Indicate(self.spot, color=WHITE),
                    run_time=0.7,
                    hold=0.6 * run,
                )
                self.place_word(i, slices[step.slot][1].copy(), 0.8)
                bits = " ".join(story.payload[: step.pinned])
                self.zoom_step(i, slices, 1.1, text["zoom"].format(w=word, bits=bits, n=step.pinned))
                self.wait(1.6 * run)
            elif i == 2:
                self.sure(i, step)
            else:
                if i == 3:
                    self.say("Repeat for every word. A choice between 2 to 5 words hides 1 to 2 bits")
                pace = max(0.3, 0.9 - 0.06 * (i - 3))
                slices = slice_boxes(list(step.slices), size=24)
                slices[step.slot][0].set_fill(CYAN, 0.4)
                self.play(FadeIn(slices), self.think(0.35 * pace), run_time=0.35 * pace)
                self.place_word(i, slices[step.slot][1].copy(), 0.3 * pace)
                self.zoom_step(i, slices, 0.35 * pace)

        self.say("All 44 bits are settled. The AI just finishes the sentence: these words carry nothing")
        tail = [i for i, step in enumerate(story.steps) if step.free]
        words = [self.glyphs(i + 1).set_color(FREE) for i in tail]
        box = self.bubble_for(self.ranges[tail[-1] + 1].stop)
        grow = [Transform(self.bubble, box)] if box.height > self.bubble.height + 1e-3 else []
        self.play(
            self.think(1.0), LaggedStart(*[FadeIn(w, shift=UP * 0.1) for w in words], lag_ratio=0.3), *grow, run_time=1.2
        )
        self.wait(1.4)

    def sure(self, i: int, step) -> None:
        chips = self.offer(step)
        word = tint(step.token.strip(), CYAN)
        self.say(
            f"Sometimes the AI is sure: only {word} makes sense here",
            self.think(0.8),
            LaggedStart(*[FadeIn(c, target_position=self.model) for c in chips], lag_ratio=0.1),
            run_time=1.0,
            hold=0.8,
        )
        slices = slice_boxes(list(step.slices))
        keep = chips[0]
        self.say(
            "One slice fills the whole line: no choice, so no bit is hidden in this word",
            *[FadeOut(c) for c in chips[1:]],
            ReplacementTransform(keep[0][1], slices[0][1]),
            FadeOut(keep[0][0]),
            FadeOut(keep[1]),
            FadeIn(slices[0][0]),
            run_time=0.9,
            hold=1.0,
        )
        self.play(slices[0][0].animate.set_fill(CYAN, 0.4), run_time=0.3)
        self.place_word(i, slices[0][1].copy(), 0.6)
        self.zoom_step(i, slices, 0.6)
        self.wait(0.8)

    # -------------------------------------------------------------- 7. send

    def send(self) -> None:
        story = self.story
        mine = secret_bubble(SECRET, 30).scale_to_fit_width(2.2).move_to([-PHONE_X, 2.3, 0])
        small = cover_text(story.text, width=22, size=22).scale_to_fit_width(2.9)
        small.move_to([-PHONE_X, 0, 0]).align_to([0, 1.6, 0], UP)
        box = bubble_around(small, INK, fill=0.05)
        phones = VGroup(phone().move_to([-PHONE_X, -0.35, 0]), phone().move_to([PHONE_X, -0.35, 0]))
        gone = (self.model, self.bar, self.spot, self.row, self.little, self.window, self.lens, self.map_spot)
        self.say(
            f"{tint('7', INK)} · Send the text",
            *[FadeOut(m) for m in gone],
            FadeIn(phones), FadeIn(mine),
            Transform(self.bubble, box), Transform(VGroup(*self.cover), small),
            run_time=1.2,
        )  # fmt: skip
        sent = VGroup(self.bubble, *self.cover)
        flying = sent.copy()
        eye = eye_icon().move_to([0, 2.0, 0])
        self.play(FadeIn(eye, scale=0.6), run_time=0.4)
        middle = eye.get_center()

        def watch(pupil):
            towards = flying.get_center() - middle
            towards /= max(np.linalg.norm(towards), 1e-6)
            pupil.move_to(middle + towards * 0.1)

        eye.pupil.add_updater(watch)
        eye.iris.add_updater(lambda iris: iris.move_to(eye.pupil))
        target = sent.copy().move_to([PHONE_X, 0, 0]).align_to([0, 2.6, 0], UP)
        self.play(flying.animate(path_arc=0.5).move_to(target), run_time=1.8)
        eye.pupil.clear_updaters()
        eye.iris.clear_updaters()
        self.say(
            "Anyone watching sees an ordinary text about whales",
            eye[0].animate(rate_func=there_and_back).stretch(0.1, 1),
            run_time=0.6,
            hold=1.4,
        )
        self.phones, self.eye, self.sent, self.mine, self.received = phones, eye, sent, mine, flying

    # -------------------------------------------------------------- 8. read

    def read(self) -> None:
        story = self.story
        key = key_icon().scale(0.6).move_to([PHONE_X - 0.7, -3.0, 0])
        brain = model_icon(scale=0.3).move_to([PHONE_X + 0.75, -3.0, 0])
        self.say(
            f"{tint('8', INK)} · Your friend's app has the same AI and the same password",
            FadeIn(key, shift=UP * 0.2), FadeIn(brain, shift=UP * 0.2),
            run_time=0.6, hold=1.4,
        )  # fmt: skip
        self.make_cover()
        layout = VGroup(self.bubble_for(len(self.cover)), *self.cover)
        self.row = bits_text(story.fingerprint + " " + story.locked, CYAN, 30).scale_to_fit_width(11.2)
        self.row.move_to([0, BITS_Y, 0])
        for n, glyph in enumerate(self.row):
            glyph.set_color(MAGENTA if n < FINGERPRINT_BITS else CYAN).set_opacity(0)
        self.holes = VGroup(*[
            Line(LEFT * 0.07, RIGHT * 0.07, color=MUTED, stroke_width=3).move_to(g.get_bottom()) for g in self.row
        ])  # fmt: skip
        self.add(self.row)
        self.play(
            FadeOut(self.phones), FadeOut(self.eye), FadeOut(self.sent), FadeOut(self.mine), FadeOut(key), FadeOut(brain),
            Transform(self.received, layout),
            *self.line_scene(), FadeIn(self.holes),
            run_time=1.2,
        )  # fmt: skip
        self.bubble = self.received[0]
        self.cover = VGroup(*self.received[1:])

        steps = story.steps
        for i, step in enumerate(steps):
            if step.free:
                break
            glyphs = self.glyphs(i + 1)
            if i == 0:
                text = {
                    "suggest": f"Their AI reads {tint(OPENING, FREE)} and suggests the very same words",
                    "drop": "Same rules: the unlikely ones are dropped…",
                    "split": "…and the rest get the same equal slices",
                }
                slices = self.explain_slices(step, text, 0.8)
                word = tint(step.token.strip(), CYAN)
                probe = glyphs.copy().set_z_index(3)
                self.say(
                    f"The text says {word}, so the spot must be inside the {word} slice",
                    glyphs.animate.set_color(CYAN),
                    run_time=0.6,
                )
                self.play(probe.animate.move_to(slices[step.slot][1]).match_height(slices[step.slot][1]), run_time=0.8)
                self.play(FadeOut(probe), slices[step.slot][0].animate.set_fill(CYAN, 0.4), run_time=0.4)
                bits = " ".join(story.payload[: step.pinned])
                self.zoom_step(
                    i, slices, 1.1, f"Zoom in just like the writer did → the same first bits come out: {bits}", reading=True
                )
                self.play(glyphs.animate.set_color(INK), run_time=0.3)
                self.wait(1.2)
                self.say("Word by word, the window shrinks exactly as it did for the writer…")
                continue
            pace = max(0.25, 0.7 - 0.05 * i)
            slices = slice_boxes(list(step.slices), size=24)
            slices[step.slot][0].set_fill(CYAN, 0.4)
            self.play(glyphs.animate.set_color(CYAN), FadeIn(slices), self.think(0.3 * pace), run_time=0.3 * pace)
            self.zoom_step(i, slices, 0.35 * pace, reading=True)
            self.play(glyphs.animate.set_color(INK), run_time=0.1)
        self.say("…until all 44 bits are back", hold=1.2)

    # ----------------------------------------------- 9. unlock and check

    def unlock(self) -> VGroup:
        story = self.story
        self.received_copy = VGroup(self.bubble, *self.cover).copy()
        fp = VGroup(*self.row[:FINGERPRINT_BITS])
        locked = VGroup(*self.row[FINGERPRINT_BITS:])
        message = bits_text(story.message, AMBER, 30).scale_to_fit_width(9.6).move_to([1.0, -0.3, 0])
        locked_at = bits_text(story.locked, CYAN, 30).match_width(message).move_to([1.0, 1.3, 0])
        stream = bits_text(story.stream, GOLD, 30).match_width(message).move_to([1.0, 0.5, 0])
        fp_at = bits_text(story.fingerprint, MAGENTA, 30).match_height(message).move_to([-2.4, -1.6, 0])
        pill = password_pill(PASSWORD).move_to([-4.6, 2.45, 0])
        tags = VGroup(
            label("locked", CYAN, 22).next_to(locked_at, LEFT, buff=0.35),
            label("key stream", GOLD, 22).next_to(stream, LEFT, buff=0.35),
            label("message", AMBER, 22).next_to(message, LEFT, buff=0.35),
            label("fingerprint received", MAGENTA, 20).next_to(fp_at, LEFT, buff=0.3),
        )
        self.say(
            f"{tint('9', GOLD)} · Unlock: the same password makes the same key stream",
            FadeOut(self.model), FadeOut(self.bar), FadeOut(self.little), FadeOut(self.window), FadeOut(self.lens),
            FadeOut(self.bubble), FadeOut(self.cover),
            Transform(locked, locked_at), Transform(fp, fp_at),
            FadeIn(tags[0]), FadeIn(tags[3]), FadeIn(pill, shift=DOWN * 0.2),
            run_time=1.0,
        )  # fmt: skip
        self.play(
            LaggedStart(*[FadeIn(g, target_position=pill.key) for g in stream], lag_ratio=0.03),
            FadeIn(tags[1]),
            run_time=1.3,
        )
        self.say("Flip the same bits again → the original message comes back", FadeIn(tags[2]))
        self._flip(locked, stream, message, slow=3)
        self.wait(0.6)

        self.say(f"Check: make the {tint('fingerprint', MAGENTA)} again from this message + password")
        mixer = hasher().move_to([1.0, -1.6, 0])
        self.play(GrowFromCenter(mixer), run_time=0.4)
        feed = VGroup(*message.copy(), pill.key.copy())
        self.play(
            LaggedStart(*[m.animate.scale(0.1).move_to(mixer) for m in feed], lag_ratio=0.02),
            Rotate(mixer, angle=2 * np.pi),
            run_time=1.2,
        )
        self.remove(feed)
        again = fp_at.copy().next_to(fp, DOWN, buff=0.3)
        again_tag = label("made again", MAGENTA, 20).next_to(again, LEFT, buff=0.3)
        self.play(
            ReplacementTransform(again.copy().scale(0.1).move_to(mixer), again),
            FadeIn(again_tag),
            Rotate(mixer, angle=np.pi),
            run_time=0.8,
        )
        tick = check_mark().scale(1.1).next_to(VGroup(fp, again), RIGHT, buff=0.4)
        self.say(
            "They match → right password, nothing changed. A wrong password would not match.",
            fp.animate.set_color(GREEN), again.animate.set_color(GREEN), Create(tick), FadeOut(mixer),
            run_time=0.7, hold=1.8,
        )  # fmt: skip

        groups = VGroup(*[
            bits_text(story.message[n * INDEX_BITS : (n + 1) * INDEX_BITS], AMBER, 22).move_to([WORD_X[n], 0.0, 0])
            for n in range(3)
        ])  # fmt: skip
        self.say(
            "Last: every 12 bits → a number → a word in the list",
            FadeOut(VGroup(fp, again, tick, again_tag, tags, stream, locked, pill)),
            ReplacementTransform(message, groups),
            run_time=0.9,
        )
        words = VGroup()
        for n, number in enumerate(story.numbers):
            value = label(str(number), AMBER, 36).move_to([WORD_X[n], 0.95, 0])
            word = label(WORDS[number], AMBER, 40).move_to([WORD_X[n], 1.9, 0])
            self.play(ReplacementTransform(groups[n].copy(), value), run_time=0.5)
            self.play(FadeIn(word, shift=UP * 0.2), Indicate(value, color=WHITE), run_time=0.5)
            words.add(VGroup(value, word))
        self.wait(0.4)
        secret = secret_bubble(SECRET, 46).move_to([0, 0.4, 0])
        self.say(
            f"The friend reads {tint(SECRET, AMBER)}",
            FadeOut(groups), *[FadeOut(w[0]) for w in words],
            ReplacementTransform(VGroup(*[w[1] for w in words]), secret[1]), GrowFromCenter(secret[0]),
            run_time=1.0, hold=1.0,
        )  # fmt: skip
        return secret

    # --------------------------------------------------------------- the end

    def finale(self, secret: VGroup) -> None:
        story = self.story
        phones = VGroup(phone().move_to([-PHONE_X, -0.35, 0]), phone().move_to([PHONE_X, -0.35, 0]))
        sides = []
        for side in (-1, 1):
            small = cover_text(story.text, width=22, size=22).scale_to_fit_width(2.9)
            small.move_to([side * PHONE_X, 0, 0]).align_to([0, 2.55 if side == 1 else 1.6, 0], UP)
            sides.append(VGroup(bubble_around(small, INK, fill=0.05), small))
        theirs = secret_bubble(SECRET, 30).scale_to_fit_width(2.2).move_to([-PHONE_X, 2.3, 0])
        eye = eye_icon().move_to([0, 2.0, 0])
        self.say(
            f"Everyone else sees whales. Your friend reads {tint(SECRET, AMBER)}.",
            FadeIn(phones), FadeIn(sides[0]), FadeIn(sides[1]), FadeIn(theirs), FadeIn(eye),
            secret.animate.scale_to_fit_width(2.2).next_to(sides[1], DOWN, buff=0.3),
            run_time=1.2,
        )  # fmt: skip
        self.play(
            Indicate(secret, color=AMBER, scale_factor=1.1),
            eye[0].animate(rate_func=there_and_back).stretch(0.1, 1),
            run_time=0.9,
        )
        self.wait(2.2)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.9)
