"""Spricht mit dem lokalen Modell über Ollama."""

from __future__ import annotations

import os
import re
from typing import Iterator

import ollama

from plugins import Plugin, build_system_prompt

# Exakter Name aus `ollama list`. Für Code ist z. B. "qwen2.5-coder" deutlich besser.
MODEL = os.environ.get("PROJEKTX_MODEL", "qwen2.5")

# Ollama nimmt standardmäßig nur ein kleines Kontextfenster. Weil wir bei jeder
# Änderung den kompletten bisherigen Code mitschicken, würde der sonst
# abgeschnitten werden. Größer = mehr RAM/VRAM.
NUM_CTX = int(os.environ.get("PROJEKTX_NUM_CTX", "16384"))
TEMPERATURE = float(os.environ.get("PROJEKTX_TEMPERATURE", "0.4"))

_FENCE_RE = re.compile(r"```[\w+#.-]*[ \t]*\n(.*?)```", re.S)
_THINK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)


def _user_message(plugin: Plugin, prompt: str, existing: str, history: list[str], inspiration: str = "") -> str:
    parts = []
    if inspiration:
        parts.append(
            "Use this real website as INSPIRATION ONLY. Adopt its mood, layout ideas, "
            "typography and color approach, but write your own content for the request "
            "and do not copy its texts, brand name or logo.\n\n"
            f"{inspiration}\n"
        )
    if history:
        parts.append("Earlier requests in this session (for context only):")
        parts.extend(f"- {h}" for h in history)
        parts.append("")

    if existing.strip():
        parts.append(f"Here is the current {plugin.label} code:\n\n{existing}\n")
        parts.append(f"Update it according to this request:\n{prompt}\n")
        parts.append("Return the complete updated code only.")
    else:
        parts.append(f"Create this from scratch:\n{prompt}\n")
        parts.append("Return the complete code only.")
    return "\n".join(parts)


def stream_generate(
    plugin: Plugin,
    prompt: str,
    existing: str = "",
    libraries: list[str] | None = None,
    history: list[str] | None = None,
    style: str | None = None,
    inspiration: str = "",
) -> Iterator[str]:
    """Liefert die Antwort des Modells Stück für Stück (Streaming)."""
    stream = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": build_system_prompt(plugin, libraries or [], style)},
            {"role": "user", "content": _user_message(plugin, prompt, existing, history or [], inspiration)},
        ],
        stream=True,
        options={"num_ctx": NUM_CTX, "temperature": TEMPERATURE},
    )
    for chunk in stream:
        text = chunk["message"]["content"]
        if text:
            yield text


def extract_code(raw: str, plugin: Plugin) -> str:
    """Holt den reinen Code aus der Modellantwort.

    Lokale Modelle halten sich oft nicht an "keine Code-Fences" und schreiben
    ```html ... ``` oder Erklärtext drumherum. Das wird hier entfernt.
    """
    text = _THINK_RE.sub("", raw).strip()

    fences = _FENCE_RE.findall(text)
    if fences:
        code = max(fences, key=len)
    else:
        # Nicht geschlossene Fence am Anfang (Antwort abgeschnitten o. ä.)
        opening = re.match(r"```[\w+#.-]*[ \t]*\n", text)
        code = text[opening.end():] if opening else text
        code = code.removesuffix("```")

    if plugin.preview == "html":
        lower = code.lower()
        starts = [i for i in (lower.find("<!doctype"), lower.find("<html")) if i >= 0]
        if starts:
            code = code[min(starts):]
            end = code.lower().rfind("</html>")
            if end >= 0:
                code = code[: end + len("</html>")]

    code = code.strip()
    return code + "\n" if code else ""
