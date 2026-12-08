// Aufgaben-Karte: Frage anzeigen, passende Eingabe bauen, prüfen, Tipps, Lösungsweg, KI-Feedback.
// Sonderformen: geführte Aufgaben in Teilschritten (Beweis-Trainer), Konvergenz-Trainer, Klausur-Modus.
import { anzeige as automatAnzeige, editor as automatEditor } from "./automat.js";
import { api, ausdruckVorschau, el, md, tex, toast } from "./lib.js";
import { VISUAL } from "./visual.js";

/**
 * @param {object} a  Aufgabe (vom Generator, aus einem Sheet oder eine Quizfrage)
 * @param {object} o  { fach, quelle: "generator"|"sheet"|"quiz"|"vorschau", modell: () => string, onNaechste, onErgebnis, klausur: bool }
 *
 * Im Klausur-Modus gibt es keine Knöpfe; die Karte bekommt karte.auswerten() → Promise<{anteil}>.
 */
export function aufgabeKarte(a, o) {
    const typ = (a.eingabe && a.eingabe.typ) || (a.check && a.check.typ) || "selbst";
    const karte = el("div", { class: "aufgabe card" + (o.klausur ? " klausur-modus" : "") });
    karte.append(el("div", { class: "kopf" },
        el("h2", {}, a.titel || "Aufgabe"),
        a.thema && el("span", { class: "pill" }, a.thema),
        a.quelle === "ki" && el("span", { class: "pill" }, "von der lokalen KI")),
        md(a.frage || "", "div", "frage"));
    if (a.tabelle_frage) karte.append(tabelle(a.tabelle_frage));
    if (a.automat) karte.append(automatAnzeige(a.automat));
    if (typ === "schritte") return schritteKarte(karte, a, o);
    if (typ === "konvergenz") return konvergenzKarte(karte, a, o);
    return einfacheKarte(karte, a, o, typ);
}

function pruefBody(a, o, antwort) {
    const klausur = o.klausur || undefined; // nur für die Auswertung: Versuch stammt aus einer Probeklausur
    if (o.quelle === "generator") return { generator: a.id, seed: a.seed, antwort, klausur };
    if (o.quelle === "quiz") return { fach: o.fach, quiz: a.id, antwort, klausur };
    return { fach: o.fach, aufgabe: a.id, antwort, klausur };
}

/** Gesamtergebnis einer geführten Aufgabe melden – mit den falschen Schritten für die Auswertung. */
function ergebnisMelden(a, o, richtig, fehler) {
    return api("/api/selbst", { fach: o.fach, aufgabe: a.id, seed: a.seed, thema: a.thema, richtig, fehler,
        quelle: o.quelle === "generator" ? "generator" : "sheet" }).catch(() => {});
}

const meldungBox = (r, extra = "") => {
    const klasse = r.eingabefehler ? "info" : r.richtig ? "ok" : "bad";
    const titel = r.eingabefehler ? "" : r.richtig ? "Richtig. " : "";
    return el("div", { class: `rueckmeldung ${klasse}`, style: { marginTop: "12px" } }, md(titel + (r.meldung || (r.richtig ? "" : "Leider nicht.")) + extra, "span"));
};

// ---------------------------------------------------------------------------
// Gemeinsamer Rahmen: Tipps, Lösung, KI-Feedback, Weiter
// ---------------------------------------------------------------------------

