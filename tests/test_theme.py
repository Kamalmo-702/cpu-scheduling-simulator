"""The colour theme must stay readable: WCAG AA (4.5:1) for every text/background
pair the UI actually uses, and process colours must stay distinguishable."""

import itertools

import pytest

from scheduler_sim.ui import theme as t

AA = 4.5

TEXT_PAIRS = [
    ("primary text on window", t.TEXT_PRIMARY, t.BG_WINDOW),
    ("primary text on surface", t.TEXT_PRIMARY, t.BG_SURFACE),
    ("primary text on card", t.TEXT_PRIMARY, t.BG_CARD),
    ("primary text on table header", t.TEXT_PRIMARY, t.BG_RAISED),
    ("primary text on selection", t.TEXT_PRIMARY, t.ACCENT_SELECTION),
    ("primary text on best highlight", t.TEXT_PRIMARY, t.ACCENT_SOFT),
    ("navy text on sand button", t.TEXT_ON_ACCENT, t.ACCENT),
    ("navy text on hovered button", t.TEXT_ON_ACCENT, t.ACCENT_HOVER),
    ("navy text on pressed button", t.TEXT_ON_ACCENT, t.ACCENT_PRESSED),
    ("secondary text on window", t.TEXT_SECONDARY, t.BG_WINDOW),
    ("secondary text on surface", t.TEXT_SECONDARY, t.BG_SURFACE),
    ("secondary text on card", t.TEXT_SECONDARY_ON_CARD, t.BG_CARD),
    ("secondary text on best card", t.TEXT_SECONDARY_ON_CARD, t.ACCENT_SOFT),
    ("secondary text on table header", t.TEXT_SECONDARY_ON_CARD, t.BG_RAISED),
    ("success text on its tint", t.SUCCESS, t.SUCCESS_BG),
    ("error text on its tint", t.ERROR, t.ERROR_BG),
    ("success badge on window", t.SUCCESS, t.BG_WINDOW),
    ("error badge on window", t.ERROR, t.BG_WINDOW),
    ("warning on surface", t.WARNING, t.BG_SURFACE),
    ("print text on paper", t.PRINT_TEXT, t.PRINT_BG),
    ("print muted text on paper", t.PRINT_MUTED, t.PRINT_BG),
    ("print text on table header", t.PRINT_TEXT, t.PRINT_HEADER_BG),
    ("print text on best cell", t.PRINT_TEXT, t.PRINT_BEST_BG),
]


@pytest.mark.parametrize("name, fg, bg", TEXT_PAIRS, ids=[p[0] for p in TEXT_PAIRS])
def test_text_contrast_meets_wcag_aa(name, fg, bg):
    assert t.contrast_ratio(fg, bg) >= AA, f"{name}: {t.contrast_ratio(fg, bg):.2f}"


@pytest.mark.parametrize("color", t.PROCESS_COLORS)
def test_pid_labels_readable_on_every_process_color(color):
    # Gantt blocks and PID chips print navy text on the process colour.
    assert t.contrast_ratio(t.TEXT_ON_ACCENT, color) >= AA


def test_process_colors_are_distinct_and_not_idle():
    colors = t.PROCESS_COLORS
    assert 8 <= len(colors) <= 10
    assert colors[0].lower() == t.SAND.lower()  # sand first
    assert len({c.lower() for c in colors}) == len(colors)
    # Every process colour is clearly lighter than the IDLE / CS fills.
    for c in colors:
        assert t.contrast_ratio(c, t.IDLE_COLOR) >= 1.8
    # Pairwise: a noticeable difference (RGB distance).
    for a, b in itertools.combinations(colors, 2):
        ra, rb = t._rgb(a), t._rgb(b)
        assert sum((x - y) ** 2 for x, y in zip(ra, rb)) ** 0.5 > 40, (a, b)


def test_color_for_is_stable():
    pids = ["P1", "P2", "P3"]
    assert t.color_for("P1", pids) == t.PROCESS_COLORS[0]
    assert t.color_for("IDLE", pids) == t.IDLE_COLOR
    assert t.color_for("CS", pids) == t.CS_COLOR
