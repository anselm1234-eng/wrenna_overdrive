# wrenna_overdrive.py — WRENNA-OVERDRIVE: GLORIOUS EDITION
# A maximum-potential, hyper-engineered PSX-style anti-gravity racer.
# Features: Custom 3D math, Drift mechanics, Slipstream, Minimap, Particles.

import math
import random
import pyxel

# =============================================================================
# CONFIGURATION & CONSTANTS
# =============================================================================
W, H = 320, 180
FPS = 60
FX0 = 170.0
NEAR = 0.35
CX, CY = W // 2, H // 2
HORIZON = CY - 15

# The Ultimate Synthwave Palette (16 Colors)
PALETTE = [
    0x0b0914,  # 0: BG (Deep Void)
    0x1b132c,  # 1: DIM
    0x2a1f45,  # 2: WIRE2 (Distant Track)
    0x3b2b5c,  # 3: WIRE3
    0x5a3b78,  # 4: WIRE4
    0x9b4d8f,  # 5: WIRE5
    0xff4fa0,  # 6: PINK (Walls / Rival 1)
    0x00e5ff,  # 7: CYAN (Player / Highlights)
    0x00ffff,  # 8: NEON (Boost / UI)
    0xffffff,  # 9: WHITE (Text / Nose)
    0xff9c3c,  # 10: SUN (Orange)
    0xffd24a,  # 11: YEL (Particles / Boost Meter)
    0x101a30,  # 12: PUR (Rival 2)
    0x1b2a4a,  # 13: GRID
    0x2f5e9e,  # 14: BLUE
    0x59c8f0   # 15: LIGHT
]
(BG, DIM, WIRE2, WIRE3, WIRE4, WIRE5, PINK, CYAN, NEON, WHITE, 
 SUN, YEL, PUR, GRID, BLUE, LIGHT) = range(16)

# Physics Engine Tuning
SPS = 80              # Samples per control point
HW = 2.1              # Track half-width
VMAX = 0.85           # Normal max speed
VBOOST = 1.25         # Boost max speed
VDRIFT_BOOST = 1.40   # Mini-turbo max speed
LAPS = 3
GRAVITY = 0.015

# =============================================================================
# CUSTOM MATH LIBRARY (Vector3 & Matrix)
# =============================================================================
class V3:
    """A highly optimized 3D Vector class for the rendering pipeline."""
    __slots__ = ('x', 'y', 'z')
    
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = x, y, z
        
    def __add__(self, o): return V3(self.x + o.x, self.y + o.y, self.z + o.z)
    def __sub__(self, o): return V3(self.x - o.x, self.y - o.y, self.z - o.z)
    def __mul__(self, s): return V3(self.x * s, self.y * s, self.z * s)
    def __truediv__(self, s): return V3(self.x / s, self.y / s, self.z / s)
    def dot(self, o): return self.x * o.x + self.y * o.y + self.z * o.z
    def cross(self, o): return V3(self.y * o.z - self.z * o.y, self.z * o.x - self.x * o.z, self.x * o.y - self.y * o.x)
    def mag(self): return math.sqrt(self.x**2 + self.y**2 + self.z**2)
    def norm(self):
        m = self.mag()
        return V3(self.x/m, self.y/m, self.z/m) if m > 0.0001 else V3()
    def lerp(self, o, t): return V3(self.x + (o.x - self.x)*t, self.y + (o.y - self.y)*t, self.z + (o.z - self.z)*t)

