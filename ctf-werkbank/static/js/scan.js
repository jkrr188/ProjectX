// Portscan: Profil wählen, Fortschritt sehen, Ergebnis als Tabelle mit Aktionen je Port.
// Die Oberfläche kennt zwei Quellen: ein gespeichertes Ziel (Reiter „Ziele“) und eine frei
// eingetippte Adresse (Reiter „Werkzeuge“). Eine „Quelle“ fasst zusammen, was sich dabei unterscheidet.

import { api, bild, datum, h, kopieren, melden, spaeter, versuchen, zielFinden, zustand } from "./kern.js";
import { terminalStarten } from "./terminal.js";
import { sichern } from "./ziele.js";

let profil = localStorage.getItem("werkbank.scanprofil") || "standard";
let ohnePing = localStorage.getItem("werkbank.ohneping") === "1";
let ersetzen = () => {};
export function scanZeichnerSetzen(funktion) { ersetzen = funktion; }

const laufFuer = (schluessel) => zustand.scans.find((lauf) => lauf.ziel_id === schluessel);

// Die zuletzt gezeichnete Quelle als Bauplan, damit ein Fortschritt gezielt nur diesen einen Bereich
// neu zeichnet – und zwar aus dem aktuellen Zustand, nicht aus einer alten Kopie.
let letzterBau = null;
let letzterSchluessel = null;

function neuZeichnen(schluessel) {
  if (!letzterBau || letzterSchluessel !== schluessel) return;
  const alt = document.getElementById("scan-bereich");
  if (alt && alt.dataset.quelle === schluessel) alt.replaceWith(scanBereichFuer(letzterBau));
}

/** Meldung vom Server: Fortschritt oder fertiges Ergebnis. */
export function scanEreignis(daten) {
  const { lauf } = daten;
  zustand.scans = zustand.scans.filter((l) => l.id !== lauf.id);
  if (!daten.fertig) zustand.scans.push(lauf);
  if (daten.fertig) {
    if (daten.spiel) ersetzen(daten.spiel);
    else if (lauf.ziel_id === "frei" && daten.scan) zustand.freie_scans = [daten.scan, ...(zustand.freie_scans || [])].slice(0, 5);
    const { scan } = daten;
    if (scan?.fehler) melden(`Scan von ${scan.host}: ${scan.fehler}`, scan.fehler === "Abgebrochen." ? "info" : "fehler");
    else if (scan) melden(`Scan von ${scan.host} fertig: ${scan.ports.filter((p) => p.zustand === "open").length} offene Ports.`, "gut");
  }
  spaeter(() => neuZeichnen(lauf.ziel_id));
}

// -- Eine Quelle: gespeichertes Ziel oder freie Adresse ----------------------

/** Quelle für ein gespeichertes Ziel aus dem Reiter „Ziele“. */
export function zielQuelle(spiel, ziel) {
  return {
    schluessel: ziel.id,
    host: () => ziel.host || "",
    darf: spiel.scan !== false,
    scans: ziel.scans || [],
    vorbereiten: () => sichern(ziel.id),
    starten: () => api("POST", "/api/scans", { ziel_id: ziel.id, profil, ohne_ping: ohnePing }),
    loeschen: (scanId) => api("DELETE", `/api/ziele/${ziel.id}/scans/${scanId}`).then((a) => ersetzen(a.spiel)),
    terminal: (art, port) => terminalStarten({ art, ziel_id: ziel.id, port }),
    oeffnen: (port, https) => api("POST", "/api/oeffnen", { ziel_id: ziel.id, port, https }),
    leerhinweis: "Bei OverTheWire sind Host und Port vorgegeben, ein Scan von außen ist nicht nötig. Muss ein Level selbst Ports suchen, läuft nmap im Terminal auf dem Server des Spiels.",
  };
}

