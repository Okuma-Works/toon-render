"""Lay a music bed under a finished reel: the voice and effects stay on top, the music ducks under the voice
(sidechain), fades in at the start and out under the end card. The bed is picked from music/library.json by the
reel's kind (ai | toon) and id, so the same reel always gets the same track and consecutive reels rotate.

    python -P music/mix.py reels/<id>/out.mp4 <id>      (kind from the id prefix; rewrites out.mp4 in place)

On the beat (music/beats.py, grids in music/beats.json): the bed starts up to one beat into its file, at the point
where the most cuts land on a beat. An AI reel's builder decides that before the render and leaves it in
reels/<id>/hf/music.json; for a toon the cuts are read here, as the first word of every spoken line. With no grid
the bed starts at 0, exactly as before. A music-led reel ("mode": "lead", no voice) gets its bed at full level, not
ducked. What was done is written to reels/<id>/music.json (the beat gate and the lab read it).

Levels (HyperFrames sound rules): music sits ~13 dB under the voice while she talks (sidechain), a little higher in the pauses and under the end card.
The relay normalises the posting copy to -14 LUFS / -1 dBTP afterwards.
"""
import json, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))     # the scripts run with -P, which leaves the script's own folder off the path
import beats as B                 # noqa: E402

BED_VOLUME = 0.35                 # measured: bed ~ -34 LUFS against a -19 LUFS voice, ~13 dB under while she talks
LEAD_VOLUME = 1.8                 # a music-led reel: the bed up 5 dB with its peaks held at -3 dB, so the loudness gate
LEAD_LIMIT = 0.708                # has little left to add and the post stays under -1 dBTP (first sample, unlimited: -0.4)


def plan(reel, rid, kind, dur):
    """Which bed, from where, and how: what ai/build.py decided, else decided here from the spoken lines."""
    f = reel / "hf" / "music.json"
    if f.exists():
        p = json.loads(f.read_text(encoding="utf-8"))
        if B.bed_named(p.get("bed", "")):
            return p
    bed = B.pick(kind, rid)
    p = {"bed": bed["file"], "title": bed["title"], "offset": 0.0, "mode": "under", "beat": "free"}
    grid = B.grids().get(bed["file"])
    words = reel / "vo.words.json"
    if grid and words.exists():
        ws = json.loads(words.read_text(encoding="utf-8"))["words"]
        events = sorted({min(w["s"] for w in ws if w["line"] == n) for n in {w["line"] for w in ws}} - {0.0})
        if events:
            rb0 = B.reel_beats(grid, 0.0, dur)
            fit = B.fit(grid, events, dur)
            p.update(offset=fit["offset"], bpm=grid["bpm"], events=len(events), on_beat=fit["share"],
                     before=B.on_beat(events, rb0)[1], of="the first word of each spoken line")
    return p


def has_audio(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                        str(video)], capture_output=True, text=True)
    return bool(r.stdout.strip())


def filters(p, dur, audio):
    """The ffmpeg filter graph for this plan; its output pad is [out]."""
    off, lead = float(p.get("offset", 0.0)), p.get("mode") == "lead"
    bed = (f"[1:a]aloop=loop=-1:size=2e9,atrim={off:.3f}:{off + dur:.3f},asetpts=PTS-STARTPTS,"
           f"volume={LEAD_VOLUME if lead else BED_VOLUME},"
           + (f"alimiter=limit={LEAD_LIMIT}:attack=5:release=80:level=false," if lead else "") +
           f"afade=t=in:d={0.05 if lead else 0.6},afade=t=out:st={max(0, dur - 1.8):.2f}:d=1.8")
    if not audio:                                    # a music-led reel with no effects: the bed is the whole track
        return bed + "[out]"
    if lead:                                         # the bed leads; the effects ride on it, nothing ducks
        return bed + "[bed];[0:a][bed]amix=inputs=2:duration=first:normalize=0[out]"
    return (bed + "[bed];[0:a]asplit=2[voice][key];"
            "[bed][key]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=350[ducked];"
            "[voice][ducked]amix=inputs=2:duration=first:normalize=0[out]")


def main():
    video, rid = pathlib.Path(sys.argv[1]), sys.argv[2]
    kind = "toon" if rid.startswith("toon") else "ai"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True, check=True).stdout)
    try:
        p = plan(video.parent, rid, kind, dur)
    except Exception as e:                           # a grid problem must never cost the reel its music
        bed = B.pick(kind, rid)
        p = {"bed": bed["file"], "title": bed["title"], "offset": 0.0, "mode": "under", "beat": "free",
             "note": f"beat grid not used: {type(e).__name__}: {e}"}
    tmp = video.with_suffix(".music.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(ROOT / p["bed"]),
                    "-filter_complex", filters(p, dur, has_audio(video)),
                    "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", str(tmp)],
                   check=True)
    shutil.move(tmp, video)
    (video.parent / "music.json").write_text(json.dumps(p, indent=1) + "\n", encoding="utf-8")
    off, lead = float(p.get("offset", 0.0)), p.get("mode") == "lead"
    where = f", from {off:.2f} s" if off else ""
    beat = f"; {round(p['on_beat'] * 100)}% of {p['events']} cuts on the beat" if p.get("events") else ""
    print(f"{rid}: music bed {p['title']} ({p['bed']}{where}, {'leading' if lead else 'under the voice'}){beat}")


if __name__ == "__main__":
    main()
