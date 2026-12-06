// Spiele, Levels und ihre Notizen: Seitenleiste, Maßband, Detailansicht.

import {
  api, auswaehlen, befehlSsh, bild, h, kopieren, melden, naechstesOffenes, spaeter, spielAktuell,
  versuchen, zielAktuell, zielFinden, zustand,
} from "./kern.js";
import { scanBereich } from "./scan.js";
import { terminalStarten } from "./terminal.js";

const PLATTFORM = { overthewire: "OverTheWire", tryhackme: "TryHackMe", hackthebox: "HackTheBox", picoctf: "picoCTF", eigenes: "Eigene Ziele" };

// -- Zustand pflegen ----------------------------------------------------------

export function spielErsetzen(spiel) {
  const stelle = zustand.spiele.findIndex((s) => s.id === spiel.id);
  if (stelle < 0) zustand.spiele.push(spiel); else zustand.spiele[stelle] = spiel;
  // Was gerade getippt, aber noch nicht gespeichert ist, gilt weiter
  for (const [zielId, eintrag] of ausstehend) {
    const ziel = spiel.ziele.find((z) => z.id === zielId);
    if (ziel) Object.assign(ziel, eintrag.felder);
  }
}

// Tippen speichert von selbst: kurz warten, dann alle geänderten Felder eines Ziels in einer Anfrage.
const ausstehend = new Map();

function merken(ziel, feld, wert) {
  ziel[feld] = wert;
  const eintrag = ausstehend.get(ziel.id) || { felder: {} };
  eintrag.felder[feld] = wert;
  clearTimeout(eintrag.timer);
  eintrag.timer = setTimeout(() => sichern(ziel.id), 450);
  ausstehend.set(ziel.id, eintrag);
}

export async function sichern(zielId, halten = false) {
  const eintrag = ausstehend.get(zielId);
  if (!eintrag) return;
  clearTimeout(eintrag.timer);
  ausstehend.delete(zielId);
  if (halten) {  // die Seite schließt gerade
    fetch(`/api/ziele/${zielId}`, { method: "PATCH", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify(eintrag.felder) });
    return;
  }
  try {
    spielErsetzen((await api("PATCH", `/api/ziele/${zielId}`, eintrag.felder)).spiel);
  } catch (fehler) {
    melden(`Nicht gespeichert: ${fehler.message}`, "fehler");
  }
}

addEventListener("beforeunload", () => { for (const zielId of [...ausstehend.keys()]) sichern(zielId, true); });

// -- Dialoge ------------------------------------------------------------------

export function fragen(text, ja, gefaehrlich = false) {
  return new Promise((antwort) => {
    const dialog = h("dialog", { class: "dialog klein" },
      h("p", {}, text),
      h("div", { class: "dialog-knoepfe" },
        h("button", { class: "btn", onclick: () => dialog.close("nein") }, "Abbrechen"),
        h("button", { class: `btn ${gefaehrlich ? "gefahr" : "haupt"}`, onclick: () => dialog.close("ja") }, ja)));
    dialog.addEventListener("close", () => { antwort(dialog.returnValue === "ja"); dialog.remove(); });
    document.body.append(dialog);
    dialog.showModal();
  });
}

function vorlagenRaster(beiWahl) {
  const karte = (vorlage) => {
    const dabei = vorlage.kennung !== "eigenes" && zustand.spiele.some((s) => s.vorlage === vorlage.kennung);
    return h("button", { class: "vorlage", disabled: dabei, onclick: () => beiWahl(vorlage.kennung) },
      h("span", { class: "vorlage-name" }, vorlage.name),
      h("span", { class: "vorlage-text" }, vorlage.beschreibung),
      h("span", { class: "vorlage-info" }, dabei ? "Schon in deiner Liste" : vorlage.info));
  };
  const otw = zustand.vorlagen.filter((v) => v.plattform === "overthewire");
  const frei = zustand.vorlagen.filter((v) => v.plattform !== "overthewire");
  return h("div", { class: "vorlagen" },
    h("h3", {}, "OverTheWire"),
    h("p", { class: "leise" }, "Host, Port und Benutzer aller Levels sind schon eingetragen."),
    h("div", { class: "vorlagen-raster" }, otw.map(karte)),
    h("h3", {}, "Andere Plattformen"),
    h("p", { class: "leise" }, "Du legst Räume und Maschinen selbst an, sobald du sie startest."),
    h("div", { class: "vorlagen-raster" }, frei.map(karte)));
}

