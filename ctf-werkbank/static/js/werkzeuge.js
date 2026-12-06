// Der Reiter „Werkzeuge“: alles, was man für viele CTFs braucht, an einem Ort und ohne erst ein Ziel
// anzulegen. Vier Bereiche: Netzwerk (Scan, SSH, Netcat, DNS), Web (Anfragen von Hand), Spickzettel
// (Befehle je Kategorie mit eingesetztem Ziel) und Einrichtung (fehlende Programme, Geschenk-Paket).

import { api, bild, h, kopieren, melden, spielAktuell, versuchen, zielAktuell, zustand } from "./kern.js";
import { freieQuelle, scanBereichFuer } from "./scan.js";
import { SPICK } from "./spick.js";
import { oeffneShell, terminalStarten } from "./terminal.js";

const BEREICHE = [["netzwerk", "Netzwerk"], ["web", "Web"], ["spick", "Spickzettel"], ["einrichtung", "Einrichtung"]];

const stand = {
  bereich: localStorage.getItem("werkbank.werkzeug") || "netzwerk",
  host: localStorage.getItem("werkbank.wz.host") || "",
  ssh: JSON.parse(localStorage.getItem("werkbank.wz.ssh") || "{}"),
  web: JSON.parse(localStorage.getItem("werkbank.wz.web") || "{}"),
  gruppe: localStorage.getItem("werkbank.wz.gruppe") || SPICK[0].gruppe,
  wahl: new Set(),
  suche: "",
};
stand.ssh = { benutzer: "", host: "", port: "", ...stand.ssh };
stand.web = { methode: "GET", adresse: "", kopf: "", koerper: "", benutzer: "", passwort: "", pruefen: false, ...stand.web };
let letzteAntwort = null;

function sichern() {
  localStorage.setItem("werkbank.werkzeug", stand.bereich);
  localStorage.setItem("werkbank.wz.host", stand.host);
  localStorage.setItem("werkbank.wz.ssh", JSON.stringify(stand.ssh));
  localStorage.setItem("werkbank.wz.web", JSON.stringify(stand.web));
  localStorage.setItem("werkbank.wz.gruppe", stand.gruppe);
}

let neu = () => {};

/** Das Ziel, das gerade in der Seitenleiste ausgewählt ist – praktisch zum Übernehmen seines Hosts. */
function aktuellesZiel() {
  const ziel = zielAktuell();
  return ziel && ziel.host ? { spiel: spielAktuell(), ziel } : null;
}

// -- Netzwerk -----------------------------------------------------------------

function hostFeld() {
  const fund = aktuellesZiel();
  const feld = h("input", {
    class: "eingabe mono", id: "wz-host", value: stand.host, spellcheck: false, autocomplete: "off",
    placeholder: "10.10.34.7 oder uebung.example.com",
    oninput: (e) => { stand.host = e.target.value.trim(); sichern(); hostAbgleichen(); },
  });
  return h("div", { class: "wz-host" },
    h("div", { class: "feld" }, h("label", { for: "wz-host" }, "Ziel-Host oder IP"), feld),
    fund ? h("button", {
      class: "btn", title: `Host von „${fund.ziel.name}“ übernehmen`,
      onclick: () => { stand.host = fund.ziel.host; sichern(); neu(); },
    }, `Aus „${fund.ziel.name}“`) : null);
}

// Host in Scan- und SSH-Felder spiegeln, ohne alles neu zu zeichnen (Fokus bleibt).
function hostAbgleichen() {
  const scan = document.getElementById("scan-bereich");
  const knopf = scan?.querySelector(".scan-steuerung .btn");
  if (knopf) knopf.disabled = !stand.host;
  const sshHost = document.getElementById("wz-ssh-host");
  if (sshHost && !stand.ssh.host) sshHost.placeholder = stand.host || "host";
}

