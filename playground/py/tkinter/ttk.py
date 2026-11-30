"""tkinter.ttk für den Browser: moderne Widgets und Styles."""

from __future__ import annotations

import itertools

import js

import _px
from _px import _null
import tkinter as tk
from tkinter import (END, _anc, Event, Variable, _color, _el, _font_css, _listen, _pad, _px_len, _split_tcl, _style)

__all__ = ["Button", "Checkbutton", "Combobox", "Entry", "Frame", "Label", "Labelframe", "LabelFrame",
           "Menubutton", "Notebook", "Panedwindow", "PanedWindow", "Progressbar", "Radiobutton", "Scale",
           "Scrollbar", "Separator", "Sizegrip", "Spinbox", "Style", "Treeview", "LabeledScale", "OptionMenu",
           "setup_master", "tclobjs_to_py"]

# Gespeicherte Style-Optionen: {"TButton": {...}, "Accent.TButton": {...}}
_styles: dict[str, dict] = {}
_ttk_widgets: list = []
_theme = ["vista"]


def _style_opts(widget) -> dict:
    name = widget._opts.get("style") or widget._ttk_style
    base = widget._ttk_style
    opts = dict(_styles.get(".", {}))
    opts.update(_styles.get(base, {}))
    if name and name != base:
        # "Big.TButton" erbt von "TButton"
        parts = str(name).split(".")
        for i in range(len(parts) - 1, -1, -1):
            opts.update(_styles.get(".".join(parts[i:]), {}))
        opts.update(_styles.get(str(name), {}))
    return opts


class _TtkMixin:
    _ttk_style = "TWidget"

    def _after_init(self):
        super()._after_init()
        self.el.classList.add("ttk")
        _ttk_widgets.append(self)
        self._apply_ttk_style()

    def _apply_ttk_style(self):
        opts = _style_opts(self)
        mapping = {"background": "background", "foreground": "foreground", "font": "font",
                   "padding": "padding", "borderwidth": "borderwidth", "relief": "relief", "anchor": "anchor"}
        apply = {}
        for key, value in opts.items():
            k = mapping.get(key)
            if k == "padding":
                self._apply_ttk_padding(value)
            elif k and k not in self._user_opts():
                apply[k] = value
        if apply:
            for k, v in apply.items():
                self._opts[k] = v
            tk.Misc._apply(self, apply)
        if "padding" in self._opts:
            self._apply_ttk_padding(self._opts["padding"])

    def _user_opts(self):
        return getattr(self, "_explicit", set())

    def _apply_ttk_padding(self, value):
        if value in (None, ""):
            return
        vals = [_px_len(v) for v in (value if isinstance(value, (list, tuple)) else str(value).split())]
        if not vals:
            return
        if len(vals) == 1:
            vals = vals * 4
        elif len(vals) == 2:
            vals = [vals[0], vals[1], vals[0], vals[1]]
        elif len(vals) == 3:
            vals = [vals[0], vals[1], vals[2], vals[1]]
        left, top, right, bottom = vals[:4]
        _style(self._inner() if self._is_container else self.el, padding=f"{top:g}px {right:g}px {bottom:g}px {left:g}px")

    def _apply_option(self, key, value):
        if key == "style":
            self._apply_ttk_style()
        elif key == "padding":
            self._apply_ttk_padding(value)
        else:
            super()._apply_option(key, value)

    def state(self, statespec=None):
        if statespec is None:
            return ("disabled",) if str(self._opts.get("state", "normal")) == "disabled" else ()
        for s in statespec:
            if s == "disabled":
                self.configure(state="disabled")
            elif s == "!disabled":
                self.configure(state="normal")
            elif s == "readonly":
                self.configure(state="readonly")
        return ()

    def instate(self, statespec, callback=None, *args, **kw):
        current = set(self.state())
        ok = all((s[1:] not in current) if s.startswith("!") else (s in current) for s in statespec)
        if ok and callback:
            return callback(*args, **kw)
        return ok

    def identify(self, x, y):
        return ""


def _remember_explicit(cls):
    """Merkt sich, welche Optionen der Nutzer selbst gesetzt hat (die gewinnen gegen Styles)."""
    orig_init = cls.__init__

    def __init__(self, master=None, cnf=None, **kw):
        self._explicit = {self._norm(k) for k in {**(cnf or {}), **kw}} if hasattr(self, "_norm") else set(kw)
        orig_init(self, master, cnf, **kw) if cnf is not None else orig_init(self, master, **kw)

    cls.__init__ = __init__
    return cls


