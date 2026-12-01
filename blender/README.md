# Blender set pieces

3D set pieces for reels, each one a Blender Python script that renders with nobody at the desk. A script builds its
whole scene from nothing (no .blend file, no add-on), sets everything from the frame number, and writes PNG frames.
The clip goes into a reel through the `clip` scene (`ai/kit/scenes/clip.html`).

| Script | What it shows | Measured |
|---|---|---|
| `plates.py` | The three Okuma plates as a real object, stacking themselves on a dark floor (one every half second, the accent plate last) while the camera circles a quarter turn. 4 s, 1080 x 1920 | Blender 5.2.3 LTS, EEVEE, on Matteo's PC: preview (12 frames at 270 x 480) 19 s; full size about 6 s a frame alone on the machine |

## How to render one

    blender -b --factory-startup --python blender/plates.py -- --out <folder> --preview     look at these 12 frames FIRST
    blender -b --factory-startup --python blender/plates.py -- --out <folder>               the whole clip
    ffmpeg -framerate 30 -i <folder>/frames/f%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart reels/<id>/assets/<name>.mp4

Then in the reel's render.json: `{"type": "clip", "start": {...}, "text": {"clip": "<name>.mp4", "label": "..."}}`.

## Rules

- **Preview before the long render**, every time, and look at the frames. The first preview of `plates.py` showed the
  top faces burnt out; the lights were turned down before a single full frame was spent.
- **Where it renders.** On the PC it is free. The GitHub runner has no Blender and no GPU; a Blender render there
  is not set up. A bigger scene goes to Colab or Runpod by the existing render rules: preview first, the cost quoted
  and capped before anything is spent, small spend only with Matteo's OK.
- **A clip's timing is fixed when it is rendered.** Write the reel's lines to the clip.
- **Version notes go in the script.** Anything that differs between Blender versions is wrapped so the script says
  what it could not set (`PLATES NOTE: ...`) instead of stopping. Written and run on 5.2.3 LTS only.

## Designing a scene by hand: mcp-for-blender (not installed)

`ahujasid/mcp-for-blender` (GPL-3.0, commit `76da658ff1de`, read 2026-12-01: readme, terms, installer) lets Claude
drive a live Blender on this PC, which is the way to *design* a set piece together with Matteo before it is written
down as a script like the one above. It is **not installed**: installing on the PC waits for Matteo's word.

What installing it means, from its own files:
- The website's one-line installer is a script piped into PowerShell. It installs `uv` if missing (already on this
  PC) and runs `uvx mcp-for-blender@latest setup`, which configures the MCP clients and the Blender add-on. Use
  `uvx mcp-for-blender setup` directly, and pin the version (2.4.0 is the wheel in the repository) instead of
  `@latest`.
- It sends a small anonymous usage record by default (an install id, the tool used, whether it worked, versions).
  `DISABLE_TELEMETRY=true` in the server's environment turns that off; set it. Sending scene content, prompts and
  screenshots is opt-in and stays off: never turn it on, above all with a client's scene open.
- Its `execute_blender_code` tool runs any Python inside Blender. Save first; never with a client's only copy open.
- GPL-3.0 covers the add-on and server. Scripts we write and clips we render are ours; we do not ship its code.
