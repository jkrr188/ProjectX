"""Design-Bibliothek für den Web-Modus.

Lokale Modelle bauen ohne Vorgaben fast immer dieselbe Seite: lila Verlauf,
zentrierter Hero, drei Karten mit Emoji, "Welcome to …". Dagegen helfen
konkrete Vorgaben – ein klarer Stil mit echten Schriften, Farben und Regeln,
gute Layout-Muster und eine Liste von Dingen, die man NICHT macht.

Neuen Stil hinzufügen: unten in STYLES einen `Style(...)` eintragen.
Die Oberfläche zeigt ihn automatisch an.
"""

from __future__ import annotations

from dataclasses import dataclass


def _fonts(*families: str) -> str:
    query = "&".join(f"family={f}" for f in families)
    return (
        '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        f'<link href="https://fonts.googleapis.com/css2?{query}&display=swap" rel="stylesheet">'
    )


@dataclass(frozen=True)
class Style:
    key: str
    label: str
    summary: str  # eine Zeile, auch für die Auswahl im "Automatisch"-Modus
    fonts: str  # <link>-Tags für Google Fonts
    tokens: str  # CSS-Variablen für :root
    rules: str  # konkrete Gestaltungsregeln


STYLES: dict[str, Style] = {
    s.key: s
    for s in [
        Style(
            key="swiss",
            label="Swiss / Minimal",
            summary="Strenges Raster, viel Weißraum, große Grotesk-Typo, fast schwarz-weiß mit einer Signalfarbe.",
            fonts=_fonts("Inter+Tight:wght@400;500;600;700", "JetBrains+Mono:wght@400;500"),
            tokens="""
  --bg: #f6f5f2; --surface: #ffffff; --text: #111111; --muted: #6b6b6b;
  --line: #e2e0db; --accent: #ff4d00;
  --font-display: "Inter Tight", system-ui, sans-serif;
  --font-body: "Inter Tight", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, monospace;
  --radius: 2px;""",
            rules="""
- 12-column grid; align everything to it. Asymmetric layouts (e.g. heading spans 7 columns, text 4).
- Huge, tight headlines (clamp(3rem, 8vw, 7.5rem), letter-spacing -0.04em, line-height 0.95).
- Thin 1px rules (--line) separate sections instead of cards and shadows. No shadows at all.
- Numbered sections (01, 02 …) and small mono labels in uppercase with letter-spacing.
- The accent color is used sparingly: one button, one highlight, a few small details.""",
        ),
        Style(
            key="editorial",
            label="Editorial / Magazin",
            summary="Wie ein hochwertiges Magazin: elegante Serifen-Headlines, Spalten, Pull-Quotes, warmes Papier.",
            fonts=_fonts("Fraunces:opsz,wght@9..144,300;9..144,500;9..144,700", "Inter:wght@400;500;600"),
            tokens="""
  --bg: #f4efe6; --surface: #fbf8f2; --text: #1d1a16; --muted: #6f665a;
  --line: #d9cfbf; --accent: #9c2f1c;
  --font-display: "Fraunces", Georgia, serif;
  --font-body: "Inter", system-ui, sans-serif;
  --radius: 0px;""",
            rules="""
- Serif display headlines with optical sizing, partly italic for emphasis.
- Magazine layout: a large lead story, multi-column text (column-count), drop cap on the first paragraph.
- Pull quotes in large italic serif, bylines, dates and small caps labels.
- Photos with captions in small muted text below. Hairline rules between sections.
- Calm and readable: max-width 68ch for body text, generous line-height (1.65).""",
        ),
        Style(
            key="saas",
            label="Dark Tech / SaaS",
            summary="Dunkel und präzise wie Linear oder Vercel: feine Ränder, subtile Glows, Mono-Details, Bento-Grid.",
            fonts=_fonts("Geist:wght@400;500;600;700", "Geist+Mono:wght@400;500"),
            tokens="""
  --bg: #09090b; --surface: #111114; --surface-2: #17171c; --text: #ededf0; --muted: #8b8b96;
  --line: rgba(255,255,255,0.08); --accent: #3ee6a8;
  --font-display: "Geist", system-ui, sans-serif;
  --font-body: "Geist", system-ui, sans-serif;
  --font-mono: "Geist Mono", ui-monospace, monospace;
  --radius: 12px;""",
            rules="""
- Near-black background, surfaces separated by 1px borders (--line), not by shadows.
- One soft radial glow behind the hero in the accent color (low opacity), nothing more.
- Bento grid for features: cards of different sizes (grid-column: span 2 etc.), each with a small UI mock built from HTML/CSS (fake terminal, chart bars, toggle, code snippet).
- Headlines with a subtle gradient from --text to --muted. Small mono badges ("v2.0 · new").
- Crisp details: keyboard keys (<kbd>), status dots, tabular numbers for metrics.""",
        ),
        Style(
            key="brutalist",
            label="Neo-Brutalismus",
            summary="Laut und selbstbewusst: dicke schwarze Ränder, harte Schatten, knallige Flächen, große schwere Schrift.",
            fonts=_fonts("Archivo+Black", "Space+Grotesk:wght@400;500;700"),
            tokens="""
  --bg: #fffdf5; --surface: #ffffff; --text: #000000; --muted: #3d3d3d;
  --line: #000000; --accent: #ffde59; --accent-2: #ff6b9a; --accent-3: #6bd5ff;
  --font-display: "Archivo Black", Impact, sans-serif;
  --font-body: "Space Grotesk", system-ui, sans-serif;
  --radius: 0px; --shadow: 6px 6px 0 #000;""",
            rules="""
- 3px solid black borders and hard offset shadows (--shadow) on cards and buttons.
- Buttons move on hover (transform: translate(-2px,-2px); bigger shadow) and press in on :active.
- Flat, saturated color blocks per section (accent colors), rotated stickers/badges (rotate(-3deg)).
- Huge uppercase display type, a running marquee band with keywords.
- Deliberately raw but still a clean grid and good readability.""",
        ),
        Style(
            key="organic",
            label="Warm / Organisch",
            summary="Natürlich und freundlich: erdige Töne, weiche Formen, runde Bilder, viel Ruhe. Gut für Café, Yoga, Handwerk.",
            fonts=_fonts("Bricolage+Grotesque:opsz,wght@12..96,400;12..96,600;12..96,800", "DM+Sans:wght@400;500;700"),
            tokens="""
  --bg: #f3ede3; --surface: #fbf7f0; --text: #2a2620; --muted: #776d60;
  --line: #e1d6c5; --accent: #c2603a; --accent-2: #5f7a55;
  --font-display: "Bricolage Grotesque", system-ui, sans-serif;
  --font-body: "DM Sans", system-ui, sans-serif;
  --radius: 28px;""",
            rules="""
- Soft, large radii; images in pill or arch shapes (border-radius: 999px 999px 24px 24px).
- Earthy palette, sage green as second accent. Sections alternate --bg and --surface.
- Organic blob shapes as inline SVG in the background, very subtle.
- Friendly, personal copy. Photos of people, food, materials.
- Slow, gentle hover transitions (400ms ease).""",
        ),
        Style(
            key="luxury",
            label="Luxus / Premium",
            summary="Edel und zurückhaltend: tiefe dunkle Töne, Gold-Akzent, feine Serifen, viel Raum, langsame Animationen.",
            fonts=_fonts("Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400", "Manrope:wght@300;400;500"),
            tokens="""
  --bg: #0e0d0b; --surface: #171512; --text: #ece6da; --muted: #9a917f;
  --line: rgba(236,230,218,0.14); --accent: #c9a86a;
  --font-display: "Cormorant Garamond", Georgia, serif;
  --font-body: "Manrope", system-ui, sans-serif;
  --radius: 0px;""",
            rules="""
- Lots of negative space; few elements per screen. Large thin serif headlines.
- Small uppercase labels with wide letter-spacing (0.3em) in --accent.
- Full-bleed photography with a dark gradient overlay; text on top.
- Thin gold lines and outlined buttons; no bright colors, no rounded corners.
- Slow fade/reveal animations on scroll (600–900ms).""",
        ),
        Style(
            key="playful",
            label="Verspielt / Bunt",
            summary="Fröhlich und lebendig: kräftige Farben, runde Formen, Sticker, Illustrationen aus SVG, Mikro-Animationen.",
            fonts=_fonts("Bricolage+Grotesque:opsz,wght@12..96,500;12..96,800", "Nunito:wght@400;600;800"),
            tokens="""
  --bg: #fff8ef; --surface: #ffffff; --text: #1f1b3a; --muted: #6a6488;
  --line: #ece4f5; --accent: #ff5a36; --accent-2: #7b5cff; --accent-3: #18c29c; --accent-4: #ffc83d;
  --font-display: "Bricolage Grotesque", system-ui, sans-serif;
  --font-body: "Nunito", system-ui, sans-serif;
  --radius: 22px;""",
            rules="""
- Several bright accent colors, each section with its own color.
- Simple illustrations made from inline SVG shapes (circles, squiggles, stars).
- Bouncy micro-interactions (hover: rotate/scale slightly, cubic-bezier(.34,1.56,.64,1)).
- Big rounded cards, chunky buttons, emoji only as decoration in moderation, never as icons.
- Still a clear structure and hierarchy – playful, not chaotic.""",
        ),
    ]
}


