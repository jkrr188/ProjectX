// Kodieren, Dekodieren, Chiffren und Hashes als verkettbare Schritte.
// Alles rechnet auf Bytes (Uint8Array), damit auch Binärdaten heil durch die Kette kommen.
// Ohne DOM – läuft genauso unter node (tests/test_codec.mjs).

const KODIERER = new TextEncoder();

export class KodierFehler extends Error {}

export const bytes = (text) => KODIERER.encode(text);
export const text = (daten) => new TextDecoder("utf-8").decode(daten);

function strengerText(daten) {
  try { return new TextDecoder("utf-8", { fatal: true }).decode(daten); } catch { return null; }
}

/** Ist das lesbarer Text (gültiges UTF-8, kaum Steuerzeichen)? */
export function lesbar(daten) {
  const t = strengerText(daten);
  if (t === null) return false;
  if (!t.length) return true;
  let fremd = 0;
  for (const z of t) {
    const c = z.codePointAt(0);
    if ((c < 32 && c !== 9 && c !== 10 && c !== 13) || c === 127 || c === 0xfffd) fremd++;
  }
  return fremd / t.length < 0.05;
}

export function hex(daten, trenner = "") {
  return Array.from(daten, (b) => b.toString(16).padStart(2, "0")).join(trenner);
}

/** Bytes für die Anzeige: Text, wenn lesbar – sonst Hex, damit nichts verloren geht. */
export function anzeigen(daten) {
  return lesbar(daten) ? text(daten) : hex(daten, " ");
}

// -- Base64 / Base32 ----------------------------------------------------------

function base64Dek(daten) {
  let t = text(daten).replace(/\s+/g, "").replace(/-/g, "+").replace(/_/g, "/").replace(/=+$/, "");
  if (!t.length) return new Uint8Array();
  if (/[^A-Za-z0-9+/]/.test(t)) throw new KodierFehler("Das ist kein Base64: Es kommen Zeichen außerhalb von A–Z, a–z, 0–9, + und / vor.");
  if (t.length % 4 === 1) throw new KodierFehler("Das ist kein vollständiges Base64: Es fehlt mindestens ein Zeichen.");
  t += "=".repeat((4 - (t.length % 4)) % 4);
  return Uint8Array.from(atob(t), (z) => z.charCodeAt(0));
}

function base64Kod(daten) {
  let roh = "";
  for (let i = 0; i < daten.length; i += 0x8000) roh += String.fromCharCode(...daten.subarray(i, i + 0x8000));
  return bytes(btoa(roh));
}

const B32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";

function base32Dek(daten) {
  const t = text(daten).replace(/\s+/g, "").replace(/=+$/, "").toUpperCase();
  let bits = 0, wert = 0;
  const aus = [];
  for (const z of t) {
    const stelle = B32.indexOf(z);
    if (stelle < 0) throw new KodierFehler(`Das ist kein Base32: Das Zeichen „${z}“ gehört nicht zum Alphabet A–Z, 2–7.`);
    wert = (wert << 5) | stelle;
    bits += 5;
    if (bits >= 8) { bits -= 8; aus.push((wert >>> bits) & 0xff); }
  }
  return Uint8Array.from(aus);
}

function base32Kod(daten) {
  let bits = 0, wert = 0, aus = "";
  for (const b of daten) {
    wert = (wert << 8) | b;
    bits += 8;
    while (bits >= 5) { bits -= 5; aus += B32[(wert >>> bits) & 31]; }
  }
  if (bits) aus += B32[(wert << (5 - bits)) & 31];
  return bytes(aus + "=".repeat((8 - (aus.length % 8)) % 8));
}

// -- Hex / Binär / Dezimal / URL ----------------------------------------------

function hexDek(daten) {
  const t = text(daten).replace(/0x/gi, "").replace(/\\x/gi, "").replace(/[\s:,;-]+/g, "");
  if (/[^0-9a-f]/i.test(t)) throw new KodierFehler("Das ist kein Hex: Erlaubt sind nur 0–9 und a–f.");
  if (t.length % 2) throw new KodierFehler("Das ist kein vollständiges Hex: Die Anzahl der Zeichen ist ungerade.");
  const aus = new Uint8Array(t.length / 2);
  for (let i = 0; i < aus.length; i++) aus[i] = parseInt(t.substr(i * 2, 2), 16);
  return aus;
}

