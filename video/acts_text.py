"""Part two: the AI writes toward the spot, the text travels, the friend replays it and unlocks."""

from __future__ import annotations

import numpy as np
from acts_line import LineActs
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Create,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    Indicate,
    LaggedStart,
    Line,
    ReplacementTransform,
    Rotate,
    SurroundingRectangle,
    Transform,
    VGroup,
    there_and_back,
)
from parts import (
    AMBER,
    BITS_Y,
    CYAN,
    FREE,
    GOLD,
    GREEN,
    INK,
    MAGENTA,
    MODEL_AT,
    MUTED,
    PHONE_X,
    PURPLE,
    bits_text,
    bubble_around,
    check_mark,
    cover_text,
    eye_icon,
    hasher,
    key_icon,
    label,
    letter_tile,
    masks,
    model_icon,
    password_pill,
    phone,
    secret_bubble,
    tint,
)
from story import FINGERPRINT_BITS, OPENING, PASSWORD, SECRET

FIRST = {
    "suggest": "The AI suggests likely next words, with how likely each one is",
    "drop": "Words that are too unlikely are dropped, so the text stays natural",
    "split": "The rest share the line in equal slices, in A–Z order",
    "pick": "Our spot is inside {w} → write {w}",
}
SECOND = {
    "suggest": "Next word: the AI suggests again…",
    "drop": "…the unlikely ones drop out…",
    "split": "…and the rest share the line equally",
    "pick": "The spot is in {w} → write {w}",
    "zoom": "Zoom in again (×{k}) → now {n} bits are fixed",
}
SURE = {
    "suggest": "Sometimes the AI is sure: only {w} makes sense here",
    "drop": "Everything else is far too unlikely",
    "split": "One word, one slice: it fills the whole line",
}
READ_FIRST = {
    "suggest": f"Their AI reads {tint(OPENING, FREE)} and suggests the very same words",
    "drop": "Same rules: the unlikely ones drop out…",
    "split": "…and the rest get the very same slices",
}


