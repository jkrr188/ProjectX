// Visualisierer für Analysis: ε-Band (Grenzwert per Definition), Spinnweb (rekursive Folgen), Reihen-Labor.
// Aufbau nach dem Playground-Prinzip: ein Zustand, jede Eingabe zeichnet sofort neu, Vorlagen aus den Altklausuren,
// darunter ein Begründungstext zum Kopieren. Auch direkt unter Aufgaben einbettbar (Feld "visual" einer Aufgabe).
import { el, speicher, tex, toast } from "./lib.js";

const M = () => window.math;

export function zahl(v, s = 5) {
    if (!Number.isFinite(v)) return Number.isNaN(v) ? "–" : v > 0 ? "∞" : "−∞";
    if (v !== 0 && (Math.abs(v) >= 1e7 || Math.abs(v) < 1e-4)) return v.toExponential(2).replace(".", ",").replace(/e\+?/, "·10^");
    return v.toLocaleString("de-DE", { maximumSignificantDigits: s });
}

const norm = (t) => String(t).replace(/\*\*/g, "^").replace(/\bln\(/g, "log(").replace(/·/g, "*").replace(/−/g, "-");

/** Ausdruck in einer Variablen → Funktion (mit BigNumber-Rettung, wenn Gleitkomma überläuft, z. B. n!/nⁿ). */
function funktion(text, v) {
    const t = norm(text);
    const c = M().compile(t);
    return (x) => {
        let r;
        try { r = Number(c.evaluate({ [v]: x })); } catch { r = NaN; }
        // Überlauf (n!, cⁿ): mit BigNumber nachrechnen – math.js wandelt die Zahlen im Term automatisch um
        if ((!Number.isFinite(r) || (r === 0 && t.includes("!"))) && Number.isInteger(x) && x <= 400) {
            try {
                const b = c.evaluate({ [v]: M().bignumber(x) });
                r = typeof b?.toNumber === "function" ? b.toNumber() : Number(b);
            } catch { /* bleibt NaN */ }
        }
        return r;
    };
}

const wert = (text) => {
    try { return Number(M().evaluate(norm(text))); } catch { return NaN; }
};

function texVon(text, fallback) {
    try { return M().parse(norm(text)).toTex({ parenthesis: "auto", implicit: "hide" }); } catch { return fallback ?? String(text); }
}

function bruch(v) {
    if (!Number.isFinite(v)) return null;
    try {
        const f = M().fraction(v);
        const d = Number(f.d), n = Number(f.n) * Number(f.s);
        if (d <= 200 && Math.abs(n / d - v) < 1e-9) return d === 1 ? String(n) : `\\frac{${n}}{${d}}`;
    } catch { /* keine Darstellung */ }
    return null;
}

function farben(knoten) {
    const s = getComputedStyle(knoten);
    const v = (n, d) => s.getPropertyValue(n).trim() || d;
    return { fach: v("--fach", "#2f5bd3"), text: v("--text", "#17202c"), muted: v("--muted", "#657084"), border: v("--border", "#e1e4ea"),
        ok: v("--ok", "#17803d"), bad: v("--bad", "#c2302a"), warn: v("--warn", "#b45f06"), panel: v("--panel", "#fff") };
}

function schritte(a, b, n) {
    const roh = (b - a) / n || 1;
    const p = 10 ** Math.floor(Math.log10(roh));
    const s = [1, 2, 2.5, 5, 10].map((k) => k * p).find((k) => k >= roh) || p * 10;
    const out = [];
    for (let t = Math.ceil(a / s) * s; t <= b + s * 1e-9; t += s) out.push(Math.abs(t) < s * 1e-9 ? 0 : t);
    return out;
}

/** Koordinatensystem zeichnen; zeichne(ctx, X, Y, farben, breite, höhe) malt den Inhalt. */
function leinwand(canvas, b, zeichne) {
    const dpr = devicePixelRatio || 1, w = canvas.clientWidth || 600, h = canvas.clientHeight || 340;
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const pad = { l: 52, r: 14, t: 12, b: 28 };
    const X = (x) => pad.l + ((x - b.x0) / (b.x1 - b.x0)) * (w - pad.l - pad.r);
    const Y = (y) => h - pad.b - ((y - b.y0) / (b.y1 - b.y0)) * (h - pad.t - pad.b);
    const F = farben(canvas);
    ctx.font = "11px Inter, system-ui, sans-serif";
    ctx.lineWidth = 1;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    for (const t of schritte(b.y0, b.y1, 5)) {
        ctx.strokeStyle = F.border;
        ctx.beginPath(); ctx.moveTo(pad.l, Y(t)); ctx.lineTo(w - pad.r, Y(t)); ctx.stroke();
        ctx.fillStyle = F.muted;
        ctx.fillText(zahl(t, 4), pad.l - 6, Y(t));
    }
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (const t of schritte(b.x0, b.x1, 8)) {
        ctx.fillStyle = F.muted;
        ctx.fillText(zahl(t, 4), X(t), h - pad.b + 7);
    }
    ctx.save();
    ctx.beginPath();
    ctx.rect(pad.l, pad.t, w - pad.l - pad.r, h - pad.t - pad.b);
    ctx.clip();
    zeichne(ctx, X, Y, F, w, h);
    ctx.restore();
}

function params(p) {
    if (!p) return {};
    if (typeof p === "object") return { ...p };
    return Object.fromEntries(new URLSearchParams(p));
}

/** Gemeinsames Gerüst: Vorlagen, Steuerung, Leinwand, Ausgabe mit Kopier-Knopf. */
function geruest(titel, vorlagen, waehle) {
    const ausgabe = el("div", { class: "vis-text" });
    let kopierText = "";
    const kopieren = el("button", { class: "btn sm kopieren", type: "button", onclick: async () => {
        try { await navigator.clipboard.writeText(kopierText); toast("Kopiert – z. B. in den KI-Tutor oder deine Randnotizen."); } catch { toast("Kopieren nicht möglich."); }
    } }, "Kopieren");
    const box = el("div", { class: "vis" },
        el("div", { class: "vis-kopf" }, el("h3", {}, titel),
            el("div", { class: "vis-vorlagen" }, el("span", { class: "muted" }, "Vorlagen:"), vorlagen.map((v) => el("button", { class: "btn sm", type: "button", onclick: () => waehle(v) }, v.name)))));
    return { box, ausgabe: el("div", { class: "vis-ausgabe" }, kopieren, ausgabe), setze(knoten, text) { ausgabe.replaceChildren(...knoten); kopierText = text; } };
}

function feld(label, input, cls = "") {
    return el("label", { class: cls }, label, input);
}

// ---------------------------------------------------------------------------
// ε-Band: Grenzwert per Definition
// ---------------------------------------------------------------------------

const EPS_VORLAGEN = [
    { name: "Altklausur 2025 A", f: "(2n^2+4n+6)/(n^2+n)", a: "2", C: "8" },
    { name: "Altklausur 2025 B", f: "(3n^2+5n+8)/(n^2+n)", a: "3", C: "10" },
    { name: "Linearer Bruch", f: "(4n+2)/(5n+1)", a: "4/5", C: "6/25" },
    { name: "(−1)ⁿ/n", f: "(-1)^n/n", a: "0", C: "1" },
    { name: "√(n+1) − √n", f: "sqrt(n+1)-sqrt(n)", a: "0", C: "" },
    { name: "Falscher Grenzwert", f: "(2n+1)/(n+3)", a: "1", C: "" },
];

function epsBand(p) {
    const start = { ...EPS_VORLAGEN[0], eps: "0.1", ...speicher.get("vis.eps", {}), ...params(p) };
    const st = { f: start.f, a: start.a, C: start.C || "", t: Math.min(3, Math.max(0, -Math.log10(wert(start.eps) || 0.1))) };
    const fIn = el("input", { class: "feld mono", value: st.f, spellcheck: "false" });
    const aIn = el("input", { class: "feld mono", value: st.a });
    const cIn = el("input", { class: "feld mono", value: st.C, placeholder: "z. B. 8" });
    const eIn = el("input", { type: "range", min: "0", max: "3", step: "0.01", value: String(st.t) });
    const eLabel = el("b");
    const canvas = el("canvas", { "aria-label": "Folgenglieder und ε-Band" });
    const g = geruest("ε-Band: Grenzwert per Definition", EPS_VORLAGEN, (v) => {
        fIn.value = v.f; aIn.value = v.a; cIn.value = v.C || "";
        neu(true);
    });
    g.box.append(
        el("div", { class: "vis-steuer" }, feld("Folge aₙ (Variable n)", fIn, "breit"), feld("Grenzwert a", aIn), feld("Konstante C aus |aₙ − a| ≤ C/n", cIn),
            el("label", { class: "breit" }, el("span", {}, "Toleranz ε = ", eLabel, el("span", { class: "muted" }, "  (Regler nach rechts = kleiner)")), eIn)),
        canvas, g.ausgabe,
        el("div", { class: "vis-hinweis" }, "Grün: liegt im Band und bleibt drin. Rot: außerhalb. Grau: kurz im Band, verlässt es aber noch einmal. Die Definition verlangt: ab einem N ",
            el("i", {}, "alle"), " Glieder im Band – für ", el("i", {}, "jedes"), " noch so kleine ε."));
    let cache = { f: null, werte: [] };
    const LIM = 20000;

    function neu(fNeu = false) {
        st.f = fIn.value; st.a = aIn.value; st.C = cIn.value; st.t = +eIn.value;
        speicher.set("vis.eps", { f: st.f, a: st.a, C: st.C });
        if (fNeu || cache.f !== st.f) {
            cache = { f: st.f, werte: [] };
            try {
                const f = funktion(st.f, "n");
                for (let n = 1; n <= LIM; n++) cache.werte.push(f(n));
            } catch (e) {
                g.setze([el("div", { class: "rueckmeldung bad" }, "Kann aₙ nicht lesen: " + e.message)], "");
                return;
            }
        }
        zeichne();
    }

    function zeichne() {
        const eps = 10 ** -st.t, a = wert(st.a), C = st.C.trim() ? wert(st.C) : NaN;
        eLabel.textContent = zahl(eps, 3);
        const v = cache.werte;
        if (!Number.isFinite(a)) return g.setze([el("div", { class: "rueckmeldung bad" }, "Grenzwert a ist keine Zahl.")], "");
        let N = 0, gueltig = 0, maxC = 0, maxCn = 0;
        for (let i = 0; i < v.length; i++) {
            if (!Number.isFinite(v[i])) continue;
            gueltig = i + 1;
            const d = Math.abs(v[i] - a);
            if (d >= eps) N = i + 1;
            if ((i + 1) * d > maxC) { maxC = (i + 1) * d; maxCn = i + 1; }
        }
        const offen = N >= gueltig - 50;
        const nMax = Math.min(400, Math.max(30, Math.ceil(N * 1.6) + 5, Number.isFinite(C) ? Math.ceil((C / eps) * 1.15) : 0));
        const ns = Math.max(1, Math.floor(N / 4));
        let R = 3 * eps;
        if (Number.isFinite(v[ns - 1])) R = Math.max(R, Math.abs(v[ns - 1] - a) * 1.05);
        R = Math.min(R, 1e6);
        leinwand(canvas, { x0: 0, x1: nMax + 1, y0: a - R, y1: a + R }, (ctx, X, Y, F) => {
            ctx.fillStyle = F.fach + "22";
            ctx.fillRect(X(0), Y(a + eps), X(nMax + 1) - X(0), Y(a - eps) - Y(a + eps));
            ctx.strokeStyle = F.fach;
            ctx.setLineDash([5, 4]);
            ctx.beginPath(); ctx.moveTo(X(0), Y(a)); ctx.lineTo(X(nMax + 1), Y(a)); ctx.stroke();
            ctx.setLineDash([]);
            ctx.globalAlpha = 0.6;
            ctx.beginPath(); ctx.moveTo(X(0), Y(a + eps)); ctx.lineTo(X(nMax + 1), Y(a + eps)); ctx.moveTo(X(0), Y(a - eps)); ctx.lineTo(X(nMax + 1), Y(a - eps)); ctx.stroke();
            ctx.globalAlpha = 1;
            const linie = (x, farbe, text, gestrichelt) => {
                if (x > nMax + 1) return;
                ctx.strokeStyle = farbe;
                ctx.lineWidth = 1.5;
                ctx.setLineDash(gestrichelt ? [4, 4] : []);
                ctx.beginPath(); ctx.moveTo(X(x), Y(a + R)); ctx.lineTo(X(x), Y(a - R)); ctx.stroke();
                ctx.setLineDash([]);
                ctx.fillStyle = farbe;
                ctx.textAlign = "left";
                ctx.textBaseline = "top";
                ctx.font = "600 12px Inter, system-ui, sans-serif";
                ctx.fillText(text, X(x) + 5, Y(a + R) + (gestrichelt ? 24 : 6));
                ctx.lineWidth = 1;
            };
            if (!offen) linie(N + 0.5, F.text, `kleinstes N = ${N}`);
            if (Number.isFinite(C)) linie(C / eps, F.warn, `Beweis: C/ε = ${zahl(C / eps, 4)}`, true);
            const r = nMax > 150 ? 1.8 : nMax > 60 ? 2.6 : 3.4;
            for (let n = 1; n <= nMax; n++) {
                const y = v[n - 1];
                if (!Number.isFinite(y)) continue;
                const drin = Math.abs(y - a) < eps;
                ctx.fillStyle = !drin ? F.bad : n > N ? F.ok : F.muted;
                if (Math.abs(y - a) > R) {
                    // außerhalb des Ausschnitts: kleines Dreieck am Rand, Spitze zeigt zum Glied
                    const oben = y > a, yr = Y(oben ? a + R : a - R) + (oben ? 1 : -1);
                    ctx.globalAlpha = 0.55;
                    ctx.beginPath(); ctx.moveTo(X(n), yr); ctx.lineTo(X(n) - r, yr + (oben ? 2 * r : -2 * r)); ctx.lineTo(X(n) + r, yr + (oben ? 2 * r : -2 * r)); ctx.fill();
                    ctx.globalAlpha = 1;
                    continue;
                }
                ctx.beginPath(); ctx.arc(X(n), Y(y), r, 0, 7); ctx.fill();
            }
        });
        // Begründungstext
        const aT = bruch(a) ?? zahl(a), epsT = zahl(eps, 3);
        const knoten = [];
        let text = "";
        if (offen) {
            knoten.push(el("p", {}, el("b", {}, `Für ε = ${epsT} findet sich kein N bis n = ${gueltig.toLocaleString("de-DE")}. `),
                "Entweder konvergiert die Folge sehr langsam – oder ", tex(`a = ${aT}`, false), " ist gar nicht der Grenzwert. ",
                "Dann gibt es ein ε, für das kein N funktioniert: genau die Verneinung der Definition."));
            text = `Für ε = ${epsT} liegt auch bei großen n noch ein Folgenglied außerhalb von ]a−ε, a+ε[ – a = ${aT} ist vermutlich nicht der Grenzwert.`;
        } else {
            knoten.push(el("p", {}, "Für ", tex(`\\varepsilon = ${epsT}`, false), " liegen ab ", tex(`n > N = ${N}`, false), " alle Folgenglieder im Band ",
                tex(`]${aT} - \\varepsilon,\\ ${aT} + \\varepsilon[`, false), el("span", { class: "muted" }, ` (numerisch geprüft bis n = ${gueltig.toLocaleString("de-DE")}).`)));
            text = `ε = ${epsT}: Ab n > ${N} gilt |aₙ − ${zahl(a)}| < ε.`;
        }
        if (Number.isFinite(C)) {
            const cT = bruch(C) ?? zahl(C);
            if (maxC > C * (1 + 1e-9)) {
                knoten.push(el("div", { class: "rueckmeldung bad" }, "Die Abschätzung ", tex(`|a_n - a| \\le \\frac{${cT}}{n}`, false), ` stimmt nicht: Bei n = ${maxCn} ist n · |aₙ − a| = ${zahl(maxC)}. `,
                    "Wähle C mindestens so groß (häufiger Fehler: Konstante im Zähler einfach weggelassen)."));
                text += ` Achtung: |aₙ − a| ≤ ${zahl(C)}/n gilt nicht (n = ${maxCn}).`;
            } else {
                const Nb = C / eps;
                knoten.push(el("p", {}, "Dein Beweis wählt ", tex(`N(\\varepsilon) = \\frac{C}{\\varepsilon} = \\frac{${cT}}{${epsT}} \\approx ${zahl(Nb, 4)}`, false),
                    Nb >= N ? ` – größer als das kleinste mögliche N (${N}). Das ist erlaubt: Es muss nur irgendein N funktionieren.` : " – das passt."),
                tex(`\\text{Sei } \\varepsilon > 0,\\ N(\\varepsilon) = \\frac{${cT}}{\\varepsilon}.\\ \\text{Für } n > N(\\varepsilon):\\ |a_n - ${aT}| \\le \\frac{${cT}}{n} < \\frac{${cT}}{N(\\varepsilon)} = \\varepsilon.`));
                text += ` Beweis: Sei ε > 0, N(ε) = ${zahl(C)}/ε. Für n > N(ε) gilt |aₙ − ${zahl(a)}| ≤ ${zahl(C)}/n < ε (bei ε = ${epsT}: N(ε) ≈ ${zahl(Nb, 4)}).`;
            }
        } else if (!offen) {
            knoten.push(el("p", { class: "muted" }, `Tipp: Trag oben die Konstante C deiner Abschätzung |aₙ − a| ≤ C/n ein – dann siehst du dein N(ε) = C/ε im Bild und ob die Abschätzung stimmt. (Kleinstes passendes C hier: ${zahl(Math.ceil(maxC * 100) / 100)}.)`));
        }
        g.setze(knoten, text);
    }

    fIn.addEventListener("input", () => neu(true));
    [aIn, cIn].forEach((x) => x.addEventListener("input", () => neu()));
    eIn.addEventListener("input", zeichne);
    window.addEventListener("resize", zeichne, { passive: true });
    requestAnimationFrame(() => neu(true));
    return g.box;
}

// ---------------------------------------------------------------------------
// Spinnweb: rekursive Folgen aₙ₊₁ = f(aₙ)
// ---------------------------------------------------------------------------

const SPINN_VORLAGEN = [
    { name: "Altklausur 2025 A", f: "x/2 + 1/4", a1: "2" },
    { name: "Altklausur 2025 B", f: "x/2 + 1/2", a1: "4" },
    { name: "Wurzel", f: "sqrt(2 + x)", a1: "0" },
    { name: "Pendelt: 1 + 1/x", f: "1 + 1/x", a1: "1" },
    { name: "Abstoßend: 2x − 1", f: "2x - 1", a1: "1.1" },
];

function spinnweb(p) {
    const start = { ...SPINN_VORLAGEN[0], ...speicher.get("vis.spinn", {}), ...params(p) };
    const st = { f: start.f, a1: start.a1, k: +(start.k || 12) };
    const fIn = el("input", { class: "feld mono", value: st.f, spellcheck: "false" });
    const aIn = el("input", { class: "feld mono", value: st.a1 });
    const kIn = el("input", { type: "range", min: "1", max: "40", step: "1", value: String(st.k) });
    const kLabel = el("b");
    const canvas = el("canvas", { "aria-label": "Spinnweb-Diagramm" });
    const g = geruest("Spinnweb: rekursive Folgen", SPINN_VORLAGEN, (v) => { fIn.value = v.f; aIn.value = v.a1; zeichne(); });
    g.box.append(
        el("div", { class: "vis-steuer" }, feld("aₙ₊₁ = f(aₙ) mit f(x) =", fIn, "breit"), feld("Startwert a₁", aIn),
            el("label", {}, el("span", {}, "Schritte: ", kLabel), kIn)),
        canvas, g.ausgabe,
        el("div", { class: "vis-hinweis" }, "Senkrecht zur Kurve = f anwenden, waagrecht zur Diagonale = Ergebnis wird der neue Startwert. Schnittpunkte von Kurve und Diagonale sind die Fixpunkte – die Kandidaten für den Grenzwert."));

    function zeichne() {
        st.f = fIn.value; st.a1 = aIn.value; st.k = +kIn.value;
        kLabel.textContent = st.k;
        speicher.set("vis.spinn", { f: st.f, a1: st.a1 });
        let f, df;
        try {
            f = funktion(st.f, "x");
            const d = M().derivative(norm(st.f), "x").compile();
            df = (x) => { try { return Number(d.evaluate({ x })); } catch { return NaN; } };
        } catch (e) {
            return g.setze([el("div", { class: "rueckmeldung bad" }, "Kann f nicht lesen: " + e.message)], "");
        }
        const a1 = wert(st.a1);
        if (!Number.isFinite(a1)) return g.setze([el("div", { class: "rueckmeldung bad" }, "Startwert ist keine Zahl.")], "");
        const folge = [a1];
        for (let i = 0; i < st.k; i++) {
            const nx = f(folge[folge.length - 1]);
            if (!Number.isFinite(nx) || Math.abs(nx) > 1e6) break;
            folge.push(nx);
        }
        let lo = Math.min(...folge), hi = Math.max(...folge);
        const span = Math.max(hi - lo, 1);
        lo -= span * 0.25; hi += span * 0.25;
        // Fixpunkte im Bereich suchen
        const fix = [];
        const h = (x) => f(x) - x;
        const S = 400;
        for (let i = 0; i < S; i++) {
            let x0 = lo + ((hi - lo) * i) / S, x1 = lo + ((hi - lo) * (i + 1)) / S;
            let y0 = h(x0), y1 = h(x1);
            if (!Number.isFinite(y0) || !Number.isFinite(y1)) continue;
            if (y0 === 0) { fix.push(x0); continue; }
            if (y0 * y1 < 0) {
                for (let j = 0; j < 60; j++) {
                    const m = (x0 + x1) / 2, ym = h(m);
                    if (y0 * ym <= 0) { x1 = m; y1 = ym; } else { x0 = m; y0 = ym; }
                }
                fix.push((x0 + x1) / 2);
            }
        }
        leinwand(canvas, { x0: lo, x1: hi, y0: lo, y1: hi }, (ctx, X, Y, F, w) => {
            ctx.strokeStyle = F.muted;
            ctx.setLineDash([5, 4]);
            ctx.beginPath(); ctx.moveTo(X(lo), Y(lo)); ctx.lineTo(X(hi), Y(hi)); ctx.stroke();
            ctx.setLineDash([]);
            ctx.strokeStyle = F.fach;
            ctx.lineWidth = 2.4;
            ctx.beginPath();
            let an = false;
            for (let px = 0; px <= w; px++) {
                const x = lo + ((hi - lo) * px) / w, y = f(x);
                if (!Number.isFinite(y) || Math.abs(y) > 1e6) { an = false; continue; }
                an ? ctx.lineTo(X(x), Y(y)) : ctx.moveTo(X(x), Y(y));
                an = true;
            }
            ctx.stroke();
            ctx.strokeStyle = F.warn;
            ctx.lineWidth = 1.6;
            ctx.beginPath();
            ctx.moveTo(X(folge[0]), Y(folge[0]));
            for (let i = 0; i + 1 < folge.length; i++) {
                ctx.lineTo(X(folge[i]), Y(folge[i + 1]));
                ctx.lineTo(X(folge[i + 1]), Y(folge[i + 1]));
            }
            ctx.stroke();
            ctx.font = "600 11px Inter, system-ui, sans-serif";
            folge.slice(0, 6).forEach((x, i) => {
                ctx.fillStyle = F.warn;
                ctx.beginPath(); ctx.arc(X(x), Y(x), 3.4, 0, 7); ctx.fill();
                ctx.fillStyle = F.text;
                ctx.textAlign = "left";
                ctx.fillText(`a${"₁₂₃₄₅₆"[i]}`, X(x) + 6, Y(x) + 10);
            });
            for (const L of fix) {
                ctx.strokeStyle = F.text;
                ctx.lineWidth = 2;
                ctx.beginPath(); ctx.arc(X(L), Y(L), 6, 0, 7); ctx.stroke();
            }
        });
        // Auswertung
        const diffs = folge.slice(1).map((x, i) => x - folge[i]);
        const wachsend = diffs.every((d) => d >= -1e-12), fallend = diffs.every((d) => d <= 1e-12);
        const naechster = fix.length ? fix.reduce((b, L) => (Math.abs(L - folge[folge.length - 1]) < Math.abs(b - folge[folge.length - 1]) ? L : b)) : NaN;
        const LT = Number.isFinite(naechster) ? bruch(naechster) ?? zahl(naechster, 6) : null;
        const abl = Number.isFinite(naechster) ? Math.abs(df(naechster)) : NaN;
        const werte = folge.slice(0, 7).map((x, i) => `a_{${i + 1}} = ${bruch(x) ?? zahl(x, 6)}`).join(",\\ ");
        const knoten = [tex(werte + (folge.length > 7 ? ",\\ \\dots" : ""))];
        let text = `a₁ = ${zahl(a1)}, aₙ₊₁ = ${st.f}. `;
        const mono = wachsend && !fallend ? "monoton wachsend" : fallend && !wachsend ? "monoton fallend" : wachsend && fallend ? "konstant" : "nicht monoton";
        const konv = Number.isFinite(naechster) && Math.abs(folge[folge.length - 1] - naechster) < 1e-3;
        knoten.push(el("p", {}, el("b", {}, "Beobachtung: "), `Die Folge ist ${mono}`,
            Number.isFinite(naechster) ? [" und läuft ", konv ? "auf den Fixpunkt " : "in der Nähe des Fixpunkts ", tex(`L = ${LT}`, false), konv ? " zu." : " vorbei."] : " – im Bild gibt es keinen Fixpunkt.",
            Number.isFinite(abl) ? [" Steigung dort: ", tex(`|f'(L)| \\approx ${zahl(abl, 3)}`, false), abl < 1 ? " < 1 – anziehender Fixpunkt." : abl > 1 ? " > 1 – abstoßend, die Folge läuft weg." : "."] : ""));
        text += `Beobachtung: ${mono}` + (Number.isFinite(naechster) ? `, Fixpunkt L = ${zahl(naechster, 6)}${Number.isFinite(abl) ? `, |f'(L)| ≈ ${zahl(abl, 3)}` : ""}.` : ".");
        if (konv && (wachsend || fallend) && !(wachsend && fallend)) {
            const rel = fallend ? "\\ge" : "\\le";
            knoten.push(el("p", {}, el("b", {}, "So schreibst du es in der Klausur: "), `(1) Induktion: `, tex(`a_n ${rel} ${LT}`, false),
                ` für alle n. (2) Damit `, tex(`a_{n+1} - a_n ${fallend ? "\\le" : "\\ge"} 0`, false), ` – ${mono}. (3) ${mono[0].toUpperCase() + mono.slice(1)} und ${fallend ? "nach unten" : "nach oben"} beschränkt ⇒ konvergent (Monotoniekriterium). (4) Grenzwert aus der Fixpunktgleichung `,
                tex(`L = f(L) \\Rightarrow L = ${LT}`, false), "."));
            text += ` Klausur: Induktion aₙ ${fallend ? "≥" : "≤"} ${zahl(naechster, 6)}, dann Monotonie, Monotoniekriterium, Grenzwert aus L = f(L).`;
        } else if (!wachsend && !fallend && konv) {
            knoten.push(el("p", { class: "muted" }, "Die Folge springt um den Fixpunkt herum – das Monotoniekriterium greift nicht direkt. Typische Lösung: Teilfolgen (gerade/ungerade n) einzeln betrachten oder Kontraktion zeigen."));
        }
        g.setze(knoten, text);
    }

    [fIn, aIn].forEach((x) => x.addEventListener("input", zeichne));
    kIn.addEventListener("input", zeichne);
    window.addEventListener("resize", zeichne, { passive: true });
    requestAnimationFrame(zeichne);
    return g.box;
}

// ---------------------------------------------------------------------------
// Reihen-Labor: Partialsummen und Kenngrößen
// ---------------------------------------------------------------------------

const REIHEN_VORLAGEN = [
    { name: "2025 A a)", f: "(2n^2+4n)/(8n^3-n)" },
    { name: "2025 A b)", f: "(2^n+3^n)/4^n" },
    { name: "2025 A c)", f: "(-1)^n * n/(2n^2+2)" },
    { name: "n!/nⁿ", f: "n!/n^n" },
    { name: "2026 b)", f: "6^n/(2n)!" },
    { name: "2026 c)", f: "(-1)^n * 3n^2/(4n^2+1)" },
    { name: "2026 d) Schein-Teleskop", f: "1/(4n-1) - 1/(4n+1)" },
    { name: "Harmonisch 1/n", f: "1/n" },
];

function reihenLabor(p) {
    const start = { ...REIHEN_VORLAGEN[0], ...speicher.get("vis.reihe", {}), ...params(p) };
    const st = { f: start.f, t: +(start.t || 2) };
    const fIn = el("input", { class: "feld mono", value: st.f, spellcheck: "false" });
    const nIn = el("input", { type: "range", min: "1", max: "3.3", step: "0.01", value: String(st.t) });
    const nLabel = el("b");
    const canvas = el("canvas", { "aria-label": "Partialsummen" });
    const g = geruest("Reihen-Labor: Partialsummen und Kriterien", REIHEN_VORLAGEN, (v) => { fIn.value = v.f; zeichne(); });
    g.box.append(
        el("div", { class: "vis-steuer" }, feld("Glied aₙ (Variable n, Start bei n = 1)", fIn, "breit"), el("label", { class: "breit" }, el("span", {}, "Partialsummen bis n = ", nLabel), nIn)),
        canvas, g.ausgabe,
        el("div", { class: "vis-hinweis" }, "Linie: Partialsummen sₙ = a₁ + … + aₙ. Punkte unten: die Glieder aₙ selbst. Numerik ist kein Beweis – sie zeigt dir aber, welches Kriterium passt."));

    function zeichne() {
        st.f = fIn.value; st.t = +nIn.value;
        const Nn = Math.round(10 ** st.t);
        nLabel.textContent = Nn.toLocaleString("de-DE");
        speicher.set("vis.reihe", { f: st.f, t: st.t });
        let f;
        try { f = funktion(st.f, "n"); } catch (e) {
            return g.setze([el("div", { class: "rueckmeldung bad" }, "Kann aₙ nicht lesen: " + e.message)], "");
        }
        const L = Math.min(4 * Nn, 8000);
        const a = [], s = [];
        let sum = 0, ende = L;
        for (let n = 1; n <= L; n++) {
            const v = f(n);
            if (!Number.isFinite(v)) { ende = n - 1; break; }
            a.push(v);
            sum += v;
            s.push(sum);
        }
        if (!a.length) return g.setze([el("div", { class: "rueckmeldung bad" }, "Keine auswertbaren Glieder.")], "");
        const sichtbar = Math.min(Nn, ende);
        const sv = s.slice(0, sichtbar), av = a.slice(0, sichtbar);
        let y0 = Math.min(0, ...sv), y1 = Math.max(0, ...sv);
        const pad = (y1 - y0 || 1) * 0.12;
        y0 -= pad; y1 += pad;
        leinwand(canvas, { x0: 0, x1: sichtbar + 1, y0, y1 }, (ctx, X, Y, F) => {
            ctx.strokeStyle = F.muted;
            ctx.beginPath(); ctx.moveTo(X(0), Y(0)); ctx.lineTo(X(sichtbar + 1), Y(0)); ctx.stroke();
            ctx.fillStyle = F.muted;
            const amax = Math.max(...av.map(Math.abs)) || 1, skala = ((y1 - y0) * 0.22) / amax;
            av.forEach((v, i) => { if (sichtbar <= 400 || i % Math.ceil(sichtbar / 400) === 0) { ctx.globalAlpha = 0.5; ctx.fillRect(X(i + 1) - 1, Y(0), 2, Y(v * skala) - Y(0)); } });
            ctx.globalAlpha = 1;
            ctx.strokeStyle = F.fach;
            ctx.lineWidth = 2.2;
            ctx.beginPath();
            sv.forEach((v, i) => (i ? ctx.lineTo(X(i + 1), Y(v)) : ctx.moveTo(X(i + 1), Y(v))));
            ctx.stroke();
            if (sichtbar <= 60) {
                ctx.fillStyle = F.fach;
                sv.forEach((v, i) => { ctx.beginPath(); ctx.arc(X(i + 1), Y(v), 2.6, 0, 7); ctx.fill(); });
            }
        });
        // Kenngrößen
        const ok = (n) => n < a.length && Number.isFinite(a[n - 1]) && Number.isFinite(a[n]) && a[n - 1] !== 0 && a[n] !== 0;
        let stellen = [10, 100, 1000].filter(ok);
        if (stellen.length < 2) stellen = [...new Set([5, 10, 20, 40, 60, 80].filter(ok).slice(-3).concat(stellen))].sort((x, y) => x - y);
        const q = (n) => Math.abs(a[n] / a[n - 1]), w = (n) => Math.abs(a[n - 1]) ** (1 / n);
        const zeilen = stellen.map((n) => el("tr", {}, el("td", {}, `n = ${n.toLocaleString("de-DE")}`), el("td", {}, zahl(a[n - 1])), el("td", {}, zahl(q(n), 4)), el("td", {}, zahl(w(n), 4)), el("td", {}, zahl(s[n - 1], 6))));
        const tabelle = el("table", { class: "vis-kennzahlen" }, el("tr", {}, el("th", {}, ""), el("th", {}, "aₙ"), el("th", {}, "|aₙ₊₁/aₙ|"), el("th", {}, "ⁿ√|aₙ|"), el("th", {}, "sₙ")), zeilen);
        // Deutung
        const letzte = a.length, gross = Math.abs(a[letzte - 1]), mitte = Math.abs(a[Math.floor(letzte / 2) - 1] ?? NaN);
        const vorzeichen = a.slice(0, 40).filter((v, i) => i && Math.sign(v) !== Math.sign(a[i - 1])).length > 15;
        const qn = stellen.length ? q(stellen.at(-1)) : NaN;
        const punkte = [];
        let text = `Reihe Σ ${st.f}: `;
        if (gross > 1e-3 && gross >= mitte * 0.9) {
            punkte.push(["bad", "Die Glieder gehen nicht gegen 0 (|aₙ| bleibt bei etwa " + zahl(gross, 3) + ") ⇒ divergent nach dem Nullfolgenkriterium. Leibniz oder Quotient brauchst du gar nicht."]);
            text += "Glieder keine Nullfolge ⇒ divergent.";
        } else if (Number.isFinite(qn) && qn < 0.97) {
            punkte.push(["ok", `Quotient |aₙ₊₁/aₙ| → ≈ ${zahl(qn, 3)} < 1 ⇒ absolut konvergent (Quotientenkriterium).`]);
            text += `Quotient → ${zahl(qn, 3)} < 1 ⇒ absolut konvergent.`;
        } else if (Number.isFinite(qn) && qn > 1.03) {
            punkte.push(["bad", `Quotient → ≈ ${zahl(qn, 3)} > 1 ⇒ divergent (Quotientenkriterium).`]);
            text += `Quotient → ${zahl(qn, 3)} > 1 ⇒ divergent.`;
        } else {
            punkte.push(["warn", "Quotient → 1: Das Quotientenkriterium liefert hier keine Aussage. Vergleichs-/Grenzwertkriterium mit Σ 1/nᵖ oder – bei wechselndem Vorzeichen – Leibniz."]);
            text += "Quotient → 1 (keine Aussage).";
            if (vorzeichen) {
                const betrag = a.map(Math.abs);
                const fallend = betrag.slice(0, 200).every((v, i) => !i || v <= betrag[i - 1] + 1e-15);
                punkte.push(["", `Vorzeichen wechseln ab: Leibniz prüfen – |aₙ| ist ${fallend ? "monoton fallend" : "nicht monoton fallend"} und geht gegen 0. Für absolute Konvergenz die Betragsreihe getrennt untersuchen.`]);
                text += " Alternierend: Leibniz prüfen, Betragsreihe getrennt.";
            } else if (ende >= 4 * Math.min(Nn, 2000)) {
                const N1 = Math.min(Nn, 2000), d1 = s[2 * N1 - 1] - s[N1 - 1], d2 = s[4 * N1 - 1] - s[2 * N1 - 1];
                const r = d2 / d1, pEst = 1 - Math.log2(r);
                if (Number.isFinite(pEst) && d1 > 0) {
                    punkte.push([pEst > 1.15 ? "ok" : "bad", `Beim Verdoppeln von n wächst sₙ um das ${zahl(r, 3)}-Fache des vorigen Zuwachses – das verhält sich wie Σ 1/nᵖ mit p ≈ ${zahl(pEst, 2)}. ` +
                        (pEst > 1.15 ? "p > 1 ⇒ konvergent (Majorante/Grenzwertkriterium mit Σ 1/nᵖ)." : "p ≤ 1 ⇒ divergent (Minorante/Grenzwertkriterium mit Σ 1/n).")]);
                    text += ` Verhält sich wie Σ 1/n^${zahl(pEst, 2)}.`;
                }
            }
        }
        if (ende < L) punkte.push(["", `Ab n = ${ende + 1} sind die Glieder zu groß/klein für die Rechnung – angezeigt bis dort.`]);
        g.setze([tabelle, el("ul", { class: "vis-deutung" }, punkte.map(([k, t]) => el("li", { class: k }, t)))], text + " (Numerik, kein Beweis.)");
    }

    fIn.addEventListener("input", zeichne);
    nIn.addEventListener("input", zeichne);
    window.addEventListener("resize", zeichne, { passive: true });
    requestAnimationFrame(zeichne);
    return g.box;
}

export const VISUAL = {
    epsband: { titel: "ε-Band", baue: epsBand },
    spinnweb: { titel: "Spinnweb", baue: spinnweb },
    reihen: { titel: "Reihen-Labor", baue: reihenLabor },
};