function binaerDek(daten) {
  const t = text(daten).replace(/\s+/g, "");
  if (/[^01]/.test(t)) throw new KodierFehler("Das ist kein Binärcode: Erlaubt sind nur 0 und 1.");
  if (t.length % 8) throw new KodierFehler("Der Binärcode geht nicht in ganzen Bytes auf (je 8 Stellen).");
  const aus = new Uint8Array(t.length / 8);
  for (let i = 0; i < aus.length; i++) aus[i] = parseInt(t.substr(i * 8, 8), 2);
  return aus;
}

function dezimalDek(daten) {
  const teile = text(daten).trim().split(/[\s,;]+/).filter(Boolean);
  return Uint8Array.from(teile, (teil) => {
    const n = Number(teil);
    if (!/^\d+$/.test(teil) || n > 255) throw new KodierFehler(`„${teil}“ ist kein Byte-Wert zwischen 0 und 255.`);
    return n;
  });
}

function urlDek(daten) {
  try { return bytes(decodeURIComponent(text(daten).replace(/\+/g, " "))); } catch {
    throw new KodierFehler("Das ist keine gültige URL-Kodierung: Nach einem % müssen zwei Hex-Zeichen stehen.");
  }
}

// -- Chiffren -----------------------------------------------------------------

function buchstaben(daten, verschieben) {
  return daten.map((b, i) => {
    if (b >= 65 && b <= 90) return 65 + ((((b - 65 + verschieben(i)) % 26) + 26) % 26);
    if (b >= 97 && b <= 122) return 97 + ((((b - 97 + verschieben(i)) % 26) + 26) % 26);
    return b;
  });
}

const rot = (daten, n) => buchstaben(daten, () => n);

function vigenere(daten, schluessel, richtung) {
  const stufen = [...schluessel.toLowerCase()].filter((z) => z >= "a" && z <= "z").map((z) => z.charCodeAt(0) - 97);
  if (!stufen.length) throw new KodierFehler("Vigenère braucht ein Schlüsselwort aus Buchstaben.");
  let stelle = 0;
  return daten.map((b) => {
    const gross = b >= 65 && b <= 90, klein = b >= 97 && b <= 122;
    if (!gross && !klein) return b;
    const basis = gross ? 65 : 97;
    return basis + ((((b - basis + richtung * stufen[stelle++ % stufen.length]) % 26) + 26) % 26);
  });
}

function xor(daten, schluessel, format) {
  const k = format === "hex" ? hexDek(bytes(schluessel)) : bytes(schluessel);
  if (!k.length) throw new KodierFehler("XOR braucht einen Schlüssel.");
  return daten.map((b, i) => b ^ k[i % k.length]);
}

// -- Hashes -------------------------------------------------------------------

async function sha(daten, verfahren) {
  return bytes(hex(new Uint8Array(await crypto.subtle.digest(verfahren, daten))));
}

/** MD5 nach RFC 1321 (die Web-Crypto-Schnittstelle bietet es nicht mehr an). */
export function md5(daten) {
  const S = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
  const K = Array.from({ length: 64 }, (_, i) => Math.floor(Math.abs(Math.sin(i + 1)) * 2 ** 32) >>> 0);
  const laenge = daten.length;
  const voll = new Uint8Array((((laenge + 8) >> 6) + 1) * 64);
  voll.set(daten);
  voll[laenge] = 0x80;
  const sicht = new DataView(voll.buffer);
  sicht.setUint32(voll.length - 8, (laenge * 8) >>> 0, true);
  sicht.setUint32(voll.length - 4, Math.floor(laenge / 2 ** 29), true);
  let a0 = 0x67452301, b0 = 0xefcdab89, c0 = 0x98badcfe, d0 = 0x10325476;
  for (let block = 0; block < voll.length; block += 64) {
    let a = a0, b = b0, c = c0, d = d0;
    for (let i = 0; i < 64; i++) {
      let f, g;
      if (i < 16) { f = (b & c) | (~b & d); g = i; }
      else if (i < 32) { f = (d & b) | (~d & c); g = (5 * i + 1) % 16; }
      else if (i < 48) { f = b ^ c ^ d; g = (3 * i + 5) % 16; }
      else { f = c ^ (b | ~d); g = (7 * i) % 16; }
      const summe = (a + f + K[i] + sicht.getUint32(block + g * 4, true)) >>> 0;
      const s = S[(i >> 4) * 4 + (i % 4)];
      a = d; d = c; c = b;
      b = (b + ((summe << s) | (summe >>> (32 - s)))) >>> 0;
    }
    a0 = (a0 + a) >>> 0; b0 = (b0 + b) >>> 0; c0 = (c0 + c) >>> 0; d0 = (d0 + d) >>> 0;
  }
  const aus = new Uint8Array(16);
  const s = new DataView(aus.buffer);
  [a0, b0, c0, d0].forEach((w, i) => s.setUint32(i * 4, w, true));
  return aus;
}

