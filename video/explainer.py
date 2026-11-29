"""How llm-encryptor hides a message, as an animation with short captions.

The example (story.py) is made up to be easy to follow, but every step is the
one src/llm_encryptor/dense.py takes: words to list numbers to bits, a
fingerprint and a lock made from the password, the bits as one spot on a
line, the AI's likely words sharing the line out in equal slices, and the
friend replaying the same AI to find the same spot.

    video/render.sh          # 1080p60 MP4 and a GIF in video/out/
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from acts_secret import SecretActs
from acts_text import TextActs


class Explainer(SecretActs, TextActs):
    def construct(self) -> None:
        self.two_stories()
        self.mark("stories")
        message = self.to_bits()
        self.mark("bits")
        payload = self.lock(message)
        self.mark("lock")
        self.to_spot(payload)
        self.mark("spot")
        self.write()
        self.mark("write")
        self.send()
        self.mark("send")
        self.read()
        self.mark("read")
        secret = self.unlock()
        self.mark("unlock")
        self.finale(secret)
        self.mark("end")
