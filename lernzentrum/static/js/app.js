// Lernzentrum – Router und Ansichten.
import { aufgabeKarte } from "./aufgabe.js";
import { berichtAbschnitt, berichtKnopf } from "./bericht.js";
import { blattTab, fehlerKnopf, fortschrittKarte } from "./blatt.js";
import { buehne, heutePlan, klausurSteht, klausurTab, kurzcheckKnopf, naechsterSchritt, punktetabelle, tagesplan } from "./klausur.js";
import { api, el, md, speicher, toast } from "./lib.js";
import { WERKZEUGE } from "./werkzeuge.js";

const main = document.getElementById("main");
let FAECHER = [];

// ---------------------------------------------------------------------------
// KI-Modell (Ollama)
// ---------------------------------------------------------------------------

const modellWahl = document.getElementById("ki-modell");
const kiDot = document.getElementById("ki-dot");
const modell = () => modellWahl.value;

async function modelleLaden() {
    try {
        const r = await api("/api/ki/modelle");
        const gemerkt = speicher.get("modell", r.standard || "");
        modellWahl.replaceChildren(el("option", { value: "" }, r.modelle.length ? "KI-Modell wählen …" : "Ollama nicht erreichbar"),
            ...r.modelle.map((m) => el("option", { value: m }, m)));
        if (gemerkt && !r.modelle.includes(gemerkt)) modellWahl.append(el("option", { value: gemerkt }, gemerkt + " (nicht gefunden)"));
        modellWahl.value = gemerkt || r.modelle.find((m) => /qwen|llama3\.[1-9]|mistral/i.test(m)) || r.modelle[0] || "";
        kiDot.className = "ki-dot " + (r.modelle.length ? "ok" : "off");
        kiDot.title = r.modelle.length ? `Ollama verbunden (${r.modelle.length} Modelle)` : `Ollama nicht erreichbar (${r.ollama})`;
    } catch {
        kiDot.className = "ki-dot off";
    }
}
modellWahl.addEventListener("change", () => speicher.set("modell", modellWahl.value));
modellWahl.addEventListener("focus", modelleLaden);

// ---------------------------------------------------------------------------
// Navigation
// ---------------------------------------------------------------------------

async function navLaden() {
    const r = await api("/api/faecher");
    FAECHER = r.faecher;
    const box = document.getElementById("nav-faecher");
    box.replaceChildren(...FAECHER.map((f) => el("a", { class: "nav-link", href: `#/fach/${f.id}`, "data-route": f.id, title: f.langname },
        f.name, f.karten_heute ? el("span", { class: "faellig", title: `${f.karten_heute} Karteikarten heute fällig` }, f.karten_heute) : "")));
    return r;
}

function aktiv(route) {
    document.querySelectorAll(".nav-link").forEach((a) => a.classList.toggle("active", a.dataset.route === route));
}

const fachInfo = (id) => FAECHER.find((f) => f.id === id);

async function router() {
    const teile = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
    main.replaceChildren(el("div", { class: "muted", style: { paddingTop: "40px" } }, "Lade …"));
    try {
        if (teile[0] === "fach" && teile[1]) {
            aktiv(teile[1]);
            await fachSeite(teile[1], teile[2], teile.slice(3));
        } else {
            aktiv("dashboard");
            await dashboard();
        }
    } catch (e) {
        main.replaceChildren(el("div", { class: "rueckmeldung bad", style: { marginTop: "40px" } }, "Fehler: " + e.message));
    }
    main.focus({ preventScroll: true });
}
window.addEventListener("hashchange", router);

// ---------------------------------------------------------------------------
// Übersicht: zuerst die nächste Klausur, dann alle Fächer
// ---------------------------------------------------------------------------

