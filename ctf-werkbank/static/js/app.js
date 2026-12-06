// Einstieg: Zustand laden, Leiste zeichnen, Ansichten umschalten, Meldungen des Servers verteilen.

import { api, auswaehlen, bild, h, melden, naechstesOffenes, spielAktuell, versuchen, zielAktuell, zustand } from "./kern.js";
import { eingabeSetzen, kodierungZeichnen } from "./kodierung.js";
import { scanEreignis, scanZeichnerSetzen } from "./scan.js";
import { dockEinrichten, dockUmschalten, kodierungSetzen, terminalStarten, terminalsAbgleichen } from "./terminal.js";
import { fragen, mitteZeichnen, spielErsetzen, spieleZeichnen, zeichnerSetzen } from "./ziele.js";
import { werkzeugeZeichnen } from "./werkzeuge.js";
import { assistentEreignis, assistentZeichnen } from "./assistent.js";
import { paletteEinrichten, paletteOeffnen } from "./palette.js";

/** Zeigt die Auswahl noch auf etwas, das es gibt? Sonst das erste Spiel und dort das nächste offene Ziel. */
function auswahlPruefen() {
  const spiel = spielAktuell() || zustand.spiele[0];
  if (!spiel) return auswaehlen(null, null);
  if (spiel.id !== zustand.spielId || (!zielAktuell() && spiel.ziele.length)) auswaehlen(spiel.id, naechstesOffenes(spiel));
}

function zeichnen() {
  localStorage.setItem("werkbank.ansicht", zustand.ansicht);
  auswahlPruefen();
  leisteZeichnen();
  spieleZeichnen();
  veraltetZeigen();
  try {
    if (zustand.ansicht === "kodierung") kodierungZeichnen(zeichnen);
    else if (zustand.ansicht === "werkzeuge") werkzeugeZeichnen(zeichnen);
    else if (zustand.ansicht === "assistent") assistentZeichnen(zeichnen);
    else mitteZeichnen();
  } catch (fehler) {
    // Nie den Inhalt des vorigen Reiters stehen lassen – das sieht aus, als wäre der Reiter leer oder falsch.
    console.error(fehler);
    document.getElementById("mitte").replaceChildren(h("div", { class: "blatt" },
      h("header", { class: "spiel-kopf" }, h("h1", {}, "Dieser Reiter lässt sich gerade nicht anzeigen"),
        h("p", { class: "beschreibung" }, istVeraltet()
          ? "Die Werkbank wurde aktualisiert, im Hintergrund läuft aber noch der alte Stand. Nach einem Neustart ist der Reiter da."
          : "Ein Neustart der Werkbank behebt das meistens. Deine Notizen sind gespeichert.")),
      h("section", { class: "abschnitt" },
        h("div", { class: "knopfzeile" }, h("button", { class: "btn haupt", onclick: neuStarten }, "Werkbank neu starten")),
        h("p", { class: "leise" }, `Fehlermeldung: ${fehler.message}`))));
  }
}

// -- Neustart, wenn Server und Oberfläche nicht mehr zusammenpassen --------------

/** Der Server meldet `veraltet`, sobald auf der Platte anderer Code liegt. Ein Server von vor dieser Prüfung meldet nichts. */
function istVeraltet() {
  return zustand.system.veraltet !== false;
}

async function neuLaden() {
  await api("POST", "/api/neustart", {});
  for (let n = 0; n < 60; n++) {
    await new Promise((weiter) => setTimeout(weiter, 300));
    try { await api("GET", "/api/zustand"); location.reload(); return; } catch { /* startet noch */ }
  }
  melden("Der Neustart dauert ungewöhnlich lange. Öffne die Werkbank über ihr Symbol.", "fehler");
}

const neuStarten = versuchen(async () => {
  const offen = zustand.terminals?.length;
  if (offen && !await fragen("Beim Neustart werden die offenen Terminals geschlossen. Deine Notizen bleiben.", "Neu starten")) return;
  await neuLaden();
});