/** Quelle für eine frei eingetippte Adresse aus dem Reiter „Werkzeuge“. Nichts davon wird gespeichert. */
export function freieQuelle(hostGeben) {
  return {
    schluessel: "frei",
    host: hostGeben,
    darf: true,
    scans: zustand.freie_scans || [],
    vorbereiten: () => {},
    starten: () => api("POST", "/api/scans", { host: hostGeben(), profil, ohne_ping: ohnePing }),
    loeschen: (scanId) => api("DELETE", `/api/scans/frei/${scanId}`).then((a) => { zustand.freie_scans = a.freie_scans; }),
    terminal: (art, port) => terminalStarten({ art, host: hostGeben(), port }),
    oeffnen: (port, https) => api("POST", "/api/oeffnen", { host: hostGeben(), port, https }),
  };
}

// -- Bausteine ----------------------------------------------------------------

const starten = (quelle) => versuchen(async () => {
  await quelle.vorbereiten();  // ein gerade getippter Host soll schon gelten
  const { lauf } = await quelle.starten();
  zustand.scans.push(lauf);
  neuZeichnen(quelle.schluessel);
});

function steuerung(quelle) {
  const nmap = zustand.system.werkzeuge.nmap?.da;
  const wahl = h("select", {
    class: "eingabe", id: "scan-profil", disabled: !nmap,
    onchange: (e) => { profil = e.target.value; localStorage.setItem("werkbank.scanprofil", profil); },
  }, zustand.profile.map((p) => h("option", { value: p.kennung, selected: p.kennung === profil }, `${p.name} (${p.info})`)));
  return h("div", { class: "scan-steuerung" },
    h("div", { class: "feld weit" }, h("label", { for: "scan-profil" }, "Profil"), wahl),
    h("label", { class: "haken", title: "Für Maschinen, die nicht auf Ping antworten (nmap -Pn)" },
      h("input", { type: "checkbox", checked: ohnePing, disabled: !nmap, onchange: (e) => { ohnePing = e.target.checked; localStorage.setItem("werkbank.ohneping", ohnePing ? "1" : "0"); } }),
      "Ping überspringen"),
    h("button", { class: `btn${quelle.scans.length ? "" : " haupt"}`, onclick: starten(quelle), disabled: !quelle.host() }, "Scan starten"));
}

function fortschritt(lauf) {
  return h("div", { class: "scan-lauf" },
    h("div", { class: "scan-balken", role: "progressbar", "aria-valuenow": Math.round(lauf.prozent), "aria-valuemin": 0, "aria-valuemax": 100 },
      h("i", { style: `width:${Math.max(3, lauf.prozent)}%` })),
    h("span", { class: "scan-text" }, lauf.prozent ? `Scan läuft, ${Math.round(lauf.prozent)} %` : `Scan von ${lauf.host} läuft`),
    h("button", { class: "btn", onclick: versuchen(() => api("POST", `/api/scans/${lauf.id}/abbrechen`)) }, bild("stopp"), "Abbrechen"));
}

function portZeile(quelle, port) {
  const web = /http/.test(port.dienst);
  const aktionen = [];
  if (port.zustand === "open" && port.protokoll === "tcp") {
    if (web) {
      aktionen.push(h("button", {
        class: "btn klein", onclick: versuchen(async () => {
          await quelle.vorbereiten();
          const { adresse } = await quelle.oeffnen(port.port, /https|ssl/.test(port.dienst));
          melden(`${adresse} ist im Browser offen.`, "gut");
        }),
      }, "Öffnen"));
    }
    if (port.dienst === "ssh") aktionen.push(h("button", { class: "btn klein", onclick: versuchen(async () => { await quelle.vorbereiten(); await quelle.terminal("ssh", port.port); }) }, "SSH"));
    aktionen.push(h("button", { class: "btn klein", onclick: versuchen(async () => { await quelle.vorbereiten(); await quelle.terminal("nc", port.port); }) }, "Netcat"));
  }
  const zeilen = [h("tr", { class: port.zustand === "open" ? "offen" : "" },
    h("td", { class: "mono port" }, `${port.port}`, h("span", { class: "protokoll" }, `/${port.protokoll}`)),
    h("td", {}, { open: "offen", closed: "zu", filtered: "gefiltert" }[port.zustand] || port.zustand),
    h("td", { class: "mono" }, port.dienst || ""),
    h("td", {}, port.version || ""),
    h("td", { class: "aktionen" }, aktionen))];
  for (const skript of port.skripte || []) {
    zeilen.push(h("tr", { class: "skript" }, h("td", {}), h("td", { colSpan: 4 }, h("span", { class: "skript-name" }, skript.name), h("pre", {}, skript.ausgabe))));
  }
  return zeilen;
}

