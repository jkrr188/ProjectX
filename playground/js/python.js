// Führt Python mit Pyodide im Browser aus – inklusive automatischer Paketinstallation,
// input(), matplotlib, tkinter/turtle (nachgebaut) und pygame.

const PYODIDE_VERSION = "314.0.7";
const PYODIDE_BASE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;

const PY_FILES = [
    "_px.py", "_px_imagetk.py", "turtle.py",
    "tkinter/__init__.py", "tkinter/constants.py", "tkinter/ttk.py", "tkinter/messagebox.py",
    "tkinter/simpledialog.py", "tkinter/filedialog.py", "tkinter/colorchooser.py", "tkinter/commondialog.py",
    "tkinter/scrolledtext.py", "tkinter/font.py", "tkinter/dnd.py",
];
const LIB_DIR = "/home/pyodide/pxlib";

// Import-Name -> pip-Paketname (für Pakete, die nicht in Pyodide enthalten sind)
const PIP_NAMES = {
    sklearn: "scikit-learn", PIL: "pillow", cv2: "opencv-python", bs4: "beautifulsoup4", yaml: "pyyaml",
    skimage: "scikit-image", dateutil: "python-dateutil", Crypto: "pycryptodome", attr: "attrs", jwt: "pyjwt",
    docx: "python-docx", dotenv: "python-dotenv", faker: "Faker", tabulate: "tabulate", colorama: "colorama",
    termcolor: "termcolor", rich: "rich", emoji: "emoji", art: "art", pyfiglet: "pyfiglet",
};
const IGNORE_IMPORTS = new Set(["tkinter", "turtle", "_px", "_px_imagetk", "js", "pyodide", "micropip", "__future__"]);

function loadScript(src) {
    return new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = src;
        s.onload = resolve;
        s.onerror = () => reject(new Error("Python (Pyodide) konnte nicht geladen werden – keine Internetverbindung?"));
        document.head.append(s);
    });
}

/** Saubere Fehlermeldung: interne Pyodide-Zeilen aus dem Traceback entfernen. */
export function cleanTraceback(message) {
    const lines = String(message).split("\n");
    const out = [];
    let skip = false;
    for (const line of lines) {
        const frame = line.match(/^\s*File "([^"]+)"/);
        if (frame) {
            skip = /\/lib\/python[^/]*\/(site-packages\/)?(_pyodide|pyodide|asyncio)\/|\/_px\.py$|^<exec>$/.test(frame[1]);
            if (!skip) out.push(line.replace(`"${LIB_DIR}/`, '"'));
            continue;
        }
        if (skip && /^\s{4}/.test(line)) continue;
        skip = false;
        out.push(line);
    }
    return out.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

export class PythonRunner {
    constructor(ui) {
        this.ui = ui;
        this.py = null;
        this.loading = null;
        this.running = null;
        this.inputResolve = null;
        this.decoder = new TextDecoder();
        this.errDecoder = new TextDecoder();
        this.installed = new Set();
        this.failed = new Set();
        this.installBridge();
    }

    get ready() {
        return !!this.py;
    }

    get busy() {
        return !!this.running;
    }

