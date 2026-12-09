"""Tests for file import/export, metric formatting and the educational explanations."""

import json
from fractions import Fraction

import pytest

from scheduler_sim.core import io
from scheduler_sim.core.algorithms import make_scheduler
from scheduler_sim.core.explain import process_breakdown, summary_lines
from scheduler_sim.core.metrics import format_avg, format_number, format_percent
from scheduler_sim.core.models import EventKind, Process
from scheduler_sim.core.presets import PRESETS, PRESETS_BY_KEY


# ---------------------------------------------------------------- formatting
@pytest.mark.parametrize(
    "value, text",
    [
        (Fraction(17, 3), "5.67 (17/3)"),   # Lec 5 slide 7 prints the truncated "5.66"
        (Fraction(19, 3), "6.33 (19/3)"),
        (Fraction(41, 4), "10.25"),
        (Fraction(7), "7"),
        (Fraction(41, 5), "8.2"),
    ],
)
def test_format_avg(value, text):
    assert format_avg(value) == text


def test_format_helpers():
    assert format_number(Fraction(1, 10)) == "0.1"
    assert format_percent(Fraction(15, 16)) == "93.8%"


# ---------------------------------------------------------------- explanations
def test_formula_breakdown_matches_slide_style():
    r = make_scheduler("rr", 4).schedule(PRESETS_BY_KEY["E8"].processes)
    lines = summary_lines(r)
    assert lines[0] == "Average WT = (6+4+7)/3 = 5.67 (17/3) ms"
    rows = {row["pid"]: row for row in process_breakdown(r)}
    assert rows["P2"]["tat"] == "TAT = CT − AT = 7 − 0 = 7"
    assert rows["P2"]["wt"] == "WT = TAT − BT = 7 − 3 = 4"


def test_sjf_explains_choice_and_tie_break():
    # Lec 4 p.7: at t=7 the ready bursts are P2(4), P3(1), P4(4) -> P3; then P2/P4 tie -> FCFS.
    r = make_scheduler("sjf").schedule(PRESETS_BY_KEY["E5"].processes)
    dispatches = [e for e in r.events if e.kind == EventKind.DISPATCH]
    assert dispatches[1].time == 7 and dispatches[1].pid == "P3"
    assert "P2(4), P3(1), P4(4)" in dispatches[1].message
    assert "Tie between P2, P4" in dispatches[2].message


def test_srtf_explains_preemption():
    r = make_scheduler("srtf").schedule(PRESETS_BY_KEY["E6"].processes)
    pre = [e for e in r.events if e.kind == EventKind.PREEMPT]
    assert pre[0].time == 2 and "less than" in pre[0].message
    assert pre[1].time == 4 and "P3 needs 1" in pre[1].message


def test_event_snapshot_lookup():
    r = make_scheduler("fcfs").schedule(PRESETS_BY_KEY["E1"].processes)
    snap = r.snapshot_at(25)
    assert snap.running == "P2"
    assert snap.completed == ("P1",)
    assert snap.ready_queue == ("P3",)


def test_every_preset_runs_with_every_algorithm():
    from scheduler_sim.core.algorithms import ALL_KEYS

    for preset in PRESETS:
        for key in ALL_KEYS:
            r = make_scheduler(key, preset.quantum).schedule(preset.processes)
            assert r.aggregates is not None


# ---------------------------------------------------------------- import/export
def test_csv_round_trip(tmp_path):
    procs = PRESETS_BY_KEY["E7"].processes
    path = tmp_path / "p.csv"
    io.save_csv(path, procs)
    loaded = io.load_csv(path)
    assert [(p.pid, p.arrival, p.burst, p.priority, p.order) for p in loaded] == [
        (p.pid, p.arrival, p.burst, p.priority, p.order) for p in procs
    ]


def test_json_round_trip_keeps_quantum(tmp_path):
    procs = PRESETS_BY_KEY["E8"].processes
    path = tmp_path / "p.json"
    io.save_json(path, procs, quantum=4)
    loaded, q = io.load_json(path)
    assert q == 4 and [p.pid for p in loaded] == ["P1", "P2", "P3"]


def test_csv_priority_column_is_optional(tmp_path):
    path = tmp_path / "p.csv"
    path.write_text("PID,Arrival,Burst\nP1,0,5\nP2,1,3.0\n")
    procs = io.load_csv(path)
    assert [(p.pid, p.burst, p.priority) for p in procs] == [("P1", 5, 0), ("P2", 3, 0)]


@pytest.mark.parametrize(
    "content, message",
    [
        ("pid,arrival,burst\nP1,0,abc\n", "not a number"),
        ("pid,arrival,burst\nP1,0,2.5\n", "whole number"),
        ("pid,arrival,burst\nP1,0,3\nP1,1,2\n", "Duplicate"),
        ("pid,arrival,burst\nP1,-3,3\n", "negative"),
        ("pid,arrival\nP1,0\n", "required"),
        ("", "empty"),
        ("pid,arrival,burst\n,0,3\n", "PID"),
    ],
)
def test_bad_csv_gives_clear_error(tmp_path, content, message):
    path = tmp_path / "bad.csv"
    path.write_text(content)
    with pytest.raises(io.ValidationError, match=message):
        io.load_csv(path)


@pytest.mark.parametrize(
    "content, message",
    [
        ("{not json", "Could not read"),
        (json.dumps({"x": 1}), "processes"),
        (json.dumps({"quantum": 0, "processes": [{"pid": "P1", "arrival": 0, "burst": 1}]}), "quantum"),
        (json.dumps("hello"), "list"),
    ],
)
def test_bad_json_gives_clear_error(tmp_path, content, message):
    path = tmp_path / "bad.json"
    path.write_text(content)
    with pytest.raises(io.ValidationError, match=message):
        io.load_json(path)


def test_unsupported_extension(tmp_path):
    with pytest.raises(io.ValidationError):
        io.load_any(tmp_path / "x.txt")


def test_results_csv(tmp_path):
    r = make_scheduler("fcfs").schedule(PRESETS_BY_KEY["E1"].processes)
    path = tmp_path / "r.csv"
    io.save_results_csv(path, r)
    assert "P2,0,3,0,27,27,24,24" in path.read_text()
