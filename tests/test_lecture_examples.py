"""Every worked example from the lectures must be reproduced EXACTLY:
Gantt chart order and boundaries, WT and TAT per process, and the average WT.

Reference table: docs/LECTURE_NOTES.md section 4.
"""

from fractions import Fraction

import pytest

from scheduler_sim.core.algorithms import make_scheduler
from scheduler_sim.core.models import Process
from scheduler_sim.core.presets import PRESETS_BY_KEY


def P(pid, arrival, burst, priority=0, order=0):
    return Process(pid, arrival, burst, priority, order)


def run(key, procs, quantum=2):
    return make_scheduler(key, quantum).schedule(procs)


def check(result, gantt, wt, tat, avg_wt):
    assert result.gantt_sequence() == gantt
    assert result.waiting_times() == wt
    assert result.turnaround_times() == tat
    assert result.aggregates.avg_waiting == Fraction(avg_wt)


E1 = [P("P1", 0, 24, order=0), P("P2", 0, 3, order=1), P("P3", 0, 3, order=2)]
E3 = [P("P1", 0, 6, order=0), P("P2", 0, 8, order=1), P("P3", 0, 7, order=2), P("P4", 0, 3, order=3)]
E5 = [P("P1", 0, 7, order=0), P("P2", 2, 4, order=1), P("P3", 4, 1, order=2), P("P4", 5, 4, order=3)]
E7 = [P("P1", 0, 10, 3, 0), P("P2", 0, 1, 1, 1), P("P3", 0, 2, 4, 2), P("P4", 0, 1, 5, 3), P("P5", 0, 5, 2, 4)]


def test_e1_fcfs_order_p1_p2_p3():
    # lecture 3 OS(1).pdf, page 10: FCFS, P1=24, P2=3, P3=3, all at time 0.
    # Gantt: P1 0-24, P2 24-27, P3 27-30. Avg WT = (0+24+27)/3 = 17 ms.
    check(run("fcfs", E1),
          [("P1", 0, 24), ("P2", 24, 27), ("P3", 27, 30)],
          {"P1": 0, "P2": 24, "P3": 27}, {"P1": 24, "P2": 27, "P3": 30}, 17)


def test_e2_fcfs_order_p2_p3_p1():
    # lecture 3 OS(1).pdf, page 11: same processes arriving in the order P2, P3, P1 at 0.
    # Gantt: P2 0-3, P3 3-6, P1 6-30. Avg WT = (6+0+3)/3 = 3 ms.
    procs = [P("P2", 0, 3, order=0), P("P3", 0, 3, order=1), P("P1", 0, 24, order=2)]
    check(run("fcfs", procs),
          [("P2", 0, 3), ("P3", 3, 6), ("P1", 6, 30)],
          {"P1": 6, "P2": 0, "P3": 3}, {"P1": 30, "P2": 3, "P3": 6}, 3)


def test_e3_fcfs_four_processes():
    # Lec 4.pdf, page 3: FCFS, P1=6, P2=8, P3=7, P4=3, all at time 0.
    # Avg WT = (0+6+14+21)/4 = 10.25 ms.
    check(run("fcfs", E3),
          [("P1", 0, 6), ("P2", 6, 14), ("P3", 14, 21), ("P4", 21, 24)],
          {"P1": 0, "P2": 6, "P3": 14, "P4": 21}, {"P1": 6, "P2": 14, "P3": 21, "P4": 24},
          Fraction(41, 4))


def test_e4_sjf_four_processes():
    # Lec 4.pdf, page 4: SJF on the same input. Gantt: P4 0-3, P1 3-9, P3 9-16, P2 16-24.
    # Avg WT = (3+16+9+0)/4 = 7 ms.
    check(run("sjf", E3),
          [("P4", 0, 3), ("P1", 3, 9), ("P3", 9, 16), ("P2", 16, 24)],
          {"P1": 3, "P2": 16, "P3": 9, "P4": 0}, {"P1": 9, "P2": 24, "P3": 16, "P4": 3}, 7)


