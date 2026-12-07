"""Tests für den Server der CTF-Werkbank: python3 tests/test_werkbank.py (nur Standardbibliothek)."""

from __future__ import annotations

import base64
import contextlib
import http.client
import io
import json
import os
import socket
import struct
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import starten  # noqa: E402
import werkbank  # noqa: E402
from werkbank import assistent, netz, paket, scan, server, system, verbinden, vorlagen, websocket, werkzeugkasten, writeup  # noqa: E402
from werkbank.speicher import Fehler, Speicher  # noqa: E402
from werkbank.terminal import Sitzung, Verwaltung  # noqa: E402


def claude_stub(ordner: Path, zeilen: list[str], code: int = 0, stderr: str = "") -> str:
    """Ein gefälschtes „claude", das feste stream-json-Zeilen ausgibt (für die Tests)."""
    datei = ordner / "claude-stub"
    rumpf = "\n".join(f"print({z!r}, flush=True)" for z in zeilen)
    datei.write_text("#!/usr/bin/env python3\nimport sys\n" + rumpf
                     + (f"\nsys.stderr.write({stderr!r})" if stderr else "") + f"\nsys.exit({code})\n")
    datei.chmod(0o755)
    return str(datei)


def ohne_claude():
    """Tut so, als wäre Claude Code nirgends installiert – weder im Pfad noch an den üblichen Orten."""
    stapel = contextlib.ExitStack()
    stapel.enter_context(mock.patch.dict(os.environ, {"CTF_WERKBANK_CLAUDE": ""}, clear=False))
    stapel.enter_context(mock.patch("werkbank.assistent.shutil.which", return_value=None))
    stapel.enter_context(mock.patch("werkbank.assistent._orte", return_value=[]))
    return stapel


_schlafen = time.sleep  # der echte, auch wenn ein Test time.sleep ersetzt


def warten(bedingung, frist: float = 8.0) -> bool:
    ende = time.monotonic() + frist
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.03)
    return False


class MitOrdner(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)


# ---------------------------------------------------------------------------

class VorlagenTest(unittest.TestCase):
    def test_jede_vorlage_laesst_sich_bauen(self):
        for eintrag in vorlagen.liste():
            spiel = vorlagen.bauen(eintrag["kennung"])
            self.assertIsNotNone(spiel, eintrag["kennung"])
            self.assertTrue(spiel["name"] and spiel["beschreibung"])
        self.assertIsNone(vorlagen.bauen("gibt-es-nicht"))

    def test_bandit(self):
        spiel = vorlagen.bauen("bandit")
        self.assertEqual(len(spiel["ziele"]), 34)
        erstes = spiel["ziele"][0]
        self.assertEqual((erstes["host"], erstes["port"], erstes["benutzer"], erstes["passwort"]),
                         ("bandit.labs.overthewire.org", 2220, "bandit0", "bandit0"))
        self.assertEqual(spiel["ziele"][12]["benutzer"], "bandit12")
        self.assertEqual(spiel["ziele"][12]["passwort"], "")
        self.assertFalse(spiel["scan"])

    def test_natas_ist_web(self):
        ziel = vorlagen.bauen("natas")["ziele"][7]
        self.assertEqual((ziel["host"], ziel["verbindung"], ziel["benutzer"]), ("natas7.natas.labs.overthewire.org", "web", "natas7"))

    def test_sonderfaelle_ohne_ssh_in_level_0(self):
        self.assertEqual(vorlagen.bauen("krypton")["ziele"][0]["verbindung"], "keine")
        vortex = vorlagen.bauen("vortex")["ziele"]
        self.assertEqual((vortex[0]["verbindung"], vortex[0]["port"]), ("nc", 5842))
        self.assertEqual((vortex[1]["verbindung"], vortex[1]["port"], vortex[1]["benutzer"]), ("ssh", 2228, "vortex1"))


class SpeicherTest(MitOrdner):
    def test_kette_gibt_passwort_weiter_und_loest(self):
        s = Speicher(self.ordner)
        spiel = s.spiel_anlegen("bandit")
        drei, vier = spiel["ziele"][3], spiel["ziele"][4]
        spiel = s.ziel_aendern(drei["id"], {"flags": [{"name": "Passwort für Level 4", "wert": "  abc123  "}]})
        self.assertEqual(spiel["ziele"][4]["passwort"], "abc123")
        self.assertTrue(spiel["ziele"][3]["geloest"])
        self.assertFalse(spiel["ziele"][4]["geloest"])
        # Notizen ändern rührt die Kette nicht an
        s.ziel_aendern(vier["id"], {"passwort": "selbst getippt"})
        spiel = s.ziel_aendern(drei["id"], {"notizen": "cat readme"})
        self.assertEqual(spiel["ziele"][4]["passwort"], "selbst getippt")

    def test_kette_nur_einmal(self):
        s = Speicher(self.ordner)
        s.spiel_anlegen("bandit")
        with self.assertRaises(Fehler):
            s.spiel_anlegen("bandit")

    def test_raum_ist_erst_mit_allen_flags_geloest(self):
        s = Speicher(self.ordner)
        spiel = s.spiel_anlegen("tryhackme")
        spiel, ziel = s.ziel_anlegen(spiel["id"])
        self.assertEqual([f["name"] for f in ziel["flags"]], ["user.txt", "root.txt"])
        spiel = s.ziel_aendern(ziel["id"], {"flags": [{"name": "user.txt", "wert": "THM{a}"}, {"name": "root.txt", "wert": ""}]})
        self.assertFalse(spiel["ziele"][0]["geloest"])
        spiel = s.ziel_aendern(ziel["id"], {"flags": [{"name": "user.txt", "wert": "THM{a}"}, {"name": "root.txt", "wert": "THM{b}"}]})
        self.assertTrue(spiel["ziele"][0]["geloest"])
        spiel = s.ziel_aendern(ziel["id"], {"geloest": False})
        self.assertFalse(spiel["ziele"][0]["geloest"])

    def test_neues_level_setzt_die_kette_fort(self):
        s = Speicher(self.ordner)
        spiel = s.spiel_anlegen("leviathan")
        letztes = spiel["ziele"][-1]
        s.ziel_aendern(letztes["id"], {"flags": [{"name": "x", "wert": "geheim"}]})
        spiel, neu = s.ziel_anlegen(spiel["id"])
        self.assertEqual((neu["name"], neu["benutzer"], neu["port"], neu["passwort"]), ("Level 8", "leviathan8", 2223, "geheim"))

    def test_datei_ist_privat_und_bleibt(self):
        s = Speicher(self.ordner)
        spiel = s.spiel_anlegen("eigenes")
        s.ziel_anlegen(spiel["id"], "Mein Ziel")
        self.assertEqual(s.datei.stat().st_mode & 0o777, 0o600)
        wieder = Speicher(self.ordner)
        self.assertEqual(wieder.alles()["spiele"][0]["ziele"][0]["name"], "Mein Ziel")

    def test_kaputte_datei_wird_beiseitegelegt(self):
        (self.ordner / "daten.json").write_text("{kaputt", encoding="utf-8")
        s = Speicher(self.ordner)
        self.assertEqual(s.alles()["spiele"], [])
        self.assertTrue(list(self.ordner.glob("daten.kaputt-*.json")))

    def test_eingaben_werden_geprueft(self):
        s = Speicher(self.ordner)
        spiel = s.spiel_anlegen("eigenes")
        _, ziel = s.ziel_anlegen(spiel["id"])
        for felder in ({"port": 70000}, {"port": "abc"}, {"verbindung": "telnet"}, {"host": 12}, {"flags": "nein"}):
            with self.assertRaises(Fehler, msg=str(felder)):
                s.ziel_aendern(ziel["id"], felder)
        self.assertIsNone(s.ziel_aendern(ziel["id"], {"port": ""})["ziele"][0]["port"])
        with self.assertRaises(Fehler):
            s.ziel_aendern("00000000", {"name": "x"})

    def test_nur_die_letzten_scans_bleiben(self):
        s = Speicher(self.ordner)
        spiel = s.spiel_anlegen("eigenes")
        _, ziel = s.ziel_anlegen(spiel["id"])
        for n in range(8):
            spiel = s.scan_ablegen(ziel["id"], {"id": f"{n:08x}", "ports": []})
        scans = spiel["ziele"][0]["scans"]
        self.assertEqual(len(scans), 5)
        self.assertEqual(scans[0]["id"], "00000007")
        self.assertEqual(len(s.scan_loeschen(ziel["id"], "00000007")["ziele"][0]["scans"]), 4)


    def test_freie_scans_bleiben_begrenzt(self):
        sp = Speicher(self.ordner)
        for n in range(7):
            liste = sp.freien_scan_ablegen({"id": f"{n:08x}", "host": "127.0.0.1"})
        self.assertEqual(len(liste), 5)
        self.assertEqual(liste[0]["id"], "00000006")  # neueste zuerst
        rest = sp.freien_scan_loeschen("00000006")
        self.assertEqual(len(rest), 4)
        self.assertEqual(Speicher(self.ordner).alles().get("freie_scans", []), rest)  # bleibt gespeichert


