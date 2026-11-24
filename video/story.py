"""The example the explainer walks through, worked out with the app's real arithmetic.

The words and probabilities are made up so that the story is easy to follow,
but everything done with them is what src/llm_encryptor/dense.py does:

* every word of the secret is its place in the shared 4096-word list, 12 bits;
* a fingerprint (a keyed hash) of those bits goes in front, and the bits are
  locked by flipping them wherever a key stream made from the password has a 1;
* the bits, read as a binary fraction, are one spot on a line from 0 to 1;
* at each step the model's likely next words split the current window into
  equal slices, in alphabetical order; the slice holding the spot is written
  and becomes the new window. The leading bits that every number in the window
  shares are settled.

Simplified for the video: the real format adds one marker bit per word, its
fingerprint has 20 bits and also seeds the key stream, and the opening is
whatever the model writes first.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import random
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

SECRET = "meet at noon"
PASSWORD = "blue-harbor-42"
TOPIC = "whales in the ocean"
OPENING = "Whales in the ocean"
INDEX_BITS = 12  # 4096 words = 2 ** 12
FINGERPRINT_BITS = 8

_LIST = Path(__file__).parents[1] / "src/llm_encryptor/data/secret_words.txt"
WORDS: tuple[str, ...] = tuple(_LIST.read_text(encoding="utf-8").split())

# What comes after the opening: the word written, the most slices it may share
# the window with, and other words the model might plausibly suggest there.
PLAN: list[tuple[str, int, list[str]]] = [
    (" sing", 4, [" are", " can", " communicate", " live", " swim", " talk", " use", " often", " have", " travel"]),
    (" long", 4, [" beautiful", " complex", " loud", " to", " together", " with", " haunting", " in", " songs", " for"]),
    (" songs", 1, [" melodies", " notes", " tunes"]),
    (" to", 3, [" across", " and", " for", " in", " that", " which", " together", " with"]),
    (" each", 4, [" attract", " communicate", " find", " one", " other", " their", " warn", " mates", " call"]),
    (" other", 1, [" others", " another"]),
    (" and", 5, [" a", " all", " also", " almost", " but", " even", " often", " some", " the", " while"]),
    (" some", 5, [" a", " each", " even", " many", " scientists", " the", " their", " these", " young"]),
    (" of", 3, [" on", " or", " in", " are", " calls", " can", " are", " songs", " whales"]),
    (" their", 4, [" such", " that", " thousands", " tiny", " the", " these", " them", " those", " its"]),
    (" calls", 5, [" alarm", " bellows", " booming", " best", " chirps", " clicks", " cries", " low", " melodies", " notes", " songs", " sounds", " voices"]),
    (" can", 5, [" also", " barely", " both", " all", " are", " carry", " echo", " go", " last", " may", " reach", " travel", " even"]),
    (" travel", 5, [" be", " carry", " cross", " echo", " even", " go", " last", " reach", " spread"]),
    (" for", 5, [" across", " far", " many", " over", " through", " thousands", " up", " hundreds", " around"]),
    (" hundreds", 5, [" days", " dozens", " great", " long", " many", " miles", " several", " thousands", " huge"]),
    (" of", 1, [" or"]),
    (" miles", 4, [" feet", " kilometers", " leagues", " meters", " yards"]),
    (" through", 5, [" across", " and", " before", " beneath", " in", " under", " underwater", " without", " where"]),
    (" the", 4, [" a", " cold", " dark", " deep", " icy", " open", " water", " oceans"]),
    (" cold", 5, [" black", " calm", " chilly", " clear", " blue", " dark", " deep", " icy", " open", " quiet", " salty", " vast", " murky"]),
    (" dark", 5, [" black", " calm", " chilly", " clear", " cool", " blue", " deep", " murky", " open", " quiet", " salty", " still", " water", " silent"]),
    (" water", 5, [" waves", " wilderness", " world", " currents", " deep", " depths", " ocean", " sea", " waters", " waves"]),
    (" before", 5, [" and", " as", " reaching", " so", " to", " until", " where", " without", " again"]),
    (" anyone", 5, [" a", " being", " fading", " other", " reaching", " the", " they", " we", " any"]),
    (" on", 5, [" at", " can", " could", " else", " even", " ever", " in", " nearby", " near", " out", " sees", " up"]),
    (" land", 5, [" a", " board", " deck", " earth", " ships", " shore", " the", " watch", " boats", " lookout"]),
    (" hears", 5, [" can", " catches", " detects", " even", " finds", " knows", " notices", " sees", " ever"]),
    (" them", 1, [" it"]),
    (".", 1, ["!"]),
]


@dataclass(frozen=True)
class Option:
    token: str
    p: float
    kept: bool
    chosen: bool


@dataclass(frozen=True)
class Step:
    token: str
    shown: tuple[Option, ...]  # the model's suggestions, likeliest first
    slices: tuple[str, ...]  # the kept ones, in the order they share the window
    slot: int  # which slice was written
    spot: float  # where the spot is in the window before this step (0..1)
    window: tuple[float, float]  # the window on the whole line after this step
    pinned: int  # bits settled after this step
    free: bool  # written after every bit was in: carries nothing


@dataclass(frozen=True)
class Story:
    numbers: tuple[int, ...]
    message: str  # the secret as bits
    stream: str  # the key stream, as long as the message
    locked: str
    fingerprint: str
    payload: str  # fingerprint + locked
    spot: float
    steps: tuple[Step, ...]

    @property
    def text(self) -> str:
        return OPENING + "".join(step.token for step in self.steps)


def _bits(data: bytes, count: int) -> str:
    return "".join(f"{byte:08b}" for byte in data)[:count]


def _sort_key(token: str) -> str:
    return token.strip().lower()


def _agreed(low: Fraction, high: Fraction, limit: int) -> int:
    """How many leading binary digits every number in [low, high) shares."""
    first = math.floor(low * 2**limit)
    last = math.ceil(high * 2**limit) - 1
    return limit - (first ^ last).bit_length()


def _slices(token: str, wanted_slot: int, count: int, pool: list[str]) -> list[str] | None:
    key = _sort_key(token)
    before = sorted({w for w in pool if _sort_key(w) < key}, key=_sort_key)
    after = sorted({w for w in pool if _sort_key(w) > key}, key=_sort_key)
    if len(before) < wanted_slot or len(after) < count - 1 - wanted_slot:
        return None
    chosen = before[len(before) - wanted_slot :] + [token] + after[: count - 1 - wanted_slot]
    return sorted(chosen, key=_sort_key)


def build(seed: int = 3) -> Story:
    rng = random.Random(seed)
    numbers = tuple(WORDS.index(word) for word in SECRET.split())
    message = "".join(format(n, f"0{INDEX_BITS}b") for n in numbers)
    key = hashlib.sha256(PASSWORD.encode()).digest()
    stream = _bits(hashlib.sha256(key + b"stream").digest(), len(message))
    locked = "".join(str(int(a) ^ int(b)) for a, b in zip(message, stream))
    fingerprint = _bits(hmac.digest(key, message.encode(), hashlib.sha256), FINGERPRINT_BITS)
    payload = fingerprint + locked
    total = len(payload)
    # The middle of the tiny stretch of the line that starts with exactly these bits.
    spot = Fraction(2 * int(payload, 2) + 1, 2 ** (total + 1))

    low, width = Fraction(0), Fraction(1)
    steps: list[Step] = []
    pinned = 0
    for token, most, pool in PLAN:
        free = pinned == total
        where = (spot - low) / width
        count, slices = 1, [token]
        if not free:
            for k in range(most, 0, -1):
                found = _slices(token, int(where * k), k, pool)
                if found is not None:
                    count, slices = k, found
                    break
        slot = slices.index(token)
        if not free:
            assert int(where * count) == slot
            low, width = low + width * Fraction(slot, count), width / count
            pinned = min(_agreed(low, low + width, total), total)
        others = [w for w in pool if w not in slices]
        rng.shuffle(others)
        kept = [Option(w, rng.uniform(0.09, 0.42), True, w == token) for w in slices]
        if count == 1:
            kept = [Option(token, rng.uniform(0.82, 0.93), True, True)]
        dropped = [Option(w, rng.uniform(0.006, 0.03), False, False) for w in others[:2]]
        shown = tuple(sorted(kept + dropped, key=lambda o: -o.p))
        steps.append(
            Step(token, shown, tuple(slices), slot, float(where), (float(low), float(low + width)), pinned, free)
        )
    assert pinned == total, f"only {pinned} of {total} bits fit; give the plan more words"
    return Story(numbers, message, stream, locked, fingerprint, payload, float(spot), tuple(steps))


if __name__ == "__main__":
    story = build()
    print(story.text)
    print(story.numbers, story.payload, len(story.payload))
    for step in story.steps:
        print(f"{step.token!r:12} {len(step.slices)} slot {step.slot} pinned {step.pinned:2} free {step.free} {step.slices}")