// -- JWT ----------------------------------------------------------------------

function jwtLesen(daten) {
  const teile = text(daten).trim().split(".");
  if (teile.length < 2) throw new KodierFehler("Ein JSON Web Token besteht aus drei Teilen, getrennt durch Punkte.");
  const lesen = (teil, name) => {
    try { return JSON.stringify(JSON.parse(text(base64Dek(bytes(teil)))), null, 2); } catch {
      throw new KodierFehler(`Der ${name} des Tokens ist kein Base64-kodiertes JSON.`);
    }
  };
  return bytes(`Kopf:\n${lesen(teile[0], "Kopf")}\n\nInhalt:\n${lesen(teile[1], "Inhalt")}\n\nSignatur:\n${teile[2] || "(keine)"}`);
}

// -- Die Liste der Schritte ---------------------------------------------------

const AUSWAHL_TRENNER = [["", "ohne"], [" ", "Leerzeichen"], [":", "Doppelpunkt"]];

export const OPERATIONEN = [
  { id: "base64-dek", name: "Base64 dekodieren", gruppe: "Kodierung", fn: base64Dek },
  { id: "base64-kod", name: "Base64 kodieren", gruppe: "Kodierung", fn: base64Kod },
  { id: "base32-dek", name: "Base32 dekodieren", gruppe: "Kodierung", fn: base32Dek },
  { id: "base32-kod", name: "Base32 kodieren", gruppe: "Kodierung", fn: base32Kod },
  { id: "hex-dek", name: "Hex dekodieren", gruppe: "Kodierung", fn: hexDek },
  { id: "hex-kod", name: "Hex kodieren", gruppe: "Kodierung", fn: (d, p) => bytes(hex(d, p.trenner)),
    parameter: [{ id: "trenner", name: "Trennzeichen", art: "auswahl", werte: AUSWAHL_TRENNER, standard: "" }] },
  { id: "binaer-dek", name: "Binär dekodieren", gruppe: "Kodierung", fn: binaerDek },
  { id: "binaer-kod", name: "Binär kodieren", gruppe: "Kodierung",
    fn: (d) => bytes(Array.from(d, (b) => b.toString(2).padStart(8, "0")).join(" ")) },
  { id: "dezimal-dek", name: "Dezimal dekodieren", gruppe: "Kodierung", fn: dezimalDek },
  { id: "dezimal-kod", name: "Dezimal kodieren", gruppe: "Kodierung", fn: (d) => bytes(Array.from(d).join(" ")) },
  { id: "url-dek", name: "URL dekodieren", gruppe: "Kodierung", fn: urlDek },
  { id: "url-kod", name: "URL kodieren", gruppe: "Kodierung", fn: (d) => bytes(encodeURIComponent(text(d))) },
  { id: "jwt", name: "JWT lesen", gruppe: "Kodierung", fn: jwtLesen },

  { id: "rot", name: "ROT / Caesar", gruppe: "Chiffren", fn: (d, p) => rot(d, Number(p.n) || 0),
    parameter: [{ id: "n", name: "Verschiebung", art: "zahl", min: 1, max: 25, standard: 13 }] },
  { id: "rot47", name: "ROT47", gruppe: "Chiffren", fn: (d) => d.map((b) => (b >= 33 && b <= 126 ? 33 + ((b - 33 + 47) % 94) : b)) },
  { id: "atbash", name: "Atbash", gruppe: "Chiffren",
    fn: (d) => d.map((b) => (b >= 65 && b <= 90 ? 155 - b : b >= 97 && b <= 122 ? 219 - b : b)) },
  { id: "vigenere-dek", name: "Vigenère entschlüsseln", gruppe: "Chiffren", fn: (d, p) => vigenere(d, p.schluessel || "", -1),
    parameter: [{ id: "schluessel", name: "Schlüsselwort", art: "text", standard: "" }] },
  { id: "vigenere-kod", name: "Vigenère verschlüsseln", gruppe: "Chiffren", fn: (d, p) => vigenere(d, p.schluessel || "", 1),
    parameter: [{ id: "schluessel", name: "Schlüsselwort", art: "text", standard: "" }] },
  { id: "xor", name: "XOR", gruppe: "Chiffren", fn: (d, p) => xor(d, p.schluessel || "", p.format),
    parameter: [{ id: "schluessel", name: "Schlüssel", art: "text", standard: "" },
      { id: "format", name: "Schlüssel ist", art: "auswahl", werte: [["text", "Text"], ["hex", "Hex"]], standard: "text" }] },

  { id: "umkehren", name: "Umkehren", gruppe: "Text", fn: (d) => bytes([...text(d)].reverse().join("")) },
  { id: "klein", name: "In Kleinbuchstaben", gruppe: "Text", fn: (d) => bytes(text(d).toLowerCase()) },
  { id: "gross", name: "In Großbuchstaben", gruppe: "Text", fn: (d) => bytes(text(d).toUpperCase()) },
  { id: "leerraum", name: "Leerraum entfernen", gruppe: "Text", fn: (d) => bytes(text(d).replace(/\s+/g, "")) },

  { id: "md5", name: "MD5", gruppe: "Hashes", fn: (d) => bytes(hex(md5(d))) },
  { id: "sha1", name: "SHA-1", gruppe: "Hashes", fn: (d) => sha(d, "SHA-1") },
  { id: "sha256", name: "SHA-256", gruppe: "Hashes", fn: (d) => sha(d, "SHA-256") },
  { id: "sha512", name: "SHA-512", gruppe: "Hashes", fn: (d) => sha(d, "SHA-512") },
];