class VerbindenTest(MitOrdner):
    def test_host_muss_ein_einzelner_rechner_sein(self):
        for gut in ("10.10.34.7", "bandit.labs.overthewire.org", "localhost", "::1", "saturn.picoctf.net", "mein_host"):
            self.assertTrue(verbinden.host_pruefen(gut))
        for schlecht in ("", " ", "-oProxyCommand=id", "10.0.0.0/24", "10.0.0.1-50", "a b", "host;id", "$(id)", "host,anderer",
                         "http://host", "a..b", "-", "host:22"):
            with self.assertRaises(Fehler, msg=schlecht):
                verbinden.host_pruefen(schlecht)

    def test_ssh_befehl(self):
        ziel = {"host": "bandit.labs.overthewire.org", "port": 2220, "benutzer": "bandit5", "passwort": "pw"}
        plan = verbinden.ssh(ziel, self.ordner)
        self.assertEqual(plan["argv"][:3], ["ssh", "-p", "2220"])
        self.assertEqual(plan["argv"][-1], "bandit5@bandit.labs.overthewire.org")
        self.assertIn(f"UserKnownHostsFile={self.ordner / 'known_hosts'}", plan["argv"])
        self.assertIn("StrictHostKeyChecking=accept-new", plan["argv"])
        self.assertEqual(plan["prompt"], "bandit5@bandit.labs.overthewire.org's password: ")
        self.assertEqual(plan["anzeige"], "ssh bandit5@bandit.labs.overthewire.org -p 2220")
        wechselnd = verbinden.ssh({**ziel, "host": "10.10.1.2", "port": None}, self.ordner, wechselnd=True)
        self.assertIn("UserKnownHostsFile=/dev/null", wechselnd["argv"])
        self.assertEqual(wechselnd["argv"][2], "22")

    def test_ssh_weist_gefaehrliche_teile_ab(self):
        for ziel in ({"host": "10.0.0.1", "benutzer": "-oProxyCommand=id"}, {"host": "-F/tmp/x", "benutzer": "a"},
                     {"host": "10.0.0.1", "benutzer": ""}, {"host": "10.0.0.1", "benutzer": "a b"}):
            with self.assertRaises(Fehler, msg=str(ziel)):
                verbinden.ssh(ziel, self.ordner)

    def test_netcat_und_adresse(self):
        plan = verbinden.nc({"host": "10.10.1.2", "port": 1337})
        self.assertEqual(plan["argv"][-2:], ["10.10.1.2", "1337"])
        self.assertEqual(verbinden.nc({"host": "10.10.1.2", "port": 1337}, 4444)["argv"][-1], "4444")
        with self.assertRaises(Fehler):
            verbinden.nc({"host": "10.10.1.2", "port": None})
        self.assertEqual(verbinden.adresse({"host": "natas3.natas.labs.overthewire.org", "port": 80}), "http://natas3.natas.labs.overthewire.org/")
        self.assertEqual(verbinden.adresse({"host": "10.10.1.2"}, 8080), "http://10.10.1.2:8080/")
        self.assertEqual(verbinden.adresse({"host": "10.10.1.2"}, 443), "https://10.10.1.2/")
        self.assertEqual(verbinden.adresse({"host": "::1"}, 8443), "https://[::1]:8443/")

    def test_frei_prueft_wie_ein_gespeichertes_ziel(self):
        ziel = verbinden.frei({"host": "10.10.1.2", "benutzer": "root", "port": "2222"})
        self.assertEqual((ziel["host"], ziel["benutzer"], ziel["port"]), ("10.10.1.2", "root", 2222))
        self.assertIsNone(verbinden.frei({"host": "10.10.1.2"})["port"])
        for schlecht in ({"host": "10.0.0.0/8"}, {"host": "a;b", "benutzer": "x"}, {"host": "10.0.0.1", "benutzer": "-o x"},
                         {"host": "10.0.0.1", "port": "99999"}, {"host": ""}):
            with self.assertRaises(Fehler, msg=str(schlecht)):
                verbinden.frei(schlecht)

    def test_installieren_nur_aus_der_eigenen_liste(self):
        with mock.patch("werkbank.verbinden.shutil.which", return_value="/usr/bin/x"):
            plan = verbinden.installieren(["nmap", "nmap", "steghide"], {"nmap", "steghide", "john"})
            self.assertEqual(plan["argv"], ["sudo", "apt", "install", "nmap", "steghide"])
            for schlecht in ([], ["nmap", "rm"], ["python3; rm -rf"], "nmap"):
                with self.assertRaises(Fehler, msg=str(schlecht)):
                    verbinden.installieren(schlecht, {"nmap", "steghide"})

    def test_vpn_braucht_eine_echte_datei(self):
        with mock.patch("werkbank.verbinden.shutil.which", return_value="/usr/bin/x"):
            with self.assertRaises(Fehler):
                verbinden.vpn("")
            with self.assertRaises(Fehler):
                verbinden.vpn(str(self.ordner / "fehlt.ovpn"))
            datei = self.ordner / "ich.ovpn"
            datei.write_text("client\n")
            self.assertEqual(verbinden.vpn(str(datei))["argv"], ["sudo", "openvpn", "--config", str(datei.resolve())])


NMAP_XML = """<?xml version="1.0"?>
<nmaprun scanner="nmap"><host><status state="up"/><address addr="10.10.34.7" addrtype="ipv4"/>
<ports>
<port protocol="tcp" portid="22"><state state="open"/><service name="ssh" product="OpenSSH" version="8.2p1" extrainfo="Ubuntu"/></port>
<port protocol="tcp" portid="80"><state state="open"/><service name="http" product="Apache httpd" version="2.4.41"/>
  <script id="http-title" output="Willkommen &amp; mehr"/></port>
<port protocol="tcp" portid="443"><state state="open"/><service name="http" tunnel="ssl"/></port>
<port protocol="tcp" portid="3306"><state state="filtered"/></port>
</ports></host></nmaprun>"""


class ScanTest(MitOrdner):
    def test_befehl(self):
        argv = scan.befehl("10.10.34.7", "gruendlich", True, "/tmp/x.xml")
        self.assertEqual(argv[0], "nmap")
        self.assertIn("-sC", argv)
        self.assertIn("-Pn", argv)
        self.assertEqual(argv[-2:], ["--", "10.10.34.7"])
        self.assertNotIn("-Pn", scan.befehl("10.10.34.7", "schnell", False, "/tmp/x.xml"))
        with self.assertRaises(Fehler):
            scan.befehl("10.10.34.0/24", "schnell", False, "/tmp/x.xml")
        with self.assertRaises(Fehler):
            scan.befehl("10.10.34.7", "laut", False, "/tmp/x.xml")

    def test_xml_lesen(self):
        ergebnis = scan.xml_lesen(NMAP_XML)
        self.assertTrue(ergebnis["erreichbar"])
        self.assertEqual(ergebnis["adresse"], "10.10.34.7")
        ports = {p["port"]: p for p in ergebnis["ports"]}
        self.assertEqual(ports[22]["version"], "OpenSSH 8.2p1 Ubuntu")
        self.assertEqual(ports[80]["skripte"], [{"name": "http-title", "ausgabe": "Willkommen & mehr"}])
        self.assertEqual(ports[443]["dienst"], "https")
        self.assertEqual((ports[3306]["zustand"], ports[3306]["dienst"]), ("filtered", ""))
        self.assertEqual(scan.xml_lesen("<nmaprun/>"), {"erreichbar": False, "adresse": "", "ports": []})

    def _lauscher(self) -> int:
        lauscher = socket.socket()
        lauscher.bind(("127.0.0.1", 0))
        lauscher.listen(8)
        self.addCleanup(lauscher.close)
        return lauscher.getsockname()[1]

    def test_schnellscan_findet_offenen_port(self):
        offen = self._lauscher()
        zu = socket.socket()
        zu.bind(("127.0.0.1", 0))
        geschlossen = zu.getsockname()[1]
        zu.close()
        ergebnis = scan.schnellscan("127.0.0.1", ports=(offen, geschlossen), frist=0.5)
        self.assertEqual([p["port"] for p in ergebnis["ports"]], [offen])

    def test_scanner_legt_ergebnis_ab_und_meldet(self):
        offen = self._lauscher()
        abgelegt, gemeldet = [], []
        scanner = scan.Scanner(lambda ziel_id, s: abgelegt.append((ziel_id, s)) or {"id": "spiel"},
                               lambda name, daten: gemeldet.append((name, daten)))
        with mock.patch("werkbank.scan.shutil.which", return_value=None), mock.patch("werkbank.scan.UEBLICHE_PORTS", (offen,)):
            lauf = scanner.starten("abcd0123", "127.0.0.1", "schnell")
            with self.assertRaises(Fehler):
                scanner.starten("abcd0123", "127.0.0.1", "schnell")  # für dasselbe Ziel läuft schon einer
            self.assertTrue(warten(lambda: abgelegt))
        ziel_id, ergebnis = abgelegt[0]
        self.assertEqual((ziel_id, ergebnis["id"], ergebnis["werkzeug"], ergebnis["fehler"]), ("abcd0123", lauf["id"], "eingebaut", ""))
        self.assertEqual([p["port"] for p in ergebnis["ports"]], [offen])
        self.assertTrue(warten(lambda: gemeldet and gemeldet[-1][1]["fertig"]))
        self.assertEqual(scanner.laufende(), [])

    def test_scanner_weist_bereiche_ab(self):
        scanner = scan.Scanner(lambda *a: None, lambda *a: None)
        with self.assertRaises(Fehler):
            scanner.starten("abcd0123", "10.10.0.0/16", "schnell")


