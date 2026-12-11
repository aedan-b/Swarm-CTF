#---------------------------------------------------------------------------------------------------------
# TODO 1. imports
# --- Standard library ---
import math                      # distances, angles, vector headings
import random                    # agent/obstacle/flag spawn distributions
import time                      # runtime limits, frame timing
from dataclasses import dataclass, field   # Agent / Message / Obstacle records
from collections import defaultdict, deque # message inboxes, pheromone trails (deque(maxlen=N))
from enum import Enum            # Team.ATTACKER / Team.DEFENDER, agent states

# --- Numerics / data ---
import numpy as np               # positions as (N,2) arrays, vectorized movement, RNG via np.random.default_rng(seed)
# from scipy.spatial import cKDTree  # fast neighbor queries ("who's in comm range?"), essential once N gets large
import pandas as pd              # step 5: store per-timestep positional/message/capture logs, export to CSV

# --- Visualization ---
import pygame                    # live arena view, vectors, message lines, pheromone trails
import matplotlib.pyplot as plt  # post-run analysis plots (avg inter-agent distance over time, attacker vs defender paths)

#---------------------------------------------------------------------------------------------------------

# TODO 2. call the information we need from the other files
#    - messages / broadcasts
#    - position algorithm
#    -

# from messaging import Broadcast, Message
# from positioning import update_position
import json
import os

def load_config(path=os.path.join(os.path.dirname(__file__), "setup.json")):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)

config = load_config()

ARENA_WIDTH = int(config["arena_width"]) # 100
ARENA_LENGTH = int(config["arena_length"]) # 100
NUM_ATTACKERS = int(config["num_attackers"])
NUM_DEFENDERS = int(config["num_defenders"])
AGENT_SPEED = float(config["def_speed"])
COMMUNICATION_RANGE = float(config["comm_radius"])
MAX_TIMESTEPS = int(config["max_frames"])
FPS = int(config["fps"])
SEED = int(config["seed"])
TOPOLOGICAL = bool(config["topological"]) # how defenders communicate (metric vs topological)
TOPO_N = int(config["Topo_n"]) # how many nearest neighbors each defender communicates with in topological mode
K = float(config["K"]) # max number of times a message can be passed until it's dropped/expires; i.e. relay...

# loader.py (imported via scheduler) parses sys.argv strictly at import time and would reject arena's own
# flags (--map, --video, ...). Show it only --config while importing, then restore the real argv.
import sys
_argv = sys.argv
sys.argv = [_argv[0]] + [a for i, a in enumerate(_argv[1:], 1)
                         if a == "--config" or a.startswith("--config=") or _argv[i - 1] == "--config"]
try:
    from testing.scheduler_sample import sample # scheduler import
    from scheduler import scheduler
finally:
    sys.argv = _argv

#---------------------------------------------------------------------------------------------------------


# TODO 3. initialize global variables
# Arena settings
BG_COLOR = (0, 0, 0)  # black background
ATTACKER_COLOR = (255, 0, 0)  # red attackers
DEFENDER_COLOR = (0, 0, 255)  # blue defenders
AGENT_RADIUS = float(config["agent_radius"]) # same value the scheduler uses for tagging
SCALE = 8 # pixels per world unit
SCREEN_W, SCREEN_H = ARENA_WIDTH * SCALE, ARENA_LENGTH * SCALE
FLAG_RADIUS = float(config["flag_radius"])
DRAW_AGENT_RADIUS = 0.9                  # world units, drawn slightly larger so agents read on slides
OBSTACLE_COLOR = (90, 90, 90)
HUD_H = 76 # pixels of status bar above the arena
VISION_RADIUS = float(config["vision_radius"])
TRAIL_LEN = 40                           # timesteps of fading trail behind each agent
DEAD = -9000                             # scheduler parks tagged attackers at (-9999, -9999)

