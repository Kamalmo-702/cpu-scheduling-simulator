"""The shared simulation engine every scheduling algorithm is built on.

How it works (a discrete-event simulation over integer time):

    t = 0
    repeat until every process has completed:
        1. admit every process whose arrival time <= t into the ready queue
        2. if the ready queue is empty: the CPU is IDLE until the next arrival
        3. the algorithm SELECTS a process from the ready queue   (select())
        4. (optional) a context-switch slice of cs_time if the process changed
        5. the process runs until:
             - it finishes its burst, or
             - its quantum expires                   (Round Robin: run_limit())
             - a newly arrived process preempts it   (SRTF / preemptive Priority:
                                                      should_preempt())
        6. finished -> COMPLETE; otherwise it goes back to the ready queue

Each algorithm only answers a few questions:
    select()            which ready process gets the CPU next?
    run_limit()         how long may it run before it is forced off? (default: to completion)
    should_preempt()    must a new arrival take the CPU away? (default: never)

Every step is recorded as an Event with a plain-English reason (the "why"),
so the UI can replay the schedule and explain each decision.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from ..metrics import compute_metrics
from ..models import (
    CS,
    IDLE,
    Event,
    EventKind,
    GanttSlice,
    Process,
    ScheduleResult,
)


class SchedulingError(ValueError):
    """Raised when the input cannot be scheduled (empty list, bad values...)."""


class Scheduler(ABC):
    """Abstract base class: subclasses define the policy; the engine runs it."""

    #: short registry key ("fcfs", "sjf", ...)
    key: str = ""
    #: display name using the lectures' terminology
    name: str = ""
    #: Lecture classification: can the CPU be taken away from a running process?
    preemptive: bool = False
    #: Engine switch: re-check the choice whenever a new process arrives
    #: (True for SRTF and preemptive Priority; Round Robin preempts on the quantum instead)
    preempts_on_arrival: bool = False
    #: whether explanations should mention priorities
    uses_priority: bool = False

    # ------------------------------------------------------------------
    # Policy hooks (overridden by each algorithm)
    # ------------------------------------------------------------------
    @abstractmethod
    def select(self, ready: Sequence[Process], remaining: dict[str, int]) -> Process:
        """Choose the next process from the ready queue (given in queue order)."""

    @abstractmethod
    def explain_selection(
        self, chosen: Process, ready: Sequence[Process], remaining: dict[str, int]
    ) -> str:
        """One sentence explaining why `chosen` was selected (shown during playback)."""

    def run_limit(self, proc: Process, remaining: dict[str, int]) -> int:
        """Maximum time the process may run now. Default: until it completes."""
        return remaining[proc.pid]

    def should_preempt(
        self, running: Process, ready: Sequence[Process], remaining: dict[str, int]
    ) -> Process | None:
        """Called when processes arrive while `running` is on the CPU
        (only if preempts_on_arrival). Return the process that takes over, or None."""
        return None

    def explain_preemption(
        self, running: Process, newcomer: Process, remaining: dict[str, int]
    ) -> str:
        return f"{newcomer.pid} preempts {running.pid}; {running.pid} returns to the ready queue."

    @property
    def display_name(self) -> str:
        return self.name

    # ------------------------------------------------------------------
    # The engine
    # ------------------------------------------------------------------
    def schedule(self, processes: Sequence[Process], cs_time: int = 0) -> ScheduleResult:
        """Run the algorithm and return the Gantt chart, the event timeline and the metrics."""
        procs = validate_processes(processes)
        if not isinstance(cs_time, int) or cs_time < 0:
            raise SchedulingError("Context-switch time must be a whole number ≥ 0.")

        # Arrivals in "first come" order: arrival time, then listed order (Lec 3 p.11).
        pending = sorted(procs, key=lambda p: p.fcfs_key)
        remaining = {p.pid: p.burst for p in procs}
        ready: list[Process] = []       # the ready queue, in queue order
        completed: list[str] = []
        slices: list[GanttSlice] = []
        events: list[Event] = []
        t = 0
        last_pid: str | None = None      # last process that used the CPU
        running: str | None = None

        def record(kind: EventKind, pid: str | None, message: str) -> None:
            """Append an event holding a snapshot of the current state."""
            events.append(
                Event(
                    time=t,
                    kind=kind,
                    pid=pid,
                    message=message,
                    ready_queue=tuple(p.pid for p in ready),
                    running=running,
                    completed=tuple(completed),
                )
            )

        def admit_arrivals() -> None:
            """Move every process with arrival <= t into the ready queue (at the tail)."""
            while pending and pending[0].arrival <= t:
                p = pending.pop(0)
                ready.append(p)
                extra = f", priority {p.priority}" if self.uses_priority else ""
                record(
                    EventKind.ARRIVE,
                    p.pid,
                    f"{p.pid} arrives (burst {p.burst}{extra}) and joins the end of the ready queue.",
                )

        while len(completed) < len(procs):
            admit_arrivals()

            # --- CPU idle: nothing is ready, so wait for the next arrival (D6) ---
            if not ready:
                nxt = pending[0].arrival
                running = None
                record(EventKind.IDLE, None, f"Ready queue is empty, so the CPU is IDLE until t={nxt}.")
                slices.append(GanttSlice(IDLE, t, nxt))
                t = nxt
                continue

            # --- the algorithm's choice ------------------------------------------
            chosen = self.select(ready, remaining)
            reason = self.explain_selection(chosen, list(ready), remaining)
            ready.remove(chosen)

            # --- optional context-switch overhead (D2) ----------------------------
            if cs_time > 0 and last_pid is not None and last_pid != chosen.pid:
                running = None
                record(
                    EventKind.CONTEXT_SWITCH,
                    chosen.pid,
                    f"Context switch {last_pid} → {chosen.pid}: {cs_time} ms to save the old "
                    "PCB and load the new one (pure overhead, no useful work).",
                )
                slices.append(GanttSlice(CS, t, t + cs_time))
                t += cs_time
                admit_arrivals()

            # --- dispatch ----------------------------------------------------------
            running = chosen.pid
            record(EventKind.DISPATCH, chosen.pid, reason)
            start = t
            end = t + self.run_limit(chosen, remaining)
            preempted_by: Process | None = None

            # Step through every arrival that happens while the process runs, so the
            # timeline records it at the right time. Preemptive algorithms (SRTF,
            # preemptive Priority) also decide here whether the newcomer takes the CPU.
            while pending and pending[0].arrival < end:
                a = pending[0].arrival
                remaining[chosen.pid] -= a - t  # it ran until this arrival
                t = a
                admit_arrivals()
                if self.preempts_on_arrival:
                    preempted_by = self.should_preempt(chosen, ready, remaining)
                    if preempted_by is not None:
                        end = t
                        break
            remaining[chosen.pid] -= end - t
            t = end

            slices.append(GanttSlice(chosen.pid, start, end))
            last_pid = chosen.pid
            running = None

            # Arrivals exactly at `end` join the queue BEFORE a preempted process
            # goes back (decision D1: the new arrival comes first).
            admit_arrivals()

            if remaining[chosen.pid] == 0:
                completed.append(chosen.pid)
                record(EventKind.COMPLETE, chosen.pid, f"{chosen.pid} completes its burst at t={t}.")
            else:
                if preempted_by is not None:
                    msg = self.explain_preemption(chosen, preempted_by, remaining)
                else:
                    msg = (
                        f"Quantum expired: {chosen.pid} still needs {remaining[chosen.pid]} ms, "
                        "so it goes to the end of the ready queue."
                    )
                ready.append(chosen)
                record(EventKind.PREEMPT, chosen.pid, msg)

        result = ScheduleResult(
            algorithm=self.display_name,
            algorithm_key=self.key,
            processes=list(procs),
            slices=slices,
            events=events,
            quantum=getattr(self, "quantum", None),
            cs_time=cs_time,
        )
        compute_metrics(result)
        return result


def validate_processes(processes: Sequence[Process]) -> list[Process]:
    """Check the input and return it as a list. Raises SchedulingError with a clear message."""
    procs = list(processes)
    if not procs:
        raise SchedulingError("Add at least one process.")
    seen: set[str] = set()
    for p in procs:
        pid = str(p.pid).strip()
        if not pid:
            raise SchedulingError("Every process needs a PID.")
        if pid.upper() in (IDLE, CS):
            raise SchedulingError(f'"{pid}" is reserved for the Gantt chart; choose another PID.')
        if pid in seen:
            raise SchedulingError(f"Duplicate PID: {pid}.")
        seen.add(pid)
        for label, value in (("Arrival time", p.arrival), ("Burst time", p.burst), ("Priority", p.priority)):
            if not isinstance(value, int) or isinstance(value, bool):
                raise SchedulingError(f"{label} of {pid} must be a whole number.")
        if p.arrival < 0:
            raise SchedulingError(f"Arrival time of {pid} cannot be negative.")
        if p.burst <= 0:
            raise SchedulingError(f"Burst time of {pid} must be at least 1.")
    return procs


def fmt_queue(ready: Sequence[Process], values: dict[str, int] | None = None) -> str:
    """Format the ready queue for explanations, e.g. "P2(4), P3(1), P4(4)"."""
    if values is None:
        return ", ".join(p.pid for p in ready)
    return ", ".join(f"{p.pid}({values[p.pid]})" for p in ready)


def tie_note(chosen: Process, ready: Sequence[Process], key) -> str:
    """If other ready processes tie with `chosen` on `key`, explain the FCFS tie-break."""
    tied = [p for p in ready if key(p) == key(chosen) and p.pid != chosen.pid]
    if not tied:
        return ""
    names = ", ".join([chosen.pid] + [p.pid for p in tied])
    return f" Tie between {names}: broken by FCFS, so {chosen.pid} came first."
