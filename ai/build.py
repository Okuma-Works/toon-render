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

Scene types (kit/scenes/<type>.html): pile, night, call, clock, stack, zero, cta. Each scene's comment says its cues.

Sound effects (kit/sfx/, CC0, see CREDITS.md): click, tick, pop, drop, whoosh, swoosh, thud, ding. Each one plays as
an <audio> clip at its cue time, quietly under the voice. The natural hits get one by default (SFX_DEFAULTS below: a
pile or stack item landing, a stamp, the tap and pick-up of the call, a message arriving, the clock marks, the $0
plate, the CTA keyword). Any cue (scene cues, an item's or the punch's "cue", "sweep") may carry "sfx": a name to
change it, or "none" to silence it, e.g. {"line": 3, "word": "talk", "sfx": "click"}. "sfx": false on a scene turns
its defaults off (named cue sfx still play); at the top level it turns every default off. "sfx_volume" (top level,
default 1) scales them all. Two hits closer than 0.08 s play once.

hf/cues.json lists every scene start and cue time (the relay's pace gate counts them as events).

Captions sit just under the stage floor (top y 1236, kept above the y 1330 limit). That is below HyperFrames' common
9:16 safe line (y 1248) but clear of the Reels caption and handle, so each group carries data-layout-allow-safe-zone
and `hyperframes check --strict --safe-zone reels` judges everything else.
"""
import html, json, pathlib, re, shutil, sys

KIT = pathlib.Path(__file__).resolve().parent / "kit"
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
MAX_WORDS = 4
ARTICLES = {"a", "an", "the", "our", "your", "my", "his", "her", "their", "to", "of"}
CAPTION_TOP = 1236                                   # caption band just under the stage floor (y ~1160): marked as meant
SFX = {                                              # name: (file in kit/sfx, seconds, volume under the voice)
    "click": ("click.ogg", 0.01, 0.30), "tick": ("tick.ogg", 0.05, 0.25), "pop": ("pop.ogg", 0.18, 0.22),
    "drop": ("drop.ogg", 0.19, 0.28), "whoosh": ("whoosh.ogg", 0.60, 0.45), "swoosh": ("swoosh.ogg", 0.30, 0.40),
    "thud": ("thud.ogg", 0.54, 0.25), "ding": ("ding.ogg", 1.48, 0.28),
}
SFX_DEFAULTS = {                                     # scene type -> cue name -> sfx; "item:<kind>" for items
    "pile": {"item:doc": "drop", "item:invoice": "drop", "item:note": "drop", "item:site": "drop",
             "item:phone": "pop", "item:stamp": "thud", "punch": "whoosh", "sweep": "whoosh"},
    "call": {"tap": "click", "pick": "pop"},
    "night": {"ping": "ding", "tomorrow": "swoosh"},
    "clock": {"plan": "drop", "h24": "tick", "h48": "tick", "work": "pop"},
    "stack": {"item": "drop"},
    "zero": {"nothing": "thud", "until": "swoosh"},
    "cta": {"hit": "thud"},
}
clean = lambda w: re.sub(r"[^\w'-]", "", w).lower()


class Words:
    def __init__(self, data):
        self.words = data["words"]
        self.duration = data.get("duration") or self.words[-1]["e"]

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


def captions_html(words, accent, until, top=CAPTION_TOP):
    words = [w for w in words if w["s"] < until]
    gs = caption_groups(words)
    clips, tw = [], []
    for gi, g in enumerate(gs):
        start = max(0.0, g[0]["s"] - 0.06)
        nxt = gs[gi + 1][0]["s"] - 0.06 if gi + 1 < len(gs) else until
        end = min(nxt, g[-1]["e"] + 0.9, until)
        used, spans = False, []
        for wi, w in enumerate(g):
            cls = ""
            if clean(w["w"]) in accent and not used and len(g) > 1:
                cls, used = " acc", True
            spans.append(f'<span id="cap-{gi}-{wi}" class="w{cls}">{html.escape(w["w"].replace(chr(34), ""))}</span>')
            tw.append(f'tl.set("#cap-{gi}-{wi}", {{ opacity: 1 }}, 0);' if w["s"] < 0.05 else
                      f'tl.to("#cap-{gi}-{wi}", {{ opacity: 1, duration: 0.08, ease: "none" }}, {w["s"]:.3f});')
        # each group is shown and hidden by the timeline, not a timed clip of its own (a file with 20+ timed
        # elements fails `check --strict` with timeline_track_too_dense)
        clips.append(f'    <div id="cap-{gi}" class="grp" data-layout-allow-safe-zone><div class="inner" id="cap-in-{gi}">{" ".join(spans)}</div></div>')
        tw.append(f'tl.set("#cap-{gi}", {{ visibility: "visible" }}, {start:.3f});')
        tw.append(f'tl.set("#cap-{gi}", {{ visibility: "hidden" }}, {end:.3f});')
        if start > 0.05:
            tw.append(f'tl.fromTo("#cap-in-{gi}", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.15, ease: "power4.out" }}, {start:.3f});')
        tw.append(f'tl.to("#cap-in-{gi}", {{ opacity: 0, duration: 0.08, ease: "power2.in" }}, {end - 0.08:.3f});')
    body = "\n".join(clips)
    script = "\n    ".join(tw)
    return f"""<template>
  <style>
    @font-face {{ font-family: "Host Grotesk"; src: url("assets/fonts/host-grotesk.woff2") format("woff2"); font-weight: 400 700; }}
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    .grp {{ position: absolute; left: 60px; width: 960px; top: {top}px; text-align: center; overflow: visible; visibility: hidden; }}
    .inner {{ font-family: "Host Grotesk", sans-serif; font-weight: 500; font-size: 66px; line-height: 1.12; letter-spacing: -0.04em; color: #F1EFEA; }}
    .w {{ opacity: 0.38; }}
    .w.acc {{ color: #7C90FF; }}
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


def cta_html(text):
    head = text.get("head", "Comment")
    letters = "".join(f"<span>{html.escape(ch)}</span>" for ch in head)
    sub = text.get("sub", ["We'll make the first version", "of your homepage. Free, in 48 hours."])
    subs = "".join(f'\n    <div class="cta-sub" id="cta-sub{i + 1}">{html.escape(s)}</div>' for i, s in enumerate(sub[:2]))
    return (f'<div id="cta-head">{letters}</div>\n    <div id="cta-kw-wrap"><div id="cta-kw">{html.escape(text.get("keyword", "FIRST"))}'
            f'<div id="cta-sweep"></div></div></div>{subs}')


def main():
    reel = pathlib.Path(sys.argv[1]).resolve()
    spec = json.loads((reel / "render.json").read_text(encoding="utf-8"))
    W = Words(json.loads((reel / "vo.words.json").read_text(encoding="utf-8")))
    scenes = spec["scenes"]
    starts = [0.0] + [W.cue(s["start"]) for s in scenes[1:]]
    total = round(W.duration + spec.get("hold", 3.3), 2)
    out = reel / "hf"
    if out.exists():
        shutil.rmtree(out)
    (out / "compositions").mkdir(parents=True)
    (out / "assets" / "fonts").mkdir(parents=True)
    shutil.copy(KIT / "ink.js", out / "assets" / "ink.js")
    shutil.copy(KIT / "fonts" / "host-grotesk.woff2", out / "assets" / "fonts" / "host-grotesk.woff2")
    shutil.copy(reel / "vo.mp3", out / "assets" / "vo.mp3")

    hits, cue_times, sfx_on = [], list(starts), spec.get("sfx", True) is not False

    def hit(c, default, scene_on):
        """Queue the cue's sound: its own "sfx", else the scene default (when defaults are on)."""
        if c is None:
            return
        cue_times.append(W.cue(c))
        name = c.get("sfx") if isinstance(c, dict) and "sfx" in c else (default if scene_on else None)
        if not name or name == "none":
            return
        if name not in SFX:
            sys.exit(f"cue {c}: unknown sfx {name!r} (have: {', '.join(SFX)})")
        hits.append((W.cue(c), name))

    hosts, seen, cta_start = [], {}, None
    for i, s in enumerate(scenes):
        typ = s["type"]
        seen[typ] = seen.get(typ, 0) + 1
        sid = typ if seen[typ] == 1 else f"{typ}{seen[typ]}"
        t0 = starts[i]
        t1 = starts[i + 1] if i + 1 < len(scenes) else total
        loc = lambda c: None if c is None else round(W.cue(c) - t0, 3)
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
        if typ == "cta":
            tpl = tpl.replace("__CTA_HTML__", cta_html(s.get("text", {})))
            cta_start = t0
        page = tpl.replace("__PROPS__", json.dumps(props, ensure_ascii=False)).replace("__ID__", sid)
        (out / "compositions" / f"{sid}.html").write_text(page, encoding="utf-8")
        hosts.append(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" class="clip"\n'
                     f'        data-start="{t0}" data-duration="{round(t1 - t0, 3)}" data-track-index="1" data-track-kind="graphics" '
                     f'data-width="1080" data-height="1920" style="z-index:1"></div>')
        print(f"  {sid:8} {t0:6.2f} - {t1:6.2f}")

    until = cta_start if cta_start is not None else total
    cap, n = captions_html(W.words, {a.lower() for a in spec.get("accent", [])}, until)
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
    sfx_block = "".join("\n" + h for h in sfx_html)
    hosts_html = "\n".join(hosts)
    (out / "index.html").write_text(f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="{GSAP}"></script>
    <script src="assets/ink.js"></script>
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
      <audio id="vo" class="clip" src="assets/vo.mp3" data-start="0" data-track-index="5" data-volume="1"></audio>{sfx_block}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""", encoding="utf-8")
    (out / "cues.json").write_text(json.dumps(sorted({round(x, 3) for x in cue_times})), encoding="utf-8")  # pace gate
    (out / "hyperframes.json").write_text(json.dumps({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}}, indent=2), encoding="utf-8")
    print(f"{reel.name}: {len(scenes)} scenes, {n} caption groups, {len(sfx_html)} sfx, {total} s -> {out}")


main()
