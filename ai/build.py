"""Build an AI reel's HyperFrames project from its render.json and its voice-over word timings.

    python -P ai/build.py reels/<id>          -> reels/<id>/hf/ (index.html, compositions/, assets/)

Inputs in reels/<id>/: render.json, vo.mp3, vo.words.json (from content/tools/vo_lines.py).

render.json:
{
  "format": "ai",
  "accent": ["proposal", "invoice", ...],          caption words tinted #7C90FF (one per caption group at most)
  "hold": 3.3,                                     seconds the CTA card holds after the last word
  "scenes": [                                      in order; each starts on its "start" cue (the first at 0)
    {"type": "pile", "start": {"line": 0},
     "items": [{"kind": "doc", "title": "PROPOSAL", "tab": "14 pages", "cue": {"line": 0, "word": "proposal"}}, ...],
     "punch": {"cue": {"line": 2, "word": "first"}, "tag": "First version"}},
    {"type": "call", "start": {"line": 3}, "cues": {"tap": {"line": 3, "word": "talk"}, "pick": {...}}, "text": {...}},
    ...
    {"type": "cta", "start": {"line": 9}, "cues": {"hit": {"line": 9, "word": "first"}},
     "text": {"keyword": "FIRST", "head": "Comment", "sub": ["We'll make the first version", "of your homepage. Free, in 48 hours."]}}
  ]
}
A cue is {"line": i} (the line's first word), {"line": i, "word": "w"} (the first word in line i that starts with
"w", "n": 2 for the second), {"line": i, "end": true} (the line's last word ends); "offset" adds seconds.

Scene types (kit/scenes/<type>.html): pile, night, call, clock, stack, zero, type, look, turn, pixel, page, drop, clip, painted,
lock, bars, cta. Each scene's comment says its cues.

The hook and the chapters (overlays laid over the scenes; content/lab/HOOKS.md says why):
  "hook": {"card": ["CLOSED AT 10 PM"],            the words a muted viewer reads on frame 0 (1-2 short lines)
           "swap": ["ORDER TAKEN"], "swap_on": cue,  optional: on that word the card is struck and flips to these
           "until": cue,                             when the card leaves (default: the end of line 0 + 0.3 s, and
                                                     at least 1 s after the swap; kept between 1.5 and 4.8 s)
           "place": "top" | "middle" | "low",        where the card sits (default top: plan the first scene around it)
           "push": 1.08,                             the first scene's camera push while the hook runs (1 = none)
           "sfx": "whoosh"}                          a hit on frame 0 ("none" for silence); the swap gets "thud"
  "chapters": [{"n": 1, "label": "A SITE THAT TAKES THE ORDER", "from": cue, "to": cue}, ...]
                                                   a numbered chip pinned at the top from one cue to the next; each
                                                   lands with a "pop". "to" defaults to the next chapter's "from".
  "caption_style": "pill"                          bigger, bolder captions; the word being said sits on an accent
                                                   pill. Leave it out for the earlier look (light grey, one tint).

Sound effects (kit/sfx/, CC0, see CREDITS.md): click, tick, pop, drop, whoosh, swoosh, thud, ding. Each one plays as
an <audio> clip at its cue time, about 12 LU under the voice (volumes in kit/sfx/sfx.json). The natural hits get one by default (SFX_DEFAULTS below: a
pile or stack item landing, a stamp, the tap and pick-up of the call, a message arriving, the clock marks, the $0
plate, the CTA keyword). Any cue (scene cues, an item's or the punch's "cue", "sweep") may carry "sfx": a name to
change it, or "none" to silence it, e.g. {"line": 3, "word": "talk", "sfx": "click"}. "sfx": false on a scene turns
its defaults off (named cue sfx still play); at the top level it turns every default off. "sfx_volume" (top level,
default 1) scales them all. Two hits closer than 0.08 s play once.

hf/cues.json lists every scene start and cue time (the relay's pace gate counts them as events).

Music and the beat (music/beats.py; every bed's beat grid is in music/beats.json). The reel's bed is the one
music/mix.py would pick for its id, or "bed": "ai/<file>.mp3" (a file in music/library.json).
- Always: the bed starts up to one beat into its file, where the most scene starts and cues fall on a beat. Nothing
  on screen moves. The choice goes to hf/music.json, which mix.py follows.
- "beat": "grid": a scene start within 0.12 s of a beat moves onto it, and a cue within 0.12 s of a beat or the
  half-beat between two moves onto that (never to before its own scene starts). The captions stay on the spoken words.
- "transition": "iris" | "pixel-dissolve" | "diamond-wipe" | "blinds" lays a pixel-art screen transition over every
  cut but the one into the comment card (kit/overlays/wipe.html, pixelfx): closed exactly on the cut, 0.9 s in all.
  Leave it out for hard cuts, which is what every reel had before.
- "format": "beat" (music-led, no voice): there is no vo.mp3. reels/<id>/beat.json is the script, and
  `python -P music/beats.py words reels/<id>` writes vo.words.json with every word on a beat of the bed, so each cut
  and cue is on the grid by construction. The bed plays at full level. Use the `type` scene for lines that stand as
  type alone; the captions skip those lines and carry the others. "captions": false turns the captions off.

Captions sit just under the stage floor (top y 1236, kept above the y 1330 limit). That is below HyperFrames' common
9:16 safe line (y 1248) but clear of the Reels caption and handle, so each group carries data-layout-allow-safe-zone
and `hyperframes check --strict --safe-zone reels` judges everything else.
"""
import html, json, pathlib, re, shutil, sys

