// Tests für die Kodier-Werkzeuge: node tests/test_codec.mjs
import assert from "node:assert/strict";
import { anwenden, anzeigen, bytes, erkennen, hex, lesbar, md5, OPERATIONEN, rotAlle, schritt, text, xorEinzeln } from "../static/js/codec.js";

let gezaehlt = 0;
async function pruefe(name, funktion) {
  try { await funktion(); gezaehlt++; } catch (fehler) { console.error(`FEHLER in „${name}“`); throw fehler; }
}

const lauf = async (eingabe, ...schritte) => {
  const ergebnis = await anwenden(schritte.map((s) => (typeof s === "string" ? schritt(s) : s)), eingabe);
  assert.ok(ergebnis.ausgabe, ergebnis.schritte.map((s) => s.fehler).join(" "));
  return text(ergebnis.ausgabe);
};

await pruefe("Base64 hin und zurück", async () => {
  assert.equal(await lauf("Hallo Welt, äöü!", "base64-kod"), "SGFsbG8gV2VsdCwgw6TDtsO8IQ==");
  assert.equal(await lauf("SGFsbG8gV2VsdCwgw6TDtsO8IQ==", "base64-dek"), "Hallo Welt, äöü!");
});

await pruefe("Base64 verzeiht fehlendes Padding, Zeilenumbrüche und das URL-Alphabet", async () => {
  assert.equal(await lauf("SGFs\nbG8", "base64-dek"), "Hallo");
  assert.equal(hex((await anwenden([schritt("base64-dek")], "-_-_")).ausgabe), "fbffbf");
});

await pruefe("Base64 mit fremden Zeichen meldet einen verständlichen Fehler", async () => {
  const ergebnis = await anwenden([schritt("base64-dek"), schritt("umkehren")], "kein base64!");
  assert.equal(ergebnis.ausgabe, null);
  assert.match(ergebnis.schritte[0].fehler, /kein Base64/);
  assert.equal(ergebnis.schritte[1].ok, false);
});

await pruefe("Base32 (RFC 4648)", async () => {
  assert.equal(await lauf("foobar", "base32-kod"), "MZXW6YTBOI======");
  assert.equal(await lauf("MZXW6YTBOI======", "base32-dek"), "foobar");
  assert.equal(await lauf("mzxw6ytb", "base32-dek"), "fooba");
});

await pruefe("Hex, Binär, Dezimal", async () => {
  assert.equal(await lauf("CTF", "hex-kod"), "435446");
  assert.equal(await lauf("CTF", schritt("hex-kod", { trenner: ":" })), "43:54:46");
  assert.equal(await lauf("0x43 54:46", "hex-dek"), "CTF");
  assert.equal(await lauf("\\x43\\x54\\x46", "hex-dek"), "CTF");
  assert.equal(await lauf("CTF", "binaer-kod"), "01000011 01010100 01000110");
  assert.equal(await lauf("01000011 01010100 01000110", "binaer-dek"), "CTF");
  assert.equal(await lauf("67, 84, 70", "dezimal-dek"), "CTF");
  assert.equal(await lauf("CTF", "dezimal-kod"), "67 84 70");
});

await pruefe("URL-Kodierung", async () => {
  assert.equal(await lauf("a b&c=ä", "url-kod"), "a%20b%26c%3D%C3%A4");
  assert.equal(await lauf("a%20b+c%3D%C3%A4", "url-dek"), "a b c=ä");
  assert.match((await anwenden([schritt("url-dek")], "%zz")).schritte[0].fehler, /URL-Kodierung/);
});

await pruefe("ROT13, ROT-n, ROT47, Atbash", async () => {
  assert.equal(await lauf("Hello, World!", "rot"), "Uryyb, Jbeyq!");
  assert.equal(await lauf("Uryyb, Jbeyq!", "rot"), "Hello, World!");
  assert.equal(await lauf("abc xyz", schritt("rot", { n: 3 })), "def abc");
  assert.equal(await lauf("Hello, World!", "rot47"), "w6==@[ (@C=5P");
  assert.equal(await lauf("abc XYZ", "atbash"), "zyx CBA");
});

await pruefe("Vigenère lässt Satzzeichen stehen und zählt den Schlüssel nur über Buchstaben", async () => {
  const geheim = await lauf("Attack at dawn!", schritt("vigenere-kod", { schluessel: "Lemon" }));
  assert.equal(geheim, "Lxfopv ef rnhr!");
  assert.equal(await lauf(geheim, schritt("vigenere-dek", { schluessel: "lemon" })), "Attack at dawn!");
});

