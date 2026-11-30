"""Lay a music bed under a finished reel: the voice and effects stay on top, the music ducks under the voice
(sidechain), fades in at the start and out under the end card. The bed is picked from music/library.json by the
reel's kind (ai | toon) and id, so the same reel always gets the same track and consecutive reels rotate.

    python -P music/mix.py reels/<id>/out.mp4 <id>      (kind from the id prefix; rewrites out.mp4 in place)

Levels (HyperFrames sound rules): music sits ~13 dB under the voice while she talks (sidechain), a little higher in the pauses and under the end card.
The relay normalises the posting copy to -14 LUFS / -1 dBTP afterwards.
"""
import hashlib, json, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent
BED_VOLUME = 0.35                 # measured: bed ~ -34 LUFS against a -19 LUFS voice, ~13 dB under while she talks


def pick(kind, rid):
    lib = json.loads((ROOT / "library.json").read_text(encoding="utf-8"))
    beds = lib["sets"].get(kind) or lib["sets"]["ai"]
    n = int(hashlib.sha1(rid.encode()).hexdigest(), 16)
    num = int((rid.split("-") + ["0", "0"])[1]) if rid.split("-")[1:2] and rid.split("-")[1].isdigit() else n
    return beds[(num + n % 3) % len(beds)]        # the reel number rotates the beds; the hash breaks ties across kinds


def main():
    video, rid = pathlib.Path(sys.argv[1]), sys.argv[2]
    kind = "toon" if rid.startswith("toon") else "ai"
    bed = pick(kind, rid)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True, check=True).stdout)
    tmp = video.with_suffix(".music.mp4")
    fc = (f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{dur:.2f},volume={BED_VOLUME},"
          f"afade=t=in:d=0.6,afade=t=out:st={max(0, dur - 1.8):.2f}:d=1.8[bed];"
          f"[0:a]asplit=2[voice][key];"
          f"[bed][key]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=350[ducked];"
          f"[voice][ducked]amix=inputs=2:duration=first:normalize=0[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(ROOT / bed["file"]), "-filter_complex", fc,
                    "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(tmp)], check=True)
    shutil.move(tmp, video)
    print(f"{rid}: music bed {bed['title']} ({bed['file']})")


main()
