"""tkinter für den Browser.

Ein Nachbau der wichtigsten tkinter-Teile, der Fenster als HTML im
Playground anzeigt. Unterstützt: Tk, Toplevel, Frame, LabelFrame, Label,
Button, Entry, Text, Canvas, Listbox, Checkbutton, Radiobutton, Scale,
Spinbox, Scrollbar, Message, OptionMenu, Menu, PanedWindow, PhotoImage,
StringVar/IntVar/DoubleVar/BooleanVar, pack/grid/place, bind, after,
mainloop. Dazu ttk, messagebox, simpledialog, filedialog, font,
scrolledtext und colorchooser.

Nicht alles verhält sich exakt wie das echte Tk, typischer Code läuft aber.
"""

from __future__ import annotations

import itertools
import math
import re
import sys
import time

import js
from pyodide.ffi import create_proxy

import _px
from _px import _null
from tkinter.constants import *  # noqa: F401,F403

TkVersion = 8.6
TclVersion = 8.6
READABLE = WRITABLE = EXCEPTION = 0
wantobjects = 1

document = js.document
_counter = itertools.count(1)
_default_root: "Tk | None" = None
_windows: list["Tk"] = []
_timers: dict[str, int] = {}
_doc_listeners: list[tuple[str, object]] = []
_mouse = {"x": 0, "y": 0}


class TclError(Exception):
    pass


# ---------------------------------------------------------------------------
# Hilfsfunktionen: Host, Farben, Schriften
# ---------------------------------------------------------------------------


def _host():
    return js.px.tkHost()


_TK_COLORS = {
    "systembuttonface": "#f0f0f0", "systemwindow": "#ffffff", "systembuttontext": "#000000",
    "systemwindowtext": "#000000", "systemhighlight": "#0078d7", "systemhighlighttext": "#ffffff",
    "systemwindowbodycolor": "#ffffff", "systemtransparent": "transparent", "systemdisabledtext": "#6d6d6d",
    "systembackground": "#f0f0f0", "systemmenu": "#f0f0f0", "systemmenutext": "#000000",
    "navy blue": "navy", "navyblue": "navy", "light grey": "lightgray", "dark grey": "darkgray",
    "lightgrey": "lightgray", "darkgrey": "darkgray", "slate grey": "slategray", "dim grey": "dimgray",
    "light goldenrod": "#eedd82", "violet red": "#d02090", "lightgoldenrod": "#eedd82",
}
_X11_SHADE = {"1": 100, "2": 93, "3": 80, "4": 55}


def _color(value) -> str:
    if value is None:
        return ""
    s = str(value).strip()
    if not s:
        return ""
    low = s.lower()
    if low in _TK_COLORS:
        return _TK_COLORS[low]
    m = re.fullmatch(r"gr[ae]y ?(\d{1,3})", low)
    if m:
        v = round(min(int(m.group(1)), 100) * 2.55)
        return f"rgb({v},{v},{v})"
    if low.startswith("#"):
        h = low[1:]
        if len(h) == 9:
            return "#" + h[0:2] + h[3:5] + h[6:8]
        if len(h) == 12:
            return "#" + h[0:2] + h[4:6] + h[8:10]
        return low
    m = re.fullmatch(r"([a-z ]+?)([1-4])", low)
    if m:
        base = _TK_COLORS.get(m.group(1), m.group(1).replace(" ", ""))
        return f"color-mix(in srgb, {base} {_X11_SHADE[m.group(2)]}%, black)"
    return low.replace(" ", "")


_NAMED_FONTS = {
    "tkdefaultfont": ("Segoe UI", 10), "tktextfont": ("Segoe UI", 10), "tkfixedfont": ("Consolas", 10),
    "tkmenufont": ("Segoe UI", 10), "tkheadingfont": ("Segoe UI", 10, "bold"), "tkcaptionfont": ("Segoe UI", 12),
    "tksmallcaptionfont": ("Segoe UI", 8), "tkiconfont": ("Segoe UI", 9), "tktooltipfont": ("Segoe UI", 9),
}
_FONT_FALLBACK = {
    "courier": "'Courier New', Courier, monospace", "consolas": "Consolas, 'Courier New', monospace",
    "helvetica": "Helvetica, Arial, sans-serif", "arial": "Arial, Helvetica, sans-serif",
    "times": "'Times New Roman', Times, serif", "segoe ui": "'Segoe UI', system-ui, sans-serif",
    "tkdefaultfont": "'Segoe UI', system-ui, sans-serif",
}


def _split_tcl(s: str) -> list[str]:
    return [a or b for a, b in re.findall(r"\{([^}]*)\}|(\S+)", s)]


def _font_parts(font):
    """Gibt (Familie, Größe, Stile) zurück."""
    if font is None or font == "":
        return None
    if hasattr(font, "_tuple"):
        font = font._tuple()
    if isinstance(font, str):
        named = _NAMED_FONTS.get(font.lower())
        if named:
            font = named
        else:
            font = _split_tcl(font)
    font = list(font)
    family = str(font[0]) if font else "Segoe UI"
    size = 10
    if len(font) > 1:
        try:
            size = int(float(font[1]))
        except (TypeError, ValueError):
            font.insert(1, 10)
    styles = " ".join(str(x) for x in font[2:]).lower().split()
    return family, size, styles


def _font_px(size: int) -> float:
    return -size if size < 0 else round(size * 4 / 3, 2)


def _font_css(font) -> dict:
    parts = _font_parts(font)
    if not parts:
        return {}
    family, size, styles = parts
    fam = _FONT_FALLBACK.get(family.lower(), f"'{family}', system-ui, sans-serif")
    css = {"font-family": fam, "font-size": f"{_font_px(size)}px"}
    css["font-weight"] = "bold" if "bold" in styles else "normal"
    css["font-style"] = "italic" if "italic" in styles else "normal"
    deco = [d for d, k in (("underline", "underline"), ("line-through", "overstrike")) if k in styles]
    css["text-decoration"] = " ".join(deco) or "none"
    return css


_CURSORS = {
    "hand2": "pointer", "hand1": "pointer", "arrow": "default", "xterm": "text", "crosshair": "crosshair",
    "watch": "wait", "fleur": "move", "cross": "crosshair", "tcross": "crosshair", "plus": "cell",
    "sb_h_double_arrow": "ew-resize", "sb_v_double_arrow": "ns-resize", "question_arrow": "help",
    "circle": "pointer", "dotbox": "default", "none": "none", "": "",
}
_RELIEF = {"raised": "outset", "sunken": "inset", "groove": "groove", "ridge": "ridge", "solid": "solid"}



def _anc(anchor) -> str:
    """Tk-Anker normalisieren: 'center' -> '' (sonst würde 'e' in 'center' gefunden)."""
    a = str(anchor or "center").strip().lower()
    return "" if a in ("center", "c") else a


def _px_len(v) -> float:
    """Tk-Längen: Zahl = Pixel, '2c' = Zentimeter, '1i' = Zoll, '10m' = Millimeter, '12p' = Punkte."""
    if v is None or v == "":
        return 0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    factor = {"c": 37.8, "i": 96, "m": 3.78, "p": 4 / 3}.get(s[-1:], None)
    try:
        return float(s[:-1]) * factor if factor else float(s)
    except ValueError:
        return 0


def _pad(v) -> tuple[float, float]:
    if isinstance(v, (tuple, list)):
        a = _px_len(v[0]) if v else 0
        return a, (_px_len(v[1]) if len(v) > 1 else a)
    p = _px_len(v)
    return p, p


def _el(tag: str, cls: str = "", parent=None):
    e = document.createElement(tag)
    if cls:
        e.className = cls
    if parent is not None:
        parent.appendChild(e)
    return e


def _style(el, **props):
    for k, v in props.items():
        el.style.setProperty(k.replace("_", "-"), "" if v is None else str(v))


def _proxy(owner, func):
    p = create_proxy(func)
    owner._proxies.append(p)
    return p


def _listen(owner, el, event, func, options=None):
    p = _proxy(owner, func)
    if options is None:
        el.addEventListener(event, p)
    else:
        el.addEventListener(event, p, options)
    owner._listeners.append((el, event, p))
    return p


# ---------------------------------------------------------------------------
# Variablen
# ---------------------------------------------------------------------------


class Variable:
    _default = ""
    _names = itertools.count()

    def __init__(self, master=None, value=None, name=None):
        self._name = name or f"PY_VAR{next(Variable._names)}"
        self._value = self._default if value is None else value
        self._traces: dict[str, tuple[str, object]] = {}
        self._watchers: list = []

    def __str__(self):
        return self._name

    def _coerce(self, value):
        return value

    def set(self, value):
        self._value = self._coerce(value)
        for watcher in list(self._watchers):
            try:
                watcher(self)
            except Exception:
                pass
        for cbname, (mode, cb) in list(self._traces.items()):
            if "w" in mode or "write" in mode:
                _px.call_safely(cb, self._name, "", "write")

    initialize = set

    def get(self):
        return self._value

    def _watch(self, fn):
        self._watchers.append(fn)

    def _unwatch(self, fn):
        if fn in self._watchers:
            self._watchers.remove(fn)

    def trace_add(self, mode, callback):
        modes = mode if isinstance(mode, (list, tuple)) else [mode]
        name = f"trace{next(_counter)}"
        self._traces[name] = (" ".join(modes), callback)
        return name

    def trace_remove(self, mode, cbname):
        self._traces.pop(cbname, None)

    def trace_variable(self, mode, callback):
        return self.trace_add("write" if "w" in mode else mode, callback)

    trace = trace_variable

    def trace_vdelete(self, mode, cbname):
        self._traces.pop(cbname, None)

    def trace_info(self):
        return [(m, n) for n, (m, _) in self._traces.items()]

    def __eq__(self, other):
        return isinstance(other, Variable) and other._name == self._name

    def __hash__(self):
        return hash(self._name)


class StringVar(Variable):
    _default = ""

    def _coerce(self, value):
        return "" if value is None else str(value)

    def get(self):
        return str(self._value)


class IntVar(Variable):
    _default = 0

    def _coerce(self, value):
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, str):
            try:
                return int(float(value)) if value.strip() else 0
            except ValueError:
                return value
        return value

    def get(self):
        try:
            return int(float(self._value))
        except (TypeError, ValueError):
            raise TclError(f'expected integer but got "{self._value}"') from None


class DoubleVar(Variable):
    _default = 0.0

    def get(self):
        try:
            return float(self._value)
        except (TypeError, ValueError):
            raise TclError(f'expected floating-point number but got "{self._value}"') from None


class BooleanVar(Variable):
    _default = False

    def _coerce(self, value):
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "on")
        return bool(value)

    def get(self):
        return bool(self._value)


def getint(s):
    return int(s)


def getdouble(s):
    return float(s)


def getboolean(s):
    return BooleanVar()._coerce(s)


class _setit:
    """Hilfsklasse aus tkinter für OptionMenu-Einträge."""

    def __init__(self, var, value, callback=None):
        self._var, self._value, self._callback = var, value, callback

    def __call__(self, *args):
        self._var.set(self._value)
        if self._callback:
            self._callback(self._value, *args)


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

_KEYSYMS = {
    "Enter": "Return", "ArrowUp": "Up", "ArrowDown": "Down", "ArrowLeft": "Left", "ArrowRight": "Right",
    " ": "space", "Escape": "Escape", "Backspace": "BackSpace", "Tab": "Tab", "Delete": "Delete",
    "Shift": "Shift_L", "Control": "Control_L", "Alt": "Alt_L", "Meta": "Meta_L", "CapsLock": "Caps_Lock",
    "Home": "Home", "End": "End", "PageUp": "Prior", "PageDown": "Next", "Insert": "Insert",
    "+": "plus", "-": "minus", "*": "asterisk", "/": "slash", "=": "equal", ".": "period", ",": "comma",
    ";": "semicolon", ":": "colon", "!": "exclam", "?": "question", "(": "parenleft", ")": "parenright",
    "[": "bracketleft", "]": "bracketright", "{": "braceleft", "}": "braceright", "<": "less", ">": "greater",
    "'": "apostrophe", '"': "quotedbl", "#": "numbersign", "$": "dollar", "%": "percent", "&": "ampersand",
    "@": "at", "^": "asciicircum", "_": "underscore", "|": "bar", "\\": "backslash", "~": "asciitilde",
    "`": "grave",
}
_KEYSYM_ALIASES = {"KP_Enter": "Return", "Prior": "Prior", "Next": "Next"}


class Event:
    def __init__(self, **kw):
        self.serial = 0
        self.num = "??"
        self.focus = False
        self.height = self.width = 0
        self.keycode = 0
        self.state = 0
        self.time = int(time.time() * 1000)
        self.x = self.y = self.x_root = self.y_root = 0
        self.char = ""
        self.send_event = False
        self.keysym = "??"
        self.keysym_num = 0
        self.type = ""
        self.widget = None
        self.delta = 0
        self.__dict__.update(kw)

    def __repr__(self):
        attrs = {k: v for k, v in self.__dict__.items() if v not in ("", "??", 0, None)}
        return f"<{self.type} event {attrs}>"


EventType = type("EventType", (), {})


def _keysym(key: str) -> str:
    if key in _KEYSYMS:
        return _KEYSYMS[key]
    if key.startswith("F") and key[1:].isdigit():
        return key
    return key


def _mods(e) -> int:
    return (1 if e.shiftKey else 0) | (4 if e.ctrlKey else 0) | (8 if e.altKey else 0) | (64 if e.metaKey else 0)


_SEQ_RE = re.compile(r"^<(.+)>$")
_MODIFIERS = {"control", "shift", "alt", "meta", "command", "option", "lock", "mod1", "any"}
_BUTTON_MODS = {"b1": 1, "b2": 4, "b3": 2, "button1": 1, "button2": 4, "button3": 2}


def _parse_sequence(seq: str):
    """'<Control-Button-1>' -> dict(kind, detail, mods, button_held, double)."""
    seq = seq.strip()
    if seq.startswith("<<") and seq.endswith(">>"):
        return {"kind": "virtual", "detail": seq}
    m = _SEQ_RE.match(seq)
    if not m:
        # einzelnes Zeichen wie "a" oder " "
        return {"kind": "key", "detail": _keysym(seq) if len(seq) == 1 else seq, "mods": set(), "held": 0, "count": 1}
    parts = m.group(1).split("-")
    mods, held, count = set(), 0, 1
    while len(parts) > 1 and (parts[0].lower() in _MODIFIERS or parts[0].lower() in _BUTTON_MODS
                              or parts[0] in ("Double", "Triple", "Quadruple")):
        p = parts.pop(0)
        if p in ("Double", "Triple", "Quadruple"):
            count = {"Double": 2, "Triple": 3, "Quadruple": 4}[p]
        elif p.lower() in _BUTTON_MODS:
            held |= _BUTTON_MODS[p.lower()]
        else:
            mods.add({"command": "meta", "option": "alt", "mod1": "alt"}.get(p.lower(), p.lower()))
    name = parts[0]
    detail = "-".join(parts[1:]) if len(parts) > 1 else None
    low = name.lower()
    if name.isdigit():
        return {"kind": "button", "detail": int(name), "mods": mods, "held": held, "count": count}
    if low in ("button", "buttonpress"):
        return {"kind": "button", "detail": int(detail) if detail and detail.isdigit() else None,
                "mods": mods, "held": held, "count": count}
    if low == "buttonrelease":
        return {"kind": "release", "detail": int(detail) if detail and detail.isdigit() else None,
                "mods": mods, "held": held, "count": 1}
    if low in ("key", "keypress"):
        return {"kind": "key", "detail": detail, "mods": mods, "held": 0, "count": 1}
    if low == "keyrelease":
        return {"kind": "keyup", "detail": detail, "mods": mods, "held": 0, "count": 1}
    simple = {"motion": "motion", "enter": "enter", "leave": "leave", "mousewheel": "wheel", "focusin": "focusin",
              "focusout": "focusout", "configure": "configure", "destroy": "destroy", "map": "map",
              "unmap": "unmap", "visibility": "map", "expose": "map", "activate": "map", "deactivate": "map"}
    if low in simple:
        return {"kind": simple[low], "detail": None, "mods": mods, "held": held, "count": 1}
    # <Return>, <a>, <Up>, <space> ...
    return {"kind": "key", "detail": _KEYSYM_ALIASES.get(name, name), "mods": mods, "held": 0, "count": 1}


def _mods_match(spec, e) -> bool:
    if "any" in spec["mods"]:
        return True
    want = spec["mods"]
    if ("control" in want) != bool(e.ctrlKey):
        return False
    if "alt" in want and not e.altKey:
        return False
    if "meta" in want and not e.metaKey:
        return False
    if "shift" in want and not e.shiftKey:
        return False
    return True


def _key_matches(spec, e) -> bool:
    if not _mods_match(spec, e):
        return False
    detail = spec["detail"]
    if not detail:
        return True
    sym = _keysym(e.key)
    if detail == sym:
        return True
    if len(detail) == 1 and len(sym) == 1:
        # <Control-s> soll auch mit Shift/CapsLock passen
        return detail.lower() == sym.lower() and ("shift" in spec["mods"] or detail == sym or "control" in spec["mods"])
    return detail.lower() == sym.lower() and len(detail) > 1


def _make_event(widget, e, kind, rect_el=None) -> Event:
    ev = Event(widget=widget, type=kind)
    try:
        ev.state = _mods(e)
        if hasattr(e, "clientX") and e.clientX is not None:
            rect = (rect_el or widget._event_el()).getBoundingClientRect()
            ev.x = int(e.clientX - rect.left)
            ev.y = int(e.clientY - rect.top)
            ev.x_root = int(e.screenX if e.screenX else e.clientX)
            ev.y_root = int(e.screenY if e.screenY else e.clientY)
            if hasattr(e, "button") and e.button is not None:
                ev.num = {0: 1, 1: 2, 2: 3}.get(int(e.button), int(e.button) + 1)
        if hasattr(e, "key") and e.key is not None:
            ev.keysym = _keysym(e.key)
            ev.char = e.key if len(e.key) == 1 else ({"Enter": "\r", "Backspace": "\b", "Tab": "\t", "Escape": "\x1b"}
                                                       .get(e.key, ""))
            ev.keycode = int(e.keyCode or 0)
            ev.keysym_num = ord(e.key) if len(e.key) == 1 else 0
        if kind == "MouseWheel":
            ev.delta = int(-e.deltaY) if e.deltaY else 0
    except Exception:
        pass
    return ev


