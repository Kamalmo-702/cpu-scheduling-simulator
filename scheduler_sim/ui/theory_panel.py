"""Theory tab: the concepts behind each algorithm, in the lectures' own terminology.

Content is paraphrased from the course lectures, and every section names its
source. docs/LECTURE_NOTES.md has the full record.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QSplitter, QTextBrowser, QWidget

from . import theme

M = theme.TEXT_SECONDARY
G = theme.SUCCESS
B = theme.ERROR


def _src(text: str) -> str:
    return f"<p style='color:{M}; font-size:9pt'>📖 Source: {text}</p>"


def _pros_cons(pros: list[str], cons: list[str]) -> str:
    p = "".join(f"<li>{x}</li>" for x in pros)
    c = "".join(f"<li>{x}</li>" for x in cons)
    return (
        f"<table width='100%' cellspacing=8><tr><td valign=top width='50%'><b style='color:{G}'>Advantages</b>"
        f"<ul>{p}</ul></td><td valign=top><b style='color:{B}'>Disadvantages</b><ul>{c}</ul></td></tr></table>"
    )


def _badge(preemptive: str) -> str:
    return (
        f"<p><span style='background:{theme.BG_CARD}; padding:2px 8px; border-radius:4px'>"
        f"<b>{preemptive}</b></span></p>"
    )


TOPICS: list[tuple[str, str]] = [
    (
        "1 · CPU scheduling basics",
        """
<h2>CPU scheduling</h2>
<p>A <b>process</b> is a program in execution, an <i>active</i> entity, while a program on disk is passive.
As it executes, a process changes <b>state</b>: <b>New → Ready → Running → (Waiting) → Terminated</b>.</p>
<p><b>CPU scheduling</b> is the method of selecting a process from the <b>ready queue</b> to be executed
whenever the CPU becomes idle. The <b>short-term (CPU) scheduler</b> makes that choice, and the
<b>dispatcher</b> assigns the CPU to the selected process.</p>
<h3>Preemptive vs non-preemptive</h3>
<ul>
<li><b>Preemptive</b>: the running process can be released from the CPU when another process
(e.g. one with higher priority) arrives and needs execution.</li>
<li><b>Non-preemptive</b>: once the CPU is allocated to a process, the process keeps it until it releases it
(it finishes its burst).</li>
</ul>
<p>The processor is a <i>preemptive resource</i>: it can be taken away from a process with no ill effects.
A printer or CD recorder is a non-preemptive resource.</p>
<h3>Words used in this app</h3>
<table cellspacing=6>
<tr><td><b>Arrival time (AT)</b></td><td>when the process enters the ready queue</td></tr>
<tr><td><b>Burst time (BT)</b></td><td>the CPU (execution) time the process needs</td></tr>
<tr><td><b>Ready queue</b></td><td>processes waiting for the processor</td></tr>
<tr><td><b>Gantt chart</b></td><td>timeline showing which process holds the CPU at each moment</td></tr>
<tr><td><b>Quantum (time slice) Q</b></td><td>the maximum CPU time per turn in Round Robin</td></tr>
</table>
"""
        + _src("Lec 2 Houras.pdf pp. 2–9, 12; lecture 3 OS(1).pdf pp. 2–4"),
    ),
    (
        "2 · Performance parameters",
        f"""
<h2>Performance parameters (scheduling criteria)</h2>
<table cellspacing=8>
<tr><th align=left>Parameter</th><th align=left>Meaning</th><th align=left>Formula in this app</th><th>Goal</th></tr>
<tr><td><b>CPU utilization</b></td><td>percentage of time the CPU is busy out of the total time (busy + idle)</td>
<td><code>busy / total × 100%</code></td><td style='color:{G}'>maximize</td></tr>
<tr><td><b>Throughput</b></td><td>number of processes completed per time unit</td>
<td><code>n / total time</code></td><td style='color:{G}'>maximize</td></tr>
<tr><td><b>Turnaround time (TAT)</b></td><td>total time from submission to completion
(execution time + waiting time)</td><td><code>TAT = CT − AT</code></td><td style='color:{B}'>minimize</td></tr>
<tr><td><b>Waiting time (WT)</b></td><td>sum of all periods spent waiting in the ready queue</td>
<td><code>WT = TAT − BT</code></td><td style='color:{B}'>minimize</td></tr>
<tr><td><b>Response time (RT)</b></td><td>time from submission until the first response (the process starts running)</td>
<td><code>RT = first start − AT</code></td><td style='color:{B}'>minimize</td></tr>
</table>
<p>CT is the <b>completion time</b>: where the process's last block ends on the Gantt chart.</p>
<p><b>Why can't CPU utilization reach 100%?</b> Because of the context switches between active processes.
In practice it ranges from about 40% (lightly loaded) to 90% (heavily loaded).</p>
<p><b>Example</b> (Lec 3 p.10, FCFS): P1=24, P2=3, P3=3 → WT = 0, 24, 27 →
average WT = (0+24+27)/3 = <b>17 ms</b>.</p>
"""
        + _src("lecture 3 OS(1).pdf pp. 6–8, 10"),
    ),
    (
        "3 · FCFS",
        """
