// Kleiner Selbsttest der Auswertung:  node lerntyp-test/test_auswertung.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ctx = { module: { exports: {} } };
vm.createContext(ctx);
for (const f of ["fragen.js", "auswertung.js"]) vm.runInContext(fs.readFileSync(path.join(__dirname, f), "utf8"), ctx);
const FRAGEN = vm.runInContext("FRAGEN", ctx);
const { auswerten } = ctx.module.exports;

// IDs eindeutig, jede Frage gehört zu einem Abschnitt
const ids = FRAGEN.map((f) => f.id);
assert.strictEqual(new Set(ids).size, ids.length, "doppelte Frage-ID");

// 1) Visuell, Beispiel zuerst, schrittweise, schlechte Gewohnheiten
const a = {};
for (const f of FRAGEN) {
    if (f.art === "skala") {
        const hoch = ["visuell", "beispiel", "schrittweise", "aufschieben"].includes(f.dim);
        a[f.id] = f.umgekehrt ? (hoch ? 1 : 5) : (hoch ? 5 : 1);
    } else a[f.id] = 0;   // erste Option: visuell bzw. 20 Minuten / morgens
}
const e = auswerten(a, FRAGEN);
assert.strictEqual(JSON.stringify(e.profil.bevorzugte_kanaele), "[\"visuell\"]");
assert.ok(e.profil.zugang.beispiel_zuerst >= 60, "Beispiel zuerst");
assert.strictEqual(e.profil.zugang.schritt_fuer_schritt, 100);
assert.strictEqual(e.profil.rahmen.fokus_minuten, 20);
assert.strictEqual(e.profil.rahmen.beste_tageszeit, "morgens");
const titel = e.klausur_tipps.map((t) => t.titel);
for (const t of ["Abfragen statt durchlesen", "Verteilt statt am Stück", "Kleiner Einstieg", "Skizzen ins Skript"])
    assert.ok(titel.includes(t), "fehlt: " + t);
assert.ok(e.erklaer_hinweise.some((h) => h.startsWith("Mit einer Skizze")));
assert.ok(e.kurzprofil.startsWith("Du lernst am liebsten über Bilder"));
JSON.parse(JSON.stringify(e));

// 2) Leere Antworten dürfen nicht abstürzen
const leer = auswerten({}, FRAGEN);
assert.strictEqual(leer.profil.bevorzugte_kanaele.length, 0);
assert.ok(leer.erklaer_hinweise.length > 0);

// 3) Alles „teils, teils“: keine Extrem-Aussagen
const mitte = {};
for (const f of FRAGEN) if (f.art === "skala") mitte[f.id] = 3;
const m = auswerten(mitte, FRAGEN);
assert.strictEqual(m.profil.zugang.allein, 50);
assert.ok(!m.klausur_tipps.some((t) => t.titel === "Lerngruppe nutzen" || t.titel.startsWith("Allein")));

console.log(`ok – ${FRAGEN.length} Fragen, Auswertung stimmt`);
