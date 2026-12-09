"""Educational text: step-by-step formula breakdowns written the way the slides do.

The lecture slides compute results like this (Lec 3 p. 10):
    "average waiting time = (0+24+27)/3 = 17 milliseconds"
These helpers produce the same style for any schedule, so students can check each
number by hand. The decision explanations themselves ("why was P3 chosen?") are
produced by each algorithm and stored in the event timeline (Event.message).
"""

from __future__ import annotations

from .metrics import format_avg, format_number, format_percent
from .models import ProcessMetrics, ScheduleResult


def tat_formula(m: ProcessMetrics) -> str:
    """'TAT = CT − AT = 12 − 2 = 10'."""
    return f"TAT = CT − AT = {m.completion} − {m.arrival} = {m.turnaround}"


def wt_formula(m: ProcessMetrics) -> str:
    """'WT = TAT − BT = 10 − 4 = 6'."""
    return f"WT = TAT − BT = {m.turnaround} − {m.burst} = {m.waiting}"


def rt_formula(m: ProcessMetrics) -> str:
    """'RT = first start − AT = 8 − 2 = 6'."""
    return f"RT = first start − AT = {m.first_start} − {m.arrival} = {m.response}"


def average_formula(label: str, values: list[int], avg) -> str:
    """'Average WT = (6+4+7)/3 = 5.67 (17/3) ms', the same layout as the slides."""
    terms = "+".join(str(v) for v in values)
    return f"Average {label} = ({terms})/{len(values)} = {format_avg(avg)} ms"


def process_breakdown(result: ScheduleResult) -> list[dict[str, str]]:
    """One row per process (in input order) with its three formula strings."""
    rows = []
    for p in result.processes:
        m = result.per_process[p.pid]
        rows.append({"pid": p.pid, "tat": tat_formula(m), "wt": wt_formula(m), "rt": rt_formula(m)})
    return rows


def summary_lines(result: ScheduleResult) -> list[str]:
    """The averages and system-level metrics, each one written as a formula."""
    order = [p.pid for p in result.processes]
    per = result.per_process
    agg = result.aggregates
    assert agg is not None
    lines = [
        average_formula("WT", [per[p].waiting for p in order], agg.avg_waiting),
        average_formula("TAT", [per[p].turnaround for p in order], agg.avg_turnaround),
        average_formula("RT", [per[p].response for p in order], agg.avg_response),
        (
            f"CPU utilization = busy / total = {agg.busy_time} / {agg.makespan} = "
            f"{format_percent(agg.cpu_utilization)}"
            + (f"  (idle {agg.idle_time} ms" if agg.idle_time else "")
            + (f", context-switch overhead {agg.cs_overhead} ms" if agg.cs_overhead else "")
            + (")" if agg.idle_time or agg.cs_overhead else "")
        ),
        (
            f"Throughput = processes / total time = {len(order)} / {agg.makespan} = "
            f"{format_number(agg.throughput)} processes per ms"
        ),
        f"Context switches (process → different process) = {agg.context_switches}",
    ]
    return lines