function rahmen(karte, a, o, cfg) {
    let tippNr = 0;
    const r = { geloest: false, loesungGezeigt: false, versucht: !!o.schonVersucht };
    const sperre = !!o.sperre && !o.klausur && !["schritte", "konvergenz"].includes(a.check?.typ);
    const altesErgebnis = o.onErgebnis;
    const marke = el("div", { class: "rand-marke", "aria-hidden": "true" });
    if (!o.klausur) karte.prepend(marke);
    o.onErgebnis = (...x) => {
        r.versucht = true;
        const [ok, aufgegeben] = x;
        // Korrektur am Rand: grüner Haken, rotes Kreuz – oder grauer Strich, wenn nur die Lösung angesehen wurde
        marke.className = "rand-marke " + (ok ? "ok" : aufgegeben ? "gesehen" : "bad");
        marke.innerHTML = ok ? '<svg viewBox="0 0 36 36"><path d="M7 19 L15 27 L30 8"/></svg>'
            : aufgegeben ? '<svg viewBox="0 0 36 36"><path d="M8 18 L28 18"/></svg>'
                : '<svg viewBox="0 0 36 36"><path d="M9 9 L27 27"/><path d="M27 9 L9 27"/></svg>';
        if (!ok && !aufgegeben) {
            const ziel = karte.querySelector(".antwort") || karte;
            ziel.classList.remove("wackeln");
            void ziel.offsetWidth;
            ziel.classList.add("wackeln");
        }
        altesErgebnis && altesErgebnis(...x);
    };
    const darfLoesung = () => {
        if (!sperre || r.versucht || r.geloest) return true;
        const tipps = a.tipps || [];
        if (tipps.length && tippNr >= tipps.length) return true;
        let text = "";
        try { text = cfg.hole(); } catch { text = ""; }
        return !!cfg.selbst && typeof text === "string" && text.trim().length >= 20;
    };
    const rueck = el("div");
    const ausgabeBox = el("div");
    const tippBox = el("div", { class: "werkzeug" });
    const loesungBox = el("div");
    const pruefenBtn = cfg.pruefenText ? el("button", { class: "btn primary", type: "button", onclick: cfg.onPruefen }, cfg.pruefenText) : null;
    const tippBtn = el("button", { class: "btn", type: "button", onclick: tipp, hidden: !(a.tipps || []).length }, `Tipp (${(a.tipps || []).length})`);
    const loesungBtn = el("button", { class: "btn ghost", type: "button", onclick: () => zeigeLoesung(), hidden: cfg.ohneLoesungBtn }, sperre && !r.versucht ? "Lösung (erst versuchen)" : "Lösung anzeigen");
    const kiBtn = el("button", { class: "btn ghost", type: "button", onclick: kiFeedback, title: "Die lokale KI schaut sich deinen Ansatz an" }, "KI-Feedback");
    const weiterBtn = el("button", { class: "btn", type: "button", onclick: () => o.onNaechste && o.onNaechste(), hidden: !o.onNaechste }, "Nächste Aufgabe");
    const vis = a.visual && VISUAL[a.visual.werkzeug];
    const visBox = el("div", { class: "vis-inline", hidden: true });
    const visBtn = vis && !o.klausur ? el("button", { class: "btn ghost", type: "button", title: "Die Folge interaktiv ansehen", onclick: () => {
        if (!visBox.firstChild) visBox.append(vis.baue(a.visual));
        visBox.hidden = !visBox.hidden;
        visBtn.classList.toggle("aktiv", !visBox.hidden);
    } }, vis.titel + " ansehen") : null;
    if (!o.klausur) {
        karte.append(el("div", { class: "row", style: { marginTop: "14px" } }, pruefenBtn, tippBtn, loesungBtn, kiBtn, visBtn, el("span", { style: { flex: 1 } }), weiterBtn));
    }
    karte.append(rueck, ausgabeBox, tippBox, visBox, loesungBox);

    function tipp() {
        const tipps = a.tipps || [];
        if (tippNr >= tipps.length) return toast("Keine weiteren Tipps – schau dir den Lösungsweg an.");
        tippBox.append(el("div", { class: "tipp", style: { marginTop: "10px" } }, md(`**Tipp ${tippNr + 1}:** ${tipps[tippNr]}`, "span")));
        tippNr++;
        tippBtn.textContent = tippNr < tipps.length ? `Noch ein Tipp (${tipps.length - tippNr})` : "Keine Tipps mehr";
    }

    function zeigeLoesung(still = false) {
        if (r.loesungGezeigt) return;
        if (!still && !darfLoesung()) {
            return toast(cfg.selbst ? "Erst selbst versuchen: Schreib deinen Ansatz hin (ein, zwei Sätze) oder nutze die Tipps – dann geht die Lösung auf."
                : "Erst selbst versuchen: Prüf eine Antwort oder nutze alle Tipps – dann geht die Lösung auf.");
        }
        r.loesungGezeigt = true;
        const box = el("div", { class: "loesung", style: { marginTop: "14px" } }, el("b", {}, "Lösung"), md(a.loesung || "", "div"));
        if (a.loesung_automat) box.append(automatAnzeige(a.loesung_automat));
        if (a.tabelle) box.append(tabelle(a.tabelle));
        const schritte = a.schritte || [];
        if (schritte.length) {
            box.append(el("div", { class: "muted", style: { marginTop: "10px" } }, "Rechenweg"));
            schritte.forEach((s, i) => box.append(el("div", { class: "schritt" }, el("span", { class: "nr" }, `Schritt ${i + 1}`), s.text && md(s.text, "div"), s.tex && tex(s.tex))));
        }
        if (cfg.selbst && !o.klausur) {
            box.append(el("div", { class: "row", style: { marginTop: "12px" } },
                el("span", { class: "muted" }, "Wie lief's?"),
                el("button", { class: "btn ok sm", onclick: () => selbst(true) }, "Konnte ich"),
                el("button", { class: "btn bad sm", onclick: () => selbst(false) }, "Noch nicht")));
        }
        loesungBox.replaceChildren(box);
        if (!r.geloest && !cfg.selbst && !still) {
            o.onErgebnis && o.onErgebnis(false, true);
            cfg.onAufgegeben && cfg.onAufgegeben();
        }
    }

    async function selbst(ok) {
        await api("/api/selbst", { fach: o.fach, aufgabe: a.id, seed: a.seed, thema: a.thema, richtig: ok, selbst: true,
            quelle: o.quelle === "generator" ? "generator" : "sheet" }).catch(() => {});
        toast(ok ? "Stark – weiter so!" : "Gut, dass du es merkst – die Aufgabe kommt wieder dran.");
        if (o.onNaechste) o.onNaechste();
    }

    async function kiFeedback() {
        const modell = o.modell && o.modell();
        if (!modell) return toast("Wähle unten links ein KI-Modell (Ollama).");
        const roh = cfg.hole();
        const versuch = typeof roh === "string" ? roh : JSON.stringify(roh);
        if (!versuch.trim() || versuch === "[]") return toast("Schreib zuerst deinen Ansatz bzw. deine Antwort hin.");
        const box = el("div", { class: "rueckmeldung info", style: { marginTop: "14px" } }, "Die KI schaut sich deinen Ansatz an …");
        rueck.replaceChildren(box);
        try {
            const body = { fach: o.fach, versuch, modell, ...(o.quelle === "generator" ? { generator: a.id, seed: a.seed } : { aufgabe: a.id }) };
            const res = await api("/api/ki/feedback", body);
            box.replaceChildren(md("**KI-Feedback:** " + res.feedback, "div"));
        } catch (e) {
            box.className = "rueckmeldung bad";
            box.textContent = e.message;
        }
    }

    function geloestMarkieren(automatischLoesung = false) {
        r.geloest = true;
        weiterBtn.classList.add("primary");
        if (o.onNaechste) weiterBtn.focus();
        if (automatischLoesung) zeigeLoesung(true);
        else if (!r.loesungGezeigt && (a.schritte || []).length) loesungBtn.textContent = "Lösungsweg ansehen";
    }

    return { rueck, ausgabeBox, pruefenBtn, weiterBtn, loesungBtn, zeigeLoesung, geloestMarkieren, zustand: r };
}

