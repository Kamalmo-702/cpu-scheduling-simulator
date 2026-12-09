"""Launcher used by `python main.py` and by PyInstaller."""

import sys

from scheduler_sim.main import main

if __name__ == "__main__":
    sys.exit(main())
