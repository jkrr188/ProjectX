// Interaktive Werkzeuge: Matrix-Werkstatt, Automaten-Werkstatt, C-Werkstatt, Funktionsplotter.
import { cAusgabe, tabelle } from "./aufgabe.js";
import { anzeige as automatAnzeige, editor as automatEditor } from "./automat.js";
import { api, el, md, speicher, tex, toast } from "./lib.js";
import { VISUAL } from "./visual.js";

export const WERKZEUGE = {
    matrix: { titel: "🧮 Matrix-Werkstatt", baue: matrixWerkstatt },
    automat: { titel: "🔁 Automaten-Werkstatt", baue: automatWerkstatt },
    c: { titel: "⚙️ C-Werkstatt", baue: cWerkstatt },
    plotter: { titel: "📈 Funktionsplotter", baue: plotter },
    ...VISUAL,
};

// ---------------------------------------------------------------------------
// Matrix
// ---------------------------------------------------------------------------

function matrixWerkstatt() {
    const box = el("div", { class: "werkzeug" });
    const ta = el("textarea", { class: "feld textform", spellcheck: "false" });
    ta.value = speicher.get("matrix", "2 1 -1 | 8\n-3 -1 2 | -11\n-2 1 2 | -3");
    const ausgabe = el("div", { class: "werkzeug" });
    const aktuell = el("div");

    function lesen() {
        const zeilen = ta.value.trim().split("\n").filter((z) => z.trim());
        let aug = null;
        const M = zeilen.map((z) => {
            const [links, rechts] = z.split("|");
            const l = links.trim().split(/[\s,;]+/).filter(Boolean);
            if (rechts !== undefined) aug = l.length;
            return rechts !== undefined ? [...l, ...rechts.trim().split(/[\s,;]+/).filter(Boolean)] : l;
        });
        speicher.set("matrix", ta.value);
        return { M, aug };
    }

    async function los(aktion) {
        const { M, aug } = lesen();
        try {
            const r = await api("/api/matrix", { aktion, matrix: M, aug });
            ausgabe.replaceChildren();
            (r.schritte || []).forEach((s, i) => ausgabe.append(el("div", { class: "schritt" }, el("span", { class: "nr" }, `Schritt ${i + 1}: ${s.text}`), s.tex && tex(s.tex))));
            if (r.ergebnis) ausgabe.append(el("div", { class: "loesung" }, el("b", {}, "Ergebnis"), tex(r.ergebnis)));
            else if (aktion === "inverse" || aktion === "lu") ausgabe.append(el("div", { class: "rueckmeldung bad" }, "Nicht möglich (siehe letzter Schritt)."));
            if (r.rang !== undefined) ausgabe.append(el("div", { class: "muted" }, `Rang: ${r.rang}`));
        } catch (e) {
            toast(e.message);
        }
    }

    // Eigene Zeilenumformungen
    const op = el("select", { class: "feld" }, el("option", { value: "add" }, "Zᵢ ← Zᵢ + c·Zⱼ"), el("option", { value: "mal" }, "Zᵢ ← c·Zᵢ"), el("option", { value: "tausch" }, "Zᵢ ↔ Zⱼ"));
    const zi = el("input", { class: "feld", value: "2", style: { width: "70px" }, title: "i" });
    const zj = el("input", { class: "feld", value: "1", style: { width: "70px" }, title: "j" });
    const fak = el("input", { class: "feld", value: "-1", style: { width: "90px" }, title: "c" });
    async function umformen() {
        const { M, aug } = lesen();
        try {
            const r = await api("/api/matrix", { aktion: "zeilenop", op: op.value, i: +zi.value - 1, j: +zj.value - 1, faktor: fak.value, matrix: M, aug });
            ta.value = r.matrix.map((z) => (aug ? z.slice(0, aug).join(" ") + " | " + z.slice(aug).join(" ") : z.join(" "))).join("\n");
            speicher.set("matrix", ta.value);
            aktuell.replaceChildren(tex(r.tex));
        } catch (e) {
            toast(e.message);
        }
    }
    ta.addEventListener("input", () => { try { aktuell.replaceChildren(); } catch { /* egal */ } });

    box.append(
        md("Matrix zeilenweise eingeben, Brüche als `3/4`. Mit `|` trennst du die rechte Seite ab (erweiterte Matrix)."),
        ta,
        el("div", { class: "row" },
            el("button", { class: "btn primary", onclick: () => los("gauss") }, "Gauß"),
            el("button", { class: "btn", onclick: () => los("gauss_jordan") }, "Gauß-Jordan"),
            el("button", { class: "btn", onclick: () => los("det") }, "Determinante"),
            el("button", { class: "btn", onclick: () => los("inverse") }, "Inverse"),
            el("button", { class: "btn", onclick: () => los("lu") }, "LU-Zerlegung")),
        el("div", { class: "card" }, el("b", {}, "Selbst umformen (Schritt für Schritt üben)"),
            el("div", { class: "row", style: { marginTop: "8px" } }, op, "i =", zi, "j =", zj, "c =", fak, el("button", { class: "btn", onclick: umformen }, "Anwenden")), aktuell),
        ausgabe,
    );
    return box;
}