# Color themes (B key cycles through them)
DEFAULT_THEME = "classic" # used by live playback and export_frame.py
THEMES = {
    "classic": {"bg": BG_COLOR, "obstacle": OBSTACLE_COLOR, "text": (255, 255, 255),
                "attacker": ATTACKER_COLOR, "defender": DEFENDER_COLOR, "flag": (255, 255, 255), "hud": (0, 0, 0), "ring": (255, 255, 0)},
    "dark":  {"bg": (18, 20, 26),    "obstacle": (70, 74, 84),    "text": (235, 235, 235),
              "attacker": (235, 80, 70), "defender": (70, 150, 255), "flag": (255, 210, 60), "hud": (30, 33, 42), "ring": (255, 225, 50)},
    "light": {"bg": (250, 250, 247), "obstacle": (150, 155, 165), "text": (25, 25, 30),
              "attacker": (210, 50, 45), "defender": (30, 100, 210), "flag": (220, 160, 0), "hud": (232, 232, 228), "ring": (200, 150, 0)},
}

THEME = DEFAULT_THEME # theme live playback starts in (B cycles)

# random number generator
rng = np.random.default_rng(SEED)

# Simulate state
step_count = 0
flag_captured = False
history = []  # list of dicts to store per-timestep data
#---------------------------------------------------------------------------------------------------------

# TODO 4. different arenas

# SEED = 1 -- empty arena
# SEED = 2 -- forest of cylinders
# SEED = 3 -- rectangles around
# SEED = 4 -- moat and bridge (i.e. tunnel)
# SEED = 5 -- castle around flag
# SEED = 6 -- river
# SEED = 7 -- maze
# SEED = 8 -- mountains