class NetzTest(unittest.TestCase):
    def _server(self):
        import http.server

        class Griff(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("X-Flagge", "HTB{test}")
                self.end_headers()
                self.wfile.write(f"hallo {self.headers.get('X-Eigen', '-')} {self.headers.get('Authorization', '-')}".encode())

            do_POST = do_GET

        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Griff)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        return srv.server_address[1]

    def test_abrufen_zeigt_status_kopf_und_text(self):
        port = self._server()
        antwort = netz.abrufen({"adresse": f"http://127.0.0.1:{port}/pfad", "kopf": [{"name": "X-Eigen", "wert": "ja"}],
                                "benutzer": "u", "passwort": "p"})
        self.assertEqual(antwort["status"], 200)
        self.assertIn("hallo ja Basic ", antwort["text"])
        self.assertTrue(any(k["name"] == "X-Flagge" and k["wert"] == "HTB{test}" for k in antwort["kopf"]))
        self.assertFalse(antwort["binaer"])
        self.assertGreaterEqual(antwort["dauer"], 0)

    def test_anfrage_wird_geprueft(self):
        for schlecht in ({"adresse": ""}, {"adresse": "ftp://x/"}, {"adresse": "http://a b/"},
                         {"adresse": "http://u:p@host/"}, {"adresse": "http://host/", "methode": "TRACE"},
                         {"adresse": "http://host/", "kopf": [{"name": "Böse Zeile", "wert": "x"}]},
                         {"adresse": "http://host/", "kopf": [{"name": "X", "wert": "zeile\r\nInjection: 1"}]},
                         {"adresse": "http://host/", "kopf": [{"name": "Content-Length", "wert": "0"}]}):
            with self.assertRaises(Fehler, msg=str(schlecht)):
                netz.anfrage_pruefen(schlecht)
        plan = netz.anfrage_pruefen({"adresse": "example.com/x y".replace(" ", "%20")})
        self.assertEqual((plan["https"], plan["port"], plan["methode"]), (False, 80, "GET"))

    def test_eigenen_port_nicht_abrufen(self):
        with self.assertRaises(Fehler):
            netz.anfrage_pruefen({"adresse": "http://127.0.0.1:8200/"}, eigener_port=8200)

    def test_aufloesen(self):
        ergebnis = netz.aufloesen("127.0.0.1")
        self.assertEqual(ergebnis["adressen"], ["127.0.0.1"])
        with self.assertRaises(Fehler):
            netz.aufloesen("10.0.0.0/8")


class PaketTest(unittest.TestCase):
    def test_zip_enthaelt_nur_das_programm(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            datei = paket.bauen(Path(tmp))
            self.assertTrue(datei.is_file())
            with zipfile.ZipFile(datei) as archiv:
                namen = archiv.namelist()
        self.assertIn("ctf-werkbank/starten.py", namen)
        self.assertIn("ctf-werkbank/werkbank/server.py", namen)
        self.assertIn("ctf-werkbank/LIESMICH.txt", namen)
        self.assertFalse(any("daten.json" in n for n in namen))
        self.assertFalse(any("/tests/" in n or "/doku/" in n or n.endswith(".pyc") for n in namen), namen)

    def test_programme_und_pakete_passen_zusammen(self):
        for name, (paket_name, gruppe, wozu) in system.PROGRAMME.items():
            self.assertTrue(paket_name and gruppe and wozu, name)
        self.assertEqual(system.PAKETE, {p for p, _, _ in system.PROGRAMME.values()})


STROM = [
    '{"type":"system","subtype":"init"}',
    '{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"text_delta","text":"Hallo "}}}',
    '{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"text_delta","text":"Welt"}}}',
    '{"type":"assistant","message":{"content":[{"type":"text","text":"Hallo Welt"}]}}',
    '{"type":"result","subtype":"success","is_error":false,"result":"Hallo Welt"}',
]


class AssistentTest(MitOrdner):
    def _sammeln(self, programm: str, frage: str = "Was ist ein Port?") -> list[dict]:
        meldungen = []
        a = assistent.Assistent(lambda name, daten: meldungen.append(daten), self.ordner / "arbeit")
        with mock.patch.dict(os.environ, {"CTF_WERKBANK_CLAUDE": programm}):
            a.fragen(frage)
            warten(lambda: meldungen and meldungen[-1].get("fertig"))
        return meldungen

    def test_argv_schraenkt_werkzeuge_ein(self):
        argv = assistent.Assistent(lambda *a: None, self.ordner)._argv("claude", "frage")
        self.assertEqual(argv[:4], ["claude", "-p", "frage", "--output-format"])
        self.assertIn("stream-json", argv)
        self.assertIn("--disallowed-tools", argv)
        werkzeuge = argv[argv.index("--disallowed-tools") + 1]
        for tabu in ("Bash", "Write", "Edit", "Read", "WebFetch"):
            self.assertIn(tabu, werkzeuge)
        self.assertIn("manual", argv)  # keine Berechtigungen zum Ausführen

    def test_streamt_und_meldet_fertig(self):
        meldungen = self._sammeln(claude_stub(self.ordner, STROM))
        self.assertIn("Hallo ", "".join(m.get("delta", "") for m in meldungen if not m["fertig"]))
        fertig = meldungen[-1]
        self.assertEqual((fertig["text"], fertig["fehler"]), ("Hallo Welt", ""))

    def test_nicht_angemeldet_wird_erklaert(self):
        stub = claude_stub(self.ordner, ['{"type":"system"}'], code=1, stderr="Error: not logged in. Please run claude login")
        fehler = self._sammeln(stub)[-1]["fehler"]
        self.assertIn("nicht angemeldet", fehler)

    def test_anmeldefehler_im_ergebnis_wird_erklaert(self):
        # So meldet es Claude Code selbst, wenn die Anmeldung fehlt: als Ergebnis, nicht auf stderr.
        zeile = json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": "Not logged in · Please run /login"})
        fehler = self._sammeln(claude_stub(self.ordner, [zeile], code=1))[-1]["fehler"]
        self.assertIn("nicht angemeldet", fehler)
        self.assertNotIn("/login", fehler)  # /login gibt es in der App nicht

    def test_chat_nutzt_die_gespeicherte_anmeldung(self):
        # CLAUDE_CODE_SIMPLE schaltet das Lesen der Anmeldung ab – der Chat darf es nie setzen oder weiterreichen.
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SIMPLE": "1", "CTF_WERKBANK_SCHLUESSEL": "geheim", "HOME": "/home/x"}):
            umgebung = assistent._umgebung()
        self.assertNotIn("CLAUDE_CODE_SIMPLE", umgebung)
        self.assertNotIn("CTF_WERKBANK_SCHLUESSEL", umgebung)
        self.assertEqual(umgebung["HOME"], "/home/x")
        stub = self.ordner / "umgebung-stub"
        stub.write_text("#!/usr/bin/env python3\nimport json, os\n"
                        "print(json.dumps({'type': 'result', 'subtype': 'success', 'result': os.environ.get('CLAUDE_CODE_SIMPLE', 'fehlt')}))\n")
        stub.chmod(0o755)
        self.assertEqual(self._sammeln(str(stub))[-1]["text"], "fehlt")

    def test_ohne_claude_kein_lauf(self):
        a = assistent.Assistent(lambda *a: None, self.ordner)
        with ohne_claude():
            with self.assertRaises(Fehler) as fehler:
                a.fragen("hallo")
            self.assertIn(assistent.INSTALLIEREN, str(fehler.exception))  # der Hinweis nennt gleich den Befehl

    def test_findet_claude_an_den_ueblichen_orten(self):
        # Über das App-Menü gestartet fehlt ~/.local/bin im Pfad – dort legt das Installationsskript claude ab.
        heim = self.ordner / "heim"
        ort = heim / ".local/bin/claude"
        ort.parent.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"CTF_WERKBANK_CLAUDE": "", "HOME": str(heim)}), \
                mock.patch("werkbank.assistent.shutil.which", return_value=None):
            self.assertIsNone(assistent.pfad())
            ort.write_text("#!/bin/sh\n")
            self.assertIsNone(assistent.pfad())  # nicht ausführbar zählt nicht
            ort.chmod(0o755)
            self.assertEqual(assistent.pfad(), str(ort))
            stand = assistent.zustand()
            self.assertEqual((stand["da"], stand["pfad"]), (True, str(ort)))
            self.assertIn("claude.ai/install.sh", stand["installieren"])

    def test_anmeldung_wird_erkannt(self):
        for ausgabe, code, erwartet in (('{"loggedIn": true}', 0, True), ('{"loggedIn": false}', 1, False),
                                        ("kein json", 1, None), ('{"loggedIn": "ja"}', 0, None)):
            stub = claude_stub(self.ordner, [ausgabe], code=code)
            with mock.patch.dict(os.environ, {"CTF_WERKBANK_CLAUDE": stub}):
                stand = assistent.anmeldung(self.ordner / "arbeit")
            self.assertEqual((stand["da"], stand["angemeldet"]), (True, erwartet), ausgabe)
        with ohne_claude():
            self.assertEqual(assistent.anmeldung(self.ordner / "arbeit")["angemeldet"], None)

    def test_anmelden_ist_ein_fester_befehl(self):
        with mock.patch.dict(os.environ, {"CTF_WERKBANK_CLAUDE": "/opt/claude"}):
            self.assertEqual(assistent.anmelden_plan()["argv"], ["/opt/claude", "auth", "login"])
        with ohne_claude(), self.assertRaises(Fehler):
            assistent.anmelden_plan()


