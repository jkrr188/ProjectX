// Klausur-Tab: Countdown, Probeklausur mit Timer, Trainer, Lernplan mit Fortschritt, Randnotizen fürs Skript.
import { aufgabeKarte } from "./aufgabe.js";
import { fortschrittKarte } from "./blatt.js";
import { api, el, md, speicher, toast } from "./lib.js";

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

function uebersicht(box, d) {
    const id = d.fach.id;
    const kl = d.fach.klausur;
    const rest = tageBis(kl.datum);
    const countdown = rest > 1 ? `noch ${rest} Tage` : rest === 1 ? "morgen!" : rest === 0 ? "heute! 🍀" : "vorbei";
    const verlauf = d.statistik.klausuren || [];
    const dauerWahl = el("select", { class: "feld", style: { width: "auto" } },
        [[60, "60 Minuten"], [90, "90 Minuten"], [120, "120 Minuten"], [0, "ohne Zeitlimit"]].map(([m, t]) => el("option", { value: m }, t)));
    dauerWahl.value = String(speicher.get("klausur.dauer", kl.dauer || 90));
    dauerWahl.addEventListener("change", () => speicher.set("klausur.dauer", +dauerWahl.value));
    const maxPunkte = kl.bloecke.reduce((s, b) => s + b.punkte, 0);

    box.append(
        el("div", { class: "card klausur-hero" },
            el("div", { class: "countdown" }, el("small", {}, datumText(kl.datum)), el("b", {}, countdown)),
            el("div", { style: { flex: 1, minWidth: "240px" } }, el("h2", { style: { margin: "0 0 6px" } }, kl.titel),
                el("div", { class: "muted" }, kl.stoff), kl.hilfsmittel ? el("div", { style: { marginTop: "6px" } }, "📖 Erlaubt: ", el("b", {}, kl.hilfsmittel)) : "")),
        fortschrittKarte(d),
        el("div", { class: "grid", style: { marginTop: "16px" } },
            el("div", { class: "card probeklausur-karte" },
                el("h3", {}, "📝 Probeklausur"),
                el("div", { class: "muted", style: { fontSize: "14px", marginBottom: "10px" } },
                    `${kl.bloecke.length} Aufgabenblöcke, ${maxPunkte} Punkte – jedes Mal neue Aufgaben. Keine Tipps bis zur Abgabe, danach Punkte und Musterlösungen.`),
                el("div", { class: "row" }, dauerWahl, el("a", { class: "btn primary", href: `#/fach/${id}/klausur/start` }, "Starten")),
                verlauf.length ? el("div", { class: "verlauf" }, verlauf.slice().reverse().slice(0, 5).map((k) => {
                    const q = k.max ? Math.round((100 * k.punkte) / k.max) : 0;
                    return el("div", { class: "verlauf-zeile" }, el("span", { class: "muted" }, new Date(k.zeit).toLocaleString("de-AT", { weekday: "short", hour: "2-digit", minute: "2-digit" })),
                        el("div", { class: "progress", style: { flex: 1 } }, el("i", { style: { width: `${q}%` } })), el("b", {}, `${k.punkte}/${k.max} (${q} %)`));
                })) : ""),
            ...(kl.trainer || []).map((t) => el("a", { class: "card trainer-karte", href: t.link }, el("h3", {}, t.titel), el("div", { class: "muted", style: { fontSize: "14px" } }, t.text))),
        ),
        d.fach.lernplan ? lernplan(d) : "",
        d.fach.randnotizen ? randnotizen(d.fach.randnotizen) : "",
    );
}

