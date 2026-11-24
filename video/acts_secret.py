"""Part one: the secret becomes 44 locked bits, and the bits become one spot on a line."""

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
    RoundedRectangle,
    SurroundingRectangle,
    Transform,
    VGroup,
)
from parts import (
    AMBER,
    BAR_H,
    BAR_Y,
    BITS_Y,
    CYAN,
    EDGE,
    GOLD,
    INK,
    LINE_LEFT,
    LINE_RIGHT,
    LINE_W,
    MAGENTA,
    MAP_Y,
    MUTED,
    PANEL,
    SOFT,
    bits_text,
    bubble_around,
    cover_text,
    hasher,
    label,
    line_bar,
    list_rows,
    password_pill,
    secret_bubble,
    tint,
    x_of,
)
from story import FINGERPRINT_BITS, INDEX_BITS, PASSWORD, SECRET, WORDS

WORD_X = (-5.2, -1.95, 1.3)
LIST_AT = np.array([4.4, 0.0, 0])
ROWS_SHOWN = 9


class SecretActs(Base):
    # ------------------------------------------------------- 0. two messages

    def two_stories(self) -> None:
        secret = secret_bubble(SECRET, 46).move_to([-3.9, 0.2, 0])
        cover_words = cover_text(self.story.text, width=30, size=26)
        cover = VGroup(bubble_around(cover_words, INK, fill=0.05), cover_words).move_to([3.1, 0.2, 0])
        left = label("what you mean", SOFT, 24).next_to(secret, UP, buff=0.35)
        right = label("what everyone sees", SOFT, 24).next_to(cover, UP, buff=0.35)

        self.say(f"Say something secret, like {tint('meet at noon', AMBER)}…", GrowFromCenter(secret[0]), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(g, scale=1.5) for g in secret[1]], lag_ratio=0.15), FadeIn(left), run_time=0.9)
        self.say(
            "…hidden inside an ordinary message about something else",
            GrowFromCenter(cover[0]),
            FadeIn(right),
            run_time=0.6,
        )
        self.play(LaggedStart(*[FadeIn(g) for g in cover_words], lag_ratio=0.01), run_time=1.4)
        self.wait(0.6)
        self.say(
            "Only a friend with the password and the same AI can find it",
            secret.animate.scale(0.35).move_to(cover).set_opacity(0.0),
            FadeOut(left),
            run_time=1.1,
        )
        self.play(Indicate(cover[0], color=AMBER, scale_factor=1.04), run_time=0.8)
        self.wait(0.6)
        self.say("Here is how, step by step", FadeOut(cover), FadeOut(right), run_time=0.6, hold=0.6)

    # --------------------------------------------- 1-2. words, numbers, bits

    def to_bits(self) -> VGroup:
        story = self.story
        words = VGroup(*[label(w, AMBER, 40) for w in SECRET.split()])
        for word, x in zip(words, WORD_X):
            word.move_to([x, 1.9, 0])
        self.say(f"{tint('1', AMBER)} · Turn each word into a number", LaggedStart(*[FadeIn(w, shift=DOWN * 0.2) for w in words], lag_ratio=0.15), run_time=0.8)

        title = label("word list · 4096 everyday words", SOFT, 22)
        rows = self._rows(0)
        frame = RoundedRectangle(width=3.5, height=4.3, corner_radius=0.15, color=EDGE, stroke_width=2)
        frame.set_fill(PANEL, 0.9).move_to(LIST_AT)
        title.next_to(frame, UP, buff=0.2)
        self.say(
            "Both apps carry the same numbered list of 4096 everyday words",
            FadeIn(frame), FadeIn(rows), FadeIn(title),
            run_time=0.7, hold=1.2,
        )  # fmt: skip

        numbers = VGroup()
        for n, (word, number) in enumerate(zip(words, story.numbers)):
            pace = 1.0 if n == 0 else 0.6
            first = min(max(number - ROWS_SHOWN // 2, 0), len(WORDS) - ROWS_SHOWN)
            rows = self._scroll(rows, first, pace)
            row = rows[number - first]
            ring = SurroundingRectangle(row, color=AMBER, buff=0.08, corner_radius=0.08)
            flying = word.copy()
            if n == 0:
                self.say(f"{tint('meet', AMBER)} is word number {tint(str(number), AMBER)} in the list")
            self.play(flying.animate.move_to(row[1]).match_height(row[1]).set_opacity(0.2), Create(ring), run_time=0.6 * pace)
            self.remove(flying)
            value = label(str(number), AMBER, 36).move_to([WORD_X[n], 0.95, 0])
            self.play(ReplacementTransform(row[0].copy(), value), FadeOut(ring), run_time=0.6 * pace)
            numbers.add(value)
        self.wait(0.4)
        self.play(FadeOut(rows), FadeOut(frame), FadeOut(title), run_time=0.5)

        self.say(f"{tint('2', AMBER)} · Write each number in binary: 12 digits, since 4096 = 2¹²")
        groups = VGroup()
        for n, number in enumerate(story.numbers):
            bits = bits_text(format(number, f"0{INDEX_BITS}b"), AMBER, 22).move_to([WORD_X[n], 0.0, 0])
            if n == 0:
                self._binary_example(number, numbers[0], bits)
            else:
                self.play(FadeIn(bits, shift=DOWN * 0.2), Indicate(numbers[n], color=WHITE), run_time=0.5)
            groups.add(bits)

        message = bits_text(story.message, AMBER, 30).move_to([1.0, 1.3, 0])
        self.say(
            "The secret is now 36 bits, but anyone with the list could read them",
            FadeOut(words), FadeOut(numbers),
            ReplacementTransform(groups, message),
            run_time=0.9, hold=1.0,
        )  # fmt: skip
        return message

    def _rows(self, first: int) -> VGroup:
        rows = list_rows(WORDS, first, ROWS_SHOWN)
        # Numbers end, and words start, at the same place on every page.
        return rows.shift([LIST_AT[0] - 1.2, LIST_AT[1] - rows.get_center()[1], 0])

    def _scroll(self, rows: VGroup, first: int, pace: float) -> VGroup:
        """Run the list down to the rows starting at ``first``."""
        start = int(rows[0][0].text.strip())
        for page in (start + (first - start) // 3, start + 2 * (first - start) // 3, first):
            new = self._rows(page)
            self.play(FadeOut(rows, shift=UP * 0.5), FadeIn(new, shift=UP * 0.5), run_time=0.16 * pace)
            rows = new
        return rows

    def _binary_example(self, number: int, value, bits) -> None:
        """244 = 128 + 64 + 32 + 16 + 4, shown on the twelve places of a binary number."""
        places = [2 ** (INDEX_BITS - 1 - i) for i in range(INDEX_BITS)]
        cells = VGroup()
        for i, place in enumerate(places):
            top = label(str(place), MUTED, 20)
            digit = bits_text(format(number, f"0{INDEX_BITS}b")[i], MUTED, 40)
            cells.add(VGroup(top, digit.next_to(top, DOWN, buff=0.2)))
        for i, cell in enumerate(cells):
            cell.move_to([1.8 + (i - (INDEX_BITS - 1) / 2) * 0.62, -1.9, 0])
            cell[1].move_to([cell.get_x(), -2.05, 0])
            cell[0].move_to([cell.get_x(), -1.6, 0])
        used = [i for i, place in enumerate(places) if number & place]
        sum_text = label(f"{number} = " + " + ".join(str(places[i]) for i in used), AMBER, 30)
        sum_text.next_to(cells, UP, buff=0.4)
        self.play(FadeIn(cells), ReplacementTransform(value.copy(), sum_text), run_time=0.8)
        self.play(
            LaggedStart(*[cells[i][0].animate.set_color(AMBER) for i in used], lag_ratio=0.15),
            LaggedStart(*[cells[i][1].animate.set_color(AMBER) for i in used], lag_ratio=0.15),
            run_time=1.0,
        )
        self.wait(0.8)
        self.play(
            ReplacementTransform(VGroup(*[c[1] for c in cells]), bits),
            FadeOut(VGroup(*[c[0] for c in cells])),
            FadeOut(sum_text),
            run_time=0.8,
        )

    # --------------------------------------------- 3-4. fingerprint and lock

    def lock(self, message) -> VGroup:
        story = self.story
        pill = password_pill(PASSWORD).move_to([-4.6, 2.45, 0])
        stream = bits_text(story.stream, GOLD, 30).match_width(message).move_to([message.get_x(), 0.5, 0])
        locked = bits_text(story.locked, CYAN, 30).match_width(message).move_to([message.get_x(), -0.3, 0])
        tags = VGroup(
            label("message", AMBER, 22).next_to(message, LEFT, buff=0.35),
            label("key stream", GOLD, 22).next_to(stream, LEFT, buff=0.35),
            label("locked", CYAN, 22).next_to(locked, LEFT, buff=0.35),
        )

        # The fingerprint: a keyed hash of the message.
        mixer = hasher().move_to([1.0, -1.45, 0])
        self.say(
            f"{tint('3', MAGENTA)} · Fingerprint: mix the message with the password into a short code",
            FadeIn(pill, shift=DOWN * 0.2), FadeIn(tags[0]),
            run_time=0.6,
        )  # fmt: skip
        self.play(GrowFromCenter(mixer), run_time=0.4)
        feed = VGroup(*message.copy(), pill.key.copy())
        self.play(
            LaggedStart(*[m.animate.scale(0.1).move_to(mixer) for m in feed], lag_ratio=0.02),
            Rotate(mixer, angle=2 * np.pi),
            run_time=1.3,
        )
        self.remove(feed)
        print_ = bits_text(story.fingerprint, MAGENTA, 30).match_height(message).move_to([1.0, -2.35, 0])
        print_tag = label("fingerprint", MAGENTA, 22).next_to(print_, DOWN, buff=0.2)
        self.play(
            ReplacementTransform(print_.copy().scale(0.1).move_to(mixer), print_),
            Rotate(mixer, angle=np.pi),
            FadeIn(print_tag),
            run_time=0.8,
        )
        self.say("Later, your friend makes it again to check the message came out right", hold=1.6)
        self.play(FadeOut(mixer), run_time=0.3)

        # The lock: flip the bits where the key stream has a 1.
        self.say(
            f"{tint('4', CYAN)} · Lock: the password also makes a long stream of random-looking bits",
            FadeIn(tags[1]),
            run_time=0.6,
        )
        self.play(
            LaggedStart(*[FadeIn(g, target_position=pill.key) for g in stream], lag_ratio=0.03), run_time=1.4
        )
        self.wait(0.5)
        self.say(f"Wherever the stream has a {tint('1', GOLD)}, flip the message bit: 0 ↔ 1", FadeIn(tags[2]))
        self._flip(message, stream, locked, slow=4)
        self.say("Without the password, the locked bits are just noise", hold=1.4)
        payload = VGroup(print_.copy(), locked.copy()).arrange(RIGHT, buff=0.3).move_to([0, 0.4, 0])
        self.say(
            f"{tint('fingerprint', MAGENTA)} + {tint('locked bits', CYAN)} = the 44 bits we hide",
            FadeOut(message), FadeOut(stream), FadeOut(tags), FadeOut(pill), FadeOut(print_tag),
            ReplacementTransform(print_, payload[0]), ReplacementTransform(locked, payload[1]),
            run_time=0.9, hold=1.2,
        )  # fmt: skip
        return payload

    # ------------------------------------------------------- 5. one spot

    def to_spot(self, payload: VGroup) -> None:
        story = self.story
        row = bits_text(story.fingerprint + " " + story.locked, CYAN, 30)
        row.scale_to_fit_width(11.2).move_to([0, BITS_Y, 0])
        for glyph in row[:FINGERPRINT_BITS]:
            glyph.set_color(MAGENTA)
        bar = line_bar()
        zero, one = label("0", SOFT, 26), label("1", SOFT, 26)
        zero.next_to(bar, DOWN, buff=0.15).align_to(bar, LEFT)
        one.next_to(bar, DOWN, buff=0.15).align_to(bar, RIGHT)
        self.say(
            f"{tint('5', CYAN)} · Picture a line from 0 to 1: the 44 bits will point to one spot on it",
            ReplacementTransform(payload, row), FadeIn(bar), FadeIn(zero), FadeIn(one),
            run_time=0.9,
        )  # fmt: skip
        self.row, self.bar = row, bar
        self.wait(0.6)
        self.say(f"Read the bits in order: {tint('0', CYAN)} = keep the left half, {tint('1', CYAN)} = keep the right half")
        window = bar.copy().set_fill(CYAN, 0.3).set_stroke(CYAN, 2.5)
        self.play(FadeIn(window), run_time=0.3)
        low, high = 0.0, 1.0
        slow = 6
        for i, bit in enumerate(story.payload[:slow]):
            middle = (low + high) / 2
            low, high = (low, middle) if bit == "0" else (middle, high)
            cut = Line([x_of(middle), BAR_Y - BAR_H / 2, 0], [x_of(middle), BAR_Y + BAR_H / 2, 0], color=WHITE, stroke_width=3)
            drop = row[i].copy()
            target = window.copy().stretch_to_fit_width(max((high - low) * LINE_W, 0.02))
            target.move_to([(x_of(low) + x_of(high)) / 2, BAR_Y, 0])
            pace = 1.0 if i < 2 else 0.6
            self.play(
                drop.animate.scale(1.8).move_to([(x_of(low) + x_of(high)) / 2, BAR_Y, 0]).set_opacity(0),
                Indicate(row[i], color=WHITE, scale_factor=1.6),
                FadeIn(cut),
                Transform(window, target),
                run_time=0.75 * pace,
            )
            self.remove(drop, cut)
        spot = self.spot_at(story.spot)
        self.say(
            "…and so on for all 44: the window shrinks to a single spot",
            LaggedStart(*[Indicate(g, color=WHITE, scale_factor=1.4) for g in row[slow:]], lag_ratio=0.04),
            ReplacementTransform(window, spot),
            run_time=1.6,
        )
        self.spot = spot
        self.say("Different bits → a different spot. This spot is our secret.", hold=1.4)
        self.say("Now: write text whose words lead a reader to exactly this spot", hold=1.2)

        # The whole line shrinks to a little map; the big line shows the current window.
        little = Line([LINE_LEFT, MAP_Y, 0], [LINE_RIGHT, MAP_Y, 0], color=SOFT, stroke_width=3)
        ends = VGroup(label("0", SOFT, 20).next_to(little, LEFT, buff=0.15), label("1", SOFT, 20).next_to(little, RIGHT, buff=0.15))
        self.map_spot = VGroup(
            Line([x_of(story.spot), MAP_Y - 0.2, 0], [x_of(story.spot), MAP_Y + 0.2, 0], color=CYAN, stroke_width=3)
        )
        self.window = self.map_window(0.0, 1.0)
        self.lens = self.magnifier(self.window)
        self.play(
            ReplacementTransform(VGroup(zero, one), ends),
            FadeIn(little), FadeIn(self.window), FadeIn(self.map_spot), Create(self.lens),
            row.animate.set_opacity(0.2),
            run_time=0.9,
        )  # fmt: skip
        self.little = VGroup(little, ends)
