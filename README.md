# CPU Process Scheduling Simulator

Operating Systems course project #2, "Process Scheduling Simulator".
A desktop application (Python + PySide6) that simulates **FCFS**, **SJF / SJN** and **Round Robin**
(plus bonus **SRTF** and **Priority**), animates their Gantt charts, explains every scheduling decision,
and compares the algorithms on waiting time and turnaround time.

Every definition, formula, tie-breaking rule and worked example follows the course lectures.
They are recorded with file and page references in **[docs/LECTURE_NOTES.md](docs/LECTURE_NOTES.md)**.
All nine worked examples from the lectures are built-in presets and unit tests, and the app reproduces them exactly.

---

## Features

| Tab | What it does |
|---|---|
| **① Simulation** | Gantt chart (one CPU lane like the slides, or one row per process showing waiting time), IDLE blocks, Play / Pause / Step / Reset with a speed slider, live CPU state (running process, ready queue, completed list), a plain-English explanation of **why** each decision was made, the per-process results table (Start, CT, TAT, WT, RT), step-by-step formulas (`WT = TAT − BT = 10 − 4 = 6`) and a **Lecture check** that compares the result with the slide's answer. |
| **② Dashboard** | Runs every algorithm on the same input. KPI cards (Avg WT, Avg TAT, Avg Response, CPU Utilization, Throughput, Context Switches) with the best one highlighted, a comparison table, grouped bar charts, per-process WT/TAT bars, a Round Robin **quantum sweep** chart, and an auto-generated summary of which algorithm did best and why. |
| **③ Practice** | Solve a problem by hand (Gantt order + CT/WT/TAT), press **Check** to get each cell marked right or wrong, ask for hints, or reveal the worked solution. Includes the two unsolved lecture exercises. |
| **④ Theory** | Each algorithm explained in the lectures' terminology, with formulas, pros and cons, preemptive vs non-preemptive behaviour, the lectures' "Explain why?" questions, and the source page for every section. |

Also: an editable process table with validation (bad input always gives a clear dialog, never a crash), a random
generator, presets (all lecture examples, "Convoy effect", "All short jobs", "CPU idle gaps"), CSV/JSON
import and export, a quantum control, an optional context-switch time, PNG export of the charts, and a **PDF report**.

## Screenshots

The dark navy / sand / slate theme: every colour comes from the tokens in
`scheduler_sim/ui/theme.py`, and `tests/test_theme.py` checks WCAG AA text contrast.

| Simulation (mid-playback) | Dashboard |
|---|---|
| ![Simulation tab](docs/screenshots/simulation.png) | ![Dashboard tab](docs/screenshots/dashboard.png) |
| **Practice** | **Theory** |
| ![Practice tab](docs/screenshots/practice.png) | ![Theory tab](docs/screenshots/theory.png) |

PDF report (print-friendly variant of the theme):

![PDF report page](docs/screenshots/report.png)

## Project layout

```
scheduler_sim/
  core/                 pure Python: no Qt, fully unit-tested
    models.py           Process, GanttSlice, Event, ScheduleResult, metrics records
    algorithms/
      base.py           the shared discrete-event engine (IDLE, context switches, event timeline)
      fcfs.py  sjn.py  srtf.py  priority.py  round_robin.py
    metrics.py          CT, TAT, WT, RT, CPU utilization, throughput, context switches
    explain.py          formula breakdowns in the slides' style
    compare.py          KPIs, best algorithm, auto summary
    practice.py         answer checking for the Practice tab
    presets.py          lecture examples (with the lecture's answers) + demos
    io.py               CSV / JSON import & export with validation
  ui/                   PySide6 widgets (main_window, input_panel, gantt_view, dashboard,
                        practice_panel, theory_panel, theme)
  charts.py             matplotlib charts shared by the dashboard and the PDF report
  report.py             PDF report
  main.py               application entry point
tests/                  pytest suite (lecture examples, edge cases, random invariants, I/O)
docs/LECTURE_NOTES.md   what the lectures say: the source of truth
scheduler_sim.spec      PyInstaller build definition
```

## Run from source

Requires **Python 3.11 or newer**.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate          Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Run the tests

```bash
pytest -q
```

