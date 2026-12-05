"""C kompilieren, ausführen und testen – mit AddressSanitizer, damit Speicherfehler auffallen.

Perfekt für malloc/realloc/free-Übungen: Überläufe, Use-after-free, doppeltes free und
Speicherlecks werden erkannt und auf Deutsch erklärt.

ACHTUNG: Das ist keine Sandbox. Der Code läuft lokal mit deinen Rechten (nur mit Zeitlimit).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

TIMEOUT = float(os.environ.get("LERNZENTRUM_C_TIMEOUT", "5"))
MAX_OUT = 20_000

TEST_HEADER = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int lz_ok = 0, lz_fehler = 0;
#define CHECK(cond, ...) do { if (cond) { lz_ok++; printf("[OK] "); } else { lz_fehler++; printf("[FEHLER] "); } \
    printf(__VA_ARGS__); printf("\n"); fflush(stdout); } while (0)
#define CHECK_EQ_INT(a, b, name) CHECK((a) == (b), "%s: erwartet %ld, bekommen %ld", name, (long)(b), (long)(a))
#define CHECK_EQ_STR(a, b, name) CHECK((a) && strcmp((a), (b)) == 0, "%s: erwartet \"%s\", bekommen \"%s\"", name, (b), (a) ? (a) : "NULL")
#define TESTS_FERTIG() do { printf("\n%d von %d Tests bestanden\n", lz_ok, lz_ok + lz_fehler); return lz_fehler ? 1 : 0; } while (0)
"""

# Typische Sanitizer-Meldungen -> verständliche Erklärung
ERKLAERUNGEN = [
    ("heap-buffer-overflow", "Zugriff hinter das Ende (oder vor den Anfang) eines mit malloc/realloc reservierten Bereichs. "
                             "Prüfe Schleifengrenzen (< statt <=) und ob du genug Platz reserviert hast (z. B. +1 für '\\0')."),
    ("stack-buffer-overflow", "Zugriff außerhalb eines lokalen Arrays. Prüfe die Indizes und die Array-Größe."),
    ("global-buffer-overflow", "Zugriff außerhalb eines globalen Arrays oder String-Literals."),
    ("heap-use-after-free", "Speicher wird benutzt, nachdem er mit free (oder durch realloc) freigegeben wurde. "
                            "Nach realloc nur noch den neuen Zeiger verwenden!"),
    ("attempting double-free", "Derselbe Speicher wird zweimal freigegeben."),
    ("attempting free on address which was not malloc", "free auf einen Zeiger, der nicht von malloc/calloc/realloc kommt "
                                                        "(z. B. auf ein lokales Array oder eine verschobene Adresse)."),
    ("detected memory leaks", "Speicherleck: Nicht jeder mit malloc/realloc reservierte Speicher wurde wieder freigegeben."),
    ("SEGV on unknown address 0x000000000000", "Zugriff auf einen NULL-Zeiger. Prüfst du den Rückgabewert von malloc/realloc?"),
    ("SEGV on unknown address", "Zugriff auf ungültigen Speicher (Segmentation Fault), z. B. nicht initialisierter Zeiger."),
    ("stack-overflow", "Stack voll – vermutlich eine Rekursion ohne Abbruchbedingung."),
    ("signed integer overflow", "Überlauf bei vorzeichenbehafteten Ganzzahlen (undefiniertes Verhalten)."),
    ("division by zero", "Division durch 0."),
    ("load of null pointer", "Lesen über einen NULL-Zeiger."),
    ("negative-size-param", "Eine Funktion wie memcpy hat eine negative Länge bekommen."),
    ("memcpy-param-overlap", "memcpy mit überlappenden Bereichen – dafür memmove benutzen."),
]


def compiler() -> str | None:
    return shutil.which("gcc") or shutil.which("clang") or shutil.which("cc")


def _clip(s: str) -> str:
    return s if len(s) <= MAX_OUT else s[:MAX_OUT] + f"\n… ({len(s) - MAX_OUT} Zeichen abgeschnitten)"


def _erklaeren(text: str) -> list[str]:
    out = []
    for key, erklaerung in ERKLAERUNGEN:
        if key in text and erklaerung not in out:
            out.append(erklaerung)
    return out


def _zeile_aus_bericht(text: str) -> str | None:
    """Erste Zeile im eigenen Code aus einem Sanitizer-Stacktrace (main.c:12)."""
    m = re.search(r"(main\.c|loesung\.c):(\d+)", text)
    return f"Zeile {m.group(2)}" if m else None


def ausfuehren(code: str, stdin: str = "", tests: str | None = None, sanitizer: bool = True) -> dict:
    """Kompiliert und startet. Mit tests wird der Testcode (main mit CHECK(...)) angehängt."""
    cc = compiler()
    if not cc:
        return {"ok": False, "phase": "compile", "ausgabe": "", "fehler": "Kein C-Compiler gefunden (sudo apt install build-essential).",
                "erklaerungen": [], "tests": None}
    with tempfile.TemporaryDirectory(prefix="lernzentrum-c-") as tmp:
        src = Path(tmp) / "main.c"
        exe = Path(tmp) / "prog"
        quelle = code
        if tests:
            quelle = TEST_HEADER + '#line 1 "main.c"\n' + code + '\n#line 1 "tests.c"\n' + tests
        src.write_text(quelle, encoding="utf-8")
        flags = ["-std=c11", "-Wall", "-Wextra", "-g", "-O0"]
        if sanitizer:
            flags += ["-fsanitize=address,undefined", "-fno-omit-frame-pointer"]
        comp = subprocess.run([cc, *flags, "-o", str(exe), str(src), "-lm"], capture_output=True, text=True, timeout=30)
        warnungen = comp.stderr.replace(str(src), "main.c").replace(tmp + "/", "")
        if comp.returncode != 0:
            return {"ok": False, "phase": "compile", "ausgabe": "", "fehler": _clip(warnungen), "erklaerungen": [],
                    "tests": None, "warnungen": ""}
        env = {**os.environ, "ASAN_OPTIONS": "detect_leaks=1:abort_on_error=0:halt_on_error=1:allocator_may_return_null=1",
               "UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1"}
        try:
            run = subprocess.run([str(exe)], input=stdin, capture_output=True, text=True, timeout=TIMEOUT, cwd=tmp, env=env,
                                 errors="replace")
            out, err, code_ = run.stdout, run.stderr, run.returncode
            timeout = False
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            err, code_, timeout = f"Abgebrochen nach {TIMEOUT:g} s – Endlosschleife?", None, True
        err = err.replace(str(exe), "./prog").replace(tmp + "/", "")
        test_info = None
        if tests:
            ok = len(re.findall(r"^\[OK\]", out, re.M))
            fehler = len(re.findall(r"^\[FEHLER\]", out, re.M))
            test_info = {"bestanden": ok, "fehlgeschlagen": fehler}
        erkl = _erklaeren(err)
        stelle = _zeile_aus_bericht(err) if erkl else None
        if stelle and erkl:
            erkl[0] += f" (gemeldet bei {stelle})"
        alles_ok = (code_ == 0 and not erkl and not timeout and (test_info is None or test_info["fehlgeschlagen"] == 0))
        return {"ok": alles_ok, "phase": "run", "exit_code": code_, "timeout": timeout, "ausgabe": _clip(out),
                "fehler": _clip(err), "erklaerungen": erkl, "tests": test_info, "warnungen": _clip(warnungen)}
