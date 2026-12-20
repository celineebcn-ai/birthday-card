"""an ASCII birthday card: sealed envelope -> 3D cake, foreworks and confetti.

install: pip install pygame numpy 
run:    python birthday_card.py
keys:    click/ space = open   R = replay   F = fullscreen   ESC = quit 
"""

import math 
import random
import sys

import numpy as np 
import pygame 

CW, CH = 8, 12
COLS, ROWS = 120, 64
W, H = COLS * CW, ROWS * CH
FPS = 30 
PHRASE = "HAPPY BIRTHDAY!"
DENSE = "$&8B#@%Q0"
SYMBOLS = "{}[]()|/\\<>=+~-;:"


ROSE, BLUSH, IVORY = (232, 92, 148), (255, 170, 205), (255,236, 228)
GOLD, LILAC, DIM = (255, 200, 112), (190,140, 235), (120, 105, 125)


def ease(x): 
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)

def shade(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


class Canvas:
    """A grid of colored characters, drawn with a soft glow."""

    def __init__(self):
        self.font = pygame.font.SysFont("consolas,menlo,dejavuesansmono,couriernew", 12, bold=True)
        self.cache = {}
        self.cells = {}


    def put(self, col, row, ch, color):
        col, row = int(col), int(row)
        if 0 <= col < COLS and 0 <= row < ROWS and ch != " ":
            self.cells[col, row] = (ch, color)


    def text(self, row, string, color):
        left = (COLS - len(string)) // 2 
        for i, ch in enumerate(string):
            self.put(left + i, row, ch, color)


    def glyph(self, ch, color):
        key = (ch, color[0] >> 3, color[1] >> 3, color[2] >> 3)
        if key not in self.cache:
            self.cache[key] = self.font.render(ch, True, color)
        return self.cache[key]


    def draw(self, screen):
        screen.fill((5, 3, 8))
        screen.blits([(self.glyph(ch, color), (c * CW, r * CH)) 
                      for (c,r), (ch, color) in self.cells.items()])   
        for factor, strength in ((4, 120), (12, 130)):
            small = pygame.transform.smoothscale(screen, (W // factor, H // factor))
            glow = pygame.transform.smoothscale(small, (W, H))
            glow.fill((strength,) * 3, special_flags=pygame.BLEND_MULT)
            screen.blit(glow, (0, 0), special_flags=pygame.BLEND_ADD)
        self.cells = {}    


        
class Stars:
    def __init__(self):
        rng = random.Random(7)
        self.items = [(rng.randrange(COLS), rng.randrange(ROWS), rng.uniform(0, 6),
                       rng.uniform(0.6, 2.2)) for _ in range(170)]                   


    def draw(self, cv, t):
        for col, row, phase, speed in self.items:
            level = 0.5 + 0.5 * math.sin(t * speed + phase)
            cv.put(col, row, "." if level < 0.7 else "+" if level < 0.92 else "*",
                   shade(DIM, 0.3 + level * 0.8))



EW, EH = 78, 36
EX, EY = (COLS - EW) // 2, 16


def envelope_cells(opening, t):
    """Yield (col, row, char, color) for the envelope, flap opened by 0..1."""
    flap = 1 - 2 * ease(opening)
    depth = flap * EH * 0.56 
    tick = int(t * 3) 
    for row in range(int(min(0, depth)), EH):
        for col in range(EW):
            u = col / (EW - 1) * 2 - 1 
            v = row / (EH - 1)
            seed = (col * 73 + row * 151) % 997
            noise = seed + (tick if seed % 11 == 0 else 0)
            edge = depth * (1 - abs(u))
            in_flap = min(0, edge) <= row <= max(0, edge) and abs(depth) > 1
            if in_flap:
                if abs(row - edge) < 1.1:
                    ch, color = ("\\" if (u < 0) == (flap > 0) else "/"), IVORY
                else:
                    ch = DENSE[noise % len(DENSE)]  
                    color = shade (IVORY if flap > 0 else BLUSH, 0.42 + 0.2 * abs(row / depth))    
            elif row < 0:
                continue 
            elif col in (0, EW - 1) or row == EH - 1 or row == 0:
                ch, color = ("|" if col in (0, EW - 1) else "="), shade(IVORY, 0.85)
            elif v > 1 -(1 - abs(u)) * 0.6:
                ch, color = SYMBOLS[noise % len(SYMBOLS)], shade(BLUSH, 0.3 + v * 0.35)
            elif abs(u) > v * 0.85:
                ch, color = SYMBOLS[noise % len(SYMBOLS)], shade(LILAC, 0.25 + abs(u) * 0.3)
            else: 
                light = ease(opening) * max(0, 1 - math.hypot(u * 1.3, v - 0.2))
                ch = DENSE[noise % len(DENSE)] if light > 0.25 else "."
                color = shade(GOLD, 0.2 + light * 1.2)
            yield EX + col, EY + row, ch, color


def draw_seal(cv, t):
    """A heart-shaped wax seal on the tip of the flip."""  
    cx, cy = COLS // 2, EY + int(EH * 0.56)
    beat = 1 + 0.07 * math.sin(t * 4)
    for dy in range(-5, 6):
        for dx in range(-9, 10):
            x, y = dx / (7 * beat), -dy / (4.2 * beat) 
            value = (x * x + y * y - 1) ** 3 - x * x * y ** 3
            if value <= 0:
                cv.put(cx + dx, cy + dy, PHRASE.replace(" ", "*")[(dx + dy * 3) % len(PHRASE)], 
                       shade(ROSE, 1.15 - 0.04 * (dx + dy + 6)))
            elif value < 0.35:
                cv.cells.pop((cx + dx, cy + dy), None)



SPONGE, TOPPING, FROSTING, EDGE, PEARL, PLATE, CANDLE = range(7)


class Cake:
    CANDLES = [(0.46 * math.cos(a), 0.46 * math.sin(a)) for a in np.linspace(0, math.tau, 6)[:-1]]
    TOP = 1.46

    def __init__(self):
        rng = np.random.default_rng(3)
        parts = [] 

        def add(points, normals, color, kind):
            colors = np.broadcast_to(np.array(color, float), points.shape)
            parts.append((points, normals, colors, np.full(len(points), kind)))

        def around(a, radius, y):
            return np.stack([radius * np.cos(a), y + 0 * a, radius * np.sin(a)], 1) 

        def cylinder(n, radius, y0, y1, color, kind, cx=0.0, cz=0.0):
            a, y = rng.uniform(0, math.tau, n), rng.uniform(y0, y1, n)
            add(around(a, radius, y) + [cx, 0, cz], around(a, 1, 0), color, kind)

        def disc(n, radius, y, color, kind):
            a, r = rng.uniform(0, math.tau, n), radius * np.sqrt(rng.uniform(0, 1, n))
            add(around(a, r, y), np.tile([0.0, 1.0, 0.0], (n, 1)), color, kind)

        for radius, y0, y1 in ((1.3, 0.0, 0.78), (0.8, 0.78, 1.46)):
            cylinder(int(15000 * radius), radius, y0, y1, (225, 70, 135), SPONGE)
            disc(int(7000 * radius), radius, y1, (150, 100, 135), TOPPING)

            a = rng.uniform(0, math.tau, 9000)
            drip = 0.12 + 0.16 * np.maximum(0, np.sin(a * 11)) ** 2
            y = y1 - rng.uniform(0, 1, a.size) * drip 
            add(around(a, radius + 0.03, y), around(a, 1, 0.3), IVORY, FROSTING)

            a = rng.uniform(0, math.tau, 2500)
            add(around(a, radius + 0.05, y1 + 0.01), np.tile([-0.5, 0.8, -0.5], (a.size, 1)),
                IVORY, EDGE)

            a = np.linspace(0, math.tau, int(radius * 22), endpoint=False).repeat(40)
            jitter = rng.uniform(-0.025, 0.025, (a.size, 3))
            add(around(a, radius + 0.07, y0 + 0.07) + jitter, around(a, 1, 0.6), GOLD, PEARL)
        disc(9000, 1.65, -0.03, (100, 75, 135), PLATE)
        a = rng.uniform(0, math.tau, 4000)
        add(around(a, 1.68, -0.03), np.tile([-0.4, 0.8, -0.4], (a.size, 1)), GOLD, EDGE)
        for x, z in self.CANDLES:
            cylinder(900, 0.04, self.TOP, self.TOP + 0.42, IVORY, CANDLE, x, z)

        self.points = np.concatenate([p for p, _, _, _ in parts])
        self.normals = np.concatenate([n for _, n, _, _ in parts])
        self.colors = np.concatenate([c for _, _, c, _ in parts])
        self.kinds = np.concatenate([k for _, _, _, k in parts])

        ball = rng.normal(size=self.points.shape)
        ball /= np.linalg.norm(ball, axis=1)[:, None]
        self.ball = ball * 0.35 + [0, 0.8, 0]
        self.delay = rng.uniform(0, 0.25, len(self.points)) + (self.points[:, 1] + 0.1) * 0.2

    @staticmethod
    def project(points, yaw):
        c, s = math.cos(yaw), math.sin(yaw)
        x = points[:, 0] * c - points[:, 2] * s
        z = points[:, 0] * s + points[:, 2] * c
        y = points[:, 1] - 0.8
        tilt = 0.34
        y, z = (y * math.cos(tilt) + z * math.sin(tilt),
                z * math.cos(tilt) - y * math.sin(tilt))
        scale = 132 * 7 / (7 + z)
        return (W / 2 + x * scale) / CW, (508 - y * scale) / CH, z

    def draw(self, cv, age, t):
        yaw = t * 0.45
        k = np.clip((age - self.delay) / 1.5, 0, 1)
        k = (k * k * (3 - 2 * k))[:, None]
        points = self.ball + (self.points - self.ball) * k
        col, row, z = self.project(points, yaw)
        c, s = math.cos(yaw), math.sin(yaw)
        n = self.normals
        nx = n[:, 0] * c - n[:, 2] * s
        nz = n[:, 0] * s + n[:, 2] * c
        light = np.clip(-0.5 * nx + 0.55 * n[:, 1] - 0.65 * nz, 0, 1) * 0.8 + 0.24
        col, row = col.astype(int), row.astype(int)
        keep =(col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
        order = np.flatnonzero(keep)
        order = order[np.argsort(-z[order])]
        grid = np.full((COLS, ROWS), -1)
        grid[col[order], row[order]] =order
        for x, y in zip(*np.nonzero(grid >= 0)):
            i = grid[x, y]
            level, kind = light[i], self.kinds[i]
            if kind == SPONGE:
                ch = PHRASE[(x + y * 5) % len(PHRASE)]
                ch = ":" if level < 0.34 or ch == " " else ch
            elif kind == FROSTING:
                ch, level = DENSE[(x * 7 + y * 13) % len(DENSE)], level + 0.12
            elif kind == EDGE:
                ch, level = "@", level + 0.2
            elif kind == CANDLE:
                ch = "|" if (y + x) % 3 else "/"
                level = 1.0
            else:
                ch = "~-"[(x + y) % 2] if kind == TOPPING else ".:"[(x + y) % 2]
            cv.put(x, y, ch, shade(self.colors[i], level))
        if age > 2.0:
            self.flames(cv, ease((age - 2.0) / 0.6), yaw, t)

    def flames(self, cv, size, yaw, t):
        tips = np.array([[x, self.TOP + 0.46, z] for x, z in self.CANDLES])
        col, row, z = self.project(tips, yaw)
        for i in np.argsort(-z):
            sway = math.sin(t * 9 + i * 2.1)
            height = max(1, round(size * (3.4 + sway * 0.7)))
            for dy in range(height):
                half = 1 if 0 < dy < height - 1 else 0
                lean = round(sway * 0.6) if dy == height - 1 else 0
                for dx in range(-half, half + 1):
                    color = IVORY if dx == 0 and dy < 2 else GOLD if dy < 3 else (255, 130, 60)
                    cv.put(col[i] + dx + lean, row[i] - dy, random.choice("$&8B0#"), color)



class Title:
    def __init__(self):
        self.cells = []
        font = pygame.font.Font(None, 200)
        for word, top, color in (("HAPPY", 2, IVORY), ("BIRTHDAY", 13, BLUSH)):
            image = font.render(word, True, (225, 255, 255), (0, 0, 0))
            solid = pygame.Surface(image.get_size(), 0, 32)
            solid.blit(image, (0, 0))
            image = solid
            pixels = pygame.surfarray.array3d(image)[:, :, 0] > 100
            xs, ys = np.nonzero(pixels)
            image = image.subsurface((xs.min(), ys.min(), np.ptp(xs) + 1, np.ptp(ys) + 1))
            rows = 10
            cols = min(COLS - 8, int(image.get_width() / image.get_height() * rows * CH / CW * 1.1))
            small = pygame.transform.smoothscale(image, (cols, rows))
            mask = pygame.surfarray.array3d(small)[:, :, 0] > 110
            left = (COLS - cols) // 2
            for x, y in zip(*np.nonzero(mask)):
                inner = (0 < x < cols - 1 and 0 < y < rows - 1 and mask[x - 1, y]
                         and mask[x + 1, y] and mask [x, y - 1] and mask[x, y + 1])
                self.cells.append((left + x, top + y, inner, color))

    def draw(self, cv, age, t):
            front = age * 70
            shimmer =(t * 40) % (COLS + 60) - 30 
            for col, row, inner, color in self.cells:
                if col > front:
                    continue
                if front - col < 8:
                    ch =random.choice(SYMBOLS)
                else:
                    ch = DENSE[(col * 5 + row * 11) % len(DENSE)]
                k = 0.62 if inner else 1.0
                if abs(col - row - shimmer) < 3:
                    k = 1.3
                cv.put(col, row, ch, shade(color, k))



class Particles:
    def __init__(self):
        self.sparks, self.confetti = [], []
        self.wait = 0.0

    def burst(self, x, y, color, count=90, power=22):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = power * random.uniform(0.35, 1.0)
            self.sparks.append([x, y, math.cos(angle) * speed * 1.5, math.sin(angle) * speed,
                                random.uniform(0.9, 1.8), color, []])

    def fireworks(self, cv, dt):
        self.wait -= dt
        if self.wait <= 0:
            side = random.choice(((8, 30), (90, 112), (30, 90)))
            self.burst(random.uniform(*side), random.uniform(6, 26),
                       random.choice((ROSE, BLUSH, GOLD, LILAC, IVORY)))
            self.wait = random.uniform(0.35, 0.9)
        self.move_sparks(cv, dt)

    def move_sparks(self, cv, dt):
        for p in self.sparks:
            p[6] = (p[6] + [(p[0], p[1])])[-4:]
            p[0] += p[2] * dt
            p[1] += p[3] * dt 
            p[2] *= 0.95
            p[3] = p[3] * 0.95 + 9 * dt 
            p[4] -= dt 
            fade = min(1.0, p[4])
            for i, (x, y) in enumerate(p[6]):
                cv.put(x, y, "." if i < 2 else ":", shade(p[5], fade * (0.2 + i * 0.12)))
            cv.put(p[0], p[1], "*" if p[4] > 0.9 else "+", shade(p[5], fade))
        self.sparks = [p for p in self.sparks if p[4] > 0]

    def rain(self, cv, dt, t):
        if random.random() < 16 * dt:
            self.confetti.append([random.uniform(0, COLS), -1.0, random.uniform(4, 9),
                                  random.uniform(0, 6), random.choice((ROSE, GOLD, LILAC, IVORY))])
        for c in self.confetti:
            c[1] += c[2] * dt 
            x = c[0] + math.sin(t * 1.6 + c[3]) * 2.5 
            cv.put(x, c[1], "/|\\-"[int(t * 7 + c[3]) % 4], shade(c[4], 0.85))
        self.confetti = [c for c in self.confetti if c[1] < ROWS]



class Show: 
    AUTO_OPEN = 4.5
    OPENING = 1.8 

    def __init__(self, name=""):
        self.name = name 
        self.canvas, self.stars = Canvas(), Stars()
        self.cake, self.title = Cake(), Title()
        self.reset()

    def reset(self):
        self.t = 0.0
        self.opened_at = None
        self.shards = None
        self.particles = Particles()

    def open(self):
        if self.opened_at is None:
            self.opened_at = self.t 

    def frame(self, screen, dt):
        self.t += dt
        t, cv = self.t, self.canvas
        self.stars.draw(cv, t)
        if self.opened_at is None and t > self.AUTO_OPEN:
            self.open()
        age = -1.0 if self.opened_at is None else t - self.opened_at - self.OPENING

        if age < 0:
            opening = 0 if self.opened_at is None else (t - self.opened_at) / self.OPENING
            for cell in envelope_cells(opening, t):
                cv.put(*cell)
            if self.opened_at is None:
                draw_seal(cv, t)
                cv.text(EY - 5, "f o r   y o u", shade(IVORY, ease(t)))
                cv.text(EY + EH + 4, "click to open", shade(DIM, 0.9 + 0.4 * math.sin(t * 3)))
        else:
            if self.shards is None:
                self.shards = [[x, y, (x - COLS / 2) * random.uniform(0.3, 1.2),
                                random.uniform(-14, 6), ch, color]
                                for x, y, ch, color in envelope_cells(1, t) if random.random() < 0.4]
                self.particles.burst(COLS / 2, ROWS / 2, GOLD, 220, 40)
            if age > 2.8:
                self.particles.fireworks(cv, dt)
            else:
                self.particles.move_sparks(cv, dt)
            for s in self.shards:
                s[0] += s[2] * dt
                s[1] += s[3] * dt
                s[3] += 30 * dt 
                if age < 1.6:
                    cv.put(s[0], s[1], s[4], shade(s[5], 1 - age / 1.6))
            self.cake.draw(cv, age, t)
            if age > 2.2:
                self.title.draw(cv, age - 2.2, t)
            if age > 3.0:
                self.particles.rain(cv, dt, t)
            if self.name and age > 4.0:
                typed = " ".join(self.name)[:int((age - 4.0) * 14)]
                cv.text(ROWS - 2, typed, GOLD)
        cv.draw(screen)


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("for you")
    show = Show(" ".join(sys.argv[1:]))
    clock = pygame.time.Clock()
    while True:
        dt = min(clock.tick(FPS) / 1000, 0.1)
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN
                                             and event.key == pygame.K_ESCAPE):
                pygame.quit()
                return
            if event.type == pygame.MOUSEBUTTONDOWN:
                show.open()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    show.open()
                elif event.key == pygame.K_r:
                    show.reset()
                elif event.key == pygame.K_f:
                    pygame.dispaly.toggle_fullscreen()
        show.frame(screen, dt)
        pygame.display.flip()


if __name__ == "__main__":
    main()
            
                    
                


    




                        

