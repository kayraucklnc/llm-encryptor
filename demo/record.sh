#!/bin/sh
# Record two people chatting with the real app and the real model, side by side.
# Needs Ollama with qwen3:4b, and VHS (brew install vhs).
# Writes docs/chat-demo.gif (and demo/out/chat-demo.mp4).
set -eu
cd "$(dirname "$0")/.."
mkdir -p demo/out docs

# Both windows start together: the tapes are timed against each other.
vhs demo/ada.tape &
ada=$!
vhs demo/ben.tape &
ben=$!
wait "$ada" "$ben"

# Side by side, with a thin divider, sped up; the GIF stops once the reply is read.
ffmpeg -v error -y -i demo/out/ada.mp4 -i demo/out/ben.mp4 -filter_complex \
    "[0:v]pad=iw+6:ih:0:0:color=#2a3040[a];[a][1:v]hstack=inputs=2,setpts=${SPEEDUP:-0.4}*PTS[v]" \
    -map "[v]" -r 20 demo/out/chat-demo.mp4
ffmpeg -v error -y -t "${LENGTH:-40}" -i demo/out/chat-demo.mp4 \
    -vf "fps=12,scale=1400:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" \
    docs/chat-demo.gif
ls -lh docs/chat-demo.gif demo/out/chat-demo.mp4