// ---------------------------------------------------------------------------
// Normale Aufgaben
// ---------------------------------------------------------------------------

function einfacheKarte(karte, a, o, typ) {
    const istC = a.check?.typ === "c";
    const istSelbst = a.check?.typ === "selbst";
    const antwortBox = el("div", { class: "antwort" });
    karte.append(antwortBox);
    const hole = baueFeld(antwortBox, { ...(a.eingabe || {}), typ, vorlage: a.vorlage, optionen: a.eingabe?.optionen || a.optionen }, a.check || {},
        { onAuto: o.klausur ? null : () => pruefen(), onStrgEnter: () => pruefen(), fokus: !o.klausur });
    const ui = rahmen(karte, a, o, {
        pruefenText: istC ? "▶ Tests ausführen" : istSelbst ? "Lösung zeigen" : "Prüfen", onPruefen: () => pruefen(),
        ohneLoesungBtn: istSelbst, selbst: istSelbst, hole,
    });

    karte.addEventListener("keydown", (e) => {
        if (o.klausur || e.key !== "Enter" || e.shiftKey || e.target.tagName === "TEXTAREA" || e.target.closest(".CodeMirror")) return;
        e.preventDefault();
        if (ui.zustand.geloest && o.onNaechste) o.onNaechste();
        else pruefen();
    });

    async function pruefen() {
        if (istSelbst) return ui.zeigeLoesung();
        if (ui.pruefenBtn) ui.pruefenBtn.disabled = true;
        if (istC) ui.ausgabeBox.replaceChildren(el("div", { class: "ausgabe muted" }, "Kompiliere und teste …"));
        try {
            const r = await api("/api/pruefen", pruefBody(a, o, hole()));
            zeigeErgebnis(r);
            if (!r.eingabefehler) o.onErgebnis && o.onErgebnis(r.richtig);
            return r;
        } catch (e) {
            ui.rueck.replaceChildren(el("div", { class: "rueckmeldung bad" }, e.message));
            return { richtig: false, eingabefehler: true, meldung: e.message };
        } finally {
            if (ui.pruefenBtn) ui.pruefenBtn.disabled = false;
        }
    }

    function zeigeErgebnis(r) {
        ui.rueck.replaceChildren(meldungBox(r));
        if (r.c) ui.ausgabeBox.replaceChildren(cAusgabe(r.c));
        if (r.richtig) ui.geloestMarkieren();
        if (typ === "auswahl" && !r.eingabefehler) {
            const richtig = new Set(a.check?.richtig || []);
            antwortBox.querySelectorAll(".option").forEach((b, i) => {
                b.classList.toggle("richtig", r.richtig && b.classList.contains("gewaehlt"));
                b.classList.toggle("falsch", !r.richtig && b.classList.contains("gewaehlt") && !richtig.has(i));
            });
        }
    }

    karte.auswerten = async () => {
        antwortBox.querySelectorAll("input, textarea, button, select").forEach((x) => (x.disabled = true));
        if (istSelbst) {
            ui.zeigeLoesung(true);
            return { anteil: 0, selbst: true };
        }
        const r = await pruefen();
        ui.zeigeLoesung(true);
        return { anteil: r.richtig ? 1 : 0 };
    };
    return karte;
}

// ---------------------------------------------------------------------------
// Geführte Aufgaben in Teilschritten (Beweis-Trainer)
// ---------------------------------------------------------------------------

