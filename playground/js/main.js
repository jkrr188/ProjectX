import { setupAssistant } from "./assistant.js";
import { setupCompletion } from "./complete.js";
import { detectLanguage, langFromExtension, LANGS, stripFences } from "./detect.js";
import { EXAMPLES, loadExample } from "./examples.js";
import { PythonRunner } from "./python.js";
import { buildDocument } from "./web.js";

const $ = (sel) => document.querySelector(sel);
const STORE_KEY = "playground.v1";

const el = {
    lang: $("#lang"), detected: $("#detected"), examples: $("#examples"), status: $("#status"),
    run: $("#run"), stop: $("#stop"), menuBtn: $("#menu-btn"), menu: $("#menu"), fileInput: $("#file-input"),
    langAsk: $("#lang-ask"), langAskName: $("#lang-ask-name"), langAskYes: $("#lang-ask-yes"),
    langAskOther: $("#lang-ask-other"), langAskClose: $("#lang-ask-close"),
    split: $("#split"), editorPane: $("#editor-pane"), gutterX: $("#gutter-x"), gutterY: $("#gutter-y"),
    app: $("#app"), frame: $("#web-frame"), pyApp: $("#py-app"), canvas: $("#canvas"),
    tkHost: $("#tk-host"), turtleHost: $("#turtle-host"), plots: $("#plots"), placeholder: $("#placeholder"),
    consoleWrap: $("#console-wrap"), console: $("#console"), consoleToggle: $("#console-toggle"),
    consoleClear: $("#console-clear"), badge: $("#console-badge"), help: $("#help"), toast: $("#toast"),
};

// ---------------------------------------------------------------------------
// Speichern im Browser
// ---------------------------------------------------------------------------

const store = {
    load() {
        try { return JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch { return {}; }
    },
    save(patch) {
        try { localStorage.setItem(STORE_KEY, JSON.stringify({ ...store.load(), ...patch })); } catch { /* privat */ }
    },
};

let toastTimer;
function toast(text) {
    el.toast.textContent = text;
    el.toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.toast.classList.remove("show"), 2200);
}

function setStatus(text, kind = "") {
    el.status.textContent = text || "";
    el.status.className = "status " + kind;
    el.status.title = text || "";
}

// ---------------------------------------------------------------------------
// Konsole
// ---------------------------------------------------------------------------

const MAX_CONSOLE = 300_000;
let errorCount = 0;
let inputRow = null;

