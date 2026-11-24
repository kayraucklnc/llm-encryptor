# Explainer video

A wordless animation of how the compact format hides a message. It follows
`src/llm_encryptor/dense.py` step by step, and every token, probability, slice
and bit in it comes from one real run of the app (`trace.json`), with
`qwen2.5:0.5b` at the default short density. The secret is "meet at noon".

| Scene | What happens | In the code |
|---|---|---|
| Two phones | Both have the same key (password) and the same model | `derive_keys`, the model name |
| Word list | Each word is a dot in a 64 × 64 grid of 4096 words: 1 flag bit and 12 bits for its row and column | `wordcode.pack_words` |
| Seal | A keyed hash of the bits gives the pink tag; the key then turns the bits into noise (blue) | `crypto.LeanBox.seal` |
| Bar | Read as a binary fraction, the 60 bits are one point between 0 and 1: each bit halves the range | `dense._draft` |
| Model writes | The model offers next tokens. Too-unlikely ones drop out, every other one gets an equal slice. The slice holding the point is written and grows to fill the bar. Bits light up as they settle. Where the model is sure there is one slice, and no bit is gained. | `dense.options`, `dense.shares`, `_Interval` |
| Send | An onlooker sees an ordinary message | |
| Read | The same model replays the text: each written token picks its slice and the bar zooms the same way, so the bits come back. The tag is computed again and matches; the key turns the noise back into words. | `dense.read_dense` |

The opening words are grey because they are written freely and carry nothing.
So is the last word: once all the bits are in, the sentence just finishes.

## Render

```console
$ brew install cairo pango pkgconf ffmpeg   # once
$ video/render.sh        # video/out/explainer.mp4 (1080p60) and explainer.gif
$ video/render.sh l      # a quick 480p draft
```

## A new run

`capture.py` writes a fresh text with the real model and records it (it needs
Ollama with `qwen2.5:0.5b`):

```console
$ uv run python video/capture.py --secret "meet at noon" --about "dinner on Friday"
```

The scene expects every word of the secret to be on the word list, and the
layout fits texts of about 30 tokens.
