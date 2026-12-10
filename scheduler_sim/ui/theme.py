"""Theme: the single source of truth for every colour in the app.

Palette ("twinkle"-style dark UI): dark navy, warm sand accent, slate surfaces.
Every other module takes its colours from the named tokens below. Derived shades
are computed from the four source colours with `mix()`, so the whole look can be
changed here. This module imports no Qt or matplotlib, so the core, the charts,
the PDF report and the tests can all use it.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Colour helpers
# ---------------------------------------------------------------------------


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """Blend colour a into colour b: t=1 gives a, t=0 gives b."""
    ra, ga, ba = _rgb(a)
    rb, gb, bb = _rgb(b)
    return "#{:02x}{:02x}{:02x}".format(
        round(ra * t + rb * (1 - t)), round(ga * t + gb * (1 - t)), round(ba * t + bb * (1 - t))
    )


def rgba(hex_color: str, alpha: float) -> str:
    """CSS rgba() string for Qt style sheets."""
    r, g, b = _rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def relative_luminance(hex_color: str) -> float:
    """WCAG 2.x relative luminance."""

    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in _rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG contrast ratio between two colours (1..21). AA for normal text needs 4.5."""
    la, lb = relative_luminance(fg), relative_luminance(bg)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------------------
# Source palette
# ---------------------------------------------------------------------------
NAVY = "#202332"
SAND = "#BC9876"
SLATE = "#434E60"
MIST = "#8B9A9F"

# ---------------------------------------------------------------------------
# Role tokens
# ---------------------------------------------------------------------------
BG_WINDOW = NAVY                          # window background
BG_SURFACE = "#2B3042"                    # panels, tabs, tables (between navy and slate)
BG_CARD = SLATE                           # KPI cards, inputs, secondary buttons
BG_RAISED = mix(SLATE, BG_SURFACE, 0.5)   # table headers, alternate rows' neighbour shade
BG_ALT_ROW = mix(SLATE, BG_SURFACE, 0.22)  # alternate table rows

ACCENT = SAND                             # primary buttons, selected tab, highlights, sliders
ACCENT_HOVER = mix("#FFFFFF", SAND, 0.15)  # slightly lighter sand
ACCENT_PRESSED = mix("#000000", SAND, 0.08)  # slightly darker sand
ACCENT_SOFT = mix(SAND, BG_SURFACE, 0.30)  # tinted background for "best" cards/cells
ACCENT_SELECTION = mix(SAND, BG_SURFACE, 0.32)  # table/list selection background

TEXT_PRIMARY = "#ECE6DF"                  # warm off-white
TEXT_ON_ACCENT = NAVY                     # navy text on sand (buttons, process blocks)
TEXT_SECONDARY = MIST                     # muted text on window/surface backgrounds
TEXT_SECONDARY_ON_CARD = mix(MIST, TEXT_PRIMARY, 0.45)  # muted text on slate (readable)
TEXT_DISABLED = mix(MIST, BG_CARD, 0.55)

BORDER = rgba(MIST, 0.28)                 # Qt style sheets: mist at low opacity
BORDER_SOLID = mix(MIST, BG_SURFACE, 0.30)  # same look as an opaque colour (charts, grids)

SUCCESS = "#9DBE95"                       # sage green
ERROR = "#E3A29C"                         # dusty red (light enough for AA on its tint)
WARNING = "#D9AE67"                       # sand-amber
SUCCESS_BG = mix(SUCCESS, BG_SURFACE, 0.16)
ERROR_BG = mix(ERROR, BG_SURFACE, 0.16)

# Gantt chart: non-process slices
IDLE_COLOR = mix(MIST, BG_SURFACE, 0.55)  # drawn hatched/dim so it never looks like a process
CS_COLOR = mix(WARNING, BG_SURFACE, 0.55)  # context-switch overhead, hatched

