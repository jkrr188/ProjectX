// Aufgaben-Karte: Frage anzeigen, passende Eingabe bauen, prüfen, Tipps, Lösungsweg, KI-Feedback.
import { anzeige as automatAnzeige, editor as automatEditor } from "./automat.js";
import { api, ausdruckVorschau, el, md, tex, toast } from "./lib.js";

/**
 * @param {object} a  Aufgabe (vom Generator oder aus einem Sheet)
 * @param {object} o  { fach, quelle: "generator"|"sheet", modell: () => string, onNaechste, onErgebnis }
 */
export function aufgabeKarte(a, o) {
    const typ = (a.eingabe && a.eingabe.typ) || (a.check && a.check.typ) || "selbst";
    const istC = a.check?.typ === "c";
    const istSelbst = a.check?.typ === "selbst";
    let tippNr = 0;
    let geloest = false;
    let loesungGezeigt = false;

    const karte = el("div", { class: "aufgabe card" });
    const kopf = el("div", { class: "kopf" },
        el("h2", { style: { margin: 0, fontSize: "20px" } }, a.titel || "Aufgabe"),
        a.thema && el("span", { class: "pill" }, a.thema),
        a.quelle === "ki" && el("span", { class: "pill" }, "🤖 von der lokalen KI"),
    );
    karte.append(kopf, md(a.frage || "", "div", "frage"));
    if (a.automat) karte.append(automatAnzeige(a.automat));

    // ---------- Eingabe ----------
    const antwortBox = el("div", { class: "antwort" });
    const hole = baueEingabe();
    karte.append(antwortBox);

    const rueck = el("div");
    const tippBox = el("div", { class: "werkzeug" });
    const loesungBox = el("div");
    const ausgabeBox = el("div");

    const pruefenBtn = el("button", { class: "btn primary", type: "button", onclick: pruefen }, istC ? "▶ Tests ausführen" : istSelbst ? "Lösung zeigen" : "Prüfen");
    const tippBtn = el("button", { class: "btn", type: "button", onclick: tipp, hidden: !(a.tipps || []).length }, `💡 Tipp (${(a.tipps || []).length})`);
    const loesungBtn = el("button", { class: "btn ghost", type: "button", onclick: zeigeLoesung, hidden: istSelbst }, "Lösung anzeigen");
    const kiBtn = el("button", { class: "btn ghost", type: "button", onclick: kiFeedback, title: "Die lokale KI schaut sich deinen Ansatz an" }, "🤖 Feedback");
    const weiterBtn = el("button", { class: "btn", type: "button", onclick: () => o.onNaechste && o.onNaechste(), hidden: !o.onNaechste }, "Nächste →");
    karte.append(el("div", { class: "row", style: { marginTop: "14px" } }, pruefenBtn, tippBtn, loesungBtn, kiBtn, el("span", { style: { flex: 1 } }), weiterBtn),
        rueck, ausgabeBox, tippBox, loesungBox);

    karte.addEventListener("keydown", (e) => {
        if (e.key !== "Enter" || e.shiftKey || e.target.tagName === "TEXTAREA" || e.target.closest(".CodeMirror")) return;
        e.preventDefault();
        if (geloest && o.onNaechste) o.onNaechste();
        else pruefen();
    });

    // ---------- Eingabe-Arten ----------
    function baueEingabe() {
        const check = a.check || {};
        if (istC) {
            const wrap = el("div", { class: "c-editor" });
            antwortBox.append(wrap);
            const cm = window.CodeMirror(wrap, {
                value: a.vorlage || "", mode: "text/x-csrc", lineNumbers: true, indentUnit: 4, matchBrackets: true, autoCloseBrackets: true,
                extraKeys: { "Ctrl-Enter": () => pruefen(), Tab: (c) => c.replaceSelection("    ") },
            });
            setTimeout(() => cm.refresh(), 0);
            antwortBox.append(el("div", { class: "muted", style: { fontSize: "13px" } }, "Tipp: Strg+Enter führt die Tests aus. Speicherfehler und Lecks findet AddressSanitizer."));
            return () => cm.getValue();
        }
        if (istSelbst || typ === "selbst" || typ === "text") {
            const ta = el("textarea", { class: "feld", placeholder: "Dein Lösungsversuch (für das KI-Feedback und zum Vergleichen) …" });
            antwortBox.append(ta);
            return () => ta.value;
        }
        if (typ === "zahl") {
            const inp = el("input", { class: "feld", placeholder: "z. B. 3/4, -2, sqrt(2), pi/3, oo", autocomplete: "off", spellcheck: "false" });
            antwortBox.append(el("label", {}, "Antwort", inp));
            setTimeout(() => inp.focus(), 50);
            return () => inp.value;
        }
        if (typ === "menge") {
            const inp = el("input", { class: "feld", placeholder: "Werte mit Komma trennen, z. B. 2, -3", autocomplete: "off" });
            antwortBox.append(el("label", {}, "Antwort (Reihenfolge egal)", inp));
            return () => inp.value;
        }
        if (typ === "vektor") {
            const n = a.eingabe?.labels?.length || check.werte?.length || 2;
            const labels = a.eingabe?.labels || Array.from({ length: n }, (_, i) => `${i + 1}`);
            const inputs = labels.map((l) => el("input", { class: "feld", autocomplete: "off", "aria-label": l }));
            antwortBox.append(el("div", { class: "vektor-felder" }, labels.map((l, i) => el("label", {}, l, inputs[i]))));
            setTimeout(() => inputs[0].focus(), 50);
            return () => inputs.map((i) => i.value.trim() || "?").join("; ");
        }
        if (typ === "matrix" || typ === "matrizen") {
            const namen = typ === "matrizen" ? (a.eingabe?.namen || Object.keys(check.matrizen || {})) : [null];
            const getter = {};
            const zeile = el("div", { class: "row", style: { gap: "24px", alignItems: "flex-start" } });
            for (const name of namen) {
                const vorlage = name ? check.matrizen?.[name] : check.werte;
                const z = a.eingabe?.zeilen || vorlage?.length || 2, s = a.eingabe?.spalten || vorlage?.[0]?.length || 2;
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
            antwortBox.append(zeile, el("div", { class: "muted", style: { fontSize: "13px" } }, "Brüche als 3/4 eingeben."));
            return () => (typ === "matrizen" ? Object.fromEntries(namen.map((n) => [n, getter[n]()])) : getter._());
        }
        if (typ === "ausdruck") {
            const inp = el("input", { class: "feld", placeholder: a.eingabe?.hinweis || "z. B. 2x*cos(x^2) + e^x", autocomplete: "off", spellcheck: "false" });
            const vorschau = el("div", { class: "vorschau" });
            inp.addEventListener("input", () => {
                const t = ausdruckVorschau(inp.value);
                vorschau.replaceChildren(t === null ? el("span", {}, "…") : tex(t, false));
            });
            antwortBox.append(el("label", {}, "Term", inp), vorschau,
                el("div", { class: "muted", style: { fontSize: "13px" } }, "Schreibweise: x^2, 3x, sqrt(x), e^(2x) oder exp(2x), ln(x), sin(x), pi. Mathematisch gleiche Terme zählen als richtig."));
            setTimeout(() => inp.focus(), 50);
            return () => inp.value;
        }
        if (typ === "auswahl") {
            const mehrfach = !!a.eingabe?.mehrfach || (check.richtig || []).length > 1;
            const gewaehlt = new Set();
            const box = el("div", { class: "auswahl" });
            (a.eingabe?.optionen || a.optionen || []).forEach((opt, i) => {
                const b = el("button", { class: "option", type: "button" });
                b.append(md(opt, "span"));
                b.addEventListener("click", () => {
                    if (!mehrfach) { gewaehlt.clear(); box.querySelectorAll(".option").forEach((x) => x.classList.remove("gewaehlt")); }
                    gewaehlt.has(i) ? gewaehlt.delete(i) : gewaehlt.add(i);
                    b.classList.toggle("gewaehlt", gewaehlt.has(i));
                    if (!mehrfach) pruefen();
                });
                box.append(b);
            });
            antwortBox.append(mehrfach ? el("div", { class: "muted" }, "Mehrere Antworten möglich – dann „Prüfen“.") : "", box);
            return () => [...gewaehlt];
        }
        if (typ === "felder") {
            const felder = a.eingabe?.felder || Object.keys(check.felder || {}).map((n) => ({ name: n, label: n }));
            const inputs = {};
            const wrap = el("div", { class: "werkzeug" });
            for (const f of felder) {
                inputs[f.name] = el("input", { class: "feld", autocomplete: "off", spellcheck: "false" });
                wrap.append(el("label", {}, f.label, inputs[f.name]));
            }
            antwortBox.append(wrap);
            setTimeout(() => Object.values(inputs)[0]?.focus(), 50);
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
                        const r = await api("/api/automat", { aktion: "regex", regex: inp.value, alphabet: a.eingabe?.alphabet });
                        vorschau.replaceChildren(el("span", {}, "Dein Ausdruck akzeptiert z. B.: ", r.ja.slice(0, 6).map((w) => `„${w || "ε"}“`).join(" "),
                            " · nicht: ", r.nein.slice(0, 5).map((w) => `„${w || "ε"}“`).join(" ")));
                    } catch (e) {
                        vorschau.replaceChildren(el("span", { style: { color: "#fda4af" } }, e.message));
                    }
                }, 350);
            });
            antwortBox.append(el("label", {}, "Regulärer Ausdruck", inp), vorschau);
            setTimeout(() => inp.focus(), 50);
            return () => inp.value;
        }
        if (typ === "automat") {
            const ed = automatEditor({ alphabet: a.eingabe?.alphabet || check.referenz?.alphabet || ["a", "b"] });
            antwortBox.append(ed.element, el("div", { class: "muted", style: { fontSize: "13px" } },
                a.eingabe?.nur_dfa || check.nur_dfa ? "Gesucht ist ein DFA. Fehlende Übergänge sind erlaubt (gehen in einen Fallenzustand)." : "NFA mit ε-Übergängen ist erlaubt."));
            return () => ed.get();
        }
        const inp = el("input", { class: "feld" });
        antwortBox.append(inp);
        return () => inp.value;
    }

    // ---------- Aktionen ----------
    async function pruefen() {
        if (istSelbst) return zeigeLoesung();
        pruefenBtn.disabled = true;
        if (istC) ausgabeBox.replaceChildren(el("div", { class: "ausgabe muted" }, "Kompiliere und teste …"));
        try {
            const body = o.quelle === "generator" ? { generator: a.id, seed: a.seed, antwort: hole() } : { fach: o.fach, aufgabe: a.id, antwort: hole() };
            const r = await api("/api/pruefen", body);
            zeigeErgebnis(r);
            if (!r.eingabefehler) o.onErgebnis && o.onErgebnis(r.richtig);
        } catch (e) {
            rueck.replaceChildren(el("div", { class: "rueckmeldung bad" }, e.message));
        } finally {
            pruefenBtn.disabled = false;
        }
    }

    function zeigeErgebnis(r) {
        const klasse = r.eingabefehler ? "info" : r.richtig ? "ok" : "bad";
        const titel = r.eingabefehler ? "⚠ " : r.richtig ? "✓ Richtig! " : "✗ ";
        rueck.replaceChildren(el("div", { class: `rueckmeldung ${klasse}`, style: { marginTop: "14px" } }, md(titel + (r.meldung || (r.richtig ? "Super." : "Leider nicht.")), "span")));
        if (r.c) ausgabeBox.replaceChildren(cAusgabe(r.c));
        if (r.richtig) {
            geloest = true;
            weiterBtn.classList.add("primary");
            if (o.onNaechste) weiterBtn.focus();
            if (!loesungGezeigt && (a.schritte || []).length) loesungBtn.textContent = "Lösungsweg ansehen";
        }
        if (typ === "auswahl" && !r.eingabefehler) {
            const richtig = new Set(a.check?.richtig || []);
            antwortBox.querySelectorAll(".option").forEach((b, i) => {
                b.classList.toggle("richtig", r.richtig && b.classList.contains("gewaehlt"));
                b.classList.toggle("falsch", !r.richtig && b.classList.contains("gewaehlt") && !richtig.has(i));
            });
        }
    }

    function tipp() {
        const tipps = a.tipps || [];
        if (tippNr >= tipps.length) return toast("Keine weiteren Tipps – schau dir den Lösungsweg an.");
        tippBox.append(el("div", { class: "tipp", style: { marginTop: "10px" } }, md(`**Tipp ${tippNr + 1}:** ${tipps[tippNr]}`, "span")));
        tippNr++;
        tippBtn.textContent = tippNr < tipps.length ? `💡 Noch ein Tipp (${tipps.length - tippNr})` : "💡 Keine Tipps mehr";
    }

    function zeigeLoesung() {
        if (loesungGezeigt) return;
        loesungGezeigt = true;
        const box = el("div", { class: "loesung", style: { marginTop: "14px" } }, el("b", {}, "Lösung"), md(a.loesung || "", "div"));
        if (a.loesung_automat) box.append(automatAnzeige(a.loesung_automat));
        if (a.tabelle) box.append(tabelle(a.tabelle));
        const schritte = a.schritte || [];
        if (schritte.length) {
            box.append(el("div", { class: "muted", style: { marginTop: "10px" } }, "Rechenweg"));
            schritte.forEach((s, i) => box.append(el("div", { class: "schritt" }, el("span", { class: "nr" }, `Schritt ${i + 1}`), s.text && md(s.text, "div"), s.tex && tex(s.tex))));
        }
        if (istSelbst) {
            box.append(el("div", { class: "row", style: { marginTop: "12px" } },
                el("span", { class: "muted" }, "Wie lief's?"),
                el("button", { class: "btn ok sm", onclick: () => selbst(true) }, "✓ Konnte ich"),
                el("button", { class: "btn bad sm", onclick: () => selbst(false) }, "✗ Noch nicht")));
        }
        loesungBox.replaceChildren(box);
        if (!geloest && !istSelbst) o.onErgebnis && o.onErgebnis(false, true);
    }

    async function selbst(ok) {
        await api("/api/selbst", { fach: o.fach, aufgabe: a.id, thema: a.thema, richtig: ok }).catch(() => {});
        toast(ok ? "Stark – weiter so!" : "Gut, dass du es merkst – die Aufgabe kommt wieder dran.");
        if (o.onNaechste) o.onNaechste();
    }

    async function kiFeedback() {
        const modell = o.modell && o.modell();
        if (!modell) return toast("Wähle unten links ein KI-Modell (Ollama).");
        const versuch = typeof hole() === "string" ? hole() : JSON.stringify(hole());
        if (!versuch.trim() || versuch === "[]") return toast("Schreib zuerst deinen Ansatz bzw. deine Antwort hin.");
        const box = el("div", { class: "rueckmeldung info", style: { marginTop: "14px" } }, "🤖 Die KI schaut sich deinen Ansatz an …");
        rueck.replaceChildren(box);
        try {
            const body = { fach: o.fach, versuch, modell, ...(o.quelle === "generator" ? { generator: a.id, seed: a.seed } : { aufgabe: a.id }) };
            const r = await api("/api/ki/feedback", body);
            box.replaceChildren(md("**🤖 Feedback:** " + r.feedback, "div"));
        } catch (e) {
            box.className = "rueckmeldung bad";
            box.textContent = e.message;
        }
    }

    return karte;
}

