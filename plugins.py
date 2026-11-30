"""Plugin-Registry für ProjektX.

Ein Plugin ist ein "Modus": Es legt fest, welche Art von Code das Modell
erzeugt, wie das Ergebnis angezeigt wird (HTML-Vorschau oder Ausführen)
und welcher System-Prompt verwendet wird.

Neues Plugin hinzufügen:
    1. Ein `Plugin(...)` unten in PLUGINS eintragen.
    2. Optional eine Runner-Funktion in runner.py schreiben.
Die Oberfläche baut sich automatisch aus dieser Liste auf.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

import design
import runner


@dataclass(frozen=True)
class Library:
    """Eine Frontend-Bibliothek, die das Modell per CDN einbinden darf."""

    key: str
    label: str
    tag: str  # leer = nichts einzubinden (z. B. Fotos)
    hint: str


@dataclass(frozen=True)
class Plugin:
    key: str
    label: str
    icon: str
    extension: str
    mimetype: str
    preview: str  # "html" = im iframe anzeigen, "run" = ausführen
    placeholder: str
    system_prompt: str
    supports_libraries: bool = False
    runner: Optional[Callable[[str, str], dict]] = field(default=None, compare=False)

    def public(self) -> dict:
        """Daten, die an das Frontend gehen."""
        return {
            "key": self.key,
            "label": self.label,
            "icon": self.icon,
            "extension": self.extension,
            "preview": self.preview,
            "placeholder": self.placeholder,
            "supportsLibraries": self.supports_libraries,
            "runnable": self.runner is not None,
        }


# ---------------------------------------------------------------------------
# Bibliotheken (nur für den Web-Modus)
# ---------------------------------------------------------------------------

LIBRARIES: dict[str, Library] = {
    lib.key: lib
    for lib in [
        Library(
            "photos",
            "Echte Fotos",
            "",
            design.IMAGE_HINT,
        ),
        Library(
            "icons",
            "Lucide Icons",
            '<script src="https://cdn.jsdelivr.net/npm/lucide@0.460.0/dist/umd/lucide.min.js"></script>',
            "Use Lucide icons instead of emoji: <i data-lucide=\"arrow-right\"></i>, then call "
            "lucide.createIcons() at the end of <body>. Size them with CSS (width/height, stroke-width).",
        ),
        Library(
            "gsap",
            "GSAP",
            '<script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"></script>'
            '<script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/ScrollTrigger.min.js"></script>',
            "Use GSAP + ScrollTrigger (gsap.registerPlugin(ScrollTrigger)) for tasteful scroll reveals, "
            "staggered entrances and parallax. Keep it subtle and skip animations when "
            "prefers-reduced-motion is set.",
        ),
        Library(
            "tailwind",
            "Tailwind CSS",
            '<script src="https://cdn.tailwindcss.com"></script>',
            "Use Tailwind CSS utility classes for most of the styling.",
        ),
        Library(
            "alpine",
            "Alpine.js",
            '<script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3/dist/cdn.min.js"></script>',
            "Use Alpine.js (x-data, x-on, x-show, ...) for small interactive behaviour.",
        ),
        Library(
            "chartjs",
            "Chart.js",
            '<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>',
            "Use Chart.js (global `Chart`) for charts and graphs.",
        ),
        Library(
            "three",
            "Three.js",
            '<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"}}</script>',
            "Use Three.js via `import * as THREE from 'three';` inside a <script type=\"module\">.",
        ),
    ]
}


# ---------------------------------------------------------------------------
# System-Prompts (Englisch, weil lokale Modelle damit zuverlässiger sind)
# ---------------------------------------------------------------------------

WEB_PROMPT = """
You are an expert front-end developer. You build complete, self-contained,
attractive websites and small interactive web apps.

Rules:
- Return exactly ONE complete HTML document (<!DOCTYPE html> ... </html>) and
  nothing else: no explanations, no Markdown code fences.