const konsole = {
    clear() {
        el.console.replaceChildren();
        errorCount = 0;
        inputRow = null;
        el.badge.hidden = true;
    },
    _append(node) {
        const nearBottom = el.console.scrollHeight - el.console.scrollTop - el.console.clientHeight < 60;
        if (inputRow && inputRow.isConnected) el.console.insertBefore(node, inputRow);
        else el.console.append(node);
        if (el.console.textContent.length > MAX_CONSOLE) {
            while (el.console.textContent.length > MAX_CONSOLE * 0.8 && el.console.firstChild !== inputRow) el.console.firstChild.remove();
        }
        if (nearBottom) el.console.scrollTop = el.console.scrollHeight;
    },
    /** Fortlaufender Text (z. B. print ohne Zeilenumbruch). */
    write(text, kind = "out") {
        if (!text) return;
        const last = inputRow && inputRow.isConnected ? inputRow.previousSibling : el.console.lastChild;
        if (last && last.nodeType === 1 && last.dataset.kind === kind && !last.dataset.block) {
            last.textContent += text;
            const nearBottom = el.console.scrollHeight - el.console.scrollTop - el.console.clientHeight < 60;
            if (nearBottom) el.console.scrollTop = el.console.scrollHeight;
        } else {
            const span = document.createElement("span");
            span.className = kind;
            span.dataset.kind = kind;
            span.textContent = text;
            this._append(span);
        }
        if (kind === "err") this.countError();
    },
    /** Eine abgeschlossene Meldung als eigener Block. */
    line(text, kind = "out") {
        const div = document.createElement("div");
        div.className = kind + (kind === "err" ? " line-error" : kind === "warn" ? " line-warn" : "");
        div.dataset.kind = kind;
        div.dataset.block = "1";
        div.textContent = text;
        this._append(div);
        if (kind === "err") this.countError();
    },
    countError() {
        errorCount++;
        el.badge.textContent = String(errorCount);
        el.badge.hidden = false;
        if (el.consoleWrap.classList.contains("collapsed")) setConsole("open");
    },
    requestInput(prompt, done) {
        this.cancelInput();
        if (prompt) this.write(prompt, "out");
        const row = document.createElement("div");
        row.className = "input-row";
        const input = document.createElement("input");
        input.type = "text";
        input.autocomplete = "off";
        input.spellcheck = false;
        input.setAttribute("aria-label", "Eingabe für input()");
        input.placeholder = "Eingabe + Enter";
        row.append(input);
        el.console.append(row);
        inputRow = row;
        setConsole("open");
        el.console.scrollTop = el.console.scrollHeight;
        setStatus("Wartet auf Eingabe in der Konsole …", "running");
        setTimeout(() => input.focus(), 0);
        input.addEventListener("keydown", (e) => {
            if (e.key === "Enter") {
                e.preventDefault();
                const value = input.value;
                row.remove();
                inputRow = null;
                this.write(value + "\n", "input");
                setStatus("Läuft …", "running");
                done(value);
            } else if (e.key === "d" && e.ctrlKey) {
                e.preventDefault();
                row.remove();
                inputRow = null;
                done(null);
            }
        });
    },
    cancelInput() {
        if (inputRow) inputRow.remove();
        inputRow = null;
    },
};

function setConsole(state) {
    const wrap = el.consoleWrap;
    if (state === "toggle") state = wrap.classList.contains("collapsed") ? "open" : "collapsed";
    wrap.classList.toggle("collapsed", state === "collapsed");
}

// ---------------------------------------------------------------------------
// Ausgabebereich
// ---------------------------------------------------------------------------

let appMode = "none";

function showApp(kind) {
    el.placeholder.hidden = true;
    el.gutterY.hidden = false;
    el.consoleWrap.classList.remove("full");
    el.app.hidden = false;
    if (kind === "web") {
        el.frame.hidden = false;
        el.pyApp.hidden = true;
    } else if (kind === "console") {
        el.app.hidden = true;
        el.gutterY.hidden = true;
        el.consoleWrap.classList.add("full");
        setConsole("open");
    } else {
        el.frame.hidden = true;
        el.pyApp.hidden = false;
        if (kind === "canvas") {
            el.canvas.hidden = false;
            setTimeout(() => el.canvas.focus({ preventScroll: true }), 50);
        } else if (kind === "tk" || kind === "turtle") {
            focusApp();
        }
    }
    appMode = kind;
}

/** Tastatur-Fokus vom Editor in die App holen (sonst kommen Pfeiltasten nicht an). */
function focusApp() {
    setTimeout(() => {
        const active = document.activeElement;
        if (!active || active === document.body || el.editorPane.contains(active)) el.pyApp.focus({ preventScroll: true });
    }, 30);
}

function resetPythonApp() {
    el.plots.replaceChildren();
    el.canvas.hidden = true;
    el.turtleHost.replaceChildren();
}

const ui = {
    status: setStatus,
    write: (text, kind) => konsole.write(text, kind),
    requestInput: (prompt, done) => konsole.requestInput(prompt, done),
    cancelInput: () => konsole.cancelInput(),
    showApp(kind) {
        const pyKinds = ["tk", "turtle", "canvas", "plot"];
        if (pyKinds.includes(kind) && pyKinds.includes(appMode)) {
            el.pyApp.hidden = false;
            if (kind === "canvas") el.canvas.hidden = false;
            if (kind === "tk" || kind === "turtle") focusApp();
        } else if (kind !== appMode) {
            showApp(kind);
        }
    },
    showImage(url) {
        showApp("plot");
        const img = document.createElement("img");
        img.src = url;
        img.alt = "Diagramm";
        el.plots.append(img);
    },
};