The suite has 360+ tests:
- `test_lecture_examples.py`: every worked example from the lectures (E1–E9). Gantt order, WT, TAT and the average must match the slide exactly, and each test cites the lecture file and page.
- `test_edge_cases.py`: a single process, identical arrivals, idle gaps, a quantum larger than every burst (RR = FCFS), Q = 1, the tie-breaking conventions, context-switch time, input validation, and invariants checked on hundreds of random workloads (e.g. "SJF gives the minimum average WT").
- `test_io_metrics_explain.py`, `test_compare_practice.py`: file I/O, formatting, explanations, dashboard logic, practice checking.

## Build the Windows .exe

PyInstaller builds for the operating system it runs on, so build the `.exe` **on Windows**:

```bat
build.bat
```

This creates a venv, installs the requirements, runs the tests and produces
**`dist\CPU-Scheduling-Simulator.exe`**: a single windowed file with the app icon that runs without Python installed.

No Windows PC? Push the project to GitHub and run the **"Build Windows exe"** workflow
(`.github/workflows/build-windows.yml`) from the *Actions* tab. Download the `.exe` from the run's artifacts.

On Linux/macOS, `./build.sh` builds the native single-file executable in the same way.

## Lecture conventions (summary)

| Rule | Source |
|---|---|
| TAT = CT − AT, WT = TAT − BT, RT = first start − AT | lecture 3 OS(1).pdf pp. 6–8 |
| FCFS is non-preemptive; simultaneous arrivals are served in their listed order | Lec 3 pp. 9–11 |
| SJF is non-preemptive; equal bursts → FCFS | Lec 4 p. 2 |
| SRTF preempts only if the new burst is **less than** the remaining time | Lec 4 p. 6 |
| Priority: smallest number = highest priority; preemptive and non-preemptive | Lec 4 p. 9 |
| RR: a new process joins the end of the ready queue | Lec 5 slide 6 |

Conventions for cases the lectures don't cover (agreed before implementation): a new RR arrival is queued
before a preempted process at the same instant; context-switch time defaults to 0; averages are shown to 2 decimals
plus the exact fraction (the slides truncate 17/3 to "5.66"); idle time is shown as IDLE blocks. See
[docs/LECTURE_NOTES.md §5](docs/LECTURE_NOTES.md).

---

## Demo script for the presentation (about 8 minutes)

1. **Introduction (30 s).** Open the app. The left panel is the input, and the tabs are Simulation, Dashboard,
   Practice and Theory. Mention that everything follows the lectures and that the 9 lecture examples are unit tests.
2. **FCFS and the convoy effect (1.5 min).** Examples → *Lecture: FCFS, P1 P2 P3 at time 0* → **Run**.
   Point at the Gantt chart (0, 24, 27, 30) and the average WT of 17, then open the **Lecture check** tab
   ("✔ matches the lecture"). Switch to *Lecture: FCFS, arrival order P2 P3 P1*: the average WT drops to 3.
   This is the convoy effect (Theory tab → FCFS).
3. **SJF vs SRTF with playback (2 min).** Load *Lecture: SRTF with arrival times* → Run → **⏮ Reset**, then
   press **Step ▶** a few times. At t=2 and t=4 the explanation panel shows *why* a preemption happens
   ("P3 needs 1, which is less than P2's remaining 2"). Tick **Per-process rows** to show the waiting periods.
   Switch the algorithm to SJF and run again: the average WT goes from 3 back to 4.
4. **Round Robin and the quantum (1.5 min).** Load *Lecture: Round Robin Q=4* (average WT 5.67, with the note
   that the slide writes 5.66), then set Q = 2 → average WT 6.33. Set *Context switch* = 1 to show the
   "CS" blocks and the CPU utilization falling below 100% (Lec 3: utilization can't reach 100% because of
   context switches).
5. **Dashboard (1.5 min).** Load *Demo: Convoy effect* → Dashboard → **Compare**. Go through the KPI cards
   (best highlighted), the WT/TAT bar charts, the quantum-sweep chart (a smaller Q means more context switches)
   and the auto-written summary.
6. **Practice (45 s).** Practice tab → *Lecture: SJF with arrival times* → enter one wrong value → **Check**
   (green/red cells) → **Show solution** with the step-by-step decisions and formulas.
7. **Wrap-up (15 s).** File → **Export PDF report**, open it, and close with the test results (`pytest -q`).