async function dashboard() {
    const r = await navLaden();
    const g = r.gesamt;
    const quote = g.versuche ? Math.round((100 * g.richtig) / g.versuche) : 0;
    const klausuren = FAECHER.filter((f) => klausurSteht(f.klausur)).sort((a, b) => a.klausur.datum.localeCompare(b.klausur.datum));
    const kartenHeute = FAECHER.reduce((s, f) => s + f.karten_heute, 0);
    main.replaceChildren(
        ...(klausuren.length ? klausuren.flatMap((f) => [
            buehne(f, [
                el("a", { class: "btn primary gross", href: naechsterSchritt(f, f.statistik)?.link || `#/fach/${f.id}/klausur`,
                    title: naechsterSchritt(f, f.statistik)?.text || "" }, "Weiterlernen"),
                el("a", { class: "btn gross", href: `#/fach/${f.id}/klausur/start` }, "Probeklausur schreiben"),
                kurzcheckKnopf(f),
                (f.statistik.fehler || {}).faellig ? el("a", { class: "btn gross", href: `#/fach/${f.id}/ueben/fehler` }, `Fehler wiederholen (${f.statistik.fehler.faellig})`) : "",
                berichtKnopf(f.id, "Ergebnisse für Claude kopieren", "btn gross"),
            ]),
            heutePlan(f, f.statistik),
            el("section", { class: "abschnitt" },
                el("div", { class: "rand" }, "Die Klausuraufgaben", el("small", {}, "Klick auf eine Aufgabe, um genau diesen Typ zu üben")),
                punktetabelle(f, f.statistik)),
        ]) : [el("h1", { style: { margin: "48px 0 40px" } }, "Übersicht")]),
        el("section", { class: "abschnitt" },
            el("div", { class: "rand" }, "Fächer"),
            el("div", { class: "liste faecher" }, FAECHER.map((f) => {
                const st = f.statistik;
                const q = st.versuche ? Math.round((100 * st.richtig) / st.versuche) : 0;
                const stand = [st.versuche ? `${st.versuche} Aufgaben geübt, ${q} % richtig` : "noch nichts geübt",
                    f.karten_heute ? `${f.karten_heute} Karten fällig` : "", (st.fehler || {}).faellig ? `${st.fehler.faellig} Fehler zum Wiederholen` : ""].filter(Boolean).join(", ");
                return el("a", { class: "zeile fach-zeile", href: `#/fach/${f.id}` },
                    el("span", { class: "zeile-titel" }, f.name),
                    el("span", { class: "zeile-text" }, f.langname !== f.name ? f.langname : f.beschreibung || "",
                        st.schwach.length ? el("span", { style: { display: "block" } }, "Üben lohnt sich: " + st.schwach.join(", ")) : ""),
                    el("span", { class: "progress" }, el("i", { style: { width: q + "%" } })),
                    el("span", { class: "zeile-meta" }, stand));
            }))),
        el("section", { class: "abschnitt" },
            el("div", { class: "rand" }, "Heute"),
            el("p", { class: "vorspann", style: { marginBottom: "18px" } }, `${g.heute} ${g.heute === 1 ? "Aufgabe" : "Aufgaben"} gerechnet, ${kartenHeute} Karteikarten fällig. `,
                g.versuche ? `Insgesamt ${g.versuche} Aufgaben, ${quote} % davon richtig` : "Noch keine Aufgabe gerechnet",
                r.serie > 1 ? ` – ${r.serie} Tage in Folge gelernt.` : "."),
            el("div", { class: "row" }, el("a", { class: "btn", href: "#/fach/mix/ueben" }, "Aus allen Fächern gemischt üben"))),
    );
}

// ---------------------------------------------------------------------------
// Fach-Seite
// ---------------------------------------------------------------------------

// Drei Gruppen: arbeiten – wiederholen – nachschlagen
const TABS = [["klausur", "Klausur"], ["ueben", "Üben"], ["sheets", "Übungsblätter"], null,
    ["karten", "Karteikarten"], ["quiz", "Quiz"], null,
    ["werkzeuge", "Werkzeuge"], ["material", "Unterlagen"], ["tutor", "KI-Tutor"]];

const RAND = {
    sheets: ["Übungsblätter", "Lösung erst nach einem eigenen Versuch"], karten: ["Karteikarten", "Wiederholen im Abstand"],
    quiz: ["Quiz", "zehn Fragen mit Erklärung"], werkzeuge: ["Werkzeuge", "ausprobieren und nachrechnen"],
    material: ["Unterlagen", "Angaben, Lösungen, Skript"],
};

async function fachSeite(id, tab, rest) {
    if (!FAECHER.length) await navLaden();
    if (id === "mix") return mixSeite();
    const d = await api(`/api/fach/${id}`);
    const f = d.fach;
    tab ||= klausurSteht(f.klausur) ? "klausur" : "ueben";
    if (tab === "pdf") tab = "material"; // alter Link: „Angaben“ gehört jetzt zu den Unterlagen
    const tabs = TABS.filter((t) => !t || ((t[0] !== "werkzeuge" || (f.werkzeuge || []).length) && (t[0] !== "klausur" || f.klausur)));
    main.replaceChildren(
        el("h1", { class: "nur-vorlesen" }, f.name),
        el("nav", { class: "tabs", "aria-label": f.name }, tabs.map((t) => (t ? el("a", { class: "tab" + (t[0] === tab ? " active" : ""), href: `#/fach/${id}/${t[0]}` }, t[1]) : el("span", { class: "tab-luecke" })))),
    );
    const inhalt = el("div");
    // Der Rand nennt, wo man ist – Klausur-Übersicht und Themenliste beschriften ihre Abschnitte selbst
    const rand = !rest.length && RAND[tab];
    main.append(rand ? el("section", { class: "abschnitt" }, el("div", { class: "rand" }, rand[0], rand[1] ? el("small", {}, rand[1]) : ""), inhalt) : inhalt);
    const ansicht = { klausur: (b, dd, r) => klausurTab(b, dd, r, { modell, router }), ueben: uebenTab, sheets: sheetsTab, karten: kartenTab, quiz: quizTab, werkzeuge: werkzeugeTab, material: unterlagenTab, tutor: tutorTab }[tab] || uebenTab;
    await ansicht(inhalt, d, rest);
}

// ---------- Üben (Generatoren) ----------

