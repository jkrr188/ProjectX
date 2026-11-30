# 🌀 MANDELBROT-ZOOM – eine unendlich detaillierte Form aus einer einzigen Formel: z = z² + c
# numpy rechnet, pygame zeigt an. Damit es flüssig bleibt, wird das nächste Bild in Streifen
# berechnet, während das aktuelle weiter hineinzoomt.
# Klick = dorthin zoomen · Leertaste = Pause · Der Zoom fliegt sonst automatisch durch schöne Stellen.

import numpy as np
import pygame

W, H = 560, 360            # Rechenauflösung
DW, DH = 820, 527          # Anzeigegröße
STRIPS = 8                 # das nächste Bild wird in 8 Streifen über 8 Frames berechnet
SPEED = 1.035              # Zoom pro Frame

pygame.init()
screen = pygame.display.set_mode((DW, DH))
pygame.display.set_caption("Mandelbrot-Zoom")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 26)

TARGETS = [(-0.743643887037151, 0.131825904205330), (-1.25066, 0.02012),
           (0.001643721971153, 0.822467633298876), (-0.7453, 0.1127)]
START = (-0.6, 0.0, 3.2)   # Mitte x, Mitte y, Breite


def max_iter_for(width):
    return int(110 + 55 * np.log10(3.2 / width + 1))


def compute_rows(view, y0, y1, max_iter):
    """Berechnet die Zeilen y0..y1 für den Ausschnitt view = (cx, cy, breite)."""
    cx, cy, w = view
    h = w * H / W
    x = np.linspace(cx - w / 2, cx + w / 2, W)
    y = np.linspace(cy - h / 2, cy + h / 2, H)[y0:y1]
    c = (x[None, :] + 1j * y[:, None]).ravel()
    result = np.zeros(c.size)
    # Abkürzung: Punkte im großen "Herz" und im Kreis links sind sicher innen
    q = (c.real - 0.25) ** 2 + c.imag ** 2
    inside = (q * (q + c.real - 0.25) <= 0.25 * c.imag ** 2) | ((c.real + 1) ** 2 + c.imag ** 2 <= 0.0625)
    live = np.flatnonzero(~inside)
    cl = c[live]
    z = np.zeros_like(cl)
    for i in range(max_iter):
        z = z * z + cl                                   # die ganze Formel
        mag = z.real * z.real + z.imag * z.imag
        escaped = mag > 16.0
        if escaped.any():
            # sanfte Farbübergänge statt harter Stufen
            result[live[escaped]] = np.maximum(i + 1 - np.log2(np.log2(mag[escaped]) / 2), 0.001)
            keep = ~escaped
            live, z, cl = live[keep], z[keep], cl[keep]
            if live.size == 0:
                break
    return result.reshape(y1 - y0, W)


def palette(n=600):
    t = np.linspace(0, 1, n)[:, None]
    return (255 * (0.5 + 0.5 * np.cos(6.28318 * (t + np.array([0.0, 0.12, 0.32]))))).astype(np.uint8)


PAL = palette()


class Picture:
    def __init__(self, view):
        self.view = view
        self.values = np.zeros((H, W))
        self.row = 0
        self.iters = max_iter_for(view[2])

    def step(self):
        """Ein Streifen weiter. True, wenn fertig."""
        y1 = min(H, self.row + H // STRIPS + 1)
        self.values[self.row:y1] = compute_rows(self.view, self.row, y1, self.iters)
        self.row = y1
        return self.row >= H


def predict(view, target, frames):
    cx, cy, w = view
    for _ in range(frames):
        cx += (target[0] - cx) * 0.05
        cy += (target[1] - cy) * 0.05
        w /= SPEED
    return cx, cy, w


def restart():
    global view, shown, job, target_i
    view = START
    shown = Picture(START)
    while not shown.step():
        pass
    job = Picture(predict(view, TARGETS[target_i % len(TARGETS)], STRIPS))


target_i = 0
restart()
shift, paused = 0.0, False

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            paused = not paused
        if event.type == pygame.MOUSEBUTTONDOWN:
            cx, cy, w = view
            mx, my = event.pos
            TARGETS.insert(target_i + 1, (cx + (mx / DW - 0.5) * w, cy + (my / DH - 0.5) * w * H / W))
            target_i += 1
            job = Picture(predict(view, TARGETS[target_i], STRIPS))

    target = TARGETS[target_i % len(TARGETS)]
    if not paused:
        cx, cy, w = view
        view = (cx + (target[0] - cx) * 0.05, cy + (target[1] - cy) * 0.05, w / SPEED)
        if view[2] < 3.2 / 4e5:            # Genauigkeit von float64 erreicht -> nächstes Ziel
            target_i += 1
            restart()
            continue

    # Im Hintergrund am nächsten Bild weiterrechnen
    if not paused or job.view != shown.view:
        if job.step():
            shown = job
            job = Picture(view if paused else predict(view, target, STRIPS))

    # Anzeigen: das fertige Bild passend zum aktuellen Ausschnitt vergrößern
    shift += 2.5
    idx = ((shown.values * 5 + shift) % len(PAL)).astype(np.int32)
    rgb = PAL[idx]
    rgb[shown.values == 0] = (4, 2, 14)
    surf = pygame.image.frombuffer(np.ascontiguousarray(rgb).tobytes(), (W, H), "RGB")
    icx, icy, iw = shown.view
    ih, h = iw * H / W, view[2] * H / W
    left = (view[0] - view[2] / 2 - (icx - iw / 2)) / iw * W
    top = (view[1] - h / 2 - (icy - ih / 2)) / ih * H
    rw = max(4.0, view[2] / iw * W)
    rect = pygame.Rect(int(left), int(top), int(rw), int(rw * H / W)).clip(surf.get_rect())
    if rect.width > 2 and rect.height > 2:
        screen.blit(pygame.transform.smoothscale(surf.subsurface(rect), (DW, DH)), (0, 0))

    info = f"Zoom {3.2 / view[2]:,.0f}x · {clock.get_fps():.0f} FPS · Klick = dorthin zoomen · Leertaste = Pause".replace(",", ".")
    screen.blit(font.render(info, True, (0, 0, 0)), (15, 13))
    screen.blit(font.render(info, True, (255, 255, 255)), (14, 12))
    pygame.display.flip()
    clock.tick(30)

pygame.quit()
