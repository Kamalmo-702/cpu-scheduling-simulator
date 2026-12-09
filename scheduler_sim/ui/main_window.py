"""Main window: the input panel on the left, four tabs on the right.

    1 · Simulation   - Gantt chart with playback and explanations
    2 · Dashboard    - compare all algorithms on the same input
    3 · Practice     - solve problems by hand and get them checked
    4 · Theory       - lecture concepts and formulas

All user actions go through `_safe()`, so any error ends up in a dialog box,
never in a crash.
"""

from __future__ import annotations

import functools
import traceback
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QTabWidget,
)

from .. import APP_NAME, __version__
from ..core import io
from ..core.algorithms import SchedulingError, make_scheduler
from ..core.compare import run_all
from ..core.io import ValidationError
from .dashboard import Dashboard
from .gantt_view import SimulationView
from .input_panel import InputPanel
from .practice_panel import PracticePanel
from .theory_panel import TheoryPanel


def safe(method):
    """Decorator: show any exception in a dialog instead of crashing the app."""

    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except (ValidationError, SchedulingError) as exc:
            QMessageBox.warning(self, "Please check the input", str(exc))
            self.statusBar().showMessage(f"Input problem: {exc}", 8000)
        except Exception as exc:  # noqa: BLE001 - last line of defence
            QMessageBox.critical(
                self, "Unexpected error",
                f"Something went wrong, but the app is still running.\n\n{exc}\n\n{traceback.format_exc(limit=3)}",
            )
        return None

    return wrapper


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}  ·  FCFS · SJF/SJN · Round Robin")
        self.resize(1440, 900)
        self.last_result = None

        self.input = InputPanel()
        self.sim = SimulationView()
        self.dashboard = Dashboard()
        self.practice = PracticePanel()
        self.theory = TheoryPanel()

        self.tabs = QTabWidget()
        self.tabs.addTab(self.sim, "① Simulation")
        self.tabs.addTab(self.dashboard, "② Dashboard")
        self.tabs.addTab(self.practice, "③ Practice")
        self.tabs.addTab(self.theory, "④ Theory")
        self.tabs.setTabToolTip(0, "Run one algorithm and replay it step by step, with explanations.")
        self.tabs.setTabToolTip(1, "Compare all algorithms on the same input (waiting time, turnaround time…).")
        self.tabs.setTabToolTip(2, "Test yourself: solve a problem by hand and let the app check it.")
        self.tabs.setTabToolTip(3, "Concepts and formulas from the lectures.")

        split = QSplitter(Qt.Horizontal)
        split.addWidget(self.input)
        split.addWidget(self.tabs)
        split.setStretchFactor(1, 1)
        split.setSizes([360, 1080])
        self.setCentralWidget(split)

        # signals
        self.input.run_requested.connect(self.run_simulation)
        self.dashboard.compare_requested.connect(self.run_comparison)
        self.sim.status_message.connect(lambda m: self.statusBar().showMessage(m, 6000))
        self.dashboard.status_message.connect(lambda m: self.statusBar().showMessage(m, 6000))
        self.input.preset_loaded.connect(lambda p: self.statusBar().showMessage(
            f"Loaded: {p.title}" + (f"  ({p.source})" if p.source else ""), 6000))

        self._build_menu()
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.run_simulation)
        QShortcut(QKeySequence(Qt.Key_Space), self.sim, activated=self.sim.toggle_play)
        QShortcut(QKeySequence(Qt.Key_Right), self.sim, activated=self.sim.step_forward)
        QShortcut(QKeySequence(Qt.Key_Left), self.sim, activated=self.sim.step_back)

        self.status_hint = QLabel("Tip: choose a Lecture example on the left and press ▶ Run simulation.")
        self.statusBar().addPermanentWidget(self.status_hint)
        self.run_simulation()

    # ------------------------------------------------------------------ menu
    def _build_menu(self) -> None:
        m = self.menuBar().addMenu("&File")
        self._action(m, "&Import processes (CSV/JSON)…", self.import_file, "Ctrl+O")
        self._action(m, "&Export processes as CSV…", lambda: self.export_input("csv"))
        self._action(m, "Export processes as &JSON…", lambda: self.export_input("json"), "Ctrl+S")
        m.addSeparator()
        self._action(m, "Export current &results as CSV…", self.export_results)
        self._action(m, "Export &PDF report…", self.export_pdf, "Ctrl+P")
        self._action(m, "Save &Gantt chart as PNG…", self.sim.save_png)
        self._action(m, "Save &dashboard charts as PNG…", self.dashboard.save_pngs)
        m.addSeparator()
        self._action(m, "E&xit", self.close, "Ctrl+Q")

        m = self.menuBar().addMenu("&Simulate")
        self._action(m, "&Run selected algorithm", self.run_simulation, "Ctrl+R")
        self._action(m, "&Compare all algorithms", self.run_comparison, "Ctrl+D")

        m = self.menuBar().addMenu("&Help")
        self._action(m, "Theory of the selected &algorithm", self.show_theory, "F1")
        self._action(m, "&About", self.about)

    def _action(self, menu, text, slot, shortcut=None) -> QAction:
        act = QAction(text, self)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.triggered.connect(lambda _checked=False: slot())
        menu.addAction(act)
        return act

    # --------------------------------------------------------------- actions
    def _settings(self):
        procs = self.input.read_processes()
        return procs, self.input.algorithm_key(), self.input.quantum.value(), self.input.cs_time.value()

    @safe
    def run_simulation(self) -> None:
        procs, key, q, cs = self._settings()
        result = make_scheduler(key, q).schedule(procs, cs_time=cs)
        self.last_result = result
        self.sim.show_result(result, self.input.current_preset)
        self.tabs.setCurrentWidget(self.sim)
        self.statusBar().showMessage(
            f"{result.algorithm}: {len(procs)} processes, finished at t = {result.aggregates.makespan} ms. "
            "Use ⏮ / ▶ to replay.", 8000)

    @safe
    def run_comparison(self) -> None:
        procs, _key, q, cs = self._settings()
        keys = self.dashboard.selected_keys()
        if not keys:
            raise ValidationError("Tick at least one algorithm to compare.")
        results = run_all(procs, keys, q, cs)
        self.dashboard.show_results(results, procs, q, cs)
        self.tabs.setCurrentWidget(self.dashboard)
        self.statusBar().showMessage(f"Compared {len(results)} algorithms on {len(procs)} processes.", 6000)

    @safe
    def import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import processes", "", "Process files (*.csv *.json)")
        if not path:
            return
        procs, quantum = io.load_any(path)
        self.input.set_processes(procs)
        if quantum:
            self.input.quantum.setValue(quantum)
        self.input.current_preset = None
        self.input.preset_info.setText(f"Imported from {Path(path).name}")
        self.statusBar().showMessage(f"Imported {len(procs)} processes from {path}", 6000)

    @safe
    def export_input(self, kind: str) -> None:
        procs = self.input.read_processes()
        filt = "CSV file (*.csv)" if kind == "csv" else "JSON file (*.json)"
        path, _ = QFileDialog.getSaveFileName(self, "Export processes", f"processes.{kind}", filt)
        if not path:
            return
        if not path.lower().endswith("." + kind):
            path += "." + kind
        if kind == "csv":
            io.save_csv(path, procs)
        else:
            io.save_json(path, procs, self.input.quantum.value())
        self.statusBar().showMessage(f"Saved {path}", 6000)

    @safe
    def export_results(self) -> None:
        if self.last_result is None:
            raise ValidationError("Run a simulation first.")
        path, _ = QFileDialog.getSaveFileName(self, "Export results", "results.csv", "CSV file (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        io.save_results_csv(path, self.last_result)
        self.statusBar().showMessage(f"Saved {path}", 6000)

    @safe
    def export_pdf(self) -> None:
        procs, _key, q, cs = self._settings()
        keys = self.dashboard.selected_keys() or ["fcfs", "sjf", "rr"]
        path, _ = QFileDialog.getSaveFileName(self, "Export PDF report", "scheduling_report.pdf", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        from ..report import build_report  # imported lazily: only needed here

        build_report(path, procs, run_all(procs, keys, q, cs), q, cs)
        self.statusBar().showMessage(f"Report saved to {path}", 8000)

    def show_theory(self) -> None:
        self.theory.show_algorithm(self.input.algorithm_key())
        self.tabs.setCurrentWidget(self.theory)

    def about(self) -> None:
        QMessageBox.about(
            self, f"About {APP_NAME}",
            f"<h3>{APP_NAME} {__version__}</h3>"
            "<p>Operating Systems course project: a CPU process scheduling simulator.</p>"
            "<p>Algorithms: FCFS, SJF (SJN), Round Robin; bonus: SRTF and Priority (both covered in the lectures).</p>"
            "<p>All definitions, tie-breaking rules and worked examples follow the course lectures "
            "(see docs/LECTURE_NOTES.md).</p>",
        )
