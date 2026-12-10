"""Simulation tab: animated Gantt chart, playback controls, live CPU state,
step-by-step explanations, the results table and the lecture check.

Playback model: a "current time" t moves from 0 to the end of the schedule.
At any t the view shows
  * the Gantt chart drawn up to t,
  * the state snapshot of the last event at or before t (running, ready queue, completed),
  * the explanations of the events at that instant.
Step ▶ / ◀ jumps to the next / previous instant where something happens.
"""

from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSlider,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..core.explain import process_breakdown, summary_lines
from ..core.metrics import format_avg, format_percent, format_throughput
from ..core.models import CS, IDLE, EventKind, ScheduleResult
from ..core.presets import Preset
from . import theme

pg.setConfigOptions(antialias=True, background=theme.BG_SURFACE, foreground=theme.TEXT_SECONDARY)

EVENT_ICONS = {
    EventKind.ARRIVE: "➕",
    EventKind.DISPATCH: "▶",
    EventKind.PREEMPT: "⏸",
    EventKind.COMPLETE: "✔",
    EventKind.IDLE: "💤",
    EventKind.CONTEXT_SWITCH: "⇄",
}


def chip(pid: str, pids: list[str]) -> str:
    """HTML 'chip' for a PID in its process colour."""
    color = theme.color_for(pid, pids)
    return (
        f'<span style="background:{color}; color:{theme.TEXT_ON_ACCENT}; font-weight:700; '
        f'border-radius:4px; padding:1px 6px;">&nbsp;{pid}&nbsp;</span>'
    )


