"""ScrolledText: ein Text-Widget, das selbst scrollt."""

from tkinter import Frame, Text


class ScrolledText(Text):
    def __init__(self, master=None, **kw):
        super().__init__(master, **kw)
        self.frame = self
        self.vbar = None


__all__ = ["ScrolledText"]
