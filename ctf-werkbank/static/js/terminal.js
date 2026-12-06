// Das Terminal-Dock: Reiter mit xterm.js, verbunden per WebSocket mit den Sitzungen des Servers.

import { api, bild, h, kopieren, melden, versuchen, zielFinden, zustand } from "./kern.js";
import { flagAusTerminal } from "./ziele.js";

const offen = new Map();  // id -> { info, term, fit, ws, el }
let aktiv = null;
let beiKodierung = () => {};
export function kodierungSetzen(funktion) { beiKodierung = funktion; }

const FARBEN = {
  background: "#0c1219", foreground: "#dbe3ea", cursor: "#e2b257", cursorAccent: "#0c1219",
  selectionBackground: "#3b4d63", selectionInactiveBackground: "#2c3a4b",
  black: "#1a2430", red: "#f0786b", green: "#5fcf96", yellow: "#e2b257", blue: "#6ea8e8", magenta: "#c08fe0", cyan: "#5cc8d0", white: "#c9d3dd",
  brightBlack: "#6f8196", brightRed: "#ff9a8f", brightGreen: "#8be3b4", brightYellow: "#f2cc80", brightBlue: "#9cc4f2",
  brightMagenta: "#d6b0ee", brightCyan: "#8adde3", brightWhite: "#f4f7fa",
};

const kodierer = new TextEncoder();

function senden(eintrag, text) {
  if (eintrag.ws && eintrag.ws.readyState === WebSocket.OPEN) eintrag.ws.send(kodierer.encode(text));
}

function anlegen(info) {
  const el = h("div", { class: "schirm", hidden: true });
  document.getElementById("schirme").append(el);
  const term = new Terminal({
    fontFamily: '"IBM Plex Mono", ui-monospace, monospace', fontSize: 14, lineHeight: 1.25, cursorBlink: true,
    scrollback: 8000, theme: FARBEN, allowProposedApi: false, macOptionIsMeta: true,
  });
  const fit = new FitAddon.FitAddon();
  term.loadAddon(fit);
  term.open(el);
  const eintrag = { info, term, fit, el, ws: null };

  // Strg+Umschalt+C/V wie in jedem Linux-Terminal
  term.attachCustomKeyEventHandler((e) => {
    if (e.type !== "keydown" || !e.ctrlKey || !e.shiftKey) return true;
    if (e.code === "KeyC") { if (term.hasSelection()) navigator.clipboard.writeText(term.getSelection()).catch(() => {}); e.preventDefault(); return false; }
    if (e.code === "KeyV") { navigator.clipboard.readText().then((text) => term.paste(text)).catch(() => {}); e.preventDefault(); return false; }
    return true;
  });
  term.onData((daten) => senden(eintrag, daten));
  term.onResize(({ cols, rows }) => {
    if (eintrag.ws && eintrag.ws.readyState === WebSocket.OPEN) eintrag.ws.send(JSON.stringify({ typ: "groesse", spalten: cols, zeilen: rows }));
  });
  term.onSelectionChange(() => { if (aktiv === info.id) werkzeugeZeichnen(); });

  const ws = new WebSocket(`ws://${location.host}/ws/terminal/${info.id}`);
  ws.binaryType = "arraybuffer";
  ws.onopen = () => { ws.send(JSON.stringify({ typ: "groesse", spalten: term.cols, zeilen: term.rows })); };
  ws.onmessage = (e) => {
    if (typeof e.data !== "string") return term.write(new Uint8Array(e.data));
    try {
      const nachricht = JSON.parse(e.data);
      if (nachricht.typ === "ende") beendet(eintrag, nachricht.code);
    } catch { /* unbekannte Nachricht */ }
  };
  ws.onclose = () => {
    const stand = (zustand.terminals || []).find((t) => t.id === info.id);
    if (stand && !stand.laeuft) beendet(eintrag, stand.code);
  };
  eintrag.ws = ws;
  offen.set(info.id, eintrag);
  return eintrag;
}

function beendet(eintrag, code) {
  if (!eintrag.info.laeuft) return;
  eintrag.info.laeuft = false;
  eintrag.info.code = code;
  eintrag.term.write(`\r\n\x1b[38;5;245m[beendet${code ? `, Code ${code}` : ""}]\x1b[0m\r\n`);
  eintrag.term.options.cursorBlink = false;
  reiterZeichnen();
}

function entfernen(id) {
  const eintrag = offen.get(id);
  if (!eintrag) return;
  try { eintrag.ws.close(); } catch { /* schon zu */ }
  eintrag.term.dispose();
  eintrag.el.remove();
  offen.delete(id);
  if (aktiv === id) aktiv = [...offen.keys()].pop() || null;
}