// ---------------------------------------------------------------------------
// Automaten
// ---------------------------------------------------------------------------

function automatWerkstatt() {
    const box = el("div", { class: "werkzeug" });
    const alphabetFeld = el("input", { class: "feld", value: speicher.get("alphabet", "a,b"), style: { width: "120px" } });
    let ed = automatEditor({ alphabet: alphabetFeld.value.split(",").map((s) => s.trim()).filter(Boolean), automat: speicher.get("automat", null), onChange: (a) => speicher.set("automat", a) });
    const edBox = el("div", {}, ed.element);
    alphabetFeld.addEventListener("change", () => {
        speicher.set("alphabet", alphabetFeld.value);
        const alt = ed.get();
        ed = automatEditor({ alphabet: alphabetFeld.value.split(",").map((s) => s.trim()).filter(Boolean), automat: alt, onChange: (a) => speicher.set("automat", a) });
        edBox.replaceChildren(ed.element);
    });
    const ergebnis = el("div", { class: "werkzeug" });

    // Simulation
    const wort = el("input", { class: "feld", placeholder: "Wort, z. B. abba", style: { width: "180px" } });
    async function simulieren() {
        try {
            const r = await api("/api/automat", { aktion: "simulieren", automat: ed.get(), wort: wort.value });
            ergebnis.replaceChildren(el("div", { class: `rueckmeldung ${r.akzeptiert ? "ok" : "bad"}` },
                `„${wort.value || "ε"}“ wird ${r.akzeptiert ? "akzeptiert ✓" : "abgelehnt ✗"}`));
            // Schritt-für-Schritt hervorheben
            for (let i = 0; i < r.spur.length; i++) {
                ed.hervorheben({ aktiv: r.spur[i] });
                ergebnis.append(el("div", { class: "muted" }, `${i === 0 ? "Start" : `nach „${wort.value[i - 1]}“`}: {${r.spur[i].join(", ") || "∅"}}`));
                await new Promise((res) => setTimeout(res, 550));
            }
            setTimeout(() => ed.hervorheben({}), 1200);
        } catch (e) {
            toast(e.message);
        }
    }

    async function aktion(name, extra = {}) {
        try {
            const r = await api("/api/automat", { aktion: name, automat: ed.get(), ...extra });
            ergebnis.replaceChildren();
            if (r.automat) {
                ergebnis.append(el("div", { class: "row" }, el("b", {}, name === "potenzmenge" ? "DFA aus der Potenzmengenkonstruktion" : "Minimaler DFA"),
                    el("button", { class: "btn sm", onclick: () => ed.set(r.automat) }, "In den Editor übernehmen")), automatAnzeige(r.automat));
            }
            if (r.tabelle && name === "potenzmenge") {
                ergebnis.append(tabelle([["Menge", ...ed.get().alphabet], ...r.tabelle.map((z) => [(z.akzeptierend ? "*" : "") + z.menge, ...Object.values(z.nach)])]));
            }
            if (r.schritte) r.schritte.forEach((s) => ergebnis.append(el("div", { class: "muted" }, s.text + (s.paare?.length ? ": " + s.paare.map((p) => `(${p.join(",")})`).join(" ") : ""))));
            if (name === "beispiele") {
                ergebnis.append(el("div", {}, `${r.dfa ? "✓ Das ist ein DFA." : `Kein DFA: ${r.dfa_grund}`}`), tabelle(r.tabelle),
                    el("div", {}, "Akzeptiert: ", r.ja.map((w) => `„${w || "ε"}“`).join(" ")), el("div", {}, "Abgelehnt: ", r.nein.map((w) => `„${w || "ε"}“`).join(" ")));
            }
            if (name === "vergleichen") {
                ergebnis.append(el("div", { class: `rueckmeldung ${r.gleich ? "ok" : "bad"}` }, r.gleich ? "Gleiche Sprache ✓"
                    : `Verschieden – Gegenbeispiel „${r.gegenbeispiel || "ε"}“ (wird nur vom ${r.wer === "erster" ? "Automaten" : "regulären Ausdruck"} akzeptiert)`));
            }
        } catch (e) {
            toast(e.message);
        }
    }

    const regex = el("input", { class: "feld", placeholder: "Regulärer Ausdruck, z. B. (a|b)*abb", style: { minWidth: "260px", flex: 1 } });
    async function ausRegex() {
        try {
            const r = await api("/api/automat", { aktion: "regex", regex: regex.value });
            ed.set(r.automat);
            ergebnis.replaceChildren(el("div", {}, "Minimaler DFA zum Ausdruck. Akzeptiert z. B.: ", r.ja.slice(0, 8).map((w) => `„${w || "ε"}“`).join(" ")));
        } catch (e) {
            toast(e.message);
        }
    }

    box.append(
        el("div", { class: "row" }, "Alphabet:", alphabetFeld, el("span", { class: "muted" }, "Zeichen mit Komma trennen")),
        edBox,
        el("div", { class: "row" }, wort, el("button", { class: "btn primary", onclick: simulieren }, "▶ Wort simulieren"),
            el("button", { class: "btn", onclick: () => aktion("beispiele") }, "Tabelle & Beispiele"),
            el("button", { class: "btn", onclick: () => aktion("potenzmenge") }, "NFA → DFA"),
            el("button", { class: "btn", onclick: () => aktion("minimieren") }, "Minimieren")),
        el("div", { class: "row" }, regex, el("button", { class: "btn", onclick: ausRegex }, "Regex → Automat"),
            el("button", { class: "btn", onclick: () => aktion("vergleichen", { regex: regex.value }) }, "Mit Regex vergleichen")),
        ergebnis,
    );
    return box;
}

