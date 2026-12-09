"""Import and export process lists as CSV or JSON, plus results as CSV.

CSV format (header required, priority optional):
    pid,arrival,burst,priority
    P1,0,24,3

JSON format:
    {"quantum": 4, "processes": [{"pid": "P1", "arrival": 0, "burst": 24, "priority": 3}, ...]}
    A plain list of process objects is also accepted.

Every problem is raised as ValidationError with a message ready for a dialog box.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .algorithms.base import SchedulingError, validate_processes
from .models import Process, ScheduleResult


class ValidationError(ValueError):
    """Bad file or bad values; the message is shown to the user as is."""


def parse_int(value, field_name: str, row_label: str) -> int:
    """Convert a cell to an int, accepting '3' and '3.0' but not '3.5' or 'abc'."""
    if isinstance(value, bool):
        raise ValidationError(f"{row_label}: {field_name} must be a whole number.")
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if text == "":
        raise ValidationError(f"{row_label}: {field_name} is empty.")
    try:
        number = float(text)
    except ValueError:
        raise ValidationError(f'{row_label}: {field_name} "{text}" is not a number.') from None
    if not number.is_integer():
        raise ValidationError(f"{row_label}: {field_name} must be a whole number (got {text}).")
    return int(number)


def build_processes(rows: list[dict]) -> list[Process]:
    """Turn dict rows (pid/arrival/burst/priority) into validated Process objects."""
    procs = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValidationError(f"Row {i + 1} is not a process object.")
        norm = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
        label = f"Row {i + 1}"
        pid = str(norm.get("pid", "") or "").strip()
        if not pid:
            raise ValidationError(f"{label}: PID is missing.")
        label = f"Row {i + 1} ({pid})"
        if "arrival" not in norm or "burst" not in norm:
            raise ValidationError(f"{label}: 'arrival' and 'burst' columns are required.")
        arrival = parse_int(norm["arrival"], "arrival time", label)
        burst = parse_int(norm["burst"], "burst time", label)
        prio_raw = norm.get("priority", 0)
        priority = 0 if prio_raw in (None, "") else parse_int(prio_raw, "priority", label)
        procs.append(Process(pid, arrival, burst, priority, order=i))
    try:
        return validate_processes(procs)
    except SchedulingError as exc:
        raise ValidationError(str(exc)) from None


# ---------------------------------------------------------------- CSV
def load_csv(path: str | Path) -> list[Process]:
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            if not reader.fieldnames:
                raise ValidationError("The CSV file is empty.")
            rows = [r for r in reader if any((v or "").strip() for v in r.values() if isinstance(v, str))]
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise ValidationError(f"Could not read the CSV file: {exc}") from None
    return build_processes(rows)


def save_csv(path: str | Path, processes: list[Process]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["pid", "arrival", "burst", "priority"])
        for p in processes:
            w.writerow([p.pid, p.arrival, p.burst, p.priority])


# ---------------------------------------------------------------- JSON
def load_json(path: str | Path) -> tuple[list[Process], int | None]:
    """Return (processes, quantum or None)."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Could not read the JSON file: {exc}") from None
    quantum = None
    if isinstance(data, dict):
        if "processes" not in data:
            raise ValidationError('The JSON object needs a "processes" list.')
        if data.get("quantum") is not None:
            quantum = parse_int(data["quantum"], "quantum", "File")
            if quantum < 1:
                raise ValidationError("File: quantum must be at least 1.")
        data = data["processes"]
    if not isinstance(data, list):
        raise ValidationError("The JSON file must contain a list of processes.")
    return build_processes(data), quantum


def save_json(path: str | Path, processes: list[Process], quantum: int | None = None) -> None:
    payload = {
        "quantum": quantum,
        "processes": [
            {"pid": p.pid, "arrival": p.arrival, "burst": p.burst, "priority": p.priority} for p in processes
        ],
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)


def load_any(path: str | Path) -> tuple[list[Process], int | None]:
    """Pick the loader by file extension."""
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return load_csv(path), None
    if suffix == ".json":
        return load_json(path)
    raise ValidationError("Unsupported file type: use .csv or .json.")


def save_results_csv(path: str | Path, result: ScheduleResult) -> None:
    """Export the per-process results table of one run."""
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["algorithm", result.algorithm])
        w.writerow(["pid", "arrival", "burst", "priority", "completion", "turnaround", "waiting", "response"])
        for p in result.processes:
            m = result.per_process[p.pid]
            w.writerow([m.pid, m.arrival, m.burst, m.priority, m.completion, m.turnaround, m.waiting, m.response])
