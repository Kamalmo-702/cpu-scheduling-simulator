"""Data models shared by the algorithms, the metrics and the UI.

All times are integers in milliseconds, as in every lecture example
(docs/LECTURE_NOTES.md section 4). Using integers lets the metrics use exact
fractions, so the averages can be shown exactly as the lecture writes them,
for example (6+4+7)/3 = 17/3.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from enum import Enum

# Special "PIDs" used for non-process slices on the Gantt chart.
IDLE = "IDLE"  # the CPU has nothing in the ready queue (decision D6)
CS = "CS"      # context-switch overhead, only when cs_time > 0 (decision D2)


@dataclass(frozen=True)
class Process:
    """One process as entered by the user.

    pid      - name shown on the Gantt chart, e.g. "P1"
    arrival  - arrival time (the time the process enters the ready queue)
    burst    - CPU burst (execution) time
    priority - smaller integer = higher priority (Lec 4 p.9); only used by Priority
    order    - row position in the input table. It breaks ties between equal
               arrival times: Lec 3 p.11 shows that processes arriving together
               at time 0 are served in their *listed* order (P2, P3, P1), not by PID.
    color    - optional display colour (hex). The core ignores it; the UI may set it.
    """

    pid: str
    arrival: int
    burst: int
    priority: int = 0
    order: int = 0
    color: str | None = None

    @property
    def fcfs_key(self) -> tuple[int, int]:
        """Sort key for "first come first served": arrival time, then listed order."""
        return (self.arrival, self.order)


@dataclass(frozen=True)
class GanttSlice:
    """One block on the Gantt chart: `pid` occupies the CPU during [start, end)."""

    pid: str
    start: int
    end: int

    @property
    def length(self) -> int:
        return self.end - self.start

    @property
    def is_process(self) -> bool:
        return self.pid not in (IDLE, CS)


class EventKind(str, Enum):
    """The kinds of step recorded in the playback timeline."""

    ARRIVE = "arrive"      # process enters the ready queue
    DISPATCH = "dispatch"  # dispatcher gives the CPU to a process
    PREEMPT = "preempt"    # running process is taken off the CPU and goes back to ready
    COMPLETE = "complete"  # process finishes its burst (terminated)
    IDLE = "idle"          # ready queue empty, so the CPU waits for the next arrival
    CONTEXT_SWITCH = "context_switch"  # overhead slice (cs_time > 0)


@dataclass(frozen=True)
class Event:
    """One step of the simulation, with a full snapshot so playback can jump anywhere.

    message      - plain-English explanation of *why* this happened (educational)
    ready_queue  - PIDs in the ready queue right after this event, in queue order
    running      - PID on the CPU right after this event (None when idle)
    completed    - PIDs finished so far
    """

    time: int
    kind: EventKind
    pid: str | None
    message: str
    ready_queue: tuple[str, ...]
    running: str | None
    completed: tuple[str, ...]


@dataclass(frozen=True)
class ProcessMetrics:
    """Per-process results (formulas: docs/LECTURE_NOTES.md section 2)."""

    pid: str
    arrival: int
    burst: int
    priority: int
    first_start: int  # first time the process got the CPU
    completion: int   # CT
    turnaround: int   # TAT = CT - AT
    waiting: int      # WT  = TAT - BT
    response: int     # RT  = first_start - AT


@dataclass(frozen=True)
class Aggregates:
    """Whole-schedule results. Averages are exact Fractions (decision D3)."""

    avg_waiting: Fraction
    avg_turnaround: Fraction
    avg_response: Fraction
    makespan: int           # time of the last completion (the schedule starts at 0)
    busy_time: int          # time spent executing processes
    idle_time: int          # time in IDLE slices
    cs_overhead: int        # time in CS slices
    cpu_utilization: Fraction  # busy / makespan (0..1)
    throughput: Fraction       # processes completed per ms
    context_switches: int


@dataclass
class ScheduleResult:
    """Everything one algorithm run produces: chart, timeline and metrics."""

    algorithm: str              # display name, e.g. "Round Robin (Q=4)"
    algorithm_key: str          # registry key, e.g. "rr"
    processes: list[Process]
    slices: list[GanttSlice]
    events: list[Event]
    per_process: dict[str, ProcessMetrics] = field(default_factory=dict)
    aggregates: Aggregates | None = None
    quantum: int | None = None
    cs_time: int = 0

    # Helpers used by the tests and the UI ---------------------------------
    def gantt_sequence(self) -> list[tuple[str, int, int]]:
        """The Gantt chart as (pid, start, end) tuples."""
        return [(s.pid, s.start, s.end) for s in self.slices]

    def waiting_times(self) -> dict[str, int]:
        return {pid: m.waiting for pid, m in self.per_process.items()}

    def turnaround_times(self) -> dict[str, int]:
        return {pid: m.turnaround for pid, m in self.per_process.items()}

    def snapshot_at(self, t: float) -> Event | None:
        """The last event with time <= t: the state shown during playback at time t."""
        last = None
        for ev in self.events:
            if ev.time <= t:
                last = ev
            else:
                break
        return last
