"""Draw the Raid Management window's material (0.13.0): KodoTimes/Textures/raid_panel, raid_button, raid_inset,
raid_frame and raid_header.tga.

Our own drawings, made here from shapes and a hashed noise, in the window's Horde palette (Theme.lua's C.hordeGlass,
C.hordeDeep, C.horde, C.bronze, C.bronzePale):

- raid_panel, raid_button, raid_inset (128 x 64): two 64 x 64 cells side by side, each a rounded rectangle with the
  corner of Theme.lua's round.tga (radius 16, so ns.Slice's frac 0.25 and the roundline edge fit it). The left cell
  is the body, white to grey: RaidUI tints it with the fill colour (C.hordeGlass, C.horde, C.gold ...), so it only
  gives the relief - a panel lit softly from above with a faint cloudy grain, a raised (embossed) button lighter at
  the top and darker at the bottom, a sunken edit field shaded under its top edge. The right cell is the light, added
  (blend mode ADD) in the edge colour: the lit rim of the bevel, the button's gloss, the panel's grain, the inset's
  lower lip. Both cells are 9-slices: what is in the bands along the edges depends only on the distance to that edge,
  the middle only on where it is in the middle, so the cells stretch to any size without smearing.
- raid_frame (128 x 128): the window's ornate frame, a 9-slice with 32 px corners: a dark outer edge, a bronze line
  lit from above, a fine inner line, and at each corner a bronze diamond with a Horde red stone and the line thickened
  along both edges. All of it within 14 px of the edge, where nothing of the window's content is.
- raid_header (512 x 128): a mountain range behind the header's red gradient, two ridges in dark Horde red with a red
  rim of light and a haze above the far one, fading out at the bottom and at both ends.

Sizes are powers of two (the client loads nothing else), 32-bit uncompressed TGA with the descriptor of the addon's
other textures (0x08: 8 alpha bits, rows from the bottom up). Plain Python with no dependency, and nothing but +, -,
*, /, sqrt and integer hashing per pixel, so every run gives the same bytes on any machine. tools/check_raid_textures.py
renders them again and compares.

    python tools/make_raid_textures.py            # (re)write the textures
    python tools/make_raid_textures.py --check    # exit 1 when a texture differs from what this script draws
"""
from pathlib import Path
import math
import sys

OUT = Path(__file__).resolve().parents[1] / 'KodoTimes' / 'Textures'
NAMES = ('raid_panel', 'raid_button', 'raid_inset', 'raid_frame', 'raid_header')


def hexc(s):
    return tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))


# Theme.lua's raid window colours
GLASS = hexc('140C0B')        # C.hordeGlass
DEEP = hexc('4A1410')         # C.hordeDeep
HORDE = hexc('B3261E')        # C.horde
BRONZE = hexc('C28E4E')       # C.bronze
BRONZE_PALE = hexc('E9CB98')  # C.bronzePale


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def smooth(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3 - 2 * t)


def bump(x, centre, half):
    """1 at centre, falling smoothly to 0 at centre +- half."""
    t = clamp(1 - abs(x - centre) / half)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def hash01(ix, iy, seed):
    """A number in [0, 1) from integer lattice coordinates (32-bit integer hashing)."""
    h = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967296


def noise(x, y, cell, seed):
    """Smooth value noise in [0, 1): the hashed lattice every cell texels, blended (x, y >= 0)."""
    gx, gy = x / cell, y / cell
    ix, iy = int(gx), int(gy)
    fx, fy = gx - ix, gy - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hash01(ix, iy, seed), hash01(ix + 1, iy, seed)
    c, d = hash01(ix, iy + 1, seed), hash01(ix + 1, iy + 1, seed)
    top, bottom = a + (b - a) * sx, c + (d - c) * sx
    return top + (bottom - top) * sy


def noise1(x, cell, seed):
    """Smooth 1D value noise in [0, 1)."""
    g = x / cell
    i = int(g)
    f = g - i
    s = f * f * (3 - 2 * f)
    a, b = hash01(i, 0, seed), hash01(i + 1, 0, seed)
    return a + (b - a) * s


