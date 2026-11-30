"""Holt Design-Inspiration von einer echten Webseite.

Die Seite wird heruntergeladen und zu einem kompakten "Design-Steckbrief"
zusammengefasst: Aufbau (Navigation, Überschriften, Abschnitte), Schriften,
Farben und CSS-Variablen. Den kompletten HTML-Code schicken wir nicht ans
Modell – der wäre viel zu lang für das Kontextfenster und würde nur zum
Abkupfern verleiten.
"""

from __future__ import annotations

import ipaddress
import re
import socket
from collections import Counter
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

TIMEOUT = 8
MAX_HTML = 1_500_000
MAX_CSS = 400_000
MAX_STYLESHEETS = 4
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

_GENERIC_FONTS = {
    "sans-serif", "serif", "monospace", "system-ui", "inherit", "initial", "cursive",
    "ui-sans-serif", "ui-serif", "ui-monospace", "-apple-system", "blinkmacsystemfont",
    "segoe ui", "roboto", "helvetica", "helvetica neue", "arial", "apple color emoji",
    "segoe ui emoji", "segoe ui symbol", "noto color emoji", "var", "unset", "emoji",
}


class InspirationError(Exception):
    pass


# ---------------------------------------------------------------------------
# Laden
# ---------------------------------------------------------------------------