function fortschritt(item, d) {
    const proAufgabe = d.statistik.aufgaben || {};
    if (item.generator) {
        const ids = [].concat(item.generator);
        const richtig = ids.reduce((s, g) => s + (proAufgabe[g]?.richtig || 0), 0);
        return { fertig: richtig >= (item.ziel || 1), text: `${Math.min(richtig, item.ziel || 1)}/${item.ziel || 1} ✓` };
    }
    if (item.sheet) {
        const alle = d.sheets.flatMap((s) => s.aufgaben).filter((a) => a.id.startsWith(item.sheet));
        const fertig = alle.filter((a) => proAufgabe[a.id]).length;
        return { fertig: alle.length > 0 && fertig >= alle.length, text: `${fertig}/${alle.length} bearbeitet` };
    }
    if (item.probeklausur) {
        const n = (d.statistik.klausuren || []).length;
        return { fertig: n > 0, text: n ? `${n}× geschrieben` : "" };
    }
    return null;
}

function lernplan(d) {
    const id = d.fach.id;
    const heute = heuteISO();
    const tage = d.fach.lernplan.tage;
    let gesamt = 0, erledigt = 0;
    const tagKarten = tage.map((tag) => {
        let tagFertig = 0;
        const items = tag.aufgaben.map((item, i) => {
            const key = `plan.${id}.${tag.datum}.${i}`;
            const f = fortschritt(item, d);
            const manuell = speicher.get(key, false);
            const fertig = f ? f.fertig || manuell : manuell;
            const haken = el("input", { type: "checkbox", checked: fertig, title: f?.fertig ? "Automatisch erledigt" : "Abhaken" });
            if (f?.fertig) haken.disabled = true;
            haken.addEventListener("change", () => { speicher.set(key, haken.checked); zeile.classList.toggle("fertig", haken.checked); });
            const text = item.link ? el("a", { href: item.link }, item.text) : el("span", {}, item.text);
            const zeile = el("label", { class: "plan-item" + (fertig ? " fertig" : "") }, haken, text, f?.text ? el("span", { class: "pill" }, f.text) : "");
            gesamt++;
            if (fertig) { erledigt++; tagFertig++; }
            return zeile;
        });
        const klasse = tag.datum === heute ? " heute" : tag.datum < heute ? " vergangen" : "";
        return el("div", { class: "card plan-tag" + klasse },
            el("div", { class: "plan-kopf" }, el("b", {}, datumText(tag.datum)), tag.datum === heute ? el("span", { class: "pill heute-pill" }, "heute") : "",
                el("span", { class: "muted", style: { marginLeft: "auto", fontSize: "13px" } }, `${tagFertig}/${tag.aufgaben.length}`)),
            el("div", { class: "plan-titel" }, tag.titel), el("div", { class: "plan-liste" }, items));
    });
    const q = gesamt ? Math.round((100 * erledigt) / gesamt) : 0;
    return el("section", { style: { marginTop: "26px" } },
        el("div", { class: "row", style: { marginBottom: "10px" } }, el("h2", { style: { margin: 0, fontSize: "20px" } }, "📅 " + (d.fach.lernplan.titel || "Lernplan")),
            el("div", { class: "progress", style: { flex: 1, minWidth: "120px", maxWidth: "320px" } }, el("i", { style: { width: `${q}%` } })), el("span", { class: "muted" }, `${erledigt}/${gesamt} erledigt`)),
        el("div", { class: "muted", style: { fontSize: "13px", marginBottom: "12px" } }, "Übungsziele haken sich automatisch ab, sobald du genug Aufgaben richtig hast. Den Rest hakst du selbst ab."),
        el("div", { class: "plan-grid" }, tagKarten));
}