const spielAnlegen = versuchen(async (kennung) => {
  const { spiel } = await api("POST", "/api/spiele", { vorlage: kennung });
  spielErsetzen(spiel);
  zustand.ansicht = "ziele";
  auswaehlen(spiel.id, naechstesOffenes(spiel));
  zeichnen();
});

export function spielHinzufuegen() {
  const dialog = h("dialog", { class: "dialog" });
  dialog.append(
    h("div", { class: "dialog-kopf" },
      h("h2", {}, "Spiel hinzufügen"),
      h("button", { class: "btn nur-bild", title: "Schließen", "aria-label": "Schließen", onclick: () => dialog.close() }, bild("zu"))),
    vorlagenRaster(async (kennung) => { dialog.close(); await spielAnlegen(kennung); }));
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}

// -- Seitenleiste -------------------------------------------------------------

export function spieleZeichnen() {
  const leiste = document.getElementById("spiele");
  leiste.replaceChildren(
    h("div", { class: "spiele-liste" }, zustand.spiele.map((spiel) => {
      const geloest = spiel.ziele.filter((z) => z.geloest).length;
      const aktiv = zustand.ansicht === "ziele" && spiel.id === zustand.spielId;
      return h("button", {
        class: `spiel${aktiv ? " aktiv" : ""}`, "aria-current": aktiv ? "true" : null,
        onclick: () => {
          zustand.ansicht = "ziele";
          auswaehlen(spiel.id, spiel.id === zustand.spielId && zielAktuell() ? zustand.zielId : naechstesOffenes(spiel));
          zeichnen();
        },
      },
        h("span", { class: "spiel-name" }, spiel.name),
        h("span", { class: "spiel-stand" }, spiel.ziele.length ? `${geloest}/${spiel.ziele.length}` : ""),
        spiel.plattform === "overthewire" ? h("span", { class: "spiel-art" }, "OverTheWire") : null,
        h("span", { class: "spiel-balken" }, h("i", { style: `width:${spiel.ziele.length ? (100 * geloest) / spiel.ziele.length : 0}%` })));
    })),
    h("button", { class: "btn leer breit", onclick: spielHinzufuegen }, bild("plus"), "Spiel hinzufügen"));
}

// -- Mitte --------------------------------------------------------------------

let zeichnenAlles = () => {};
export function zeichnerSetzen(funktion) { zeichnenAlles = funktion; }
function zeichnen() { zeichnenAlles(); }

function fokusMerken() {
  const el = document.activeElement;
  if (!el || !el.dataset || !el.dataset.fokus) return () => {};
  const { fokus } = el.dataset;
  const stelle = [el.selectionStart, el.selectionEnd];
  return () => {
    const neu = document.querySelector(`[data-fokus="${CSS.escape(fokus)}"]`);
    if (!neu) return;
    neu.focus({ preventScroll: true });
    try { if (stelle[0] !== null && stelle[0] !== undefined) neu.setSelectionRange(stelle[0], stelle[1]); } catch { /* kein Textfeld */ }
  };
}

export function mitteZeichnen() {
  const mitte = document.getElementById("mitte");
  const fokus = fokusMerken();
  const rollen = mitte.scrollTop;
  const spiel = spielAktuell();
  if (!zustand.spiele.length) {
    mitte.replaceChildren(h("div", { class: "blatt willkommen" },
      h("h1", {}, "Womit fängst du an?"),
      h("p", { class: "einleitung" }, "Such dir ein Spiel aus. Die Werkbank merkt sich für jedes Level den Zugang, deine Notizen und was du gefunden hast."),
      vorlagenRaster(spielAnlegen)));
    return;
  }
  if (!spiel) {
    auswaehlen(zustand.spiele[0].id, naechstesOffenes(zustand.spiele[0]));
    return mitteZeichnen();
  }
  let ziel = zielAktuell();
  if (!ziel && spiel.ziele.length) {
    auswaehlen(spiel.id, naechstesOffenes(spiel));
    ziel = zielAktuell();
  }
  mitte.replaceChildren(h("div", { class: "blatt" },
    spielKopf(spiel),
    spiel.kette ? massband(spiel) : zielListe(spiel),
    ziel ? zielAnsicht(spiel, ziel) : null));
  mitte.scrollTop = rollen;
  fokus();
}