class Image:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [(0.0, 0.0, 0.0, 0.0)] * (w * h)

    def set(self, x, y, rgba):
        self.px[y * self.w + x] = rgba

    def tga(self):
        # descriptor 0x08: 8 alpha bits, rows from the bottom up, as the addon's other textures are saved
        head = bytes([0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                      self.w & 255, self.w >> 8, self.h & 255, self.h >> 8, 32, 0x08])
        out = bytearray(head)
        for y in range(self.h - 1, -1, -1):
            for r, g, b, a in self.px[y * self.w:(y + 1) * self.w]:
                out += bytes((q(b), q(g), q(r), q(a)))
        return bytes(out)


def q(v):
    return max(0, min(255, int(v * 255 + 0.5)))


# ---------------------------------------------------------------------------------------------------------------
# the rounded rectangle of a cell
CELL, RADIUS, BAND = 64, 16, 16   # cell size, corner radius, the 9-slice band (frac 0.25)


def shape(x, y, size, radius):
    """(distance inside the edge, up) at a pixel centre of a size x size rounded rectangle: up is +1 where the
    nearest edge faces up, -1 down, 0 to the side (round in the corners)."""
    px, py = x - size / 2, y - size / 2
    qx, qy = abs(px) - (size / 2 - radius), abs(py) - (size / 2 - radius)
    if qx > 0 and qy > 0:
        length = math.sqrt(qx * qx + qy * qy)
        inside = radius - length
        ny = (qy / length) * (1 if py > 0 else -1)
    else:
        inside = radius - max(qx, qy)
        ny = 0.0 if qx > qy else (1.0 if py > 0 else -1.0)
    return inside, -ny


def middle(x, y):
    """Where a pixel is in the stretching middle of the cell: (u, v) from 0 to 1, clamped in the bands."""
    return clamp((x - BAND) / (CELL - 2 * BAND)), clamp((y - BAND) / (CELL - 2 * BAND))


def grain(x, y, seed):
    """The cloudy grain of the middle, -0.5 .. 0.5: sampled on the middle only (clamped), so it stretches cleanly."""
    mx, my = BAND + clamp(x - BAND, 0, CELL - 2 * BAND), BAND + clamp(y - BAND, 0, CELL - 2 * BAND)
    return 0.65 * noise(mx, my, 8, seed) + 0.35 * noise(mx, my, 4, seed + 1) - 0.5


def material(body, light):
    """A 128 x 64 material: body(x, y, inside, up) -> grey, light(x, y, inside, up) -> intensity, on one shape."""
    img = Image(2 * CELL, CELL)
    for y in range(CELL):
        for x in range(CELL):
            cx, cy = x + 0.5, y + 0.5
            inside, up = shape(cx, cy, CELL, RADIUS)
            a = clamp(inside + 0.5)
            g = clamp(body(cx, cy, inside, up))
            img.set(x, y, (g, g, g, a))
            i = clamp(light(cx, cy, inside, up))
            img.set(CELL + x, y, (i, i, i, a))
    return img


def panel():
    def body(x, y, inside, up):
        _, v = middle(x, y)
        g = 0.96 - 0.14 * v + 0.08 * grain(x, y, 11)
        rim = bump(inside, 2.0, 2.0)
        return g + 0.04 * rim * max(up, 0) - 0.18 * rim * max(-up, 0)

    def light(x, y, inside, up):
        _, v = middle(x, y)
        rim = 0.75 * bump(inside, 1.6, 1.4) * max(up, 0) * max(up, 0) + 0.2 * bump(inside, 1.6, 1.4) * (1 - abs(up))
        sheen = 0.12 * (1 - smooth(0.0, 0.45, v)) * smooth(1.0, 4.0, inside)
        speck = (0.07 + 0.12 * (grain(x, y, 23) + 0.5)) * smooth(1.0, 4.0, inside)
        return rim + sheen + speck

    return material(body, light)