function uebenTab(box, d, rest) {
    const id = d.fach.id;
    if (rest[0] === "fehler") return fehlerRunde(box, d);
    if (rest[0]) return trainieren(box, id, rest[0].split(",").filter(Boolean), false, !!tagesplan(d.fach));
    const klausurAktiv = klausurSteht(d.fach.klausur);
    const modus = speicher.get("ueben.modus", "alle");
    const G = d.generatoren.filter((g) => modus === "alle" || g.modus === modus);
    const zahl = (m) => d.generatoren.filter((g) => g.modus === m).length;
    const wahl = el("div", { class: "segment" }, [["alle", `Alle (${d.generatoren.length})`], ["pc", `Am Bildschirm (${zahl("pc")})`], ["blatt", `Mit Stift und Blatt (${zahl("blatt")})`]].map(([m, text]) =>
        el("button", { class: "btn" + (m === modus ? " primary" : ""), onclick: () => { speicher.set("ueben.modus", m); box.replaceChildren(); uebenTab(box, d, rest); } }, text)));
    const themen = {};
    G.forEach((g) => (themen[g.thema] ||= []).push(g));
    const st = d.statistik.themen;
    const klThemen = klausurAktiv ? d.fach.klausur.themen || [] : [];
    const reihenfolge = (t) => (klThemen.includes(t) ? klThemen.indexOf(t) : 100 + (d.fach.themen || []).indexOf(t));
    const sortiert = Object.entries(themen).sort(([a], [b]) => reihenfolge(a) - reihenfolge(b));
    const STUFE = ["", "leicht", "mittel", "schwer"];
    const themaBox = ([thema, gens]) => {
        const t = st[thema];
        return el("section", { class: "abschnitt" },
            el("div", { class: "rand" }, thema, el("small", {}, t ? `${t.quote} % der letzten ${t.letzte.length}` : "noch nicht geübt"),
                gens.length > 1 ? el("small", {}, el("a", { href: `#/fach/${id}/ueben/${gens.map((g) => g.id).join(",")}` }, "alle gemischt")) : ""),
            el("div", { class: "liste" }, gens.map((g) => el("a", { class: "zeile", href: `#/fach/${id}/ueben/${g.id}` },
                el("span", { class: "zeile-titel" }, g.titel), el("span", { class: "zeile-text" }, g.beschreibung),
                el("span", { class: "zeile-meta", title: g.modus === "pc" ? "Per Klick oder Zifferntaste lösbar – kein Blatt nötig" : "Am besten mit Stift und Blatt rechnen" },
                    `${STUFE[g.stufe] || ""}, ${g.modus === "pc" ? "Bildschirm" : "Blatt"}`)))));
    };
    const klausurGens = G.filter((g) => klThemen.includes(g.thema)).map((g) => g.id);
    box.append(
        el("section", { class: "abschnitt" },
            el("div", { class: "rand" }, "Gemischt"),
            el("div", { class: "row" },
                klausurGens.length ? el("button", { class: "btn primary", onclick: () => trainieren(box, id, klausurGens, true) }, "Klausurstoff gemischt") : "",
                el("button", { class: "btn" + (klausurGens.length ? "" : " primary"), onclick: () => trainieren(box, id, G.map((g) => g.id), true) }, "Alle Themen gemischt"),
                fehlerKnopf(d)),
            el("p", { class: "muted klein spalte", style: { marginTop: "10px" } }, "Immer neue Aufgaben mit Lösungsweg. Was noch wackelt, kommt öfter dran."),
            el("div", { class: "row", style: { marginTop: "22px" } }, wahl)),
        !klausurAktiv && d.statistik.versuche ? el("section", { class: "abschnitt" }, el("div", { class: "rand" }, "Stand je Thema"), fortschrittKarte(d)) : "",
        !klausurAktiv && d.statistik.versuche ? berichtAbschnitt(id) : "",
        ...sortiert.filter(([t]) => !klThemen.length || klThemen.includes(t)).map(themaBox),
        klThemen.length ? el("details", { class: "weitere-themen" }, el("summary", {}, "Weitere Themen, die nicht in der Klausur vorkommen"),
            sortiert.filter(([t]) => !klThemen.includes(t)).map(themaBox)) : "",
    );
}

async function fehlerRunde(box, d) {
    const id = d.fach.id;
    const r = await api(`/api/fehler?fach=${id}`);
    const liste = r.aufgaben;
    const kopf = el("span", { class: "pill zaehler" });
    const bereich = el("div");
    box.replaceChildren(el("div", { class: "row runden-leiste" }, el("a", { href: `#/fach/${id}/ueben` }, "← Themen"), el("b", {}, "Fehler wiederholen"), kopf,
        el("span", {}, "Falsches kommt nach 10 Minuten wieder, dann am nächsten Tag. Zweimal richtig, dann ist es erledigt.")), bereich);
    let i = 0, ok = 0;
    const zeige = async () => {
        if (i >= liste.length) {
            const spaeter = r.gesamt - ok;
            bereich.replaceChildren(el("div", { class: "leer" }, el("h3", {}, liste.length ? `Runde fertig: ${ok} von ${liste.length} richtig` : "Gerade ist nichts fällig"),
                el("div", { class: "muted" }, spaeter > 0 ? `${spaeter} Aufgabe(n) warten noch auf ihre nächste Wiederholung (später heute oder morgen).` : "Dein Fehler-Stapel ist leer."),
                el("a", { class: "btn primary", style: { marginTop: "12px" }, href: `#/fach/${id}/ueben` }, "Weiter üben")));
            kopf.textContent = "";
            return;
        }
        const f = liste[i];
        kopf.textContent = `${i + 1} von ${liste.length}`;
        let a, quelle = "generator";
        if (f.seed == null) {
            a = d.sheets.flatMap((s) => s.aufgaben).find((x) => x.id === f.aufgabe);
            quelle = "sheet";
        } else a = await api(`/api/aufgabe/${f.aufgabe}?seed=${f.seed}`).catch(() => null);
        i++;
        if (!a) return zeige();
        let gezaehlt = false;
        bereich.replaceChildren(aufgabeKarte(a, { fach: id, quelle, modell, onNaechste: zeige, onErgebnis: (richtig) => { if (!gezaehlt && richtig) ok++; gezaehlt = true; } }));
        window.scrollTo({ top: 0, behavior: "smooth" });
    };
    await zeige();
}