<h2>First Come First Serviced (FCFS)</h2>"""
        + _badge("Non-preemptive")
        + """
<p>The process that comes first is executed first. The ready queue is a simple FIFO queue,
and a process keeps the CPU until its burst is finished.</p>
<h3>The convoy effect</h3>
<p>FCFS can give a long average waiting time. If a big process comes first, all the other processes
must wait for it to finish, so the small processes wait a long time and the average waiting time grows.</p>
<p><b>Example</b>: P1=24, P2=3, P3=3 at time 0.<br>
Order P1, P2, P3 → average WT = <b>17 ms</b> (Lec 3 p.10).<br>
Order P2, P3, P1 → average WT = <b>3 ms</b> (Lec 3 p.11).<br>
Same work, very different waiting: try the <i>Convoy effect</i> demo.</p>
"""
        + _pros_cons(
            ["Simplest to understand and implement", "Fair in arrival order; no starvation",
             "Fewest context switches"],
            ["Convoy effect: long average waiting time", "Poor response time for short jobs",
             "Not suitable for time-sharing systems"],
        )
        + _src("lecture 3 OS(1).pdf pp. 9–12"),
    ),
    (
        "4 · SJF (SJN)",
        """
<h2>Shortest Job First (SJF), also called Shortest Job Next (SJN)</h2>"""
        + _badge("Non-preemptive")
        + """
<p>When the CPU is available, it is assigned to the process with the <b>smallest CPU burst</b>.
If two processes have the same burst, <b>FCFS</b> is used to break the tie.</p>
<h3>Why does SJF give the minimum average waiting time?</h3>
<p>Moving a short process before a long one decreases the short process's waiting time <i>more</i> than it
increases the long process's waiting time, so the average waiting time goes down.</p>
<p><b>Example</b> (Lec 4 pp. 3–4): P1=6, P2=8, P3=7, P4=3 at time 0.<br>
FCFS → average WT 10.25 ms. SJF (P4, P1, P3, P2) → average WT <b>7 ms</b>.</p>
<p><b>With arrival times</b> (Lec 4 p.7): P1 keeps the CPU until it finishes even when shorter jobs
arrive, because SJF is non-preemptive.</p>
"""
        + _pros_cons(
            ["Minimum average waiting time for a given set of processes", "Short jobs finish quickly"],
            ["Needs to know the burst length in advance", "Long jobs can starve if short jobs keep arriving",
             "Non-preemptive: a long running job still blocks newly arrived short jobs"],
        )
        + _src("Lec 4.pdf pp. 2–5, 7"),
    ),
    (
        "5 · SRTF (bonus)",
        """
<h2>Shortest Remaining Time First (SRTF)</h2>"""
        + _badge("Preemptive (the preemptive version of SJF)")
        + """
<p>A newly arrived process takes the processor if its execution time is <b>less than</b> the
<b>remaining time</b> of the process currently running. (If they are equal, the running process continues.)</p>
<p><b>Example</b> (Lec 4 p.8): P1 7@0, P2 4@2, P3 1@4, P4 4@5.<br>
Gantt: P1 0–2 · P2 2–4 · P3 4–5 · P2 5–7 · P4 7–11 · P1 11–16 → average WT <b>3 ms</b>
(SJF on the same input gives 4 ms).</p>
"""
        + _pros_cons(
            ["Even lower average waiting time than SJF when processes arrive at different times",
             "Short newcomers do not wait behind long jobs"],
            ["More context switches than SJF", "Needs to know the burst lengths", "Long jobs may starve"],
        )
        + _src("Lec 4.pdf pp. 6–8"),
    ),
    (
        "6 · Priority (bonus)",
        """
