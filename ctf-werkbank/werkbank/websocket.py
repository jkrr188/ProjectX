"""WebSocket (RFC 6455), so viel wie das Terminal braucht – nur Standardbibliothek."""

from __future__ import annotations

import base64
import hashlib
import struct
import threading

_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
GRENZE = 1 << 20  # größte Nachricht vom Browser

TEXT, BINAER, ENDE, PING, PONG = 0x1, 0x2, 0x8, 0x9, 0xA


class Zu(Exception):
    """Die Verbindung ist beendet."""


def antwort_schluessel(schluessel: str) -> str:
    return base64.b64encode(hashlib.sha1((schluessel + _GUID).encode()).digest()).decode()


def rahmen(daten: bytes, opcode: int) -> bytes:
    """Ein unmaskierter Rahmen vom Server zum Browser."""
    kopf = bytes([0x80 | opcode])
    n = len(daten)
    if n < 126:
        kopf += bytes([n])
    elif n < 1 << 16:
        kopf += bytes([126]) + struct.pack(">H", n)
    else:
        kopf += bytes([127]) + struct.pack(">Q", n)
    return kopf + daten


class Verbindung:
    """Eine offene WebSocket-Verbindung über die Dateien des HTTP-Handlers."""

    def __init__(self, rfile, wfile):
        self._r = rfile
        self._w = wfile
        self._sperre = threading.Lock()
        self.offen = True

    def _lesen(self, n: int) -> bytes:
        daten = self._r.read(n)
        if daten is None or len(daten) < n:
            raise Zu()
        return daten

    def _rahmen_lesen(self) -> tuple[bool, int, bytes]:
        b1, b2 = self._lesen(2)
        fertig, opcode = bool(b1 & 0x80), b1 & 0x0F
        if not b2 & 0x80:
            raise Zu()  # Browser müssen maskieren
        n = b2 & 0x7F
        if n == 126:
            n = struct.unpack(">H", self._lesen(2))[0]
        elif n == 127:
            n = struct.unpack(">Q", self._lesen(8))[0]
        if n > GRENZE:
            raise Zu()
        maske = self._lesen(4)
        roh = self._lesen(n)
        # XOR über große Ganzzahlen ist viel schneller als Byte für Byte
        schluessel = (maske * (n // 4 + 1))[:n]
        daten = (int.from_bytes(roh, "big") ^ int.from_bytes(schluessel, "big")).to_bytes(n, "big") if n else b""
        return fertig, opcode, daten

    def empfangen(self) -> tuple[int, bytes]:
        """Nächste Nachricht als (TEXT oder BINAER, Daten). Wirft Zu, wenn der Browser schließt."""
        teile: list[bytes] = []
        art = 0
        try:
            while True:
                fertig, opcode, daten = self._rahmen_lesen()
                if opcode == ENDE:
                    self.schliessen()
                    raise Zu()
                if opcode == PING:
                    self._senden(daten, PONG)
                    continue
                if opcode == PONG:
                    continue
                if opcode in (TEXT, BINAER):
                    art, teile = opcode, [daten]
                elif opcode == 0 and art:
                    teile.append(daten)
                    if sum(map(len, teile)) > GRENZE:
                        raise Zu()
                else:
                    raise Zu()
                if fertig:
                    return art, b"".join(teile)
        except (OSError, ValueError):
            self.offen = False
            raise Zu() from None

    def _senden(self, daten: bytes, opcode: int) -> None:
        if not self.offen:
            raise Zu()
        try:
            with self._sperre:
                self._w.write(rahmen(daten, opcode))
                self._w.flush()
        except (OSError, ValueError):
            self.offen = False
            raise Zu() from None

    def senden_bytes(self, daten: bytes) -> None:
        self._senden(daten, BINAER)

    def senden_text(self, text: str) -> None:
        self._senden(text.encode("utf-8"), TEXT)

    def schliessen(self) -> None:
        if self.offen:
            try:
                self._senden(b"", ENDE)
            except Zu:
                pass
            self.offen = False