def button():
    def body(x, y, inside, up):
        _, v = middle(x, y)
        g = 0.9 - 0.24 * v + 0.04 * grain(x, y, 31)
        rim = bump(inside, 2.0, 2.0)
        return g + 0.1 * rim * max(up, 0) - 0.28 * rim * max(-up, 0)

    def light(x, y, inside, up):
        _, v = middle(x, y)
        top = bump(inside, 1.8, 1.6) * max(up, 0) * math.sqrt(max(up, 0))
        side = 0.3 * bump(inside, 1.6, 1.4) * (1 - abs(up))
        gloss = 0.2 * (1 - smooth(0.0, 0.6, v)) * smooth(1.5, 4.0, inside)
        lip = 0.25 * bump(inside, 1.5, 1.2) * max(-up, 0)
        return top + side + gloss + lip

    return material(body, light)


def inset():
    def body(x, y, inside, up):
        g = 0.9 + 0.03 * grain(x, y, 41)
        shade = (1 - smooth(0.0, 6.0, inside)) * max(up, 0)
        return g - 0.4 * shade - 0.12 * (1 - smooth(0.0, 3.0, inside)) * (1 - abs(up))

    def light(x, y, inside, up):
        _, v = middle(x, y)
        lip = 0.6 * bump(inside, 1.5, 1.3) * max(-up, 0)
        glow = 0.05 * smooth(0.5, 1.0, v) * smooth(2.0, 5.0, inside)
        return lip + glow

    return material(body, light)


# ---------------------------------------------------------------------------------------------------------------
def over(dst, color, alpha):
    """color with alpha over dst (r, g, b, a), straight alpha."""
    if alpha <= 0:
        return dst
    r, g, b, a = dst
    out_a = alpha + a * (1 - alpha)
    if out_a <= 0:
        return dst
    k = a * (1 - alpha)
    return ((color[0] * alpha + r * k) / out_a, (color[1] * alpha + g * k) / out_a, (color[2] * alpha + b * k) / out_a,
            out_a)


FRAME = 128          # raid_frame: drawn 1:1 with 32 px corners, the window's glass has a 16 px radius
FRAME_RADIUS = 16


def frame():
    img = Image(FRAME, FRAME)
    for y in range(FRAME):
        for x in range(FRAME):
            cx, cy = x + 0.5, y + 0.5
            inside, up = shape(cx, cy, FRAME, FRAME_RADIUS)
            p = (0.0, 0.0, 0.0, 0.0)
            # the dark outer edge, the bronze line lit from above, the fine inner line
            p = over(p, GLASS, 0.85 * clamp(inside + 0.5) * clamp(1.5 - inside))
            line = clamp(inside - 0.5) * clamp(3.8 - inside)
            lit = clamp(0.5 + 0.5 * up)
            p = over(p, mix(BRONZE, BRONZE_PALE, 0.15 + 0.6 * lit * bump(inside, 1.6, 1.6)), line)
            p = over(p, BRONZE, 0.55 * clamp(inside - 6.0) * clamp(7.2 - inside))
            # the corner: fold every corner onto the top left one, the ornament is the same on both of its edges
            fx, fy = min(cx, FRAME - cx), min(cy, FRAME - cy)
            for ex, ey in ((fx, fy), (fy, fx)):
                # the line thickened along the edge next to the corner, tapering into it by x 30
                if 14 <= ex <= 31:
                    t = 1 - smooth(16.0, 30.0, ex)
                    half = 1.3 + 1.6 * t
                    p = over(p, mix(BRONZE, BRONZE_PALE, 0.35 * clamp(1 - (ey - 1.0) / 4)),
                             clamp(half + 0.5 - abs(ey - 2.3)) * clamp(1 - (14.5 - ex)))
            # the diamond on the corner's arc, a Horde red stone in it
            dist = abs(fx - 7.0) + abs(fy - 7.0)
            if dist < 6.5:
                shade = clamp(0.5 + (7.0 - fx + 7.0 - fy) / 10)
                p = over(p, GLASS, clamp(6.0 - dist))
                p = over(p, mix(BRONZE, BRONZE_PALE, 0.7 * shade), clamp(5.0 - dist))
                p = over(p, mix(DEEP, HORDE, 0.4 + 0.6 * shade), clamp(3.0 - dist))
                p = over(p, BRONZE_PALE, 0.8 * clamp(1.2 - math.sqrt((fx - 6.0) * (fx - 6.0) + (fy - 6.0) * (fy - 6.0))))
            img.set(x, y, p)
    return img


