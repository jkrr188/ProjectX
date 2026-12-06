"""CTF-Werkbank: Ziele, Terminal, Portscan und Kodier-Werkzeuge unter einer Oberfläche."""

from __future__ import annotations

import hashlib
from pathlib import Path

APP = "ctf-werkbank"


def stand(ordner: Path | None = None) -> str:
    """Fingerabdruck des Server-Codes auf der Platte.

    Die Oberfläche (`static/`) wird bei jedem Abruf frisch gelesen, der Server-Code aber nur beim Start.
    Nach einem Update passen beide erst wieder zusammen, wenn der Server neu startet. Daran, dass sich
    dieser Wert seit dem Start geändert hat, merken Server und Starter, dass es so weit ist.
    """
    ordner = Path(ordner) if ordner else Path(__file__).resolve().parent
    summe = hashlib.sha256()
    for datei in sorted(ordner.glob("*.py")):
        try:
            inhalt = datei.read_bytes()
        except OSError:
            continue
        summe.update(datei.name.encode() + b"\0" + inhalt + b"\0")
    return summe.hexdigest()[:16]