const schliessen = (id) => versuchen(async () => {
  entfernen(id);
  zeigen(aktiv);
  await api("DELETE", `/api/terminals/${id}`);
});

function zeigen(id, fokus = true) {
  aktiv = id && offen.has(id) ? id : [...offen.keys()].pop() || null;
  for (const [sid, eintrag] of offen) eintrag.el.hidden = sid !== aktiv;
  document.getElementById("dock-leer").hidden = offen.size > 0;
  reiterZeichnen();
  werkzeugeZeichnen();
  anpassen();
  if (aktiv && fokus) offen.get(aktiv).term.focus();
}

function anpassen() {
  const eintrag = offen.get(aktiv);
  if (!eintrag || eintrag.el.hidden || !eintrag.el.clientWidth) return;
  try { eintrag.fit.fit(); } catch { /* noch nicht sichtbar */ }
}

function reiterZeichnen() {
  const reiter = document.getElementById("reiter");
  if (!reiter) return;
  reiter.replaceChildren(
    ...[...offen.values()].map(({ info }) => h("div", { class: `reiter${info.id === aktiv ? " aktiv" : ""}${info.laeuft ? "" : " aus"}` },
      h("button", { class: "reiter-name", title: info.befehl, onclick: () => zeigen(info.id) },
        h("span", { class: "lampe", "aria-hidden": "true" }), info.titel),
      h("button", { class: "reiter-zu", title: "Terminal schließen", "aria-label": `${info.titel} schließen`, onclick: schliessen(info.id) }, bild("zu", 12)))),
    h("button", { class: "reiter-neu", title: "Lokale Shell öffnen", "aria-label": "Lokale Shell öffnen", onclick: versuchen(() => terminalStarten({ art: "shell" })) }, bild("plus", 14)));
}

function werkzeugeZeichnen() {
  const leiste = document.getElementById("dock-werkzeuge");
  if (!leiste) return;
  const eintrag = offen.get(aktiv);
  if (!eintrag) return leiste.replaceChildren();
  const fund = eintrag.info.ziel_id ? zielFinden(eintrag.info.ziel_id) : null;
  const auswahl = eintrag.term.hasSelection() ? eintrag.term.getSelection().trim() : "";
  const knoepfe = [];
  if (fund && fund.ziel.passwort && eintrag.info.laeuft) {
    knoepfe.push(h("button", {
      class: "btn klein", title: "Tippt das gespeicherte Passwort dieses Levels ins Terminal",
      onclick: () => { senden(eintrag, `${fund.ziel.passwort}\n`); eintrag.term.focus(); },
    }, "Passwort eingeben"));
  }
  knoepfe.push(h("span", { class: "leise", title: "Markiere Text im Terminal, dann werden diese Knöpfe aktiv" }, "Markierung:"));
  if (fund) {
    const naechstes = fund.spiel.kette ? fund.spiel.ziele[fund.spiel.ziele.indexOf(fund.ziel) + 1] : null;
    knoepfe.push(h("button", {
      class: "btn klein", disabled: !auswahl || /\s/.test(auswahl),
      title: naechstes ? `Speichert die markierte Stelle als gefundenes Passwort und als Login für ${naechstes.name}` : "Speichert die markierte Stelle als Flag bei diesem Ziel",
      onclick: versuchen(async () => { await flagAusTerminal(eintrag.info.ziel_id, auswahl); eintrag.term.clearSelection(); }),
    }, naechstes ? `Passwort für ${naechstes.name}` : "Als Flag speichern"));
  }
  knoepfe.push(
    h("button", { class: "btn klein", disabled: !auswahl, onclick: () => { beiKodierung(eintrag.term.getSelection()); } }, "In die Kodierung"),
    h("button", { class: "btn klein nur-bild", disabled: !auswahl, title: "Markierung kopieren (Strg+Umschalt+C)", "aria-label": "Markierung kopieren", onclick: () => kopieren(eintrag.term.getSelection(), "Markierung kopiert") }, bild("kopieren", 14)));
  leiste.replaceChildren(...knoepfe);
}

/** Neues Terminal über den Server starten und zeigen. daten: { art, ziel_id?, host?, port?, benutzer?, pakete? } */
export async function terminalStarten(daten) {
  const { terminal } = await api("POST", "/api/terminals", daten);
  dockOeffnen();
  await schriftBereit;
  if (!offen.has(terminal.id)) anlegen(terminal);
  zeigen(terminal.id);
  return terminal;
}