function schritteKarte(karte, a, o) {
    const teile = a.teile || [];
    const checks = a.check?.teile || [];
    let aktiv = 0, fehler = 0;
    const getter = [], boxen = [], falsch = [];
    const liste = el("div", { class: "teile" });
    karte.append(liste);

    teile.forEach((t, i) => {
        const feld = el("div", { class: "antwort" });
        const rueck = el("div");
        const box = el("div", { class: "teil" + (!o.klausur && i > 0 ? " gesperrt" : "") },
            el("div", { class: "teil-kopf" }, el("span", { class: "teil-nr" }, String(i + 1)), md(t.frage, "div", "teil-frage")), feld);
        getter[i] = baueFeld(feld, t.eingabe || {}, checks[i] || {}, { onAuto: o.klausur ? null : () => pruefeTeil(i), fokus: !o.klausur && i === 0 });
        if (!o.klausur) {
            box.append(el("div", { class: "row", style: { marginTop: "8px" } },
                el("button", { class: "btn primary sm", type: "button", onclick: () => pruefeTeil(i) }, "Prüfen"),
                el("button", { class: "btn ghost sm", type: "button", onclick: () => teilZeigen(i) }, "Diesen Schritt zeigen")));
        }
        box.append(rueck);
        box._rueck = rueck;
        box.addEventListener("keydown", (e) => {
            if (o.klausur || e.key !== "Enter" || e.shiftKey || e.target.tagName === "TEXTAREA") return;
            e.preventDefault();
            pruefeTeil(i);
        });
        boxen.push(box);
        liste.append(box);
    });

    const hole = () => getter.map((g) => g());
    const ui = rahmen(karte, a, o, { hole, onAufgegeben: () => { aktiv = teile.length; boxen.forEach((b) => b.classList.remove("gesperrt")); } });
    const fertigBox = el("div");
    karte.insertBefore(fertigBox, ui.rueck);

    function weiterschalten(i) {
        const box = boxen[i];
        box.classList.add("erledigt");
        box.querySelectorAll("input, textarea, button.option, select").forEach((x) => (x.disabled = true));
        box.querySelectorAll(".row .btn").forEach((x) => x.remove());
        aktiv = i + 1;
        if (aktiv < teile.length) {
            boxen[aktiv].classList.remove("gesperrt");
            setTimeout(() => boxen[aktiv].querySelector("input, textarea, .option")?.focus(), 50);
            boxen[aktiv].scrollIntoView({ behavior: "smooth", block: "nearest" });
        } else {
            fertig();
        }
    }

    async function pruefeTeil(i) {
        if (i !== aktiv) return;
        try {
            const r = await api("/api/pruefen", pruefBody(a, o, { teil: i, antwort: getter[i]() }));
            const erkl = r.richtig && teile[i].erklaerung ? "\n\n" + teile[i].erklaerung : "";
            boxen[i]._rueck.replaceChildren(meldungBox(r, erkl));
            if (r.eingabefehler) return;
            if (r.richtig) weiterschalten(i);
            else { fehler++; falsch.push({ teil: i, antwort: getter[i]() }); }
        } catch (e) {
            boxen[i]._rueck.replaceChildren(el("div", { class: "rueckmeldung bad" }, e.message));
        }
    }

    function teilZeigen(i) {
        if (i !== aktiv) return;
        fehler++;
        falsch.push({ teil: i, gezeigt: true });
        boxen[i]._rueck.replaceChildren(el("div", { class: "rueckmeldung info", style: { marginTop: "12px" } },
            md("**Lösung dieses Schritts:** " + (teile[i].loesung || "–") + (teile[i].erklaerung ? "\n\n" + teile[i].erklaerung : ""), "span")));
        weiterschalten(i);
    }

    function fertig() {
        const ok = fehler === 0;
        fertigBox.replaceChildren(el("div", { class: `rueckmeldung ${ok ? "ok" : "info"}`, style: { marginTop: "14px" } },
            ok ? "Alle Schritte auf Anhieb richtig – der Beweis steht." : `Geschafft (${fehler} Fehlversuch${fehler === 1 ? "" : "e"} bzw. gezeigte Schritte). Unten der komplette Beweis zum Vergleich.`));
        ergebnisMelden(a, o, ok, falsch);
        o.onErgebnis && o.onErgebnis(ok);
        ui.geloestMarkieren(true);
    }

    karte.auswerten = async () => {
        liste.querySelectorAll("input, textarea, button, select").forEach((x) => (x.disabled = true));
        const r = await api("/api/pruefen", pruefBody(a, o, { alle: hole() })).catch((e) => ({ teile: [], meldung: e.message, anteil: 0 }));
        (r.teile || []).forEach((t, i) => {
            const zusatz = t.richtig ? "" : "\n\n**Richtig wäre:** " + (teile[i].loesung || "–");
            boxen[i]._rueck.replaceChildren(meldungBox(t, zusatz));
        });
        ui.zeigeLoesung(true);
        return { anteil: r.anteil || 0 };
    };
    return karte;
}

// ---------------------------------------------------------------------------
// Konvergenz-Trainer: Kriterium wählen → Kenngröße → Ergebnis
// ---------------------------------------------------------------------------