MAPS = {
    1: {
        "name": "Open field",
        "flag_position": (50, 50),
        "attacker_spawn": (0, 20, 20, 80),  # xmin, xmax, ymin, ymax
        "defender_spawn": "around_flag",
        "obstacles": [],
    },
    2: {
        "name": "Cylinder forest",
        "flag_position": (75, 50),
        "attacker_spawn": (0, 20, 20, 80),  # xmin, xmax, ymin, ymax
        "defender_spawn": "around_flag",
        "obstacles": [
            {"type": "circle", "center": (12, 18), "radius": 4},
            {"type": "circle", "center": (25, 32), "radius": 3},
            {"type": "circle", "center": (38, 15), "radius": 5},
            {"type": "circle", "center": (48, 28), "radius": 3},
            {"type": "circle", "center": (62, 18), "radius": 4},
            {"type": "circle", "center": (70, 35), "radius": 5},
            {"type": "circle", "center": (18, 48), "radius": 3},
            {"type": "circle", "center": (32, 58), "radius": 4},
            {"type": "circle", "center": (44, 48), "radius": 5},
            {"type": "circle", "center": (58, 62), "radius": 3},
            {"type": "circle", "center": (68, 52), "radius": 4},
            {"type": "circle", "center": (15, 72), "radius": 5},
            {"type": "circle", "center": (28, 82), "radius": 3},
            {"type": "circle", "center": (42, 72), "radius": 4},
            {"type": "circle", "center": (55, 88), "radius": 5},
            {"type": "circle", "center": (70, 78), "radius": 3},
        ],
    },
    3: {
        "name": "Rectangles",
        "flag_position": (75, 50),
        "attacker_spawn": (0, 20, 20, 80),
        "defender_spawn": "around_flag",
        "obstacles": [
            {"type": "rectangle", "rect": (24, 18, 14, 7)},
            {"type": "rectangle", "rect": (52, 26, 8, 16)},
            {"type": "rectangle", "rect": (66, 72, 15, 8)},
            {"type": "rectangle", "rect": (38, 82, 18, 7)},
            {"type": "rectangle", "rect": (14, 55, 9, 14)},
        ],
    },
    4: {
        "name": "Moat and Bridge",
        "flag_position": (75, 50),
        "attacker_spawn": (0, 20, 20, 80),
        "defender_spawn": "around_flag",
        "obstacles": [
            # Solid square moat; the only way in is a 10-unit gap in the middle of the west wall (y 45-55)
            {"type": "rectangle", "rect": (50, 20, 4, 25)},  # left, upper half (y 20-45)
            {"type": "rectangle", "rect": (50, 55, 4, 25)},  # left, lower half (y 55-80)
            {"type": "rectangle", "rect": (96, 20, 4, 60)},  # right
            {"type": "rectangle", "rect": (50, 20, 50, 4)},  # top
            {"type": "rectangle", "rect": (50, 76, 50, 4)},  # bottom
        ],
    },
    5: {
        "name": "Castle",
        "flag_position": (75, 50),
        "attacker_spawn": (0, 20, 20, 80),
        "defender_spawn": "around_flag",
        "obstacles": [
            # Exterior walls; gap in the west wall is the single entrance
            {"type": "rectangle", "rect": (30, 18, 3, 28)},
            {"type": "rectangle", "rect": (30, 54, 3, 28)},
            {"type": "rectangle", "rect": (30, 18, 65, 3)},
            {"type": "rectangle", "rect": (30, 79, 65, 3)},
            {"type": "rectangle", "rect": (92, 18, 3, 64)},

            # Interior walls form branching corridors around the central passage
            {"type": "rectangle", "rect": (46, 21, 3, 21)},
            {"type": "rectangle", "rect": (46, 58, 3, 21)},
            {"type": "rectangle", "rect": (64, 21, 3, 15)},
            {"type": "rectangle", "rect": (64, 64, 3, 15)},

            # Upper and lower partitions, leaving openings to connect corridors
            {"type": "rectangle", "rect": (49, 36, 15, 3)},
            {"type": "rectangle", "rect": (67, 36, 22, 3)},
            {"type": "rectangle", "rect": (49, 61, 15, 3)},
            {"type": "rectangle", "rect": (67, 61, 22, 3)},

            # Short inner partitions create turns without blocking the route to the flag
            {"type": "rectangle", "rect": (79, 39, 3, 9)},
            {"type": "rectangle", "rect": (79, 52, 3, 6)},
        ],
    },
    6: {
        "name": "River",
        "flag_position": (75, 50),
        "attacker_spawn": (0, 20, 20, 80),
        "defender_spawn": "around_flag",
        "obstacles": [
            {"type": "rectangle", "rect": (0, 14, 12, 6)},
            {"type": "rectangle", "rect": (10, 17, 12, 6)},
            {"type": "rectangle", "rect": (20, 21, 12, 6)},
            {"type": "rectangle", "rect": (30, 27, 12, 6)},
            {"type": "rectangle", "rect": (40, 34, 12, 7)},
            {"type": "rectangle", "rect": (50, 42, 12, 7)},
            {"type": "rectangle", "rect": (60, 51, 12, 7)},
            {"type": "rectangle", "rect": (70, 58, 12, 7)},
            {"type": "rectangle", "rect": (80, 63, 12, 6)},
            {"type": "rectangle", "rect": (90, 66, 10, 6)},
        ],
    },
    7: {
        "name": "Maze",
        "flag_position": (75, 50),
        "attacker_spawn": (0, 20, 20, 80),
        "defender_spawn": "around_flag",
        "obstacles": [
            # Outer walls
            {"type": "rectangle", "rect": (5, 5, 90, 2)},
            {"type": "rectangle", "rect": (5, 93, 90, 2)},
            {"type": "rectangle", "rect": (5, 5, 2, 90)},
            {"type": "rectangle", "rect": (93, 5, 2, 90)},

            # Vertical walls
            {"type": "rectangle", "rect": (20, 5, 2, 38)},
            {"type": "rectangle", "rect": (20, 57, 2, 38)},
            {"type": "rectangle", "rect": (35, 5, 2, 24)},
            {"type": "rectangle", "rect": (35, 43, 2, 52)},
            {"type": "rectangle", "rect": (50, 5, 2, 52)},
            {"type": "rectangle", "rect": (50, 71, 2, 24)},
            {"type": "rectangle", "rect": (65, 5, 2, 24)},
            {"type": "rectangle", "rect": (65, 43, 2, 52)},
            {"type": "rectangle", "rect": (80, 5, 2, 38)},
            {"type": "rectangle", "rect": (80, 57, 2, 38)},

            # Horizontal walls
            {"type": "rectangle", "rect": (5, 20, 30, 2)},
            {"type": "rectangle", "rect": (49, 20, 31, 2)},
            {"type": "rectangle", "rect": (5, 35, 15, 2)},
            {"type": "rectangle", "rect": (20, 35, 15, 2)},
            {"type": "rectangle", "rect": (50, 35, 30, 2)},
            {"type": "rectangle", "rect": (5, 50, 30, 2)},
            {"type": "rectangle", "rect": (65, 50, 28, 2)},
            {"type": "rectangle", "rect": (20, 65, 30, 2)},
            {"type": "rectangle", "rect": (65, 65, 15, 2)},
            {"type": "rectangle", "rect": (5, 80, 30, 2)},
            {"type": "rectangle", "rect": (49, 80, 31, 2)},
        ],
    },
    8: {
        "name": "Mountains",
        "flag_position": (75, 50),
        "attacker_spawn": (0, 20, 20, 80),
        "defender_spawn": "around_flag",
        "obstacles": [
            # Western mountain: wide base and uneven rounded peaks
            {"type": "rectangle", "rect": (8, 48, 30, 18)},
            {"type": "circle", "center": (15, 48), "radius": 9},
            {"type": "circle", "center": (25, 43), "radius": 13},
            {"type": "circle", "center": (34, 51), "radius": 8},

            # Northern mountain
            {"type": "rectangle", "rect": (42, 8, 28, 17)},
            {"type": "circle", "center": (48, 12), "radius": 8},
            {"type": "circle", "center": (58, 8), "radius": 12},
            {"type": "circle", "center": (68, 15), "radius": 8},

            # Southern mountain
            {"type": "rectangle", "rect": (37, 76, 33, 16)},
            {"type": "circle", "center": (43, 76), "radius": 8},
            {"type": "circle", "center": (54, 72), "radius": 12},
            {"type": "circle", "center": (65, 78), "radius": 9},
        ],
    },
}