@_remember_explicit
class Frame(_TtkMixin, tk.Frame):
    _ttk_style = "TFrame"
    _defaults = {"background": "#f0f0f0"}


@_remember_explicit
class Label(_TtkMixin, tk.Label):
    _ttk_style = "TLabel"
    _defaults = {**tk.Label._defaults, "padx": 0, "pady": 0, "anchor": "w", "justify": "left"}


@_remember_explicit
class Button(_TtkMixin, tk.Button):
    _ttk_style = "TButton"
    _defaults = {**tk.Button._defaults, "background": "#fdfdfd", "padx": 12, "pady": 4}

    def _apply_border(self):
        _style(self.el, border="1px solid #b5b5b5")

    def _apply_size(self):
        w = self._opts.get("width")
        if w not in (None, "", 0):
            _style(self.el, min_width=f"calc({abs(int(float(w)))}ch + 24px)")


@_remember_explicit
class Checkbutton(_TtkMixin, tk.Checkbutton):
    _ttk_style = "TCheckbutton"


@_remember_explicit
class Radiobutton(_TtkMixin, tk.Radiobutton):
    _ttk_style = "TRadiobutton"


@_remember_explicit
class Entry(_TtkMixin, tk.Entry):
    _ttk_style = "TEntry"


@_remember_explicit
class Spinbox(_TtkMixin, tk.Spinbox):
    _ttk_style = "TSpinbox"


@_remember_explicit
class Scale(_TtkMixin, tk.Scale):
    _ttk_style = "TScale"
    _defaults = {**tk.Scale._defaults, "orient": "horizontal", "showvalue": False, "resolution": 0}

    def get(self):
        return float(self._input.value)


@_remember_explicit
class Scrollbar(_TtkMixin, tk.Scrollbar):
    _ttk_style = "TScrollbar"


@_remember_explicit
class LabelFrame(_TtkMixin, tk.LabelFrame):
    _ttk_style = "TLabelframe"


Labelframe = LabelFrame


@_remember_explicit
class PanedWindow(_TtkMixin, tk.PanedWindow):
    _ttk_style = "TPanedwindow"

    def add(self, child, **kw):
        weight = int(kw.get("weight", 1) or 0)
        child.pack(side="left" if str(self._opts.get("orient", "vertical")) == "horizontal" else "top",
                   fill="both", expand=bool(weight))

    def insert(self, pos, child, **kw):
        self.add(child, **kw)

    def pane(self, pane, option=None, **kw):
        return {}


Panedwindow = PanedWindow


@_remember_explicit
class Menubutton(_TtkMixin, tk.Menubutton):
    _ttk_style = "TMenubutton"


class OptionMenu(tk.OptionMenu):
    def __init__(self, master, variable, default=None, *values, **kwargs):
        style = kwargs.pop("style", None)
        kwargs.pop("direction", None)
        super().__init__(master, variable, *values, **kwargs)
        if default is not None:
            variable.set(default)
        self.el.classList.add("ttk")
        _ = style

    def set_menu(self, default=None, *values):
        self._values = list(values)
        if default is not None:
            self._variable.set(default)
        self._render()


@_remember_explicit
class Separator(_TtkMixin, tk.Widget):
    _ttk_style = "TSeparator"
    _css = "ttk-separator"
    _defaults = {"orient": "horizontal"}

    def _apply_option(self, key, value):
        if key == "orient":
            self.el.classList.toggle("vertical", str(value) == "vertical")
        else:
            super()._apply_option(key, value)


@_remember_explicit
class Sizegrip(_TtkMixin, tk.Widget):
    _ttk_style = "TSizegrip"
    _css = "ttk-sizegrip"


