// KI-Assistent im Playground: Chat + Inline-Vorschläge über ein lokales Ollama.
// Ollama erlaubt Anfragen von localhost/127.0.0.1 standardmäßig (CORS), daher braucht es keinen Server.

const STORE_KEY = "playground.ai";
const DEFAULT_URL = "http://127.0.0.1:11434";

const settings = (() => {
    let data = {};
    try { data = JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch { /* privat */ }
    return {
        get url() { return (data.url || DEFAULT_URL).replace(/\/+$/, ""); },
        get model() { return data.model || ""; },
        get inline() { return !!data.inline; },
        set(patch) {
            data = { ...data, ...patch };
            try { localStorage.setItem(STORE_KEY, JSON.stringify(data)); } catch { /* egal */ }
        },
    };
})();

const LANG_NAMES = { python: "Python", html: "HTML", css: "CSS", js: "JavaScript", jsx: "React (JSX)", ts: "TypeScript", tsx: "React (TSX)" };
const FENCE = { python: "python", html: "html", css: "css", js: "javascript", jsx: "jsx", ts: "typescript", tsx: "tsx" };

function systemPrompt(lang, code, errors) {
    const parts = [
        "Du bist ein hilfsbereiter Programmier-Assistent in einem Code-Playground, der Code direkt im Browser ausführt.",
        "Der Playground kann: Python 3 (Pyodide; numpy, pandas, matplotlib, scikit-learn usw. werden beim Import automatisch geladen; " +
        "tkinter, turtle und pygame funktionieren; input() geht), HTML, CSS, JavaScript, React (JSX/TSX) und TypeScript " +
        "(npm-Pakete per import werden automatisch geladen, React-Komponenten mit export default werden automatisch angezeigt, Tailwind-Klassen gehen).",
        "Regeln:",
        "- Antworte auf Deutsch, kurz und freundlich.",
        "- Wenn du Code schreibst oder änderst, gib das KOMPLETTE lauffähige Programm in GENAU EINEM Codeblock mit Sprachangabe zurück (z. B. ```python).",
        "- Keine Platzhalter wie '...' oder 'Rest bleibt gleich'. Keine Dateien, die nicht existieren; alles in eine Datei.",
        "- Erkläre vor dem Codeblock in 1–3 Sätzen, was du gemacht hast.",
    ];
    if (code.trim()) {
        parts.push(`\nAktueller Code im Editor (Sprache: ${LANG_NAMES[lang] || lang}):\n\`\`\`${FENCE[lang] || ""}\n${code.slice(0, 14000)}\n\`\`\``);
    } else {
        parts.push("\nDer Editor ist gerade leer.");
    }
    if (errors) parts.push(`\nLetzte Fehlermeldungen in der Konsole:\n${errors.slice(0, 3000)}`);
    return parts.join("\n");
}

// ---------------------------------------------------------------------------
// Ollama
// ---------------------------------------------------------------------------

async function listModels() {
    const res = await fetch(`${settings.url}/api/tags`, { signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw new Error(`Ollama antwortet mit HTTP ${res.status}`);
    const data = await res.json();
    return (data.models || [])
        .map((m) => ({
            name: m.name || m.model,
            size: m.details?.parameter_size || (m.size ? (m.size / 1e9).toFixed(1) + " GB" : ""),
        }))
        .filter((m) => m.name)
        .sort((a, b) => a.name.localeCompare(b.name));
}

async function* streamChat(model, messages, signal) {
    const res = await fetch(`${settings.url}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model, messages, stream: true, options: { temperature: 0.3, num_ctx: 16384 } }),
        signal,
    });
    if (!res.ok) {
        const text = await res.text().catch(() => "");
        let msg = text;
        try { msg = JSON.parse(text).error || text; } catch { /* Text */ }
        throw new Error(msg || `HTTP ${res.status}`);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let nl;
        while ((nl = buffer.indexOf("\n")) >= 0) {
            const line = buffer.slice(0, nl).trim();
            buffer = buffer.slice(nl + 1);
            if (!line) continue;
            const data = JSON.parse(line);
            if (data.error) throw new Error(data.error);
            if (data.message?.content) yield data.message.content;
            if (data.done) return;
        }
    }
}

function explainError(e) {
    const msg = String(e.message || e);
    if (e.name === "AbortError") return null;
    if (/Failed to fetch|NetworkError|Load failed|TimeoutError|timed out/i.test(msg) || e.name === "TimeoutError") {
        return `Ollama ist unter ${settings.url} nicht erreichbar.\n\n` +
            "• Läuft Ollama? Starten mit: ollama serve\n" +
            "• Modell geladen? z. B.: ollama pull qwen2.5-coder\n" +
            (location.hostname !== "localhost" && location.hostname !== "127.0.0.1"
                ? `• Der Playground läuft auf ${location.origin} – dann Ollama mit OLLAMA_ORIGINS="${location.origin}" starten.`
                : "");
    }
    if (/not found/i.test(msg)) return `Das Modell gibt es in Ollama nicht: ${msg}\nLaden mit: ollama pull <modellname>`;
    return msg;
}

// ---------------------------------------------------------------------------
// Antwort darstellen: Text + Codeblöcke mit Knöpfen
// ---------------------------------------------------------------------------

const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function inlineMarkdown(text) {
    return esc(text)
        .replace(/`([^`\n]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>")
        .replace(/^#{1,4}\s+(.+)$/gm, "<b>$1</b>")
        .replace(/^\s*[-*]\s+/gm, "• ");
}

/** Zerlegt eine (auch unfertige) Antwort in Text- und Code-Teile. */
function splitReply(text) {
    const parts = [];
    const re = /```([\w+#.-]*)[^\n]*\n([\s\S]*?)(```|$)/g;
    let last = 0, m;
    while ((m = re.exec(text))) {
        if (m.index > last) parts.push({ type: "text", text: text.slice(last, m.index) });
        parts.push({ type: "code", lang: m[1].toLowerCase(), code: m[2], complete: m[3] === "```" });
        last = re.lastIndex;
        if (!m[3]) break;
    }
    if (last < text.length) parts.push({ type: "text", text: text.slice(last) });
    return parts;
}

// ---------------------------------------------------------------------------
// Setup
// ---------------------------------------------------------------------------

/**
 * @param {object} api – Verbindung zum Playground
 *   cm, getLang(), setCode(code, lang), run(), getErrors(), toast(text)
 */
export function setupAssistant(api) {
    const $ = (s) => document.querySelector(s);
    const el = {
        model: $("#ai-model"), pick: $("#ai-pick"), menu: $("#ai-menu"), dot: $("#ai-dot"), toggle: $("#ai-toggle"),
        panel: $("#ai-panel"), close: $("#ai-close"), messages: $("#ai-messages"), form: $("#ai-form"),
        input: $("#ai-input"), send: $("#ai-send"), stop: $("#ai-stop"), clear: $("#ai-clear"),
        url: $("#ai-url"), inline: $("#ai-inline"), settingsBtn: $("#ai-settings-btn"), settings: $("#ai-settings"),
        quick: $("#ai-quick"),
    };
    const history = [];
    let controller = null;

    // ---------- Modell-Slot ----------
    el.model.value = settings.model;
    el.url.value = settings.url;
    el.inline.checked = settings.inline;

    let models = [];
    let modelError = "";

    async function refreshModels() {
        el.dot.className = "ai-dot checking";
        el.dot.title = "Verbinde mit Ollama …";
        try {
            models = await listModels();
            modelError = "";
            if (!el.model.value && models.length) {
                el.model.value = (models.find((m) => /coder/i.test(m.name)) || models[0]).name;
                settings.set({ model: el.model.value });
            }
            el.dot.className = "ai-dot ok";
            el.dot.title = `Ollama verbunden – ${models.length} Modell${models.length === 1 ? "" : "e"} installiert`;
        } catch (e) {
            models = [];
            modelError = `Ollama ist unter ${settings.url} nicht erreichbar.\nStarten mit: ollama serve`;
            el.dot.className = "ai-dot off";
            el.dot.title = modelError;
        }
        if (!el.menu.hidden) renderMenu(menuFilter);
        return models.length > 0;
    }

    // Eigenes Dropdown: zeigt beim Öffnen IMMER alle Modelle (ein <datalist> würde nach dem Feldinhalt filtern)
    let menuFilter = "";
    function renderMenu(filter = "") {
        menuFilter = filter;
        const f = filter.trim().toLowerCase();
        const list = f ? models.filter((m) => m.name.toLowerCase().includes(f)) : models;
        const items = [];
        if (modelError) {
            items.push(Object.assign(document.createElement("div"), { className: "note", textContent: modelError }));
        } else if (!models.length) {
            items.push(Object.assign(document.createElement("div"), { className: "note", textContent: "Keine Modelle installiert.\nLaden z. B. mit: ollama pull qwen2.5-coder" }));
        } else if (!list.length) {
            items.push(Object.assign(document.createElement("div"), { className: "note", textContent: `Kein installiertes Modell passt zu „${filter}“ – Enter übernimmt den Namen trotzdem.` }));
        }
        for (const m of list) {
            const b = document.createElement("button");
            b.type = "button";
            b.setAttribute("role", "option");
            b.innerHTML = `<span class="check">${m.name === el.model.value ? "✓" : ""}</span><span class="name"></span><span class="meta"></span>`;
            b.querySelector(".name").textContent = m.name;
            b.querySelector(".meta").textContent = m.size;
            b.addEventListener("click", () => chooseModel(m.name));
            items.push(b);
        }
        items.push(Object.assign(document.createElement("div"), { className: "sep" }));
        const reload = document.createElement("button");
        reload.type = "button";
        reload.innerHTML = '<span class="check">↻</span>Liste neu laden';
        reload.addEventListener("click", (e) => { e.stopPropagation(); refreshModels(); });
        items.push(reload);
        el.menu.replaceChildren(...items);
    }

    function openMenu(filter = "") {
        renderMenu(filter);
        el.menu.hidden = false;
        el.model.setAttribute("aria-expanded", "true");
        refreshModels();
    }

    function closeMenu() {
        el.menu.hidden = true;
        el.model.setAttribute("aria-expanded", "false");
    }

    function chooseModel(name) {
        el.model.value = name;
        settings.set({ model: name });
        closeMenu();
        api.toast(`Modell: ${name}`);
    }

    el.pick.addEventListener("click", (e) => {
        e.stopPropagation();
        if (el.menu.hidden) openMenu();
        else closeMenu();
    });
    el.model.addEventListener("focus", () => { el.model.select(); openMenu(); });
    el.model.addEventListener("input", () => { renderMenu(el.model.value); el.menu.hidden = false; });
    el.model.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            e.preventDefault();
            const first = el.menu.querySelector("button[role=option]");
            const typed = el.model.value.trim();
            chooseModel(first && menuFilter.trim() && !models.some((m) => m.name === typed) ? first.querySelector(".name").textContent : typed);
            el.model.blur();
        } else if (e.key === "Escape") {
            el.model.value = settings.model;
            closeMenu();
            el.model.blur();
        }
    });
    el.model.addEventListener("change", () => settings.set({ model: el.model.value.trim() }));
    document.addEventListener("mousedown", (e) => {
        if (!el.menu.hidden && !e.target.closest(".ai-slot")) {
            if (!el.model.value.trim()) el.model.value = settings.model;
            closeMenu();
        }
    });
    el.url.addEventListener("change", () => { settings.set({ url: el.url.value.trim() || DEFAULT_URL }); refreshModels(); });
    el.inline.addEventListener("change", () => {
        settings.set({ inline: el.inline.checked });
        api.toast(el.inline.checked ? "Inline-Vorschläge an – Tab übernimmt" : "Inline-Vorschläge aus");
        clearGhost();
    });
    el.settingsBtn.addEventListener("click", () => { el.settings.hidden = !el.settings.hidden; });
    refreshModels();

    // ---------- Panel ----------
    function setOpen(open) {
        el.panel.hidden = !open;
        el.toggle.classList.toggle("active", open);
        if (open) {
            setTimeout(() => el.input.focus(), 30);
            if (!history.length && !el.messages.children.length) greet();
        }
    }
    el.toggle.addEventListener("click", () => setOpen(el.panel.hidden));
    el.close.addEventListener("click", () => setOpen(false));
    el.clear.addEventListener("click", () => { history.length = 0; el.messages.replaceChildren(); greet(); });

    function greet() {
        addBubble("bot", "Hi! Ich sehe deinen Code im Editor. Sag mir, was ich bauen oder ändern soll – z. B. „Mach ein Snake-Spiel mit pygame“ oder „Füge einen Dark Mode hinzu“.");
    }

    function addBubble(role, text) {
        const b = document.createElement("div");
        b.className = `ai-msg ${role}`;
        if (role === "user") b.textContent = text;
        else b.innerHTML = inlineMarkdown(text);
        el.messages.append(b);
        el.messages.scrollTop = el.messages.scrollHeight;
        return b;
    }

    function renderReply(bubble, text, final) {
        bubble.replaceChildren();
        for (const part of splitReply(text)) {
            if (part.type === "text") {
                if (!part.text.trim()) continue;
                const p = document.createElement("div");
                p.className = "ai-text";
                p.innerHTML = inlineMarkdown(part.text.trim());
                bubble.append(p);
                continue;
            }
            const box = document.createElement("div");
            box.className = "ai-code";
            const head = document.createElement("div");
            head.className = "ai-code-head";
            head.textContent = part.lang || "code";
            const pre = document.createElement("pre");
            pre.textContent = part.code;
            box.append(head, pre);
            if (final || part.complete) {
                const actions = document.createElement("div");
                actions.className = "ai-actions";
                const lang = { python: "python", py: "python", javascript: "js", js: "js", jsx: "jsx", typescript: "ts", ts: "ts", tsx: "tsx", html: "html", css: "css" }[part.lang] || null;
                const button = (label, title, fn, primary) => {
                    const b = document.createElement("button");
                    b.className = "btn sm" + (primary ? " primary" : "");
                    b.textContent = label;
                    b.title = title;
                    b.onclick = fn;
                    actions.append(b);
                };
                button("Übernehmen", "Ersetzt den Code im Editor", () => { api.setCode(part.code, lang); api.toast("Code übernommen"); }, false);
                button("Übernehmen & ▶", "Ersetzt den Code und führt ihn aus", () => { api.setCode(part.code, lang); api.run(); }, true);
                button("An Cursor", "Fügt den Code an der Cursorposition ein", () => { api.cm.replaceSelection(part.code); api.cm.focus(); });
                button("Kopieren", "In die Zwischenablage", async () => {
                    try { await navigator.clipboard.writeText(part.code); api.toast("Kopiert"); } catch { api.toast("Kopieren nicht möglich"); }
                });
                box.append(actions);
            }
            bubble.append(box);
        }
        el.messages.scrollTop = el.messages.scrollHeight;
    }

    async function ask(text, { withErrors = false } = {}) {
        text = text.trim();
        if (!text || controller) return;
        const model = el.model.value.trim();
        if (!model) {
            addBubble("bot error", "Bitte oben ein Modell eintragen (z. B. qwen2.5-coder) – die installierten Modelle siehst du in der Liste.");
            el.model.focus();
            return;
        }
        setOpen(true);
        addBubble("user", text);
        el.input.value = "";
        autoGrow();
        const bubble = addBubble("bot pending", "Denkt nach …");
        const messages = [
            { role: "system", content: systemPrompt(api.getLang(), api.cm.getValue(), withErrors ? api.getErrors() : "") },
            ...history.slice(-8),
            { role: "user", content: text },
        ];
        controller = new AbortController();
        el.send.hidden = true;
        el.stop.hidden = false;
        let reply = "";
        let lastRender = 0;
        try {
            for await (const chunk of streamChat(model, messages, controller.signal)) {
                reply += chunk;
                bubble.classList.remove("pending");
                if (performance.now() - lastRender > 60) {
                    renderReply(bubble, reply, false);
                    lastRender = performance.now();
                }
            }
            renderReply(bubble, reply || "(keine Antwort)", true);
            history.push({ role: "user", content: text }, { role: "assistant", content: reply });
        } catch (e) {
            const msg = explainError(e);
            if (msg === null) {
                renderReply(bubble, (reply || "") + "\n\n_(abgebrochen)_", true);
            } else {
                bubble.className = "ai-msg bot error";
                bubble.textContent = msg;
                refreshModels();
            }
        } finally {
            controller = null;
            el.send.hidden = false;
            el.stop.hidden = true;
        }
    }

    function autoGrow() {
        el.input.style.height = "auto";
        el.input.style.height = Math.min(el.input.scrollHeight, 160) + "px";
    }
    el.input.addEventListener("input", autoGrow);
    el.input.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
            e.preventDefault();
            ask(el.input.value);
        } else if (e.key === "Escape") {
            if (controller) controller.abort();
            else setOpen(false);
        }
    });
    el.form.addEventListener("submit", (e) => { e.preventDefault(); ask(el.input.value); });
    el.stop.addEventListener("click", () => controller?.abort());

    const QUICK = {
        explain: ["Erkläre mir kurz, was dieser Code macht.", false],
        fix: ["Behebe die Fehler im Code. Nutze die Fehlermeldungen aus der Konsole.", true],
        improve: ["Verbessere den Code: übersichtlicher, schöner und ohne Fehler. Gib das komplette Programm zurück.", false],
        comment: ["Füge hilfreiche deutsche Kommentare zum Code hinzu und gib das komplette Programm zurück.", false],
    };
    el.quick.addEventListener("click", (e) => {
        const key = e.target.closest("button")?.dataset.q;
        if (key) ask(QUICK[key][0], { withErrors: QUICK[key][1] });
    });

    // ---------- Inline-Vorschläge (grau, Tab übernimmt) ----------
    const cm = api.cm;
    let ghost = null, ghostTimer = null, ghostReq = null;

    function clearGhost() {
        clearTimeout(ghostTimer);
        ghostReq?.abort();
        ghostReq = null;
        if (ghost) {
            ghost.mark.clear();
            cm.removeKeyMap(ghost.keys);
            ghost = null;
        }
    }

    function showGhost(text) {
        clearGhost();
        const span = document.createElement("span");
        span.className = "ai-ghost";
        span.textContent = text;
        const cur = cm.getCursor();
        const mark = cm.setBookmark(cur, { widget: span, insertLeft: true });
        const keys = {
            Tab: () => {
                const g = ghost;
                clearGhost();
                cm.replaceRange(g.text, cur, cur, "+ai");
            },
            Esc: () => clearGhost(),
        };
        cm.addKeyMap(keys);
        ghost = { mark, keys, text };
    }

    async function requestGhost() {
        if (!settings.inline || cm.state.completionActive || cm.somethingSelected()) return;
        const model = el.model.value.trim();
        if (!model) return;
        const cur = cm.getCursor();
        const line = cm.getLine(cur.line);
        if (line.slice(cur.ch).trim()) return;                    // nur am Zeilenende
        const doc = cm.getValue();
        const index = cm.indexFromPos(cur);
        const prefix = doc.slice(Math.max(0, index - 4000), index);
        const suffix = doc.slice(index, index + 1500);
        if (prefix.trim().length < 8) return;
        ghostReq = new AbortController();
        const body = { model, prompt: prefix, suffix, stream: false, options: { temperature: 0.2, num_predict: 80, stop: ["\n\n\n"] } };
        try {
            let res = await fetch(`${settings.url}/api/generate`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: ghostReq.signal });
            if (!res.ok) {
                // Modell kann kein "Fill in the middle" – dann ohne Suffix
                delete body.suffix;
                res = await fetch(`${settings.url}/api/generate`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: ghostReq.signal });
            }
            if (!res.ok) return;
            const data = await res.json();
            let text = (data.response || "").replace(/^```\w*\n?/, "").replace(/```[\s\S]*$/, "");
            text = text.split("\n").slice(0, 4).join("\n").replace(/\s+$/, "");
            const now = cm.getCursor();
            if (text.trim() && now.line === cur.line && now.ch === cur.ch && cm.getValue() === doc) showGhost(text);
        } catch { /* abgebrochen oder Ollama aus */ } finally {
            ghostReq = null;
        }
    }

    cm.on("change", (_, change) => {
        if (change.origin === "+ai") return;
        clearGhost();
        if (!settings.inline) return;
        if (change.origin === "+input" || change.origin === "+delete") ghostTimer = setTimeout(requestGhost, 700);
    });
    cm.on("cursorActivity", () => {
        if (ghost) {
            const pos = ghost.mark.find();
            const cur = cm.getCursor();
            if (!pos || pos.line !== cur.line || pos.ch !== cur.ch) clearGhost();
        }
    });
    cm.on("blur", () => clearGhost());

    return { ask, open: () => setOpen(true) };
}
