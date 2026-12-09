// Klausur-Tab: Countdown, Probeklausur mit Timer, Trainer, Lernplan mit Fortschritt, Randnotizen fürs Skript.
import { aufgabeKarte } from "./aufgabe.js";
import { berichtAbschnitt, berichtKnopf } from "./bericht.js";
import { fortschrittKarte } from "./blatt.js";
import { api, el, md, ohneEmoji, speicher, toast } from "./lib.js";

const TAGE = ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"];
const heuteISO = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const datumText = (iso) => {
    const d = new Date(iso + "T12:00:00");
    return `${TAGE[d.getDay()]}, ${d.getDate()}.${d.getMonth() + 1}.`;
};
const tageBis = (iso) => Math.round((new Date(iso + "T12:00:00") - new Date(heuteISO() + "T12:00:00")) / 86400000);

export async function klausurTab(box, d, rest, ctx) {
    if (rest[0] === "start") return probeklausur(box, d, ctx);
    uebersicht(box, d);
    if (rest[0] === "randnotizen") requestAnimationFrame(() => box.querySelector("#randnotizen")?.scrollIntoView({ block: "start" }));
}

// ---------------------------------------------------------------------------
// Übersicht
// ---------------------------------------------------------------------------

const WOCHENTAG = ["Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"];
const MONAT = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
const datumLang = (iso) => {
    const d = new Date(iso + "T12:00:00");
    return `${WOCHENTAG[d.getDay()]}, ${d.getDate()}. ${MONAT[d.getMonth()]}`;
};
export const klausurSteht = (kl) => !!kl && kl.datum >= heuteISO();
export const countdownText = (iso) => {
    const rest = tageBis(iso);
    return rest > 1 ? `in ${rest} Tagen` : rest === 1 ? "morgen" : rest === 0 ? "heute" : "vorbei";
};
const zahl = (x) => String(+x.toFixed(1)).replace(".", ",");

/**
 * Punktetabelle wie auf dem Deckblatt: eine Spalte je Klausuraufgabe, darin die Punkte der letzten
 * Probeklausur (sonst ein leeres Feld) und wie viel zu dieser Aufgabe schon geübt wurde. Klick = genau das üben.
 */
export function punktetabelle(fach, statistik) {
    const kl = fach.klausur;
    const letzte = (statistik.klausuren || []).at(-1);
    const proAufgabe = statistik.aufgaben || {};
    const spalten = kl.bloecke.map((b, i) => {
        const titel = b.titel.replace(/^\d+\.\s*/, "");
        const gens = b.generatoren || [];
        const geuebt = gens.reduce((s, g) => s + (proAufgabe[g]?.versuche || 0), 0);
        const richtig = gens.reduce((s, g) => s + (proAufgabe[g]?.richtig || 0), 0);
        const erg = letzte && (letzte.bloecke || []).find((x) => x.titel === b.titel);
        const stand = !gens.length ? "aus dem Quiz" : geuebt ? `${geuebt}-mal geübt, ${richtig} richtig` : "noch nicht geübt";
        return el("a", { class: "pt-spalte", href: gens.length ? `#/fach/${fach.id}/ueben/${gens.join(",")}` : `#/fach/${fach.id}/quiz`, title: "Diese Aufgabe üben" },
            el("span", { class: "pt-nr" }, `Aufgabe ${i + 1}`),
            el("span", { class: "pt-titel" }, titel),
            el("span", { class: "pt-punkte" }, erg ? [el("b", {}, zahl(erg.punkte)), `von ${zahl(b.punkte)} Punkten`] : `${zahl(b.punkte)} Punkte`, el("span", { class: "pt-stand" }, stand)));
    });
    const max = kl.bloecke.reduce((s, b) => s + b.punkte, 0);
    const n = (statistik.klausuren || []).length;
    spalten.push(el("a", { class: "pt-spalte summe", href: `#/fach/${fach.id}/klausur/start`, title: "Probeklausur schreiben" },
        el("span", { class: "pt-nr" }, "Summe"),
        el("span", { class: "pt-titel" }, letzte ? "Letzte Probeklausur" : "Probeklausur schreiben"),
        el("span", { class: "pt-punkte" }, letzte ? [el("b", {}, zahl(letzte.punkte)), `von ${zahl(max)} Punkten`] : `${zahl(max)} Punkte`,
            el("span", { class: "pt-stand" }, n ? `${n}-mal geschrieben` : "noch nicht geschrieben"))));
    return el("div", { class: "punkte-tabelle", style: { "--spalten": kl.bloecke.length } }, spalten);
}

