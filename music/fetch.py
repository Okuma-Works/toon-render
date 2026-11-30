"""Build the music beds from FreePD's public-domain (CC0) library, mirrored on the Internet Archive (item "freepd";
FreePD.com itself closed). Each bed is 70 s cut from where the track is already in full swing (no slow intro),
mono 44.1 kHz, 128 kbps, with a short fade at each end. Writes music/<set>/<slug>.mp3 and music/library.json.

    python -P music/fetch.py           (needs ffmpeg, numpy; downloads ~80 MB once)
"""
import json, pathlib, re, subprocess, sys, urllib.parse, urllib.request

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
SRC = "https://archive.org/download/freepd/"
SETS = {
    # AI reels: modern, light, confident
    "ai": ["upbeat/Advertime", "upbeat/City Sunshine", "upbeat/Inspiration", "upbeat/Motions", "upbeat/Funshine",
           "upbeat/Screen Saver", "upbeat/And Just Like That", "upbeat/From Page to Practice", "electronic/Beat One",
           "electronic/Hear What They Say", "electronic/Favorite", "electronic/Chronos"],
    # toons: ragtime and comedy, for the old-cartoon look
    "toon": ["comedy/Maple Leaf Rag", "comedy/The Entertainer", "comedy/Frogs Legs Rag", "comedy/Busybody",
             "comedy/Managing Mischief", "comedy/BeBop for Joey", "comedy/Spring Chicken", "comedy/Baltic Levity",
             "comedy/Vintage Party", "comedy/Silly Boy"],
}
BED = 70.0
SR = 8000                                    # analysis rate


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.split("/")[-1].lower()).strip("-")


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def main():
    tmp = ROOT / ".src"
    tmp.mkdir(exist_ok=True)
    lib = {"source": "FreePD.com via archive.org/details/freepd", "license": "CC0 1.0 (public domain)", "sets": {}}
    for name, tracks in SETS.items():
        out_dir = ROOT / name
        out_dir.mkdir(exist_ok=True)
        lib["sets"][name] = []
        for t in tracks:
            src = tmp / f"{slug(t)}.mp3"
            if not src.exists():
                url = SRC + urllib.parse.quote(t + ".mp3")
                req = urllib.request.Request(url, headers={"user-agent": "okuma-music-fetch"})
                src.write_bytes(urllib.request.urlopen(req, timeout=120).read())
            x = pcm(src)
            dur = len(x) / SR
            if dur < 50:
                print(f"skip {t}: {dur:.0f} s is too short"); continue
            sec = np.array([np.sqrt(np.mean(x[i * SR:(i + 1) * SR] ** 2) + 1e-12) for i in range(int(dur))])
            roll = np.convolve(sec, np.ones(4) / 4, mode="valid")
            peak = roll[: max(1, int(min(60, dur - BED)))].max() if dur > BED + 4 else roll.max()
            start = int(np.argmax(roll >= 0.8 * peak))                # first second it is in full swing
            start = max(0, min(start, int(dur - BED))) if dur > BED else 0
            seg = x[start * SR: int((start + BED) * SR)]
            spec = np.abs(np.fft.rfft(seg[: SR * 30]))
            f = np.fft.rfftfreq(len(seg[: SR * 30]), 1 / SR)
            low = float(spec[f < 150].sum() / spec.sum())
            dst = out_dir / f"{slug(t)}.mp3"
            length = min(BED, dur - start)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", f"{length:.2f}", "-i", str(src),
                            "-af", f"afade=t=in:d=0.4,afade=t=out:st={length - 1.5:.2f}:d=1.5,loudnorm=I=-18:TP=-2",
                            "-ac", "1", "-ar", "44100", "-b:a", "128k", str(dst)], check=True)
            lib["sets"][name].append({"file": f"{name}/{dst.name}", "title": t.split("/")[-1], "from": t + ".mp3",
                                      "start_s": start, "seconds": round(length, 1), "low_share": round(low, 3)})
            print(f"{name:5} {t:38} start {start:3d}s  low<150Hz {low:.2f}")
    (ROOT / "library.json").write_text(json.dumps(lib, indent=1), encoding="utf-8")


main()
