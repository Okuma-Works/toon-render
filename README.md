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

Rendering runs on GitHub Actions (`.github/workflows/render.yml`). Each result is published as a release named
after the story. Run it locally with: `cd toon && python -P scenes/<id>.py stills` (contact sheet) or `video`.

This repo holds no secrets. The stories are written and voiced elsewhere, and the finished videos are published
on Okuma Works' own channels.
