"""Edge cases, conventions decided in docs/LECTURE_NOTES.md section 5, and
invariants that must hold for ANY input (checked on random workloads)."""

import random
from fractions import Fraction

import pytest

from scheduler_sim.core.algorithms import ALL_KEYS, SchedulingError, make_scheduler
from scheduler_sim.core.models import CS, IDLE, EventKind, Process


def P(pid, arrival, burst, priority=0, order=0):
    return Process(pid, arrival, burst, priority, order)


def run(key, procs, quantum=2, cs_time=0):
    return make_scheduler(key, quantum).schedule(procs, cs_time=cs_time)


# ----------------------------------------------------------------- basics
@pytest.mark.parametrize("key", ALL_KEYS)
def test_single_process_arriving_late_shows_idle(key):
    r = run(key, [P("P1", 3, 5)])
    # Merge back-to-back blocks of the same process (RR draws each quantum separately,
    # as on Lec 5 slide 8).
    merged = []
    for pid, s, e in r.gantt_sequence():
        if merged and merged[-1][0] == pid and merged[-1][2] == s:
            merged[-1] = (pid, merged[-1][1], e)
        else:
            merged.append((pid, s, e))
    assert merged == [(IDLE, 0, 3), ("P1", 3, 8)]
    m = r.per_process["P1"]
    assert (m.completion, m.turnaround, m.waiting, m.response) == (8, 5, 0, 0)
    assert r.aggregates.cpu_utilization == Fraction(5, 8)
    assert r.aggregates.context_switches == 0


@pytest.mark.parametrize("key", ["fcfs", "sjf", "srtf", "priority_np", "priority_p", "rr"])
def test_identical_processes_are_served_in_listed_order(key):
    # Same arrival, same burst, same priority -> every tie-break falls back to FCFS (listed order).
    procs = [P("B", 0, 2, order=0), P("A", 0, 2, order=1), P("C", 0, 2, order=2)]
    r = run(key, procs, quantum=5)
    assert [s[0] for s in r.gantt_sequence()] == ["B", "A", "C"]


def test_idle_gaps_between_arrivals():
    procs = [P("P1", 0, 3, order=0), P("P2", 5, 2, order=1), P("P3", 6, 4, order=2), P("P4", 14, 2, order=3)]
    r = run("fcfs", procs)
    assert r.gantt_sequence() == [
        ("P1", 0, 3), (IDLE, 3, 5), ("P2", 5, 7), ("P3", 7, 11), (IDLE, 11, 14), ("P4", 14, 16)
    ]
    assert r.aggregates.idle_time == 5
    assert r.aggregates.cpu_utilization == Fraction(11, 16)
    assert r.aggregates.throughput == Fraction(4, 16)
    assert any(e.kind == EventKind.IDLE for e in r.events)


@pytest.mark.parametrize(
    "procs",
    [
        [P("P1", 0, 6, order=0), P("P2", 0, 8, order=1), P("P3", 0, 7, order=2), P("P4", 0, 3, order=3)],
        [P("P1", 0, 7, order=0), P("P2", 2, 4, order=1), P("P3", 4, 1, order=2), P("P4", 5, 4, order=3)],
    ],
)
def test_quantum_larger_than_every_burst_makes_rr_equal_fcfs(procs):
    assert run("rr", procs, quantum=100).gantt_sequence() == run("fcfs", procs).gantt_sequence()


def test_quantum_one():
    # Lec 5 example with Q=1: P2 finishes at 8, P3 at 9, P1 at 30.
    procs = [P("P1", 0, 24, order=0), P("P2", 0, 3, order=1), P("P3", 0, 3, order=2)]
    r = run("rr", procs, quantum=1)
    assert [s[0] for s in r.gantt_sequence()[:9]] == ["P1", "P2", "P3"] * 3
    assert all(s.length == 1 for s in r.slices)
    assert r.turnaround_times() == {"P1": 30, "P2": 8, "P3": 9}
    assert r.waiting_times() == {"P1": 6, "P2": 5, "P3": 6}