class WerkzeugkastenTest(MitOrdner):
    def setUp(self):
        super().setUp()
        self.hashes = self.ordner / "hashes.txt"
        self.hashes.write_text("5f4dcc3b5aa765d61d8327deb882cf99\n")
        self.liste = self.ordner / "liste.txt"
        self.liste.write_text("password\n")
        # So tun, als wäre jedes Programm installiert
        patcher = mock.patch("werkbank.werkzeugkasten.shutil.which", side_effect=lambda name: f"/usr/bin/{name}")
        patcher.start()
        self.addCleanup(patcher.stop)

    def bauen(self, wid, werte):
        return werkzeugkasten.bauen(wid, werte, self.ordner)["argv"]

    def test_jedes_programm_ist_bekannt(self):
        ids = set()
        for w in werkzeugkasten.WERKZEUGE:
            self.assertIn(w["prog"], system.PROGRAMME, w["id"])
            self.assertNotIn(w["id"], ids)
            ids.add(w["id"])
            schluessel = {f["schluessel"] for f in w["felder"]}
            for b in w["bauplan"][1:]:
                if isinstance(b, dict) and "url" in b:
                    for teil in ("schema", "host", "port"):
                        self.assertIn(b["url"][teil], schluessel, w["id"])
                elif isinstance(b, dict):
                    self.assertIn(b.get("wahl") or b.get("wert"), schluessel, w["id"])
        katalog = werkzeugkasten.katalog()
        self.assertEqual(len(katalog), len(werkzeugkasten.WERKZEUGE))
        json.dumps(katalog)  # muss sich an die Oberfläche schicken lassen

    def test_john_und_hashcat(self):
        self.assertEqual(self.bauen("john", {"hashdatei": str(self.hashes), "format": "raw-md5", "wortliste": str(self.liste)}),
                         ["/usr/bin/john", "--format=raw-md5", f"--wordlist={self.liste}", str(self.hashes)])
        self.assertEqual(self.bauen("john", {"hashdatei": str(self.hashes), "wortliste": str(self.liste)}),
                         ["/usr/bin/john", f"--wordlist={self.liste}", str(self.hashes)])  # Format automatisch
        self.assertEqual(self.bauen("hashcat", {"hashdatei": str(self.hashes), "modus": "1400", "wortliste": str(self.liste), "optimiert": True}),
                         ["/usr/bin/hashcat", "-m", "1400", "-a", "0", "-O", str(self.hashes), str(self.liste)])

    def test_dateien_und_stego(self):
        self.assertEqual(self.bauen("strings", {"datei": str(self.hashes), "minlaenge": 8}),
                         ["/usr/bin/strings", "-n", "8", str(self.hashes)])
        self.assertEqual(self.bauen("binwalk", {"datei": str(self.hashes), "auspacken": False}), ["/usr/bin/binwalk", str(self.hashes)])
        self.assertEqual(self.bauen("steghide", {"datei": str(self.hashes), "passwort": "geheim; rm -rf ~"}),
                         ["/usr/bin/steghide", "extract", "-sf", str(self.hashes), "-p", "geheim; rm -rf ~"])  # ein Token, keine Shell
        self.assertEqual(self.bauen("steghide", {"datei": str(self.hashes), "passwort": ""}),
                         ["/usr/bin/steghide", "extract", "-sf", str(self.hashes)])
        self.assertEqual(self.bauen("checksec", {"datei": str(self.hashes)}), ["/usr/bin/checksec", f"--file={self.hashes}"])
        self.assertEqual(self.bauen("xxd", {"datei": str(self.hashes), "laenge": 64}), ["/usr/bin/xxd", "-l", "64", str(self.hashes)])
        self.assertEqual(self.bauen("xxd", {"datei": str(self.hashes), "laenge": ""}), ["/usr/bin/xxd", str(self.hashes)])
        self.assertEqual(self.bauen("openssl-dgst", {"datei": str(self.hashes), "algo": "-md5"}),
                         ["/usr/bin/openssl", "dgst", "-md5", str(self.hashes)])

    def test_web_tools(self):
        self.assertEqual(self.bauen("gobuster", {"schema": "https", "host": "10.10.34.7", "port": 8443,
                                                 "wortliste": str(self.liste), "endungen": "php,txt", "unsicher": True}),
                         ["/usr/bin/gobuster", "dir", "-u", "https://10.10.34.7:8443/", "-w", str(self.liste),
                          "-x", "php,txt", "-k"])
        self.assertEqual(self.bauen("gobuster", {"host": "natas0.natas.labs.overthewire.org", "wortliste": str(self.liste)}),
                         ["/usr/bin/gobuster", "dir", "-u", "http://natas0.natas.labs.overthewire.org/", "-w", str(self.liste)])
        self.assertEqual(self.bauen("whatweb", {"schema": "http", "host": "10.10.34.7", "port": ""}),
                         ["/usr/bin/whatweb", "http://10.10.34.7/"])

    def test_web_abweisung(self):
        gut = {"host": "10.10.34.7", "wortliste": str(self.liste)}
        faelle = [
            ("whatweb", {"host": ""}, "fehlt"),
            ("whatweb", {"host": "10.0.0.1-50"}, "einzelner Rechnername"),       # kein Adressbereich
            ("whatweb", {"host": "10.0.0.0/24"}, "einzelner Rechnername"),       # kein Netz
            ("whatweb", {"host": "-oN /tmp/x"}, "einzelner Rechnername"),        # keine Option
            ("whatweb", {"host": "a.example.com; rm -rf ~"}, "einzelner Rechnername"),
            ("whatweb", {"host": "a.example.com", "schema": "file"}, "nicht vorgesehen"),
            ("whatweb", {"host": "a.example.com", "port": 70000}, "zwischen"),
            ("whatweb", {"host": "a.example.com", "port": "80/../x"}, "Zahl"),
            ("gobuster", {**gut, "endungen": "php;ls"}, "nicht erlaubt"),
            ("gobuster", {**gut, "endungen": "php -o /tmp/x"}, "nicht erlaubt"),
            ("gobuster", {**gut, "wortliste": ""}, "fehlt"),
        ]
        for wid, werte, text in faelle:
            with self.subTest(wid=wid, werte=werte):
                with self.assertRaises(Fehler) as fehler:
                    werkzeugkasten.bauen(wid, werte, self.ordner)
                self.assertIn(text, str(fehler.exception))

    def test_hash_speichern(self):
        pfad = Path(werkzeugkasten.hash_speichern("  5f4dcc3b5aa765d61d8327deb882cf99  ", self.ordner))
        self.assertEqual(pfad.parent, self.ordner / "hashes")
        self.assertEqual(pfad.read_text(), "5f4dcc3b5aa765d61d8327deb882cf99\n")
        self.assertEqual(pfad.stat().st_mode & 0o077, 0)  # nur für den Besitzer
        zweiter = Path(werkzeugkasten.hash_speichern("abc", self.ordner))
        self.assertNotEqual(pfad, zweiter)  # nie überschreiben
        for schlecht, text in (("", "kein Hash"), ("   ", "kein Hash"), ("a\x00b", "ungültige"),
                               ("x" * (werkzeugkasten.HASH_HOECHSTENS + 1), "zu lang")):
            with self.subTest(text=text):
                with self.assertRaises(Fehler) as fehler:
                    werkzeugkasten.hash_speichern(schlecht, self.ordner)
                self.assertIn(text, str(fehler.exception))

    def test_abweisung(self):
        gut = {"hashdatei": str(self.hashes), "wortliste": str(self.liste)}
        faelle = [
            ("gibt-es-nicht", gut, "gibt es nicht"),
            ("john", {**gut, "format": "--exec=/bin/sh"}, "nicht vorgesehen"),       # nur feste Optionen
            ("john", {**gut, "hashdatei": str(self.ordner / "fehlt.txt")}, "gibt es nicht"),
            ("john", {**gut, "hashdatei": ""}, "fehlt"),
            ("john", {**gut, "wortliste": f"{self.liste}\n--format=x"}, "ungültige Zeichen"),
            ("strings", {"datei": str(self.hashes), "minlaenge": 0}, "zwischen"),
            ("strings", {"datei": str(self.hashes), "minlaenge": "8; ls"}, "Zahl"),
            ("steghide", {"datei": str(self.hashes), "passwort": "a\nb"}, "nicht erlaubt"),
            ("steghide", {"datei": str(self.hashes), "passwort": "x" * 129}, "nicht erlaubt"),
            ("file", "kein dict", "keine Eingaben"),
        ]
        for wid, werte, text in faelle:
            with self.subTest(wid=wid, werte=werte):
                with self.assertRaises(Fehler) as fehler:
                    werkzeugkasten.bauen(wid, werte, self.ordner)
                self.assertIn(text, str(fehler.exception))

    def test_nicht_installiert(self):
        with mock.patch("werkbank.werkzeugkasten.shutil.which", return_value=None):
            with self.assertRaises(Fehler) as fehler:
                werkzeugkasten.bauen("file", {"datei": str(self.hashes)}, self.ordner)
        self.assertIn("nicht installiert", str(fehler.exception))