function netzwerk() {
  const ssh = stand.ssh;
  const feld = (schluessel, platz, breite, extra = {}) => h("input", {
    class: `eingabe mono ${breite}`, id: `wz-ssh-${schluessel}`, value: ssh[schluessel], placeholder: platz,
    spellcheck: false, autocomplete: "off",
    oninput: (e) => { ssh[schluessel] = e.target.value.trim(); sichern(); }, ...extra,
  });
  const sshStarten = (art) => versuchen(async () => {
    const host = ssh.host || stand.host;
    if (!host) return melden("Trag erst einen Host ein.", "fehler");
    await terminalStarten({ art, host, port: ssh.port || undefined, benutzer: art === "ssh" ? ssh.benutzer : undefined });
  });
  return [
    h("section", { class: "abschnitt" }, hostFeld(),
      h("p", { class: "leise" }, "Gilt für den Portscan darunter. SSH und Netcat benutzen ihn, wenn du dort kein eigenes Ziel einträgst.")),
    scanBereichFuer(() => freieQuelle(() => stand.host)),
    h("section", { class: "abschnitt" }, h("h3", {}, "Verbinden"),
      h("div", { class: "wz-verbinden" },
        h("div", { class: "feld" }, h("label", { for: "wz-ssh-benutzer" }, "SSH-Benutzer"), feld("benutzer", "benutzer", "")),
        h("div", { class: "feld" }, h("label", { for: "wz-ssh-host" }, "Host"), feld("host", stand.host || "host", "")),
        h("div", { class: "feld schmal" }, h("label", { for: "wz-ssh-port" }, "Port"), feld("port", "22", "schmal", { type: "number", min: 1, max: 65535 })),
        h("div", { class: "wz-verbinden-knoepfe" },
          h("button", { class: "btn haupt", onclick: sshStarten("ssh") }, "SSH öffnen"),
          h("button", { class: "btn", onclick: sshStarten("nc") }, "Netcat"))),
      h("p", { class: "leise" }, "SSH fragt im Terminal nach dem Passwort. Für Netcat reichen Host und Port."),
      h("div", { class: "wz-weiter" },
        h("button", { class: "btn", onclick: versuchen(() => oeffneShell()) }, bild("terminal"), "Lokale Shell"),
        dnsKnopf())),
    h("section", { class: "abschnitt", id: "wz-dns" }),
  ];
}

function dnsKnopf() {
  return h("button", {
    class: "btn", onclick: versuchen(async () => {
      if (!stand.host) return melden("Trag erst einen Host oder eine IP ein.", "fehler");
      const dns = await api("POST", "/api/aufloesen", { host: stand.host });
      document.getElementById("wz-dns").replaceChildren(
        h("h3", {}, "DNS"),
        h("div", { class: "wz-dns-ergebnis" },
          dns.adressen.length ? h("p", {}, h("strong", {}, `${dns.host} → `), h("span", { class: "mono" }, dns.adressen.join(", "))) : null,
          dns.namen.length ? h("p", {}, h("strong", {}, "Name: "), h("span", { class: "mono" }, dns.namen.join(", "))) : null,
          !dns.adressen.length && !dns.namen.length ? h("p", { class: "leise" }, "Nichts gefunden.") : null));
    }),
  }, "DNS auflösen");
}

// -- Web ----------------------------------------------------------------------

