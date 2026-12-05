// Blatt-Modus (Wochenblatt mit Status und Kreuzerl-Liste) und Fortschritts-Ampel.
import { aufgabeKarte } from "./aufgabe.js";
import { api, el, toast } from "./lib.js";

const STATUS = [["", "○ offen"], ["geloest", "✓ gelöst"], ["unsicher", "? unsicher"], ["vorrechnen", "✋ kann ich vorrechnen"]];
const TYP = { c: "⚙️ Code", selbst: "✍️ Beweis", automat: "🔁 Automat", regex: "🔤 Regex", schritte: "🧩 geführt", konvergenz: "📊 Konvergenz" };
const offeneBlaetter = new Set();
const heuteISO = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

/** Status einer Sheet-Aufgabe: von Hand gesetzt oder aus den Versuchen abgeleitet. */
export function status(d, a) {
    const hand = (d.statistik.blatt || {})[a.id];
    if (hand) return hand;
    const s = (d.statistik.aufgaben || {})[a.id];
    return s ? (s.richtig ? "geloest" : "versucht") : "";
}

function statusWahl(d, a, nachher) {
    const st = status(d, a);
    const sel = el("select", { class: "feld status-wahl " + (st || "offen"), title: "Status dieser Aufgabe" },
        [...STATUS, ...(st === "versucht" ? [["versucht", "… versucht"]] : [])].map(([v, t]) => el("option", { value: v }, t)));
    sel.value = st;
    sel.addEventListener("click", (e) => e.stopPropagation());
    sel.addEventListener("change", async () => {
        try {
            await api("/api/blatt-status", { fach: d.fach.id, aufgabe: a.id, status: sel.value });
            (d.statistik.blatt ||= {})[a.id] = sel.value;
            if (!sel.value) delete d.statistik.blatt[a.id];
            nachher && nachher();
        } catch (e) {
            toast(e.message);
        }
    });
    return sel;
}

function zaehlen(d, s) {
    const st = s.aufgaben.map((a) => status(d, a));
    return { n: st.length, fertig: st.filter((x) => x === "geloest" || x === "vorrechnen").length, kreuz: st.filter((x) => x === "vorrechnen").length,
        unsicher: st.filter((x) => x === "unsicher").length, st };
}

function terminText(iso) {
    if (!iso) return "";
    const tage = Math.round((new Date(iso + "T00:00") - new Date(heuteISO() + "T00:00")) / 864e5);
    const wann = tage > 1 ? `in ${tage} Tagen` : tage === 1 ? "morgen" : tage === 0 ? "heute" : "vorbei";
    return `📅 ${iso.slice(8, 10)}.${iso.slice(5, 7)}. (${wann})`;
}

function blattKarte(d, s, aktuell, neu) {
    const id = d.fach.id;
    const z = zaehlen(d, s);
    const naechste = s.aufgaben.find((a, i) => ["", "versucht", "unsicher"].includes(z.st[i]));
    const themen = [...new Set(s.aufgaben.map((a) => a.thema).filter(Boolean))];
    const extra = themen.map((t) => [t, d.generatoren.filter((g) => g.thema === t).map((g) => g.id)]).filter(([, g]) => g.length);
    const kreuze = s.aufgaben.map((a, i) => (z.st[i] === "vorrechnen" ? i + 1 : 0)).filter(Boolean);
    const det = el("details", { class: "card blatt" + (aktuell ? " aktuell" : ""), style: { marginBottom: "14px" } },
        el("summary", {},
            el("div", { class: "row" }, el("h3", { style: { margin: 0 } }, s.titel), aktuell ? el("span", { class: "pill fach" }, "aktuelles Blatt") : "",
                s.abgabe ? el("span", { class: "pill" }, terminText(s.abgabe)) : "",
                el("span", { style: { marginLeft: "auto" }, class: "muted" }, `${z.fertig}/${z.n} gelöst · ✋ ${z.kreuz}${z.unsicher ? ` · ? ${z.unsicher}` : ""}`)),
            el("div", { class: "progress", style: { marginTop: "10px" } }, el("i", { style: { width: `${(100 * z.fertig) / z.n}%` } }))),
        el("div", { class: "werkzeug", style: { marginTop: "12px", gap: "6px" } }, s.aufgaben.map((a, i) =>
            el("div", { class: "datei blatt-zeile " + (z.st[i] || "offen") },
                el("a", { href: `#/fach/${id}/sheets/${a.id}` }, el("b", {}, `${i + 1}. `), a.titel),
                el("span", { class: "pill" }, TYP[a.check?.typ] || "✓ Check"),
                el("span", { style: { flex: 1 } }), statusWahl(d, a, neu)))),
        el("div", { class: "row", style: { marginTop: "12px" } },
            naechste ? el("a", { class: "btn primary", href: `#/fach/${id}/sheets/${naechste.id}` }, z.fertig ? "Weiter mit der nächsten offenen" : "Blatt starten") : el("b", {}, "🎉 Blatt fertig!"),
            el("span", { class: "muted" }, kreuze.length ? `Kreuzerl-Liste: Aufgabe ${kreuze.join(", ")}` : "Noch nichts zum Ankreuzen – stell Aufgaben auf „✋ kann ich vorrechnen“."),
            s.quelle ? el("a", { class: "btn ghost sm", style: { marginLeft: "auto" }, href: `/api/material/${id}/datei/${s.quelle.replace(/^material\//, "")}`, target: "_blank" }, "📄 Angabe") : ""),
        extra.length ? el("div", { class: "row", style: { marginTop: "10px" } }, el("span", { class: "muted" }, "Passend dazu üben:"),
            extra.map(([t, g]) => el("a", { class: "btn sm", href: `#/fach/${id}/ueben/${g.join(",")}` }, `🎯 ${t}`))) : "");
    det.open = offeneBlaetter.has(s.datei) || (aktuell && !offeneBlaetter.has("-" + s.datei));
    det.addEventListener("toggle", () => {
        offeneBlaetter[det.open ? "add" : "delete"](s.datei);
        offeneBlaetter[det.open ? "delete" : "add"]("-" + s.datei);
    });
    return det;
}

