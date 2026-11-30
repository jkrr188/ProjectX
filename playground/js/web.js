// Baut aus HTML, CSS, JS, JSX und TypeScript ein Dokument für das Vorschau-iframe.
// npm-Pakete werden per Import Map über esm.sh geladen, React-Komponenten automatisch gerendert.

const BABEL_URL = "https://cdn.jsdelivr.net/npm/@babel/standalone@7.29.15/babel.min.js";
const TAILWIND_URL = "https://cdn.tailwindcss.com/3.4.17";
const REACT_VERSION = "18.3.1";
const ESM = "https://esm.sh/";

const NODE_ONLY = new Set(["fs", "path", "os", "child_process", "readline", "readline/promises", "http", "https", "net",
    "process", "stream", "zlib", "worker_threads", "cluster", "dgram", "dns", "tls", "fs/promises", "prompt-sync",
    "util", "events", "url", "buffer", "assert", "perf_hooks", "v8", "vm", "module", "timers"]);

// Für diese Node-Module gibt es einen brauchbaren Ersatz im Browser
const SHIMMED = new Set(["readline", "readline/promises", "prompt-sync", "process"]);

let babelPromise = null;

function loadScript(src) {
    return new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = src;
        s.onload = resolve;
        s.onerror = () => reject(new Error(`Konnte ${src} nicht laden – keine Internetverbindung?`));
        document.head.append(s);
    });
}

function loadBabel() {
    if (window.Babel) return Promise.resolve(window.Babel);
    babelPromise ??= loadScript(BABEL_URL).then(() => window.Babel);
    return babelPromise;
}

const escapeScript = (code) => code.replace(/<\/script/gi, "<\\/script").replace(/<!--/g, "<\\!--");
const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

/** Läuft im iframe: leitet console.* und Fehler an den Playground weiter. */
function bridgeScript(runId) {
    return bridgeSource(runId).replace(/\n\s*/g, " ");
}