const python = new PythonRunner(ui);

// ---------------------------------------------------------------------------
// Editor
// ---------------------------------------------------------------------------

const MODES = {
    python: "python",
    html: "htmlmixed",
    css: "css",
    js: "javascript",
    jsx: "jsx",
    ts: { name: "javascript", typescript: true },
    tsx: { name: "jsx", base: { name: "javascript", typescript: true } },
};

const cm = window.CodeMirror($("#editor"), {
    value: "",
    lineNumbers: true,
    indentUnit: 4,
    tabSize: 4,
    indentWithTabs: false,
    matchBrackets: true,
    autoCloseBrackets: true,
    styleActiveLine: true,
    lineWrapping: false,
    autofocus: true,
    extraKeys: {
        "Ctrl-Enter": () => run(),
        "Cmd-Enter": () => run(),
        "Ctrl-S": () => download(),
        "Cmd-S": () => download(),
        "Ctrl-/": "toggleComment",
        "Cmd-/": "toggleComment",
        Tab: (c) => (c.somethingSelected() ? c.indentSelection("add") : c.replaceSelection(" ".repeat(c.getOption("indentUnit")), "end")),
        "Shift-Tab": (c) => c.indentSelection("subtract"),
        Esc: () => stop(),
        "Ctrl-Space": (c) => { if (completionLang()) c.showHint({ completeSingle: false }); else askLanguage(true); },
    },
});

// ---------------------------------------------------------------------------
// Sprache bestätigen -> Autovervollständigung
// ---------------------------------------------------------------------------

/** Vorschläge gibt es, sobald die Sprache bestätigt bzw. fest gewählt ist. */
const completionLang = () => (el.lang.value === "auto" ? null : el.lang.value);
setupCompletion(cm, completionLang);

const dismissed = new Set();
let askTimer;
let asking = null;

function askLanguage(force = false) {
    clearTimeout(askTimer);
    askTimer = setTimeout(() => {
        const code = cm.getValue();
        const lang = detected;
        if (el.lang.value !== "auto" || code.trim().length < 20 || (!force && dismissed.has(lang))) {
            hideAsk();
            return;
        }
        asking = lang;
        el.langAskName.textContent = LANGS[lang].label;
        el.langAsk.hidden = false;
    }, force ? 0 : 700);
}

function hideAsk() {
    el.langAsk.hidden = true;
    asking = null;
}

el.langAskYes.addEventListener("click", () => {
    if (!asking) return;
    el.lang.value = asking;
    store.save({ lang: asking });
    hideAsk();
    updateDetection();
    toast(`Autovervollständigung für ${LANGS[el.lang.value].label} an – Tab übernimmt Vorschläge`);
    cm.focus();
});
el.langAskOther.addEventListener("click", () => {
    hideAsk();
    el.lang.focus();
    try { el.lang.showPicker(); } catch { /* ältere Browser */ }
});
el.langAskClose.addEventListener("click", () => {
    if (asking) dismissed.add(asking);
    hideAsk();
    cm.focus();
});

let fenceHint = null;
let detected = "python";

cm.on("beforeChange", (_, change) => {
    if (change.origin !== "paste") return;
    const text = change.text.join("\n");
    if (!text.includes("```")) return;
    const { code, lang } = stripFences(text);
    change.update(change.from, change.to, code.replace(/\n$/, "").split("\n"));
    if (lang) fenceHint = lang;
    toast("Code-Fences entfernt");
});

let saveTimer;
cm.on("change", () => {
    if (!cm.getValue().trim()) fenceHint = null;
    updateDetection();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => store.save({ code: cm.getValue() }), 400);
});

function currentLang() {
    return el.lang.value === "auto" ? detected : el.lang.value;
}