function randnotizen(notizen) {
    return el("section", { style: { marginTop: "26px" } },
        el("h2", { style: { margin: "0 0 4px", fontSize: "20px" } }, "✍️ Randnotizen fürs Skript"),
        el("div", { class: "muted", style: { fontSize: "13px", marginBottom: "12px" } }, "Kurz und knapp – genau das, was man in der Klausur schnell nachschlagen will. Nicht übertreiben 🙂"),
        el("div", { class: "card randnotizen" }, notizen.map((n) => el("div", { class: "randnotiz" },
            el("span", { class: "pill" }, n.seite), el("span", { class: "muted" }, n.wo), el("div", {}, n.text)))));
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
    box.append(el("div", { class: "leer" }, "Stelle deine Probeklausur zusammen …"));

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
    const leiste = el("div", { class: "klausur-leiste" }, el("span", {}, "⏱ ", uhr), el("span", { class: "muted" }, `${teile.length} Aufgaben · ${Math.round(maxPunkte)} Punkte`),
        el("span", { style: { flex: 1 } }), el("a", { class: "btn ghost sm", href: `#/fach/${id}/klausur`, onclick: (e) => { if (!confirm("Probeklausur abbrechen? Deine Antworten gehen verloren.")) e.preventDefault(); } }, "Abbrechen"), abgabeBtn);
    const ergebnisBox = el("div");
    const liste = el("div", { class: "klausur-aufgaben" });
    box.replaceChildren(leiste, ergebnisBox,
        el("div", { class: "rueckmeldung info", style: { marginBottom: "16px" } },
            md(`**${kl.titel}** – wie in der echten Klausur: keine Tipps und keine Lösungen bis zur Abgabe. ${kl.hilfsmittel ? "Erlaubt: " + kl.hilfsmittel + "." : ""} Teilpunkte gibt es für richtige Teilschritte.`, "span")),
        liste);

    const karten = teile.map((t, i) => {
        const karte = aufgabeKarte(t.aufgabe, { fach: id, quelle: t.quelle, klausur: true, modell: ctx.modell });
        const punkteAnzeige = el("span", { class: "pill punkte" }, `${+t.punkte.toFixed(1)} P.`);
        liste.append(el("section", { class: "klausur-aufgabe" }, el("div", { class: "klausur-nr" }, el("b", {}, `Aufgabe ${i + 1}`), el("span", { class: "muted" }, t.block.titel), punkteAnzeige), karte));
        return { ...t, karte, punkteAnzeige };
    });

    const start = Date.now();
    let fertig = false, gewarnt = false;
    const timer = setInterval(() => {
        if (!document.body.contains(leiste)) return clearInterval(timer);
        if (!minuten || fertig) return;
        const rest = minuten * 60 - Math.floor((Date.now() - start) / 1000);
        if (rest <= 0) {
            toast("⏰ Zeit ist um – die Klausur wird abgegeben.");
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
        api(`/api/klausur/${id}`, { punkte: summe, max, minuten: dauer, bloecke: [...bloecke.values()] }).catch(() => {});
        leiste.replaceChildren(el("b", {}, `Ergebnis: ${summe} / ${max} Punkte`), el("span", { style: { flex: 1 } }),
            el("a", { class: "btn sm", href: `#/fach/${id}/klausur` }, "Zur Übersicht"),
            el("button", { class: "btn primary sm", onclick: () => ctx.router() }, "Neue Probeklausur"));
        ergebnisBox.replaceChildren(el("div", { class: "card ergebnis-karte" },
            el("div", { class: "row" }, el("div", { class: "gross" }, `${Math.round(prozent)} %`),
                el("div", {}, el("div", {}, el("b", {}, `${summe} von ${max} Punkten`), ` in ${dauer} Minuten`),
                    el("div", { class: "muted" }, `Grobe Notenschätzung: ${note(prozent)} – nur zur Orientierung.`))),
            el("table", { class: "tabelle", style: { marginTop: "12px" } }, el("tr", {}, el("th", {}, "Block"), el("th", {}, "Punkte"), el("th", {}, "")),
                [...bloecke.values()].map((b) => el("tr", {}, el("td", { style: { textAlign: "left" } }, b.titel), el("td", {}, `${b.punkte} / ${+b.max.toFixed(1)}`),
                    el("td", {}, b.punkte < b.max && b.generator ? el("a", { href: `#/fach/${id}/ueben/${b.generator}` }, "gezielt üben") : b.punkte >= b.max ? "✓" : "")))),
            el("div", { class: "muted", style: { marginTop: "10px", fontSize: "13px" } }, "Unten siehst du bei jeder Aufgabe, was richtig war, und die Musterlösung.")));
        window.scrollTo({ top: 0, behavior: "smooth" });
    }
}