@_remember_explicit
class Progressbar(_TtkMixin, tk.Widget):
    _ttk_style = "Horizontal.TProgressbar"
    _css = "ttk-progress"
    _defaults = {"orient": "horizontal", "length": 100, "mode": "determinate", "maximum": 100.0, "value": 0.0}

    def _create(self):
        el = _el("div", self._css)
        self._bar = _el("div", "ttk-progress-bar", el)
        self._timer = None
        return el

    def _after_init(self):
        super()._after_init()
        self._render()

    def _render(self):
        vertical = str(self._opts.get("orient", "horizontal")) == "vertical"
        length = _px_len(self._opts.get("length", 100))
        self.el.classList.toggle("vertical", vertical)
        _style(self.el, width="" if vertical else f"{length:g}px", height=f"{length:g}px" if vertical else "")
        indeterminate = str(self._opts.get("mode", "determinate")) == "indeterminate"
        self.el.classList.toggle("indeterminate", indeterminate and self._timer is not None)
        maximum = float(self._opts.get("maximum", 100) or 100)
        value = float(self._opts.get("value", 0) or 0)
        pct = 0 if indeterminate else max(0.0, min(100.0, value / maximum * 100))
        if vertical:
            _style(self._bar, height=f"{pct:g}%", width="100%")
        else:
            _style(self._bar, width=f"{pct:g}%", height="100%")

    def _apply_option(self, key, value):
        if key == "variable":
            def on_change(var):
                try:
                    self._opts["value"] = float(var._value)
                except (TypeError, ValueError):
                    self._opts["value"] = 0.0
                self._render()
            self._bind_var(value, on_change)
        elif key in ("value", "maximum", "length", "orient", "mode"):
            if hasattr(self, "_bar"):
                self._render()
        else:
            super()._apply_option(key, value)

    def _apply_size(self):
        pass

    def start(self, interval=None):
        if str(self._opts.get("mode", "determinate")) == "indeterminate":
            self._timer = True
            self._render()
            return
        if self._timer:
            return

        def tick():
            if not self._timer:
                return
            self.step(1)
            self._timer = self.after(int(interval or 50), tick)

        self._timer = self.after(int(interval or 50), tick)

    def stop(self):
        if self._timer and self._timer is not True:
            self.after_cancel(self._timer)
        self._timer = None
        self._render()

    def step(self, amount=1.0):
        maximum = float(self._opts.get("maximum", 100) or 100)
        value = (float(self._opts.get("value", 0) or 0) + float(amount)) % maximum
        self.configure(value=value)
        var = self._opts.get("variable")
        if isinstance(var, Variable):
            var.set(value)

    def __getitem__(self, key):
        if key == "value":
            return float(self._opts.get("value", 0) or 0)
        return super().__getitem__(key)


@_remember_explicit
class Combobox(_TtkMixin, tk.Entry):
    _ttk_style = "TCombobox"
    _css = "ttk-combobox"
    _defaults = {"width": 20, "state": "normal", "values": (), "justify": "left"}

    def _create(self):
        wrap = _el("span", self._css)
        self._input = _el("input", "tk-entry", wrap)
        self._input.type = "text"
        self._select = _el("select", "ttk-combo-select", wrap)
        self._select.tabIndex = -1
        self._last_value = ""
        _listen(self, self._input, "input", lambda e: self._on_typed())
        _listen(self, self._select, "change", lambda e: self._on_pick())
        return wrap

    def _key_el(self):
        return self._input

    def _values(self):
        v = self._opts.get("values") or ()
        return list(_split_tcl(v)) if isinstance(v, str) else [str(x) for x in v]

    def _render_values(self):
        self._select.replaceChildren()
        placeholder = _el("option", "", self._select)
        placeholder.value = ""
        placeholder.hidden = True
        for v in self._values():
            o = _el("option", "", self._select)
            o.value = o.textContent = v
        self._select.value = self.get() if self.get() in self._values() else ""

    def _on_typed(self):
        self._last_value = str(self._input.value)
        self._push_var()

    def _on_pick(self):
        self._input.value = str(self._select.value)
        self._last_value = str(self._input.value)
        self._push_var()
        self._fire_virtual("<<ComboboxSelected>>")

    def _push_var(self):
        var = self._opts.get("textvariable")
        if isinstance(var, Variable):
            self._updating = True
            try:
                var.set(str(self._input.value))
            finally:
                self._updating = False

    def _apply_option(self, key, value):
        if key == "values":
            self._render_values()
        elif key == "textvariable":
            def on_change(var):
                if not getattr(self, "_updating", False):
                    self._input.value = str(var._value)
                    self._select.value = str(var._value) if str(var._value) in self._values() else ""
            self._bind_var(value, on_change)
        elif key == "justify":
            _style(self._input, text_align=str(value))
        elif key in ("style", "padding"):
            super()._apply_option(key, value)

    def _apply_state(self, state):
        self._input.disabled = self._select.disabled = state == "disabled"
        self._input.readOnly = state == "readonly"
        self.el.classList.toggle("readonly", state == "readonly")

    def _apply_size(self):
        w = self._opts.get("width")
        if w:
            _style(self._input, width=f"calc({int(float(w))}ch + 4px)")

    def _apply_border(self):
        pass

    def _set_bg(self, value):
        _style(self._input, background_color=_color(value))

    def get(self):
        return str(self._input.value)

    def set(self, value):
        self._input.value = str(value)
        self._select.value = str(value) if str(value) in self._values() else ""
        self._last_value = str(value)
        self._push_var()

    def current(self, newindex=None):
        values = self._values()
        if newindex is None:
            return values.index(self.get()) if self.get() in values else -1
        self.set(values[int(newindex)])

    def insert(self, index, string):
        value = self.get()
        i = len(value) if index in (END, "end") else int(index)
        self.set(value[:i] + str(string) + value[i:])

    def delete(self, first, last=None):
        value = self.get()
        a = 0 if first in (0, "0") else len(value) if first in (END, "end") else int(first)
        b = a + 1 if last is None else len(value) if last in (END, "end") else int(last)
        self.set(value[:a] + value[b:])

    def __getitem__(self, key):
        if key == "values":
            return tuple(self._values())
        return super().__getitem__(key)


