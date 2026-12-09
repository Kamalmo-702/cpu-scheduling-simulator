"""Priority scheduling (non-preemptive and preemptive).

Lec 4.pdf p. 9 / Lec 5 p. 2:
    "A priority number (integer) is associated with each process."
    "The CPU is allocated to the process with the highest priority (smallest integer).
     There are two types: preemptive, nonpreemptive."
Lec 4 p. 10: problem = starvation (infinite blocking); solution = aging.
Lec 4 p. 11: when all processes arrive at time 0, preemptive = non-preemptive.

Conventions the lectures leave open (decision D7): equal priorities -> FCFS;
preemption only when the newcomer's priority is STRICTLY higher (smaller number).
"""

from __future__ import annotations

from collections.abc import Sequence

from ..models import Process
from .base import Scheduler, fmt_queue, tie_note


class PriorityScheduler(Scheduler):
    uses_priority = True

    def __init__(self, preemptive: bool = False):
        self.preemptive = preemptive
        self.preempts_on_arrival = preemptive
        self.key = "priority_p" if preemptive else "priority_np"
        kind = "Preemptive" if preemptive else "Non-preemptive"
        self.name = f"Priority ({kind})"

    def select(self, ready: Sequence[Process], remaining: dict[str, int]) -> Process:
        # Smallest number = highest priority; ties -> FCFS.
        return min(ready, key=lambda p: (p.priority, p.fcfs_key))

    def should_preempt(self, running, ready, remaining):
        if not ready:
            return None
        best = self.select(ready, remaining)
        return best if best.priority < running.priority else None

    def explain_selection(self, chosen, ready, remaining) -> str:
        prios = {p.pid: p.priority for p in ready}
        how = "until it completes or a higher-priority process arrives" if self.preemptive else "to completion"
        if len(ready) == 1:
            return f"Priority: {chosen.pid} is the only ready process, so it runs {how}."
        return (
            f"Priority: ready priorities are [{fmt_queue(ready, prios)}]. The smallest number means "
            f"the highest priority, so {chosen.pid} (priority {chosen.priority}) runs {how}."
            + tie_note(chosen, ready, lambda p: p.priority)
        )

    def explain_preemption(self, running, newcomer, remaining) -> str:
        return (
            f"Priority preemption: {newcomer.pid} (priority {newcomer.priority}) has a higher priority than "
            f"{running.pid} (priority {running.priority}), so {running.pid} goes back to the ready queue "
            f"with {remaining[running.pid]} ms left."
        )