function konvergenzKarte(karte, a, o) {
    const kriterien = a.eingabe?.kriterien || [];
    const ergebnisse = a.eingabe?.ergebnisse || [];
    let gewaehlt = null, fehler = 0;
    const falsch = [];
    const phase1 = el("div", { class: "teil" }, el("div", { class: "teil-kopf" }, el("span", { class: "teil-nr" }, "1"), el("b", {}, "Welches Kriterium wendest du an?")));
    const phase2 = el("div", { class: "teil gesperrt" }, el("div", { class: "teil-kopf" }, el("span", { class: "teil-nr" }, "2"), el("b", {}, "Kenngröße ausrechnen")));
    const phase3 = el("div", { class: "teil gesperrt" }, el("div", { class: "teil-kopf" }, el("span", { class: "teil-nr" }, "3"), el("b", {}, "Ergebnis")));
    karte.append(el("div", { class: "teile" }, phase1, phase2, phase3));

    if (o.klausur) return konvergenzKlausur(karte, a, o, kriterien, ergebnisse, phase1, phase2, phase3);

    const r1 = el("div"), r2 = el("div"), r3 = el("div");
    const knoepfe = el("div", { class: "kriterien" });
    phase1.append(knoepfe, r1);
    kriterien.forEach((k) => {
        const b = el("button", { class: "option", type: "button" }, k.name);
        b.addEventListener("click", async () => {
            if (gewaehlt) return;
            const r = await api("/api/pruefen", pruefBody(a, o, { schritt: "kriterium", kriterium: k.id }));
            if (r.richtig) {
                gewaehlt = k.id;
                b.classList.add("richtig");
                knoepfe.querySelectorAll(".option").forEach((x) => (x.disabled = true));
                r1.replaceChildren(meldungBox(r));
                zeigePhase2(r.frage);
            } else {
                fehler++;
                falsch.push({ schritt: "kriterium", antwort: k.id });
                b.classList.add("falsch");
                b.disabled = true;
                r1.replaceChildren(el("div", { class: "rueckmeldung bad", style: { marginTop: "12px" } }, md(r.meldung || "Passt hier nicht.", "span"),
                    el("div", { class: "muted", style: { fontSize: "13px", marginTop: "4px" } }, "Wähle ein anderes Kriterium.")));
            }
        });
        knoepfe.append(b);
    });

    function zeigePhase2(frage) {
        phase2.classList.remove("gesperrt");
        const feld = el("div", { class: "antwort" });
        const hole = baueFeld(feld, { typ: "zahl" }, {}, { fokus: true });
        const pruefe = async () => {
            const r = await api("/api/pruefen", pruefBody(a, o, { schritt: "wert", kriterium: gewaehlt, wert: hole() }));
            r2.replaceChildren(meldungBox(r));
            if (r.eingabefehler) return;
            if (r.richtig) {
                feld.querySelectorAll("input").forEach((x) => (x.disabled = true));
                knopfReihe.remove();
                zeigePhase3();
            } else { fehler++; falsch.push({ schritt: "wert", antwort: hole() }); }
        };
        const knopfReihe = el("div", { class: "row", style: { marginTop: "8px" } },
            el("button", { class: "btn primary sm", type: "button", onclick: pruefe }, "Prüfen"),
            el("button", { class: "btn ghost sm", type: "button", onclick: () => { fehler++; falsch.push({ schritt: "wert", gezeigt: true }); const k = a.check?.kriterien?.[gewaehlt] || {};
                r2.replaceChildren(el("div", { class: "rueckmeldung info", style: { marginTop: "12px" } },
                    md("**Richtig wäre:** $" + (k.wert_tex || k.bereich_tex || k.wert || "") + "$" + (k.nach_wert ? "\n\n" + k.nach_wert : ""), "span")));
                feld.querySelectorAll("input").forEach((x) => (x.disabled = true)); knopfReihe.remove(); zeigePhase3(); } }, "Zeigen"));
        feld.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); pruefe(); } });
        phase2.append(md(frage || "Berechne die passende Kenngröße.", "div", "teil-frage"), feld, knopfReihe, r2);
    }

    function zeigePhase3() {
        phase3.classList.remove("gesperrt");
        const box = el("div", { class: "auswahl" });
        ergebnisse.forEach((e) => {
            const b = el("button", { class: "option", type: "button" }, e.name);
            b.addEventListener("click", async () => {
                const r = await api("/api/pruefen", pruefBody(a, o, { schritt: "ergebnis", ergebnis: e.id }));
                if (r.richtig) {
                    b.classList.add("richtig");
                    box.querySelectorAll(".option").forEach((x) => (x.disabled = true));
                    r3.replaceChildren(el("div", { class: "rueckmeldung ok", style: { marginTop: "12px" } }, fehler ? `Richtig. (${fehler} Fehlversuch${fehler === 1 ? "" : "e"} unterwegs)` : "Komplett richtig!"));
                    ergebnisMelden(a, o, fehler === 0, falsch);
                    o.onErgebnis && o.onErgebnis(fehler === 0);
                    ui.geloestMarkieren(true);
                } else {
                    fehler++;
                    falsch.push({ schritt: "ergebnis", antwort: e.id });
                    b.classList.add("falsch");
                    b.disabled = true;
                    r3.replaceChildren(meldungBox({ ...r, meldung: "Das stimmt nicht – überlege nochmal, was dein Kriterium aussagt." }));
                }
            });
            box.append(b);
        });
        phase3.append(box, r3);
        phase3.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    const ui = rahmen(karte, a, o, { hole: () => ({ kriterium: gewaehlt }), onAufgegeben: () => { gewaehlt = gewaehlt || "x"; } });
    return karte;
}

function konvergenzKlausur(karte, a, o, kriterien, ergebnisse, phase1, phase2, phase3) {
    phase2.classList.remove("gesperrt");
    phase3.classList.remove("gesperrt");
    const wahl = el("select", { class: "feld" }, el("option", { value: "" }, "Kriterium wählen …"), kriterien.map((k) => el("option", { value: k.id }, k.name)));
    const wert = el("input", { class: "feld", placeholder: "z. B. 1/2, 0, oo, e^(-1), Vergleichs-p oder Wert der Reihe", autocomplete: "off" });
    const ergebnis = el("select", { class: "feld" }, el("option", { value: "" }, "Ergebnis wählen …"), ergebnisse.map((e) => el("option", { value: e.id }, e.name)));
    const r1 = el("div"), r2 = el("div"), r3 = el("div");
    phase1.append(wahl, r1);
    phase2.append(el("div", { class: "muted", style: { fontSize: "13px", margin: "4px 0 6px" } }, "Die Kenngröße deines Kriteriums: q, Grenzwert, Vergleichs-p oder Wert der Reihe."), wert, r2);
    phase3.append(ergebnis, r3);
    const ui = rahmen(karte, a, o, { hole: () => ({}) });
    karte.auswerten = async () => {
        [wahl, wert, ergebnis].forEach((x) => (x.disabled = true));
        const r = await api("/api/pruefen", pruefBody(a, o, { kriterium: wahl.value, wert: wert.value || "?", ergebnis: ergebnis.value })).catch((e) => ({ teile: [], anteil: 0, meldung: e.message }));
        [r1, r2, r3].forEach((box, i) => r.teile?.[i] && box.replaceChildren(meldungBox(r.teile[i])));
        ui.zeigeLoesung(true);
        return { anteil: r.anteil || 0 };
    };
    return karte;
}

