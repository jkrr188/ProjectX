"""Tests für den Doppelklick-Starter (starten.py).

    python tests/test_starten.py        (ohne pytest)
    python -m pytest tests              (mit pytest)

Startet nichts Echtes: geprüft werden die Erkennung des Servers, die .desktop-Datei und das Beenden.
"""

from __future__ import annotations

import http.server
import json
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import starten  # noqa: E402


def _freier_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _mini_server(inhalt: bytes):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(inhalt)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def test_server_zustand():
    assert starten.server_zustand(_freier_port()) == "aus"
    eigener = _mini_server((ROOT / "static" / "index.html").read_bytes())
    fremder = _mini_server(b"<title>Etwas anderes</title>")
    try:
        assert starten.server_zustand(eigener.server_address[1]) == "an"
        assert starten.server_zustand(fremder.server_address[1]) == "fremd"
    finally:
        eigener.shutdown()
        fremder.shutdown()


def test_desktop_eintrag():
    text = starten.desktop_eintrag("/usr/bin/python3", Path("/home/joni/Meine Uni/50% $fertig/starten.py"), Path("/x/icon.svg"))
    zeilen = text.splitlines()
    # Leerzeichen brauchen Anführungszeichen, % wird verdoppelt, $ mit (doppeltem) Backslash geschützt
    assert 'Exec="/usr/bin/python3" "/home/joni/Meine Uni/50%% \\\\$fertig/starten.py"' in zeilen
    assert "Icon=/x/icon.svg" in zeilen and "Terminal=false" in zeilen
    assert f"StartupWMClass={starten.WM_KLASSE}" in zeilen
    # jede angekündigte Aktion hat einen Abschnitt mit eigenem Aufruf
    aktionen = next(z for z in zeilen if z.startswith("Actions=")).split("=")[1].strip(";").split(";")
    assert aktionen == ["aktualisieren", "beenden"]
    for a in aktionen:
        abschnitt = text.split(f"[Desktop Action {a}]")[1]
        assert f"starten.py\" --{a}" in abschnitt


def test_verknuepfung_im_menue():
    with tempfile.TemporaryDirectory() as tmp:
        alt = dict(starten.os.environ)
        starten.os.environ.update(HOME=tmp, XDG_DATA_HOME=str(Path(tmp) / "daten"))
        try:
            ziele = starten.verknuepfung()
        finally:
            starten.os.environ.clear()
            starten.os.environ.update(alt)
        menue = Path(tmp) / "daten" / "applications" / "lernzentrum.desktop"
        assert menue in ziele and menue.stat().st_mode & 0o111
        assert str(ROOT / "starten.py") in menue.read_text(encoding="utf-8")


def test_icon_und_pakete():
    assert starten.ICON.exists()
    # der Starter prüft genau die Pakete aus requirements.txt
    verlangt = {z.split(">=")[0].split("==")[0].strip().lower() for z in (ROOT / "requirements.txt").read_text().splitlines() if z.strip()}
    assert verlangt == set(starten.PAKETE)
    starten.hat_pakete(sys.executable)  # darf fehlen, darf aber nicht abstürzen
    assert not starten.hat_pakete("/gibt/es/nicht/python")


def test_beenden():
    """Beendet den gemerkten Server; fremde Prozesse unter einer gemerkten Nummer bleiben unberührt."""
    with tempfile.TemporaryDirectory() as tmp:
        alt = starten.PIDS
        starten.PIDS = Path(tmp) / "starter.json"
        skript = Path(tmp) / "app.py"
        skript.write_text("import time\ntime.sleep(60)\n")
        server = subprocess.Popen([sys.executable, str(skript)], start_new_session=True)
        fremd = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        try:
            starten.PIDS.write_text(json.dumps({"server": server.pid, "ollama": fremd.pid}))
            assert starten.beenden() is True
            assert server.poll() is not None and fremd.poll() is None
            assert not starten.PIDS.exists()
            assert starten.beenden() is False
        finally:
            starten.PIDS = alt
            for p in (server, fremd):
                if p.poll() is None:
                    p.kill()
                p.wait()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"✓ {name}")
    print("Alle Tests bestanden.")