def vcatmull(p0, p1, p2, p3, t):
    """Catmull-Rom spline interpolation for track generation."""
    t2, t3 = t * t, t * t * t
    return V3(
        0.5 * ((2 * p1.x) + (-p0.x + p2.x) * t + (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 + (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3),
        0.5 * ((2 * p1.y) + (-p0.y + p2.y) * t + (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 + (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3),
        0.5 * ((2 * p1.z) + (-p0.z + p2.z) * t + (2 * p0.z - 5 * p1.z + 4 * p2.z - p3.z) * t2 + (-p0.z + 3 * p1.z - 3 * p2.z + p3.z) * t3)
    )

# =============================================================================
# PARTICLE ENGINE
# =============================================================================
class Particle:
    """Represents a single floating point in 3D space."""
    __slots__ = ('pos', 'vel', 'life', 'max_life', 'color', 'size', 'type')
    
    def __init__(self, pos, vel, life, color, size=1, p_type="spark"):
        self.pos = pos
        self.vel = vel
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size
        self.type = p_type
        
    def update(self):
        self.pos += self.vel
        self.life -= 1
        if self.type == "spark":
            self.vel.y -= GRAVITY
            self.vel = self.vel * 0.95
        elif self.type == "smoke":
            self.vel = self.vel * 0.92
            self.size += 0.1

class ParticleSystem:
    def __init__(self):
        self.particles = []
        
    def emit_sparks(self, pos, intensity=5):
        for _ in range(intensity):
            vel = V3(random.uniform(-0.08, 0.08), random.uniform(0.05, 0.2), random.uniform(-0.08, 0.08))
            self.particles.append(Particle(V3(pos.x, pos.y, pos.z), vel, 20, YEL, 1, "spark"))
            
    def emit_smoke(self, pos, color=WIRE4):
        vel = V3(random.uniform(-0.02, 0.02), random.uniform(0.01, 0.05), random.uniform(-0.02, 0.02))
        self.particles.append(Particle(V3(pos.x, pos.y, pos.z), vel, 40, color, 1, "smoke"))
        
    def update(self):
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if p.life > 0]

# =============================================================================
# TRACK GENERATION & MANAGEMENT
# =============================================================================
class Track:
    def __init__(self, seed=42):
        self.sps = SPS
        self.hw = HW
        self.seed = seed
        self.generate()
        
    def generate(self):
        ctrl = []
        n = 12
        rnd = random.Random(self.seed)
        # Create a complex, multi-elevation loop
        for i in range(n):
            a = i / n * math.tau
            r = 50 + 25 * math.sin(a * 2 + 1.2) + rnd.uniform(-6, 6)
            y = 12 * math.sin(a * 3) + 6 * math.sin(a * 2 + 0.7)
            ctrl.append(V3(math.cos(a) * r, y, math.sin(a) * r))
            
        self.pts = []
        for i in range(n):
            p0, p1 = ctrl[(i - 1) % n], ctrl[i]
            p2, p3 = ctrl[(i + 1) % n], ctrl[(i + 2) % n]
            for j in range(self.sps):
                self.pts.append(vcatmull(p0, p1, p2, p3, j / self.sps))
                
        self.m = len(self.pts)
        self.tang = [ (self.pts[(i + 1) % self.m] - self.pts[(i - 1) % self.m]).norm() for i in range(self.m) ]
        
        head = [math.atan2(t.x, t.z) for t in self.tang]
        
        # THE FIX IS HERE
        self.curv = []
        for i in range(self.m):
            d = head[(i + 4) % self.m] - head[(i - 4) % self.m]
            while d > math.pi: d -= math.tau
            while d < -math.pi: d += math.tau
            self.curv.append(d)
            
        bank = []
        win = 20
        for i in range(self.m):
            s = sum(self.curv[(i + k) % self.m] for k in range(-win, win + 1)) / (2 * win + 1)
            bank.append(max(-0.9, min(0.9, s * 6.0)))
            
        self.right = []
        self.up = []
        for i in range(self.m):
            r0 = self.tang[i].cross(V3(0, 1, 0)).norm()
            u0 = r0.cross(self.tang[i])
            b = bank[i]
            cb, sb = math.cos(b), math.sin(b)
            self.right.append(r0 * cb + u0 * sb)
            self.up.append(u0 * cb - r0 * sb)

    def get_segment(self, s):
        i = int(s) % self.m
        return self.pts[i], self.tang[i], self.right[i], self.up[i]

# =============================================================================
# PLAYER PHYSICS & CONTROLS
# =============================================================================
class Player:
    def __init__(self, track):
        self.track = track
        self.reset()
        
    def reset(self):
        self.s = 0.0
        self.lat = 0.0
        self.v = 0.0
        self.boost = 100.0
        self.boosting = False
        self.drifting = False
        self.drift_charge = 0.0
        self.boost_lock = False
        self.lap = 0
        self.lap_start = 0
        self.lap_times = []
        self.shake = 0
        
    def update(self, inputs, frame):
        t = frame
        if t < 180: return
        
        i = int(self.s) % self.track.m
        
        # --- Drift & Boost Logic ---
        want_boost = inputs['boost']
        want_drift = inputs['drift']
        
        if self.boost <= 0: self.boost_lock = True
        elif self.boost > 30: self.boost_lock = False
        
        if want_boost and self.boost > 0 and not self.boost_lock:
            self.boosting = True
            self.boost = max(0.0, self.boost - 0.6)
        else:
            self.boosting = False
            self.boost = min(100.0, self.boost + 0.15)
            
        if want_drift and self.v > 0.4:
            self.drifting = True
            self.drift_charge += 0.5
        else:
            if self.drift_charge > 40: 
                self.boost += 30.0 # Mini-turbo reward
            self.drifting = False
            self.drift_charge = 0.0
            
        vmax = VBOOST if self.boosting else (VDRIFT_BOOST if self.drift_charge > 40 else VMAX)
        self.v += (vmax - self.v) * (0.02 if self.v < vmax else 0.05)
        
        # --- Steering ---
        steer = inputs['right'] - inputs['left']
        steer_power = 0.06 if self.drifting else 0.04
        self.lat += steer * steer_power
        self.lat += self.track.curv[i] * self.v * 0.18
        
        if self.drifting:
            self.lat *= 0.96 # Lose grip
        else:
            self.lat *= 0.98
            
        # --- Wall Collision ---
        if abs(self.lat) > 0.92:
            self.lat = max(-1.0, min(1.0, self.lat))
            self.v *= 0.97
            self.shake = 5
            self.drifting = False
            self.drift_charge = 0.0
            
        self.s += self.v

    def get_pos(self):
        i = int(self.s) % self.track.m
        p = self.track.pts[i]
        r = self.track.right[i]
        u = self.track.up[i]
        return p + r * (self.lat * HW * 0.82) + u * 0.35

# =============================================================================
# AI RIVALS
# =============================================================================
class Rival:
    def __init__(self, track, start_s, start_lat, color):
        self.track = track
        self.s = start_s
        self.lat = start_lat
        self.v = 0.0
        self.base_cruise = VMAX * random.uniform(0.95, 1.05)
        self.boost_v = VBOOST * random.uniform(0.90, 1.00)
        self.color = color
        self.boosting = False
        self.boost_timer = random.randint(60, 200)
        self.phase = random.uniform(0, math.tau)
        
    def update(self, player_s):
        i = int(self.s) % self.track.m
        self.boost_timer -= 1
        
        # Rubber-banding AI (They try to keep up if they fall behind)
        distance_to_player = player_s - self.s
        rubber_band = 1.0
        if distance_to_player > 20: rubber_band = 1.15
        elif distance_to_player < -20: rubber_band = 0.85
        
        if self.boost_timer <= 0:
            self.boosting = not self.boosting
            self.boost_timer = random.randint(60, 180) if self.boosting else random.randint(150, 300)
            
        target_v = (self.boost_v if self.boosting else self.base_cruise) * rubber_band
        self.v += (target_v - self.v) * (0.03 if self.boosting else 0.015)
        
        # Weaving logic
        wobble = math.sin(pyxel.frame_count * 0.03 + self.phase) * 0.3
        self.lat += (wobble - self.lat) * 0.03
        self.lat += self.track.curv[i] * self.v * 0.18
        self.lat = max(-0.9, min(0.9, self.lat))
        
        self.s += self.v

    def get_pos(self):
        i = int(self.s) % self.track.m
        p = self.track.pts[i]
        r = self.track.right[i]
        u = self.track.up[i]
        return p + r * (self.lat * HW * 0.82) + u * 0.35

# =============================================================================
# CAMERA & RENDER PIPELINE
# =============================================================================
class Camera:
    def __init__(self):
        self.fx = FX0
        self.pos = V3()
        self.r = V3()
        self.u = V3()
        self.f = V3()
        
    def setup(self, track, player_s, player_lat, speed_frac, shake=0):
        back = 13.0
        height = 2.2
        ci = int(player_s - back) % track.m
        self.pos = track.pts[ci] + track.up[ci] * height + track.right[ci] * (player_lat * HW * 0.4)
        
        if shake > 0:
            self.pos += V3(random.uniform(-0.1, 0.1) * (shake/5), random.uniform(-0.1, 0.1) * (shake/5), 0)
            
        ti = int(player_s + 8) % track.m
        target = track.pts[ti] + track.up[ti] * 0.6
        self.f = (target - self.pos).norm()
        self.r = self.f.cross(V3(0, 1, 0)).norm()
        self.u = self.r.cross(self.f)
        
        # Speed FOV
        self.fx = FX0 * (1.0 - 0.18 * speed_frac)
        
    def to_space(self, p):
        d = p - self.pos
        return V3(d.dot(self.r), d.dot(self.u), d.dot(self.f))

class Renderer:
    def __init__(self):
        self.camera = Camera()
        
    def draw_line_3d(self, p1, p2, color):
        """Clips a 3D line against the near plane and draws it."""
        z1, z2 = p1.z, p2.z
        if z1 < NEAR and z2 < NEAR: return
        
        if z1 < NEAR or z2 < NEAR:
            t = (NEAR - z1) / (z2 - z1)
            cx = p1.x + (p2.x - p1.x) * t
            cy = p1.y + (p2.y - p1.y) * t
            if z1 < NEAR:
                p1 = V3(cx, cy, NEAR)
            else:
                p2 = V3(cx, cy, NEAR)
                
        fx = self.camera.fx
        x1 = int(CX + fx * p1.x / p1.z)
        y1 = int(CY - fx * p1.y / p1.z)
        x2 = int(CX + fx * p2.x / p2.z)
        y2 = int(CY - fx * p2.y / p2.z)
        
        pyxel.line(x1, y1, x2, y2, color)

    def draw_ship(self, pos, tangent, right, up, scale, color, boosting):
        """Draws a complex 3D wireframe ship."""
        # Define local vertices
        nose = V3(0, 0.1, 1.8) * scale
        tl = V3(-1.0, 0, -1.0) * scale
        tr = V3(1.0, 0, -1.0) * scale
        fin = V3(0, 0.8, -0.8) * scale
        cockpit = V3(0, 0.5, 0.6) * scale
        
        # Transform to world space
        def to_world(v):
            return pos + right * v.x + up * v.y + tangent * v.z
            
        w_nose = self.camera.to_space(to_world(nose))
        w_tl = self.camera.to_space(to_world(tl))
        w_tr = self.camera.to_space(to_world(tr))
        w_fin = self.camera.to_space(to_world(fin))
        w_cockpit = self.camera.to_space(to_world(cockpit))
        
        # Draw edges
        edges = [
            (w_nose, w_tl), (w_nose, w_tr), (w_tl, w_tr), 
            (w_nose, w_fin), (w_tl, w_fin), (w_tr, w_fin),
            (w_cockpit, w_nose), (w_cockpit, w_tl), (w_cockpit, w_tr)
        ]
        
        for p1, p2 in edges:
            self.draw_line_3d(p1, p2, color)
            
        if boosting:
            # Engine trails
            t1 = self.camera.to_space(to_world(V3(0, 0.1, -1.2)))
            t2 = self.camera.to_space(to_world(V3(0, 0.1, -2.5)))
            self.draw_line_3d(w_tl, t1, PINK)
            self.draw_line_3d(w_tr, t1, PINK)
            self.draw_line_3d(t1, t2, YEL)

    def render_track(self, track, s, travel, particle_system):
        base = int(s - 15)
        prev_l, prev_r = None, None
        
        for k in range(0, 250, 2):
            j = (base + k) % track.m
            p, rt, uv = track.pts[j], track.right[j], track.up[j]
            
            # Track Edges
            w_l = p - rt * HW
            w_r = p + rt * HW
            
            l_space = self.camera.to_space(w_l)
            r_space = self.camera.to_space(w_r)
            
            # Depth Color
            z = l_space.z
            if z < 6: col = CYAN
            elif z < 12: col = NEON
            elif z < 25: col = WIRE5
            elif z < 45: col = WIRE4
            else: col = WIRE2
            
            if prev_l:
                self.draw_line_3d(prev_l, l_space, col)
                self.draw_line_3d(prev_r, r_space, col)
                
            # Cross-ties (Strobe effect)
            if (base + k) % 8 == 0:
                bright = ((base + k - travel) % 64) < 20
                self.draw_line_3d(l_space, r_space, WHITE if bright else WIRE3)
                
            # Wall Posts
            if (base + k) % 16 == 0:
                w_lw = p - rt * HW + uv * 1.2
                w_rw = p + rt * HW + uv * 1.2
                lw_space = self.camera.to_space(w_lw)
                rw_space = self.camera.to_space(w_rw)
                w_col = PINK if z < 20 else col
                self.draw_line_3d(l_space, lw_space, w_col)
                self.draw_line_3d(r_space, rw_space, w_col)
                
            prev_l, prev_r = l_space, r_space

    def render_particles(self, particles):
        for p in particles:
            c = self.camera.to_space(p.pos)
            if c.z > NEAR:
                x = int(CX + self.camera.fx * c.x / c.z)
                y = int(CY - self.camera.fx * c.y / c.z)
                if 0 <= x < W and 0 <= y < H:
                    pyxel.pset(x, y, p.color)

# =============================================================================
# UI & HUD
# =============================================================================
class HUD:
    @staticmethod
    def draw_text(x, y, text, col):
        pyxel.text(x, y, text, col)
        
    @staticmethod
    def draw_minimap(track, player, rivals, x, y, w, h):
        pyxel.rectb(x, y, w, h, WIRE4)
        # Draw track outline
        for i in range(0, track.m, 10):
            p = track.pts[i]
            mx = x + int((p.x + 100) / 200 * w)
            my = y + int((p.z + 100) / 200 * h)
            if x <= mx < x+w and y <= my < y+h:
                pyxel.pset(mx, my, WIRE3)
        # Draw player
        pi = int(player.s) % track.m
        pp = track.pts[pi]
        px = x + int((pp.x + 100) / 200 * w)
        py = y + int((pp.z + 100) / 200 * h)
        pyxel.circ(px, py, 1, WHITE)
        # Draw rivals
        for rv in rivals:
            ri = int(rv.s) % track.m
            rp = track.pts[ri]
            rx = x + int((rp.x + 100) / 200 * w)
            ry = y + int((rp.z + 100) / 200 * h)
            pyxel.circ(rx, ry, 1, rv.color)

    @staticmethod
    def draw_hud(player, frame, place):
        t = frame
        # Countdown
        if t < 240:
            s = "GO!" if t >= 180 else str(max(1, 3 - t // 60))
            pyxel.text(CX - len(s)*2, 70, s, YEL if t % 20 < 10 else WHITE)
            
        # Timers
        pyxel.text(6, 6, f"LAP {min(player.lap + 1, LAPS)}/{LAPS}", WHITE)
        if t >= 180:
            cs = int((t - player.lap_start) * 100 / FPS)
            pyxel.text(6, 16, f"{cs // 6000}:{cs // 100 % 60:02d}.{cs % 100:02d}", CYAN)
            
        # Position
        ord_word = {1: "1ST", 2: "2ND", 3: "3RD"}[place]
        pyxel.text(6, H - 12, ord_word, YEL if place == 1 else WHITE)
        
        # Speed & Boost Bars
        sp = int(56 * player.v / VBOOST)
        pyxel.rectb(W - 66, 8, 58, 5, WIRE4)
        pyxel.rect(W - 65, 9, sp, 3, YEL if player.boosting else CYAN)
        
        bs = int(56 * player.boost / 100)
        pyxel.rectb(W - 66, 16, 58, 5, WIRE4)
        pyxel.rect(W - 65, 17, bs, 3, YEL)
        pyxel.text(W - 66, 24, "BOOST", WHITE)
        
        # Drift Meter
        if player.drifting:
            pyxel.text(CX - 20, H - 20, "DRIFT!", YEL if player.drift_charge > 40 else WHITE)

# =============================================================================
# ENVIRONMENT (Background)
# =============================================================================
class Environment:
    @staticmethod
    def draw(camera):
        pyxel.cls(BG)
        
        # Parallax Stars
        for i in range(50):
            sx = (i * 73 + int(camera.pos.y * 10)) % W
            sy = (i * 43) % HORIZON
            pyxel.pset(sx, sy, DIM if i % 3 else WIRE3)
            
        # Synthwave Sun
        sun_y = HORIZON - 10
        for y in range(sun_y - 30, sun_y + 30):
            if y < HORIZON:
                width = int(math.sqrt(max(0, 900 - (y - sun_y)**2)))
                col = SUN if y % 8 < 4 else BG
                pyxel.line(CX - width, y, CX + width, y, col)
                
        # Horizon Grid
        pyxel.line(0, HORIZON, W, HORIZON, WIRE4)
        for i in range(-10, 11):
            px = CX + int(i * 40)
            pyxel.line(CX, HORIZON, px, H, WIRE2)
        for i in range(1, 10):
            gy = HORIZON + (i * i * 2)
            if gy < H:
                pyxel.line(0, gy, W, gy, WIRE2)

# =============================================================================
# MAIN GAME ENGINE
# =============================================================================
class Game:
    def __init__(self):
        pyxel.init(W, H, title="WRENNA-OVERDRIVE: GLORIOUS", fps=FPS, display_scale=3, quit_key=pyxel.KEY_ESCAPE)
        for i, c in enumerate(PALETTE):
            pyxel.colors[i] = c
            
        self.track = Track(seed=42)
        self.player = Player(self.track)
        self.renderer = Renderer()
        self.particles = ParticleSystem()
        self.state = "TITLE"
        self.frame = 0
        self.best = None
        
        # Initialize Rivals
        self.rivals = [
            Rival(self.track, -8.0, 0.15, PINK),
            Rival(self.track, -14.0, -0.2, PUR)
        ]
        
        # Audio Fallback
        self.init_audio()
        pyxel.run(self.update, self.draw)
        
    def init_audio(self):
        try:
            # Attempt to load external assets
            pyxel.sounds[1].pcm("assets_wrenna_overdrive/sfx_count.ogg")
            pyxel.sounds[2].pcm("assets_wrenna_overdrive/sfx_go.ogg")
            pyxel.sounds[3].pcm("assets_wrenna_overdrive/sfx_lap.ogg")
            pyxel.sounds[4].pcm("assets_wrenna_overdrive/sfx_scrape.ogg")
            pyxel.sounds[5].pcm("assets_wrenna_overdrive/sfx_boost.ogg")
        except Exception:
            # Synthesized fallbacks
            pyxel.sounds[1].set("a2", "s", "4", "n", 4)
            pyxel.sounds[2].set("a3c4e4", "s", "666", "n", 5)
            pyxel.sounds[3].set("c3e3g3c4", "p", "6543", "s", 4)
            pyxel.sounds[4].set("c2", "n", "3", "f", 2)
            pyxel.sounds[5].set("f2a2c3", "t", "444", "s", 3)

    def reset_race(self):
        self.player.reset()
        self.state = "RACE"
        self.frame = 0
        for i, rv in enumerate(self.rivals):
            rv.s = -8.0 if i == 0 else -14.0
            rv.v = 0.0
            
    def update(self):
        self.frame += 1
        
        if self.state == "TITLE":
            if pyxel.btnp(pyxel.KEY_Z) or pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.KEY_RETURN):
                self.reset_race()
                
        elif self.state == "RACE":
            inputs = {
                'left': pyxel.btn(pyxel.KEY_LEFT) or pyxel.btn(pyxel.KEY_A),
                'right': pyxel.btn(pyxel.KEY_RIGHT) or pyxel.btn(pyxel.KEY_D),
                'boost': pyxel.btn(pyxel.KEY_UP) or pyxel.btn(pyxel.KEY_Z) or pyxel.btn(pyxel.KEY_SPACE),
                'drift': pyxel.btn(pyxel.KEY_SHIFT) or pyxel.btn(pyxel.KEY_X)
            }
            
            if self.frame >= 180:
                self.player.update(inputs, self.frame)
                
                # Update Rivals
                for rv in self.rivals:
                    rv.update(self.player.s + self.player.lap * self.track.m)
                    
                # Particle Emissions
                if self.player.boosting:
                    self.particles.emit_sparks(self.player.get_pos(), 2)
                if self.player.drifting:
                    self.particles.emit_smoke(self.player.get_pos(), PINK)
                    
                # Wall collision logic
                if abs(self.player.lat) > 0.92 and random.random() < 0.3:
                    self.particles.emit_sparks(self.player.get_pos(), 3)
                    if self.frame % 10 == 0:
                        pyxel.play(2, 4) # Scrape sound
                        
            self.particles.update()
            
            # Lap tracking
            if self.player.s >= self.track.m:
                self.player.s -= self.track.m
                self.player.lap += 1
                self.player.lap_times.append(self.frame - self.player.lap_start)
                self.player.lap_start = self.frame
                
                if self.player.lap >= LAPS:
                    self.state = "RESULT"
                    self.best = min(self.player.lap_times)
                    pyxel.play(1, 5)
                else:
                    pyxel.play(1, 3)
                    
            if pyxel.btnp(pyxel.KEY_R):
                self.state = "TITLE"
                
        elif self.state == "RESULT":
            if self.frame > 60 and (pyxel.btnp(pyxel.KEY_Z) or pyxel.btnp(pyxel.KEY_R)):
                self.state = "TITLE"

    def draw(self):
        if self.state == "TITLE":
            Environment.draw(self.renderer.camera)
            self.renderer.camera.setup(self.track, (self.frame * 0.5) % self.track.m, 0, 0.2)
            self.renderer.render_track(self.track, (self.frame * 0.5) % self.track.m, self.frame, self.particles)
            
            # Title Text
            pyxel.text(CX - 40, 50, "WRENNA-OVERDRIVE", CYAN)
            pyxel.text(CX - 55, 60, "GLORIOUS EDITION", PINK)
            if (self.frame // 15) % 2 == 0:
                pyxel.text(CX - 45, 100, "PRESS Z TO RACE", WHITE)
                
        elif self.state == "RACE":
            self.renderer.camera.setup(self.track, self.player.s, self.player.lat, self.player.v / VBOOST, self.player.shake)
            Environment.draw(self.renderer.camera)
            self.renderer.render_track(self.track, self.player.s, self.frame, self.particles)
            
            # Render Rivals (Back to Front)
            rivals_sorted = sorted(self.rivals, key=lambda rv: -rv.s)
            for rv in rivals_sorted:
                i = int(rv.s) % self.track.m
                self.renderer.draw_ship(rv.get_pos(), self.track.tang[i], self.track.right[i], self.track.up[i], 0.6, rv.color, rv.boosting)
                
            # Render Player
            i = int(self.player.s) % self.track.m
            p_col = YEL if self.player.boosting else WHITE
            self.renderer.draw_ship(self.player.get_pos(), self.track.tang[i], self.track.right[i], self.track.up[i], 0.6, p_col, self.player.boosting)
            
            self.renderer.render_particles(self.particles.particles)
            
            # Calculate Place
            my_total = self.player.lap * self.track.m + self.player.s
            ahead = sum(1 for rv in self.rivals if rv.s > my_total)
            place = 1 + ahead
            
            HUD.draw_hud(self.player, self.frame, place)
            HUD.draw_minimap(self.track, self.player, self.rivals, W - 54, H - 44, 48, 36)
            
        elif self.state == "RESULT":
            Environment.draw(self.renderer.camera)
            pyxel.rect(CX - 70, 40, 140, 90, BG)
            pyxel.rectb(CX - 70, 40, 140, 90, CYAN)
            pyxel.text(CX - 20, 50, "RACE COMPLETE", WHITE)
            
            total = sum(self.player.lap_times)
            pyxel.text(CX - 40, 70, f"TOTAL: {total // 60}:{total % 60:02d}", CYAN)
            
            for i, lt in enumerate(self.player.lap_times):
                pyxel.text(CX - 40, 85 + i*10, f"LAP {i+1}: {lt // 60}:{lt % 60:02d}", WIRE5)
                
            if self.frame > 60 and (self.frame // 15) % 2 == 0:
                pyxel.text(CX - 30, 115, "PRESS Z TO RESTART", WHITE)

if __name__ == "__main__":
    Game()