// Gemeinsame Helfer: API, Darstellung (Markdown + LaTeX), kleine DOM-Helfer.

export async function api(pfad, body, methode) {
    const opts = body === undefined && !methode
        ? {}
        : body instanceof FormData
            ? { method: "POST", body, headers: { "X-Lernzentrum": "1" } }
            : { method: methode || "POST", body: JSON.stringify(body ?? {}), headers: { "Content-Type": "application/json", "X-Lernzentrum": "1" } };
    const res = await fetch(pfad, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.fehler || `Fehler ${res.status}`);
    return data;
}

export function el(tag, attrs = {}, ...kinder) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
        if (v === undefined || v === null || v === false) continue;
        if (k === "class") e.className = v;
        else if (k === "html") e.innerHTML = v;
        else if (k === "text") e.textContent = v;
        else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
        else if (k === "style" && typeof v === "object") {
            for (const [sk, sv] of Object.entries(v)) sk.startsWith("--") ? e.style.setProperty(sk, sv) : (e.style[sk] = sv);
        }
        else e.setAttribute(k, v === true ? "" : v);
    }
    for (const k of kinder.flat(Infinity)) if (k !== null && k !== undefined && k !== false) e.append(k instanceof Node ? k : document.createTextNode(String(k)));
    return e;
}

/** Führende Emojis aus Titeln in den Fach-Daten entfernen (die Oberfläche kommt ohne aus). */
export const ohneEmoji = (text) => String(text ?? "").replace(/^[\p{Extended_Pictographic}\p{Emoji_Presentation}\uFE0F\u200D\s]+/u, "");

let toastTimer;
export function toast(text) {
    const t = document.getElementById("toast");
    t.textContent = text;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove("show"), 2400);
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

/**
 * Kleines Markdown mit geschütztem LaTeX: Absätze, # Überschriften, **fett**, *kursiv*, `code`, ```Blöcke```,
 * Listen (auch direkt unter einer Textzeile), > Zitat, --- Linie, einfache | Tabellen |.
 * LaTeX in $…$, $$…$$ sowie \(…\) und \[…\] (so schreiben es viele lokale Modelle).
 */