const NACH_ID = new Map(OPERATIONEN.map((op) => [op.id, op]));
export const operation = (id) => NACH_ID.get(id);

/** Ein neuer Rezept-Schritt mit den Standardwerten der Operation. */
export function schritt(id, parameter = {}) {
  const op = operation(id);
  const werte = {};
  for (const p of (op && op.parameter) || []) werte[p.id] = parameter[p.id] ?? p.standard;
  return { id, parameter: werte };
}

/**
 * Führt das Rezept Schritt für Schritt aus. Scheitert ein Schritt, bleiben die folgenden aus.
 * Ergebnis: { schritte: [{ ok, daten?, fehler? }], ausgabe: Uint8Array | null }
 */
export async function anwenden(rezept, eingabe) {
  let daten = typeof eingabe === "string" ? bytes(eingabe) : eingabe;
  const schritte = [];
  let kaputt = false;
  for (const teil of rezept) {
    const op = operation(teil.id);
    if (kaputt || !op) {
      schritte.push({ ok: false, fehler: op ? "" : "Diesen Schritt gibt es nicht mehr." });
      kaputt = true;
      continue;
    }
    try {
      daten = await op.fn(daten, teil.parameter || {});
      schritte.push({ ok: true, daten });
    } catch (fehler) {
      schritte.push({ ok: false, fehler: fehler instanceof KodierFehler ? fehler.message : `Unerwarteter Fehler: ${fehler.message}` });
      kaputt = true;
    }
  }
  return { schritte, ausgabe: kaputt ? null : daten };
}

// -- Erkennung ----------------------------------------------------------------

const HASH_NACH_LAENGE = { 32: "MD5 (oder NTLM)", 40: "SHA-1", 56: "SHA-224", 64: "SHA-256", 96: "SHA-384", 128: "SHA-512" };
const HASH_NACH_ANFANG = [
  [/^\$2[abxy]\$\d\d\$/, "bcrypt"], [/^\$1\$/, "MD5-crypt"], [/^\$5\$/, "SHA-256-crypt"], [/^\$6\$/, "SHA-512-crypt"],
  [/^\$y\$/, "yescrypt"], [/^\$apr1\$/, "Apache-MD5"], [/^\$argon2(id|i|d)\$/, "Argon2"],
];

/**
 * Wonach sieht die Eingabe aus? Liefert Vorschläge: { titel, hinweis, schritt? }.
 * `schritt` ist ein passender Rezept-Schritt, wenn sich die Eingabe dekodieren lässt.
 */