def _key_target_ok(e) -> bool:
    """Tasten nicht abfangen, wenn gerade im Editor oder in einem Eingabefeld getippt wird."""
    t = e.target
    if _null(t) or not hasattr(t, "closest"):
        return True
    if not _null(t.closest(".px-no-tk-keys")):
        return False
    return True


# ---------------------------------------------------------------------------
# Basisklasse
# ---------------------------------------------------------------------------


class Misc:
    _tk_class = "Widget"
    _defaults: dict = {}
    _is_container = False

    # -- Grundgerüst --------------------------------------------------------

    def _setup(self, master, cnf, kw):
        self._proxies: list = []
        self._listeners: list = []
        self._bindings: dict[str, list] = {}
        self._virtual: dict[str, list] = {}
        self._opts: dict = dict(self._defaults)
        self.children: dict[str, Misc] = {}
        self._manager = None
        self._pack_info: dict = {}
        self._grid_info: dict = {}
        self._place_info: dict = {}
        self._destroyed = False
        self._pack_slaves: list[Misc] = []
        self._grid_slaves: list[Misc] = []
        self._place_slaves: list[Misc] = []
        self._col_cfg: dict[int, dict] = {}
        self._row_cfg: dict[int, dict] = {}
        self._propagate = True
        self._resize_obs = None
        self._var_watch = None
        self.master = master
        name = kw.pop("name", None)
        self._name = name or f"!{type(self).__name__.lower()}{'' if not master else len(master.children) + 1}"
        if master is not None:
            master.children[self._name] = self
        self._w = str(self)

    def __str__(self):
        if self.master is None:
            return "."
        parent = str(self.master)
        return (parent if parent != "." else "") + "." + self._name

    def __repr__(self):
        return f"<{type(self).__module__}.{type(self).__name__} object {self}>"

    def _root(self) -> "Tk":
        w = self
        while w.master is not None:
            w = w.master
        return w  # type: ignore[return-value]

    def _toplevel(self):
        w = self
        while w is not None and not isinstance(w, (Tk, Toplevel)):
            w = w.master
        return w

    def _event_el(self):
        return self.el

    def _inner(self):
        """Element, in das Kinder gelegt werden."""
        return self.el

    # -- Optionen -----------------------------------------------------------

    _ALIASES = {"bg": "background", "fg": "foreground", "bd": "borderwidth", "invcmd": "invalidcommand",
                "vcmd": "validatecommand"}

    def _norm(self, key):
        key = key.rstrip("_") if key.endswith("_") and key not in ("from_",) else key
        return self._ALIASES.get(key, key)

    def configure(self, cnf=None, **kw):
        if isinstance(cnf, str) and not kw:
            key = self._norm(cnf)
            return (key, key, key.title(), self._defaults.get(key, ""), self._opts.get(key, ""))
        if cnf is None and not kw:
            return {k: (k, k, k.title(), self._defaults.get(k, ""), v) for k, v in self._opts.items()}
        opts = {**(cnf or {}), **kw}
        changed = {}
        for k, v in opts.items():
            key = self._norm(k)
            self._opts[key] = v
            changed[key] = v
        self._apply(changed)
        return None

    config = configure

    def cget(self, key):
        key = self._norm(key)
        if key == "from":
            key = "from_"
        return self._get_opt(key)

    def _get_opt(self, key):
        return self._opts.get(key, "")

    def __getitem__(self, key):
        return self.cget(key)

    def __setitem__(self, key, value):
        self.configure({key: value})

    def keys(self):
        return list(self._opts)

    def _apply(self, changed: dict):
        el = self.el
        for key, value in changed.items():
            if key == "background":
                self._set_bg(value)
            elif key == "foreground":
                _style(el, color=_color(value))
            elif key == "font":
                for k, v in _font_css(value).items():
                    el.style.setProperty(k, v)
            elif key == "cursor":
                _style(el, cursor=_CURSORS.get(str(value), str(value)))
            elif key in ("borderwidth", "relief"):
                self._apply_border()
            elif key in ("padx", "pady"):
                self._apply_padding()
            elif key in ("width", "height"):
                self._apply_size()
            elif key == "state":
                self._apply_state(str(value))
            elif key in ("highlightthickness", "highlightbackground", "highlightcolor"):
                self._apply_highlight()
            elif key in ("activebackground", "activeforeground"):
                _style(el, **{"--tk-abg" if key == "activebackground" else "--tk-afg": _color(value)})
            elif key == "takefocus":
                pass
            else:
                self._apply_option(key, value)

    def _set_bg(self, value):
        _style(self.el, background_color=_color(value))

    def _apply_option(self, key, value):
        pass

    def _apply_border(self):
        bw = _px_len(self._opts.get("borderwidth", 0))
        relief = str(self._opts.get("relief", "flat"))
        if bw and relief in _RELIEF:
            shade = {"raised": "#ffffff #a0a0a0 #a0a0a0 #ffffff", "sunken": "#a0a0a0 #ffffff #ffffff #a0a0a0",
                     "groove": "#a0a0a0", "ridge": "#a0a0a0", "solid": "#000000"}[relief]
            style = "solid" if relief in ("raised", "sunken") else _RELIEF[relief]
            _style(self.el, border_width=f"{bw:g}px", border_style=style, border_color=shade)
        else:
            _style(self.el, border_width="0", border_style="none")

    def _apply_padding(self):
        px_, py_ = _pad(self._opts.get("padx", 0)), _pad(self._opts.get("pady", 0))
        _style(self.el, padding=f"{py_[0]:g}px {px_[1]:g}px {py_[1]:g}px {px_[0]:g}px")

    def _apply_highlight(self):
        t = _px_len(self._opts.get("highlightthickness", 0))
        if t:
            color = _color(self._opts.get("highlightbackground", "")) or "#a0a0a0"
            _style(self.el, outline=f"{t:g}px solid {color}", outline_offset=f"-{t:g}px")
        else:
            _style(self.el, outline="none")

    def _apply_size(self):
        pass

    def _apply_state(self, state):
        self.el.classList.toggle("tk-disabled", state == "disabled")

    # -- Geometrie ----------------------------------------------------------

    def pack(self, cnf=None, **kw):
        self.pack_configure(cnf, **kw)

    def pack_configure(self, cnf=None, **kw):
        opts = {**(cnf or {}), **kw}
        master = opts.pop("in_", None) or opts.pop("in", None) or self.master
        self._forget_manager()
        info = {"side": "top", "fill": "none", "expand": False, "anchor": "center", "padx": 0, "pady": 0,
                "ipadx": 0, "ipady": 0}
        info.update({k: v for k, v in opts.items() if k not in ("before", "after")})
        info["expand"] = bool(info["expand"]) and str(info["expand"]).lower() not in ("0", "false", "no")
        self._pack_info = info
        self._manager = ("pack", master)
        slaves = master._pack_slaves
        ref = opts.get("before") or opts.get("after")
        if ref in slaves:
            slaves.insert(slaves.index(ref) + (1 if "after" in opts else 0), self)
        else:
            slaves.append(self)
        master._layout_pack()

    def pack_forget(self):
        if self._manager and self._manager[0] == "pack":
            self._forget_manager()

    def pack_info(self):
        return dict(self._pack_info, **{"in": self.master})

    def pack_propagate(self, flag=None):
        if flag is None:
            return self._propagate
        self._propagate = bool(flag)
        self._apply_size()

    propagate = pack_propagate

    def pack_slaves(self):
        return list(self._pack_slaves)

    def grid(self, cnf=None, **kw):
        self.grid_configure(cnf, **kw)

    def grid_configure(self, cnf=None, **kw):
        opts = {**(cnf or {}), **kw}
        master = opts.pop("in_", None) or opts.pop("in", None) or self.master
        prev = self._grid_info if (self._manager and self._manager[0] == "grid") else {}
        self._forget_manager()
        info = {"row": None, "column": 0, "rowspan": 1, "columnspan": 1, "sticky": "", "padx": 0, "pady": 0,
                "ipadx": 0, "ipady": 0, **prev}
        info.update(opts)
        if info["row"] is None:
            used = [s._grid_info["row"] + s._grid_info["rowspan"] for s in master._grid_slaves]
            info["row"] = max(used, default=0)
        self._grid_info = info
        self._manager = ("grid", master)
        master._grid_slaves.append(self)
        master._layout_grid()

    def grid_forget(self):
        if self._manager and self._manager[0] == "grid":
            self._forget_manager()

    grid_remove = grid_forget

    def grid_info(self):
        return dict(self._grid_info, **{"in": self.master})

    def grid_propagate(self, flag=None):
        return self.pack_propagate(flag)

    def grid_slaves(self, row=None, column=None):
        return [s for s in reversed(self._grid_slaves)
                if (row is None or s._grid_info["row"] == row) and (column is None or s._grid_info["column"] == column)]

    def grid_size(self):
        cols = max((s._grid_info["column"] + s._grid_info["columnspan"] for s in self._grid_slaves), default=0)
        rows = max((s._grid_info["row"] + s._grid_info["rowspan"] for s in self._grid_slaves), default=0)
        return cols, rows

    def grid_columnconfigure(self, index, cnf=None, **kw):
        opts = {**(cnf or {}), **kw}
        idx = index if isinstance(index, (list, tuple)) else [index]
        for i in idx:
            if i == "all":
                for c in range(self.grid_size()[0]):
                    self._col_cfg.setdefault(c, {}).update(opts)
            else:
                self._col_cfg.setdefault(int(i), {}).update(opts)
        self._layout_grid()

    def grid_rowconfigure(self, index, cnf=None, **kw):
        opts = {**(cnf or {}), **kw}
        idx = index if isinstance(index, (list, tuple)) else [index]
        for i in idx:
            if i == "all":
                for r in range(self.grid_size()[1]):
                    self._row_cfg.setdefault(r, {}).update(opts)
            else:
                self._row_cfg.setdefault(int(i), {}).update(opts)
        self._layout_grid()

    columnconfigure = grid_columnconfigure
    rowconfigure = grid_rowconfigure

    def grid_bbox(self, *args):
        r = self._inner().getBoundingClientRect()
        return 0, 0, int(r.width), int(r.height)

    def place(self, cnf=None, **kw):
        self.place_configure(cnf, **kw)

    def place_configure(self, cnf=None, **kw):
        opts = {**(cnf or {}), **kw}
        master = opts.pop("in_", None) or opts.pop("in", None) or self.master
        prev = self._place_info if (self._manager and self._manager[0] == "place") else {}
        self._forget_manager()
        info = {"x": 0, "y": 0, "relx": 0, "rely": 0, "anchor": "nw", **prev}
        info.update(opts)
        self._place_info = info
        self._manager = ("place", master)
        master._place_slaves.append(self)
        master._layout_place(self)

    def place_forget(self):
        if self._manager and self._manager[0] == "place":
            self._forget_manager()

    def place_info(self):
        return dict(self._place_info)

    def place_slaves(self):
        return list(self._place_slaves)

    def slaves(self):
        return self._pack_slaves + self._grid_slaves + self._place_slaves

    def _forget_manager(self):
        if not self._manager:
            return
        kind, master = self._manager
        self._manager = None
        if kind == "pack" and self in master._pack_slaves:
            master._pack_slaves.remove(self)
            self.el.remove()
            master._layout_pack()
        elif kind == "grid" and self in master._grid_slaves:
            master._grid_slaves.remove(self)
            self.el.remove()
            master._layout_grid()
        elif kind == "place" and self in master._place_slaves:
            master._place_slaves.remove(self)
            self.el.remove()
        self._reset_layout_style()
        self._fire_configure_soon()

    def _reset_layout_style(self):
        self.el.classList.remove("tk-fill-x", "tk-fill-y")
        for prop in ("grid-row", "grid-column", "justify-self", "align-self", "margin", "position", "left", "top",
                     "transform", "flex", "flex-grow", "flex-shrink", "flex-basis", "z-index"):
            self.el.style.removeProperty(prop)
        if self._opts.get("width") is None:
            self.el.style.removeProperty("width")
        self._apply_size()

    # pack: Tk verteilt "Parzellen" der Reihe nach an den Seiten des freien Raums.
    def _layout_pack(self):
        inner = self._inner()
        for old in list(inner.querySelectorAll(":scope > .tk-parcel, :scope > .tk-cavity")):
            old.remove()
        for cav in list(inner.querySelectorAll(".tk-cavity")):
            cav.remove()
        slaves = [s for s in self._pack_slaves if not s._destroyed]
        if not slaves:
            inner.classList.remove("tk-packed")
            self._apply_size()
            return
        inner.classList.add("tk-packed")
        any_expand = any(s._pack_info["expand"] for s in slaves)
        cavity = inner
        for i, s in enumerate(slaves):
            info = s._pack_info
            side = str(info["side"])
            vertical = side in ("top", "bottom")
            cavity.style.flexDirection = "column" if vertical else "row"
            parcel = _el("div", "tk-parcel")
            parcel.appendChild(s.el)
            padx, pady = _pad(info["padx"]), _pad(info["pady"])
            _style(parcel, padding=f"{pady[0]:g}px {padx[1]:g}px {pady[1]:g}px {padx[0]:g}px",
                   flex=("1 1 0px" if info["expand"] else "0 0 auto"))
            fill, anchor = str(info["fill"]), _anc(info["anchor"])
            fill_x, fill_y = fill in ("x", "both"), fill in ("y", "both")
            # Ausrichtung im Paket (anchor) und Füllen (fill)
            h = "flex-start" if "w" in anchor else "flex-end" if "e" in anchor else "center"
            v = "flex-start" if "n" in anchor else "flex-end" if "s" in anchor else "center"
            _style(parcel, justify_content=h, align_items="stretch" if fill_y else v)
            s.el.classList.toggle("tk-fill-x", fill_x)
            s.el.classList.toggle("tk-fill-y", fill_y)
            ipx, ipy = _px_len(info["ipadx"]), _px_len(info["ipady"])
            if ipx or ipy:
                _style(s.el, margin="0", box_sizing="border-box")
                s._ipad = (ipx, ipy)
                s._apply_padding_extra()
            rest = slaves[i + 1:]
            new_cavity = _el("div", "tk-cavity")
            grow = any(r._pack_info["expand"] for r in rest) or not any_expand
            _style(new_cavity, flex=("1 1 0px" if grow else "0 0 auto"))
            if side in ("top", "left"):
                cavity.appendChild(parcel)
                cavity.appendChild(new_cavity)
            else:
                cavity.appendChild(new_cavity)
                cavity.appendChild(parcel)
            cavity = new_cavity
        self._apply_size()
        for s in slaves:
            s._fire_configure_soon()

    def _apply_padding_extra(self):
        ipx, ipy = getattr(self, "_ipad", (0, 0))
        px_, py_ = _pad(self._opts.get("padx", 0)), _pad(self._opts.get("pady", 0))
        _style(self.el, padding=f"{py_[0] + ipy:g}px {px_[1] + ipx:g}px {py_[1] + ipy:g}px {px_[0] + ipx:g}px")

    def _layout_grid(self):
        inner = self._inner()
        slaves = [s for s in self._grid_slaves if not s._destroyed]
        if not slaves and not self._col_cfg and not self._row_cfg:
            inner.classList.remove("tk-gridded")
            return
        inner.classList.add("tk-gridded")
        ncols, nrows = self.grid_size()
        ncols = max([ncols] + [c + 1 for c in self._col_cfg])
        nrows = max([nrows] + [r + 1 for r in self._row_cfg])

        def template(n, cfg):
            parts = []
            for i in range(n):
                c = cfg.get(i, {})
                weight = int(c.get("weight", 0) or 0)
                minsize = _px_len(c.get("minsize", 0))
                lo = f"{minsize:g}px" if minsize else "auto"
                parts.append(f"minmax({lo}, {weight}fr)" if weight else (f"minmax({lo}, auto)" if minsize else "auto"))
            return " ".join(parts) or "auto"

        _style(inner, grid_template_columns=template(ncols, self._col_cfg),
               grid_template_rows=template(nrows, self._row_cfg))
        for s in slaves:
            info = s._grid_info
            if _null(s.el.parentNode) or not s.el.parentNode.isSameNode(inner):
                inner.appendChild(s.el)
            sticky = str(info.get("sticky", "")).lower().replace(",", "").replace(" ", "")
            jh = "stretch" if ("e" in sticky and "w" in sticky) else "end" if "e" in sticky else "start" if "w" in sticky else "center"
            av = "stretch" if ("n" in sticky and "s" in sticky) else "start" if "n" in sticky else "end" if "s" in sticky else "center"
            padx, pady = _pad(info.get("padx", 0)), _pad(info.get("pady", 0))
            s.el.classList.toggle("tk-fill-x", jh == "stretch")
            s.el.classList.toggle("tk-fill-y", av == "stretch")
            _style(s.el, grid_row=f"{int(info['row']) + 1} / span {int(info.get('rowspan', 1))}",
                   grid_column=f"{int(info['column']) + 1} / span {int(info.get('columnspan', 1))}",
                   justify_self=jh, align_self=av,
                   margin=f"{pady[0]:g}px {padx[1]:g}px {pady[1]:g}px {padx[0]:g}px")
            ipx, ipy = _px_len(info.get("ipadx", 0)), _px_len(info.get("ipady", 0))
            if ipx or ipy:
                s._ipad = (ipx, ipy)
                s._apply_padding_extra()
            s._fire_configure_soon()
        self._apply_size()

    def _layout_place(self, s):
        inner = self._inner()
        inner.classList.add("tk-placed")
        info = s._place_info
        if _null(s.el.parentNode) or not s.el.parentNode.isSameNode(inner):
            inner.appendChild(s.el)
        x, y = _px_len(info.get("x", 0)), _px_len(info.get("y", 0))
        relx, rely = float(info.get("relx", 0) or 0), float(info.get("rely", 0) or 0)
        anchor = _anc(info.get("anchor", "nw"))
        tx = "-100%" if "e" in anchor else "0" if "w" in anchor else "-50%"
        ty = "-100%" if "s" in anchor else "0" if "n" in anchor else "-50%"
        _style(s.el, position="absolute", left=f"calc({relx * 100:g}% + {x:g}px)", top=f"calc({rely * 100:g}% + {y:g}px)",
               transform=f"translate({tx}, {ty})", margin="0")
        if info.get("width") is not None or info.get("relwidth") is not None:
            _style(s.el, width=f"calc({float(info.get('relwidth', 0) or 0) * 100:g}% + {_px_len(info.get('width', 0)):g}px)",
                   box_sizing="border-box")
        if info.get("height") is not None or info.get("relheight") is not None:
            _style(s.el, height=f"calc({float(info.get('relheight', 0) or 0) * 100:g}% + {_px_len(info.get('height', 0)):g}px)",
                   box_sizing="border-box")
        s._fire_configure_soon()

    # -- Bindings -----------------------------------------------------------

    def bind(self, sequence=None, func=None, add=None):
        if sequence is None:
            return list(self._bindings) + list(self._virtual)
        if func is None:
            return ""
        spec = _parse_sequence(sequence)
        if spec["kind"] == "virtual":
            handlers = self._virtual.setdefault(spec["detail"], [])
            if not add:
                handlers.clear()
            handlers.append(func)
            return f"virt{id(func)}"
        handlers = self._bindings.get(sequence)
        if handlers is None:
            handlers = self._bindings[sequence] = []
            self._attach(sequence, spec, handlers)
        if not add:
            handlers.clear()
        handlers.append(func)
        return f"bind{id(func)}"

    def unbind(self, sequence, funcid=None):
        if sequence in self._bindings:
            self._bindings[sequence].clear()
        self._virtual.pop(sequence, None)

    def bind_all(self, sequence=None, func=None, add=None):
        return self._root().bind(sequence, func, add)

    def unbind_all(self, sequence):
        self._root().unbind(sequence)

    def bind_class(self, className, sequence=None, func=None, add=None):
        return self._root().bind(sequence, func, add)

    def _dispatch(self, handlers, ev, e=None):
        for h in list(handlers):
            result = _px.call_safely(h, ev)
            if result == "break":
                if e is not None:
                    e.preventDefault()
                    e.stopPropagation()
                    e._tk_break = True
                return "break"
        return None

    def _fire_virtual(self, name, **extra):
        handlers = self._virtual.get(name)
        if handlers:
            self._dispatch(handlers, Event(widget=self, type="VirtualEvent", **extra))

    def _key_el(self):
        """Element für Tastatur-Events (None = auf Dokumentebene hören)."""
        return None

    def _attach(self, sequence, spec, handlers):
        kind = spec["kind"]
        el = self._event_el()

        def mouse_handler(dom_type):
            def handler(e):
                if getattr(e, "_tk_break", False):
                    return
                if spec.get("detail") and kind in ("button", "release"):
                    btn = {0: 1, 1: 2, 2: 3}.get(int(e.button), 0)
                    if btn != spec["detail"]:
                        return
                if not _mods_match(spec, e) and spec["mods"]:
                    return
                if spec.get("held") and not (int(e.buttons) & spec["held"]):
                    return
                if kind == "motion" and not spec.get("held") and int(e.buttons) and "B" in sequence:
                    return
                tk_type = {"button": "ButtonPress", "release": "ButtonRelease", "motion": "Motion",
                           "enter": "Enter", "leave": "Leave", "wheel": "MouseWheel"}[kind]
                ev = _make_event(self, e, tk_type)
                self._dispatch(handlers, ev, e)
            return handler

        if kind == "button":
            if spec.get("count", 1) >= 2:
                _listen(self, el, "dblclick", mouse_handler("dblclick"))
            else:
                _listen(self, el, "mousedown", mouse_handler("mousedown"))
                if spec.get("detail") == 3:
                    _listen(self, el, "contextmenu", lambda e: e.preventDefault())
        elif kind == "release":
            _listen(self, el, "mouseup", mouse_handler("mouseup"))
        elif kind == "motion":
            _listen(self, el, "mousemove", mouse_handler("mousemove"))
        elif kind == "enter":
            _listen(self, el, "mouseenter", mouse_handler("mouseenter"))
        elif kind == "leave":
            _listen(self, el, "mouseleave", mouse_handler("mouseleave"))
        elif kind == "wheel":
            _listen(self, el, "wheel", mouse_handler("wheel"), js.Object.fromEntries([["passive", True]]))
        elif kind in ("key", "keyup"):
            dom_type = "keydown" if kind == "key" else "keyup"

            def key_handler(e):
                if getattr(e, "_tk_break", False) or not _key_target_ok(e):
                    return
                if not self._key_events_active(e):
                    return
                if not _key_matches(spec, e):
                    return
                ev = _make_event(self, e, "KeyPress" if kind == "key" else "KeyRelease")
                if self._dispatch(handlers, ev, e) is None and spec.get("detail") and self._key_el() is None:
                    # Pfeiltasten/Leertaste sollen die Seite nicht scrollen
                    if e.key in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "):
                        e.preventDefault()

            key_el = self._key_el()
            if key_el is None:
                p = _proxy(self, key_handler)
                document.addEventListener(dom_type, p)
                _doc_listeners.append((dom_type, p))
                self._listeners.append((document, dom_type, p))
            else:
                _listen(self, key_el, dom_type, key_handler)
        elif kind in ("focusin", "focusout"):
            _listen(self, self._key_el() or el, kind,
                    lambda e: self._dispatch(handlers, Event(widget=self, type="FocusIn" if kind == "focusin" else "FocusOut")))
        elif kind == "configure":
            self._observe_resize()
        elif kind == "destroy":
            pass  # wird in destroy() ausgelöst
        elif kind == "map":
            js.setTimeout(_proxy(self, lambda: self._dispatch(handlers, Event(widget=self, type="Map"))), 0)

    def _key_events_active(self, e) -> bool:
        """Tasten nur an das Fenster schicken, das gerade sichtbar ist."""
        top = self._toplevel()
        return top is not None and not top._destroyed and not top._withdrawn

    def _observe_resize(self):
        if self._resize_obs is not None:
            return

        def on_resize(entries, observer):
            self._fire_configure()

        self._resize_obs = js.ResizeObserver.new(_proxy(self, on_resize))
        self._resize_obs.observe(self.el)

    def _fire_configure(self):
        handlers = self._bindings.get("<Configure>")
        if handlers:
            r = self.el.getBoundingClientRect()
            self._dispatch(handlers, Event(widget=self, type="Configure", width=int(r.width), height=int(r.height)))

    def _fire_configure_soon(self):
        pass  # ResizeObserver erledigt das

    def event_generate(self, sequence, **kw):
        spec = _parse_sequence(sequence)
        if spec["kind"] == "virtual":
            self._fire_virtual(spec["detail"], **kw)
            return
        handlers = self._bindings.get(sequence)
        if handlers:
            self._dispatch(handlers, Event(widget=self, type=sequence.strip("<>"), **kw))

    def event_add(self, virtual, *sequences):
        pass

    def event_delete(self, virtual, *sequences):
        pass

    def event_info(self, virtual=None):
        return ()

    def bindtags(self, tagList=None):
        return (str(self), self._tk_class, str(self._toplevel() or "."), "all")

    # -- Zeit ---------------------------------------------------------------

    def after(self, ms, func=None, *args):
        ms = int(ms) if ms != "idle" else 0
        if func is None:
            _px.pause(ms / 1000) or time.sleep(ms / 1000)
            return None
        key = f"after#{next(_counter)}"

        def run():
            _timers.pop(key, None)
            if _px.stopped():
                return
            _px.call_safely(func, *args)

        from pyodide.ffi import create_once_callable

        _timers[key] = js.setTimeout(create_once_callable(run), max(0, ms))
        return key

    def after_idle(self, func, *args):
        return self.after(0, func, *args)

    def after_cancel(self, id):
        handle = _timers.pop(id, None) if id else None
        if handle is not None:
            js.clearTimeout(handle)

    def after_info(self, id=None):
        return tuple(_timers) if id is None else ("", "timer")

    # -- Fenster & Hauptschleife -------------------------------------------

    def update(self):
        root = self._root()
        if root._destroyed:
            raise TclError("can't invoke \"update\" command: application has been destroyed")
        _px.pause(0)

    def update_idletasks(self):
        if self._root()._destroyed:
            raise TclError("can't invoke \"update\" command: application has been destroyed")

    def mainloop(self, n=0):
        root = self._root()
        js.px.tkMainloop()
        if not _px.can_pause():
            return
        while not root._destroyed:
            _px.pause(0.05)

    def quit(self):
        self._root()._quit_requested = True
        self._root().destroy()

    def wait_window(self, window=None):
        window = window or self
        while not window._destroyed and _px.pause(0.05):
            pass

    def wait_variable(self, name):
        var = name
        start = var.get() if isinstance(var, Variable) else None
        while isinstance(var, Variable) and var.get() == start and _px.pause(0.05):
            pass

    waitvar = wait_variable

    def wait_visibility(self, window=None):
        pass

    def destroy(self):
        if self._destroyed:
            return
        self._destroyed = True
        for child in list(self.children.values()):
            child.destroy()
        handlers = self._bindings.get("<Destroy>")
        if handlers:
            self._dispatch(handlers, Event(widget=self, type="Destroy"))
        if self._manager:
            kind, master = self._manager
            for lst in (master._pack_slaves, master._grid_slaves, master._place_slaves):
                if self in lst:
                    lst.remove(self)
            self._manager = None
            if kind == "pack":
                master._layout_pack()
            elif kind == "grid":
                master._layout_grid()
        self.el.remove()
        self._cleanup()
        if self.master is not None:
            self.master.children.pop(self._name, None)

    def _cleanup(self):
        for target, event, p in self._listeners:
            try:
                target.removeEventListener(event, p)
            except Exception:
                pass
        self._listeners.clear()
        if self._resize_obs is not None:
            self._resize_obs.disconnect()
            self._resize_obs = None
        if self._var_watch:
            var, fn = self._var_watch
            var._unwatch(fn)
            self._var_watch = None

    # -- winfo --------------------------------------------------------------

    def _rect(self):
        return self.el.getBoundingClientRect()

    def winfo_width(self):
        w = int(self._rect().width)
        return w if w else 1

    def winfo_height(self):
        h = int(self._rect().height)
        return h if h else 1

    def winfo_reqwidth(self):
        return max(1, int(self.el.scrollWidth or self._rect().width))

    def winfo_reqheight(self):
        return max(1, int(self.el.scrollHeight or self._rect().height))

    def winfo_x(self):
        if self.master is None:
            return 0
        return int(self._rect().left - self.master._inner().getBoundingClientRect().left)

    def winfo_y(self):
        if self.master is None:
            return 0
        return int(self._rect().top - self.master._inner().getBoundingClientRect().top)

    def winfo_rootx(self):
        return int(self._rect().left)

    def winfo_rooty(self):
        return int(self._rect().top)

    def winfo_screenwidth(self):
        return int(js.window.screen.width or 1920)

    def winfo_screenheight(self):
        return int(js.window.screen.height or 1080)

    def winfo_pointerx(self):
        return _mouse["x"]

    def winfo_pointery(self):
        return _mouse["y"]

    def winfo_pointerxy(self):
        return _mouse["x"], _mouse["y"]

    def winfo_exists(self):
        return 0 if self._destroyed else 1

    def winfo_ismapped(self):
        return 0 if self._destroyed or _null(self.el.parentNode) else 1

    def winfo_viewable(self):
        return self.winfo_ismapped()

    def winfo_children(self):
        return list(self.children.values())

    def winfo_toplevel(self):
        return self._toplevel()

    def winfo_class(self):
        return self._tk_class

    def winfo_name(self):
        return self._name

    def winfo_parent(self):
        return str(self.master) if self.master else ""

    def winfo_id(self):
        return id(self)

    def winfo_rgb(self, color):
        ctx = document.createElement("canvas").getContext("2d")
        ctx.fillStyle = _color(color)
        h = str(ctx.fillStyle)
        if h.startswith("#"):
            return tuple(int(h[i:i + 2], 16) * 257 for i in (1, 3, 5))
        nums = [int(float(x)) for x in re.findall(r"[\d.]+", h)[:3]]
        return tuple(n * 257 for n in nums)

    def winfo_fpixels(self, number):
        return _px_len(number)

    def winfo_pixels(self, number):
        return int(_px_len(number))

    def winfo_depth(self):
        return 24

    def winfo_screendepth(self):
        return 24

    def winfo_fpixels_per_inch(self):
        return 96

    def winfo_containing(self, x, y):
        return None

    def nametowidget(self, name):
        name = str(name)
        w = self._root()
        for part in [p for p in name.split(".") if p]:
            w = w.children[part]
        return w

    _nametowidget = nametowidget

    def focus_set(self):
        target = self._key_el() or self.el
        if not target.hasAttribute("tabindex") and target.tagName not in ("INPUT", "TEXTAREA", "BUTTON", "SELECT"):
            target.setAttribute("tabindex", "0")
        try:
            target.focus(js.Object.fromEntries([["preventScroll", True]]))
        except Exception:
            pass

    focus = focus_force = focus_set

    def focus_get(self):
        active = document.activeElement
        for w in _all_widgets(self._root()):
            target = w._key_el() or w.el
            if not _null(active) and target.isSameNode(active):
                return w
        return None

    def focus_displayof(self):
        return self.focus_get()

    def tk_focusNext(self):
        return self

    def tk_focusPrev(self):
        return self

    def grab_set(self):
        pass

    grab_set_global = grab_release = grab_set

    def grab_status(self):
        return None

    def lift(self, aboveThis=None):
        top = self._toplevel()
        if top is not None and not _null(top.el.parentNode) and self is top:
            top.el.parentNode.appendChild(top.el)

    tkraise = lift

    def lower(self, belowThis=None):
        pass

    def register(self, func, subst=None, needcleanup=1):
        return _Command(func)

    _register = register

    def option_add(self, pattern, value, priority=None):
        pass

    def option_get(self, name, className):
        return ""

    def option_clear(self):
        pass

    def option_readfile(self, fileName, priority=None):
        pass

    def tk_setPalette(self, *args, **kw):
        if args and not kw:
            kw = {"background": args[0]}
        bg = kw.get("background")
        if bg:
            self._root()._set_bg(bg)

    def bell(self, displayof=0):
        pass

    def clipboard_clear(self, **kw):
        _clipboard[0] = ""

    def clipboard_append(self, string, **kw):
        _clipboard[0] += str(string)
        try:
            js.navigator.clipboard.writeText(_clipboard[0])
        except Exception:
            pass

    def clipboard_get(self, **kw):
        return _clipboard[0]

    def selection_get(self, **kw):
        return str(js.window.getSelection().toString())

    def getvar(self, name="PY_VAR"):
        return ""

    def setvar(self, name="PY_VAR", value="1"):
        pass

    def image_names(self):
        return ()

    def winfo_screen(self):
        return ":0"

    @property
    def tk(self):
        return _FakeTcl(self)


