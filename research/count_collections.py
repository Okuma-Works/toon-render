"""What people publish with code-made video, counted: a research source for a brand's format lab.

    python -P research/count_collections.py --lab <the brand's lab folder> [--fetch]

Public collections of code-made videos list each entry's kind (category), its techniques (tags) and the link to the
original post. This counts them, marks which kinds and techniques the brand already makes, and lists the ones it
does not, each with its newest source links. It is a script, not a model call: nothing is read but the tags.

The tool is shared; the lab is the brand's own. Each brand keeps, in its lab folder:
  collections.json         what to read and what this brand already makes (see the example in content/lab)
  collections-state.json   written here: the counts of the last read (so the next read can say what is new)
  COLLECTIONS.md           written here: the report the weekly lab review reads

collections.json:
{
 "sources": [{"name": "...", "repo": "owner/name", "path": "data/videos.json", "licence": "MIT",
              "category": "category", "tags": "tech_tags", "link": "post_url", "added": "added",
              "kinds": {"their category": "our word"}}],          "tags", "added" and "kinds" are optional
 "we_make": {"categories": ["motion", "explainer"], "tags": ["svg", "gsap", "css", "audio"]},
 "routes": {"threejs": "how this brand would make it, or what is planned"}
}

Rules it keeps (2026-12-01):
- The prompts in those collections are their authors' own words. This script never reads, stores or prints one.
  Only categories, tags, the date added and the link to the original post leave the file.
- A source with no licence is still only counted and linked: counts and links are facts, not copies.
- The data is somebody else's file: every value is checked for shape and length before it is used, and anything
  that does not look like a tag or a link is dropped.
- --fetch reads raw.githubusercontent.com and api.github.com without a token. If either fails, the last state stays
  and the report says the read failed. It never fails the run it sits in.
"""
import argparse, collections, datetime as dt, json, pathlib, re, urllib.request

WORD = re.compile(r"^[\w /.+-]{1,40}$", re.UNICODE)
LINK = re.compile(r"^https://[A-Za-z0-9.-]+/[^\s\"'<>]{1,300}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
NEWEST = 3


def load(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def rows_of(data):
    """The list of entries in a collection's data file, whatever it is wrapped in."""
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return [r for r in v if isinstance(r, dict)]
    return []


def word(v):
    v = str(v).strip().lower() if isinstance(v, (str, int)) else ""
    return v if WORD.match(v) else None


def count(rows, src):
    """One source's counts. Only the category, the tags, the date and the link of an entry are looked at."""
    kinds = {str(k).strip().lower(): v for k, v in (src.get("kinds") or {}).items()}
    cats, tags, pairs, months = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    newest = {}
    n = 0
    for r in rows:
        c = word(r.get(src.get("category", "category")))
        if not c:
            continue
        c = kinds.get(c, c)
        n += 1
        cats[c] += 1
        raw = r.get(src.get("tags", "tech_tags")) if src.get("tags", "tech_tags") else []
        ts = sorted({t for t in (word(x) for x in (raw if isinstance(raw, list) else [])) if t})
        link = r.get(src.get("link", "post_url"))
        link = link if isinstance(link, str) and LINK.match(link) else None
        added = r.get(src.get("added", "added"))
        added = added[:10] if isinstance(added, str) and DATE.match(added) else ""
        if added:
            months[added[:7]] += 1
        for key in [f"category:{c}"] + [f"tag:{t}" for t in ts]:
            if link:
                newest.setdefault(key, []).append((added, link))
        for t in ts:
            tags[t] += 1
            pairs[f"{c}+{t}"] += 1
    return {"entries": n, "categories": dict(cats), "tags": dict(tags), "pairs": dict(pairs.most_common(40)),
            "months": dict(sorted(months.items())),
            "newest": {k: [l for _, l in sorted(set(v), reverse=True)[:NEWEST]] for k, v in newest.items()}}


def fetch(src, get=None):
    """(entries, commit) of one source from GitHub, or raises."""
    get = get or (lambda url: urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "format-lab-research"}), timeout=40).read())
    if not re.match(r"^[\w.-]+/[\w.-]+$", src["repo"]) or ".." in src["path"]:
        raise ValueError("bad repo or path")
    try:
        sha = json.loads(get(f"https://api.github.com/repos/{src['repo']}/commits?per_page=1&path={src['path']}"))[0]["sha"]
    except Exception:
        sha = None                                   # the rate limit of an anonymous caller: read the branch head instead
    data = json.loads(get(f"https://raw.githubusercontent.com/{src['repo']}/{sha or 'HEAD'}/{src['path']}"))
    return rows_of(data), sha