const RUNDE = 10;

async function trainieren(box, fachId, gens, gewichtet = false, mitPlan = false) {
    let richtig = 0, gesamt = 0, rundeRichtig = 0, rundeFalsch = 0;
    const zaehler = el("span", { class: "zaehler" }, "");
    const spur = el("span", { class: "spur", title: "Strichliste dieser Runde (10 Aufgaben)" });
    const bereich = el("div");
    box.replaceChildren(el("div", { class: "row runden-leiste" },
        el("a", { href: `#/fach/${fachId}/ueben` }, "← Themen"), mitPlan ? el("a", { href: "#/" }, "Tagesplan") : "", spur, zaehler,
        gens.length > 1 ? el("span", {}, `${gens.length} Aufgabentypen gemischt`) : "",
        el("span", { style: { flex: 1 } }), el("button", { class: "btn ghost sm", type: "button", onclick: tastenHilfe }, "Tastenkürzel")), bereich);
    const rundenEnde = () => {
        const n = spur.children.length;
        const gut = rundeRichtig >= Math.ceil(n * 0.7);
        const kopie = spur.cloneNode(true);
        bereich.replaceChildren(el("div", { class: "runde-ende" },
            el("h2", { style: { margin: 0 } }, gut ? "Runde geschafft" : "Runde vorbei – dranbleiben"),
            el("div", { class: "note" + (gut ? " gut" : "") }, `${rundeRichtig}/${n}`), kopie,
            el("p", { style: { margin: 0 } }, rundeFalsch ? `${rundeFalsch} ${rundeFalsch === 1 ? "Aufgabe kommt" : "Aufgaben kommen"} in 10 Minuten zur Wiederholung – und morgen noch einmal.`
                : "Keine Fehler. Nimm dir ein schwereres Thema oder eine Probeklausur vor."),
            el("div", { class: "row" },
                el("button", { class: "btn primary", type: "button", onclick: () => { spur.replaceChildren(); rundeRichtig = rundeFalsch = 0; naechste(); } }, "Nächste Runde"),
                rundeFalsch ? el("a", { class: "btn", href: `#/fach/${fachId}/ueben/fehler` }, "Fehler wiederholen") : "",
                el("a", { class: "btn ghost", href: `#/fach/${fachId}/ueben` }, "Thema wechseln"))));
        bereich.querySelector(".btn.primary").focus();
    };
    const naechste = async () => {
        if (spur.children.length >= RUNDE) return rundenEnde();
        let gen = gens[Math.floor(Math.random() * gens.length)];
        if (gewichtet) {
            const r = await api(`/api/mix?fach=${fachId}&anzahl=1&generatoren=${encodeURIComponent(gens.join(","))}`);
            gen = r.aufgaben[0]?.generator || gen;
        }
        const a = await api(`/api/aufgabe/${gen}`);
        bereich.replaceChildren(aufgabeKarte(a, {
            fach: fachId, quelle: "generator", modell, onNaechste: naechste,
            onErgebnis: (ok, aufgegeben) => {
                if (aufgegeben && a._gezaehlt) return;
                if (!a._gezaehlt) {
                    gesamt++;
                    if (ok) richtig++, rundeRichtig++;
                    else rundeFalsch++;
                    a._gezaehlt = true;
                    spur.append(el("i", { class: "spur-punkt " + (ok ? "ok" : aufgegeben ? "gesehen" : "bad"), title: ok ? "richtig" : aufgegeben ? "Lösung angesehen" : "falsch" }));
                    zaehler.classList.remove("puls");
                    void zaehler.offsetWidth;
                    zaehler.classList.add("puls");
                }
                zaehler.textContent = `${richtig} von ${gesamt} richtig`;
            },
        }));
        window.scrollTo({ top: 0, behavior: "smooth" });
    };
    await naechste();
}

async function mixSeite() {
    aktiv("dashboard");
    const zaehler = el("span", { class: "zaehler" }, "");
    const fachName = el("b");
    const bereich = el("div");
    main.replaceChildren(el("div", { style: { height: "40px" } }),
        el("div", { class: "row runden-leiste" }, el("a", { href: "#/" }, "← Übersicht"), fachName, zaehler, el("span", {}, "Aus allen Fächern – was noch wackelt, kommt öfter dran.")), bereich);
    let richtig = 0, gesamt = 0;
    const naechste = async () => {
        const r = await api("/api/mix?anzahl=1");
        const a = await api(`/api/aufgabe/${r.aufgaben[0].generator}`);
        fachName.textContent = fachInfo(a.fach)?.name || a.fach;
        bereich.replaceChildren(aufgabeKarte(a, { fach: a.fach, quelle: "generator", modell, onNaechste: naechste,
            onErgebnis: (ok) => { if (!a._gezaehlt) { gesamt++; if (ok) richtig++; a._gezaehlt = true; } zaehler.textContent = `${richtig} von ${gesamt} richtig`; } }));
    };
    await naechste();
}

// ---------- Sheets ----------

function sheetsTab(box, d, rest) {
    return blattTab(box, d, rest, { modell, extra: () => kiAufgabeKarte(d.fach.id) });
}

