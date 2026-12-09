"""Ready-made inputs: every worked example from the lectures, plus demo scenarios.

Each lecture preset stores the lecture's own answer (`expected`), so the app can
show "Lecture says … / Simulator says … ✓" and the unit tests can assert that
both agree. Full table: docs/LECTURE_NOTES.md section 4.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import Process


@dataclass(frozen=True)
class Expected:
    """The answer printed on the lecture slide."""

    gantt: list[tuple[str, int, int]]
    waiting: dict[str, int]
    turnaround: dict[str, int]
    avg_waiting_text: str  # exactly as written on the slide, e.g. "5.66"


@dataclass(frozen=True)
class Preset:
    key: str
    title: str
    description: str
    processes: list[Process]
    algorithm: str              # suggested algorithm key
    quantum: int = 2
    source: str = ""            # lecture file + page
    expected: Expected | None = None  # None = no answer in the lecture
    is_lecture_exercise: bool = False
    tags: list[str] = field(default_factory=list)


def _procs(rows: list[tuple]) -> list[Process]:
    """rows: (pid, arrival, burst[, priority]). The row index becomes the listed order."""
    out = []
    for i, r in enumerate(rows):
        pid, arrival, burst = r[0], r[1], r[2]
        prio = r[3] if len(r) > 3 else 0
        out.append(Process(pid, arrival, burst, prio, order=i))
    return out


_E1 = [("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)]
_E3 = [("P1", 0, 6), ("P2", 0, 8), ("P3", 0, 7), ("P4", 0, 3)]
_E5 = [("P1", 0, 7), ("P2", 2, 4), ("P3", 4, 1), ("P4", 5, 4)]
_E7 = [("P1", 0, 10, 3), ("P2", 0, 1, 1), ("P3", 0, 2, 4), ("P4", 0, 1, 5), ("P5", 0, 5, 2)]

_RR_Q2_GANTT = [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 6), ("P1", 6, 8), ("P2", 8, 9), ("P3", 9, 10)] + [
    ("P1", t, t + 2) for t in range(10, 30, 2)
]

PRESETS: list[Preset] = [
    Preset(
        "E1", "Lecture: FCFS, P1 P2 P3 at time 0",
        "The classic convoy-effect example: the long job P1 arrives first.",
        _procs(_E1), "fcfs", source="lecture 3 OS(1).pdf, p. 10",
        expected=Expected([("P1", 0, 24), ("P2", 24, 27), ("P3", 27, 30)],
                          {"P1": 0, "P2": 24, "P3": 27}, {"P1": 24, "P2": 27, "P3": 30}, "17"),
        tags=["lecture", "fcfs"],
    ),
    Preset(
        "E2", "Lecture: FCFS, arrival order P2 P3 P1",
        "Same processes, but the short jobs come first, so the average WT drops from 17 to 3.",
        _procs([("P2", 0, 3), ("P3", 0, 3), ("P1", 0, 24)]), "fcfs", source="lecture 3 OS(1).pdf, p. 11",
        expected=Expected([("P2", 0, 3), ("P3", 3, 6), ("P1", 6, 30)],
                          {"P1": 6, "P2": 0, "P3": 3}, {"P1": 30, "P2": 3, "P3": 6}, "3"),
        tags=["lecture", "fcfs"],
    ),
    Preset(
        "E3", "Lecture: FCFS, 4 processes at time 0",
        "Lec 4 compares FCFS against SJF on the same four processes.",
        _procs(_E3), "fcfs", source="Lec 4.pdf, p. 3",
        expected=Expected([("P1", 0, 6), ("P2", 6, 14), ("P3", 14, 21), ("P4", 21, 24)],
                          {"P1": 0, "P2": 6, "P3": 14, "P4": 21},
                          {"P1": 6, "P2": 14, "P3": 21, "P4": 24}, "10.25"),
        tags=["lecture", "fcfs"],
    ),
    Preset(
        "E4", "Lecture: SJF, 4 processes at time 0",
        "Shortest burst first: the average WT falls from 10.25 (FCFS) to 7.",
        _procs(_E3), "sjf", source="Lec 4.pdf, p. 4",
        expected=Expected([("P4", 0, 3), ("P1", 3, 9), ("P3", 9, 16), ("P2", 16, 24)],
                          {"P1": 3, "P2": 16, "P3": 9, "P4": 0},
                          {"P1": 9, "P2": 24, "P3": 16, "P4": 3}, "7"),
        tags=["lecture", "sjf"],
    ),
    Preset(
        "E5", "Lecture: SJF with arrival times",
        "Non-preemptive: P1 keeps the CPU until t=7 even though shorter jobs arrive.",
        _procs(_E5), "sjf", source="Lec 4.pdf, p. 7",
        expected=Expected([("P1", 0, 7), ("P3", 7, 8), ("P2", 8, 12), ("P4", 12, 16)],
                          {"P1": 0, "P2": 6, "P3": 3, "P4": 7},
                          {"P1": 7, "P2": 10, "P3": 4, "P4": 11}, "4"),
        tags=["lecture", "sjf"],
    ),
    Preset(
        "E6", "Lecture: SRTF with arrival times",
        "Same input as E5, but preemptive: the average WT drops from 4 to 3.",
        _procs(_E5), "srtf", source="Lec 4.pdf, p. 8",
        expected=Expected([("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P2", 5, 7), ("P4", 7, 11), ("P1", 11, 16)],
                          {"P1": 9, "P2": 1, "P3": 0, "P4": 2},
                          {"P1": 16, "P2": 5, "P3": 1, "P4": 6}, "3"),
        tags=["lecture", "srtf"],
    ),
    Preset(
        "E7", "Lecture: Priority, 5 processes at time 0",
        "Smallest number = highest priority. With everything arriving at 0, the preemptive and non-preemptive schedules are the same.",
        _procs(_E7), "priority_np", source="Lec 4.pdf, p. 11 (= Lec 5, slide 4)",
        expected=Expected([("P2", 0, 1), ("P5", 1, 6), ("P1", 6, 16), ("P3", 16, 18), ("P4", 18, 19)],
                          {"P1": 6, "P2": 0, "P3": 16, "P4": 18, "P5": 1},
                          {"P1": 16, "P2": 1, "P3": 18, "P4": 19, "P5": 6}, "8.2"),
        tags=["lecture", "priority"],
    ),
    Preset(
        "E8", "Lecture: Round Robin Q=4",
        "Each process gets 4 ms in turn. P2 and P3 finish within their first quantum.",
        _procs(_E1), "rr", quantum=4, source="Lec 5 (ppt), slide 7",
        expected=Expected([("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10)] + [("P1", t, t + 4) for t in range(10, 30, 4)],
                          {"P1": 6, "P2": 4, "P3": 7}, {"P1": 30, "P2": 7, "P3": 10}, "5.66"),
        tags=["lecture", "rr"],
    ),
    Preset(
        "E9", "Lecture: Round Robin Q=2",
        "A smaller quantum means more switches: the average WT rises to 6.33.",
        _procs(_E1), "rr", quantum=2, source="Lec 5 (ppt), slide 8",
        expected=Expected(_RR_Q2_GANTT, {"P1": 6, "P2": 6, "P3": 7}, {"P1": 30, "P2": 9, "P3": 10}, "6.33"),
        tags=["lecture", "rr"],
    ),
    Preset(
        "X1", "Lecture exercise: Priority, 6 processes (Lec 4)",
        "Unsolved exercise: schedule with preemptive and non-preemptive priority. "
        "The answer is computed by the simulator; the lecture gives none.",
        _procs([("P1", 0, 5, 3), ("P2", 2, 9, 4), ("P3", 3, 4, 1), ("P4", 5, 2, 2), ("P5", 6, 1, 5), ("P6", 8, 8, 2)]),
        "priority_p", source="Lec 4.pdf, p. 13", is_lecture_exercise=True, tags=["exercise", "priority"],
    ),
    Preset(
        "X2", "Lecture exercise: Priority, 5 processes (Lec 5)",
        "Unsolved exercise: schedule with preemptive and non-preemptive priority. "
        "The answer is computed by the simulator; the lecture gives none.",
        _procs([("P1", 0, 5, 3), ("P2", 2, 6, 1), ("P3", 5, 4, 2), ("P4", 7, 2, 5), ("P5", 9, 5, 4)]),
        "priority_p", source="Lec 5 (ppt), slide 5", is_lecture_exercise=True, tags=["exercise", "priority"],
    ),
    Preset(
        "CONVOY", "Demo: Convoy effect",
        "One very long job arrives just before many short ones. Compare FCFS with SJF/RR "
        "(Lec 3 p.12: 'all other processes must wait for the big process').",
        _procs([("P1", 0, 30), ("P2", 1, 2), ("P3", 1, 3), ("P4", 2, 1), ("P5", 2, 2), ("P6", 3, 1)]),
        "fcfs", quantum=3, tags=["demo"],
    ),
    Preset(
        "SHORT", "Demo: All short jobs",
        "Similar short bursts: every algorithm performs almost the same, and RR adds switches.",
        _procs([("P1", 0, 2), ("P2", 0, 3), ("P3", 1, 2), ("P4", 2, 3), ("P5", 3, 2)]),
        "rr", quantum=2, tags=["demo"],
    ),
    Preset(
        "IDLE", "Demo: CPU idle gaps",
        "Processes arrive with gaps, so the CPU goes IDLE and utilization drops below 100%.",
        _procs([("P1", 0, 3), ("P2", 5, 2), ("P3", 6, 4), ("P4", 14, 2)]),
        "fcfs", tags=["demo"],
    ),
]

PRESETS_BY_KEY = {p.key: p for p in PRESETS}