def gaps(state, cfg):
    """Kinds and techniques in the collections that the brand does not make, most published first."""
    make = cfg.get("we_make") or {}
    have = {f"category:{c}" for c in make.get("categories", [])} | {f"tag:{t}" for t in make.get("tags", [])}
    total, newest = collections.Counter(), {}
    entries = 0
    for s in state["sources"].values():
        entries += s["entries"]
        for c, n in s["categories"].items():
            total[f"category:{c}"] += n
        for t, n in s["tags"].items():
            total[f"tag:{t}"] += n
        for k, links in s.get("newest", {}).items():
            newest.setdefault(k, [])
            newest[k] += [l for l in links if l not in newest[k]]
    out = []
    for key, n in total.most_common():
        if key in have:
            continue
        kind, name = key.split(":", 1)
        out.append({"key": key, "kind": kind, "name": name, "count": n, "share": round(n / entries, 3) if entries else 0,
                    "links": newest.get(key, [])[:NEWEST], "route": (cfg.get("routes") or {}).get(name)})
    return out


def report(state, cfg, before):
    L = ["# What people publish with code-made video", "",
         f"Written by `toon-render/research/count_collections.py` on {state['read']}. Don't edit: change `collections.json`.",
         "Counts of public collections, by kind and technique. They show what is being made, never what works for us:",
         "only our own results decide that. The prompts behind these entries are their authors' words: open a link to",
         "see the result, learn the pattern, write ours fresh. Nothing from a prompt is copied into this lab.", ""]
    L += ["## Sources", "", "| Collection | Licence | Entries | New since last read | Read at commit |", "|---|---|---|---|---|"]
    for name, s in state["sources"].items():
        old = (before.get("sources") or {}).get(name, {}).get("entries")
        new = "first read" if old is None else str(s["entries"] - old)
        L.append(f"| [{name}](https://github.com/{s['repo']}) | {s['licence']} | {s['entries']} | {new} | "
                 f"{('`' + s['commit'][:12] + '`') if s.get('commit') else 'Not verified'}{' (read failed; last state kept)' if s.get('stale') else ''} |")
    make = cfg.get("we_make") or {}
    for title, field, have in (("Kinds", "categories", set(make.get("categories", []))), ("Techniques", "tags", set(make.get("tags", [])))):
        tot, entries = collections.Counter(), 0
        for s in state["sources"].values():
            entries += s["entries"]
            for k, n in s[field].items():
                tot[k] += n
        L += ["", f"## {title}", "", f"| {title[:-1]} | Entries | Share | We make it |", "|---|---|---|---|"]
        for k, n in tot.most_common():
            L.append(f"| {k} | {n} | {round(100 * n / entries)}% | {'yes' if k in have else 'no'} |")
        if field == "tags":
            L += ["", "An entry can carry several techniques or none, so the shares do not add up to 100%."]
    g = gaps(state, cfg)
    L += ["", "## What we do not make yet", ""]
    if not g:
        L.append("Nothing: every kind and technique in the collections is one we make.")
    for x in g:
        links = ", ".join(f"[{i + 1}]({l})" for i, l in enumerate(x["links"])) or "no link on file"
        L.append(f"- **{x['name']}** ({x['kind']}): {x['count']} entries, {round(100 * x['share'])}%. Newest: {links}."
                 + (f" Route: {x['route']}" if x["route"] else " Route: none planned."))
    L += ["", "A gap is a candidate, not a finding. It becomes a proposed format only with a sample of our own and its",
          "source links (`lab/proposals/`), and a proposed format never posts until it is turned live.", ""]
    return "\n".join(L)


def run(lab, do_fetch, today=None, get=None):
    lab = pathlib.Path(lab)
    cfg = load(lab / "collections.json")
    if not cfg or not cfg.get("sources"):
        return "no collections.json in this lab: nothing to read"
    before = load(lab / "collections-state.json", {}) or {}
    state = {"read": today or dt.date.today().isoformat(), "sources": {}}
    for src in cfg["sources"]:
        old = (before.get("sources") or {}).get(src["name"])
        s = None
        if do_fetch:
            try:
                rows, sha = fetch(src, get)
                s = {**count(rows, src), "commit": sha}
                if not s["entries"]:
                    s = None
            except Exception:
                s = None
        if s is None:
            if not old:
                continue
            s = {**old, "stale": bool(do_fetch)}
        s.update(repo=src["repo"], licence=src.get("licence", "Not verified"))
        if not do_fetch:
            s.pop("stale", None)
        state["sources"][src["name"]] = s
    if not state["sources"]:
        return "no source could be read and there is no earlier state: nothing written"
    (lab / "collections-state.json").write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (lab / "COLLECTIONS.md").write_text(report(state, cfg, before), encoding="utf-8")
    n = sum(s["entries"] for s in state["sources"].values())
    return f"{len(state['sources'])} collections, {n} entries, {len(gaps(state, cfg))} kinds or techniques we do not make"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", required=True)
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args()
    try:
        print(run(a.lab, a.fetch))
    except Exception as e:                           # research must never stop the run it sits in
        print(f"collections: not read ({type(e).__name__}: {e})")