# MAP = MAPS[SEED]
MAP = MAPS[1]
FLAG_POSITION = MAP["flag_position"]

#---------------------------------------------------------------------------------------------------------
# TODO 5. build the arena
#    - spawn in agents (distribution?)
#    - spawn in obstacles
#    - spawn in flag zone
#    -


def to_px(x, y):
    return int(x * SCALE), int(y * SCALE)

def history_to_array(hist):
    """
    list[timestep][agent] of Position -> array (timesteps, number of agents on the team, 2 [one xy pair per agent]). reshape keeps (T, 0, 2) for empty teams.
    e.g. (5,4,2) is 5 timesteps, 4 attackers, and their xy's
    """
    return np.array([[(p.x, p.y) for p in step] for step in hist], dtype=float).reshape(len(hist), -1, 2)

def first_capture(A):
    """First timestep any attacker catches the flag (i.e. touches the flag radius, same test as the scheduler)"""
    if A.shape[1] == 0:
        return None # i.e. no attacker caught a flag
    inside = np.linalg.norm(A - np.array(FLAG_POSITION), axis=2) < FLAG_RADIUS + AGENT_RADIUS # (T,N)
    hits = np.where(inside.any(axis=1))[0]
    return int(hits[0]) if len(hits) else None # return the first capture if a flag was caught

def tag_events(A):
    """For each attacker that gets tagged: (timestep it died, last live position). Used to draw X markers."""
    events = []
    for i in range(A.shape[1]):
        dead_steps = np.where(A[:, i, 0] < DEAD)[0]
        if len(dead_steps):
            t = int(dead_steps[0])
            events.append((t, A[max(t - 1, 0), i]))
    return events

def blend(c, bg, k):
    """Mix colour c toward background bg; k=1 is full colour, k=0 is background (cheap alpha fade)."""
    return tuple(int(bg[j] + (c[j] - bg[j]) * k) for j in range(3))

