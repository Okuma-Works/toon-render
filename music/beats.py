"""The beat grid of every music bed, and where a reel's cuts sit on it.

    python -P music/beats.py grid                 measure every bed in library.json -> music/beats.json (needs librosa)
    python -P music/beats.py check                beats.json covers library.json and reads as a grid (no librosa)
    python -P music/beats.py for <id> [dur]       the bed this reel gets, its tempo and its beat times
    python -P music/beats.py words reels/<id>     a music-led reel: beat.json -> vo.words.json, every word on a beat

Only `grid` needs librosa (pinned: librosa==1.0.1, ISC; licence in music/LICENSE-librosa.md). The grid is measured
once on the PC and committed, so the relay, the builders and the producers read plain JSON and install nothing.

beats.json: {"librosa": version, "beds": {file: {"bpm", "beats": [s, ...], "onsets": [s, ...], "steady"}}}
- beats: librosa.beat.beat_track on the 70 s bed, in seconds from the start of the file.
- onsets: librosa.onset.onset_detect (backtracked), the audible hits; a builder may land a small cue on one.
- steady: 1 - (spread of the gaps between beats / their median). 1.0 is a metronome; under 0.85 the tempo wanders
  (a live ragtime take) and the grid is only trusted a few seconds at a time.

How a reel uses it (ai/build.py, music/mix.py):
- under the voice ("under"): the cuts stay on the spoken words. fit() slides the bed by less than one beat so that as
  many scene starts and cues as possible fall on a beat; with "beat": "grid" in render.json, a scene start within
  SNAP of a beat moves onto it and a cue within SNAP of a beat or half-beat moves onto that (never further: the word
  it belongs to must still be the word being said).
- music-led ("lead"): there is no voice. words() puts every word of the on-screen script on a beat of the bed, so each
  cut and cue is on the grid by construction, and the bed plays at full level.
"""
import hashlib, json, pathlib, statistics, sys

ROOT = pathlib.Path(__file__).resolve().parent
TOL = 0.07        # a cut this close to a beat reads as on it (two frames at 30 fps)
SNAP = 0.12       # the furthest a cut may move to reach a beat when render.json says "beat": "grid"
STEP = 0.01       # fit() tries the bed's start in steps of this many seconds


def library():
    return json.loads((ROOT / "library.json").read_text(encoding="utf-8"))


def pick(kind, rid, lib=None):
    """The bed a reel gets: by kind (ai | toon) and reel number, so the same reel always gets the same track and
    consecutive reels rotate. (Moved here from mix.py unchanged, so the builders can ask before the render.)"""
    lib = lib or library()
    beds = lib["sets"].get(kind) or lib["sets"]["ai"]
    n = int(hashlib.sha1(rid.encode()).hexdigest(), 16)
    num = int((rid.split("-") + ["0", "0"])[1]) if rid.split("-")[1:2] and rid.split("-")[1].isdigit() else n
    return beds[(num + n % 3) % len(beds)]


def bed_named(file, lib=None):
    """The library entry for one bed file ("ai/motions.mp3"), or None."""
    lib = lib or library()
    return next((b for beds in lib["sets"].values() for b in beds if b["file"] == file), None)


def grids(path=None):
    try:
        return json.loads((path or ROOT / "beats.json").read_text(encoding="utf-8")).get("beds", {})
    except (OSError, ValueError):
        return {}


def steady(beats):
    gaps = [b - a for a, b in zip(beats, beats[1:])]
    if len(gaps) < 4:
        return 0.0
    return round(max(0.0, 1 - statistics.pstdev(gaps) / statistics.median(gaps)), 3)


def tempo(beats):
    """The bed's real tempo and phase, from a straight line through its beat times (t_i = t0 + i * T, least squares).
    The tracker's single tempo figure is quantised and can be a few per cent off; its beat times are good, so the
    line through all of them is the figure to trust. Returns (bpm, T, t0), or None for fewer than 8 beats.
    (The method is video-shotcraft's, references/music-beat-sync.md, Apache-2.0; written here in our own code.)"""
    n = len(beats)
    if n < 8:
        return None
    mi, mt = (n - 1) / 2, sum(beats) / n
    T = sum((i - mi) * (b - mt) for i, b in enumerate(beats)) / sum((i - mi) ** 2 for i in range(n))
    return round(60 / T, 2), T, mt - mi * T