function web() {
  const w = stand.web;
  const setz = (schluessel) => (e) => { w[schluessel] = e.target.type === "checkbox" ? e.target.checked : e.target.value; sichern(); };
  const zeile = h("div", { class: "wz-web-zeile" },
    h("select", { class: "eingabe", "aria-label": "Methode", onchange: setz("methode") },
      ["GET", "POST", "HEAD", "PUT", "PATCH", "DELETE", "OPTIONS"].map((m) => h("option", { value: m, selected: m === w.methode }, m))),
    h("input", { class: "eingabe mono", id: "wz-web-adresse", value: w.adresse, spellcheck: false, autocomplete: "off",
      placeholder: "http://10.10.34.7/pfad", oninput: setz("adresse") }),
    h("button", { class: "btn haupt", onclick: abrufen }, "Abrufen"));
  return [
    h("section", { class: "abschnitt" }, h("h3", {}, "Web-Anfrage"),
      h("p", { class: "leise" }, "Eine HTTP-Anfrage von Hand stellen und die ganze Antwort sehen – Kopfzeilen, Status und Inhalt. Nützlich, wenn der Browser zu viel versteckt. Selbstsignierte Zertifikate der Übungsmaschinen werden standardmäßig akzeptiert."),
      zeile,
      h("details", { class: "wz-mehr" }, h("summary", {}, "Kopfzeilen, Inhalt und Anmeldung"),
        h("div", { class: "feld" }, h("label", { for: "wz-web-kopf" }, "Kopfzeilen (eine je Zeile, Name: Wert)"),
          h("textarea", { id: "wz-web-kopf", class: "eingabe mono", rows: 3, value: w.kopf, spellcheck: false, placeholder: "Cookie: session=…\nX-Flag: 1", oninput: setz("kopf") })),
        h("div", { class: "feld" }, h("label", { for: "wz-web-koerper" }, "Inhalt (für POST, PUT …)"),
          h("textarea", { id: "wz-web-koerper", class: "eingabe mono", rows: 3, value: w.koerper, spellcheck: false, placeholder: "name=wert&los=1", oninput: setz("koerper") })),
        h("div", { class: "wz-web-anmeldung" },
          h("div", { class: "feld" }, h("label", { for: "wz-web-benutzer" }, "Benutzer (Basic Auth)"), h("input", { id: "wz-web-benutzer", class: "eingabe mono", value: w.benutzer, autocomplete: "off", oninput: setz("benutzer") })),
          h("div", { class: "feld" }, h("label", { for: "wz-web-passwort" }, "Passwort"), h("input", { id: "wz-web-passwort", type: "password", class: "eingabe mono", value: w.passwort, autocomplete: "off", oninput: setz("passwort") })),
          h("label", { class: "haken" }, h("input", { type: "checkbox", checked: w.pruefen, onchange: setz("pruefen") }), "Zertifikat prüfen"))),
      zustand.system.werkzeuge.curl?.da ? null : h("p", { class: "hinweis" }, "Tipp: Für mehr auf der Kommandozeile hilft curl. ", h("code", {}, zustand.system.werkzeuge.curl?.installieren))),
    h("section", { class: "abschnitt", id: "wz-web-antwort" }, antwortBereich()),
  ];
}

const abrufen = versuchen(async () => {
  const w = stand.web;
  if (!w.adresse.trim()) return melden("Trag erst eine Adresse ein.", "fehler");
  const kopf = w.kopf.split("\n").map((z) => z.trim()).filter(Boolean).map((z) => {
    const p = z.indexOf(":");
    return p < 0 ? { name: z, wert: "" } : { name: z.slice(0, p).trim(), wert: z.slice(p + 1).trim() };
  });
  const feld = document.getElementById("wz-web-antwort");
  feld.replaceChildren(h("p", { class: "leise" }, "Anfrage läuft …"));
  try {
    letzteAntwort = await api("POST", "/api/abrufen", {
      adresse: w.adresse, methode: w.methode, kopf, koerper: w.koerper,
      benutzer: w.benutzer, passwort: w.passwort, zertifikat_pruefen: w.pruefen,
    });
  } finally {
    feld.replaceChildren(antwortBereich());  // bei einem Fehler zurück zum alten Stand, nicht „läuft …“
  }
});

