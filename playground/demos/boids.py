# 🐦 VOGELSCHWARM – 400 "Boids" mit nur drei Regeln, berechnet mit numpy, gezeichnet mit pygame
#   1. Abstand halten  2. In dieselbe Richtung fliegen  3. Zur Gruppe hin
# Aus diesen drei Regeln entsteht von selbst ein Schwarm – wie bei echten Staren.
# Maus bewegen = Raubvogel (alle fliehen) · gedrückt halten = Futter (alle kommen) · Leertaste = Wind

import math

import numpy as np
import pygame

W, H = 820, 540
N = 400
pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Vogelschwarm")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 24)
trail = pygame.Surface((W, H), pygame.SRCALPHA)

rng = np.random.default_rng()
pos = rng.uniform((0, 0), (W, H), (N, 2))
vel = rng.normal(0, 1, (N, 2)) * 2.5

MAX_SPEED, MIN_SPEED = 4.2, 2.0
VIEW, CLOSE = 46.0, 16.0


def limit(v, lo, hi):
    speed = np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
    return v / speed * np.clip(speed, lo, hi)


def hsv(h):
    """Farbe aus Flugrichtung: jeder Winkel bekommt eine eigene Farbe."""
    c = pygame.Color(0)
    c.hsva = (h % 360, 75, 100, 100)
    return c


wind = 0.0
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            wind = 1.0

    # ---------- Die drei Regeln, für alle Vögel gleichzeitig ----------
    diff = pos[None, :, :] - pos[:, None, :]              # Abstand jedes Vogels zu jedem anderen
    diff = (diff + (W / 2, H / 2)) % (W, H) - (W / 2, H / 2)   # Rand "umklappen"
    dist = np.hypot(diff[..., 0], diff[..., 1]) + np.eye(N) * 1e6
    near = dist < VIEW
    count = near.sum(1, keepdims=True) + 1e-9

    cohesion = (diff * near[..., None]).sum(1) / count * 0.006
    alignment = ((vel[None, :, :] * near[..., None]).sum(1) / count - vel) * 0.06
    too_close = dist < CLOSE
    separation = -(diff * too_close[..., None] / (dist[..., None] ** 2)).sum(1) * 2.2

    acc = cohesion * (count > 0.5) + alignment * (count > 0.5) + separation

    # Maus: Raubvogel oder Futter
    mx, my = pygame.mouse.get_pos()
    to_mouse = np.array([mx, my]) - pos
    d_mouse = np.hypot(to_mouse[:, 0], to_mouse[:, 1])[:, None] + 1e-9
    if pygame.mouse.get_pressed()[0]:
        acc += to_mouse / d_mouse * 0.25
    elif pygame.mouse.get_focused():
        scared = d_mouse < 110
        acc -= to_mouse / d_mouse * scared * 1.6

    wind *= 0.97
    acc[:, 0] += wind * 0.6

    vel = limit(vel + acc, MIN_SPEED, MAX_SPEED)
    pos = (pos + vel) % (W, H)

    # ---------- Zeichnen: Spuren verblassen lassen, dann Dreiecke ----------
    trail.fill((8, 10, 24, 46))
    screen.blit(trail, (0, 0))
    angles = np.degrees(np.arctan2(vel[:, 1], vel[:, 0]))
    for (x, y), (vx, vy), a in zip(pos, vel, angles):
        s = math.hypot(vx, vy) + 1e-9
        ux, uy = vx / s, vy / s
        tip = (x + ux * 9, y + uy * 9)
        left = (x - ux * 5 - uy * 4, y - uy * 5 + ux * 4)
        right = (x - ux * 5 + uy * 4, y - uy * 5 - ux * 4)
        pygame.draw.polygon(screen, hsv(a + 200), (tip, left, right))

    if pygame.mouse.get_focused():
        color = (120, 255, 160) if pygame.mouse.get_pressed()[0] else (255, 90, 90)
        pygame.draw.circle(screen, color, (mx, my), 110 if color[0] == 255 else 14, 1)

    screen.blit(font.render(f"{N} Vögel · {clock.get_fps():.0f} FPS · Maus = Raubvogel · Klick = Futter · Leertaste = Wind",
                            True, (200, 210, 255)), (14, 12))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