// ---------------------------------------------------------------------------
// C
// ---------------------------------------------------------------------------

function cWerkstatt() {
    const box = el("div", { class: "werkzeug" });
    const wrap = el("div", { class: "c-editor" });
    const stdin = el("textarea", { class: "feld", placeholder: "Eingabe (stdin), optional", style: { minHeight: "60px" } });
    const ausgabe = el("div");
    const start = speicher.get("c-code", `#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n = 5;
    int *a = malloc(n * sizeof *a);
    if (!a) return 1;
    for (int i = 0; i < n; i++) a[i] = i * i;
    for (int i = 0; i < n; i++) printf("%d ", a[i]);
    printf("\\n");
    free(a);   // Probier mal: free weglassen oder i <= n – AddressSanitizer meldet es
    return 0;
}
`);
    box.append(md("Schreib C-Code und führe ihn aus. Kompiliert wird mit `gcc -Wall -Wextra -fsanitize=address,undefined` – Speicherfehler und Lecks werden erkannt und erklärt."), wrap, stdin);
    const cm = window.CodeMirror(wrap, { value: start, mode: "text/x-csrc", lineNumbers: true, indentUnit: 4, matchBrackets: true, autoCloseBrackets: true,
        extraKeys: { "Ctrl-Enter": () => los(), Tab: (c) => c.replaceSelection("    ") } });
    cm.on("change", () => speicher.set("c-code", cm.getValue()));
    setTimeout(() => cm.refresh(), 0);
    async function los() {
        ausgabe.replaceChildren(el("div", { class: "ausgabe muted" }, "Kompiliere …"));
        try {
            const r = await api("/api/c/ausfuehren", { code: cm.getValue(), stdin: stdin.value });
            ausgabe.replaceChildren(cAusgabe(r), r.ok ? el("div", { class: "rueckmeldung ok", style: { marginTop: "8px" } }, "✓ Ohne Fehler und ohne Speicherlecks beendet.") : "");
        } catch (e) {
            ausgabe.replaceChildren(el("div", { class: "rueckmeldung bad" }, e.message));
        }
    }
    box.append(el("div", { class: "row" }, el("button", { class: "btn primary", onclick: los }, "▶ Ausführen"), el("span", { class: "muted" }, "Strg+Enter")), ausgabe);
    return box;
}

// ---------------------------------------------------------------------------
// Plotter (math.js)
// ---------------------------------------------------------------------------

