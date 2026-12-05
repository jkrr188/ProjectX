// Automaten zeichnen (SVG) und bearbeiten (Editor mit Maus und Textform).
import { el, toast } from "./lib.js";

const NS = "http://www.w3.org/2000/svg";
const R = 22;
const W = 680, H = 360;

const svg = (tag, attrs = {}) => {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    return e;
};

/** Startpositionen im Kreis (Startzustand links). */
function layout(a, pos = {}) {
    const zs = a.zustaende || [];
    const n = zs.length;
    const out = { ...pos };
    zs.forEach((z, i) => {
        if (out[z]) return;
        if (n <= 3) {
            out[z] = { x: 90 + i * ((W - 180) / Math.max(1, n - 1 || 1)), y: H / 2 + (i % 2 ? 50 : -10) * (n > 2 ? 1 : 0) };
        } else {
            const w = Math.PI + (i / n) * 2 * Math.PI;
            out[z] = { x: W / 2 + Math.cos(w) * (W / 2 - 80), y: H / 2 + 12 + Math.sin(w) * (H / 2 - 88) };
        }
    });
    return out;
}

function kantenGruppen(a) {
    const g = new Map();
    for (const t of a.uebergaenge || []) {
        const key = `${t.von}\u0001${t.nach}`;
        if (!g.has(key)) g.set(key, { von: t.von, nach: t.nach, zeichen: [] });
        g.get(key).zeichen.push(t.zeichen === "" ? "ε" : t.zeichen);
    }
    return [...g.values()];
}