    /** Funktionen, die der Python-Code über `js.px` aufruft. */
    installBridge() {
        const ui = this.ui;
        const channel = new MessageChannel();
        const queue = [];
        channel.port1.onmessage = () => queue.shift()?.();
        window.px = {
            stopRequested: false,
            requestStop: () => { window.px.stopRequested = true; },
            nextTick: () => new Promise((r) => { queue.push(r); channel.port2.postMessage(0); }),
            nextFrame: () => new Promise((r) => {
                // rAF pausiert in Hintergrund-Tabs – dann reicht ein Timer
                let done = false;
                const finish = () => { if (!done) { done = true; r(); } };
                requestAnimationFrame(finish);
                setTimeout(finish, 100);
            }),
            requestInput: (prompt) => new Promise((resolve) => {
                this.inputResolve = resolve;
                ui.requestInput(prompt, (value) => { this.inputResolve = null; resolve(value); });
            }),
            echoInput: (prompt, value) => ui.write(`${prompt}${value}\n`, "input"),
            showImage: (url) => ui.showImage(url),
            showCanvas: (w, h) => {
                const canvas = document.getElementById("px-canvas");
                if (w && h) {
                    canvas.width = w;
                    canvas.height = h;
                }
                ui.showApp("canvas");
            },
            tkHost: () => { ui.showApp("tk"); return document.getElementById("tk-host"); },
            turtleHost: () => { ui.showApp("turtle"); return document.getElementById("turtle-host"); },
            tkWindowOpened: () => ui.showApp("tk"),
            tkWindowClosed: () => {},
            tkMainloop: () => ui.status("App läuft – schließe das Fenster oder drück Stopp", "running"),
        };
    }

    async load() {
        if (this.py) return this.py;
        this.loading ??= (async () => {
            this.ui.status("Lade Python …", "busy");
            if (!window.loadPyodide) await loadScript(PYODIDE_BASE + "pyodide.js");
            const py = await window.loadPyodide({ indexURL: PYODIDE_BASE });
            py.setStdout({ write: (buf) => { this.ui.write(this.decoder.decode(buf, { stream: true }), "out"); return buf.length; } });
            py.setStderr({ write: (buf) => { this.ui.write(this.errDecoder.decode(buf, { stream: true }), "err"); return buf.length; } });
            py.FS.mkdirTree(LIB_DIR + "/tkinter");
            const base = new URL("../py/", import.meta.url);
            await Promise.all(PY_FILES.map(async (file) => {
                const res = await fetch(new URL(file, base));
                if (!res.ok) throw new Error(`Konnte ${file} nicht laden (${res.status})`);
                py.FS.writeFile(`${LIB_DIR}/${file}`, await res.text());
            }));
            py.runPython(`import sys\nsys.path.insert(0, ${JSON.stringify(LIB_DIR)})\nimport _px`);
            this.px = py.pyimport("_px");
            this.py = py;
            return py;
        })();
        try {
            return await this.loading;
        } catch (e) {
            this.loading = null;
            throw e;
        }
    }

    /** Fehlende Pakete laden: zuerst aus Pyodide, sonst per micropip von PyPI. */
    async installPackages(code) {
        const py = this.py;
        const findImports = py.pyimport("pyodide.code").find_imports;
        const imports = findImports(code).toJs();
        const top = [...new Set(imports.map((n) => n.split(".")[0]))];
        await py.loadPackagesFromImports(code, {
            messageCallback: (msg) => {
                const m = msg.match(/^Loading (.+)/);
                if (m) this.ui.status("Lade " + m[1].replace(/, /g, ", ").slice(0, 80) + " …", "busy");
            },
            errorCallback: () => {},
        });
        const findSpec = py.runPython("import importlib.util\nlambda n: importlib.util.find_spec(n) is not None");
        const missing = top.filter((n) => !IGNORE_IMPORTS.has(n) && !this.failed.has(n) && !findSpec(n));
        findSpec.destroy();
        if (missing.length) {
            await py.loadPackage("micropip", { messageCallback: () => {} });
            const micropip = py.pyimport("micropip");
            for (const name of missing) {
                const pkg = PIP_NAMES[name] || name;
                this.ui.status(`Installiere ${pkg} …`, "busy");
                try {
                    await micropip.install(pkg);
                    this.installed.add(pkg);
                    this.ui.write(`📦 ${pkg} installiert\n`, "info");
                } catch (e) {
                    this.failed.add(name);
                    const reason = String(e.message || e).split("\n").filter(Boolean).pop();
                    this.ui.write(`⚠ Paket "${pkg}" konnte nicht installiert werden: ${reason}\n` +
                        `  (Im Browser gehen nur reine Python-Pakete und die, die Pyodide mitbringt.)\n`, "warn");
                }
            }
        }
        // HTTP-Anfragen (requests, urllib) im Browser ermöglichen
        if (top.some((n) => ["requests", "urllib3", "urllib", "httpx"].includes(n))) {
            await py.loadPackage("pyodide-http", { messageCallback: () => {} });
            py.runPython("import pyodide_http\npyodide_http.patch_all()");
        }
        return top;
    }

