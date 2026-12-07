"""Tests für installieren.py – laufen in einem temporären HOME, ändern also nichts am echten System.

    python3 schacht-9/tests/test_installieren.py
"""

import io
import os
import stat
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import installieren  # noqa: E402


class InstallierenTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / "Desktop").mkdir()
        self.alt = {k: os.environ.get(k) for k in ("HOME", "XDG_DATA_HOME", "PATH")}
        os.environ["HOME"] = str(self.home)
        os.environ.pop("XDG_DATA_HOME", None)
        os.environ["PATH"] = ""  # kein xdg-user-dir/gio aus dem echten System
        self.alt_hier = installieren.HIER
        installieren.HIER = self.home / "repo"  # nie den echten Repo-Ordner (mit build/) durchsuchen
        installieren.HIER.mkdir()
        self.alt_cwd = os.getcwd()
        os.chdir(self.home)
        self.quelle = self.home / "paket"
        self.quelle.mkdir()
        (self.quelle / installieren.PROGRAMM).write_bytes(b"\x7fELF test")
        (self.quelle / installieren.SYMBOL).write_text("<svg/>")

    def tearDown(self):
        installieren.HIER = self.alt_hier
        os.chdir(self.alt_cwd)
        for k, v in self.alt.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def still(self, *args):
        with redirect_stdout(io.StringIO()) as out:
            code = installieren.main(list(args))
        return code, out.getvalue()

    def test_installieren_legt_app_und_symbole_an(self):
        code, _ = self.still(str(self.quelle))
        self.assertEqual(code, 0)
        programm = self.home / ".local/share/schacht-9/app" / installieren.PROGRAMM
        self.assertTrue(programm.is_file())
        self.assertTrue(programm.stat().st_mode & stat.S_IXUSR)
        menue = self.home / ".local/share/applications/schacht-9.desktop"
        self.assertIn(f'Exec="{programm}"', menue.read_text())
        self.assertTrue((self.home / "Desktop/schacht-9.desktop").is_file())

    def test_zweimal_installieren_geht(self):
        self.still(str(self.quelle))
        code, _ = self.still(str(self.quelle))
        self.assertEqual(code, 0)

    def test_aus_zip_installieren(self):
        z = self.home / "schacht-9.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.write(self.quelle / installieren.PROGRAMM, "schacht-9/" + installieren.PROGRAMM)
        code, _ = self.still(str(z))
        self.assertEqual(code, 0)
        self.assertTrue((self.home / ".local/share/schacht-9/app" / installieren.PROGRAMM).is_file())

    def test_entfernen_behaelt_spielstaende(self):
        self.still(str(self.quelle))
        spielstand = self.home / ".local/share/schacht-9/spielstand.cfg"
        spielstand.write_text("x")
        code, ausgabe = self.still("--entfernen")
        self.assertEqual(code, 0)
        self.assertFalse((self.home / ".local/share/schacht-9/app").exists())
        self.assertFalse((self.home / ".local/share/applications/schacht-9.desktop").exists())
        self.assertFalse((self.home / "Desktop/schacht-9.desktop").exists())
        self.assertTrue(spielstand.exists())
        self.assertIn("entfernt", ausgabe)

    def test_entfernen_ohne_installation(self):
        code, ausgabe = self.still("--entfernen")
        self.assertEqual(code, 0)
        self.assertIn("nicht installiert", ausgabe)

    def test_fehlende_quelle_meldet_verstaendlich(self):
        with self.assertRaises(SystemExit) as e:
            self.still(str(self.home / "gibts-nicht"))
        self.assertIn("Keine App gefunden", str(e.exception))


    def zip_bauen(self, ziel: Path) -> Path:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(ziel, "w") as f:
            f.write(self.quelle / installieren.PROGRAMM, "schacht-9/" + installieren.PROGRAMM)
            f.write(self.quelle / installieren.SYMBOL, "schacht-9/" + installieren.SYMBOL)
        return ziel

    def test_findet_zip_im_download_ordner_ohne_angabe(self):
        self.zip_bauen(self.home / "Downloads" / "schacht-9.zip")
        code, ausgabe = self.still()
        self.assertEqual(code, 0)
        self.assertIn("Downloads", ausgabe)
        self.assertTrue((self.home / ".local/share/schacht-9/app" / installieren.PROGRAMM).is_file())

    def test_nimmt_die_neueste_zip(self):
        alt = self.zip_bauen(self.home / "Downloads" / "schacht-9.zip")
        neu = self.zip_bauen(self.home / "Herunterladen" / "schacht-9 (1).zip")
        os.utime(alt, (1_000_000, 1_000_000))
        code, ausgabe = self.still()
        self.assertEqual(code, 0)
        self.assertIn("Herunterladen", ausgabe)

    def test_zwischenordner_wird_aufgeraeumt(self):
        z = self.zip_bauen(self.home / "Downloads" / "schacht-9.zip")
        vorher = set(Path(tempfile.gettempdir()).glob("schacht-9-*"))
        self.still(str(z))
        self.assertEqual(set(Path(tempfile.gettempdir()).glob("schacht-9-*")), vorher)

    def test_ohne_app_im_repo_nennt_zip_und_bauen(self):
        (installieren.HIER / "spiel").mkdir()
        (installieren.HIER / "spiel" / "project.godot").write_text("")
        (installieren.HIER / "bauen.py").write_text("")
        alt_stdin = sys.stdin
        sys.stdin = io.StringIO("")  # kein Terminal: nicht nachfragen
        try:
            with self.assertRaises(SystemExit) as e:
                self.still()
        finally:
            sys.stdin = alt_stdin
        self.assertIn("schacht-9.zip", str(e.exception))
        self.assertIn("--bauen", str(e.exception))

    def test_ohne_app_ausserhalb_des_repos_kein_bauen_hinweis(self):
        with self.assertRaises(SystemExit) as e:
            self.still()
        self.assertIn("Keine App gefunden", str(e.exception))
        self.assertNotIn("--bauen", str(e.exception))


if __name__ == "__main__":
    unittest.main()
