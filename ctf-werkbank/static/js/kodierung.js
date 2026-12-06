// Die Kodier-Werkbank: Eingabe, ein Rezept aus Schritten, Ausgabe – alles rechnet beim Tippen mit.

import { anwenden, anzeigen, bytes, erkennen, lesbar, operation, OPERATIONEN, rotAlle, schritt, xorEinzeln } from "./codec.js";
import { bild, h, kopieren } from "./kern.js";

const gemerkt = JSON.parse(localStorage.getItem("werkbank.kodierung") || "{}");
let eingabe = typeof gemerkt.eingabe === "string" ? gemerkt.eingabe : "";
let rezept = Array.isArray(gemerkt.rezept) ? gemerkt.rezept.filter((s) => operation(s.id)) : [];
let ausgabe = null;   // Uint8Array oder null, wenn ein Schritt scheitert
let lauf = 0;

function merken() {
  localStorage.setItem("werkbank.kodierung", JSON.stringify({ eingabe: eingabe.slice(0, 200000), rezept }));
}

/** Text von außen übernehmen (etwa eine Markierung aus dem Terminal). */
export function eingabeSetzen(text) {
  eingabe = text;
  merken();
}

function kurz(text, laenge = 110) {
  const einzeilig = text.replace(/\s+/g, " ");
  return einzeilig.length > laenge ? `${einzeilig.slice(0, laenge)} …` : einzeilig;
}

async function rechnen() {
  const meiner = ++lauf;
  const ergebnis = await anwenden(rezept, eingabe);
  if (meiner !== lauf) return;  // inzwischen wurde weitergetippt
  ausgabe = ergebnis.ausgabe;
  ergebnis.schritte.forEach((teil, n) => {
    const el = document.getElementById(`vorschau-${n}`);
    if (!el) return;
    el.className = `vorschau${teil.ok ? "" : " fehler"}`;
    el.textContent = teil.ok ? kurz(anzeigen(teil.daten)) || "(leer)" : teil.fehler || "Wartet auf den Schritt davor.";
  });
  const feld = document.getElementById("kod-ausgabe");
  if (feld) {
    feld.value = ausgabe ? anzeigen(ausgabe) : "";
    feld.placeholder = ausgabe ? "" : "Ein Schritt im Rezept passt nicht zur Eingabe. Die Stelle ist oben markiert.";
  }
  const art = document.getElementById("kod-art");
  if (art) art.textContent = ausgabe && ausgabe.length ? (lesbar(ausgabe) ? `${ausgabe.length} Bytes` : `${ausgabe.length} Bytes, kein lesbarer Text, deshalb als Hex`) : "";
  fundeZeichnen();
}

function fundeZeichnen() {
  const el = document.getElementById("kod-funde");
  if (!el) return;
  // Erkannt wird, was am Ende des Rezepts herauskommt – so hangelt man sich durch verschachtelte Kodierungen
  const stand = ausgabe && lesbar(ausgabe) ? anzeigen(ausgabe) : rezept.length ? "" : eingabe;
  const funde = erkennen(stand);
  el.replaceChildren(...(funde.length ? funde.map((fund) => h("div", { class: "fund" },
    h("div", {}, h("strong", {}, fund.titel), h("span", {}, fund.hinweis)),
    fund.schritt ? h("button", { class: "btn klein", onclick: () => { rezept.push(fund.schritt); neu(); } }, `${operation(fund.schritt.id).name} anhängen`) : null))
    : [h("p", { class: "leise" }, stand.trim() ? "Kein bekanntes Muster erkannt. Probier ROT oder XOR weiter unten." : "Füg oben etwas ein, dann steht hier, wonach es aussieht.")]));
}

let neuZeichnen = () => {};
function neu() { merken(); neuZeichnen(); }

function parameterFeld(teil, n, p) {
  const setzen = (wert) => { teil.parameter[p.id] = wert; merken(); rechnen(); };
  const id = `par-${n}-${p.id}`;
  let feld;
  if (p.art === "auswahl") {
    feld = h("select", { id, class: "eingabe", onchange: (e) => setzen(e.target.value) },
      p.werte.map(([wert, name]) => h("option", { value: wert, selected: wert === teil.parameter[p.id] }, name)));
  } else if (p.art === "zahl") {
    feld = h("input", { id, class: "eingabe mono schmal", type: "number", min: p.min, max: p.max, value: teil.parameter[p.id], oninput: (e) => setzen(Number(e.target.value)) });
  } else {
    feld = h("input", { id, class: "eingabe mono", value: teil.parameter[p.id], spellcheck: false, autocomplete: "off", "data-fokus": id, oninput: (e) => setzen(e.target.value) });
  }
  return h("span", { class: "parameter" }, h("label", { for: id }, p.name), feld);
}

function schrittZeile(teil, n) {
  const op = operation(teil.id);
  const tauschen = (a, b) => { [rezept[a], rezept[b]] = [rezept[b], rezept[a]]; neu(); };
  return h("li", { class: "schritt" },
    h("div", { class: "schritt-kopf" },
      h("span", { class: "schritt-name" }, op.name),
      (op.parameter || []).map((p) => parameterFeld(teil, n, p)),
      h("span", { class: "schritt-knoepfe" },
        h("button", { class: "btn nur-bild", title: "Früher ausführen", "aria-label": `${op.name} früher ausführen`, disabled: n === 0, onclick: () => tauschen(n, n - 1) }, bild("hoch", 14)),
        h("button", { class: "btn nur-bild", title: "Später ausführen", "aria-label": `${op.name} später ausführen`, disabled: n === rezept.length - 1, onclick: () => tauschen(n, n + 1) }, bild("runter", 14)),
        h("button", { class: "btn nur-bild", title: "Schritt entfernen", "aria-label": `${op.name} entfernen`, onclick: () => { rezept.splice(n, 1); neu(); } }, bild("zu", 14)))),
    h("div", { class: "vorschau", id: `vorschau-${n}` }, ""));
}

