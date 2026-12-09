"""First Come First Serviced (FCFS).

Lecture 3 OS(1).pdf, p. 9:
    "The process that comes first will be executed first."  -  Not preemptive.

The ready queue is a plain FIFO queue. Processes arriving at the same time are
served in their listed order (Lec 3 p. 11: arrival order P2, P3, P1 at time 0).
Weakness: the convoy effect (Lec 3 p. 12).
"""

from __future__ import annotations

from collections.abc import Sequence

from ..models import Process
from .base import Scheduler, fmt_queue


class FCFSScheduler(Scheduler):
    key = "fcfs"
    name = "FCFS (First Come First Serviced)"
    preemptive = False

    def select(self, ready: Sequence[Process], remaining: dict[str, int]) -> Process:
        # The ready queue already holds processes in arrival order, so take the head.
        return ready[0]

    def explain_selection(self, chosen, ready, remaining) -> str:
        if len(ready) == 1:
            return f"FCFS: {chosen.pid} is the only process in the ready queue, so it runs to completion ({chosen.burst} ms)."
        return (
            f"FCFS: the ready queue is [{fmt_queue(ready)}]. {chosen.pid} is at the head "
            f"(arrived first, at t={chosen.arrival}), so it runs to completion ({chosen.burst} ms)."
        )