def _check_public(url: str) -> None:
    """Nur öffentliche http(s)-Adressen – nicht den eigenen Rechner oder das Heimnetz."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise InspirationError("Bitte eine vollständige http(s)-Adresse angeben.")
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 443)
    except socket.gaierror:
        raise InspirationError(f"Adresse {parsed.hostname!r} nicht gefunden.") from None
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise InspirationError("Lokale oder private Adressen sind nicht erlaubt.")


class _SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _check_public(newurl)  # jede Weiterleitung prüfen, bevor sie verfolgt wird
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = build_opener(_SafeRedirect)


def _fetch(url: str, limit: int) -> tuple[str, str]:
    _check_public(url)
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "de,en;q=0.8"})
    try:
        with _opener.open(req, timeout=TIMEOUT) as res:
            final_url = res.geturl()
            raw = res.read(limit)
            charset = res.headers.get_content_charset() or "utf-8"
    except HTTPError as exc:
        raise InspirationError(f"Die Seite antwortet mit HTTP {exc.code}.") from None
    except (URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise InspirationError(f"Seite nicht erreichbar: {reason}") from None
    return raw.decode(charset, "replace"), final_url


# ---------------------------------------------------------------------------
# Auswerten
# ---------------------------------------------------------------------------


class _Outline(HTMLParser):
    SECTION_TAGS = {"section", "header", "footer", "nav", "main", "article", "aside"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.description = ""
        self.theme_color = ""
        self.color_scheme = ""
        self.headings: list[tuple[str, str]] = []
        self.nav_links: list[str] = []
        self.buttons: list[str] = []
        self.stylesheets: list[str] = []
        self.inline_css: list[str] = []
        self.sections = Counter()
        self.images = 0
        self.videos = 0
        self.scripts: list[str] = []
        self._stack: list[str] = []
        self._text: list[str] = []
        self._capture: str | None = None
        self._in_nav = 0
        self._in_style = False
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in self.SECTION_TAGS:
            self.sections[tag] += 1
        if tag == "nav":
            self._in_nav += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "style":
            self._in_style = True
        elif tag == "meta" and a.get("name", "").lower() == "description":
            self.description = a.get("content", "")[:200]
        elif tag == "meta" and a.get("name", "").lower() == "theme-color" and not self.theme_color:
            self.theme_color = a.get("content", "").strip()
        elif tag == "meta" and a.get("name", "").lower() == "color-scheme":
            self.color_scheme = a.get("content", "").strip()
        elif tag == "br" and self._capture:
            self._text.append(" ")
        elif tag == "link" and "stylesheet" in a.get("rel", "").lower() and a.get("href"):
            self.stylesheets.append(a["href"])
        elif tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        elif tag in ("img", "picture"):
            self.images += 1
        elif tag == "video":
            self.videos += 1
        if a.get("style"):
            self.inline_css.append(a["style"])
        if tag in ("h1", "h2", "h3") or (tag == "a" and self._in_nav) or tag == "button":
            self._capture = tag
            self._text = []

    def handle_endtag(self, tag):
        if tag == "nav" and self._in_nav:
            self._in_nav -= 1
        elif tag == "title":
            self._in_title = False
        elif tag == "style":
            self._in_style = False
        if self._capture == tag:
            text = " ".join("".join(self._text).split())[:90]
            if text:
                if tag in ("h1", "h2", "h3") and (tag, text) not in self.headings:
                    self.headings.append((tag, text))
                elif tag == "a":
                    self.nav_links.append(text)
                else:
                    self.buttons.append(text)
            self._capture = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif self._in_style:
            self.inline_css.append(data)
        elif self._capture:
            self._text.append(data)


_HEX = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_RGB = re.compile(r"rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})")
_FONT = re.compile(r"font-family\s*:\s*([^;}{]+)", re.I)
_FACE = re.compile(r"@font-face\s*{[^}]*?font-family\s*:\s*([^;}]+)", re.I)
_VAR = re.compile(r"(?:^|[{;\s])(--[a-zA-Z][\w-]{1,40})\s*:\s*([^;}{:\n]{1,60})[;}]")
_USEFUL_VALUE = re.compile(r"^(#[0-9a-fA-F]{3,8}|rgba?\(|hsla?\(|oklch\(|[\d.]+(px|rem|em)$|[\"'A-Za-z][\w \"',-]*$)")
_GFONT = re.compile(r"family=([^&:]+)")
_RADIUS = re.compile(r"border-radius\s*:\s*([\d.]+)(px|rem)", re.I)


def _norm_hex(h: str) -> str:
    h = h.lower()
    return "#" + "".join(c * 2 for c in h[1:]) if len(h) == 4 else h


def _analyse_css(css: str, google_fonts: list[str]) -> dict:
    colors = Counter(_norm_hex(h) for h in _HEX.findall(css))
    colors.update("#{:02x}{:02x}{:02x}".format(*(min(int(x), 255) for x in m)) for m in _RGB.findall(css))

    fonts = Counter()
    for decl in _FONT.findall(css) + _FACE.findall(css):
        first = decl.split(",")[0].strip().strip("'\"")
        if first and first.lower() not in _GENERIC_FONTS and not first.startswith("var("):
            fonts[first] += 1
    for f in google_fonts:
        fonts[f] += 5

    variables = {}
    for name, value in _VAR.findall(css):
        value = value.strip()
        if (
            any(k in name.lower() for k in ("color", "bg", "background", "font-family", "radius", "accent", "primary", "brand"))
            and _USEFUL_VALUE.match(value)
            and not value.startswith("var(")
            and not name.startswith("--tw-")  # Tailwind-Interna
            and not re.match(r"--color-[a-z]+-\d+$", name)  # Standard-Farbskalen
        ):
            variables.setdefault(name, value)

    radii = Counter(f"{n}{u}" for n, u in _RADIUS.findall(css))
    return {"colors": colors, "fonts": fonts, "variables": variables, "radii": radii}


def _rgb(hex_color: str) -> tuple[float, float, float]:
    return tuple(int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))


def _luminance(hex_color: str) -> float:
    r, g, b = _rgb(hex_color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _is_neutral(hex_color: str) -> bool:
    channels = _rgb(hex_color)
    return max(channels) - min(channels) < 0.08


def build_brief(url: str) -> str:
    """Lädt `url` und gibt einen kompakten Design-Steckbrief (Englisch, fürs Modell) zurück."""
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    html, final_url = _fetch(url, MAX_HTML)

    page = _Outline()
    page.feed(html)

    css_parts = list(page.inline_css)
    google_fonts: list[str] = []
    for href in page.stylesheets:
        if "fonts.googleapis.com" in href:
            google_fonts += [f.replace("+", " ") for f in _GFONT.findall(href)]
    for href in [h for h in page.stylesheets if "fonts.googleapis.com" not in h][:MAX_STYLESHEETS]:
        try:
            css, _ = _fetch(urljoin(final_url, href), MAX_CSS)
            css_parts.append(css)
        except InspirationError:
            continue

    css = _analyse_css("\n".join(css_parts), google_fonts)
    palette = [c for c, _ in css["colors"].most_common(14)]
    neutrals = [c for c in palette if _is_neutral(c)]
    accents = [c for c in palette if c not in neutrals]
    look = ""
    if page.color_scheme:
        look = f"color-scheme: {page.color_scheme}"
    if re.fullmatch(r"#[0-9a-fA-F]{6}", page.theme_color):
        look = ("dark" if _luminance(page.theme_color) < 0.35 else "light") + f" theme (theme-color {page.theme_color})"

    frameworks = sorted(
        {
            name
            for name, needle in (
                ("Tailwind", "tailwind"), ("GSAP", "gsap"), ("Framer Motion", "framer"),
                ("Three.js", "three"), ("Lottie", "lottie"), ("Webflow", "webflow"),
            )
            if any(needle in s.lower() for s in page.scripts + page.stylesheets) or needle in html[:200_000].lower()
        }
    )

    lines = [f"Reference website: {final_url}"]
    if page.title.strip():
        lines.append(f"Title: {' '.join(page.title.split())[:120]}")
    if page.description:
        lines.append(f"Description: {page.description}")
    if look:
        lines.append(f"Overall look: {look}")
    if css["fonts"]:
        lines.append("Fonts: " + ", ".join(f for f, _ in css["fonts"].most_common(4)))
    if accents:
        lines.append("Accent colors: " + ", ".join(accents[:5]))
    if neutrals:
        lines.append("Neutrals: " + ", ".join(neutrals[:5]))
    if css["radii"]:
        lines.append("Common border radius: " + ", ".join(r for r, _ in css["radii"].most_common(3)))
    if css["variables"]:
        lines.append("CSS variables: " + "; ".join(f"{k}: {v}" for k, v in list(css["variables"].items())[:10]))
    if page.nav_links:
        lines.append("Navigation: " + " | ".join(dict.fromkeys(page.nav_links))[:300])
    if page.headings:
        lines.append("Content outline (headings in order):")
        lines += [f"  {tag}: {text}" for tag, text in page.headings[:18]]
    if page.buttons:
        lines.append("Buttons: " + " | ".join(dict.fromkeys(page.buttons))[:200])
    layout = ", ".join(f"{n}× <{t}>" for t, n in page.sections.most_common())
    lines.append(f"Structure: {layout or 'no semantic sections'}; {page.images} images, {page.videos} videos")
    if frameworks:
        lines.append("Uses: " + ", ".join(frameworks))
    return "\n".join(lines)
