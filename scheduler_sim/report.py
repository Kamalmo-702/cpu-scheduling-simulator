"""PDF report: input table, Gantt charts, results tables and comparison charts.

Built with matplotlib's PdfPages, so it needs no extra dependency. A4 landscape,
in English. It uses the print-friendly variant of the app theme (light paper, navy
text, the same sand accent and process colours), so it stays readable when printed.
"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path

import matplotlib
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from . import APP_NAME
from .charts import LIGHT, draw_average_bars, draw_gantt, draw_per_process, draw_quantum_sweep, short_name, theme_rc
from .core.compare import KPIS, best_indices, summary_text
from .core.explain import summary_lines
from .core.models import Process, ScheduleResult
from .ui import theme

A4_LANDSCAPE = (11.69, 8.27)
HEADER_BG = theme.PRINT_HEADER_BG
BEST_BG = theme.PRINT_BEST_BG


def _page(title: str) -> Figure:
    fig = Figure(figsize=A4_LANDSCAPE, dpi=100)
    fig.set_facecolor(theme.PRINT_BG)
    fig.text(0.04, 0.95, title, fontsize=16, fontweight="bold", color=theme.PRINT_TEXT)
    fig.text(0.96, 0.95, APP_NAME, fontsize=8, color=theme.PRINT_MUTED, ha="right")
    return fig


def _table(ax, header: list[str], rows: list[list[str]], highlight: set[tuple[int, int]] | None = None,
           font: int = 9) -> None:
    ax.axis("off")
    tbl = ax.table(cellText=rows, colLabels=header, loc="upper center", cellLoc="center")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(font)
    tbl.scale(1, 1.35)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor(theme.PRINT_GRID)
        if r == 0:
            cell.set_facecolor(HEADER_BG)
            cell.set_text_props(fontweight="bold")
        elif highlight and (r - 1, c) in highlight:
            cell.set_facecolor(BEST_BG)
            cell.set_text_props(fontweight="bold")


def build_report(path: str | Path, processes: list[Process], results: list[ScheduleResult],
                 quantum: int, cs_time: int = 0) -> None:
    """Write the report to `path`. `results` = one ScheduleResult per algorithm compared."""
    # Light print style for every artist created in the report (the app default is dark).
    with matplotlib.rc_context(theme_rc(dark=False)), PdfPages(path) as pdf:
        # ---- page 1: input + summary ---------------------------------------
        fig = _page("CPU Scheduling Simulation Report")
        fig.text(0.04, 0.905, f"Generated {_dt.datetime.now():%Y-%m-%d %H:%M}  ·  "
                 f"Round Robin quantum Q = {quantum} ms  ·  context-switch time = {cs_time} ms  ·  "
                 f"times in milliseconds", fontsize=9, color=theme.PRINT_MUTED)
        ax = fig.add_axes([0.04, 0.45, 0.42, 0.42])
        _table(ax, ["PID", "Arrival", "Burst", "Priority"],
               [[p.pid, p.arrival, p.burst, p.priority] for p in processes])
        ax.set_title("Input processes", loc="left", fontsize=11, fontweight="bold")
        ax2 = fig.add_axes([0.52, 0.45, 0.44, 0.42])
        ax2.axis("off")
        ax2.set_title("Summary", loc="left", fontsize=11, fontweight="bold")
        ax2.text(0, 0.98, summary_text(results), va="top", fontsize=8.5, wrap=True, color=theme.PRINT_TEXT)
        notes = (
            "Definitions (lecture 3 OS(1).pdf, pp. 6–8):  TAT = CT − AT (submission to completion);  "
            "WT = TAT − BT (time spent in the ready queue);\nRT = first start − AT;  CPU utilization = busy / total time;  "
            "throughput = completed processes / total time.  Smaller priority number = higher priority (Lec 4 p.9)."
        )
        fig.text(0.04, 0.08, notes, fontsize=8, color=theme.PRINT_MUTED)
        pdf.savefig(fig)

        # ---- Gantt charts: up to 5 per page -----------------------------------
        for start in range(0, len(results), 5):
            chunk = results[start:start + 5]
            fig = _page("Gantt charts")
            h = 0.8 / 5
            for i, r in enumerate(chunk):
                ax = fig.add_axes([0.05, 0.88 - (i + 1) * h + 0.035, 0.9, h - 0.07])
                draw_gantt(ax, r, LIGHT)
            pdf.savefig(fig)

        # ---- per-algorithm results tables: 2 per page -------------------------
        for start in range(0, len(results), 2):
            chunk = results[start:start + 2]
            fig = _page("Results per algorithm")
            for i, r in enumerate(chunk):
                top = 0.88 - i * 0.43
                ax = fig.add_axes([0.04, top - 0.30, 0.56, 0.30])
                rows = []
                for p in r.processes:
                    m = r.per_process[p.pid]
                    rows.append([m.pid, m.arrival, m.burst, m.priority, m.first_start, m.completion,
                                 m.turnaround, m.waiting, m.response])
                _table(ax, ["PID", "AT", "BT", "Prio", "Start", "CT", "TAT", "WT", "RT"], rows, font=8)
                ax.set_title(r.algorithm, loc="left", fontsize=11, fontweight="bold")
                fig.text(0.63, top - 0.02, "\n".join(summary_lines(r)), va="top", fontsize=8, family="monospace",
                         color=theme.PRINT_TEXT)
            pdf.savefig(fig)

        # ---- comparison -----------------------------------------------------------
        fig = _page("Comparison")
        ax = fig.add_axes([0.04, 0.50, 0.92, 0.36])
        header = ["Algorithm"] + [k.label for k in KPIS]
        rows = [[short_name(r.algorithm)] + [k.fmt(r) for k in KPIS] for r in results]
        best = {(i, c + 1) for c, k in enumerate(KPIS) for i in best_indices(results, k)}
        _table(ax, header, rows, highlight=best, font=8)
        ax.set_title("Key performance indicators (best value highlighted)", loc="left", fontsize=11,
                     fontweight="bold")
        ax = fig.add_axes([0.06, 0.07, 0.42, 0.36])
        draw_average_bars(ax, results, LIGHT)
        ax = fig.add_axes([0.56, 0.07, 0.38, 0.36])
        draw_quantum_sweep(ax, processes, LIGHT, current_q=quantum, cs_time=cs_time)
        pdf.savefig(fig)

        fig = _page("Waiting and turnaround time per process")
        draw_per_process(fig.add_axes([0.06, 0.50, 0.9, 0.36]), results, "waiting", LIGHT)
        draw_per_process(fig.add_axes([0.06, 0.07, 0.9, 0.36]), results, "turnaround", LIGHT)
        pdf.savefig(fig)

        info = pdf.infodict()
        info["Title"] = "CPU Scheduling Simulation Report"
        info["Subject"] = "FCFS, SJF/SJN, Round Robin (+ SRTF, Priority): waiting and turnaround time comparison"
