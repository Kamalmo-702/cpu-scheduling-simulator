# Lecture Notes — CPU Scheduling (source of truth for the simulator)

These notes record exactly what the course lectures say. Every formula, rule and
worked example implemented in the simulator is taken from here. Page numbers are
PDF page / slide numbers.

| File | Pages | Topics |
|---|---|---|
| `Lec 2 Houras.pdf` | 13 | Process, resource, preemptive/non-preemptive resources, process states, PCB, context switch, schedulers |
| `lecture 3 OS(1).pdf` | 13 | CPU scheduling, loader vs dispatcher, preemptive vs non-preemptive scheduling, performance parameters, FCFS |
| `Lec 4.pdf` | 13 | SJF, SRTF, Priority scheduling (+ unsolved exercise) |
| `Lec 5 حورسsend.ppt` | 17 | Priority (+ unsolved exercise), Round Robin, Multilevel Queue (with/without feedback), Threading |
| `OS_Projects_Final.pdf` | 3 | Project sheet (project #2: Process Scheduling Simulator) |

---

## 1. Terminology (Lec 2, Lec 3)

- **Process**: a program in execution (active entity). A program is passive. *(Lec 2, p. 2)*
- **Resource**: anything used by active processes (hardware or software). The **processor is a preemptive resource**. *(Lec 2, pp. 2–5)*
- **Process states**: New, Ready, Running, Waiting, Terminated. The **dispatcher** moves Ready → Running. *(Lec 2, pp. 8–9)*
- **PCB (Process Control Block)**: represents the process in the OS (state, next-instruction address, priority, memory location, I/O info). *(Lec 2, p. 10)*
- **Context switch**: "the time needed by OS to switch the processor from a process to another". `Context switch(Px → Py) = Tx + Ty`, where Tx is the time to save Px's state into PCBx and Ty is the time to load Py's state from PCBy. It is **pure overhead**, because the system does no useful work while switching. *(Lec 2, p. 11)*
- **Short-term scheduler (CPU scheduler)**: selects which process runs next and allocates the CPU. *(Lec 2, p. 12)*
- **Dispatcher**: assigns the CPU to one process from the **ready queue**. The loader moves a program from disk to memory. *(Lec 3, p. 2)*
- **CPU scheduling**: "the method to select a process from the ready queue to be executed by CPU whenever the CPU becomes idle". *(Lec 3, p. 3)*
- **Preemptive scheduling**: allows releasing the currently executing process from the CPU when another higher-priority process arrives and needs execution. **Non-preemptive**: once the CPU is allocated, the process keeps it until it releases it. *(Lec 3, p. 4)*
- Lecture wording to reuse in the UI: *burst time / execution time*, *arrival time*, *ready queue*, *Gant chart* (the slides' spelling; the UI uses "Gantt chart"), *Waiting Time (WT)*, *Turnaround Time (TAT)*, *quantum time (time slice) Q*, *milliseconds*.

## 2. Performance parameters (Lec 3, pp. 6–8)

| Parameter | Lecture definition | Formula used in simulator | Goal |
|---|---|---|---|
| CPU utilization | percentage of time the CPU is busy relative to the total time (busy + idle) | `busy / makespan × 100%`, with makespan = last completion time (time 0 → end) | maximize |
| System throughput | number of processes completed per time unit | `n / makespan` (processes per ms) | maximize |
| Turnaround time | total time from submission to completion; equals execution time + waiting times | `TAT = CT − AT` | minimize |
| Waiting time | sum of all periods the process spends waiting in the ready queue | `WT = TAT − BT` (no I/O in the model) | minimize |
| Response time | from submission until the first response is produced | `RT = (first time on CPU) − AT` | minimize |
| Completion time | (implied by the Gantt chart: the end of the process's last slice) | `CT` | — |

- The lecture adds that utilization ranges from 40% (light load) to 90% (heavy), and "cannot reach 100% because of the context switch between active processes".
- The lecture examples print averages like `(6+4+7)/3 = 5.66`, which truncates 17/3. **Decision:** the simulator shows 2-dp rounding plus the exact fraction, e.g. `5.67 (17/3)`.
- The lectures never compute response time numerically. The formula above is the standard reading of the definition.

## 3. Algorithms

### FCFS: First Come First Serviced (Lec 3, p. 9)
- "The process that comes first will be executed first." **Not preemptive.**
- Weakness: the **convoy effect**. All other processes must wait for a big process that comes first, which gives a long average WT. *(Lec 3, p. 12)*

### SJF: Shortest-Job-First (Lec 4, p. 2). This is the project sheet's "SJN".
- When the CPU is available, it is assigned to the process with the **smallest CPU burst** (**non-preemptive**).
- **Tie rule:** "If two processes have the same next CPU burst, FCFS is used."
- Why it gives the minimum average WT: moving a short process before a long one decreases the short process's WT more than it increases the long one's. *(Lec 4, p. 5)*

### SRTF: Shortest-Remaining-Time-First (Lec 4, p. 6)
- "A preemptive version of the Shortest Job First."
- A new process gains the processor if its execution time is **less than** the remaining time of the running one. Strict `<`, so equality does **not** preempt.

### Priority scheduling (Lec 4, p. 9 / Lec 5, p. 2)
- An integer priority number is associated with each process. The CPU goes to the highest priority, which is the **smallest integer**.
- Two types: **preemptive** and **non-preemptive**.
- Problem: **starvation** (infinite blocking). Solution: **aging** (increase priority as time passes). *(Lec 4, p. 10)*
- Note: when all processes arrive at time 0, preemptive ≡ non-preemptive. *(Lec 4, p. 11)*

### Round Robin (Lec 5, p. 6)
- Allocate the CPU for one **quantum time (time slice) Q** to each process in the ready queue. Repeat until all processes finish.
- "A new process is added to the end of the ready queue."
- If the quantum decreases, execution slows down, because there are more context switches. *(Lec 5, p. 10)*

### Multilevel queue scheduling (Lec 5, pp. 11–12): concept only, no worked example
- Without feedback: the ready queue is divided into several queues, each with its own priority and algorithm. Processes cannot move between queues.
- With feedback: processes can move between queues. The diagram shows Queue 0 (Q=8) → Queue 1 (Q=16) → Queue 2 (FCFS).
- → Included in the Theory panel only.

## 4. Worked examples (all times in ms). Each one is a preset and an exact-match unit test.

| ID | Source | Algorithm | Input (PID burst [priority] @arrival) | Lecture Gantt chart | WT | TAT | Avg WT |
|---|---|---|---|---|---|---|---|
| E1 | Lec 3 p.10 | FCFS | P1 24, P2 3, P3 3, all @0, order P1,P2,P3 | P1 0–24 · P2 24–27 · P3 27–30 | 0, 24, 27 | 24, 27, 30 | 17 |
| E2 | Lec 3 p.11 | FCFS | same bursts, arrival order **P2, P3, P1**, all @0 | P2 0–3 · P3 3–6 · P1 6–30 | P1 6, P2 0, P3 3 | P1 30, P2 3, P3 6 | 3 |
| E3 | Lec 4 p.3 | FCFS | P1 6, P2 8, P3 7, P4 3, all @0 | P1 0–6 · P2 6–14 · P3 14–21 · P4 21–24 | 0, 6, 14, 21 | 6, 14, 21, 24 | 10.25 |
| E4 | Lec 4 p.4 | SJF | same as E3 | P4 0–3 · P1 3–9 · P3 9–16 · P2 16–24 | 3, 16, 9, 0 | 9, 24, 16, 3 | 7 |
| E5 | Lec 4 p.7 | SJF | P1 7@0, P2 4@2, P3 1@4, P4 4@5 | P1 0–7 · P3 7–8 · P2 8–12 · P4 12–16 | 0, 6, 3, 7 | 7, 10, 4, 11 | 4 |
| E6 | Lec 4 p.8 | SRTF | same as E5 | P1 0–2 · P2 2–4 · P3 4–5 · P2 5–7 · P4 7–11 · P1 11–16 | 9, 1, 0, 2 | 16, 5, 1, 6 | 3 |
| E7 | Lec 4 p.11 = Lec 5 p.4 | Priority | P1 10[3], P2 1[1], P3 2[4], P4 1[5], P5 5[2], all @0 | P2 0–1 · P5 1–6 · P1 6–16 · P3 16–18 · P4 18–19 | 6, 0, 16, 18, 1 | 16, 1, 18, 19, 6 | 8.2 |
| E8 | Lec 5 p.7 | RR Q=4 | P1 24, P2 3, P3 3, all @0 | P1 0–4 · P2 4–7 · P3 7–10 · P1 10–14 · 14–18 · 18–22 · 22–26 · 26–30 | 6, 4, 7 | 30, 7, 10 | 5.66 (= 17/3) |
| E9 | Lec 5 p.8 | RR Q=2 | P1 24, P2 3, P3 3, all @0 | P1 0–2 · P2 2–4 · P3 4–6 · P1 6–8 · P2 8–9 · P3 9–10 · P1 10–12 · … (2-ms slices) … · 28–30 | 6, 6, 7 | 30, 9, 10 | 6.33 |

### Unsolved exercises (no answer in the lecture; the simulator computes it and the app labels it so)
- **X1** (Lec 4 p.13): preemptive and non-preemptive priority. P1 5[3]@0, P2 9[4]@2, P3 4[1]@3, P4 2[2]@5, P5 1[5]@6, P6 8[2]@8.
- **X2** (Lec 5 p.5): preemptive and non-preemptive priority. P1 5[3]@0, P2 6[1]@2, P3 4[2]@5, P4 2[5]@7, P5 5[4]@9.

### Observations from the Gantt chart images
- **E2:** for processes arriving at the same time, the *listed arrival order* decides FCFS order, not the PID number. The simulator breaks ties by arrival time, then by input row order.
- **E8/E9:** the slides draw every quantum as a separate block, even when P1 runs alone (P1 | P1 | P1 …). The simulator draws the same quantum boundaries. A P1 → P1 boundary is **not** a context switch.
- No lecture Gantt chart contains idle time or context-switch time, and all WT values assume zero switching cost.

## 5. Conventions decided for cases the lectures do not cover

| # | Situation | Decision | Decided by |
|---|---|---|---|
| D1 | RR: a new arrival and a quantum expiry at the same instant | The new arrival is enqueued **before** the preempted process | user |
| D2 | Context-switch overhead | Default 0 (all lecture examples match). An optional CS time inserts "CS" slices. The CS count is always reported (each Px → Py with Px ≠ Py, excluding the first dispatch) | user |
| D3 | Rounding averages | 2 dp, rounded, plus the exact fraction | user |
| D4 | Extra algorithms | SRTF, Priority (non-preemptive), Priority (preemptive). MLQ/MLFQ are theory only | user |
| D5 | Name "SJN" (project sheet) vs "SJF" (lectures) | UI shows "SJF (Shortest Job First / SJN)" | lectures win |
| D6 | CPU idle (no process ready) | An "IDLE" slice until the next arrival. Utilization and throughput are measured over [0, last completion] | default |
| D7 | Priority ties / preemption | Ties go FCFS (as in SJF). Preemption only on **strictly** higher priority (as in SRTF's strict `<`) | default |
| D8 | SRTF ties among ready processes | FCFS (arrival, then input order) | default |