function uebersicht(box, d) {
    const id = d.fach.id;
    const kl = d.fach.klausur;
    const verlauf = d.statistik.klausuren || [];
    const dauerWahl = el("select", { class: "feld", style: { width: "auto" }, "aria-label": "Zeitlimit" },
        [[60, "60 Minuten"], [90, "90 Minuten"], [120, "120 Minuten"], [0, "ohne Zeitlimit"]].map(([m, t]) => el("option", { value: m }, t)));
    dauerWahl.value = String(speicher.get("klausur.dauer", kl.dauer || 90));
    dauerWahl.addEventListener("change", () => speicher.set("klausur.dauer", +dauerWahl.value));
    const rest = tageBis(kl.datum);

    box.append(
        buehne(d.fach, [
            el("a", { class: "btn primary gross", href: `#/fach/${id}/klausur/start` }, "Probeklausur schreiben"), dauerWahl,
            el("a", { class: "btn gross", href: `#/fach/${id}/ueben` }, "Themen üben"),
            kurzcheckKnopf(d.fach),
        ], kl.hilfsmittel ? el("p", { class: "muted" }, "Erlaubt: ", kl.hilfsmittel) : ""),
        heutePlan(d.fach, d.statistik),
        el("section", { class: "abschnitt" },
            el("div", { class: "rand" }, "Die Klausuraufgaben", el("small", {}, verlauf.length ? "Probeklausuren bisher: " + verlauf.map((k) => `${zahl(k.punkte)}/${zahl(k.max)}`).join(", ")
                : "Klick auf eine Aufgabe, um genau diesen Typ zu üben")),
            punktetabelle(d.fach, d.statistik)),
        d.fach.lernplan ? lernplan(d) : "",
        (kl.trainer || []).length ? training(kl.trainer) : "",
        el("section", { class: "abschnitt" }, el("div", { class: "rand" }, "Stand je Thema"), fortschrittKarte(d)),
        berichtAbschnitt(id),
        d.fach.randnotizen ? randnotizen(d.fach.randnotizen) : "",
    );
}

/** Knopf zu den schweren Kurzchecks (klausur.kurzcheck in fach.json), sonst nichts. */
export function kurzcheckKnopf(fach) {
    const k = fach.klausur?.kurzcheck;
    return k ? el("a", { class: "btn gross", href: k.link, title: k.text || "" }, k.titel) : "";
}

/** Bühne: die nächste Klausur groß, rechts die Tage bis dahin. */
export function buehne(fach, knoepfe, zusatz = "") {
    const kl = fach.klausur;
    const rest = tageBis(kl.datum);
    return el("section", { class: "hero" },
        el("div", {},
            el("div", { class: "hero-zeit" }, el("b", {}, countdownText(kl.datum)), datumLang(kl.datum)),
            el("h1", {}, kl.titel),
            el("p", { class: "vorspann" }, kl.stoff), zusatz,
            el("div", { class: "row" }, knoepfe)),
        rest >= 0 ? el("div", { class: "hero-zahl", "aria-hidden": "true" }, el("b", {}, rest), el("span", {}, rest === 1 ? "Tag bis zur Klausur" : "Tage bis zur Klausur")) : "");
}

