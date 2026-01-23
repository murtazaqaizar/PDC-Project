# boids_pygame.py
import pygame
import random
import math
import time  # ✅ Added for time measurement
from dataclasses import dataclass
from typing import List, Tuple

WIDTH, HEIGHT = 1000, 700
NUM_BOIDS = 120
MAX_SPEED = 3.0
MAX_FORCE = 0.05
NEIGHBOR_RADIUS = 50
SEPARATION_RADIUS = 20

ALIGN_WEIGHT = 1.0
COHERE_WEIGHT = 0.8
SEPARATE_WEIGHT = 1.5

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 20)  # ✅ HUD font

def limit_vector(v: Tuple[float,float], max_val: float) -> Tuple[float,float]:
    x,y = v
    mag = math.hypot(x,y)
    if mag > max_val:
        return (x/mag * max_val, y/mag * max_val)
    return (x,y)

@dataclass
class Boid:
    x: float
    y: float
    vx: float
    vy: float

    def update(self, boids: List['Boid']):
        align = (0.0, 0.0)
        coh = (0.0, 0.0)
        sep = (0.0, 0.0)
        total_neigh = 0
        total_sep = 0

        for other in boids:
            if other is self: continue
            dx = other.x - self.x
            dy = other.y - self.y

            if dx > WIDTH/2: dx -= WIDTH
            if dx < -WIDTH/2: dx += WIDTH
            if dy > HEIGHT/2: dy -= HEIGHT
            if dy < -HEIGHT/2: dy += HEIGHT

            dist = math.hypot(dx, dy)
            if dist < NEIGHBOR_RADIUS:
                align = (align[0] + other.vx, align[1] + other.vy)
                coh = (coh[0] + other.x, coh[1] + other.y)
                total_neigh += 1
            if dist < SEPARATION_RADIUS and dist > 0:
                diff = (dx/dist, dy/dist)
                sep = (sep[0] - diff[0]/dist, sep[1] - diff[1]/dist)
                total_sep += 1

        steer_align = (0.0, 0.0)
        steer_coh = (0.0, 0.0)
        steer_sep = (0.0, 0.0)

        if total_neigh > 0:
            align = (align[0]/total_neigh, align[1]/total_neigh)
            align = limit_vector(align, MAX_SPEED)
            steer_align = (align[0] - self.vx, align[1] - self.vy)
            steer_align = limit_vector(steer_align, MAX_FORCE)

            coh = (coh[0]/total_neigh, coh[1]/total_neigh)
            dx = coh[0] - self.x
            dy = coh[1] - self.y
            if dx > WIDTH/2: dx -= WIDTH
            if dx < -WIDTH/2: dx += WIDTH
            if dy > HEIGHT/2: dy -= HEIGHT
            if dy < -HEIGHT/2: dy += HEIGHT
            desired = (dx, dy)
            desired = limit_vector(desired, MAX_SPEED)
            steer_coh = (desired[0] - self.vx, desired[1] - self.vy)
            steer_coh = limit_vector(steer_coh, MAX_FORCE)

        if total_sep > 0:
            sep = (sep[0]/total_sep, sep[1]/total_sep)
            sep = limit_vector(sep, MAX_SPEED)
            steer_sep = (sep[0] - self.vx, sep[1] - self.vy)
            steer_sep = limit_vector(steer_sep, MAX_FORCE)

        ax = (steer_align[0]*ALIGN_WEIGHT + steer_coh[0]*COHERE_WEIGHT + steer_sep[0]*SEPARATE_WEIGHT)
        ay = (steer_align[1]*ALIGN_WEIGHT + steer_coh[1]*COHERE_WEIGHT + steer_sep[1]*SEPARATE_WEIGHT)

        self.vx += ax
        self.vy += ay
        self.vx, self.vy = limit_vector((self.vx, self.vy), MAX_SPEED)

        self.x = (self.x + self.vx) % WIDTH
        self.y = (self.y + self.vy) % HEIGHT

    def draw(self, surf):
        angle = math.atan2(self.vy, self.vx)
        size = 6
        p1 = (self.x + math.cos(angle)*size*2, self.y + math.sin(angle)*size*2)
        p2 = (self.x + math.cos(angle + 2.5)*size, self.y + math.sin(angle + 2.5)*size)
        p3 = (self.x + math.cos(angle - 2.5)*size, self.y + math.sin(angle - 2.5)*size)
        pygame.draw.polygon(surf, (200, 200, 220), [p1, p2, p3])

def spawn_boids(n):
    boids = []
    for _ in range(n):
        x = random.uniform(0, WIDTH)
        y = random.uniform(0, HEIGHT)
        angle = random.uniform(0, 2*math.pi)
        vx = math.cos(angle) * random.uniform(1, MAX_SPEED)
        vy = math.sin(angle) * random.uniform(1, MAX_SPEED)
        boids.append(Boid(x,y,vx,vy))
    return boids

def main():
    boids = spawn_boids(NUM_BOIDS)
    running = True
    paused = False

    while running:
        dt = clock.tick(60)
        fps = clock.get_fps()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_SPACE:
                    paused = not paused
                if ev.key == pygame.K_UP:
                    boids.extend(spawn_boids(5))
                if ev.key == pygame.K_DOWN:
                    if len(boids) > 5:
                        boids = boids[:-5]

        # ✅ Measure ONLY simulation time
        sim_start = time.perf_counter()

        if not paused:
            for b in boids:
                b.update(boids)

        sim_end = time.perf_counter()
        simulation_time = (sim_end - sim_start) * 1000  # ms

        screen.fill((24, 34, 48))
        for b in boids:
            b.draw(screen)

        info = font.render(
            f'Boids: {len(boids)} | FPS: {fps:.2f} | Frame: {dt} ms | Sim: {simulation_time:.2f} ms',
            True, (200,200,200)
        )
        screen.blit(info, (10,10))

        pygame.display.flip()

    pygame.quit()

if _name_ == "_main_":
    main()