def draw_obstacles(screen, th):
    """Draw circle and rectangle obstacles"""
    for ob in MAP["obstacles"]:
        if ob["type"] == "circle":
            pygame.draw.circle(screen, th["obstacle"], to_px(*ob["center"]), ob["radius"] * SCALE)
        elif ob["type"] == "rectangle":
            x, y, w, h = ob["rect"]
            pygame.draw.rect(screen, th["obstacle"], (x * SCALE, y * SCALE, w * SCALE, h * SCALE))

def draw_comm_radius(screen, th, agents, radius):
    """Draw a thin range ring (outline only) for each agent (comm radius in metric mode, vision radius in topological)"""
    layer = pygame.Surface(screen.get_size(), pygame.SRCALPHA) # draw on a transparent layer so overlapping rings don't get darker
    for x, y in agents:
        pygame.draw.circle(layer, th["ring"], to_px(x, y), radius * SCALE, width=1) # width=1 -> outline, no fill
    layer.set_alpha(110) # 0=transparent, 255=opaque; higher than a fill would need since a 1px line is easy to miss
    screen.blit(layer, (0, 0))

def comm_links(d):
    """Pairs (i, j) of defenders that share information (i.e. are within comm range of each other)."""
    n = len(d)
    if n < 2:
        return set()
    dist = np.linalg.norm(d[:, None] - d[None, :], axis=2) # (n,n) distance matrix from defender i to j
    links = set()
    for i in range(n):
        if TOPOLOGICAL:
            nbrs = np.argsort(dist[i])[1:TOPO_N + 1] # nearest neighbors, skip self
        else:
            nbrs = np.where((dist[i] <= COMMUNICATION_RANGE) & (np.arange(n) != i))[0] # all within comm range, skip self
        links |= {tuple(sorted((i, int(j)))) for j in nbrs} # storing as sorted tuple avoids duplicates (i,j) and (j,i)
    return links

