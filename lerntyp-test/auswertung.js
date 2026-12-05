/* Auswertung: aus den Antworten ein Profil, Erklär-Hinweise und Klausur-Tipps machen.
 * Reine Funktionen ohne DOM, damit sie sich auch mit Node testen lassen (siehe test_auswertung.js).
 */

const KANAELE = {
    visuell: { name: "visuell", lang: "über Bilder, Skizzen und Graphen" },
    verbal: { name: "Lesen und Schreiben", lang: "über genau formulierten Text" },
    auditiv: { name: "Zuhören und Sprechen", lang: "im Gespräch und durch lautes Erklären" },
    handelnd: { name: "selbst tun", lang: "durch Ausprobieren und Selbstrechnen" },
};

const GEWOHNHEITEN = {
    abrufen: "Selbst abfragen",
    verteilen: "Verteilt lernen",
    selbsterklaeren: "Schritte begründen",
    fehler: "Aus Fehlern lernen",
    selbsteinschaetzung: "Wissen, was man kann",
};

const POLE = {
    beispiel: ["Theorie zuerst", "Beispiel zuerst"],
    schrittweise: ["Überblick zuerst", "Schritt für Schritt"],
    allein: ["gemeinsam", "allein"],
};

/** Mittelwert der Beiträge je Dimension, als 0…100 (oder null, wenn nichts beantwortet). */
function punkte(antworten, fragen) {
    const summe = {}, anzahl = {}, rahmen = {};
    const add = (dim, wert) => {
        summe[dim] = (summe[dim] || 0) + wert;
        anzahl[dim] = (anzahl[dim] || 0) + 1;
    };
    for (const f of fragen) {
        const a = antworten[f.id];
        if (a === undefined || a === null) continue;
        if (f.art === "skala") {
            let w = (a - 1) / 4;
            if (f.umgekehrt) w = 1 - w;
            add(f.dim, w);
        } else if (f.dim) {
            rahmen[f.dim] = f.optionen[a].wert;          // Rahmen-Wahl (Minuten, Tageszeit)
        } else {
            for (const [dim, w] of Object.entries(f.optionen[a].werte)) add(dim, w);
        }
    }
    const p = {};
    for (const dim of Object.keys(summe)) p[dim] = Math.round((100 * summe[dim]) / anzahl[dim]);
    return { p, rahmen };
}

function pol(wert, dim) {
    if (wert === undefined) return null;
    const [links, rechts] = POLE[dim];
    if (wert >= 60) return rechts;
    if (wert <= 40) return links;
    return "ausgeglichen";
}

/** Kanäle absteigend; „stark“ sind die, die nah am besten liegen. */
function kanalRangfolge(p) {
    const liste = Object.keys(KANAELE)
        .filter((k) => p[k] !== undefined)
        .map((k) => ({ id: k, wert: p[k], ...KANAELE[k] }))
        .sort((a, b) => b.wert - a.wert);
    const best = liste.length ? liste[0].wert : 0;
    for (const k of liste) k.stark = k.wert >= 55 && best - k.wert <= 12;
    return liste;
}

function kurzprofil(p, kanaele) {
    const stark = kanaele.filter((k) => k.stark);
    const teile = [];
    if (stark.length === 0) teile.push("Du nutzt keinen Zugang deutlich lieber als die anderen");
    else if (stark.length >= 3) teile.push("Du lernst über mehrere Zugänge ähnlich gut, am ehesten " + stark.slice(0, 2).map((k) => k.lang).join(" und "));
    else teile.push("Du lernst am liebsten " + stark.map((k) => k.lang).join(" und "));

    const b = pol(p.beispiel, "beispiel");
    if (b === "Beispiel zuerst") teile.push("brauchst erst ein konkretes Beispiel, dann die Regel");
    else if (b === "Theorie zuerst") teile.push("startest lieber mit Satz und Definition");

    const s = pol(p.schrittweise, "schrittweise");
    if (s === "Schritt für Schritt") teile.push("willst jeden Zwischenschritt sehen");
    else if (s === "Überblick zuerst") teile.push("brauchst zuerst das große Bild");

    const g = pol(p.allein, "allein");
    if (g === "allein") teile.push("arbeitest am besten allein");
    else if (g === "gemeinsam") teile.push("profitierst vom Lernen mit anderen");

    if (teile.length === 1) return teile[0] + ".";
    return teile.slice(0, -1).join(", ") + " und " + teile[teile.length - 1] + ".";
}

