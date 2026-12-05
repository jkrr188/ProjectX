/* Fragebogen des Lerntyp-Tests.
 *
 * Zwei Fragearten:
 *   - "skala": Aussage, Antwort 1 (trifft gar nicht zu) bis 5 (trifft voll zu).
 *     `dim` ist die Dimension, `umgekehrt: true` dreht die Wertung.
 *   - "wahl":  Szenario mit Antwortmöglichkeiten. Jede Option trägt Werte 0…1
 *     in eine oder mehrere Dimensionen ein (`werte`).
 *
 * Dimensionen (siehe auswertung.js):
 *   Kanäle (je 0…100):  visuell, verbal, auditiv, handelnd
 *   Pole (0…100):       beispiel (100 = Beispiel zuerst, 0 = Theorie zuerst)
 *                       schrittweise (100 = Schritt für Schritt, 0 = Überblick zuerst)
 *                       allein (100 = allein, 0 = gemeinsam)
 *   Gewohnheiten:       abrufen, verteilen, selbsterklaeren, fehler, selbsteinschaetzung
 *   Rahmen:             aufschieben, pruefungsangst, fokus_minuten, tageszeit
 */

// Option einer Wahlfrage, die genau einen Kanal anspricht (die anderen bekommen 0).
function kanal(name, extra) {
    const werte = { visuell: 0, verbal: 0, auditiv: 0, handelnd: 0 };
    werte[name] = 1;
    return Object.assign(werte, extra || {});
}

const ABSCHNITTE = [
    { id: "wahrnehmen", titel: "Wie du Stoff aufnimmst" },
    { id: "zugang", titel: "Wie du an Neues herangehst" },
    { id: "gewohnheiten", titel: "Wie du gerade lernst" },
    { id: "rahmen", titel: "Wann und wie lange" },
];

