"""Dark theme: the colour palette, the Qt style sheet and per-process colours."""

from __future__ import annotations

# Base palette ---------------------------------------------------------------
BG = "#14161c"          # window background
SURFACE = "#1d2029"     # panels / cards
SURFACE_2 = "#262a36"   # inputs, table headers
BORDER = "#333849"
TEXT = "#e6e8ef"
TEXT_MUTED = "#9aa1b5"
ACCENT = "#5b9cff"      # primary actions, selection
GOOD = "#3ecf8e"        # "best" highlight, correct answers
BAD = "#ff6b6b"         # wrong answers, errors
WARN = "#ffb547"
IDLE_COLOR = "#3a3f4f"
CS_COLOR = "#7a5c2e"

# Process colours: distinct, readable on a dark background, in a fixed order.
PROCESS_COLORS = [
    "#5b9cff", "#ff8a5b", "#3ecf8e", "#c084fc", "#ffd166", "#ef476f",
    "#06d6a0", "#f78c6b", "#83c5be", "#e5989b", "#a0c4ff", "#b5e48c",
]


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


STYLE_SHEET = f"""
* {{ font-size: 10pt; }}
QMainWindow, QWidget {{ background: {BG}; color: {TEXT}; }}
QLabel, QCheckBox, QRadioButton {{ background: transparent; }}
QGroupBox > QWidget {{ background: transparent; }}
QToolTip {{ background: {SURFACE_2}; color: {TEXT}; border: 1px solid {BORDER}; padding: 6px; }}
QGroupBox {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px;
    margin-top: 14px; padding: 10px 8px 8px 8px; font-weight: 600;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {TEXT_MUTED}; }}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 8px; top: -1px; background: {BG}; }}
QTabBar::tab {{
    background: {SURFACE}; color: {TEXT_MUTED}; padding: 8px 18px; margin-right: 2px;
    border-top-left-radius: 6px; border-top-right-radius: 6px;
}}
QTabBar::tab:selected {{ background: {SURFACE_2}; color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}
QPushButton {{
    background: {SURFACE_2}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 6px 12px;
}}
QPushButton:hover {{ border-color: {ACCENT}; }}
QPushButton:pressed {{ background: {BORDER}; }}
QPushButton:disabled {{ color: #5c6275; }}
QPushButton#primary {{ background: {ACCENT}; color: #0b1020; border: none; font-weight: 700; }}
QPushButton#primary:hover {{ background: #79b0ff; }}
QLineEdit, QSpinBox, QComboBox, QTextEdit, QPlainTextEdit {{
    background: {SURFACE_2}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 5px; padding: 4px 6px; selection-background-color: {ACCENT};
}}
QComboBox QAbstractItemView {{ background: {SURFACE_2}; color: {TEXT}; selection-background-color: {ACCENT}; }}
QTableWidget, QTableView, QListWidget, QTextBrowser {{
    background: {SURFACE}; alternate-background-color: #20232d; color: {TEXT};
    border: 1px solid {BORDER}; border-radius: 6px; gridline-color: {BORDER};
    selection-background-color: #2f4f80;
}}
QHeaderView::section {{
    background: {SURFACE_2}; color: {TEXT_MUTED}; border: none;
    border-right: 1px solid {BORDER}; padding: 5px; font-weight: 600;
}}
QScrollBar:vertical, QScrollBar:horizontal {{ background: {SURFACE}; width: 10px; height: 10px; }}
QScrollBar::handle {{ background: {BORDER}; border-radius: 5px; min-height: 20px; min-width: 20px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {ACCENT}; width: 14px; margin: -6px 0; border-radius: 7px; }}
QStatusBar {{ background: {SURFACE}; color: {TEXT_MUTED}; }}
QMenuBar {{ background: {SURFACE}; color: {TEXT}; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {ACCENT}; color: #0b1020; }}
QMenu {{ background: {SURFACE}; color: {TEXT}; border: 1px solid {BORDER}; }}
QSplitter::handle {{ background: {BORDER}; }}
QLabel#title {{ font-size: 13pt; font-weight: 700; }}
QLabel#muted {{ color: {TEXT_MUTED}; }}
QFrame#card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 10px; }}
QFrame#cardBest {{ background: #183528; border: 1px solid {GOOD}; border-radius: 10px; }}
QCheckBox {{ spacing: 6px; }}
"""
