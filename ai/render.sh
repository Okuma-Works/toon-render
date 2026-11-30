#!/usr/bin/env bash
# Render one AI reel: build the HyperFrames project from render.json, render it, write a contact sheet.
#   bash ai/render.sh <reel-id> [quality]      (quality: draft | standard | high; default standard)
# Writes reels/<id>/out.mp4 and reels/<id>/contact.jpg. HF overrides the CLI command (default: the pinned npx).
set -euo pipefail
export DO_NOT_TRACK=1 HYPERFRAMES_NO_TELEMETRY=1        # HyperFrames telemetry off on every render
reel="$1"; q="${2:-standard}"
cd "$(dirname "$0")/.."
python -P ai/build.py "reels/$reel"
HF="${HF:-npx --yes hyperframes@0.10.2}"
(cd "reels/$reel/hf" && $HF render -q "$q" -o ../out.mp4)
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "reels/$reel/out.mp4")
ffmpeg -v error -y -i "reels/$reel/out.mp4" -vf "fps=12/$d,scale=270:-1,tile=6x2" -frames:v 1 "reels/$reel/contact.jpg"
echo "rendered reels/$reel/out.mp4 ($d s) and contact.jpg"
