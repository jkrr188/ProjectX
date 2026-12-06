# CTF-Werkbank

Eine Desktop-App für CTFs und Wargames: Ziele mit Notizen, ein eingebautes Terminal für SSH und Netcat,
Portscans mit nmap und Kodier-Werkzeuge, alles in einem Fenster. Gedacht für Übungsplattformen wie
OverTheWire, TryHackMe, HackTheBox und picoCTF sowie für eigene Maschinen.

![Die Werkbank mit Bandit und einer SSH-Sitzung](doku/werkbank.png)

## Einrichten und starten

Einmalig das Symbol anlegen:

```bash
python3 ctf-werkbank/starten.py --verknuepfung
```

Danach steht die **CTF-Werkbank** im App-Menü und auf dem Schreibtisch und startet per Doppelklick,
ohne Terminal. Mit Chrome oder Chromium öffnet sie sich als eigenes Fenster, sonst als Tab im normalen Browser.

Die Werkbank braucht nur Python 3.9 oder neuer, keine zusätzlichen Pakete. Die Werkzeuge selbst kommen
von Ubuntu. Der Reiter **Werkzeuge → Einrichtung** zeigt, welche fehlen, und installiert sie auf Wunsch per
Klick. Von Hand geht es auch:

```bash
sudo apt install nmap openssh-client netcat-openbsd openvpn curl dnsutils whois \
  file binutils xxd binwalk exiftool p7zip-full steghide john openssl
```

Fehlt eines, sagt die App Bescheid. Ohne nmap läuft ein eingebauter Schnellscan.

## Aktualisieren

In der App oben rechts auf **Aktualisieren** klicken. Das holt die neueste Version (`git pull`) und
bietet einen Neustart an. Dasselbe geht per Rechtsklick aufs Symbol: „Neueste Version holen und starten“.

Holst du die neue Version von Hand (`git pull`), während die Werkbank noch läuft, merkt sie das: oben
erscheint ein Band mit „Neu starten“, und beim nächsten Klick aufs Symbol startet sie von selbst mit dem
neuen Stand. Bis dahin läuft im Hintergrund noch der alte Server, der neue Reiter nicht kennt.

## Was drin ist

**Schnellsuche.** `Strg+K` (oder das Suchfeld oben) findet jeden Reiter, jedes Level, jeden Befehl aus dem
Spickzettel und deine eigenen Werkzeuge. Enter öffnet den Treffer, bei Befehlen tippt es ihn in eine Shell
(ohne ihn auszuführen), Umschalt+Enter kopiert. `Alt+1` bis `Alt+4` wechseln die Reiter.

**Ziele.** Jedes Spiel hat seine Levels, Räume oder Aufgaben mit Host, Port, Zugangsdaten, Flags und Notizen.

- OverTheWire ist fertig eingetragen: Bandit, Natas, Leviathan, Krypton, Narnia, Behemoth, Utumno, Maze,
  Vortex und Manpage, jeweils mit Host, Port und Benutzer pro Level. Das Maßband zeigt, wie weit du bist.
- Ein gefundenes Passwort trägst du beim Level ein. Es wird von selbst das Login des nächsten Levels.
- TryHackMe, HackTheBox, picoCTF und eigene Ziele: Raum anlegen, Ziel-IP eintragen, loslegen.
- **Writeup** macht aus Notizen und Scan-Tabellen eine Markdown-Datei. Passwörter und Flags kommen
  nur auf Wunsch hinein.

**Terminal.** Rechts neben den Notizen, mit Reitern.

- „Verbinden“ startet `ssh` für das Level und gibt das gespeicherte Passwort ein.
- Passwort im Terminal markieren, dann „Markierung ist das Passwort für Level N“: gespeichert und weitergereicht.
- Netcat zu jedem Port, eine lokale Shell über das Plus.
- Fenster zu und wieder auf: Laufende Sitzungen bleiben zehn Minuten erhalten, mit Verlauf.
- Strg+Umschalt+C und Strg+Umschalt+V kopieren und fügen ein.

**Portscan.** Am Ziel, mit vier Profilen von „Schnell“ bis „Alle Ports“. Das Ergebnis ist eine Tabelle mit
Dienst und Version; aus jeder Zeile heraus geht es per Klick weiter mit Netcat, SSH oder Browser.
Gescannt wird immer genau ein Rechner, keine Bereiche.

**Werkzeuge.** Ein eigener Reiter, der alles für viele CTF-Arten an einem Ort sammelt – ohne vorher ein Ziel
anzulegen. Fünf Bereiche:

- **Netzwerk:** Portscan, SSH, Netcat und DNS-Auflösung für eine frei eingetippte Adresse. Den Host eines
  gewählten Ziels übernimmt ein Knopf.
- **Web:** eine HTTP-Anfrage von Hand stellen (Methode, Kopfzeilen, Inhalt, Basic Auth) und die ganze Antwort
  sehen – Status, Kopfzeilen, Inhalt. Selbstsignierte Zertifikate der Übungsmaschinen werden akzeptiert.