def get_style(key: str | None) -> Style | None:
    return STYLES.get(key or "")


# ---------------------------------------------------------------------------
# Prompt-Bausteine
# ---------------------------------------------------------------------------

QUALITY_RULES = """
Design quality bar – build it like a senior designer at a top studio would:
- Start with a concept: who is this for, what is the one thing the page must
  make them feel or do? Every section must serve that.
- Write real, specific copy for the topic (names, numbers, prices, places,
  quotes). Never lorem ipsum, never "Welcome to our website", never
  "Lorem/Feature 1/Feature 2", never vague buzzwords like "seamless" or
  "unlock your potential".
- Strong typographic hierarchy: one dominant headline, clear scale
  (e.g. 14 / 16 / 20 / 32 / 56 / 96 px), consistent spacing on an 8px scale,
  generous section padding (clamp(4rem, 10vw, 9rem)).
- Vary the layout between sections: split screens, asymmetric grids,
  bento grids, full-bleed images, horizontal scrollers, sticky elements.
  Not every section is "centered heading + three cards".
- Details make it professional: hover and focus states, active nav link,
  smooth anchor scrolling, a real footer with columns, small labels and
  meta information, consistent icon style, responsive down to 360px.
- Accessible: semantic HTML (header/nav/main/section/footer), alt texts,
  visible focus, contrast at least WCAG AA, prefers-reduced-motion respected.

Avoid these typical "AI" clichés:
- purple/blue gradients on white, gradient text everywhere, glassmorphism
  cards for no reason
- emoji used as icons, generic stock phrases, everything centered
- identical cards in a row of three as the only layout idea
- random decorative blobs, excessive shadows, rainbow colors without a system
""".strip()