/** Versuche von heute ab einer Uhrzeit („15:50“), zusammengefasst je Aufgabe. */
function proAufgabeAb(statistik, ab) {
    const pro = {};
    for (const [aufgabe, zeit, richtig] of statistik.versuche_heute || []) {
        if (zeit < ab) continue;
        const a = (pro[aufgabe] ||= { versuche: 0, richtig: 0 });
        a.versuche++;
        if (richtig) a.richtig++;
    }
    return pro;
}

/**
 * Wie weit ist ein Punkt des Lernplans? nurHeute: nur was heute gerechnet wurde zählt (Tagesplan),
 * ab: nur was heute ab dieser Uhrzeit gerechnet wurde. Ohne automatische Prüfung: null – dann hakt man selbst ab.
 */
function fortschritt(item, statistik, sheets = [], nurHeute = false, ab = "") {
    const proAufgabe = (ab ? proAufgabeAb(statistik, ab) : nurHeute ? statistik.aufgaben_heute : statistik.aufgaben) || {};
    if (item.generator) {
        const ids = [].concat(item.generator);
        const ziel = item.ziel || 1;
        const richtig = ids.reduce((s, g) => s + (proAufgabe[g]?.richtig || 0), 0);
        return { fertig: richtig >= ziel, text: `${Math.min(richtig, ziel)} von ${ziel}` };
    }
    if (item.aufgabe) {
        const a = proAufgabe[item.aufgabe];
        return { fertig: (a?.richtig || 0) > 0, text: a?.richtig ? "gelöst" : a?.versuche ? "noch nicht richtig" : "" };
    }
    if (item.sheet) {
        const alle = sheets.flatMap((s) => s.aufgaben).filter((a) => a.id.startsWith(item.sheet));
        const fertig = alle.filter((a) => proAufgabe[a.id]).length;
        return { fertig: alle.length > 0 && fertig >= alle.length, text: `${fertig} von ${alle.length}` };
    }
    if (item.probeklausur) {
        const n = (statistik.klausuren || []).filter((k) => !(nurHeute || ab) || ((k.zeit || "").startsWith(heuteISO()) && (k.zeit || "").slice(11) >= ab)).length;
        return { fertig: n > 0, text: n ? `${n}-mal geschrieben` : "" };
    }
    return null;
}

/**
 * Alle Punkte eines Lernplan-Tags mit Speicher-Schlüssel – Tage mit Blöcken haben eigene Schlüssel,
 * eine neue „fassung“ des Tages fängt beim Abhaken von vorn an. ab: Uhrzeit, ab der der Block zählt.
 */
function planEintraege(fachId, tag) {
    if (!tag.bloecke) return tag.aufgaben.map((item, i) => ({ item, key: `plan.${fachId}.${tag.datum}.${i}` }));
    const basis = `plan.${fachId}.${tag.datum}${tag.fassung ? "." + tag.fassung : ""}`;
    return tag.bloecke.flatMap((b, bi) => b.aufgaben.map((item, i) => ({ item, key: `${basis}.b${bi}.${i}`, block: bi, ab: b.ab || "" })));
}

/** Eine abhakbare Zeile. Automatisch erledigte Punkte lassen sich nicht wieder abwählen. */
function planZeile({ item, key }, f, fachId, beiAenderung) {
    const eintrag = { item, fertig: !!(f?.fertig || speicher.get(key, false)) };
    const haken = el("input", { type: "checkbox", checked: eintrag.fertig, title: f?.fertig ? "Automatisch erledigt" : "Abhaken" });
    if (f?.fertig) haken.disabled = true;
    const text = item.link ? el("a", { href: item.link }, item.text) : el("span", {}, item.text);
    const zeile = el("label", { class: "plan-item" + (eintrag.fertig ? " fertig" : "") + (item.pause ? " pause" : "") }, haken, text,
        f?.text ? el("span", { class: "pill" }, f.text) : "");
    haken.addEventListener("change", () => {
        speicher.set(key, haken.checked);
        eintrag.fertig = haken.checked;
        zeile.classList.toggle("fertig", haken.checked);
        beiAenderung();
    });
    if (item.bericht) {
        const knopf = berichtKnopf(fachId, "Kopieren", "btn sm");
        knopf.addEventListener("click", () => {
            if (haken.checked) return;
            haken.checked = true;
            haken.dispatchEvent(new Event("change"));
        });
        zeile.append(knopf);
    }
    eintrag.zeile = zeile;
    return eintrag;
}