class Notebook(_TtkMixin, tk.Widget):
    _ttk_style = "TNotebook"
    _css = "ttk-notebook"
    _is_container = True

    def __init__(self, master=None, **kw):
        self._explicit = set(kw)
        self._tabs: list = []
        self._tab_opts: dict = {}
        self._current = None
        super().__init__(master, **kw)

    def _create(self):
        el = _el("div", self._css)
        self._bar = _el("div", "ttk-tabs", el)
        self._content = _el("div", "ttk-tab-content tk-container", el)
        return el

    def _inner(self):
        return self._content

    def _apply_size(self):
        w, h = self._opts.get("width"), self._opts.get("height")
        if w:
            _style(self._content, width=f"{_px_len(w):g}px")
        if h:
            _style(self._content, height=f"{_px_len(h):g}px")

    def _render_tabs(self):
        self._bar.replaceChildren()
        for child in self._tabs:
            opts = self._tab_opts.get(child, {})
            if opts.get("state") == "hidden":
                continue
            b = _el("button", "ttk-tab" + (" active" if child is self._current else ""), self._bar)
            b.type = "button"
            b.textContent = str(opts.get("text", ""))
            if opts.get("state") == "disabled":
                b.disabled = True
            _listen(self, b, "click", lambda e, c=child: self.select(c))
        for child in self._tabs:
            child.el.classList.toggle("tk-tab-hidden", child is not self._current)

    def _resolve(self, tab_id):
        if tab_id in ("current",):
            return self._current
        if isinstance(tab_id, int) or (isinstance(tab_id, str) and tab_id.isdigit()):
            return self._tabs[int(tab_id)]
        if isinstance(tab_id, str):
            for t in self._tabs:
                if str(t) == tab_id:
                    return t
        return tab_id

    def add(self, child, **kw):
        if child not in self._tabs:
            self._tabs.append(child)
            self._content.appendChild(child.el)
            child._manager = ("notebook", self)
            _style(child.el, flex="1 1 auto", min_height="0")
            padding = kw.get("padding")
            if padding is not None:
                p = _pad(padding)
                _style(child.el, padding=f"{p[1]:g}px {p[0]:g}px", box_sizing="border-box")
        self._tab_opts.setdefault(child, {}).update(kw)
        if self._current is None:
            self._current = child
        self._render_tabs()

    def insert(self, pos, child, **kw):
        if child in self._tabs:
            self._tabs.remove(child)
        idx = len(self._tabs) if pos in (END, "end") else int(pos)
        self._tabs.insert(idx, child)
        self.add(child, **kw)

    def forget(self, tab_id):
        child = self._resolve(tab_id)
        if child in self._tabs:
            self._tabs.remove(child)
            child.el.remove()
            if self._current is child:
                self._current = self._tabs[0] if self._tabs else None
            self._render_tabs()

    def hide(self, tab_id):
        self.tab(tab_id, state="hidden")

    def select(self, tab_id=None):
        if tab_id is None:
            return str(self._current) if self._current is not None else ""
        child = self._resolve(tab_id)
        if child in self._tabs and child is not self._current:
            self._current = child
            self._render_tabs()
            self._fire_virtual("<<NotebookTabChanged>>")

    def index(self, tab_id):
        if tab_id in (END, "end"):
            return len(self._tabs)
        child = self._resolve(tab_id)
        return self._tabs.index(child) if child in self._tabs else -1

    def tab(self, tab_id, option=None, **kw):
        child = self._resolve(tab_id)
        opts = self._tab_opts.setdefault(child, {})
        if kw:
            opts.update(kw)
            self._render_tabs()
            return None
        if option:
            return opts.get(option, "")
        return dict(opts)

    def tabs(self):
        return tuple(str(t) for t in self._tabs)

    def enable_traversal(self):
        pass


