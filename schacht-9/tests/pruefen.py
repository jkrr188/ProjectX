#!/usr/bin/env python3
"""Alle Tests von Schacht 9 auf einmal: Spiellogik und Ablauf (Godot, headless) und die Python-Skripte.

    python3 schacht-9/tests/pruefen.py

Godot wird wie in bauen.py gefunden ($GODOT, godot im Suchpfad oder die geladene Kopie in ~/.cache/schacht-9/).
Ein Lauf gilt nur als grün, wenn Godot keine Skriptfehler meldet – GDScript-Fehler brechen Tests sonst nicht ab.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
SPIEL = HIER.parent / "spiel"
sys.path.insert(0, str(HIER.parent))
import bauen  # noqa: E402

FEHLERZEICHEN = ("SCRIPT ERROR", "Parse Error", "Compile Error", "ERROR:")


def godot_test(godot: str, skript: str) -> bool:
    lauf = subprocess.run([godot, "--headless", "--path", str(SPIEL), "--script", skript],
                          capture_output=True, text=True, timeout=600)
    ausgabe = lauf.stdout + lauf.stderr
    fehler = [z for z in ausgabe.splitlines() if any(f in z for f in FEHLERZEICHEN)]
    zusammenfassung = [z for z in ausgabe.splitlines() if "Prüfungen" in z or "FEHLER" in z]
    for z in zusammenfassung + fehler[:20]:
        print("  " + z)
    return lauf.returncode == 0 and not fehler


def main() -> int:
    godot = bauen.godot()
    subprocess.run([godot, "--headless", "--path", str(SPIEL), "--import"], capture_output=True, timeout=600)
    ok = True
    for skript in ("res://tests/test_logik.gd", "res://tests/test_ablauf.gd"):
        if (SPIEL / skript.removeprefix("res://")).is_file():
            print(skript)
            ok &= godot_test(godot, skript)
    for datei in ("test_installieren.py", "test_bauen.py"):
        print(datei)
        lauf = subprocess.run([sys.executable, str(HIER / datei)], capture_output=True, text=True)
        print("  " + (lauf.stderr.strip().splitlines() or ["?"])[-1])
        ok &= lauf.returncode == 0
    print("Alles grün." if ok else "Es gibt Fehler.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