function schrittWahl() {
  const gruppen = [...new Set(OPERATIONEN.map((op) => op.gruppe))];
  return h("select", {
    class: "eingabe wahl", "aria-label": "Schritt hinzufügen",
    onchange: (e) => { if (e.target.value) { rezept.push(schritt(e.target.value)); neu(); } },
  },
    h("option", { value: "" }, "Schritt hinzufügen …"),
    gruppen.map((gruppe) => h("optgroup", { label: gruppe },
      OPERATIONEN.filter((op) => op.gruppe === gruppe).map((op) => h("option", { value: op.id }, op.name)))));
}

function durchprobieren() {
  const rot = h("div", { class: "probe-liste" });
  const xor = h("div", { class: "probe-liste" });
  const fuellen = (el, zeilen) => el.replaceChildren(...zeilen);
  const stand = () => (ausgabe && rezept.length ? ausgabe : bytes(eingabe));
  return h("div", { class: "proben" },
    h("details", { ontoggle: (e) => { if (e.target.open) fuellen(rot, rotAlle(anzeigen(stand())).map((z) => h("button", { class: "probe", onclick: () => { rezept.push(schritt("rot", { n: z.n })); neu(); } }, h("span", { class: "probe-n" }, `ROT ${z.n}`), h("span", {}, kurz(z.text, 90))))); } },
      h("summary", {}, "Alle 25 ROT-Verschiebungen zeigen"), rot),
    h("details", { ontoggle: (e) => { if (e.target.open) fuellen(xor, xorEinzeln(stand()).map((k) => h("button", { class: "probe", onclick: () => { rezept.push(schritt("xor", { schluessel: k.schluessel.toString(16).padStart(2, "0"), format: "hex" })); neu(); } }, h("span", { class: "probe-n" }, `0x${k.schluessel.toString(16).padStart(2, "0")}`), h("span", {}, kurz(k.text, 90))))); } },
      h("summary", {}, "XOR mit einem einzelnen Byte durchprobieren"), xor),
    h("p", { class: "leise" }, "Beides rechnet auf dem aktuellen Stand, also auf der Ausgabe des Rezepts. Ein Klick hängt den Schritt an."));
}

export function kodierungZeichnen(zeichner) {
  neuZeichnen = zeichner;
  const mitte = document.getElementById("mitte");
  const fokus = document.activeElement?.dataset?.fokus;
  const blatt = h("div", { class: "blatt kodierung" },
    h("header", { class: "spiel-kopf" },
      h("h1", {}, "Kodierung"),
      h("p", { class: "beschreibung" }, "Schritte laufen von oben nach unten. Die Ausgabe des einen ist die Eingabe des nächsten.")),
    h("section", { class: "abschnitt" },
      h("label", { class: "ueber", for: "kod-eingabe" }, "Eingabe"),
      h("textarea", {
        id: "kod-eingabe", class: "eingabe mono kod-feld", rows: 5, value: eingabe, spellcheck: false, "data-fokus": "kod-eingabe",
        placeholder: "Text, Base64, Hex, ein Hash … einfach einfügen",
        oninput: (e) => { eingabe = e.target.value; merken(); rechnen(); },
      })),
    h("section", { class: "abschnitt" },
      h("div", { class: "ueber-zeile" }, h("h3", {}, "Rezept"),
        rezept.length ? h("button", { class: "btn klein", onclick: () => { rezept = []; neu(); } }, "Rezept leeren") : null),
      rezept.length ? h("ol", { class: "rezept" }, rezept.map(schrittZeile)) : h("p", { class: "leise" }, "Noch kein Schritt. Wähl einen aus der Liste oder nimm einen Vorschlag der Erkennung."),
      schrittWahl()),
    h("section", { class: "abschnitt" },
      h("div", { class: "ueber-zeile" }, h("label", { class: "ueber", for: "kod-ausgabe" }, "Ausgabe"), h("span", { class: "leise", id: "kod-art" })),
      h("textarea", { id: "kod-ausgabe", class: "eingabe mono kod-feld", rows: 5, readOnly: true, spellcheck: false }),
      h("div", { class: "knopfzeile" },
        h("button", { class: "btn haupt", onclick: () => { if (ausgabe) kopieren(anzeigen(ausgabe), "Ausgabe kopiert"); } }, "Ausgabe kopieren"),
        h("button", { class: "btn", onclick: () => { if (ausgabe) { eingabe = anzeigen(ausgabe); rezept = []; neu(); } } }, "Als neue Eingabe übernehmen"))),
    h("section", { class: "abschnitt" }, h("h3", {}, "Erkennung"), h("div", { id: "kod-funde", class: "funde" })),
    h("section", { class: "abschnitt" }, h("h3", {}, "Durchprobieren"), durchprobieren()));
  mitte.replaceChildren(blatt);
  if (fokus) document.querySelector(`[data-fokus="${CSS.escape(fokus)}"]`)?.focus({ preventScroll: true });
  rechnen();
}
