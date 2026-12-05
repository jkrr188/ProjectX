"""Führt generierten Python- bzw. C-Code lokal aus.

ACHTUNG: Das ist KEINE Sandbox. Der Code läuft mit deinen Benutzerrechten,
nur mit Zeitlimit und in einem temporären Ordner. Für fremden oder
unsicheren Code (z. B. CTF-Binaries) später einen Docker-Runner verwenden.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TIMEOUT = float(os.environ.get("PROJEKTX_RUN_TIMEOUT", "10"))
MAX_OUTPUT = 50_000  # Zeichen pro Stream, damit die UI nicht explodiert


def _clip(text: str) -> str:
    if len(text) <= MAX_OUTPUT:
        return text
    return text[:MAX_OUTPUT] + f"\n… [{len(text) - MAX_OUTPUT} Zeichen abgeschnitten]"


def _exec(name: str, cmd: list[str], cwd: str, stdin: str = "") -> dict:
    start = time.perf_counter()
    stage = {"name": name, "cmd": " ".join(Path(c).name if i == 0 else c for i, c in enumerate(cmd))}
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT,
        )
        stage.update(
            stdout=_clip(proc.stdout),
            stderr=_clip(proc.stderr),
            exit_code=proc.returncode,
            timed_out=False,
        )
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        stage.update(
            stdout=_clip(out),
            stderr=_clip(err + f"\n⏱ Abgebrochen nach {TIMEOUT:g} s (Zeitlimit)."),
            exit_code=None,
            timed_out=True,
        )
    stage["duration_ms"] = round((time.perf_counter() - start) * 1000)
    return stage


def run_python(code: str, stdin: str = "") -> dict:
    with tempfile.TemporaryDirectory(prefix="projektx-py-") as tmp:
        src = Path(tmp) / "main.py"
        src.write_text(code, encoding="utf-8")
        # -I: isolierter Modus (ignoriert PYTHON*-Variablen und das cwd im sys.path)
        stage = _exec("run", [sys.executable, "-I", str(src)], tmp, stdin)
        stage["cmd"] = "python main.py"
        return {"stages": [stage]}


def run_c(code: str, stdin: str = "") -> dict:
    compiler = shutil.which("gcc") or shutil.which("clang") or shutil.which("cc")
    if not compiler:
        return {
            "stages": [
                {
                    "name": "compile",
                    "cmd": "gcc",
                    "stdout": "",
                    "stderr": "Kein C-Compiler gefunden. Installiere gcc (z. B. `sudo apt install build-essential`).",
                    "exit_code": None,
                    "timed_out": False,
                    "duration_ms": 0,
                }
            ]
        }

    with tempfile.TemporaryDirectory(prefix="projektx-c-") as tmp:
        src = Path(tmp) / "main.c"
        exe = Path(tmp) / ("main.exe" if os.name == "nt" else "main")
        src.write_text(code, encoding="utf-8")

        compile_stage = _exec(
            "compile",
            [compiler, "-std=c11", "-Wall", "-Wextra", "-O1", "-o", str(exe), str(src), "-lm"],
            tmp,
        )
        compile_stage["cmd"] = f"{Path(compiler).name} -std=c11 -Wall -Wextra -O1 -o main main.c -lm"
        if compile_stage["exit_code"] != 0:
            return {"stages": [compile_stage]}

        run_stage = _exec("run", [str(exe)], tmp, stdin)
        run_stage["cmd"] = "./main"
        return {"stages": [compile_stage, run_stage]}
