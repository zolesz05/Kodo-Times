"""Draw KodoTimes/Textures/onyxia_map.tga: our own top-down sketch of Onyxia's Lair for the Infó / Taktika tab.

Not a screenshot or a copy of any map: a schematic drawn here from shapes (the round main chamber with the tunnel from
the south, the two egg caves at the sides, the floor cracks), with the positions the tactic text explains: Onyxia at the
north end with the main tank, melee at her flanks, the raid spread in the room, the Deep Breath lane, the whelps' way in
and the lava cracks of phase 3. The colours are the raid window's Horde palette (dark warm glass, bronze, Horde red).

512 x 512 (the client loads only power-of-two textures), 32-bit uncompressed TGA, bottom-left origin. Plain Python with
no dependency, and nothing but +, -, *, / and sqrt per pixel, so every run gives the same bytes on any machine (no
Pillow version to drift with). tools/check_raid_tactics.py renders it again and compares.

    python tools/make_onyxia_map.py            # (re)write the texture
    python tools/make_onyxia_map.py --check    # exit 1 when the texture differs from what this draws
"""
from pathlib import Path
import math
import sys

SIZE = 512
OUT = Path(__file__).resolve().parents[1] / 'KodoTimes' / 'Textures' / 'onyxia_map.tga'


def hexc(s):
    return tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))


# Theme.lua's raid window colours, and a few of the same warmth
GLASS = hexc('140C0B')      # C.hordeGlass
ROCK = hexc('2A1A15')
FLOOR = hexc('5A4334')
FLOOR_EDGE = hexc('3A2A21')
BRONZE = hexc('C28E4E')     # C.bronze
BRONZE_PALE = hexc('E9CB98')  # C.bronzePale
HORDE = hexc('B3261E')      # C.horde
EMBER = hexc('FF8A2A')
EGG = hexc('D8C8A8')
RAID = hexc('F2E6D0')
HEAL = hexc('8FD07A')


class Canvas:
    def __init__(self, size):
        self.size = size
        self.px = [[0.0, 0.0, 0.0, 0.0] for _ in range(size * size)]

    def paint(self, bbox, coverage, color, alpha=1.0):
        """Blend color over every pixel of bbox (x0, y0, x1, y1) by coverage(x, y) in 0..1 (pixel centres)."""
        x0, y0, x1, y1 = bbox
        x0, y0 = max(0, int(x0) - 1), max(0, int(y0) - 1)
        x1, y1 = min(self.size, int(x1) + 2), min(self.size, int(y1) + 2)
        r, g, b = color
        for y in range(y0, y1):
            row = y * self.size
            py = y + 0.5
            for x in range(x0, x1):
                c = coverage(x + 0.5, py)
                if c <= 0:
                    continue
                a = alpha * (c if c < 1 else 1.0)
                p = self.px[row + x]
                p[0] += (r - p[0]) * a
                p[1] += (g - p[1]) * a
                p[2] += (b - p[2]) * a
                p[3] += (1.0 - p[3]) * a

    def tga(self):
        # descriptor 0x08: 8 alpha bits, rows from the bottom up, as the addon's other textures are saved
        head = bytes([0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                      self.size & 255, self.size >> 8, self.size & 255, self.size >> 8, 32, 0x08])
        out = bytearray(head)
        for y in range(self.size - 1, -1, -1):
            for p in self.px[y * self.size:(y + 1) * self.size]:
                out += bytes((q(p[2]), q(p[1]), q(p[0]), q(p[3])))
        return bytes(out)


def q(v):
    return max(0, min(255, int(v * 255 + 0.5)))


def aa(d):
    """Coverage of a pixel whose centre is d pixels outside the shape's edge (negative: inside)."""
    return 0.5 - d


# signed distances (pixels; negative inside)
def d_circle(cx, cy, r):
    return lambda x, y: math.sqrt((x - cx) ** 2 + (y - cy) ** 2) - r


