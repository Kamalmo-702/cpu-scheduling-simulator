"""Shortest-Remaining-Time-First (SRTF), the preemptive version of SJF.

Lec 4.pdf, p. 6:
    "It is a preemptive version of the Shortest Job First."
    "It allows a new process to gain the processor if its execution time [is]
     less than the remaining time of the currently processing one."

"Less than" is strict: a newcomer whose burst EQUALS the remaining time does not
preempt. Ties among ready processes are broken by FCFS (decision D8).
"""

from __future__ import annotations

from collections.abc import Sequence

from ..models import Process
from .base import Scheduler, fmt_queue, tie_note


class SRTFScheduler(Scheduler):
    key = "srtf"
    name = "SRTF (Shortest Remaining Time First)"
    preemptive = True
    preempts_on_arrival = True

    def select(self, ready: Sequence[Process], remaining: dict[str, int]) -> Process:
        return min(ready, key=lambda p: (remaining[p.pid], p.fcfs_key))

    def should_preempt(self, running, ready, remaining):
        if not ready:
            return None
        best = self.select(ready, remaining)
        # Strictly less than the running process's remaining time (Lec 4 p.6).
        return best if remaining[best.pid] < remaining[running.pid] else None

    def explain_selection(self, chosen, ready, remaining) -> str:
        if len(ready) == 1:
            return f"SRTF: {chosen.pid} is the only ready process (remaining {remaining[chosen.pid]})."
        return (
            f"SRTF: remaining times are [{fmt_queue(ready, remaining)}]. The shortest remaining "
            f"time is {chosen.pid} ({remaining[chosen.pid]}), so it gets the CPU."
            + tie_note(chosen, ready, lambda p: remaining[p.pid])
        )

    def explain_preemption(self, running, newcomer, remaining) -> str:
        return (
            f"SRTF preemption: {newcomer.pid} needs {remaining[newcomer.pid]}, which is less than "
            f"{running.pid}'s remaining {remaining[running.pid]}, so {running.pid} goes back to the ready queue."
        )