/** Lernplan-Tag für heute, wenn er in Blöcke geteilt ist. */
export const tagesplan = (fach) => (fach.lernplan?.tage || []).find((t) => t.datum === heuteISO() && t.bloecke) || null;

/** Der nächste offene Punkt des Tagesplans, der irgendwohin führt (für „Weiterlernen“). */
export function naechsterSchritt(fach, statistik) {
    const tag = tagesplan(fach);
    if (!tag) return null;
    return planEintraege(fach.id, tag).find((e) => e.item.link && !(fortschritt(e.item, statistik, [], true, e.ab)?.fertig || speicher.get(e.key, false)))?.item || null;
}

/**
 * Der Plan für heute: die Blöcke nebeneinander in ihrer Reihenfolge, der erste offene Block ist hervorgehoben.
 * Übungsziele zählen nur, was heute richtig war; der Rest wird abgehakt.
 */
export function heutePlan(fach, statistik) {
    const tag = tagesplan(fach);
    if (!tag) return "";
    const id = fach.id;
    const zaehler = el("small");
    const weiter = el("small");
    const eintraege = planEintraege(id, tag);
    const spalten = tag.bloecke.map((b, bi) => {
        const stand = el("span", { class: "pill zaehler" });
        const zeit = el("span", { class: "plan-datum" });
        const zeilen = eintraege.filter((e) => e.block === bi).map((e) => planZeile(e, fortschritt(e.item, statistik, [], true, e.ab), id, () => zeigen()));
        const box = el("div", { class: "plan-tag plan-block" },
            el("div", { class: "plan-kopf" }, zeit, stand),
            el("div", { class: "plan-titel" }, b.titel),
            b.fuer ? el("div", { class: "plan-fuer" }, b.fuer) : "",
            el("div", { class: "plan-liste" }, zeilen.map((z) => z.zeile)));
        return { b, box, stand, zeit, zeilen };
    });
    const zeigen = () => {
        const alle = spalten.flatMap((s) => s.zeilen);
        const offen = alle.filter((z) => !z.fertig);
        zaehler.textContent = `${alle.length - offen.length} von ${alle.length} erledigt`;
        const aktuell = spalten.find((s) => s.zeilen.some((z) => !z.fertig));
        spalten.forEach((s) => {
            const fertig = s.zeilen.filter((z) => z.fertig).length;
            const alleFertig = fertig === s.zeilen.length;
            s.stand.textContent = `${fertig} von ${s.zeilen.length}`;
            s.box.classList.toggle("heute", s === aktuell);
            s.box.classList.toggle("erledigt", alleFertig);
            s.zeit.textContent = s === aktuell ? `Jetzt dran, ${s.b.zeit}` : alleFertig ? "Erledigt" : s.b.zeit;
        });
        const naechstes = offen.find((z) => z.item.link);
        weiter.replaceChildren(...(naechstes ? ["Als Nächstes: ", el("a", { href: naechstes.item.link }, naechstes.item.text)]
            : offen.length ? [] : ["Alles geschafft. Jetzt gut schlafen."]));
    };
    zeigen();
    const ab = tag.bloecke.find((b) => b.ab)?.ab;
    return el("section", { class: "abschnitt heute-plan" },
        el("div", { class: "rand" }, "Dein Plan für heute", zaehler, weiter),
        el("div", { class: "plan-grid tagesbloecke", style: { "--bloecke": spalten.length } }, spalten.map((s) => s.box)),
        el("p", { class: "muted klein", style: { marginTop: "14px" } },
            ab ? `Übungsziele haken sich von selbst ab, sobald du genug Aufgaben richtig hast. Bei den neuen Zielen zählt alles ab ${ab} Uhr. Pausen und alles andere hakst du selbst ab.`
                : "Übungsziele haken sich von selbst ab, sobald du heute genug Aufgaben richtig hast. Pausen und alles andere hakst du selbst ab."));
}