const FRAGEN = [
    // --- Wahrnehmen: Kanäle -------------------------------------------------------------------
    { id: "v1", abschnitt: "wahrnehmen", art: "skala", dim: "visuell",
      text: "Eine Skizze oder ein Graph hilft mir mehr als ein Absatz Text." },
    { id: "t1", abschnitt: "wahrnehmen", art: "skala", dim: "verbal",
      text: "Ich verstehe einen Beweis am besten, wenn ich ihn sauber aufgeschrieben vor mir habe." },
    { id: "a1", abschnitt: "wahrnehmen", art: "skala", dim: "auditiv",
      text: "Ich verstehe Stoff besser, wenn ihn mir jemand erklärt, als wenn ich ihn selbst lese." },
    { id: "h1", abschnitt: "wahrnehmen", art: "skala", dim: "handelnd",
      text: "Ich verstehe etwas erst richtig, wenn ich selbst eine Aufgabe dazu gerechnet habe." },
    { id: "v2", abschnitt: "wahrnehmen", art: "skala", dim: "visuell",
      text: "Ich zeichne mir beim Lernen Diagramme, Pfeile oder Mindmaps." },
    { id: "t2", abschnitt: "wahrnehmen", art: "skala", dim: "verbal",
      text: "Ich schreibe mir Definitionen und Sätze in eigenen Worten heraus." },
    { id: "a2", abschnitt: "wahrnehmen", art: "skala", dim: "auditiv",
      text: "Ich spreche Lösungswege laut vor mich hin oder erkläre sie mir selbst." },
    { id: "h2", abschnitt: "wahrnehmen", art: "skala", dim: "handelnd",
      text: "Ich probiere lieber aus (Werte einsetzen, rechnen, programmieren), als lange zu lesen." },
    { id: "v3", abschnitt: "wahrnehmen", art: "skala", dim: "visuell",
      text: "Farben und Markierungen im Skript helfen mir, Dinge wiederzufinden und zu behalten." },
    { id: "a3", abschnitt: "wahrnehmen", art: "skala", dim: "auditiv",
      text: "Vorlesungsaufzeichnungen oder Lernvideos bringen mir mehr als das Skript." },
    { id: "h3", abschnitt: "wahrnehmen", art: "skala", dim: "handelnd",
      text: "Beim Lesen von Theorie ohne Aufgaben schweife ich schnell ab." },
    { id: "t3", abschnitt: "wahrnehmen", art: "skala", dim: "verbal",
      text: "Eine präzise schriftliche Definition ist mir lieber als eine anschauliche Erklärung." },
    { id: "w1", abschnitt: "wahrnehmen", art: "wahl",
      text: "Wie merkst du dir eine Definition wie die ε-N-Konvergenz am ehesten?",
      optionen: [
          { text: "Mit dem Bild vom ε-Schlauch, in dem die Folge ab einem N bleibt", werte: kanal("visuell") },
          { text: "Indem ich sie ein paarmal genau aufschreibe", werte: kanal("verbal") },
          { text: "Indem ich sie mir in eigenen Worten vorsage", werte: kanal("auditiv") },
          { text: "Indem ich sie an ein paar konkreten Folgen nachprüfe", werte: kanal("handelnd", { beispiel: 1 }) },
      ] },
    { id: "w2", abschnitt: "wahrnehmen", art: "wahl",
      text: "Du hängst bei einer Übungsaufgabe fest. Was machst du zuerst?",
      optionen: [
          { text: "Eine Skizze machen oder mir die Situation aufmalen", werte: kanal("visuell") },
          { text: "Im Skript die passende Definition und den Satz nachlesen", werte: kanal("verbal", { beispiel: 0 }) },
          { text: "Jemanden fragen oder ein Erklärvideo suchen", werte: kanal("auditiv", { allein: 0 }) },
          { text: "Ein einfacheres Beispiel durchrechnen", werte: kanal("handelnd", { beispiel: 1 }) },
      ] },

    // --- Zugang: Beispiel/Theorie, Schritt/Überblick, allein/gemeinsam ------------------------
    { id: "z1", abschnitt: "zugang", art: "skala", dim: "beispiel",
      text: "Ich will zuerst ein konkretes Beispiel sehen und dann die allgemeine Regel." },
    { id: "s1", abschnitt: "zugang", art: "skala", dim: "schrittweise", umgekehrt: true,
      text: "Ich brauche erst den Überblick, wohin ein Kapitel führt, bevor ich in Details gehe." },
    { id: "g1", abschnitt: "zugang", art: "skala", dim: "allein",
      text: "Ich lerne am liebsten allein und in Ruhe." },
    { id: "z2", abschnitt: "zugang", art: "skala", dim: "beispiel", umgekehrt: true,
      text: "Mit dem allgemeinen Satz anzufangen, finde ich angenehmer als mit Beispielen." },
    { id: "s2", abschnitt: "zugang", art: "skala", dim: "schrittweise",
      text: "Bei Lösungen will ich jeden Zwischenschritt sehen, auch die offensichtlichen." },
    { id: "g2", abschnitt: "zugang", art: "skala", dim: "allein", umgekehrt: true,
      text: "In einer Lerngruppe verstehe ich Dinge, die ich allein nicht verstanden hätte." },
    { id: "s3", abschnitt: "zugang", art: "skala", dim: "schrittweise", umgekehrt: true,
      text: "Oft macht es plötzlich „klick“ und ich verstehe ein ganzes Thema auf einmal." },
    { id: "s4", abschnitt: "zugang", art: "skala", dim: "schrittweise",
      text: "Ich arbeite ein Skript am liebsten Seite für Seite von vorne durch." },
    { id: "w3", abschnitt: "zugang", art: "wahl",
      text: "Du lernst ein neues Konvergenzkriterium für Reihen. Womit fängst du an?",
      optionen: [
          { text: "Mit einer Reihe, an der ich es gleich ausprobiere", werte: { beispiel: 1, handelnd: 1 } },
          { text: "Mit dem Satz, seinen Voraussetzungen und dem Beweis", werte: { beispiel: 0, verbal: 1 } },
          { text: "Mit einem Bild oder einer Idee, warum es funktioniert", werte: { schrittweise: 0, visuell: 1 } },
          { text: "Mit jemandem, der es mir an der Tafel erklärt", werte: { auditiv: 1, allein: 0 } },
      ] },

    // --- Gewohnheiten: was du beim Lernen gerade tust -----------------------------------------
    { id: "r1", abschnitt: "gewohnheiten", art: "skala", dim: "abrufen",
      text: "Ich teste mich selbst (Karteikarten, Aufgaben ohne Lösung), statt nur zu wiederholen." },
    { id: "r2", abschnitt: "gewohnheiten", art: "skala", dim: "abrufen", umgekehrt: true,
      text: "Zur Vorbereitung lese ich meine Notizen oder das Skript vor allem mehrmals durch." },
    { id: "r3", abschnitt: "gewohnheiten", art: "skala", dim: "abrufen",
      text: "Ich rechne Altklausuren unter Zeitdruck, bevor die Klausur ansteht." },
    { id: "d1", abschnitt: "gewohnheiten", art: "skala", dim: "verteilen", umgekehrt: true,
      text: "Richtig los geht es bei mir erst kurz vor der Klausur." },
    { id: "d2", abschnitt: "gewohnheiten", art: "skala", dim: "verteilen",
      text: "Ich wiederhole alten Stoff regelmäßig, auch wenn gerade etwas anderes dran ist." },
    { id: "e1", abschnitt: "gewohnheiten", art: "skala", dim: "selbsterklaeren",
      text: "Wenn ich eine Musterlösung lese, frage ich mich bei jedem Schritt, warum er gilt." },
    { id: "e2", abschnitt: "gewohnheiten", art: "skala", dim: "selbsterklaeren",
      text: "Anderen etwas zu erklären hilft mir selbst beim Verstehen." },
    { id: "f1", abschnitt: "gewohnheiten", art: "skala", dim: "fehler",
      text: "Nach einer falschen Aufgabe finde ich genau heraus, woran es lag." },
    { id: "f2", abschnitt: "gewohnheiten", art: "skala", dim: "fehler",
      text: "Aufgaben, die ich falsch hatte, rechne ich ein paar Tage später noch einmal." },
    { id: "m1", abschnitt: "gewohnheiten", art: "skala", dim: "selbsteinschaetzung", umgekehrt: true,
      text: "Vor einer Klausur weiß ich oft nicht genau, was ich schon kann und was nicht." },

    // --- Rahmen ------------------------------------------------------------------------------
    { id: "k1", abschnitt: "rahmen", art: "wahl", dim: "fokus_minuten",
      text: "Wie lange kannst du dich am Stück gut auf Mathe konzentrieren?",
      optionen: [
          { text: "etwa 15–20 Minuten", wert: 20 },
          { text: "etwa 25–30 Minuten", wert: 30 },
          { text: "etwa 45 Minuten", wert: 45 },
          { text: "eine Stunde oder länger", wert: 60 },
      ] },
    { id: "k2", abschnitt: "rahmen", art: "wahl", dim: "tageszeit",
      text: "Wann fällt dir schweres Denken (Beweise, neue Themen) am leichtesten?",
      optionen: [
          { text: "morgens", wert: "morgens" },
          { text: "mittags und nachmittags", wert: "nachmittags" },
          { text: "abends", wert: "abends" },
          { text: "nachts", wert: "nachts" },
      ] },
    { id: "k3", abschnitt: "rahmen", art: "skala", dim: "aufschieben",
      text: "Ich schiebe Lernen auf, obwohl ich weiß, dass ich anfangen sollte." },
    { id: "k4", abschnitt: "rahmen", art: "skala", dim: "pruefungsangst",
      text: "In Prüfungen blockiere ich manchmal, obwohl ich den Stoff eigentlich kann." },
    { id: "k5", abschnitt: "rahmen", art: "skala", dim: "aufschieben",
      text: "Wenn eine Aufgabe groß wirkt, fange ich lieber mit etwas Leichterem an und komme nicht zurück." },
];

const SKALA = ["trifft gar nicht zu", "trifft eher nicht zu", "teils, teils", "trifft eher zu", "trifft voll zu"];
