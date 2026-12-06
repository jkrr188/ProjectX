// Portscan am Ziel: Profil wählen, Fortschritt sehen, Ergebnis als Tabelle mit Aktionen je Port.

import { api, bild, datum, h, kopieren, melden, spaeter, versuchen, zielFinden, zustand } from "./kern.js";
import { terminalStarten } from "./terminal.js";
import { sichern } from "./ziele.js";

let profil = localStorage.getItem("werkbank.scanprofil") || "standard";
let ohnePing = localStorage.getItem("werkbank.ohneping") === "1";
let ersetzen = () => {};
export function scanZeichnerSetzen(funktion) { ersetzen = funktion; }

const laufFuer = (zielId) => zustand.scans.find((lauf) => lauf.ziel_id === zielId);

function neuZeichnen(zielId) {
  const alt = document.getElementById("scan-bereich");
  const fund = zielFinden(zielId);
  if (alt && fund && alt.dataset.ziel === zielId) alt.replaceWith(scanBereich(fund.spiel, fund.ziel));
}

/** Meldung vom Server: Fortschritt oder fertiges Ergebnis. */
export function scanEreignis(daten) {
  const { lauf } = daten;
  zustand.scans = zustand.scans.filter((l) => l.id !== lauf.id);
  if (!daten.fertig) zustand.scans.push(lauf);
  if (daten.fertig && daten.spiel) {
    ersetzen(daten.spiel);
    const { scan } = daten;
    if (scan.fehler) melden(`Scan von ${scan.host}: ${scan.fehler}`, scan.fehler === "Abgebrochen." ? "info" : "fehler");
    else melden(`Scan von ${scan.host} fertig: ${scan.ports.filter((p) => p.zustand === "open").length} offene Ports.`, "gut");
  }
  spaeter(() => neuZeichnen(lauf.ziel_id));
}

const starten = (ziel) => versuchen(async () => {
  await sichern(ziel.id);  // gerade getippter Host soll schon gelten
  const { lauf } = await api("POST", "/api/scans", { ziel_id: ziel.id, profil, ohne_ping: ohnePing });
  zustand.scans.push(lauf);
  neuZeichnen(ziel.id);
});

function steuerung(ziel) {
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
    h("button", { class: `btn${ziel.scans.length ? "" : " haupt"}`, onclick: starten(ziel), disabled: !ziel.host }, "Scan starten"));
}

function fortschritt(lauf) {
  return h("div", { class: "scan-lauf" },
    h("div", { class: "scan-balken", role: "progressbar", "aria-valuenow": Math.round(lauf.prozent), "aria-valuemin": 0, "aria-valuemax": 100 },
      h("i", { style: `width:${Math.max(3, lauf.prozent)}%` })),
    h("span", { class: "scan-text" }, lauf.prozent ? `Scan läuft, ${Math.round(lauf.prozent)} %` : `Scan von ${lauf.host} läuft`),
    h("button", { class: "btn", onclick: versuchen(() => api("POST", `/api/scans/${lauf.id}/abbrechen`)) }, bild("stopp"), "Abbrechen"));
}

function portZeile(ziel, port) {
  const web = /http/.test(port.dienst);
  const aktionen = [];
  if (port.zustand === "open" && port.protokoll === "tcp") {
    if (web) {
      aktionen.push(h("button", {
        class: "btn klein", onclick: versuchen(async () => {
          await sichern(ziel.id);
          const { adresse } = await api("POST", "/api/oeffnen", { ziel_id: ziel.id, port: port.port, https: /https|ssl/.test(port.dienst) });
          melden(`${adresse} ist im Browser offen.`, "gut");
        }),
      }, "Öffnen"));
    }
    if (port.dienst === "ssh") aktionen.push(h("button", { class: "btn klein", onclick: versuchen(async () => { await sichern(ziel.id); await terminalStarten({ art: "ssh", ziel_id: ziel.id, port: port.port }); }) }, "SSH"));
    aktionen.push(h("button", { class: "btn klein", onclick: versuchen(async () => { await sichern(ziel.id); await terminalStarten({ art: "nc", ziel_id: ziel.id, port: port.port }); }) }, "Netcat"));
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

function ergebnis(ziel, scan) {
  const kopf = h("div", { class: "scan-kopf" },
    h("span", {}, `${datum(scan.zeit)}, ${String(scan.dauer).replace(".", ",")} s`),
    h("code", { class: "scan-befehl" }, scan.befehl),
    h("button", { class: "btn nur-bild", title: "Befehl kopieren", "aria-label": "Befehl kopieren", onclick: () => kopieren(scan.befehl, "Befehl kopiert") }, bild("kopieren")),
    h("button", {
      class: "btn nur-bild", title: "Diesen Scan löschen", "aria-label": "Diesen Scan löschen",
      onclick: versuchen(async () => { ersetzen((await api("DELETE", `/api/ziele/${ziel.id}/scans/${scan.id}`)).spiel); neuZeichnen(ziel.id); }),
    }, bild("muell")));
  if (scan.fehler) return h("div", { class: "scan-ergebnis" }, kopf, h("p", { class: "scan-fehler" }, scan.fehler));
  if (!scan.ports.length) {
    return h("div", { class: "scan-ergebnis" }, kopf,
      h("p", { class: "leise" }, scan.werkzeug === "eingebaut" ? "Keiner der üblichen Ports nimmt Verbindungen an." : "Keine offenen Ports in diesem Bereich. Versuch es mit dem Profil „Alle Ports“."));
  }
  return h("div", { class: "scan-ergebnis" }, kopf,
    h("table", { class: "ports" },
      h("thead", {}, h("tr", {}, ["Port", "Zustand", "Dienst", "Version", ""].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, scan.ports.map((port) => portZeile(ziel, port)))));
}

export function scanBereich(spiel, ziel) {
  const bereich = h("section", { class: "abschnitt scan", id: "scan-bereich", "data-ziel": ziel.id }, h("h3", {}, "Portscan"));
  if (!spiel.scan) {
    bereich.append(h("p", { class: "leise" }, "Bei OverTheWire sind Host und Port vorgegeben, ein Scan von außen ist nicht nötig. Muss ein Level selbst Ports suchen, läuft nmap im Terminal auf dem Server des Spiels."));
    return bereich;
  }
  const nmap = zustand.system.werkzeuge.nmap;
  const lauf = laufFuer(ziel.id);
  bereich.append(lauf ? fortschritt(lauf) : steuerung(ziel));
  if (!ziel.host && !lauf) bereich.append(h("p", { class: "leise" }, "Trag oben erst Host oder IP ein."));
  if (nmap && !nmap.da) {
    bereich.append(h("p", { class: "hinweis" },
      "nmap ist nicht installiert. Bis dahin läuft ein eingebauter Schnellscan über die üblichen Ports, ohne Versionen. Installieren: ",
      h("code", {}, nmap.installieren), " ",
      h("button", { class: "btn klein", onclick: () => kopieren(nmap.installieren, "Befehl kopiert") }, "Kopieren")));
  }
  const [neuester, ...aeltere] = ziel.scans;
  if (neuester) bereich.append(ergebnis(ziel, neuester));
  else if (!lauf) bereich.append(h("p", { class: "leise" }, "Scanne nur Maschinen, die dafür gedacht sind: CTF-Ziele und eigene Geräte."));
  if (aeltere.length) {
    bereich.append(h("details", { class: "aeltere" },
      h("summary", {}, `Frühere Scans (${aeltere.length})`),
      aeltere.map((scan) => ergebnis(ziel, scan))));
  }
  return bereich;
}