KIT = pathlib.Path(__file__).resolve().parent / "kit"
sys.path.insert(0, str(KIT.parent.parent / "music"))     # run with -P: name the folder that holds beats.py
import beats as B                                    # noqa: E402
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
MAX_WORDS = 4
ARTICLES = {"a", "an", "the", "our", "your", "my", "his", "her", "their", "to", "of"}
CAPTION_TOP = 1236                                   # caption band just under the stage floor (y ~1160): marked as meant
SFX = {n: (s["file"], s["seconds"], s["volume"])           # name: (file, seconds, volume ~12 LU under the voice)
       for n, s in json.loads((KIT / "sfx" / "sfx.json").read_text(encoding="utf-8"))["sounds"].items()}
SFX_DEFAULTS = {                                     # scene type -> cue name -> sfx; "item:<kind>" for items
    "pile": {"item:doc": "drop", "item:invoice": "drop", "item:note": "drop", "item:site": "drop",
             "item:phone": "pop", "item:stamp": "thud", "punch": "whoosh", "sweep": "whoosh"},
    "call": {"tap": "click", "pick": "pop"},
    "night": {"ping": "ding", "tomorrow": "swoosh"},
    "clock": {"plan": "drop", "h24": "tick", "h48": "tick", "work": "pop"},
    "stack": {"item": "drop"},
    "zero": {"nothing": "thud", "until": "swoosh"},
    "cta": {"hit": "thud"},
    "look": {"in": "pop"},
    "turn": {"turn": "whoosh", "show": "pop"},
    "pixel": {"hit": "thud", "pickup": "ding", "clear": "whoosh"},
    "page": {"item": "swoosh"},
    "drop": {"item": "drop", "sweep": "thud"},
    "clip": {"label": "pop"},
    "painted": {"ping": "ding", "morning": "swoosh", "reply": "pop"},
    "lock": {"ping": "ding", "tag": "pop"},
    "bars": {"send": "whoosh", "rise": "pop"},
}
WIPES, WIPE_S = ("iris", "pixel-dissolve", "diamond-wipe", "blinds"), 0.9      # "transition" values; seconds a transition lasts
clean = lambda w: re.sub(r"[^\w'-]", "", w).lower()


class Words:
    def __init__(self, data):
        self.words = data["words"]
        self.duration = data.get("duration") or self.words[-1]["e"]
        self.beat = data.get("beat") or {}           # set by music/beats.py words: a music-led script

    def cue(self, c):
        if c is None:
            return None
        if isinstance(c, (int, float)):
            return float(c)
        line = [w for w in self.words if w["line"] == c["line"]]
        if not line:
            sys.exit(f"cue {c}: no line {c['line']} in the voice-over")
        if c.get("end"):
            t = line[-1]["e"]
        elif "word" in c:
            hits = [w for w in line if clean(w["w"]).startswith(c["word"].lower())]
            n = c.get("n", 1)
            if len(hits) < n:
                sys.exit(f"cue {c}: word not found in line {c['line']}: {' '.join(w['w'] for w in line)}")
            t = hits[n - 1]["s"]
        else:
            t = line[0]["s"]
        return round(t + c.get("offset", 0), 3)


