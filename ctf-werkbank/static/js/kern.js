// Gemeinsamer Zustand und kleine Helfer für alle Teile der Oberfläche.

export const zustand = {
  spiele: [], vorlagen: [], profile: [], einstellungen: {}, system: { werkzeuge: {}, vpn: {} },
  terminals: [], scans: [], version: {},
  ansicht: localStorage.getItem("werkbank.ansicht") || "ziele",
  spielId: localStorage.getItem("werkbank.spiel"),
  zielId: localStorage.getItem("werkbank.ziel"),
};

/** Element bauen: h("button", { class: "btn", onclick: … }, "Text", kind …) */
export function h(tag, attribute, ...kinder) {
  const el = document.createElement(tag);
  for (const [name, wert] of Object.entries(attribute || {})) {
    if (name === "spellcheck") { el.setAttribute(name, String(wert)); continue; }
    if (wert === null || wert === undefined || wert === false) continue;
    if (name.startsWith("on")) el.addEventListener(name.slice(2), wert);
    else if (name === "class") el.className = wert;
    else if (name === "html") el.innerHTML = wert;
    else if (name in el && !name.startsWith("aria") && name !== "list") el[name] = wert;
    else el.setAttribute(name, wert === true ? "" : wert);
  }
  for (const kind of kinder.flat(Infinity)) {
    if (kind === null || kind === undefined || kind === false) continue;
    el.append(kind instanceof Node ? kind : document.createTextNode(String(kind)));
  }
  return el;
}

const BILDER = {
  plus: "M12 5v14M5 12h14",
  zu: "M6 6l12 12M18 6L6 18",
  kopieren: "M9 9h10v11H9zM5 15V4h10",
  auge: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6z",
  flagge: "M6 21V4M6 5h11l-3 4 3 4H6",
  terminal: "M4 5h16v14H4zM8 10l3 2-3 2M13 15h3",
  muell: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13",
  laden: "M12 4v11M7 11l5 5 5-5M5 20h14",
  hoch: "M12 19V6M6 12l6-6 6 6",
  runter: "M12 5v13M6 12l6 6 6-6",
  aussen: "M14 5h5v5M19 5l-8 8M11 7H6v11h11v-5",
  haken: "M5 12l5 5 9-10",
  stopp: "M7 7h10v10H7z",
  rad: "M4 12a8 8 0 0114-5l2-2v6h-6l2-2a5 5 0 10 1 5",
  seite: "M4 5h16v14H4zM14 5v14",
  lupe: "M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4",
};

/** Kleines Liniensymbol (24er Raster). Rein dekorativ – der Knopf trägt den Namen. */
export function bild(name, groesse = 16) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", groesse);
  svg.setAttribute("height", groesse);
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("bild");
  const pfad = document.createElementNS("http://www.w3.org/2000/svg", "path");
  pfad.setAttribute("d", BILDER[name] || "");
  svg.append(pfad);
  return svg;
}

export class ApiFehler extends Error {}

export async function api(methode, pfad, daten) {
  let antwort;
  try {
    antwort = await fetch(pfad, {
      method: methode,
      headers: daten === undefined ? {} : { "Content-Type": "application/json" },
      body: daten === undefined ? undefined : JSON.stringify(daten),
    });
  } catch {
    throw new ApiFehler("Die Werkbank antwortet nicht mehr. Starte sie über ihr Symbol neu.");
  }
  let inhalt = {};
  try { inhalt = await antwort.json(); } catch { /* leer */ }
  if (!antwort.ok) throw new ApiFehler(inhalt.fehler || `Das hat nicht geklappt (Fehler ${antwort.status}).`);
  return inhalt;
}

/** Kurze Meldung unten links. art: "info" | "gut" | "fehler" */
export function melden(text, art = "info") {
  const el = h("div", { class: `meldung ${art}` }, text);
  document.getElementById("meldungen").append(el);
  setTimeout(() => el.remove(), art === "fehler" ? 9000 : 4000);
}

/** Für Knöpfe: Fehler der Aktion als Meldung zeigen statt in der Konsole zu verschwinden. */
export function versuchen(aktion) {
  return async (...args) => {
    try { return await aktion(...args); } catch (fehler) {
      melden(fehler instanceof ApiFehler ? fehler.message : `Unerwarteter Fehler: ${fehler.message}`, "fehler");
      if (!(fehler instanceof ApiFehler)) console.error(fehler);
    }
  };
}

export async function kopieren(text, was = "Kopiert") {
  try {
    await navigator.clipboard.writeText(text);
    melden(`${was}.`, "gut");
  } catch {
    melden("Die Zwischenablage ist nicht erreichbar.", "fehler");
  }
}

// -- Neu zeichnen, ohne einen laufenden Klick zu verschlucken ---------------
// Wird ein Bereich zwischen Drücken und Loslassen der Maus ersetzt, geht der Klick verloren.
// Deshalb wartet spaeter() bis zum Loslassen.
let gedrueckt = false;
const wartend = new Set();
addEventListener("pointerdown", () => { gedrueckt = true; }, true);
for (const name of ["pointerup", "pointercancel"]) {
  addEventListener(name, () => {
    gedrueckt = false;
    setTimeout(() => { const jetzt = [...wartend]; wartend.clear(); jetzt.forEach((f) => f()); }, 0);
  }, true);
}
export function spaeter(funktion) {
  if (gedrueckt) wartend.add(funktion); else funktion();
}

// -- Auswahl -----------------------------------------------------------------
export function spielAktuell() {
  return zustand.spiele.find((s) => s.id === zustand.spielId) || null;
}

export function zielAktuell() {
  const spiel = spielAktuell();
  return spiel ? spiel.ziele.find((z) => z.id === zustand.zielId) || null : null;
}

export function zielFinden(zielId) {
  for (const spiel of zustand.spiele) {
    const ziel = spiel.ziele.find((z) => z.id === zielId);
    if (ziel) return { spiel, ziel };
  }
  return null;
}

export function auswaehlen(spielId, zielId) {
  zustand.spielId = spielId;
  zustand.zielId = zielId;
  localStorage.setItem("werkbank.spiel", spielId || "");
  localStorage.setItem("werkbank.ziel", zielId || "");
}

/** Das erste ungelöste Ziel eines Spiels – dort macht man weiter. */
export function naechstesOffenes(spiel) {
  return (spiel.ziele.find((z) => !z.geloest) || spiel.ziele[spiel.ziele.length - 1] || {}).id || null;
}

export function befehlSsh(ziel) {
  const port = ziel.port || 22;
  return `ssh ${ziel.benutzer || "benutzer"}@${ziel.host || "host"}${port !== 22 ? ` -p ${port}` : ""}`;
}

export function datum(sekunden) {
  return new Date(sekunden * 1000).toLocaleString("de-DE", { day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit" });
}
