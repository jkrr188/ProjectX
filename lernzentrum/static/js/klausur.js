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
    return uebersicht(box, d);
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
        ], kl.hilfsmittel ? el("p", { class: "muted" }, "Erlaubt: ", kl.hilfsmittel) : ""),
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

function fortschritt(item, d) {
    const proAufgabe = d.statistik.aufgaben || {};
    if (item.generator) {
        const ids = [].concat(item.generator);
        const richtig = ids.reduce((s, g) => s + (proAufgabe[g]?.richtig || 0), 0);
        return { fertig: richtig >= (item.ziel || 1), text: `${Math.min(richtig, item.ziel || 1)} von ${item.ziel || 1}` };
    }
    if (item.sheet) {
        const alle = d.sheets.flatMap((s) => s.aufgaben).filter((a) => a.id.startsWith(item.sheet));
        const fertig = alle.filter((a) => proAufgabe[a.id]).length;
        return { fertig: alle.length > 0 && fertig >= alle.length, text: `${fertig} von ${alle.length}` };
    }
    if (item.probeklausur) {
        const n = (d.statistik.klausuren || []).length;
        return { fertig: n > 0, text: n ? `${n}-mal geschrieben` : "" };
    }
    return null;
}

function lernplan(d) {
    const id = d.fach.id;
    const heute = heuteISO();
    const tage = d.fach.lernplan.tage;
    let gesamt = 0, erledigt = 0;
    const zaehler = el("small");
    const zeigeZaehler = () => (zaehler.textContent = `${erledigt} von ${gesamt} erledigt`);
    const tagZeilen = tage.map((tag) => {
        let tagFertig = 0;
        const stand = el("span", { class: "pill zaehler" });
        const zeigeStand = () => (stand.textContent = `${tagFertig} von ${tag.aufgaben.length}`);
        const items = tag.aufgaben.map((item, i) => {
            const key = `plan.${id}.${tag.datum}.${i}`;
            const f = fortschritt(item, d);
            const manuell = speicher.get(key, false);
            const fertig = f ? f.fertig || manuell : manuell;
            const haken = el("input", { type: "checkbox", checked: fertig, title: f?.fertig ? "Automatisch erledigt" : "Abhaken" });
            if (f?.fertig) haken.disabled = true;
            haken.addEventListener("change", () => {
                speicher.set(key, haken.checked);
                zeile.classList.toggle("fertig", haken.checked);
                const schritt = haken.checked ? 1 : -1;
                erledigt += schritt;
                tagFertig += schritt;
                zeigeZaehler();
                zeigeStand();
            });
            const text = item.link ? el("a", { href: item.link }, item.text) : el("span", {}, item.text);
            const zeile = el("label", { class: "plan-item" + (fertig ? " fertig" : "") }, haken, text, f?.text ? el("span", { class: "pill" }, f.text) : "");
            gesamt++;
            if (fertig) { erledigt++; tagFertig++; }
            return zeile;
        });
        zeigeStand();
        const klasse = tag.datum === heute ? " heute" : tag.datum < heute ? " vergangen" : "";
        return el("div", { class: "plan-tag" + klasse },
            el("div", { class: "plan-kopf" }, el("span", { class: "plan-datum" }, tag.datum === heute ? "Heute" : datumText(tag.datum)), stand),
            el("div", { class: "plan-titel" }, tag.titel),
            el("div", { class: "plan-liste" }, items));
    });
    zeigeZaehler();
    return el("section", { class: "abschnitt" },
        el("div", { class: "rand" }, d.fach.lernplan.titel || "Lernplan", zaehler),
        el("div", { class: "plan-grid" }, tagZeilen),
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
    return el("section", { class: "abschnitt" },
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