def test_e5_sjf_with_arrival_times():
    # Lec 4.pdf, page 7: SJF (non-preemptive), P1 7@0, P2 4@2, P3 1@4, P4 4@5.
    # Gantt: P1 0-7, P3 7-8, P2 8-12, P4 12-16 (P2/P4 tie on burst 4, FCFS -> P2).
    # Avg WT = (0+6+3+7)/4 = 4 ms.
    check(run("sjf", E5),
          [("P1", 0, 7), ("P3", 7, 8), ("P2", 8, 12), ("P4", 12, 16)],
          {"P1": 0, "P2": 6, "P3": 3, "P4": 7}, {"P1": 7, "P2": 10, "P3": 4, "P4": 11}, 4)


def test_e6_srtf_with_arrival_times():
    # Lec 4.pdf, page 8: SRTF on the same input.
    # Gantt: P1 0-2, P2 2-4, P3 4-5, P2 5-7, P4 7-11, P1 11-16. Avg WT = (9+1+0+2)/4 = 3 ms.
    check(run("srtf", E5),
          [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P2", 5, 7), ("P4", 7, 11), ("P1", 11, 16)],
          {"P1": 9, "P2": 1, "P3": 0, "P4": 2}, {"P1": 16, "P2": 5, "P3": 1, "P4": 6}, 3)


@pytest.mark.parametrize("key", ["priority_np", "priority_p"])
def test_e7_priority_all_at_zero(key):
    # Lec 4.pdf, page 11 (identical slide in Lec 5, slide 4): priority, all at time 0.
    # Gantt: P2 0-1, P5 1-6, P1 6-16, P3 16-18, P4 18-19. Avg WT = (6+0+16+18+1)/5 = 8.2 ms.
    # Slide note: "preemptive scheduling = non-preemptive as all processes arrive at time 0"
    # -> both variants must give the same answer.
    check(run(key, E7),
          [("P2", 0, 1), ("P5", 1, 6), ("P1", 6, 16), ("P3", 16, 18), ("P4", 18, 19)],
          {"P1": 6, "P2": 0, "P3": 16, "P4": 18, "P5": 1},
          {"P1": 16, "P2": 1, "P3": 18, "P4": 19, "P5": 6}, Fraction(41, 5))


def test_e8_round_robin_q4():
    # Lec 5 (ppt), slide 7: RR with Q=4. Gantt: P1 0-4, P2 4-7, P3 7-10, then P1 in
    # 4-ms blocks to 30. Avg WT = (6+4+7)/3 = 17/3 (the slide writes the truncated "5.66").
    gantt = [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10)] + [("P1", t, t + 4) for t in range(10, 30, 4)]
    check(run("rr", E1, quantum=4), gantt,
          {"P1": 6, "P2": 4, "P3": 7}, {"P1": 30, "P2": 7, "P3": 10}, Fraction(17, 3))


def test_e9_round_robin_q2():
    # Lec 5 (ppt), slide 8: RR with Q=2. Gantt: P1 P2 P3 P1 P2 P3 at 0,2,4,6,8,9,10,
    # then P1 in 2-ms blocks to 30. Avg WT = (6+6+7)/3 = 6.33 ms.
    gantt = [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 6), ("P1", 6, 8), ("P2", 8, 9), ("P3", 9, 10)]
    gantt += [("P1", t, t + 2) for t in range(10, 30, 2)]
    check(run("rr", E1, quantum=2), gantt,
          {"P1": 6, "P2": 6, "P3": 7}, {"P1": 30, "P2": 9, "P3": 10}, Fraction(19, 3))


@pytest.mark.parametrize("key", ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9"])
def test_presets_match_their_lecture_answers(key):
    # The presets shown in the app carry the slide answers; they must agree with the simulator.
    preset = PRESETS_BY_KEY[key]
    result = run(preset.algorithm, preset.processes, preset.quantum)
    assert result.gantt_sequence() == preset.expected.gantt
    assert result.waiting_times() == preset.expected.waiting
    assert result.turnaround_times() == preset.expected.turnaround
    # The slide's average, as printed (it truncates 17/3 to 5.66), is within 0.01 of the exact one.
    assert abs(float(result.aggregates.avg_waiting) - float(preset.expected.avg_waiting_text)) < 0.01
