// Spickzettel: häufige Befehle für CTF-Kategorien, mit dem eingesetzten Ziel.
// Jeder Eintrag nennt das Programm, das er braucht – so sieht man gleich, was noch fehlt.
// {ziel} wird durch Host/IP ersetzt, {datei} durch einen Dateinamen zum Selbstausfüllen.

export const SPICK = [
  {
    gruppe: "Aufklärung", einleitung: "Erst sehen, was da ist: offene Ports, Dienste, Webpfade, DNS.",
    eintraege: [
      { prog: "nmap", text: "Schneller Überblick mit Diensten und Versionen", befehl: "nmap -sV -T4 {ziel}" },
      { prog: "nmap", text: "Alle Ports, dann gezielt die offenen nachscannen", befehl: "nmap -p- -T4 {ziel}" },
      { prog: "nmap", text: "Maschine antwortet nicht auf Ping (viele CTF-Boxen)", befehl: "nmap -Pn -sC -sV {ziel}" },
      { prog: "dig", text: "DNS-Einträge abfragen", befehl: "dig {ziel} ANY +noall +answer" },
      { prog: "whois", text: "Wem gehört eine Domain", befehl: "whois {ziel}" },
      { prog: "gobuster", text: "Versteckte Verzeichnisse einer Übungsseite finden", befehl: "gobuster dir -u http://{ziel}/ -w /usr/share/wordlists/dirb/common.txt" },
    ],
  },
  {
    gruppe: "Web", einleitung: "Anfragen von Hand stellen, Seiten und Antworten genau ansehen.",
    eintraege: [
      { prog: "curl", text: "Antwort samt Kopfzeilen ansehen", befehl: "curl -i http://{ziel}/" },
      { prog: "curl", text: "Nur die Kopfzeilen (HEAD)", befehl: "curl -I http://{ziel}/" },
      { prog: "curl", text: "Formular abschicken (POST)", befehl: "curl -d 'name=wert' http://{ziel}/pfad" },
      { prog: "curl", text: "Mit Cookie und eigenem Kopf", befehl: "curl -b 'session=...' -H 'X-Flag: 1' http://{ziel}/" },
      { prog: "gobuster", text: "Dateiendungen mitsuchen", befehl: "gobuster dir -u http://{ziel}/ -w /usr/share/wordlists/dirb/common.txt -x php,txt,html" },
    ],
  },
  {
    gruppe: "Dateien", einleitung: "Was ist das für eine Datei, und was steckt darin?",
    eintraege: [
      { prog: "file", text: "Dateityp am Inhalt erkennen", befehl: "file {datei}" },
      { prog: "strings", text: "Lesbare Zeichenketten (auch kurze)", befehl: "strings -n 6 {datei}" },
      { prog: "xxd", text: "Hexdump ansehen", befehl: "xxd {datei} | less" },
      { prog: "binwalk", text: "Eingebettete Dateien finden", befehl: "binwalk {datei}" },
      { prog: "binwalk", text: "Gefundene Dateien auspacken", befehl: "binwalk -e {datei}" },
      { prog: "foremost", text: "Dateien herausschneiden", befehl: "foremost -i {datei} -o ausgabe" },
      { prog: "exiftool", text: "Metadaten eines Bildes oder Dokuments", befehl: "exiftool {datei}" },
      { prog: "7z", text: "Archiv auspacken (fast jedes Format)", befehl: "7z x {datei}" },
    ],
  },
  {
    gruppe: "Stego", einleitung: "Verstecktes in Bildern und Audio.",
    eintraege: [
      { prog: "steghide", text: "Verstecktes aus einem JPEG/WAV holen", befehl: "steghide extract -sf {datei}" },
      { prog: "steghide", text: "Infos über eine versteckte Datei", befehl: "steghide info {datei}" },
      { prog: "pngcheck", text: "PNG auf Auffälligkeiten prüfen", befehl: "pngcheck -vtp7 {datei}" },
      { prog: "sox", text: "Spektrogramm aus Audio zeichnen", befehl: "sox {datei} -n spectrogram -o spektrum.png" },
      { prog: "exiftool", text: "Versteckte Daten in Metadaten", befehl: "exiftool -a -u -g1 {datei}" },
    ],
  },
  {
    gruppe: "Krypto & Hashes", einleitung: "Hashes knacken, mit OpenSSL rechnen. Zum Umkodieren hilft der Reiter „Kodierung“.",
    eintraege: [
      { prog: "john", text: "Hash gegen eine Wortliste prüfen", befehl: "john --wordlist=/usr/share/wordlists/rockyou.txt hash.txt" },
      { prog: "john", text: "Format erzwingen (z. B. md5crypt)", befehl: "john --format=md5crypt --wordlist=/usr/share/wordlists/rockyou.txt hash.txt" },
      { prog: "hashcat", text: "MD5 mit der Grafikkarte knacken", befehl: "hashcat -m 0 -a 0 hash.txt /usr/share/wordlists/rockyou.txt" },
      { prog: "openssl", text: "Base64 entschlüsseln (siehe auch Kodierung)", befehl: "openssl base64 -d -in {datei}" },
      { prog: "openssl", text: "Ein Zertifikat ansehen", befehl: "openssl x509 -in cert.pem -text -noout" },
    ],
  },
  {
    gruppe: "Reversing & Pwn", einleitung: "Programme ansehen und Schritt für Schritt ausführen.",
    eintraege: [
      { prog: "checksec", text: "Schutzmechanismen eines Programms", befehl: "checksec --file={datei}" },
      { prog: "strings", text: "readelf: Aufbau einer ELF-Datei", befehl: "readelf -a {datei}" },
      { prog: "strings", text: "objdump: Disassembler", befehl: "objdump -d -M intel {datei}" },
      { prog: "gdb", text: "Mit gdb starten", befehl: "gdb {datei}" },
      { prog: "ltrace", text: "Bibliotheksaufrufe mitlesen", befehl: "ltrace {datei}" },
      { prog: "strace", text: "Systemaufrufe mitlesen", befehl: "strace {datei}" },
      { prog: "radare2", text: "Mit radare2 analysieren", befehl: "r2 -A {datei}" },
    ],
  },
];