class SkriptTest(MitOrdner):
    def test_speichern_und_pruefen(self):
        sp = Speicher(self.ordner)
        liste = sp.skript_anlegen({"name": "Test", "interpreter": "bash", "code": "echo hi"})
        self.assertEqual(liste[0]["name"], "Test")
        sid = liste[0]["id"]
        self.assertEqual(sp.skript_aendern(sid, {"code": "echo moin"})[0]["code"], "echo moin")
        with self.assertRaises(Fehler):
            sp.skript_aendern(sid, {"interpreter": "rm"})
        self.assertEqual(sp.skript_loeschen(sid), [])
        self.assertEqual(Speicher(self.ordner).skripte(), [])  # bleibt gespeichert

    def test_lauf_baut_argv_und_schreibt_datei(self):
        with mock.patch("werkbank.verbinden.shutil.which", return_value="/usr/bin/bash"):
            plan = verbinden.skript({"id": "abcd0001", "interpreter": "bash", "code": "echo hi", "name": "T"}, self.ordner)
        self.assertEqual(plan["argv"][0], "/usr/bin/bash")
        datei = Path(plan["argv"][1])
        self.assertTrue(datei.is_file())
        self.assertEqual(datei.read_text(), "echo hi")
        self.assertEqual(datei.stat().st_mode & 0o077, 0)  # nur für den Besitzer
        with self.assertRaises(Fehler):
            verbinden.skript({"id": "abcd0002", "interpreter": "rm", "code": ""}, self.ordner)
        with mock.patch("werkbank.verbinden.shutil.which", return_value=None):
            with self.assertRaises(Fehler):
                verbinden.skript({"id": "abcd0003", "interpreter": "python3", "code": ""}, self.ordner)


def maskiert(daten: bytes, opcode: int, fertig: bool = True) -> bytes:
    """Ein Rahmen, wie ihn ein Browser schickt."""
    maske = os.urandom(4)
    kopf = bytes([(0x80 if fertig else 0) | opcode])
    n = len(daten)
    if n < 126:
        kopf += bytes([0x80 | n])
    elif n < 1 << 16:
        kopf += bytes([0x80 | 126]) + struct.pack(">H", n)
    else:
        kopf += bytes([0x80 | 127]) + struct.pack(">Q", n)
    return kopf + maske + bytes(b ^ maske[i % 4] for i, b in enumerate(daten))


class WebsocketTest(unittest.TestCase):
    def test_antwort_schluessel_aus_dem_rfc(self):
        self.assertEqual(websocket.antwort_schluessel("dGhlIHNhbXBsZSBub25jZQ=="), "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=")

    def test_rahmen_laengen(self):
        self.assertEqual(websocket.rahmen(b"hi", websocket.TEXT), b"\x81\x02hi")
        self.assertEqual(websocket.rahmen(b"x" * 300, websocket.BINAER)[:4], b"\x82\x7e\x01\x2c")
        self.assertEqual(websocket.rahmen(b"x" * 70000, websocket.BINAER)[:2], b"\x82\x7f")

    def test_empfangen(self):
        gross = os.urandom(70000)
        strom = io.BytesIO(maskiert(b"hallo", websocket.TEXT) + maskiert(b"", websocket.PING) + maskiert(gross, websocket.BINAER)
                           + maskiert(b"ge", websocket.TEXT, fertig=False) + maskiert(b"teilt", 0) + maskiert(b"", websocket.ENDE))
        aus = io.BytesIO()
        ws = websocket.Verbindung(strom, aus)
        self.assertEqual(ws.empfangen(), (websocket.TEXT, b"hallo"))
        self.assertEqual(ws.empfangen(), (websocket.BINAER, gross))
        self.assertEqual(aus.getvalue(), b"\x8a\x00")  # Pong auf das Ping
        self.assertEqual(ws.empfangen(), (websocket.TEXT, b"geteilt"))
        with self.assertRaises(websocket.Zu):
            ws.empfangen()
        self.assertFalse(ws.offen)

    def test_unmaskiert_und_zu_gross_wird_abgewiesen(self):
        with self.assertRaises(websocket.Zu):
            websocket.Verbindung(io.BytesIO(b"\x81\x02hi"), io.BytesIO()).empfangen()
        zu_gross = bytes([0x82, 0x80 | 127]) + struct.pack(">Q", websocket.GRENZE + 1) + b"\0\0\0\0"
        with self.assertRaises(websocket.Zu):
            websocket.Verbindung(io.BytesIO(zu_gross), io.BytesIO()).empfangen()


class Zuschauer:
    def __init__(self):
        self.daten = b""
        self.texte: list[dict] = []

    def senden_bytes(self, daten: bytes) -> None:
        self.daten += daten

    def senden_text(self, text: str) -> None:
        self.texte.append(json.loads(text))


class TerminalTest(unittest.TestCase):
    def _sitzung(self, argv, **mehr) -> tuple[Sitzung, Zuschauer]:
        sitzung = Sitzung(argv, "test", "shell", **mehr)
        self.addCleanup(sitzung.beenden)
        zuschauer = Zuschauer()
        sitzung.zuschauen(zuschauer)
        return sitzung, zuschauer

    def test_ausgabe_und_ende(self):
        sitzung, z = self._sitzung(["sh", "-c", "printf hallo; exit 3"])
        self.assertTrue(warten(lambda: z.texte))
        self.assertIn(b"hallo", z.daten)
        self.assertEqual(z.texte, [{"typ": "ende", "code": 3}])
        self.assertFalse(sitzung.laeuft)

    def test_eingabe_groesse_und_verlauf(self):
        sitzung, z = self._sitzung(["sh"])
        sitzung.groesse(120, 40)
        sitzung.schreiben(b"stty size; echo fer''tig\n")
        self.assertTrue(warten(lambda: b"fertig" in z.daten))
        self.assertIn(b"40 120", z.daten)
        spaeter = Zuschauer()  # wer später dazukommt (Seite neu geladen), bekommt den Verlauf
        sitzung.zuschauen(spaeter)
        self.assertIn(b"40 120", spaeter.daten)

    def test_hat_ein_steuerndes_terminal(self):
        _, z = self._sitzung(["sh", "-c", "if : < /dev/tty; then echo tty-ja; else echo tty-nein; fi"])
        self.assertTrue(warten(lambda: z.texte))
        self.assertIn(b"tty-ja", z.daten)

    def test_passwort_wird_einmal_an_der_erwarteten_frage_eingegeben(self):
        skript = ("stty -echo; printf \"Banner mit dem Wort password: darin\\n\"; printf \"u@h's password: \"; read a; "
                  "printf \"\\nerstes=$a\\n\"; printf \"u@h's password: \"; read -t 1 b; printf \"\\nzweites=[$b]\\n\"")
        _, z = self._sitzung(["bash", "-c", skript], passwort="geheim", prompt="u@h's password: ")
        self.assertTrue(warten(lambda: b"zweites=" in z.daten))
        self.assertIn(b"erstes=geheim", z.daten)
        self.assertIn(b"zweites=[]", z.daten)

    def test_unbekanntes_programm(self):
        _, z = self._sitzung(["gibt-es-nicht-xyz"])
        self.assertTrue(warten(lambda: z.texte))
        self.assertEqual(z.texte[0]["code"], 127)
        self.assertIn("lässt sich nicht starten".encode(), z.daten)

    def test_verwaltung(self):
        geaendert = []
        verwaltung = Verwaltung(bei_aenderung=lambda: geaendert.append(1))
        sitzung = verwaltung.starten(["sh"], "Shell", "shell")
        self.assertEqual(verwaltung.laufende(), 1)
        self.assertEqual(verwaltung.liste()[0]["titel"], "Shell")
        self.assertTrue(verwaltung.schliessen(sitzung.id))
        self.assertFalse(verwaltung.schliessen(sitzung.id))
        self.assertEqual(verwaltung.liste(), [])
        self.assertGreaterEqual(len(geaendert), 2)