function lernplan(d) {
    const id = d.fach.id;
    const heute = heuteISO();
    const tage = d.fach.lernplan.tage;
    const zaehler = el("small");
    const tagZeilen = tage.map((tag) => {
        const stand = el("span", { class: "pill zaehler" });
        const nurHeute = !!tag.bloecke && tag.datum === heute;
        const zeilen = planEintraege(id, tag).map((e) => planZeile(e, fortschritt(e.item, d.statistik, d.sheets, nurHeute, nurHeute ? e.ab : ""), id, () => zeigen()));
        const klasse = tag.datum === heute ? " heute" : tag.datum < heute ? " vergangen" : "";
        const box = el("div", { class: "plan-tag" + klasse },
            el("div", { class: "plan-kopf" }, el("span", { class: "plan-datum" }, tag.datum === heute ? "Heute" : datumText(tag.datum)), stand),
            el("div", { class: "plan-titel" }, tag.titel),
            el("div", { class: "plan-liste" }, zeilen.map((z) => z.zeile)));
        return { box, stand, zeilen };
    });
    const zeigen = () => {
        let gesamt = 0, erledigt = 0;
        tagZeilen.forEach((t) => {
            const fertig = t.zeilen.filter((z) => z.fertig).length;
            t.stand.textContent = `${fertig} von ${t.zeilen.length}`;
            gesamt += t.zeilen.length;
            erledigt += fertig;
        });
        zaehler.textContent = `${erledigt} von ${gesamt} erledigt`;
    };
    zeigen();
    return el("section", { class: "abschnitt" },
        el("div", { class: "rand" }, d.fach.lernplan.titel || "Lernplan", zaehler),
        el("div", { class: "plan-grid" }, tagZeilen.map((t) => t.box)),
        el("p", { class: "muted klein", style: { marginTop: "14px" } }, "Übungsziele haken sich von selbst ab, sobald genug Aufgaben richtig sind. Den Rest hakst du ab."));
}

/** Trainer, nach „gruppe“ sortiert (ohne Gruppe: eine gemeinsame Liste). */
function training(trainer) {
    const gruppen = new Map();
    trainer.forEach((t) => {
        const g = t.gruppe || "";
        if (!gruppen.has(g)) gruppen.set(g, []);
        gruppen.get(g).push(t);
    });
    return el("section", { class: "abschnitt" },
        el("div", { class: "rand" }, "Gezielt üben"),
        [...gruppen].map(([g, liste]) => [
            g ? el("h2", { class: "gruppen-titel" }, g) : "",
            el("div", { class: "liste" }, liste.map((t) => el("a", { class: "zeile ohne-meta", href: t.link },
                el("span", { class: "zeile-titel" }, ohneEmoji(t.titel)), el("span", { class: "zeile-text" }, t.text)))),
        ]));
}

function randnotizen(notizen) {
    return el("section", { class: "abschnitt", id: "randnotizen" },
        el("div", { class: "rand" }, "Randnotizen fürs Skript", el("small", {}, "kurz genug zum Abschreiben")),
        el("table", { class: "randnotizen" }, notizen.map((n) => el("tr", {}, el("td", {}, n.seite), el("td", {}, n.wo), el("td", {}, n.text)))));
}

// ---------------------------------------------------------------------------
// Probeklausur
// ---------------------------------------------------------------------------

