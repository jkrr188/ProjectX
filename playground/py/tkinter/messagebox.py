"""Meldungsfenster – nutzt die Dialoge des Browsers."""

import js

ERROR, INFO, QUESTION, WARNING = "error", "info", "question", "warning"
ABORTRETRYIGNORE, OK, OKCANCEL, RETRYCANCEL, YESNO, YESNOCANCEL = (
    "abortretryignore", "ok", "okcancel", "retrycancel", "yesno", "yesnocancel")
ABORT, RETRY, IGNORE, CANCEL, YES, NO = "abort", "retry", "ignore", "cancel", "yes", "no"


def _text(title, message, icon=""):
    head = f"{icon} {title}".strip() if title else icon
    return f"{head}\n\n{message}" if head else str(message or "")


def showinfo(title=None, message=None, **options):
    js.alert(_text(title, message, "ℹ️"))
    return OK


def showwarning(title=None, message=None, **options):
    js.alert(_text(title, message, "⚠️"))
    return OK


def showerror(title=None, message=None, **options):
    js.alert(_text(title, message, "❌"))
    return OK


def askquestion(title=None, message=None, **options):
    return YES if js.confirm(_text(title, message, "❓")) else NO


def askokcancel(title=None, message=None, **options):
    return bool(js.confirm(_text(title, message, "❓")))


def askyesno(title=None, message=None, **options):
    return bool(js.confirm(_text(title, message, "❓") + "\n\n(OK = Ja, Abbrechen = Nein)"))


def askyesnocancel(title=None, message=None, **options):
    return bool(js.confirm(_text(title, message, "❓") + "\n\n(OK = Ja, Abbrechen = Nein)"))


def askretrycancel(title=None, message=None, **options):
    return bool(js.confirm(_text(title, message, "🔁") + "\n\n(OK = Wiederholen)"))


class Message:
    def __init__(self, master=None, **options):
        self.options = options

    def show(self, **options):
        opts = {**self.options, **options}
        return showinfo(opts.get("title"), opts.get("message"))
