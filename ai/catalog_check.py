"""The AI reel kit's library check: kit/CATALOG.json and kit/scenes/ must describe the same scenes.

    python -P ai/catalog_check.py            every scene with what it shows and how often reels have used it
    python -P ai/catalog_check.py --brief    one line per scene (what a writer reads before planning)
    (scenes with "status": "tool" are listed apart: used only when a reel needs one)
    ... --brief --live <file>                also the proposed scenes a brand has made live (its lab's live-formats.json,
                                             key live_scenes): each brand decides for itself, the kit stays shared

Exit 1 when a scene file has no entry, an entry has no file, an entry misses a required field, or an entry names a
cue its file never reads. Counts come from reels/*/render.json; nothing is stored, so they can't go stale.
"""
import json, pathlib, re, sys

AI = pathlib.Path(__file__).resolve().parent
KIT = AI / "kit"
REQUIRED = ("type", "name", "shows", "not_for", "opens", "added")


def load():
    return json.loads((KIT / "CATALOG.json").read_text(encoding="utf-8"))["scenes"]


def uses():
    """{scene type: [reel ids that use it]} from every reel's render.json."""
    out = {}
    for f in sorted((AI.parent / "reels").glob("*/render.json")):
        try:
            spec = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        for s in spec.get("scenes") or []:
            if isinstance(s, dict) and s.get("type"):
                out.setdefault(s["type"], [])
                if f.parent.name not in out[s["type"]]:
                    out[s["type"]].append(f.parent.name)
    return out


def problems(scenes):
    bad = []
    files = {f.stem for f in (KIT / "scenes").glob("*.html")}
    types = [s.get("type") for s in scenes]
    for t in sorted(files - set(types)):
        bad.append(f"kit/scenes/{t}.html has no entry in CATALOG.json")
    for t in sorted(set(types) - files):
        bad.append(f"CATALOG.json lists '{t}' but kit/scenes/{t}.html does not exist")
    for t in sorted({t for t in types if types.count(t) > 1}):
        bad.append(f"CATALOG.json lists '{t}' twice")
    for s in scenes:
        t = s.get("type")
        for k in REQUIRED:
            if s.get(k) in (None, ""):
                bad.append(f"'{t}': missing {k}")
        if t in files:
            src = (KIT / "scenes" / f"{t}.html").read_text(encoding="utf-8")
            for c in s.get("cues") or []:
                if not re.search(rf"\b(?:C|cues)\.{re.escape(c)}\b|[\"']{re.escape(c)}[\"']", src):
                    bad.append(f"'{t}': cue '{c}' is not read by kit/scenes/{t}.html")
    return bad


def main():
    scenes, used = load(), uses()
    if "--brief" in sys.argv:
        live = set()
        if "--live" in sys.argv:
            try:
                live = set(json.loads(pathlib.Path(sys.argv[sys.argv.index("--live") + 1]).read_text(encoding="utf-8")).get("live_scenes", []))
            except (IndexError, FileNotFoundError, ValueError):
                live = set()                          # no decisions yet: nothing proposed is listed
        held = [s["type"] for s in scenes if s.get("status") == "proposed" and s["type"] not in live]
        line = lambda s: f"{s['type']}: {s['shows']} Not for: {s['not_for']}" + (f" [{s['fixed']}]" if s.get("fixed") else (" [can open]" if s.get("opens") else ""))
        for s in scenes:
            if not s.get("status") or s["type"] in live:
                print(line(s))
        tools = [s for s in scenes if s.get("status") == "tool" and s["type"] not in live]
        if tools:
            print("\nTools: only when this reel's idea needs exactly what one shows, at most one per reel, never because it is new.")
            for s in tools:
                print(line(s))
        if held:
            print(f"(not listed: {', '.join(held)}. Proposed scenes, for samples only until Matteo turns them live.)")
    else:
        for s in scenes:
            n = len(used.get(s["type"], []))
            print(f"{s['type']:8} {s['name']:16} used in {n} reel{'s' if n != 1 else ''}, added {s.get('added')}" + (f" [{s['status']}]" if s.get("status") else ""))
            print(f"         shows: {s['shows']}")
    bad = problems(scenes)
    for b in bad:
        print("CATALOG PROBLEM:", b)
    print(f"{len(scenes)} scenes, " + ("catalogue ok" if not bad else f"{len(bad)} problem(s)"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
