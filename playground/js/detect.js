// Erkennt die Sprache von eingefügtem Code und entfernt Markdown-Code-Fences.

export const LANGS = {
    python: { label: "Python", ext: ".py" },
    html: { label: "HTML", ext: ".html" },
    css: { label: "CSS", ext: ".css" },
    js: { label: "JavaScript", ext: ".js" },
    jsx: { label: "React (JSX)", ext: ".jsx" },
    ts: { label: "TypeScript", ext: ".ts" },
    tsx: { label: "React (TSX)", ext: ".tsx" },
};

const FENCE_ALIASES = {
    py: "python", python: "python", python3: "python", py3: "python",
    html: "html", htm: "html", xml: "html", svg: "html",
    css: "css", scss: "css",
    js: "js", javascript: "js", mjs: "js", node: "js",
    jsx: "jsx", react: "jsx",
    ts: "ts", typescript: "ts",
    tsx: "tsx",
};

export function langFromExtension(name) {
    const ext = (name.split(".").pop() || "").toLowerCase();
    return FENCE_ALIASES[ext] || ({ pyw: "python" })[ext] || null;
}

/** Entfernt ```sprache ... ``` um eingefügten KI-Code. Gibt {code, lang} zurück. */
export function stripFences(text) {
    const fence = /```[ \t]*([\w+#.-]*)[^\n]*\n([\s\S]*?)\n?```/g;
    const blocks = [...text.matchAll(fence)];
    if (!blocks.length) {
        return { code: text, lang: null };
    }
    // Den längsten Block nehmen (KIs schreiben oft Erklärtext drumherum)
    const best = blocks.reduce((a, b) => (b[2].length > a[2].length ? b : a));
    const hint = FENCE_ALIASES[(best[1] || "").toLowerCase()] || null;
    return { code: best[2].replace(/\s+$/, "") + "\n", lang: hint };
}

const has = (re, s) => re.test(s);

export function detectLanguage(code) {
    const src = code.trim();
    if (!src) return null;
    const head = src.slice(0, 4000);

    // HTML-Dokument
    if (/^<!doctype html|^<html[\s>]/i.test(head)) return "html";

    const score = { python: 0, html: 0, css: 0, js: 0, jsx: 0, ts: 0, tsx: 0 };

    // Python
    if (has(/^\s*(def|class)\s+\w+.*:\s*$/m, head)) score.python += 4;
    if (has(/^\s*(import|from)\s+[\w.]+(\s+import\s+[\w*, ()]+)?\s*(#.*)?$/m, head) && !has(/from\s+['"]/, head)) score.python += 3;
    if (has(/^\s*(if|elif|for|while|with|try|except|else)\b.*:\s*(#.*)?$/m, head)) score.python += 2;
    if (has(/\bprint\s*\(|\bself\.|\bNone\b|\bTrue\b|\bFalse\b|__name__|\belif\b|\bf"|\binput\s*\(/, head)) score.python += 2;
    if (has(/^\s*#(?!include|!|\s*region)/m, head) && !has(/^\s*\/\//m, head)) score.python += 1;
    if (has(/[;{}]\s*$/m, head)) score.python -= 2;

    // JavaScript / TypeScript
    if (has(/\b(const|let|var)\s+[\w{[]/, head)) score.js += 3;
    if (has(/\bfunction\s*\w*\s*\(|=>\s*[{(]?/, head)) score.js += 2;
    if (has(/\bdocument\.|\bwindow\.|\bconsole\.log\(|addEventListener\(/, head)) score.js += 3;
    if (has(/^\s*import\s+.*\s+from\s+['"]/m, head) || has(/^\s*export\s+(default\s+)?(function|const|class)/m, head)) score.js += 3;
    if (has(/\brequire\(['"]/, head)) score.js += 2;

    // TypeScript-Merkmale
    if (has(/^\s*(interface|type)\s+\w+[\s<{=]/m, head) || has(/\b(enum|namespace|declare)\s+\w+/, head)) score.ts += 5;
    if (has(/[(,]\s*\w+\??\s*:\s*(string|number|boolean|any|unknown|void|never|\w+\[\]|Record<|Array<)/, head)) score.ts += 4;
    if (has(/\)\s*:\s*(string|number|boolean|void|Promise<|\w+\[\])\s*[{=]/, head) || has(/\bas\s+(const|string|number|any|unknown)\b/, head)) score.ts += 3;
    if (has(/\b(useState|useEffect)<\w/, head)) score.ts += 3;
    if (has(/\b(const|let|var)\s+\w+\s*:\s*[\w[{(<"']/, head)) score.ts += 4;

    // JSX
    if (has(/return\s*\(?\s*<[A-Za-z>]/, head) || has(/=>\s*\(?\s*<[A-Za-z>]/, head)) score.jsx += 5;
    if (has(/\bclassName=|\bonClick=\{|\buse(State|Effect|Ref|Memo|Callback)\(/, head)) score.jsx += 4;
    if (has(/from\s+['"]react['"]/, head)) score.jsx += 4;

    // HTML-Fragment
    if (has(/^\s*<(div|section|main|header|body|head|p|h[1-6]|ul|button|canvas|style|script|link|meta|table|form|nav|span|svg)[\s>]/im, head)) score.html += 5;
    if (has(/<\/(div|p|section|body|html|h[1-6]|script|style)>/i, head) && !score.jsx) score.html += 2;

    // CSS
    if (has(/^[ \t]*[.#:*@a-zA-Z][^{}=;()\n]*\{[ \t]*\n?[ \t]*-?[a-z][a-z-]*[ \t]*:[^;{}\n]+;/m, head) &&
        !has(/\b(function|const|let|return|def)\b/, head)) score.css += 6;
    if (has(/^\s*@(import|media|keyframes|font-face)/m, head)) score.css += 2;

    if (score.jsx >= 5 && score.ts >= 3) return "tsx";
    if (score.jsx >= 5 && score.jsx + 2 >= score.html) return "jsx";
    if (score.ts >= 4 && score.ts + score.js > score.python) return "ts";

    const best = Object.entries(score).sort((a, b) => b[1] - a[1])[0];
    if (best[1] <= 0) return "python";
    return best[0];
}
