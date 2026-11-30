"""Farbauswahl über den Browser-Dialog (Eingabe als Hex-Wert)."""

import js


def askcolor(color=None, **options):
    value = js.prompt("Farbe als Hex-Wert (z. B. #ff8800):", str(color or "#000000"))
    if value is None or type(value).__name__ == "JsNull" or not str(value).strip():
        return None, None
    value = str(value).strip()
    if not value.startswith("#"):
        value = "#" + value
    try:
        rgb = tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        return None, None
    return rgb, value


class Chooser:
    def __init__(self, master=None, **options):
        self.options = options

    def show(self, color=None, **options):
        return askcolor(color or self.options.get("initialcolor"))