// ---------- Unterlagen: PDFs ansehen (Angaben, Lösungen, Skript), darunter hochladen und durchsuchen ----------
function unterlagenTab(box, d, rest) {
    const ablage = el("div");
    materialTab(ablage, d);
    const pdfs0 = d.material.filter((m) => m.typ === "pdf");
    if (!pdfs0.length) return box.append(el("div", { class: "leer", style: { marginBottom: "30px" } }, "Noch keine PDFs. Lade Übungsblätter und Skript hier hoch."), ablage);
    pdfAnsicht(box, d, rest);
    box.append(el("details", { class: "ablage" }, el("summary", {}, "Dateien hochladen und im Text suchen"), ablage));
}

function pdfAnsicht(box, d, rest) {
    const id = d.fach.id;
    const pdfs = d.material.filter((m) => m.typ === "pdf");
    const istLsg = (m) => /l(ö|oe|o)sung/i.test(m.name);
    const num = (m) => +(m.name.match(/(\d+)/g) || [0]).find((x) => x.length < 3) || 0;
    const gruppen = [["Übungsblätter", pdfs.filter((m) => m.kategorie === "sheets" && !istLsg(m)).sort((a, b) => num(a) - num(b))],
        ["Lösungen", pdfs.filter((m) => istLsg(m)).sort((a, b) => num(a) - num(b))],
        ["Skript und Notizen", pdfs.filter((m) => m.kategorie !== "sheets" && !istLsg(m))]];
    const gewaehlt = decodeURIComponent(rest.join("/") || speicher.get(`pdf.${id}`, ""));
    const aktuell = pdfs.find((m) => m.pfad === gewaehlt) || gruppen[0][1].at(-1) || pdfs[0];
    speicher.set(`pdf.${id}`, aktuell.pfad);
    const url = `/api/material/${id}/datei/${aktuell.pfad.split("/").map(encodeURIComponent).join("/")}`;
    const schoen = (m) => m.name.replace(/\.pdf$/i, "").replace(/_/g, " ");
    const blatt = d.sheets.find((s) => s.quelle && s.quelle.endsWith(aktuell.pfad));
    const notiz = el("textarea", { class: "feld", rows: 5, placeholder: "Ergebnisse und Notizen zu diesem Blatt (bleiben in diesem Browser gespeichert) …", style: { width: "100%", marginTop: "10px" } });
    notiz.value = speicher.get(`pdf.notiz.${id}.${aktuell.pfad}`, "");
    notiz.addEventListener("input", () => speicher.set(`pdf.notiz.${id}.${aktuell.pfad}`, notiz.value));
    box.append(el("div", { class: "pdf-ansicht" },
        el("div", { class: "pdf-liste" }, gruppen.filter(([, l]) => l.length).map(([titel, l]) => el("div", {}, el("div", { class: "bloecke-titel" }, titel),
            l.map((m) => el("a", { class: "nav-pdf" + (m === aktuell ? " active" : ""), href: `#/fach/${id}/material/${m.pfad.split("/").map(encodeURIComponent).join("/")}` }, schoen(m)))))),
        el("div", {},
            el("div", { class: "row", style: { marginBottom: "12px" } }, el("h2", { style: { margin: 0 } }, schoen(aktuell)), el("span", { style: { flex: 1 } }),
                blatt ? el("a", { class: "btn primary sm", href: `#/fach/${id}/sheets/${blatt.aufgaben[0].id}` }, "Aufgaben mit Tipps und Check") : "",
                el("a", { class: "btn sm", href: url, target: "_blank" }, "In neuem Fenster")),
            el("iframe", { class: "pdf-rahmen", src: url + "#view=FitH", title: aktuell.name }), notiz)));
}

function kiAufgabeKarte(id) {
    const wunsch = el("input", { class: "feld", placeholder: "z. B. „Aufgabe zur LU-Zerlegung wie auf Blatt 3“", style: { flex: 1 } });
    const ausgabe = el("div");
    async function entwerfen() {
        if (!modell()) return toast("Wähle oben rechts ein KI-Modell.");
        ausgabe.replaceChildren(el("div", { class: "rueckmeldung info" }, "Die KI sucht im Material, rechnet nach und entwirft eine Aufgabe. Das kann dauern."));
        try {
            const r = await api("/api/ki/aufgabe", { fach: id, wunsch: wunsch.value, modell: modell() });
            const vorschau = aufgabeKarte({ ...r.aufgabe, id: "vorschau" }, { fach: id, quelle: "vorschau", modell });
            ausgabe.replaceChildren(el("div", { class: "muted" }, `Werkzeuge benutzt: ${r.aufgabe.werkzeuge?.join(", ") || "keine"}`), vorschau,
                el("div", { class: "row", style: { marginTop: "10px" } }, el("button", { class: "btn primary", onclick: async () => {
                    await api("/api/ki/aufgabe", { fach: id, speichern: true, aufgabe: r.aufgabe });
                    toast("Gespeichert unter „Von der lokalen KI erstellt“");
                    router();
                } }, "Als Aufgabe speichern"), el("button", { class: "btn", onclick: entwerfen }, "Neu versuchen")));
        } catch (e) {
            ausgabe.replaceChildren(el("div", { class: "rueckmeldung bad" }, e.message));
        }
    }
    return el("div", { class: "card" }, el("h3", {}, "Neue Aufgabe von der lokalen KI"),
        el("div", { class: "muted", style: { marginBottom: "10px" } }, "Die KI durchsucht dein hochgeladenes Material und rechnet mit exakten Werkzeugen nach."),
        el("div", { class: "row" }, wunsch, el("button", { class: "btn", onclick: entwerfen }, "Entwerfen")), ausgabe);
}

