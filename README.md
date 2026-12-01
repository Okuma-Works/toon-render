# toon-render

Hand-inked cartoon stories, drawn entirely in code, for Okuma Works (okumaworks.com). No image or video
generators, no stock art. Every frame is drawn with Python and Pillow, and the video is encoded with ffmpeg.

- `toon/kit.py`: the drawing kit (variable-width dip-pen ink, flat fills with hand-cut edges, ticks, dash rows,
  hands, parts with pivots).
- `toon/render.py`: camera with parallax, compositing, the old-cartoon finish pass, encoding.
- `toon/brand.py`, `toon/cta.py`: the Okuma brand layer (palette, captions, logo, the "Comment FIRST" card).
- `toon/STYLE.md`: the style rules every story follows.
- `toon/scenes/<id>.py`: one scene per story (cast, sets, shots on the voice's word times).
- `reels/<id>/`: each story's inputs (script, voice-over and word timings), plus `render.json` to render it.
- `sources/<id>.md`: the sources for every fact in a story.

## AI reels (`ai/`)

Motion-graphics reels in the same brand, rendered with HyperFrames (HTML to video):
- `ai/kit/ink.js`: the boiling ink line, keyed moods and the business-owner rig, props (paper, phone, browser,
  chat bubble, glyphs, the Okuma plates).
- `ai/kit/scenes/<type>.html`: the scene patterns (pile, night, call, clock, stack, zero, cta), each driven by cue
  words. Each file's first comment lists its cues and fields.
- `ai/build.py`: turns `reels/<id>/render.json` + the voice-over's word timings into a HyperFrames project.
- `ai/render.sh <id>`: build, render, contact sheet. On Actions: `.github/workflows/render-ai.yml`, published as the
  release `<id>`.

## Music and the beat (`music/`)

- `music/library.json`: the CC0 beds. `music/beats.json`: every bed's beat grid (tempo, beat times, onsets), measured
  once with librosa 1.0.1 (ISC, `music/LICENSE-librosa.md`) by `python -P music/beats.py grid` and committed, so
  nothing that renders needs librosa.
- `music/mix.py` lays the bed under a reel and starts it where the most cuts fall on a beat. `"beat": "grid"` in an AI
  reel's render.json also moves cuts that are within 0.12 s of the grid onto it.
- A music-led reel (`"format": "beat"`, no voice): `reels/<id>/beat.json` is the script, `python -P music/beats.py
  words reels/<id>` puts every word on a beat, and the `type` scene shows the words as the picture.
  Sample: `reels/beat-01-pay-after` (a proposed format: it posts nowhere until Matteo turns it live).
- `gates/render_gates.py` reports the voice's pace (words a second while talking, longest pause) and how many cuts
  sit on a beat. Tests: `python -P music/test_beats.py`.

## Looks (`ai/kit/looks.js`, the `look` scene)

Thirteen materials a statement can be told in, each drawn in code: the house ground, ledger paper, a shop window at
dusk, a wall of sticky notes, a receipt printing, a blueprint, a chalk menu, a cut-paper stage, rubber stamps on
kraft, a message thread, a hand-drawn town map, a desk calendar, a letter-board sign. In render.json:
`{"type": "look", "start": ..., "cues": {"in": ...}, "text": {"look": "ledger", "kicker": "...", "head": ["...", "..."], "sub": "..."}}`.
The accent colour is a parameter (`text.accent`), so another brand passes its own. Two more typefaces travel with a
reel that uses a look: IBM Plex Mono and Caveat (SIL Open Font Licence, texts in `ai/kit/fonts/`).
`reels/looks-proof` renders every look once. How to direct with them: the `film-looks` skill in the content repo
(written from our own material; `PROVENANCE.md` there).

## 3D and pixel art (`ai/kit/vendor/`)

Two libraries are vendored as single files, each with its licence, and travel only with a reel that uses them:
three.js (the `turn` scene: a phone, a site or a chart turning in space) and pixelfx (the `pixel` scene: a business
problem told as a small game; and `"transition": "iris" | "pixel-dissolve" | "diamond-wipe" | "blinds"` in
render.json, a pixel transition closed on every cut). `ai/kit/vendor/README.md` says where each came from and how
it was built. Scenes Matteo has not seen in a reel carry `"status": "proposed"` in the catalogue and are left out
of the list a producer plans from.

Three more scenes, all proposed: `page` (a camera over a real screenshot), `drop` (physics: React Three Fiber and
rapier, recorded at setup so every frame can be drawn on its own) and `painted` (a hand-painted story: p5.js and
p5.brush, driven by the engine in `ai/kit/painted/`, which lives in a page of its own inside the scene; the render
waits for each painted frame).

## Blender set pieces (`blender/`, the `clip` scene)

A set piece is a Blender Python script that builds its scene from nothing and renders frames with nobody at the
desk (`blender/plates.py`); the encoded clip goes into a reel's own `assets/` folder and plays through the `clip`
scene. Rendered on the PC, never on the runner. `blender/README.md` has the commands and the rules (preview first).

## Research (`research/`)

- `research/count_collections.py --lab <a brand's lab folder>`: counts what people publish in public collections of
  code-made videos, by kind and technique, and lists what that brand does not make yet, with links to the original
  posts. Only kinds, techniques, dates and links are read, never a prompt. The script is shared; each brand's
  `collections.json` (what it makes) and the report stay in that brand's own lab. Tests:
  `python -P research/test_collections.py`.

Rendering runs on GitHub Actions (`.github/workflows/render.yml`). Each result is published as a release named
after the story. Run it locally with: `cd toon && python -P scenes/<id>.py stills` (contact sheet) or `video`.

This repo holds no secrets. The stories are written and voiced elsewhere, and the finished videos are published
on Okuma Works' own channels.