/** Zeichnet einen Automaten in ein SVG (wird bei jedem Aufruf neu aufgebaut). */
export function zeichnen(ziel, a, pos, opts = {}) {
    ziel.replaceChildren();
    ziel.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const defs = svg("defs");
    const marker = svg("marker", { id: "pfeil" + (opts.id || ""), viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse" });
    marker.append(svg("path", { d: "M0,0 L10,5 L0,10 z", fill: "#7c86a8" }));
    defs.append(marker);
    ziel.append(defs);
    const mid = `url(#pfeil${opts.id || ""})`;
    const aktiv = new Set(opts.aktiv || []);
    const gruppen = kantenGruppen(a);
    const paare = new Set(gruppen.map((g) => `${g.von}\u0001${g.nach}`));

    for (const g of gruppen) {
        const p = pos[g.von], q = pos[g.nach];
        if (!p || !q) continue;
        const grp = svg("g", { class: "kante" + (opts.kante && opts.kante.von === g.von && opts.kante.nach === g.nach ? " aktiv" : "") });
        grp.dataset.von = g.von;
        grp.dataset.nach = g.nach;
        let d, lx, ly;
        if (g.von === g.nach) {
            d = `M ${p.x - 12} ${p.y - R + 4} C ${p.x - 40} ${p.y - 80}, ${p.x + 40} ${p.y - 80}, ${p.x + 12} ${p.y - R + 4}`;
            lx = p.x; ly = p.y - 66;
        } else {
            const dx = q.x - p.x, dy = q.y - p.y, len = Math.hypot(dx, dy) || 1;
            const ux = dx / len, uy = dy / len;
            const krumm = paare.has(`${g.nach}\u0001${g.von}`) ? 30 : 0;
            const sx = p.x + ux * R, sy = p.y + uy * R, ex = q.x - ux * R, ey = q.y - uy * R;
            const cx = (sx + ex) / 2 - uy * krumm, cy = (sy + ey) / 2 + ux * krumm;
            d = `M ${sx} ${sy} Q ${cx} ${cy} ${ex} ${ey}`;
            lx = (sx + 2 * cx + ex) / 4 - uy * 10; ly = (sy + 2 * cy + ey) / 4 + ux * 10 - 4;
        }
        grp.append(svg("path", { d, "marker-end": mid }));
        // breite unsichtbare Klickfläche
        grp.append(svg("path", { d, stroke: "transparent", "stroke-width": "14", fill: "none", style: "pointer-events: stroke" }));
        const t = svg("text", { x: lx, y: ly });
        t.textContent = g.zeichen.join(",");
        grp.append(t);
        ziel.append(grp);
    }
    for (const z of a.zustaende || []) {
        const p = pos[z];
        if (!p) continue;
        const grp = svg("g", { class: "zustand" + (z === a.start ? " start" : "") + (aktiv.has(z) ? " aktiv" : "") + (opts.gewaehlt === z ? " gewaehlt" : ""), transform: `translate(${p.x},${p.y})` });
        grp.dataset.z = z;
        if (z === a.start) grp.append(svg("path", { d: `M ${-R - 30} 0 L ${-R - 2} 0`, stroke: "#7c86a8", "stroke-width": "1.8", "marker-end": mid }));
        grp.append(svg("circle", { r: R, class: "aussen" }));
        if ((a.akzeptierend || []).includes(z)) grp.append(svg("circle", { r: R - 5, fill: "none" }));
        const t = svg("text", { x: 0, y: 0 });
        t.textContent = z.length > 7 ? z.slice(0, 6) + "…" : z;
        grp.append(t);
        if (z.length > 7) grp.append(Object.assign(svg("title"), { textContent: z }));
        ziel.append(grp);
    }
    return ziel;
}

/** Nur anzeigen (für Aufgaben und Lösungen). */
export function anzeige(a, opts = {}) {
    const box = el("div", { class: "automat-anzeige" });
    const s = svg("svg");
    zeichnen(s, a, layout(a), { id: Math.random().toString(36).slice(2, 7), ...opts });
    box.append(s);
    return box;
}

// ---------------------------------------------------------------------------
// Textform: "start: q0", "akzeptierend: q1, q2", "q0 a q1"
// ---------------------------------------------------------------------------

export function alsText(a) {
    const z = [`start: ${a.start || ""}`, `akzeptierend: ${(a.akzeptierend || []).join(", ")}`];
    for (const t of a.uebergaenge || []) z.push(`${t.von} ${t.zeichen || "ε"} ${t.nach}`);
    return z.join("\n");
}

export function ausText(text, alphabet) {
    const a = { zustaende: [], alphabet: alphabet || [], start: "", akzeptierend: [], uebergaenge: [] };
    const add = (z) => { if (z && !a.zustaende.includes(z)) a.zustaende.push(z); };
    for (const roh of text.split("\n")) {
        const zeile = roh.replace(/#.*/, "").trim();
        if (!zeile) continue;
        let m;
        if ((m = zeile.match(/^start\s*:\s*(\S+)/i))) { a.start = m[1]; add(m[1]); continue; }
        if ((m = zeile.match(/^(akzeptierend|final|ende)\s*:\s*(.*)$/i))) {
            a.akzeptierend = m[2].split(/[,\s]+/).filter(Boolean);
            a.akzeptierend.forEach(add);
            continue;
        }
        const teile = zeile.split(/\s+|\s*->\s*/).filter(Boolean);
        if (teile.length === 3) {
            const [von, zeichen, nach] = teile;
            for (const c of zeichen.split(",")) a.uebergaenge.push({ von, zeichen: c === "eps" ? "ε" : c, nach });
            add(von);
            add(nach);
        } else {
            throw new Error(`Zeile nicht verstanden: „${zeile}“ (Format: q0 a q1)`);
        }
    }
    return a;
}

// ---------------------------------------------------------------------------
// Editor
// ---------------------------------------------------------------------------

export function editor({ alphabet = ["a", "b"], automat = null, onChange = () => {} } = {}) {
    let a = automat ? structuredClone(automat) : { zustaende: ["q0"], alphabet, start: "q0", akzeptierend: [], uebergaenge: [] };
    a.alphabet = alphabet;
    let pos = layout(a);
    let modus = "bewegen";
    let gewaehlt = null;
    let quelle = null;
    let ziehen = null;
    const id = Math.random().toString(36).slice(2, 7);

    const flaeche = svg("svg");
    const leiste = el("div", { class: "leiste" });
    const text = el("textarea", { class: "feld textform", hidden: true, spellcheck: "false" });
    const hilfe = el("span", { class: "hilfe" });
    const box = el("div", { class: "automat-editor" }, leiste, flaeche, text);

    const knopf = (label, m, titel) => {
        const b = el("button", { class: "btn sm" + (m === modus ? " aktiv" : ""), type: "button", title: titel, onclick: () => setModus(m) }, label);
        b.dataset.m = m;
        return b;
    };
    const aktion = (label, titel, fn) => el("button", { class: "btn sm ghost", type: "button", title: titel, onclick: fn }, label);

    leiste.append(
        knopf("✋ Bewegen", "bewegen", "Zustände verschieben, anklicken zum Auswählen"),
        knopf("＋ Zustand", "zustand", "Klick auf freie Fläche legt einen Zustand an"),
        knopf("→ Übergang", "kante", "Erst Start-, dann Zielzustand anklicken"),
        knopf("🗑 Löschen", "loeschen", "Zustand oder Übergang anklicken"),
        aktion("▶ Start", "Ausgewählten Zustand zum Startzustand machen", () => { if (gewaehlt) { a.start = gewaehlt; aenderung(); } else toast("Erst einen Zustand anklicken"); }),
        aktion("◎ Akzeptierend", "Ausgewählten Zustand (nicht) akzeptierend machen", () => toggleAkz(gewaehlt)),
        aktion("⌨ Text", "Als Text bearbeiten", () => {
            text.hidden = !text.hidden;
            flaeche.style.display = text.hidden ? "" : "none";
            if (!text.hidden) text.value = alsText(a);
        }),
        aktion("⟲ Leeren", "Neu anfangen", () => {
            if (!confirm("Automat leeren?")) return;
            a = { zustaende: ["q0"], alphabet, start: "q0", akzeptierend: [], uebergaenge: [] };
            pos = layout(a);
            aenderung();
        }),
        hilfe,
    );

    function setModus(m) {
        modus = m;
        quelle = null;
        leiste.querySelectorAll("[data-m]").forEach((b) => b.classList.toggle("aktiv", b.dataset.m === m));
        hilfe.textContent = {
            bewegen: "Doppelklick auf Zustand = akzeptierend umschalten",
            zustand: "Auf freie Fläche klicken",
            kante: "Startzustand anklicken …",
            loeschen: "Zustand oder Übergang anklicken",
        }[m];
        render();
    }

    function toggleAkz(z) {
        if (!z) return toast("Erst einen Zustand anklicken");
        a.akzeptierend = a.akzeptierend.includes(z) ? a.akzeptierend.filter((x) => x !== z) : [...a.akzeptierend, z];
        aenderung();
    }

    function neuerName() {
        let i = 0;
        while (a.zustaende.includes("q" + i)) i++;
        return "q" + i;
    }

    function punkt(e) {
        const r = flaeche.getBoundingClientRect();
        return { x: ((e.clientX - r.left) / r.width) * W, y: ((e.clientY - r.top) / r.height) * H };
    }

    let hervor = {};
    function render() {
        zeichnen(flaeche, a, pos, { id, gewaehlt: quelle || gewaehlt, ...hervor });
    }

    function aenderung() {
        render();
        onChange(a);
    }

    flaeche.addEventListener("pointerdown", (e) => {
        const zEl = e.target.closest(".zustand");
        const kEl = e.target.closest(".kante");
        const p = punkt(e);
        if (modus === "zustand" && !zEl) {
            const name = neuerName();
            a.zustaende.push(name);
            if (!a.start) a.start = name;
            pos[name] = p;
            gewaehlt = name;
            return aenderung();
        }
        if (modus === "loeschen") {
            if (zEl) {
                const z = zEl.dataset.z;
                a.zustaende = a.zustaende.filter((x) => x !== z);
                a.akzeptierend = a.akzeptierend.filter((x) => x !== z);
                a.uebergaenge = a.uebergaenge.filter((t) => t.von !== z && t.nach !== z);
                if (a.start === z) a.start = a.zustaende[0] || "";
                return aenderung();
            }
            if (kEl) {
                a.uebergaenge = a.uebergaenge.filter((t) => !(t.von === kEl.dataset.von && t.nach === kEl.dataset.nach));
                return aenderung();
            }
            return;
        }
        if (modus === "kante" && zEl) {
            const z = zEl.dataset.z;
            if (!quelle) {
                quelle = z;
                hilfe.textContent = `Von ${z} – jetzt den Zielzustand anklicken`;
                return render();
            }
            const zeichen = prompt(`Zeichen für ${quelle} → ${z} (mehrere mit Komma, ε für leeres Wort):`, alphabet[0] || "a");
            if (zeichen) {
                for (const c of zeichen.split(",").map((s) => s.trim()).filter(Boolean)) {
                    const zc = c === "eps" || c === "e" && !alphabet.includes("e") ? "ε" : c;
                    if (!a.uebergaenge.some((t) => t.von === quelle && t.nach === z && t.zeichen === zc)) a.uebergaenge.push({ von: quelle, zeichen: zc, nach: z });
                }
            }
            quelle = null;
            hilfe.textContent = "Startzustand anklicken …";
            return aenderung();
        }
        if (zEl) {
            gewaehlt = zEl.dataset.z;
            ziehen = { z: gewaehlt, dx: pos[gewaehlt].x - p.x, dy: pos[gewaehlt].y - p.y };
            flaeche.setPointerCapture(e.pointerId);
            render();
        } else {
            gewaehlt = null;
            render();
        }
    });
    flaeche.addEventListener("pointermove", (e) => {
        if (!ziehen) return;
        const p = punkt(e);
        pos[ziehen.z] = { x: Math.max(R, Math.min(W - R, p.x + ziehen.dx)), y: Math.max(R + 40, Math.min(H - R, p.y + ziehen.dy)) };
        render();
    });
    flaeche.addEventListener("pointerup", () => { ziehen = null; });
    flaeche.addEventListener("dblclick", (e) => {
        const zEl = e.target.closest(".zustand");
        if (zEl && modus === "bewegen") toggleAkz(zEl.dataset.z);
    });
    text.addEventListener("change", () => {
        try {
            const neu = ausText(text.value, alphabet);
            pos = layout(neu, Object.fromEntries(Object.entries(pos).filter(([z]) => neu.zustaende.includes(z))));
            a = neu;
            aenderung();
        } catch (err) {
            toast(err.message);
        }
    });

    setModus("bewegen");
    return {
        element: box,
        get: () => structuredClone(a),
        set(neu) { a = structuredClone(neu); a.alphabet = alphabet; pos = layout(a); aenderung(); },
        hervorheben(opts) { hervor = opts || {}; render(); },
    };
}