function antwortBereich() {
  if (!letzteAntwort) return h("p", { class: "leise" }, "Hier steht die Antwort, sobald du etwas abrufst.");
  const a = letzteAntwort;
  const klasse = a.status < 300 ? "gut" : a.status < 400 ? "um" : "fehler";
  return h("div", { class: "wz-antwort" },
    h("div", { class: "wz-antwort-kopf" },
      h("span", { class: `wz-status ${klasse}` }, `${a.status} ${a.grund}`),
      h("span", { class: "leise" }, `${a.methode} · ${a.groesse} Bytes · ${a.dauer} ms`),
      h("button", { class: "btn klein", onclick: () => { stand.web.adresse = a.adresse; sichern(); neu(); } }, "Adresse übernehmen"),
      h("button", { class: "btn klein", onclick: versuchen(async () => { await api("POST", "/api/oeffnen", { adresse: a.adresse }); melden("Im Browser geöffnet.", "gut"); }) }, "Im Browser")),
    h("details", { class: "wz-kopfzeilen" }, h("summary", {}, `Kopfzeilen (${a.kopf.length})`),
      h("table", { class: "wz-kopftabelle" }, h("tbody", {}, a.kopf.map((k) => h("tr", {}, h("td", { class: "mono" }, k.name), h("td", { class: "mono" }, k.wert)))))),
    a.binaer
      ? h("p", { class: "leise" }, `Die Antwort ist kein Text (${a.typ || "unbekannter Typ"}). Erste Bytes als Hex: `, h("code", { class: "mono" }, a.anfang_hex))
      : h("pre", { class: "wz-koerper mono" }, a.text || "(leer)"),
    a.abgeschnitten ? h("p", { class: "leise" }, "Sehr lange Antwort – hier gekürzt.") : null,
    h("div", { class: "knopfzeile" }, h("button", { class: "btn", disabled: !a.text, onclick: () => kopieren(a.text, "Antwort kopiert") }, "Antwort kopieren")));
}

// -- Spickzettel --------------------------------------------------------------

export function einsetzen(befehl) {
  return befehl.replace(/\{ziel\}/g, stand.host || "ZIEL").replace(/\{datei\}/g, "datei");
}

function spickTreffer() {
  const worte = stand.suche.toLowerCase().split(/\s+/).filter(Boolean);
  const treffer = [];
  for (const g of SPICK) {
    for (const e of g.eintraege) {
      const text = `${e.text} ${e.befehl} ${e.prog} ${g.gruppe}`.toLowerCase();
      if (worte.every((w) => text.includes(w))) treffer.push({ ...e, gruppe: g.gruppe });
    }
  }
  return treffer;
}

function spickListe() {
  if (!stand.suche.trim()) {
    const gruppe = SPICK.find((g) => g.gruppe === stand.gruppe) || SPICK[0];
    return [h("p", { class: "leise" }, gruppe.einleitung), h("div", { class: "wz-spick-liste" }, gruppe.eintraege.map((e) => spickZeile(e)))];
  }
  const treffer = spickTreffer();
  return treffer.length
    ? [h("p", { class: "leise" }, `${treffer.length} Befehle aus allen Kategorien.`), h("div", { class: "wz-spick-liste" }, treffer.map((e) => spickZeile(e, e.gruppe)))]
    : [h("p", { class: "leise" }, "Dazu steht nichts im Spickzettel. Versuch ein anderes Wort, etwa den Namen des Programms.")];
}

function spick() {
  const fund = aktuellesZiel();
  const sucht = Boolean(stand.suche.trim());
  const wahl = h("div", { class: "wz-spick-wahl", role: "tablist" },
    SPICK.map((g) => h("button", {
      class: `wz-chip${!sucht && g.gruppe === stand.gruppe ? " aktiv" : ""}`, role: "tab", "aria-selected": String(!sucht && g.gruppe === stand.gruppe),
      onclick: () => { stand.gruppe = g.gruppe; stand.suche = ""; sichern(); neu(); },
    }, g.gruppe)));
  const liste = h("section", { class: "abschnitt", id: "wz-spick-ergebnis" }, spickListe());
  const suche = h("input", {
    class: "eingabe", id: "wz-spick-suche", type: "search", value: stand.suche, spellcheck: false, autocomplete: "off",
    placeholder: "In allen Befehlen suchen, z. B. base64, nmap, Passwort", "aria-label": "Spickzettel durchsuchen",
    // Nur die Liste tauschen, damit das Feld den Fokus behält
    oninput: (e) => {
      const vorher = Boolean(stand.suche.trim());
      stand.suche = e.target.value;
      if (vorher !== Boolean(stand.suche.trim())) return neu();
      liste.replaceChildren(...spickListe());
    },
  });
  return [
    h("section", { class: "abschnitt" }, h("h3", {}, "Spickzettel"),
      h("p", { class: "leise" }, stand.host
        ? h("span", {}, "{ziel} steht für ", h("code", {}, stand.host), ". Ändern kannst du das im Bereich Netzwerk oben.")
        : (fund ? h("span", {}, "Noch kein Ziel gesetzt. Übernimm oben im Bereich Netzwerk den Host von „", fund.ziel.name, "“, dann steht er hier überall.")
          : "Trag im Bereich Netzwerk einen Host ein, dann wird er hier überall eingesetzt.")),
      suche, wahl),
    liste,
  ];
}