export function erkennen(eingabe) {
  const t = eingabe.trim();
  const funde = [];
  if (!t) return funde;
  const flag = t.match(/\b[A-Za-z0-9_]{2,12}\{[^{}\s]{3,}\}/);
  if (flag) funde.push({ titel: "Flag", hinweis: `Das hier hat die Form einer Flag: ${flag[0]}` });
  for (const [muster, name] of HASH_NACH_ANFANG) {
    if (muster.test(t)) funde.push({ titel: `${name}-Hash`, hinweis: "Passwort-Hashes lassen sich nicht dekodieren, nur knacken, etwa mit john oder hashcat." });
  }
  if (/^[0-9a-f]+$/i.test(t) && HASH_NACH_LAENGE[t.length]) {
    funde.push({ titel: `Hash, vermutlich ${HASH_NACH_LAENGE[t.length]}`,
      hinweis: `${t.length} Hex-Zeichen. Hashes lassen sich nicht dekodieren, nur knacken oder nachschlagen.` });
  }
  if (/^eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$/.test(t)) {
    funde.push({ titel: "JSON Web Token", hinweis: "Kopf und Inhalt sind nur Base64 und lassen sich lesen.", schritt: schritt("jwt") });
  }
  const ohneRaum = t.replace(/\s+/g, "");
  if (/^[01]+$/.test(ohneRaum) && ohneRaum.length >= 8 && ohneRaum.length % 8 === 0) {
    funde.push({ titel: "Binärcode", hinweis: "Nur Nullen und Einsen, in ganzen Bytes.", schritt: schritt("binaer-dek") });
  } else if (/^(0x)?([0-9a-f]{2}[\s:]?)+$/i.test(t) && ohneRaum.length >= 4 && !HASH_NACH_LAENGE[t.length]) {
    funde.push({ titel: "Hex", hinweis: "Nur Hex-Zeichen in Paaren.", schritt: schritt("hex-dek") });
  } else if (/^(\d{1,3}[\s,;]+){2,}\d{1,3}$/.test(t) && t.split(/[\s,;]+/).every((n) => Number(n) <= 255)) {
    funde.push({ titel: "Dezimale Byte-Werte", hinweis: "Zahlen zwischen 0 und 255, vermutlich ASCII-Codes.", schritt: schritt("dezimal-dek") });
  }
  if (/^[A-Z2-7]+=*$/.test(ohneRaum) && ohneRaum.length >= 8 && ohneRaum.length % 8 === 0 && /[2-7=]/.test(ohneRaum)) {
    funde.push({ titel: "Base32", hinweis: "Großbuchstaben und die Ziffern 2 bis 7.", schritt: schritt("base32-dek") });
  }
  if (/^[A-Za-z0-9+/_-]+={0,2}$/.test(ohneRaum) && ohneRaum.length >= 8 && ohneRaum.replace(/=+$/, "").length % 4 !== 1
      && !/^[0-9a-f]+$/i.test(ohneRaum) && !/^[01]+$/.test(ohneRaum)) {
    let klartext = false;
    try { klartext = lesbar(base64Dek(bytes(ohneRaum))); } catch { /* doch kein Base64 */ }
    if (klartext || /[=+/]/.test(ohneRaum) || (/[a-z]/.test(ohneRaum) && /[A-Z]/.test(ohneRaum) && /\d/.test(ohneRaum))) {
      funde.push({ titel: "Base64", hinweis: klartext ? "Dekodiert ergibt es lesbaren Text." : "Das Alphabet passt; dekodiert sind es Binärdaten.",
        schritt: schritt("base64-dek") });
    }
  }
  if (/%[0-9a-f]{2}/i.test(t)) {
    funde.push({ titel: "URL-kodiert", hinweis: "Enthält %-Folgen wie %20.", schritt: schritt("url-dek") });
  }
  return funde;
}

/** Alle 25 Verschiebungen auf einen Blick (Caesar knacken durch Hinsehen). */
export function rotAlle(eingabe) {
  const daten = bytes(eingabe);
  return Array.from({ length: 25 }, (_, i) => ({ n: i + 1, text: text(rot(daten, i + 1)) }));
}

/** XOR mit jedem einzelnen Byte durchprobieren; die lesbarsten Ergebnisse zuerst. */
export function xorEinzeln(daten, anzahl = 5) {
  const kandidaten = [];
  for (let k = 1; k < 256; k++) {
    const aus = daten.map((b) => b ^ k);
    let punkte = 0;
    for (const b of aus) {
      if (b === 32 || (b >= 97 && b <= 122)) punkte += 2;
      else if ((b >= 65 && b <= 90) || (b >= 48 && b <= 57)) punkte += 1;
      else if (b < 32 && b !== 10 && b !== 13 && b !== 9) punkte -= 6;
      else if (b > 126) punkte -= 4;
    }
    kandidaten.push({ schluessel: k, punkte, text: anzeigen(aus) });
  }
  return kandidaten.sort((a, b) => b.punkte - a.punkte).slice(0, anzahl);
}
