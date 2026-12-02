#!/usr/bin/env bash
# Render and publish ONE queued job. Its own process, so one job that fails stops here and not the jobs after it.
#   bash relay/render_one.sh <id> <toon workers>
# Needs DESK and GH_TOKEN in the environment (set by .github/workflows/relay.yml).
set -euo pipefail
id="$1"; workers="${2:-1}"

curl -fsS -m 120 "$DESK/render/bundle/$id" -o bundle.tgz
tar -xzf bundle.tgz                          # reels/<id>/..., toon/..., ai/... at their repo paths
rm bundle.tgz
r=reels/$id
if [[ "$id" == toon-* ]]; then
  scene=$(python -c "import json;print(json.load(open('$r/render.json'))['scene'])")
  (cd toon && TOON_WORKERS="$workers" python -P "scenes/$scene.py" video)
  at=9
elif [[ "$id" == pis-* ]]; then
  # Premium Investment's reels (client-pis reel/build.mjs): a finished HyperFrames project, checked here, then rendered.
  # Rendered on this public relay by Matteo's decision (2026-12-02). Their own brand: no kit, no voice.
  (cd "$r/hf" && npx --yes hyperframes@0.10.2 check --json --safe-zone reels > ../check.json) || { echo "::error::$id failed hyperframes check"; cat "$r/check.json" | head -c 3000; exit 1; }
  (cd "$r/hf" && npx --yes hyperframes@0.10.2 render -q standard -o ../out.mp4)
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$r/out.mp4")
  ffmpeg -v error -y -i "$r/out.mp4" -vf "fps=12/$d,scale=270:-1,tile=6x2" -frames:v 1 "$r/contact.jpg"
  at=$(python -c "import json;print(json.load(open('$r/render.json')).get('cover_at', 1.6))")
else
  bash ai/render.sh "$id" standard
  at=0.4
fi
# music: a public-domain bed (music/library.json, FreePD CC0) ducked under the voice, before the loudness gate.
# A pis reel gets music only when its spec named a bed (hf/music.json); never the Okuma rotation.
if [[ "$id" != pis-* || -f "$r/hf/music.json" ]]; then
  python -P music/mix.py "$r/out.mp4" "$id" || echo "music bed skipped for $id"
fi
# gates: post.mp4 at -14 LUFS / -1 dBTP plus a pace report; they flag, never block (fallback: the plain encode)
python -P gates/render_gates.py "$r" || ffmpeg -v error -y -i "$r/out.mp4" -c:v libx264 -crf 22 -preset slow -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "$r/post.mp4"
ffmpeg -v error -y -ss "$at" -i "$r/out.mp4" -frames:v 1 -q:v 2 "$r/cover.jpg"
gh release delete "$id" --yes --cleanup-tag 2>/dev/null || true
gh release create "$id" "$r/out.mp4" "$r/post.mp4" "$r/cover.jpg" $(ls "$r/contact.jpg" 2>/dev/null) \
  --title "$id" --notes "Rendered by the relay from a queued job on $(date -u +%F).

$(cat "$r/gates.md" 2>/dev/null)"
python -P relay/attempts.py clear "$id"
git add -A "reels/$id" toon ai relay/attempts.json 2>/dev/null || true
git reset -q -- 'reels/*/out.mp4' 'reels/*/post.mp4' 'reels/*/cover.jpg' 'reels/*/hf' 2>/dev/null || true
git commit -q -m "Inputs of $id (rendered by the relay)" || true
for i in 1 2 3; do git pull -q --rebase && git push -q && break; sleep 5; done