def test_smaller_quantum_means_more_context_switches():
    # Lec 5 slide 10: decreasing the quantum increases the number of context switches.
    procs = [P("P1", 0, 24, order=0), P("P2", 0, 3, order=1), P("P3", 0, 3, order=2)]
    counts = [run("rr", procs, quantum=q).aggregates.context_switches for q in (1, 2, 4, 30)]
    assert counts == sorted(counts, reverse=True)
    assert counts[1] == 6 and counts[2] == 3  # Q=2 and Q=4 lecture examples


# ----------------------------------------------------------- conventions
def test_rr_new_arrival_enters_queue_before_preempted_process():
    # Decision D1: at t=2 P1's quantum expires and P3 arrives; P3 is queued first.
    procs = [P("P1", 0, 5, order=0), P("P2", 0, 3, order=1), P("P3", 2, 2, order=2)]
    r = run("rr", procs, quantum=2)
    assert [s[0] for s in r.gantt_sequence()] == ["P1", "P2", "P3", "P1", "P2", "P1"]
    preempt_event = next(e for e in r.events if e.kind == EventKind.PREEMPT and e.time == 2)
    assert preempt_event.ready_queue == ("P2", "P3", "P1")


def test_rr_process_finishing_early_releases_cpu_immediately():
    # Lec 5 slide 7: with Q=4, P2 (burst 3) runs 4-7 and P3 starts at 7.
    procs = [P("P1", 0, 24, order=0), P("P2", 0, 3, order=1), P("P3", 0, 3, order=2)]
    assert run("rr", procs, quantum=4).gantt_sequence()[1:3] == [("P2", 4, 7), ("P3", 7, 10)]


def test_srtf_does_not_preempt_on_equal_time():
    # Lec 4 p.6: preempt only if the new burst is LESS THAN the remaining time.
    r = run("srtf", [P("P1", 0, 4, order=0), P("P2", 2, 2, order=1)])
    assert r.gantt_sequence() == [("P1", 0, 4), ("P2", 4, 6)]


def test_srtf_preempts_on_strictly_shorter_job():
    r = run("srtf", [P("P1", 0, 4, order=0), P("P2", 2, 1, order=1)])
    assert r.gantt_sequence() == [("P1", 0, 2), ("P2", 2, 3), ("P1", 3, 5)]


def test_preemptive_priority_needs_strictly_higher_priority():
    # Decision D7: equal priority does not preempt; a smaller number does.
    procs = [P("P1", 0, 5, 2, 0), P("P2", 1, 3, 2, 1), P("P3", 2, 1, 1, 2)]
    r = run("priority_p", procs)
    assert r.gantt_sequence() == [("P1", 0, 2), ("P3", 2, 3), ("P1", 3, 6), ("P2", 6, 9)]


def test_non_preemptive_priority_never_interrupts():
    procs = [P("P1", 0, 5, 2, 0), P("P3", 2, 1, 1, 1)]
    assert run("priority_np", procs).gantt_sequence() == [("P1", 0, 5), ("P3", 5, 6)]


# ---------------------------------------------------------- context switch
def test_context_switch_time_inserts_cs_slices():
    procs = [P("P1", 0, 24, order=0), P("P2", 0, 3, order=1), P("P3", 0, 3, order=2)]
    r = run("fcfs", procs, cs_time=1)
    assert r.gantt_sequence() == [("P1", 0, 24), (CS, 24, 25), ("P2", 25, 28), (CS, 28, 29), ("P3", 29, 32)]
    assert r.waiting_times() == {"P1": 0, "P2": 25, "P3": 29}
    assert r.aggregates.cs_overhead == 2
    assert r.aggregates.cpu_utilization == Fraction(30, 32)  # < 100% because of context switches (Lec 3 p.7)


def test_no_context_switch_when_same_process_continues():
    r = run("rr", [P("P1", 0, 6)], quantum=2, cs_time=1)
    assert r.gantt_sequence() == [("P1", 0, 2), ("P1", 2, 4), ("P1", 4, 6)]
    assert r.aggregates.context_switches == 0