function ergebnis(quelle, scan) {
  const kopf = h("div", { class: "scan-kopf" },
    h("span", {}, `${datum(scan.zeit)}, ${String(scan.dauer).replace(".", ",")} s`),
    h("code", { class: "scan-befehl" }, scan.befehl),
    h("button", { class: "btn nur-bild", title: "Befehl kopieren", "aria-label": "Befehl kopieren", onclick: () => kopieren(scan.befehl, "Befehl kopiert") }, bild("kopieren")),
    h("button", {
      class: "btn nur-bild", title: "Diesen Scan löschen", "aria-label": "Diesen Scan löschen",
      onclick: versuchen(async () => { await quelle.loeschen(scan.id); neuZeichnen(quelle.schluessel); }),
    }, bild("muell")));
  if (scan.fehler) return h("div", { class: "scan-ergebnis" }, kopf, h("p", { class: "scan-fehler" }, scan.fehler));
  if (!scan.ports.length) {
    return h("div", { class: "scan-ergebnis" }, kopf,
      h("p", { class: "leise" }, scan.werkzeug === "eingebaut" ? "Keiner der üblichen Ports nimmt Verbindungen an." : "Keine offenen Ports in diesem Bereich. Versuch es mit dem Profil „Alle Ports“."));
  }
  return h("div", { class: "scan-ergebnis" }, kopf,
    h("table", { class: "ports" },
      h("thead", {}, h("tr", {}, ["Port", "Zustand", "Dienst", "Version", ""].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, scan.ports.map((port) => portZeile(quelle, port)))));
}

/** Zeichnet den Scan-Bereich einer Quelle (gemeinsam für „Ziele“ und „Werkzeuge“).
    `bauen` liefert bei jedem Aufruf eine frische Quelle aus dem aktuellen Zustand. */
export function scanBereichFuer(bauen) {
  const quelle = bauen();
  letzterBau = bauen;
  letzterSchluessel = quelle.schluessel;
  const bereich = h("section", { class: "abschnitt scan", id: "scan-bereich", "data-quelle": quelle.schluessel }, h("h3", {}, "Portscan"));
  if (!quelle.darf) {
    bereich.append(h("p", { class: "leise" }, quelle.leerhinweis));
    return bereich;
  }
  const nmap = zustand.system.werkzeuge.nmap;
  const lauf = laufFuer(quelle.schluessel);
  bereich.append(lauf ? fortschritt(lauf) : steuerung(quelle));
  if (!quelle.host() && !lauf) bereich.append(h("p", { class: "leise" }, "Trag oben erst Host oder IP ein."));
  if (nmap && !nmap.da) {
    bereich.append(h("p", { class: "hinweis" },
      "nmap ist nicht installiert. Bis dahin läuft ein eingebauter Schnellscan über die üblichen Ports, ohne Versionen. Installieren: ",
      h("code", {}, nmap.installieren), " ",
      h("button", { class: "btn klein", onclick: () => kopieren(nmap.installieren, "Befehl kopiert") }, "Kopieren")));
  }
  const [neuester, ...aeltere] = quelle.scans;
  if (neuester) bereich.append(ergebnis(quelle, neuester));
  else if (!lauf) bereich.append(h("p", { class: "leise" }, "Scanne nur Maschinen, die dafür gedacht sind: CTF-Ziele und eigene Geräte."));
  if (aeltere.length) {
    bereich.append(h("details", { class: "aeltere" },
      h("summary", {}, `Frühere Scans (${aeltere.length})`),
      aeltere.map((scan) => ergebnis(quelle, scan))));
  }
  return bereich;
}

/** Scan-Bereich eines gespeicherten Ziels (Aufruf aus der Ziel-Ansicht). */
export function scanBereich(spiel, ziel) {
  return scanBereichFuer(() => {
    const fund = zielFinden(ziel.id);
    return fund ? zielQuelle(fund.spiel, fund.ziel) : zielQuelle(spiel, ziel);
  });
}
