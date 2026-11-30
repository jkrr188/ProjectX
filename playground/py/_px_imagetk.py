"""Ersatz für PIL.ImageTk: wandelt PIL-Bilder in Bilder für das nachgebaute tkinter."""

import base64
import io

import tkinter


class PhotoImage(tkinter.PhotoImage):
    def __init__(self, image=None, size=None, **kw):
        if image is not None and not isinstance(image, str) and hasattr(image, "save"):
            buf = io.BytesIO()
            img = image if image.mode in ("RGB", "RGBA", "L", "LA", "P") else image.convert("RGBA")
            img.save(buf, format="PNG")
            kw["data"] = base64.b64encode(buf.getvalue()).decode()
            kw.setdefault("width", image.width)
            kw.setdefault("height", image.height)
            self._pil = image
        super().__init__(**kw)

    def paste(self, image, box=None):
        self.__init__(image)


BitmapImage = PhotoImage


def getimage(photo):
    return getattr(photo, "_pil", None)