// ---------- Karteikarten ----------

async function kartenTab(box, d) {
    const id = d.fach.id;
    const r = await api(`/api/karten/${id}`);
    let stapel = r.heute;
    let i = 0;
    const zaehler = el("span", { class: "pill" });
    const buehne = el("div");
    box.append(el("div", { class: "row runden-leiste karten-leiste" }, zaehler,
        el("span", {}, "Leertaste dreht um, 1 bis 4 bewertet"), el("span", { style: { flex: 1 } }),
        el("button", { class: "btn sm", onclick: () => { stapel = [...r.alle].sort(() => Math.random() - 0.5); i = 0; zeige(); } }, "Alle Karten durchgehen")), buehne);

    function zeige() {
        zaehler.textContent = `Karte ${Math.min(i + 1, stapel.length)} von ${stapel.length}`;
        if (i >= stapel.length) {
            buehne.replaceChildren(el("div", { class: "leer" }, stapel.length ? "Für heute geschafft. Morgen kommen die nächsten Karten." : "Heute ist keine Karte fällig.",
                r.neu_gesamt ? el("div", { class: "muted" }, `${r.neu_gesamt} neue Karten warten noch – pro Tag kommen einige dazu.`) : ""));
            return;
        }
        const k = stapel[i];
        const karte = el("div", { class: "karte" },
            el("div", { class: "seite" }, el("div", { class: "thema" }, (k.neu ? "Neu: " : "") + k.thema), md(k.vorne), el("div", { class: "muted", style: { fontSize: "13px" } }, "Klicken oder Leertaste zum Umdrehen")),
            el("div", { class: "seite hinten" }, el("div", { class: "thema" }, k.thema), md(k.hinten)));
        karte.addEventListener("click", () => karte.classList.toggle("umgedreht"));
        const bewerte = async (note) => {
            await api(`/api/karten/${id}/bewerten`, { karte: k.id, note });
            if (note === 0) stapel.push(k);
            i++;
            zeige();
        };
        const knopf = (note, label, sub, cls) => el("button", { class: `btn ${cls}`, onclick: () => bewerte(note) }, label, el("small", {}, sub));
        buehne.replaceChildren(el("div", { class: "karte-wrap" }, karte),
            el("div", { class: "bewerten" }, knopf(0, "1 Nochmal", "gleich wieder", "bad"), knopf(1, "2 Schwer", "bald wieder", ""), knopf(2, "3 Gut", "in ein paar Tagen", ""), knopf(3, "4 Leicht", "viel später", "ok")));
        buehne._bewerte = bewerte;
        buehne._karte = karte;
    }
    const tasten = (e) => {
        if (!document.body.contains(buehne)) return document.removeEventListener("keydown", tasten);
        if (e.target.matches("input, textarea, select")) return;
        if (e.code === "Space") { e.preventDefault(); buehne._karte?.classList.toggle("umgedreht"); }
        if (["1", "2", "3", "4"].includes(e.key) && buehne._bewerte) buehne._bewerte(+e.key - 1);
    };
    document.addEventListener("keydown", tasten);
    zeige();
}

// ---------- Quiz ----------

async function quizTab(box, d) {
    const r = await api(`/api/quiz/${d.fach.id}?anzahl=10`);
    let i = 0, punkte = 0;
    const buehne = el("div");
    box.append(buehne);
    function zeige() {
        if (i >= r.fragen.length) {
            buehne.replaceChildren(el("div", { class: "runde-ende" }, el("h2", { style: { margin: 0 } }, `${punkte} von ${r.fragen.length} richtig`),
                el("div", { class: "progress", style: { maxWidth: "400px" } }, el("i", { style: { width: `${(100 * punkte) / (r.fragen.length || 1)}%` } })),
                el("div", {}, el("button", { class: "btn primary", onclick: () => quizTab(box.replaceChildren() || box, d) }, "Neues Quiz"))));
            return;
        }
        const q = r.fragen[i];
        const optionen = el("div", { class: "auswahl" });
        let beantwortet = false;
        q.optionen.forEach((o, j) => {
            const b = el("button", { class: "option" });
            b.append(md(o, "span"));
            b.addEventListener("click", async () => {
                if (beantwortet) return;
                beantwortet = true;
                const ok = q.richtig.includes(j);
                if (ok) punkte++;
                optionen.querySelectorAll(".option").forEach((x, k) => x.classList.add(q.richtig.includes(k) ? "richtig" : k === j ? "falsch" : "x"));
                api("/api/selbst", { fach: d.fach.id, aufgabe: q.id, thema: q.thema, richtig: ok, antwort: j, quelle: "quiz" }).catch(() => {});
                buehne.append(el("div", { class: `rueckmeldung ${ok ? "ok" : "bad"}`, style: { marginTop: "12px" } }, md((ok ? "Richtig. " : "Leider nicht. ") + (q.erklaerung || ""), "span")),
                    el("button", { class: "btn primary", style: { marginTop: "12px" }, onclick: () => { i++; zeige(); } }, "Weiter"));
            });
            optionen.append(b);
        });
        buehne.replaceChildren(el("div", { class: "card aufgabe" }, el("div", { class: "kopf" }, el("span", { class: "pill" }, `Frage ${i + 1} von ${r.fragen.length}`), el("span", { class: "pill" }, q.thema)),
            md(q.frage, "div", "frage"), el("div", { style: { marginTop: "14px" } }, optionen)));
    }
    zeige();
}