class ServerTest(MitOrdner):
    SCHLUESSEL = "test-schluessel"

    def setUp(self):
        super().setUp()
        self.server = server.bauen(0, self.SCHLUESSEL, self.ordner)
        self.z = self.server.zentrale
        self.port = self.z.port
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(self._stopp)

    def _stopp(self):
        self.z.terminals.alle_schliessen()
        self.server.shutdown()
        self.server.server_close()

    def anfrage(self, methode: str, pfad: str, daten=None, kopf: dict | None = None, schluessel: bool = True):
        verbindung = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        kopf = dict(kopf or {})
        if schluessel:
            kopf.setdefault("X-Werkbank-Schluessel", self.SCHLUESSEL)
        koerper = None if daten is None else json.dumps(daten)
        verbindung.request(methode, pfad, body=koerper, headers=kopf)
        antwort = verbindung.getresponse()
        roh = antwort.read()
        verbindung.close()
        try:
            return antwort, json.loads(roh)
        except ValueError:
            return antwort, roh

    def test_ohne_schluessel_bleibt_alles_zu(self):
        antwort, inhalt = self.anfrage("GET", "/api/kennung", schluessel=False)
        self.assertEqual((antwort.status, inhalt), (200, {"app": "ctf-werkbank", "schluessel_passt": False}))
        self.assertTrue(self.anfrage("GET", "/api/kennung")[1]["schluessel_passt"])
        for methode, pfad in (("GET", "/api/zustand"), ("GET", "/"), ("GET", "/js/app.js"), ("POST", "/api/terminals"),
                              ("GET", "/api/ereignisse"), ("GET", "/ws/terminal/00000000")):
            self.assertEqual(self.anfrage(methode, pfad, schluessel=False)[0].status, 403, pfad)
        self.assertEqual(self.anfrage("GET", "/api/zustand", kopf={"X-Werkbank-Schluessel": "falsch"})[0].status, 403)

    def test_fremder_host_und_fremde_herkunft(self):
        self.assertEqual(self.anfrage("GET", "/api/zustand", kopf={"Host": f"boese.example:{self.port}"})[0].status, 403)
        self.assertEqual(self.anfrage("GET", "/api/kennung", kopf={"Host": "boese.example"}, schluessel=False)[0].status, 403)
        keks = {"Cookie": f"{self.z.cookie}={self.SCHLUESSEL}"}
        fremd = self.anfrage("POST", "/api/spiele", {"vorlage": "bandit"}, kopf={**keks, "Origin": "http://boese.example"}, schluessel=False)
        self.assertEqual(fremd[0].status, 403)
        ohne = self.anfrage("POST", "/api/spiele", {"vorlage": "bandit"}, kopf=keks, schluessel=False)
        self.assertEqual(ohne[0].status, 403)  # ein Browser schickt bei POST immer Origin mit
        eigen = self.anfrage("POST", "/api/spiele", {"vorlage": "bandit"}, kopf={**keks, "Origin": f"http://127.0.0.1:{self.port}"}, schluessel=False)
        self.assertEqual(eigen[0].status, 200)

    def test_anmelden_mit_einmalcode_setzt_cookie(self):
        self.assertEqual(self.anfrage("POST", "/api/einmalcode", {}, schluessel=False)[0].status, 403)
        code = self.anfrage("POST", "/api/einmalcode", {})[1]["code"]
        antwort, _ = self.anfrage("GET", f"/?einmal={code}", schluessel=False)
        self.assertEqual(antwort.status, 303)
        self.assertEqual(self.anfrage("GET", f"/?einmal={code}", schluessel=False)[0].status, 403)  # gilt nur einmal
        self.assertEqual(self.anfrage("GET", f"/?schluessel={self.SCHLUESSEL}", schluessel=False)[0].status, 403)
        self.assertFalse(self.z.einloesen(self.z.einmalcode(gueltig=-1)))  # abgelaufen
        self.assertEqual(antwort.getheader("Location"), "/")
        keks = antwort.getheader("Set-Cookie")
        self.assertIn("HttpOnly", keks)
        self.assertIn("SameSite=Strict", keks)
        seite, inhalt = self.anfrage("GET", "/", kopf={"Cookie": keks.split(";")[0]}, schluessel=False)
        self.assertEqual(seite.status, 200)
        self.assertIn(b"CTF-Werkbank", inhalt)
        self.assertIn("default-src 'self'", seite.getheader("Content-Security-Policy"))
        self.assertEqual(self.anfrage("GET", "/?einmal=falsch", schluessel=False)[0].status, 403)

    def test_dateien_nur_aus_static(self):
        self.assertEqual(self.anfrage("GET", "/style.css")[0].status, 200)
        for pfad in ("/../werkbank/server.py", "/%2e%2e/starten.py", "/js/../../starten.py", "/gibt-es-nicht.js"):
            self.assertEqual(self.anfrage("GET", pfad)[0].status, 404, pfad)

    def test_spiele_und_ziele(self):
        _, inhalt = self.anfrage("POST", "/api/spiele", {"vorlage": "bandit"})
        spiel = inhalt["spiel"]
        null = spiel["ziele"][0]
        _, inhalt = self.anfrage("PATCH", f"/api/ziele/{null['id']}", {"notizen": "cat readme", "flags": [{"name": "x", "wert": "pw1"}]})
        self.assertEqual(inhalt["spiel"]["ziele"][1]["passwort"], "pw1")
        antwort, inhalt = self.anfrage("PATCH", f"/api/ziele/{null['id']}", {"port": 99999})
        self.assertEqual(antwort.status, 400)
        self.assertIn("Port", inhalt["fehler"])
        _, zustand = self.anfrage("GET", "/api/zustand")
        self.assertEqual(zustand["spiele"][0]["ziele"][0]["notizen"], "cat readme")
        self.assertEqual(len(zustand["vorlagen"]), len(vorlagen.liste()))
        antwort, text = self.anfrage("GET", f"/api/spiele/{spiel['id']}/writeup")
        self.assertEqual(antwort.status, 200)
        self.assertIn("attachment", antwort.getheader("Content-Disposition"))
        self.assertIn("cat readme", text.decode())
        self.assertNotIn("pw1", text.decode())
        self.assertIn("pw1", self.anfrage("GET", f"/api/spiele/{spiel['id']}/writeup?geheim=1")[1].decode())
        self.assertEqual(self.anfrage("DELETE", f"/api/spiele/{spiel['id']}")[0].status, 200)
        self.assertEqual(self.anfrage("GET", "/api/zustand")[1]["spiele"], [])
        self.assertEqual(self.anfrage("POST", "/api/gibt-es-nicht", {})[0].status, 404)
        self.assertEqual(self.anfrage("POST", "/api/spiele", "kein Objekt")[0].status, 400)

    def test_scan_nur_wo_vorgesehen_und_nur_ein_rechner(self):
        bandit = self.anfrage("POST", "/api/spiele", {"vorlage": "bandit"})[1]["spiel"]
        antwort, inhalt = self.anfrage("POST", "/api/scans", {"ziel_id": bandit["ziele"][0]["id"], "profil": "schnell"})
        self.assertEqual(antwort.status, 400)
        eigenes = self.anfrage("POST", "/api/spiele", {"vorlage": "eigenes"})[1]["spiel"]
        ziel_id = self.anfrage("POST", f"/api/spiele/{eigenes['id']}/ziele", {})[1]["ziel_id"]
        self.anfrage("PATCH", f"/api/ziele/{ziel_id}", {"host": "10.0.0.0/8"})
        antwort, inhalt = self.anfrage("POST", "/api/scans", {"ziel_id": ziel_id, "profil": "schnell"})
        self.assertEqual(antwort.status, 400)
        self.assertIn("einzelner Rechnername", inhalt["fehler"])

    def test_werkzeuge_ohne_ziel(self):
        # Portscan einer frei eingetippten Adresse (ohne nmap: eingebauter Schnellscan auf 127.0.0.1)
        with mock.patch("werkbank.scan.shutil.which", return_value=None), mock.patch("werkbank.scan.UEBLICHE_PORTS", (self.port,)):
            antwort, inhalt = self.anfrage("POST", "/api/scans", {"host": "127.0.0.1", "profil": "schnell"})
            self.assertEqual(antwort.status, 200)
            self.assertEqual(inhalt["lauf"]["ziel_id"], "frei")
            self.assertTrue(warten(lambda: self.anfrage("GET", "/api/zustand")[1]["freie_scans"]))
        scans = self.anfrage("GET", "/api/zustand")[1]["freie_scans"]
        self.assertEqual(scans[0]["host"], "127.0.0.1")
        self.assertEqual(self.anfrage("DELETE", f"/api/scans/frei/{scans[0]['id']}")[1]["freie_scans"], [])
        # Bereiche und Optionen werden auch frei abgewiesen
        self.assertEqual(self.anfrage("POST", "/api/scans", {"host": "10.0.0.0/8"})[0].status, 400)
        # Freies SSH/Netcat: schlechter Host und fehlender Benutzer werden abgewiesen, nichts wird gestartet
        self.assertEqual(self.anfrage("POST", "/api/terminals", {"art": "nc", "host": "-F/tmp/x"})[0].status, 400)
        self.assertEqual(self.anfrage("POST", "/api/terminals", {"art": "ssh", "host": "10.0.0.1", "benutzer": ""})[0].status, 400)
        self.assertEqual(self.z.terminals.liste(), [])

    def test_installieren_nur_bekannte_pakete(self):
        self.assertEqual(self.anfrage("POST", "/api/terminals", {"art": "installieren", "pakete": ["rm"]})[0].status, 400)
        self.assertEqual(self.anfrage("POST", "/api/terminals", {"art": "installieren", "pakete": []})[0].status, 400)

    def test_web_abrufen_und_aufloesen(self):
        self.assertEqual(self.anfrage("POST", "/api/abrufen", {"adresse": "ftp://x/"})[0].status, 400)
        aufgeloest = self.anfrage("POST", "/api/aufloesen", {"host": "127.0.0.1"})
        self.assertEqual(aufgeloest[1]["adressen"], ["127.0.0.1"])
        self.assertEqual(self.anfrage("POST", "/api/aufloesen", {"host": "a b"})[0].status, 400)

    def test_paket_bauen(self):
        with mock.patch("werkbank.paket.downloads", return_value=self.ordner):
            antwort, inhalt = self.anfrage("POST", "/api/paket", {})
        self.assertEqual(antwort.status, 200)
        self.assertTrue(Path(inhalt["datei"]).is_file())
        self.assertGreater(inhalt["groesse"], 0)

    def test_skripte_anlegen_aendern_und_ausfuehren(self):
        liste = self.anfrage("POST", "/api/skripte", {"name": "Gruß", "interpreter": "bash", "code": "printf fertig-skript"})[1]["skripte"]
        self.assertEqual(liste[0]["name"], "Gruß")
        sid = liste[0]["id"]
        self.assertEqual(self.anfrage("GET", "/api/zustand")[1]["skripte"][0]["id"], sid)
        self.assertEqual(self.anfrage("PATCH", f"/api/skripte/{sid}", {"interpreter": "rm"})[0].status, 400)
        term = self.anfrage("POST", "/api/terminals", {"art": "skript", "skript_id": sid})
        self.assertEqual(term[0].status, 200)
        self.assertEqual(len(self.z.terminals.liste()), 1)
        self.anfrage("DELETE", f"/api/terminals/{term[1]['terminal']['id']}")
        self.assertEqual(self.anfrage("DELETE", f"/api/skripte/{sid}")[1]["skripte"], [])

    def test_assistent_braucht_claude(self):
        with ohne_claude():
            self.assertEqual(self.anfrage("POST", "/api/assistent", {"frage": "hallo"})[0].status, 400)
            # Anmelden startet nur das gefundene claude – ohne Installation gibt es kein Terminal
            antwort, inhalt = self.anfrage("POST", "/api/terminals", {"art": "claude-anmelden"})
            self.assertEqual(antwort.status, 400)
            self.assertIn("curl", inhalt["fehler"])
            self.assertEqual(self.anfrage("POST", "/api/assistent/pruefen", {})[1]["assistent"]["da"], False)
        stub = claude_stub(self.ordner, ['{"loggedIn": false}'], code=1)
        with mock.patch.dict(os.environ, {"CTF_WERKBANK_CLAUDE": stub}):
            stand = self.anfrage("POST", "/api/assistent/pruefen", {})[1]["assistent"]
            self.assertEqual((stand["da"], stand["angemeldet"]), (True, False))
            terminal = self.anfrage("POST", "/api/terminals", {"art": "claude-anmelden", "argv": ["sh"], "pfad": "/bin/sh"})[1]["terminal"]
            self.assertEqual(terminal["titel"], "Claude anmelden")  # Felder aus der Anfrage ändern den Befehl nicht

    def test_werkzeugkasten_im_server(self):
        zustand = self.anfrage("GET", "/api/zustand")[1]
        self.assertTrue(any(w["id"] == "john" for w in zustand["werkzeugkasten"]))
        self.assertIsInstance(zustand["wortlisten"], list)
        datei = self.ordner / "probe.txt"
        datei.write_text("flag{x}")
        with mock.patch("werkbank.werkzeugkasten.shutil.which", return_value=None):
            antwort, inhalt = self.anfrage("POST", "/api/terminals", {"art": "werkzeug", "werkzeug_id": "file", "werte": {"datei": str(datei)}})
        self.assertEqual(antwort.status, 400)
        self.assertIn("nicht installiert", inhalt["fehler"])
        antwort, inhalt = self.anfrage("POST", "/api/terminals", {"art": "werkzeug", "werkzeug_id": "file", "werte": {"datei": "/gibt/es/nicht"}})
        self.assertEqual(antwort.status, 400)
        with mock.patch("werkbank.werkzeugkasten.shutil.which", return_value="/bin/cat"):
            antwort, inhalt = self.anfrage("POST", "/api/terminals", {"art": "werkzeug", "werkzeug_id": "file", "werte": {"datei": str(datei)},
                                                                      "argv": ["sh", "-c", "id"]})
        self.assertEqual(antwort.status, 200, inhalt)
        self.assertEqual(inhalt["terminal"]["titel"], "Dateityp (file)")  # argv aus der Anfrage zählt nicht

    def test_hash_datei_im_server(self):
        self.assertEqual(self.anfrage("POST", "/api/hash-datei", {"text": "abc"}, schluessel=False)[0].status, 403)
        antwort, inhalt = self.anfrage("POST", "/api/hash-datei", {"text": "5f4dcc3b5aa765d61d8327deb882cf99"})
        self.assertEqual(antwort.status, 200, inhalt)
        pfad = Path(inhalt["pfad"])
        self.assertEqual(pfad.parent, self.ordner / "hashes")  # nur in den Datenordner
        self.assertEqual(self.anfrage("POST", "/api/hash-datei", {"text": ""})[0].status, 400)
        # Ein eingeschmuggelter Pfad ändert nichts am Ablageort
        antwort, inhalt = self.anfrage("POST", "/api/hash-datei", {"text": "abc", "pfad": "/tmp/boese.txt"})
        self.assertEqual(Path(inhalt["pfad"]).parent, self.ordner / "hashes")

    def test_veralteter_server_meldet_sich(self):
        # Nach einem Update liegt neuer Code auf der Platte, der Server läuft aber noch mit dem alten.
        self.assertEqual(self.anfrage("GET", "/api/kennung")[1]["stand"], werkbank.stand())
        self.assertIs(self.anfrage("GET", "/api/zustand")[1]["system"]["veraltet"], False)
        with mock.patch.object(server, "code_stand", return_value="anderer-stand"):
            self.assertIs(self.anfrage("GET", "/api/zustand")[1]["system"]["veraltet"], True)
        self.assertEqual(self.anfrage("POST", "/api/assistent", {"frage": ""})[0].status, 400)
        self.assertFalse(self.anfrage("POST", "/api/assistent/00000000/abbrechen", {})[1]["ok"])

    def test_terminal_weist_gefaehrliche_ziele_ab(self):
        eigenes = self.anfrage("POST", "/api/spiele", {"vorlage": "eigenes"})[1]["spiel"]
        ziel_id = self.anfrage("POST", f"/api/spiele/{eigenes['id']}/ziele", {})[1]["ziel_id"]
        self.anfrage("PATCH", f"/api/ziele/{ziel_id}", {"host": "-oProxyCommand=touch /tmp/x", "benutzer": "a", "port": 22})
        for art in ("ssh", "nc"):
            self.assertEqual(self.anfrage("POST", "/api/terminals", {"art": art, "ziel_id": ziel_id})[0].status, 400)
        self.assertEqual(self.anfrage("POST", "/api/terminals", {"art": "rm -rf"})[0].status, 400)
        self.assertEqual(self.z.terminals.liste(), [])

    def _websocket(self, pfad: str, herkunft: str | None) -> tuple[socket.socket, bytes]:
        s = socket.create_connection(("127.0.0.1", self.port), timeout=10)
        self.addCleanup(s.close)
        kopf = [f"GET {pfad} HTTP/1.1", f"Host: 127.0.0.1:{self.port}", "Upgrade: websocket", "Connection: Upgrade",
                f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}", "Sec-WebSocket-Version: 13",
                f"Cookie: {self.z.cookie}={self.SCHLUESSEL}"]
        if herkunft:
            kopf.append(f"Origin: {herkunft}")
        s.sendall(("\r\n".join(kopf) + "\r\n\r\n").encode())
        antwort = b""
        while b"\r\n\r\n" not in antwort:
            teil = s.recv(4096)
            if not teil:
                break
            antwort += teil
        return s, antwort

    def test_terminal_ueber_websocket(self):
        _, inhalt = self.anfrage("POST", "/api/terminals", {"art": "shell"})
        sid = inhalt["terminal"]["id"]
        _, fremd = self._websocket(f"/ws/terminal/{sid}", "http://boese.example")
        self.assertIn(b" 403 ", fremd.split(b"\r\n")[0])
        _, ohne = self._websocket(f"/ws/terminal/{sid}", None)
        self.assertIn(b" 403 ", ohne.split(b"\r\n")[0])
        s, antwort = self._websocket(f"/ws/terminal/{sid}", f"http://127.0.0.1:{self.port}")
        kopf, _, rest = antwort.partition(b"\r\n\r\n")
        self.assertIn(b" 101 ", kopf.split(b"\r\n")[0])
        s.sendall(maskiert(json.dumps({"typ": "groesse", "spalten": 90, "zeilen": 20}).encode(), websocket.TEXT))
        s.sendall(maskiert(b"echo werk''bank-$((6*7)); stty size\n", websocket.BINAER))
        empfangen = rest
        s.settimeout(0.3)
        ende = time.monotonic() + 8
        while time.monotonic() < ende and not (b"werkbank-42" in empfangen and b"20 90" in empfangen):
            try:
                empfangen += s.recv(65536)
            except socket.timeout:
                pass
        self.assertIn(b"werkbank-42", empfangen)
        self.assertIn(b"20 90", empfangen)
        self.assertEqual(self.anfrage("DELETE", f"/api/terminals/{sid}")[1], {"ok": True})
        self.assertEqual(self.z.terminals.liste(), [])

    def test_waechter_beendet_im_leerlauf(self):
        gestoppt = threading.Event()
        with mock.patch.object(self.z, "herunterfahren", side_effect=lambda neu=False: gestoppt.set()), \
                mock.patch("werkbank.server.LEERLAUF_START", 0.1), mock.patch("werkbank.server.time.sleep", lambda s: _schlafen(0.05)):
            threading.Thread(target=self.z.waechter, daemon=True).start()
            self.assertTrue(gestoppt.wait(5))

    def test_waechter_bleibt_solange_ein_fenster_offen_ist(self):
        gestoppt = threading.Event()
        schlange = self.z.ereignisse.anmelden()
        with mock.patch.object(self.z, "herunterfahren", side_effect=lambda neu=False: gestoppt.set()), \
                mock.patch("werkbank.server.LEERLAUF", 0.1), mock.patch("werkbank.server.LEERLAUF_START", 0.1), \
                mock.patch("werkbank.server.time.sleep", lambda s: _schlafen(0.05)):
            threading.Thread(target=self.z.waechter, daemon=True).start()
            self.assertFalse(gestoppt.wait(0.6))
            self.assertEqual(schlange.get(timeout=2)[0], "system")
            self.z.ereignisse.abmelden(schlange)
            self.assertTrue(gestoppt.wait(5))


