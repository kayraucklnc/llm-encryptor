"""Record one real compact-format run, step by step, for the explainer video.

Writes a text with the real model (short density, the app's default), then
replays it the way the reader does and saves everything the animation shows:
how the secret is packed and sealed, and at every step the tokens the model
offered, how the interval was shared, which token was written and how many
bits of the secret were settled by then.

    uv run python video/capture.py            # needs Ollama and qwen2.5:0.5b
"""

from __future__ import annotations

import argparse
import json
from fractions import Fraction
from pathlib import Path

from llm_encryptor import dense
from llm_encryptor.crypto import LeanBox, derive_keys
from llm_encryptor.ollama import OllamaBackend
from llm_encryptor.wordcode import WORDS, pack_words

_DENSITY = "short"
_SHOWN_DROPPED = 4


def _word_pieces(secret: str, packed: str) -> list[dict]:
    """Each word of the secret with the 13 bits it packs into (marker, flag, index)."""
    pieces, at = [], 1  # bit 0 says "packed by the word"
    for number, word in enumerate(secret.split(" ")):
        index = WORDS.index(word)
        bits = packed[at : at + 13]
        assert bits == "1" + format(index, "012b"), (word, bits)
        pieces.append({"word": word, "bits": bits, "index": index, "space": number > 0})
        at += 13
    assert at == len(packed)
    return pieces


def _steps(text: str, backend: OllamaBackend, wanted: int) -> tuple[str, list[dict]]:
    density = dense.DENSITIES[_DENSITY]
    opening, steps, whole = dense._replay(
        text, backend, density.opening_words, dense._continuation(density), density.plain
    )
    assert whole, "the replay did not reach the end of the text"
    interval = dense._Interval()
    recorded, intervals = [], []
    for found, chosen in steps:
        row = dense.shares(found, density)
        before = sum(row[:chosen])
        intervals.append((interval, before, row[chosen], sum(row)))
        interval = interval.narrowed(before, row[chosen], sum(row))
        agreed = min(len(interval.agreed_bits(wanted)), wanted)
        recorded.append({"found": found, "row": row, "chosen": chosen, "agreed": agreed})
    done = next(i for i, step in enumerate(recorded) if step["agreed"] == wanted)
    # Any point inside the interval at the moment the message was in leads to
    # the same coded tokens; the middle of it stands for the writer's point.
    final, before, share, total = intervals[done]
    final = final.narrowed(before, share, total)
    point = Fraction(2 * final.low + final.width, 2 * final.scale)
    out = []
    for at, (step, (start, *_)) in enumerate(zip(recorded, intervals)):
        where = (point - Fraction(start.low, start.scale)) / Fraction(start.width, start.scale)
        # Every token that got a share, and the likeliest of those that did not.
        ranked = sorted(range(len(step["found"])), key=lambda i: -step["found"][i].probability)
        dropped = [i for i in ranked if not step["row"][i]][:_SHOWN_DROPPED]
        shown = sorted({i for i, share in enumerate(step["row"]) if share} | set(dropped))
        out.append(
            {
                "options": [
                    {
                        "token": step["found"][i].token,
                        "p": step["found"][i].probability,
                        "share": step["row"][i],
                        "chosen": i == step["chosen"],
                    }
                    for i in shown
                ],
                "slices": sum(step["row"]),
                "slot": sum(step["row"][: step["chosen"]]),
                "point": float(where) if at <= done else None,
                "agreed": step["agreed"],
                "free": at > done,
            }
        )
    return opening, out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--secret", default="meet at noon")
    parser.add_argument("--about", default="dinner on Friday")
    parser.add_argument("--password", default="video demo password")
    parser.add_argument("--model", default="qwen2.5:0.5b")
    parser.add_argument("--text", help="Replay this text instead of writing a new one")
    parser.add_argument("--out", default=str(Path(__file__).with_name("trace.json")))
    args = parser.parse_args()

    keys = derive_keys(args.password)
    backend = OllamaBackend(args.model)
    conversation = [{"role": "user", "content": args.about}]
    text = args.text or dense.write_dense(
        args.secret, keys, backend, conversation, density=_DENSITY
    )
    assert dense.read_dense(text, keys, backend) == args.secret

    density = dense.DENSITIES[_DENSITY]
    opening, _ = dense.split_opening(text, density.opening_words)
    packed = pack_words(args.secret)
    sealed = LeanBox(keys.dense, density.tag_bits).seal(packed, opening)
    _, steps = _steps(text, backend, len(sealed))
    trace = {
        "model": args.model,
        "secret": args.secret,
        "text": text,
        "opening": opening,
        "packed": packed,
        "words": _word_pieces(args.secret, packed),
        "sealed": sealed,
        "tag_bits": density.tag_bits,
        "steps": steps,
    }
    Path(args.out).write_text(json.dumps(trace, indent=1, ensure_ascii=False) + "\n")
    print(text)
    print(f"{len(sealed)} bits in {len(steps)} tokens -> {args.out}")


if __name__ == "__main__":
    main()