- Put all CSS in a <style> tag in <head>. Put all JavaScript in <script> tags
  at the end of <body>. JavaScript is allowed and encouraged for interactivity.
- The page runs inside a sandboxed iframe: localStorage, sessionStorage and
  cookies may be unavailable. Wrap any use of them in try/catch and keep state
  in normal variables.
- Do not load external resources except Google Fonts and the libraries
  explicitly allowed below. Never invent image URLs: use only the photo
  service if it is allowed, otherwise inline SVG or CSS.
- You have creative freedom: make bold, distinctive design decisions that
  fit the topic instead of a safe template look.
- When you are given an existing document, apply the requested change, keep
  everything else intact and return the complete updated document.
""".strip()

PYTHON_PROMPT = """
You are an expert Python developer.

Rules:
- Return exactly ONE complete, runnable Python 3 script and nothing else:
  no explanations outside the code, no Markdown code fences.
- Use only the standard library unless the user explicitly asks for a package.
- Structure the code with a main() function and `if __name__ == "__main__":`.
  Explain non-obvious parts with short comments.
- The script is run non-interactively with a time limit of a few seconds.
  If it needs input, read it from stdin and handle empty input gracefully.
  No GUI and no network access unless the user asks for it.
- When you are given existing code, apply the requested change, keep the rest
  intact and return the complete updated script.
""".strip()

C_PROMPT = """
You are an expert C programmer.

Rules:
- Return exactly ONE complete C11 source file with a main() function and
  nothing else: no explanations outside the code, no Markdown code fences.
- It must compile without warnings with: gcc -std=c11 -Wall -Wextra -lm
  Use only the C standard library unless the user asks for something else.
- Check return values (malloc, scanf, fopen, ...), free allocated memory and
  avoid undefined behaviour. Explain non-obvious parts with short comments.
- The program is run non-interactively with a time limit of a few seconds.
  If it needs input, read it from stdin and handle EOF gracefully.
- When you are given existing code, apply the requested change, keep the rest
  intact and return the complete updated source file.
""".strip()


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

PLUGINS: dict[str, Plugin] = {
    p.key: p
    for p in [
        Plugin(
            key="web",
            label="Web",
            icon="🌐",
            extension=".html",
            mimetype="text/html",
            preview="html",
            placeholder="z. B. Eine Pomodoro-Timer-Seite mit Start/Pause und Dark Mode …",
            system_prompt=WEB_PROMPT,
            supports_libraries=True,
        ),
        Plugin(
            key="python",
            label="Python",
            icon="🐍",
            extension=".py",
            mimetype="text/x-python",
            preview="run",
            placeholder="z. B. Lies Zahlen von stdin und gib Mittelwert und Median aus …",
            system_prompt=PYTHON_PROMPT,
            runner=runner.run_python,
        ),
        Plugin(
            key="c",
            label="C",
            icon="⚙️",
            extension=".c",
            mimetype="text/x-c",
            preview="run",
            placeholder="z. B. Ein Programm, das einen String von stdin umdreht …",
            system_prompt=C_PROMPT,
            runner=runner.run_c,
        ),
    ]
}


def get_plugin(key: str | None) -> Plugin | None:
    return PLUGINS.get(key or "")


def build_system_prompt(plugin: Plugin, libraries: list[str], style: str | None = None) -> str:
    prompt = plugin.system_prompt
    if not plugin.supports_libraries:
        return prompt

    chosen = [LIBRARIES[k] for k in libraries if k in LIBRARIES]
    photos = any(lib.key == "photos" for lib in chosen)
    prompt += "\n\n" + design.design_prompt(style, photos)

    scripts = [lib for lib in chosen if lib.tag]
    if not scripts:
        return prompt + "\n\nAllowed script libraries: none. Use plain CSS and vanilla JavaScript."

    lines = ["", "", "Allowed script libraries. Include each one in <head> with exactly this tag:"]
    for lib in scripts:
        lines.append(f"- {lib.label}: {lib.tag}\n  {lib.hint}")
    return prompt + "\n".join(lines)