class TextActs(LineActs):
    # ------------------------------------------------------------ 6. writing

    def write(self) -> None:
        story = self.story
        total = len(story.payload)
        self.make_cover()
        self.model = model_icon(scale=0.48).move_to(MODEL_AT)
        self.clip = masks()
        for g in self.glyphs(0):
            g.set_color(FREE)
        self.bubble = self.bubble_for(len(self.ranges[0]))
        self.spot.set_z_index(5)
        self.say(
            f"{tint('6', PURPLE)} · You pick a topic, say whales, and the AI starts writing",
            FadeIn(self.model, scale=0.7), GrowFromCenter(self.bubble), FadeIn(self.clip),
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
            slot = step.slot
            if i == 0:
                slices = self.explain_slices(step, FIRST)
                self.pick(step, slices, FIRST["pick"].format(w=word))
                self.place_word(i, slices[slot][1], 0.9)
                self.zoom_explained(i, slices, gone=slot, reading=False)
            elif i == 1:
                slices = self.explain_slices(step, SECOND, 0.55)
                self.pick(step, slices, SECOND["pick"].format(w=word), hold=0.3)
                self.place_word(i, slices[slot][1], 0.7)
                self.say(SECOND["zoom"].format(k=len(slices), n=step.pinned))
                self.zoom(i, slices, 1.8, gone=slot)
                self.wait(1.0)
            elif len(step.slices) == 1 and i == 2:
                text = {key: value.format(w=word) for key, value in SURE.items()}
                slices = self.explain_slices(step, text, 0.7)
                self.say(
                    "No choice, so this word hides no bit",
                    slices[0][0].animate.set_fill(CYAN, 0.45),
                    hold=0.6,
                )
                self.place_word(i, slices[0][1], 0.6)
                self.play(slices[0][0].animate.set_fill(self.bar.get_fill_color(), 1), run_time=0.3)
                self.remove(slices)
                self.wait(0.4)
            else:
                if i == 3:
                    self.say("Repeat for every word: each choice between 2 to 5 words fixes 1 to 2 more bits")
                pace = max(0.3, 0.9 - 0.06 * (i - 3))
                slices = self.emerge(step, 0.4 * pace)
                self.play(slices[slot][0].animate.set_fill(CYAN, 0.45), run_time=0.15 * pace)
                self.place_word(i, slices[slot][1], 0.3 * pace)
                self.zoom(i, slices, 0.45 * pace, gone=slot)

        self.say(f"All {total} bits are fixed. The AI just finishes the sentence: these words carry nothing")
        tail = [i for i, step in enumerate(story.steps) if step.free]
        words = [self.glyphs(i + 1).set_color(FREE) for i in tail]
        box = self.bubble_for(self.ranges[tail[-1] + 1].stop)
        grow = [Transform(self.bubble, box)] if box.height > self.bubble.height + 1e-3 else []
        self.play(
            self.think(1.4), LaggedStart(*[FadeIn(w, shift=UP * 0.1) for w in words], lag_ratio=0.3), *grow, run_time=1.6
        )
        self.wait(1.4)

    # -------------------------------------------------------------- 7. send

    def send(self) -> None:
        story = self.story
        mine = secret_bubble(SECRET, 30).scale_to_fit_width(2.2).move_to([-PHONE_X, 2.3, 0])
        small = cover_text(story.text, width=22, size=22).scale_to_fit_width(2.9)
        small.move_to([-PHONE_X, 0, 0]).align_to([0, 1.6, 0], UP)
        box = bubble_around(small, INK, fill=0.05)
        phones = VGroup(phone().move_to([-PHONE_X, -0.35, 0]), phone().move_to([PHONE_X, -0.35, 0]))
        gone = (self.model, self.bar, self.clip, self.spot, self.row, self.little, self.window, self.lens, self.map_spot)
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
        self.say("They don't know the spot. But the text tells them which slice to zoom into.", hold=1.6)

        for i, step in enumerate(story.steps):
            if step.free:
                break
            glyphs = self.glyphs(i + 1)
            slot = step.slot
            if i == 0:
                slices = self.explain_slices(step, READ_FIRST, 0.8)
                word = tint(step.token.strip(), CYAN)
                probe = glyphs.copy().set_z_index(3)
                self.say(
                    f"The text says {word}, so the spot must be inside the {word} slice",
                    glyphs.animate.set_color(CYAN),
                    run_time=0.6,
                )
                self.play(probe.animate.move_to(slices[slot][1]).match_height(slices[slot][1]), run_time=0.9)
                self.play(FadeOut(probe), slices[slot][0].animate.set_fill(CYAN, 0.45), run_time=0.4)
                self.zoom_explained(i, slices, gone=None, reading=True)
                self.play(glyphs.animate.set_color(INK), run_time=0.3)
                self.say("Word by word, the reader zooms exactly as the writer did…")
                continue
            pace = max(0.3, 0.75 - 0.05 * i)
            self.play(glyphs.animate.set_color(CYAN), run_time=0.12 * pace)
            slices = self.emerge(step, 0.35 * pace)
            self.play(slices[slot][0].animate.set_fill(CYAN, 0.45), run_time=0.12 * pace)
            self.zoom(i, slices, 0.4 * pace, reading=True)
            self.play(glyphs.animate.set_color(INK), run_time=0.1)
        self.say(f"…until all {len(story.payload)} bits are back", hold=1.2)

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
            FadeOut(self.model), FadeOut(self.bar), FadeOut(self.clip), FadeOut(self.little), FadeOut(self.window),
            FadeOut(self.lens),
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

        self.say(
            "Last: read the bits back with the same codebook",
            FadeOut(VGroup(fp, again, tick, again_tag, tags, stream, locked, pill)),
            message.animate.scale_to_fit_width(11.4).move_to([0, 0.2, 0]),
            run_time=0.9,
        )
        tiles, at = VGroup(), 0
        segments = []
        for char, code in story.letters:
            segment = VGroup(*message[at : at + len(code)])
            segments.append(segment)
            tiles.add(letter_tile(char).move_to([segment.get_x(), 1.3, 0]))
            at += len(code)
        self.say("No code is the start of another, so the bits can be split only one way")
        for k, (segment, tile) in enumerate(zip(segments, tiles)):
            if k < 3:
                box = SurroundingRectangle(segment, color=CYAN, buff=0.06, corner_radius=0.05)
                self.play(Create(box), run_time=0.3)
                self.play(FadeIn(tile, shift=DOWN * 0.3), segment.animate.set_color(INK), FadeOut(box), run_time=0.45)
        rest = list(zip(segments[3:], tiles[3:]))
        self.play(
            LaggedStart(*[FadeIn(t, shift=DOWN * 0.3) for _, t in rest], lag_ratio=0.15),
            *[s.animate.set_color(INK) for s, _ in rest],
            run_time=1.4,
        )
        self.wait(0.5)
        secret = secret_bubble(SECRET, 46).move_to([0, 0.4, 0])
        letters = [t for (char, _), t in zip(story.letters, tiles) if char != " "]
        spaces = [t for (char, _), t in zip(story.letters, tiles) if char == " "]
        self.say(
            f"The friend reads {tint(SECRET, AMBER)}",
            FadeOut(message), *[FadeOut(t) for t in spaces], *[FadeOut(t[0]) for t in letters],
            *[ReplacementTransform(t[1], glyph) for t, glyph in zip(letters, secret[1])],
            GrowFromCenter(secret[0]),
            run_time=1.1, hold=1.2,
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