export function cAusgabe(r) {
    const box = el("div", { class: "ausgabe", style: { marginTop: "12px" } });
    if (r.phase === "compile") {
        box.append(el("span", { class: "err" }, "Kompilieren fehlgeschlagen:\n" + r.fehler));
        return box;
    }
    for (const zeile of (r.ausgabe || "").split("\n")) {
        box.append(el("span", { class: zeile.startsWith("[OK]") ? "ok" : zeile.startsWith("[FEHLER]") ? "err" : "" }, zeile + "\n"));
    }
    if (r.erklaerungen?.length) box.append(el("div", { class: "err", style: { marginTop: "8px", fontFamily: "system-ui" } }, "🧠 " + r.erklaerungen.join("\n🧠 ")));
    if (r.fehler && (r.erklaerungen?.length || r.exit_code)) {
        box.append(el("details", {}, el("summary", { class: "muted" }, "Vollständige Fehlermeldung"), el("span", { class: "err" }, r.fehler)));
    }
    if (r.warnungen) box.append(el("details", {}, el("summary", { class: "muted" }, "Compiler-Warnungen"), el("span", {}, r.warnungen)));
    if (r.timeout) box.append(el("span", { class: "err" }, "⏱ Zeitlimit überschritten"));
    return box;
}

export function tabelle(zeilen) {
    const t = el("table", { class: "tabelle" });
    zeilen.forEach((z, i) => t.append(el("tr", {}, z.map((c) => el(i === 0 ? "th" : "td", {}, c)))));
    return t;
}