- **Knacken & Dateien:** installierte Programme mit einem Formular statt Befehlszeile. Dabei sind John the Ripper,
  Hashcat, file, strings, binwalk, exiftool, 7z, steghide, pngcheck, checksec, ein Hexdump (xxd) und eine Prüfsumme
  (openssl) für lokale Dateien, dazu für eigene oder Übungs-Webserver gobuster (versteckte Verzeichnisse finden) und
  whatweb (Technik erkennen). Du wählst Datei, Hash-Art, Wortliste oder Ziel, siehst darunter den fertigen Befehl,
  und „Ausführen“ startet ihn sichtbar im Terminal. Bei John und Hashcat kannst du einen Hash auch direkt einfügen –
  er wird als Datei abgelegt und eingetragen. Oben filterst du die Liste mit einem Suchfeld. Fehlt ein Programm,
  zeigt die Karte den Installationsweg. Jedes Werkzeug findet auch die Schnellsuche (Strg+K). Die Web-Werkzeuge sind
  für deine eigenen Übungsziele gedacht, nicht für fremde Server.
- **Spickzettel:** die gängigen Befehle je Kategorie (Aufklärung, Web, Dateien, Stego, Krypto, Reversing) mit
  eingesetztem Ziel, zum Kopieren oder direkt in eine Shell. Jeder Eintrag zeigt, ob sein Programm da ist.
- **Einrichtung:** welche Programme fehlen, nach Gruppen. Fehlende lassen sich auswählen und mit einem Klick per
  `apt` installieren. „Als Geschenk verpacken“ schreibt die Werkbank als ZIP in den Download-Ordner – nur das
  Programm, ohne Notizen, Passwörter oder Flags.

**Kodierung.** Ein Rezept aus Schritten, die nacheinander laufen: Base64, Base32, Hex, Binär, Dezimal,
URL, JWT, ROT/Caesar, ROT47, Atbash, Vigenère, XOR, MD5 und SHA. Die Erkennung sagt, wonach eine
Zeichenkette aussieht (auch welcher Hash), und hängt den passenden Schritt an. Alle ROT-Verschiebungen
und XOR mit einem Byte lassen sich durchprobieren.

**VPN.** Die Leiste zeigt, ob ein Tunnel steht und welche Adresse du darin hast. „VPN verbinden“ startet
OpenVPN mit deiner `.ovpn`-Datei in einem Terminal-Reiter.

**Claude.** Ein eigener Reiter mit zwei Teilen:

- **Chat:** Fragen stellen und sich Befehle oder Skripte vorschlagen lassen, über das lokal installierte
  Claude Code. Der Chat läuft bewusst eng: keine Werkzeuge, kein Zugriff auf deine Dateien – er antwortet
  und schlägt vor, ausführen tust du selbst. Dafür muss Claude Code auf dem Rechner installiert und
  angemeldet sein – gemeint ist das Programm fürs Terminal, nicht die Desktop-App. Fehlt es, zeigt der
  Reiter die zwei Schritte dazu: den Installationsbefehl (`curl -fsSL https://claude.ai/install.sh | bash`,
  auf Wunsch ins Terminal getippt) und einen Knopf zum Anmelden. Claude Code braucht ein Claude-Abo
  (Pro oder Max) oder ein Console-Konto; der kostenlose Zugang reicht nicht.
- **Eigene Werkzeuge:** Skripte (etwa aus dem Chat) einfügen, benennen und behalten. Ein Klick auf
  „Als Werkzeug“ unter einem Code-Block übernimmt ihn. Ausgeführt wird erst auf Knopfdruck, sichtbar in
  einem Terminal, mit Bash, Python, Node, Perl, Ruby oder PHP.

## Deine Daten

Passwörter, Flags, Notizen und Scans liegen in `~/.local/share/ctf-werkbank/daten.json`, nur für dich
lesbar und nie im Repo. Ein Update ändert daran nichts. Die Werkbank merkt sich SSH-Schlüssel der
Spiele in einer eigenen Liste daneben, deine `~/.ssh/known_hosts` bleibt unberührt.

## Fair bleiben

Die Werkbank ist für Maschinen gedacht, die zum Üben da sind: CTF-Ziele, Wargames, eigene Geräte.
Scanne und teste nichts, wofür du keine Erlaubnis hast. OverTheWire und die meisten anderen Plattformen
bitten außerdem darum, Lösungen und Passwörter nicht zu veröffentlichen.

## Technik

- `starten.py` startet den Server und das Fenster, legt das Symbol an (`--verknuepfung`), holt Updates
  (`--aktualisieren`) und beendet die Werkbank (`--beenden`).
- `werkbank/` ist der Server, nur Standardbibliothek: HTTP und API (`server.py`), WebSocket (`websocket.py`),
  Terminals am Pseudo-Terminal (`terminal.py`), Befehle bauen und prüfen (`verbinden.py`), nmap (`scan.py`),
  Web-Abruf und DNS (`netz.py`), Geschenk-Paket (`paket.py`), Daten (`speicher.py`), Vorlagen (`vorlagen.py`).
- `static/` ist die Oberfläche ohne Build-Schritt. Das Terminal ist [xterm.js](https://xtermjs.org) (MIT),
  die Schrift IBM Plex (OFL); beides liegt bei, die App lädt nichts aus dem Netz.
- Port 8200 (oder der nächste freie), einstellbar mit `CTF_WERKBANK_PORT`.

Der Server kann Programme starten, deshalb ist er abgeschlossen: Er lauscht nur auf `127.0.0.1`, verlangt
einen Sitzungsschlüssel, den nur der Starter kennt, prüft Host und Herkunft jeder Anfrage und baut Befehle
aus geprüften Einzelteilen statt aus Textzeilen. Er beendet sich selbst, kurz nachdem das letzte Fenster zu ist.

## Tests

```bash
python3 ctf-werkbank/tests/test_werkbank.py   # Server, Terminal, Scan, Schutz
node ctf-werkbank/tests/test_codec.mjs        # Kodier-Werkzeuge
```