function spickZeile(eintrag, gruppe = "") {
  const da = zustand.system.werkzeuge[eintrag.prog]?.da;
  const befehl = einsetzen(eintrag.befehl);
  return h("div", { class: `wz-spick${da ? "" : " fehlt"}` },
    h("div", { class: "wz-spick-text" },
      h("span", {}, eintrag.text, gruppe ? h("span", { class: "wz-spick-gruppe" }, gruppe) : null),
      h("code", { class: "mono" }, befehl)),
    h("div", { class: "wz-spick-knoepfe" },
      da ? null : h("span", { class: "wz-marke", title: `${eintrag.prog} ist nicht installiert – im Bereich Einrichtung nachholen` }, `${eintrag.prog} fehlt`),
      h("button", { class: "btn klein nur-bild", title: "Befehl kopieren", "aria-label": "Befehl kopieren", onclick: () => kopieren(befehl, "Befehl kopiert") }, bild("kopieren", 14)),
      h("button", { class: "btn klein", title: "Öffnet eine Shell und tippt den Befehl hinein (ohne Enter)", onclick: versuchen(() => oeffneShell(befehl)) }, "In Shell")));
}

// -- Einrichtung --------------------------------------------------------------

function einrichtung() {
  const werkzeuge = zustand.system.werkzeuge;
  const nachGruppe = {};
  for (const [name, w] of Object.entries(werkzeuge)) (nachGruppe[w.gruppe] ||= []).push([name, w]);
  const fehlend = Object.entries(werkzeuge).filter(([, w]) => !w.da);
  const kannApt = fehlend.some(([, w]) => w.installieren.startsWith("sudo apt"));

  const installieren = versuchen(async () => {
    const pakete = [...stand.wahl];
    if (!pakete.length) return melden("Wähle erst aus, was installiert werden soll.", "fehler");
    await terminalStarten({ art: "installieren", pakete });
    melden("apt läuft im Terminal und fragt dort nach deinem sudo-Passwort.", "gut");
  });

  const gruppen = Object.entries(nachGruppe).map(([gruppe, liste]) => h("div", { class: "wz-prog-gruppe" },
    h("h4", {}, gruppe),
    h("div", { class: "wz-prog-liste" }, liste.map(([name, w]) => programmZeile(name, w)))));

  return [
    h("section", { class: "abschnitt" }, h("h3", {}, "Einrichtung"),
      h("p", { class: "leise" }, `Diese Programme nutzt die Werkbank. ${fehlend.length ? `${fehlend.length} davon fehlen noch.` : "Alles ist installiert."} Die Werkbank selbst braucht nur Python.`),
      fehlend.length ? h("div", { class: "wz-install" },
        h("div", { class: "wz-install-knoepfe" },
          h("button", { class: "btn", onclick: () => { stand.wahl = new Set(fehlend.filter(([, w]) => w.installieren.startsWith("sudo apt")).map(([, w]) => w.paket)); neu(); } }, "Alle fehlenden wählen"),
          h("button", { class: "btn haupt", disabled: !kannApt, onclick: installieren }, "Ausgewählte installieren")),
        kannApt ? null : h("p", { class: "leise" }, "Automatisch installieren geht nur mit apt (Ubuntu/Debian). Sonst nimm die Paketverwaltung deines Systems.")) : null,
      gruppen),
    paketBereich(),
  ];
}