_clipboard = [""]


class _Command(str):
    """Ergebnis von register(): ein Name, der die Funktion trägt."""

    def __new__(cls, func):
        obj = super().__new__(cls, f"py_cmd_{id(func)}")
        obj.func = func
        return obj


class _FakeTcl:
    def __init__(self, widget):
        self._widget = widget

    def call(self, *args):
        if args and args[0] == "tk" and len(args) > 1 and args[1] == "scaling":
            return 1.333
        if args and args[:2] == ("wm", "iconphoto"):
            return ""
        if args and args[0] == "source":
            return ""
        return ""

    def eval(self, script):
        return ""

    def getboolean(self, s):
        return getboolean(s)

    def getint(self, s):
        return int(s)

    def getdouble(self, s):
        return float(s)

    def splitlist(self, s):
        return tuple(_split_tcl(s)) if isinstance(s, str) else tuple(s)

    def globalsetvar(self, *a):
        pass

    def globalgetvar(self, *a):
        return ""

    def createcommand(self, *a):
        pass

    def willdispatch(self):
        pass


def _all_widgets(root):
    yield root
    for child in list(root.children.values()):
        yield from _all_widgets(child)


# ---------------------------------------------------------------------------
# Fenster
# ---------------------------------------------------------------------------


class Wm:
    def title(self, string=None):
        if string is None:
            return self._title
        self._title = str(string)
        self._title_el.textContent = self._title

    wm_title = title

    def geometry(self, newGeometry=None):
        if newGeometry is None:
            r = self._body.getBoundingClientRect()
            return f"{int(r.width)}x{int(r.height)}+0+0"
        m = re.match(r"^\s*(?:(\d+)x(\d+))?", str(newGeometry))
        if m and m.group(1):
            self._geom = (int(m.group(1)), int(m.group(2)))
            _style(self._body, width=f"{self._geom[0]}px", height=f"{self._geom[1]}px")
            self.el.classList.add("tk-sized")
        return ""

    wm_geometry = geometry

    def resizable(self, width=None, height=None):
        if width is None:
            return self._resizable
        self._resizable = (bool(width), bool(height))
        self.el.classList.toggle("tk-fixed", not any(self._resizable))

    wm_resizable = resizable

    def minsize(self, width=None, height=None):
        if width is not None:
            _style(self._body, min_width=f"{int(width)}px", min_height=f"{int(height or 0)}px")
        return 1, 1

    def maxsize(self, width=None, height=None):
        if width is not None:
            _style(self._body, max_width=f"{int(width)}px", max_height=f"{int(height or 0)}px")
        return 1920, 1080

    wm_minsize, wm_maxsize = minsize, maxsize

    def protocol(self, name=None, func=None):
        if name and func is not None:
            self._protocols[name] = func
        return self._protocols.get(name, "")

    wm_protocol = protocol

    def attributes(self, *args, **kw):
        if len(args) == 2:
            kw[str(args[0]).lstrip("-")] = args[1]
        for k, v in kw.items():
            k = k.lstrip("-")
            self._attrs[k] = v
            if k == "alpha":
                _style(self.el, opacity=str(v))
            elif k == "fullscreen":
                self.el.classList.toggle("tk-fullscreen", bool(v))
        if len(args) == 1:
            return self._attrs.get(str(args[0]).lstrip("-"), "")
        return None

    wm_attributes = attributes

    def state(self, newstate=None):
        if newstate is None:
            return "withdrawn" if self._withdrawn else "normal"
        if newstate in ("withdrawn", "iconic"):
            self.withdraw()
        else:
            self.deiconify()
            if newstate == "zoomed":
                self.el.classList.add("tk-fullscreen")

    wm_state = state

    def withdraw(self):
        self._withdrawn = True
        _style(self.el, display="none")

    def deiconify(self):
        self._withdrawn = False
        self.el.style.removeProperty("display")

    iconify = withdraw
    wm_withdraw, wm_deiconify, wm_iconify = withdraw, deiconify, iconify

    def overrideredirect(self, boolean=None):
        if boolean is not None:
            self.el.classList.toggle("tk-borderless", bool(boolean))
        return None

    wm_overrideredirect = overrideredirect

    def iconbitmap(self, *a, **k):
        pass

    def iconphoto(self, *a, **k):
        pass

    def iconname(self, *a):
        pass

    def transient(self, master=None):
        pass

    def group(self, *a):
        pass

    def aspect(self, *a):
        pass

    def positionfrom(self, *a):
        pass

    def sizefrom(self, *a):
        pass

    def frame(self):
        return hex(id(self))

    wm_iconbitmap = iconbitmap
    wm_iconphoto = iconphoto
    wm_transient = transient


