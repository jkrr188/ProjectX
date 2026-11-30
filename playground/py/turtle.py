"""turtle für den Browser.

Zeichnet auf ein <canvas> im Playground. Unterstützt die üblichen
Turtle- und Screen-Methoden, Füllungen, Text, Stempel, Formen,
Tastatur- und Mausereignisse, Timer und Animation (Tempo wie im Original).
"""

from __future__ import annotations

import math

import js
from pyodide.ffi import create_once_callable, create_proxy

import _px
from _px import _null

__all__ = ["ScrolledCanvas", "TurtleScreen", "Screen", "RawTurtle", "Turtle", "RawPen", "Pen", "Shape", "Vec2D",
           "Terminator", "TurtleGraphicsError", "mainloop", "done", "bye", "exitonclick"]


class Terminator(Exception):
    pass


class TurtleGraphicsError(Exception):
    pass


class Vec2D(tuple):
    def __new__(cls, x, y):
        return tuple.__new__(cls, (x, y))

    def __add__(self, other):
        return Vec2D(self[0] + other[0], self[1] + other[1])

    def __mul__(self, other):
        if isinstance(other, Vec2D):
            return self[0] * other[0] + self[1] * other[1]
        return Vec2D(self[0] * other, self[1] * other)

    def __rmul__(self, other):
        return Vec2D(self[0] * other, self[1] * other)

    def __sub__(self, other):
        return Vec2D(self[0] - other[0], self[1] - other[1])

    def __neg__(self):
        return Vec2D(-self[0], -self[1])

    def __abs__(self):
        return math.hypot(*self)

    def rotate(self, angle):
        a = math.radians(angle)
        c, s = math.cos(a), math.sin(a)
        return Vec2D(self[0] * c - self[1] * s, self[0] * s + self[1] * c)

    def __getnewargs__(self):
        return (self[0], self[1])

    def __repr__(self):
        return f"({self[0]:.2f},{self[1]:.2f})"


def _circle_poly(r=10, n=20):
    return tuple((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n))


_SHAPES = {
    "arrow": ((-10, 0), (10, 0), (0, 10)),
    "turtle": ((0, 16), (-2, 14), (-1, 10), (-4, 7), (-7, 9), (-9, 8), (-6, 5), (-7, 1), (-5, -3), (-8, -6),
               (-6, -8), (-4, -5), (0, -7), (4, -5), (6, -8), (8, -6), (5, -3), (7, 1), (6, 5), (9, 8), (7, 9),
               (4, 7), (1, 10), (2, 14)),
    "circle": _circle_poly(),
    "square": ((10, -10), (10, 10), (-10, 10), (-10, -10)),
    "triangle": ((10, -5.77), (0, 11.55), (-10, -5.77)),
    "classic": ((0, 0), (-5, -9), (0, -7), (5, -9)),
    "blank": (),
}


class Shape:
    def __init__(self, type_, data=None):
        self._type = type_
        self._data = data if data is not None else []

    def addcomponent(self, poly, fill, outline=None):
        if self._type != "compound":
            raise TurtleGraphicsError("Nur zusammengesetzte Formen haben Komponenten")
        self._data.append((poly, fill, outline))


def _color_str(screen, args):
    """Turtle-Farben: 'red', '#ff0000', (1, 0, 0) oder (255, 0, 0) je nach colormode."""
    if len(args) == 1:
        c = args[0]
    elif len(args) == 3:
        c = tuple(args)
    else:
        raise TurtleGraphicsError(f"Ungültige Farbe: {args!r}")
    if isinstance(c, (tuple, list)):
        r, g, b = c[:3]
        if screen._colormode == 1.0:
            if not all(0 <= v <= 1 for v in (r, g, b)):
                raise TurtleGraphicsError(f"bad color sequence: {tuple(c)!r}")
            r, g, b = (int(round(v * 255)) for v in (r, g, b))
        return f"rgb({int(r)},{int(g)},{int(b)})"
    from tkinter import _color

    return _color(c) or "black"


# ---------------------------------------------------------------------------
# Screen
# ---------------------------------------------------------------------------


