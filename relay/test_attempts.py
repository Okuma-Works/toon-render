"""Tests for the relay's attempt count.   python -P relay/test_attempts.py"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import attempts as a


def test_a_job_is_tried_twice_and_then_left_alone():
    d = {}
    assert a.order(d, ["toon-02-harvey|08:22"]) == (["toon-02-harvey|08:22"], [])
    assert a.take(d, "toon-02-harvey", "08:22") == 1
    assert a.order(d, ["toon-02-harvey|08:22"]) == (["toon-02-harvey|08:22"], [])
    assert a.take(d, "toon-02-harvey", "08:22") == 2
    assert a.order(d, ["toon-02-harvey|08:22"]) == ([], ["toon-02-harvey"])


def test_a_job_that_failed_goes_behind_the_ones_not_tried_yet():
    d = {"toon-02-harvey": {"queued": "08:22", "n": 1}}
    todo, gave_up = a.order(d, ["toon-02-harvey|08:22", "toon-02-cipriani|10:37", "ai-06-x|09:00"])
    assert todo == ["ai-06-x|09:00", "toon-02-cipriani|10:37", "toon-02-harvey|08:22"] and gave_up == []


def test_queued_again_starts_the_count_afresh_and_a_render_that_worked_is_forgotten():
    d = {"toon-02-harvey": {"queued": "08:22", "n": 2}}
    assert a.order(d, ["toon-02-harvey|13:00"]) == (["toon-02-harvey|13:00"], [])
    assert a.take(d, "toon-02-harvey", "13:00") == 1
    assert a.tries({"x": "broken"}, "x", "1") == 0


def test_the_file_survives_being_missing_or_broken():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t) / "attempts.json"
        assert a.load(p) == {}
        p.write_text("not json", encoding="utf-8")
        assert a.load(p) == {}
        a.save({"x": {"queued": "1", "n": 1}}, p)
        assert a.load(p) == {"x": {"queued": "1", "n": 1}}


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all relay attempt tests pass")
