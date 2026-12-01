"""How often the relay has tried each queued render, so one bad job cannot be retried for ever or hold up the rest.

    python -P relay/attempts.py order "<id>|<queued_at>" ...   prints the rows to render now, fewest attempts first
    python -P relay/attempts.py take <id> <queued_at>          counts an attempt (run it, and push it, BEFORE rendering)
    python -P relay/attempts.py clear <id>                     the render worked: forget it

relay/attempts.json: {id: {"queued": queued_at, "n": attempts}}. An attempt is counted before the render starts, so a
run the machine kills still counts. After MAX attempts the job is left alone (the producer queuing it again, with a
new queued_at, starts the count afresh). 2026-12-01: toon-02-harvey was killed for memory on every run, nothing
counted, nothing reported, and it would have gone on for ever.
"""
import json, pathlib, sys

MAX = 2
FILE = pathlib.Path(__file__).resolve().parent / "attempts.json"


def load(path=FILE):
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(d, path=FILE):
    path.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def tries(d, job, queued):
    e = d.get(job)
    return e.get("n", 0) if isinstance(e, dict) and e.get("queued") == queued else 0


def order(d, rows):
    """rows: ["id|queued", ...] -> (to render: fewest attempts first, then longest waiting; given up: ids)."""
    todo, gave_up = [], []
    for row in rows:
        job, _, queued = row.partition("|")
        n = tries(d, job, queued)
        (gave_up if n >= MAX else todo).append((n, queued, job))
    todo.sort()
    return [f"{job}|{queued}" for _, queued, job in todo], sorted(job for _, _, job in gave_up)


def take(d, job, queued):
    d[job] = {"queued": queued, "n": tries(d, job, queued) + 1}
    return d[job]["n"]


def main(argv):
    cmd, args = (argv[0] if argv else ""), argv[1:]
    d = load()
    if cmd == "order":
        todo, gave_up = order(d, args)
        if gave_up:
            print(f"given up after {MAX} attempts, left alone: {' '.join(gave_up)}", file=sys.stderr)
        print(" ".join(todo))
    elif cmd == "take" and len(args) == 2:
        print(f"attempt {take(d, *args)} of {MAX} on {args[0]}")
        save(d)
    elif cmd == "clear" and len(args) == 1:
        if d.pop(args[0], None) is not None:
            save(d)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
