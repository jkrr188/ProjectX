"""Terminal-Sitzungen: ein Programm (ssh, nc, Shell) an einem Pseudo-Terminal, mehrere Zuschauer.

Die Ausgabe wird gepuffert. Lädt man die Oberfläche neu oder öffnet das Fenster wieder, bekommt
man den bisherigen Verlauf zurück und die Sitzung läuft weiter.
"""

from __future__ import annotations

import fcntl
import json
import os
import pty
import secrets
import signal
import struct
import subprocess
import sys
import termios
import threading
import time
from pathlib import Path

PUFFER = 256 * 1024
HELFER = Path(__file__).with_name("pty_start.py")
AUTO_PASSWORT_FRIST = 90  # Sekunden nach dem Start, in denen das Passwort von selbst eingegeben wird


class Sitzung:
    def __init__(self, argv: list[str], titel: str, art: str, ziel_id: str | None = None,
                 passwort: str | None = None, prompt: str | None = None, bei_ende=None):
        self.id = secrets.token_hex(4)
        self.titel = titel
        self.art = art
        self.ziel_id = ziel_id
        self.befehl = argv
        self.code: int | None = None
        self.laeuft = True
        self._bei_ende = bei_ende
        self._puffer = bytearray()
        self._zuschauer: list = []
        self._sperre = threading.Lock()
        # Das Passwort wird genau einmal eingegeben, und nur an der erwarteten Frage von ssh
        self._passwort = passwort.encode() if passwort and prompt else None
        self._prompt = prompt.encode() if prompt else b""
        self._beginn = time.monotonic()

        self._master, slave = pty.openpty()
        self.groesse(100, 30)
        umgebung = {**os.environ, "TERM": "xterm-256color", "COLORTERM": "truecolor"}
        umgebung.pop("CTF_WERKBANK_SCHLUESSEL", None)
        # Über das App-Menü gestartet fehlt ~/.local/bin oft im Pfad – dort liegen z. B. claude und pip-Programme.
        eigene = Path.home() / ".local/bin"
        suchpfad = umgebung.get("PATH", "/usr/local/bin:/usr/bin:/bin").split(os.pathsep)
        if eigene.is_dir() and str(eigene) not in suchpfad:
            umgebung["PATH"] = os.pathsep.join([*suchpfad, str(eigene)])
        try:
            self._proc = subprocess.Popen([sys.executable, "-I", "-S", str(HELFER), *argv], stdin=slave, stdout=slave,
                                          stderr=slave, start_new_session=True, close_fds=True, env=umgebung,
                                          cwd=str(Path.home()) if Path.home().is_dir() else None)
        finally:
            os.close(slave)
        threading.Thread(target=self._lesen, daemon=True, name=f"terminal-{self.id}").start()

    # -- Ausgabe -------------------------------------------------------------

    def _lesen(self) -> None:
        while True:
            try:
                daten = os.read(self._master, 65536)
            except OSError:
                daten = b""
            if not daten:
                break
            with self._sperre:
                self._puffer += daten
                if len(self._puffer) > PUFFER:
                    del self._puffer[:len(self._puffer) - PUFFER]
                self._verteilen(lambda z: z.senden_bytes(daten))
                eingeben = self._passwort_faellig()
            if eingeben:
                self.schreiben(eingeben + b"\n")
        self.code = self._proc.wait()
        self.laeuft = False
        with self._sperre:
            self._verteilen(lambda z: z.senden_text(json.dumps({"typ": "ende", "code": self.code})))
        if self._bei_ende:
            self._bei_ende(self)

    def _passwort_faellig(self) -> bytes | None:
        if self._passwort is None:
            return None
        if time.monotonic() - self._beginn > AUTO_PASSWORT_FRIST:
            self._passwort = None
            return None
        if bytes(self._puffer[-len(self._prompt) - 2:]).rstrip(b" ").endswith(self._prompt.rstrip(b" ")):
            passwort, self._passwort = self._passwort, None
            return passwort
        return None

    def _verteilen(self, senden) -> None:
        for zuschauer in list(self._zuschauer):
            try:
                senden(zuschauer)
            except Exception:
                self._zuschauer.remove(zuschauer)

    def zuschauen(self, zuschauer) -> None:
        """Schickt den bisherigen Verlauf und danach alles Neue."""
        with self._sperre:
            if self._puffer:
                zuschauer.senden_bytes(bytes(self._puffer))
            if not self.laeuft:
                zuschauer.senden_text(json.dumps({"typ": "ende", "code": self.code}))
            self._zuschauer.append(zuschauer)

    def abmelden(self, zuschauer) -> None:
        with self._sperre:
            if zuschauer in self._zuschauer:
                self._zuschauer.remove(zuschauer)

    # -- Eingabe -------------------------------------------------------------

    def schreiben(self, daten: bytes) -> None:
        if not self.laeuft:
            return
        try:
            while daten:
                daten = daten[os.write(self._master, daten):]
        except OSError:
            pass

    def groesse(self, spalten: int, zeilen: int) -> None:
        spalten, zeilen = max(2, min(int(spalten), 500)), max(2, min(int(zeilen), 300))
        try:
            fcntl.ioctl(self._master, termios.TIOCSWINSZ, struct.pack("HHHH", zeilen, spalten, 0, 0))
        except OSError:
            pass

    def beenden(self) -> None:
        """Programm samt Kindern beenden (erst höflich, dann endgültig)."""
        for sig, warten in ((signal.SIGHUP, 0.5), (signal.SIGKILL, 1.0)):
            if self._proc.poll() is not None:
                break
            try:
                os.killpg(self._proc.pid, sig)
            except (ProcessLookupError, PermissionError):
                break
            try:
                self._proc.wait(timeout=warten)
            except subprocess.TimeoutExpired:
                pass
        try:
            os.close(self._master)
        except OSError:
            pass

    def kurz(self) -> dict:
        return {"id": self.id, "titel": self.titel, "art": self.art, "ziel_id": self.ziel_id,
                "laeuft": self.laeuft, "code": self.code, "befehl": " ".join(self.befehl)}


class Verwaltung:
    HOECHSTENS = 12

    def __init__(self, bei_aenderung=None):
        self._sitzungen: dict[str, Sitzung] = {}
        self._sperre = threading.Lock()
        self._bei_aenderung = bei_aenderung or (lambda: None)

    def starten(self, argv: list[str], titel: str, art: str, **mehr) -> Sitzung:
        with self._sperre:
            if len(self._sitzungen) >= self.HOECHSTENS:
                raise RuntimeError("Es sind schon sehr viele Terminals offen. Schließe erst eines.")
            sitzung = Sitzung(argv, titel, art, bei_ende=lambda _s: self._bei_aenderung(), **mehr)
            self._sitzungen[sitzung.id] = sitzung
        self._bei_aenderung()
        return sitzung

    def holen(self, sid: str) -> Sitzung | None:
        return self._sitzungen.get(sid)

    def schliessen(self, sid: str) -> bool:
        with self._sperre:
            sitzung = self._sitzungen.pop(sid, None)
        if sitzung is None:
            return False
        sitzung.beenden()
        self._bei_aenderung()
        return True

    def alle_schliessen(self) -> None:
        for sid in list(self._sitzungen):
            self.schliessen(sid)

    def liste(self) -> list[dict]:
        return [s.kurz() for s in self._sitzungen.values()]

    def laufende(self) -> int:
        return sum(1 for s in self._sitzungen.values() if s.laeuft)