IMAGE_HINT = (
    "Real photos are available: use https://picsum.photos/seed/<word>/<width>/<height> "
    "(e.g. https://picsum.photos/seed/espresso/1200/800). Use a different, descriptive seed "
    "word per image, set width/height attributes, object-fit: cover and loading=\"lazy\". "
    "Picsum photos are random, so do not describe their content in captions too specifically."
)


def style_block(style: Style) -> str:
    return (
        f"Design direction: {style.label} – {style.summary}\n\n"
        f"Include exactly these font tags in <head>:\n{style.fonts}\n\n"
        f"Start your CSS with these design tokens and use them consistently:\n"
        f":root {{{style.tokens}\n}}\n\n"
        f"Style rules:{style.rules}"
    )


def auto_style_block() -> str:
    lines = [
        "Design direction: choose the ONE direction below that fits the request best "
        "(or a clear, deliberate variation of it) and commit to it fully. "
        "Load fitting fonts from Google Fonts (fonts.googleapis.com) and define a "
        ":root block with color, font and radius tokens.",
    ]
    lines += [f"- {s.label}: {s.summary}" for s in STYLES.values()]
    return "\n".join(lines)


def design_prompt(style_key: str | None, photos: bool) -> str:
    style = get_style(style_key)
    parts = [QUALITY_RULES, style_block(style) if style else auto_style_block()]
    if photos:
        parts.append(IMAGE_HINT)
    parts.append(
        "Right after <head>, write a short HTML comment <!-- DESIGN BRIEF: ... --> with "
        "audience, concept, palette, fonts and the list of sections. Then build exactly that."
    )
    return "\n\n".join(parts)