function spielKopf(spiel) {
  const geloest = spiel.ziele.filter((z) => z.geloest).length;
  const name = spiel.plattform === "overthewire"
    ? h("h1", {}, spiel.name)
    : h("input", {
      class: "titel-feld", value: spiel.name, "aria-label": "Name des Spiels", "data-fokus": "spielname", maxLength: 80,
      onchange: versuchen(async (e) => { spielErsetzen((await api("PATCH", `/api/spiele/${spiel.id}`, { name: e.target.value })).spiel); spaeter(zeichnen); }),
    });
  return h("header", { class: "spiel-kopf" },
    h("div", { class: "spiel-zeile" },
      name,
      h("div", { class: "spiel-aktionen" },
        spiel.link ? h("button", { class: "btn", onclick: versuchen(() => api("POST", "/api/oeffnen", { spiel_id: spiel.id })) }, bild("aussen"), "Seite des Spiels") : null,
        h("button", { class: "btn", onclick: () => writeupDialog(spiel) }, bild("laden"), "Writeup"),
        h("button", {
          class: "btn nur-bild", title: "Spiel löschen", "aria-label": "Spiel löschen",
          onclick: versuchen(async () => {
            if (!await fragen(`${spiel.name} mit allen Notizen, Flags und Scans löschen? Das lässt sich nicht rückgängig machen.`, "Löschen", true)) return;
            await api("DELETE", `/api/spiele/${spiel.id}`);
            zustand.spiele = zustand.spiele.filter((s) => s.id !== spiel.id);
            auswaehlen(null, null);
            zeichnen();
          }),
        }, bild("muell")))),
    h("p", { class: "beschreibung" }, spiel.beschreibung,
      spiel.ziele.length ? h("span", { class: "stand" }, `${geloest} von ${spiel.ziele.length} gelöst`) : null));
}

function writeupDialog(spiel) {
  const geheim = h("input", { type: "checkbox", id: "writeup-geheim" });
  const dialog = h("dialog", { class: "dialog klein" },
    h("h2", {}, `Writeup für ${spiel.name}`),
    h("p", {}, "Deine Notizen, die Verbindungen und die Scan-Tabellen als Markdown-Datei."),
    h("label", { class: "haken", for: "writeup-geheim" }, geheim, "Passwörter und Flags mit aufnehmen"),
    h("p", { class: "leise" }, "Die meisten Plattformen bitten darum, Lösungen nicht zu veröffentlichen. Mit Passwörtern ist die Datei nur für dich."),
    h("div", { class: "dialog-knoepfe" },
      h("button", { class: "btn", onclick: () => dialog.close() }, "Abbrechen"),
      h("button", {
        class: "btn haupt",
        onclick: () => {
          const link = h("a", { href: `/api/spiele/${spiel.id}/writeup?geheim=${geheim.checked ? 1 : 0}`, download: "" });
          document.body.append(link); link.click(); link.remove();
          dialog.close();
        },
      }, "Writeup speichern")));
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}

const zielAnlegen = versuchen(async (spiel) => {
  const antwort = await api("POST", `/api/spiele/${spiel.id}/ziele`, {});
  spielErsetzen(antwort.spiel);
  auswaehlen(spiel.id, antwort.ziel_id);
  zeichnen();
});

/** Die Levels einer Kette als Maßband: gelöste Abschnitte sind ausgefüllt. */
function massband(spiel) {
  return h("div", { class: "massband", role: "list", "aria-label": "Levels" },
    spiel.ziele.map((ziel, n) => {
      const aktiv = ziel.id === zustand.zielId;
      const art = ziel.geloest ? " geloest" : ziel.passwort || n === 0 ? " bereit" : "";
      return h("button", {
        class: `marke${art}${aktiv ? " aktiv" : ""}`, role: "listitem", "aria-current": aktiv ? "true" : null,
        title: `${ziel.name}${ziel.geloest ? ", gelöst" : ziel.passwort ? ", Passwort bekannt" : ""}`,
        onclick: () => { auswaehlen(spiel.id, ziel.id); zeichnen(); },
      }, String(n));
    }),
    h("button", { class: "marke neu", title: "Level hinzufügen", "aria-label": "Level hinzufügen", onclick: () => zielAnlegen(spiel) }, bild("plus", 14)));
}

