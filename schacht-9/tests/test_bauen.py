"""Tests für bauen.py ohne Netz: Teil-Download per Bereichsanfragen und Versionsprüfung.

    python3 schacht-9/tests/test_bauen.py
"""

import io
import os
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bauen  # noqa: E402


class _Bereiche(BaseHTTPRequestHandler):
    """Kleiner Server, der wie GitHub Teilstücke (HTTP 206) liefert."""

    daten = b""
    anfragen = 0

    def do_GET(self):  # noqa: N802
        type(self).anfragen += 1
        von, bis = self.headers["Range"].split("=")[1].split("-")
        von, bis = int(von), min(int(bis), len(self.daten) - 1)
        stueck = self.daten[von:bis + 1]
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {von}-{bis}/{len(self.daten)}")
        self.send_header("Content-Length", str(len(stueck)))
        self.end_headers()
        self.wfile.write(stueck)

    def log_message(self, *args):
        pass


class BauenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        puffer = io.BytesIO()
        cls.vorlage = os.urandom(3 * 1024 * 1024) + b"ende"
        with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("templates/windows_release_x86_64.exe", os.urandom(9 * 1024 * 1024))
            z.writestr("templates/" + bauen.VORLAGE, cls.vorlage)
            z.writestr("templates/version.txt", "4.7.2.stable")
        _Bereiche.daten = puffer.getvalue()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Bereiche)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/vorlagen.tpz"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt = os.environ.get("XDG_DATA_HOME")
        os.environ["XDG_DATA_HOME"] = self.tmp.name

    def tearDown(self):
        if self.alt is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = self.alt
        self.tmp.cleanup()

    def test_ferndatei_liest_wie_eine_datei(self):
        f = bauen.FernDatei(self.url)
        self.assertEqual(f.groesse, len(_Bereiche.daten))
        f.seek(-4, io.SEEK_END)
        self.assertEqual(f.read(4), _Bereiche.daten[-4:])
        f.seek(10)
        self.assertEqual(f.read(5), _Bereiche.daten[10:15])

    def test_vorlage_holt_nur_den_linux_teil(self):
        _Bereiche.anfragen = 0
        ziel = bauen.vorlage_holen(self.url)
        self.assertEqual(ziel.read_bytes(), self.vorlage)
        self.assertTrue(os.access(ziel, os.X_OK))
        self.assertEqual((ziel.parent / "version.txt").read_text(), "4.7.2.stable")
        # Das Archiv ist ~12 MB groß, geladen werden nur Verzeichnis und Linux-Vorlage in wenigen Blöcken.
        self.assertLess(_Bereiche.anfragen, 8)

    def test_vorhandene_vorlage_wird_nicht_neu_geladen(self):
        ziel = bauen.vorlagen_ordner() / bauen.VORLAGE
        ziel.parent.mkdir(parents=True)
        ziel.write_bytes(b"schon da")
        _Bereiche.anfragen = 0
        bauen.vorlage_holen(self.url)
        self.assertEqual(_Bereiche.anfragen, 0)
        self.assertEqual(ziel.read_bytes(), b"schon da")

    def test_falsche_godot_version_zaehlt_nicht(self):
        skript = Path(self.tmp.name) / "godot"
        skript.write_text("#!/bin/sh\necho 4.3.stable.official.77dcf97d8\n")
        skript.chmod(0o755)
        self.assertFalse(bauen._passt(str(skript)))
        skript.write_text("#!/bin/sh\necho 4.7.2.stable.official.abc\n")
        self.assertTrue(bauen._passt(str(skript)))
        self.assertFalse(bauen._passt(None))
        self.assertFalse(bauen._passt(str(Path(self.tmp.name) / "gibts-nicht")))


if __name__ == "__main__":
    unittest.main()
