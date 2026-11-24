# Explainer video

An animation of about 2½ minutes, with short captions, that shows how the
compact format hides one message inside another. The secret is "meet at
noon"; the text everyone sees is about whales.

The example is made up (`story.py`) so that it is easy to follow, but every
step does what `src/llm_encryptor/dense.py` does, with the real arithmetic:

| Step | On screen | In the code |
|---|---|---|
| 1 | Each word is its number in the shared 4096-word list (meet = 244) | `wordcode.pack_words` |
| 2 | Each number in binary, 12 digits (244 = 128 + 64 + 32 + 16 + 4) | `wordcode.pack_words` |
| 3 | Fingerprint: a short keyed hash of the message and the password | `crypto.LeanBox` tag |
| 4 | Lock: flip each bit where the password's key stream has a 1 | `crypto.LeanBox` (AES-CTR) |
| 5 | The 44 bits are one spot on a line from 0 to 1: 0 = left half, 1 = right half | `dense._draft` |
| 6 | The AI suggests words; unlikely ones drop out; the rest get equal slices in A–Z order; the slice holding the spot is written and zoomed into, which settles bits | `dense.options`, `dense.shares`, `_Interval` |
| 7 | The text is sent; an onlooker sees whales | |
| 8 | The friend's AI suggests the same words, the text says which slice to zoom into, the same bits come out | `dense.read_dense` |
| 9 | The same key stream flips the bits back; the fingerprint is made again and must match; 12 bits → number → word | `LeanBox.open`, `unpack_words` |

Simplified for the video: the real format adds a marker bit per word, its
fingerprint has 20 bits and also seeds the key stream, and the opening words
are whatever the model writes first.

## Files

- `story.py` works out the example: the bits, the spot, and for every word the
  slices, the one written and how many bits are settled. `python3 video/story.py`
  prints it.
- `base.py` has captions, the line, the AI and the text bubble; `acts_secret.py`
  and `acts_text.py` are the two halves of the story; `explainer.py` puts them
  in order; `parts.py` holds shapes and colours.

## Render

```console
$ brew install cairo pango pkgconf ffmpeg   # once
$ video/render.sh        # video/out/explainer.mp4 (1080p60) and explainer.gif
$ video/render.sh l      # a quick 480p draft
```