/** Räume, Maschinen, Aufgaben: eine Liste statt eines Maßbands, denn sie haben keine Reihenfolge. */
function zielListe(spiel) {
  const neu = `${spiel.einheit === "Raum" ? "Raum" : spiel.einheit} hinzufügen`;
  if (!spiel.ziele.length) {
    return h("div", { class: "leerstand" },
      h("p", {}, spiel.plattform === "tryhackme"
        ? "Noch kein Raum. Leg einen an, sobald du auf TryHackMe einen Raum startest, und trag seine Ziel-IP ein."
        : `Hier ist noch nichts. Leg ${spiel.einheit === "Ziel" ? "ein Ziel" : spiel.einheit === "Raum" ? "einen Raum" : `eine ${spiel.einheit}`} an und trag Host oder IP ein.`),
      h("button", { class: "btn haupt", onclick: () => zielAnlegen(spiel) }, neu));
  }
  return h("div", { class: "zielliste" },
    spiel.ziele.map((ziel) => {
      const aktiv = ziel.id === zustand.zielId;
      const gefunden = ziel.flags.filter((f) => f.wert).length;
      return h("button", {
        class: `zeile${aktiv ? " aktiv" : ""}${ziel.geloest ? " geloest" : ""}`, "aria-current": aktiv ? "true" : null,
        onclick: () => { auswaehlen(spiel.id, ziel.id); zeichnen(); },
      },
        h("span", { class: "zeile-name" }, ziel.name),
        h("span", { class: "zeile-host" }, ziel.host || "noch keine IP"),
        h("span", { class: "zeile-flags" }, ziel.geloest ? "gelöst" : ziel.flags.length ? `${gefunden} von ${ziel.flags.length} Flags` : ""));
    }),
    h("button", { class: "btn leer", onclick: () => zielAnlegen(spiel) }, bild("plus"), neu));
}

// -- Ein Ziel -----------------------------------------------------------------

function feld(ziel, name, beschriftung, extra = {}) {
  const id = `feld-${name}`;
  const eingabe = h("input", {
    id, class: `eingabe${extra.mono ? " mono" : ""}`, value: ziel[name] ?? "", "data-fokus": `${ziel.id}.${name}`,
    type: extra.type || "text", inputMode: extra.inputMode, placeholder: extra.placeholder, spellcheck: false, autocomplete: "off",
    oninput: (e) => {
      const roh = e.target.value;
      if (name === "port") {
        if (roh !== "" && !/^\d{1,5}$/.test(roh)) return;
        merken(ziel, name, roh === "" ? null : Number(roh));
      } else merken(ziel, name, roh);
      anschlussAuffrischen(ziel);
    },
  });
  return h("div", { class: `feld ${extra.klasse || ""}` }, h("label", { for: id }, beschriftung), extra.rahmen ? extra.rahmen(eingabe) : eingabe);
}

function befehlText(ziel) {
  if (ziel.verbindung === "ssh") return befehlSsh(ziel);
  if (ziel.verbindung === "nc") return `nc ${ziel.host || "host"} ${ziel.port || "port"}`;
  if (ziel.verbindung === "web") return `http://${ziel.host || "host"}${ziel.port && ziel.port !== 80 ? `:${ziel.port}` : ""}/`;
  return ziel.host ? `${ziel.host}${ziel.port ? `:${ziel.port}` : ""}` : "Noch kein Host eingetragen";
}

function anschlussAuffrischen(ziel) {
  const el = document.getElementById("befehl");
  if (el) el.textContent = befehlText(ziel);
}

const verbinden = (art, ziel, mehr = {}) => versuchen(async () => {
  await sichern(ziel.id);
  await terminalStarten({ art, ziel_id: ziel.id, ...mehr });
});

const imBrowser = (ziel, mehr = {}) => versuchen(async () => {
  await sichern(ziel.id);
  const { adresse } = await api("POST", "/api/oeffnen", { ziel_id: ziel.id, ...mehr });
  melden(`${adresse} ist im Browser offen.`, "gut");
});

