"""The example the explainer walks through, worked out with the app's real arithmetic.

The words and probabilities are made up so that the story is easy to follow,
but everything done with them is what src/llm_encryptor/dense.py does:

* the secret is spelled with the app's letter code (textcode.py): a fixed
  codebook where common letters get short codes and rare ones long ones;
* a fingerprint (a keyed hash) of those bits goes in front, and the bits are
  locked by flipping them wherever a key stream made from the password has a 1;
* the bits, read as a binary fraction, are one spot on a line from 0 to 1;
* at each step the model's likely next words split the current window into
  equal slices, in alphabetical order; the slice holding the spot is written
  and becomes the new window. The leading bits that every number in the window
  shares are settled.

Simplified for the video: the real format adds a marker bit in front (and may
use a 12-bit shortcut for everyday words from a shared list), its
fingerprint has 20 bits and also seeds the key stream, and the opening is
whatever the model writes first.
"""

from __future__ import annotations

import hashlib
import hmac
import importlib.util
import math
import random
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

SECRET = "meet at noon"
PASSWORD = "blue-harbor-42"
TOPIC = "whales in the ocean"
OPENING = "Whales in the ocean"
FINGERPRINT_BITS = 8


def _letter_code():
    """The app's own letter code, loaded straight from its file (it needs nothing else)."""
    path = Path(__file__).parents[1] / "src/llm_encryptor/textcode.py"
    spec = importlib.util.spec_from_file_location("textcode", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TEXTCODE = _letter_code()
# Codebook rows the video shows: the commonest symbols, the ones in the secret, and a rare one.
CODEBOOK = (" ", "e", "t", "a", "o", "n", "m", "q")


def code_of(char: str) -> str:
    return TEXTCODE.char_bits(char)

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
    (" them", 4, [" it", " a", " anything", " even", " the", " those", " this", " these", " us", " very"]),
    (".", 1, ["!"]),
    (" Scientists", 5, [" Many", " Most", " Nobody", " Researchers", " Some", " The", " They", " We", " Others", " Even"]),
    (" still", 5, [" are", " believe", " can", " do", " have", " hope", " say", " think", " want", " wonder"]),
    (" do", 5, [" are", " argue", " cannot", " debate", " hope", " study", " try", " wonder", " work", " don't"]),
    (" not", 3, [" all", " little", " more", " no", " now", " research", " their", " this"]),
    (" know", 5, [" fully", " agree", " always", " get", " have", " hear", " quite", " see", " understand", " yet"]),
    (" what", 5, [" all", " exactly", " how", " if", " much", " the", " why", " whether", " who", " where"]),
    (" most", 5, [" all", " many", " each", " half", " some", " the", " their", " these", " they", " those"]),
    (" of", 2, [" calls", " songs", " mean", " say"]),
    (" the", 4, [" them", " their", " these", " those", " a", " our"]),
    (" songs", 5, [" calls", " clicks", " melodies", " noises", " notes", " sounds", " tunes", " whales", " voices"]),
    (" mean", 5, [" are", " express", " do", " say", " sound", " tell", " carry", " convey", " signal"]),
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
    after: float  # where the spot is in the window after this step (0..1)


@dataclass(frozen=True)
class Story:
    letters: tuple[tuple[str, str], ...]  # every character of the secret and its code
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
    letters = tuple((char, code_of(char)) for char in SECRET)
    message = "".join(code for _, code in letters)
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
            Step(
                token, shown, tuple(slices), slot, float(where), (float(low), float(low + width)), pinned, free,
                float((spot - low) / width),
            )
        )
    assert pinned == total, f"only {pinned} of {total} bits fit; give the plan more words"
    return Story(letters, message, stream, locked, fingerprint, payload, float(spot), tuple(steps))


if __name__ == "__main__":
    story = build()
    print(story.text)
    print(story.letters, story.payload, len(story.payload))
    for step in story.steps:
        print(f"{step.token!r:12} {len(step.slices)} slot {step.slot} pinned {step.pinned:2} free {step.free} {step.slices}")
