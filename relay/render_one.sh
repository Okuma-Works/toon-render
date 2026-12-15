#!/usr/bin/env bash
# Render and publish ONE queued job. Its own process, so one job that fails stops here and not the jobs after it.
#   bash relay/render_one.sh <id> <toon workers>
# Needs DESK and GH_TOKEN in the environment (set by .github/workflows/relay.yml).
set -euo pipefail
id="$1"; workers="${2:-1}"

curl -fsS -m 120 "$DESK/render/bundle/$id" -o bundle.tgz
tar -xzf bundle.tgz                          # reels/<id>/..., toon/..., ai/... (reach/ for a reach reel) at their repo paths
rm bundle.tgz
r=reels/$id
reach=""
if [[ "$id" == toon-* ]]; then
  scene=$(python -c "import json;print(json.load(open('$r/render.json'))['scene'])")
  # A retry draws on one worker: two killed runs ("runner lost communication" = starved of memory, 2026-12-14,
  # toon-26-louis-lunch) are not tried a third time at the same load. Slower, but it finishes inside the 150 minutes.
  n=$(python -c "import json;e=json.load(open('relay/attempts.json')).get('$id',{});print(99 if str(e.get('queued','')).startswith('manual-') else e.get('n',0))" 2>/dev/null || echo 0)
  [ "$n" -ge 2 ] && workers=1       # a manual run is a retry by a person
  (cd toon && TOON_WORKERS="$workers" python -P "scenes/$scene.py" video)
  at=9
elif [[ "$id" =~ ^(effect|fact|transform|yesno|roast|pick|build|data|offer)- ]]; then   # roast, pick, build, data: 2026-12-15; offer (voiced v2): 2026-12-15
  # A reach reel (content reach/, 2026-12-10): the bundle brings the engine (reach/) and the reel with its credited
  # photos (reels/<id>/). It renders frame-exact in a browser and carries its own CC0 bed at -14 LUFS.
  reach=1
  (cd reach && npm install --silent --no-audit --no-fund && npx playwright install --with-deps chromium > /dev/null)
  node reach/engine/render.mjs "$r" --music music/ai
  at=0.7
else
  bash ai/render.sh "$id" standard
  at=0.4
fi
# music: a public-domain bed (music/library.json, FreePD CC0) ducked under the voice, before the loudness gate
[ -n "$reach" ] || python -P music/mix.py "$r/out.mp4" "$id" || echo "music bed skipped for $id"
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
