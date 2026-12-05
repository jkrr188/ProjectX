"""Exakte lineare Algebra mit Rechenweg (alles mit Brüchen, keine Rundungsfehler).

Jede Funktion gibt neben dem Ergebnis die Schritte zurück – als Liste von
{"text": "...", "tex": "..."}; die Web-App zeigt sie Schritt für Schritt an.
"""

from __future__ import annotations

from fractions import Fraction

from lernlib.form import tex_matrix, tex_zahl

Matrix = list[list[Fraction]]


def M(rows) -> Matrix:
    return [[Fraction(v) for v in row] for row in rows]


def kopie(A: Matrix) -> Matrix:
    return [row[:] for row in A]


def einheit(n: int) -> Matrix:
    return [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]


def mult(A: Matrix, B: Matrix) -> Matrix:
    return [[sum((A[i][k] * B[k][j] for k in range(len(B))), Fraction(0)) for j in range(len(B[0]))] for i in range(len(A))]


def transponiert(A: Matrix) -> Matrix:
    return [list(col) for col in zip(*A)]


def _faktor_tex(f: Fraction) -> str:
    return tex_zahl(f) if f.denominator == 1 else f"\\left({tex_zahl(f)}\\right)"


def _op_tex(kind, i, j=None, f=None) -> str:
    """Zeilenoperation als LaTeX, z. B. 'Z_2 \\leftarrow Z_2 - 3 Z_1'."""
    if kind == "tausch":
        return f"Z_{{{i + 1}}} \\leftrightarrow Z_{{{j + 1}}}"
    if kind == "mal":
        return f"Z_{{{i + 1}}} \\leftarrow {_faktor_tex(f)} \\cdot Z_{{{i + 1}}}"
    sign = "-" if f > 0 else "+"
    a = abs(f)
    fac = "" if a == 1 else _faktor_tex(a) + r"\,"
    return f"Z_{{{i + 1}}} \\leftarrow Z_{{{i + 1}}} {sign} {fac}Z_{{{j + 1}}}"


def zeilenstufenform(A: Matrix, aug: int | None = None, reduziert: bool = False):
    """Gauß (bzw. Gauß-Jordan bei reduziert=True) mit allen Zeilenoperationen.

    aug: Anzahl der Koeffizientenspalten (für [A|b]); Pivots werden nur dort gesucht.
    Rückgabe: (Ergebnismatrix, Schritte, Pivotspalten, Anzahl Zeilentausche)
    """
    A = kopie(A)
    rows, cols = len(A), len(A[0])
    pcols = aug if aug is not None else cols
    schritte = [{"text": "Start", "tex": tex_matrix(A, aug)}]
    pivots, swaps, r = [], 0, 0
    for c in range(pcols):
        if r >= rows:
            break
        p = next((i for i in range(r, rows) if A[i][c] != 0), None)
        if p is None:
            continue
        if p != r:
            A[r], A[p] = A[p], A[r]
            swaps += 1
            schritte.append({"text": f"Zeilen {r + 1} und {p + 1} tauschen (Pivot ≠ 0)", "tex": _op_tex("tausch", r, p) + r"\quad " + tex_matrix(A, aug)})
        if reduziert and A[r][c] != 1:
            f = 1 / A[r][c]
            A[r] = [v * f for v in A[r]]
            schritte.append({"text": f"Zeile {r + 1} normieren", "tex": _op_tex("mal", r, f=f) + r"\quad " + tex_matrix(A, aug)})
        ops = []
        targets = range(rows) if reduziert else range(r + 1, rows)
        for i in targets:
            if i == r or A[i][c] == 0:
                continue
            f = A[i][c] / A[r][c]
            A[i] = [a - f * b for a, b in zip(A[i], A[r])]
            ops.append(_op_tex("add", i, r, f))
        if ops:
            schritte.append({"text": f"Spalte {c + 1} unterhalb{' und oberhalb' if reduziert else ''} des Pivots eliminieren",
                             "tex": r",\ ".join(ops) + r"\quad " + tex_matrix(A, aug)})
        pivots.append(c)
        r += 1
    return A, schritte, pivots, swaps


def rang(A: Matrix) -> int:
    return len(zeilenstufenform(A)[2])


def lgs_loesen(A: Matrix, b: list):
    """Löst Ax = b mit Gauß-Jordan. Rückgabe (art, lösung, schritte) mit art in eindeutig/keine/unendlich."""
    n = len(A[0])
    Ab = [row + [Fraction(bi)] for row, bi in zip(kopie(A), b)]
    R, schritte, pivots, _ = zeilenstufenform(Ab, aug=n, reduziert=True)
    for row in R:
        if all(v == 0 for v in row[:n]) and row[n] != 0:
            schritte.append({"text": "Widerspruch: Zeile 0 = c mit c ≠ 0 → keine Lösung", "tex": ""})
            return "keine", None, schritte
    if len(pivots) < n:
        frei = [j for j in range(n) if j not in pivots]
        schritte.append({"text": f"{len(frei)} freie Variable(n) → unendlich viele Lösungen", "tex": ""})
        return "unendlich", None, schritte
    x = [R[i][n] for i in range(n)]
    schritte.append({"text": "Lösung ablesen", "tex": "x = " + tex_matrix([[v] for v in x])})
    return "eindeutig", x, schritte