// ---------------------------------------------------------------------------
// Eingabefelder
// ---------------------------------------------------------------------------

function einfuegen(inp, text) {
    const s = inp.selectionStart ?? inp.value.length, e = inp.selectionEnd ?? inp.value.length;
    inp.value = inp.value.slice(0, s) + text + inp.value.slice(e);
    inp.focus();
    inp.setSelectionRange(s + text.length, s + text.length);
    inp.dispatchEvent(new Event("input"));
}

/**
 * Baut ein Eingabefeld in box und gibt eine Funktion zurück, die die Antwort liefert.
 * ctx: { onAuto: bei Einfachauswahl sofort prüfen, onStrgEnter (C-Editor), fokus }
 */
export function baueFeld(box, eingabe, check, ctx = {}) {
    const typ = eingabe.typ || check.typ || "selbst";
    const fokus = (x) => ctx.fokus && setTimeout(() => x.focus(), 50);
    if (typ === "c" || check.typ === "c") {
        const wrap = el("div", { class: "c-editor" });
        box.append(wrap);
        const cm = window.CodeMirror(wrap, {
            value: eingabe.vorlage || "", mode: "text/x-csrc", lineNumbers: true, indentUnit: 4, matchBrackets: true, autoCloseBrackets: true,
            extraKeys: { "Ctrl-Enter": () => ctx.onStrgEnter && ctx.onStrgEnter(), Tab: (c) => c.replaceSelection("    ") },
        });
        setTimeout(() => cm.refresh(), 0);
        box.append(el("div", { class: "muted", style: { fontSize: "13px" } }, "Tipp: Strg+Enter führt die Tests aus. Speicherfehler und Lecks findet AddressSanitizer."));
        return () => cm.getValue();
    }
    if (typ === "selbst" || typ === "text" || check.typ === "selbst") {
        const ta = el("textarea", { class: "feld", placeholder: "Dein Lösungsversuch (für das KI-Feedback und zum Vergleichen) …" });
        box.append(ta);
        return () => ta.value;
    }
    if (typ === "zahl") {
        const inp = el("input", { class: "feld", placeholder: eingabe.hinweis || "z. B. 3/4, -2, sqrt(2), e^(-1), oo", autocomplete: "off", spellcheck: "false" });
        box.append(el("label", {}, eingabe.label || "Antwort", inp));
        fokus(inp);
        return () => inp.value;
    }
    if (typ === "menge") {
        const inp = el("input", { class: "feld", placeholder: "Werte mit Komma trennen, z. B. 2, -3", autocomplete: "off" });
        box.append(el("label", {}, "Antwort (Reihenfolge egal)", inp));
        fokus(inp);
        return () => inp.value;
    }
    if (typ === "vektor") {
        const n = eingabe.labels?.length || check.werte?.length || 2;
        const labels = eingabe.labels || Array.from({ length: n }, (_, i) => `${i + 1}`);
        const inputs = labels.map((l) => el("input", { class: "feld", autocomplete: "off", "aria-label": l }));
        box.append(el("div", { class: "vektor-felder" }, labels.map((l, i) => el("label", {}, l, inputs[i]))));
        fokus(inputs[0]);
        return () => inputs.map((i) => i.value.trim() || "?").join("; ");
    }
    if (typ === "matrix" || typ === "matrizen") {
        const namen = typ === "matrizen" ? (eingabe.namen || Object.keys(check.matrizen || {})) : [null];
        const getter = {};
        const zeile = el("div", { class: "row", style: { gap: "24px", alignItems: "flex-start" } });
        for (const name of namen) {
            const vorlage = name ? check.matrizen?.[name] : check.werte;
            const z = eingabe.zeilen || vorlage?.length || 2, s = eingabe.spalten || vorlage?.[0]?.length || 2;
            const grid = el("div", { class: "matrix-feld", style: { gridTemplateColumns: `repeat(${s}, auto)` } });
            const zellen = [];
            for (let i = 0; i < z; i++) {
                zellen.push([]);
                for (let j = 0; j < s; j++) {
                    const inp = el("input", { class: "feld", autocomplete: "off", "aria-label": `${name || "A"}[${i + 1},${j + 1}]` });
                    zellen[i].push(inp);
                    grid.append(inp);
                }
            }
            getter[name || "_"] = () => zellen.map((r) => r.map((c) => c.value.trim() || "?"));
            zeile.append(el("div", {}, name && el("div", { class: "muted", style: { marginBottom: "4px" } }, `${name} =`), grid));
        }
        box.append(zeile, el("div", { class: "muted", style: { fontSize: "13px" } }, "Brüche als 3/4 eingeben."));
        return () => (typ === "matrizen" ? Object.fromEntries(namen.map((n) => [n, getter[n]()])) : getter._());
    }
    if (typ === "ausdruck") {
        const inp = el("input", { class: "feld", placeholder: eingabe.hinweis || "z. B. 2x*cos(x^2) + e^x", autocomplete: "off", spellcheck: "false" });
        const vorschau = el("div", { class: "vorschau" });
        inp.addEventListener("input", () => {
            const t = ausdruckVorschau(inp.value.replace(/\beps\b/g, "epsilon"));
            vorschau.replaceChildren(t === null ? el("span", {}, "…") : tex(t, false));
        });
        box.append(el("label", {}, "Term", inp), vorschau,
            el("div", { class: "muted", style: { fontSize: "13px" } }, "Schreibweise: x^2, 3x, n(n+1)/2, (n+1)!, sqrt(x), e^(2x), ln(x), eps für ε. Mathematisch gleiche Terme zählen als richtig."));
        fokus(inp);
        return () => inp.value;
    }
    if (typ === "intervall") {
        const inp = el("input", { class: "feld", placeholder: "z. B. (-oo, -2) ∪ (3, oo)  oder  [-2; 0] ∪ {1}", autocomplete: "off", spellcheck: "false" });
        const knopf = (t, ins) => el("button", { class: "btn sm", type: "button", onclick: () => einfuegen(inp, ins) }, t);
        box.append(el("label", {}, "Lösungsmenge", inp),
            el("div", { class: "row" }, knopf("∪", " ∪ "), knopf("−∞", "-oo"), knopf("∞", "oo"), knopf("{ }", "{}"), knopf("∅", "∅"), knopf("ℝ", "R"),
                el("span", { class: "muted", style: { fontSize: "13px" } }, "Offen: ( ) bzw. ] [, geschlossen: [ ]. Einzelne Punkte als {1}.")));
        fokus(inp);
        return () => inp.value;
    }
    if (typ === "logik") {
        const inp = el("input", { class: "feld", placeholder: "z. B. (A ∧ B) ∨ (¬A ∧ C)", autocomplete: "off", spellcheck: "false" });
        const knopf = (t) => el("button", { class: "btn sm", type: "button", onclick: () => einfuegen(inp, t === "(" || t === ")" ? t : ` ${t} `.replace(/^ ¬ $/, "¬")) }, t);
        box.append(el("label", {}, "Formel", inp), el("div", { class: "row" }, ["¬", "∧", "∨", "→", "↔", "(", ")"].map(knopf),
            el("span", { class: "muted", style: { fontSize: "13px" } }, "Tastatur geht auch: ! & | -> <->")));
        fokus(inp);
        return () => inp.value;
    }
    if (typ === "bloecke") {
        const pool = el("div", { class: "bloecke pool" });
        const ziel = el("div", { class: "bloecke ziel" });
        let zieh = null;
        const leer = () => ziel.classList.toggle("leer", !ziel.querySelector(".block"));
        (eingabe.bloecke || []).forEach((b) => {
            const k = el("div", { class: "block", draggable: "true", tabindex: "0", title: "Klicken zum Verschieben, ziehen zum Sortieren, ↑/↓ zum Umsortieren" });
            k.dataset.id = b.id;
            k.append(el("span", { class: "griff" }, "⠿"), md(b.text, "span"));
            const wechsel = () => { (k.parentElement === pool ? ziel : pool).append(k); leer(); k.focus(); };
            k.addEventListener("click", wechsel);
            k.addEventListener("dragstart", (e) => { zieh = k; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", b.id); setTimeout(() => k.classList.add("zieht")); });
            k.addEventListener("dragend", () => { k.classList.remove("zieht"); zieh = null; leer(); });
            k.addEventListener("keydown", (e) => {
                if (e.key === " ") { e.preventDefault(); return wechsel(); }
                if (k.parentElement !== ziel) return;
                if (e.key === "ArrowUp" && k.previousElementSibling) { e.preventDefault(); k.previousElementSibling.before(k); k.focus(); }
                if (e.key === "ArrowDown" && k.nextElementSibling) { e.preventDefault(); k.nextElementSibling.after(k); k.focus(); }
            });
            pool.append(k);
        });
        [pool, ziel].forEach((z) => z.addEventListener("dragover", (e) => {
            if (!zieh) return;
            e.preventDefault();
            const nach = [...z.querySelectorAll(".block:not(.zieht)")].find((x) => { const r = x.getBoundingClientRect(); return e.clientY < r.top + r.height / 2; });
            nach ? nach.before(zieh) : z.append(zieh);
            leer();
        }));
        leer();
        box.append(el("div", { class: "muted", style: { marginBottom: "8px" } }, "Baustein anklicken (oder ziehen), um ihn in den Beweis zu legen. Im Beweis: ziehen oder ↑/↓ zum Umsortieren, Klick legt ihn zurück."),
            el("div", { class: "bloecke-wrap" }, el("div", {}, el("div", { class: "bloecke-titel" }, "Bausteine"), pool), el("div", {}, el("div", { class: "bloecke-titel" }, "Dein Beweis"), ziel)));
        return () => [...ziel.querySelectorAll(".block")].map((x) => x.dataset.id);
    }
    if (typ === "auswahl") {
        const mehrfach = !!eingabe.mehrfach || (check.richtig || []).length > 1;
        const gewaehlt = new Set();
        const auswahl = el("div", { class: "auswahl" });
        (eingabe.optionen || []).forEach((opt, i) => {
            const b = el("button", { class: "option", type: "button" });
            const kreuz = el("span", { class: "kreuzerl", "aria-hidden": "true" });
            kreuz.innerHTML = `<b>${i < 9 ? i + 1 : ""}</b><svg viewBox="0 0 20 20"><path d="M4 4 L16 16"/><path d="M16 4 L4 16"/></svg>`;
            b.append(kreuz, md(opt, "span"));
            b.addEventListener("click", () => {
                if (!mehrfach) { gewaehlt.clear(); auswahl.querySelectorAll(".option").forEach((x) => x.classList.remove("gewaehlt")); }
                gewaehlt.has(i) ? gewaehlt.delete(i) : gewaehlt.add(i);
                b.classList.toggle("gewaehlt", gewaehlt.has(i));
                if (!mehrfach && ctx.onAuto) ctx.onAuto();
            });
            auswahl.append(b);
        });
        box.append(mehrfach ? el("div", { class: "muted" }, "Mehrere Antworten möglich – dann „Prüfen“.") : "", auswahl);
        return () => [...gewaehlt];
    }
    if (typ === "felder") {
        const felder = eingabe.felder || Object.keys(check.felder || {}).map((n) => ({ name: n, label: n }));
        const inputs = {};
        const wrap = el("div", { class: "werkzeug" });
        for (const f of felder) {
            inputs[f.name] = el("input", { class: "feld", autocomplete: "off", spellcheck: "false" });
            wrap.append(el("label", {}, f.label, inputs[f.name]));
        }
        box.append(wrap);
        fokus(Object.values(inputs)[0]);
        return () => Object.fromEntries(Object.entries(inputs).map(([k, v]) => [k, v.value]));
    }
    if (typ === "regex") {
        const inp = el("input", { class: "feld", placeholder: "z. B. (a|b)*ab", autocomplete: "off", spellcheck: "false" });
        const vorschau = el("div", { class: "vorschau" });
        let timer;
        inp.addEventListener("input", () => {
            clearTimeout(timer);
            timer = setTimeout(async () => {
                if (!inp.value.trim()) return vorschau.replaceChildren();
                try {
                    const r = await api("/api/automat", { aktion: "regex", regex: inp.value, alphabet: eingabe.alphabet });
                    vorschau.replaceChildren(el("span", {}, "Dein Ausdruck akzeptiert z. B.: ", r.ja.slice(0, 6).map((w) => `„${w || "ε"}“`).join(" "),
                        " · nicht: ", r.nein.slice(0, 5).map((w) => `„${w || "ε"}“`).join(" ")));
                } catch (e) {
                    vorschau.replaceChildren(el("span", { style: { color: "#fda4af" } }, e.message));
                }
            }, 350);
        });
        box.append(el("label", {}, "Regulärer Ausdruck", inp), vorschau);
        fokus(inp);
        return () => inp.value;
    }
    if (typ === "automat") {
        const ed = automatEditor({ alphabet: eingabe.alphabet || check.referenz?.alphabet || ["a", "b"] });
        box.append(ed.element, el("div", { class: "muted", style: { fontSize: "13px" } },
            eingabe.nur_dfa || check.nur_dfa ? "Gesucht ist ein DFA. Fehlende Übergänge sind erlaubt (gehen in einen Fallenzustand)." : "NFA mit ε-Übergängen ist erlaubt."));
        return () => ed.get();
    }
    const inp = el("input", { class: "feld" });
    box.append(inp);
    return () => inp.value;
}

// ---------------------------------------------------------------------------

export function cAusgabe(r) {
    const box = el("div", { class: "ausgabe", style: { marginTop: "12px" } });
    if (r.phase === "compile") {
        box.append(el("span", { class: "err" }, "Kompilieren fehlgeschlagen:\n" + r.fehler));
        return box;
    }
    for (const zeile of (r.ausgabe || "").split("\n")) {
        box.append(el("span", { class: zeile.startsWith("[OK]") ? "ok" : zeile.startsWith("[FEHLER]") ? "err" : "" }, zeile + "\n"));
    }
    if (r.erklaerungen?.length) box.append(el("div", { class: "err", style: { marginTop: "8px", fontFamily: "system-ui" } }, r.erklaerungen.join("\n")));
    if (r.fehler && (r.erklaerungen?.length || r.exit_code)) {
        box.append(el("details", {}, el("summary", { class: "muted" }, "Vollständige Fehlermeldung"), el("span", { class: "err" }, r.fehler)));
    }
    if (r.warnungen) box.append(el("details", {}, el("summary", { class: "muted" }, "Compiler-Warnungen"), el("span", {}, r.warnungen)));
    if (r.timeout) box.append(el("span", { class: "err" }, "Zeitlimit überschritten"));
    return box;
}

export function tabelle(zeilen) {
    const t = el("table", { class: "tabelle" });
    zeilen.forEach((z, i) => t.append(el("tr", {}, z.map((c) => el(i === 0 ? "th" : "td", {}, c)))));
    return el("div", { class: "tabelle-wrap" }, t);
}
