/* Oberfläche: Start, Fragen nacheinander, Ergebnis. Speichert alles im localStorage. */

const SPEICHER_ANTWORTEN = "lerntyp.antworten";
const SPEICHER_ERGEBNIS = "lerntyp.ergebnis";

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
};

function lade(key) {
    try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
}
function speichere(key, wert) {
    try { localStorage.setItem(key, JSON.stringify(wert)); } catch { /* privater Modus o. Ä. */ }
}

let antworten = lade(SPEICHER_ANTWORTEN) || {};
let index = 0;

function zeige(id) {
    for (const s of ["start", "fragen", "ergebnis"]) $(s).hidden = s !== id;
    window.scrollTo(0, 0);
}

// ---------- Start ----------------------------------------------------------------------------
function startSeite() {
    const angefangen = Object.keys(antworten).length;
    $("weiter").hidden = !(angefangen > 0 && angefangen < FRAGEN.length);
    $("zumErgebnis").hidden = !lade(SPEICHER_ERGEBNIS);
    zeige("start");
}

$("los").onclick = () => { antworten = {}; speichere(SPEICHER_ANTWORTEN, antworten); index = 0; frageZeigen(); };
$("weiter").onclick = () => {
    index = FRAGEN.findIndex((f) => antworten[f.id] === undefined);
    if (index < 0) index = 0;
    frageZeigen();
};
$("zumErgebnis").onclick = () => ergebnisZeigen(lade(SPEICHER_ERGEBNIS));

// ---------- Fragen ---------------------------------------------------------------------------
function frageZeigen() {
    const f = FRAGEN[index];
    const abschnitt = ABSCHNITTE.find((a) => a.id === f.abschnitt);
    $("abschnitt").textContent = abschnitt.titel;
    $("zaehler").textContent = `${index + 1} von ${FRAGEN.length}`;
    $("balken").style.width = `${(100 * index) / FRAGEN.length}%`;
    $("frage").textContent = f.text;
    $("zurueck").disabled = index === 0;

    const box = $("antworten");
    box.replaceChildren();
    box.className = "antworten " + (f.art === "skala" ? "skala" : "wahl");
    const texte = f.art === "skala" ? SKALA : f.optionen.map((o) => o.text);
    texte.forEach((t, i) => {
        const wert = f.art === "skala" ? i + 1 : i;
        const b = el("button", "antwort");
        b.append(el("span", "kaestchen", String(i + 1)), el("span", "", t));
        if (antworten[f.id] === wert) b.classList.add("gewaehlt");
        b.onclick = () => antworten_setzen(wert, b);
        box.append(b);
    });
    zeige("fragen");
}

function antworten_setzen(wert, knopf) {
    antworten[FRAGEN[index].id] = wert;
    speichere(SPEICHER_ANTWORTEN, antworten);
    for (const b of $("antworten").children) b.classList.toggle("gewaehlt", b === knopf);
    setTimeout(naechste, 180);   // kurz zeigen, was gewählt wurde
}

function naechste() {
    if (index < FRAGEN.length - 1) { index++; frageZeigen(); return; }
    const ergebnis = auswerten(antworten, FRAGEN);
    speichere(SPEICHER_ERGEBNIS, ergebnis);
    ergebnisZeigen(ergebnis);
}

$("zurueck").onclick = () => { if (index > 0) { index--; frageZeigen(); } };
$("ueberspringen").onclick = naechste;

document.addEventListener("keydown", (e) => {
    if ($("fragen").hidden || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "ArrowLeft" || e.key === "Backspace") { e.preventDefault(); $("zurueck").click(); return; }
    const n = parseInt(e.key, 10);
    const knoepfe = $("antworten").children;
    if (n >= 1 && n <= knoepfe.length) knoepfe[n - 1].click();
});

// ---------- Ergebnis -------------------------------------------------------------------------
function balken(name, wert, extraCls) {
    const zeile = el("div", "balkenzeile " + (extraCls || ""));
    const spur = el("div", "spur");
    const fuell = el("div", "fuellung");
    fuell.style.width = `${wert ?? 0}%`;
    spur.append(fuell);
    zeile.append(el("span", "name", name), spur, el("span", "zahl", wert == null ? "–" : String(wert)));
    return zeile;
}

function polZeile(links, rechts, wert) {
    const zeile = el("div", "polzeile");
    const spur = el("div", "polspur");
    const punkt = el("div", "polpunkt");
    punkt.style.left = `${wert ?? 50}%`;
    if (wert == null) punkt.classList.add("leer");
    spur.append(punkt);
    zeile.append(el("span", "links", links), spur, el("span", "rechts", rechts));
    return zeile;
}

function ergebnisZeigen(e) {
    if (!e || e.format !== "lerntyp-test") { startSeite(); return; }
    $("kurzprofil").textContent = e.kurzprofil;
    $("datum").textContent = "Stand: " + new Date(e.erstellt).toLocaleDateString("de-DE", { day: "numeric", month: "long", year: "numeric" });

    const kan = $("kanaele");
    kan.replaceChildren();
    const bevorzugt = new Set(e.profil.bevorzugte_kanaele);
    Object.entries(e.profil.kanaele).forEach(([id, wert]) =>
        kan.append(balken(KANAELE[id].name, wert, bevorzugt.has(id) ? "stark" : "")));

    const pole = $("pole");
    pole.replaceChildren();
    const z = e.profil.zugang;
    pole.append(
        polZeile(...POLE.beispiel, z.beispiel_zuerst),
        polZeile(...POLE.schrittweise, z.schritt_fuer_schritt),
        polZeile(...POLE.allein, z.allein),
    );

    const gew = $("gewohnheiten");
    gew.replaceChildren();
    Object.entries(e.profil.gewohnheiten).forEach(([id, wert]) =>
        gew.append(balken(GEWOHNHEITEN[id], wert, wert != null && wert < 55 ? "schwach" : "")));
    $("staerken").textContent = e.staerken.length ? "Das machst du schon gut: " + e.staerken.join(", ") + "." : "";

    const erk = $("erklaeren");
    erk.replaceChildren(...e.erklaer_hinweise.map((h) => el("li", "", h)));

    const tipps = $("tipps");
    tipps.replaceChildren(...e.klausur_tipps.map((t) => {
        const li = el("li");
        li.append(el("strong", "", t.titel), el("p", "", t.text));
        return li;
    }));
    zeige("ergebnis");
}

$("download").onclick = () => {
    const e = lade(SPEICHER_ERGEBNIS);
    const blob = new Blob([JSON.stringify(e, null, 2)], { type: "application/json" });
    const a = el("a");
    a.href = URL.createObjectURL(blob);
    a.download = "lerntyp.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("drucken").onclick = () => window.print();
$("nochmal").onclick = () => $("los").click();

for (const input of document.querySelectorAll("input.laden")) {
    input.onchange = async () => {
        const datei = input.files[0];
        input.value = "";
        if (!datei) return;
        try {
            const e = JSON.parse(await datei.text());
            if (e.format !== "lerntyp-test") throw new Error("falsches Format");
            speichere(SPEICHER_ERGEBNIS, e);
            if (e.antworten) { antworten = e.antworten; speichere(SPEICHER_ANTWORTEN, antworten); }
            ergebnisZeigen(e);
        } catch (err) {
            input.closest("label").classList.add("fehler");
            input.closest("label").title = "Das ist keine lerntyp.json (" + err.message + ")";
        }
    };
}

// ---------- Los ------------------------------------------------------------------------------
const gespeichert = lade(SPEICHER_ERGEBNIS);
if (gespeichert) ergebnisZeigen(gespeichert); else startSeite();
