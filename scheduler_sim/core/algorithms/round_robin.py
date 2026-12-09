"""Round Robin (RR) with a configurable quantum.

Lec 5 (ppt), slide 6:
    "Allocate the CPU for one Quantum time (also called time slice) Q to each
     process in the ready queue."
    "This scheme is repeated until all processes are finished."
    "A new process is added to the end of the ready queue."
Lec 5 slide 10: a smaller quantum means more context switches and a slower system.

Rules the engine applies:
  * The process at the head of the ready queue runs for min(Q, remaining).
  * If it finishes early, the CPU goes to the next process immediately
    (Lec 5 slide 7: P2 runs 4-7 with Q=4 because its burst is 3).
  * If its quantum expires, it goes to the END of the ready queue. A process that
    arrives at that same instant is queued first (decision D1).
  * Even when a process is alone, each quantum is drawn as a separate block, as
    on Lec 5 slide 8 (P1 | P1 | P1 ...). P1 -> P1 is not a context switch.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..models import Process
from .base import Scheduler, SchedulingError, fmt_queue


class RoundRobinScheduler(Scheduler):
    key = "rr"
    preemptive = True           # the quantum timer takes the CPU away
    preempts_on_arrival = False  # but a new arrival never does

    def __init__(self, quantum: int = 2):
        if not isinstance(quantum, int) or isinstance(quantum, bool) or quantum < 1:
            raise SchedulingError("The time quantum Q must be a whole number ≥ 1.")
        self.quantum = quantum

    @property
    def name(self) -> str:  # type: ignore[override]
        return f"Round Robin (Q={self.quantum})"

    def select(self, ready: Sequence[Process], remaining: dict[str, int]) -> Process:
        return ready[0]  # FIFO: head of the ready queue

    def run_limit(self, proc: Process, remaining: dict[str, int]) -> int:
        return min(self.quantum, remaining[proc.pid])

    def explain_selection(self, chosen, ready, remaining) -> str:
        left = remaining[chosen.pid]
        run = min(self.quantum, left)
        queue = f"the ready queue is [{fmt_queue(ready)}], so " if len(ready) > 1 else ""
        if left <= self.quantum:
            tail = f"It needs only {left} ms (≤ Q={self.quantum}), so it finishes in this turn."
        else:
            tail = f"It runs one quantum (Q={self.quantum}) and will still need {left - run} ms."
        return f"RR: {queue}{chosen.pid} at the head gets the CPU. {tail}"