class Tk(Misc, Wm):
    _tk_class = "Tk"
    _is_container = True
    _defaults = {"background": "#f0f0f0"}

    def __init__(self, screenName=None, baseName=None, className="Tk", useTk=True, sync=False, use=None):
        global _default_root
        self._setup(None, None, {})
        self._title = className if className != "Tk" else "tk"
        self._protocols: dict = {}
        self._attrs: dict = {}
        self._withdrawn = False
        self._resizable = (True, True)
        self._geom = None
        self._menu = None
        self._quit_requested = False
        self._build_window()
        if _default_root is None or _default_root._destroyed:
            _default_root = self
        _windows.append(self)
        self._apply(self._opts)

    def _build_window(self):
        self.el = _el("div", "tk-window", _host())
        bar = _el("div", "tk-titlebar", self.el)
        self._title_el = _el("span", "tk-title", bar)
        self._title_el.textContent = self._title
        close = _el("button", "tk-close", bar)
        close.textContent = "✕"
        close.title = "Fenster schließen"
        _listen(self, close, "click", lambda e: self._on_close())
        self._menubar = _el("div", "tk-menubar", self.el)
        self._body = _el("div", "tk-body tk-container", self.el)
        js.px.tkWindowOpened()

    def _inner(self):
        return self._body

    def _event_el(self):
        return self._body

    def _set_bg(self, value):
        _style(self._body, background_color=_color(value))

    def _apply_size(self):
        pass

    def _on_close(self):
        handler = self._protocols.get("WM_DELETE_WINDOW")
        if handler:
            _px.call_safely(handler)
        else:
            self.destroy()

    def configure(self, cnf=None, **kw):
        opts = {**(cnf or {}), **kw}
        menu = opts.pop("menu", None)
        if menu is not None:
            self._menu = menu
            menu._render_menubar(self._menubar)
        if opts or (cnf is None and not kw):
            return super().configure(**opts) if opts else super().configure()
        return None

    config = configure

    def destroy(self):
        if self._destroyed:
            return
        Misc.destroy(self)
        if self in _windows:
            _windows.remove(self)
        js.px.tkWindowClosed(len([w for w in _windows if isinstance(w, Tk) and not isinstance(w, Toplevel)]))

    def report_callback_exception(self, exc, val, tb):
        import traceback

        print("Exception in Tkinter callback", file=sys.stderr)
        traceback.print_exception(exc, val, tb)

    def readprofile(self, *a):
        pass

    def loadtk(self):
        pass


class Toplevel(Tk):
    _tk_class = "Toplevel"

    def __init__(self, master=None, cnf=None, **kw):
        global _default_root
        if master is None:
            master = _get_default_root()
        Misc._setup(self, master, cnf, kw)
        self._title = "tk"
        self._protocols = {}
        self._attrs = {}
        self._withdrawn = False
        self._resizable = (True, True)
        self._geom = None
        self._menu = None
        self._quit_requested = False
        self._build_window()
        self.el.classList.add("tk-toplevel")
        _windows.append(self)
        opts = {**self._defaults, **(cnf or {}), **kw}
        self.configure(**opts)

    def destroy(self):
        if self._destroyed:
            return
        Misc.destroy(self)
        if self in _windows:
            _windows.remove(self)


def _get_default_root(what=None):
    global _default_root
    if _default_root is None or _default_root._destroyed:
        _default_root = Tk()
    return _default_root


def NoDefaultRoot():
    pass


def Tcl(screenName=None, baseName=None, className="Tk", useTk=False):
    return Tk()


# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------


class Widget(Misc):
    _tag = "div"
    _css = "tk-widget"

    def __init__(self, master=None, cnf=None, **kw):
        if master is None:
            master = _get_default_root()
        self._setup(master, cnf, kw)
        self.el = self._create()
        opts = {**self._defaults, **(cnf or {}), **kw}
        norm = {}
        for k, v in opts.items():
            norm[self._norm(k)] = v
        self._opts = norm
        self._apply(norm)
        self._after_init()

    def _create(self):
        return _el(self._tag, self._css)

    def _after_init(self):
        pass

    def _apply_size(self):
        w, h = self._opts.get("width"), self._opts.get("height")
        has_slaves = bool(self._pack_slaves or self._grid_slaves)
        fixed = not self._propagate or not has_slaves
        if w not in (None, "", 0) and fixed:
            _style(self.el, width=f"{_px_len(w):g}px", flex_shrink="0")
        elif w not in (None, "", 0) and has_slaves:
            _style(self.el, min_width="0")
            self.el.style.removeProperty("width")
        if h not in (None, "", 0) and fixed:
            _style(self.el, height=f"{_px_len(h):g}px", flex_shrink="0")
        elif h not in (None, "", 0) and has_slaves:
            self.el.style.removeProperty("height")
        if not self._propagate:
            _style(self.el, overflow="hidden")

    # Variablen an Widgets binden
    def _bind_var(self, var, on_change):
        if self._var_watch:
            old_var, old_fn = self._var_watch
            old_var._unwatch(old_fn)
            self._var_watch = None
        if isinstance(var, Variable):
            var._watch(on_change)
            self._var_watch = (var, on_change)
            on_change(var)

    def _invoke_command(self, *args):
        cmd = self._opts.get("command")
        if callable(cmd) and str(self._opts.get("state", "normal")) != "disabled":
            return _px.call_safely(cmd, *args)
        return None


class Frame(Widget):
    _tk_class = "Frame"
    _css = "tk-frame tk-container"
    _is_container = True
    _defaults = {"background": "#f0f0f0", "borderwidth": 0, "relief": "flat"}

    def _apply_option(self, key, value):
        if key == "class_":
            self._tk_class = str(value)


class LabelFrame(Frame):
    _tk_class = "Labelframe"
    _css = "tk-labelframe"
    _defaults = {"background": "#f0f0f0", "borderwidth": 2, "relief": "groove", "text": "", "padx": 0, "pady": 0}

    def _create(self):
        el = _el("fieldset", self._css)
        self._legend = _el("legend", "", el)
        self._content = _el("div", "tk-container tk-lf-body", el)
        return el

    def _inner(self):
        return self._content

    def _apply_border(self):
        bw = _px_len(self._opts.get("borderwidth", 2))
        _style(self.el, border=f"{max(1, bw / 2):g}px solid #c8c8c8" if bw else "none")

    def _apply_padding(self):
        px_, py_ = _pad(self._opts.get("padx", 0)), _pad(self._opts.get("pady", 0))
        _style(self._content, padding=f"{py_[0]:g}px {px_[1]:g}px {py_[1]:g}px {px_[0]:g}px")

    def _apply_option(self, key, value):
        if key in ("text", "labelanchor"):
            self._legend.textContent = str(self._opts.get("text", ""))
            self._legend.style.display = "" if self._opts.get("text") else "none"
            anchor = _anc(self._opts.get("labelanchor", "nw"))
            _style(self._legend, margin_left="auto" if "e" in anchor else "", margin_right="auto" if "w" not in anchor and "e" not in anchor else "")


Labelframe = LabelFrame


class PanedWindow(Frame):
    _tk_class = "Panedwindow"
    _css = "tk-paned tk-container"
    _defaults = {"background": "#f0f0f0", "orient": "horizontal"}

    def add(self, child, **kw):
        child.pack(side="left" if str(self._opts.get("orient", "horizontal")) == "horizontal" else "top",
                   fill="both", expand=True)

    def forget(self, child):
        child.pack_forget()

    remove = forget

    def panes(self):
        return list(self._pack_slaves)

    def paneconfigure(self, *a, **k):
        pass

    def sash_place(self, *a):
        pass


class _TextWidget(Widget):
    """Gemeinsames für Label und Button: Text, Bild, Ausrichtung."""

    _image_el = None

    def _create(self):
        el = _el(self._tag, self._css)
        self._img = _el("img", "tk-img", el)
        self._img.style.display = "none"
        self._txt = _el("span", "tk-text", el)
        return el

    def _after_init(self):
        self._apply_option("text", self._opts.get("text", ""))
        self._apply_layout()

    def _apply_option(self, key, value):
        if key == "text":
            if not self._opts.get("textvariable"):
                self._txt.textContent = "" if value is None else str(value)
        elif key == "textvariable":
            def on_change(var):
                self._txt.textContent = var.get() if not isinstance(var, (IntVar, DoubleVar)) else str(var._value)
            self._bind_var(value, on_change)
        elif key == "image":
            if value:
                src = getattr(value, "_src", None)
                if src:
                    self._img.src = src
                    self._img.style.display = ""
                    w, h = getattr(value, "_w", 0), getattr(value, "_h", 0)
                    if w:
                        self._img.width = int(w)
                    if h:
                        self._img.height = int(h)
                self._image_ref = value
            else:
                self._img.style.display = "none"
            self._apply_layout()
        elif key in ("anchor", "justify", "compound", "wraplength"):
            self._apply_layout()
        elif key == "command":
            pass
        elif key == "underline":
            pass

    def _apply_layout(self):
        anchor = _anc(self._opts.get("anchor", "center"))
        h = "flex-start" if "w" in anchor else "flex-end" if "e" in anchor else "center"
        v = "flex-start" if "n" in anchor else "flex-end" if "s" in anchor else "center"
        justify = str(self._opts.get("justify", "center"))
        compound = str(self._opts.get("compound", "none"))
        has_img = bool(self._opts.get("image"))
        has_text = bool(self._txt.textContent) or bool(self._opts.get("textvariable"))
        if has_img and compound in ("none", "") and has_text:
            self._txt.style.display = "none"
        else:
            self._txt.style.display = ""
        direction = {"top": "column", "bottom": "column-reverse", "left": "row", "right": "row-reverse"}.get(compound, "row")
        _style(self.el, justify_content=h if "row" in direction else v, align_items=v if "row" in direction else h,
               flex_direction=direction, text_align=justify)
        wrap = _px_len(self._opts.get("wraplength", 0))
        if wrap:
            _style(self._txt, max_width=f"{wrap:g}px", white_space="pre-wrap")
        else:
            _style(self._txt, max_width="none", white_space="pre")

    def _apply_size(self):
        w, h = self._opts.get("width"), self._opts.get("height")
        has_img = bool(self._opts.get("image"))
        unit = "px" if has_img else None
        if w not in (None, "", 0):
            if unit:
                _style(self.el, width=f"{_px_len(w):g}px")
            else:
                _style(self.el, width=f"calc({int(float(w))}ch + {self._extra_w()}px)")
        else:
            self.el.style.removeProperty("width")
        if h not in (None, "", 0):
            if unit:
                _style(self.el, height=f"{_px_len(h):g}px")
            else:
                _style(self.el, height=f"calc({int(float(h))} * 1.3em + {self._extra_h()}px)")
        else:
            self.el.style.removeProperty("height")

    def _extra_w(self):
        return 2 * _px_len(self._opts.get("borderwidth", 0)) + sum(_pad(self._opts.get("padx", 0)))

    def _extra_h(self):
        return 2 * _px_len(self._opts.get("borderwidth", 0)) + sum(_pad(self._opts.get("pady", 0)))


class Label(_TextWidget):
    _tk_class = "Label"
    _css = "tk-label"
    _defaults = {"background": "#f0f0f0", "foreground": "#000000", "borderwidth": 0, "relief": "flat",
                 "padx": 1, "pady": 1, "anchor": "center", "justify": "center", "text": ""}


class Message(Label):
    _tk_class = "Message"
    _defaults = {**Label._defaults, "width": 0, "aspect": 150, "justify": "left"}

    def _apply_size(self):
        w = _px_len(self._opts.get("width", 0))
        _style(self._txt, white_space="pre-wrap", max_width=f"{w:g}px" if w else "28em")


class Button(_TextWidget):
    _tk_class = "Button"
    _tag = "button"
    _css = "tk-button"
    _defaults = {"background": "#e1e1e1", "foreground": "#000000", "borderwidth": 1, "relief": "raised",
                 "padx": 8, "pady": 2, "anchor": "center", "justify": "center", "text": "", "state": "normal"}

    def _create(self):
        el = super()._create()
        el.type = "button"
        _listen(self, el, "click", lambda e: self._invoke_command())
        return el

    def _apply_border(self):
        bw = _px_len(self._opts.get("borderwidth", 1))
        relief = str(self._opts.get("relief", "raised"))
        if relief == "flat" or bw == 0:
            _style(self.el, border="0")
        elif relief in ("raised", "solid"):
            _style(self.el, border=f"{max(1, bw / 2):g}px solid #adadad")
        else:
            super()._apply_border()

    def _apply_state(self, state):
        self.el.disabled = state == "disabled"

    def invoke(self):
        return self._invoke_command()

    def flash(self):
        pass


class Checkbutton(Widget):
    _tk_class = "Checkbutton"
    _tag = "label"
    _css = "tk-check"
    _defaults = {"background": "#f0f0f0", "foreground": "#000000", "onvalue": 1, "offvalue": 0, "text": "",
                 "anchor": "center", "padx": 1, "pady": 1, "state": "normal"}
    _input_type = "checkbox"

    def _create(self):
        el = _el(self._tag, self._css)
        self._box = _el("input", "", el)
        self._box.type = self._input_type
        self._txt = _el("span", "tk-text", el)
        _listen(self, self._box, "change", lambda e: self._on_toggle())
        return el

    def _after_init(self):
        if not isinstance(self._opts.get("variable"), Variable):
            self._opts["variable"] = self._own_var()
            self._apply_option("variable", self._opts["variable"])

    def _own_var(self):
        return IntVar(value=self._opts.get("offvalue", 0)) if isinstance(self._opts.get("onvalue", 1), int) \
            else StringVar(value=self._opts.get("offvalue", ""))

    def _on_toggle(self):
        var = self._opts.get("variable")
        if isinstance(var, Variable):
            var.set(self._opts.get("onvalue", 1) if self._box.checked else self._opts.get("offvalue", 0))
        self._invoke_command()

    def _sync(self, var):
        self._box.checked = str(var._value) == str(self._opts.get("onvalue", 1)) or \
            (isinstance(var, BooleanVar) and var.get() and self._opts.get("onvalue", 1) in (1, True, "1"))

    def _apply_option(self, key, value):
        if key == "text":
            self._txt.textContent = str(value)
        elif key == "textvariable":
            self._bind_text_var(value)
        elif key == "variable":
            self._bind_var(value, self._sync)
        elif key in ("onvalue", "offvalue") and isinstance(self._opts.get("variable"), Variable):
            self._sync(self._opts["variable"])
        elif key == "selectcolor":
            _style(self._box, accent_color=_color(value))

    def _bind_text_var(self, var):
        if isinstance(var, Variable):
            var._watch(lambda v: setattr(self._txt, "textContent", str(v.get())))
            self._txt.textContent = str(var.get())

    def _apply_state(self, state):
        self._box.disabled = state == "disabled"
        self.el.classList.toggle("tk-disabled", state == "disabled")

    def select(self):
        self._box.checked = True
        self._on_toggle_silent()

    def deselect(self):
        self._box.checked = False
        self._on_toggle_silent()

    def _on_toggle_silent(self):
        var = self._opts.get("variable")
        if isinstance(var, Variable):
            var.set(self._opts.get("onvalue", 1) if self._box.checked else self._opts.get("offvalue", 0))

    def toggle(self):
        self._box.checked = not self._box.checked
        self._on_toggle_silent()

    def invoke(self):
        self.toggle()
        return self._invoke_command()

    def flash(self):
        pass


_radio_default = None


