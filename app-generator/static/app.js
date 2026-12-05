(() => {
    "use strict";

    const cfg = window.PROJEKTX;
    const $ = (sel) => document.querySelector(sel);
    const $$ = (sel) => [...document.querySelectorAll(sel)];

    const el = {
        modes: $("#modes"), chat: $("#chat"), libs: $("#libs"),
        design: $("#design"), style: $("#style"), styleSummary: $("#style-summary"), inspiration: $("#inspiration"),
        composer: $("#composer"), prompt: $("#prompt"), send: $("#send"), stop: $("#stop"),
        version: $("#version"), run: $("#run"), undo: $("#undo"), open: $("#open"), playground: $("#playground"),
        download: $("#download"), reset: $("#reset"), devices: $("#devices"),
        frame: $("#frame"), frameWrap: $("#frame-wrap"), empty: $("#empty"),
        editor: $("#editor"), codeStatus: $("#code-status"), save: $("#save"), copy: $("#copy"),
        stdin: $("#stdin"), output: $("#output"), toast: $("#toast"),
    };

    // ---------- Einstellungen im Browser merken ----------
    const pref = {
        get(key, fallback) {
            try { const v = localStorage.getItem("projektx." + key); return v === null ? fallback : JSON.parse(v); }
            catch { return fallback; }
        },
        set(key, value) {
            try { localStorage.setItem("projektx." + key, JSON.stringify(value)); } catch { /* egal */ }
        },
    };

    const state = {
        mode: cfg.plugins.some((p) => p.key === pref.get("mode")) ? pref.get("mode") : cfg.plugins[0].key,
        libs: new Set(pref.get("libs", ["photos", "icons"])),
        style: pref.get("style", ""),
        tab: {},            // zuletzt gewählter Tab pro Modus
        code: "",
        version: 0,
        history: [],
        busy: false,
        controller: null,
    };

    const plugin = () => cfg.plugins.find((p) => p.key === state.mode);
    const PLAYGROUND_LANG = { web: "html", python: "python" };

    // ---------- Helfer ----------
    async function api(path, body) {
        const res = await fetch(path, {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-ProjektX": "1" },
            body: JSON.stringify(body),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
        return data;
    }

    let toastTimer;
    function toast(text, isError = false) {
        el.toast.textContent = text;
        el.toast.classList.toggle("err", isError);
        el.toast.classList.add("show");
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => el.toast.classList.remove("show"), isError ? 4500 : 2200);
    }

    function node(tag, className, text) {
        const n = document.createElement(tag);
        if (className) n.className = className;
        if (text !== undefined) n.textContent = text;
        return n;
    }

    // ---------- Chat ----------
    function addMsg(kind, text, meta) {
        el.chat.querySelector(".chat-empty")?.remove();
        const msg = node("div", "msg " + kind, text);
        if (meta) msg.append(node("span", "meta", meta));
        el.chat.append(msg);
        el.chat.scrollTop = el.chat.scrollHeight;
        return msg;
    }

    function renderChat() {
        el.chat.replaceChildren();
        if (!state.history.length) {
            const empty = node("div", "chat-empty");
            empty.append(node("b", "", `${plugin().icon} ${plugin().label}-Modus`));
            empty.append(document.createTextNode(
                plugin().preview === "html"
                    ? "Beschreib eine Seite. Danach kannst du sie Schritt für Schritt ändern lassen."
                    : "Beschreib ein Programm. Es wird generiert, und du kannst es direkt ausführen."));
            el.chat.append(empty);
            return;
        }
        for (const entry of state.history) {
            if (entry.kind === "manual") addMsg("note", `✎ v${entry.version} manuell bearbeitet`);
            else addMsg("user", entry.prompt, `v${entry.version} · ${entry.time || ""}`);
        }
    }

    // ---------- Modus / Bibliotheken / Tabs ----------
    function renderModes() {
        el.modes.replaceChildren(...cfg.plugins.map((p) => {
            const b = node("button", "mode" + (p.key === state.mode ? " active" : ""), `${p.icon} ${p.label}`);
            b.type = "button";
            b.setAttribute("role", "tab");
            b.addEventListener("click", () => switchMode(p.key));
            return b;
        }));
    }

    function renderLibs() {
        el.libs.hidden = !plugin().supportsLibraries;
        el.libs.replaceChildren(node("span", "libs-label", "Bibliotheken erlauben"));
        for (const lib of cfg.libraries) {
            const chip = node("button", "chip" + (state.libs.has(lib.key) ? " on" : ""), lib.label);
            chip.type = "button";
            chip.addEventListener("click", () => {
                state.libs.has(lib.key) ? state.libs.delete(lib.key) : state.libs.add(lib.key);
                pref.set("libs", [...state.libs]);
                chip.classList.toggle("on");
            });
            el.libs.append(chip);
        }
    }

    function renderDesign() {
        el.design.hidden = !plugin().supportsLibraries;
        const auto = node("option", "", "✦ Automatisch – passend zum Thema");
        auto.value = "";
        el.style.replaceChildren(auto, ...cfg.styles.map((s) => {
            const o = node("option", "", s.label);
            o.value = s.key;
            return o;
        }));
        if (!cfg.styles.some((s) => s.key === state.style)) state.style = "";
        el.style.value = state.style;
        updateStyleSummary();
    }

    function updateStyleSummary() {
        const s = cfg.styles.find((x) => x.key === state.style);
        el.styleSummary.textContent = s ? s.summary : "Das Modell wählt selbst einen passenden Stil.";
    }

    el.style.addEventListener("change", () => {
        state.style = el.style.value;
        pref.set("style", state.style);
        updateStyleSummary();
    });

    function switchTab(name) {
        state.tab[state.mode] = name;
        $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
        $$(".panel").forEach((p) => p.classList.toggle("active", p.dataset.panel === name));
        el.devices.hidden = name !== "preview";
    }

    function applyModeLayout() {
        const p = plugin();
        const isWeb = p.preview === "html";
        $(".tab[data-tab=preview]").hidden = !isWeb;
        $(".tab[data-tab=output]").hidden = !p.runnable;
        el.run.hidden = !p.runnable;
        el.open.hidden = !isWeb;
        el.playground.hidden = !PLAYGROUND_LANG[p.key];
        el.prompt.placeholder = p.placeholder;
        el.editor.style.tabSize = isWeb ? 2 : 4;
        switchTab(state.tab[p.key] || (isWeb ? "preview" : "code"));
    }

    async function switchMode(key) {
        if (state.busy) return toast("Warte, bis die Generierung fertig ist.", true);
        if (isDirty() && !confirm("Ungespeicherte Änderungen im Editor verwerfen?")) return;
        state.mode = key;
        pref.set("mode", key);
        renderModes();
        renderLibs();
        renderDesign();
        applyModeLayout();
        el.output.replaceChildren(node("span", "muted", "Noch nicht ausgeführt."));
        await loadState();
    }

    // ---------- Zustand vom Server ----------
    function applyState(data) {
        state.code = data.code || "";
        state.version = data.version || 0;
        state.history = data.history || [];
        el.version.textContent = "v" + state.version;
        el.editor.value = state.code;
        updateDirty();
        renderPreview();
        renderChat();
        const has = state.version > 0;
        el.undo.disabled = el.download.disabled = el.reset.disabled = !has || state.busy;
        el.open.disabled = !has;
        el.playground.disabled = !has;
    }

    async function loadState() {
        try {
            const res = await fetch(`/api/state?mode=${encodeURIComponent(state.mode)}`);
            applyState(await res.json());
        } catch (e) {
            toast("Konnte Zustand nicht laden: " + e.message, true);
        }
    }

    function renderPreview() {
        if (plugin().preview !== "html") return;
        el.empty.hidden = !!state.code;
        el.frame.srcdoc = state.code;
    }

    // ---------- Generieren (Streaming) ----------
    function setBusy(busy) {
        state.busy = busy;
        el.send.disabled = busy;
        el.send.textContent = busy ? "Generiere …" : "Generieren";
        el.stop.hidden = !busy;
        el.editor.readOnly = busy;
        [el.undo, el.reset, el.save, el.run].forEach((b) => (b.disabled = busy));
        if (!busy) {
            el.undo.disabled = el.download.disabled = el.reset.disabled = state.version === 0;
        }
    }

    async function generate() {
        const prompt = el.prompt.value.trim();
        if (!prompt || state.busy) return;
        if (isDirty() && !confirm("Deine manuellen Änderungen sind nicht gespeichert und gehen verloren. Trotzdem generieren?")) return;

        setBusy(true);
        addMsg("user", prompt);
        const status = addMsg("bot working", "Modell denkt nach …");
        el.prompt.value = "";
        switchTab("code");
        el.editor.value = "";

        const started = performance.now();
        let received = 0;
        state.controller = new AbortController();

        try {
            const res = await fetch("/api/generate", {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-ProjektX": "1" },
                body: JSON.stringify({
                    mode: state.mode, prompt, libraries: [...state.libs],
                    style: state.style, inspiration: plugin().supportsLibraries ? el.inspiration.value.trim() : "",
                }),
                signal: state.controller.signal,
            });
            if (!res.ok) {
                const data = await res.json().catch(() => ({}));
                throw new Error(data.error || `HTTP ${res.status}`);
            }

            const reader = res.body.getReader();
            const decoder = new TextDecoder();
            let buffer = "";
            let finished = false;

            while (!finished) {
                const { value, done } = await reader.read();
                if (done) break;
                buffer += decoder.decode(value, { stream: true });

                let nl;
                while ((nl = buffer.indexOf("\n")) >= 0) {
                    const line = buffer.slice(0, nl);
                    buffer = buffer.slice(nl + 1);
                    if (!line.trim()) continue;
                    const ev = JSON.parse(line);

                    if (ev.type === "status") {
                        status.textContent = ev.text;
                    } else if (ev.type === "inspiration") {
                        addMsg("note inspo", "Inspiration:\n" + ev.brief);
                        el.chat.append(status); // Statuszeile wieder ans Ende
                        status.textContent = "Modell denkt nach …";
                    } else if (ev.type === "warning") {
                        addMsg("bot warn", "⚠ " + ev.text);
                        el.chat.append(status);
                        status.textContent = "Modell denkt nach …";
                    } else if (ev.type === "chunk") {
                        received += ev.text.length;
                        el.editor.value += ev.text;
                        el.editor.scrollTop = el.editor.scrollHeight;
                        status.textContent = `Schreibt … ${received.toLocaleString("de-AT")} Zeichen`;
                    } else if (ev.type === "done") {
                        finished = true;
                        const secs = ((performance.now() - started) / 1000).toFixed(1);
                        el.inspiration.value = ""; // Inspiration gilt nur für diese Generierung
                        await loadState(); // baut den Chat aus dem Verlauf neu auf
                        addMsg("bot ok", `✓ Version ${ev.version} fertig (${secs} s)`);
                        if (plugin().preview === "html") switchTab("preview");
                    } else if (ev.type === "error") {
                        throw new Error(ev.message);
                    }
                }
            }
            if (!finished) throw new Error("Verbindung wurde unerwartet beendet.");
        } catch (e) {
            const aborted = e.name === "AbortError";
            status.className = "msg bot err";
            status.textContent = aborted ? "■ Abgebrochen – nichts gespeichert." : "✗ " + e.message;
            el.editor.value = state.code;
            if (!aborted) el.prompt.value = el.prompt.value || prompt; // Prompt nicht verlieren
        } finally {
            state.controller = null;
            setBusy(false);
            updateDirty();
        }
    }

    // ---------- Editor ----------
    const isDirty = () => !state.busy && el.editor.value !== state.code;

    function updateDirty() {
        const dirty = isDirty();
        el.codeStatus.classList.toggle("dirty", dirty);
        el.codeStatus.textContent = state.busy ? "Wird generiert …"
            : dirty ? "● Ungespeicherte Änderungen"
            : state.version ? `Version ${state.version} · ${state.code.split("\n").length - 1} Zeilen`
            : "Noch kein Code";
        el.save.disabled = !dirty;
    }

    async function saveEditor() {
        if (!isDirty()) return;
        try {
            applyState(await api("/api/save", { mode: state.mode, code: el.editor.value }));
            toast(`Als v${state.version} gespeichert`);
        } catch (e) { toast(e.message, true); }
    }

    el.editor.addEventListener("input", updateDirty);
    el.editor.addEventListener("keydown", (e) => {
        if (e.key === "Tab" && !e.ctrlKey && !e.metaKey) {
            e.preventDefault();
            const spaces = " ".repeat(plugin().preview === "html" ? 2 : 4);
            el.editor.setRangeText(spaces, el.editor.selectionStart, el.editor.selectionEnd, "end");
            updateDirty();
        }
    });

    // ---------- Ausführen ----------
    function renderRun(result) {
        el.output.replaceChildren();
        for (const st of result.stages || []) {
            const block = node("div", "stage-block");
            const head = node("div", "stage-head", "$ " + st.cmd);
            const ok = st.exit_code === 0;
            const badge = node("span", "badge " + (ok ? "ok" : "err"),
                st.timed_out ? "Timeout" : st.exit_code === null ? "Fehler" : `exit ${st.exit_code}`);
            head.append(badge, node("span", "badge", `${st.duration_ms} ms`));
            block.append(head);
            if (st.stdout) block.append(node("div", "", st.stdout));
            if (st.stderr) block.append(node("div", "stderr", st.stderr));
            if (!st.stdout && !st.stderr) {
                block.append(node("div", "muted",
                    st.name === "compile" && ok ? "✓ ohne Warnungen kompiliert" : "(keine Ausgabe)"));
            }
            el.output.append(block);
        }
    }

    async function runCode() {
        if (!plugin().runnable || state.busy) return;
        const code = el.editor.value;
        if (!code.trim()) return toast("Es gibt noch keinen Code.", true);
        switchTab("output");
        el.output.replaceChildren(node("span", "muted", "Läuft …"));
        el.run.disabled = true;
        try {
            renderRun(await api("/api/run", { mode: state.mode, code, stdin: el.stdin.value }));
            if (isDirty()) toast("Ungespeicherter Editor-Code wurde ausgeführt");
        } catch (e) {
            el.output.replaceChildren(node("span", "stderr", e.message));
        } finally {
            el.run.disabled = false;
        }
    }

    // ---------- Toolbar ----------
    $$(".tab").forEach((t) => t.addEventListener("click", () => switchTab(t.dataset.tab)));

    $$("#devices .icon-btn").forEach((b) => b.addEventListener("click", () => {
        $$("#devices .icon-btn").forEach((x) => x.classList.toggle("active", x === b));
        el.frame.style.width = b.dataset.width;
        el.frameWrap.classList.toggle("framed", b.dataset.width !== "100%");
    }));

    el.undo.addEventListener("click", async () => {
        try {
            applyState(await api("/api/undo", { mode: state.mode }));
            toast(state.version ? `Zurück auf v${state.version}` : "Alle Versionen entfernt");
        } catch (e) { toast(e.message, true); }
    });

    el.reset.addEventListener("click", async () => {
        if (!confirm(`Alle Versionen im ${plugin().label}-Modus löschen und neu anfangen?`)) return;
        try { applyState(await api("/api/reset", { mode: state.mode })); toast("Neu angefangen"); }
        catch (e) { toast(e.message, true); }
    });

    el.download.addEventListener("click", () => {
        location.href = `/api/download?mode=${encodeURIComponent(state.mode)}`;
    });

    el.open.addEventListener("click", () => window.open(`/preview/${state.mode}`, "_blank", "noopener"));

    // Code im Playground öffnen: komprimiert im URL-Hash (wird nicht an einen Server geschickt)
    async function compressForUrl(text) {
        const stream = new Blob([text]).stream().pipeThrough(new CompressionStream("deflate-raw"));
        const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
        let bin = "";
        for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
        return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    }

    el.playground.addEventListener("click", async () => {
        const lang = PLAYGROUND_LANG[state.mode];
        const code = el.editor.value || state.code;
        if (!lang || !code.trim()) return;
        try {
            const params = new URLSearchParams({ c: await compressForUrl(code), l: lang });
            window.open(`${cfg.playground}#${params}`, "_blank", "noopener");
        } catch (e) {
            toast("Konnte Playground nicht öffnen: " + e.message, true);
        }
    });

    el.copy.addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(el.editor.value); toast("Kopiert"); }
        catch { el.editor.select(); document.execCommand("copy"); toast("Kopiert"); }
    });

    el.save.addEventListener("click", saveEditor);
    el.run.addEventListener("click", runCode);
    el.stop.addEventListener("click", () => state.controller?.abort());

    el.composer.addEventListener("submit", (e) => { e.preventDefault(); generate(); });

    // ---------- Tastenkürzel ----------
    document.addEventListener("keydown", (e) => {
        const mod = e.ctrlKey || e.metaKey;
        if (mod && e.key === "Enter" && e.shiftKey) { e.preventDefault(); runCode(); }
        else if (mod && e.key === "Enter" && document.activeElement === el.prompt) { e.preventDefault(); generate(); }
        else if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); saveEditor(); }
        else if (e.key === "Escape" && state.busy) state.controller?.abort();
    });

    window.addEventListener("beforeunload", (e) => {
        if (isDirty() || state.busy) e.preventDefault();
    });

    // ---------- Start ----------
    renderModes();
    renderLibs();
    renderDesign();
    applyModeLayout();
    loadState();
    el.prompt.focus();
})();
