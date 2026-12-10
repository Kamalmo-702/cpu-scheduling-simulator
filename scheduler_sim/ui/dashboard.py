"""Dashboard tab: run several algorithms on the SAME input and compare them.

* KPI cards: for each metric, the best algorithm is highlighted (Lec 3 p.8 says
  which metrics to maximize and which to minimize).
* A comparison table with the best value in every column highlighted.
* Charts (matplotlib): average WT/TAT/RT bars, per-process WT and TAT bars, and
  a Round Robin quantum sweep.
* An automatically written summary of which algorithm did best and why.
"""

from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..charts import DARK, draw_average_bars, draw_per_process, draw_quantum_sweep, short_name
from ..core.algorithms import ALGORITHMS
from ..core.compare import KPIS, best_indices, summary_text
from ..core.models import Process, ScheduleResult
from . import theme


class ChartCanvas(FigureCanvasQTAgg):
    """A matplotlib figure embedded in Qt."""

    def __init__(self, height: float = 3.2):
        self.figure = Figure(figsize=(6, height), dpi=100, layout="constrained")
        super().__init__(self.figure)
        self.setMinimumHeight(int(height * 90))

    def new_axes(self):
        self.figure.clear()
        return self.figure.add_subplot(111)


class KpiCard(QFrame):
    def __init__(self, title: str, tooltip: str):
        super().__init__()
        self.setObjectName("card")
        self.setToolTip(tooltip)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        self.title = QLabel(title)
        self.title.setObjectName("muted")
        self.value = QLabel("—")
        self.value.setStyleSheet("font-size: 15pt; font-weight: 700;")
        self.winner = QLabel("")
        self.winner.setWordWrap(True)
        lay.addWidget(self.title)
        lay.addWidget(self.value)
        lay.addWidget(self.winner)

    def set(self, value: str, winner: str) -> None:
        self.value.setText(value)
        self.winner.setText(f"🏆 {winner}")
        self.setObjectName("cardBest")
        self.style().unpolish(self)
        self.style().polish(self)