class Treeview(_TtkMixin, tk.Widget):
    _ttk_style = "Treeview"
    _css = "ttk-treeview"
    _defaults = {"columns": (), "show": "tree headings", "height": 10, "selectmode": "extended"}

    def __init__(self, master=None, **kw):
        self._explicit = set(kw)
        self._items: dict[str, dict] = {"": {"children": [], "parent": None, "text": "", "values": (), "open": True,
                                            "tags": ()}}
        self._headings: dict[str, dict] = {"#0": {"text": "", "anchor": "w"}}
        self._columns_cfg: dict[str, dict] = {"#0": {"width": 200, "anchor": "w", "stretch": True}}
        self._selection: list[str] = []
        self._focus = ""
        self._tag_cfg: dict[str, dict] = {}
        self._ids = itertools.count(1)
        self._render_pending = False
        super().__init__(master, **kw)

    def _create(self):
        el = _el("div", self._css)
        el.tabIndex = 0
        self._table = _el("table", "", el)
        self._thead = _el("thead", "", self._table)
        self._tbody = _el("tbody", "", self._table)
        _listen(self, self._tbody, "mousedown", self._on_click)
        _listen(self, el, "keydown", self._on_key)
        return el

    def _key_el(self):
        return self.el

    def _cols(self):
        cols = self._opts.get("columns") or ()
        if isinstance(cols, str):
            cols = _split_tcl(cols)
        return [str(c) for c in cols]

    def _display_cols(self):
        dc = self._opts.get("displaycolumns")
        if dc and dc not in ("#all",):
            return [str(c) for c in (_split_tcl(dc) if isinstance(dc, str) else dc)]
        return self._cols()

    def _show_tree(self):
        show = str(self._opts.get("show", "tree headings"))
        return "tree" in show.split()

    def _show_headings(self):
        return "headings" in str(self._opts.get("show", "tree headings")).split()

    def _apply_option(self, key, value):
        if key in ("columns", "show", "displaycolumns"):
            self._schedule()
        elif key == "height":
            self._apply_size()
        else:
            super()._apply_option(key, value)

    def _apply_size(self):
        h = self._opts.get("height")
        if h:
            _style(self.el, max_height=f"calc({int(h)} * 26px + 30px)")

    def _schedule(self):
        if not self._render_pending:
            self._render_pending = True
            from pyodide.ffi import create_once_callable

            js.queueMicrotask(create_once_callable(self._render))

    def _render(self):
        self._render_pending = False
        if self._destroyed:
            return
        cols = self._display_cols()
        self._thead.replaceChildren()
        if self._show_headings():
            tr = _el("tr", "", self._thead)
            all_cols = (["#0"] if self._show_tree() else []) + cols
            for c in all_cols:
                th = _el("th", "", tr)
                head = self._headings.get(c, {})
                th.textContent = str(head.get("text", "" if c == "#0" else c))
                cfg = self._columns_cfg.get(c, {})
                _style(th, width=f"{_px_len(cfg.get('width', 200 if c == '#0' else 100)):g}px",
                       text_align=self._align(head.get("anchor", "w")))
                if callable(head.get("command")):
                    th.classList.add("clickable")
                    _listen(self, th, "click", lambda e, cmd=head["command"]: _px.call_safely(cmd))
        self._tbody.replaceChildren()
        self._render_children("", 0, cols)

    @staticmethod
    def _align(anchor):
        anchor = _anc(anchor)
        return "right" if "e" in anchor else "left" if "w" in anchor else "center"

    def _render_children(self, parent, depth, cols):
        for iid in self._items[parent]["children"]:
            item = self._items[iid]
            tr = _el("tr", "", self._tbody)
            tr.dataset.iid = iid
            if iid in self._selection:
                tr.classList.add("selected")
            for tag in item.get("tags", ()):
                cfg = self._tag_cfg.get(str(tag), {})
                if cfg.get("background"):
                    _style(tr, background_color=_color(cfg["background"]))
                if cfg.get("foreground"):
                    _style(tr, color=_color(cfg["foreground"]))
                if cfg.get("font"):
                    for k, v in _font_css(cfg["font"]).items():
                        tr.style.setProperty(k, v)
            if self._show_tree():
                td = _el("td", "tree-cell", tr)
                _style(td, padding_left=f"{6 + depth * 18}px")
                if item["children"]:
                    toggle = _el("span", "tv-toggle", td)
                    toggle.textContent = "▾" if item.get("open") else "▸"
                    _listen(self, toggle, "mousedown", lambda e, i=iid: self._toggle(e, i))
                _el("span", "", td).textContent = str(item.get("text", ""))
            values = list(item.get("values", ()))
            all_cols = self._cols()
            for c in cols:
                td = _el("td", "", tr)
                idx = all_cols.index(c) if c in all_cols else -1
                td.textContent = str(values[idx]) if 0 <= idx < len(values) else ""
                _style(td, text_align=self._align(self._columns_cfg.get(c, {}).get("anchor", "w")))
            if item.get("open") and item["children"]:
                self._render_children(iid, depth + 1, cols)

    def _toggle(self, e, iid):
        e.stopPropagation()
        self._items[iid]["open"] = not self._items[iid].get("open")
        self._fire_virtual("<<TreeviewOpen>>" if self._items[iid]["open"] else "<<TreeviewClose>>")
        self._render()

    def _on_click(self, e):
        tr = e.target.closest("tr") if hasattr(e.target, "closest") else None
        if _null(tr) or not tr.dataset.iid:
            return
        iid = str(tr.dataset.iid)
        mode = str(self._opts.get("selectmode", "extended"))
        if mode == "none":
            return
        if mode == "extended" and (e.ctrlKey or e.metaKey):
            if iid in self._selection:
                self._selection.remove(iid)
            else:
                self._selection.append(iid)
        else:
            self._selection = [iid]
        self._focus = iid
        self._render()
        self._fire_virtual("<<TreeviewSelect>>")

    def _on_key(self, e):
        if e.key not in ("ArrowUp", "ArrowDown"):
            return
        e.preventDefault()
        flat = self._flat_visible()
        if not flat:
            return
        i = flat.index(self._focus) if self._focus in flat else -1
        i = max(0, min(len(flat) - 1, i + (1 if e.key == "ArrowDown" else -1)))
        self._focus = flat[i]
        self._selection = [flat[i]]
        self._render()
        self._fire_virtual("<<TreeviewSelect>>")

    def _flat_visible(self, parent=""):
        out = []
        for iid in self._items[parent]["children"]:
            out.append(iid)
            if self._items[iid].get("open"):
                out.extend(self._flat_visible(iid))
        return out

    # -- API --

    def heading(self, column, option=None, **kw):
        column = self._colname(column)
        head = self._headings.setdefault(column, {"text": column if column != "#0" else "", "anchor": "center"})
        if kw:
            head.update(kw)
            self._schedule()
            return None
        return head.get(option, "") if option else dict(head)

    def column(self, column, option=None, **kw):
        column = self._colname(column)
        cfg = self._columns_cfg.setdefault(column, {"width": 100, "anchor": "w"})
        if kw:
            cfg.update(kw)
            self._schedule()
            return None
        return cfg.get(option, "") if option else dict(cfg)

    def _colname(self, column):
        if isinstance(column, int):
            return self._cols()[column]
        column = str(column)
        if column.startswith("#") and column[1:].isdigit() and column != "#0":
            cols = self._display_cols()
            n = int(column[1:]) - 1
            return cols[n] if 0 <= n < len(cols) else column
        return column

    def insert(self, parent, index, iid=None, **kw):
        parent = str(parent)
        if parent not in self._items:
            raise tk.TclError(f'Item {parent} not found')
        if iid is None or iid == "":
            iid = f"I{next(self._ids):03X}"
        iid = str(iid)
        if iid in self._items:
            raise tk.TclError(f'Item {iid} already exists')
        values = kw.get("values", ())
        if isinstance(values, (str, int, float)):
            values = (values,)
        tags = kw.get("tags", ())
        if isinstance(tags, str):
            tags = tuple(tags.split())
        self._items[iid] = {"children": [], "parent": parent, "text": kw.get("text", ""), "values": tuple(values),
                            "open": bool(kw.get("open", False)), "tags": tuple(tags), "image": kw.get("image")}
        siblings = self._items[parent]["children"]
        pos = len(siblings) if index in (END, "end") else int(index)
        siblings.insert(pos, iid)
        self._schedule()
        return iid

    def delete(self, *items):
        for iid in items:
            iid = str(iid)
            if iid not in self._items or iid == "":
                continue
            for child in list(self._items[iid]["children"]):
                self.delete(child)
            parent = self._items[iid]["parent"]
            if parent in self._items and iid in self._items[parent]["children"]:
                self._items[parent]["children"].remove(iid)
            del self._items[iid]
            if iid in self._selection:
                self._selection.remove(iid)
        self._schedule()

    def detach(self, *items):
        self.delete(*items)

    def get_children(self, item=None):
        return tuple(self._items.get(str(item or ""), {"children": []})["children"])

    def set_children(self, item, *newchildren):
        self._items[str(item)]["children"] = [str(c) for c in newchildren]
        self._schedule()

    def item(self, item, option=None, **kw):
        it = self._items[str(item)]
        if kw:
            if "values" in kw and isinstance(kw["values"], (str, int, float)):
                kw["values"] = (kw["values"],)
            if "tags" in kw and isinstance(kw["tags"], str):
                kw["tags"] = tuple(kw["tags"].split())
            it.update(kw)
            self._schedule()
            return None
        data = {"text": it["text"], "image": it.get("image") or "", "values": list(it["values"]) if it["values"] else "",
                "open": int(bool(it["open"])), "tags": list(it["tags"]) if it["tags"] else ""}
        return data.get(option) if option else data

    def set(self, item, column=None, value=None):
        it = self._items[str(item)]
        cols = self._cols()
        values = list(it["values"]) + [""] * (len(cols) - len(it["values"]))
        if column is None:
            return {c: values[i] for i, c in enumerate(cols)}
        column = self._colname(column)
        i = cols.index(column)
        if value is None:
            return values[i]
        values[i] = value
        it["values"] = tuple(values)
        self._schedule()
        return None

    def selection(self, selop=None, items=None):
        return tuple(self._selection)

    def selection_set(self, *items):
        flat = [str(i) for i in (items[0] if len(items) == 1 and isinstance(items[0], (list, tuple)) else items)]
        self._selection = [i for i in flat if i in self._items]
        self._render()
        self._fire_virtual("<<TreeviewSelect>>")

    def selection_add(self, *items):
        flat = [str(i) for i in (items[0] if len(items) == 1 and isinstance(items[0], (list, tuple)) else items)]
        self._selection += [i for i in flat if i in self._items and i not in self._selection]
        self._render()
        self._fire_virtual("<<TreeviewSelect>>")

    def selection_remove(self, *items):
        flat = [str(i) for i in (items[0] if len(items) == 1 and isinstance(items[0], (list, tuple)) else items)]
        self._selection = [i for i in self._selection if i not in flat]
        self._render()
        self._fire_virtual("<<TreeviewSelect>>")

    def selection_toggle(self, *items):
        for i in items:
            if str(i) in self._selection:
                self._selection.remove(str(i))
            else:
                self._selection.append(str(i))
        self._render()

    def focus(self, item=None):
        if item is None:
            return self._focus
        self._focus = str(item)
        return None

    def see(self, item):
        row = self._tbody.querySelector(f'tr[data-iid="{item}"]')
        if not _null(row):
            row.scrollIntoView(js.Object.fromEntries([["block", "nearest"]]))

    def exists(self, item):
        return str(item) in self._items

    def parent(self, item):
        return self._items[str(item)]["parent"] or ""

    def index(self, item):
        parent = self._items[str(item)]["parent"]
        return self._items[parent]["children"].index(str(item))

    def next(self, item):
        parent = self._items[str(item)]["parent"]
        sib = self._items[parent]["children"]
        i = sib.index(str(item))
        return sib[i + 1] if i + 1 < len(sib) else ""

    def prev(self, item):
        parent = self._items[str(item)]["parent"]
        sib = self._items[parent]["children"]
        i = sib.index(str(item))
        return sib[i - 1] if i > 0 else ""

    def move(self, item, parent, index):
        item, parent = str(item), str(parent)
        old = self._items[item]["parent"]
        self._items[old]["children"].remove(item)
        sib = self._items[parent]["children"]
        sib.insert(len(sib) if index in (END, "end") else int(index), item)
        self._items[item]["parent"] = parent
        self._schedule()

    reattach = move

    def tag_configure(self, tagname, option=None, **kw):
        cfg = self._tag_cfg.setdefault(str(tagname), {})
        if kw:
            cfg.update(kw)
            self._schedule()
            return None
        return cfg.get(option) if option else dict(cfg)

    def tag_has(self, tagname, item=None):
        if item is None:
            return tuple(i for i, it in self._items.items() if tagname in it.get("tags", ()))
        return tagname in self._items[str(item)].get("tags", ())

    def tag_bind(self, tagname, sequence=None, callback=None):
        pass

    def identify_row(self, y):
        rect = self._tbody.getBoundingClientRect()
        base = self.el.getBoundingClientRect()
        el = js.document.elementFromPoint(rect.left + 5, base.top + float(y))
        tr = el.closest("tr") if not _null(el) and hasattr(el, "closest") else None
        return str(tr.dataset.iid) if not _null(tr) and tr.dataset.iid else ""

    def identify_column(self, x):
        return "#1"

    def identify_region(self, x, y):
        return "cell"

    def identify_element(self, x, y):
        return ""

    def identify(self, component, x, y):
        return self.identify_row(y) if component == "row" else ""

    def bbox(self, item, column=None):
        return ""

    def yview(self, *args):
        return 0.0, 1.0

    xview = yview_moveto = yview_scroll = xview_moveto = xview_scroll = yview