class Radiobutton(Checkbutton):
    _tk_class = "Radiobutton"
    _input_type = "radio"
    _defaults = {"background": "#f0f0f0", "foreground": "#000000", "value": "", "text": "", "padx": 1,
                 "pady": 1, "state": "normal"}

    def _after_init(self):
        global _radio_default
        if not isinstance(self._opts.get("variable"), Variable):
            if _radio_default is None:
                _radio_default = StringVar(value="")
            self._opts["variable"] = _radio_default
            self._apply_option("variable", _radio_default)

    def _apply_option(self, key, value):
        if key == "variable":
            self._box.name = f"tkradio-{value._name}" if isinstance(value, Variable) else "tkradio"
            self._bind_var(value, self._sync)
        elif key == "value" and isinstance(self._opts.get("variable"), Variable):
            self._sync(self._opts["variable"])
        else:
            super()._apply_option(key, value)

    def _sync(self, var):
        self._box.checked = str(var._value) == str(self._opts.get("value", ""))

    def _on_toggle(self):
        var = self._opts.get("variable")
        if isinstance(var, Variable) and self._box.checked:
            var.set(self._opts.get("value", ""))
        self._invoke_command()

    def select(self):
        var = self._opts.get("variable")
        if isinstance(var, Variable):
            var.set(self._opts.get("value", ""))

    def deselect(self):
        self._box.checked = False

    def invoke(self):
        self.select()
        return self._invoke_command()


class Entry(Widget):
    _tk_class = "Entry"
    _tag = "input"
    _css = "tk-entry"
    _defaults = {"background": "#ffffff", "foreground": "#000000", "width": 20, "state": "normal",
                 "justify": "left", "show": "", "borderwidth": 1}

    def _create(self):
        el = _el("input", self._css)
        el.type = "text"
        el.spellcheck = False
        el.setAttribute("autocomplete", "off")
        self._last_value = ""
        _listen(self, el, "input", lambda e: self._on_input())
        return el

    def _key_el(self):
        return self.el

    def _on_input(self):
        new = str(self.el.value)
        if not self._validate(new, "key"):
            pos = max(0, int(self.el.selectionStart or 0) - (len(new) - len(self._last_value)))
            self.el.value = self._last_value
            self.el.setSelectionRange(pos, pos)
            return
        self._last_value = new
        var = self._opts.get("textvariable")
        if isinstance(var, Variable):
            self._updating = True
            try:
                var.set(new)
            finally:
                self._updating = False

    def _validate(self, new, reason):
        mode = str(self._opts.get("validate", "none"))
        cmd = self._opts.get("validatecommand")
        if mode in ("none", "") or not cmd or mode not in ("key", "all"):
            return True
        func, args = (cmd[0], cmd[1:]) if isinstance(cmd, (tuple, list)) else (cmd, ())
        func = getattr(func, "func", func)
        old = self._last_value
        subst = {"%P": new, "%s": old, "%S": new[len(old):] if len(new) > len(old) else old[len(new):],
                 "%d": "1" if len(new) > len(old) else "0" if len(new) < len(old) else "-1",
                 "%i": str(self.el.selectionStart or 0), "%v": mode, "%V": reason, "%W": str(self)}
        try:
            ok = func(*[subst.get(a, a) for a in args])
        except Exception:
            ok = True
        if not ok:
            inv = self._opts.get("invalidcommand")
            if inv:
                f = inv[0] if isinstance(inv, (tuple, list)) else inv
                _px.call_safely(getattr(f, "func", f))
        return ok not in (False, 0, "0")

    def _apply_option(self, key, value):
        if key == "textvariable":
            def on_change(var):
                if getattr(self, "_updating", False):
                    return
                text = str(var._value)
                if self.el.value != text:
                    self.el.value = text
                self._last_value = text
            self._bind_var(value, on_change)
        elif key == "show":
            self.el.type = "password" if value else "text"
        elif key == "justify":
            _style(self.el, text_align=str(value))
        elif key == "insertbackground":
            _style(self.el, caret_color=_color(value))
        elif key in ("selectbackground", "selectforeground"):
            pass
        elif key == "readonlybackground":
            _style(self.el, **{"--tk-ro-bg": _color(value)})
        elif key == "disabledbackground":
            pass

    def _apply_state(self, state):
        self.el.disabled = state == "disabled"
        self.el.readOnly = state == "readonly"

    def _apply_size(self):
        w = self._opts.get("width")
        if w:
            _style(self.el, width=f"calc({int(float(w))}ch + 8px)")

    def _apply_border(self):
        bw = _px_len(self._opts.get("borderwidth", 1))
        relief = str(self._opts.get("relief", "sunken"))
        _style(self.el, border="0" if (relief == "flat" or not bw) else "1px solid #7a7a7a")

    def _idx(self, index):
        value = str(self.el.value)
        if index in (END, "end"):
            return len(value)
        if index in ("insert", INSERT):
            return int(self.el.selectionStart or 0)
        if index in ("sel.first",):
            return int(self.el.selectionStart or 0)
        if index in ("sel.last",):
            return int(self.el.selectionEnd or 0)
        if index == "anchor":
            return int(self.el.selectionStart or 0)
        try:
            return max(0, min(len(value), int(index)))
        except (TypeError, ValueError):
            return len(value)

    def get(self):
        return str(self.el.value)

    def insert(self, index, string):
        value = str(self.el.value)
        i = self._idx(index)
        self.el.value = value[:i] + str(string) + value[i:]
        self._on_input_programmatic()

    def delete(self, first, last=None):
        value = str(self.el.value)
        a = self._idx(first)
        b = a + 1 if last is None else self._idx(last)
        self.el.value = value[:a] + value[b:]
        self._on_input_programmatic()

    def _on_input_programmatic(self):
        self._last_value = str(self.el.value)
        var = self._opts.get("textvariable")
        if isinstance(var, Variable):
            self._updating = True
            try:
                var.set(self._last_value)
            finally:
                self._updating = False

    def icursor(self, index):
        i = self._idx(index)
        self.el.setSelectionRange(i, i)

    def index(self, index):
        return self._idx(index)

    def select_range(self, start, end):
        self.el.setSelectionRange(self._idx(start), self._idx(end))

    selection_range = select_range

    def select_clear(self):
        i = self._idx("insert")
        self.el.setSelectionRange(i, i)

    selection_clear = select_clear

    def selection_present(self):
        return self.el.selectionStart != self.el.selectionEnd

    select_present = selection_present

    def select_from(self, index):
        pass

    def select_to(self, index):
        pass

    def select_adjust(self, index):
        pass

    def xview(self, *args):
        return 0.0, 1.0

    xview_moveto = xview_scroll = xview

    def scan_mark(self, x):
        pass

    def scan_dragto(self, x):
        pass


class Spinbox(Entry):
    _tk_class = "Spinbox"
    _css = "tk-spinbox"
    _defaults = {"background": "#ffffff", "foreground": "#000000", "width": 20, "from_": 0.0, "to": 0.0,
                 "increment": 1.0, "state": "normal", "justify": "left", "borderwidth": 1}

    def _create(self):
        wrap = _el("span", "tk-spin")
        self._input = _el("input", "tk-entry", wrap)
        self._input.type = "text"
        buttons = _el("span", "tk-spin-buttons", wrap)
        up, down = _el("button", "", buttons), _el("button", "", buttons)
        up.textContent, down.textContent = "▲", "▼"
        up.type = down.type = "button"
        up.tabIndex = down.tabIndex = -1
        self._last_value = ""
        _listen(self, up, "click", lambda e: self._step(1))
        _listen(self, down, "click", lambda e: self._step(-1))
        _listen(self, self._input, "input", lambda e: self._on_input())
        _listen(self, self._input, "keydown", lambda e: self._arrow(e))
        return wrap

    def _arrow(self, e):
        if e.key == "ArrowUp":
            e.preventDefault()
            self._step(1)
        elif e.key == "ArrowDown":
            e.preventDefault()
            self._step(-1)

    def _after_init(self):
        if not self.get():
            values = self._values()
            first = values[0] if values else self._fmt(float(self._opts.get("from_", 0) or 0))
            self._set_text(first)

    @property
    def _field(self):
        return self._input

    def _key_el(self):
        return self._input

    def _values(self):
        v = self._opts.get("values")
        if not v:
            return []
        return list(_split_tcl(v)) if isinstance(v, str) else [str(x) for x in v]

    def _fmt(self, num):
        inc = float(self._opts.get("increment", 1) or 1)
        fmt = self._opts.get("format")
        if fmt:
            try:
                return str(fmt) % num
            except Exception:
                pass
        if float(num).is_integer() and float(inc).is_integer() and float(self._opts.get("from_", 0) or 0).is_integer():
            return str(int(num))
        return f"{num:g}"

    def _step(self, direction):
        if str(self._opts.get("state", "normal")) == "disabled":
            return
        values = self._values()
        cur = self.get()
        if values:
            i = values.index(cur) if cur in values else -1
            i = i + direction
            if self._opts.get("wrap"):
                i %= len(values)
            i = max(0, min(len(values) - 1, i))
            self._set_text(values[i])
        else:
            lo, hi = float(self._opts.get("from_", 0) or 0), float(self._opts.get("to", 0) or 0)
            inc = float(self._opts.get("increment", 1) or 1)
            try:
                num = float(cur)
            except ValueError:
                num = lo
            num += inc * direction
            if hi > lo:
                if self._opts.get("wrap"):
                    num = lo if num > hi else hi if num < lo else num
                num = max(lo, min(hi, num))
            self._set_text(self._fmt(num))
        self._invoke_command()

    def _set_text(self, text):
        self._input.value = str(text)
        self._on_input_programmatic()

    # Entry-Methoden auf das innere Feld umlenken
    def get(self):
        return str(self._input.value)

    def set(self, value):
        self._set_text(value)

    def insert(self, index, string):
        value = self.get()
        i = len(value) if index in (END, "end") else int(index) if str(index).isdigit() else len(value)
        self._set_text(value[:i] + str(string) + value[i:])

    def delete(self, first, last=None):
        value = self.get()
        a = 0 if first in (0, "0") else len(value) if first in (END, "end") else int(first)
        b = a + 1 if last is None else len(value) if last in (END, "end") else int(last)
        self._set_text(value[:a] + value[b:])

    def _on_input(self):
        self._last_value = self.get()
        var = self._opts.get("textvariable")
        if isinstance(var, Variable):
            self._updating = True
            try:
                var.set(self._last_value)
            finally:
                self._updating = False

    def _on_input_programmatic(self):
        self._on_input()

    def _apply_option(self, key, value):
        if key == "textvariable":
            def on_change(var):
                if not getattr(self, "_updating", False):
                    self._input.value = str(var._value)
            self._bind_var(value, on_change)
        elif key == "values" and value:
            if self.get() not in self._values():
                self._set_text(self._values()[0])
        elif key == "justify":
            _style(self._input, text_align=str(value))

    def _apply_state(self, state):
        self._input.disabled = state == "disabled"
        self._input.readOnly = state == "readonly"

    def _apply_size(self):
        w = self._opts.get("width")
        if w:
            _style(self._input, width=f"calc({int(float(w))}ch + 4px)")

    def _apply_border(self):
        pass

    def _set_bg(self, value):
        _style(self._input, background_color=_color(value))

    def invoke(self, element):
        self._step(1 if element == "buttonup" else -1)


class Text(Widget):
    _tk_class = "Text"
    _tag = "textarea"
    _css = "tk-text-widget"
    _defaults = {"background": "#ffffff", "foreground": "#000000", "width": 80, "height": 24, "state": "normal",
                 "wrap": "char", "borderwidth": 1, "padx": 1, "pady": 1}

    def _create(self):
        el = _el("textarea", self._css)
        el.spellcheck = False
        self._marks = {}
        self._tags = {}
        self._modified = False
        _listen(self, el, "input", lambda e: self._on_change())
        return el

    def _on_change(self):
        if not self._modified:
            self._modified = True
            self._fire_virtual("<<Modified>>")

    def _key_el(self):
        return self.el

    def _apply_option(self, key, value):
        if key == "wrap":
            _style(self.el, white_space="pre" if str(value) == "none" else "pre-wrap",
                   overflow_wrap="normal" if str(value) == "word" else "anywhere")
        elif key == "insertbackground":
            _style(self.el, caret_color=_color(value))
        elif key == "spacing1":
            pass

    def _apply_state(self, state):
        self.el.readOnly = state == "disabled"
        self.el.classList.toggle("tk-disabled-text", state == "disabled")

    def _apply_size(self):
        w, h = self._opts.get("width"), self._opts.get("height")
        if w:
            _style(self.el, width=f"calc({int(float(w))}ch + 8px)")
        if h:
            _style(self.el, height=f"calc({int(float(h))} * 1.3em + 8px)")

    # -- Indizes ("1.0", "end", "insert", "end-1c", "1.0 lineend", ...) --

    def _lines(self):
        return str(self.el.value).split("\n")

    def _offset(self, line, col):
        lines = self._lines()
        line = max(1, min(line, len(lines)))
        return sum(len(l) + 1 for l in lines[: line - 1]) + max(0, min(col, len(lines[line - 1])))

    def _linecol(self, offset):
        text = str(self.el.value)
        offset = max(0, min(offset, len(text)))
        before = text[:offset]
        return before.count("\n") + 1, len(before) - (before.rfind("\n") + 1)

    def _parse_index(self, index):
        """Gibt einen Offset zurück; len(text)+1 steht für 'end' (nach dem letzten Zeilenumbruch)."""
        text = str(self.el.value)
        s = str(index).strip()
        m = re.match(r"^(\d+)\.(\d+|end)|^(end|insert|current|anchor|sel\.first|sel\.last)|^@(\d+),(\d+)|^([\w.]+)", s)
        if not m:
            return len(text)
        rest = s[m.end():]
        if m.group(1):
            line = int(m.group(1))
            lines = self._lines()
            if line > len(lines):
                off = len(text) + 1
            else:
                col = len(lines[line - 1]) if m.group(2) == "end" else int(m.group(2))
                off = self._offset(line, col)
        elif m.group(3):
            name = m.group(3)
            if name == "end":
                off = len(text) + 1
            elif name in ("insert", "current", "anchor"):
                off = int(self.el.selectionStart or 0)
            elif name == "sel.first":
                off = int(self.el.selectionStart or 0)
            else:
                off = int(self.el.selectionEnd or 0)
        elif m.group(4):
            off = len(text)
        else:
            mark = m.group(6)
            off = self._marks.get(mark, len(text))
        for mod in re.findall(r"\s*([+-])\s*(\d+)\s*(c|chars?|l|lines?|i|indices?)|\s*(linestart|lineend|wordstart|wordend)", rest):
            sign, num, unit, word = mod
            if word:
                line, col = self._linecol(min(off, len(text)))
                if word == "linestart":
                    off = self._offset(line, 0)
                elif word == "lineend":
                    off = self._offset(line, len(self._lines()[line - 1]))
                elif word == "wordstart":
                    while off > 0 and re.match(r"\w", text[off - 1]):
                        off -= 1
                else:
                    while off < len(text) and re.match(r"\w", text[off]):
                        off += 1
            else:
                n = int(num) * (1 if sign == "+" else -1)
                if unit.startswith("l"):
                    line, col = self._linecol(min(off, len(text)))
                    off = self._offset(line + n, col)
                else:
                    off = off + n
        return max(0, min(off, len(text) + 1))

    def index(self, index):
        off = self._parse_index(index)
        text = str(self.el.value)
        if off > len(text):
            return f"{len(self._lines()) + 1}.0"
        line, col = self._linecol(off)
        return f"{line}.{col}"

    def get(self, index1, index2=None):
        text = str(self.el.value) + "\n"
        a = min(self._parse_index(index1), len(text))
        if index2 is None:
            return text[a:a + 1]
        b = min(self._parse_index(index2), len(text))
        return text[a:b] if b > a else ""

    def insert(self, index, chars, *args):
        if str(self._opts.get("state", "normal")) == "disabled":
            return
        text = str(self.el.value)
        a = min(self._parse_index(index), len(text))
        content = str(chars)
        for extra in args[1::2]:
            content += str(extra)
        self.el.value = text[:a] + content + text[a:]
        self._on_change()

    def delete(self, index1, index2=None):
        if str(self._opts.get("state", "normal")) == "disabled":
            return
        text = str(self.el.value)
        a = min(self._parse_index(index1), len(text))
        b = a + 1 if index2 is None else min(self._parse_index(index2), len(text))
        if b > a:
            self.el.value = text[:a] + text[b:]
            self._on_change()

    def replace(self, index1, index2, chars, *args):
        self.delete(index1, index2)
        self.insert(index1, chars, *args)

    def see(self, index):
        if str(index) in ("end", END) or self._parse_index(index) >= len(str(self.el.value)):
            self.el.scrollTop = self.el.scrollHeight
        else:
            line, _ = self._linecol(self._parse_index(index))
            self.el.scrollTop = max(0, (line - 3) * float(js.parseFloat(js.getComputedStyle(self.el).lineHeight) or 18))

    def yview(self, *args):
        if args and args[0] in ("moveto",) and float(args[1]) >= 1:
            self.el.scrollTop = self.el.scrollHeight
        elif args and args[0] == "end":
            self.el.scrollTop = self.el.scrollHeight
        return 0.0, 1.0

    def yview_moveto(self, fraction):
        self.el.scrollTop = float(fraction) * self.el.scrollHeight

    def yview_scroll(self, number, what):
        self.el.scrollTop += int(number) * 20

    xview = xview_moveto = xview_scroll = lambda self, *a: (0.0, 1.0)

    def mark_set(self, name, index):
        off = min(self._parse_index(index), len(str(self.el.value)))
        if name == "insert":
            self.el.setSelectionRange(off, off)
        else:
            self._marks[name] = off

    def mark_unset(self, *names):
        for n in names:
            self._marks.pop(n, None)

    def mark_names(self):
        return ("insert", "current", *self._marks)

    def mark_gravity(self, *a):
        return "right"

    def tag_add(self, tag, *indices):
        self._tags.setdefault(tag, {})

    def tag_remove(self, tag, *a):
        pass

    def tag_delete(self, *tags):
        for t in tags:
            self._tags.pop(t, None)

    def tag_configure(self, tag, cnf=None, **kw):
        self._tags.setdefault(tag, {}).update({**(cnf or {}), **kw})

    tag_config = tag_configure

    def tag_names(self, index=None):
        return tuple(self._tags)

    def tag_ranges(self, tag):
        if tag == "sel" and self.el.selectionStart != self.el.selectionEnd:
            return (self.index(f"1.0+{int(self.el.selectionStart)}c"), self.index(f"1.0+{int(self.el.selectionEnd)}c"))
        return ()

    def tag_bind(self, *a, **k):
        pass

    def tag_raise(self, *a):
        pass

    def tag_lower(self, *a):
        pass

    def tag_nextrange(self, *a):
        return ()

    def tag_cget(self, tag, option):
        return self._tags.get(tag, {}).get(option, "")

    def search(self, pattern, index, stopindex=None, forwards=None, backwards=None, exact=None, regexp=None,
               nocase=None, count=None, elide=None):
        text = str(self.el.value)
        start = min(self._parse_index(index), len(text))
        flags = re.I if nocase else 0
        pat = pattern if regexp else re.escape(pattern)
        if backwards:
            matches = [m for m in re.finditer(pat, text[:start], flags)]
            m = matches[-1] if matches else None
        else:
            m = re.compile(pat, flags).search(text, start)
        if not m:
            return ""
        if count is not None and isinstance(count, Variable):
            count.set(m.end() - m.start())
        return self.index(f"1.0+{m.start()}c")

    def edit_modified(self, arg=None):
        if arg is None:
            return self._modified
        self._modified = bool(arg)

    def edit_undo(self):
        document.execCommand("undo")

    def edit_redo(self):
        document.execCommand("redo")

    def edit_reset(self):
        pass

    def edit_separator(self):
        pass

    def image_create(self, *a, **k):
        pass

    def window_create(self, *a, **k):
        pass

    def count(self, index1, index2, *options):
        return (abs(self._parse_index(index2) - self._parse_index(index1)),)

    def dlineinfo(self, index):
        return None

    def bbox(self, index):
        return None