await pruefe("XOR mit Text- und Hex-Schlüssel", async () => {
  const einmal = (await anwenden([schritt("xor", { schluessel: "key" })], "flag{xor}")).ausgabe;
  assert.equal(hex(einmal), "0d09180c1e01041704");
  assert.equal(text((await anwenden([schritt("xor", { schluessel: "6b6579", format: "hex" })], einmal)).ausgabe), "flag{xor}");
});

await pruefe("Hashes gegen bekannte Werte", async () => {
  assert.equal(hex(md5(bytes(""))), "d41d8cd98f00b204e9800998ecf8427e");
  assert.equal(await lauf("The quick brown fox jumps over the lazy dog", "md5"), "9e107d9d372bb6826bd81d3542a419d6");
  assert.equal(await lauf("a".repeat(200), "md5"), "887f30b43b2867f4a9accceee7d16e6c");
  assert.equal(await lauf("abc", "sha1"), "a9993e364706816aba3e25717850c26c9cd0d89d");
  assert.equal(await lauf("abc", "sha256"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  assert.match(await lauf("abc", "sha512"), /^ddaf35a193617aba/);
});

await pruefe("Kette: Base64 → Hex → ROT13", async () => {
  const kette = ["base64-dek", "hex-dek", "rot"];
  const geheim = await lauf("flag{kette}", "rot", "hex-kod", "base64-kod");
  assert.equal(geheim, "NzM3OTZlNzQ3Yjc4NzI2NzY3NzI3ZA==");
  assert.equal(await lauf(geheim, ...kette), "flag{kette}");
});

await pruefe("JWT lesen", async () => {
  const token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOmZhbHNlfQ.abc";
  const aus = await lauf(token, "jwt");
  assert.match(aus, /"alg": "HS256"/);
  assert.match(aus, /"admin": false/);
});

await pruefe("Binärdaten bleiben in der Kette erhalten und werden als Hex gezeigt", async () => {
  const daten = Uint8Array.from([0, 255, 128, 7]);
  assert.equal(lesbar(daten), false);
  assert.equal(anzeigen(daten), "00 ff 80 07");
  const rund = await anwenden([schritt("base64-kod"), schritt("base64-dek")], daten);
  assert.deepEqual([...rund.ausgabe], [0, 255, 128, 7]);
});

await pruefe("Erkennung", async () => {
  const titel = (eingabe) => erkennen(eingabe).map((f) => f.titel);
  assert.deepEqual(titel("d41d8cd98f00b204e9800998ecf8427e"), ["Hash, vermutlich MD5 (oder NTLM)"]);
  assert.deepEqual(titel("a9993e364706816aba3e25717850c26c9cd0d89d"), ["Hash, vermutlich SHA-1"]);
  assert.deepEqual(titel("$2b$12$abcdefghijklmnopqrstuuJ8jv1h7YQ0o0o0o0o0o0o0o0o0o0o0o"), ["bcrypt-Hash"]);
  assert.deepEqual(titel("SGFsbG8gV2VsdA=="), ["Base64"]);
  assert.equal(erkennen("SGFsbG8gV2VsdA==")[0].schritt.id, "base64-dek");
  assert.deepEqual(titel("48 61 6c 6c 6f"), ["Hex"]);
  assert.deepEqual(titel("01001000 01101001"), ["Binärcode"]);
  assert.deepEqual(titel("72 97 108 108 111"), ["Dezimale Byte-Werte"]);
  assert.deepEqual(titel("MZXW6YTBOI======"), ["Base32"]);
  assert.deepEqual(titel("name%3Dwert%20zwei"), ["URL-kodiert"]);
  assert.deepEqual(titel("THM{das_ist_eine_flag}"), ["Flag"]);
  assert.ok(titel("eyJhbGciOiJIUzI1NiJ9.eyJhIjoxfQ.sig").includes("JSON Web Token"));
  assert.deepEqual(titel("Ganz normaler Satz ohne Kodierung."), []);
  assert.deepEqual(titel(""), []);
});

await pruefe("ROT durchprobieren und XOR mit einem Byte", async () => {
  const alle = rotAlle("Wkh txlfn eurzq ira");
  assert.equal(alle.length, 25);
  assert.equal(alle.find((z) => z.n === 23).text, "The quick brown fox");
  const geheim = bytes("the flag is hidden here").map((b) => b ^ 0x5a);
  assert.equal(xorEinzeln(geheim)[0].schluessel, 0x5a);
  assert.equal(xorEinzeln(geheim)[0].text, "the flag is hidden here");
});

await pruefe("Jeder Schritt hat Namen, Gruppe und läuft auf leerer Eingabe ohne Absturz", async () => {
  for (const op of OPERATIONEN) {
    assert.ok(op.name && op.gruppe, op.id);
    const ergebnis = await anwenden([schritt(op.id)], "");
    assert.equal(ergebnis.schritte.length, 1, op.id);
  }
});

console.log(`${gezaehlt} Prüfungen bestanden.`);
