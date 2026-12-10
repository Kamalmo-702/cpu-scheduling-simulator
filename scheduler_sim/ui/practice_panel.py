"""Practice tab: the student solves a scheduling problem by hand, then the app checks it.

1. Pick a problem (a lecture example, an unsolved lecture exercise, or random) and an algorithm.
2. Type the Gantt chart order and fill in CT, WT and TAT for every process.
3. "Check" colours every cell green or red and updates the score.
4. "Show solution" reveals the Gantt chart, the step-by-step reasons and the formulas.
"""

from __future__ import annotations

import random

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..core.algorithms import ALGORITHMS, make_scheduler
from ..core.explain import process_breakdown, summary_lines
from ..core.models import EventKind, Process, ScheduleResult
from ..core.practice import FIELDS, check_answer
from ..core.presets import PRESETS
from . import theme
from .gantt_view import GanttChart

FIELD_LABELS = {"completion": "CT", "waiting": "WT", "turnaround": "TAT"}


class PracticePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.processes: list[Process] = []
        self.result: ScheduleResult | None = None
        self.session_score = 0
        self.session_total = 0
        self.checked = False

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)

        intro = QLabel(
            "<b>Practice.</b> Solve the problem on paper, as in the lecture: draw the Gantt chart, then compute "
            "CT, TAT = CT − AT and WT = TAT − BT for each process. Enter your answers and press <b>Check</b>."
        )
        intro.setWordWrap(True)
        root.addWidget(intro)

        # --- problem selection -------------------------------------------------
        bar = QHBoxLayout()
        self.source = QComboBox()
        self.source.addItem("🎲 Random problem", None)
        for p in PRESETS:
            if p.tags and ("lecture" in p.tags or "exercise" in p.tags):
                self.source.addItem(p.title, p.key)
        self.source.setToolTip("Lecture examples (you can compare with the slides afterwards) or random problems.")
        self.source.currentIndexChanged.connect(self._on_source_changed)
        self.algo = QComboBox()
        for key, (label, _) in ALGORITHMS.items():
            self.algo.addItem(label, key)
        self.quantum = QSpinBox()
        self.quantum.setRange(1, 20)
        self.quantum.setValue(2)
        self.quantum.setPrefix("Q = ")
        self.algo.currentIndexChanged.connect(lambda: self.quantum.setEnabled(self.algo.currentData() == "rr"))
        self.quantum.setEnabled(False)
        self.new_btn = QPushButton("New problem")
        self.new_btn.setObjectName("primary")
        self.new_btn.clicked.connect(self.new_problem)
        self.score_label = QLabel("Score: 0 / 0")
        self.score_label.setObjectName("title")
        bar.addWidget(QLabel("Problem"))
        bar.addWidget(self.source, 2)
        bar.addWidget(QLabel("Algorithm"))
        bar.addWidget(self.algo, 2)
        bar.addWidget(self.quantum)
        bar.addWidget(self.new_btn)
        bar.addStretch(1)
        bar.addWidget(self.score_label)
        root.addLayout(bar)

        split = QSplitter(Qt.Horizontal)

        # --- left: problem + answer ------------------------------------------------
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        self.problem_title = QLabel("")
        self.problem_title.setObjectName("title")
        self.problem_title.setWordWrap(True)
        ll.addWidget(self.problem_title)

        ans_box = QGroupBox("Your answer")
        al = QVBoxLayout(ans_box)
        al.addWidget(QLabel("Gantt chart order (e.g. P1 P3 P2 P4; IDLE can be left out):"))
        self.order_edit = QLineEdit()
        self.order_edit.setPlaceholderText("P1 P2 …")
        self.order_edit.setToolTip(
            "Write the processes in the order they get the CPU. For Round Robin, repeated turns of the same "
            "process in a row can be written once or many times."
        )
        al.addWidget(self.order_edit)
        self.answer_table = QTableWidget(0, 7)
        self.answer_table.setHorizontalHeaderLabels(["PID", "AT", "BT", "Priority", "CT", "WT", "TAT"])
        self.answer_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.answer_table.verticalHeader().setVisible(False)
        self.answer_table.setToolTip("Fill in the white columns CT, WT and TAT.")
        al.addWidget(self.answer_table)
        btns = QHBoxLayout()
        self.check_btn = QPushButton("✔ Check")
        self.check_btn.setObjectName("primary")
        self.check_btn.clicked.connect(self.check)
        self.hint_btn = QPushButton("💡 Hint")
        self.hint_btn.setToolTip("Show the next scheduling decision.")
        self.hint_btn.clicked.connect(self.hint)
        self.solution_btn = QPushButton("Show solution")
        self.solution_btn.clicked.connect(self.show_solution)
        btns.addWidget(self.check_btn)
        btns.addWidget(self.hint_btn)
        btns.addWidget(self.solution_btn)
        al.addLayout(btns)
        self.feedback = QLabel("")
        self.feedback.setWordWrap(True)
        self.feedback.setTextFormat(Qt.RichText)
        al.addWidget(self.feedback)
        ll.addWidget(ans_box, 1)
        split.addWidget(left)

        # --- right: solution ----------------------------------------------------
        right = QGroupBox("Solution")
        rl = QVBoxLayout(right)
        self.chart = GanttChart()
        self.chart.setMaximumHeight(230)
        self.solution_text = QTextBrowser()
        rl.addWidget(self.chart)
        rl.addWidget(self.solution_text, 1)
        split.addWidget(right)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 1)
        root.addWidget(split, 1)

        self.hint_index = 0
        self.new_problem()

    # ----------------------------------------------------------------- problem
    def _on_source_changed(self) -> None:
        """Choosing a lecture problem preselects the algorithm (and Q) the lecture used."""
        key = self.source.currentData()
        if key is not None:
            preset = next(p for p in PRESETS if p.key == key)
            idx = self.algo.findData(preset.algorithm)
            if idx >= 0:
                self.algo.setCurrentIndex(idx)
            self.quantum.setValue(preset.quantum)
        self.new_problem()

    def new_problem(self) -> None:
        key = self.source.currentData()
        title = ""
        if key is None:
            rng = random.Random()
            n = rng.randint(3, 5)
            procs = sorted(
                ((rng.randint(0, 8), rng.randint(1, 8), rng.randint(1, 5)) for _ in range(n)), key=lambda x: x[0]
            )
            self.processes = [Process(f"P{i + 1}", a, b, pr, i) for i, (a, b, pr) in enumerate(procs)]
            title = "Random problem"
        else:
            preset = next(p for p in PRESETS if p.key == key)
            self.processes = list(preset.processes)
            title = f"{preset.title}  ({preset.source})"
        algo_key = self.algo.currentData()
        try:
            self.result = make_scheduler(algo_key, self.quantum.value()).schedule(self.processes)
        except Exception as exc:  # defensive: the UI must never crash
            self.feedback.setText(f"<span style='color:{theme.ERROR}'>Could not build the problem: {exc}</span>")
            return
        q = f" with Q = {self.quantum.value()}" if algo_key == "rr" else ""
        self.problem_title.setText(f"{title}: schedule using {self.result.algorithm.split(' (Q')[0]}{q}")
        self.order_edit.clear()
        self.answer_table.setRowCount(len(self.processes))
        pids = [p.pid for p in self.processes]
        for row, p in enumerate(self.processes):
            for col, v in enumerate([p.pid, p.arrival, p.burst, p.priority]):
                item = QTableWidgetItem(str(v))
                item.setFlags(Qt.ItemIsEnabled)
                item.setTextAlignment(Qt.AlignCenter)
                if col == 0:
                    item.setForeground(QColor(theme.color_for(p.pid, pids)))
                self.answer_table.setItem(row, col, item)
            for col in (4, 5, 6):
                item = QTableWidgetItem("")
                item.setTextAlignment(Qt.AlignCenter)
                item.setBackground(QColor(theme.BG_CARD))
                self.answer_table.setItem(row, col, item)
        self.chart.set_result(None)
        self.solution_text.setHtml(f"<p style='color:{theme.TEXT_SECONDARY}'>The solution is hidden until you ask for it.</p>")
        self.feedback.setText("")
        self.checked = False
        self.hint_index = 0

    # ------------------------------------------------------------------- check
    def _answers(self) -> dict[str, dict[str, str]]:
        out: dict[str, dict[str, str]] = {}
        for row, p in enumerate(self.processes):
            out[p.pid] = {
                f: (self.answer_table.item(row, col).text() if self.answer_table.item(row, col) else "")
                for f, col in zip(FIELDS, (4, 5, 6))
            }
        return out

    def check(self) -> None:
        if self.result is None:
            return
        fb = check_answer(self.result, self.order_edit.text(), self._answers())
        for row, p in enumerate(self.processes):
            for f, col in zip(FIELDS, (4, 5, 6)):
                item = self.answer_table.item(row, col)
                if (p.pid, f) in fb.cells:
                    ok = fb.cells[(p.pid, f)]
                    item.setBackground(QColor(theme.SUCCESS_BG if ok else theme.ERROR_BG))
                    item.setForeground(QColor(theme.SUCCESS if ok else theme.ERROR))
                else:
                    item.setBackground(QColor(theme.BG_CARD))
        self.order_edit.setStyleSheet(f"border: 1px solid {theme.SUCCESS if fb.order_ok else theme.ERROR};")
        if not self.checked:  # only the first check counts towards the session score
            self.session_score += fb.score
            self.session_total += fb.total
            self.checked = True
            self.score_label.setText(f"Score: {self.session_score} / {self.session_total}")
        msg = [f"<b>{fb.score} / {fb.total}</b> correct."]
        msg.append("Gantt order ✔" if fb.order_ok else "Gantt order ✘ (check which process the scheduler picks at each decision)")
        if fb.missing:
            msg.append(f"{len(fb.missing)} empty cell(s).")
        if fb.perfect:
            msg = [f"<span style='color:{theme.SUCCESS}'><b>🎉 Perfect! Every value is correct.</b></span>"]
        self.feedback.setText(" ".join(msg))

    def hint(self) -> None:
        if self.result is None:
            return
        decisions = [e for e in self.result.events if e.kind in (EventKind.DISPATCH, EventKind.PREEMPT, EventKind.IDLE)]
        if self.hint_index >= len(decisions):
            self.feedback.setText("No more hints: every decision has been shown.")
            return
        e = decisions[self.hint_index]
        self.hint_index += 1
        self.feedback.setText(f"💡 <b>t = {e.time}</b>: {e.message}")

    def show_solution(self) -> None:
        r = self.result
        if r is None:
            return
        self.chart.set_result(r)
        steps = "".join(
            f"<li><b>t={e.time}</b>: {e.message}</li>"
            for e in r.events
            if e.kind in (EventKind.DISPATCH, EventKind.PREEMPT, EventKind.IDLE, EventKind.COMPLETE)
        )
        formulas = "".join(
            f"<tr><td><b>{row['pid']}</b></td><td><code>{row['tat']}</code></td><td><code>{row['wt']}</code></td></tr>"
            for row in process_breakdown(r)
        )
        summary = "".join(f"<li><code>{line}</code></li>" for line in summary_lines(r)[:2])
        self.solution_text.setHtml(
            f"<h3>Decisions</h3><ol>{steps}</ol><h3>Formulas</h3><table cellspacing=6>{formulas}</table>"
            f"<ul>{summary}</ul>"
        )
