"""
camera.py: Ball detection using ArduCAM

Pins: SPI0 + I2C0 (see arducam.py)
"""

import time
import math
import gc
from arducam import ArduCAM

IMG_W = 320;  IMG_H = 240;  TILE = 16
COLS  = IMG_W // TILE;      ROWS = IMG_H // TILE

MIN_BLOB_TILES        = 1
CIRCULARITY_THRESHOLD = 0.10
DISTANCE_SCALE        = 98
_STRIDE               = 4

COLOUR_TARGETS = [
    ("GREEN",  70, 165, 0.25, 0.10),
    ("RED",     0,  15, 0.45, 0.15),
    ("RED",   345, 360, 0.45, 0.15),
    ("BLUE",  195, 260, 0.40, 0.15),
]

def _rgb565_to_rgb(hi, lo):
    px = (hi << 8) | lo
    r = ((px >> 11) & 0x1F) << 3
    g = ((px >>  5) & 0x3F) << 2
    b = ( px        & 0x1F) << 3
    return r, g, b

def _rgb_to_hsv(r, g, b):
    r, g, b = r / 255.0, g / 255.0, b / 255.0
    mx = max(r, g, b); mn = min(r, g, b); df = mx - mn
    v  = mx
    s  = (df / mx) if mx != 0 else 0.0
    if df == 0:    h = 0.0
    elif mx == r:  h = (60 * ((g - b) / df)) % 360
    elif mx == g:  h = (60 * ((b - r) / df) + 120) % 360
    else:          h = (60 * ((r - g) / df) + 240) % 360
    return h, s, v

def _match_colour(r, g, b):
    h, s, v = _rgb_to_hsv(r, g, b)
    for name, h_lo, h_hi, s_min, v_min in COLOUR_TARGETS:
        if s < s_min or v < v_min:
            continue
        if h_lo <= h_hi:
            if h_lo <= h <= h_hi: return name
        else:
            if h >= h_lo or h <= h_hi: return name
    return None

class StreamingDetector:
    def __init__(self):
        self.tiles     = [[0, 0, 0, 0] for _ in range(ROWS * COLS)]
        self._byte_pos = 0

    def reset(self):
        for t in self.tiles: t[0] = t[1] = t[2] = t[3] = 0
        self._byte_pos = 0

    def feed(self, chunk, length):
        i = 0; pos = self._byte_pos
        while i + 1 < length:
            pixel_index = pos // 2
            x = pixel_index % IMG_W
            y = pixel_index // IMG_W
            if y >= IMG_H: break
            if (x % _STRIDE == 0) and (y % _STRIDE == 0):
                tc = x // TILE; tr = y // TILE
                if tc < COLS and tr < ROWS:
                    r, g, b = _rgb565_to_rgb(chunk[i], chunk[i+1])
                    t = self.tiles[tr * COLS + tc]
                    t[0] += r; t[1] += g; t[2] += b; t[3] += 1
            pos += 2; i += 2
        self._byte_pos = pos

    def get_tile_colour(self, tr, tc):
        t = self.tiles[tr * COLS + tc]; n = t[3]
        return (t[0] // n, t[1] // n, t[2] // n) if n else None

def _circularity(match_grid):
    area = sum(1 for r in range(ROWS) for c in range(COLS) if match_grid[r][c])
    if area == 0: return 0.0
    perimeter = 0
    for r in range(ROWS):
        for c in range(COLS):
            if not match_grid[r][c]: continue
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if nr<0 or nr>=ROWS or nc<0 or nc>=COLS or not match_grid[nr][nc]:
                    perimeter += 1
    if perimeter == 0: return 1.0
    return (4 * math.pi * area) / (perimeter ** 2)

def _centroid(match_grid):
    sx = sy = n = 0
    for r in range(ROWS):
        for c in range(COLS):
            if match_grid[r][c]: sx += c; sy += r; n += 1
    if n == 0: return 0.5, 0.5
    return sx / n / (COLS - 1), sy / n / (ROWS - 1)

def detect_ball(detector):
    match = [[False]*COLS for _ in range(ROWS)]
    votes = {}
    for r in range(ROWS):
        for c in range(COLS):
            rgb = detector.get_tile_colour(r, c)
            if rgb is None: continue
            name = _match_colour(*rgb)
            if name:
                match[r][c] = True
                votes[name] = votes.get(name, 0) + 1
    count = sum(1 for r in range(ROWS) for c in range(COLS) if match[r][c])
    if count < MIN_BLOB_TILES:
        return None, count, 0.0, (0.5, 0.5), None
    circ   = _circularity(match)
    cx, cy = _centroid(match)
    colour = max(votes, key=votes.get) if votes else None
    if circ < CIRCULARITY_THRESHOLD:
        return None, count, circ, (cx, cy), None
    dist = DISTANCE_SCALE / math.sqrt(count)
    return colour, count, circ, (cx, cy), dist

print("[CAM] Initialising camera...")
_cam      = ArduCAM()
_detector = StreamingDetector()
print("[CAM] Ready")

def is_ball():
    gc.collect()
    try:
        _detector.reset()
        _cam.capture_frame(_detector.feed)
    except RuntimeError as e:
        print("[CAM] Error:", e)
        return False
    colour, count, circ, _, dist = detect_ball(_detector)
    return colour is not None

def scan_ball():
    gc.collect()
    try:
        _detector.reset()
        _cam.capture_frame(_detector.feed)
    except RuntimeError as e:
        print("[CAM] Error:", e)
        return None, 0.5, None
    colour, count, circ, (cx, cy), dist = detect_ball(_detector)
    return colour, cx, dist
