"""Einfache Eingabedialoge über den Browser."""

import js


def _ask(title, prompt, initialvalue=None):
    value = js.prompt(f"{title}\n\n{prompt}" if title else str(prompt), "" if initialvalue is None else str(initialvalue))
    return None if value is None or type(value).__name__ == "JsNull" else str(value)


def askstring(title, prompt, **kw):
    return _ask(title, prompt, kw.get("initialvalue"))


def askinteger(title, prompt, **kw):
    while True:
        value = _ask(title, prompt, kw.get("initialvalue"))
        if value is None:
            return None
        try:
            number = int(value.strip())
        except ValueError:
            js.alert("Bitte eine ganze Zahl eingeben.")
            continue
        if kw.get("minvalue") is not None and number < kw["minvalue"]:
            js.alert(f"Mindestens {kw['minvalue']}.")
            continue
        if kw.get("maxvalue") is not None and number > kw["maxvalue"]:
            js.alert(f"Höchstens {kw['maxvalue']}.")
            continue
        return number


def askfloat(title, prompt, **kw):
    while True:
        value = _ask(title, prompt, kw.get("initialvalue"))
        if value is None:
            return None
        try:
            return float(value.strip().replace(",", "."))
        except ValueError:
            js.alert("Bitte eine Zahl eingeben.")


class Dialog:
    def __init__(self, parent, title=None):
        self.parent = parent
        self.result = None
        self.body(None)
        self.apply()

    def body(self, master):
        pass

    def buttonbox(self):
        pass

    def validate(self):
        return 1

    def apply(self):
        pass


class SimpleDialog:
    def __init__(self, master, text="", buttons=(), default=None, cancel=None, title=None, class_=None):
        self.text, self.buttons, self.default = text, list(buttons), default

    def go(self):
        if len(self.buttons) <= 1:
            js.alert(self.text)
            return 0
        return 0 if js.confirm(f"{self.text}\n\nOK = {self.buttons[0]}, Abbrechen = {self.buttons[1]}") else 1
