# Lerntyp-Test

Kleiner Fragebogen (38 Fragen, ca. 5 Minuten), der zeigt, wie ich am liebsten lerne – und was daraus
für Erklärungen und die Klausurvorbereitung folgt.

## Starten

```bash
python3 lerntyp-test/serve.py
```

Öffnet <http://127.0.0.1:8100>. Es geht auch ohne Server: `lerntyp-test/index.html` per Doppelklick öffnen.
Alles läuft im Browser, nichts wird verschickt.

## Was der Test misst

| Bereich | Dimensionen | Wofür |
|---|---|---|
| **Zugänge** | visuell · Lesen und Schreiben · Zuhören und Sprechen · selbst tun | Wie Erklärungen aufgebaut sein sollten |
| **Herangehen** | Beispiel zuerst ↔ Theorie zuerst · Schritt für Schritt ↔ Überblick · allein ↔ gemeinsam | Reihenfolge und Detailgrad von Erklärungen |
| **Lerngewohnheiten** | selbst abfragen · verteilt lernen · Schritte begründen · aus Fehlern lernen · wissen, was man kann | Welche Klausur-Tipps am meisten bringen |
| **Rahmen** | Konzentrationsdauer · beste Tageszeit · Aufschieben · Prüfungsangst | Länge und Lage der Lerneinheiten |

Fragen: `fragen.js`, Auswertung und Tipp-Regeln: `auswertung.js`, Oberfläche: `app.js`.

**Annahme:** Feste „Lerntypen“ (nur visuell, nur auditiv …) sind wissenschaftlich schwach belegt. Der Test
behandelt die Zugänge deshalb als *Vorlieben* für Erklärungen. Die Klausur-Tipps stützen sich vor allem auf
die Gewohnheiten, also auf Methoden mit guter Studienlage (Abrufübung, verteiltes Lernen, Selbsterklären).

## Ergebnis

- Wird im Browser gespeichert (`localStorage`) und beim nächsten Öffnen direkt angezeigt.
- **lerntyp.json herunterladen** speichert das Ergebnis als Datei; über „lerntyp.json laden“ kommt es zurück.
- Druckansicht über „Drucken“.

Aufbau der Datei (gekürzt):

```json
{
  "format": "lerntyp-test",
  "version": 1,
  "kurzprofil": "Du lernst am liebsten über Bilder, Skizzen und Graphen, …",
  "profil": {
    "kanaele": { "visuell": 83, "handelnd": 75, "auditiv": 42, "verbal": 33 },
    "bevorzugte_kanaele": ["visuell", "handelnd"],
    "zugang": { "beispiel_zuerst": 80, "schritt_fuer_schritt": 63, "allein": 70 },
    "gewohnheiten": { "abrufen": 42, "verteilen": 25, "selbsterklaeren": 75, "fehler": 50, "selbsteinschaetzung": 50 },
    "rahmen": { "fokus_minuten": 45, "beste_tageszeit": "abends", "aufschieben": 63, "pruefungsangst": 25 }
  },
  "staerken": ["Schritte begründen"],
  "erklaer_hinweise": ["Mit einer Skizze … anfangen …", "Erst ein konkretes Zahlenbeispiel, …"],
  "klausur_tipps": [{ "titel": "Abfragen statt durchlesen", "text": "…" }],
  "antworten": { "v1": 5, "w1": 0, "…": "…" }
}
```

Alle Werte 0–100. `erklaer_hinweise` sind so formuliert, dass sie direkt in einen Prompt (z. B. für den
KI-Tutor im Lernzentrum) passen. Das Lernzentrum liest die Datei selbst ein – kein Code-Import zwischen den Ordnern.

## Test der Auswertung

```bash
node lerntyp-test/test_auswertung.js
```