HEADER_W, HEADER_H = 512, 128


def peaks(count, seed, low, high, steep_lo, steep_hi):
    """A range of count peaks across the width: (centre, height, steepness), higher in the middle and right (behind
    the title and the main tabs), low at both ends."""
    out = []
    for i in range(count):
        c = (i + 0.15 + 0.7 * hash01(i, 1, seed)) / count
        env = 0.35 + 0.65 * bump(c, 0.58, 0.55)
        out.append((c, low + (high - low) * env * (0.45 + 0.55 * hash01(i, 2, seed)),
                    steep_lo + (steep_hi - steep_lo) * hash01(i, 3, seed)))
    return out


def skyline(rng, u, seed):
    """(height from the bottom in 0..1, lit) of a range at u: the highest peak's slope there, roughened; lit on the
    left face of that peak (the light comes from the left)."""
    best, lit = -1.0, False
    for c, h, s in rng:
        v = h - s * abs(u - c)
        if v > best:
            best, lit = v, u < c
    return best + 0.035 * (noise1(u * 1000, 9, seed) - 0.5) + 0.012 * (noise1(u * 1000, 3, seed + 1) - 0.5), lit


FAR = peaks(13, 101, 0.42, 0.9, 4.0, 9.0)
NEAR = peaks(9, 202, 0.16, 0.42, 3.0, 6.0)


def header():
    img = Image(HEADER_W, HEADER_H)
    for x in range(HEADER_W):
        u = (x + 0.5) / HEADER_W
        far_h, far_lit = skyline(FAR, u, 303)
        near_h, near_lit = skyline(NEAR, u, 404)
        # fade out at both ends (the window's rounded corners)
        ends = smooth(0.0, 0.06, u) * smooth(0.0, 0.06, 1 - u)
        for y in range(HEADER_H):
            t = (y + 0.5) / HEADER_H
            h = 1 - t                         # height of this pixel from the bottom
            px_far = (far_h - h) * HEADER_H   # pixels below the far ridge (negative above it)
            px_near = (near_h - h) * HEADER_H
            p = (0.0, 0.0, 0.0, 0.0)
            # a red haze above the far range
            p = over(p, HORDE, 0.14 * clamp(1 + px_far / 16) * (px_far < 0))
            # the far range: dark Horde red, its left faces lit, a red rim of light along the top
            far_col = mix(DEEP, HORDE, 0.2) if far_lit else mix(DEEP, GLASS, 0.4)
            p = over(p, far_col, 0.62 * clamp(px_far + 0.5))
            p = over(p, HORDE, 0.65 * bump(px_far, 1.0, 1.6))
            # the near range: darker, a faint bronze rim
            near_col = mix(GLASS, DEEP, 0.6) if near_lit else mix(GLASS, DEEP, 0.25)
            p = over(p, near_col, 0.92 * clamp(px_near + 0.5))
            p = over(p, BRONZE, 0.35 * bump(px_near, 0.8, 1.2))
            # fade out at the bottom, into the window's glass
            fade = (1 - smooth(0.8, 1.0, t)) * ends
            img.set(x, y, (p[0], p[1], p[2], p[3] * fade))
    return img


def render():
    """{name: TGA bytes} of every texture."""
    return {'raid_panel': panel().tga(), 'raid_button': button().tga(), 'raid_inset': inset().tga(),
            'raid_frame': frame().tga(), 'raid_header': header().tga()}


def main(argv):
    drawn = render()
    if '--check' in argv:
        bad = [n for n in NAMES if not (OUT / f'{n}.tga').exists() or (OUT / f'{n}.tga').read_bytes() != drawn[n]]
        for n in NAMES:
            print(f'{n}.tga: {"DIFFERS from what this script draws" if n in bad else "the same as drawn"}')
        return 1 if bad else 0
    for n in NAMES:
        (OUT / f'{n}.tga').write_bytes(drawn[n])
        print(f'wrote {OUT / (n + ".tga")} ({len(drawn[n])} bytes)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