def d_ellipse(cx, cy, rx, ry):
    def d(x, y):
        px, py = (x - cx), (y - cy)
        k0 = math.sqrt((px / rx) ** 2 + (py / ry) ** 2)
        k1 = math.sqrt((px / (rx * rx)) ** 2 + (py / (ry * ry)) ** 2)
        if k1 == 0:
            return -min(rx, ry)
        return k0 * (k0 - 1) / k1
    return d


def d_segment(ax, ay, bx, by, r):
    vx, vy = bx - ax, by - ay
    ll = vx * vx + vy * vy

    def d(x, y):
        t = ((x - ax) * vx + (y - ay) * vy) / ll if ll else 0.0
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        return math.sqrt((x - ax - t * vx) ** 2 + (y - ay - t * vy) ** 2) - r
    return d


def d_polygon(points):
    n = len(points)

    def d(x, y):
        best, inside = None, False
        for i in range(n):
            ax, ay = points[i]
            bx, by = points[(i + 1) % n]
            vx, vy = bx - ax, by - ay
            ll = vx * vx + vy * vy
            t = ((x - ax) * vx + (y - ay) * vy) / ll if ll else 0.0
            t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            dist = (x - ax - t * vx) ** 2 + (y - ay - t * vy) ** 2
            best = dist if best is None or dist < best else best
            if (ay > y) != (by > y) and x < ax + (y - ay) * vx / vy:
                inside = not inside
        best = math.sqrt(best)
        return -best if inside else best
    return d


def d_round_rect(x0, y0, x1, y1, r):
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r

    def d(x, y):
        qx, qy = abs(x - cx) - hx, abs(y - cy) - hy
        out = math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2)
        return out + min(max(qx, qy), 0) - r
    return d


def fill(cv, d, bbox, color, alpha=1.0):
    cv.paint(bbox, lambda x, y: aa(d(x, y)), color, alpha)


def ring(cv, d, bbox, width, color, alpha=1.0):
    cv.paint(bbox, lambda x, y: aa(abs(d(x, y)) - width / 2), color, alpha)


def soft(cv, d, bbox, color, alpha, spread):
    """A glow: full inside, fading out over spread pixels."""
    def cov(x, y):
        v = d(x, y)
        return 1.0 if v <= 0 else (1 - v / spread if v < spread else 0.0)
    cv.paint(bbox, lambda x, y: cov(x, y) ** 2, color, alpha)


def segment(cv, a, b, width, color, alpha=1.0):
    r = width / 2
    box = (min(a[0], b[0]) - r - 2, min(a[1], b[1]) - r - 2, max(a[0], b[0]) + r + 2, max(a[1], b[1]) + r + 2)
    fill(cv, d_segment(a[0], a[1], b[0], b[1], r), box, color, alpha)


def polyline(cv, points, width, color, alpha=1.0):
    for a, b in zip(points, points[1:]):
        segment(cv, a, b, width, color, alpha)


def disc(cv, cx, cy, r, color, alpha=1.0):
    fill(cv, d_circle(cx, cy, r), (cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2), color, alpha)


def polygon(cv, points, color, alpha=1.0):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    fill(cv, d_polygon(points), (min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2), color, alpha)


def arrow(cv, a, b, width, head, color, alpha=1.0):
    """A line from a to b with a triangular head at b."""
    vx, vy = b[0] - a[0], b[1] - a[1]
    ll = math.sqrt(vx * vx + vy * vy)
    ux, uy = vx / ll, vy / ll
    base = (b[0] - ux * head, b[1] - uy * head)
    segment(cv, a, base, width, color, alpha)
    polygon(cv, [b, (base[0] - uy * head * 0.6, base[1] + ux * head * 0.6),
                 (base[0] + uy * head * 0.6, base[1] - ux * head * 0.6)], color, alpha)