class _Screen:
    _instance = None

    def __init__(self):
        self._turtles: list[RawTurtle] = []
        self._items: list[dict] = []
        self._shapes = {k: Shape("polygon", v) for k, v in _SHAPES.items()}
        self._colormode = 1.0
        self._mode = "standard"
        self._tracing = 1
        self._delay = 10
        self._bg = "white"
        self._world = None  # (llx, lly, urx, ury)
        self._title = "Python Turtle Graphics"
        self._key_handlers: dict[tuple[str, str], object] = {}
        self._click_handlers: dict[int, object] = {}
        self._proxies: list = []
        self._timers: list = []
        self._closed = False
        self._clicked = False
        self._drag = None
        self._build()

    # -- DOM --

    def _build(self):
        host = js.px.turtleHost()
        width = int(host.clientWidth or 640)
        self._w = max(200, min(800, width - 24))
        self._h = max(200, min(600, int(self._w * 0.75)))
        self._wrap = js.document.createElement("div")
        self._wrap.className = "turtle-wrap"
        self._title_el = js.document.createElement("div")
        self._title_el.className = "turtle-title"
        self._title_el.textContent = self._title
        self._wrap.appendChild(self._title_el)
        stage = js.document.createElement("div")
        stage.className = "turtle-stage"
        self._wrap.appendChild(stage)
        self._canvas = js.document.createElement("canvas")
        self._overlay = js.document.createElement("canvas")
        self._overlay.className = "turtle-overlay"
        self._canvas.tabIndex = 0
        stage.appendChild(self._canvas)
        stage.appendChild(self._overlay)
        self._stage = stage
        host.appendChild(self._wrap)
        self._resize_canvas()
        self._listen(self._overlay, "mousedown", self._on_mousedown)
        self._listen(js.document, "mousemove", self._on_mousemove)
        self._listen(js.document, "mouseup", self._on_mouseup)
        self._listen(js.document, "keydown", lambda e: self._on_key(e, "press"))
        self._listen(js.document, "keyup", lambda e: self._on_key(e, "release"))

    def _listen(self, target, event, func):
        p = create_proxy(func)
        target.addEventListener(event, p)
        self._proxies.append((target, event, p))

    def _resize_canvas(self):
        dpr = float(js.window.devicePixelRatio or 1)
        for c in (self._canvas, self._overlay):
            c.width = int(self._w * dpr)
            c.height = int(self._h * dpr)
            c.style.aspectRatio = f"{self._w} / {self._h}"
        self._stage.style.width = f"{self._w}px"
        self._stage.style.maxWidth = "100%"
        self._ctx = self._canvas.getContext("2d")
        self._octx = self._overlay.getContext("2d")
        for ctx in (self._ctx, self._octx):
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
            ctx.lineCap = "round"
            ctx.lineJoin = "round"
        self._redraw()

    # -- Koordinaten --

    def _to_px(self, x, y):
        if self._world:
            llx, lly, urx, ury = self._world
            return (x - llx) / (urx - llx) * self._w, (ury - y) / (ury - lly) * self._h
        return self._w / 2 + x, self._h / 2 - y

    def _scale(self):
        if self._world:
            llx, lly, urx, ury = self._world
            return self._w / (urx - llx), self._h / (ury - lly)
        return 1.0, 1.0

    def _from_event(self, e):
        rect = self._overlay.getBoundingClientRect()
        px = (e.clientX - rect.left) * (self._w / (rect.width or self._w))
        py = (e.clientY - rect.top) * (self._h / (rect.height or self._h))
        if self._world:
            llx, lly, urx, ury = self._world
            return llx + px / self._w * (urx - llx), ury - py / self._h * (ury - lly)
        return px - self._w / 2, self._h / 2 - py

    # -- Zeichnen --

    def _add(self, item):
        self._items.append(item)
        self._paint(item)
        return item

    def _paint(self, item):
        ctx = self._ctx
        kind = item["kind"]
        if kind == "line":
            pts = item["pts"]
            ctx.beginPath()
            ctx.strokeStyle = item["color"]
            ctx.lineWidth = item["width"]
            x, y = self._to_px(*pts[0])
            ctx.moveTo(x, y)
            for p in pts[1:]:
                x, y = self._to_px(*p)
                ctx.lineTo(x, y)
            ctx.stroke()
        elif kind == "fill":
            pts = item["pts"]
            if len(pts) < 3:
                return
            ctx.beginPath()
            ctx.fillStyle = item["color"]
            x, y = self._to_px(*pts[0])
            ctx.moveTo(x, y)
            for p in pts[1:]:
                x, y = self._to_px(*p)
                ctx.lineTo(x, y)
            ctx.closePath()
            ctx.fill("evenodd")
        elif kind == "dot":
            x, y = self._to_px(*item["pos"])
            ctx.beginPath()
            ctx.fillStyle = item["color"]
            ctx.arc(x, y, item["size"] / 2, 0, 2 * math.pi)
            ctx.fill()
        elif kind == "text":
            x, y = self._to_px(*item["pos"])
            ctx.fillStyle = item["color"]
            ctx.font = item["font"]
            ctx.textAlign = {"left": "left", "center": "center", "right": "right"}.get(item["align"], "left")
            ctx.textBaseline = "alphabetic"
            for i, line in enumerate(reversed(item["text"].split("\n"))):
                ctx.fillText(line, x, y - i * item["size"] * 1.2)
        elif kind == "stamp":
            self._paint_shape(ctx, item["turtle_state"])

    def _redraw(self):
        ctx = self._ctx
        ctx.save()
        ctx.setTransform(1, 0, 0, 1, 0, 0)
        ctx.clearRect(0, 0, self._canvas.width, self._canvas.height)
        ctx.restore()
        self._canvas.style.background = self._bg
        for item in self._items:
            if item["kind"] != "fill_placeholder":
                self._paint(item)
        self._draw_turtles()

    def _paint_shape(self, ctx, state):
        shape = self._shapes.get(state["shape"])
        if shape is None or shape._type == "image":
            return
        components = shape._data if shape._type == "compound" else [(shape._data, None, None)]
        x, y = state["pos"]
        h = math.radians(state["heading"])
        e0, e1 = math.cos(h), math.sin(h)
        sw, sl = state["stretch"]
        sx, sy = self._scale()
        for poly, fill, outline in components:
            if not poly:
                continue
            pts = []
            for px_, py_ in poly:
                px_, py_ = px_ * sw, py_ * sl
                wx = x + (e1 * px_ + e0 * py_) / sx
                wy = y + (-e0 * px_ + e1 * py_) / sy
                pts.append(self._to_px(wx, wy))
            ctx.beginPath()
            ctx.moveTo(*pts[0])
            for p in pts[1:]:
                ctx.lineTo(*p)
            ctx.closePath()
            ctx.fillStyle = _color_str(self, (fill,)) if fill else state["fill"]
            ctx.fill()
            ctx.lineWidth = state["outline"]
            ctx.strokeStyle = _color_str(self, (outline,)) if outline else state["pen"]
            ctx.stroke()

    def _draw_turtles(self):
        octx = self._octx
        octx.save()
        octx.setTransform(1, 0, 0, 1, 0, 0)
        octx.clearRect(0, 0, self._overlay.width, self._overlay.height)
        octx.restore()
        for t in self._turtles:
            if t._visible:
                self._paint_shape(octx, t._shape_state())

    # -- Ereignisse --

    def _on_mousedown(self, e):
        if self._closed:
            return
        x, y = self._from_event(e)
        btn = {0: 1, 1: 2, 2: 3}.get(int(e.button), 1)
        self._canvas.focus()
        for t in reversed(self._turtles):
            if t._visible and t._hit(x, y):
                if btn in t._click:
                    _px.call_safely(t._click[btn], x, y)
                if t._drag_fn or t._release:
                    self._drag = t
                break
        fn = self._click_handlers.get(btn)
        if fn:
            _px.call_safely(fn, x, y)
        self._clicked = True

    def _on_mousemove(self, e):
        if self._drag is not None and int(e.buttons) and self._drag._drag_fn:
            _px.call_safely(self._drag._drag_fn, *self._from_event(e))

    def _on_mouseup(self, e):
        if self._drag is not None:
            t, self._drag = self._drag, None
            if t._release:
                _px.call_safely(t._release, *self._from_event(e))

    def _on_key(self, e, kind):
        if self._closed or e.repeat and kind == "release":
            return
        target = e.target
        if not _null(target) and hasattr(target, "closest") and not _null(target.closest(".px-no-tk-keys")):
            return
        from tkinter import _keysym

        sym = _keysym(e.key)
        fn = self._key_handlers.get((kind, sym)) or self._key_handlers.get((kind, sym.lower())) \
            or self._key_handlers.get((kind, ""))
        if fn:
            if e.key in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "):
                e.preventDefault()
            _px.call_safely(fn)

    def _cleanup(self):
        for target, event, p in self._proxies:
            try:
                target.removeEventListener(event, p)
            except Exception:
                pass
        self._proxies.clear()
        for handle in self._timers:
            js.clearTimeout(handle)
        self._timers.clear()

    # -- öffentliche Methoden --

    def bgcolor(self, *args):
        if not args:
            return self._bg
        self._bg = _color_str(self, args)
        self._canvas.style.background = self._bg

    def bgpic(self, picname=None):
        return "nopic"

    def title(self, titlestring):
        self._title = str(titlestring)
        self._title_el.textContent = self._title

    def setup(self, width=0.5, height=0.75, startx=None, starty=None):
        host = js.px.turtleHost()
        avail_w = int(host.clientWidth or 800) - 24
        if isinstance(width, float) and width <= 1:
            width = int(avail_w * width * 1.6)
        if isinstance(height, float) and height <= 1:
            height = int(width * 0.75 * height / 0.75)
        self._w, self._h = int(width), int(height)
        self._resize_canvas()

    def screensize(self, canvwidth=None, canvheight=None, bg=None):
        if canvwidth is None and canvheight is None and bg is None:
            return self._w, self._h
        if canvwidth:
            self._w = int(canvwidth)
        if canvheight:
            self._h = int(canvheight)
        if bg:
            self.bgcolor(bg)
        self._resize_canvas()

    def window_width(self):
        return self._w

    def window_height(self):
        return self._h

    def setworldcoordinates(self, llx, lly, urx, ury):
        self._world = (float(llx), float(lly), float(urx), float(ury))
        self._mode = "world"
        self._redraw()

    def mode(self, mode=None):
        if mode is None:
            return self._mode
        mode = str(mode).lower()
        if mode not in ("standard", "logo", "world"):
            raise TurtleGraphicsError(f"No turtle-graphics-mode {mode}")
        self._mode = mode
        if mode in ("standard", "logo"):
            self._world = None
        for t in self._turtles:
            t.reset()

    def colormode(self, cmode=None):
        if cmode is None:
            return self._colormode
        self._colormode = 1.0 if cmode == 1.0 else 255

    def tracer(self, n=None, delay=None):
        if n is None:
            return self._tracing
        self._tracing = int(n)
        if delay is not None:
            self._delay = int(delay)
        if self._tracing:
            self.update()

    def delay(self, delay=None):
        if delay is None:
            return self._delay
        self._delay = int(delay)

    def update(self):
        self._draw_turtles()
        _px.frame()

    def turtles(self):
        return list(self._turtles)

    def getcanvas(self):
        return self._canvas

    def getshapes(self):
        return sorted(self._shapes)

    def register_shape(self, name, shape=None):
        if shape is None:
            if str(name).lower().endswith(".gif"):
                print(f"Hinweis: GIF-Formen ({name}) werden im Browser als Kreis gezeigt.", file=__import__("sys").stderr)
                self._shapes[name] = Shape("polygon", _SHAPES["circle"])
                return
            raise TurtleGraphicsError("Form ohne Daten")
        if isinstance(shape, Shape):
            self._shapes[name] = shape
        else:
            self._shapes[name] = Shape("polygon", tuple(tuple(p) for p in shape))

    addshape = register_shape

    def clear(self):
        self._items.clear()
        self._key_handlers.clear()
        self._click_handlers.clear()
        self._bg = "white"
        for t in self._turtles:
            t._reset_state()
        self._redraw()

    clearscreen = clear

    def reset(self):
        for t in self._turtles:
            t.reset()

    resetscreen = reset

    def onclick(self, fun, btn=1, add=None):
        if fun is None:
            self._click_handlers.pop(btn, None)
        else:
            self._click_handlers[btn] = fun

    onscreenclick = onclick

    def onkey(self, fun, key):
        self._set_key("release", fun, key)

    onkeyrelease = onkey

    def onkeypress(self, fun, key=None):
        self._set_key("press", fun, key)

    def _set_key(self, kind, fun, key):
        key = "" if key is None else str(key)
        if fun is None:
            self._key_handlers.pop((kind, key), None)
        else:
            self._key_handlers[(kind, key)] = fun

    def listen(self, xdummy=None, ydummy=None):
        self._canvas.focus()

    def ontimer(self, fun, t=0):
        def run():
            if not self._closed and not _px.stopped():
                _px.call_safely(fun)

        self._timers.append(js.setTimeout(create_once_callable(run), max(0, int(t))))

    def mainloop(self):
        _flush()
        if _px.can_pause():
            js.px.tkMainloop()
        while not self._closed and _px.pause(0.05):
            pass

    done = mainloop

    def exitonclick(self):
        _flush()
        self._clicked = False
        while not self._closed and not self._clicked and _px.pause(0.05):
            pass
        self.bye()

    def bye(self):
        self._closed = True
        self._cleanup()

    def textinput(self, title, prompt):
        value = js.prompt(f"{title}\n\n{prompt}")
        return None if _null(value) else str(value)

    def numinput(self, title, prompt, default=None, minval=None, maxval=None):
        while True:
            value = js.prompt(f"{title}\n\n{prompt}", "" if default is None else str(default))
            if _null(value):
                return None
            try:
                number = float(str(value).replace(",", "."))
            except ValueError:
                js.alert("Bitte eine Zahl eingeben.")
                continue
            if minval is not None and number < minval or maxval is not None and number > maxval:
                js.alert(f"Bitte eine Zahl zwischen {minval} und {maxval} eingeben.")
                continue
            return number


