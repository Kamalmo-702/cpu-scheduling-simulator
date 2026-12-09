"""Entry point: python -m scheduler_sim.main   (or run main.py / the .exe)."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path


def resource_path(relative: str) -> Path:
    """Path to a bundled resource, both from source and inside the PyInstaller .exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / relative


def main() -> int:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    from . import APP_NAME
    from .ui.main_window import MainWindow
    from .ui.theme import STYLE_SHEET

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE_SHEET)
    icon = resource_path("assets/icon.png")
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))

    def excepthook(exc_type, exc, tb):
        """Last line of defence: show unexpected errors instead of closing the app."""
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        sys.stderr.write(text)
        QMessageBox.critical(None, "Unexpected error", f"{exc}\n\n{text[-1500:]}")

    sys.excepthook = excepthook

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
