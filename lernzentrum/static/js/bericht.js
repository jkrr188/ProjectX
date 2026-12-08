// Auswertung für Claude: der Lernstand als reiner Text, mit einem Knopf zum Kopieren.
import { api, el, toast } from "./lib.js";

async function inZwischenablage(text) {
    try {
        await navigator.clipboard.writeText(text);
        return true;
    } catch {
        // Ältere Browser oder ohne Berechtigung: über ein unsichtbares Textfeld kopieren
        const feld = el("textarea", { style: { position: "fixed", opacity: "0", top: "0", left: "0" } });
        feld.value = text;
        document.body.append(feld);
        feld.select();
        let ok = false;
        try { ok = document.execCommand("copy"); } catch { /* bleibt false */ }
        feld.remove();
        return ok;
    }
}

const holen = (fachId) => api(`/api/bericht/${fachId}`).then((r) => r.text);

/** Knopf, der die aktuelle Auswertung eines Fachs kopiert. */
export function berichtKnopf(fachId, text = "Ergebnisse für Claude kopieren", klasse = "btn") {
    const knopf = el("button", { class: klasse, type: "button", title: "Auswertung als Text kopieren – zum Einfügen im Chat mit Claude" }, text);
    knopf.addEventListener("click", async () => {
        knopf.disabled = true;
        try {
            const ok = await inZwischenablage(await holen(fachId));
            toast(ok ? "Kopiert. Jetzt im Chat mit Claude einfügen." : "Kopieren ging nicht – unter „Text ansehen“ markieren und kopieren.");
        } catch (e) {
            toast(e.message);
        } finally {
            knopf.disabled = false;
        }
    });
    return knopf;
}

/** Abschnitt mit Erklärung, Kopier-Knopf und aufklappbarer Vorschau des Textes. */
export function berichtAbschnitt(fachId) {
    const vorschau = el("pre", { class: "bericht-text" }, "Lade …");
    const auf = el("details", { class: "bericht" }, el("summary", {}, "Text ansehen"), vorschau);
    auf.addEventListener("toggle", async () => {
        if (!auf.open) return;
        try {
            vorschau.textContent = await holen(fachId);
        } catch (e) {
            vorschau.textContent = e.message;
        }
    });
    return el("section", { class: "abschnitt" },
        el("div", { class: "rand" }, "Auswertung für Claude", el("small", {}, "zum Kopieren und Einfügen im Chat")),
        el("p", { class: "vorspann spalte", style: { marginBottom: "18px" } },
            "Fasst zusammen, wo du stehst: Punkte je Klausuraufgabe, Themen mit Trefferquote, welche Aufgabentypen oft falsch sind und bei den letzten Fehlern die Aufgabe, deine Antwort und die Lösung. Am Ende steht eine Bitte an Claude, dich gezielt vorzubereiten."),
        el("div", { class: "row" }, berichtKnopf(fachId)),
        auf);
}
