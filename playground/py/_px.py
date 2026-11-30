"""Brücke zwischen Python (Pyodide) und dem Playground.

- input() fragt über ein Eingabefeld in der Konsole
- time.sleep() pausiert wirklich, statt den Browser einzufrieren
- matplotlib-Diagramme werden als Bild angezeigt
- pygame-Spielschleifen geben dem Browser pro Frame Luft
- Stopp-Knopf: pause()/sleep()/input() werfen dann KeyboardInterrupt

"Pausieren" klappt nur in Browsern mit JSPI (Chrome, Edge) und nur im
Hauptprogramm, nicht in Callbacks (Button-Klicks usw.).
"""

from __future__ import annotations

import asyncio
import base64
import builtins
import importlib.abc
import importlib.util
import io
import os
import sys
import time as _time

import js
from pyodide.ffi import can_run_sync, run_sync

HERE = os.path.dirname(__file__)


def _null(value) -> bool:
    """True für None und JavaScript-null (Pyodide liefert dafür ein JsNull-Objekt)."""
    return value is None or type(value).__name__ == "JsNull"


# ---------------------------------------------------------------------------
# Pausieren / Stoppen
# ---------------------------------------------------------------------------


def stopped() -> bool:
    return bool(js.px.stopRequested)


def check_stop() -> None:
    if stopped():
        raise KeyboardInterrupt("Vom Benutzer gestoppt")


def can_pause() -> bool:
    try:
        return bool(can_run_sync())
    except Exception:
        return False


def pause(seconds: float = 0.0) -> bool:
    """Gibt dem Browser Zeit zum Zeichnen und für Klicks. False, wenn das hier nicht geht."""
    check_stop()
    if not can_pause():
        return False
    if seconds and seconds > 0:
        run_sync(asyncio.sleep(seconds))
    else:
        run_sync(js.px.nextTick())
    check_stop()
    return True


def frame() -> bool:
    """Wartet auf den nächsten Bildschirm-Frame (requestAnimationFrame)."""
    check_stop()
    if not can_pause():
        return False
    run_sync(js.px.nextFrame())
    check_stop()
    return True


def call_safely(func, *args):
    """Ruft einen Callback auf (Button, Timer, Taste) und zeigt Fehler wie Tkinter."""
    if stopped():
        return None
    try:
        return func(*args)
    except SystemExit:
        js.px.requestStop("exit")
    except KeyboardInterrupt:
        pass
    except BaseException:
        import traceback

        print("Exception in callback:", file=sys.stderr)
        traceback.print_exc()
    return None


# ---------------------------------------------------------------------------
# input() und time.sleep()
# ---------------------------------------------------------------------------


def _input(prompt: object = "") -> str:
    prompt = str(prompt)
    sys.stdout.flush()
    check_stop()
    if can_pause():
        value = run_sync(js.px.requestInput(prompt))
    else:
        value = js.prompt(prompt or "Eingabe:")
        value = None if _null(value) else str(value)
        js.px.echoInput(prompt, "" if value is None else value)
    check_stop()
    if _null(value):
        raise EOFError("Keine Eingabe")
    return str(value)


_orig_sleep = _time.sleep


def _sleep(seconds: float) -> None:
    if seconds > 0 and can_pause():
        pause(seconds)
    else:
        check_stop()
        _orig_sleep(seconds)


builtins.input = _input
_time.sleep = _sleep


# ---------------------------------------------------------------------------
# matplotlib
# ---------------------------------------------------------------------------


def setup_matplotlib() -> None:
    os.environ["MPLBACKEND"] = "Agg"
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if getattr(plt, "_px_patched", False):
        return

    def show(*args, **kwargs):
        for num in plt.get_fignums():
            fig = plt.figure(num)
            buf = io.BytesIO()
            fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
            js.px.showImage("data:image/png;base64," + base64.b64encode(buf.getvalue()).decode())
        plt.close("all")

    plt.show = show
    plt._px_patched = True


def flush_matplotlib() -> None:
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is not None and plt.get_fignums():
        plt.show()


# ---------------------------------------------------------------------------
# pygame
# ---------------------------------------------------------------------------

_pygame_frames_without_pause = 0