function updateDetection() {
    const code = cm.getValue();
    detected = fenceHint || detectLanguage(code) || "python";
    if (el.lang.value === "auto" && code.trim()) {
        el.detected.hidden = false;
        el.detected.textContent = "Erkannt: " + LANGS[detected].label;
        el.detected.title = "";
    } else if (el.lang.value !== "auto") {
        el.detected.hidden = false;
        el.detected.textContent = "⇥ Vorschläge an";
        el.detected.title = "Autovervollständigung aktiv – Tab übernimmt einen Vorschlag";
    } else {
        el.detected.hidden = true;
    }
    if (el.lang.value === "auto") askLanguage();
    else hideAsk();
    applyMode();
}

function applyMode() {
    const lang = currentLang();
    const mode = MODES[lang];
    if (JSON.stringify(cm.getOption("mode")) !== JSON.stringify(mode)) cm.setOption("mode", mode);
    const unit = lang === "python" ? 4 : 2;
    cm.setOption("indentUnit", unit);
    cm.setOption("tabSize", unit);
}

function setCode(code, lang = null) {
    fenceHint = null;
    if (lang) {
        el.lang.value = "auto";
        fenceHint = lang;
    }
    cm.setValue(code);
    cm.clearHistory();
    cm.focus();
    updateDetection();
    store.save({ code, lang: el.lang.value });
}

el.lang.addEventListener("change", () => {
    store.save({ lang: el.lang.value });
    updateDetection();
});

// ---------------------------------------------------------------------------
// Ausführen
// ---------------------------------------------------------------------------

let webRun = 0;
let running = false;

function setRunning(on) {
    running = on;
    el.stop.hidden = !on;
    el.run.textContent = on ? "↻ Neu starten" : "▶ Ausführen";
}

async function run() {
    const code = cm.getValue();
    const lang = currentLang();
    if (!code.trim()) {
        toast("Erst Code einfügen");
        return;
    }
    konsole.clear();
    if (lang === "python") await runPython(code);
    else await runWeb(lang, code);
}

let runToken = 0;

async function runPython(code) {
    const token = ++runToken;
    blankFrame();
    resetPythonApp();
    showApp("console");
    setRunning(true);
    const started = performance.now();
    try {
        const res = await python.run(code);
        if (token !== runToken) return; // inzwischen wurde neu gestartet
        const secs = ((performance.now() - started) / 1000).toFixed(1);
        if (res?.stopped) {
            konsole.line("■ Gestoppt", "sys");
            setStatus("Gestoppt");
        } else if (res?.ok) {
            const windows = el.tkHost.childElementCount + el.turtleHost.childElementCount;
            if (!el.console.textContent.trim() && appMode === "console") konsole.line("(Keine Ausgabe)", "sys");
            setStatus(windows && !python.canPause() ? "✓ App läuft" : `✓ Fertig in ${secs} s`, "ok");
        } else {
            setStatus("✗ Fehler – siehe Konsole", "err");
        }
    } catch (e) {
        if (token !== runToken) return;
        konsole.line(String(e.message || e), "err");
        setStatus("✗ " + String(e.message || e).slice(0, 80), "err");
    } finally {
        if (token === runToken) setRunning(false);
    }
}

function blankFrame() {
    webRun++;
    el.frame.srcdoc = "";
}

