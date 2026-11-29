"""Start the app for the README's chat demo.

It listens on a fixed port, and its ID points at this computer (127.0.0.1)
instead of its network address, so the second window can dial a known ID
and no real address ends up in the recording.

    uv run python demo/chat_app.py 47001
"""

from __future__ import annotations

import sys

from llm_encryptor import peer
from llm_encryptor.ollama import DEFAULT_HOST
from llm_encryptor.tui import EncryptorApp

MODEL = "qwen3:4b"  # writes far more natural texts than the default small model


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    peer.local_address = lambda: "127.0.0.1"
    EncryptorApp(MODEL, DEFAULT_HOST, port=port).run()


if __name__ == "__main__":
    main()