# Process colours: muted, distinguishable, all readable with navy text on top.
PROCESS_COLORS = [
    "#BC9876",  # sand
    "#7FA1C3",  # dusty blue
    "#93B08C",  # sage
    "#C98E9E",  # muted rose
    "#A99BC9",  # lavender grey
    "#5FAFA0",  # teal grey
    "#D6B84E",  # ochre
    "#B9C3CC",  # pale steel
    "#E2CDA0",  # wheat
]

# Chart series colours (dashboard + report): taken from the process palette.
SERIES_WT = PROCESS_COLORS[1]   # dusty blue
SERIES_TAT = PROCESS_COLORS[0]  # sand
SERIES_RT = PROCESS_COLORS[2]   # sage
SERIES_EXTRA = PROCESS_COLORS[3]

# Print-friendly variant for the PDF report: light paper, same accent.
PRINT_BG = "#FFFFFF"
PRINT_TEXT = NAVY
PRINT_MUTED = "#4F5868"                    # slate darkened for print contrast
PRINT_GRID = mix(MIST, "#FFFFFF", 0.35)
PRINT_HEADER_BG = mix(SAND, "#FFFFFF", 0.30)  # light sand table headers
PRINT_BEST_BG = mix(SAND, "#FFFFFF", 0.55)    # stronger sand for "best" cells


def color_for(pid: str, pids: list[str]) -> str:
    """Stable colour for a PID, based on its position in the input table."""
    if pid == "IDLE":
        return IDLE_COLOR
    if pid == "CS":
        return CS_COLOR
    try:
        idx = pids.index(pid)
    except ValueError:
        idx = sum(ord(c) for c in pid)
    return PROCESS_COLORS[idx % len(PROCESS_COLORS)]


def matplotlib_rc(dark: bool = True) -> dict:
    """Shared matplotlib rcParams (used by charts.py for the dashboard, PNG exports and the report)."""
    bg = BG_SURFACE if dark else PRINT_BG
    fg = TEXT_PRIMARY if dark else PRINT_TEXT
    muted = TEXT_SECONDARY if dark else PRINT_MUTED
    grid = BORDER_SOLID if dark else PRINT_GRID
    return {
        "figure.facecolor": bg,
        "axes.facecolor": bg,
        "savefig.facecolor": bg,
        "axes.edgecolor": grid,
        "axes.labelcolor": muted,
        "axes.titlecolor": fg,
        "text.color": fg,
        "xtick.color": muted,
        "ytick.color": muted,
        "grid.color": grid,
        "legend.labelcolor": fg,
    }


