"""Dateidialoge gibt es im Browser-Playground nicht – sie liefern leere Ergebnisse."""

import sys


def _note(name):
    print(f"Hinweis: filedialog.{name}() ist im Browser nicht verfügbar.", file=sys.stderr)


def askopenfilename(**options):
    _note("askopenfilename")
    return ""


def askopenfilenames(**options):
    _note("askopenfilenames")
    return ()


def asksaveasfilename(**options):
    _note("asksaveasfilename")
    return ""


def askdirectory(**options):
    _note("askdirectory")
    return ""


def askopenfile(mode="r", **options):
    _note("askopenfile")
    return None


def askopenfiles(mode="r", **options):
    _note("askopenfiles")
    return []


def asksaveasfile(mode="w", **options):
    _note("asksaveasfile")
    return None


class FileDialog:
    def __init__(self, master, title=None):
        pass

    def go(self, *a, **k):
        return None


LoadFileDialog = SaveFileDialog = FileDialog
