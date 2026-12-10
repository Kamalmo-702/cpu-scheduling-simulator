"""Matplotlib chart builders shared by the Dashboard (on screen) and the PDF report.

They draw onto a given Axes, so the same code produces the embedded Qt charts
(dark style) and the printable report (light style). No pyplot state is used.
"""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib
from cycler import cycler
from matplotlib.axes import Axes
from matplotlib.ticker import MaxNLocator

from .core.algorithms import make_scheduler
from .core.models import CS, IDLE, Process, ScheduleResult
from .ui import theme


@dataclass(frozen=True)
class ChartStyle:
    bg: str
    fg: str
    muted: str
    grid: str


# On-screen charts (dashboard, PNG exports) use the app's dark tokens; the PDF report
# uses the print-friendly variant (light paper, same sand accent and process colours).
DARK = ChartStyle(bg=theme.BG_SURFACE, fg=theme.TEXT_PRIMARY, muted=theme.TEXT_SECONDARY, grid=theme.BORDER_SOLID)
LIGHT = ChartStyle(bg=theme.PRINT_BG, fg=theme.PRINT_TEXT, muted=theme.PRINT_MUTED, grid=theme.PRINT_GRID)

WT_COLOR = theme.SERIES_WT
TAT_COLOR = theme.SERIES_TAT
RT_COLOR = theme.SERIES_RT


def theme_rc(dark: bool = True) -> dict:
    """The shared matplotlib style: theme tokens + the process colour cycle."""
    rc = theme.matplotlib_rc(dark)
    rc["axes.prop_cycle"] = cycler(color=theme.PROCESS_COLORS)
    return rc


# Every matplotlib figure in the app starts from the dark theme (no white defaults).
matplotlib.rcParams.update(theme_rc(dark=True))


def style_axes(ax: Axes, style: ChartStyle, title: str = "") -> None:
    ax.set_facecolor(style.bg)
    ax.figure.set_facecolor(style.bg)
    for spine in ax.spines.values():
        spine.set_color(style.grid)
    ax.tick_params(colors=style.muted, labelsize=8)
    ax.xaxis.label.set_color(style.muted)
    ax.yaxis.label.set_color(style.muted)
    if title:
        ax.set_title(title, color=style.fg, fontsize=10, fontweight="bold", loc="left")
    ax.grid(axis="y", color=style.grid, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)


def _legend(ax: Axes, style: ChartStyle) -> None:
    leg = ax.legend(fontsize=8, frameon=False)
    for text in leg.get_texts():
        text.set_color(style.fg)


def short_name(name: str) -> str:
    """Compact algorithm label for chart axes: 'SJF (Shortest…)' -> 'SJF'."""
    if name.startswith("Round Robin"):
        return name.replace("Round Robin ", "RR ")
    if name.startswith("Priority"):
        return "Prio-NP" if "Non" in name else "Prio-P"
    return name.split(" ")[0]


# --------------------------------------------------------------- charts
def draw_gantt(ax: Axes, result: ScheduleResult, style: ChartStyle = LIGHT, title: str | None = None) -> None:
    """Gantt chart as one horizontal band, with the PID inside each block and times below."""
    pids = [p.pid for p in result.processes]
    style_axes(ax, style, result.algorithm if title is None else title)
    ax.grid(False)
    makespan = result.aggregates.makespan
    for s in result.slices:
        color = theme.color_for(s.pid, pids)
        hatch = "//" if s.pid in (IDLE, CS) else None
        ax.broken_barh([(s.start, s.length)], (0, 1), facecolors=color, edgecolor=style.bg,
                       linewidth=1.2, hatch=hatch)
        label = s.pid if s.pid != IDLE else "idle"
        if s.length >= max(1, makespan / 40):
            ax.text(s.start + s.length / 2, 0.5, label, ha="center", va="center", fontsize=8,
                    color=theme.TEXT_ON_ACCENT if s.is_process else style.fg, fontweight="bold")
    ticks = sorted({0} | {s.end for s in result.slices})
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(t) for t in ticks], fontsize=7)
    ax.set_yticks([])
    ax.set_xlim(0, makespan)
    ax.set_ylim(0, 1)


