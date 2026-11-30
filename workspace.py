"""Speichert jede Generierung als eigene Version (für Undo und Verlauf).

Struktur:
    workspace/<modus>/v0001.html
    workspace/<modus>/v0002.html
    workspace/<modus>/history.json
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path


class Workspace:
    def __init__(self, root: Path, plugin) -> None:
        self.dir = Path(root) / plugin.key
        self.ext = plugin.extension
        self.history_file = self.dir / "history.json"

    # -- Lesen ---------------------------------------------------------------

    def _versions(self) -> list[Path]:
        # Numerisch sortieren und beliebig viele Stellen zulassen (v9999 -> v10000)
        files = [f for f in self.dir.glob(f"v*{self.ext}") if f.stem[1:].isdigit()]
        return sorted(files, key=lambda f: int(f.stem[1:]))

    def version(self) -> int:
        files = self._versions()
        return int(files[-1].stem[1:]) if files else 0

    def current(self) -> str:
        files = self._versions()
        return files[-1].read_text(encoding="utf-8") if files else ""

    def history(self) -> list[dict]:
        try:
            return json.loads(self.history_file.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    # -- Schreiben -----------------------------------------------------------

    def _write_history(self, entries: list[dict]) -> None:
        self.history_file.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")

    def save(self, code: str, prompt: str, kind: str = "ai") -> int:
        self.dir.mkdir(parents=True, exist_ok=True)
        number = self.version() + 1
        (self.dir / f"v{number:04d}{self.ext}").write_text(code, encoding="utf-8")

        entries = self.history()
        entries.append(
            {
                "version": number,
                "prompt": prompt,
                "kind": kind,
                "time": time.strftime("%Y-%m-%d %H:%M"),
            }
        )
        self._write_history(entries)
        return number

    def undo(self) -> int:
        files = self._versions()
        if not files:
            return 0
        removed = int(files[-1].stem[1:])
        files[-1].unlink()
        self._write_history([e for e in self.history() if e.get("version") != removed])
        return self.version()

    def reset(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)
