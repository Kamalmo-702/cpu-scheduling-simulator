"""Shortest-Job-First (SJF), the project sheet's "Shortest Job Next (SJN)".

Lec 4.pdf, p. 2:
    "When CPU is available, it will be assigned to the process with the smallest
     CPU burst (non preemptive)."
    "If two processes have the same next CPU burst, FCFS is used."

Why it minimises the average waiting time (Lec 4 p. 5): moving a short process
before a long one decreases the short one's waiting time more than it increases
the long one's.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..models import Process
from .base import Scheduler, fmt_queue, tie_note


class SJFScheduler(Scheduler):
    key = "sjf"
    name = "SJF (Shortest Job First / SJN)"
    preemptive = False

    def select(self, ready: Sequence[Process], remaining: dict[str, int]) -> Process:
        # Smallest burst; ties -> FCFS (arrival time, then listed order).
        return min(ready, key=lambda p: (p.burst, p.fcfs_key))

    def explain_selection(self, chosen, ready, remaining) -> str:
        bursts = {p.pid: p.burst for p in ready}
        if len(ready) == 1:
            return f"SJF: {chosen.pid} is the only ready process, so it runs to completion ({chosen.burst} ms)."
        return (
            f"SJF: ready bursts are [{fmt_queue(ready, bursts)}]. The smallest CPU burst is "
            f"{chosen.pid} ({chosen.burst}), so it runs to completion (non-preemptive)."
            + tie_note(chosen, ready, lambda p: p.burst)
        )
