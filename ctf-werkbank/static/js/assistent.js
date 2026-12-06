// Reiter „Claude": ein Chat über das lokal installierte Claude Code und eigene Skripte als Werkzeuge.
// Der Chat antwortet und schlägt vor; er führt nichts von selbst aus. Skripte laufen erst auf Knopfdruck,
// sichtbar im Terminal.

import { api, bild, h, kopieren, melden, versuchen, zustand } from "./kern.js";
import { oeffneShell, terminalStarten } from "./terminal.js";

const stand = {
  bereich: localStorage.getItem("werkbank.claude.bereich") || "chat",
  verlauf: JSON.parse(localStorage.getItem("werkbank.claude.verlauf") || "[]"),
  laufId: null,
  entwurf: null,  // { id?, name, interpreter, code, beschreibung }
  angemeldet: null,  // true, false oder null (noch nicht geprüft oder nicht feststellbar)
  geprueft: false,
};
let neu = () => {};

function sichern() {
  localStorage.setItem("werkbank.claude.bereich", stand.bereich);
  // Nur die letzten Nachrichten merken, und keine halben Antworten.
  const kurz = stand.verlauf.filter((n) => !n.laeuft).slice(-40);
  localStorage.setItem("werkbank.claude.verlauf", JSON.stringify(kurz));
}

// -- Chat ---------------------------------------------------------------------

function nachrichtKnoten(nachricht) {
  const el = h("div", { class: `claude-nachricht ${nachricht.rolle}` });
  el.append(h("div", { class: "claude-wer" }, nachricht.rolle === "du" ? "Du" : "Claude"));
  if (nachricht.laeuft) {
    el.append(h("pre", { class: "claude-text laeuft" }, nachricht.text || "…"));
  } else if (nachricht.fehler) {
    el.append(h("p", { class: "claude-fehler" }, nachricht.fehler), ...(nachricht.text ? [koerper(nachricht.text)] : []));
  } else {
    el.append(koerper(nachricht.text));
  }
  return el;
}