export function blattTab(box, d, rest, ctx) {
    const id = d.fach.id;
    if (rest[0]) {
        for (const s of d.sheets) {
            const i = s.aufgaben.findIndex((a) => a.id === rest[0]);
            if (i < 0) continue;
            const a = s.aufgaben[i];
            const weiter = s.aufgaben[i + 1];
            const stat = (d.statistik.aufgaben || {})[a.id];
            const kopf = el("div", { class: "row", style: { marginBottom: "12px" } });
            const kopfNeu = () => kopf.replaceChildren(el("a", { class: "btn ghost sm", href: `#/fach/${id}/sheets` }, `← ${s.titel}`),
                el("span", { class: "muted" }, `Aufgabe ${i + 1} von ${s.aufgaben.length}`), el("span", { style: { flex: 1 } }), statusWahl(d, a, kopfNeu));
            kopfNeu();
            box.append(kopf, aufgabeKarte(a, {
                fach: id, quelle: "sheet", modell: ctx.modell, sperre: true, schonVersucht: !!stat || !!(d.statistik.blatt || {})[a.id],
                onNaechste: weiter ? () => (location.hash = `#/fach/${id}/sheets/${weiter.id}`) : () => (location.hash = `#/fach/${id}/sheets`),
                onErgebnis: (ok, aufgegeben) => {
                    if (aufgegeben) return;
                    const e = ((d.statistik.aufgaben ||= {})[a.id] ||= { versuche: 0, richtig: 0 });
                    e.versuche++;
                    e.richtig += ok ? 1 : 0;
                    kopfNeu();
                },
            }));
            return;
        }
        box.append(el("div", { class: "leer" }, "Aufgabe nicht gefunden."));
        return;
    }
    const neu = () => { box.replaceChildren(); blattTab(box, d, rest, ctx); };
    if (!d.sheets.length) box.append(el("div", { class: "leer" }, "Noch keine Sheet-Aufgaben. Lade Übungsblätter unter „Material“ hoch – Claude oder die lokale KI machen daraus Aufgaben."));
    // Neueste Blätter oben; „aktuell“ ist das Blatt mit dem nächsten Termin, sonst das neueste nicht fertige.
    const liste = [...d.sheets].reverse();
    const heute = heuteISO();
    const mitTermin = liste.filter((s) => s.abgabe && s.abgabe >= heute).sort((x, y) => x.abgabe.localeCompare(y.abgabe))[0];
    const aktuell = mitTermin || liste.find((s) => /blatt|sheet/i.test(s.datei) && zaehlen(d, s).fertig < s.aufgaben.length);
    if (aktuell) liste.sort((x, y) => (y === aktuell) - (x === aktuell));
    for (const s of liste) box.append(blattKarte(d, s, s === aktuell, neu));
    if (ctx.extra) box.append(ctx.extra());
}

// ---------------------------------------------------------------------------
// Fortschritt und Schwächen
// ---------------------------------------------------------------------------

/** Ampel für ein Thema: [klasse, text, rang] – rang klein = dringend. */
export function ampel(t) {
    if (!t || t.versuche < 3) return ["grau", "kaum geübt", 1];
    return t.quote >= 80 ? ["gruen", "sitzt", 3] : t.quote >= 50 ? ["gelb", "wackelt", 2] : ["rot", "üben!", 0];
}

export function ampelPunkte(themen) {
    const e = Object.entries(themen || {});
    if (!e.length) return "";
    return el("div", { class: "row", style: { gap: "5px", marginTop: "10px" } }, e.map(([n, t]) => el("i", { class: "ampel " + ampel(t)[0], title: `${n}: ${t.quote} % (${ampel(t)[1]})` })));
}

