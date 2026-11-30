# 🚀 SPACE SHOOTER – ein komplettes Spiel in Python, das direkt im Browser läuft (pygame)
# Steuerung: ← → / A D bewegen · Leertaste schießen · oder Maus/Finger gedrückt halten
# Sammle die gelben 3x-Kreise für Dreifachschuss. R = Neustart nach Game Over.

import math
import random

import pygame

W, H = 760, 520
pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Space Shooter")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 30)
big = pygame.font.Font(None, 84)

# ---------- Hintergrund: drei Ebenen Sterne (Parallax) ----------
stars = [[random.uniform(0, W), random.uniform(0, H), random.choice((1, 2, 3))] for _ in range(160)]


def draw_stars(speed):
    for s in stars:
        s[1] += s[2] * speed
        if s[1] > H:
            s[0], s[1] = random.uniform(0, W), 0
        c = 70 + s[2] * 55
        pygame.draw.line(screen, (c, c, min(255, c + 40)), (s[0], s[1]), (s[0], s[1] + s[2] * speed * 0.8), s[2] // 2 + 1)


# ---------- Partikel für Explosionen und Triebwerk ----------
particles = []


def explode(x, y, color, n=36, power=6):
    for _ in range(n):
        a = random.uniform(0, math.tau)
        s = random.uniform(1, power)
        particles.append([x, y, math.cos(a) * s, math.sin(a) * s, random.uniform(0.6, 1.0), color])


def update_particles():
    for p in particles[:]:
        p[0] += p[2]
        p[1] += p[3]
        p[2] *= 0.96
        p[3] *= 0.96
        p[4] -= 0.025
        if p[4] <= 0:
            particles.remove(p)
            continue
        r = max(1, int(4 * p[4]))
        col = [min(255, int(c * (0.4 + p[4]))) for c in p[5]]
        pygame.draw.circle(screen, col, (int(p[0]), int(p[1])), r)


# ---------- Spielobjekte ----------
def reset():
    global player, bullets, enemies, enemy_bullets, powerups, score, lives, wave, shake, triple, game_over, cooldown, invul
    player = pygame.Vector2(W / 2, H - 70)
    bullets, enemies, enemy_bullets, powerups = [], [], [], []
    score, lives, wave, shake, triple, cooldown, invul = 0, 3, 0, 0, 0, 0, 90
    game_over = False
    particles.clear()


def spawn_wave():
    global wave
    wave += 1
    kind = wave % 3
    for i in range(6 + wave):
        enemies.append({
            "x": W / 2, "y": -40 - i * 38, "t": i * 0.35, "kind": kind,
            "hp": 1 + wave // 3, "color": [(255, 80, 120), (120, 220, 255), (255, 200, 60)][kind],
            "amp": random.uniform(180, 300), "speed": 0.9 + wave * 0.13,
        })


def draw_ship(x, y, flame):
    pts = [(x, y - 22), (x - 18, y + 16), (x - 6, y + 10), (x + 6, y + 10), (x + 18, y + 16)]
    for i in range(3):                                   # Triebwerksflamme
        fy = y + 14 + random.uniform(4, 14) * flame
        pygame.draw.polygon(screen, [(255, 120, 40), (255, 200, 80), (255, 255, 200)][i],
                            [(x - 6 + i * 2, y + 10), (x + 6 - i * 2, y + 10), (x, fy + 6 - i * 4)])
    pygame.draw.polygon(screen, (230, 240, 255), pts)
    pygame.draw.polygon(screen, (60, 200, 255), [(x, y - 10), (x - 5, y + 4), (x + 5, y + 4)])


def draw_enemy(e):
    x, y, c = e["x"], e["y"], e["color"]
    pulse = 1 + 0.12 * math.sin(pygame.time.get_ticks() * 0.01 + e["t"])
    r = 15 * pulse
    if e["kind"] == 0:
        pygame.draw.polygon(screen, c, [(x, y + r), (x - r, y - r * 0.6), (x, y - r * 0.2), (x + r, y - r * 0.6)])
    elif e["kind"] == 1:
        pygame.draw.circle(screen, c, (int(x), int(y)), int(r * 0.8))
        pygame.draw.circle(screen, (255, 255, 255), (int(x), int(y)), int(r * 0.35))
    else:
        pts = [(x + math.cos(a) * r, y + math.sin(a) * r) for a in [i * math.tau / 6 + pygame.time.get_ticks() * 0.003 for i in range(6)]]
        pygame.draw.polygon(screen, c, pts)


reset()
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r and game_over:
            reset()
        if event.type == pygame.MOUSEBUTTONDOWN and game_over:
            reset()

    keys = pygame.key.get_pressed()
    mouse_down = pygame.mouse.get_pressed()[0]
    shooting = keys[pygame.K_SPACE] or mouse_down
    shake *= 0.85

    if not game_over:
        # Bewegung (Tastatur oder Maus/Finger)
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        player.x += dx * 7
        if mouse_down:
            player.x += (pygame.mouse.get_pos()[0] - player.x) * 0.2
        player.x = max(24, min(W - 24, player.x))

        cooldown -= 1
        if shooting and cooldown <= 0:
            cooldown = 7
            spread = (-0.25, 0, 0.25) if triple > 0 else (0,)
            for s in spread:
                bullets.append([player.x, player.y - 22, s * 6, -11])
        triple = max(0, triple - 1)
        invul = max(0, invul - 1)

        if not enemies:
            spawn_wave()

        for e in enemies[:]:
            e["t"] += 0.016 * e["speed"]
            e["y"] += e["speed"]
            e["x"] = W / 2 + math.sin(e["t"] * 2 + e["kind"]) * e["amp"] * (0.6 if e["kind"] == 1 else 1)
            if random.random() < 0.0012 + wave * 0.0009 and e["y"] > 0:
                ang = math.atan2(player.y - e["y"], player.x - e["x"])
                enemy_bullets.append([e["x"], e["y"], math.cos(ang) * 4.5, math.sin(ang) * 4.5])
            if e["y"] > H + 40:
                enemies.remove(e)
            elif abs(e["x"] - player.x) < 26 and abs(e["y"] - player.y) < 26 and not invul:
                enemies.remove(e)
                explode(e["x"], e["y"], e["color"])
                lives -= 1
                shake, invul = 18, 120

        for b in bullets[:]:
            b[0] += b[2]
            b[1] += b[3]
            if b[1] < -20:
                bullets.remove(b)
                continue
            for e in enemies:
                if abs(e["x"] - b[0]) < 18 and abs(e["y"] - b[1]) < 18:
                    e["hp"] -= 1
                    if b in bullets:
                        bullets.remove(b)
                    explode(b[0], b[1], (255, 255, 255), 6, 3)
                    if e["hp"] <= 0:
                        enemies.remove(e)
                        explode(e["x"], e["y"], e["color"])
                        score += 100
                        shake = max(shake, 6)
                        if random.random() < 0.12:
                            powerups.append([e["x"], e["y"]])
                    break

        for b in enemy_bullets[:]:
            b[0] += b[2]
            b[1] += b[3]
            if not (0 < b[1] < H and 0 < b[0] < W):
                enemy_bullets.remove(b)
            elif abs(b[0] - player.x) < 14 and abs(b[1] - player.y) < 16 and not invul:
                enemy_bullets.remove(b)
                explode(player.x, player.y, (120, 200, 255), 20, 4)
                lives -= 1
                shake, invul = 14, 120

        for p in powerups[:]:
            p[1] += 2.2
            if abs(p[0] - player.x) < 24 and abs(p[1] - player.y) < 24:
                powerups.remove(p)
                triple = 60 * 8
                explode(p[0], p[1], (255, 230, 80), 24, 4)
            elif p[1] > H:
                powerups.remove(p)

        if lives <= 0:
            game_over = True
            explode(player.x, player.y, (255, 160, 60), 120, 10)
            print(f"Game Over – Punkte: {score}, Welle {wave}")

    # ---------- Zeichnen ----------
    screen.fill((6, 4, 18))
    draw_stars(4 if not game_over else 1)
    update_particles()
    for b in bullets:
        pygame.draw.line(screen, (120, 255, 220), (b[0], b[1]), (b[0] - b[2], b[1] + 12), 4)
    for b in enemy_bullets:
        pygame.draw.circle(screen, (255, 90, 140), (int(b[0]), int(b[1])), 5)
        pygame.draw.circle(screen, (255, 220, 235), (int(b[0]), int(b[1])), 2)
    for p in powerups:
        pygame.draw.circle(screen, (255, 220, 60), (int(p[0]), int(p[1])), 12, 3)
        screen.blit(font.render("3x", True, (255, 230, 120)), (p[0] - 12, p[1] - 9))
    for e in enemies:
        draw_enemy(e)
    if not game_over and (invul // 6) % 2 == 0:          # blinkt, solange unverwundbar
        draw_ship(player.x, player.y, 1.0 + (0.5 if shooting else 0))

    screen.blit(font.render(f"PUNKTE {score}", True, (255, 255, 255)), (16, 14))
    screen.blit(font.render(f"WELLE {wave}", True, (160, 200, 255)), (16, 42))
    for i in range(lives):
        pygame.draw.polygon(screen, (255, 90, 120), [(W - 30 - i * 30, 22), (W - 42 - i * 30, 36), (W - 18 - i * 30, 36)])
    if triple:
        screen.blit(font.render("DREIFACHSCHUSS", True, (255, 220, 80)), (W / 2 - 90, 14))
    if game_over:
        text = big.render("GAME OVER", True, (255, 80, 140))
        screen.blit(text, text.get_rect(center=(W / 2, H / 2 - 20)))
        sub = font.render(f"{score} Punkte · R oder Klick für Neustart", True, (230, 230, 255))
        screen.blit(sub, sub.get_rect(center=(W / 2, H / 2 + 36)))

    # Screen-Shake: das ganze Bild kurz verschieben
    if shake > 0.5:
        frame = screen.copy()
        screen.fill((6, 4, 18))
        screen.blit(frame, (random.uniform(-shake, shake), random.uniform(-shake, shake)))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