function programmZeile(name, w) {
  const gewaehlt = stand.wahl.has(w.paket);
  return h("label", { class: `wz-prog${w.da ? " da" : ""}` },
    w.da
      ? h("span", { class: "wz-prog-haken", "aria-hidden": "true" }, bild("haken", 14))
      : h("input", { type: "checkbox", checked: gewaehlt, "aria-label": `${name} zum Installieren auswählen`, disabled: !w.installieren.startsWith("sudo apt"),
          onchange: (e) => { e.target.checked ? stand.wahl.add(w.paket) : stand.wahl.delete(w.paket); } }),
    h("span", { class: "wz-prog-name mono" }, name),
    h("span", { class: "wz-prog-wozu" }, w.wozu),
    w.da ? h("span", { class: "wz-prog-status" }, "da") : h("button", { class: "btn klein nur-bild", title: `Befehl kopieren: ${w.installieren}`, "aria-label": "Installationsbefehl kopieren", onclick: (e) => { e.preventDefault(); kopieren(w.installieren, "Befehl kopiert"); } }, bild("kopieren", 14)));
}

function paketBereich() {
  return h("section", { class: "abschnitt" }, h("h3", {}, "Verschenken"),
    h("p", { class: "leise" }, "Pack die Werkbank als ZIP-Datei zusammen – nur das Programm, ohne deine Notizen, Passwörter oder Flags. Die bekommt, wer sie auspackt, braucht einen eigenen Zugang zu den Plattformen."),
    h("button", {
      class: "btn", onclick: versuchen(async () => {
        const { datei, groesse } = await api("POST", "/api/paket", {});
        melden(`Fertig: ${datei} (${Math.round(groesse / 1024)} kB).`, "gut");
      }),
    }, bild("laden"), "Als Geschenk verpacken"));
}

// -- Rahmen -------------------------------------------------------------------

const INHALT = { netzwerk, web, spick, einrichtung };

/** Für die Schnellsuche: einen Bereich (und beim Spickzettel eine Gruppe) vorwählen. */
export function werkzeugBereich(name, gruppe) {
  stand.bereich = name;
  if (gruppe) { stand.gruppe = gruppe; stand.suche = ""; }
  sichern();
}

export function werkzeugeZeichnen(zeichner) {
  neu = zeichner;
  const mitte = document.getElementById("mitte");
  const fokus = document.activeElement?.id;
  const reiter = BEREICHE.map(([name, text]) => h("button", {
    class: `wz-reiter${stand.bereich === name ? " aktiv" : ""}`, role: "tab", "aria-selected": String(stand.bereich === name),
    onclick: () => { stand.bereich = name; sichern(); neu(); },
  }, text));
  const blatt = h("div", { class: "blatt werkzeuge" },
    h("header", { class: "spiel-kopf" },
      h("h1", {}, "Werkzeuge"),
      h("p", { class: "beschreibung" }, "Scannen, verbinden, Webanfragen, Befehle für jede CTF-Kategorie und die Einrichtung – ohne erst ein Ziel anzulegen.")),
    h("div", { class: "wz-reiter-leiste", role: "tablist", "aria-label": "Werkzeug-Bereiche" }, reiter),
    ...(INHALT[stand.bereich] || netzwerk)());
  mitte.replaceChildren(blatt);
  const feld = fokus ? document.getElementById(fokus) : null;
  if (feld) {
    feld.focus({ preventScroll: true });
    // Beim Tippen im Suchfeld soll die Schreibmarke am Ende bleiben
    if (feld.type === "search") feld.setSelectionRange(feld.value.length, feld.value.length);
  }
}