class WriteupTest(unittest.TestCase):
    def test_geheimes_nur_auf_wunsch(self):
        spiel = vorlagen.bauen("tryhackme")
        spiel["ziele"] = [{"name": "Raum A", "host": "10.10.1.2", "port": None, "benutzer": "", "passwort": "pw", "verbindung": "frei",
                           "geloest": True, "notizen": "Notiz mit | Strich", "flags": [{"name": "user.txt", "wert": "THM{x}"}],
                           "scans": [{"zeit": 0, "befehl": "nmap -sV 10.10.1.2", "ports": [
                               {"port": 80, "protokoll": "tcp", "zustand": "open", "dienst": "http", "version": "nginx | 1.18"}]}]},
                          {"name": "Leer", "host": "", "port": None, "verbindung": "frei", "geloest": False, "notizen": "", "flags": [], "scans": []}]
        ohne = writeup.bauen(spiel)
        self.assertIn("## Raum A (gelöst)", ohne)
        self.assertIn("| 80/tcp | open | http | nginx \\| 1.18 |", ohne)
        self.assertNotIn("THM{x}", ohne)
        self.assertNotIn("Leer", ohne)
        mit = writeup.bauen(spiel, mit_geheimem=True)
        self.assertIn("user.txt: `THM{x}`", mit)
        self.assertIn("Passwort: `pw`", mit)