# ---- captions (one host, groups of 2-4 words, each word lights on its start) --------------------------------------
def caption_groups(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if (not nxt or re.search(r"[.,!?;:]\W*$", w["w"]) or (nxt["s"] - w["e"]) >= 0.15
                or nxt["line"] != w["line"] or len(cur) >= MAX_WORDS):
            out.append(cur)
            cur = []
    for i in range(len(out) - 1):
        while len(out[i]) > 1 and clean(out[i][-1]["w"]) in ARTICLES and out[i + 1][0]["line"] == out[i][-1]["line"]:
            out[i + 1].insert(0, out[i].pop())
    merged, carry = [], []
    for g in out:
        g = carry + g
        carry = []
        if len(g) == 1 and not re.search(r"[.,!?;:]\W*$", g[0]["w"]):
            carry = g
            continue
        if len(g) == 1 and merged and merged[-1][-1]["line"] == g[0]["line"] and len(merged[-1]) <= MAX_WORDS \
                and not re.search(r"[.,!?;:]\W*$", merged[-1][-1]["w"]):
            merged[-1] += g
            continue
        merged.append(g)
    if carry:
        merged.append(carry)
    return merged


def captions_html(words, accent, until, top=CAPTION_TOP, stops=(), pill=False):
    """stops: times where a scene that draws its own words begins; a caption never hangs over into one.
    pill: the word being said sits on an accent pill and every said word stays bright (render.json caption_style)."""
    words = [w for w in words if w["s"] < until]
    gs = caption_groups(words)
    clips, tw = [], []
    for gi, g in enumerate(gs):
        start = max(0.0, g[0]["s"] - 0.06)
        nxt = gs[gi + 1][0]["s"] - 0.06 if gi + 1 < len(gs) else until
        end = min([nxt, g[-1]["e"] + 0.9, until] + [t for t in stops if t > start])
        used, spans = False, []
        for wi, w in enumerate(g):
            cls = ""
            if clean(w["w"]) in accent and not used and len(g) > 1:
                cls, used = " acc", True
            spans.append(f'<span id="cap-{gi}-{wi}" class="w{cls}">{html.escape(w["w"].replace(chr(34), ""))}</span>')
            tw.append(f'tl.set("#cap-{gi}-{wi}", {{ opacity: 1 }}, 0);' if w["s"] < 0.05 else
                      f'tl.to("#cap-{gi}-{wi}", {{ opacity: 1, duration: 0.08, ease: "none" }}, {w["s"]:.3f});')
            if pill:                                     # the pill sits on the word until the next word starts
                off = g[wi + 1]["s"] if wi + 1 < len(g) else min(w["e"] + 0.25, nxt)
                tw[-1] += (f' tl.set("#cap-{gi}-{wi}", {{ backgroundColor: "#3B5BFF" }}, {max(0.0, w["s"]):.3f});'   # one line a word:
                           f' tl.set("#cap-{gi}-{wi}", {{ backgroundColor: "rgba(59,91,255,0)" }}, {max(w["s"] + 0.05, off):.3f});')  # the file stays short
        # each group is shown and hidden by the timeline, not a timed clip of its own (a file with 20+ timed
        # elements fails `check --strict` with timeline_track_too_dense)
        clips.append(f'    <div id="cap-{gi}" class="grp" data-layout-allow-safe-zone><div class="inner" id="cap-in-{gi}">{" ".join(spans)}</div></div>')
        tw.append(f'tl.set("#cap-{gi}", {{ visibility: "visible" }}, {start:.3f});')
        tw.append(f'tl.set("#cap-{gi}", {{ visibility: "hidden" }}, {end:.3f});')
        if start > 0.05:
            tw.append(f'tl.fromTo("#cap-in-{gi}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.15, ease: "power4.out" }}, {start:.3f});')
        tw.append(f'tl.to("#cap-in-{gi}", {{ opacity: 0, duration: 0.08, ease: "power2.in" }}, {end - 0.08:.3f});')
    body = "\n".join(clips)
    rows = {}                                        # one script line per caption group: a long reel stays under the
    for x in tw:                                     # check's file-length limit
        rows.setdefault(re.search(r"#cap-(?:in-)?(\d+)", x).group(1), []).append(x)
    script = "\n    ".join(" ".join(r) for r in rows.values())
    return f"""<template>
  <style>
    @font-face {{ font-family: "Host Grotesk"; src: url("assets/fonts/host-grotesk.woff2") format("woff2"); font-weight: 400 700; }}
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    .grp {{ position: absolute; left: 60px; width: 960px; top: {top}px; text-align: center; overflow: visible; visibility: hidden; }}
    .inner {{ font-family: "Host Grotesk", sans-serif; font-weight: 500; font-size: 66px; line-height: 1.12; letter-spacing: -0.04em; color: #F1EFEA; }}
    .w {{ opacity: 0.38; }}
    .w.acc {{ color: #7C90FF; }}{PILL_CSS if pill else ""}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {script}
    window.__timelines["captions"] = tl;
  </script>
</template>
""", len(gs)


PILL_CSS = """
    .inner { font-weight: 700; font-size: 74px; line-height: 1.22; text-shadow: 0 4px 18px rgba(11,12,15,0.85); }
    .w { opacity: 0.6; padding: 0 0.12em; border-radius: 0.22em; background-color: rgba(59,91,255,0);
         -webkit-box-decoration-break: clone; box-decoration-break: clone; }
    .w.acc { color: #F1EFEA; }"""


def cta_html(text):
    head = text.get("head", "Comment")
    letters = "".join(f"<span>{html.escape(ch)}</span>" for ch in head)
    sub = text.get("sub", ["We'll make the first version", "of your homepage. Free, in 48 hours."])
    subs = "".join(f'\n    <div class="cta-sub" id="cta-sub{i + 1}">{html.escape(s)}</div>' for i, s in enumerate(sub[:2]))
    return (f'<div id="cta-head">{letters}</div>\n    <div id="cta-kw-wrap"><div id="cta-kw" data-layout-allow-overflow>{html.escape(text.get("keyword", "FIRST"))}'
            f'<div id="cta-sweep"></div></div></div>{subs}')


def all_cues(scenes):
    """Every cue of every scene: the scene's own, its items', its punch and its sweep."""
    for s in scenes:
        yield from (s.get("cues") or {}).values()
        yield from (it.get("cue") for it in s.get("items", []))
        if s.get("punch"):
            yield s["punch"].get("cue")
        if s.get("sweep"):
            yield s["sweep"]


def music_plan(spec, rid, W, starts, total):
    """The bed this reel gets and where its cuts sit on the bed's beats.
    Returns (the plan mix.py follows, Ts, Tc): Ts maps a scene start's time to the time to use (itself, or the beat
    it snaps to), Tc the same for a cue (a beat or a half-beat)."""
    lead = spec.get("format") == "beat"
    bed = B.bed_named(spec["bed"]) if spec.get("bed") else B.pick("ai", rid)
    if bed is None:
        sys.exit(f"bed {spec['bed']!r} is not in music/library.json")
    grid = B.grids().get(bed["file"])
    snap = spec.get("beat") == "grid" and not lead
    plan = {"bed": bed["file"], "title": bed["title"], "offset": 0.0, "mode": "lead" if lead else "under",
            "beat": "grid" if (lead or snap) else "free"}
    same = lambda t: t
    if lead and (not grid or W.beat.get("bed") != bed["file"]):
        sys.exit(f"a music-led reel needs vo.words.json made from this bed: python -P music/beats.py words reels/{rid}")
    if not grid:
        return plan, same, same
    cues = [W.cue(c) for c in all_cues(spec["scenes"]) if c is not None]
    events, weights = list(starts[1:]) + cues, [3] * (len(starts) - 1) + [1] * len(cues)
    offset = W.beat["offset"] if lead else B.fit(grid, events, total, weights, B.SNAP if snap else B.TOL)["offset"]
    rb = B.reel_beats(grid, offset, total)
    half = B.halves(rb)
    Ts = (lambda t: B.snap(t, rb)) if snap else same
    Tc = (lambda t: B.snap(t, half)) if snap else same
    moved = [Ts(t) for t in starts[1:]] + [Tc(t) for t in cues]
    plan.update(offset=offset, bpm=grid["bpm"], events=len(events), on_beat=B.on_beat(moved, rb)[1],
                on_half=B.on_beat(moved, half)[1], starts_on_beat=B.on_beat(moved[:len(starts) - 1], rb)[1],
                before=B.on_beat(events, B.reel_beats(grid, 0.0, total))[1], of="scene starts and cues")
    return plan, Ts, Tc


def main():
    reel = pathlib.Path(sys.argv[1]).resolve()
    spec = json.loads((reel / "render.json").read_text(encoding="utf-8"))
    W = Words(json.loads((reel / "vo.words.json").read_text(encoding="utf-8")))
    scenes, lead = spec["scenes"], spec.get("format") == "beat"
    total = round(W.duration + spec.get("hold", 3.3), 2)
    raw = [0.0] + [W.cue(s["start"]) for s in scenes[1:]]
    plan, Ts, Tc = music_plan(spec, reel.name, W, raw, total)
    starts = [0.0] + [Ts(t) for t in raw[1:]]          # on the beat when the reel asks for the grid, else unchanged
    at = lambda c: Tc(W.cue(c))                         # a cue's time; set again for every scene below
    out = reel / "hf"
    if out.exists():
        # On Windows a HyperFrames check leaves a helper holding this folder for five minutes: its contents can go,
        # the folder itself cannot. Emptying it is all a rebuild needs.
        shutil.rmtree(out, ignore_errors=True)
    (out / "compositions").mkdir(parents=True, exist_ok=True)
    (out / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    shutil.copy(KIT / "ink.js", out / "assets" / "ink.js")
    shutil.copy(KIT / "fonts" / "host-grotesk.woff2", out / "assets" / "fonts" / "host-grotesk.woff2")
    # three.js (kit/vendor, MIT) travels only with a reel whose scenes draw in 3D: a scene file that says window.THREE
    three = any("window.THREE" in (KIT / "scenes" / f"{s['type']}.html").read_text(encoding="utf-8") for s in scenes)
    if three:
        (out / "assets" / "vendor").mkdir(parents=True, exist_ok=True)
        shutil.copy(KIT / "vendor" / "three.iife.min.js", out / "assets" / "vendor" / "three.iife.min.js")
    r3f = any("window.R3FDrop" in (KIT / "scenes" / f"{s['type']}.html").read_text(encoding="utf-8") for s in scenes)
    if r3f:                                            # the React physics bundle (kit/vendor) travels only with a reel that uses it
        (out / "assets" / "vendor").mkdir(parents=True, exist_ok=True)
        shutil.copy(KIT / "vendor" / "r3f-drop.iife.min.js", out / "assets" / "vendor" / "r3f-drop.iife.min.js")
    if any("assets/painted/" in (KIT / "scenes" / f"{s['type']}.html").read_text(encoding="utf-8") for s in scenes):
        # the painting engine (kit/painted) and the two libraries it runs on travel only with a reel that uses them
        (out / "assets" / "vendor").mkdir(parents=True, exist_ok=True)
        (out / "assets" / "painted").mkdir(parents=True, exist_ok=True)
        for f in ("p5.min.js", "p5.brush.js"):
            shutil.copy(KIT / "vendor" / f, out / "assets" / "vendor" / f)
        for f in sorted((KIT / "painted").iterdir()):
            shutil.copy(f, out / "assets" / "painted" / f.name)
    if (reel / "assets").is_dir():                     # a reel's own pictures (real screenshots for the page scene) travel with it
        (out / "assets" / "shots").mkdir(parents=True, exist_ok=True)
        for f in sorted((reel / "assets").iterdir()):
            if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".mp4"):
                shutil.copy(f, out / "assets" / "shots" / f.name)
    wipe = spec.get("transition") if spec.get("transition") in WIPES else None
    pixel = bool(wipe) or any("window.PixelFX" in (KIT / "scenes" / f"{s['type']}.html").read_text(encoding="utf-8") for s in scenes)
    if pixel:                                          # pixelfx (kit/vendor, MIT) travels only with a reel that draws in pixels
        (out / "assets" / "vendor").mkdir(parents=True, exist_ok=True)
        shutil.copy(KIT / "vendor" / "pixelfx.iife.min.js", out / "assets" / "vendor" / "pixelfx.iife.min.js")
    looks = any(s.get("type") == "look" for s in scenes)   # the look library and its two faces travel only with a reel that uses them
    if looks:
        shutil.copy(KIT / "looks.js", out / "assets" / "looks.js")
        for f in ("ibm-plex-mono-medium.ttf", "caveat.ttf"):
            shutil.copy(KIT / "fonts" / f, out / "assets" / "fonts" / f)
    if not lead:
        shutil.copy(reel / "vo.mp3", out / "assets" / "vo.mp3")

    hits, cue_times, sfx_on = [], list(starts), spec.get("sfx", True) is not False

    def hit(c, default, scene_on):
        """Queue the cue's sound: its own "sfx", else the scene default (when defaults are on)."""
        if c is None:
            return
        cue_times.append(at(c))
        name = c.get("sfx") if isinstance(c, dict) and "sfx" in c else (default if scene_on else None)
        if not name or name == "none":
            return
        if name not in SFX:
            sys.exit(f"cue {c}: unknown sfx {name!r} (have: {', '.join(SFX)})")
        hits.append((at(c), name))

    hosts, seen, cta_start, typed = [], {}, None, []
    for i, s in enumerate(scenes):
        typ = s["type"]
        seen[typ] = seen.get(typ, 0) + 1
        sid = typ if seen[typ] == 1 else f"{typ}{seen[typ]}"
        t0 = starts[i]
        t1 = starts[i + 1] if i + 1 < len(scenes) else total
        # a cue that belongs to this scene never moves to before the scene's own (moved) start
        at = lambda c, t0=t0, r0=raw[i]: max(Tc(W.cue(c)), t0) if W.cue(c) >= r0 and Tc(W.cue(c)) != W.cue(c) else Tc(W.cue(c))
        loc = lambda c: None if c is None else round(at(c) - t0, 3)
        props = {"dur": round(t1 - t0, 3), "cues": {k: loc(v) for k, v in s.get("cues", {}).items()},
                 "text": s.get("text", {}), "prev": scenes[i - 1]["type"] if i else None,
                 "next": scenes[i + 1]["type"] if i + 1 < len(scenes) else None,
                 "prev_punch": bool(i and scenes[i - 1].get("punch"))}
        if "items" in s:
            props["items"] = [{**{k: v for k, v in it.items() if k != "cue"}, "at": loc(it["cue"])} for it in s["items"]]
        if s.get("punch"):
            props["punch"] = {**{k: v for k, v in s["punch"].items() if k != "cue"}, "at": loc(s["punch"]["cue"])}
        if s.get("sweep"):
            props["sweep"] = loc(s["sweep"])
        dflt, on = SFX_DEFAULTS.get(typ, {}), sfx_on and s.get("sfx", True) is not False
        for k, v in s.get("cues", {}).items():
            hit(v, dflt.get(k), on)
        for it in s.get("items", []):
            hit(it.get("cue"), dflt.get(f"item:{it.get('kind')}", dflt.get("item")), on)
        if s.get("punch"):
            hit(s["punch"].get("cue"), dflt.get("punch"), on)
        if s.get("sweep"):
            hit(s["sweep"], dflt.get("sweep"), on)
        tpl = (KIT / "scenes" / f"{typ}.html").read_text(encoding="utf-8")
        if "P.words" in tpl:                         # a scene that draws the words itself gets them, in its own time
            props["words"] = [{"w": w["w"].replace(chr(34), ""), "at": round(max(0.0, w["s"] - t0), 3), "line": w["line"]}
                              for w in W.words if t0 <= w["s"] < t1]
            props["accent"] = spec.get("accent", [])
            typed.append((t0, t1))
            cue_times.extend(round(w["s"], 3) for w in W.words if t0 <= w["s"] < t1)   # each landing is an event (pace gate)
        if "P.t0" in tpl:                            # a scene that listens to the film's own clock needs to know when it starts
            props["t0"] = round(t0, 3)
        if "__CLIP__" in tpl:                         # a rendered clip: its file and length are written into the page, as HyperFrames needs
            clip = re.sub(r"[^\w.-]", "", str(s.get("text", {}).get("clip", "")))
            if not (reel / "assets" / clip).is_file():
                sys.exit(f"scene {sid}: clip {clip!r} is not in reels/{reel.name}/assets/")
            tpl = tpl.replace("__CLIP_DUR__", str(round(t1 - t0, 3))).replace("__CLIP__", clip)
        if typ == "cta":
            tpl = tpl.replace("__CTA_HTML__", cta_html(s.get("text", {})))
            cta_start = t0
        page = tpl.replace("__PROPS__", json.dumps(props, ensure_ascii=False)).replace("__ID__", sid)
        (out / "compositions" / f"{sid}.html").write_text(page, encoding="utf-8")
        hosts.append(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" class="clip"\n'
                     f'        data-start="{t0}" data-duration="{round(t1 - t0, 3)}" data-track-index="1" data-track-kind="graphics" '
                     f'data-width="1080" data-height="1920" style="z-index:1"></div>')
        print(f"  {sid:8} {t0:6.2f} - {t1:6.2f}")

    if wipe:                                           # one transition over each cut, closed on the cut itself
        tpl = (KIT / "overlays" / "wipe.html").read_text(encoding="utf-8")
        for n, cut in enumerate(t for i, t in enumerate(starts) if i and scenes[i]["type"] != "cta"):
            wid, t0w = f"wipe{n + 1}", round(max(0.0, cut - WIPE_S / 2), 3)
            (out / "compositions" / f"{wid}.html").write_text(
                tpl.replace("__PROPS__", json.dumps({"dur": WIPE_S, "kind": wipe, "seed": n + 1})).replace("__ID__", wid), encoding="utf-8")
            hosts.append(f'      <div id="{wid}" data-composition-id="{wid}" data-composition-src="compositions/{wid}.html" class="clip"\n'
                         f'        data-start="{t0w}" data-duration="{WIPE_S}" data-track-index="3" data-track-kind="graphics" '
                         f'data-width="1080" data-height="1920" style="z-index:4"></div>')
    main_tweens = []
    hk = spec.get("hook")
    if hk and hk.get("card"):                          # the hook card over the first seconds (kit/overlays/hook.html)
        line0 = [w for w in W.words if w["line"] == 0]
        end = W.cue(hk["until"]) if hk.get("until") else (line0[-1]["e"] + 0.3 if line0 else 2.5)
        swap_at = round(W.cue(hk["swap_on"]), 3) if hk.get("swap") and hk.get("swap_on") else None
        if swap_at is not None:                        # the new words stay up long enough to be read
            end = max(end, swap_at + 1.0)
        hdur = round(min(4.8, max(1.5, end), starts[1] if len(starts) > 1 else total), 3)
        tpl = (KIT / "overlays" / "hook.html").read_text(encoding="utf-8")
        hp = {"dur": hdur, "lines": hk["card"], "swap": hk.get("swap"), "swap_at": swap_at, "place": hk.get("place", "top")}
        (out / "compositions" / "hook.html").write_text(tpl.replace("__PROPS__", json.dumps(hp, ensure_ascii=False)).replace("__ID__", "hook"), encoding="utf-8")
        hosts.append(f'      <div id="hook" data-composition-id="hook" data-composition-src="compositions/hook.html" class="clip"\n'
                     f'        data-start="0" data-duration="{hdur}" data-track-index="21" data-track-kind="graphics" '
                     f'data-width="1080" data-height="1920" style="z-index:4"></div>')
        if hk.get("sfx", "whoosh") != "none":
            if hk.get("sfx", "whoosh") not in SFX:
                sys.exit(f"hook: unknown sfx {hk.get('sfx')!r} (have: {', '.join(SFX)})")
            hits.append((0.0, hk.get("sfx", "whoosh")))
        if swap_at is not None:
            hits.append((swap_at + 0.14, "thud"))
            cue_times.append(swap_at)
        cue_times.append(0.0)
        push = float(hk.get("push", 1.08))
        first = hosts[0].split('id="', 1)[1].split('"', 1)[0]
        if push != 1:                                   # the first scene's camera pushes in while the hook is said
            main_tweens.append(f'window.__timelines["main"].fromTo("#{first}", {{ scale: 1 }}, {{ scale: {push}, duration: {hdur}, '
                               f'ease: "sine.inOut", transformOrigin: "50% 45%" }}, 0);')
    chapters = spec.get("chapters") or []
    for ci, ch in enumerate(chapters):                 # numbered chips pinned at the top (kit/overlays/chip.html)
        c0 = W.cue(ch["from"])
        c1 = W.cue(ch["to"]) if ch.get("to") else (W.cue(chapters[ci + 1]["from"]) if ci + 1 < len(chapters) else (cta_start or total))
        cdur, cid = round(max(0.5, c1 - c0), 3), f"chip{ci + 1}"
        tpl = (KIT / "overlays" / "chip.html").read_text(encoding="utf-8")
        cp = {"dur": cdur, "n": ch.get("n", ci + 1), "label": ch.get("label", "")}
        (out / "compositions" / f"{cid}.html").write_text(tpl.replace("__PROPS__", json.dumps(cp, ensure_ascii=False)).replace("__ID__", cid), encoding="utf-8")
        hosts.append(f'      <div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" class="clip"\n'
                     f'        data-start="{round(c0, 3)}" data-duration="{cdur}" data-track-index="22" data-track-kind="graphics" '
                     f'data-width="1080" data-height="1920" style="z-index:4"></div>')
        hits.append((round(c0, 3), ch.get("sfx", "pop")))
        cue_times.append(round(c0, 3))
    until = cta_start if cta_start is not None else total
    spoken = [w for w in W.words if not any(a <= w["s"] < b for a, b in typed)] if spec.get("captions", True) else []
    cap, n = captions_html(spoken, {a.lower() for a in spec.get("accent", [])}, until, stops=[a for a, _ in typed],
                           pill=spec.get("caption_style") == "pill")
    (out / "compositions" / "captions.html").write_text(cap, encoding="utf-8")
    hosts.append(f'      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" class="clip"\n'
                 f'        data-start="0" data-duration="{until}" data-track-index="2" data-track-kind="captions" data-width="1080" '
                 f'data-height="1920" style="z-index:5"></div>')
    sfx_html, lanes, last, gain = [], [], -1.0, float(spec.get("sfx_volume", 1))
    for t, name in sorted(hits):
        if t - last < 0.08 or t >= total:
            continue
        last = t
        f, d, vol = SFX[name]
        d = round(min(d, total - t), 3)
        lane = next((j for j, free in enumerate(lanes) if free <= t), len(lanes))   # lowest sfx lane free at t
        lanes[lane:lane + 1] = [t + d]
        (out / "assets" / "sfx").mkdir(exist_ok=True)
        shutil.copy(KIT / "sfx" / f, out / "assets" / "sfx" / f)
        sfx_html.append(f'      <audio id="sfx-{len(sfx_html)}" class="clip" src="assets/sfx/{f}" data-start="{t:.3f}" '
                        f'data-duration="{d}" data-track-index="{6 + lane}" data-volume="{round(vol * gain, 3)}"></audio>')
    vo_tag = [] if lead else ['      <audio id="vo" class="clip" src="assets/vo.mp3" data-start="0" data-track-index="5" data-volume="1"></audio>']
    audio_block = "\n".join(vo_tag + sfx_html)
    hosts_html = "\n".join(hosts)
    looks_tag = (('\n    <script src="assets/looks.js"></script>' if looks else "") + ('\n    <script src="assets/vendor/three.iife.min.js"></script>' if three else "")
                 + ('\n    <script src="assets/vendor/pixelfx.iife.min.js"></script>' if pixel else "")
                 + ('\n    <script src="assets/vendor/r3f-drop.iife.min.js"></script>' if r3f else ""))
    (out / "index.html").write_text(f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="{GSAP}"></script>
    <script src="assets/ink.js"></script>{looks_tag}
    <style>
      @font-face {{ font-family: "Host Grotesk"; src: url("assets/fonts/host-grotesk.woff2") format("woff2"); font-weight: 400 700; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #0B0C0F; }}
      #root {{ position: relative; width: 1080px; height: 1920px; font-family: "Host Grotesk", sans-serif; }}
    </style>
  </head>
  <body>
    <!-- built by toon-render/ai/build.py from render.json; edit render.json or the kit, not this file -->
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
{hosts_html}
{audio_block}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
      {{MAIN_TWEENS}}
    </script>
  </body>
</html>
""".replace("{MAIN_TWEENS}", "\n      ".join(main_tweens)), encoding="utf-8")
    (out / "cues.json").write_text(json.dumps(sorted({round(x, 3) for x in cue_times})), encoding="utf-8")  # pace gate
    (out / "music.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")                           # mix.py follows it
    (out / "hyperframes.json").write_text(json.dumps({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}}, indent=2), encoding="utf-8")
    print(f"{reel.name}: {len(scenes)} scenes, {n} caption groups, {len(sfx_html)} sfx, {total} s -> {out}")
    if "events" in plan:
        print(f"  music: {plan['title']} from {plan['offset']:.2f} s, {plan['bpm']} bpm, {plan['mode']}, beat {plan['beat']}: "
              f"{round(plan['on_beat'] * 100)}% of {plan['events']} cuts on a beat, {round(plan['on_half'] * 100)}% on a beat "
              f"or half-beat, scene starts {round(plan['starts_on_beat'] * 100)}% (bed unshifted: {round(plan['before'] * 100)}%)")


main()