def reel_beats(grid, offset, dur):
    """The bed's beats in the reel's own time, when the bed starts `offset` seconds into its file and loops."""
    length = grid.get("seconds", 70.0)
    out, k = [], 0
    while k * length - offset < dur:
        for b in grid["beats"]:
            t = b + k * length - offset
            if 0 <= t <= dur:
                out.append(round(t, 3))
        k += 1
    return out


def halves(beats):
    """The beats and the half-beat between each two: the grid a small cue may land on."""
    return sorted(set(beats) | {round((a + b) / 2, 3) for a, b in zip(beats, beats[1:])})


def nearest(t, beats):
    return min(beats, key=lambda b: abs(b - t)) if beats else None


def on_beat(events, beats, tol=TOL):
    """How many of the events sit within tol of a beat, and the share."""
    hits = sum(1 for e in events if beats and abs(nearest(e, beats) - e) <= tol)
    return hits, (round(hits / len(events), 3) if events else 0.0)


def fit(grid, events, dur, weights=None, tol=TOL):
    """Slide the bed's start by less than one beat so the most events land on a beat.
    events: seconds in the reel (scene starts, cues); weights: same length (a scene start counts more than a cue).
    Returns {"offset", "hits", "share", "miss"}: miss is the mean distance of the events from their nearest beat.
    Offset 0 wins a tie, so a reel with nothing to align plays the bed exactly as before."""
    beats = grid.get("beats") or []
    if not beats or not events:
        return {"offset": 0.0, "hits": 0, "share": 0.0, "miss": None}
    weights = weights or [1] * len(events)
    period = statistics.median(b - a for a, b in zip(beats, beats[1:])) if len(beats) > 1 else 0.5
    best = None
    for i in range(int(period / STEP) + 1):
        off = round(i * STEP, 3)
        rb = reel_beats(grid, off, dur)
        if not rb:
            continue
        dist = [abs(nearest(e, rb) - e) for e in events]
        score = sum(w for d, w in zip(dist, weights) if d <= tol)
        miss = sum(d * w for d, w in zip(dist, weights)) / sum(weights)
        key = (-score, round(miss, 4), off)
        if best is None or key < best[0]:
            best = (key, off, sum(1 for d in dist if d <= tol), miss)
    _, off, hits, miss = best
    return {"offset": off, "hits": hits, "share": round(hits / len(events), 3), "miss": round(miss, 3)}


def snap(t, beats, window=SNAP):
    """t moved onto its nearest beat when that is within the window, else t unchanged. Never moves time 0."""
    if not beats or t <= 0:
        return t
    b = nearest(t, beats)
    return round(b, 3) if abs(b - t) <= window else t


def words(spec, grid):
    """A music-led script on the grid. spec (reels/<id>/beat.json):
      {"bed": "ai/motions.mp3", "first_beat": 2, "lines": [{"text": "What do you pay", "every": 1, "rest": 1}, ...]}
    Every word starts on a beat: `every` beats apart (default 1; 2 = one word every other beat), then `rest` beats of
    nothing after the line (default 1). Time 0 is the first word's beat, so frame 0 already carries the hook; the
    bed is started that far into its file ("offset"). Returns the same shape as a voice-over's vo.words.json, so ai/build.py and
    every scene's cues work unchanged: {"duration", "lines", "words": [{"w", "s", "e", "line"}], "beat": {...}}."""
    i = int(spec.get("first_beat", 0))
    t0 = grid["beats"][i]
    beats = [b - t0 for b in grid["beats"]]
    out, lines = [], []
    for li, line in enumerate(spec["lines"]):
        every, rest = int(line.get("every", 1)), int(line.get("rest", 1))
        if every < 1 or rest < 0:
            raise SystemExit(f"line {li}: every must be 1 or more, rest 0 or more")
        toks = line["text"].split()
        lines.append({"voice": "type", "text": line["text"], "beat": True})
        for tok in toks:
            if i + every >= len(beats):
                raise SystemExit(f"line {li}: the script runs past the bed ({len(beats)} beats); shorten it or pick a slower bed")
            out.append({"w": tok, "s": round(beats[i], 3), "e": round(beats[i + every] - 0.02, 3), "line": li, "voice": "type"})
            i += every
        i += rest
    return {"duration": out[-1]["e"], "lines": lines, "words": out,
            "beat": {"bed": spec["bed"], "bpm": grid["bpm"], "offset": round(t0, 3), "first_beat": int(spec.get("first_beat", 0)),
                     "beats_used": i - int(spec.get("first_beat", 0))}}