function anschluss(spiel, ziel) {
  if (ziel.verbindung === "keine") return null;
  const knoepfe = [];
  if (ziel.verbindung === "ssh") knoepfe.push(h("button", { class: "btn haupt", onclick: verbinden("ssh", ziel) }, "Verbinden"));
  else if (ziel.verbindung === "nc") knoepfe.push(h("button", { class: "btn haupt", onclick: verbinden("nc", ziel) }, "Verbinden"));
  else if (ziel.verbindung === "web") knoepfe.push(h("button", { class: "btn haupt", onclick: imBrowser(ziel) }, "Im Browser öffnen"));
  else {
    knoepfe.push(
      h("button", { class: "btn", onclick: verbinden("ssh", ziel) }, "SSH"),
      h("button", { class: "btn", onclick: verbinden("nc", ziel) }, "Netcat"),
      h("button", { class: "btn", onclick: imBrowser(ziel) }, "Im Browser öffnen"));
  }
  return h("div", { class: `anschluss${ziel.verbindung === "frei" ? " frei" : ""}` },
    h("code", { class: "befehl", id: "befehl" }, befehlText(ziel)),
    h("div", { class: "anschluss-knoepfe" }, knoepfe));
}

function passwortRahmen(ziel) {
  return (eingabe) => {
    eingabe.type = "password";
    return h("div", { class: "mit-knoepfen" }, eingabe,
      h("button", {
        class: "btn nur-bild", title: "Passwort zeigen", "aria-label": "Passwort zeigen", type: "button",
        onclick: () => { eingabe.type = eingabe.type === "password" ? "text" : "password"; },
      }, bild("auge")),
      h("button", {
        class: "btn nur-bild", title: "Passwort kopieren", "aria-label": "Passwort kopieren", type: "button",
        onclick: () => (ziel.passwort ? kopieren(ziel.passwort, "Passwort kopiert") : melden("Für dieses Level ist noch kein Passwort eingetragen.")),
      }, bild("kopieren")));
  };
}

async function flagsSpeichern(ziel, flags) {
  await sichern(ziel.id);
  spielErsetzen((await api("PATCH", `/api/ziele/${ziel.id}`, { flags })).spiel);
  spaeter(zeichnen);
}

function flagBereich(spiel, ziel) {
  const stelle = spiel.ziele.indexOf(ziel);
  const naechstes = spiel.ziele[stelle + 1];
  if (spiel.kette) {
    const flag = ziel.flags[0] || { name: "Gefundenes Passwort", wert: "" };
    return h("section", { class: "abschnitt" },
      h("div", { class: "feld" },
        h("label", { for: "flag-0" }, flag.name),
        h("div", { class: "mit-knoepfen" },
          h("input", {
            id: "flag-0", class: "eingabe mono flag", value: flag.wert, spellcheck: false, autocomplete: "off", "data-fokus": `${ziel.id}.flag0`,
            placeholder: "Hier einfügen, sobald du es gefunden hast",
            onchange: versuchen((e) => flagsSpeichern(ziel, [{ name: flag.name, wert: e.target.value }])),
          }),
          naechstes && flag.wert ? h("button", { class: "btn", onclick: () => { auswaehlen(spiel.id, naechstes.id); zeichnen(); } }, `Weiter zu ${naechstes.name}`) : null)),
      h("p", { class: "leise" }, naechstes
        ? `Wird als Login für ${naechstes.name} eingetragen. Im Terminal geht das auch per Knopf aus der markierten Stelle.`
        : "Das ist im Moment das letzte Level dieser Liste."));
  }
  const aendern = (n, teil) => versuchen((e) => flagsSpeichern(ziel, ziel.flags.map((f, i) => (i === n ? { ...f, [teil]: e.target.value } : f))));
  return h("section", { class: "abschnitt" },
    h("h3", {}, "Flags"),
    ziel.flags.map((flag, n) => h("div", { class: "flagzeile" },
      h("input", { class: "eingabe flagname", value: flag.name, "aria-label": "Name der Flag", placeholder: "Name", "data-fokus": `${ziel.id}.flagname${n}`, onchange: aendern(n, "name") }),
      h("input", { class: "eingabe mono flag", value: flag.wert, "aria-label": `Wert von ${flag.name || "Flag"}`, placeholder: "noch nicht gefunden", spellcheck: false, autocomplete: "off", "data-fokus": `${ziel.id}.flag${n}`, onchange: aendern(n, "wert") }),
      h("button", { class: "btn nur-bild", title: "Flag entfernen", "aria-label": `${flag.name || "Flag"} entfernen`, onclick: versuchen(() => flagsSpeichern(ziel, ziel.flags.filter((_, i) => i !== n))) }, bild("zu")))),
    h("button", { class: "btn leer", onclick: versuchen(() => flagsSpeichern(ziel, [...ziel.flags, { name: "Flag", wert: "" }])) }, bild("plus"), "Flag hinzufügen"));
}