function plotter() {
    const box = el("div", { class: "werkzeug plot" });
    const f = el("input", { class: "feld", value: speicher.get("plot", "sin(x) * x"), style: { flex: 1, minWidth: "200px" } });
    const x0 = el("input", { class: "feld", type: "range", min: "-6", max: "6", step: "0.05", value: "1", style: { flex: 1 } });
    const info = el("div", { class: "muted" });
    const zeigeAbl = el("input", { type: "checkbox", checked: true });
    const zeigeTan = el("input", { type: "checkbox", checked: true });
    const zeigeNewton = el("input", { type: "checkbox" });
    const canvas = el("canvas");
    box.append(
        el("div", { class: "row" }, "f(x) =", f),
        el("div", { class: "row" }, el("label", { class: "row" }, zeigeAbl, "f′ zeigen"), el("label", { class: "row" }, zeigeTan, "Tangente"),
            el("label", { class: "row" }, zeigeNewton, "Newton-Schritte ab x₀"), "x₀:", x0),
        canvas, info,
        md("Schreibweise wie in math.js: `x^2`, `sqrt(x)`, `exp(x)`, `log(x)` (natürlicher Log), `sin(x)`. Mausrad zoomt, ziehen verschiebt."),
    );
    let view = { cx: 0, cy: 0, s: 50 };

    function zeichnen() {
        speicher.set("plot", f.value);
        const dpr = devicePixelRatio || 1;
        const w = canvas.clientWidth, h = canvas.clientHeight;
        canvas.width = w * dpr;
        canvas.height = h * dpr;
        const ctx = canvas.getContext("2d");
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);
        const X = (x) => w / 2 + (x - view.cx) * view.s, Y = (y) => h / 2 - (y - view.cy) * view.s;
        // Gitter
        ctx.strokeStyle = "#1c2235";
        ctx.lineWidth = 1;
        const step = view.s > 60 ? 0.5 : view.s > 25 ? 1 : view.s > 10 ? 2 : 5;
        for (let gx = Math.floor((view.cx - w / 2 / view.s) / step) * step; gx < view.cx + w / 2 / view.s; gx += step) {
            ctx.beginPath(); ctx.moveTo(X(gx), 0); ctx.lineTo(X(gx), h); ctx.stroke();
        }
        for (let gy = Math.floor((view.cy - h / 2 / view.s) / step) * step; gy < view.cy + h / 2 / view.s; gy += step) {
            ctx.beginPath(); ctx.moveTo(0, Y(gy)); ctx.lineTo(w, Y(gy)); ctx.stroke();
        }
        ctx.strokeStyle = "#4b5578";
        ctx.beginPath(); ctx.moveTo(0, Y(0)); ctx.lineTo(w, Y(0)); ctx.moveTo(X(0), 0); ctx.lineTo(X(0), h); ctx.stroke();
        let fn, df;
        try {
            const node = window.math.parse(f.value);
            fn = node.compile();
            df = window.math.derivative(node, "x").compile();
            info.replaceChildren("f′(x) = ", tex(window.math.derivative(node, "x").toTex(), false));
        } catch (e) {
            info.textContent = "Kann f nicht lesen: " + e.message;
            return;
        }
        const kurve = (g, farbe, breite = 2.2) => {
            ctx.strokeStyle = farbe;
            ctx.lineWidth = breite;
            ctx.beginPath();
            let an = false;
            for (let px = 0; px <= w; px += 1) {
                const x = view.cx + (px - w / 2) / view.s;
                let y;
                try { y = g(x); } catch { y = NaN; }
                if (!Number.isFinite(y) || Math.abs(y) > 1e6) { an = false; continue; }
                an ? ctx.lineTo(px, Y(y)) : ctx.moveTo(px, Y(y));
                an = true;
            }
            ctx.stroke();
        };
        const F = (x) => fn.evaluate({ x }), D = (x) => df.evaluate({ x });
        kurve(F, "#818cf8", 2.6);
        if (zeigeAbl.checked) kurve(D, "#f472b6", 1.6);
        const a = +x0.value;
        if (zeigeTan.checked && Number.isFinite(F(a))) {
            kurve((x) => F(a) + D(a) * (x - a), "#fbbf24", 1.4);
            ctx.fillStyle = "#fbbf24";
            ctx.beginPath(); ctx.arc(X(a), Y(F(a)), 4, 0, 7); ctx.fill();
        }
        if (zeigeNewton.checked) {
            let x = a;
            const pts = [x];
            for (let k = 0; k < 6; k++) {
                const d = D(x);
                if (!d) break;
                x = x - F(x) / d;
                pts.push(x);
            }
            ctx.strokeStyle = "#34d399";
            ctx.lineWidth = 1.2;
            for (let k = 0; k < pts.length - 1; k++) {
                ctx.beginPath();
                ctx.moveTo(X(pts[k]), Y(0)); ctx.lineTo(X(pts[k]), Y(F(pts[k]))); ctx.lineTo(X(pts[k + 1]), Y(0));
                ctx.stroke();
            }
            info.append(el("div", {}, "Newton: ", pts.map((p, k) => `x${k} = ${p.toFixed(6)}`).join(" · ")));
        }
    }
    let drag = null;
    canvas.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, cx: view.cx, cy: view.cy }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener("pointermove", (e) => {
        if (!drag) return;
        view.cx = drag.cx - (e.clientX - drag.x) / view.s;
        view.cy = drag.cy + (e.clientY - drag.y) / view.s;
        zeichnen();
    });
    canvas.addEventListener("pointerup", () => { drag = null; });
    canvas.addEventListener("wheel", (e) => { e.preventDefault(); view.s = Math.max(4, Math.min(600, view.s * (e.deltaY < 0 ? 1.15 : 0.87))); zeichnen(); }, { passive: false });
    [f, x0, zeigeAbl, zeigeTan, zeigeNewton].forEach((i) => i.addEventListener("input", zeichnen));
    new ResizeObserver(zeichnen).observe(canvas);
    return box;
}
