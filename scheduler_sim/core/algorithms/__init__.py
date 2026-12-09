"""Algorithm registry: build any scheduler from its key.

Required by the project sheet: FCFS, SJF/SJN and RR.
Bonus (covered in Lec 4/5, decision D4): SRTF, Priority (non-preemptive and preemptive).
"""

from __future__ import annotations

from .base import Scheduler, SchedulingError, validate_processes
from .fcfs import FCFSScheduler
from .priority import PriorityScheduler
from .round_robin import RoundRobinScheduler
from .sjn import SJFScheduler
from .srtf import SRTFScheduler

#: key -> (display label, required by project sheet?)
ALGORITHMS: dict[str, tuple[str, bool]] = {
    "fcfs": ("FCFS (First Come First Serviced)", True),
    "sjf": ("SJF (Shortest Job First / SJN)", True),
    "rr": ("Round Robin", True),
    "srtf": ("SRTF (Shortest Remaining Time First)", False),
    "priority_np": ("Priority (Non-preemptive)", False),
    "priority_p": ("Priority (Preemptive)", False),
}

REQUIRED_KEYS = [k for k, (_, req) in ALGORITHMS.items() if req]
ALL_KEYS = list(ALGORITHMS)


def make_scheduler(key: str, quantum: int = 2) -> Scheduler:
    """Create the scheduler for `key` (the quantum is only used by Round Robin)."""
    if key == "fcfs":
        return FCFSScheduler()
    if key == "sjf":
        return SJFScheduler()
    if key == "srtf":
        return SRTFScheduler()
    if key == "priority_np":
        return PriorityScheduler(preemptive=False)
    if key == "priority_p":
        return PriorityScheduler(preemptive=True)
    if key == "rr":
        return RoundRobinScheduler(quantum)
    raise SchedulingError(f"Unknown algorithm: {key}")


__all__ = [
    "ALGORITHMS",
    "ALL_KEYS",
    "REQUIRED_KEYS",
    "Scheduler",
    "SchedulingError",
    "make_scheduler",
    "validate_processes",
    "FCFSScheduler",
    "SJFScheduler",
    "SRTFScheduler",
    "PriorityScheduler",
    "RoundRobinScheduler",
]