export function fehlerKnopf(d) {
    const f = d.statistik.fehler || { faellig: 0, gesamt: 0 };
    if (!f.gesamt) return "";
    return el("a", { class: "btn" + (f.faellig ? " warn" : ""), href: `#/fach/${d.fach.id}/ueben/fehler`, title: "Falsch gelöste Aufgaben kommen wieder, bis sie zweimal sitzen" },
        f.faellig ? `🔁 Fehler wiederholen (${f.faellig})` : `🔁 Fehler-Stapel (${f.gesamt}, später fällig)`);
}

export function fortschrittKarte(d) {
    const id = d.fach.id;
    const kl = d.fach.klausur;
    const namen = (kl && kl.themen) || d.fach.themen || [...new Set(d.generatoren.map((g) => g.thema))];
    const st = d.statistik.themen || {};
    const gens = (t) => d.generatoren.filter((g) => g.thema === t).map((g) => g.id);
    const link = (t) => (gens(t).length ? `#/fach/${id}/ueben/${gens(t).join(",")}` : `#/fach/${id}/quiz`);
    const zeilen = namen.map((n) => ({ n, t: st[n], a: ampel(st[n]) }));
    const reife = Math.round(zeilen.reduce((s, z) => s + (z.t && z.t.versuche >= 3 ? z.t.quote : 0), 0) / (zeilen.length || 1));
    const dran = [...zeilen].sort((x, y) => x.a[2] - y.a[2] || (x.t?.quote || 0) - (y.t?.quote || 0)).filter((z) => z.a[2] < 3).slice(0, 3);
    const karte = el("div", { class: "card", style: { marginTop: "16px", marginBottom: "16px" } },
        el("div", { class: "row" }, el("h3", { style: { margin: 0 } }, kl ? "🚦 Was kann ich schon für die Klausur?" : "🚦 Fortschritt nach Thema"),
            el("span", { style: { marginLeft: "auto" } }, el("b", {}, `${reife} %`), el("span", { class: "muted" }, kl ? " klausurreif" : " sicher"))),
        el("div", { class: "progress", style: { margin: "10px 0 12px" } }, el("i", { style: { width: `${reife}%` } })),
        dran.length ? el("div", { class: "row", style: { marginBottom: "10px" } }, el("b", {}, "Als Nächstes:"), fehlerKnopf(d),
            dran.map((z) => el("a", { class: "btn sm primary", href: link(z.n) }, `🎯 ${z.n}`))) : el("div", { style: { marginBottom: "10px" } }, "💪 Alle Themen sitzen – schreib eine Probeklausur."),
        el("div", { class: "werkzeug", style: { gap: "4px" } }, zeilen.map((z) => el("a", { class: "datei ampel-zeile", href: link(z.n) },
            el("i", { class: "ampel " + z.a[0] }), el("span", { style: { minWidth: "200px" } }, z.n),
            el("span", { class: "muted", style: { fontSize: "13px" } }, z.t ? `${z.t.quote} % der letzten ${z.t.letzte.length} · ${z.t.versuche} Aufgaben` : "noch nicht geübt"),
            el("span", { style: { marginLeft: "auto" }, class: "pill " + z.a[0] }, z.a[1])))));

    // Auswertung über alle Probeklausuren, je Block
    const ks = d.statistik.klausuren || [];
    if (kl && ks.length) {
        const bl = {};
        ks.forEach((k) => (k.bloecke || []).forEach((b) => {
            const e = (bl[b.titel] ||= { p: 0, m: 0 });
            e.p += b.punkte || 0;
            e.m += b.max || 0;
        }));
        const reihe = Object.entries(bl).filter(([, e]) => e.m).map(([t, e]) => [t, Math.round((100 * e.p) / e.m)]).sort((x, y) => x[1] - y[1]);
        const blockLink = (t) => {
            const b = (kl.bloecke || []).find((x) => x.titel === t);
            return b && b.generatoren ? `#/fach/${id}/ueben/${b.generatoren.join(",")}` : `#/fach/${id}/quiz`;
        };
        karte.append(el("h4", { style: { margin: "16px 0 4px" } }, `Probeklausuren (${ks.length}) – Punkte je Block`),
            el("div", { class: "muted", style: { fontSize: "13px", marginBottom: "8px" } }, "Verlauf: " + ks.map((k) => `${k.punkte}/${k.max}`).join(" → ") + " · schwächste Blöcke zuerst, Klick = gezielt üben"),
            el("div", { class: "werkzeug", style: { gap: "4px" } }, reihe.map(([t, q]) => el("a", { class: "datei ampel-zeile", href: blockLink(t) },
                el("i", { class: "ampel " + (q >= 80 ? "gruen" : q >= 50 ? "gelb" : "rot") }), el("span", { style: { minWidth: "200px" } }, t),
                el("div", { class: "progress", style: { flex: 1 } }, el("i", { style: { width: `${q}%` } })), el("b", { style: { minWidth: "48px", textAlign: "right" } }, `${q} %`)))));
    }
    return karte;
}