/** Hinweise, wie man Joni etwas erklären sollte (auch für den KI-Tutor gedacht). */
function erklaerHinweise(p, kanaele) {
    const h = [];
    const stark = new Set(kanaele.filter((k) => k.stark).map((k) => k.id));
    if (stark.has("visuell")) h.push("Mit einer Skizze, einem Graphen oder einer Tabelle anfangen und das Bild benennen (z. B. ε-Schlauch, Spinnweb-Diagramm).");
    if (stark.has("verbal")) h.push("Definitionen und Sätze wörtlich in der Notation des Skripts angeben und am Ende kurz schriftlich zusammenfassen.");
    if (stark.has("auditiv")) h.push("Im Gesprächston erklären, den Gedankengang laut ausformulieren und zwischendurch Rückfragen stellen.");
    if (stark.has("handelnd")) h.push("Früh eine kleine Aufgabe zum Selbstrechnen geben, statt lange am Stück zu erklären.");

    const b = pol(p.beispiel, "beispiel");
    if (b === "Beispiel zuerst") h.push("Erst ein konkretes Zahlenbeispiel, danach die allgemeine Aussage.");
    else if (b === "Theorie zuerst") h.push("Erst Satz und Voraussetzungen, danach Beispiele.");

    const s = pol(p.schrittweise, "schrittweise");
    if (s === "Schritt für Schritt") h.push("Jeden Zwischenschritt zeigen und kurz begründen, auch die naheliegenden.");
    else if (s === "Überblick zuerst") h.push("Erst in zwei, drei Sätzen sagen, wohin es geht, dann die Details.");

    if ((p.selbsterklaeren ?? 100) < 55) h.push("Nach jedem Schritt fragen: „Warum gilt das?“, statt die Begründung gleich mitzuliefern.");
    if ((p.abrufen ?? 100) < 55) h.push("Am Ende eine Kontrollfrage ohne Lösung stellen.");
    if (stark.size === 0) h.unshift("Abwechseln: Bild, Beispiel und genaue Definition, dann eine Aufgabe zum Selbstrechnen.");
    return h;
}