class Listbox(Widget):
    _tk_class = "Listbox"
    _css = "tk-listbox"
    _defaults = {"background": "#ffffff", "foreground": "#000000", "width": 20, "height": 10,
                 "selectmode": "browse", "borderwidth": 1, "state": "normal"}

    def _create(self):
        el = _el("div", self._css)
        el.tabIndex = 0
        self._items: list[str] = []
        self._selected: set[int] = set()
        self._active = 0
        self._anchor = 0
        self._item_opts: dict[int, dict] = {}
        _listen(self, el, "mousedown", self._on_click)
        _listen(self, el, "keydown", self._on_key)
        return el

    def _key_el(self):
        return self.el

    def _render(self):
        self.el.replaceChildren()
        sel_bg = _color(self._opts.get("selectbackground", "")) or "#0078d7"
        sel_fg = _color(self._opts.get("selectforeground", "")) or "#ffffff"
        for i, text in enumerate(self._items):
            row = _el("div", "tk-lb-item", self.el)
            row.textContent = text if text else " "
            row.dataset.index = str(i)
            opts = self._item_opts.get(i, {})
            if i in self._selected:
                _style(row, background_color=sel_bg, color=sel_fg)
            else:
                if opts.get("background") or opts.get("bg"):
                    _style(row, background_color=_color(opts.get("background") or opts.get("bg")))
                if opts.get("foreground") or opts.get("fg"):
                    _style(row, color=_color(opts.get("foreground") or opts.get("fg")))

    def _sync_var(self):
        var = self._opts.get("listvariable")
        if isinstance(var, Variable):
            self._updating = True
            try:
                var.set(tuple(self._items))
            finally:
                self._updating = False

    def _on_click(self, e):
        if str(self._opts.get("state", "normal")) == "disabled":
            return
        target = e.target.closest(".tk-lb-item") if hasattr(e.target, "closest") else None
        if _null(target):
            return
        i = int(target.dataset.index)
        mode = str(self._opts.get("selectmode", "browse"))
        if mode == "multiple":
            self._selected ^= {i}
        elif mode == "extended" and (e.ctrlKey or e.metaKey):
            self._selected ^= {i}
            self._anchor = i
        elif mode == "extended" and e.shiftKey:
            a, b = sorted((self._anchor, i))
            self._selected = set(range(a, b + 1))
        else:
            self._selected = {i}
            self._anchor = i
        self._active = i
        self._render()
        self._fire_select()

    def _on_key(self, e):
        if e.key not in ("ArrowUp", "ArrowDown") or not self._items:
            return
        e.preventDefault()
        i = max(0, min(len(self._items) - 1, self._active + (1 if e.key == "ArrowDown" else -1)))
        self._active = i
        if str(self._opts.get("selectmode", "browse")) in ("browse", "single", "extended"):
            self._selected = {i}
            self._render()
            self._fire_select()
        self.see(i)

    def _fire_select(self):
        self._fire_virtual("<<ListboxSelect>>")

    def _apply_option(self, key, value):
        if key == "listvariable":
            def on_change(var):
                if getattr(self, "_updating", False):
                    return
                v = var._value
                items = list(_split_tcl(v)) if isinstance(v, str) else [str(x) for x in (v or ())]
                self._items = items
                self._selected = {i for i in self._selected if i < len(items)}
                self._render()
            self._bind_var(value, on_change)
        elif key in ("selectbackground", "selectforeground"):
            self._render()

    def _apply_size(self):
        w, h = self._opts.get("width"), self._opts.get("height")
        if w:
            _style(self.el, width=f"calc({int(float(w))}ch + 8px)")
        if h:
            _style(self.el, height=f"calc({int(float(h))} * 1.45em + 4px)")

    def _i(self, index):
        if index in (END, "end"):
            return len(self._items)
        if index == "active":
            return self._active
        if index == "anchor":
            return self._anchor
        if isinstance(index, str) and index.startswith("@"):
            return self.nearest(int(index[1:].split(",")[1]))
        return int(index)

    def insert(self, index, *elements):
        i = self._i(index)
        for k, e in enumerate(elements):
            self._items.insert(i + k, str(e))
        n = len(elements)
        self._selected = {s + n if s >= i else s for s in self._selected}
        self._render()
        self._sync_var()

    def delete(self, first, last=None):
        a = self._i(first)
        b = a if last is None else min(self._i(last), len(self._items) - 1)
        if a > b or a >= len(self._items):
            return
        del self._items[a:b + 1]
        n = b - a + 1
        self._selected = {s - n if s > b else s for s in self._selected if not a <= s <= b}
        self._item_opts = {}
        self._render()
        self._sync_var()

    def get(self, first, last=None):
        a = self._i(first)
        if last is None:
            return self._items[a] if 0 <= a < len(self._items) else ""
        b = self._i(last)
        return tuple(self._items[a:b + 1])

    def size(self):
        return len(self._items)

    def curselection(self):
        return tuple(sorted(self._selected))

    def selection_set(self, first, last=None):
        a = self._i(first)
        b = a if last is None else self._i(last)
        mode = str(self._opts.get("selectmode", "browse"))
        if mode in ("browse", "single"):
            self._selected = {a}
        else:
            self._selected |= set(range(a, min(b, len(self._items) - 1) + 1))
        self._render()

    select_set = selection_set

    def selection_clear(self, first=0, last=None):
        a = self._i(first)
        b = len(self._items) if last is None and first in (0, "0") else (a if last is None else self._i(last))
        self._selected = {s for s in self._selected if not a <= s <= b}
        self._render()

    select_clear = selection_clear

    def selection_includes(self, index):
        return self._i(index) in self._selected

    select_includes = selection_includes

    def selection_anchor(self, index):
        self._anchor = self._i(index)

    select_anchor = selection_anchor

    def activate(self, index):
        self._active = self._i(index)

    def index(self, index):
        return self._i(index)

    def see(self, index):
        i = self._i(index)
        rows = self.el.children
        if 0 <= i < rows.length:
            rows.item(i).scrollIntoView(js.Object.fromEntries([["block", "nearest"]]))

    def nearest(self, y):
        rows = self.el.children
        top = self.el.getBoundingClientRect().top
        for i in range(rows.length):
            r = rows.item(i).getBoundingClientRect()
            if r.bottom - top >= y:
                return i
        return max(0, rows.length - 1)

    def itemconfigure(self, index, cnf=None, **kw):
        self._item_opts.setdefault(self._i(index), {}).update({**(cnf or {}), **kw})
        self._render()

    itemconfig = itemconfigure

    def itemcget(self, index, option):
        return self._item_opts.get(self._i(index), {}).get(option, "")

    def yview(self, *args):
        return 0.0, 1.0

    xview = yview_moveto = yview_scroll = xview_moveto = xview_scroll = yview

    def bbox(self, index):
        return None


class Scrollbar(Widget):
    """Scrollen übernimmt der Browser; die Leiste selbst wird nicht gezeichnet."""

    _tk_class = "Scrollbar"
    _css = "tk-scrollbar"

    def _apply_size(self):
        pass

    def set(self, first, last):
        pass

    def get(self):
        return 0.0, 1.0

    def activate(self, index=None):
        pass

    def delta(self, dx, dy):
        return 0.0

    def fraction(self, x, y):
        return 0.0

    def identify(self, x, y):
        return ""


class Scale(Widget):
    _tk_class = "Scale"
    _css = "tk-scale"
    _defaults = {"background": "#f0f0f0", "foreground": "#000000", "from_": 0.0, "to": 100.0, "orient": "vertical",
                 "resolution": 1.0, "showvalue": True, "length": 100, "label": "", "state": "normal"}

    def _create(self):
        el = _el("div", self._css)
        self._label = _el("div", "tk-scale-label", el)
        row = _el("div", "tk-scale-row", el)
        self._input = _el("input", "", row)
        self._input.type = "range"
        self._value_el = _el("span", "tk-scale-value", row)
        _listen(self, self._input, "input", lambda e: self._on_input())
        return el

    def _key_el(self):
        return self._input

    def _after_init(self):
        self._update_range()
        var = self._opts.get("variable")
        if not isinstance(var, Variable):
            self._set_value(float(self._opts.get("from_", 0) or 0), fire=False)

    def _update_range(self):
        lo, hi = float(self._opts.get("from_", 0) or 0), float(self._opts.get("to", 100) or 0)
        self._input.min = str(min(lo, hi))
        self._input.max = str(max(lo, hi))
        res = float(self._opts.get("resolution", 1) or 0)
        self._input.step = str(res) if res > 0 else "any"
        vertical = str(self._opts.get("orient", "vertical")) == "vertical"
        self.el.classList.toggle("tk-vertical", vertical)
        length = _px_len(self._opts.get("length", 100))
        _style(self._input, width=f"{length:g}px" if not vertical else "", height=f"{length:g}px" if vertical else "",
               direction="rtl" if (vertical and lo < hi) else "")
        self._value_el.style.display = "" if self._opts.get("showvalue", True) else "none"

    def _fmt(self, v):
        res = float(self._opts.get("resolution", 1) or 0)
        if res >= 1 or res == 0 and float(v).is_integer():
            return str(int(round(v)))
        digits = max(0, -int(math.floor(math.log10(res)))) if res > 0 else 2
        return f"{v:.{digits}f}"

    def _on_input(self):
        v = float(self._input.value)
        self._value_el.textContent = self._fmt(v)
        var = self._opts.get("variable")
        if isinstance(var, Variable):
            self._updating = True
            try:
                var.set(v if isinstance(var, DoubleVar) else int(round(v)) if isinstance(var, IntVar) else self._fmt(v))
            finally:
                self._updating = False
        cmd = self._opts.get("command")
        if callable(cmd):
            _px.call_safely(cmd, self._fmt(v))

    def _set_value(self, v, fire=False):
        self._input.value = str(v)
        self._value_el.textContent = self._fmt(float(self._input.value))
        if fire:
            self._on_input()

    def _apply_option(self, key, value):
        if key in ("from_", "to", "resolution", "orient", "length", "showvalue"):
            if hasattr(self, "_input"):
                self._update_range()
        elif key == "label":
            self._label.textContent = str(value)
            self._label.style.display = "" if value else "none"
        elif key == "variable":
            def on_change(var):
                if not getattr(self, "_updating", False):
                    try:
                        self._set_value(float(var._value))
                    except (TypeError, ValueError):
                        pass
            self._bind_var(value, on_change)
        elif key == "troughcolor":
            _style(self._input, accent_color=_color(value))
        elif key == "sliderlength":
            pass

    def _apply_state(self, state):
        self._input.disabled = state == "disabled"

    def _apply_size(self):
        pass

    def get(self):
        v = float(self._input.value)
        res = float(self._opts.get("resolution", 1) or 0)
        return int(round(v)) if res >= 1 and res.is_integer() else v

    def set(self, value):
        self._set_value(float(value), fire=True)

    def coords(self, value=None):
        return 0, 0

    def identify(self, x, y):
        return ""


class OptionMenu(Widget):
    _tk_class = "Menubutton"
    _css = "tk-optionmenu"

    def __init__(self, master, variable, value=None, *values, **kwargs):
        self._variable = variable
        self._command = kwargs.pop("command", None)
        self._values = [v for v in ((value,) + values if value is not None else values)]
        super().__init__(master, **kwargs)
        self._menu = _OptionMenuMenu(self)

    def _create(self):
        el = _el("select", self._css)
        _listen(self, el, "change", lambda e: self._on_change())
        return el

    def _key_el(self):
        return self.el

    def _after_init(self):
        self._render()
        self._bind_var(self._variable, self._sync)

    def _render(self):
        self.el.replaceChildren()
        for v in self._values:
            o = _el("option", "", self.el)
            o.value = o.textContent = str(v)
        if self._variable is not None:
            self._sync(self._variable)

    def _sync(self, var):
        if var is None:
            return
        val = str(var._value)
        if val not in [str(v) for v in self._values]:
            o = _el("option", "tk-placeholder", self.el)
            o.value = o.textContent = val
            o.hidden = True
        self.el.value = val

    def _on_change(self):
        val = str(self.el.value)
        if self._variable is not None:
            self._variable.set(val)
        if callable(self._command):
            _px.call_safely(self._command, val)

    def _apply_state(self, state):
        self.el.disabled = state == "disabled"

    def _apply_size(self):
        w = self._opts.get("width")
        if w:
            _style(self.el, width=f"calc({int(float(w))}ch + 28px)")

    def __getitem__(self, key):
        if key == "menu":
            return self._menu
        return super().__getitem__(key)

    def destroy(self):
        super().destroy()


class _OptionMenuMenu:
    """Das Menü hinter OptionMenu (für om['menu'].delete / add_command)."""

    def __init__(self, om):
        self._om = om

    def delete(self, first, last=None):
        self._om._values = [] if last is not None or first in (0, "0") else self._om._values
        self._om._render()

    def add_command(self, label=None, command=None, **kw):
        self._om._values.append(label)
        if isinstance(command, _setit):
            self._om._variable = command._var
        self._om._render()

    def entryconfigure(self, *a, **k):
        pass

    entryconfig = entryconfigure

    def index(self, i):
        return len(self._om._values) - 1 if i in (END, "end") else int(i)

    def add_separator(self, **kw):
        pass


class Menubutton(Widget):
    _tk_class = "Menubutton"
    _tag = "button"
    _css = "tk-button tk-menubutton"
    _defaults = {"text": "", "background": "#e1e1e1"}

    def _create(self):
        el = _el("button", self._css)
        el.type = "button"
        _listen(self, el, "click", lambda e: self._open(e))
        return el

    def _apply_option(self, key, value):
        if key == "text":
            self.el.textContent = str(value) + " ▾"

    def _open(self, e):
        menu = self._opts.get("menu")
        if isinstance(menu, Menu):
            r = self.el.getBoundingClientRect()
            menu.post(int(r.left), int(r.bottom))


# ---------------------------------------------------------------------------
# Menüs
# ---------------------------------------------------------------------------


