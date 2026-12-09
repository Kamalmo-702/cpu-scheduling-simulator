"""Tests for the dashboard comparison logic and the practice-mode answer checker."""

from scheduler_sim.core.algorithms import ALL_KEYS, make_scheduler
from scheduler_sim.core.compare import KPIS, best_indices, run_all, summary_text
from scheduler_sim.core.practice import check_answer, correct_order, parse_order
from scheduler_sim.core.presets import PRESETS_BY_KEY


def test_best_algorithm_for_waiting_time_lec4_example():
    # Lec 4 pp.3-4: SJF (7) beats FCFS (10.25) on the same input.
    procs = PRESETS_BY_KEY["E3"].processes
    results = run_all(procs, ["fcfs", "sjf", "rr"], quantum=4)
    assert best_indices(results, KPIS[0]) == {1}
    text = summary_text(results)
    assert "SJF" in text and "convoy effect" in text


def test_kpi_direction():
    procs = PRESETS_BY_KEY["CONVOY"].processes
    results = run_all(procs, ALL_KEYS, quantum=3)
    cs = next(k for k in KPIS if k.key == "context_switches")
    util = next(k for k in KPIS if k.key == "cpu_utilization")
    assert not cs.higher_is_better and util.higher_is_better
    # FCFS never preempts, so it has the fewest context switches.
    assert 0 in best_indices(results, cs)
    # Every algorithm does the same work, so utilization ties for all of them.
    assert best_indices(results, util) == set(range(len(results)))


def test_summary_mentions_rr_quantum():
    results = run_all(PRESETS_BY_KEY["E1"].processes, ["fcfs", "rr"], quantum=4)
    assert "Q=4" in summary_text(results)


def test_practice_order_parsing():
    assert parse_order("p1, P3 -> p2 | P4", ["P1", "P2", "P3", "P4"]) == ["P1", "P3", "P2", "P4"]
    assert parse_order("P1 P1 IDLE P2", ["P1", "P2"]) == ["P1", "P2"]


def test_practice_correct_answer_scores_full_marks():
    r = make_scheduler("sjf").schedule(PRESETS_BY_KEY["E5"].processes)
    answers = {pid: {"completion": str(m.completion), "waiting": str(m.waiting), "turnaround": str(m.turnaround)}
               for pid, m in r.per_process.items()}
    fb = check_answer(r, "P1 P3 P2 P4", answers)
    assert fb.order_ok and fb.perfect and fb.total == 13


def test_practice_wrong_and_missing_cells():
    r = make_scheduler("sjf").schedule(PRESETS_BY_KEY["E5"].processes)
    fb = check_answer(r, "P1 P2 P3 P4", {"P1": {"completion": "7", "waiting": "1", "turnaround": "x"}})
    assert not fb.order_ok
    assert fb.cells[("P1", "completion")] is True
    assert fb.cells[("P1", "waiting")] is False
    assert fb.cells[("P1", "turnaround")] is False
    assert ("P2", "waiting") in fb.missing
    assert fb.score == 1


def test_rr_order_accepts_merged_quanta():
    r = make_scheduler("rr", 4).schedule(PRESETS_BY_KEY["E8"].processes)
    assert correct_order(r) == ["P1", "P2", "P3", "P1"]
    fb = check_answer(r, "P1 P2 P3 P1 P1 P1 P1 P1", {})
    assert fb.order_ok
