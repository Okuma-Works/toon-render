"""Sound effects for toon stories: the CC0 Kenney set the AI kit uses (ai/kit/sfx, levels in sfx.json, each about
12 LU under the voice), placed on the story's natural hits and mixed under the voice when the video is muxed.

A scene's video step muxes with this instead of vo.mp3 alone (see scenes/toon_01_wrigley.py):

    import sfx
    sfx.mux(REEL, [(s[0], s[1], s[5]) for s in shots(None)], cta_start=CTA_START, cta_hit=CTA_HIT)

Defaults (the natural hits): every whip into a new location ("swoosh"), the CTA card arriving ("whoosh") and the
keyword landing ("thud"). Optional, in reels/<id>/render.json:
  "sfx": false                                   no defaults (listed cues still play)
  "sfx_cues": [{"line": 3, "word": "gum", "sfx": "pop"},   on a spoken word: same cue format as ai/build.py
               {"t": 12.0, "sfx": "ding"},                 ("n" for the nth match, "end", "offset"), or at a time
               {"t": 2.3, "sfx": "none"}]                  "none" silences a default within 0.15 s of it
  "sfx_volume": 1                                scales them all
Sounds: click, tick, pop, drop, whoosh, swoosh, thud, ding (ai/kit/sfx/CREDITS.md says which hit each one suits).
Two hits closer than 0.08 s play once. `python -P toon/sfx.py reels/<id>` lists a story's hits without rendering.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

SFX_DIR = Path(__file__).resolve().parents[1] / "ai" / "kit" / "sfx"
SOUNDS = json.loads((SFX_DIR / "sfx.json").read_text(encoding="utf-8"))["sounds"]
DEFAULTS = {"whip": "swoosh", "cta": "whoosh", "keyword": "thud"}
clean = lambda w: re.sub(r"[^\w'-]", "", w).lower()


def cue_time(c, words):
    """A cue dict -> seconds: {"t": s} or {"line": i[, "word": w, "n": k | "end": true][, "offset": s]}."""
    if "t" in c:
        return float(c["t"]) + c.get("offset", 0)
    line = [w for w in words if w["line"] == c["line"]]
    if not line:
        raise SystemExit(f"sfx cue {c}: no line {c['line']} in the voice-over")
    if c.get("end"):
        t = line[-1]["e"]
    elif "word" in c:
        hits = [w for w in line if clean(w["w"]).startswith(c["word"].lower())]
        if len(hits) < c.get("n", 1):
            raise SystemExit(f"sfx cue {c}: word not found in line {c['line']}")
        t = hits[c.get("n", 1) - 1]["s"]
    else:
        t = line[0]["s"]
    return round(t + c.get("offset", 0), 3)


def hits(reel: Path, shots, cta_start=None, cta_hit=None):
    """[(t, name, volume)] for the story: defaults on the natural hits, then render.json's sfx_cues."""
    spec = json.loads((reel / "render.json").read_text(encoding="utf-8")) if (reel / "render.json").exists() else {}
    words = json.loads((reel / "vo.words.json").read_text(encoding="utf-8"))["words"]
    out = []
    if spec.get("sfx", True) is not False:
        for prev, cur in zip(shots, shots[1:]):
            if prev[2] != cur[2]:
                out.append((cur[0], DEFAULTS["whip"]))
        if cta_start is not None:
            out.append((cta_start, DEFAULTS["cta"]))
        if cta_hit is not None:
            out.append((cta_hit, DEFAULTS["keyword"]))
    for c in spec.get("sfx_cues", []):
        t, name = cue_time(c, words), c.get("sfx", "pop")
        out = [h for h in out if abs(h[0] - t) > 0.15]            # a listed cue replaces a default at that moment
        if name != "none":
            if name not in SOUNDS:
                raise SystemExit(f"sfx cue {c}: unknown sound {name!r} (have: {', '.join(SOUNDS)})")
            out.append((t, name))
    gain, res, last = float(spec.get("sfx_volume", 1)), [], -1.0
    for t, name in sorted(out):
        if t - last >= 0.08 and t >= 0:
            res.append((round(t, 3), name, round(SOUNDS[name]["volume"] * gain, 3)))
            last = t
    return res


def mux(reel: Path, shots, cta_start=None, cta_hit=None, silent=None, out=None):
    """silent.mp4 + vo.mp3 + the hits -> out.mp4 (AAC 192k, the voice at full level, effects under it)."""
    silent, out = silent or reel / "silent.mp4", out or reel / "out.mp4"
    hs = hits(reel, shots, cta_start, cta_hit)
    args = ["ffmpeg", "-v", "error", "-y", "-i", str(silent), "-i", str(reel / "vo.mp3")]
    fc = ["[1:a]apad,aformat=channel_layouts=stereo,volume=1.0[vo]"]
    for i, (t, name, vol) in enumerate(hs):
        args += ["-i", str(SFX_DIR / SOUNDS[name]["file"])]
        ms = int(t * 1000)
        fc.append(f"[{i + 2}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[s{i}]")
    mix = "[vo]" + "".join(f"[s{i}]" for i in range(len(hs)))
    fc.append(f"{mix}amix=inputs={len(hs) + 1}:duration=first:normalize=0[a]" if hs else "[vo]anull[a]")
    subprocess.run(args + ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)], check=True)
    print(f"muxed {out.name} with {len(hs)} sfx")
    return hs


if __name__ == "__main__":                       # list a story's hits: python -P toon/sfx.py reels/<id>
    import importlib
    reel = Path(sys.argv[1]).resolve()
    scene = json.loads((reel / "render.json").read_text(encoding="utf-8"))["scene"]
    sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "scenes")]
    m = importlib.import_module(scene)
    for h in hits(reel, [(s[0], s[1], s[5]) for s in m.shots(None)], m.CTA_START, m.CTA_HIT):
        print(*h)