async function runWeb(lang, code) {
    ++runToken;
    setRunning(false);
    if (python.busy || el.tkHost.childElementCount) await python.stop();
    resetPythonApp();
    const id = `run-${++webRun}-${Math.random().toString(36).slice(2)}`;
    currentWebRun = id;
    setStatus("Baue Vorschau …", "busy");
    try {
        const { html, notes, consoleOnly, lineOffset } = await buildDocument(lang, code, id, (s) => setStatus(s, "busy"));
        if (currentWebRun !== id) return;
        webLineOffset = lineOffset || 0;
        for (const note of notes) konsole.line("⚠ " + note, "warn");
        showApp(consoleOnly ? "console" : "web");
        if (consoleOnly) el.frame.hidden = true;
        else setConsole(notes.length ? "open" : "collapsed");
        el.frame.srcdoc = html;
        if (!consoleOnly) el.frame.addEventListener("load", () => {
            const active = document.activeElement;
            if (currentWebRun === id && (!active || active === document.body || el.editorPane.contains(active))) el.frame.focus();
        }, { once: true });
        setStatus(`✓ ${LANGS[lang].label} läuft`, "ok");
        if (consoleOnly) {
            setTimeout(() => {
                if (currentWebRun === id && !el.console.textContent.trim()) konsole.line("(Keine Ausgabe)", "sys");
            }, 1500);
        }
    } catch (e) {
        showApp("console");
        konsole.line(String(e.message || e), "err");
        setStatus("✗ Fehler – siehe Konsole", "err");
    }
}

let currentWebRun = null;
let webLineOffset = 0;

/** "about:srcdoc:68:6" bzw. "blob:…:12:3" -> "Zeile 3:6" (bezogen auf den eigenen Code). */
function mapLines(text) {
    return String(text)
        .replace(/\(?about:srcdoc:(\d+):(\d+)\)?/g, (_, l, c) => `(Zeile ${Math.max(1, l - webLineOffset)}:${c})`)
        .replace(/\(?blob:[^\s)]+:(\d+):(\d+)\)?/g, (_, l, c) => `(Zeile ${l}:${c})`);
}
const LEVEL_KIND = { log: "out", debug: "out", info: "info", warn: "warn", error: "err" };
window.addEventListener("message", (e) => {
    const d = e.data;
    if (!d || typeof d !== "object" || !d.__px || d.__px !== currentWebRun) return;
    if (e.source !== el.frame.contentWindow) return;
    if (d.level === "ready") return;
    if (d.level === "clear") {
        konsole.clear();
        return;
    }
    konsole.line(d.level === "error" || d.level === "warn" ? mapLines(d.text) : d.text, LEVEL_KIND[d.level] || "out");
    if (!errorCount && el.consoleWrap.classList.contains("collapsed")) {
        el.badge.hidden = false;
        el.badge.classList.add("neutral");
        el.badge.textContent = String(el.console.childElementCount);
    }
});

async function stop() {
    if (python.busy || el.tkHost.childElementCount || el.turtleHost.childElementCount) {
        await python.stop();
        konsole.cancelInput();
        setStatus("Gestoppt");
    } else if (!el.frame.hidden) {
        blankFrame();
        currentWebRun = null;
        setStatus("Gestoppt");
    }
}

el.run.addEventListener("click", run);
el.stop.addEventListener("click", stop);

// ---------------------------------------------------------------------------
// Beispiele, Datei öffnen, Download, Teilen
// ---------------------------------------------------------------------------

(() => {
    const groups = {};
    for (const ex of EXAMPLES) (groups[ex.group] ??= []).push(ex);
    for (const [name, list] of Object.entries(groups)) {
        const og = document.createElement("optgroup");
        og.label = name;
        for (const ex of list) {
            const o = document.createElement("option");
            o.value = ex.id;
            o.textContent = ex.title;
            og.append(o);
        }
        el.examples.append(og);
    }
})();

el.examples.addEventListener("change", async () => {
    const ex = EXAMPLES.find((x) => x.id === el.examples.value);
    el.examples.value = "";
    if (!ex) return;
    if (cm.getValue().trim() && cm.getValue() !== store.load().lastExample && !confirm("Aktuellen Code durch das Beispiel ersetzen?")) return;
    setStatus(`Lade „${ex.title}“ …`, "busy");
    try {
        const code = await loadExample(ex);
        el.lang.value = "auto";
        setCode(code, ex.lang);
        store.save({ lastExample: code });
        run();
    } catch (e) {
        setStatus("✗ " + e.message, "err");
    }
});