    async run(code) {
        if (this.running) await this.stop();
        window.px.stopRequested = false;
        const runPromise = this._run(code);
        this.running = runPromise;
        try {
            return await runPromise;
        } finally {
            if (this.running === runPromise) this.running = null;
        }
    }

    async _run(code) {
        const ui = this.ui;
        const py = await this.load();
        if (window.px.stopRequested) return { ok: false, stopped: true };
        let imports = [];
        try {
            imports = await this.installPackages(code);
        } catch (e) {
            ui.write(cleanTraceback(e.message || e) + "\n", "err");
            return { ok: false };
        }
        this.px.reset();
        const uses = (...names) => names.some((n) => imports.includes(n));
        if (uses("matplotlib", "pylab", "seaborn", "pandas")) {
            try { this.px.setup_matplotlib(); } catch { /* matplotlib evtl. nicht installiert */ }
        }
        if (uses("pygame")) {
            ui.showApp("canvas");
            py.canvas.setCanvas2D(document.getElementById("px-canvas"));
            this.px.setup_pygame();
        }
        if (uses("tkinter", "customtkinter")) ui.showApp("tk");
        if (uses("turtle")) ui.showApp("turtle");

        const userGlobals = py.toPy({ __name__: "__main__", __file__: "main.py" });
        const wrapper = py.toPy({ _code: code, _globals: userGlobals });
        ui.status(this.canPause() ? "Läuft …" : "Läuft … (dieser Browser kann Python nicht pausieren)", "running");
        const started = performance.now();
        try {
            const result = String(await py.runPythonAsync("import _px\nawait _px.run_user(_code, _globals)", { globals: wrapper }));
            this.px.finish();
            this.flush();
            const ms = performance.now() - started;
            if (result === "stopped") return { ok: false, stopped: true };
            if (result.startsWith("exit:")) {
                const exitCode = result.slice(5);
                if (!exitCode || exitCode === "0") return { ok: true, exited: true, ms };
                ui.write(`Programm beendet mit Code ${exitCode}\n`, "warn");
                return { ok: false };
            }
            return { ok: true, ms };
        } catch (e) {
            try { this.px.flush_output(); } catch { /* egal */ }
            this.flush();
            ui.write(cleanTraceback(String(e.message || e)) + "\n", "err");
            return { ok: false };
        } finally {
            wrapper.destroy();
            userGlobals.destroy();
        }
    }

    flush() {
        const out = this.decoder.decode();
        const err = this.errDecoder.decode();
        if (out) this.ui.write(out, "out");
        if (err) this.ui.write(err, "err");
    }

    canPause() {
        return typeof WebAssembly !== "undefined" && "Suspending" in WebAssembly;
    }

    /** Stoppt das laufende Programm (an der nächsten Pause) und räumt Fenster auf. */
    async stop() {
        window.px.stopRequested = true;
        if (this.inputResolve) {
            this.inputResolve(null);
            this.inputResolve = null;
            this.ui.cancelInput();
        }
        if (this.running) {
            await Promise.race([this.running.catch(() => {}), new Promise((r) => setTimeout(r, 1500))]);
        }
        if (this.px) {
            try { this.px.reset(); } catch { /* egal */ }
        }
    }

    /** Neuer, frischer Python-Interpreter. */
    async restart() {
        await this.stop();
        this.py = null;
        this.loading = null;
        this.px = null;
        this.installed.clear();
        this.failed.clear();
        await this.load();
    }
}