const zufall = (liste) => liste[Math.floor(Math.random() * liste.length)];

function note(prozent) {
    if (prozent >= 87.5) return "1 (Sehr gut)";
    if (prozent >= 75) return "2 (Gut)";
    if (prozent >= 62.5) return "3 (Befriedigend)";
    if (prozent >= 50) return "4 (Genügend)";
    return "5 (Nicht genügend)";
}

async function probeklausur(box, d, ctx) {
    const id = d.fach.id;
    const kl = d.fach.klausur;
    const minuten = speicher.get("klausur.dauer", kl.dauer || 90);
    box.append(el("div", { class: "leer" }, "Die Probeklausur wird zusammengestellt …"));

    const jobs = kl.bloecke.map(async (b) => {
        if (b.quiz) {
            const r = await api(`/api/quiz/${id}?anzahl=${b.quiz}&themen=${encodeURIComponent((kl.themen || []).join(","))}`);
            return r.fragen.map((q) => ({
                block: b, punkte: b.punkte / Math.max(1, r.fragen.length), quelle: "quiz",
                aufgabe: { id: q.id, titel: "Richtig oder falsch?", thema: q.thema, frage: q.frage, eingabe: { typ: "auswahl", optionen: q.optionen },
                    check: { typ: "auswahl", richtig: q.richtig }, loesung: q.erklaerung },
            }));
        }
        const gen = zufall(b.generatoren);
        return [{ block: b, punkte: b.punkte, quelle: "generator", generator: gen, aufgabe: await api(`/api/aufgabe/${gen}`) }];
    });
    const teile = (await Promise.all(jobs)).flat();
    const maxPunkte = teile.reduce((s, t) => s + t.punkte, 0);

    const uhr = el("b", { class: "uhr" }, minuten ? `${minuten}:00` : "∞");
    const abgabeBtn = el("button", { class: "btn primary", onclick: () => abgeben(false) }, "Abgeben");
    const leiste = el("div", { class: "klausur-leiste" }, uhr, el("span", { class: "muted" }, `${teile.length} Aufgaben, ${Math.round(maxPunkte)} Punkte`),
        el("span", { style: { flex: 1 } }), el("a", { class: "btn ghost sm", href: `#/fach/${id}/klausur`, onclick: (e) => { if (!confirm("Probeklausur abbrechen? Deine Antworten gehen verloren.")) e.preventDefault(); } }, "Abbrechen"), abgabeBtn);
    const ergebnisBox = el("div");
    const liste = el("div", { class: "klausur-aufgaben" });
    box.replaceChildren(leiste, ergebnisBox,
        el("div", { class: "rueckmeldung info klausur-hinweis", style: { marginBottom: "26px" } },
            md(`**${kl.titel}** – wie in der echten Klausur: keine Tipps und keine Lösungen bis zur Abgabe. ${kl.hilfsmittel ? "Erlaubt: " + kl.hilfsmittel + "." : ""} Teilpunkte gibt es für richtige Teilschritte.`, "span")),
        liste);

    const karten = teile.map((t, i) => {
        const karte = aufgabeKarte(t.aufgabe, { fach: id, quelle: t.quelle, klausur: true, modell: ctx.modell });
        const punkteAnzeige = el("span", { class: "pill punkte" }, `${+t.punkte.toFixed(1)} P.`);
        liste.append(el("section", { class: "klausur-aufgabe" }, el("div", { class: "klausur-nr" }, el("b", {}, `Aufgabe ${i + 1}`), el("span", { class: "muted" }, t.block.titel.replace(/^\d+\.\s*/, "")), punkteAnzeige), karte));
        return { ...t, karte, punkteAnzeige };
    });

    const start = Date.now();
    let fertig = false, gewarnt = false;
    const timer = setInterval(() => {
        if (!document.body.contains(leiste)) return clearInterval(timer);
        if (!minuten || fertig) return;
        const rest = minuten * 60 - Math.floor((Date.now() - start) / 1000);
        if (rest <= 0) {
            toast("Zeit ist um – die Klausur wird abgegeben.");
            abgeben(true);
            return;
        }
        if (rest <= 600 && !gewarnt) { gewarnt = true; toast("Noch 10 Minuten!"); leiste.classList.add("knapp"); }
        uhr.textContent = `${Math.floor(rest / 60)}:${String(rest % 60).padStart(2, "0")}`;
    }, 1000);

    async function abgeben(automatisch) {
        if (fertig) return;
        if (!automatisch && !confirm("Probeklausur jetzt abgeben?")) return;
        fertig = true;
        clearInterval(timer);
        abgabeBtn.disabled = true;
        abgabeBtn.textContent = "Werte aus …";
        let summe = 0;
        const bloecke = new Map();
        for (const t of karten) {
            let anteil = 0;
            try {
                anteil = (await t.karte.auswerten()).anteil || 0;
            } catch { /* Fehler zählt als 0 Punkte */ }
            const p = Math.round(anteil * t.punkte * 2) / 2;
            summe += p;
            t.punkteAnzeige.textContent = `${+p.toFixed(1)} / ${+t.punkte.toFixed(1)} P.`;
            t.punkteAnzeige.classList.add(anteil >= 0.999 ? "voll" : anteil > 0 ? "teil" : "null");
            const b = bloecke.get(t.block.titel) || { titel: t.block.titel, punkte: 0, max: 0, generator: t.generator };
            b.punkte += p;
            b.max += t.punkte;
            bloecke.set(t.block.titel, b);
        }
        const dauer = Math.round((Date.now() - start) / 60000);
        const max = Math.round(maxPunkte * 2) / 2;
        const prozent = (100 * summe) / max;
        await api(`/api/klausur/${id}`, { punkte: summe, max, minuten: dauer, bloecke: [...bloecke.values()] }).catch(() => {});
        leiste.replaceChildren(el("b", {}, `Ergebnis: ${summe} / ${max} Punkte`), el("span", { style: { flex: 1 } }),
            el("a", { class: "btn sm", href: `#/fach/${id}/klausur` }, "Zur Übersicht"),
            el("button", { class: "btn primary sm", onclick: () => ctx.router() }, "Neue Probeklausur"));
        ergebnisBox.replaceChildren(el("div", { class: "card ergebnis-karte" },
            el("div", { class: "row" }, el("div", { class: "gross" }, `${Math.round(prozent)} %`),
                el("div", {}, el("div", {}, el("b", {}, `${summe} von ${max} Punkten`), ` in ${dauer} Minuten`),
                    el("div", { class: "muted" }, `Grobe Notenschätzung: ${note(prozent)} – nur zur Orientierung.`))),
            el("table", { class: "tabelle", style: { marginTop: "12px" } }, el("tr", {}, el("th", {}, "Block"), el("th", {}, "Punkte"), el("th", {}, "")),
                [...bloecke.values()].map((b) => el("tr", {}, el("td", { style: { textAlign: "left" } }, b.titel), el("td", {}, `${b.punkte} / ${+b.max.toFixed(1)}`),
                    el("td", {}, b.punkte < b.max && b.generator ? el("a", { href: `#/fach/${id}/ueben/${b.generator}` }, "gezielt üben") : b.punkte >= b.max ? "volle Punkte" : "")))),
            el("div", { class: "muted", style: { marginTop: "10px", fontSize: "13px" } }, "Unten siehst du bei jeder Aufgabe, was richtig war, und die Musterlösung."),
            el("div", { class: "row", style: { marginTop: "14px" } }, berichtKnopf(id, "Ergebnis für Claude kopieren"),
                el("span", { class: "muted klein" }, "mit deinen Antworten, zum Einfügen im Chat"))));
        window.scrollTo({ top: 0, behavior: "smooth" });
    }
}