/** Antworttext in Absätze und Code-Blöcke aufteilen (einfaches Markdown mit ```-Zäunen). */
function koerper(text) {
  const teile = [];
  const re = /```([^\n`]*)\n?([\s\S]*?)```/g;
  let letztes = 0, treffer;
  while ((treffer = re.exec(text))) {
    if (treffer.index > letztes) teile.push(absatz(text.slice(letztes, treffer.index)));
    teile.push(codeBlock(treffer[2].replace(/\n$/, ""), treffer[1].trim()));
    letztes = re.lastIndex;
  }
  if (letztes < text.length) teile.push(absatz(text.slice(letztes)));
  return h("div", { class: "claude-text" }, teile.filter(Boolean));
}

function absatz(text) {
  text = text.replace(/^\n+|\n+$/g, "");
  return text ? h("p", { class: "claude-absatz" }, text) : null;
}

function codeBlock(code, sprache) {
  const interpreter = spracheZuInterpreter(sprache);
  return h("div", { class: "claude-code" },
    h("pre", { class: "mono" }, code),
    h("div", { class: "claude-code-knoepfe" },
      h("button", { class: "btn klein nur-bild", title: "Kopieren", "aria-label": "Code kopieren", onclick: () => kopieren(code, "Kopiert") }, bild("kopieren", 14)),
      h("button", { class: "btn klein", title: "Öffnet eine Shell und tippt den Code hinein (ohne Enter)", onclick: versuchen(() => oeffneShell(code)) }, "In die Shell"),
      interpreter ? h("button", { class: "btn klein", title: "Als eigenes Werkzeug speichern", onclick: () => alsWerkzeug(code, interpreter) }, "Als Werkzeug") : null));
}

function spracheZuInterpreter(sprache) {
  const karte = { bash: "bash", sh: "sh", shell: "bash", python: "python3", py: "python3", python3: "python3",
    javascript: "node", js: "node", node: "node", perl: "perl", pl: "perl", ruby: "ruby", rb: "ruby", php: "php" };
  const name = karte[(sprache || "").toLowerCase()];
  return name && zustand.system.interpreter?.[name] ? name : null;
}

function senden() {
  const feld = document.getElementById("claude-frage");
  const frage = feld.value.trim();
  if (!frage) return;
  return versuchen(async () => {
    const { lauf } = await api("POST", "/api/assistent", { frage });
    stand.laufId = lauf.id;
    stand.verlauf.push({ rolle: "du", text: frage });
    stand.verlauf.push({ rolle: "claude", text: "", laeuft: true, id: lauf.id });
    feld.value = "";
    sichern();
    neu();
  })();
}

export function assistentEreignis(daten) {
  const nachricht = stand.verlauf.find((n) => n.id === daten.id && n.laeuft);
  if (!nachricht) return;
  if (!daten.fertig) {
    nachricht.text += daten.delta || "";
    const pre = document.querySelector(".claude-nachricht .claude-text.laeuft");
    if (pre) { pre.textContent = nachricht.text || "…"; pre.scrollIntoView({ block: "nearest" }); }
    return;
  }
  nachricht.laeuft = false;
  nachricht.id = null;
  if (daten.fehler) nachricht.fehler = daten.fehler;
  if (/nicht angemeldet/.test(daten.fehler || "")) pruefen(false);  // zeigt oben den Schritt zum Anmelden
  if (daten.text) nachricht.text = daten.text;
  if (stand.laufId === daten.id) stand.laufId = null;
  sichern();
  if (zustand.ansicht === "assistent" && stand.bereich === "chat") neu();
}

// -- Einrichtung: Claude Code installieren und anmelden --------------------------

/** Fragt den Server, ob Claude Code da und angemeldet ist, und zeichnet neu, wenn sich etwas geändert hat. */
async function pruefen(laut = true) {
  let antwort;
  try {
    antwort = (await api("POST", "/api/assistent/pruefen", {})).assistent;
  } catch (fehler) {
    if (laut) melden(fehler.message, "fehler");
    return;
  }
  const vorher = `${zustand.system.assistent?.da}/${stand.angemeldet}`;
  stand.angemeldet = antwort.angemeldet;
  zustand.system.assistent = { ...zustand.system.assistent, ...antwort };
  if (laut) {
    if (!antwort.da) melden("Claude Code ist noch nicht installiert.");
    else if (antwort.angemeldet === false) melden("Claude Code ist installiert, aber noch nicht angemeldet.");
    else melden("Claude Code ist bereit.", "gut");
  }
  if (vorher !== `${antwort.da}/${antwort.angemeldet}` && zustand.ansicht === "assistent" && stand.bereich === "chat") neu();
}

let nachsehen = null;

function schritt(nummer, erledigt, titel, ...inhalt) {
  return h("li", { class: `claude-schritt${erledigt ? " erledigt" : ""}` },
    h("span", { class: "claude-schritt-nr", "aria-hidden": "true" }, erledigt ? bild("haken", 14) : String(nummer)),
    h("div", { class: "claude-schritt-text" }, h("strong", {}, titel), ...inhalt));
}

function einrichten(assistent) {
  const befehl = assistent.installieren || "curl -fsSL https://claude.ai/install.sh | bash";
  const anmelden = versuchen(async () => {
    await terminalStarten({ art: "claude-anmelden" });
    melden("Die Anmeldung läuft im Terminal und öffnet deinen Browser. Sobald sie durch ist, geht der Chat hier auf.", "gut");
    // Ein paar Minuten lang nachsehen, ob die Anmeldung geklappt hat – dann verschwindet die Einrichtung von selbst.
    clearInterval(nachsehen);
    let runden = 0;
    nachsehen = setInterval(async () => {
      await pruefen(false);
      if (stand.angemeldet !== false || ++runden >= 60) clearInterval(nachsehen);
    }, 3000);
  });
  return h("section", { class: "abschnitt claude-einrichten" },
    h("h3", {}, "Claude Code einrichten"),
    h("p", { class: "leise" }, "Der Chat läuft über Claude Code, das Programm fürs Terminal. Die Desktop-App von Claude reicht dafür nicht."),
    h("ol", { class: "claude-schritte" },
      schritt(1, assistent.da, assistent.da ? "Installiert" : "Installieren",
        assistent.da
          ? h("p", { class: "leise mono" }, assistent.pfad || "")
          : h("div", { class: "claude-befehl" },
              h("code", { class: "mono" }, befehl),
              h("button", { class: "btn klein nur-bild", title: "Befehl kopieren", "aria-label": "Befehl kopieren", onclick: () => kopieren(befehl, "Befehl kopiert") }, bild("kopieren", 14)),
              h("button", { class: "btn klein haupt", title: "Öffnet eine Shell und tippt den Befehl hinein. Enter drückst du selbst.", onclick: versuchen(() => oeffneShell(befehl)) }, "Ins Terminal tippen")),
        assistent.da ? null : h("p", { class: "leise" }, "Der Befehl steht so in der Anleitung von Anthropic. Im Terminal drückst du noch Enter und wartest, bis er fertig ist.")),
      schritt(2, false, "Anmelden",
        h("p", { class: "leise" }, "Öffnet die Anmeldung im Browser. Du brauchst ein Claude-Abo (Pro oder Max) oder ein Console-Konto, der kostenlose Zugang reicht für Claude Code nicht."),
        h("div", { class: "knopfzeile" },
          h("button", { class: `btn${assistent.da ? " haupt" : ""}`, disabled: !assistent.da, onclick: anmelden }, "Anmelden"),
          h("button", { class: "btn", onclick: () => pruefen(true) }, "Erneut prüfen")))),
    h("p", { class: "leise" },
      h("a", { href: assistent.anleitung || "https://code.claude.com/docs/en/setup", target: "_blank", rel: "noreferrer" }, "Anleitung von Anthropic"),
      ". Verschenkst du die App, richtet die beschenkte Person das mit ihrem eigenen Konto ein."));
}

function chat() {
  const assistent = zustand.system.assistent || {};
  const da = Boolean(assistent.da);
  const bereit = da && stand.angemeldet !== false;
  if (!stand.geprueft) { stand.geprueft = true; pruefen(false); }
  const liste = h("div", { class: "claude-verlauf", id: "claude-verlauf" },
    stand.verlauf.length ? stand.verlauf.map(nachrichtKnoten)
      : h("div", { class: "claude-leer" },
          h("p", { class: "claude-leer-titel" }, "Frag Claude"),
          h("p", {}, "Zum Beispiel: wie du bei Bandit Level 5 die Datei mit der richtigen Größe findest, oder ein kleines Python-Skript, das aus einer Wortliste MD5-Hashes macht."),
          h("p", { class: "leise" }, "Claude antwortet und schlägt Befehle oder Skripte vor. Ausführen tust du sie selbst.")));
  const eingabe = h("textarea", {
    id: "claude-frage", class: "eingabe claude-eingabe", rows: 3, spellcheck: false,
    placeholder: bereit ? "Frag etwas, oder füg eine Fehlermeldung ein …" : "Erst Claude Code einrichten (siehe oben).",
    disabled: !bereit,
    onkeydown: (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); senden(); } },
  });
  const knopf = stand.laufId
    ? h("button", { class: "btn", onclick: versuchen(() => api("POST", `/api/assistent/${stand.laufId}/abbrechen`, {})) }, bild("stopp"), "Abbrechen")
    : h("button", { class: `btn${bereit ? " haupt" : ""}`, disabled: !bereit, onclick: senden }, "Fragen");
  return [
    bereit ? null : einrichten(assistent),
    liste,
    h("div", { class: "claude-eingabezeile" }, eingabe,
      h("div", { class: "claude-eingabe-knoepfe" }, knopf,
        stand.verlauf.length ? h("button", { class: "btn leer", onclick: () => { stand.verlauf = []; stand.laufId = null; sichern(); neu(); } }, "Verlauf leeren") : null)),
    h("p", { class: "leise" }, "Strg+Enter schickt die Frage. Der Chat kann auf deinem Rechner nichts von selbst ausführen."),
  ];
}

// -- Eigene Werkzeuge (Skripte) ----------------------------------------------

function alsWerkzeug(code, interpreter) {
  stand.bereich = "werkzeuge";
  stand.entwurf = { name: "", interpreter: interpreter || "bash", code, beschreibung: "" };
  sichern();
  neu();
  melden("Ins Werkzeug-Feld übernommen. Gib ihm einen Namen und speichere.", "gut");
}

function leererEntwurf() {
  const vorhanden = Object.entries(zustand.system.interpreter || {}).find(([, w]) => w.da);
  return { name: "", interpreter: vorhanden ? vorhanden[0] : "bash", code: "", beschreibung: "" };
}

const speichern = versuchen(async () => {
  const e = stand.entwurf;
  if (!e.code.trim()) return melden("Das Werkzeug hat noch keinen Code.", "fehler");
  const felder = { name: e.name, interpreter: e.interpreter, code: e.code, beschreibung: e.beschreibung };
  zustand.skripte = e.id
    ? (await api("PATCH", `/api/skripte/${e.id}`, felder)).skripte
    : (await api("POST", "/api/skripte", felder)).skripte;
  stand.entwurf = null;
  melden("Werkzeug gespeichert.", "gut");
  neu();
});

function werkzeugEditor() {
  const e = stand.entwurf;
  const setz = (schluessel) => (ev) => { e[schluessel] = ev.target.value; };
  const interpreter = zustand.system.interpreter || {};
  return h("section", { class: "abschnitt claude-editor" },
    h("h3", {}, e.id ? "Werkzeug bearbeiten" : "Neues Werkzeug"),
    h("div", { class: "claude-editor-kopf" },
      h("div", { class: "feld weit" }, h("label", { for: "skript-name" }, "Name"),
        h("input", { id: "skript-name", class: "eingabe", value: e.name, placeholder: "z. B. Hashes aus Wortliste", oninput: setz("name") })),
      h("div", { class: "feld" }, h("label", { for: "skript-interpreter" }, "Sprache"),
        h("select", { id: "skript-interpreter", class: "eingabe", onchange: setz("interpreter") },
          Object.entries(interpreter).map(([name, w]) => h("option", { value: name, selected: name === e.interpreter }, w.da ? w.name : `${w.name} (fehlt)`))))),
    h("div", { class: "feld" }, h("label", { for: "skript-besch" }, "Kurzbeschreibung (optional)"),
      h("input", { id: "skript-besch", class: "eingabe", value: e.beschreibung, placeholder: "Wofür ist das Werkzeug?", oninput: setz("beschreibung") })),
    h("div", { class: "feld" }, h("label", { for: "skript-code" }, "Code"),
      h("textarea", { id: "skript-code", class: "eingabe mono claude-code-feld", rows: 12, spellcheck: false, value: e.code,
        placeholder: "#!/usr/bin/env bash\n…", oninput: setz("code") })),
    h("div", { class: "knopfzeile" },
      h("button", { class: "btn haupt", onclick: speichern }, e.id ? "Speichern" : "Werkzeug anlegen"),
      h("button", { class: "btn", onclick: () => { stand.entwurf = null; neu(); } }, "Abbrechen")),
    h("p", { class: "leise" }, "Der Code läuft erst, wenn du auf Ausführen drückst, sichtbar in einem Terminal auf deinem Rechner. Führ nur Code aus, den du verstehst."));
}

function werkzeugKarte(skript) {
  const interpreter = zustand.system.interpreter?.[skript.interpreter];
  const da = interpreter?.da;
  return h("div", { class: "claude-werkzeug" },
    h("div", { class: "claude-werkzeug-text" },
      h("div", { class: "claude-werkzeug-kopf" }, h("span", { class: "claude-werkzeug-name" }, skript.name || "Ohne Namen"),
        h("span", { class: "claude-werkzeug-sprache" }, interpreter?.name || skript.interpreter)),
      skript.beschreibung ? h("p", { class: "leise" }, skript.beschreibung) : null),
    h("div", { class: "claude-werkzeug-knoepfe" },
      h("button", { class: "btn klein haupt", disabled: !da, title: da ? "In einem Terminal ausführen" : `${interpreter?.name || skript.interpreter} ist nicht installiert`,
        onclick: versuchen(() => terminalStarten({ art: "skript", skript_id: skript.id })) }, "Ausführen"),
      h("button", { class: "btn klein", onclick: () => { stand.entwurf = { ...skript }; neu(); } }, "Bearbeiten"),
      h("button", { class: "btn klein nur-bild", title: "Löschen", "aria-label": "Werkzeug löschen",
        onclick: versuchen(async () => { zustand.skripte = (await api("DELETE", `/api/skripte/${skript.id}`, {})).skripte; neu(); }) }, bild("muell", 14))));
}

function werkzeuge() {
  const teile = [];
  if (stand.entwurf) teile.push(werkzeugEditor());
  else teile.push(h("section", { class: "abschnitt" },
    h("div", { class: "ueber-zeile" }, h("h3", {}, "Eigene Werkzeuge"),
      h("button", { class: "btn", onclick: () => { stand.entwurf = leererEntwurf(); neu(); } }, bild("plus"), "Neues Werkzeug")),
    h("p", { class: "leise" }, "Eigene Skripte, die du behalten und auf Knopfdruck ausführen kannst. Lass sie dir im Chat schreiben und speichere sie mit dem Knopf Als Werkzeug.")));
  const skripte = zustand.skripte || [];
  if (skripte.length) teile.push(h("section", { class: "abschnitt" }, h("div", { class: "claude-werkzeug-liste" }, skripte.map(werkzeugKarte))));
  else if (!stand.entwurf) teile.push(h("section", { class: "abschnitt" }, h("p", { class: "leise" }, "Noch keine eigenen Werkzeuge.")));
  return teile;
}

// -- Rahmen -------------------------------------------------------------------

const BEREICHE = [["chat", "Chat"], ["werkzeuge", "Eigene Werkzeuge"]];
const INHALT = { chat, werkzeuge };

/** Für die Schnellsuche: Chat oder eigene Werkzeuge vorwählen. */
export function claudeBereich(name) {
  stand.bereich = name;
  if (name === "chat") stand.entwurf = null;
  sichern();
}

export function assistentZeichnen(zeichner) {
  neu = zeichner;
  const mitte = document.getElementById("mitte");
  const fokus = document.activeElement?.id;
  const reiter = BEREICHE.map(([name, text]) => h("button", {
    class: `claude-reiter${stand.bereich === name ? " aktiv" : ""}`, role: "tab", "aria-selected": String(stand.bereich === name),
    onclick: () => { stand.bereich = name; if (name === "chat") stand.entwurf = null; sichern(); neu(); },
  }, text));
  const blatt = h("div", { class: "blatt claude" },
    h("header", { class: "spiel-kopf" },
      h("h1", {}, "Claude"),
      h("p", { class: "beschreibung" }, "Frag Claude zu einer Aufgabe und bau dir aus seinen Skripten eigene Werkzeuge.")),
    h("div", { class: "claude-reiter-leiste", role: "tablist", "aria-label": "Claude-Bereiche" }, reiter),
    ...(INHALT[stand.bereich] || chat)());
  mitte.replaceChildren(blatt);
  const verlauf = document.getElementById("claude-verlauf");
  if (verlauf && stand.bereich === "chat") verlauf.scrollTop = verlauf.scrollHeight;
  if (fokus) document.getElementById(fokus)?.focus({ preventScroll: true });
}
