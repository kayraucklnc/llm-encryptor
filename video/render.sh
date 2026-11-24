#!/bin/sh
# Render the explainer to video/out/explainer.mp4 (1080p60) and video/out/explainer.gif.
# Needs Cairo, Pango, pkg-config and ffmpeg: brew install cairo pango pkgconf ffmpeg
set -eu
cd "$(dirname "$0")/.."

quality="${1:-h}" # l = 480p15 draft, h = 1080p60
uv run --no-project --python 3.12 --with manim \
    manim "-q$quality" --progress_bar none --media_dir video/media video/explainer.py Explainer

mkdir -p video/out
found=$(find video/media/videos/explainer -name Explainer.mp4 -newer video/explainer.py | head -1)
cp "$found" video/out/explainer.mp4
ffmpeg -v error -y -i video/out/explainer.mp4 \
    -vf "fps=20,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" \
    video/out/explainer.gif
ls -lh video/out