def _pygame_yield() -> None:
    global _pygame_frames_without_pause
    if frame():
        return
    _pygame_frames_without_pause += 1
    if _pygame_frames_without_pause > 2:
        raise RuntimeError(
            "pygame-Spielschleifen brauchen einen Browser mit JSPI (Chrome oder Edge). "
            "In diesem Browser kann nur ein einzelnes Bild gezeichnet werden."
        )


def setup_pygame() -> None:
    os.environ["SDL_EMSCRIPTEN_KEYBOARD_ELEMENT"] = "#px-canvas"
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    import pygame

    if getattr(pygame, "_px_patched", False):
        return

    orig_flip, orig_update, orig_set_mode = pygame.display.flip, pygame.display.update, pygame.display.set_mode

    def flip():
        orig_flip()
        _pygame_yield()

    def update(*args, **kwargs):
        result = orig_update(*args, **kwargs)
        _pygame_yield()
        return result

    def set_mode(size=(0, 0), flags=0, *args, **kwargs):
        w, h = (int(size[0]), int(size[1])) if size and size[0] and size[1] else (640, 480)
        js.px.showCanvas(w, h)
        return orig_set_mode((w, h), flags, *args, **kwargs)

    class Clock:
        """Ersatz für pygame.time.Clock, der beim Warten den Browser nicht blockiert."""

        def __init__(self):
            self._last = _time.perf_counter()
            self._dt = 0
            self._raw = 0
            self._times: list[float] = []

        def tick(self, framerate: float = 0) -> int:
            now = _time.perf_counter()
            self._raw = int((now - self._last) * 1000)
            if framerate and framerate > 0:
                remaining = 1 / framerate - (now - self._last)
                if remaining > 0.001:
                    pause(remaining) or _orig_sleep(remaining)
            now = _time.perf_counter()
            dt = now - self._last
            self._last = now
            self._dt = int(dt * 1000)
            self._times = (self._times + [dt])[-20:]
            return self._dt

        tick_busy_loop = tick

        def get_time(self) -> int:
            return self._dt

        def get_rawtime(self) -> int:
            return self._raw

        def get_fps(self) -> float:
            total = sum(self._times)
            return len(self._times) / total if total else 0.0

    def delay(ms):
        pause(ms / 1000) or _orig_sleep(ms / 1000)
        return int(ms)

    pygame.display.flip = flip
    pygame.display.update = update
    pygame.display.set_mode = set_mode
    pygame.time.Clock = Clock
    pygame.time.delay = delay
    pygame.time.wait = delay
    pygame._px_patched = True


# ---------------------------------------------------------------------------
# PIL.ImageTk (für Bilder in tkinter)
# ---------------------------------------------------------------------------


class _ImageTkFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "PIL.ImageTk":
            return importlib.util.spec_from_file_location(fullname, os.path.join(HERE, "_px_imagetk.py"))
        return None


sys.meta_path.insert(0, _ImageTkFinder())


# ---------------------------------------------------------------------------
# Vor und nach jedem Lauf
# ---------------------------------------------------------------------------


def reset() -> None:
    """Räumt Fenster, Timer und Zeichenflächen des letzten Laufs weg."""
    global _pygame_frames_without_pause
    _pygame_frames_without_pause = 0
    for name in ("tkinter", "turtle"):
        module = sys.modules.get(name)
        if module is not None and hasattr(module, "_px_reset"):
            try:
                module._px_reset()
            except Exception:
                pass
    pygame = sys.modules.get("pygame")
    if pygame is not None:
        try:
            pygame.quit()
        except Exception:
            pass
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is not None:
        plt.close("all")


def finish() -> None:
    """Nach dem Lauf: übrig gebliebene Diagramme anzeigen, Ausgaben leeren."""
    try:
        flush_matplotlib()
    except Exception:
        pass
    flush_output()


def flush_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            pass


async def run_user(code: str, globals_: dict) -> str:
    """Führt das Programm aus. KeyboardInterrupt (Stopp) und SystemExit werden hier
    abgefangen – sonst würde asyncio sie als unbehandelten Fehler melden."""
    from pyodide.code import eval_code_async

    try:
        await eval_code_async(code, globals_, filename="main.py")
        return "ok"
    except KeyboardInterrupt:
        return "stopped"
    except SystemExit as exc:
        return f"exit:{'' if exc.code is None else exc.code}"
    finally:
        flush_output()
