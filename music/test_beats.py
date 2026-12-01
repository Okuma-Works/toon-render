"""Tests for the beat grid, the mixer's plan and the voice gate.   python -P music/test_beats.py
No librosa needed: the grids are read from music/beats.json or made up here."""
import importlib.util, json, pathlib, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import beats as B
import mix as M

GRID = {"bpm": 120.0, "seconds": 70.0, "beats": [round(0.2 + 0.5 * i, 3) for i in range(139)]}   # a metronome at 120


def test_every_bed_in_the_library_has_a_grid_that_reads_as_one():
    assert B.cmd_check() == 0
    for f, g in B.grids().items():
        assert g["steady"] >= 0.9, f"{f}: tempo wanders ({g['steady']})"


def test_pick_is_the_same_bed_every_time_and_rotates_with_the_reel_number():
    assert B.pick("ai", "ai-05-48h-baker") == B.pick("ai", "ai-05-48h-baker")
    assert B.pick("ai", "ai-05-x")["file"] != B.pick("ai", "ai-06-x")["file"]
    assert B.pick("toon", "toon-02-harvey")["file"].startswith("toon/")
    assert B.bed_named("ai/motions.mp3")["title"] == "Motions" and B.bed_named("ai/nope.mp3") is None


def test_fit_slides_the_bed_so_the_cuts_land_on_beats():
    events = [2.45, 5.95, 9.45]                              # each cut a half-beat away from the unshifted bed's beats
    before = B.on_beat(events, B.reel_beats(GRID, 0.0, 30))[1]
    f = B.fit(GRID, events, 30)
    after = B.on_beat(events, B.reel_beats(GRID, f["offset"], 30))[1]
    assert before == 0.0 and after == 1.0 and f["share"] == 1.0 and 0 <= f["offset"] < 0.5


def test_fit_leaves_the_bed_alone_when_there_is_nothing_to_align():
    assert B.fit(GRID, [], 30)["offset"] == 0.0
    assert B.fit({"beats": []}, [1.0], 30)["offset"] == 0.0
    on = [0.2 + 0.5 * i for i in (3, 9, 20)]                 # already on the beat: offset 0 wins the tie
    assert B.fit(GRID, on, 30)["offset"] == 0.0


def test_a_scene_start_counts_more_than_a_cue():
    events, weights = [4.2, 8.45, 12.45], [3, 1, 1]         # the start is on the beat, the two cues are a half-beat off
    assert B.fit(GRID, events, 30, weights)["offset"] == 0.0


def test_snap_moves_a_cut_only_as_far_as_the_window_and_never_time_zero():
    rb = B.reel_beats(GRID, 0.0, 10)
    assert B.snap(1.28, rb) == 1.2 and B.snap(1.13, rb) == 1.2
    assert B.snap(1.45, rb) == 1.45                          # 0.25 from either beat: stays on its word
    assert B.snap(0.0, rb) == 0.0
    assert B.snap(1.45, B.halves(rb)) == 1.45 and B.snap(1.40, B.halves(rb)) == 1.45   # a cue may take the half-beat


def test_the_fitted_tempo_is_the_line_through_the_beats_not_the_trackers_rounded_figure():
    bpm, T, t0 = B.tempo(GRID["beats"])
    assert bpm == 120.0 and abs(T - 0.5) < 1e-9 and abs(t0 - 0.2) < 1e-9
    wobbly = [0.2 + 0.4545 * i + (0.004 if i % 2 else -0.004) for i in range(60)]        # 132.01 bpm with a little jitter
    assert abs(B.tempo(wobbly)[0] - 132.01) < 0.05
    assert B.tempo([0.1, 0.6, 1.1]) is None
    for f, g in B.grids().items():                # every bed: the tracker's figure is within 6% of the fitted one (measured: up to 4.2%)
        fit = B.tempo(g["beats"])[0]
        assert abs(fit - g["bpm"]) / g["bpm"] < 0.06, (f, fit, g["bpm"])


def test_the_bed_loops_and_its_beats_carry_on():
    rb = B.reel_beats(GRID, 0.0, 75)
    assert rb[0] == 0.2 and max(rb) > 70 and rb == sorted(rb)