def det(A: Matrix) -> Fraction:
    R, _, pivots, swaps = zeilenstufenform(A)
    if len(pivots) < len(A):
        return Fraction(0)
    d = Fraction(1)
    for i in range(len(A)):
        d *= R[i][i]
    return -d if swaps % 2 else d


def det_schritte(A: Matrix):
    """Determinante mit Rechenweg: 2×2 direkt, 3×3 mit Sarrus, sonst Gauß."""
    n = len(A)
    if n == 2:
        (a, b), (c, d) = A
        val = a * d - b * c
        return val, [{"text": "2×2: ad − bc", "tex": f"{tex_zahl(a)}\\cdot{_faktor_tex(d)} - {_faktor_tex(b)}\\cdot{_faktor_tex(c)} = {tex_zahl(val)}"}]
    if n == 3:
        a = A
        plus = [a[0][0] * a[1][1] * a[2][2], a[0][1] * a[1][2] * a[2][0], a[0][2] * a[1][0] * a[2][1]]
        minus = [a[0][2] * a[1][1] * a[2][0], a[0][0] * a[1][2] * a[2][1], a[0][1] * a[1][0] * a[2][2]]
        val = sum(plus) - sum(minus)
        return val, [
            {"text": "Regel von Sarrus: Hauptdiagonalen", "tex": " + ".join(_faktor_tex(v) for v in plus) + f" = {tex_zahl(sum(plus))}"},
            {"text": "Nebendiagonalen", "tex": " + ".join(_faktor_tex(v) for v in minus) + f" = {tex_zahl(sum(minus))}"},
            {"text": "Differenz", "tex": f"\\det A = {tex_zahl(sum(plus))} - {_faktor_tex(sum(minus))} = {tex_zahl(val)}"},
        ]
    R, schritte, pivots, swaps = zeilenstufenform(A)
    val = det(A)
    diag = " \\cdot ".join(_faktor_tex(R[i][i]) for i in range(n))
    schritte.append({"text": f"Produkt der Diagonale{', Vorzeichen wegen ' + str(swaps) + ' Tausch(en)' if swaps else ''}",
                     "tex": f"\\det A = {'(-1)^{' + str(swaps) + '}' if swaps else ''}{diag} = {tex_zahl(val)}"})
    return val, schritte


def inverse(A: Matrix):
    """Inverse mit Gauß-Jordan auf [A | E]. Rückgabe (A⁻¹ oder None, schritte)."""
    n = len(A)
    AE = [row + e for row, e in zip(kopie(A), einheit(n))]
    R, schritte, pivots, _ = zeilenstufenform(AE, aug=n, reduziert=True)
    if len(pivots) < n:
        schritte.append({"text": "Links entsteht keine Einheitsmatrix → A ist nicht invertierbar", "tex": ""})
        return None, schritte
    inv = [row[n:] for row in R]
    schritte.append({"text": "Rechts steht jetzt die Inverse", "tex": "A^{-1} = " + tex_matrix(inv)})
    return inv, schritte


def lu(A: Matrix):
    """LU-Zerlegung ohne Pivotsuche (Doolittle). Rückgabe (L, U, schritte) oder (None, None, schritte)."""
    n = len(A)
    U = kopie(A)
    L = einheit(n)
    schritte = [{"text": "Start: U = A, L = E", "tex": "U = " + tex_matrix(U)}]
    for c in range(n):
        if U[c][c] == 0:
            schritte.append({"text": f"Pivot u_{c + 1}{c + 1} = 0 → ohne Zeilentausch keine LU-Zerlegung", "tex": ""})
            return None, None, schritte
        ops = []
        for i in range(c + 1, n):
            f = U[i][c] / U[c][c]
            L[i][c] = f
            if f:
                U[i] = [a - f * b for a, b in zip(U[i], U[c])]
                ops.append(f"l_{{{i + 1}{c + 1}}} = {tex_zahl(f)}")
        if ops:
            schritte.append({"text": f"Spalte {c + 1} eliminieren, Faktoren wandern nach L", "tex": ",\\ ".join(ops) + r"\quad U = " + tex_matrix(U)})
    schritte.append({"text": "Ergebnis", "tex": "L = " + tex_matrix(L) + r",\quad U = " + tex_matrix(U)})
    return L, U, schritte


def kern_basis(A: Matrix):
    """Basis des Kerns (Lösungen von Ax = 0)."""
    n = len(A[0])
    R, _, pivots, _ = zeilenstufenform(A, reduziert=True)
    frei = [j for j in range(n) if j not in pivots]
    basis = []
    for f in frei:
        v = [Fraction(0)] * n
        v[f] = Fraction(1)
        for i, p in enumerate(pivots):
            v[p] = -R[i][f]
        basis.append(v)
    return basis


def norm_inf(A: Matrix) -> Fraction:
    """Zeilensummennorm ||A||_∞."""
    return max(sum(abs(v) for v in row) for row in A)


def norm_1(A: Matrix) -> Fraction:
    """Spaltensummennorm ||A||_1."""
    return norm_inf(transponiert(A))


def kondition_inf(A: Matrix):
    inv, _ = inverse(A)
    return None if inv is None else norm_inf(A) * norm_inf(inv)