<h2>Priority scheduling</h2>"""
        + _badge("Two types: preemptive and non-preemptive")
        + """
<p>A priority number (integer) is associated with each process. The CPU is allocated to the process with
the <b>highest priority = smallest integer</b>.</p>
<ul>
<li><b>Non-preemptive</b>: the chosen process runs until it finishes.</li>
<li><b>Preemptive</b>: a newly arrived process with a higher priority takes the CPU away from the running one.</li>
</ul>
<p>When all processes arrive at time 0, the preemptive and non-preemptive versions give the same schedule
(Lec 4 p.11: P2, P5, P1, P3, P4 → average WT <b>8.2 ms</b>).</p>
<h3>Problem: starvation</h3>
<p>Low-priority processes may never execute (infinite blocking).
<b>Solution: aging</b>, which gradually increases the priority of a process as time passes.</p>
<p><i>This app breaks ties between equal priorities with FCFS, and preempts only for a strictly higher priority.</i></p>
"""
        + _pros_cons(
            ["Important processes are served first", "Flexible: priority can express any policy"],
            ["Starvation of low-priority processes (fix: aging)", "Priorities must be chosen well"],
        )
        + _src("Lec 4.pdf pp. 9–13; Lec 5 slides 2–5"),
    ),
    (
        "7 · Round Robin",
        """
<h2>Round Robin (RR)</h2>"""
        + _badge("Preemptive (by the quantum timer)")
        + """
<p>The CPU is allocated for one <b>quantum time Q</b> (also called the <b>time slice</b>) to each process in the
ready queue, and this is repeated until all processes are finished.
A new process is added to the <b>end</b> of the ready queue.</p>
<ul>
<li>If a process needs <i>less</i> than Q, it finishes and the CPU moves on immediately.</li>
<li>If its quantum expires, it goes back to the end of the ready queue.</li>
<li>In this app, a process that arrives at the same moment a quantum expires is queued <i>before</i> the
preempted process.</li>
</ul>
<p><b>Examples</b> (Lec 5 slides 7–8): P1=24, P2=3, P3=3.<br>
Q=4 → average WT (6+4+7)/3 = 5.67 ms (the slide writes 5.66).<br>
Q=2 → average WT (6+6+7)/3 = <b>6.33 ms</b>.</p>
<h3>Why does a smaller quantum slow the system down?</h3>
<p>Decreasing the quantum increases the number of context switches. That overhead increases the time needed
to finish all the active processes, so the system slows down. See the quantum sweep chart on the Dashboard.</p>
"""
        + _pros_cons(
            ["Fair: every process gets the CPU regularly", "Good response time (time-sharing)",
             "No starvation"],
            ["Many context switches if Q is small", "Behaves like FCFS if Q is very large",
             "Average waiting time is often higher than SJF"],
        )
        + _src("Lec 5 (ppt) slides 6–10"),
    ),
    (
        "8 · Multilevel queues",
        """
<h2>Multilevel queue scheduling</h2>
<p>There are two types:</p>
<h3>Without feedback</h3>
<p>The ready queue is divided into several queues. Each queue has its own <b>priority</b> and its own
<b>scheduling algorithm</b> (FCFS, …). Processes <b>cannot</b> move between queues.</p>
<h3>With feedback</h3>
<p>Processes <b>can</b> move between queues. The lecture's example uses 3 queues:</p>
<pre>  Queue 0:  RR, quantum = 8    (highest priority)
     ↓  not finished? move down
  Queue 1:  RR, quantum = 16
     ↓
  Queue 2:  FCFS               (lowest priority)</pre>
<p><i>The lectures present these concepts without a worked example, so they are explained here but not simulated.</i></p>
"""
        + _src("Lec 5 (ppt) slides 11–12"),
    ),
    (
        "9 · Context switch",
        """