# ---- command line ---------------------------------------------------------------------------------------------------
def measure(path):
    import librosa                                   # only here: nothing else in the kit needs it
    y, sr = librosa.load(str(path), sr=22050, mono=True)
    env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, frames = librosa.beat.beat_track(onset_envelope=env, sr=sr, units="frames")
    beats = [round(float(t), 3) for t in librosa.frames_to_time(frames, sr=sr)]
    onsets = [round(float(t), 3) for t in librosa.onset.onset_detect(onset_envelope=env, sr=sr, units="time", backtrack=True)]
    return {"bpm": round(float(tempo[0] if hasattr(tempo, "__len__") else tempo), 1), "seconds": round(len(y) / sr, 2),
            "beats": beats, "onsets": onsets, "steady": steady(beats)}


def cmd_grid():
    import librosa
    lib, out = library(), {}
    for kind, beds in lib["sets"].items():
        for b in beds:
            out[b["file"]] = g = measure(ROOT / b["file"])
            print(f"{b['file']:34} {g['bpm']:6.1f} bpm  {len(g['beats']):3} beats  {len(g['onsets']):3} onsets  steady {g['steady']:.2f}")
    (ROOT / "beats.json").write_text(json.dumps({"librosa": librosa.__version__, "beds": out}, separators=(",", ":")) + "\n",
                                     encoding="utf-8")


def cmd_check():
    lib, g = library(), grids()
    bad = []
    for beds in lib["sets"].values():
        for b in beds:
            e = g.get(b["file"])
            if not e:
                bad.append(f"{b['file']}: no grid (run `python -P music/beats.py grid`)")
            elif len(e["beats"]) < 20 or e["beats"] != sorted(e["beats"]) or not 40 <= e["bpm"] <= 240:
                bad.append(f"{b['file']}: grid does not read as a beat grid")
    for f in g:
        if not bed_named(f, lib):
            bad.append(f"{f}: in beats.json but not in library.json")
    print("\n".join(bad) if bad else f"beat grids ok: {len(g)} beds")
    return 1 if bad else 0


def cmd_for(rid, dur=40.0):
    kind = "toon" if rid.startswith("toon") else "ai"
    bed = pick(kind, rid)
    g = grids().get(bed["file"])
    if not g:
        raise SystemExit(f"{bed['file']}: no grid")
    fitted = tempo(g["beats"])
    print(json.dumps({"id": rid, "bed": bed["file"], "title": bed["title"], "bpm": g["bpm"], "bpm_fitted": fitted[0] if fitted else None, "steady": g["steady"],
                      "beats": reel_beats(g, 0.0, float(dur))}))


def cmd_words(reel):
    reel = pathlib.Path(reel)
    spec = json.loads((reel / "beat.json").read_text(encoding="utf-8"))
    g = grids().get(spec["bed"])
    if not g:
        raise SystemExit(f"{spec['bed']}: no grid in beats.json")
    w = words(spec, g)
    (reel / "vo.words.json").write_text(json.dumps(w, indent=1) + "\n", encoding="utf-8")
    print(f"{reel.name}: {len(w['words'])} words on the beats of {spec['bed']} ({g['bpm']} bpm), {w['duration']:.2f} s")


def main(argv):
    cmd, args = (argv[0] if argv else ""), argv[1:]
    if cmd == "grid":
        cmd_grid()
    elif cmd == "check":
        sys.exit(cmd_check())
    elif cmd == "for" and args:
        cmd_for(*args[:2])
    elif cmd == "words" and len(args) == 1:
        cmd_words(args[0])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
