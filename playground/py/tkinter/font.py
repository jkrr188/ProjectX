"""tkinter.font – Schriften als Objekte."""

import itertools

import js

NORMAL, ROMAN, BOLD, ITALIC = "normal", "roman", "bold", "italic"
_names = itertools.count(1)
_named = {}


class Font:
    def __init__(self, root=None, font=None, name=None, exists=False, **options):
        from tkinter import _font_parts

        self.name = name or f"font{next(_names)}"
        family, size, styles = ("Segoe UI", 10, [])
        if font is not None:
            parts = _font_parts(font)
            if parts:
                family, size, styles = parts
        self._opts = {
            "family": family, "size": size,
            "weight": "bold" if "bold" in styles else "normal",
            "slant": "italic" if "italic" in styles else "roman",
            "underline": 1 if "underline" in styles else 0,
            "overstrike": 1 if "overstrike" in styles else 0,
        }
        self._opts.update(options)
        _named[self.name] = self

    def __str__(self):
        return self.name

    def _tuple(self):
        styles = []
        if self._opts.get("weight") == "bold":
            styles.append("bold")
        if self._opts.get("slant") == "italic":
            styles.append("italic")
        if self._opts.get("underline"):
            styles.append("underline")
        if self._opts.get("overstrike"):
            styles.append("overstrike")
        return (self._opts["family"], int(self._opts["size"]), *styles)

    def actual(self, option=None, displayof=None):
        return self._opts.get(option) if option else dict(self._opts)

    def cget(self, option):
        return self._opts.get(option)

    def config(self, **options):
        if not options:
            return dict(self._opts)
        self._opts.update(options)

    configure = config

    def __getitem__(self, key):
        return self._opts.get(key)

    def __setitem__(self, key, value):
        self._opts[key] = value

    def copy(self):
        return Font(**self._opts)

    def measure(self, text, displayof=None):
        from tkinter import _font_css

        ctx = js.document.createElement("canvas").getContext("2d")
        css = _font_css(self._tuple())
        ctx.font = f"{css['font-style']} {css['font-weight']} {css['font-size']} {css['font-family']}"
        return int(ctx.measureText(str(text)).width)

    def metrics(self, *options, **kw):
        from tkinter import _font_px

        size = _font_px(int(self._opts["size"]))
        m = {"ascent": int(size * 0.9), "descent": int(size * 0.25), "linespace": int(size * 1.2), "fixed": 0}
        return m.get(options[0]) if options else m


def families(root=None, displayof=None):
    return ("Arial", "Courier New", "Georgia", "Helvetica", "Segoe UI", "Times New Roman", "Verdana", "Consolas")


def names(root=None):
    return tuple(_named) + ("TkDefaultFont", "TkTextFont", "TkFixedFont", "TkHeadingFont", "TkMenuFont")


def nametofont(name, root=None):
    if name in _named:
        return _named[name]
    return Font(font=name, name=name)
