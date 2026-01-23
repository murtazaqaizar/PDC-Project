import pygame
import socket
import pickle
import threading
import sys
import argparse
import random
import math
import time  # ✅ Added
from dataclasses import dataclass
from typing import List, Tuple

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 600
MAX_SPEED = 3.0
MAX_FORCE = 0.05
NEIGHBOR_RADIUS = 50
SEPARATION_RADIUS = 20
PORT = 5555
SERVER_IP = "127.0.0.1"

@dataclass
class BoidData:
    x: float
    y: float
    vx: float
    vy: float

def limit_vector(v: Tuple[float,float], max_val: float) -> Tuple[float,float]:
    x,y = v
    mag = math.hypot(x,y)
    if mag > 0 and mag > max_val:
        return (x/mag * max_val, y/mag * max_val)
    return (x,y)

# --- WORKER LOGIC ---
class WorkerNode:
    def _init_(self, count=30):
        self.boids = []
        self.sim_time = 0.0  # ✅ store simulation time

        for _ in range(count):
            self.boids.append(BoidData(
                random.uniform(0, WIDTH),
                random.uniform(0, HEIGHT),
                random.uniform(-MAX_SPEED, MAX_SPEED),
                random.uniform(-MAX_SPEED, MAX_SPEED)
            ))

        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.client.connect((SERVER_IP, PORT))
            print("Connected to Server!")
        except Exception as e:
            print(f"Could not connect: {e}")
            sys.exit()

    def update(self):
        start = time.perf_counter()  # ✅ start timer

        for b in self.boids:
            align_x, align_y = 0.0, 0.0
            coh_x, coh_y = 0.0, 0.0
            sep_x, sep_y = 0.0, 0.0
            neighbors = 0

            for other in self.boids:
                if other is b: continue
                dist = math.hypot(other.x - b.x, other.y - b.y)
                if 0 < dist < NEIGHBOR_RADIUS:
                    align_x += other.vx
                    align_y += other.vy
                    coh_x += other.x
                    coh_y += other.y
                    neighbors += 1
                if 0 < dist < SEPARATION_RADIUS:
                    sep_x += (b.x - other.x) / dist
                    sep_y += (b.y - other.y) / dist

            if neighbors > 0:
                b.vx += (align_x/neighbors - b.vx) * 0.05
                b.vy += (align_y/neighbors - b.vy) * 0.05
                b.vx += (coh_x/neighbors - b.x) * 0.01
                b.vy += (coh_y/neighbors - b.y) * 0.01

            b.vx += sep_x * 0.1
            b.vy += sep_y * 0.1

            b.vx, b.vy = limit_vector((b.vx, b.vy), MAX_SPEED)
            b.x = (b.x + b.vx) % WIDTH
            b.y = (b.y + b.vy) % HEIGHT

        end = time.perf_counter()  # ✅ end timer
        self.sim_time = (end - start) * 1000  # ms

    def run(self):
        clock = pygame.time.Clock()
        while True:
            self.update()
            print(f"Simulation time: {self.sim_time:.2f} ms")  # ✅ print per frame

            data = pickle.dumps(self.boids)
            try:
                self.client.sendall(len(data).to_bytes(4, 'big') + data)
            except:
                break
            clock.tick(30)

# --- SERVER LOGIC ---
class VisualizerServer:
    def _init_(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Distributed Boids - Master Server")
        self.all_boids = {}

        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind((SERVER_IP, PORT))
        self.server.listen()
        print(f"Server listening on {SERVER_IP}:{PORT}...")

    def handle_worker(self, conn, addr):
        worker_id = addr[1]
        print(f"Worker {worker_id} joined.")
        try:
            while True:
                size_data = conn.recv(4)
                if not size_data: break
                size = int.from_bytes(size_data, 'big')

                data = b""
                while len(data) < size:
                    packet = conn.recv(size - len(data))
                    if not packet: break
                    data += packet

                self.all_boids[worker_id] = pickle.loads(data)
        except:
            pass
        finally:
            if worker_id in self.all_boids:
                del self.all_boids[worker_id]
            conn.close()
            print(f"Worker {worker_id} disconnected.")

    def run(self):
        def accept_connections():
            while True:
                conn, addr = self.server.accept()
                threading.Thread(target=self.handle_worker, args=(conn, addr), daemon=True).start()

        threading.Thread(target=accept_connections, daemon=True).start()

        running = True
        clock = pygame.time.Clock()
        font = pygame.font.SysFont(None, 22)  # ✅ HUD font

        while running:
            dt = clock.tick(60)
            fps = clock.get_fps()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            self.screen.fill((20, 20, 30))

            for worker_id in list(self.all_boids.keys()):
                for b in self.all_boids[worker_id]:
                    pygame.draw.circle(self.screen, (0, 200, 255), (int(b.x), int(b.y)), 3)

            info = font.render(
                f'FPS: {fps:.2f} | Frame: {dt} ms | Workers: {len(self.all_boids)}',
                True, (255,255,255)
            )
            self.screen.blit(info, (10,10))

            pygame.display.flip()

        pygame.quit()

# --- MAIN ENTRY ---
if _name_ == "_main_":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["server", "worker"], required=True)
    args = parser.parse_args()

    if args.mode == "server":
        server = VisualizerServer()
        server.run()
    else:
        worker = WorkerNode(count=25)
        worker.run()