/** Lokale Shell öffnen und optional einen Befehl hineintippen (ohne Enter – zum Lesen vor dem Ausführen). */
export async function oeffneShell(befehl = "") {
  const terminal = await terminalStarten({ art: "shell" });
  if (!befehl) return terminal;
  const eintrag = offen.get(terminal.id);
  // Kurz warten, bis die Shell ihre Eingabeaufforderung gezeigt hat, dann den Befehl tippen.
  setTimeout(() => { if (eintrag) { senden(eintrag, befehl); eintrag.term.focus(); } }, 350);
  return terminal;
}

/** Abgleich mit der Liste des Servers (beim Start und wenn sich dort etwas ändert). */
export async function terminalsAbgleichen(liste) {
  zustand.terminals = liste;
  await schriftBereit;
  const ids = new Set(liste.map((t) => t.id));
  let geaendert = false;
  for (const id of [...offen.keys()]) if (!ids.has(id)) { entfernen(id); geaendert = true; }
  for (const info of liste) {
    const eintrag = offen.get(info.id);
    if (!eintrag) { anlegen({ ...info, laeuft: true }); geaendert = true; }  // „beendet“ meldet die Sitzung selbst, nach ihrem Verlauf
    // Ist die Leitung offen, meldet sie das Ende selbst – nach der letzten Ausgabe. Die Liste kann sie überholen.
    else if (!info.laeuft && eintrag.info.laeuft && eintrag.ws.readyState > WebSocket.OPEN) beendet(eintrag, info.code);
  }
  if (geaendert) zeigen(aktiv, false); else reiterZeichnen();
}

// Erst messen, wenn die Schrift da ist – sonst stimmen die Spaltenbreiten nicht.
const schriftBereit = Promise.race([
  document.fonts.load('14px "IBM Plex Mono"').catch(() => {}),
  new Promise((fertig) => setTimeout(fertig, 1500)),
]);

// -- Dock ---------------------------------------------------------------------

export function dockOeffnen() {
  document.getElementById("app").classList.remove("dock-zu");
  localStorage.setItem("werkbank.dock", "auf");
  requestAnimationFrame(anpassen);
}

export function dockUmschalten() {
  const zu = document.getElementById("app").classList.toggle("dock-zu");
  localStorage.setItem("werkbank.dock", zu ? "zu" : "auf");
  if (!zu) requestAnimationFrame(() => zeigen(aktiv));
}

export function dockEinrichten() {
  const app = document.getElementById("app");
  const dock = document.getElementById("dock");
  dock.replaceChildren(
    h("div", { class: "dock-kopf" }, h("div", { class: "reiterleiste", id: "reiter" })),
    h("div", { class: "dock-werkzeuge", id: "dock-werkzeuge" }),
    h("div", { class: "schirme", id: "schirme" },
      h("div", { class: "dock-leer", id: "dock-leer" },
        h("p", { class: "dock-leer-titel" }, "Noch kein Terminal offen"),
        h("p", {}, "Verbinde dich aus einem Level heraus, oder öffne eine Shell auf deinem Rechner."),
        h("button", { class: "btn", onclick: versuchen(() => terminalStarten({ art: "shell" })) }, bild("terminal"), "Lokale Shell öffnen"))));
  if (localStorage.getItem("werkbank.dock") === "zu") app.classList.add("dock-zu");
  const breite = Number(localStorage.getItem("werkbank.dockbreite"));
  if (breite) app.style.setProperty("--dock", `${breite}px`);

  // Breite mit dem Griff ziehen (oder mit den Pfeiltasten, wenn er den Fokus hat)
  const griff = document.getElementById("griff");
  const setzen = (px) => {
    const grenze = Math.max(320, Math.min(px, innerWidth - 700));
    app.style.setProperty("--dock", `${grenze}px`);
    localStorage.setItem("werkbank.dockbreite", String(Math.round(grenze)));
    anpassen();
  };
  griff.tabIndex = 0;
  griff.addEventListener("pointerdown", (e) => {
    griff.setPointerCapture(e.pointerId);
    app.classList.add("zieht");
    const bewegen = (ev) => setzen(innerWidth - ev.clientX);
    const ende = () => { app.classList.remove("zieht"); griff.removeEventListener("pointermove", bewegen); griff.removeEventListener("pointerup", ende); };
    griff.addEventListener("pointermove", bewegen);
    griff.addEventListener("pointerup", ende);
  });
  griff.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") setzen(dock.clientWidth + 40);
    if (e.key === "ArrowRight") setzen(dock.clientWidth - 40);
  });
  new ResizeObserver(anpassen).observe(document.getElementById("schirme"));
  reiterZeichnen();
}