function bridgeSource(runId) {
    return `<script>(() => {
  const RUN = ${JSON.stringify(runId)};
  const seen = new WeakSet();
  const fmt = (v, d = 0) => {
    try {
      if (typeof v === "string") return d ? JSON.stringify(v) : v;
      if (v === undefined) return "undefined";
      if (typeof v === "function") return "ƒ " + (v.name || "anonymous") + "()";
      if (typeof v === "symbol" || typeof v === "bigint") return String(v);
      if (v instanceof Error) return (v.stack && v.stack.includes(v.message)) ? v.stack : v.name + ": " + v.message;
      if (typeof Element !== "undefined" && v instanceof Element) return "<" + v.tagName.toLowerCase() + (v.id ? "#" + v.id : "") + (v.className && typeof v.className === "string" ? "." + v.className.trim().split(/\\s+/).join(".") : "") + ">";
      if (v === null || typeof v !== "object") return String(v);
      if (seen.has(v)) return "[Zirkulär]";
      if (d > 3) return Array.isArray(v) ? "[…]" : "{…}";
      seen.add(v);
      let out;
      if (Array.isArray(v)) out = "[" + v.slice(0, 100).map((x) => fmt(x, d + 1)).join(", ") + (v.length > 100 ? ", …" : "") + "]";
      else if (v instanceof Map) out = "Map(" + v.size + ") {" + [...v].slice(0, 50).map(([k, x]) => fmt(k, d + 1) + " => " + fmt(x, d + 1)).join(", ") + "}";
      else if (v instanceof Set) out = "Set(" + v.size + ") {" + [...v].slice(0, 50).map((x) => fmt(x, d + 1)).join(", ") + "}";
      else if (v instanceof Date) out = v.toISOString();
      else if (v instanceof Promise) out = "Promise {…}";
      else {
        const name = v.constructor && v.constructor.name !== "Object" ? v.constructor.name + " " : "";
        out = name + "{" + Object.keys(v).slice(0, 50).map((k) => k + ": " + fmt(v[k], d + 1)).join(", ") + "}";
      }
      seen.delete(v);
      return out;
    } catch (e) { return String(v); }
  };
  const send = (level, args) => {
    if (typeof args[0] === "string" && args[0].includes("cdn.tailwindcss.com should not be used in production")) return;
    try { parent.postMessage({ __px: RUN, level, text: args.map((a) => fmt(a)).join(" ") }, "*"); } catch (e) {}
  };
  for (const level of ["log", "info", "warn", "error", "debug"]) {
    const orig = console[level].bind(console);
    console[level] = (...args) => { send(level, args); orig(...args); };
  }
  console.table = (data) => send("log", [data]);
  console.clear = () => send("clear", []);
  let shown = 0;
  const overlay = (msg) => {
    if (shown++ > 2) return;
    const show = () => {
      const box = document.createElement("div");
      box.setAttribute("style", "position:fixed;left:12px;right:12px;bottom:12px;z-index:2147483647;background:#2b1215;color:#ffb4b4;border:1px solid #f2555a;border-radius:8px;padding:10px 12px;font:12px/1.5 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;max-height:40vh;overflow:auto;box-shadow:0 8px 30px rgba(0,0,0,.4)");
      box.textContent = msg;
      box.title = "Klicken zum Schließen";
      box.onclick = () => box.remove();
      document.body.append(box);
    };
    document.body ? show() : addEventListener("DOMContentLoaded", show);
  };
  const stubFn = (name) => new Proxy(function () {}, {
    get: (t, k) => (k === Symbol.toPrimitive || k === "then") ? undefined : stubFn(name + "." + String(k)),
    apply: () => { throw new Error(name + "() gibt es im Browser nicht (Node.js-Modul)."); },
    construct: () => { throw new Error(name + " gibt es im Browser nicht (Node.js-Modul)."); },
  });
  const ask = (q) => { const v = prompt(String(q || "")); console.log(String(q || "") + (v ?? "")); return v ?? ""; };
  const readline = {
    createInterface: () => {
      const rl = {
        question: (q, opts, cb) => { cb = typeof opts === "function" ? opts : cb; const v = ask(q); setTimeout(() => cb && cb(v), 0); return Promise.resolve(v); },
        close: () => {}, on: () => rl, once: () => rl, prompt: () => {}, setPrompt: () => {}, write: () => {}, pause: () => rl, resume: () => rl,
        [Symbol.asyncIterator]: async function* () { while (true) { const v = prompt("Eingabe (Abbrechen = Ende):"); if (v === null) return; yield v; } },
      };
      return rl;
    },
  };
  globalThis.process ??= { env: { NODE_ENV: "development" }, argv: ["node", "main.js"], platform: "browser", version: "v20.0.0", versions: {},
    exit: () => {}, on: () => {}, cwd: () => "/", nextTick: (f, ...a) => queueMicrotask(() => f(...a)),
    stdout: { write: (s) => { console.log(String(s).replace(/\\n$/, "")); return true; } }, stderr: { write: (s) => { console.error(String(s).replace(/\\n$/, "")); return true; } }, stdin: stubFn("process.stdin") };
  globalThis.__pxNode = (name) => name === "readline" || name === "readline/promises" ? readline
    : name === "prompt-sync" ? (() => ask) : name === "process" ? globalThis.process : stubFn(name);
  addEventListener("error", (e) => {
    const t = e.target;
    const what = t && t.tagName === "SCRIPT" ? (t.src ? "Skript " + t.src : "Ein Import (Paketname richtig geschrieben?)") : t && (t.src || t.href);
    const msg = e.error ? fmt(e.error) : (e.message || "Konnte nicht geladen werden: " + (what || "?"));
    send("error", [msg]);
    overlay(msg);
  }, true);
  addEventListener("unhandledrejection", (e) => {
    const msg = "Unbehandelter Promise-Fehler: " + fmt(e.reason);
    send("error", [msg]);
    overlay(msg);
  });
  addEventListener("DOMContentLoaded", () => send("ready", []));
})();<\/script>`;
}

function isBare(spec) {
    return !/^(\.{0,2}\/|https?:|data:|blob:|#)/.test(spec);
}

/** Findet alle import-Quellen in JS-Code. */
function findImports(code) {
    const specs = new Set();
    const patterns = [
        /\bimport\s+(?:[\w*${}\s,]+?\s+from\s+)?["']([^"']+)["']/g,
        /\bexport\s+(?:\*|\{[^}]*\})\s+from\s+["']([^"']+)["']/g,
        /\bimport\s*\(\s*["']([^"']+)["']\s*\)/g,
    ];
    for (const re of patterns) for (const m of code.matchAll(re)) specs.add(m[1]);
    return [...specs];
}

/**
 * CommonJS -> ES-Module: jedes require("x") wird zu einem Import (in Zeile 1, damit die
 * Zeilennummern stimmen). Node-Module bekommen einen Ersatz bzw. Platzhalter.
 */
