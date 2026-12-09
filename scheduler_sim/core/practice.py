"""Practice mode: check a student's hand-made answer against the simulator.

The student gives
  * the Gantt chart order as text, e.g. "P1 P3 P2 P4" (IDLE optional), and
  * CT, WT and TAT for each process.
Consecutive repeats are merged before comparing, so for Round Robin both
"P1 P2 P3 P1" and "P1 P2 P3 P1 P1 P1 ..." are accepted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .models import CS, IDLE, ScheduleResult


def merge_runs(seq: list[str]) -> list[str]:
    out: list[str] = []
    for pid in seq:
        if not out or out[-1] != pid:
            out.append(pid)
    return out


def correct_order(result: ScheduleResult) -> list[str]:
    """The Gantt order without IDLE/CS blocks, with consecutive repeats merged."""
    return merge_runs([s.pid for s in result.slices if s.pid not in (IDLE, CS)])


def parse_order(text: str, valid_pids: list[str]) -> list[str]:
    """Split 'P1, P3 → P2 | P4' into PIDs (case-insensitive). Unknown names are kept so they show up as wrong."""
    lookup = {p.lower(): p for p in valid_pids}
    tokens = [t for t in re.split(r"[\s,;|>→\-]+", text.strip()) if t]
    out = []
    for t in tokens:
        if t.lower() in ("idle", "cs"):
            continue
        out.append(lookup.get(t.lower(), t))
    return merge_runs(out)


@dataclass
class Feedback:
    order_ok: bool
    expected_order: list[str]
    given_order: list[str]
    #: (pid, field) -> True/False for every filled-in cell; empty cells are "missing"
    cells: dict[tuple[str, str], bool] = field(default_factory=dict)
    missing: list[tuple[str, str]] = field(default_factory=list)

    @property
    def score(self) -> int:
        return int(self.order_ok) + sum(self.cells.values())

    @property
    def total(self) -> int:
        return 1 + len(self.cells) + len(self.missing)

    @property
    def perfect(self) -> bool:
        return self.score == self.total


FIELDS = ("completion", "waiting", "turnaround")


def check_answer(result: ScheduleResult, order_text: str, answers: dict[str, dict[str, str]]) -> Feedback:
    """answers: {pid: {"completion": "7", "waiting": "0", "turnaround": "7"}} (strings from the UI)."""
    pids = [p.pid for p in result.processes]
    expected = correct_order(result)
    given = parse_order(order_text, pids)
    fb = Feedback(order_ok=given == expected, expected_order=expected, given_order=given)
    for pid in pids:
        m = result.per_process[pid]
        for f in FIELDS:
            raw = (answers.get(pid, {}).get(f) or "").strip()
            if not raw:
                fb.missing.append((pid, f))
                continue
            try:
                value = float(raw)
            except ValueError:
                fb.cells[(pid, f)] = False
                continue
            fb.cells[(pid, f)] = value == getattr(m, f)
    return fb