def dashed(cv, a, b, width, dash, gap, color, alpha=1.0):
    vx, vy = b[0] - a[0], b[1] - a[1]
    ll = math.sqrt(vx * vx + vy * vy)
    t = 0.0
    while t < ll:
        e = min(t + dash, ll)
        segment(cv, (a[0] + vx * t / ll, a[1] + vy * t / ll), (a[0] + vx * e / ll, a[1] + vy * e / ll), width, color, alpha)
        t = e + gap


def circle_points(cx, cy, r, n):
    """n points on a circle, from a rational parametrisation (no sin / cos: the same on every machine)."""
    pts = []
    for i in range(n):
        # t walks tan(angle / 4) over the four quarter turns
        quarter, f = divmod(i * 4, n)
        t = f / n                              # 0 .. 1 within this quarter (tan of 0 .. 45 degrees, roughly even)
        x, y = (1 - t * t) / (1 + t * t), 2 * t / (1 + t * t)
        for _ in range(quarter):
            x, y = -y, x
        pts.append((cx + r * x, cy + r * y))
    return pts


def noise(ix, iy):
    """A deterministic value in 0..1 for an integer grid point."""
    h = (ix * 374761393 + iy * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535


def value_noise(x, y, cell):
    gx, gy = x / cell, y / cell
    ix, iy = int(gx), int(gy)
    fx, fy = gx - ix, gy - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = noise(ix, iy), noise(ix + 1, iy)
    c, d = noise(ix, iy + 1), noise(ix + 1, iy + 1)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def render():
    cv = Canvas(SIZE)
    frame = d_round_rect(4, 4, SIZE - 4, SIZE - 4, 28)
    full = (0, 0, SIZE, SIZE)
    # the backdrop: dark warm glass with a bronze frame (the corners stay transparent)
    fill(cv, frame, full, GLASS)
    # rock, a little lighter towards the middle
    rock = d_circle(256, 252, 236)
    soft(cv, rock, full, ROCK, 0.9, 60)

    # the floor: main chamber, the tunnel from the south, the two egg caves and their mouths
    chamber = d_ellipse(256, 236, 158, 150)
    tunnel = d_segment(256, 380, 286, 470, 30)
    west, east = d_ellipse(84, 262, 58, 82), d_ellipse(428, 262, 58, 82)
    west_mouth, east_mouth = d_segment(128, 258, 140, 248, 34), d_segment(384, 258, 372, 248, 34)

    def floor_d(x, y):
        return min(chamber(x, y), tunnel(x, y), west(x, y), east(x, y), west_mouth(x, y), east_mouth(x, y))

    fill(cv, floor_d, (16, 70, 496, 506), FLOOR_EDGE)

    def floor_cov(x, y):
        return aa(floor_d(x, y) + 6)

    def floor_col(x, y):
        n = value_noise(x, y, 18) * 0.6 + value_noise(x, y, 6) * 0.4
        return n

    # stony floor: the edge colour inside, lighter patches from the noise
    x0, y0, x1, y1 = 16, 70, 496, 506
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = floor_cov(x + 0.5, y + 0.5)
            if c <= 0:
                continue
            c = min(c, 1.0)
            n = floor_col(x + 0.5, y + 0.5)
            p = cv.px[y * SIZE + x]
            tone = 0.82 + 0.36 * n
            for k in range(3):
                p[k] += (FLOOR[k] * tone - p[k]) * c
    ring(cv, floor_d, (16, 70, 496, 506), 3, BRONZE, 0.55)

    # eggs in the side caves (the whelps hatch there)
    for cx, cy in ((70, 222), (92, 236), (64, 252), (88, 270), (70, 292), (96, 304), (78, 322)):
        for ex in (cx, SIZE - cx):
            fill(cv, d_ellipse(ex, cy, 7, 9), (ex - 9, cy - 11, ex + 9, cy + 11), EGG, 0.85)
            ring(cv, d_ellipse(ex, cy, 7, 9), (ex - 10, cy - 12, ex + 10, cy + 12), 1.5, FLOOR_EDGE, 0.8)

    # phase 3: lava cracks in the floor (they erupt during the fear)
    cracks = [
        [(196, 186), (182, 214), (192, 240), (170, 268), (176, 300)],
        [(318, 190), (334, 222), (320, 250), (342, 276), (330, 310)],
        [(228, 300), (246, 322), (232, 346), (252, 368)],
        [(286, 296), (276, 326), (292, 352)],
    ]
    for pts in cracks:
        polyline(cv, pts, 9, EMBER, 0.18)
        polyline(cv, pts, 3.2, EMBER, 0.95)

    # phase 2: the Deep Breath lane, from Onyxia's side across the room (stand out of it)
    lane = d_segment(256, 120, 256, 400, 34)
    fill(cv, lane, (210, 80, 302, 440), HORDE, 0.22)
    dashed(cv, (222, 120), (222, 396), 2.4, 10, 7, HORDE, 0.95)
    dashed(cv, (290, 120), (290, 396), 2.4, 10, 7, HORDE, 0.95)
    arrow(cv, (256, 300), (256, 404), 5, 18, HORDE, 0.95)
    # her flight in phase 2: a dashed circle over the room
    pts = circle_points(256, 236, 112, 64)
    for i in range(0, len(pts), 2):
        segment(cv, pts[i], pts[(i + 1) % len(pts)], 2.2, BRONZE_PALE, 0.7)

    # whelps coming out of the caves
    for a, b in (((124, 214), (178, 192)), ((124, 312), (178, 330)), ((388, 214), (334, 192)), ((388, 312), (334, 330))):
        arrow(cv, a, b, 3.5, 12, EMBER, 0.9)

    # Onyxia (phases 1 and 3): at the north end, head to the wall, tail to the room
    wing_l = [(256, 128), (196, 112), (176, 146), (214, 148), (240, 156)]
    wing_r = [(256, 128), (316, 112), (336, 146), (298, 148), (272, 156)]
    polygon(cv, wing_l, HORDE, 0.9)
    polygon(cv, wing_r, HORDE, 0.9)
    fill(cv, d_ellipse(256, 138, 16, 30), (236, 104, 276, 172), HORDE)
    fill(cv, d_ellipse(256, 100, 9, 12), (244, 86, 268, 114), HORDE)
    segment(cv, (256, 166), (256, 206), 6, HORDE)
    segment(cv, (256, 204), (268, 222), 4, HORDE)
    ring(cv, d_ellipse(256, 138, 16, 30), (236, 104, 276, 172), 2, BRONZE_PALE, 0.9)

    # the main tank, north of her head
    disc(cv, 256, 80, 11, BRONZE)
    ring(cv, d_circle(256, 80, 11), (242, 66, 270, 94), 2.5, BRONZE_PALE)
    # melee at her flanks (never in front, never behind)
    for x, y in ((214, 172), (198, 162), (298, 172), (314, 162)):
        disc(cv, x, y, 6.5, RAID)
        ring(cv, d_circle(x, y, 6.5), (x - 9, y - 9, x + 9, y + 9), 1.5, FLOOR_EDGE)
    # ranged and healers spread in the room, out of the lane
    for x, y in ((150, 196), (140, 236), (156, 280), (180, 330), (204, 364),
                 (362, 196), (372, 236), (356, 280), (332, 330), (308, 364)):
        disc(cv, x, y, 6, RAID)
    for x, y in ((166, 240), (346, 240), (216, 386), (296, 386)):
        disc(cv, x, y, 6, HEAL)

    # the frame
    ring(cv, frame, full, 3, BRONZE, 0.9)
    return cv.tga()


def main(argv):
    data = render()
    if '--check' in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        print(f'{OUT.name}: {"the same as drawn" if same else "DIFFERS from what this script draws"}')
        return 0 if same else 1
    OUT.write_bytes(data)
    print(f'wrote {OUT} ({len(data)} bytes, {SIZE}x{SIZE})')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