def test_a_music_led_script_puts_every_word_on_a_beat_and_the_first_on_frame_zero():
    spec = {"bed": "ai/x.mp3", "first_beat": 2, "lines": [{"text": "What do you owe", "rest": 1}, {"text": "Nothing.", "every": 2}]}
    w = B.words(spec, GRID)
    assert [x["s"] for x in w["words"]] == [0.0, 0.5, 1.0, 1.5, 2.5]      # one beat apart, one beat of rest
    assert w["words"][-1]["line"] == 1 and w["beat"]["offset"] == 1.2 and w["beat"]["bed"] == "ai/x.mp3"
    rb = B.reel_beats(GRID, w["beat"]["offset"], 10)
    assert B.on_beat([x["s"] for x in w["words"]], rb)[1] == 1.0


def test_a_script_longer_than_the_bed_is_refused():
    try:
        B.words({"bed": "x", "lines": [{"text": "a " * 200}]}, GRID)
    except SystemExit as e:
        assert "past the bed" in str(e)
    else:
        raise AssertionError("no refusal")


def test_the_mixer_follows_the_builders_plan_and_else_reads_the_spoken_lines():
    with tempfile.TemporaryDirectory() as d:
        reel = pathlib.Path(d)
        (reel / "hf").mkdir()
        (reel / "hf" / "music.json").write_text(json.dumps({"bed": "ai/motions.mp3", "title": "Motions", "offset": 1.277, "mode": "lead"}))
        assert M.plan(reel, "beat-01-x", "ai", 30)["offset"] == 1.277
        (reel / "hf" / "music.json").write_text(json.dumps({"bed": "ai/not-a-bed.mp3"}))     # a bed we do not have: decide here
        assert M.plan(reel, "ai-05-x", "ai", 30)["bed"] == B.pick("ai", "ai-05-x")["file"]
    with tempfile.TemporaryDirectory() as d:
        reel = pathlib.Path(d)
        (reel / "vo.words.json").write_text(json.dumps({"words": [
            {"w": "One", "s": 0.0, "e": 0.3, "line": 0}, {"w": "Two", "s": 4.31, "e": 4.6, "line": 1}, {"w": "Three", "s": 9.3, "e": 9.6, "line": 2}]}))
        p = M.plan(reel, "toon-02-harvey", "toon", 20)
        assert p["mode"] == "under" and p["events"] == 2 and p["on_beat"] >= p["before"] and 0 <= p["offset"] < 1.0
    with tempfile.TemporaryDirectory() as d:                                                   # nothing to go on: as before
        p = M.plan(pathlib.Path(d), "ai-05-x", "ai", 20)
        assert p["offset"] == 0.0 and "events" not in p


def test_the_filter_graph_ducks_under_a_voice_and_never_under_a_music_led_reel():
    under = M.filters({"offset": 0.3, "mode": "under"}, 30.0, True)
    lead = M.filters({"offset": 1.277, "mode": "lead"}, 30.0, True)
    alone = M.filters({"offset": 1.277, "mode": "lead"}, 30.0, False)
    assert "sidechaincompress" in under and "atrim=0.300:30.300" in under and "volume=0.35" in under
    assert "sidechaincompress" not in lead and "volume=1.8,alimiter" in lead and "alimiter" not in under and "atrim=1.277:31.277" in lead
    assert "[0:a]" not in alone and alone.endswith("[out]")


def test_the_voice_gate_flags_a_rushed_or_dragging_voice_and_a_long_pause():
    spec = importlib.util.spec_from_file_location("render_gates", ROOT.parent / "gates" / "render_gates.py")
    G = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(G)
    assert G.voice_ok(2.75, 0.5)                       # where our own reels sit
    assert not G.voice_ok(3.4, 0.5) and not G.voice_ok(2.1, 0.5) and not G.voice_ok(2.75, 1.5)
    rep = {}
    with tempfile.TemporaryDirectory() as d:           # a music-led reel has no voice: skipped, not failed
        G.voice(pathlib.Path(d), rep)
        G.beat(pathlib.Path(d), rep)
    assert rep["voice"]["ok"] is None and rep["beat"]["ok"] is None


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            n += 1
            print("ok", name)
    print(f"{n} tests passed")