/** Konkrete Tipps zur Klausurvorbereitung, wichtigste zuerst. */
function klausurTipps(p, rahmen, kanaele) {
    const t = [];
    const niedrig = (dim) => p[dim] !== undefined && p[dim] < 55;
    const hoch = (dim) => p[dim] !== undefined && p[dim] >= 60;

    if (niedrig("abrufen")) t.push({ titel: "Abfragen statt durchlesen",
        text: "Mehrmaliges Lesen fühlt sich gut an, bringt aber wenig. Rechne Aufgaben ohne Blick auf die Lösung, nutze Karteikarten und mach mindestens eine Altklausur unter echter Zeit." });
    if (niedrig("verteilen")) t.push({ titel: "Verteilt statt am Stück",
        text: "Lieber jeden Tag 1–2 kurze Einheiten als ein langer Tag vor der Klausur. Jede Einheit beginnt mit 2–3 Aufgaben von den Vortagen." });
    if (niedrig("fehler")) t.push({ titel: "Fehlerliste führen",
        text: "Jede falsche Aufgabe kommt mit einem Satz „woran es lag“ auf eine Liste. Diese Aufgaben zwei bis drei Tage später ohne Hilfe nochmal rechnen." });
    if (niedrig("selbsterklaeren")) t.push({ titel: "Musterlösungen befragen",
        text: "Bei jedem Schritt einer Musterlösung kurz notieren, welche Definition oder welcher Satz ihn erlaubt. Danach die Aufgabe ohne Vorlage rechnen." });
    if (niedrig("selbsteinschaetzung")) t.push({ titel: "Ampel vor dem Lernen",
        text: "Zu jedem Thema eine Aufgabe kalt rechnen und grün, gelb oder rot markieren. Gelernt wird zuerst gelb, dann rot. Grün nur kurz wiederholen." });
    if (hoch("aufschieben")) t.push({ titel: "Kleiner Einstieg",
        text: "Feste Uhrzeit und eine Mini-Aufgabe als Start (5 Minuten, z. B. eine Karteikarte). Danach entscheidest du, ob du weitermachst – meistens tust du es." });
    if (hoch("pruefungsangst")) t.push({ titel: "Klausur proben",
        text: "Mindestens eine Probeklausur unter echten Bedingungen (Zeit, erlaubte Hilfsmittel, kein Handy). In der Klausur erst alles überfliegen und mit der leichtesten Aufgabe starten." });

    if (rahmen.fokus_minuten) {
        const m = rahmen.fokus_minuten;
        t.push({ titel: `Einheiten von ${m} Minuten`,
            text: `Plane Lernblöcke von etwa ${m} Minuten mit 5 Minuten Pause, nach drei Blöcken eine längere Pause.` });
    }
    if (rahmen.tageszeit) t.push({ titel: "Schweres in deine beste Zeit",
        text: `Neue Themen und Beweise ${rahmen.tageszeit === "nachts" ? "in die späten Stunden" : rahmen.tageszeit} lernen, Wiederholung und Karteikarten in die übrige Zeit legen.` });

    const stark = new Set(kanaele.filter((k) => k.stark).map((k) => k.id));
    if (stark.has("visuell")) t.push({ titel: "Skizzen ins Skript",
        text: "Zu jedem wichtigen Satz eine kleine Skizze an den Rand. Ist das Skript in der Klausur erlaubt, findest du Stellen darüber viel schneller wieder." });
    if (stark.has("verbal")) t.push({ titel: "Eigene Zusammenfassung",
        text: "Pro Kapitel eine Seite: Definitionen, Sätze, typische Aufgabentypen mit Lösungsrezept. Wenn Unterlagen erlaubt sind, ist das dein Register." });
    if (stark.has("auditiv")) t.push({ titel: "Laut erklären",
        text: "Erkläre Lösungswege laut, als würdest du sie jemandem beibringen. Wo du stockst, ist eine Lücke." });
    if (stark.has("handelnd")) t.push({ titel: "Aufgaben vor Theorie",
        text: "Pro Thema zuerst eine Aufgabe versuchen, dann gezielt nachlesen, was gefehlt hat. Generatoren im Lernzentrum liefern beliebig viele neue Aufgaben." });

    const g = pol(p.allein, "allein");
    if (g === "gemeinsam") t.push({ titel: "Lerngruppe nutzen",
        text: "Altklausur-Aufgaben aufteilen und sie euch gegenseitig erklären. Wer erklärt, lernt am meisten." });
    else if (g === "allein") t.push({ titel: "Allein, aber mit Rückmeldung",
        text: "Allein lernen ist gut – hol dir aber regelmäßig Rückmeldung, z. B. durch Aufgaben mit automatischem Check oder einen kurzen Austausch vor der Klausur." });

    return t;
}

/** Stärken: Gewohnheiten, die schon gut laufen. */
function staerken(p) {
    return Object.keys(GEWOHNHEITEN).filter((d) => (p[d] ?? 0) >= 70).map((d) => GEWOHNHEITEN[d]);
}

/** Alles zusammen – genau das wird gespeichert und als lerntyp.json heruntergeladen. */
function auswerten(antworten, fragen) {
    const { p, rahmen } = punkte(antworten, fragen);
    const kanaele = kanalRangfolge(p);
    return {
        format: "lerntyp-test",
        version: 1,
        erstellt: new Date().toISOString(),
        kurzprofil: kurzprofil(p, kanaele),
        profil: {
            kanaele: Object.fromEntries(kanaele.map((k) => [k.id, k.wert])),
            bevorzugte_kanaele: kanaele.filter((k) => k.stark).map((k) => k.id),
            zugang: {
                beispiel_zuerst: p.beispiel ?? null,
                schritt_fuer_schritt: p.schrittweise ?? null,
                allein: p.allein ?? null,
            },
            gewohnheiten: Object.fromEntries(Object.keys(GEWOHNHEITEN).map((d) => [d, p[d] ?? null])),
            rahmen: {
                fokus_minuten: rahmen.fokus_minuten ?? null,
                beste_tageszeit: rahmen.tageszeit ?? null,
                aufschieben: p.aufschieben ?? null,
                pruefungsangst: p.pruefungsangst ?? null,
            },
        },
        staerken: staerken(p),
        erklaer_hinweise: erklaerHinweise(p, kanaele),
        klausur_tipps: klausurTipps(p, rahmen, kanaele),
        antworten,
    };
}

if (typeof module !== "undefined") module.exports = { auswerten, punkte, KANAELE, GEWOHNHEITEN, POLE };
