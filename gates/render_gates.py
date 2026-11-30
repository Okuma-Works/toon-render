"""Render gates, run by the relay after each render. They flag and report; they never block publishing.

    python -P gates/render_gates.py reels/<id>

1. Loudness: writes reels/<id>/post.mp4 from out.mp4 (H.264 crf 22, AAC 160k, faststart) with the audio normalised
   to -14 LUFS integrated and -1 dBTP: ffmpeg loudnorm, two passes (measure, then apply with the measured values),
   then a third measurement of post.mp4 for the report. If measuring fails, post.mp4 is encoded as before, without
   normalising, and the report says so.
2. Pace: PySceneDetect's ContentDetector finds the cuts in out.mp4. Any stretch longer than 6 s with no cut and no
   cue (AI reels: reels/<id>/hf/cues.json, written by ai/build.py) is flagged. The longest near-still stretch
   (frame-to-frame change under 1.5) is reported too. Needs `scenedetect` and `opencv-python-headless`; without
   them the pace gate is skipped and the report says so.

Writes reels/<id>/gates.md (also the release notes) and reels/<id>/gates.json. Always exits 0.
"""
import json, pathlib, re, subprocess, sys

LUFS, TP, LRA = -14.0, -1.0, 11.0
MAX_GAP, STILL = 6.0, 1.5
ENC = ["-c:v", "libx264", "-crf", "22", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
       "-ar", "48000", "-movflags", "+faststart"]


def measure(path, extra=""):
    """loudnorm's JSON for one file (pass 1), or None."""
    af = f"loudnorm=I={LUFS}:TP={TP}:LRA={LRA}{extra}:print_format=json"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", af, "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    return json.loads(m[-1]) if m else None


def loudness(reel, rep):
    src, dst = reel / "out.mp4", reel / "post.mp4"
    m = measure(src)
    if m and m["input_i"] not in ("-inf", "inf"):
        af = (f"loudnorm=I={LUFS}:TP={TP}:LRA={LRA}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, *ENC, str(dst)])
        if r.returncode == 0:
            after = measure(dst) or {}
            i, tp = float(after.get("input_i", "nan")), float(after.get("input_tp", "nan"))
            ok = abs(i - LUFS) <= 1.0 and tp <= TP + 0.5
            rep["loudness"] = {"ok": ok, "before_lufs": float(m["input_i"]), "before_tp": float(m["input_tp"]),
                               "after_lufs": i, "after_tp": tp}
            return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), *ENC, str(dst)], check=True)
    rep["loudness"] = {"ok": False, "note": "could not measure the audio; post.mp4 encoded without normalising"}


def pace(reel, rep):
    try:
        from scenedetect import ContentDetector, SceneManager, StatsManager, open_video
    except ImportError:
        rep["pace"] = {"ok": None, "note": "scenedetect not installed; pace gate skipped"}
        return
    video = open_video(str(reel / "out.mp4"))
    stats = StatsManager()
    sm = SceneManager(stats_manager=stats)
    sm.add_detector(ContentDetector())
    sm.detect_scenes(video)
    fps = float(video.frame_rate)
    dur = video.duration.seconds
    cuts = [s[0].seconds for s in sm.get_scene_list()[1:]]
    cues_file = reel / "hf" / "cues.json"
    cues = json.loads(cues_file.read_text()) if cues_file.exists() else []
    events = sorted({0.0, dur, *cuts, *(c for c in cues if 0 <= c <= dur)})
    gaps = [(a, b) for a, b in zip(events, events[1:]) if b - a > MAX_GAP]
    longest, run_start = 0.0, None
    still_at = None
    for f in range(1, int(dur * fps)):
        mets = stats.get_metrics(f, ["content_val"])
        v = mets[0] if mets and mets[0] is not None else 0.0
        if v < STILL:
            run_start = f if run_start is None else run_start
            if (f - run_start) / fps > longest:
                longest, still_at = (f - run_start) / fps, run_start / fps
        else:
            run_start = None
    rep["pace"] = {"ok": not gaps and longest <= MAX_GAP, "cuts": len(cuts), "cues": len(cues), "duration": round(dur, 2),
                   "gaps": [[round(a, 2), round(b, 2)] for a, b in gaps],
                   "longest_still": round(longest, 2), "still_at": None if still_at is None else round(still_at, 2)}


def report(reel, rep):
    L, P = rep.get("loudness", {}), rep.get("pace", {})
    flag = lambda ok: "pass" if ok else ("skipped" if ok is None else "FLAG")
    lines = [f"Rendered by the relay. Quality gates (they flag, they never block):", ""]
    if "after_lufs" in L:
        lines.append(f"- Loudness: {flag(L['ok'])}. {L['before_lufs']:.1f} LUFS / {L['before_tp']:.1f} dBTP in, "
                     f"{L['after_lufs']:.1f} LUFS / {L['after_tp']:.1f} dBTP in post.mp4 (target {LUFS:.0f} / {TP:.0f}).")
    else:
        lines.append(f"- Loudness: {flag(L.get('ok'))}. {L.get('note', '')}")
    if "gaps" in P:
        g = ", ".join(f"{a}-{b} s" for a, b in P["gaps"]) or "none"
        lines.append(f"- Pace: {flag(P['ok'])}. {P['cuts']} cuts, {P['cues']} cues in {P['duration']} s; stretches over "
                     f"{MAX_GAP:.0f} s with no cut or cue: {g}; longest near-still stretch {P['longest_still']} s"
                     + (f" from {P['still_at']} s." if P["still_at"] is not None else "."))
    else:
        lines.append(f"- Pace: {flag(P.get('ok'))}. {P.get('note', '')}")
    (reel / "gates.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (reel / "gates.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("\n".join(lines))


def main():
    reel = pathlib.Path(sys.argv[1])
    rep = {}
    for gate in (loudness, pace):
        try:
            gate(reel, rep)
        except Exception as e:                       # a gate bug must never block publishing
            rep[gate.__name__] = {"ok": None, "note": f"gate error: {type(e).__name__}: {e}"}
    if not (reel / "post.mp4").exists():             # last resort: the plain encode the relay always made
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(reel / "out.mp4"), *ENC, str(reel / "post.mp4")])
    report(reel, rep)


main()