function veraltetZeigen() {
  const band = document.getElementById("veraltet");
  document.body.classList.toggle("mit-band", istVeraltet());
  if (!istVeraltet()) return band?.remove();
  if (band) return;
  document.body.append(h("div", { class: "band", id: "veraltet", role: "status" },
    h("span", {}, "Die Werkbank wurde aktualisiert. Starte sie neu, damit die neuen Reiter funktionieren."),
    h("button", { class: "btn klein", onclick: neuStarten }, "Neu starten")));
}

function ansicht(name) {
  const gewechselt = zustand.ansicht !== name;
  zustand.ansicht = name;
  zeichnen();
  const mitte = document.getElementById("mitte");
  mitte.scrollTop = 0;
  // Kurzer Auftritt nur beim Wechsel des Reiters, nicht bei jedem Neuzeichnen
  if (gewechselt) mitte.firstElementChild?.classList.add("frisch");
}

// -- Leiste -------------------------------------------------------------------

function vpnDialog() {
  const { vpn, werkzeuge, datei_waehlen: kannWaehlen } = zustand.system;
  const pfad = h("input", { class: "eingabe mono", id: "vpn-datei", value: zustand.einstellungen.vpn_datei || "", placeholder: "/home/du/Downloads/dein-name.ovpn", spellcheck: false });
  const dialog = h("dialog", { class: "dialog klein" },
    h("h2", {}, "VPN"),
    h("p", {}, vpn.an
      ? `Der Tunnel steht. Deine Adresse im VPN ist ${vpn.adresse} (${vpn.schnittstelle}). Die brauchst du später für Reverse Shells.`
      : "Gerade steht kein Tunnel. TryHackMe und HackTheBox erreichst du nur über das VPN der Plattform; die Datei dazu lädst du dort unter „Access“ herunter."),
    h("div", { class: "feld" }, h("label", { for: "vpn-datei" }, "VPN-Datei (.ovpn)"),
      h("div", { class: "mit-knoepfen" }, pfad,
        kannWaehlen ? h("button", {
          class: "btn", onclick: versuchen(async () => {
            const { einstellungen } = await api("POST", "/api/datei-waehlen", {});
            zustand.einstellungen = einstellungen;
            pfad.value = einstellungen.vpn_datei || "";
          }),
        }, "Datei wählen") : null)),
    werkzeuge.openvpn?.da ? null : h("p", { class: "hinweis" }, "OpenVPN ist nicht installiert. Hol es mit: ", h("code", {}, werkzeuge.openvpn?.installieren)),
    h("p", { class: "leise" }, "Die Verbindung läuft in einem Terminal-Reiter und fragt dort nach deinem sudo-Passwort. Zum Trennen schließt du den Reiter."),
    h("div", { class: "dialog-knoepfe" },
      h("button", { class: "btn", onclick: () => dialog.close() }, "Schließen"),
      h("button", {
        class: "btn haupt", onclick: versuchen(async () => {
          zustand.einstellungen = (await api("POST", "/api/einstellungen", { vpn_datei: pfad.value })).einstellungen;
          await terminalStarten({ art: "vpn" });
          dialog.close();
        }),
      }, "VPN verbinden")));
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}

const aktualisieren = versuchen(async () => {
  melden("Suche nach einer neuen Version …");
  const ergebnis = await api("POST", "/api/aktualisieren", {});
  if (!ergebnis.neu) return melden(ergebnis.text, ergebnis.ok ? "gut" : "fehler");
  if (!await fragen("Neue Version geholt. Jetzt neu starten? Offene Terminals werden dabei geschlossen.", "Neu starten")) {
    return melden("Die neue Version gilt ab dem nächsten Start.");
  }
  await neuLaden();
});

