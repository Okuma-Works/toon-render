"""Tests for the collections count.   python -P research/test_collections.py   (no network: the fetch is handed in)"""
import json, pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import count_collections as C

SRC = {"name": "videos", "repo": "someone/videos", "path": "data/videos.json", "licence": "MIT"}
ROWS = [
    {"category": "motion", "tech_tags": ["svg", "gsap"], "post_url": "https://x.com/a/status/1", "added": "2026-09-26", "prompt": "SECRET WORDS"},
    {"category": "3d", "tech_tags": ["threejs"], "post_url": "https://x.com/b/status/2", "added": "2026-10-02", "prompt": "SECRET WORDS"},
    {"category": "3d", "tech_tags": ["threejs", "shader"], "post_url": "https://x.com/c/status/3", "added": "2026-10-09", "prompt": "SECRET WORDS"},
    {"category": "interactive", "tech_tags": ["<script>alert(1)</script>", "pixel"], "post_url": "javascript:alert(1)", "added": "yesterday"},
    {"category": {"not": "a word"}, "tech_tags": ["canvas"]},
    "not a row",
]
CFG = {"sources": [SRC], "we_make": {"categories": ["motion"], "tags": ["svg", "gsap"]},
       "routes": {"threejs": "3D scenes in the AI reel kit"}}


def get(url):
    if "api.github.com" in url:
        return json.dumps([{"sha": "abc123def456abc123def456"}]).encode()
    assert "abc123def456" in url, "the data is read at the commit that was just looked up"
    return json.dumps(ROWS).encode()


def test_only_kinds_tags_dates_and_links_are_counted_and_bad_values_are_dropped():
    c = C.count(C.rows_of(ROWS), SRC)
    assert c["entries"] == 4                                   # the row with no usable category and the non-row are left out
    assert c["categories"] == {"motion": 1, "3d": 2, "interactive": 1}
    assert c["tags"] == {"svg": 1, "gsap": 1, "threejs": 2, "shader": 1, "pixel": 1}      # the script tag is not a tag
    assert c["newest"]["tag:threejs"] == ["https://x.com/c/status/3", "https://x.com/b/status/2"]   # newest first
    assert "category:interactive" not in c["newest"]          # a link that is not https is not kept
    assert c["months"] == {"2026-09": 1, "2026-10": 2}


def test_a_source_can_rename_its_kinds_and_have_no_tags():
    src = {**SRC, "tags": "", "link": "url", "kinds": {"产品广告": "product ad"}}
    c = C.count([{"category": "产品广告", "url": "https://x.com/d/status/4"}], src)
    assert c["categories"] == {"product ad": 1} and c["tags"] == {}


def test_the_report_lists_what_we_do_not_make_with_links_and_never_a_prompt():
    with tempfile.TemporaryDirectory() as d:
        lab = pathlib.Path(d)
        (lab / "collections.json").write_text(json.dumps(CFG), encoding="utf-8")
        out = C.run(lab, True, today="2026-12-01", get=get)
        assert out == "1 collections, 4 entries, 5 kinds or techniques we do not make", out
        md = (lab / "COLLECTIONS.md").read_text(encoding="utf-8")
        state = (lab / "collections-state.json").read_text(encoding="utf-8")
        assert "SECRET" not in md and "SECRET" not in state
        assert "**threejs** (tag): 2 entries, 50%" in md and "Route: 3D scenes in the AI reel kit" in md
        assert "| motion | 1 | 25% | yes |" in md and "| 3d | 2 | 50% | no |" in md
        assert "first read" in md and "`abc123def456`" in md
        g = [x["name"] for x in C.gaps(json.loads(state), CFG)]
        assert g[:2] == ["3d", "threejs"] and "svg" not in g and "motion" not in g


def test_a_failed_read_keeps_the_last_state_and_says_so():
    def down(url):
        raise OSError("no network")
    with tempfile.TemporaryDirectory() as d:
        lab = pathlib.Path(d)
        (lab / "collections.json").write_text(json.dumps(CFG), encoding="utf-8")
        assert C.run(lab, True, get=down).startswith("no source could be read")
        C.run(lab, True, today="2026-12-01", get=get)
        C.run(lab, True, today="2026-12-08", get=down)
        md = (lab / "COLLECTIONS.md").read_text(encoding="utf-8")
        assert "read failed; last state kept" in md and "| 4 | 0 |" in md
        C.run(lab, False, today="2026-12-09")                  # a report from the state alone: no network at all
        assert "read failed" not in (lab / "COLLECTIONS.md").read_text(encoding="utf-8")


def test_a_lab_without_a_config_is_left_alone():
    with tempfile.TemporaryDirectory() as d:
        assert C.run(d, True, get=get).startswith("no collections.json")
        assert not list(pathlib.Path(d).iterdir())


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            n += 1
            print("ok", name)
    print(f"{n} tests passed")
