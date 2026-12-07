#!/usr/bin/env python3
"""Kurzform für alle Tests von Schacht 9:  python3 schacht-9/pruefen.py  (ruft tests/pruefen.py auf)."""

import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    ziel = Path(__file__).resolve().parent / "tests" / "pruefen.py"
    sys.argv[0] = str(ziel)
    runpy.run_path(str(ziel), run_name="__main__")