def draw_links(screen, th, d):
    """Drawing thin lines between every defender pair that is communicating"""
    c = blend(th["ring"], th["bg"], 0.5) # fade the line color toward the background so it doesn't overwhelm the agents
    for i, j in comm_links(d):
        pygame.draw.line(screen, c, to_px(*d[i]), to_px(*d[j]), max(1, SCALE // 5))

def draw_legend(screen, font, th, x, y):
    items = [("attacker", th["attacker"], "dot"), ("defender", th["defender"], "dot"), ("flag", th["flag"], "ring"), ("tagged", th["attacker"], "x"), ("comm link", th["ring"], "line")]
    for label, c, kind in items:
        cx, cy = x + 8, y + 10
        if kind == "dot": pygame.draw.circle(screen, c, (cx, cy), 6)
        if kind == "ring": pygame.draw.circle(screen, c, (cx, cy), 7, 2)
        if kind == "x":
            pygame.draw.line(screen, c, (cx - 5, cy - 5), (cx + 5, cy + 5), 2)
            pygame.draw.line(screen, c, (cx - 5, cy + 5), (cx + 5, cy - 5), 2)
        if kind == "line": pygame.draw.line(screen, c, (cx - 8, cy), (cx + 8, cy), 2)
        img = font.render(label, True, th["text"])
        screen.blit(img, (x + 20, y))
        x += 30 + img.get_width()

def draw_trails(screen, th, H, t, color):
    """Fading polyline behind every agent over the last TRAIL_LEN steps (the 'pheromone' trace)."""
    t0 = max(0, t - TRAIL_LEN)
    for k in range(t0, t):
        fade = 0.15 + 0.85 * (k - t0 + 1) / max(t - t0, 1)
        c = blend(color, th["bg"], fade * 0.8)
        for (x1, y1), (x2, y2) in zip(H[k], H[k + 1]):
            if x1 < DEAD or x2 < DEAD:
                continue
            pygame.draw.line(screen, c, to_px(x1, y1), to_px(x2, y2), max(1, SCALE // 4))

def draw_agents(screen, th, pts, color):
    """Draw every live agent as a dot (tagged attackers are parked off-screen and skipped)"""
    r = max(2, int(DRAW_AGENT_RADIUS * SCALE))
    for x, y in pts:
        if x < DEAD:
            continue
        pygame.draw.circle(screen, color, to_px(x, y), r)
        pygame.draw.circle(screen, th["bg"], to_px(x, y), r, width=1)  # thin outline separates overlapping agents

def draw_tags(screen, th, events, t):
    """X where each attacker was tagged."""
    s = max(3, int(1.1 * SCALE))
    for t_dead, (x, y) in events:
        if t >= t_dead:
            cx, cy = to_px(x, y)
            pygame.draw.line(screen, th["attacker"], (cx - s, cy - s), (cx + s, cy + s), 2)
            pygame.draw.line(screen, th["attacker"], (cx - s, cy + s), (cx + s, cy - s), 2)

def draw_frame(screen, font, t, T, attackers, defenders, captured, A, D, events, opts):
    """Drawing the arena with agents (A, D are the full histories, needed for trails)"""
    th = THEMES[opts["theme"]]
    screen.fill(th["hud"])
    arena = screen.subsurface((0, HUD_H, SCREEN_W, SCREEN_H)) # arena sits below the HUD bar so text never covers obstacles/agents
    arena.fill(th["bg"])
    draw_obstacles(arena, th)
    if opts["rings"]:
        draw_comm_radius(arena, th, defenders, VISION_RADIUS if TOPOLOGICAL else COMMUNICATION_RANGE)
    if opts["links"]:
        draw_links(arena, th, defenders)
    flag_color = th["attacker"] if captured else th["flag"]
    pygame.draw.circle(arena, blend(flag_color, th["bg"], 0.25), to_px(*FLAG_POSITION), FLAG_RADIUS * SCALE)
    pygame.draw.circle(arena, flag_color, to_px(*FLAG_POSITION), FLAG_RADIUS * SCALE, width=max(2, SCALE // 3))
    if opts["trails"]:
        if len(A): draw_trails(arena, th, A, min(t, len(A) - 1), th["attacker"])
        if len(D): draw_trails(arena, th, D, min(t, len(D) - 1), th["defender"])
    draw_tags(arena, th, events, t)
    draw_agents(arena, th, defenders, th["defender"])
    draw_agents(arena, th, attackers, th["attacker"])
    if opts["hud"]:
        alive = int((attackers[:, 0] > DEAD).sum()) if len(attackers) else 0
        mode = "topological" if TOPOLOGICAL else "metric"
        status = "FLAG CAPTURED" if captured else ("defended" if t >= T - 1 else "")
        screen.blit(font.render(f"{MAP['name']}  |  {mode}  | K={K:g} | step {t}/{T - 1}", True, th["text"]), (10, 12))
        img = font.render(f"attackers {alive}/{A.shape[1]}   defenders {len(defenders)}   {status}", True, th["attacker"] if captured else th["text"])
        screen.blit(img, (screen.get_width() - img.get_width() - 10, 12))
        draw_legend(screen, font, th, 10, 16 + font.get_height())
    pygame.display.flip()

def save_screenshot(screen, t):
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")
    os.makedirs(out_dir, exist_ok=True)
    mode = "topo" if TOPOLOGICAL else "metric"
    path = os.path.join(out_dir, f"{MAP['name'].lower().replace(' ', '_')}_{mode}_t{t:04d}.png")
    pygame.image.save(screen, path)
    print("saved", path)

class VideoRecorder:
    """Collects frames from the pygame screen and writes them as a video.
    MP4 if imageio-ffmpeg is installed (pip install imageio-ffmpeg), otherwise an animated GIF via Pillow."""
    def __init__(self, fps, path=None):
        self.fps, self.frames = fps, []
        try:
            import imageio_ffmpeg  # noqa: F401
            self.ext = ".mp4"
        except ImportError:
            self.ext = ".gif"
        if path is None:
            out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "videos")
            os.makedirs(out_dir, exist_ok=True)
            mode = "topo" if TOPOLOGICAL else "metric"
            path = os.path.join(out_dir, f"{MAP['name'].lower().replace(' ', '_')}_{mode}_{time.strftime('%Y%m%d_%H%M%S')}{self.ext}")
        elif os.path.splitext(path)[1].lower() not in (".mp4", ".gif"):
            path += self.ext
        self.path = path
        if self.path.lower().endswith(".mp4") and self.ext != ".mp4":
            print("imageio-ffmpeg not installed (pip install imageio-ffmpeg); saving GIF instead")
            self.path = os.path.splitext(self.path)[0] + ".gif"

    def capture(self, screen):
        self.frames.append((screen.get_size(), pygame.image.tobytes(screen, "RGB")))

    def save(self):
        if not self.frames:
            print("no frames recorded"); return
        (w, h), _ = self.frames[0]
        if self.path.lower().endswith(".mp4"):
            import imageio_ffmpeg
            writer = imageio_ffmpeg.write_frames(self.path, (w, h), fps=self.fps, macro_block_size=2,
                                                 codec="libx264", pix_fmt_out="yuv420p", quality=8)
            writer.send(None)  # prime the generator
            for _, buf in self.frames:
                writer.send(buf)
            writer.close()
        else:
            from PIL import Image
            imgs = [Image.frombytes("RGB", size, buf) for size, buf in self.frames]
            imgs[0].save(self.path, save_all=True, append_images=imgs[1:], loop=0,
                         duration=max(20, round(1000 / self.fps)), optimize=False)
        print(f"saved {self.path} ({len(self.frames)} frames @ {self.fps} fps)")

def export_video(result=None, path=None, fps=None, opts=None):
    """Render the whole run start to finish, off-screen, straight to a video file (no window)."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    if result is None:
        result = scheduler(config, MAP["flag_position"], MAP["obstacles"], TOPOLOGICAL)
    defenders_hist, attackers_hist = result
    D, A = history_to_array(defenders_hist), history_to_array(attackers_hist)
    T = max(len(D), len(A))
    capture_t = first_capture(A)
    events = tag_events(A)

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H + HUD_H))
    font = pygame.font.SysFont("segoeui,helvetica,arial", 20)
    opts = {"trails": False, "rings": False, "links": False, "theme": THEME, "hud": True, **(opts or {})}
    rec = VideoRecorder(fps or FPS, path)
    for t in range(T):
        a = A[min(t, len(A) - 1)] if len(A) else np.empty((0, 2))
        d = D[min(t, len(D) - 1)] if len(D) else np.empty((0, 2))
        draw_frame(screen, font, t, T, a, d, capture_t is not None and t >= capture_t, A, D, events, opts)
        rec.capture(screen)
    pygame.quit()
    rec.save()

CONTROLS = """controls: SPACE pause | LEFT/RIGHT step (hold SHIFT for x10) | R restart | END last frame
          S screenshot | V start/stop video recording | T trails | C range rings | L comm links | B light/dark theme | H hide HUD | +/- speed | ESC quit"""

def main(result=None, opts=None):
    """Putting everything together"""
    if result is None:
        result = scheduler(config, MAP["flag_position"], MAP["obstacles"], TOPOLOGICAL)

    defenders_hist, attackers_hist = result # scheduler order here
    D, A = history_to_array(defenders_hist), history_to_array(attackers_hist)
    T = max(len(D), len(A))
    capture_t = first_capture(A)
    events = tag_events(A)

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H + HUD_H))
    pygame.display.set_caption("Swarm Arena Playback")
    font = pygame.font.SysFont("segoeui,helvetica,arial", 20)
    clock = pygame.time.Clock()
    print(CONTROLS)

    opts = {"trails": False, "rings": False, "links": False, "theme": THEME, "hud": True, **(opts or {})}
    fps = FPS
    t, paused, running = 0, False, True
    rec = None # active VideoRecorder while V recording is on
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False # stop playback
            elif event.type == pygame.KEYDOWN:
                jump = 10 if event.mod & pygame.KMOD_SHIFT else 1
                if event.key == pygame.K_ESCAPE:  running = False
                elif event.key == pygame.K_SPACE: paused = not paused
                elif event.key == pygame.K_RIGHT: t = min(t + jump, T - 1)
                elif event.key == pygame.K_LEFT:  t = max(t - jump, 0)
                elif event.key == pygame.K_r:     t = 0
                elif event.key == pygame.K_END:   t = T - 1
                elif event.key == pygame.K_s:     save_screenshot(screen, t)
                elif event.key == pygame.K_v:
                    if rec is None:
                        rec = VideoRecorder(fps); print(f"recording... (V to stop) -> {rec.path}")
                    else:
                        rec.save(); rec = None
                elif event.key == pygame.K_t:     opts["trails"] = not opts["trails"]
                elif event.key == pygame.K_c:     opts["rings"] = not opts["rings"]
                elif event.key == pygame.K_l:     opts["links"] = not opts["links"]
                elif event.key == pygame.K_h:     opts["hud"] = not opts["hud"]
                elif event.key == pygame.K_b:
                    names = list(THEMES) # cycle through the theme names
                    opts["theme"] = names[(names.index(opts["theme"]) + 1) % len(names)]
                elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS): fps = min(fps * 2, 240)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS): fps = max(fps // 2, 1)
        a = A[min(t, len(A) - 1)] if len(A) else np.empty((0, 2))
        d = D[min(t, len(D) - 1)] if len(D) else np.empty((0, 2))
        captured = capture_t is not None and t >= capture_t
        draw_frame(screen, font, t, T, a, d, captured, A, D, events, opts) # drawing
        if rec is not None:
            rec.capture(screen) # records exactly what's on screen, including pauses and toggles
        if not paused:
            t = min(t + 1, T - 1)
        clock.tick(fps)
    if rec is not None:
        rec.save() # quitting while recording still writes the file
    pygame.quit()

#---------------------------------------------------------------------------------------------------------


# TODO 6. run a timestep
#    - move agents
#    - determine if flag captured
#    -


#---------------------------------------------------------------------------------------------------------


# TODO 7. store data in structure
#    - positional data
#    - messaging data


#---------------------------------------------------------------------------------------------------------


# TODO 8. visualize data
#    - pygame
#    - what do we want to visualize
#        - arena over time
#        - isolate defender and attacker movement
#        - average distance between agents over time
#        - visualize messages for debugging
#        - visualize vectors
#        - trace / path pheremone
#---------------------------------------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Swarm CTF arena playback")
    ap.add_argument("--map", type=int, choices=sorted(MAPS), help="map number (default: seed in setup.json)")
    ap.add_argument("--mode", choices=["topo", "metric"], help="defender comms (default: 'topological' in setup.json)")
    ap.add_argument("--scale", type=int, help=f"pixels per world unit (default {SCALE}); e.g. 12 for 1200px screenshots")
    ap.add_argument("--theme", choices=list(THEMES), default=DEFAULT_THEME, help=f"color theme (default {DEFAULT_THEME})")
    ap.add_argument("--video", nargs="?", const="", metavar="PATH",
                    help="render the full run to a video (no window) and exit; .mp4 needs imageio-ffmpeg, else .gif. "
                         "PATH optional (default: videos/<map>_<mode>_<time>.mp4)")
    ap.add_argument("--config", help="simulation config for the scheduler (read by loader.py)")
    ap.add_argument("--fps", type=int, help=f"video frame rate (default {FPS} from setup.json)")
    ap.add_argument("--trails", action="store_true", help="start with trails on")
    ap.add_argument("--rings", action="store_true", help="start with range rings on")
    ap.add_argument("--links", action="store_true", help="start with comm links on")
    args = ap.parse_args()
    THEME = args.theme
    if args.map:   MAP = MAPS[args.map]; FLAG_POSITION = MAP["flag_position"]
    if args.mode:  TOPOLOGICAL = args.mode == "topo"
    if args.scale: SCALE = args.scale; SCREEN_W, SCREEN_H = ARENA_WIDTH * SCALE, ARENA_LENGTH * SCALE
    start_opts = {k: True for k in ("trails", "rings", "links") if getattr(args, k)}
    if args.video is not None:
        export_video(path=args.video or None, fps=args.fps, opts=start_opts)
    else:
        main(opts=start_opts)
