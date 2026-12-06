// Schnellsuche (Strg+K): ein Feld, das zu jedem Reiter, Ziel, Spickzettel-Befehl und eigenen Werkzeug führt.
// Dazu die Tastenkürzel Alt+1 bis Alt+4 für die Reiter. Im Terminal bleiben alle Tasten beim Terminal.

import { bild, h, kopieren, auswaehlen, versuchen, zustand } from "./kern.js";
import { SPICK } from "./spick.js";
import { dockUmschalten, oeffneShell, terminalStarten } from "./terminal.js";
import { einsetzen, werkzeugBereich, werkzeugOeffnen } from "./werkzeuge.js";
import { claudeBereich } from "./assistent.js";
import { spielHinzufuegen } from "./ziele.js";

const REITER = ["ziele", "werkzeuge", "kodierung", "assistent"];
const HOECHSTENS = 40;

let zuAnsicht = () => {};
let dialog = null;

/** Alles, was sich finden lässt. Wird bei jedem Öffnen frisch gebaut, damit neue Ziele und Werkzeuge dabei sind. */
function eintraege() {
  const liste = [];
  const dazu = (gruppe, titel, zusatz, tun, mehr = {}) => liste.push({ gruppe, titel, zusatz, tun, ...mehr });

  dazu("Reiter", "Ziele", "Spiele, Levels, Flags und Notizen", () => zuAnsicht("ziele"), { kuerzel: "Alt 1" });
  dazu("Reiter", "Werkzeuge", "Scannen und verbinden ohne Ziel", () => { werkzeugBereich("netzwerk"); zuAnsicht("werkzeuge"); }, { kuerzel: "Alt 2", worte: "netzwerk portscan ssh netcat dns nmap" });
  dazu("Reiter", "Web-Anfrage", "Werkzeuge", () => { werkzeugBereich("web"); zuAnsicht("werkzeuge"); }, { worte: "http curl kopfzeilen cookie post" });
  dazu("Reiter", "Spickzettel", "Werkzeuge", () => { werkzeugBereich("spick"); zuAnsicht("werkzeuge"); }, { worte: "befehle cheat sheet" });
  dazu("Reiter", "Einrichtung", "Fehlende Programme installieren, als Geschenk verpacken", () => { werkzeugBereich("einrichtung"); zuAnsicht("werkzeuge"); }, { worte: "apt installieren zip verschenken" });
  dazu("Reiter", "Kodierung", "Base64, Hex, ROT, XOR, Hashes erkennen", () => zuAnsicht("kodierung"), { kuerzel: "Alt 3", worte: "dekodieren rezept" });
  dazu("Reiter", "Claude", "Chat", () => { claudeBereich("chat"); zuAnsicht("assistent"); }, { kuerzel: "Alt 4", worte: "fragen ki assistent" });
  dazu("Reiter", "Eigene Werkzeuge", "Claude", () => { claudeBereich("werkzeuge"); zuAnsicht("assistent"); }, { worte: "skripte" });

  dazu("Aktionen", "Lokale Shell öffnen", "Terminal auf deinem Rechner", versuchen(() => oeffneShell()), { worte: "bash konsole" });
  dazu("Aktionen", "Terminal ein- oder ausblenden", "", dockUmschalten, { worte: "dock" });
  dazu("Aktionen", "Spiel hinzufügen", "Bandit, Natas, TryHackMe-Raum, eigenes Ziel", () => { zuAnsicht("ziele"); spielHinzufuegen(); }, { worte: "neu vorlage raum" });

  dazu("Reiter", "Knacken & Dateien", "Hashcat, John, Binwalk, Steghide … mit Formular", () => { werkzeugBereich("kasten"); zuAnsicht("werkzeuge"); }, { worte: "werkzeugkasten passwort hash datei stego forensik" });
  for (const w of zustand.werkzeugkasten || []) {
    const fehlt = !(zustand.system?.werkzeuge?.[w.prog]?.da);
    dazu("Werkzeugkasten", w.name, fehlt ? `${w.wozu} (nicht installiert)` : w.wozu,
      () => { werkzeugOeffnen(w.id); zuAnsicht("werkzeuge"); }, { worte: `${w.prog} ${w.gruppe}`, nurBeiSuche: true });
  }

  for (const skript of zustand.skripte || []) {
    dazu("Eigene Werkzeuge", skript.name || "Ohne Namen", skript.beschreibung || "Im Terminal ausführen",
      versuchen(() => terminalStarten({ art: "skript", skript_id: skript.id })), { worte: `skript ausführen ${skript.interpreter}` });
  }

  for (const spiel of zustand.spiele) {
    for (const ziel of spiel.ziele) {
      dazu("Ziele", `${spiel.name}: ${ziel.name}`, ziel.host || "", () => { auswaehlen(spiel.id, ziel.id); zuAnsicht("ziele"); },
        { worte: ziel.geloest ? "gelöst" : "offen", geloest: ziel.geloest, nurBeiSuche: true });
    }
  }

  for (const gruppe of SPICK) {
    for (const e of gruppe.eintraege) {
      const befehl = einsetzen(e.befehl);
      dazu("Befehle", e.text, befehl, versuchen(() => oeffneShell(befehl)),
        { worte: `${gruppe.gruppe} ${e.prog}`, mono: true, kopie: befehl, nurBeiSuche: true });
    }
  }
  return liste;
}

