"""Chat mit Claude über das lokal installierte Claude Code.

Die Werkbank ruft `claude -p` auf und streamt die Antwort. Bewusst eng gehalten:
- keine Werkzeuge (kein Bash, kein Lesen/Schreiben von Dateien) – Claude antwortet und schlägt vor,
  ausführen tut der Nutzer selbst,
- gearbeitet wird in einem leeren Ordner, nie dort, wo daten.json mit Passwörtern liegt,
- der Sitzungsschlüssel und sonstige Umgebung werden nicht an den Prozess weitergereicht.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from .speicher import Fehler

# Werkzeuge, die der Chat nicht benutzen darf. So bleibt es ein reines Gespräch.
OHNE_WERKZEUGE = ["Bash", "BashOutput", "KillShell", "Edit", "Write", "NotebookEdit", "MultiEdit",
                  "Read", "Grep", "Glob", "WebFetch", "WebSearch", "Task", "TodoWrite"]

SYSTEM = ("Du hilfst bei CTF- und Wargame-Übungsaufgaben (OverTheWire, TryHackMe, HackTheBox, picoCTF). "
          "Antworte knapp und auf Deutsch. Schlage Befehle oder kurze Skripte vor und erkläre sie; "
          "ausführen tut der Nutzer sie selbst in seinem Terminal. Es geht nur um erlaubte Übungsziele.")

FRAGE_GRENZE = 16000


# So installiert man Claude Code laut Anleitung (code.claude.com/docs/en/setup). Der Befehl wird nur
# angezeigt und auf Wunsch ins Terminal getippt – die Werkbank führt ihn nie von selbst aus.
INSTALLIEREN = "curl -fsSL https://claude.ai/install.sh | bash"
ANLEITUNG = "https://code.claude.com/docs/en/setup"


def _orte() -> list[Path]:
    """Wo Claude Code üblicherweise liegt. Über das App-Menü gestartet fehlt ~/.local/bin oft im Pfad."""
    heim = Path.home()
    orte = [heim / ".local/bin/claude",        # offizielles Installationsskript
            heim / ".claude/local/claude",     # ältere Installationen
            heim / ".npm-global/bin/claude", heim / ".volta/bin/claude", heim / ".bun/bin/claude",
            Path("/usr/local/bin/claude"), Path("/usr/bin/claude"), Path("/snap/bin/claude")]
    try:
        orte += sorted((heim / ".nvm/versions/node").glob("*/bin/claude"), reverse=True)
    except OSError:
        pass
    return orte


def pfad() -> str | None:
    eigener = os.environ.get("CTF_WERKBANK_CLAUDE")
    if eigener:
        return eigener
    gefunden = shutil.which("claude")
    if gefunden:
        return gefunden
    for ort in _orte():
        try:
            if ort.is_file() and os.access(ort, os.X_OK):
                return str(ort)
        except OSError:
            continue
    return None


def zustand() -> dict:
    programm = pfad()
    return {"da": bool(programm), "pfad": programm, "installieren": INSTALLIEREN, "anleitung": ANLEITUNG}


def _umgebung() -> dict:
    """Die Umgebung des Nutzers ohne Sitzungsschlüssel und CTF-Werkbank-Variablen, und ohne den Minimal-Modus."""
    return {k: v for k, v in os.environ.items() if not k.startswith("CTF_WERKBANK_") and k != "CLAUDE_CODE_SIMPLE"}


def anmeldung(arbeitsordner: Path) -> dict:
    """Wie `zustand()`, dazu `angemeldet`: True, False oder None (ließ sich nicht feststellen)."""
    stand = zustand()
    stand["angemeldet"] = None
    if not stand["da"]:
        return stand
    arbeitsordner = Path(arbeitsordner)
    arbeitsordner.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        lauf = subprocess.run([stand["pfad"], "auth", "status", "--json"], cwd=str(arbeitsordner), env=_umgebung(),
                              capture_output=True, text=True, errors="replace", timeout=20, stdin=subprocess.DEVNULL)
        antwort = json.loads(lauf.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return stand
    if isinstance(antwort, dict) and isinstance(antwort.get("loggedIn"), bool):
        stand["angemeldet"] = antwort["loggedIn"]
    return stand


def anmelden_plan() -> dict:
    """Terminal-Aufruf zum Anmelden. Fester Befehl, nichts davon kommt aus einer Eingabe."""
    programm = pfad()
    if not programm:
        raise Fehler(f"Claude Code ist noch nicht installiert. Installier es im Terminal mit: {INSTALLIEREN}")
    return {"argv": [programm, "auth", "login"], "titel": "Claude anmelden"}


def _text_delta(zeile: dict) -> str:
    if zeile.get("type") == "stream_event":
        ereignis = zeile.get("event", {})
        if ereignis.get("type") == "content_block_delta":
            delta = ereignis.get("delta", {})
            if delta.get("type") == "text_delta":
                return delta.get("text", "")
    return ""


def _text_voll(zeile: dict) -> str:
    if zeile.get("type") == "assistant":
        inhalt = zeile.get("message", {}).get("content", [])
        return "".join(t.get("text", "") for t in inhalt if isinstance(t, dict) and t.get("type") == "text")
    return ""


class Lauf:
    def __init__(self, frage: str):
        self.id = os.urandom(4).hex()
        self.frage = frage
        self.proc: subprocess.Popen | None = None
        self.abgebrochen = False
        self.beginn = time.time()


class Assistent:
    """Startet `claude -p` und meldet die Antwort stückweise über `melden("assistent", …)`."""

    def __init__(self, melden, arbeitsordner: Path):
        self._melden = melden
        self._ordner = Path(arbeitsordner)
        self._laeufe: dict[str, Lauf] = {}
        self._sperre = threading.Lock()

    def laeuft(self) -> bool:
        return bool(self._laeufe)

    def fragen(self, frage: str) -> dict:
        frage = (frage or "").strip()
        if not frage:
            raise Fehler("Schreib erst eine Frage.")
        if len(frage) > FRAGE_GRENZE:
            raise Fehler("Die Frage ist zu lang.")
        programm = pfad()
        if not programm:
            raise Fehler(f"Claude Code ist noch nicht installiert. Installier es im Terminal mit: {INSTALLIEREN}")
        with self._sperre:
            if len(self._laeufe) >= 3:
                raise Fehler("Es laufen schon drei Anfragen. Warte, bis eine fertig ist.")
            lauf = Lauf(frage)
            self._laeufe[lauf.id] = lauf
        threading.Thread(target=self._ausfuehren, args=(lauf, programm), daemon=True, name=f"claude-{lauf.id}").start()
        return {"id": lauf.id, "seit": int(lauf.beginn)}

    def abbrechen(self, lauf_id: str) -> bool:
        lauf = self._laeufe.get(lauf_id)
        if lauf is None:
            return False
        lauf.abgebrochen = True
        if lauf.proc and lauf.proc.poll() is None:
            lauf.proc.terminate()
        return True

    def alle_abbrechen(self) -> None:
        for lauf_id in list(self._laeufe):
            self.abbrechen(lauf_id)

    def _argv(self, programm: str, frage: str) -> list[str]:
        return [programm, "-p", frage, "--output-format", "stream-json", "--verbose",
                "--include-partial-messages", "--permission-mode", "manual",
                "--disallowed-tools", ",".join(OHNE_WERKZEUGE), "--append-system-prompt", SYSTEM]

    def _ausfuehren(self, lauf: Lauf, programm: str) -> None:
        self._ordner.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Nicht CLAUDE_CODE_SIMPLE setzen: in dem Modus liest Claude Code die gespeicherte Anmeldung nicht
        # und meldet "Not logged in", obwohl man angemeldet ist.
        umgebung = _umgebung()
        text, fehlertext, voll = "", "", ""
        try:
            lauf.proc = subprocess.Popen(self._argv(programm, lauf.frage), cwd=str(self._ordner), env=umgebung,
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                         text=True, errors="replace", bufsize=1)
        except OSError as fehler:
            self._fertig(lauf, "", f"Claude Code ließ sich nicht starten: {fehler}")
            return
        try:
            for zeile in lauf.proc.stdout:
                if lauf.abgebrochen:
                    break
                zeile = zeile.strip()
                if not zeile:
                    continue
                try:
                    daten = json.loads(zeile)
                except ValueError:
                    continue
                art = daten.get("type")
                delta = _text_delta(daten)
                if delta:
                    text += delta
                    self._melden("assistent", {"id": lauf.id, "delta": delta, "fertig": False})
                elif art == "assistant":
                    voll = _text_voll(daten) or voll
                elif art == "result":
                    if daten.get("is_error") or daten.get("subtype") not in (None, "success"):
                        fehlertext = _verstaendlich(str(daten.get("result") or "Claude hat die Anfrage nicht beenden können."))
                    else:
                        voll = str(daten.get("result") or voll or text)
            rest = lauf.proc.stderr.read() if lauf.proc.stderr else ""
            code = lauf.proc.wait()
        except Exception as fehler:  # ein Chat darf den Server nie mitreißen
            self._fertig(lauf, text, f"Die Anfrage ist gescheitert: {fehler}")
            return
        finally:
            for strom in (lauf.proc.stdout, lauf.proc.stderr):
                try:
                    if strom:
                        strom.close()
                except OSError:
                    pass
        if lauf.abgebrochen:
            self._fertig(lauf, text, "Abgebrochen.")
        elif fehlertext:
            self._fertig(lauf, text, fehlertext)
        elif code != 0 and not (voll or text):
            self._fertig(lauf, text, _startfehler(rest))
        else:
            self._fertig(lauf, voll or text, "")

    def _fertig(self, lauf: Lauf, text: str, fehler: str) -> None:
        with self._sperre:
            self._laeufe.pop(lauf.id, None)
        self._melden("assistent", {"id": lauf.id, "text": text, "fehler": fehler, "fertig": True,
                                   "dauer": round(time.time() - lauf.beginn, 1)})


NICHT_ANGEMELDET = "Claude Code ist nicht angemeldet. Melde dich oben über den Knopf Anmelden an, dann klappt der Chat."


def _ist_anmeldefehler(text: str) -> bool:
    klein = text.lower()
    return any(wort in klein for wort in ("not logged in", "/login", "logged in", "api key", "authentication", "unauthorized"))


def _verstaendlich(text: str) -> str:
    return NICHT_ANGEMELDET if _ist_anmeldefehler(text) else text


def _startfehler(stderr: str) -> str:
    zeilen = [z for z in (stderr or "").strip().splitlines() if z.strip()]
    hinweis = zeilen[-1][:300] if zeilen else "Claude Code hat nichts zurückgegeben."
    if _ist_anmeldefehler(hinweis):
        return NICHT_ANGEMELDET
    return f"Claude Code meldet einen Fehler: {hinweis}"