class Menu(Widget):
    _tk_class = "Menu"
    _css = "tk-menu"

    def _create(self):
        self._entries: list[dict] = []
        self._bars: list = []
        return _el("div", self._css)

    def _apply_size(self):
        pass

    def _add(self, kind, cnf=None, **kw):
        entry = {"type": kind, **(cnf or {}), **kw}
        self._entries.append(entry)
        self._rerender()

    def add(self, itemType, cnf=None, **kw):
        self._add(itemType, cnf, **kw)

    def add_command(self, cnf=None, **kw):
        self._add("command", cnf, **kw)

    def add_cascade(self, cnf=None, **kw):
        self._add("cascade", cnf, **kw)

    def add_checkbutton(self, cnf=None, **kw):
        self._add("checkbutton", cnf, **kw)

    def add_radiobutton(self, cnf=None, **kw):
        self._add("radiobutton", cnf, **kw)

    def add_separator(self, cnf=None, **kw):
        self._add("separator", cnf, **kw)

    def insert(self, index, itemType, cnf=None, **kw):
        self._entries.insert(self.index(index), {"type": itemType, **(cnf or {}), **kw})
        self._rerender()

    def insert_command(self, index, cnf=None, **kw):
        self.insert(index, "command", cnf, **kw)

    def insert_separator(self, index, cnf=None, **kw):
        self.insert(index, "separator", cnf, **kw)

    def insert_cascade(self, index, cnf=None, **kw):
        self.insert(index, "cascade", cnf, **kw)

    def delete(self, index1, index2=None):
        a = self.index(index1)
        b = a if index2 is None else self.index(index2)
        del self._entries[a:b + 1]
        self._rerender()

    def index(self, index):
        if index in (END, "end", "last"):
            return len(self._entries) - 1
        if isinstance(index, str) and not index.isdigit():
            for i, e in enumerate(self._entries):
                if e.get("label") == index:
                    return i
            return len(self._entries) - 1
        return int(index)

    def entryconfigure(self, index, cnf=None, **kw):
        self._entries[self.index(index)].update({**(cnf or {}), **kw})
        self._rerender()

    entryconfig = entryconfigure

    def entrycget(self, index, option):
        return self._entries[self.index(index)].get(option, "")

    def type(self, index):
        return self._entries[self.index(index)]["type"]

    def invoke(self, index):
        e = self._entries[self.index(index)]
        self._run_entry(e)

    def _rerender(self):
        for bar in list(self._bars):
            self._render_menubar(bar)

    def _run_entry(self, e):
        _close_menus()
        kind = e["type"]
        if e.get("state") == "disabled":
            return
        if kind == "checkbutton":
            var = e.get("variable")
            if isinstance(var, Variable):
                on, off = e.get("onvalue", 1), e.get("offvalue", 0)
                var.set(off if str(var._value) == str(on) else on)
        elif kind == "radiobutton":
            var = e.get("variable")
            if isinstance(var, Variable):
                var.set(e.get("value", e.get("label", "")))
        cmd = e.get("command")
        if callable(cmd):
            _px.call_safely(cmd)

    def _render_menubar(self, bar):
        if bar not in self._bars:
            self._bars.append(bar)
        bar.replaceChildren()
        bar.style.display = "flex" if self._entries else "none"
        for e in self._entries:
            if e["type"] == "separator":
                continue
            item = _el("button", "tk-menubar-item", bar)
            item.type = "button"
            item.textContent = str(e.get("label", ""))
            sub = e.get("menu")

            def on_click(ev, e=e, item=item, sub=sub):
                ev.stopPropagation()
                if e["type"] == "cascade" and isinstance(sub, Menu):
                    was_open = item.classList.contains("open")
                    _close_menus()
                    if not was_open:
                        item.classList.add("open")
                        r = item.getBoundingClientRect()
                        sub._show_dropdown(int(r.left), int(r.bottom))
                else:
                    self._run_entry(e)

            _listen(self, item, "click", on_click)

    def _show_dropdown(self, x, y, level=0):
        if level == 0:
            _close_menus(keep_bar=True)
        box = _el("div", "tk-dropdown", document.body)
        box.dataset.level = str(level)
        _style(box, left=f"{x}px", top=f"{y}px")
        for e in self._entries:
            kind = e["type"]
            if kind == "separator":
                _el("div", "tk-dd-sep", box)
                continue
            row = _el("button", "tk-dd-item", box)
            row.type = "button"
            mark = ""
            var = e.get("variable")
            if kind == "checkbutton" and isinstance(var, Variable):
                mark = "✓" if str(var._value) == str(e.get("onvalue", 1)) else ""
            elif kind == "radiobutton" and isinstance(var, Variable):
                mark = "●" if str(var._value) == str(e.get("value", e.get("label", ""))) else ""
            _el("span", "tk-dd-mark", row).textContent = mark
            _el("span", "tk-dd-label", row).textContent = str(e.get("label", ""))
            accel = _el("span", "tk-dd-accel", row)
            accel.textContent = "▸" if kind == "cascade" else str(e.get("accelerator", ""))
            if e.get("state") == "disabled":
                row.disabled = True

            def on_click(ev, e=e, row=row):
                ev.stopPropagation()
                if e["type"] == "cascade" and isinstance(e.get("menu"), Menu):
                    for old in list(document.querySelectorAll(".tk-dropdown")):
                        if int(old.dataset.level) > level:
                            old.remove()
                    r = row.getBoundingClientRect()
                    e["menu"]._show_dropdown(int(r.right), int(r.top), level + 1)
                else:
                    self._run_entry(e)

            _listen(self, row, "click", on_click)
        _ensure_menu_closer()

    def post(self, x, y):
        self._show_dropdown(int(x), int(y))

    def tk_popup(self, x, y, entry=""):
        self.post(x, y)

    def unpost(self):
        _close_menus()

    def grab_release(self):
        pass

    def activate(self, index):
        pass

    def yposition(self, index):
        return 0


_menu_closer = []


def _close_menus(keep_bar=False):
    for box in list(document.querySelectorAll(".tk-dropdown")):
        box.remove()
    if not keep_bar:
        for item in list(document.querySelectorAll(".tk-menubar-item.open")):
            item.classList.remove("open")


def _ensure_menu_closer():
    if _menu_closer:
        return
    p = create_proxy(lambda e: _close_menus() if not (hasattr(e.target, "closest") and not _null(e.target.closest(".tk-dropdown, .tk-menubar-item"))) else None)
    document.addEventListener("mousedown", p)
    _menu_closer.append(p)
    _doc_listeners.append(("mousedown", p))


# ---------------------------------------------------------------------------
# Canvas (als SVG)
# ---------------------------------------------------------------------------

SVG_NS = "http://www.w3.org/2000/svg"


def _flatten(args):
    out = []
    for a in args:
        if isinstance(a, (list, tuple)):
            out.extend(_flatten(a))
        else:
            out.append(float(a))
    return out


class _Item:
    __slots__ = ("id", "type", "el", "coords", "opts", "tags", "widget")

    def __init__(self, id, type, el, coords, opts, tags):
        self.id, self.type, self.el, self.coords, self.opts, self.tags = id, type, el, coords, opts, tags
        self.widget = None