// ---------- Werkzeuge ----------

function werkzeugeTab(box, d, rest) {
    const liste = d.fach.werkzeuge || [];
    const aktuell = rest[0] && liste.includes(rest[0]) ? rest[0] : liste[0];
    box.append(el("div", { class: "segment", style: { marginBottom: "34px" } }, liste.map((w) =>
        el("a", { class: "btn" + (w === aktuell ? " primary" : ""), href: `#/fach/${d.fach.id}/werkzeuge/${w}` }, WERKZEUGE[w]?.titel || w))));
    const param = rest[0] === aktuell && rest[1] ? decodeURIComponent(rest.slice(1).join("/")) : "";
    if (aktuell && WERKZEUGE[aktuell]) box.append(WERKZEUGE[aktuell].baue(param));
}

// ---------- Material ----------

async function materialTab(box, d) {
    const id = d.fach.id;
    const kategorie = el("select", { class: "feld", style: { width: "auto" } }, el("option", { value: "skript" }, "Skript"), el("option", { value: "sheets" }, "Übungsblatt"), el("option", { value: "notizen" }, "Notizen"));
    const datei = el("input", { type: "file", multiple: true, hidden: true, accept: ".pdf,.txt,.md,.tex,.c,.h,.py,.png,.jpg,.jpeg" });
    const drop = el("div", { class: "drop" }, "PDFs hierher ziehen oder ", el("button", { class: "btn sm", onclick: () => datei.click() }, "Dateien wählen"));
    const liste = el("div", { class: "werkzeug" });
    const suche = el("input", { class: "feld", placeholder: "Im Material suchen, z. B. „Pivotsuche“ oder „Pumping“", style: { flex: 1 } });
    const treffer = el("div", { class: "werkzeug" });

    async function hochladen(files) {
        if (!files.length) return;
        const fd = new FormData();
        fd.append("kategorie", kategorie.value);
        [...files].forEach((f) => fd.append("dateien", f));
        try {
            toast("Lade hoch und lese Text …");
            const r = await api(`/api/material/${id}/hochladen`, fd);
            toast(`${r.gespeichert.length} Datei(en) gespeichert`);
            laden();
        } catch (e) {
            toast(e.message);
        }
    }
    datei.addEventListener("change", () => hochladen(datei.files));
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); hochladen(e.dataTransfer.files); });

    async function laden() {
        const r = await api(`/api/material/${id}`);
        liste.replaceChildren(...(r.dateien.length ? r.dateien.map((f) => el("div", { class: "datei" },
            el("a", { href: `/api/material/${id}/datei/${encodeURIComponent(f.kategorie)}/${encodeURIComponent(f.name)}`, target: "_blank" }, f.name),
            el("span", { class: "pill" }, f.kategorie), el("span", { class: "muted", style: { marginLeft: "auto", fontSize: "13px" } }, `${Math.round(f.groesse / 1024)} KB`)))
            : [el("div", { class: "leer" }, "Noch kein Material. Tipp: Lade Skripte am besten über GitHub in ", el("code", {}, `lernzentrum/faecher/${id}/material/`), " hoch – dann haben Claude und die App sie in jeder Session.")]));
    }
    let timer;
    suche.addEventListener("input", () => {
        clearTimeout(timer);
        timer = setTimeout(async () => {
            if (!suche.value.trim()) return treffer.replaceChildren();
            const r = await api(`/api/material/${id}?suche=${encodeURIComponent(suche.value)}`);
            const woerter = suche.value.toLowerCase().split(/\s+/).filter((w) => w.length > 2);
            treffer.replaceChildren(...(r.treffer.length ? r.treffer.map((t) => {
                let html = t.text.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
                for (const w of woerter) html = html.replace(new RegExp(`(${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi"), "<mark>$1</mark>");
                return el("div", { class: "treffer" }, el("div", { class: "muted", style: { fontSize: "12px", marginBottom: "4px" } },
                    el("a", { href: `/api/material/${id}/datei/${t.datei}#page=${t.seite}`, target: "_blank" }, `${t.datei}, Seite ${t.seite}`)), el("div", { html }));
            }) : [el("div", { class: "muted" }, "Keine Treffer.")]));
        }, 300);
    });

    box.append(el("div", { class: "row", style: { marginBottom: "10px" } }, "Ablegen als:", kategorie), drop, datei,
        el("h3", {}, "Dateien"), liste, el("h3", {}, "Suchen"), el("div", { class: "row" }, suche), treffer);
    laden();
}

// ---------- KI-Tutor ----------

function tutorTab(box, d) {
    const id = d.fach.id;
    const verlauf = speicher.get(`chat.${id}`, []);
    const chat = el("div", { class: "chat" });
    const eingabe = el("textarea", { class: "feld", "aria-label": "Frage an den Tutor", placeholder: "Frag etwas, z. B. „Gib mir eine Aufgabe zur LU-Zerlegung“ oder „Erklär mir das Pumping-Lemma an einem Beispiel“" });
    const senden = el("button", { class: "btn primary" }, "Senden");

    function zeigeNachricht(m) {
        const box2 = el("div", { class: `msg ${m.role === "user" ? "user" : "bot"}${m.fehler ? " fehler" : ""}` });
        if (m.werkzeuge?.length) {
            box2.append(el("div", { class: "werkzeug-spur" }, m.werkzeuge.map((w) => el("details", {}, el("summary", {}, `${w.name}(${Object.values(w.argumente || {}).join(", ").slice(0, 60)})`),
                el("pre", {}, JSON.stringify(w.ergebnis, null, 2).slice(0, 2500))))));
        }
        box2.append(m.role === "user" ? el("div", {}, m.content) : md(m.content));
        chat.append(box2);
    }
    verlauf.forEach(zeigeNachricht);
    if (!verlauf.length) {
        chat.append(el("div", { class: "msg bot" }, md(`Tutor für **${d.fach.name}**: sucht im Skript, rechnet exakt, führt C aus und gibt dir passende Übungsaufgaben. Womit willst du anfangen?`)));
    }

    async function schicken() {
        const text = eingabe.value.trim();
        if (!text) return;
        if (!modell()) return toast("Wähle oben rechts ein KI-Modell (Ollama).");
        const msg = { role: "user", content: text };
        verlauf.push(msg);
        zeigeNachricht(msg);
        eingabe.value = "";
        const warte = el("div", { class: "msg bot muted" }, "Denkt nach und benutzt vielleicht Werkzeuge …");
        chat.append(warte);
        senden.disabled = true;
        try {
            const r = await api("/api/ki/chat", { fach: id, verlauf, modell: modell() });
            warte.remove();
            const antwort = { role: "assistant", content: r.antwort, werkzeuge: r.werkzeuge };
            verlauf.push(antwort);
            zeigeNachricht(antwort);
            speicher.set(`chat.${id}`, verlauf.slice(-30).map(({ role, content }) => ({ role, content })));
        } catch (e) {
            warte.remove();
            zeigeNachricht({ role: "assistant", content: e.message, fehler: true });
        } finally {
            senden.disabled = false;
        }
    }
    senden.addEventListener("click", schicken);
    eingabe.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); schicken(); } });
    box.append(chat, el("div", { class: "chat-eingabe" }, el("div", { style: { flex: 1 } }, eingabe), senden,
        el("button", { class: "btn ghost", onclick: () => { speicher.set(`chat.${id}`, []); tutorTab(box.replaceChildren() || box, d); } }, "Neuer Chat")));
}

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------

