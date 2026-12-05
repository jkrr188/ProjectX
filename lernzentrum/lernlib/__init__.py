"""lernlib – die Lern-Bibliothek des Lernzentrums.

Alles, was Mathe, Logik und Code exakt erledigt, liegt hier. Die Web-App und
die lokale KI (als Werkzeuge) benutzen dieselben Funktionen:

    linalg      exakte lineare Algebra mit Rechenweg (Gauß, det, Inverse, LU …)
    numerik     Gleitkomma, Newton, Bisektion, Interpolation, Kondition …
    analysis    Ableitungen, Grenzwerte, Reihen, Taylor, Integrale (sympy)
    automaten   DFA/NFA, Regex, Potenzmengenkonstruktion, Minimierung, Äquivalenz
    c_lab       C kompilieren und mit AddressSanitizer testen
    pruefen     Antworten prüfen (Zahlen, Brüche, Matrizen, Terme, Automaten …)
    aufgaben    Register aller Aufgaben-Generatoren
    material    Skripte/Sheets verwalten, Text extrahieren, durchsuchen
    srs         Karteikarten mit Wiederholung im Abstand (SM-2) und Fortschritt
    ki          lokale KI (Ollama) mit Werkzeugen
"""

from lernlib import aufgaben  # noqa: F401  (registriert alle Generatoren)