def Screen():
    if _Screen._instance is None or _Screen._instance._closed and not _Screen._instance._wrap.isConnected:
        _Screen._instance = _Screen()
    return _Screen._instance


TurtleScreen = _Screen


class ScrolledCanvas:
    def __init__(self, *a, **k):
        pass


# ---------------------------------------------------------------------------
# Turtle
# ---------------------------------------------------------------------------

_SPEEDS = {"fastest": 0, "fast": 10, "normal": 6, "slow": 3, "slowest": 1}


class RawTurtle:
    def __init__(self, canvas=None, shape="classic", undobuffersize=1000, visible=True):
        self.screen = canvas if isinstance(canvas, _Screen) else Screen()
        self._shape = shape
        self._visible = bool(visible)
        self._reset_state()
        self._click: dict[int, object] = {}
        self._drag_fn = None
        self._release = None
        self.screen._turtles.append(self)
        self.screen._draw_turtles()

    def _reset_state(self):
        self._x = self._y = 0.0
        self._heading = 0.0  # Standard: 0 = Osten, gegen den Uhrzeigersinn
        self._pendown = True
        self._pencolor = "black"
        self._pencolor_arg = "black"
        self._fillcolor = "black"
        self._fillcolor_arg = "black"
        self._pensize = 1
        self._speed = 3
        self._stretch = (1.0, 1.0)
        self._outline = 1
        self._filling = False
        self._fill_pts: list = []
        self._fill_item = None
        self._degrees = 360.0
        self._stamps: list[int] = []
        self._line_item = None

    # -- interne Helfer --

    def _shape_state(self):
        return {"shape": self._shape, "pos": (self._x, self._y), "heading": self._heading, "stretch": self._stretch,
                "outline": self._outline, "fill": self._fillcolor, "pen": self._pencolor}

    def _hit(self, x, y):
        sx, sy = self.screen._scale()
        return math.hypot((x - self._x) * sx, (y - self._y) * sy) <= 12 * max(self._stretch)

    def _animate(self):
        s = self.screen
        return self._speed != 0 and s._tracing > 0 and _px.can_pause()

    def _hops(self, amount):
        speed = self._speed or 10
        return 1 + int(abs(amount) / (3 * 1.1 ** speed * speed))

    def _goto(self, x, y):
        s = self.screen
        x0, y0 = self._x, self._y
        if self._pendown:
            if self._line_item is None or self._line_item.get("end") != (x0, y0) \
                    or self._line_item["color"] != self._pencolor or self._line_item["width"] != self._pensize \
                    or not s._items or s._items[-1] is not self._line_item:
                self._line_item = {"kind": "line", "pts": [(x0, y0)], "color": self._pencolor, "width": self._pensize,
                                   "owner": self}
                s._items.append(self._line_item)
        if self._filling:
            self._fill_pts.append((x, y))
        if self._animate():
            sx, sy = s._scale()
            dist = math.hypot((x - x0) * sx, (y - y0) * sy)
            hops = self._hops(dist)
            for i in range(1, hops + 1):
                nx, ny = x0 + (x - x0) * i / hops, y0 + (y - y0) * i / hops
                if self._pendown:
                    self._segment(self._x, self._y, nx, ny)
                self._x, self._y = nx, ny
                s._draw_turtles()
                if s._tracing == 1 or i % s._tracing == 0:
                    _px.frame()
        else:
            if self._pendown:
                self._segment(x0, y0, x, y)
            self._x, self._y = x, y
            if s._tracing:
                s._draw_turtles()
        self._x, self._y = x, y
        if self._pendown and self._line_item is not None:
            self._line_item["pts"].append((x, y))
            self._line_item["end"] = (x, y)

    def _segment(self, x0, y0, x1, y1):
        s = self.screen
        ctx = s._ctx
        ctx.beginPath()
        ctx.strokeStyle = self._pencolor
        ctx.lineWidth = self._pensize
        ctx.moveTo(*s._to_px(x0, y0))
        ctx.lineTo(*s._to_px(x1, y1))
        ctx.stroke()

    def _rotate(self, angle, animate=True):
        """angle in Grad, positiv = gegen den Uhrzeigersinn (Bildschirmsicht)."""
        s = self.screen
        if animate and self._animate() and self._visible:
            hops = self._hops(angle)
            start = self._heading
            for i in range(1, hops + 1):
                self._heading = (start + angle * i / hops) % 360
                s._draw_turtles()
                _px.frame()
        self._heading = (self._heading + angle) % 360
        if s._tracing:
            s._draw_turtles()

    def _to_user_angle(self, a):
        a = a * self._degrees / 360
        return a

    def _from_user_angle(self, a):
        return a * 360 / self._degrees

    # -- Bewegung --

    def forward(self, distance):
        h = math.radians(self._heading)
        self._goto(self._x + distance * math.cos(h), self._y + distance * math.sin(h))

    fd = forward

    def back(self, distance):
        self.forward(-distance)

    bk = backward = back

    def right(self, angle):
        a = self._from_user_angle(angle)
        self._rotate(a if self.screen._mode == "logo" and False else -a)

    rt = right

    def left(self, angle):
        a = self._from_user_angle(angle)
        self._rotate(a)

    lt = left

    def goto(self, x, y=None):
        if y is None:
            x, y = x
        self._goto(float(x), float(y))

    setpos = setposition = goto

    def teleport(self, x=None, y=None, *, fill_gap=False):
        pen = self._pendown
        self._pendown = False
        self._goto(self._x if x is None else float(x), self._y if y is None else float(y))
        self._pendown = pen

    def setx(self, x):
        self._goto(float(x), self._y)

    def sety(self, y):
        self._goto(self._x, float(y))

    def setheading(self, to_angle):
        target = self._from_user_angle(to_angle)
        if self.screen._mode == "logo":
            target = 90 - target
        diff = (target - self._heading + 180) % 360 - 180
        self._rotate(diff)

    seth = setheading

    def home(self):
        self.goto(0, 0)
        self.setheading(0 if self.screen._mode != "logo" else 0)

    def circle(self, radius, extent=None, steps=None):
        speed = self._speed
        if extent is None:
            extent = self._degrees
        ext = self._from_user_angle(extent)
        if steps is None:
            frac = abs(ext) / 360
            steps = 1 + int(min(11 + abs(radius) / 6.0, 59.0) * frac)
        w = ext / steps
        w2 = 0.5 * w
        length = 2.0 * radius * math.sin(math.radians(w2))
        if radius < 0:
            length, w, w2 = -length, -w, -w2
        self._rotate(w2, animate=False)
        for _ in range(steps):
            self._speed = speed
            self.forward(length)
            self._rotate(w, animate=False)
        self._rotate(-w2, animate=False)
        self._speed = speed

    def dot(self, size=None, *color):
        if size is None or isinstance(size, (str, tuple)):
            if size is not None:
                color = (size,) + color
            size = max(self._pensize + 4, 2 * self._pensize)
        c = _color_str(self.screen, color) if color else self._pencolor
        self.screen._add({"kind": "dot", "pos": (self._x, self._y), "size": float(size), "color": c, "owner": self})
        self.screen._draw_turtles()

    def stamp(self):
        item = self.screen._add({"kind": "stamp", "turtle_state": self._shape_state(), "owner": self})
        sid = id(item)
        item["id"] = sid
        self._stamps.append(sid)
        return sid

    def clearstamp(self, stampid):
        self.screen._items = [i for i in self.screen._items if i.get("id") != stampid]
        if stampid in self._stamps:
            self._stamps.remove(stampid)
        self.screen._redraw()

    def clearstamps(self, n=None):
        ids = self._stamps if n is None else (self._stamps[:n] if n >= 0 else self._stamps[n:])
        for sid in list(ids):
            self.clearstamp(sid)

    def write(self, arg, move=False, align="left", font=("Arial", 8, "normal")):
        family, size = font[0], int(font[1]) if len(font) > 1 else 8
        style = font[2] if len(font) > 2 else "normal"
        px = size * 4 / 3
        weight = "bold" if "bold" in str(style) else "normal"
        italic = "italic" if "italic" in str(style) else "normal"
        css = f"{italic} {weight} {px}px '{family}', sans-serif"
        self.screen._add({"kind": "text", "pos": (self._x, self._y), "text": str(arg), "align": align, "font": css,
                          "size": px, "color": self._pencolor, "owner": self})
        if move:
            ctx = self.screen._ctx
            ctx.font = css
            self.forward(ctx.measureText(str(arg)).width)

    # -- Zustand abfragen --

    def position(self):
        return Vec2D(round(self._x, 10), round(self._y, 10))

    pos = position

    def xcor(self):
        return round(self._x, 10)

    def ycor(self):
        return round(self._y, 10)

    def heading(self):
        h = self._heading
        if self.screen._mode == "logo":
            h = (90 - h) % 360
        return round(self._to_user_angle(h), 10) % self._degrees

    def towards(self, x, y=None):
        if y is None:
            if isinstance(x, RawTurtle):
                x, y = x._x, x._y
            else:
                x, y = x
        a = math.degrees(math.atan2(y - self._y, x - self._x)) % 360
        if self.screen._mode == "logo":
            a = (90 - a) % 360
        return self._to_user_angle(a)

    def distance(self, x, y=None):
        if y is None:
            if isinstance(x, RawTurtle):
                x, y = x._x, x._y
            else:
                x, y = x
        return math.hypot(x - self._x, y - self._y)

    def degrees(self, fullcircle=360.0):
        self._degrees = float(fullcircle)

    def radians(self):
        self._degrees = 2 * math.pi

    # -- Stift --

    def pendown(self):
        self._pendown = True

    pd = down = pendown

    def penup(self):
        self._pendown = False
        self._line_item = None

    pu = up = penup

    def isdown(self):
        return self._pendown

    def pensize(self, width=None):
        if width is None:
            return self._pensize
        self._pensize = float(width)

    width = pensize

    def speed(self, speed=None):
        if speed is None:
            return self._speed
        if isinstance(speed, str):
            speed = _SPEEDS.get(speed, 6)
        speed = float(speed)
        self._speed = int(round(speed)) if 0.5 < speed < 10.5 else 0

    def pencolor(self, *args):
        if not args:
            return self._pencolor_arg
        self._pencolor = _color_str(self.screen, args)
        self._pencolor_arg = args[0] if len(args) == 1 else tuple(args)
        self.screen._draw_turtles()

    def fillcolor(self, *args):
        if not args:
            return self._fillcolor_arg
        self._fillcolor = _color_str(self.screen, args)
        self._fillcolor_arg = args[0] if len(args) == 1 else tuple(args)
        self.screen._draw_turtles()

    def color(self, *args):
        if not args:
            return self._pencolor_arg, self._fillcolor_arg
        if len(args) == 1:
            self.pencolor(args[0])
            self.fillcolor(args[0])
        elif len(args) == 2:
            self.pencolor(args[0])
            self.fillcolor(args[1])
        elif len(args) == 3:
            self.pencolor(*args)
            self.fillcolor(*args)
        else:
            self.pencolor(args[:3])
            self.fillcolor(args[3:6])

    def pen(self, pen=None, **pendict):
        state = {"shown": self._visible, "pendown": self._pendown, "pencolor": self._pencolor_arg,
                 "fillcolor": self._fillcolor_arg, "pensize": self._pensize, "speed": self._speed,
                 "resizemode": "noresize", "stretchfactor": self._stretch, "outline": self._outline, "tilt": 0}
        if pen is None and not pendict:
            return state
        for k, v in {**(pen or {}), **pendict}.items():
            if k == "shown":
                self.showturtle() if v else self.hideturtle()
            elif k == "pendown":
                self.pendown() if v else self.penup()
            elif k == "pencolor":
                self.pencolor(v)
            elif k == "fillcolor":
                self.fillcolor(v)
            elif k == "pensize":
                self.pensize(v)
            elif k == "speed":
                self.speed(v)
            elif k == "stretchfactor":
                self._stretch = tuple(v)
            elif k == "outline":
                self._outline = v

    # -- Füllen --

    def filling(self):
        return self._filling

    def begin_fill(self):
        self._filling = True
        self._fill_pts = [(self._x, self._y)]
        self._fill_item = {"kind": "fill_placeholder", "owner": self}
        self.screen._items.append(self._fill_item)
        self._line_item = None

    def end_fill(self):
        if not self._filling:
            return
        self._filling = False
        item = self._fill_item
        if item is not None and len(self._fill_pts) > 2:
            item.update(kind="fill", pts=list(self._fill_pts), color=self._fillcolor)
            self.screen._redraw()
        elif item in self.screen._items:
            self.screen._items.remove(item)
        self._fill_item = None
        self._fill_pts = []
        self._line_item = None

    # -- Aussehen --

    def showturtle(self):
        self._visible = True
        self.screen._draw_turtles()

    st = showturtle

    def hideturtle(self):
        self._visible = False
        self.screen._draw_turtles()

    ht = hideturtle

    def isvisible(self):
        return self._visible

    def shape(self, name=None):
        if name is None:
            return self._shape
        if name not in self.screen._shapes:
            raise TurtleGraphicsError(f"There is no shape named {name}")
        self._shape = name
        self.screen._draw_turtles()

    def shapesize(self, stretch_wid=None, stretch_len=None, outline=None):
        if stretch_wid is None and stretch_len is None and outline is None:
            return self._stretch[0], self._stretch[1], self._outline
        if stretch_wid is not None:
            self._stretch = (float(stretch_wid), float(stretch_len if stretch_len is not None else stretch_wid))
        elif stretch_len is not None:
            self._stretch = (self._stretch[0], float(stretch_len))
        if outline is not None:
            self._outline = outline
        self.screen._draw_turtles()

    turtlesize = shapesize

    def resizemode(self, rmode=None):
        return "noresize" if rmode is None else None

    def shearfactor(self, shear=None):
        return 0.0

    def tilt(self, angle):
        pass

    def tiltangle(self, angle=None):
        return 0.0

    settiltangle = tiltangle

    def shapetransform(self, *a):
        return (1, 0, 0, 1)

    def get_shapepoly(self):
        return self.screen._shapes[self._shape]._data

    # -- Aufräumen --

    def clear(self):
        self.screen._items = [i for i in self.screen._items if i.get("owner") is not self]
        self._line_item = None
        self.screen._redraw()

    def reset(self):
        self.clear()
        shape, visible = self._shape, self._visible
        self._reset_state()
        self._shape, self._visible = shape, visible
        self.screen._draw_turtles()

    def undo(self):
        pass

    def setundobuffer(self, size):
        pass

    def undobufferentries(self):
        return 0

    # -- Ereignisse --

    def onclick(self, fun, btn=1, add=None):
        if fun is None:
            self._click.pop(btn, None)
        else:
            self._click[btn] = fun

    def ondrag(self, fun, btn=1, add=None):
        self._drag_fn = fun

    def onrelease(self, fun, btn=1, add=None):
        self._release = fun

    # -- Sonstiges --

    def getscreen(self):
        return self.screen

    def getturtle(self):
        return self

    getpen = getturtle

    def clone(self):
        t = type(self).__new__(type(self))
        t.__dict__.update(self.__dict__)
        t._stamps = []
        t._click = dict(self._click)
        t._line_item = None
        self.screen._turtles.append(t)
        self.screen._draw_turtles()
        return t

    def hideturtle_all(self):
        pass

    def __repr__(self):
        return f"<turtle.Turtle object at {hex(id(self))}>"