function download() {
    const lang = currentLang();
    const blob = new Blob([cm.getValue()], { type: "text/plain" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = (lang === "python" ? "main" : lang === "html" ? "index" : lang === "css" ? "style" : lang === "jsx" || lang === "tsx" ? "App" : "main") + LANGS[lang].ext;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

async function loadFile(file) {
    if (!file) return;
    if (file.size > 2_000_000) {
        toast("Datei ist zu groß");
        return;
    }
    const text = await file.text();
    setCode(text, langFromExtension(file.name));
    toast(`${file.name} geladen`);
}

el.fileInput.addEventListener("change", () => loadFile(el.fileInput.files[0]));

el.editorPane.addEventListener("dragover", (e) => {
    if ([...e.dataTransfer.types].includes("Files")) {
        e.preventDefault();
        el.editorPane.classList.add("dragover");
    }
});
el.editorPane.addEventListener("dragleave", () => el.editorPane.classList.remove("dragover"));
el.editorPane.addEventListener("drop", (e) => {
    el.editorPane.classList.remove("dragover");
    if (e.dataTransfer.files.length) {
        e.preventDefault();
        loadFile(e.dataTransfer.files[0]);
    }
});

const b64url = {
    encode: (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""),
    decode: (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0)),
};

async function compress(text) {
    const stream = new Blob([text]).stream().pipeThrough(new CompressionStream("deflate-raw"));
    const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
    let out = "";
    for (let i = 0; i < bytes.length; i += 0x8000) out += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return btoa(out).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function decompress(data) {
    const stream = new Blob([b64url.decode(data)]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
    return new Response(stream).text();
}

async function share() {
    const params = new URLSearchParams({ c: await compress(cm.getValue()) });
    if (el.lang.value !== "auto") params.set("l", el.lang.value);
    const url = `${location.origin}${location.pathname}#${params}`;
    history.replaceState(null, "", url);
    try {
        await navigator.clipboard.writeText(url);
        toast(url.length > 8000 ? "Link kopiert (sehr lang – evtl. zu lang für manche Apps)" : "Link kopiert");
    } catch {
        prompt("Link zum Teilen:", url);
    }
}

async function loadFromHash() {
    if (!location.hash.startsWith("#")) return false;
    const params = new URLSearchParams(location.hash.slice(1));
    const data = params.get("c");
    if (!data) return false;
    try {
        const code = await decompress(data);
        const lang = params.get("l");
        if (lang && LANGS[lang]) el.lang.value = lang;
        setCode(code);
        toast("Geteilten Code geladen");
        return true;
    } catch {
        toast("Der Link ist beschädigt");
        return false;
    }
}

// ---------------------------------------------------------------------------
// Menü, Hilfe, Layout
// ---------------------------------------------------------------------------

el.menuBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    el.menu.hidden = !el.menu.hidden;
});
document.addEventListener("click", (e) => {
    if (!el.menu.hidden && !el.menu.contains(e.target)) el.menu.hidden = true;
});
el.menu.addEventListener("click", async (e) => {
    const action = e.target.closest("button")?.dataset.action;
    el.menu.hidden = true;
    if (action === "share") share();
    else if (action === "download") download();
    else if (action === "open") el.fileInput.click();
    else if (action === "format") {
        const { code, lang } = stripFences(cm.getValue());
        setCode(code, lang);
    } else if (action === "restart") {
        setStatus("Starte Python neu …", "busy");
        try {
            await python.restart();
            setStatus("Python neu gestartet", "ok");
        } catch (err) {
            setStatus("✗ " + err.message, "err");
        }
    } else if (action === "layout") {
        el.split.classList.toggle("vertical");
        store.save({ vertical: el.split.classList.contains("vertical") });
        cm.refresh();
    } else if (action === "help") el.help.showModal();
});

el.consoleToggle.addEventListener("click", () => setConsole("toggle"));
el.consoleClear.addEventListener("click", () => konsole.clear());

function dragGutter(gutter, onMove) {
    gutter.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        gutter.setPointerCapture(e.pointerId);
        gutter.classList.add("dragging");
        el.frame.style.pointerEvents = "none";
        const move = (ev) => onMove(ev);
        const up = () => {
            gutter.classList.remove("dragging");
            el.frame.style.pointerEvents = "";
            gutter.removeEventListener("pointermove", move);
            gutter.removeEventListener("pointerup", up);
            cm.refresh();
        };
        gutter.addEventListener("pointermove", move);
        gutter.addEventListener("pointerup", up);
    });
}

