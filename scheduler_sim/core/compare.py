"""Compare several algorithms on the same input (used by the Dashboard and the report).

KPIs and whether higher or lower is better follow Lec 3 p. 8:
    maximize CPU utilization and throughput;
    minimize turnaround, waiting and response time.
Context switches are pure overhead (Lec 2 p. 11), so fewer is better.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .algorithms import make_scheduler
from .metrics import format_avg, format_percent, format_throughput
from .models import Process, ScheduleResult


@dataclass(frozen=True)
class KPI:
    key: str
    label: str
    higher_is_better: bool
    tooltip: str

    def value(self, r: ScheduleResult) -> Fraction:
        return Fraction(getattr(r.aggregates, self.key))

    def fmt(self, r: ScheduleResult) -> str:
        v = getattr(r.aggregates, self.key)
        if self.key == "cpu_utilization":
            return format_percent(v)
        if self.key == "throughput":
            return format_throughput(v)
        if self.key == "context_switches":
            return str(v)
        return format_avg(v) + " ms"


KPIS = [
    KPI("avg_waiting", "Avg Waiting Time", False,
        "Average time spent waiting in the ready queue: WT = TAT − BT (Lec 3 p.7). Lower is better."),
    KPI("avg_turnaround", "Avg Turnaround Time", False,
        "Average time from submission to completion: TAT = CT − AT (Lec 3 p.7). Lower is better."),
    KPI("avg_response", "Avg Response Time", False,
        "Average time from submission until the first time on the CPU (Lec 3 p.7). Lower is better."),
    KPI("cpu_utilization", "CPU Utilization", True,
        "Busy time / total time (Lec 3 p.6). Higher is better."),
    KPI("throughput", "Throughput", True,
        "Processes completed per time unit (Lec 3 p.7). Higher is better."),
    KPI("context_switches", "Context Switches", False,
        "Switches from one process to another: pure overhead (Lec 2 p.11). Fewer is better."),
]


def run_all(processes: list[Process], keys: list[str], quantum: int, cs_time: int = 0) -> list[ScheduleResult]:
    return [make_scheduler(k, quantum).schedule(processes, cs_time=cs_time) for k in keys]


def best_indices(results: list[ScheduleResult], kpi: KPI) -> set[int]:
    """Indices of the result(s) with the best value (all of them on a tie)."""
    values = [kpi.value(r) for r in results]
    target = max(values) if kpi.higher_is_better else min(values)
    return {i for i, v in enumerate(values) if v == target}


def summary_text(results: list[ScheduleResult]) -> str:
    """A short auto-generated explanation of which algorithm did best and why."""
    if not results:
        return ""
    names = [r.algorithm for r in results]
    kpi_wt, kpi_tat, kpi_cs = KPIS[0], KPIS[1], KPIS[5]
    best_wt = best_indices(results, kpi_wt)
    best_tat = best_indices(results, kpi_tat)
    lines: list[str] = []

    def join(idx: set[int]) -> str:
        return " and ".join(names[i] for i in sorted(idx))

    i0 = min(best_wt)
    lines.append(
        f"• Lowest average waiting time: {join(best_wt)} "
        f"({format_avg(results[i0].aggregates.avg_waiting)} ms)."
    )
    j0 = min(best_tat)
    lines.append(
        f"• Lowest average turnaround time: {join(best_tat)} "
        f"({format_avg(results[j0].aggregates.avg_turnaround)} ms)."
    )

    keys = [r.algorithm_key for r in results]
    by_key = {r.algorithm_key: r for r in results}
    if "fcfs" in by_key and "sjf" in by_key:
        f, s = by_key["fcfs"].aggregates.avg_waiting, by_key["sjf"].aggregates.avg_waiting
        if f > s:
            lines.append(
                f"• FCFS waits {format_avg(f - s)} ms longer on average than SJF. A long job "
                "near the front makes the short jobs wait behind it: the convoy effect (Lec 3 p.12)."
            )
        elif f == s:
            lines.append("• FCFS and SJF tie here: the jobs already arrive roughly in shortest-first order.")
    shortest_first_wins = any(k in by_key and keys.index(k) in best_wt for k in ("sjf", "srtf"))
    if shortest_first_wins:
        lines.append(
            "• Shortest-first policies win on waiting time because running a short job before a long one "
            "lowers the short job's wait more than it raises the long job's (Lec 4 p.5)."
        )
    if "rr" in by_key:
        rr = by_key["rr"]
        best_rt = best_indices(results, KPIS[2])
        note = " It also gives the best response time." if keys.index("rr") in best_rt else ""
        lines.append(
            f"• Round Robin (Q={rr.quantum}) shares the CPU fairly but needs "
            f"{rr.aggregates.context_switches} context switches.{note} A smaller Q means more "
            "switches and a slower system (Lec 5 slide 10)."
        )
    most_cs = max(results, key=lambda r: r.aggregates.context_switches)
    fewest = min(r.aggregates.context_switches for r in results)
    if most_cs.aggregates.context_switches > fewest:
        lines.append(
            f"• Most context-switch overhead: {most_cs.algorithm} ({most_cs.aggregates.context_switches})."
        )
    util = {format_percent(r.aggregates.cpu_utilization) for r in results}
    if len(util) == 1:
        lines.append(
            f"• CPU utilization is {util.pop()} for every algorithm: they all do the same total work, "
            "and only idle gaps or switching overhead lower it."
        )
    return "\n".join(lines)
