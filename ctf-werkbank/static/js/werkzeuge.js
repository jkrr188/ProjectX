// Der Reiter „Werkzeuge“: alles, was man für viele CTFs braucht, an einem Ort und ohne erst ein Ziel
// anzulegen. Fünf Bereiche: Netzwerk (Scan, SSH, Netcat, DNS), Web (Anfragen von Hand), Knacken & Dateien
// (installierte Tools mit Formular und Befehlsvorschau), Spickzettel (Befehle je Kategorie mit eingesetztem
// Ziel) und Einrichtung (fehlende Programme, Geschenk-Paket).

import { api, bild, h, kopieren, melden, spielAktuell, versuchen, zielAktuell, zustand } from "./kern.js";
import { freieQuelle, scanBereichFuer } from "./scan.js";
import { SPICK } from "./spick.js";
import { oeffneShell, terminalStarten } from "./terminal.js";

const BEREICHE = [["netzwerk", "Netzwerk"], ["web", "Web"], ["kasten", "Knacken & Dateien"], ["spick", "Spickzettel"], ["einrichtung", "Einrichtung"]];

const stand = {
  bereich: localStorage.getItem("werkbank.werkzeug") || "netzwerk",
  host: localStorage.getItem("werkbank.wz.host") || "",
  ssh: JSON.parse(localStorage.getItem("werkbank.wz.ssh") || "{}"),
  web: JSON.parse(localStorage.getItem("werkbank.wz.web") || "{}"),
  gruppe: localStorage.getItem("werkbank.wz.gruppe") || SPICK[0].gruppe,
  wahl: new Set(),
  suche: "",
  kastenSuche: "",  // Suche über die Werkzeuge im Bereich „Knacken & Dateien"
  werkzeug: null,  // id des geöffneten Tools im Bereich „Knacken & Dateien"
  hashFeld: null,  // offenes „Hash einfügen"-Feld (Schlüssel) im geöffneten Tool
  werte: JSON.parse(localStorage.getItem("werkbank.wz.werte") || "{}"),  // Eingaben je Tool, bleiben erhalten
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
  localStorage.setItem("werkbank.wz.werte", JSON.stringify(stand.werte));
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

// -- Knacken & Dateien: installierte Tools mit Formular ----------------------

/** Der Wert eines Feldes im geöffneten Tool, mit Vorbelegung. */
function feldWert(werkzeug, feld) {
  const werte = stand.werte[werkzeug.id] || {};
  if (feld.schluessel in werte) return werte[feld.schluessel];
  if (feld.art === "auswahl") return feld.standard ?? (feld.optionen[0]?.wert ?? "");
  if (feld.art === "schalter") return Boolean(feld.an);
  if (feld.art === "zahl") return feld.standard ?? "";
  return "";
}

function feldSetzen(werkzeug, schluessel, wert) {
  (stand.werte[werkzeug.id] ||= {})[schluessel] = wert;
  sichern();
}

/** Die Argumente, die ein Feld zum Befehl beiträgt – nur für die Vorschau (der Server prüft echt). */
function feldArgs(werkzeug, feld) {
  const wert = feldWert(werkzeug, feld);
  if (feld.art === "schalter") return wert ? feld.args : [];
  if (feld.art === "auswahl") return (feld.optionen.find((o) => o.wert === wert) || {}).args || [];
  if (feld.art === "zahl") return wert === "" ? [] : (feld.flagge ? [feld.flagge, String(wert)] : [String(wert)]);
  const text = String(wert || "").trim();
  return text ? [text] : [];
}

/** Baut die Vorschau des Befehls aus dem Bauplan nach – wie der Server, nur zum Anzeigen. */
function vorschauBefehl(werkzeug) {
  const felder = Object.fromEntries(werkzeug.felder.map((f) => [f.schluessel, f]));
  const teile = [];
  werkzeug.bauplan.forEach((b, n) => {
    if (typeof b === "string") { teile.push(n === 0 ? werkzeug.prog : b); return; }
    if (b.url) { teile.push(urlVorschau(werkzeug, b.url)); return; }
    if (b.wahl) { teile.push(...feldArgs(werkzeug, felder[b.wahl])); return; }
    if (b.wert) {
      const token = feldArgs(werkzeug, felder[b.wert]);
      if (!token.length) return;
      if (b.praefix && b.trenne) teile.push(b.praefix, ...token);
      else if (b.praefix) teile.push(b.praefix + token[0], ...token.slice(1));
      else teile.push(...token);
    }
  });
  return teile.map((t) => (/[\s"'$]/.test(t) ? `'${t.replace(/'/g, "'\\''")}'` : t)).join(" ");
}

/** Baut die Adresse für die Vorschau nach – wie `_url()` im Server, nur zum Anzeigen. */
function urlVorschau(werkzeug, spec) {
  const feld = (s) => werkzeug.felder.find((f) => f.schluessel === s);
  const wert = (s) => { const f = feld(s); return f ? String(feldWert(werkzeug, f) || "").trim() : ""; };
  const schema = wert(spec.schema) || "http";
  const host = wert(spec.host) || "ziel";
  const port = wert(spec.port);
  return `${schema}://${host}${port ? `:${port}` : ""}${spec.pfad || "/"}`;
}

function fehlendePflicht(werkzeug) {
  return werkzeug.felder.filter((f) => f.pflicht && ["datei", "wortliste", "text", "host"].includes(f.art)
    && !String(feldWert(werkzeug, f) || "").trim());
}

function wortlistenAuswahl(werkzeug, feld, wert) {
  const vorhanden = (zustand.wortlisten || []).some((w) => w.pfad === wert);
  const sel = h("select", { class: "eingabe", "aria-label": feld.label,
    onchange: (e) => { if (e.target.value !== "__eigene") { feldSetzen(werkzeug, feld.schluessel, e.target.value); neu(); } else feldSetzen(werkzeug, feld.schluessel, ""); neu(); } },
    h("option", { value: "", selected: !wert }, "— wählen —"),
    (zustand.wortlisten || []).map((w) => h("option", { value: w.pfad, selected: w.pfad === wert }, w.name)),
    h("option", { value: "__eigene", selected: Boolean(wert) && !vorhanden }, "eigene Datei …"));
  return sel;
}

function dateiKnopf(werkzeug, feld) {
  if (!zustand.system.datei_waehlen) return null;
  return h("button", { class: "btn", type: "button", onclick: versuchen(async () => {
    const { pfad } = await api("POST", "/api/datei-oeffnen", { wortliste: feld.art === "wortliste" });
    if (pfad) { feldSetzen(werkzeug, feld.schluessel, pfad); neu(); }
  }) }, bild("laden", 14), "Datei wählen");
}

// Bonus: einen Hash direkt einfügen, statt vorher von Hand eine Datei anzulegen.
// Der Server legt den Text als Datei im Datenordner ab und gibt den Pfad zurück.
function hashEinfuegenKnopf(werkzeug, feld) {
  return h("button", { class: "btn", type: "button",
    onclick: () => { stand.hashFeld = stand.hashFeld === feld.schluessel ? null : feld.schluessel; neu(); } },
    "Hash einfügen");
}

function hashEinfuegenFeld(werkzeug, feld) {
  if (stand.hashFeld !== feld.schluessel) return null;
  const bereich = h("textarea", { class: "eingabe mono wz-k-hash", rows: 2, spellcheck: false,
    placeholder: "Hash hier einfügen, z. B. 5f4dcc3b5aa765d61d8327deb882cf99" });
  const speichern = versuchen(async () => {
    const text = bereich.value.trim();
    if (!text) return melden("Es ist noch kein Hash eingefügt.", "fehler");
    const { pfad } = await api("POST", "/api/hash-datei", { text });
    feldSetzen(werkzeug, feld.schluessel, pfad);
    stand.hashFeld = null;
    neu();
    melden("Als Datei abgelegt und eingetragen.", "gut");
  });
  return h("div", { class: "wz-k-hash-box" }, bereich,
    h("div", { class: "knopfzeile" },
      h("button", { class: "btn", type: "button", onclick: speichern }, "Als Datei ablegen"),
      h("button", { class: "btn leer", type: "button", onclick: () => { stand.hashFeld = null; neu(); } }, "Abbrechen")),
    h("p", { class: "leise" }, "Der Hash wird als Textdatei in deinem Datenordner gespeichert und oben eingetragen."));
}

function feldEl(werkzeug, feld) {
  const wert = feldWert(werkzeug, feld);
  const id = `wz-k-${feld.schluessel}`;
  let eingabe;
  if (feld.art === "auswahl") {
    eingabe = h("select", { class: "eingabe", id, onchange: (e) => { feldSetzen(werkzeug, feld.schluessel, e.target.value); neu(); } },
      feld.optionen.map((o) => h("option", { value: o.wert, selected: o.wert === wert }, o.text)));
  } else if (feld.art === "schalter") {
    return h("label", { class: "haken" }, h("input", { type: "checkbox", checked: Boolean(wert),
      onchange: (e) => { feldSetzen(werkzeug, feld.schluessel, e.target.checked); neu(); } }), feld.label);
  } else if (feld.art === "zahl") {
    eingabe = h("input", { class: "eingabe mono", id, type: "number", min: feld.min, max: feld.max, value: wert,
      oninput: (e) => { feldSetzen(werkzeug, feld.schluessel, e.target.value); neu(); } });
  } else if (feld.art === "host") {
    const fund = aktuellesZiel();
    const eingang = h("input", { class: "eingabe mono", id, value: wert, spellcheck: false, autocomplete: "off",
      placeholder: "10.10.34.7 oder uebung.example.com",
      oninput: (e) => { feldSetzen(werkzeug, feld.schluessel, e.target.value.trim()); vorschauAbgleichen(werkzeug); } });
    eingabe = h("div", { class: "mit-knoepfen" }, eingang,
      fund ? h("button", { class: "btn", type: "button", title: `Host von „${fund.ziel.name}“ übernehmen`,
        onclick: () => { feldSetzen(werkzeug, feld.schluessel, fund.ziel.host); neu(); } }, "Ziel übernehmen") : null);
  } else if (feld.art === "datei" || feld.art === "wortliste") {
    const pfad = h("input", { class: "eingabe mono", id, value: wert, spellcheck: false, autocomplete: "off",
      placeholder: feld.art === "wortliste" ? "/usr/share/wordlists/rockyou.txt" : "/pfad/zur/datei",
      oninput: (e) => { feldSetzen(werkzeug, feld.schluessel, e.target.value); vorschauAbgleichen(werkzeug); } });
    eingabe = h("div", { class: "wz-k-datei" },
      feld.art === "wortliste" && (zustand.wortlisten || []).length ? wortlistenAuswahl(werkzeug, feld, wert) : null,
      h("div", { class: "mit-knoepfen" }, pfad, dateiKnopf(werkzeug, feld),
        feld.hash_einfuegen ? hashEinfuegenKnopf(werkzeug, feld) : null),
      feld.hash_einfuegen ? hashEinfuegenFeld(werkzeug, feld) : null);
  } else {
    eingabe = h("input", { class: "eingabe mono", id, type: "text", value: wert, spellcheck: false, autocomplete: "off",
      maxLength: feld.max || 200, oninput: (e) => { feldSetzen(werkzeug, feld.schluessel, e.target.value); vorschauAbgleichen(werkzeug); } });
  }
  return h("div", { class: "feld" }, h("label", { for: id }, feld.label), eingabe,
    feld.hinweis ? h("p", { class: "leise" }, feld.hinweis) : null);
}

// Beim Tippen nur die Vorschau tauschen, damit der Fokus im Feld bleibt.
function vorschauAbgleichen(werkzeug) {
  const el = document.getElementById("wz-k-vorschau");
  if (el) el.textContent = vorschauBefehl(werkzeug);
  const knopf = document.getElementById("wz-k-los");
  if (knopf) knopf.disabled = fehlendePflicht(werkzeug).length > 0;
}

function werkzeugFormular(werkzeug) {
  const da = zustand.system.werkzeuge[werkzeug.prog]?.da;
  const ausfuehren = versuchen(async () => {
    const fehlt = fehlendePflicht(werkzeug);
    if (fehlt.length) return melden(`Es fehlt noch: ${fehlt.map((f) => f.label).join(", ")}.`, "fehler");
    await terminalStarten({ art: "werkzeug", werkzeug_id: werkzeug.id, werte: stand.werte[werkzeug.id] || {} });
    melden(`${werkzeug.name} läuft im Terminal.`, "gut");
  });
  return [
    h("section", { class: "abschnitt" },
      h("button", { class: "btn leer", onclick: () => { stand.werkzeug = null; neu(); } }, bild("hoch", 14), "Zurück zu den Werkzeugen"),
      h("div", { class: "ueber-zeile" }, h("h3", {}, werkzeug.name),
        h("span", { class: "wz-k-gruppe" }, werkzeug.gruppe)),
      h("p", { class: "leise" }, werkzeug.wozu)),
    da ? null : h("section", { class: "abschnitt" }, h("p", { class: "hinweis" },
      `${werkzeug.name} ist nicht installiert. Hol es im Bereich Einrichtung mit: `,
      h("code", {}, zustand.system.werkzeuge[werkzeug.prog]?.installieren))),
    h("section", { class: "abschnitt wz-k-formular" }, werkzeug.felder.map((f) => feldEl(werkzeug, f))),
    h("section", { class: "abschnitt" },
      h("label", { class: "leise", for: "wz-k-vorschau" }, "Dieser Befehl läuft im Terminal:"),
      h("pre", { class: "wz-k-vorschau mono", id: "wz-k-vorschau" }, vorschauBefehl(werkzeug)),
      h("div", { class: "knopfzeile" },
        h("button", { class: "btn haupt", id: "wz-k-los", disabled: !da || fehlendePflicht(werkzeug).length > 0, onclick: ausfuehren },
          bild("terminal"), "Ausführen"),
        h("button", { class: "btn", onclick: () => kopieren(vorschauBefehl(werkzeug), "Befehl kopiert") }, "Befehl kopieren")),
      h("p", { class: "leise" }, "Der Befehl läuft sichtbar in einem Terminal auf deinem Rechner, erst auf diesen Knopf.")),
  ];
}

function werkzeugKarte(werkzeug) {
  const info = zustand.system.werkzeuge[werkzeug.prog] || {};
  return h("button", { class: `wz-k-karte${info.da ? "" : " fehlt"}`, onclick: () => { stand.werkzeug = werkzeug.id; neu(); } },
    h("div", { class: "wz-k-karte-kopf" }, h("span", { class: "wz-k-name" }, werkzeug.name),
      info.da ? null : h("span", { class: "wz-marke" }, "nicht installiert")),
    h("p", { class: "wz-k-wozu" }, werkzeug.wozu));
}

function kasten() {
  const katalog = zustand.werkzeugkasten || [];
  if (!katalog.length) return [h("section", { class: "abschnitt" }, h("p", { class: "leise" }, "Keine Werkzeuge verfügbar."))];
  const geoeffnet = katalog.find((w) => w.id === stand.werkzeug);
  if (geoeffnet) return werkzeugFormular(geoeffnet);

  const suche = (stand.kastenSuche || "").toLowerCase();
  const passt = (w) => !suche || `${w.name} ${w.wozu} ${w.gruppe} ${w.prog}`.toLowerCase().includes(suche);
  const sichtbar = katalog.filter(passt);
  const gruppen = [];
  for (const w of sichtbar) {
    let g = gruppen.find((x) => x.name === w.gruppe);
    if (!g) gruppen.push((g = { name: w.gruppe, tools: [] }));
    g.tools.push(w);
  }
  const fehlt = katalog.filter((w) => !zustand.system.werkzeuge[w.prog]?.da).length;
  const feld = h("input", { class: "eingabe", id: "wz-k-suche", type: "search", value: stand.kastenSuche || "",
    placeholder: "Werkzeug suchen …", spellcheck: false, autocomplete: "off",
    oninput: (e) => { stand.kastenSuche = e.target.value; kastenListeAbgleichen(); } });
  return [
    h("section", { class: "abschnitt" },
      h("div", { class: "ueber-zeile" }, h("h3", {}, "Knacken & Dateien"),
        h("span", { class: "wz-k-zahl" }, `${katalog.length} Werkzeuge`)),
      h("p", { class: "leise" }, "Installierte Tools mit Formular statt Kommandozeile – für Hashes, Dateien, Stego, Binaries und Web-Übungsziele. "
        + (fehlt ? `${fehlt} sind noch nicht installiert; den Weg zeigt der Bereich Einrichtung.` : "Alle sind installiert.")),
      h("div", { class: "feld" }, feld)),
    h("div", { id: "wz-k-liste" }, kastenListe(gruppen)),
  ];
}

function kastenListe(gruppen) {
  if (!gruppen.length) return [h("section", { class: "abschnitt" }, h("p", { class: "leise" }, "Dazu gibt es kein Werkzeug."))];
  return gruppen.map((g) => h("section", { class: "abschnitt" },
    h("h4", { class: "wz-k-gruppentitel" }, g.name),
    h("div", { class: "wz-k-raster" }, g.tools.map(werkzeugKarte))));
}

// Beim Tippen in die Suche nur die Liste tauschen, damit der Fokus im Suchfeld bleibt.
function kastenListeAbgleichen() {
  const ziel = document.getElementById("wz-k-liste");
  if (!ziel) return;
  const suche = (stand.kastenSuche || "").toLowerCase();
  const passt = (w) => !suche || `${w.name} ${w.wozu} ${w.gruppe} ${w.prog}`.toLowerCase().includes(suche);
  const gruppen = [];
  for (const w of (zustand.werkzeugkasten || []).filter(passt)) {
    let g = gruppen.find((x) => x.name === w.gruppe);
    if (!g) gruppen.push((g = { name: w.gruppe, tools: [] }));
    g.tools.push(w);
  }
  ziel.replaceChildren(...kastenListe(gruppen));
}

// -- Rahmen -------------------------------------------------------------------

const INHALT = { netzwerk, web, kasten, spick, einrichtung };

/** Für die Schnellsuche: einen Bereich (und beim Spickzettel eine Gruppe) vorwählen. */
export function werkzeugBereich(name, gruppe) {
  stand.bereich = name;
  if (gruppe) { stand.gruppe = gruppe; stand.suche = ""; }
  sichern();
}

/** Für die Schnellsuche: ein Werkzeug aus „Knacken & Dateien“ mit seinem Formular öffnen. */
export function werkzeugOeffnen(id) {
  stand.bereich = "kasten";
  stand.werkzeug = id;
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
