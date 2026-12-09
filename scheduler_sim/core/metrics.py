"""Performance metrics, exactly as defined in the lectures.

Source: lecture 3 OS(1).pdf, pp. 6-8 (see docs/LECTURE_NOTES.md section 2).

    Completion time  CT  = end of the process's last slice on the Gantt chart
    Turnaround time  TAT = CT - AT   "from the time of submission to the time of completion"
    Waiting time     WT  = TAT - BT  "sum of all periods spent waiting in the ready queue"
    Response time    RT  = first time on CPU - AT  "from submission until the first response"
    CPU utilization      = busy time / total time (busy + idle)        -> maximize
    Throughput           = number of completed processes / time unit   -> maximize

Averages are kept as exact Fractions, so 17/3 stays 17/3. They are shown as
"5.67 (17/3)" (decision D3: the lecture's truncated "5.66" is also explained).
"""

from __future__ import annotations

from fractions import Fraction

from .models import CS, IDLE, Aggregates, ProcessMetrics, ScheduleResult


def compute_metrics(result: ScheduleResult) -> None:
    """Fill result.per_process and result.aggregates from the Gantt chart."""
    first_start: dict[str, int] = {}
    completion: dict[str, int] = {}
    busy = idle = cs_overhead = 0
    for s in result.slices:
        if s.pid == IDLE:
            idle += s.length
        elif s.pid == CS:
            cs_overhead += s.length
        else:
            busy += s.length
            first_start.setdefault(s.pid, s.start)
            completion[s.pid] = s.end  # slices are in time order, so the last one wins

    per: dict[str, ProcessMetrics] = {}
    for p in result.processes:
        ct = completion[p.pid]
        tat = ct - p.arrival        # TAT = CT - AT
        wt = tat - p.burst          # WT  = TAT - BT
        rt = first_start[p.pid] - p.arrival  # RT = first dispatch - AT
        per[p.pid] = ProcessMetrics(
            pid=p.pid,
            arrival=p.arrival,
            burst=p.burst,
            priority=p.priority,
            first_start=first_start[p.pid],
            completion=ct,
            turnaround=tat,
            waiting=wt,
            response=rt,
        )
    result.per_process = per

    n = len(per)
    makespan = max(completion.values())  # the schedule starts at t = 0 (D6)
    result.aggregates = Aggregates(
        avg_waiting=Fraction(sum(m.waiting for m in per.values()), n),
        avg_turnaround=Fraction(sum(m.turnaround for m in per.values()), n),
        avg_response=Fraction(sum(m.response for m in per.values()), n),
        makespan=makespan,
        busy_time=busy,
        idle_time=idle,
        cs_overhead=cs_overhead,
        cpu_utilization=Fraction(busy, makespan),
        throughput=Fraction(n, makespan),
        context_switches=count_context_switches(result),
    )


def count_context_switches(result: ScheduleResult) -> int:
    """Number of switches of the CPU from one process to a *different* process.

    Lec 2 p.11: a context switch is "the time needed by OS to switch the processor
    from a process to another". The first dispatch is not counted (no process is
    being switched out). P1 -> P1 (Round Robin when P1 is alone) is not a switch.
    An IDLE gap between two different processes still counts, because the state of
    the old process must be saved and the new one loaded (decision D2).
    """
    count = 0
    last: str | None = None
    for s in result.slices:
        if not s.is_process:
            continue
        if last is not None and s.pid != last:
            count += 1
        last = s.pid
    return count


# ----------------------------------------------------------------------
# Formatting helpers (shared by the UI, the PDF report and the explanations)
# ----------------------------------------------------------------------
def format_number(x: Fraction | int | float) -> str:
    """Show a value with at most 2 decimals, without trailing zeros: 7, 10.25, 5.67."""
    value = float(x)
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text if text != "-0" else "0"


def format_avg(x: Fraction) -> str:
    """Average shown as in decision D3: '5.67 (17/3)', or just '10.25' if exact."""
    x = Fraction(x)
    rounded = format_number(x)
    if Fraction(rounded) == x:
        return rounded
    return f"{rounded} ({x.numerator}/{x.denominator})"


def format_percent(x: Fraction) -> str:
    return f"{float(x) * 100:.1f}%"


def format_throughput(x: Fraction) -> str:
    """Processes per ms, e.g. '0.1 proc/ms'."""
    return f"{float(x):.3f}".rstrip("0").rstrip(".") + " proc/ms"