def test_zero_context_switch_time_keeps_lecture_results():
    procs = [P("P1", 0, 24, order=0), P("P2", 0, 3, order=1), P("P3", 0, 3, order=2)]
    assert run("rr", procs, quantum=4, cs_time=0).waiting_times() == {"P1": 6, "P2": 4, "P3": 7}


# ------------------------------------------------------------ validation
@pytest.mark.parametrize(
    "procs, message",
    [
        ([], "at least one"),
        ([P("P1", 0, 3), P("P1", 1, 2)], "Duplicate"),
        ([P("P1", -1, 3)], "negative"),
        ([P("P1", 0, 0)], "at least 1"),
        ([P("IDLE", 0, 3)], "reserved"),
        ([P("", 0, 3)], "PID"),
    ],
)
def test_invalid_input_raises_clear_error(procs, message):
    with pytest.raises(SchedulingError, match=message):
        run("fcfs", procs)


@pytest.mark.parametrize("q", [0, -2])
def test_invalid_quantum(q):
    with pytest.raises(SchedulingError):
        make_scheduler("rr", q)


def test_unknown_algorithm():
    with pytest.raises(SchedulingError):
        make_scheduler("lottery")


# ------------------------------------------------------------ invariants
def random_workload(rng, n):
    return [
        P(f"P{i + 1}", rng.randint(0, 15), rng.randint(1, 9), rng.randint(1, 5), order=i)
        for i in range(n)
    ]


@pytest.mark.parametrize("seed", range(40))
@pytest.mark.parametrize("key", ALL_KEYS)
def test_invariants_on_random_workloads(key, seed):
    rng = random.Random(seed)
    procs = random_workload(rng, rng.randint(1, 7))
    cs_time = rng.choice([0, 0, 1])
    r = run(key, procs, quantum=rng.randint(1, 5), cs_time=cs_time)

    # The Gantt chart is contiguous from t=0 with no overlaps.
    t = 0
    for s in r.slices:
        assert s.start == t and s.end > s.start
        t = s.end
    assert t == r.aggregates.makespan

    by_pid = {p.pid: p for p in procs}
    for p in procs:
        mine = [s for s in r.slices if s.pid == p.pid]
        assert sum(s.length for s in mine) == p.burst          # runs exactly its burst
        assert mine[0].start >= p.arrival                      # never before arrival
        m = r.per_process[p.pid]
        assert m.turnaround == m.completion - m.arrival        # TAT = CT - AT
        assert m.waiting == m.turnaround - m.burst             # WT = TAT - BT
        assert m.waiting >= 0 and 0 <= m.response <= m.waiting

    # The CPU is never idle while a process is waiting.
    for s in r.slices:
        if s.pid == IDLE:
            assert all(by_pid[q].arrival >= s.end or r.per_process[q].completion <= s.start for q in by_pid)

    # Non-preemptive algorithms run each process in one piece (without CS).
    if key in ("fcfs", "sjf", "priority_np"):
        assert all(len([s for s in r.slices if s.pid == p.pid]) == 1 for p in procs)

    # The event timeline is in time order and ends with every process completed.
    times = [e.time for e in r.events]
    assert times == sorted(times)
    assert set(r.events[-1].completed) == set(by_pid)


@pytest.mark.parametrize("seed", range(30))
def test_sjf_gives_minimum_average_wt_when_all_arrive_together(seed):
    # Lec 4 p.5: SJF gives the minimum average waiting time for a set of processes.
    rng = random.Random(1000 + seed)
    procs = [P(f"P{i}", 0, rng.randint(1, 20), order=i) for i in range(rng.randint(2, 7))]
    sjf = run("sjf", procs).aggregates.avg_waiting
    for key in ("fcfs", "rr", "priority_np"):
        assert sjf <= run(key, procs, quantum=3).aggregates.avg_waiting


@pytest.mark.parametrize("key", ["X1", "X2"])
@pytest.mark.parametrize("algo", ["priority_np", "priority_p"])
def test_lecture_exercises_run(key, algo):
    from scheduler_sim.core.presets import PRESETS_BY_KEY

    r = run(algo, PRESETS_BY_KEY[key].processes)
    assert len(r.per_process) == len(PRESETS_BY_KEY[key].processes)