class Canvas(Widget):
    _tk_class = "Canvas"
    _css = "tk-canvas"
    _defaults = {"background": "#f0f0f0", "width": 378, "height": 265, "highlightthickness": 0, "borderwidth": 0}

    def _create(self):
        el = _el("div", self._css)
        self._svg = document.createElementNS(SVG_NS, "svg")
        self._svg.setAttribute("class", "tk-svg")
        el.appendChild(self._svg)
        self._items: dict[int, _Item] = {}
        self._ids = itertools.count(1)
        self._tag_bindings: dict[tuple[str, str], list] = {}
        self._current = None
        self._defs = None
        _listen(self, self._svg, "mouseover", self._on_hover)
        return el

    def _event_el(self):
        return self._svg

    def _apply_size(self):
        w, h = _px_len(self._opts.get("width", 378)), _px_len(self._opts.get("height", 265))
        _style(self.el, width=f"{w:g}px", height=f"{h:g}px")
        self._svg.setAttribute("width", str(w))
        self._svg.setAttribute("height", str(h))

    def winfo_width(self):
        r = self._rect()
        return int(r.width) if r.width else int(_px_len(self._opts.get("width", 378)))

    def winfo_height(self):
        r = self._rect()
        return int(r.height) if r.height else int(_px_len(self._opts.get("height", 265)))

    def winfo_reqwidth(self):
        return int(_px_len(self._opts.get("width", 378)))

    def winfo_reqheight(self):
        return int(_px_len(self._opts.get("height", 265)))

    # -- Items erzeugen --

    def _new(self, kind, svg_tag, coords, kw):
        tags = kw.pop("tags", kw.pop("tag", ()))
        if isinstance(tags, str):
            tags = tuple(tags.split()) if tags else ()
        el = document.createElementNS(SVG_NS, svg_tag)
        item = _Item(next(self._ids), kind, el, coords, {}, list(tags))
        el.setAttribute("data-id", str(item.id))
        self._svg.appendChild(el)
        self._items[item.id] = item
        item.opts = self._item_defaults(kind)
        item.opts.update({self._norm(k) if k in ("bg", "fg") else k: v for k, v in kw.items()})
        self._draw(item)
        return item.id

    @staticmethod
    def _item_defaults(kind):
        return {
            "line": {"fill": "black", "width": 1},
            "rectangle": {"fill": "", "outline": "black", "width": 1},
            "oval": {"fill": "", "outline": "black", "width": 1},
            "arc": {"fill": "", "outline": "black", "width": 1, "start": 0, "extent": 90, "style": "pieslice"},
            "polygon": {"fill": "black", "outline": "", "width": 1},
            "text": {"fill": "black", "text": "", "anchor": "center", "justify": "left"},
            "image": {"anchor": "center"},
            "window": {"anchor": "center"},
            "bitmap": {"anchor": "center"},
        }.get(kind, {}).copy()

    def create_line(self, *args, **kw):
        return self._new("line", "polyline", _flatten(args), kw)

    def create_rectangle(self, *args, **kw):
        return self._new("rectangle", "rect", _flatten(args), kw)

    def create_oval(self, *args, **kw):
        return self._new("oval", "ellipse", _flatten(args), kw)

    def create_arc(self, *args, **kw):
        return self._new("arc", "path", _flatten(args), kw)

    def create_polygon(self, *args, **kw):
        return self._new("polygon", "polygon", _flatten(args), kw)

    def create_text(self, *args, **kw):
        return self._new("text", "text", _flatten(args), kw)

    def create_image(self, *args, **kw):
        return self._new("image", "image", _flatten(args), kw)

    def create_bitmap(self, *args, **kw):
        return self._new("bitmap", "g", _flatten(args), kw)

    def create_window(self, *args, **kw):
        window = kw.pop("window", None)
        item_id = self._new("window", "g", _flatten(args), kw)
        item = self._items[item_id]
        if window is not None:
            item.widget = window
            self.el.appendChild(window.el)
            window._manager = ("canvas", self)
            self._draw(item)
        return item_id

    # -- Zeichnen --

    def _draw(self, item):
        el, c, o = item.el, item.coords, item.opts
        kind = item.type
        hidden = str(o.get("state", "")) == "hidden"
        el.style.display = "none" if hidden else ""
        width = _px_len(o.get("width", 1)) if kind not in ("text", "image", "window") else 0
        dash = o.get("dash")
        if dash:
            dash_vals = dash if isinstance(dash, (tuple, list)) else [4, 4] if isinstance(dash, str) else [dash]
            el.setAttribute("stroke-dasharray", " ".join(str(_px_len(d)) for d in dash_vals))
        if kind == "line":
            pts = " ".join(f"{c[i]:g},{c[i + 1]:g}" for i in range(0, len(c) - 1, 2))
            el.setAttribute("points", pts)
            el.setAttribute("fill", "none")
            el.setAttribute("stroke", _color(o.get("fill")) or "none")
            el.setAttribute("stroke-width", str(width or 1))
            cap = {"round": "round", "projecting": "square", "butt": "butt"}.get(str(o.get("capstyle", "butt")), "butt")
            el.setAttribute("stroke-linecap", cap)
            el.setAttribute("stroke-linejoin", {"bevel": "bevel", "miter": "miter"}.get(str(o.get("joinstyle", "round")), "round"))
            arrow = str(o.get("arrow", "none"))
            if arrow in ("last", "both", "first"):
                mid = self._arrow_marker(_color(o.get("fill")) or "black")
                if arrow in ("last", "both"):
                    el.setAttribute("marker-end", f"url(#{mid})")
                if arrow in ("first", "both"):
                    el.setAttribute("marker-start", f"url(#{mid})")
            else:
                el.removeAttribute("marker-end")
                el.removeAttribute("marker-start")
        elif kind in ("rectangle", "oval", "arc"):
            if len(c) < 4:
                return
            x1, y1, x2, y2 = min(c[0], c[2]), min(c[1], c[3]), max(c[0], c[2]), max(c[1], c[3])
            fill = _color(o.get("fill"))
            el.setAttribute("fill", fill or "none")
            outline = _color(o.get("outline"))
            el.setAttribute("stroke", outline if outline and width else "none")
            el.setAttribute("stroke-width", str(width))
            if kind == "rectangle":
                el.setAttribute("x", str(x1))
                el.setAttribute("y", str(y1))
                el.setAttribute("width", str(max(0, x2 - x1)))
                el.setAttribute("height", str(max(0, y2 - y1)))
            elif kind == "oval":
                el.setAttribute("cx", str((x1 + x2) / 2))
                el.setAttribute("cy", str((y1 + y2) / 2))
                el.setAttribute("rx", str(max(0, (x2 - x1) / 2)))
                el.setAttribute("ry", str(max(0, (y2 - y1) / 2)))
            else:
                el.setAttribute("d", self._arc_path(x1, y1, x2, y2, float(o.get("start", 0)), float(o.get("extent", 90)),
                                                    str(o.get("style", "pieslice"))))
                if str(o.get("style", "pieslice")) == "arc":
                    el.setAttribute("fill", "none")
                    el.setAttribute("stroke", outline or "black")
        elif kind == "polygon":
            pts = " ".join(f"{c[i]:g},{c[i + 1]:g}" for i in range(0, len(c) - 1, 2))
            el.setAttribute("points", pts)
            el.setAttribute("fill", _color(o.get("fill")) or "none")
            outline = _color(o.get("outline"))
            el.setAttribute("stroke", outline or "none")
            el.setAttribute("stroke-width", str(width if outline else 0))
            el.setAttribute("stroke-linejoin", "round")
        elif kind == "text":
            self._draw_text(item)
        elif kind == "image":
            img = o.get("image")
            src = getattr(img, "_src", None)
            if src and len(c) >= 2:
                w, h = getattr(img, "_w", 0) or 0, getattr(img, "_h", 0) or 0
                el.setAttribute("href", src)
                if w and h:
                    el.setAttribute("width", str(w))
                    el.setAttribute("height", str(h))
                    dx, dy = self._anchor_offset(str(o.get("anchor", "center")), w, h)
                    el.setAttribute("x", str(c[0] + dx))
                    el.setAttribute("y", str(c[1] + dy))
                else:
                    el.setAttribute("x", str(c[0]))
                    el.setAttribute("y", str(c[1]))
                item._img_ref = img if hasattr(item, "_img_ref") else None
        elif kind == "window" and item.widget is not None and len(c) >= 2:
            anchor = _anc(o.get("anchor", "center"))
            tx = "-100%" if "e" in anchor else "0" if "w" in anchor else "-50%"
            ty = "-100%" if "s" in anchor else "0" if "n" in anchor else "-50%"
            if anchor == "center":
                tx = ty = "-50%"
            _style(item.widget.el, position="absolute", left=f"{c[0]:g}px", top=f"{c[1]:g}px",
                   transform=f"translate({tx}, {ty})", display="none" if hidden else "")
            if o.get("width"):
                _style(item.widget.el, width=f"{_px_len(o['width']):g}px", box_sizing="border-box")
            if o.get("height"):
                _style(item.widget.el, height=f"{_px_len(o['height']):g}px", box_sizing="border-box")

    @staticmethod
    def _anchor_offset(anchor, w, h):
        anchor = _anc(anchor)
        dx = -w if "e" in anchor else 0 if "w" in anchor else -w / 2
        dy = -h if "s" in anchor else 0 if "n" in anchor else -h / 2
        return dx, dy

    def _arrow_marker(self, color):
        key = "arrow-" + re.sub(r"[^a-z0-9]", "", color.lower())
        if self._defs is None:
            self._defs = document.createElementNS(SVG_NS, "defs")
            self._svg.insertBefore(self._defs, self._svg.firstChild)
        mid = f"{key}-{id(self)}"
        if self._svg.querySelector(f"#{mid}") is None:
            marker = document.createElementNS(SVG_NS, "marker")
            for k, v in (("id", mid), ("viewBox", "0 0 10 10"), ("refX", "9"), ("refY", "5"),
                         ("markerWidth", "6"), ("markerHeight", "6"), ("orient", "auto-start-reverse")):
                marker.setAttribute(k, v)
            path = document.createElementNS(SVG_NS, "path")
            path.setAttribute("d", "M 0 0 L 10 5 L 0 10 z")
            path.setAttribute("fill", color)
            marker.appendChild(path)
            self._defs.appendChild(marker)
        return mid

    @staticmethod
    def _arc_path(x1, y1, x2, y2, start, extent, style):
        cx, cy, rx, ry = (x1 + x2) / 2, (y1 + y2) / 2, (x2 - x1) / 2, (y2 - y1) / 2
        if abs(extent) >= 360:
            extent = 359.99 if extent > 0 else -359.99
        a1, a2 = math.radians(start), math.radians(start + extent)
        p1 = (cx + rx * math.cos(a1), cy - ry * math.sin(a1))
        p2 = (cx + rx * math.cos(a2), cy - ry * math.sin(a2))
        large = 1 if abs(extent) > 180 else 0
        sweep = 0 if extent > 0 else 1
        arc = f"A {rx:g} {ry:g} 0 {large} {sweep} {p2[0]:g} {p2[1]:g}"
        if style == "pieslice":
            return f"M {cx:g} {cy:g} L {p1[0]:g} {p1[1]:g} {arc} Z"
        if style == "chord":
            return f"M {p1[0]:g} {p1[1]:g} {arc} Z"
        return f"M {p1[0]:g} {p1[1]:g} {arc}"

    def _draw_text(self, item):
        el, c, o = item.el, item.coords, item.opts
        if len(c) < 2:
            return
        el.replaceChildren()
        css = _font_css(o.get("font") or ("Segoe UI", 10))
        el.setAttribute("font-family", css.get("font-family", "sans-serif").replace('"', "'"))
        el.setAttribute("font-size", css.get("font-size", "13px"))
        el.setAttribute("font-weight", css.get("font-weight", "normal"))
        el.setAttribute("font-style", css.get("font-style", "normal"))
        if css.get("text-decoration", "none") != "none":
            el.setAttribute("text-decoration", css["text-decoration"])
        el.setAttribute("fill", _color(o.get("fill")) or "none")
        anchor = _anc(o.get("anchor", "center"))
        justify = str(o.get("justify", "left"))
        text_anchor = "end" if "e" in anchor else "start" if "w" in anchor else "middle"
        lines = str(o.get("text", "")).split("\n")
        width = _px_len(o.get("width", 0))
        if width:
            lines = self._wrap(lines, width, float(css.get("font-size", "13px")[:-2]))
        size = float(css.get("font-size", "13px")[:-2])
        lh = size * 1.2
        total = lh * len(lines)
        if "n" in anchor:
            top = c[1]
        elif "s" in anchor:
            top = c[1] - total
        else:
            top = c[1] - total / 2
        el.setAttribute("text-anchor", text_anchor)
        el.setAttribute("dominant-baseline", "text-before-edge")
        for i, line in enumerate(lines):
            t = document.createElementNS(SVG_NS, "tspan")
            t.setAttribute("x", str(c[0]))
            t.setAttribute("y", str(top + i * lh))
            t.textContent = line if line else " "
            el.appendChild(t)
        angle = float(o.get("angle", 0) or 0)
        if angle:
            el.setAttribute("transform", f"rotate({-angle:g} {c[0]:g} {c[1]:g})")
        el.style.userSelect = "none"
        el.setAttribute("xml:space", "preserve")
        _ = justify

    @staticmethod
    def _wrap(lines, width, size):
        out = []
        per_line = max(1, int(width / (size * 0.55)))
        for line in lines:
            words, cur = line.split(" "), ""
            for w in words:
                if len(cur) + len(w) + 1 > per_line and cur:
                    out.append(cur)
                    cur = w
                else:
                    cur = (cur + " " + w).strip() if cur else w
            out.append(cur)
        return out

    # -- Items finden --

    def _find(self, tag_or_id):
        if tag_or_id is None:
            return []
        if isinstance(tag_or_id, int) or (isinstance(tag_or_id, str) and tag_or_id.isdigit()):
            item = self._items.get(int(tag_or_id))
            return [item] if item else []
        if isinstance(tag_or_id, (tuple, list)):
            out = []
            for t in tag_or_id:
                out.extend(self._find(t))
            return out
        tag = str(tag_or_id)
        if tag == "all":
            return list(self._items.values())
        if tag == "current":
            return [self._items[self._current]] if self._current in self._items else []
        if "&&" in tag or "||" in tag or tag.startswith("!"):
            return [i for i in self._items.values() if self._tag_expr(tag, i.tags)]
        return [i for i in self._items.values() if tag in i.tags]

    @staticmethod
    def _tag_expr(expr, tags):
        if "||" in expr:
            return any(Canvas._tag_expr(e.strip(), tags) for e in expr.split("||"))
        if "&&" in expr:
            return all(Canvas._tag_expr(e.strip(), tags) for e in expr.split("&&"))
        if expr.startswith("!"):
            return expr[1:] not in tags
        return expr in tags

    def _bbox_item(self, item):
        c = item.coords
        if item.type in ("text",):
            try:
                b = item.el.getBBox()
                return int(b.x), int(b.y), int(b.x + b.width), int(b.y + b.height)
            except Exception:
                return int(c[0]), int(c[1]), int(c[0]), int(c[1])
        if item.type == "image":
            img = item.opts.get("image")
            w, h = getattr(img, "_w", 0) or 0, getattr(img, "_h", 0) or 0
            dx, dy = self._anchor_offset(str(item.opts.get("anchor", "center")), w, h)
            return int(c[0] + dx), int(c[1] + dy), int(c[0] + dx + w), int(c[1] + dy + h)
        if item.type == "window" and item.widget is not None:
            r = item.widget.el.getBoundingClientRect()
            base = self._svg.getBoundingClientRect()
            return int(r.left - base.left), int(r.top - base.top), int(r.right - base.left), int(r.bottom - base.top)
        if not c:
            return 0, 0, 0, 0
        xs, ys = c[0::2], c[1::2]
        w = _px_len(item.opts.get("width", 1)) / 2 if item.type in ("line", "rectangle", "oval", "polygon", "arc") else 0
        return int(min(xs) - w), int(min(ys) - w), int(max(xs) + w + 0.999), int(max(ys) + w + 0.999)

    # -- öffentliche Methoden --

    def coords(self, tag_or_id, *args):
        items = self._find(tag_or_id)
        if not items:
            return []
        item = items[0]
        if args:
            item.coords = _flatten(args)
            self._draw(item)
            return None
        return [float(v) for v in item.coords]

    def move(self, tag_or_id, dx, dy):
        dx, dy = float(dx), float(dy)
        for item in self._find(tag_or_id):
            item.coords = [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(item.coords)]
            self._draw(item)

    def moveto(self, tag_or_id, x="", y=""):
        for item in self._find(tag_or_id):
            x1, y1, _, _ = self._bbox_item(item)
            dx = float(x) - x1 if x != "" else 0
            dy = float(y) - y1 if y != "" else 0
            item.coords = [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(item.coords)]
            self._draw(item)

    def scale(self, tag_or_id, xorigin, yorigin, xscale, yscale):
        xo, yo, xs, ys = map(float, (xorigin, yorigin, xscale, yscale))
        for item in self._find(tag_or_id):
            item.coords = [(xo + (v - xo) * xs) if i % 2 == 0 else (yo + (v - yo) * ys) for i, v in enumerate(item.coords)]
            self._draw(item)

    def delete(self, *tags):
        for tag in tags:
            for item in self._find(tag):
                item.el.remove()
                if item.widget is not None:
                    item.widget.el.remove()
                self._items.pop(item.id, None)

    def itemconfigure(self, tag_or_id, cnf=None, **kw):
        opts = {**(cnf or {}), **kw}
        items = self._find(tag_or_id)
        if not opts:
            return {k: (k, "", "", "", v) for k, v in (items[0].opts.items() if items else [])}
        for item in items:
            if "tags" in opts or "tag" in opts:
                t = opts.pop("tags", opts.pop("tag", ()))
                item.tags = list(t.split() if isinstance(t, str) else t)
            if "window" in opts and item.type == "window":
                item.widget = opts.pop("window")
                self.el.appendChild(item.widget.el)
            item.opts.update(opts)
            self._draw(item)
        return None

    itemconfig = itemconfigure

    def itemcget(self, tag_or_id, option):
        items = self._find(tag_or_id)
        if not items:
            return ""
        if option == "tags":
            return " ".join(items[0].tags)
        v = items[0].opts.get(option, "")
        return "" if v is None else v

    def type(self, tag_or_id):
        items = self._find(tag_or_id)
        return items[0].type if items else None

    def gettags(self, tag_or_id):
        items = self._find(tag_or_id)
        if not items:
            return ()
        tags = list(items[0].tags)
        if items[0].id == self._current:
            tags.append("current")
        return tuple(tags)

    def addtag_withtag(self, newtag, tag_or_id):
        for item in self._find(tag_or_id):
            if newtag not in item.tags:
                item.tags.append(newtag)

    def addtag_all(self, newtag):
        self.addtag_withtag(newtag, "all")

    def addtag(self, newtag, how, *args):
        if how == "withtag":
            self.addtag_withtag(newtag, args[0])
        elif how == "all":
            self.addtag_all(newtag)
        elif how == "closest":
            for i in self.find_closest(*args[:2]):
                self.addtag_withtag(newtag, i)
        elif how == "overlapping":
            for i in self.find_overlapping(*args[:4]):
                self.addtag_withtag(newtag, i)
        elif how == "enclosed":
            for i in self.find_enclosed(*args[:4]):
                self.addtag_withtag(newtag, i)

    def dtag(self, tag_or_id, tag_to_delete=None):
        tag_to_delete = tag_to_delete or tag_or_id
        for item in self._find(tag_or_id):
            if tag_to_delete in item.tags:
                item.tags.remove(tag_to_delete)

    def find_withtag(self, tag_or_id):
        return tuple(i.id for i in self._find(tag_or_id))

    def find_all(self):
        return tuple(self._items)

    def find_overlapping(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = map(float, (x1, y1, x2, y2))
        out = []
        for item in self._items.values():
            if str(item.opts.get("state", "")) == "hidden":
                continue
            a, b, c, d = self._bbox_item(item)
            if a <= x2 and c >= x1 and b <= y2 and d >= y1:
                out.append(item.id)
        return tuple(out)

    def find_enclosed(self, x1, y1, x2, y2):
        out = []
        for item in self._items.values():
            a, b, c, d = self._bbox_item(item)
            if a >= x1 and b >= y1 and c <= x2 and d <= y2:
                out.append(item.id)
        return tuple(out)

    def find_closest(self, x, y, halo=None, start=None):
        best, best_d = None, None
        for item in self._items.values():
            a, b, c, d = self._bbox_item(item)
            dx = max(a - x, 0, x - c)
            dy = max(b - y, 0, y - d)
            dist = dx * dx + dy * dy
            if best_d is None or dist <= best_d:
                best, best_d = item.id, dist
        return (best,) if best is not None else ()

    def find_above(self, tag_or_id):
        ids = list(self._items)
        items = self._find(tag_or_id)
        if not items:
            return ()
        i = ids.index(items[0].id)
        return (ids[i + 1],) if i + 1 < len(ids) else ()

    def find_below(self, tag_or_id):
        ids = list(self._items)
        items = self._find(tag_or_id)
        if not items:
            return ()
        i = ids.index(items[0].id)
        return (ids[i - 1],) if i > 0 else ()

    def bbox(self, *tags):
        boxes = [self._bbox_item(item) for t in tags for item in self._find(t)]
        if not boxes:
            return None
        return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))

    def tag_raise(self, tag_or_id, aboveThis=None):
        for item in self._find(tag_or_id):
            self._svg.appendChild(item.el)
            self._items[item.id] = self._items.pop(item.id)

    lift = tkraise = tag_raise

    def tag_lower(self, tag_or_id, belowThis=None):
        first = self._svg.querySelector("[data-id]")
        for item in reversed(self._find(tag_or_id)):
            self._svg.insertBefore(item.el, first)
            first = item.el
            rest = {k: v for k, v in self._items.items() if k != item.id}
            self._items = {item.id: item, **rest}

    lower = tag_lower

    def tag_bind(self, tag_or_id, sequence=None, func=None, add=None):
        if func is None:
            return ""
        key = (str(tag_or_id), sequence)
        handlers = self._tag_bindings.setdefault(key, [])
        if not add:
            handlers.clear()
        handlers.append(func)
        spec = _parse_sequence(sequence)
        if not getattr(self, "_tag_listen", None):
            self._tag_listen = set()
        dom = {"button": "mousedown", "release": "mouseup", "motion": "mousemove", "enter": "mouseover",
               "leave": "mouseout"}.get(spec["kind"])
        if spec["kind"] == "button" and spec.get("count", 1) >= 2:
            dom = "dblclick"
        if dom and dom not in self._tag_listen:
            self._tag_listen.add(dom)
            _listen(self, self._svg, dom, lambda e, dom=dom: self._on_tag_event(e, dom))
        return f"tagbind{id(func)}"

    def tag_unbind(self, tag_or_id, sequence, funcid=None):
        self._tag_bindings.pop((str(tag_or_id), sequence), None)

    def _on_tag_event(self, e, dom):
        target = e.target.closest("[data-id]") if hasattr(e.target, "closest") else None
        if _null(target):
            return
        item = self._items.get(int(target.getAttribute("data-id")))
        if item is None:
            return
        if dom == "mouseout" and not _null(e.relatedTarget) and hasattr(e.relatedTarget, "isSameNode") \
                and e.relatedTarget.isSameNode(target):
            return
        self._current = item.id
        keys = [str(item.id)] + item.tags + ["all"]
        for (tag, seq), handlers in list(self._tag_bindings.items()):
            if tag not in keys:
                continue
            spec = _parse_sequence(seq)
            kind = spec["kind"]
            want = {"button": "mousedown", "release": "mouseup", "motion": "mousemove", "enter": "mouseover",
                    "leave": "mouseout"}.get(kind)
            if kind == "button" and spec.get("count", 1) >= 2:
                want = "dblclick"
            if want != dom:
                continue
            if spec.get("detail") and kind in ("button", "release"):
                if {0: 1, 1: 2, 2: 3}.get(int(e.button), 0) != spec["detail"]:
                    continue
            ev = _make_event(self, e, {"mousedown": "ButtonPress", "mouseup": "ButtonRelease", "mousemove": "Motion",
                                       "mouseover": "Enter", "mouseout": "Leave", "dblclick": "ButtonPress"}[dom],
                             rect_el=self._svg)
            self._dispatch(handlers, ev, e)

    def _on_hover(self, e):
        target = e.target.closest("[data-id]") if hasattr(e.target, "closest") else None
        self._current = int(target.getAttribute("data-id")) if not _null(target) else None

    def canvasx(self, screenx, gridspacing=None):
        return float(screenx)

    def canvasy(self, screeny, gridspacing=None):
        return float(screeny)

    def xview(self, *args):
        return 0.0, 1.0

    yview = xview_moveto = yview_moveto = xview_scroll = yview_scroll = xview

    def scan_mark(self, x, y):
        pass

    def scan_dragto(self, x, y, gain=10):
        pass

    def postscript(self, cnf=None, **kw):
        return ""

    def focus(self, *args):
        if not args:
            return self.focus_set()
        return ""

    def icursor(self, *args):
        pass

    def select_clear(self):
        pass

    def dchars(self, tag_or_id, first, last=None):
        for item in self._find(tag_or_id):
            if item.type == "text":
                t = str(item.opts.get("text", ""))
                a = int(first)
                b = len(t) if last in (END, "end") else (a if last is None else int(last))
                item.opts["text"] = t[:a] + t[b + 1:]
                self._draw(item)

    def insert(self, tag_or_id, beforeThis, string):
        for item in self._find(tag_or_id):
            if item.type == "text":
                t = str(item.opts.get("text", ""))
                i = len(t) if beforeThis in (END, "end") else int(beforeThis)
                item.opts["text"] = t[:i] + str(string) + t[i:]
                self._draw(item)

    def index(self, tag_or_id, index):
        items = self._find(tag_or_id)
        if items and items[0].type == "text":
            return len(str(items[0].opts.get("text", "")))
        return 0

    def _set_bg(self, value):
        _style(self.el, background_color=_color(value))


# ---------------------------------------------------------------------------
# Bilder
# ---------------------------------------------------------------------------


class Image:
    _names = itertools.count(1)

    def __init__(self, imgtype="photo", name=None, cnf=None, master=None, **kw):
        self.name = name or f"pyimage{next(Image._names)}"
        self._src = ""
        self._w = 0
        self._h = 0
        self.configure(**{**(cnf or {}), **kw})

    def __str__(self):
        return self.name

    def configure(self, **kw):
        if "data" in kw and kw["data"]:
            data = kw["data"]
            if isinstance(data, bytes):
                import base64

                data = base64.b64encode(data).decode()
            kind = "gif" if str(data).startswith("R0lGOD") else "png"
            self._src = f"data:image/{kind};base64,{data}"
            self._read_size_from_b64(str(data))
        if "file" in kw and kw["file"]:
            self._load_file(str(kw["file"]))
        if "width" in kw:
            self._w = int(kw["width"])
        if "height" in kw:
            self._h = int(kw["height"])

    config = configure

    def _read_size_from_b64(self, data):
        import base64
        import struct

        try:
            raw = base64.b64decode(data[:200] + "=" * (-len(data[:200]) % 4))
            if raw[:8] == b"\x89PNG\r\n\x1a\n":
                self._w, self._h = struct.unpack(">II", raw[16:24])
            elif raw[:3] == b"GIF":
                self._w, self._h = struct.unpack("<HH", raw[6:10])
        except Exception:
            pass

    def _load_file(self, path):
        import base64
        import os

        if path.startswith(("http://", "https://")):
            self._src = path
            return
        if not os.path.exists(path):
            print(f"Hinweis: Bilddatei {path!r} gibt es im Browser nicht.", file=sys.stderr)
            return
        with open(path, "rb") as f:
            raw = f.read()
        ext = path.rsplit(".", 1)[-1].lower()
        mime = {"jpg": "jpeg", "jpeg": "jpeg", "gif": "gif", "png": "png", "svg": "svg+xml", "webp": "webp"}.get(ext, "png")
        b64 = base64.b64encode(raw).decode()
        self._src = f"data:image/{mime};base64,{b64}"
        self._read_size_from_b64(b64)

    def width(self):
        return self._w

    def height(self):
        return self._h

    def type(self):
        return "photo"

    def cget(self, key):
        return {"width": self._w, "height": self._h}.get(key, "")

    def __getitem__(self, key):
        return self.cget(key)

    def blank(self):
        pass

    def copy(self):
        c = type(self).__new__(type(self))
        c.__dict__.update(self.__dict__)
        return c

    def zoom(self, x, y=""):
        c = self.copy()
        c._w, c._h = self._w * int(x), self._h * int(y or x)
        return c

    def subsample(self, x, y=""):
        c = self.copy()
        c._w, c._h = max(1, self._w // int(x)), max(1, self._h // int(y or x))
        return c

    def put(self, data, to=None):
        pass

    def get(self, x, y):
        return (0, 0, 0)

    def write(self, *a, **k):
        pass


class PhotoImage(Image):
    pass


class BitmapImage(Image):
    pass


def image_names():
    return ()


def image_types():
    return ("photo", "bitmap")


# ---------------------------------------------------------------------------
# Aufräumen zwischen Läufen
# ---------------------------------------------------------------------------


def _px_reset():
    global _default_root, _radio_default
    for key, handle in list(_timers.items()):
        js.clearTimeout(handle)
    _timers.clear()
    for w in list(_windows):
        try:
            w.destroy()
        except Exception:
            pass
    _windows.clear()
    for event, p in _doc_listeners:
        try:
            document.removeEventListener(event, p)
        except Exception:
            pass
    _doc_listeners.clear()
    _menu_closer.clear()
    _close_menus()
    _default_root = None
    _radio_default = None


def _track_mouse(e):
    _mouse["x"], _mouse["y"] = int(e.screenX or e.clientX), int(e.screenY or e.clientY)


_mouse_proxy = create_proxy(_track_mouse)
document.addEventListener("mousemove", _mouse_proxy)


def mainloop(n=0):
    if _default_root is not None:
        _default_root.mainloop(n)


# Für "from tkinter import *"
__all__ = [name for name in dir() if not name.startswith("_") and name not in (
    "annotations", "itertools", "math", "re", "sys", "time", "js", "create_proxy", "document",
)]