dragGutter(el.gutterX, (e) => {
    const r = el.split.getBoundingClientRect();
    const vertical = el.split.classList.contains("vertical") || matchMedia("(max-width: 760px)").matches;
    const pct = vertical ? (e.clientY - r.top) / r.height : (e.clientX - r.left) / r.width;
    const v = Math.min(85, Math.max(15, pct * 100));
    el.split.style.setProperty("--left", v + "%");
    store.save({ left: v });
});

dragGutter(el.gutterY, (e) => {
    const r = el.consoleWrap.parentElement.getBoundingClientRect();
    const v = Math.min(85, Math.max(8, ((r.bottom - e.clientY) / r.height) * 100));
    el.consoleWrap.classList.remove("collapsed");
    document.documentElement.style.setProperty("--console-h", v + "%");
    store.save({ consoleH: v });
});

// ---------------------------------------------------------------------------
// Tastenkürzel außerhalb des Editors
// ---------------------------------------------------------------------------

document.addEventListener("keydown", (e) => {
    const mod = e.ctrlKey || e.metaKey;
    if (mod && e.key === "Enter") {
        e.preventDefault();
        run();
    } else if (mod && e.key.toLowerCase() === "l" && !e.shiftKey) {
        e.preventDefault();
        konsole.clear();
    } else if (e.key === "Escape" && (python.busy || !el.frame.hidden) && !el.help.open) {
        if (document.activeElement?.closest?.(".tk-window, .turtle-wrap, #canvas")) return;
        stop();
    }
});

// ---------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------

let autoRun = false;

(async () => {
    const saved = store.load();
    if (saved.left) el.split.style.setProperty("--left", saved.left + "%");
    if (saved.consoleH) document.documentElement.style.setProperty("--console-h", saved.consoleH + "%");
    if (saved.vertical) el.split.classList.add("vertical");
    if (saved.lang && (saved.lang === "auto" || LANGS[saved.lang])) el.lang.value = saved.lang;

    if (!(await loadFromHash())) {
        if (saved.code && saved.code.trim()) {
            cm.setValue(saved.code);
            cm.clearHistory();
        } else {
            // Erster Besuch: das Rennspiel zeigen und gleich starten
            try {
                const first = await loadExample(EXAMPLES[0]);
                cm.setValue(first);
                store.save({ lastExample: first });
                autoRun = true;
            } catch { /* offline: leerer Editor */ }
        }
    }
    updateDetection();
    cm.focus();
    cm.setCursor(0, 0);
    setStatus("Bereit");
    if (autoRun) run();
    // Python schon mal im Hintergrund laden, damit der erste Lauf schneller ist
    if (currentLang() === "python") {
        const idle = window.requestIdleCallback || ((f) => setTimeout(f, 800));
        idle(() => python.load().then(() => { if (el.status.textContent === "Bereit") setStatus("Python bereit"); }).catch(() => {}));
    }
})();

// ---------------------------------------------------------------------------
// KI-Assistent (Ollama)
// ---------------------------------------------------------------------------

const assistant = setupAssistant({
    cm,
    getLang: currentLang,
    setCode,
    run,
    toast,
    getErrors: () => [...el.console.querySelectorAll(".err, .line-error, .warn")].map((n) => n.textContent.trim()).filter(Boolean).join("\n"),
});
document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "i") {
        e.preventDefault();
        document.getElementById("ai-toggle").click();
    }
});

// Für Tests
window.__playground = { cm, run, stop, python, konsole, setCode, assistant };