def draw_average_bars(ax: Axes, results: list[ScheduleResult], style: ChartStyle = LIGHT) -> None:
    """Grouped bars: average WT, TAT and RT for each algorithm."""
    style_axes(ax, style, "Average waiting / turnaround / response time (ms)")
    names = [short_name(r.algorithm) for r in results]
    x = range(len(results))
    w = 0.27
    series = [
        ("Avg WT", [float(r.aggregates.avg_waiting) for r in results], WT_COLOR, -w),
        ("Avg TAT", [float(r.aggregates.avg_turnaround) for r in results], TAT_COLOR, 0),
        ("Avg RT", [float(r.aggregates.avg_response) for r in results], RT_COLOR, w),
    ]
    for label, values, color, off in series:
        bars = ax.bar([i + off for i in x], values, w, label=label, color=color)
        for b, v in zip(bars, values):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{v:.2f}".rstrip("0").rstrip("."),
                    ha="center", va="bottom", fontsize=7, color=style.fg)
    ax.set_xticks(list(x))
    ax.set_xticklabels(names, fontsize=8)
    _legend(ax, style)


def draw_per_process(ax: Axes, results: list[ScheduleResult], metric: str, style: ChartStyle = LIGHT) -> None:
    """Per-process bars (metric = 'waiting' or 'turnaround'), one colour per algorithm."""
    label = "Waiting time" if metric == "waiting" else "Turnaround time"
    style_axes(ax, style, f"{label} per process (ms)")
    if not results:
        return
    pids = [p.pid for p in results[0].processes]
    n = len(results)
    w = 0.8 / n
    palette = theme.PROCESS_COLORS
    for k, r in enumerate(results):
        values = [getattr(r.per_process[p], metric) for p in pids]
        ax.bar([i - 0.4 + w * (k + 0.5) for i in range(len(pids))], values, w,
               label=short_name(r.algorithm), color=palette[k % len(palette)])
    ax.set_xticks(range(len(pids)))
    ax.set_xticklabels(pids, fontsize=8)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    _legend(ax, style)


def quantum_sweep(processes: list[Process], max_q: int | None = None, cs_time: int = 0):
    """Run RR for Q = 1..max_q. Returns (qs, avg_wt, avg_tat, context_switches)."""
    if max_q is None:
        max_q = max(2, min(30, max(p.burst for p in processes)))
    qs, wts, tats, css = [], [], [], []
    for q in range(1, max_q + 1):
        r = make_scheduler("rr", q).schedule(processes, cs_time=cs_time)
        qs.append(q)
        wts.append(float(r.aggregates.avg_waiting))
        tats.append(float(r.aggregates.avg_turnaround))
        css.append(r.aggregates.context_switches)
    return qs, wts, tats, css


def draw_quantum_sweep(ax: Axes, processes: list[Process], style: ChartStyle = LIGHT,
                       current_q: int | None = None, cs_time: int = 0) -> None:
    """Line chart: how RR's averages and context switches change with the quantum Q."""
    qs, wts, tats, css = quantum_sweep(processes, cs_time=cs_time)
    style_axes(ax, style, "Round Robin: effect of the time quantum Q")
    ax.plot(qs, wts, marker="o", markersize=3, color=WT_COLOR, label="Avg WT")
    ax.plot(qs, tats, marker="o", markersize=3, color=TAT_COLOR, label="Avg TAT")
    ax.set_xlabel("Quantum Q (ms)")
    ax.set_ylabel("ms")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax2 = ax.twinx()
    ax2.plot(qs, css, linestyle="--", color=RT_COLOR, label="Context switches")
    ax2.tick_params(colors=style.muted, labelsize=8)
    ax2.set_ylabel("context switches", color=style.muted)
    ax2.yaxis.set_major_locator(MaxNLocator(integer=True))
    for spine in ax2.spines.values():
        spine.set_color(style.grid)
    if current_q is not None and current_q in qs:
        ax.axvline(current_q, color=style.muted, linestyle=":", linewidth=1)
    lines = ax.get_lines()[:2] + ax2.get_lines()
    leg = ax.legend(lines, [ln.get_label() for ln in lines], fontsize=8, frameon=False, loc="best")
    for text in leg.get_texts():
        text.set_color(style.fg)