/** Jedes Wort der Suche muss vorkommen. Treffer im Titel zählen mehr, am Wortanfang noch mehr. */
function bewerten(eintrag, worte) {
  const titel = eintrag.titel.toLowerCase();
  const rest = `${eintrag.zusatz} ${eintrag.worte || ""} ${eintrag.gruppe}`.toLowerCase();
  let punkte = 0;
  for (const wort of worte) {
    const ort = titel.indexOf(wort);
    if (ort === 0) punkte += 6;
    else if (ort > 0 && /[\s:\-/]/.test(titel[ort - 1])) punkte += 4;
    else if (ort > 0) punkte += 3;
    else if (rest.includes(wort)) punkte += 1;
    else return 0;
  }
  return punkte;
}

function suchen(alle, text) {
  const worte = text.toLowerCase().split(/\s+/).filter(Boolean);
  if (!worte.length) return alle.filter((e) => !e.nurBeiSuche);
  return alle.map((e, n) => ({ e, n, punkte: bewerten(e, worte) }))
    .filter((t) => t.punkte > 0)
    .sort((a, b) => b.punkte - a.punkte || a.n - b.n)
    .slice(0, HOECHSTENS).map((t) => t.e);
}

export function paletteOeffnen() {
  if (dialog) return;
  const alle = eintraege();
  let treffer = [];
  let wahl = 0;

  const feld = h("input", {
    class: "palette-feld", type: "text", spellcheck: false, autocomplete: "off", role: "combobox",
    "aria-expanded": "true", "aria-controls": "palette-liste", "aria-label": "Suchen",
    placeholder: "Reiter, Level, Befehl oder Werkzeug suchen",
  });
  const liste = h("div", { class: "palette-liste", id: "palette-liste", role: "listbox" });
  const fuss = h("div", { class: "palette-fuss" });
  dialog = h("dialog", { class: "palette", "aria-label": "Schnellsuche" },
    h("div", { class: "palette-kopf" }, bild("lupe", 18), feld), liste, fuss);

  const ausfuehren = (eintrag, kopie = false) => {
    if (!eintrag) return;
    dialog.close();
    if (kopie && eintrag.kopie) kopieren(eintrag.kopie, "Befehl kopiert"); else eintrag.tun();
  };

  const markieren = () => {
    liste.querySelectorAll(".palette-eintrag").forEach((el, n) => {
      el.classList.toggle("gewaehlt", n === wahl);
      el.setAttribute("aria-selected", String(n === wahl));
      if (n === wahl) { el.scrollIntoView({ block: "nearest" }); feld.setAttribute("aria-activedescendant", el.id); }
    });
    const eintrag = treffer[wahl];
    fuss.replaceChildren(
      h("span", {}, h("kbd", {}, "Enter"), eintrag?.kopie ? "tippt den Befehl in eine Shell" : "öffnet"),
      eintrag?.kopie ? h("span", {}, h("kbd", {}, "Umschalt"), h("kbd", {}, "Enter"), "kopiert") : null,
      h("span", {}, h("kbd", {}, "Esc"), "schließt"));
  };

  const zeichnen = () => {
    treffer = suchen(alle, feld.value);
    wahl = 0;
    const kinder = [];
    let gruppe = null;
    treffer.forEach((e, n) => {
      if (e.gruppe !== gruppe) { gruppe = e.gruppe; kinder.push(h("div", { class: "palette-gruppe" }, gruppe)); }
      kinder.push(h("div", {
        class: `palette-eintrag${e.geloest ? " geloest" : ""}`, id: `palette-${n}`, role: "option",
        onclick: (ev) => ausfuehren(e, ev.shiftKey), onpointermove: () => { if (wahl !== n) { wahl = n; markieren(); } },
      },
        h("span", { class: "palette-titel" }, e.titel),
        e.zusatz ? h("span", { class: `palette-zusatz${e.mono ? " mono" : ""}` }, e.zusatz) : null,
        e.kuerzel ? h("kbd", {}, e.kuerzel) : null));
    });
    if (!treffer.length) kinder.push(h("p", { class: "palette-leer" }, "Nichts gefunden. Versuch ein anderes Wort, etwa den Namen eines Programms oder eines Levels."));
    liste.replaceChildren(...kinder);
    markieren();
  };

  feld.addEventListener("input", zeichnen);
  feld.addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
      ev.preventDefault();
      if (treffer.length) wahl = (wahl + (ev.key === "ArrowDown" ? 1 : -1) + treffer.length) % treffer.length;
      markieren();
    } else if (ev.key === "Enter") {
      ev.preventDefault();
      ausfuehren(treffer[wahl], ev.shiftKey);
    }
  });
  dialog.addEventListener("click", (ev) => { if (ev.target === dialog) dialog.close(); });  // Klick daneben
  dialog.addEventListener("close", () => { dialog.remove(); dialog = null; });
  document.body.append(dialog);
  zeichnen();
  dialog.showModal();
  feld.focus();
}

/** Tastenkürzel anmelden. `ansicht(name)` schaltet den Reiter um und zeichnet neu. */
export function paletteEinrichten(ansicht) {
  zuAnsicht = ansicht;
  addEventListener("keydown", (ev) => {
    if (ev.target instanceof Element && ev.target.closest(".dock")) return;  // im Terminal gehören die Tasten der Shell
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && !ev.shiftKey && ev.key.toLowerCase() === "k") {
      ev.preventDefault();
      paletteOeffnen();
    } else if (ev.altKey && !ev.ctrlKey && !ev.metaKey && ["1", "2", "3", "4"].includes(ev.key) && !document.querySelector("dialog[open]")) {
      ev.preventDefault();
      ansicht(REITER[Number(ev.key) - 1]);
    }
  });
}