function leisteZeichnen() {
  const { werkzeuge, vpn } = zustand.system;
  const fehlend = ["ssh", "nc", "nmap"].filter((name) => werkzeuge[name] && !werkzeuge[name].da);
  const reiter = (name, text) => h("button", {
    class: `ansicht${zustand.ansicht === name ? " aktiv" : ""}`, role: "tab", "aria-selected": String(zustand.ansicht === name), onclick: () => ansicht(name),
  }, text);
  document.getElementById("leiste").replaceChildren(
    h("div", { class: "marke-app" }, h("img", { src: "symbol.svg", alt: "", width: 26, height: 26 }), h("span", {}, "CTF-Werkbank")),
    h("div", { class: "ansichten", role: "tablist", "aria-label": "Ansicht" }, reiter("ziele", "Ziele"), reiter("werkzeuge", "Werkzeuge"), reiter("kodierung", "Kodierung"), reiter("assistent", "Claude")),
    h("button", { class: "suchknopf", onclick: paletteOeffnen, title: "Schnellsuche über Reiter, Levels, Befehle und Werkzeuge" },
      bild("lupe", 15), h("span", {}, "Suchen"), h("kbd", {}, "Strg K")),
    h("div", { class: "leiste-rechts" },
      fehlend.map((name) => h("button", {
        class: "anzeige warn", title: `Installieren: ${werkzeuge[name].installieren}`,
        onclick: () => melden(`${name} fehlt. Installieren mit: ${werkzeuge[name].installieren}`),
      }, `${name} fehlt`)),
      h("button", { class: `anzeige${vpn.an ? " an" : ""}`, onclick: vpnDialog, title: "VPN-Zustand und Verbindung" },
        h("span", { class: "lampe", "aria-hidden": "true" }), vpn.an ? `VPN ${vpn.adresse}` : "VPN aus"),
      zustand.version.git ? h("button", { class: "anzeige", onclick: aktualisieren, title: `Stand ${zustand.version.datum} (${zustand.version.stand}). Klick holt die neueste Version.` }, bild("rad", 14), "Aktualisieren") : null,
      h("button", { class: "anzeige", onclick: dockUmschalten, title: "Terminal ein- oder ausblenden" }, bild("seite", 14), "Terminal")));
}

// -- Meldungen des Servers ----------------------------------------------------

function ereignisse() {
  const quelle = new EventSource("/api/ereignisse");
  let warnung = null;
  let getrennt = null;
  quelle.addEventListener("system", (e) => {
    const vorher = zustand.system.assistent?.da;
    zustand.system = JSON.parse(e.data);
    zeichnenOhneMitte();
    // Claude Code wurde gerade installiert (oder entfernt): den Reiter gleich umstellen.
    if (zustand.ansicht === "assistent" && vorher !== zustand.system.assistent?.da) zeichnen();
  });
  quelle.addEventListener("terminals", (e) => terminalsAbgleichen(JSON.parse(e.data)));
  quelle.addEventListener("scan", (e) => { scanEreignis(JSON.parse(e.data)); spieleZeichnen(); });
  quelle.addEventListener("assistent", (e) => assistentEreignis(JSON.parse(e.data)));
  quelle.onopen = () => {
    clearTimeout(getrennt);
    if (warnung) { warnung.remove(); warnung = null; }
  };
  quelle.onerror = () => {
    clearTimeout(getrennt);
    getrennt = setTimeout(() => {
      if (warnung) return;
      warnung = h("div", { class: "getrennt", role: "alert" }, "Die Werkbank läuft nicht mehr. Starte sie über ihr Symbol neu; deine Notizen sind gespeichert.");
      document.body.append(warnung);
    }, 5000);
  };
}

function zeichnenOhneMitte() {
  leisteZeichnen();
  veraltetZeigen();
}

// -- Start --------------------------------------------------------------------

async function start() {
  try {
    Object.assign(zustand, await api("GET", "/api/zustand"));
  } catch (fehler) {
    document.getElementById("mitte").append(h("div", { class: "blatt" }, h("h1", {}, "Die Werkbank lädt nicht"), h("p", {}, fehler.message)));
    return;
  }
  // Ein Server von vor dem letzten Update kennt diese Listen noch nicht.
  zustand.freie_scans ||= [];
  zustand.skripte ||= [];
  zeichnerSetzen(zeichnen);
  scanZeichnerSetzen(spielErsetzen);
  kodierungSetzen((text) => { eingabeSetzen(text); ansicht("kodierung"); });
  dockEinrichten();
  paletteEinrichten(ansicht);
  zeichnen();
  await terminalsAbgleichen(zustand.terminals);
  ereignisse();
}

start();