class Dashboard(QWidget):
    compare_requested = Signal()
    status_message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.results: list[ScheduleResult] = []
        self.processes: list[Process] = []
        self.quantum = 2
        self.cs_time = 0

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll)
        body = QWidget()
        scroll.setWidget(body)
        root = QVBoxLayout(body)

        # --- choose algorithms ---------------------------------------------------
        top = QHBoxLayout()
        top.addWidget(QLabel("Compare:"))
        self.checks: dict[str, QCheckBox] = {}
        for key, (label, required) in ALGORITHMS.items():
            cb = QCheckBox(short_name(label) if key != "rr" else "RR")
            cb.setChecked(True)
            cb.setToolTip(label + ("" if required else " (bonus)"))
            self.checks[key] = cb
            top.addWidget(cb)
        top.addStretch(1)
        self.compare_btn = QPushButton("⟳ Compare on current input")
        self.compare_btn.setObjectName("primary")
        self.compare_btn.setToolTip("Run every ticked algorithm on the processes in the left panel.")
        self.compare_btn.clicked.connect(self.compare_requested.emit)
        self.save_btn = QPushButton("Save charts PNG…")
        self.save_btn.setToolTip("Save every dashboard chart as a PNG image.")
        self.save_btn.clicked.connect(self.save_pngs)
        top.addWidget(self.save_btn)
        top.addWidget(self.compare_btn)
        root.addLayout(top)

        self.info = QLabel("Press “Compare on current input” to evaluate all algorithms on the same processes.")
        self.info.setObjectName("muted")
        root.addWidget(self.info)

        # --- KPI cards ----------------------------------------------------------
        cards = QGridLayout()
        self.cards: dict[str, KpiCard] = {}
        for i, kpi in enumerate(KPIS):
            card = KpiCard(kpi.label, kpi.tooltip)
            self.cards[kpi.key] = card
            cards.addWidget(card, i // 3, i % 3)
        root.addLayout(cards)

        # --- summary -----------------------------------------------------------
        summary_box = QGroupBox("Summary: which algorithm performed best, and why?")
        sl = QVBoxLayout(summary_box)
        self.summary = QLabel("")
        self.summary.setWordWrap(True)
        self.summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
        sl.addWidget(self.summary)
        root.addWidget(summary_box)

        # --- comparison table ----------------------------------------------------
        table_box = QGroupBox("Comparison table (best value in each column highlighted)")
        tl = QVBoxLayout(table_box)
        self.table = QTableWidget(0, len(KPIS) + 1)
        short = {"avg_waiting": "Avg WT", "avg_turnaround": "Avg TAT", "avg_response": "Avg RT",
                 "cpu_utilization": "CPU util.", "throughput": "Throughput", "context_switches": "Ctx switches"}
        self.table.setHorizontalHeaderLabels(["Algorithm"] + [short[k.key] for k in KPIS])
        for i, k in enumerate(KPIS):
            self.table.horizontalHeaderItem(i + 1).setToolTip(k.tooltip)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setMinimumHeight(200)
        tl.addWidget(self.table)
        root.addWidget(table_box)

        # --- charts -----------------------------------------------------------
        charts = QGridLayout()
        self.avg_canvas = ChartCanvas()
        self.sweep_canvas = ChartCanvas()
        self.wt_canvas = ChartCanvas()
        self.tat_canvas = ChartCanvas()
        charts.addWidget(self._boxed("Averages", self.avg_canvas), 0, 0)
        charts.addWidget(self._boxed("Round Robin quantum sweep", self.sweep_canvas), 0, 1)
        charts.addWidget(self._boxed("Waiting time per process", self.wt_canvas), 1, 0)
        charts.addWidget(self._boxed("Turnaround time per process", self.tat_canvas), 1, 1)
        root.addLayout(charts)
        self.sweep_canvas.setToolTip(
            "Average WT/TAT and the number of context switches of Round Robin for every quantum Q. "
            "A very small Q gives many context switches (Lec 5 slide 10); a very large Q makes RR behave like FCFS."
        )

    @staticmethod
    def _boxed(title: str, w: QWidget) -> QGroupBox:
        box = QGroupBox(title)
        lay = QVBoxLayout(box)
        lay.addWidget(w)
        return box

    def selected_keys(self) -> list[str]:
        return [k for k, cb in self.checks.items() if cb.isChecked()]

    # ------------------------------------------------------------------ update
    def show_results(self, results: list[ScheduleResult], processes: list[Process], quantum: int, cs_time: int) -> None:
        self.results = results
        self.processes = processes
        self.quantum = quantum
        self.cs_time = cs_time
        self.info.setText(
            f"{len(processes)} processes · Round Robin quantum Q = {quantum} ms · context-switch time = {cs_time} ms"
        )

        names = [r.algorithm for r in results]
        for kpi in KPIS:
            best = best_indices(results, kpi)
            i0 = min(best)
            winners = ", ".join(short_name(names[i]) for i in sorted(best))
            self.cards[kpi.key].set(kpi.fmt(results[i0]), winners)

        self.summary.setText(summary_text(results))

        self.table.setRowCount(len(results))
        for row, r in enumerate(results):
            item = QTableWidgetItem(r.algorithm)
            self.table.setItem(row, 0, item)
        for col, kpi in enumerate(KPIS, start=1):
            best = best_indices(results, kpi)
            for row, r in enumerate(results):
                item = QTableWidgetItem(kpi.fmt(r))
                item.setTextAlignment(Qt.AlignCenter)
                if row in best:
                    # best value: sand-tinted cell, primary text (AA contrast)
                    item.setBackground(QColor(theme.ACCENT_SOFT))
                    item.setForeground(QColor(theme.TEXT_PRIMARY))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                self.table.setItem(row, col, item)

        draw_average_bars(self.avg_canvas.new_axes(), results, DARK)
        self.avg_canvas.draw_idle()
        draw_per_process(self.wt_canvas.new_axes(), results, "waiting", DARK)
        self.wt_canvas.draw_idle()
        draw_per_process(self.tat_canvas.new_axes(), results, "turnaround", DARK)
        self.tat_canvas.draw_idle()
        draw_quantum_sweep(self.sweep_canvas.new_axes(), processes, DARK, current_q=quantum, cs_time=cs_time)
        self.sweep_canvas.draw_idle()

    def save_pngs(self) -> None:
        if not self.results:
            self.status_message.emit("Run a comparison first.")
            return
        folder = QFileDialog.getExistingDirectory(self, "Choose a folder for the chart images")
        if not folder:
            return
        for name, canvas in (
            ("averages", self.avg_canvas), ("quantum_sweep", self.sweep_canvas),
            ("waiting_per_process", self.wt_canvas), ("turnaround_per_process", self.tat_canvas),
        ):
            canvas.figure.savefig(f"{folder}/{name}.png", dpi=150, facecolor=canvas.figure.get_facecolor())
        self.status_message.emit(f"Saved 4 charts to {folder}")