class StarterTest(MitOrdner):
    def test_desktop_eintrag(self):
        eintrag = starten.desktop_eintrag("/usr/bin/python3", Path("/home/ich/Meine Projekte/ctf-werkbank/starten.py"), Path("/x/symbol.svg"))
        self.assertIn('Exec="/usr/bin/python3" "/home/ich/Meine Projekte/ctf-werkbank/starten.py"\n', eintrag)
        self.assertIn("Terminal=false", eintrag)
        self.assertIn("Icon=/x/symbol.svg", eintrag)
        self.assertIn('starten.py" --aktualisieren', eintrag)
        self.assertIn('starten.py" --beenden', eintrag)
        self.assertTrue(starten.ICON.is_file())

    def test_freier_port_weicht_aus(self):
        belegt = socket.socket()
        belegt.bind(("127.0.0.1", 0))
        belegt.listen(1)
        self.addCleanup(belegt.close)
        port = belegt.getsockname()[1]
        self.assertGreater(starten.freier_port(port), port)

    def test_sitzung_lesen_erkennt_laufende_werkbank(self):
        srv = server.bauen(0, "abc", self.ordner)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        datei = self.ordner / "sitzung.json"
        with mock.patch.object(starten, "SITZUNG", datei):
            self.assertIsNone(starten.sitzung_lesen())  # keine Datei
            datei.write_text(json.dumps({"port": srv.zentrale.port, "schluessel": "falsch"}))
            self.assertIsNone(starten.sitzung_lesen())  # alter Schlüssel
            datei.write_text(json.dumps({"port": srv.zentrale.port, "schluessel": "abc"}))
            sitzung = starten.sitzung_lesen()
            self.assertEqual(sitzung["schluessel"], "abc")
            self.assertFalse(starten.veraltet(sitzung))  # läuft mit dem Code, der auf der Platte liegt
            srv.zentrale.stand = "von-gestern"
            self.assertTrue(starten.veraltet(starten.sitzung_lesen()))
        self.assertTrue(starten.veraltet({"port": 1, "schluessel": "x", "stand": None}))  # Server von vor der Prüfung

    def test_veralteter_server_wird_ersetzt(self):
        # Genau der Fall nach „git pull": im Hintergrund läuft noch der alte Server, der die neuen Reiter nicht kennt.
        for stand, neu_gestartet in (("von-gestern", True), (werkbank.stand(), False)):
            with mock.patch.object(starten, "DATEN", self.ordner), mock.patch.object(starten, "LOG", self.ordner / "start.log"), \
                    mock.patch.object(starten, "sitzung_lesen", return_value={"port": 1, "schluessel": "x", "stand": stand}), \
                    mock.patch.object(starten, "beenden", return_value=True) as beenden, \
                    mock.patch.object(starten, "server_starten", return_value={"port": 2, "schluessel": "y"}) as neu, \
                    mock.patch.object(starten, "fenster_oeffnen") as fenster, mock.patch.object(starten, "melden"):
                starten.starten()
            self.assertEqual((beenden.called, neu.called), (neu_gestartet, neu_gestartet), stand)
            self.assertEqual(fenster.call_args[0][0]["port"], 2 if neu_gestartet else 1)


class StandTest(MitOrdner):
    def test_aendert_sich_mit_dem_code(self):
        (self.ordner / "a.py").write_text("x = 1\n")
        (self.ordner / "notiz.txt").write_text("egal")
        erster = werkbank.stand(self.ordner)
        self.assertEqual(erster, werkbank.stand(self.ordner))
        (self.ordner / "notiz.txt").write_text("immer noch egal")
        self.assertEqual(erster, werkbank.stand(self.ordner))
        (self.ordner / "a.py").write_text("x = 2\n")
        self.assertNotEqual(erster, werkbank.stand(self.ordner))
        (self.ordner / "a.py").write_text("x = 1\n")
        (self.ordner / "b.py").write_text("")
        self.assertNotEqual(erster, werkbank.stand(self.ordner))


if __name__ == "__main__":
    unittest.main(verbosity=1)