function zielAnsicht(spiel, ziel) {
  const fest = spiel.kette;  // bei OverTheWire heißt das Level, wie es heißt
  const notizen = h("textarea", {
    id: "notizen", class: "eingabe notizen", value: ziel.notizen, "data-fokus": `${ziel.id}.notizen`, rows: 7,
    placeholder: "Was hat funktioniert? Befehle, Gedanken, Sackgassen. Daraus wird später dein Writeup.",
    oninput: (e) => { merken(ziel, "notizen", e.target.value); wachsen(e.target); },
  });
  requestAnimationFrame(() => wachsen(notizen));
  const stelle = spiel.ziele.indexOf(ziel);
  return h("article", { class: "ziel" },
    h("div", { class: "ziel-kopf" },
      fest ? h("h2", {}, ziel.name) : h("input", {
        class: "titel-feld zwei", value: ziel.name, "aria-label": "Name", maxLength: 120, "data-fokus": `${ziel.id}.name`,
        oninput: (e) => merken(ziel, "name", e.target.value),
        onchange: async () => { await sichern(ziel.id); spaeter(zeichnen); },
      }),
      h("label", { class: `geloest-schalter${ziel.geloest ? " an" : ""}` },
        h("input", {
          type: "checkbox", checked: ziel.geloest,
          onchange: versuchen(async (e) => {
            await sichern(ziel.id);
            spielErsetzen((await api("PATCH", `/api/ziele/${ziel.id}`, { geloest: e.target.checked })).spiel);
            spaeter(zeichnen);
          }),
        }),
        bild("flagge"), "gelöst")),
    anschluss(spiel, ziel),
    ziel.verbindung === "keine" ? null : h("div", { class: "felder" },
      feld(ziel, "host", "Host oder IP", { mono: true, klasse: "drei", placeholder: "10.10.34.7" }),
      feld(ziel, "port", "Port", { mono: true, inputMode: "numeric", placeholder: ziel.verbindung === "web" ? "80" : "22" }),
      feld(ziel, "benutzer", "Benutzer", { mono: true, klasse: "weit" }),
      feld(ziel, "passwort", "Passwort", { mono: true, klasse: "weit", rahmen: passwortRahmen(ziel) })),
    flagBereich(spiel, ziel),
    h("section", { class: "abschnitt" }, h("label", { class: "ueber", for: "notizen" }, "Notizen"), notizen),
    scanBereich(spiel, ziel),
    h("footer", { class: "ziel-fuss" },
      !spiel.kette || stelle === spiel.ziele.length - 1 ? h("button", {
        class: "btn leer",
        onclick: versuchen(async () => {
          if (!await fragen(`${ziel.name} mit Notizen und Scans löschen?`, "Löschen", true)) return;
          ausstehend.delete(ziel.id);
          spielErsetzen((await api("DELETE", `/api/ziele/${ziel.id}`)).spiel);
          auswaehlen(spiel.id, naechstesOffenes(spielAktuell()));
          zeichnen();
        }),
      }, bild("muell"), `${ziel.name} löschen`) : null));
}

function wachsen(feldEl) {
  feldEl.style.height = "auto";
  feldEl.style.height = `${Math.max(feldEl.scrollHeight + 2, 150)}px`;
}

// -- Vom Terminal aus ---------------------------------------------------------

/** Markierten Text aus dem Terminal als Flag bzw. nächstes Passwort eines Ziels speichern. */
export async function flagAusTerminal(zielId, wert) {
  const fund = zielFinden(zielId);
  if (!fund) throw new Error("Das Ziel zu diesem Terminal gibt es nicht mehr.");
  const { spiel, ziel } = fund;
  const flags = ziel.flags.length ? ziel.flags.map((f) => ({ ...f })) : [{ name: "Flag", wert: "" }];
  const frei = flags.find((f) => !f.wert) || flags[0];
  frei.wert = wert;
  await sichern(ziel.id);
  spielErsetzen((await api("PATCH", `/api/ziele/${ziel.id}`, { flags })).spiel);
  const naechstes = spiel.kette ? spielAktuell()?.ziele[spiel.ziele.indexOf(ziel) + 1] : null;
  melden(naechstes ? `Gespeichert. ${naechstes.name} hat jetzt dieses Passwort.` : `Als ${frei.name || "Flag"} bei ${ziel.name} gespeichert.`, "gut");
  spaeter(zeichnen);
}

export { PLATTFORM };
