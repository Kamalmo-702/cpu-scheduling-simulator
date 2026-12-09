"""Left-hand input panel: the process table, presets, algorithm and quantum settings.

The user can type values freely. Nothing is trusted until `read_processes()`
validates every cell and raises ValidationError with a clear message, which the
main window shows in a dialog. The app never crashes on bad input.
"""

from __future__ import annotations

import random

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core.algorithms import ALGORITHMS
from ..core.io import ValidationError, build_processes
from ..core.models import Process
from ..core.presets import PRESETS, PRESETS_BY_KEY, Preset
from . import theme

COLUMNS = ["PID", "Arrival", "Burst", "Priority"]
COLUMN_TIPS = [
    "Process name, e.g. P1 (must be unique).",
    "Arrival time (ms): when the process enters the ready queue.",
    "Burst (execution) time (ms): how long the process needs the CPU.",
    "Priority number: the SMALLEST integer is the HIGHEST priority (Lec 4 p.9). "
    "Only used by Priority scheduling.",
]


class InputPanel(QWidget):
    """Process table plus settings. Emits `run_requested` when the user clicks Run."""

    run_requested = Signal()
    preset_loaded = Signal(object)  # Preset or None
    changed = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.current_preset: Preset | None = None
        self._loading = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        # --- presets -----------------------------------------------------
        preset_box = QGroupBox("Examples")
        pl = QVBoxLayout(preset_box)
        self.preset_combo = QComboBox()
        self.preset_combo.addItem("— choose a lecture example or demo —", None)
        for p in PRESETS:
            self.preset_combo.addItem(p.title, p.key)
        self.preset_combo.setToolTip(
            "Every worked example from the lectures (with the lecture's answer for checking), "
            "the unsolved lecture exercises, and demo scenarios."
        )
        self.preset_combo.currentIndexChanged.connect(self._on_preset)
        self.preset_info = QLabel("")
        self.preset_info.setObjectName("muted")
        self.preset_info.setWordWrap(True)
        pl.addWidget(self.preset_combo)
        pl.addWidget(self.preset_info)
        layout.addWidget(preset_box)

        # --- process table -------------------------------------------------
        table_box = QGroupBox("Processes")
        tl = QVBoxLayout(table_box)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        for i, tip in enumerate(COLUMN_TIPS):
            self.table.horizontalHeaderItem(i).setToolTip(tip)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setToolTip(
            "Double-click a cell to edit. Rows are in arrival order: for equal arrival times "
            "the upper row counts as arriving first (Lec 3 p.11)."
        )
        self.table.itemChanged.connect(self._on_item_changed)
        tl.addWidget(self.table)

        row1 = QHBoxLayout()
        self.add_btn = QPushButton("+ Add")
        self.add_btn.setToolTip("Add a new process row.")
        self.add_btn.clicked.connect(self.add_row)
        self.del_btn = QPushButton("− Remove")
        self.del_btn.setToolTip("Remove the selected rows.")
        self.del_btn.clicked.connect(self.remove_selected)
        self.up_btn = QPushButton("↑")
        self.up_btn.setToolTip("Move the selected row up (changes the order of simultaneous arrivals).")
        self.up_btn.clicked.connect(lambda: self.move_row(-1))
        self.down_btn = QPushButton("↓")
        self.down_btn.setToolTip("Move the selected row down.")
        self.down_btn.clicked.connect(lambda: self.move_row(1))
        for b in (self.add_btn, self.del_btn, self.up_btn, self.down_btn):
            row1.addWidget(b)
        tl.addLayout(row1)

        row2 = QHBoxLayout()
        self.random_btn = QPushButton("🎲 Random")
        self.random_btn.setToolTip("Generate a random set of processes.")
        self.random_btn.clicked.connect(self.randomize)
        self.random_count = QSpinBox()
        self.random_count.setRange(1, 12)
        self.random_count.setValue(5)
        self.random_count.setToolTip("How many random processes to generate.")
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear)
        row2.addWidget(self.random_btn)
        row2.addWidget(self.random_count)
        row2.addWidget(self.clear_btn)
        tl.addLayout(row2)
        layout.addWidget(table_box, 1)

        # --- settings ----------------------------------------------------------
        settings = QGroupBox("Scheduler")
        fl = QFormLayout(settings)
        self.algo_combo = QComboBox()
        for key, (label, required) in ALGORITHMS.items():
            self.algo_combo.addItem(label + ("" if required else "  (bonus)"), key)
        self.algo_combo.setToolTip(
            "FCFS, SJF/SJN and Round Robin are required by the project. SRTF and Priority are "
            "bonus algorithms that the lectures also cover (Lec 4 and Lec 5)."
        )
        self.algo_combo.currentIndexChanged.connect(self._update_quantum_enabled)
        self.quantum = QSpinBox()
        self.quantum.setRange(1, 1000)
        self.quantum.setValue(2)
        self.quantum.setSuffix(" ms")
        self.quantum.setToolTip("Round Robin time quantum (time slice) Q (Lec 5 slide 6).")
        self.cs_time = QSpinBox()
        self.cs_time.setRange(0, 100)
        self.cs_time.setValue(0)
        self.cs_time.setSuffix(" ms")
        self.cs_time.setToolTip(
            "Context-switch time added between two different processes. The lectures' examples use 0. "
            "Raise it to see the overhead: a context switch is 'pure overhead' (Lec 2 p.11)."
        )
        fl.addRow("Algorithm", self.algo_combo)
        fl.addRow("Quantum Q", self.quantum)
        fl.addRow("Context switch", self.cs_time)
        layout.addWidget(settings)

        self.run_btn = QPushButton("▶  Run simulation")
        self.run_btn.setObjectName("primary")
        self.run_btn.setMinimumHeight(36)
        self.run_btn.setToolTip("Schedule the processes and show the Gantt chart (Ctrl+R).")
        self.run_btn.clicked.connect(self.run_requested.emit)
        layout.addWidget(self.run_btn)

        self._update_quantum_enabled()
        self.load_preset(PRESETS_BY_KEY["E5"])

    # ----------------------------------------------------------------- table
    def _set_row(self, row: int, values: list) -> None:
        for col, v in enumerate(values):
            item = QTableWidgetItem(str(v))
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, col, item)
        self._color_row(row)

    def _color_row(self, row: int) -> None:
        item = self.table.item(row, 0)
        if item is None:
            return
        pids = [self.table.item(r, 0).text().strip() if self.table.item(r, 0) else "" for r in range(self.table.rowCount())]
        item.setForeground(QColor(theme.color_for(item.text().strip(), pids)))

    def _recolor(self) -> None:
        self._loading = True
        for r in range(self.table.rowCount()):
            self._color_row(r)
        self._loading = False

    def _on_item_changed(self, _item) -> None:
        if self._loading:
            return
        self._loading = True
        self._recolor()
        self._loading = False
        self.current_preset = None
        self.preset_info.setText("Custom input.")
        self.changed.emit()

    def _next_pid(self) -> str:
        used = {self.table.item(r, 0).text().strip() for r in range(self.table.rowCount()) if self.table.item(r, 0)}
        n = 1
        while f"P{n}" in used:
            n += 1
        return f"P{n}"

    def add_row(self) -> None:
        self._loading = True
        row = self.table.rowCount()
        self.table.insertRow(row)
        self._set_row(row, [self._next_pid(), 0, 1, 0])
        self._loading = False
        self._on_item_changed(None)

    def remove_selected(self) -> None:
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        if not rows and self.table.rowCount():
            rows = [self.table.rowCount() - 1]
        for r in rows:
            self.table.removeRow(r)
        self._on_item_changed(None)

    def move_row(self, delta: int) -> None:
        row = self.table.currentRow()
        target = row + delta
        if row < 0 or not (0 <= target < self.table.rowCount()):
            return
        self._loading = True
        a = [self.table.item(row, c).text() if self.table.item(row, c) else "" for c in range(4)]
        b = [self.table.item(target, c).text() if self.table.item(target, c) else "" for c in range(4)]
        self._set_row(row, b)
        self._set_row(target, a)
        self._loading = False
        self.table.setCurrentCell(target, 0)
        self._on_item_changed(None)

    def clear(self) -> None:
        self.table.setRowCount(0)
        self._on_item_changed(None)

    def randomize(self) -> None:
        n = self.random_count.value()
        rng = random.Random()
        procs = [
            Process(f"P{i + 1}", rng.randint(0, 10), rng.randint(1, 10), rng.randint(1, 5), order=i)
            for i in range(n)
        ]
        procs.sort(key=lambda p: p.arrival)
        self.set_processes([Process(p.pid, p.arrival, p.burst, p.priority, i) for i, p in enumerate(procs)])
        self.preset_combo.blockSignals(True)
        self.preset_combo.setCurrentIndex(0)
        self.preset_combo.blockSignals(False)
        self.current_preset = None
        self.preset_info.setText("Random input: try predicting the Gantt chart before you press Run!")
        self.changed.emit()

    def set_processes(self, procs: list[Process]) -> None:
        self._loading = True
        self.table.setRowCount(0)
        for p in procs:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self._set_row(row, [p.pid, p.arrival, p.burst, p.priority])
        self._loading = False
        self._recolor()

    def read_processes(self) -> list[Process]:
        """Validate every cell and return the processes (raises ValidationError)."""
        rows = []
        for r in range(self.table.rowCount()):
            cells = [self.table.item(r, c).text() if self.table.item(r, c) else "" for c in range(4)]
            if not any(c.strip() for c in cells):
                continue  # ignore completely empty rows
            rows.append({"pid": cells[0], "arrival": cells[1], "burst": cells[2], "priority": cells[3] or 0})
        if not rows:
            raise ValidationError("The process table is empty. Add a process or choose an example.")
        return build_processes(rows)

    # --------------------------------------------------------------- presets
    def _on_preset(self, _index: int) -> None:
        key = self.preset_combo.currentData()
        if key:
            self.load_preset(PRESETS_BY_KEY[key])

    def load_preset(self, preset: Preset) -> None:
        self.set_processes(preset.processes)
        self.quantum.setValue(preset.quantum)
        idx = self.algo_combo.findData(preset.algorithm)
        if idx >= 0:
            self.algo_combo.setCurrentIndex(idx)
        self.cs_time.setValue(0)
        self.preset_combo.blockSignals(True)
        self.preset_combo.setCurrentIndex(max(0, self.preset_combo.findData(preset.key)))
        self.preset_combo.blockSignals(False)
        self.current_preset = preset
        info = preset.description
        if preset.source:
            info += f"\nSource: {preset.source}"
        self.preset_info.setText(info)
        self.preset_loaded.emit(preset)
        self.changed.emit()

    # -------------------------------------------------------------- settings
    def _update_quantum_enabled(self) -> None:
        self.quantum.setEnabled(self.algorithm_key() == "rr")

    def algorithm_key(self) -> str:
        return self.algo_combo.currentData()

    def set_algorithm(self, key: str) -> None:
        idx = self.algo_combo.findData(key)
        if idx >= 0:
            self.algo_combo.setCurrentIndex(idx)
