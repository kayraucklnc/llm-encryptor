# llm-encryptor

**Hide a secret message inside an ordinary-looking text written by an AI.**

You type *meet at noon*. Your friend receives *"Whales in the ocean today.
We'll get that done this week…"*. Anyone reading over their shoulder sees a
chat about whales. Your friend, with the password, sees *meet at noon*.

![Ada and Ben chatting through llm-encryptor](docs/chat-demo.gif)

<sub>Two copies of the app talking on one computer: Ada on the left, Ben on the
right, with `qwen3:4b`. The *visible* column is what actually travels between
them; the *hidden* column is what each of them reads. Recorded with
[`demo/record.sh`](demo/record.sh), sped up.</sub>

- **Private by design.** Everything runs on your own computer with a local
  model through [Ollama](https://ollama.com). There is no server and no account;
  the chat goes straight from one computer to the other.
- **Encrypted first.** Your secret is locked with your password (scrypt,
  AES-256, HMAC) before it is hidden, so the text alone reveals nothing.
- **Reads like a person.** The AI writes the text word by word, and your bits
  only ever choose between words it finds likely anyway.

## Quick start

1. Install it (you need [uv](https://docs.astral.sh/uv/)):

   ```console
   $ uv tool install git+https://github.com/kayraucklnc/llm-encryptor
   ```

2. Run `llm-encryptor`. It looks after [Ollama](https://ollama.com), the
   program that runs the models:
   - if Ollama is not installed, it offers to install it with Homebrew (on
     other systems it tells you where to get it);
   - if Ollama is not running, it starts it in the background and leaves it
     running, so the next start is instant;
   - if the model it needs is not installed, it offers to download it.

3. Choose **Chat**. One of you reads out the ID on the screen, the other types
   it in, and you both type the password you agreed on. Then type a secret,
   and optionally a topic for the visible text, and press Enter.

The menu also has **Hide** (hide one message in a text you can paste
anywhere) and **Reveal** (read a text you were sent).

Everyone starts with the same small model (`qwen2.5:0.5b`, about 400 MB), so
two people who never touched the setting can read each other's texts. Small
models are fast but write clumsier prose; `qwen3:4b` reads much better.
Both people must use the same model.

## How it works, in a minute

![The AI's likely words share a line; the secret is a spot on it](docs/how-it-works.gif)

1. **Spell** the secret in bits with a shared codebook in which common letters
   get short codes, like Morse code (everyday words get an even shorter code
   from a shared word list).
2. **Lock** the bits with your password, and add a short fingerprint so your
   friend can check they read it right.
3. Read the bits as a number between 0 and 1: **one spot on a line**.
4. The AI suggests likely next words. The unlikely ones are dropped and the
   rest **share the line in equal slices**. The word whose slice holds the spot
   is written, and the line **zooms into** that slice. Every zoom fixes a few
   more bits.
5. Your friend's AI suggests **the same words**, so the text itself tells them
   which slice to zoom into. They follow the same zooms, get the same bits,
   unlock them and check the fingerprint.

The full explainer (3 minutes, with captions) is
[docs/how-it-works.mp4](docs/how-it-works.mp4). It is made with
[manim](https://www.manim.community) from [`video/`](video/), and the
technical details are [below](#how-it-works).

## Chat

Both of you open the app and choose Chat. One reads out the ID on the screen
(ten letters and digits); the other types it. Both type the password you
agreed on, and the one waiting presses Enter with the friend's ID left empty.

The ID is the waiting computer's address, so on the same network (or a VPN)
the two connect directly. On different networks, such as two phone hotspots
or two homes, neither computer can be reached from outside, so after a few
seconds the app meets through a public relay instead
([ntfy.sh](https://ntfy.sh), no account). The place you meet there comes from
the password and the ID together, so a wrong password shows up as "Nobody
answers", and everything sent through it is encrypted with a key from the
password: the relay sees when and how much you send, and both your IP
addresses, but not the texts, your names or the model. Set
`$LLM_ENCRYPTOR_RELAY` to use your own ntfy server, or to `off` for direct
connections only. Both of you need this version of the app for the relay.

The first message sets the topic of the visible chat ("dinner on Friday").
After that every visible text is written as a reply to the one before, so
whoever watches the line sees one conversation, while yours runs underneath:

| Visible | Hidden |
|---|---|
| Hey! Where should we meet for coffee? Maybe on the rooftop at the cafe next door? We'll catch the last bus and the weather should be perfect. Have a great day! | meet at noon |
| Hey! Just checking in on you! I'll be in town today for work. Don't worry! You got it. Keep safe, keep safe, and send me back the update when you get done! | ok, bring the keys |
| Hey! Thanks for checking in! I'm still thinking about the trip. Do tell when it's a little bit shorter or I can tell you more details later! | which door? |

Type something into the topic field to steer the visible chat elsewhere. The
slider trades length for naturalness: left is longer and reads best, right
is shorter and, at the end, garbled.

Everything is done from the keyboard: ↑ ↓ move through a menu or a form,
← → turn the length slider, Enter goes, Escape goes back. The keys that work
on a screen are listed at its foot. Reveal reads the text from your
clipboard: copy it, open Reveal, type the password.

**Model.** The Model line of the menu lists the models installed in Ollama,
including ones you built yourself, and downloads another when you type its
name. Both people need the same model; when you connect, each app tells the
other which one it uses and the chat warns you if they differ.

`llm-encryptor menu` opens the older plain menu, where the robust format
(below) can also be chosen.

## Two formats

| | Compact (default) | Robust (menu item 4, or `--robust`) |
|---|---|---|
| Text for a 12-character secret | about 30 words (about 100 at natural density) | at least 337 words |
| Time to write (small model, laptop) | 10 to 20 s | one to two minutes |
| Time to read | a second or two: the model is replayed | at once |
| The reader needs | password + the same model | password only |
| Survives | changed spacing and line breaks | also changed case and punctuation marks |

Compact packs the bits into the model's own word choices, so it is as dense
as the model's freedom allows, but the reader must replay the same model.
Robust hides bits in a keyed hash of the words, which any computer can check.

## Use

Run `llm-encryptor` for the menu. For scripts there are one-shot commands:

| Command | What it does |
|---|---|
| `llm-encryptor hide -a "write about Turkey" -o msg.txt` | Hide a secret in one go |
| `llm-encryptor reveal msg.txt` | Recover the secret (or paste the text, then Ctrl-D) |
| `llm-encryptor models` | List the models you can use |

**Choosing a model.** Menu item 3 lists the installed models and has
"Download another model…", where you type any name from
[ollama.com/library](https://ollama.com/library). On the command line use
`--model NAME` (or `$LLM_ENCRYPTOR_MODEL`); a model that is not installed is
downloaded after asking.

For compact texts both sides must use the same model, so tell your friend
which one if you changed it. If they don't know, Decrypt tries their chosen
model and then up to four other installed ones, and says so when none fits.

**Density.** Menu item 5 cycles through four settings, or use `--density`.
The reader detects the density by itself. Measured with `qwen2.5:0.5b`:

| Density | 12-character secret | 41-character secret | The text |
|---|---|---|---|
| short (default) | 23–35 words | 55–69 words | a casual text message |
| natural | 98–110 words | 162–252 words | article-like prose |
| tight | 53–105 words | 91–126 words | prose, less smooth |
| max | 17–26 words | 46–59 words | nonsense |

Short writes the kind of text people send each other all day, because that
is the most ordinary cover there is for a few sentences:

> Hey! Turkey is a great place for a fun weekend trip! Bring your favorite
> food to share. Make sure to pack sunscreen and comfortable clothes. I'll be
> right there when we get back!

It gets there by several means at once:

- The model is told to text a friend, and to mention small concrete things (a
  time, a place, what to bring). Those are the spots where it has many ideas
  and no favourite, and that is where a text can carry bits without reading
  oddly. Every token at least 7% as likely as the model's favourite counts
  the same; where the model is sure, nothing else gets through.
- Only letters, digits and everyday punctuation are used: no brackets,
  emojis or placeholders, no capital in the middle of a word, no sentence of
  one or two words.
- It writes up to six drafts (fewer with a slow model) and keeps the one the
  model itself finds likeliest, which is both a short one and an ordinary one.
- The first five words are free, and are asked for again until they mention
  what you said the text should be about.
- The secret is packed by the word, and the tag is shorter (see below).

A larger model is surer of its next word, so it needs more words for the same
bits, but what it writes is hard to tell from a real message. `qwen3:4b` took
43–51 words for the 12-character secret:

> Hey, planning dinner Friday? Let's go to that new boba shop on Elm St
> around, say, maybe late evening? I'll bring the pineapple juice, you can
> handle the rest. Don't forget the mask, it's not exactly a fun place. Just
> keep it casual.

Natural and tight write article-like prose from sixteen free opening words;
tight treats every word the model finds plausible as about equally likely.

Max counts every token the model lists the same, however unlikely, stops the
moment the last bit is in, and opens with 4 free words. At that point the
text no longer hides that something is odd; it only keeps the secret
unreadable.

Other options: `--robust`, `--host URL` (or `$OLLAMA_HOST`); the password can
come from `$LLM_ENCRYPTOR_PASSWORD` for scripts. `hide --secret "…"` puts the
secret in your shell history; leave it out and the app asks instead.

## How short can it get?

A text can carry about as many bits as the model has real choices, so its
length is the bits to hide divided by the bits a word carries, plus the free
opening words and the words that finish the last sentence. For "meet at noon"
in the compact format:

| What | natural, tight | short | max |
|---|---|---|---|
| The secret, packed | 56 | 40 | 49 |
| Random bytes so the same secret never encrypts the same way twice | 16 | 0 | 0 |
| Tag that tells a real message from noise | 32 | 20 | 32 |
| **Bits to hide** | **104** | **60** | **81** |
| Bits a word carries | 1.5 and about 3 | about 2.7 | 4.5 |
| Free opening words | 16 | 5 | 4 |

Short and max send no random bytes, because the tag doubles as the nonce
(see below), and do not pad the secret to whole bytes. Short also packs the
secret by the word: a list of 4096 everyday words gives each listed word a
12-bit number, so "meet at noon" takes 40 bits where the letter code (three
to five bits a common letter) takes 49. Anything not on the list is spelled
out in the letter code.

One cover word per secret letter is out of reach for text that should read
naturally: a letter is 3–5 bits and a word of ordinary prose carries 1.5 to
3. Max reaches 4.5 bits a word, which is the ceiling here, because Ollama
reports only a model's 20 likeliest next tokens (4.3 bits).

Coding the secret with the model itself, the way LLM compression does, was
tried and does not help: with only 20 tokens visible, most content words of a
secret are not among them and have to be spelled out at about 9 bits a
letter, twice the price of the letter code.

## How it works

Both formats first encrypt the secret: the password goes through scrypt, and
the secret is sealed with AES-256 (CCM mode; at short and max density counter
mode with an HMAC-SHA256 tag). That is where the secrecy comes from;
the result looks like random bits. The app always decodes its own text again
before showing it to you.

**Compact.** This is arithmetic coding run backwards, the same idea as using
an LLM for compression. The encrypted bits, read as a binary fraction, pick a
point between 0 and 1. At each step the model's likely next tokens share out
the current interval according to their probability, and the token whose share
contains the point is written. The reader replays the model over the text,
follows the same intervals and reads the bits off the final one.

- The first 16 words (5 at short density, 4 at max) are written freely to your
  instructions and carry nothing. They set topic and tone; the coded part
  continues them. That is why the reader needs no prompt, and why revising
  works. It also means the text can drift from your instructions later on.
- Probabilities are used in a few coarse levels (five at natural density), and
  where one sits close to a level boundary the reader tries both sides (the
  encryption tag tells which is right). Writer and reader both start from a
  freshly loaded model, because what the server has cached changes its numbers
  slightly.
- Once the message is in, the remaining words of the sentence are free. Short
  density picks the full stop if the model offers one and its likeliest word
  otherwise; natural and tight keep sampling as the model would.
- No run of three words may appear twice in a text. A model that starts
  going in circles becomes certain of every next word, and a certain word
  hides nothing. If a text still makes no progress for 40 tokens, it is
  thrown away and started again.
- The secret is packed with a fixed Huffman code before it is encrypted (at
  short density by the word first, see above). At natural and tight density
  the overhead is 6 bytes: 2 random bytes and a 4-byte tag. The rest of the
  nonce is a hash of the opening words.
- Short and max send no random bytes at all. The tag (20 bits at short, 32 at
  max) is a keyed hash (HMAC-SHA256) of the secret and the opening words, and
  it is also the nonce for AES-256 in counter mode: the idea of SIV mode. The
  reader decrypts, hashes again and compares. Max texts written before this
  (4 random bytes and a tag) are still read.
- A text of up to 80 words is first read as a short one, a longer text as
  natural or tight; the other densities are tried after that. A short text
  must be the model's from its first word to its last, so nothing may be
  added after it; at the other densities text after the message is ignored.

**Robust.** The text is split into blocks of three words; HMAC-SHA256 of each
block gives two bits. While the model writes, the app samples its next tokens
as usual but keeps a block only if its bits are the next two bits of the
encrypted secret, and rewrites the previous block when no natural wording
fits. The reader hashes the blocks and decrypts; text after the cover (and up
to 64 words before it) is ignored. Overhead is 16 bytes.

In the robust format only letters and digits count, ignoring case and accents:
re-wrapping and changing capitalisation, quotes or punctuation marks is fine
as long as no words get joined or split (deleting the comma in "1,500" joins
two). In the compact format every character matters except spacing and line
breaks, so "smart quotes" or autocorrect on the way will break it.

## What it does and does not protect

- **The secret is safe without the password.** That rests on scrypt, AES and
  HMAC, not on the model. Use a long passphrase: there is no per-message
  salt, so a weak password can be guessed offline by anyone who has a text.
- **Hiding is best-effort, not proven.** The text is sampled from the model
  with a constraint, so it is fluent but not statistically identical to
  unconstrained output. A capable analyst who suspects this tool and compares
  against the same model might tell the difference. Research schemes such as
  [Meteor](https://eprint.iacr.org/2021/686) are provably undetectable, at the
  price that the reader needs the identical model and prompt.
- **A wrong password or a damaged text fails cleanly**; it does not return a
  wrong message.
- **Languages written without spaces** (Chinese, Japanese) are not supported
  by the robust format, which counts space-separated words.
- **It reads like AI text**, because it is. That is only good cover where AI
  text is unremarkable.
- **Compact texts were only tested on one machine.** Writer and reader got
  identical numbers on the same Mac. Another kind of computer or another
  Ollama version may compute slightly different probabilities; the reader
  tolerates small differences, but this is untested. If your friend cannot
  read a compact text, use `--robust`.
- **Short and max texts repeat.** With no random bytes, the same secret under
  the same password and the same opening words hides as the same bits, so
  someone holding two such texts could tell they say the same thing. Openings
  differ from one writing to the next, so this takes a coincidence; use
  natural or tight if it matters. Two different secrets share a nonce only if
  their openings match and their tags collide.
- **Short density seals more lightly**, to save words: its tag has 20 bits
  and its opening five words. A wrong password is taken for a message on the
  order of once in ten thousand tries (and then shows a garbled one), and two
  different secrets share a nonce once in a million pairs that open with the
  same five words. Use natural when that is not enough.
- **Compact uses a short tag (4 bytes) and 2 random bytes** to save words.
  The tag tells a message from noise but would not stop a determined forger.
  Two compact texts with the same password, the same first 16 words and the
  same 2 random bytes would leak how their secrets differ; that needs a
  1-in-65,536 coincidence on top of an identical opening.
- **Chats on different networks go through ntfy.sh**, which keeps each
  (encrypted) post for up to 12 hours and sees both IP addresses and when you
  write. Run your own ntfy server, or connect over a VPN, if that matters.
- Not audited. Do not rely on it where being caught has serious consequences.

## Other runtimes

The app needs the probabilities of a model's next tokens, which Ollama
reports. To add another runtime, implement the `Backend` methods in
`src/llm_encryptor/backend.py`.

## Development

```console
$ uv sync
$ uv run pytest --cov=llm_encryptor
```

The pictures in this README are made from the repository too:

- `demo/record.sh` records the chat GIF: it starts two copies of the app,
  scripted with [VHS](https://github.com/charmbracelet/vhs), that connect on
  this computer and trade two messages (needs Ollama with `qwen3:4b`).
- `video/render.sh` renders the explainer with manim (see
  [video/README.md](video/README.md)).

## Word list

`data/secret_words.txt` (4096 everyday words, used by the short density)
starts with about 550 words chosen for short messages, followed by the
[BIP-39 English word list](https://github.com/bitcoin/bips/blob/master/bip-0039/english.txt)
and words from the EFF's
[long word list](https://www.eff.org/dice) (CC BY 3.0 US). The file is part
of the format and must not change; `tools/build_lists.py` shows how it was
put together.

MIT licence.