<h2>Context switch</h2>
<p>The time the OS needs to switch the processor from one process to another:</p>
<p style='font-size:12pt'><code>Context switch (Px → Py) = Tx + Ty</code></p>
<ul><li><b>Tx</b>: time to save the state of Px in its PCB (PCBx)</li>
<li><b>Ty</b>: time to load the state of Py from its PCB (PCBy)</li></ul>
<p>A context switch is <b>pure overhead</b>, because the system does no useful work while switching.</p>
<p>The <b>PCB (Process Control Block)</b> represents the process in the OS: process state, address of the next
instruction, priority, memory location and I/O information.</p>
<p>In this app the lecture examples use a context-switch time of 0. Set <i>Context switch</i> to 1 or more
to see "CS" blocks appear on the Gantt chart, and watch the waiting times and CPU utilization change.</p>
"""
        + _src("Lec 2 Houras.pdf pp. 10–11; Lec 5 slide 10"),
    ),
    (
        "10 · “Explain why?” questions",
        """
<h2>Review questions from the lectures</h2>
<p><b>Q: Why does FCFS give a long average waiting time?</b><br>
Because of the convoy effect: if a big process comes first, all the other processes must wait for it, so
the small processes wait a long time.</p>
<p><b>Q: Why does SJF give the minimum average waiting time?</b><br>
Moving a short process before a long one decreases the short one's waiting time more than it increases the
long one's waiting time.</p>
<p><b>Q: Why does a smaller quantum slow down execution in Round Robin?</b><br>
It increases the number of context switches, which increases the time needed to finish the active
processes.</p>
<p><b>Q: Why can't CPU utilization reach 100%?</b><br>
Because of the context switches between active processes.</p>
<p><b>Q: Why is a context switch pure overhead?</b><br>
Because the system does no useful work while switching.</p>
<p><b>Q: Which parameters should be maximized, and which minimized?</b><br>
Maximize CPU utilization and throughput. Minimize turnaround, waiting and response time.</p>
"""
        + _src("lecture 3 OS(1).pdf pp. 7–8, 12; Lec 4.pdf p. 5; Lec 5 slide 10; Lec 2 p. 11"),
    ),
    (
        "11 · Rules this simulator uses",
        """
<h2>Conventions used by the simulator</h2>
<p>Every rule comes from the lectures. Where the lectures don't say, this is what the app does:</p>
<ul>
<li><b>Simultaneous arrivals</b>: the upper row in the table counts as arriving first
(as in Lec 3 p.11, where P2, P3, P1 all arrive at time 0 in that order).</li>
<li><b>Ties</b> (equal burst, remaining time or priority): FCFS.</li>
<li><b>SRTF / preemptive Priority</b>: preempt only if the newcomer is <i>strictly</i> better.</li>
<li><b>Round Robin</b>: a new arrival enters the ready queue before a process whose quantum expires at the
same moment.</li>
<li><b>Idle CPU</b>: when no process is ready, an IDLE block is shown until the next arrival.</li>
<li><b>Context switch time</b>: 0 by default, like every lecture example. The count of switches
(Px → Py with Px ≠ Py) is always shown.</li>
<li><b>Averages</b>: rounded to 2 decimals, with the exact fraction where needed, e.g. 5.67 (17/3).</li>
<li><b>CPU utilization and throughput</b> are measured from time 0 to the last completion.</li>
</ul>
"""
        + _src("docs/LECTURE_NOTES.md, section 5"),
    ),
]


class TheoryPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        split = QSplitter(Qt.Horizontal)
        self.topics = QListWidget()
        self.topics.setMaximumWidth(260)
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(False)
        for title, _ in TOPICS:
            self.topics.addItem(title)
        self.topics.currentRowChanged.connect(self.show_topic)
        split.addWidget(self.topics)
        split.addWidget(self.view)
        split.setStretchFactor(1, 1)
        layout.addWidget(split)
        self.topics.setCurrentRow(0)

    def show_topic(self, row: int) -> None:
        if 0 <= row < len(TOPICS):
            self.view.setHtml(f"<div style='line-height:140%'>{TOPICS[row][1]}</div>")

    def show_algorithm(self, key: str) -> None:
        """Jump to the section for an algorithm key (used by the 'Theory' shortcut)."""
        index = {"fcfs": 2, "sjf": 3, "srtf": 4, "priority_np": 5, "priority_p": 5, "rr": 6}.get(key, 0)
        self.topics.setCurrentRow(index)