class LabeledScale(Frame):
    def __init__(self, master=None, variable=None, from_=0, to=10, **kw):
        super().__init__(master, **kw)
        self.variable = variable or tk.IntVar(value=from_)
        self.scale = Scale(self, from_=from_, to=to, variable=self.variable, orient="horizontal")
        self.label = Label(self, textvariable=self.variable)
        self.label.pack(side="top")
        self.scale.pack(side="top", fill="x")

    @property
    def value(self):
        return self.variable.get()

    @value.setter
    def value(self, val):
        self.variable.set(val)


class Style:
    def __init__(self, master=None):
        self.master = master

    def configure(self, style, query_opt=None, **kw):
        style = str(style)
        if query_opt is not None:
            return _styles.get(style, {}).get(query_opt)
        if not kw:
            return dict(_styles.get(style, {}))
        _styles.setdefault(style, {}).update({{"bg": "background", "fg": "foreground"}.get(k, k): v for k, v in kw.items()})
        for w in list(_ttk_widgets):
            if not w._destroyed:
                w._apply_ttk_style()
        return None

    def map(self, style, query_opt=None, **kw):
        return {} if not kw else None

    def lookup(self, style, option, state=None, default=None):
        return _styles.get(str(style), {}).get(option, default)

    def layout(self, style, layoutspec=None):
        return []

    def element_create(self, *a, **k):
        pass

    def element_names(self):
        return ()

    def element_options(self, element):
        return ()

    def theme_create(self, themename, parent=None, settings=None):
        pass

    def theme_settings(self, themename, settings):
        pass

    def theme_names(self):
        return ("vista", "clam", "alt", "default", "classic", "winnative", "xpnative")

    def theme_use(self, themename=None):
        if themename is None:
            return _theme[0]
        _theme[0] = str(themename)
        return None


def setup_master(master=None):
    return master or tk._get_default_root()


def tclobjs_to_py(adict):
    return adict


def _px_reset():
    _styles.clear()
    _ttk_widgets.clear()
