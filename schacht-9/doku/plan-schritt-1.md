# Schacht 9 – Schritt 1: Grundgerüst – Umsetzungsplan

> Pfade in diesem Plan sind von damals. Seit Dezember 2026 liegen die Dateien nach Bereichen geordnet, siehe
> [README](../README.md#aufbau-von-spiel).

> Ausführung: superpowers:executing-plans (native, Aufgabe für Aufgabe). Schritte mit `- [ ]`.

**Ziel:** Ein spielbarer Testraum, in dem Bewegung und die Dienstpistole sich richtig gut anfühlen, als Linux-App mit Symbol.

**Architektur:** Godot-4.7.2-Projekt in `schacht-9/spiel/`. Reine Rechenlogik (Schaden, Rückstoß, Streuung) liegt in eigenen
Skripten ohne Szenenbezug und wird headless getestet. Spieler, Waffe, HUD, Ziele und Testraum werden zur Laufzeit aus Code
aufgebaut (keine handgeschriebenen großen `.tscn`), damit alles lesbar und testbar bleibt. Python-Skripte (nur Standardbibliothek)
exportieren und installieren die App.

**Technik:** Godot 4.7.2 (Forward+, Vulkan), GDScript, Python 3.10+, Quaternius-Modelle (CC0).

**Spec:** Bauplan (Claude Doc) <https://claude.ai/artifact/3gmkCsayJ5vGaSXkmgLJeb>

## Globale Vorgaben

- Sprache: Oberfläche, Kommentare, Bezeichner wo sinnvoll, Commits auf Deutsch.
- Nur frei lizenzierte Inhalte (CC0, CC-BY, MIT); jede Quelle in `spiel/CREDITS.md`. Keine Herstellernamen (kein „Glock“), keine CoD-/Mortuus-Inhalte.
- Zielleistung: ≥ 100 fps konstant in 2560×1440 mit RTX 4060 (Jonis Minimum).
- Steuerung Maus + Tastatur, Tasten in `project.godot` als Input-Map benannt (`vor`, `zurueck`, `links`, `rechts`, `springen`, `sprinten`, `ducken`, `schiessen`, `zielen`, `nachladen`).
- Spielstände/Einstellungen unter `~/.local/share/schacht-9/` (Godot `user://` per `application/config/use_custom_user_dir`, Ordner `schacht-9`).
- App-Ordner nach Installation: `~/.local/share/schacht-9/app/`, Symbol: `~/.local/share/applications/schacht-9.desktop` und Schreibtisch.
- Exportierte App nicht ins Git (`schacht-9/build/` in `.gitignore`).

## Review-Fokus

1. Maus nach Alt-Tab/Fokusverlust: Maus wird wieder gefangen, sobald man ins Fenster klickt; Esc gibt sie frei (Pause).
2. Nachladen mit vollem Magazin oder ohne Reserve: passiert nichts, kein Munitionsverlust.
3. Schießen während des Nachladens oder Sprintens: kein Schuss, Nachladen wird nicht abgebrochen.
4. Sehr niedrige Bildrate (llvmpipe/schwacher Rechner): Rückstoß und Bewegung bleiben bildratenunabhängig (delta-basiert).
5. Installationsskript zweimal ausführen oder `--entfernen` ohne Installation: kein Absturz, verständliche Meldung.

---

### Aufgabe 1: Projektgerüst, Logik und Tests

**Dateien:** `spiel/project.godot`, `spiel/icon.svg`, `spiel/skripte/logik/{schaden,rueckstoss}.gd`, `spiel/skripte/waffen_daten.gd`,
`spiel/daten/waffen/dienstpistole.tres`, `spiel/tests/test_logik.gd`, `.gitignore`

**Schnittstellen (produziert):**
- `class_name WaffenDaten extends Resource`: `name: String`, `schaden: float`, `kopf_faktor: float`, `feuerrate: float` (Schuss/s),
  `magazin: int`, `reserve: int`, `nachladezeit: float`, `reichweite_voll: float`, `reichweite_null: float`, `min_faktor: float`,
  `streuung_huefte: float`, `streuung_visier: float` (Grad), `rueckstoss_hoch: float`, `rueckstoss_seite: float` (Grad), `halbautomatisch: bool`.
- `Schaden.berechne(daten: WaffenDaten, zone: StringName, distanz: float) -> float` – Zonen `&"kopf"`, `&"koerper"`, `&"glied"` (×0.75).
  Abfall linear von `reichweite_voll` bis `reichweite_null` auf `min_faktor`.
- `Rueckstoss` (RefCounted): `schuss(daten) -> Vector2` (Grad, x=seitlich zufällig ±, y=hoch), `erholen(aktuell: Vector2, delta: float, tempo: float) -> Vector2`.
- `Magazin` (RefCounted, in `logik/magazin.gd`): `inhalt`, `reserve`, `kann_schiessen() -> bool`, `schiessen() -> bool`, `kann_nachladen() -> bool`, `nachladen() -> void`.

Dienstpistole: schaden 34, kopf_faktor 2.5, feuerrate 6, magazin 15, reserve 90, nachladezeit 1.4, reichweite 15/45 m, min 0.6,
streuung 1.6°/0.25°, rückstoß 1.4°/0.5°, halbautomatisch.

- [ ] Test `test_logik.gd` (extends SceneTree, eigene `pruefe()`-Hilfe, Exit-Code 1 bei Fehler): Kopf nah = 85, Körper 50 m = 34×0.6,
  Glied 25.5; Magazin: 15 Schüsse, 16. schlägt fehl; Nachladen füllt aus Reserve (90→75); volles Magazin `kann_nachladen()==false`;
  Reserve 0 → `kann_nachladen()==false`; `erholen` geht gegen 0 und überschießt nicht.
- [ ] Ausführen: `godot --headless --path schacht-9/spiel --script res://tests/test_logik.gd` → FAIL (fehlende Klassen).
- [ ] Logik umsetzen, erneut ausführen → „Alle Tests bestanden“, Exit 0.
- [ ] Commit.

### Aufgabe 2: Spieler und Waffe mit Trefferfeedback

**Dateien:** `spiel/skripte/{spieler,waffe,hud,effekte,klang}.gd`, `spiel/assets/waffen/dienstpistole.glb` (Quaternius Pistol), `spiel/CREDITS.md`

**Verhalten:** Gehen 4.5 m/s, Sprinten 7 m/s, Ducken 2.5 m/s, Sprung, weiches Beschleunigen; Kopfwippen; Waffe schwankt mit Maus
und Schritten; Zielen (rechte Maustaste) zieht Waffe in die Mitte, FOV 75→55; Hitscan vom Kamerazentrum mit Streuung; Kamera- und
Waffenrückstoß; Mündungsfeuer (kurzes Licht + Blitz), ausgeworfene Hülse, Einschlag (Funken + Einschussloch-Decal); Trefferkreuz weiß,
bei Kopfschuss gelb, beim Kill rot, je eigener Klang; Munitionsanzeige; Nachladen mit Kippbewegung; Klicken bei leerem Magazin.
Klänge werden in `klang.gd` prozedural als `AudioStreamWAV` erzeugt (kein fremdes Audio nötig).

- [ ] Test in `test_logik.gd` ergänzen: `Klang.schuss()` liefert `AudioStreamWAV` mit > 0 Daten, Mix-Rate 44100.
- [ ] Umsetzen; Szene headless 120 Frames laufen lassen (`--quit-after 120`) ohne Fehler im Log.
- [ ] Commit.

### Aufgabe 3: Testraum mit Licht und Zielen

**Dateien:** `spiel/szenen/haupt.tscn`, `spiel/skripte/{testraum,ziel_zombie}.gd`, `spiel/assets/gegner/zombie_*.gltf`

**Verhalten:** Betonhalle ca. 30×20×6 m mit Säulen, Rohren, nassem Boden (niedrige Rauheit + Pfützenmuster), Neonröhren
(leuchtendes Mesh + Licht), rotes Notlicht, volumetrischer Nebel, SDFGI, SSR, SSAO, Glow, AgX-Tonemapping. Schießstand mit
Zombie-Zielen auf 10/25/40 m: stehen in `Idle`, Treffer → `HitReact`, Tod → `Death`, nach 3 s wieder auf. Kopf-Hitbox separat (Zone `kopf`).

- [ ] Test: `ZielZombie` mit 100 Leben: zwei Kopftreffer à 85 töten, `getoetet`-Signal genau einmal.
- [ ] Umsetzen; Screenshot im Kompatibilitäts-Renderer unter Xvfb zur Sichtkontrolle.
- [ ] Commit.

### Aufgabe 4: Export, Installation, Doku

**Dateien:** `spiel/export_presets.cfg`, `schacht-9/bauen.py`, `schacht-9/installieren.py`, `schacht-9/tests/test_installieren.py`,
`schacht-9/README.md`, Haupt-`README.md` (Tabellenzeile)

- `bauen.py`: findet Godot (`$GODOT`, sonst `godot` im Pfad), exportiert Preset „Linux“ nach `build/schacht-9/Schacht9.x86_64`, packt `build/schacht-9.zip`.
- `installieren.py [ZIP_ODER_ORDNER]` (Standard: `build/schacht-9`): kopiert nach `~/.local/share/schacht-9/app/`, legt Symbol + `.desktop` an,
  `--entfernen` löscht App und Symbole, Spielstände bleiben. `XDG_DATA_HOME`/`HOME` werden respektiert (für Tests).
- [ ] Tests (unittest, temporäres HOME): Installation legt Datei + ausführbares Programm an; zweimal installieren klappt; `--entfernen` ohne Installation → Exit 0 mit Meldung.
- [ ] Export ausführen, Programm headless starten (`--headless --quit-after 60`) → Exit 0.
- [ ] README, Commit, Push, Draft-PR.