export function markdown(text) {
    const schutz = [];
    const sichern = (s) => `\u0000${schutz.push(s) - 1}\u0000`;
    let t = String(text ?? "").replace(/\r\n?/g, "\n");
    t = t.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => `\n\n${sichern(`<pre><code class="lang-${esc(lang)}">${esc(code.replace(/\n$/, ""))}</code></pre>`)}\n\n`);
    t = t.replace(/\\\[([\s\S]+?)\\\]/g, (_, f) => sichern(esc(`$$${f}$$`)));
    t = t.replace(/\\\(([\s\S]+?)\\\)/g, (_, f) => sichern(esc(`$${f.replace(/\n/g, " ")}$`)));
    t = t.replace(/\$\$([\s\S]+?)\$\$/g, (m) => sichern(esc(m)));
    t = t.replace(/\$([^$\n]+?)\$/g, (m) => sichern(esc(m)));
    t = t.replace(/`([^`\n]+)`/g, (_, c) => sichern(`<code>${esc(c)}</code>`));

    const LISTE = /^\s*([-*•]|\d+[.)])\s+/;
    const istTabelle = (z) => /^\s*\|.*\|\s*$/.test(z);
    const zellen = (z) => z.trim().replace(/^\||\|$/g, "").split("|").map((c) => inline(c.trim()));
    const aus = [];
    let absatz = [];
    const absatzEnde = () => {
        if (!absatz.length) return;
        const roh = absatz.join("\n");
        aus.push(/^\u0000\d+\u0000$/.test(roh.trim()) ? roh.trim() : `<p>${inline(roh).replace(/\n/g, "<br>")}</p>`);
        absatz = [];
    };
    const zeilen = t.split("\n");
    for (let i = 0; i < zeilen.length; i++) {
        const z = zeilen[i];
        const kopf = z.match(/^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/);
        if (!z.trim()) absatzEnde();
        else if (kopf) {
            absatzEnde();
            const stufe = Math.min(4, kopf[1].length + 1); // „#“ wird h2 – h1 gehört der Seite
            aus.push(`<h${stufe}>${inline(kopf[2])}</h${stufe}>`);
        } else if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(z)) {
            absatzEnde();
            aus.push("<hr>");
        } else if (LISTE.test(z)) {
            absatzEnde();
            const ol = /^\s*\d/.test(z);
            const punkte = [];
            for (; i < zeilen.length && zeilen[i].trim() && (LISTE.test(zeilen[i]) || /^\s{2,}\S/.test(zeilen[i])); i++) {
                if (LISTE.test(zeilen[i])) punkte.push(zeilen[i].replace(LISTE, ""));
                else punkte[punkte.length - 1] += "\n" + zeilen[i].trim(); // eingerückte Fortsetzung
            }
            i--;
            aus.push(`<${ol ? "ol" : "ul"}>${punkte.map((p) => `<li>${inline(p).replace(/\n/g, "<br>")}</li>`).join("")}</${ol ? "ol" : "ul"}>`);
        } else if (/^>\s?/.test(z)) {
            absatzEnde();
            const zitat = [];
            for (; i < zeilen.length && /^>\s?/.test(zeilen[i]); i++) zitat.push(zeilen[i].replace(/^>\s?/, ""));
            i--;
            aus.push(`<blockquote>${inline(zitat.join("\n")).replace(/\n/g, "<br>")}</blockquote>`);
        } else if (istTabelle(z) && i + 1 < zeilen.length && /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(zeilen[i + 1]) && zeilen[i + 1].includes("-")) {
            absatzEnde();
            const kopfZeile = zellen(z);
            const reihen = [];
            for (i += 2; i < zeilen.length && istTabelle(zeilen[i]); i++) reihen.push(zellen(zeilen[i]));
            i--;
            aus.push(`<div class="tabelle-wrap"><table class="md-tabelle"><thead><tr>${kopfZeile.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>${
                reihen.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
        } else absatz.push(z);
    }
    absatzEnde();
    return aus.join("").replace(/\u0000(\d+)\u0000/g, (_, i) => schutz[+i]);

    function inline(s) {
        return s.split(/(\u0000\d+\u0000)/).map((teil) => /^\u0000\d+\u0000$/.test(teil) ? teil
            : esc(teil).replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>")).join("");
    }
}

/** LaTeX in einem Element rendern ($...$ und $$...$$). */
export function mathe(node) {
    if (!window.renderMathInElement) return node;
    try {
        window.renderMathInElement(node, {
            delimiters: [{ left: "$$", right: "$$", display: true }, { left: "$", right: "$", display: false }],
            throwOnError: false,
            strict: "ignore",
        });
    } catch { /* kaputtes LaTeX nicht fatal */ }
    return node;
}

export function md(text, tag = "div", cls = "") {
    return mathe(el(tag, { class: cls, html: markdown(text) }));
}

export function tex(formel, display = true) {
    const span = el(display ? "div" : "span", { class: "formel" });
    if (!formel) return span;
    try {
        window.katex.render(formel, span, { displayMode: display, throwOnError: false, strict: "ignore" });
    } catch {
        span.textContent = formel;
    }
    return span;
}

export const speicher = {
    get(k, d) { try { const v = localStorage.getItem("lz." + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("lz." + k, JSON.stringify(v)); } catch { /* privat */ } },
};

/** Ausdruck (Python/sympy-Stil) für die Vorschau in LaTeX umwandeln – über math.js. */
export function ausdruckVorschau(text) {
    if (!text.trim() || !window.math) return "";
    try {
        const t = text.replace(/\*\*/g, "^").replace(/\bln\(/g, "log(").replace(/\boo\b/g, "Infinity");
        return window.math.parse(t).toTex({ parenthesis: "auto", implicit: "hide" });
    } catch {
        return null;
    }
}