# =====================================================================
class GanttChart(pg.PlotWidget):
    """Gantt chart drawn with pyqtgraph.

    Two layouts:
      * single lane: one CPU band, exactly like the lecture slides;
      * per-process rows: one row per process, solid while running and faint
        while waiting in the ready queue, so the waiting time is visible.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMenuEnabled(False)
        self.setMouseEnabled(x=True, y=False)
        self.hideButtons()
        self.showGrid(x=False, y=False)
        self.getAxis("left").setStyle(tickLength=0)
        self.setMinimumHeight(170)
        self.result: ScheduleResult | None = None
        self.per_process = False

    def set_result(self, result: ScheduleResult | None) -> None:
        self.result = result
        self.draw(None)

    def draw(self, t_now: float | None) -> None:
        """Redraw the chart, showing only what happened before t_now (None = everything)."""
        self.clear()
        r = self.result
        if r is None:
            return
        pids = [p.pid for p in r.processes]
        end = r.aggregates.makespan
        limit = end if t_now is None else min(t_now, end)
        rows = pids if self.per_process else ["CPU"]
        row_of = {pid: i for i, pid in enumerate(pids)}

        def y_of(pid: str) -> float:
            if not self.per_process:
                return 0.0
            return float(len(rows) - 1 - row_of.get(pid, 0))

        # Waiting periods (per-process view): from arrival until completion, faint.
        if self.per_process:
            for p in r.processes:
                m = r.per_process[p.pid]
                w_end = min(m.completion, limit)
                if w_end > p.arrival:
                    color = QColor(theme.color_for(p.pid, pids))
                    color.setAlpha(45)
                    bar = pg.BarGraphItem(x0=[p.arrival], width=[w_end - p.arrival], y0=[y_of(p.pid) + 0.2],
                                          height=[0.6], brush=QBrush(color), pen=pg.mkPen(color, width=1))
                    self.addItem(bar)

        for s in r.slices:
            if s.start >= limit:
                break
            s_end = min(s.end, limit)
            color = QColor(theme.color_for(s.pid, pids))
            if s.pid in (IDLE, CS):
                if self.per_process:
                    continue
                brush = QBrush(color, Qt.BDiagPattern)
            else:
                brush = QBrush(color)
            bar = pg.BarGraphItem(
                x0=[s.start], width=[s_end - s.start], y0=[y_of(s.pid) + 0.1], height=[0.8],
                brush=brush, pen=pg.mkPen(theme.BG_SURFACE, width=2),
            )
            self.addItem(bar)
            if s_end - s.start >= max(0.6, end / 45):
                label = "idle" if s.pid == IDLE else s.pid
                text = pg.TextItem(label, color=theme.TEXT_ON_ACCENT if s.is_process else theme.TEXT_PRIMARY, anchor=(0.5, 0.5))
                f = QFont()
                f.setBold(True)
                text.setFont(f)
                text.setPos((s.start + s_end) / 2, y_of(s.pid) + 0.5)
                self.addItem(text)

        # Time axis: a tick at every boundary, as on the slides (0, 3, 9, 16, 24...).
        ticks = sorted({0} | {s.end for s in r.slices if s.end <= limit} | {s.start for s in r.slices if s.start <= limit})
        if len(ticks) > 40:  # thin out very long schedules
            step = len(ticks) // 40 + 1
            ticks = ticks[::step]
        self.getAxis("bottom").setTicks([[(t, str(t)) for t in ticks]])
        self.getAxis("left").setTicks([[(y_of(pid) + 0.5, pid) for pid in rows]] if self.per_process else [[(0.5, "CPU")]])

        if t_now is not None and t_now < end:
            self.addItem(pg.InfiniteLine(pos=t_now, angle=90, pen=pg.mkPen(theme.TEXT_PRIMARY, width=2)))
        self.setXRange(0, max(end, 1), padding=0.02)
        self.setYRange(0, len(rows), padding=0.05)


# =====================================================================
class SimulationView(QWidget):
    """Everything about one algorithm run, with playback."""

    status_message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result: ScheduleResult | None = None
        self.preset: Preset | None = None
        self.t = 0.0
        self.instants: list[int] = []
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self._tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)

        # --- header ---------------------------------------------------------
        header = QHBoxLayout()
        self.title = QLabel("Choose an example or enter processes, then press ▶ Run simulation.")
        self.title.setObjectName("title")
        self.lecture_badge = QLabel("")
        header.addWidget(self.title, 1)
        header.addWidget(self.lecture_badge)
        root.addLayout(header)

        # --- Gantt chart ------------------------------------------------------
        gantt_box = QGroupBox("Gantt chart")
        gl = QVBoxLayout(gantt_box)
        self.chart = GanttChart()
        gl.addWidget(self.chart)
        opts = QHBoxLayout()
        self.rows_check = QCheckBox("Per-process rows (shows waiting time)")
        self.rows_check.setToolTip(
            "Off: one CPU lane, exactly like the lecture slides.\n"
            "On: one row per process. Faint = waiting in the ready queue, solid = running."
        )
        self.rows_check.toggled.connect(self._toggle_rows)
        self.save_png_btn = QPushButton("Save PNG…")
        self.save_png_btn.setToolTip("Save the Gantt chart as an image.")
        self.save_png_btn.clicked.connect(self.save_png)
        opts.addWidget(self.rows_check)
        opts.addStretch(1)
        opts.addWidget(self.save_png_btn)
        gl.addLayout(opts)

        # --- playback controls -------------------------------------------------
        pb = QHBoxLayout()
        self.reset_btn = QPushButton("⏮ Reset")
        self.back_btn = QPushButton("◀ Step")
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.setObjectName("primary")
        self.fwd_btn = QPushButton("Step ▶")
        self.end_btn = QPushButton("End ⏭")
        self.reset_btn.setToolTip("Go back to t = 0.")
        self.back_btn.setToolTip("Jump to the previous instant where something happened.")
        self.play_btn.setToolTip("Animate the schedule (Space).")
        self.fwd_btn.setToolTip("Jump to the next instant where something happens: an arrival, a dispatch, a completion…")
        self.end_btn.setToolTip("Show the complete schedule.")
        self.reset_btn.clicked.connect(self.reset)
        self.back_btn.clicked.connect(self.step_back)
        self.play_btn.clicked.connect(self.toggle_play)
        self.fwd_btn.clicked.connect(self.step_forward)
        self.end_btn.clicked.connect(self.to_end)
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(1, 20)
        self.speed.setValue(6)
        self.speed.setFixedWidth(130)
        self.speed.setToolTip("Playback speed")
        self.speed_label = QLabel()
        self.speed.valueChanged.connect(self._update_speed_label)
        self.time_label = QLabel("t = 0")
        self.time_label.setObjectName("title")
        for w in (self.reset_btn, self.back_btn, self.play_btn, self.fwd_btn, self.end_btn):
            pb.addWidget(w)
        pb.addSpacing(12)
        pb.addWidget(QLabel("Speed"))
        pb.addWidget(self.speed)
        pb.addWidget(self.speed_label)
        pb.addStretch(1)
        pb.addWidget(self.time_label)
        gl.addLayout(pb)
        self._update_speed_label()

        # --- live state + explanation ------------------------------------------
        middle = QSplitter(Qt.Horizontal)
        state_box = QGroupBox("CPU state")
        sl = QVBoxLayout(state_box)
        self.running_label = QLabel()
        self.ready_label = QLabel()
        self.completed_label = QLabel()
        for lab, tip in (
            (self.running_label, "The process the dispatcher has given the CPU to (Running state)."),
            (self.ready_label, "Processes waiting for the processor (Ready state), in queue order. Head is on the left."),
            (self.completed_label, "Processes that have finished execution (Terminated state)."),
        ):
            lab.setTextFormat(Qt.RichText)
            lab.setWordWrap(True)
            lab.setToolTip(tip)
            sl.addWidget(lab)
        sl.addStretch(1)

        explain_box = QGroupBox("What is happening, and why?")
        el = QVBoxLayout(explain_box)
        self.now_text = QLabel()
        self.now_text.setWordWrap(True)
        self.now_text.setTextFormat(Qt.RichText)
        self.now_text.setMinimumHeight(54)
        self.log = QListWidget()
        self.log.setToolTip("The full timeline. Click an entry to jump to that moment.")
        self.log.itemClicked.connect(self._jump_to_item)
        el.addWidget(self.now_text)
        el.addWidget(self.log, 1)
        middle.addWidget(state_box)
        middle.addWidget(explain_box)
        middle.setStretchFactor(0, 1)
        middle.setStretchFactor(1, 2)

        # --- results ------------------------------------------------------------
        self.tabs = QTabWidget()
        self.results_table = QTableWidget(0, 9)
        self.results_table.setHorizontalHeaderLabels(
            ["PID", "Arrival", "Burst", "Priority", "Start", "Completion", "Turnaround", "Waiting", "Response"]
        )
        tips = [
            "", "Arrival time (AT)", "Burst time (BT)", "Priority (smaller = higher)", "First time on the CPU",
            "Completion time (CT)", "TAT = CT − AT", "WT = TAT − BT", "RT = first start − AT",
        ]
        for i, tip in enumerate(tips):
            self.results_table.horizontalHeaderItem(i).setToolTip(tip)
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.results_table.setAlternatingRowColors(True)
        results_page = QWidget()
        rl = QVBoxLayout(results_page)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.addWidget(self.results_table)
        self.averages_label = QLabel()
        self.averages_label.setWordWrap(True)
        self.averages_label.setTextFormat(Qt.RichText)
        rl.addWidget(self.averages_label)
        self.formulas = QTextBrowser()
        self.lecture_check = QTextBrowser()
        self.tabs.addTab(results_page, "Results")
        self.tabs.addTab(self.formulas, "Step-by-step formulas")
        self.tabs.addTab(self.lecture_check, "Lecture check")

        vsplit = QSplitter(Qt.Vertical)
        vsplit.addWidget(gantt_box)
        vsplit.addWidget(middle)
        vsplit.addWidget(self.tabs)
        vsplit.setStretchFactor(0, 3)
        vsplit.setStretchFactor(1, 3)
        vsplit.setStretchFactor(2, 3)
        root.addWidget(vsplit, 1)
        self._set_controls_enabled(False)

    # ------------------------------------------------------------------ data
    def show_result(self, result: ScheduleResult, preset: Preset | None) -> None:
        self.timer.stop()
        self.result = result
        self.preset = preset
        self.instants = sorted({e.time for e in result.events} | {result.aggregates.makespan})
        self.title.setText(result.algorithm + (f"   ·   context switch = {result.cs_time} ms" if result.cs_time else ""))
        self.chart.set_result(result)
        self.log.clear()
        for ev in result.events:
            item = QListWidgetItem(f"t={ev.time:>3}  {EVENT_ICONS.get(ev.kind, '•')}  {ev.message}")
            item.setData(Qt.UserRole, ev.time)
            self.log.addItem(item)
        self._fill_formulas()
        self._fill_lecture_check()
        self._set_controls_enabled(True)
        self.to_end()

    def _set_controls_enabled(self, on: bool) -> None:
        for w in (self.reset_btn, self.back_btn, self.play_btn, self.fwd_btn, self.end_btn, self.save_png_btn):
            w.setEnabled(on)

    # -------------------------------------------------------------- playback
    def _rate(self) -> float:
        """Simulated milliseconds per real second."""
        return self.speed.value() / 2

    def _update_speed_label(self) -> None:
        self.speed_label.setText(f"{self._rate():g} ms/s")

    def toggle_play(self) -> None:
        if self.result is None:
            return
        if self.timer.isActive():
            self.timer.stop()
        else:
            if self.t >= self.result.aggregates.makespan:
                self.t = 0
            self.timer.start()
        self._sync_play_button()

    def _sync_play_button(self) -> None:
        self.play_btn.setText("⏸ Pause" if self.timer.isActive() else "▶ Play")

    def _tick(self) -> None:
        assert self.result is not None
        self.t += self._rate() * self.timer.interval() / 1000
        if self.t >= self.result.aggregates.makespan:
            self.t = self.result.aggregates.makespan
            self.timer.stop()
            self._sync_play_button()
        self.refresh()

    def reset(self) -> None:
        self.timer.stop()
        self.t = 0
        self._sync_play_button()
        self.refresh()

    def to_end(self) -> None:
        self.timer.stop()
        if self.result:
            self.t = self.result.aggregates.makespan
        self._sync_play_button()
        self.refresh()

    def step_forward(self) -> None:
        self.timer.stop()
        nxt = [i for i in self.instants if i > self.t + 1e-9]
        if nxt:
            self.t = nxt[0]
        self._sync_play_button()
        self.refresh()

    def step_back(self) -> None:
        self.timer.stop()
        prev = [i for i in self.instants if i < self.t - 1e-9]
        self.t = prev[-1] if prev else 0
        self._sync_play_button()
        self.refresh()

    def _jump_to_item(self, item: QListWidgetItem) -> None:
        self.timer.stop()
        self.t = item.data(Qt.UserRole)
        self._sync_play_button()
        self.refresh()

    def _toggle_rows(self, on: bool) -> None:
        self.chart.per_process = on
        self.refresh()

    # --------------------------------------------------------------- refresh
    def refresh(self) -> None:
        r = self.result
        if r is None:
            return
        end = r.aggregates.makespan
        at_end = self.t >= end
        self.chart.draw(None if at_end else self.t)
        shown_t = int(self.t) if float(self.t).is_integer() else round(self.t, 1)
        self.time_label.setText(f"t = {shown_t} ms" + ("  (finished)" if at_end else ""))
        pids = [p.pid for p in r.processes]

        snap = r.snapshot_at(self.t)
        if snap is None:
            self.running_label.setText("<b>Running:</b> —")
            self.ready_label.setText("<b>Ready queue:</b> (empty)")
            self.completed_label.setText("<b>Completed:</b> —")
            self.now_text.setText("<i>t = 0: nothing has happened yet. Press Step ▶ or Play.</i>")
        else:
            running = snap.running
            # Between a dispatch and the next event, the dispatched process is running.
            self.running_label.setText(
                "<b>Running on CPU:</b> " + (chip(running, pids) if running else
                                             "<span style='color:%s'>idle</span>" % theme.TEXT_SECONDARY)
            )
            ready = " ".join(chip(p, pids) for p in snap.ready_queue) or "(empty)"
            self.ready_label.setText(f"<b>Ready queue</b> (head → tail): {ready}")
            done = " ".join(chip(p, pids) for p in snap.completed) or "—"
            self.completed_label.setText(f"<b>Completed:</b> {done}")
            events_now = [e for e in r.events if e.time == snap.time]
            lines = "<br>".join(f"{EVENT_ICONS.get(e.kind, '•')} {e.message}" for e in events_now)
            self.now_text.setText(f"<b>t = {snap.time}</b><br>{lines}")

        # Event log: hide the future, highlight "now".
        current_time = snap.time if snap else None
        last_visible = None
        for i in range(self.log.count()):
            item = self.log.item(i)
            et = item.data(Qt.UserRole)
            item.setHidden(et > self.t + 1e-9)
            f = item.font()
            f.setBold(et == current_time)
            item.setFont(f)
            item.setForeground(QColor(theme.TEXT_PRIMARY if et == current_time else theme.TEXT_SECONDARY))
            if not item.isHidden():
                last_visible = item
        if last_visible is not None:
            self.log.scrollToItem(last_visible)

        self._fill_results(snap.completed if snap and not at_end else None)

    def _fill_results(self, completed_now) -> None:
        """Results table; during playback only finished processes show their numbers."""
        r = self.result
        assert r is not None
        pids = [p.pid for p in r.processes]
        self.results_table.setRowCount(len(r.processes))
        for row, p in enumerate(r.processes):
            m = r.per_process[p.pid]
            done = completed_now is None or p.pid in completed_now
            started = done or m.first_start <= self.t
            values = [
                p.pid, p.arrival, p.burst, p.priority,
                m.first_start if started else "…",
                m.completion if done else "…",
                m.turnaround if done else "…",
                m.waiting if done else "…",
                m.response if started else "…",
            ]
            for col, v in enumerate(values):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignCenter)
                if col == 0:
                    item.setForeground(QColor(theme.color_for(p.pid, pids)))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                self.results_table.setItem(row, col, item)
        a = r.aggregates
        if completed_now is None:
            self.averages_label.setText(
                f"<b>Avg WT</b> = {format_avg(a.avg_waiting)} ms &nbsp;·&nbsp; "
                f"<b>Avg TAT</b> = {format_avg(a.avg_turnaround)} ms &nbsp;·&nbsp; "
                f"<b>Avg RT</b> = {format_avg(a.avg_response)} ms &nbsp;·&nbsp; "
                f"<b>CPU utilization</b> = {format_percent(a.cpu_utilization)} &nbsp;·&nbsp; "
                f"<b>Throughput</b> = {format_throughput(a.throughput)} &nbsp;·&nbsp; "
                f"<b>Context switches</b> = {a.context_switches}"
            )
        else:
            self.averages_label.setText("<i>Averages appear when every process has completed.</i>")

    def _fill_formulas(self) -> None:
        r = self.result
        assert r is not None
        html = ["<h3>Per process</h3><table cellspacing=6>"]
        for row in process_breakdown(r):
            html.append(
                f"<tr><td><b>{row['pid']}</b></td><td><code>{row['tat']}</code></td>"
                f"<td><code>{row['wt']}</code></td><td><code>{row['rt']}</code></td></tr>"
            )
        html.append("</table><h3>Whole schedule</h3><ul>")
        for line in summary_lines(r):
            html.append(f"<li><code>{line}</code></li>")
        html.append(
            "</ul><p style='color:%s'>Formulas from lecture 3 OS(1).pdf pp. 6–8: TAT is the time from "
            "submission to completion; WT is the total time spent waiting in the ready queue.</p>" % theme.TEXT_SECONDARY
        )
        self.formulas.setHtml("".join(html))

    def _fill_lecture_check(self) -> None:
        r = self.result
        p = self.preset
        assert r is not None
        self.lecture_badge.setText("")
        if p is None:
            self.lecture_check.setHtml(
                "<p>This input is not a lecture example. Choose one of the <b>Lecture:</b> examples to compare "
                "the simulator with the slides.</p>"
            )
            return
        if p.is_lecture_exercise:
            self.lecture_check.setHtml(
                f"<h3>{p.title}</h3><p>Source: {p.source}</p><p>The lecture gives this as an exercise "
                "<b>without an answer</b>. The schedule shown was computed by the simulator using the "
                "lecture's rules. Try solving it by hand first, then check yourself in the Practice tab.</p>"
            )
            self.lecture_badge.setText("📝 lecture exercise")
            return
        if p.expected is None:
            self.lecture_check.setHtml(f"<h3>{p.title}</h3><p>{p.description}</p><p>(Demo scenario, not from the lecture.)</p>")
            return
        same_setup = p.algorithm == r.algorithm_key and (p.algorithm != "rr" or p.quantum == r.quantum) and r.cs_time == 0
        if not same_setup:
            self.lecture_check.setHtml(
                f"<h3>{p.title}</h3><p>The lecture solves this example with "
                f"<b>{p.algorithm.upper()}</b>{' Q=%d' % p.quantum if p.algorithm == 'rr' else ''} and no "
                "context-switch time. You changed the settings, so there is no slide answer to compare with. "
                "Reload the example to compare.</p>"
            )
            return
        e = p.expected
        gantt_ok = r.gantt_sequence() == e.gantt
        rows = []
        all_ok = gantt_ok
        for proc in r.processes:
            m = r.per_process[proc.pid]
            ok = e.waiting[proc.pid] == m.waiting and e.turnaround[proc.pid] == m.turnaround
            all_ok &= ok
            mark = "✔" if ok else "✘"
            rows.append(
                f"<tr><td><b>{proc.pid}</b></td><td>{e.waiting[proc.pid]}</td><td>{m.waiting}</td>"
                f"<td>{e.turnaround[proc.pid]}</td><td>{m.turnaround}</td><td>{mark}</td></tr>"
            )
        avg_note = ""
        exact = format_avg(r.aggregates.avg_waiting)
        if exact.split(" ")[0] != e.avg_waiting_text:
            avg_note = (
                f" (the slide writes <b>{e.avg_waiting_text}</b>, which truncates the exact value "
                f"{exact}; the simulator rounds to 2 decimals)"
            )
        html = (
            f"<h3>{p.title}</h3><p>Source: <b>{p.source}</b></p>"
            f"<p>Gantt chart order and times: {'✔ identical to the slide' if gantt_ok else '✘ different'}</p>"
            "<table cellspacing=8><tr><th>Process</th><th>WT (lecture)</th><th>WT (simulator)</th>"
            "<th>TAT (lecture)</th><th>TAT (simulator)</th><th></th></tr>"
            + "".join(rows)
            + f"</table><p>Average WT: lecture {e.avg_waiting_text}, simulator {exact}{avg_note}.</p>"
        )
        self.lecture_check.setHtml(html)
        color = theme.SUCCESS if all_ok else theme.ERROR
        self.lecture_badge.setText(
            f"<span style='color:{color}; font-weight:700'>{'✔ matches the lecture' if all_ok else '✘ differs from lecture'}</span>"
        )

    # ------------------------------------------------------------------ export
    def save_png(self) -> None:
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Gantt chart", "gantt.png", "PNG image (*.png)")
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        if self.chart.grab().save(path, "PNG"):
            self.status_message.emit(f"Saved {path}")
        else:
            self.status_message.emit("Could not save the image.")