modelleLaden();
navLaden().then(router).catch((e) => main.replaceChildren(el("div", { class: "rueckmeldung bad" }, "Server nicht erreichbar: " + e.message)));

// Tastatur für Klick-Aufgaben: 1–9 wählt eine Option, Enter prüft bzw. geht zur nächsten Aufgabe.
function tastenHilfe() {
    const zeilen = [["1 – 9", "Antwort ankreuzen (bzw. wieder abwählen)"], ["Enter", "Prüfen – nach einer richtigen Antwort: nächste Aufgabe"], ["T", "Nächster Tipp"],
        ["L", "Lösung anzeigen (bei Übungsblättern erst nach einem eigenen Versuch)"], ["?", "Diese Übersicht"], ["Esc", "Schließen"]];
    const d = el("dialog", { class: "tasten" }, el("h3", {}, "Tastenkürzel"),
        el("table", {}, zeilen.map(([k, t]) => el("tr", {}, el("td", {}, k.split(" – ").map((x, i) => [i ? " – " : "", el("kbd", {}, x)])), el("td", {}, t)))),
        el("form", { method: "dialog", style: { marginTop: "14px", textAlign: "right" } }, el("button", { class: "btn" }, "Schließen")));
    d.addEventListener("close", () => d.remove());
    document.body.append(d);
    d.showModal();
}

document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.target.closest?.(".CodeMirror")) return;
    if (e.key === "?" && !document.querySelector("dialog.tasten")) { e.preventDefault(); return tastenHilfe(); }
    if (!/\/(ueben|sheets)\//.test(location.hash) && !location.hash.includes("/mix")) return;
    const knopf = (test) => [...main.querySelectorAll("button.btn")].find((b) => !b.hidden && !b.disabled && test(b.textContent.trim()));
    if (e.key === "t" || e.key === "T") { const b = knopf((x) => /^(Tipp|Noch ein Tipp)/.test(x)); if (b) { e.preventDefault(); b.click(); } return; }
    if (e.key === "l" || e.key === "L") { const b = knopf((x) => /Lösung/.test(x) && !/zeigen$/.test(x.split(" ")[0])); if (b) { e.preventDefault(); b.click(); } return; }
    const opts = [...main.querySelectorAll(".option")].filter((o) => !o.disabled);
    if (/^[1-9]$/.test(e.key) && opts[+e.key - 1]) {
        e.preventDefault();
        opts[+e.key - 1].click();
    } else if (e.key === "Enter" && e.target.tagName !== "BUTTON") {
        const knoepfe = [...main.querySelectorAll("button.btn")].filter((b) => !b.hidden && !b.disabled);
        const ziel = knoepfe.find((b) => b.textContent.startsWith("Nächste") && b.classList.contains("primary")) || knoepfe.find((b) => b.textContent === "Prüfen");
        if (ziel) { e.preventDefault(); ziel.click(); }
    }
});
