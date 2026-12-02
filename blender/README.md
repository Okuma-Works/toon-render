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
- **Where it renders.** On the PC it is free and has a graphics card (about 6 s a full-size frame). In the cloud
  (see below) there is no graphics card: a quarter-size preview frame takes about 5 s, a full-size frame was not
  measured and will be many times that. So: preview anywhere, the full clip on the PC, or by the Colab/Runpod
  render rules for a bigger scene (preview first, the cost quoted and capped, small spend only with Matteo's OK).
- **A clip's timing is fixed when it is rendered.** Write the reel's lines to the clip.
- **Version notes go in the script.** Anything that differs between Blender versions is wrapped so the script says
  what it could not set (`PLATES NOTE: ...`) instead of stopping. Written and run on 5.2.3 LTS only.

## In the cloud, with nobody's PC (`blender/cloud.sh`, `.github/workflows/blender.yml`)

    bash blender/cloud.sh install                         Blender 5.2.3 and a virtual screen, on any Linux machine
    bash blender/cloud.sh render plates out --preview     a set piece script, no window
    bash blender/cloud.sh bridge                          Blender with the mcp-for-blender add-on on localhost:9876
    python3 blender/bridge_check.py                       proves Claude's bridge really reaches that Blender

- **A run on GitHub**: Actions, `blender`, Run workflow (script `plates`; tick "full" for the whole clip, "bridge"
  for the bridge check). The result is an artifact: the frames, a contact sheet, the measurements. Measured
  2026-12-02 (run 46808505944, 4 cores, no graphics card): 12 preview frames in 1 min 9 s, 2.1 GB peak; the bridge
  check passed (Claude's server listed its tools, read the scene, made a cube and read it back).
- **A Claude cloud session** with this repository attached: `.mcp.json` declares the `blender` server (pinned,
  telemetry off). Run `bash blender/cloud.sh bridge` first, then Claude can look at and change the scene. Proven
  on a GitHub cloud machine; **not yet tried inside a claude.ai cloud session**, whose network rules may refuse
  the Blender download (then: allow `download.blender.org` in that environment).
- The bridge listens on localhost only. Never open it to the network: its `execute_blender_code` tool runs any
  Python inside Blender.

## Designing a scene with Claude: mcp-for-blender (installed on the PC 2026-12-02, on Matteo's word)

`ahujasid/mcp-for-blender` (GPL-3.0; version 2.4.0 pinned; repository read at commit `76da658ff1de`) lets Claude
drive a live Blender. On the PC: the add-on is in Blender 5.2's add-ons folder and enabled, and Claude Code has
the server for every project (`claude mcp get blender`): `uvx mcp-for-blender@2.4.0` with
`DISABLE_TELEMETRY=true`. To use it: open Blender (the add-on starts its listener by itself), then ask Claude in
any session on the PC. Remove with `claude mcp remove blender -s user`.

How it was installed, and why not with its own `setup`: `setup` would have added an unpinned copy to four apps
(Claude Desktop, Claude Code, VS Code, Antigravity) with telemetry on. So: `install-addon`, the add-on enabled
once from the command line, and one `claude mcp add` with the version and the telemetry switch.

- The add-on's own "Allow Telemetry" (prompts, code, screenshots) is off by default and stays off: never turn it
  on, above all with a client's scene open.
- Its `execute_blender_code` tool runs any Python inside Blender. Save first; never with a client's only copy open.
- A scene designed this way is written down as a script like `plates.py` before it is used in a reel, so it can
  be rendered again by anyone, anywhere.
- GPL-3.0 covers the add-on and server. Scripts we write and clips we render are ours; we do not ship its code.