class Turtle(RawTurtle):
    def __init__(self, shape="classic", undobuffersize=1000, visible=True):
        super().__init__(Screen(), shape=shape, undobuffersize=undobuffersize, visible=visible)


RawPen = RawTurtle
Pen = Turtle

# ---------------------------------------------------------------------------
# Funktionen auf Modulebene (benutzen eine Standard-Turtle bzw. den Screen)
# ---------------------------------------------------------------------------

_pen: Turtle | None = None


def getturtle():
    global _pen
    if _pen is None or _pen.screen is not Screen() or _pen not in Screen()._turtles:
        _pen = Turtle()
    return _pen


getpen = getturtle

_TURTLE_METHODS = [
    "back", "backward", "begin_fill", "bk", "circle", "clear", "clearstamp", "clearstamps", "clone", "color",
    "degrees", "distance", "dot", "down", "end_fill", "fd", "fillcolor", "filling", "forward", "get_shapepoly",
    "getscreen", "goto", "heading", "hideturtle", "home", "ht", "isdown", "isvisible", "left", "lt", "ondrag",
    "onrelease", "pd", "pen", "pencolor", "pendown", "pensize", "penup", "pos", "position", "pu", "radians",
    "right", "reset", "resizemode", "rt", "seth", "setheading", "setpos", "setposition", "settiltangle",
    "setundobuffer", "setx", "sety", "shape", "shapesize", "shapetransform", "shearfactor", "showturtle", "speed",
    "st", "stamp", "teleport", "tilt", "tiltangle", "towards", "turtlesize", "undo", "undobufferentries", "up",
    "width", "write", "xcor", "ycor",
]
_SCREEN_METHODS = [
    "addshape", "bgcolor", "bgpic", "bye", "clearscreen", "colormode", "delay", "exitonclick", "getcanvas",
    "getshapes", "listen", "mainloop", "mode", "numinput", "onkey", "onkeypress", "onkeyrelease", "onscreenclick",
    "ontimer", "register_shape", "resetscreen", "screensize", "setup", "setworldcoordinates", "textinput", "title",
    "tracer", "turtles", "update", "window_height", "window_width", "done",
]


def _make_turtle_func(name):
    def func(*args, **kwargs):
        return getattr(getturtle(), name)(*args, **kwargs)

    func.__name__ = name
    return func


def _make_screen_func(name):
    def func(*args, **kwargs):
        return getattr(Screen(), name)(*args, **kwargs)

    func.__name__ = name
    return func


for _name in _TURTLE_METHODS:
    globals()[_name] = _make_turtle_func(_name)
    __all__.append(_name)
for _name in _SCREEN_METHODS:
    globals()[_name] = _make_screen_func(_name)
    __all__.append(_name)


def onclick(fun, btn=1, add=None):
    """Auf Modulebene gilt onclick für die Standard-Turtle (wie im Original)."""
    getturtle().onclick(fun, btn, add)


__all__ += ["onclick", "getturtle", "getpen"]


def _flush():
    s = _Screen._instance
    if s is not None:
        s._draw_turtles()


def _px_reset():
    global _pen
    s = _Screen._instance
    if s is not None:
        s.bye()
        try:
            s._wrap.remove()
        except Exception:
            pass
    _Screen._instance = None
    _pen = None


def _px_finish():
    _flush()