# ---------------------------------------------------------------------------
# Qt style sheet
# ---------------------------------------------------------------------------
STYLE_SHEET = f"""
* {{ font-size: 10pt; }}
QMainWindow, QWidget, QDialog, QMessageBox {{ background: {BG_WINDOW}; color: {TEXT_PRIMARY}; }}
QLabel, QCheckBox, QRadioButton {{ background: transparent; color: {TEXT_PRIMARY}; }}
QGroupBox > QWidget {{ background: transparent; }}
QToolTip {{
    background: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 6px;
}}
QGroupBox {{
    background: {BG_SURFACE}; border: 1px solid {BORDER}; border-radius: 10px;
    margin-top: 14px; padding: 10px 8px 8px 8px; font-weight: 600;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 4px; color: {TEXT_SECONDARY}; }}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; top: -1px; background: {BG_WINDOW}; }}
QTabBar::tab {{
    background: {BG_SURFACE}; color: {TEXT_SECONDARY}; padding: 8px 18px; margin-right: 3px;
    border-top-left-radius: 8px; border-top-right-radius: 8px;
}}
QTabBar::tab:hover {{ color: {TEXT_PRIMARY}; }}
QTabBar::tab:selected {{ background: {BG_CARD}; color: {TEXT_PRIMARY}; border-bottom: 2px solid {ACCENT}; }}
QPushButton {{
    background: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER};
    border-radius: 8px; padding: 6px 12px;
}}
QPushButton:hover {{ border-color: {ACCENT}; }}
QPushButton:pressed {{ background: {BG_RAISED}; }}
QPushButton:disabled {{ color: {TEXT_DISABLED}; background: {BG_RAISED}; }}
QPushButton#primary {{ background: {ACCENT}; color: {TEXT_ON_ACCENT}; border: none; font-weight: 700; }}
QPushButton#primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#primary:pressed {{ background: {ACCENT_PRESSED}; }}
QPushButton#primary:disabled {{ background: {BG_RAISED}; color: {TEXT_DISABLED}; }}
QLineEdit, QSpinBox, QComboBox, QTextEdit, QPlainTextEdit {{
    background: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 4px 6px;
    selection-background-color: {ACCENT}; selection-color: {TEXT_ON_ACCENT};
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {ACCENT}; }}
QSpinBox:disabled, QComboBox:disabled {{ color: {TEXT_DISABLED}; background: {BG_RAISED}; }}
QComboBox QAbstractItemView {{
    background: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER};
    selection-background-color: {ACCENT}; selection-color: {TEXT_ON_ACCENT};
}}
QTableWidget, QTableView, QListWidget, QTextBrowser {{
    background: {BG_SURFACE}; alternate-background-color: {BG_ALT_ROW}; color: {TEXT_PRIMARY};
    border: 1px solid {BORDER}; border-radius: 8px; gridline-color: {BORDER_SOLID};
    selection-background-color: {ACCENT_SELECTION}; selection-color: {TEXT_PRIMARY};
}}
QHeaderView::section {{
    background: {BG_RAISED}; color: {TEXT_SECONDARY_ON_CARD}; border: none;
    border-right: 1px solid {BORDER_SOLID}; padding: 5px; font-weight: 600;
}}
QTableCornerButton::section {{ background: {BG_RAISED}; border: none; }}
QScrollBar:vertical, QScrollBar:horizontal {{ background: {BG_SURFACE}; width: 10px; height: 10px; border: none; }}
QScrollBar::handle {{ background: {BG_CARD}; border-radius: 5px; min-height: 20px; min-width: 20px; }}
QScrollBar::handle:hover {{ background: {MIST}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QSlider::groove:horizontal {{ height: 4px; background: {BG_CARD}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {ACCENT}; width: 14px; margin: -6px 0; border-radius: 7px; }}
QSlider::handle:horizontal:hover {{ background: {ACCENT_HOVER}; }}
QProgressBar {{ background: {BG_CARD}; border: none; border-radius: 4px; color: {TEXT_PRIMARY}; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 4px; }}
QStatusBar {{ background: {BG_SURFACE}; color: {TEXT_SECONDARY}; }}
QStatusBar QLabel {{ color: {TEXT_SECONDARY}; }}
QMenuBar {{ background: {BG_SURFACE}; color: {TEXT_PRIMARY}; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {ACCENT}; color: {TEXT_ON_ACCENT}; }}
QMenu {{ background: {BG_SURFACE}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: 6px; }}
QMenu::separator {{ height: 1px; background: {BORDER_SOLID}; margin: 4px 8px; }}
QSplitter::handle {{ background: {BG_SURFACE}; }}
QLabel#title {{ font-size: 13pt; font-weight: 700; color: {TEXT_PRIMARY}; }}
QLabel#muted {{ color: {TEXT_SECONDARY}; }}
QFrame#card {{ background: {BG_CARD}; border: 1px solid {BORDER}; border-radius: 12px; }}
QFrame#card QLabel#muted {{ color: {TEXT_SECONDARY_ON_CARD}; }}
QFrame#cardBest {{ background: {ACCENT_SOFT}; border: 1px solid {ACCENT}; border-radius: 12px; }}
QFrame#cardBest QLabel#muted {{ color: {TEXT_SECONDARY_ON_CARD}; }}
QCheckBox {{ spacing: 6px; }}
QCheckBox::indicator {{
    width: 14px; height: 14px; border-radius: 4px; border: 1px solid {MIST}; background: {BG_CARD};
}}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}
"""