function convertRequire(code, notes) {
    if (!/\brequire\s*\(/.test(code)) return code;
    const seen = new Map();
    code = code.replace(/\brequire\s*\(\s*["']([^"']+)["']\s*\)/g, (m, spec) => {
        const name = spec.replace(/^node:/, "");
        if (NODE_ONLY.has(name)) {
            if (!SHIMMED.has(name)) notes.push(`"${name}" ist ein Node.js-Modul und läuft nicht im Browser.`);
            return `__pxNode(${JSON.stringify(name)})`;
        }
        if (!seen.has(spec)) seen.set(spec, `__req${seen.size}`);
        const v = seen.get(spec);
        return `(${v}.default ?? ${v})`;
    });
    const imports = [...seen].map(([spec, v]) => `import * as ${v} from ${JSON.stringify(spec)};`).join(" ");
    return imports ? imports + " " + code : code;
}

function buildImportMap(specs, usesReact) {
    const imports = {};
    if (usesReact) {
        Object.assign(imports, {
            "react": `${ESM}react@${REACT_VERSION}`,
            "react/": `${ESM}react@${REACT_VERSION}/`,
            "react-dom": `${ESM}react-dom@${REACT_VERSION}`,
            "react-dom/": `${ESM}react-dom@${REACT_VERSION}/`,
        });
    }
    for (const spec of specs) {
        if (!isBare(spec) || imports[spec]) continue;
        if (/^react(-dom)?(\/|$)/.test(spec) && usesReact) continue;
        const ext = usesReact ? "?external=react,react-dom" : "";
        imports[spec] = `${ESM}${spec.replace(/^npm:/, "")}${ext}`;
    }
    return Object.keys(imports).length ? `<script type="importmap">${JSON.stringify({ imports })}<\/script>` : "";
}

const TW_CLASS = /^(?:[a-z0-9]+:)*-?(?:flex|grid|block|inline-block|inline-flex|hidden|container|relative|absolute|fixed|sticky|truncate|uppercase|italic|underline|rounded(?:-[\w[\]]+)?|shadow(?:-\w+)?|border(?:-[\w[\]#]+)?|ring(?:-\w+)?|font-(?:thin|light|normal|medium|semibold|bold|extrabold|black|sans|serif|mono)|text-(?:xs|sm|base|lg|\d?xl|left|center|right|white|black|[a-z]+-\d{2,3}|\[[^\]]+\])|bg-(?:white|black|transparent|gradient-to-\w+|[a-z]+-\d{2,3}|\[[^\]]+\])|from-\S+|to-\S+|via-\S+|(?:p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|gap-[xy]|space-[xy]|w|h|min-w|min-h|max-w|max-h|top|left|right|bottom|inset|translate-[xy])-[\w./[\]%-]+|items-\w+|justify-\w+|place-\w+-?\w*|self-\w+|tracking-\w+|leading-\w+|opacity-\d+|z-\d+|order-\w+|col-span-\w+|grid-cols-\w+|transition(?:-\w+)?|duration-\d+|ease-\w+|cursor-\w+|overflow-\w+|object-\w+|aspect-\w+|animate-\w+|backdrop-\S+|blur(?:-\w+)?|divide-\S+)$/;

function looksLikeTailwind(code) {
    const classes = [...code.matchAll(/\bclass(?:Name)?\s*=\s*\{?\s*["'`]([^"'`]*)/g)].map((m) => m[1]).join(" ");
    const hits = classes.split(/\s+/).filter((t) => TW_CLASS.test(t)).length;
    return hits >= 3;
}

/** CSS- und Node-Imports, die im Browser nicht gehen, aus dem Code holen. */
function extractSpecialImports(code, notes) {
    const links = [];
    code = code.replace(/^\s*import\s+(?:[\w*{}\s,]+\s+from\s+)?["']([^"']+\.css)["']\s*;?\s*$/gm, (line, spec) => {
        if (isBare(spec)) links.push(`<link rel="stylesheet" href="${ESM}${spec}">`);
        else notes.push(`CSS-Datei "${spec}" gibt es hier nicht – Styles bitte direkt einfügen.`);
        return "";
    });
    // Node-Module durch Platzhalter ersetzen, damit der Rest trotzdem läuft
    code = code.replace(/^(\s*)import\s+(?:(\*\s+as\s+\w+|\w+)\s*(?:,\s*(\{[^}]*\}))?|(\{[^}]*\}))\s+from\s+["']((?:node:)?[\w/-]+)["']\s*;?/gm,
        (line, ind, def, named1, named2, spec) => {
            const name = spec.replace(/^node:/, "");
            if (!NODE_ONLY.has(spec) && !NODE_ONLY.has(name)) return line;
            if (!SHIMMED.has(name)) notes.push(`"${name}" ist ein Node.js-Modul und läuft nicht im Browser.`);
            const stub = `__pxNode(${JSON.stringify(name)})`;
            const parts = [];
            if (def) parts.push(`const ${def.replace(/^\*\s+as\s+/, "")} = ${stub};`);
            const named = named1 || named2;
            if (named) parts.push(`const ${named.replace(/(\w+)\s+as\s+(\w+)/g, "$1: $2")} = ${stub};`);
            return ind + parts.join(" ");
        });
    for (const spec of findImports(code)) {
        if (NODE_ONLY.has(spec)) notes.push(`"${spec}" ist ein Node.js-Modul und läuft nicht im Browser.`);
        else if (/^(@\/|~\/)/.test(spec) || (!isBare(spec) && !/^https?:/.test(spec))) {
            notes.push(`Lokaler Import "${spec}" ist nicht verfügbar (nur eine Datei im Playground).`);
        }
    }
    return { code, links };
}

const BASE_STYLE = `<style>html{color-scheme:light}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}</style>`;

function cssShowcase(css) {
    return `<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:system-ui,sans-serif;margin:0;padding:24px;line-height:1.5}</style><style>${css}</style></head>
<body>
<header class="header"><nav class="nav"><a href="#">Start</a> <a href="#">Über uns</a> <a href="#">Kontakt</a></nav></header>
<main class="container">
<h1>Überschrift 1</h1><h2>Überschrift 2</h2><h3>Überschrift 3</h3>
<p>Ein Absatz mit <a href="#">Link</a>, <strong>fettem</strong> und <em>kursivem</em> Text. Lorem ipsum dolor sit amet.</p>
<div class="card box"><h3 class="card-title">Karte</h3><p>Inhalt einer Karte mit der Klasse <code>.card</code>.</p><button class="btn button primary">Button</button> <button class="btn button secondary">Zweiter Button</button></div>
<ul><li>Listenpunkt eins</li><li>Listenpunkt zwei</li></ul>
<form><label>Name <input type="text" placeholder="Eingabefeld"></label> <select><option>Auswahl</option></select> <label><input type="checkbox"> Checkbox</label></form>
<table><thead><tr><th>Spalte</th><th>Wert</th></tr></thead><tbody><tr><td>A</td><td>1</td></tr><tr><td>B</td><td>2</td></tr></tbody></table>
<div class="grid"><div class="item box">1</div><div class="item box">2</div><div class="item box">3</div></div>
</main><footer class="footer">Footer</footer></body></html>`;
}

/**
 * Baut das HTML für das iframe.
 * @returns {Promise<{html: string, notes: string[], consoleOnly: boolean}>}
 */
export async function buildDocument(lang, code, runId, onStatus = () => {}) {
    const notes = [];
    const bridge = bridgeScript(runId);

    if (lang === "html") {
        let html = code;
        const needsTailwind = looksLikeTailwind(html) && !/tailwind/i.test(html);
        const tw = needsTailwind ? `<script src="${TAILWIND_URL}"><\/script>` : "";
        // Bare Imports in <script type="module"> auflösen
        const moduleCode = [...html.matchAll(/<script[^>]*type=["']module["'][^>]*>([\s\S]*?)<\/script>/gi)].map((m) => m[1]).join("\n");
        const map = /<script[^>]*type=["']importmap["']/i.test(html) ? "" : buildImportMap(findImports(moduleCode).filter(isBare), /from\s+["']react/.test(moduleCode));
        for (const m of html.matchAll(/<(?:script|link)[^>]+(?:src|href)=["'](?!https?:|data:|\/\/|#)([^"']+)["']/gi)) {
            notes.push(`Datei "${m[1]}" ist lokal und kann hier nicht geladen werden.`);
        }
        const inject = bridge + map + tw;
        if (/<head[^>]*>/i.test(html)) html = html.replace(/<head[^>]*>/i, (m) => m + inject);
        else if (/<html[^>]*>/i.test(html)) html = html.replace(/<html[^>]*>/i, (m) => m + "<head>" + inject + "</head>");
        else html = `<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">${inject}${BASE_STYLE}</head><body>${html}</body></html>`;
        if (!/<!doctype/i.test(html)) html = "<!doctype html>" + html;
        return { html, notes, consoleOnly: false, lineOffset: 0 };
    }

    if (lang === "css") {
        return { html: cssShowcase(code).replace("<head>", "<head>" + bridge), notes, consoleOnly: false };
    }

    // JavaScript / TypeScript / JSX / TSX
    let js = convertRequire(code, notes);
    const special = extractSpecialImports(js, notes);
    js = special.code;
    const isJsx = lang === "jsx" || lang === "tsx";
    if (lang !== "js") {
        onStatus("Übersetze " + (lang === "ts" ? "TypeScript" : lang === "tsx" ? "TSX" : "JSX") + " …");
        const Babel = await loadBabel();
        const presets = [];
        if (lang === "ts" || lang === "tsx") presets.push(["typescript", { allExtensions: true, isTSX: lang === "tsx", onlyRemoveTypeImports: true }]);
        if (isJsx) presets.push(["react", { runtime: "automatic" }]);
        try {
            js = Babel.transform(js, { presets, filename: "main." + lang, sourceType: "module", retainLines: true }).code;
        } catch (e) {
            throw new Error("Syntaxfehler: " + (e.message || e).replace(/^\/?main\.\w+:\s*/, ""));
        }
    }
    const specs = findImports(js);
    const usesReact = isJsx || specs.some((s) => /^react(-dom)?(\/|$)/.test(s));
    const isModule = specs.length > 0 || /^\s*export\s/m.test(js) || /\bawait\b/.test(js) || isJsx;
    const map = buildImportMap(specs.filter(isBare), usesReact);
    const tw = looksLikeTailwind(code) ? `<script src="${TAILWIND_URL}"><\/script>` : "";
    const head = `<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">${bridge}${map}${tw}${special.links.join("")}${BASE_STYLE}`;

    const mountsItself = /\bcreateRoot\s*\(|\bReactDOM\.render\s*\(|\bhydrateRoot\s*\(|\brender\s*\(\s*<|\brender\s*\(\s*(React\.)?createElement|\bcreateApp\s*\(/.test(js);
    let body;
    if (isJsx && !mountsItself) {
        // Komponente finden und automatisch rendern
        if (!/^\s*export\s+default\b/m.test(js)) {
            const names = [...js.matchAll(/^(?:export\s+)?(?:function\s+([A-Z]\w*)\s*\(|(?:const|let|var)\s+([A-Z]\w*)\s*=\s*(?:\([^)]*\)|\w+)?\s*=>|class\s+([A-Z]\w*)\s+extends)/gm)]
                .map((m) => m[1] || m[2] || m[3]);
            const name = names.includes("App") ? "App" : names[names.length - 1];
            if (name) js += `\nexport default ${name};`;
            else notes.push("Keine React-Komponente gefunden. Tipp: \"export default function App() { … }\"");
        }
        body = `<div id="root"></div>
<script type="text/plain" id="px-src">${escapeScript(js)}<\/script>
<script type="module">
import { createElement } from "react";
import { createRoot } from "react-dom/client";
const src = document.getElementById("px-src").textContent;
const url = URL.createObjectURL(new Blob([src], { type: "text/javascript" }));
const mod = await import(url);
const C = mod.default;
if (C && (typeof C === "function" || C.$$typeof)) createRoot(document.getElementById("root")).render(createElement(C));
<\/script>`;
    } else {
        body = `<div id="root"></div><div id="app"></div>
<script${isModule ? ' type="module"' : ""}>
${escapeScript(js)}
<\/script>`;
    }
    const usesDom = /\b(document|window|alert|confirm|prompt|canvas|requestAnimationFrame|localStorage|HTMLElement|createRoot|ReactDOM)\b/.test(js) || isJsx || usesReact;
    const html = `<!doctype html><html lang="de"><head>${head}</head><body>${body}</body></html>`;
    // Zeilennummern in Fehlermeldungen auf den eigenen Code umrechnen
    const marker = isJsx && !mountsItself ? null : escapeScript(js);
    const before = marker ? html.slice(0, html.indexOf(marker)) : "";
    const lineOffset = marker ? (before.match(/\n/g) || []).length : 0;
    return { html, notes, consoleOnly: !usesDom, lineOffset };
}

export { escapeHtml };
