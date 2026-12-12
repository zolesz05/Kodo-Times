"""Draw KodoTimes/Textures/barrow_*.tga: our own top-down sketches of the five open Barrow Deeps bosses (0.14.0).

Not screenshots or copies of any map: schematics drawn here from the tactic text (RaidTactics.lua), with the positions
it explains. The room shapes are made up and only frame the positions; they are not the real rooms.
  barrow_chillhowl     tanked at the room edge, snow patches, the raid running out past 20 yd during Frigid Squall
  barrow_tangleclaw    the four totems with their kill order (1 Fire, 2 Wind, 3 Water, 4 Earth), the ranged spread
  barrow_khalith       Broodweaver Arrax tanked in place, the fixated player circling it with Khalith slowed
  barrow_wellofsorrow  the raid spread, the three ooze pools with one player in each, the three marked players apart
  barrow_amethrax      the tanks' backs to the wall, the swap after each Crystal Breaker, the raid away from the crystal
The colours are the raid window's Horde palette (dark warm glass, bronze, Horde red), as tools/make_onyxia_map.py,
whose drawing pieces this reuses.

512 x 512 (the client loads only power-of-two textures), 32-bit uncompressed TGA, bottom-left origin. Plain Python with
no dependency and no sin / cos, so every run gives the same bytes on any machine. tools/check_raid_tactics.py renders
them again and compares.

    python tools/make_barrow_maps.py            # (re)write the five textures
    python tools/make_barrow_maps.py --check    # exit 1 when a texture differs from what this draws
"""
from pathlib import Path
import importlib.util
import sys

HERE = Path(__file__).resolve().parent
TEXTURES = HERE.parent / 'KodoTimes' / 'Textures'
_spec = importlib.util.spec_from_file_location('make_onyxia_map', HERE / 'make_onyxia_map.py')
O = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(O)

SIZE = O.SIZE
hexc = O.hexc
GLASS, ROCK, FLOOR, FLOOR_EDGE = O.GLASS, O.ROCK, O.FLOOR, O.FLOOR_EDGE
BRONZE, BRONZE_PALE, HORDE, EMBER, RAID, HEAL = O.BRONZE, O.BRONZE_PALE, O.HORDE, O.EMBER, O.RAID, O.HEAL
# muted, warm-leaning tones for what the Onyxia sketch has no colour for
FROST = hexc('9DB4BC')       # Chillhowl, the slow, the Water totem
SNOW = hexc('E4E2DA')
MOSS = hexc('7E8F45')        # Elder Tangleclaw
STONE = hexc('8A6A48')       # the Earth totem
PLUM = hexc('8C4F78')        # Broodweaver Arrax, Amethrax
CRYSTAL = hexc('B58AC0')     # the big crystal
OOZE = hexc('6FAF4E')
WELL = hexc('0E0807')

FULL = (0, 0, SIZE, SIZE)


def backdrop(floor_d, bbox):
    """A canvas with the dark glass, the rock and a stony floor of the shape floor_d (as the Onyxia sketch)."""
    cv = O.Canvas(SIZE)
    O.fill(cv, frame(), FULL, GLASS)
    O.soft(cv, O.d_circle(256, 256, 236), FULL, ROCK, 0.9, 60)
    O.fill(cv, floor_d, bbox, FLOOR_EDGE)
    x0, y0, x1, y1 = bbox
    for y in range(int(y0), int(y1)):
        for x in range(int(x0), int(x1)):
            c = O.aa(floor_d(x + 0.5, y + 0.5) + 6)
            if c <= 0:
                continue
            c = min(c, 1.0)
            n = O.value_noise(x + 0.5, y + 0.5, 18) * 0.6 + O.value_noise(x + 0.5, y + 0.5, 6) * 0.4
            p = cv.px[y * SIZE + x]
            tone = 0.82 + 0.36 * n
            for k in range(3):
                p[k] += (FLOOR[k] * tone - p[k]) * c
    O.ring(cv, floor_d, bbox, 3, BRONZE, 0.55)
    return cv


def frame():
    return O.d_round_rect(4, 4, SIZE - 4, SIZE - 4, 28)


def finish(cv):
    O.ring(cv, frame(), FULL, 3, BRONZE, 0.9)
    return cv.tga()


def ring_at(cv, cx, cy, r, width, color, alpha=1.0):
    O.ring(cv, O.d_circle(cx, cy, r), (cx - r - width - 2, cy - r - width - 2, cx + r + width + 2, cy + r + width + 2),
           width, color, alpha)


def dashed_circle(cv, cx, cy, r, n, width, color, alpha=1.0):
    pts = O.circle_points(cx, cy, r, n)
    for i in range(0, n, 2):
        O.segment(cv, pts[i], pts[(i + 1) % n], width, color, alpha)


def tank(cv, x, y):
    O.disc(cv, x, y, 11, BRONZE)
    ring_at(cv, x, y, 11, 2.5, BRONZE_PALE)


def player(cv, x, y, color=RAID, r=6):
    O.disc(cv, x, y, r, color)
    ring_at(cv, x, y, r, 1.5, FLOOR_EDGE)


def boss(cv, x, y, r, color):
    O.soft(cv, O.d_circle(x, y, r), (x - r - 24, y - r - 24, x + r + 24, y + r + 24), color, 0.35, 18)
    O.disc(cv, x, y, r, color)
    ring_at(cv, x, y, r, 2, BRONZE_PALE, 0.9)


def pips(cv, x, y, count, color):
    """count small dots in a row centred on (x, y): the order of a totem."""
    for i in range(count):
        O.disc(cv, x + (i - (count - 1) / 2) * 11, y, 3.6, color)


# ---------------------------------------------------------------------------------------------------------------
def chillhowl():
    room = O.d_round_rect(28, 64, 484, 484, 40)
    cv = backdrop(room, (24, 60, 488, 488))
    # snow patches Frigid Squall leaves behind
    for cx, cy, rx, ry in ((150, 150, 34, 20), (252, 404, 42, 24), (392, 180, 30, 22), (110, 400, 28, 18),
                           (330, 300, 26, 16)):
        O.fill(cv, O.d_ellipse(cx, cy, rx, ry), (cx - rx - 2, cy - ry - 2, cx + rx + 2, cy + ry + 2), SNOW, 0.55)
        O.ring(cv, O.d_ellipse(cx, cy, rx, ry), (cx - rx - 3, cy - ry - 3, cx + rx + 3, cy + ry + 3), 1.5, SNOW, 0.8)
    # 20 yd around the boss: everybody out past it during Frigid Squall
    dashed_circle(cv, 120, 274, 150, 72, 2.4, SNOW, 0.85)
    # Chillhowl at the west edge, the two tanks between it and the wall (it faces away from the raid)
    boss(cv, 120, 274, 28, FROST)
    tank(cv, 64, 250)
    tank(cv, 64, 298)
    # dragged out of the snow along the wall
    O.arrow(cv, (120, 236), (120, 150), 4, 16, BRONZE_PALE, 0.9)
    # melee at its back, ranged and healers spread further in the room
    for x, y in ((166, 252), (170, 296)):
        player(cv, x, y)
    for x, y in ((226, 196), (238, 344), (214, 272)):
        player(cv, x, y)
        O.arrow(cv, (x + 14, y), (x + 98, y + (y - 274) // 3), 3, 12, EMBER, 0.9)
    for x, y in ((206, 150), (206, 400)):
        player(cv, x, y, HEAL)
    return finish(cv)


def tangleclaw():
    room = O.d_circle(256, 272, 214)
    cv = backdrop(room, (36, 52, 476, 492))
    # the kill order: a dashed path from one totem to the next
    totems = [((132, 150), EMBER, 1), ((380, 150), SNOW, 2), ((380, 394), FROST, 3), ((132, 394), STONE, 4)]
    for (a, _, _), (b, _, _) in zip(totems, totems[1:]):
        O.dashed(cv, a, b, 2.2, 10, 8, BRONZE_PALE, 0.6)
    for (x, y), color, order in totems:
        O.soft(cv, O.d_round_rect(x - 12, y - 30, x + 12, y + 22, 6), (x - 40, y - 58, x + 40, y + 50), color, 0.3, 20)
        O.fill(cv, O.d_round_rect(x - 12, y - 30, x + 12, y + 22, 6), (x - 14, y - 32, x + 14, y + 24), color)
        O.fill(cv, O.d_ellipse(x, y - 30, 18, 7), (x - 20, y - 39, x + 20, y - 21), color)
        O.ring(cv, O.d_round_rect(x - 12, y - 30, x + 12, y + 22, 6), (x - 15, y - 33, x + 15, y + 25), 2, FLOOR_EDGE)
        pips(cv, x, y + 38, order, BRONZE_PALE)
    # Elder Tangleclaw in the middle, the tank north of it
    boss(cv, 256, 264, 30, MOSS)
    tank(cv, 256, 204)
    # ranged spread at least 5 yd apart (Chain Lightning): each with its own faint circle
    for x, y in ((182, 300), (330, 300), (210, 372), (302, 372), (256, 420)):
        ring_at(cv, x, y, 22, 1.4, RAID, 0.35)
        player(cv, x, y)
    for x, y in ((226, 230), (286, 230)):
        player(cv, x, y)
    for x, y in ((170, 236), (342, 236)):
        ring_at(cv, x, y, 22, 1.4, HEAL, 0.35)
        player(cv, x, y, HEAL)
    return finish(cv)


def khalith():
    room = O.d_ellipse(256, 268, 220, 204)
    cv = backdrop(room, (32, 60, 480, 476))
    # the fixated player's circle around Arrax, with arrows along it
    dashed_circle(cv, 256, 268, 118, 64, 2.6, BRONZE_PALE, 0.85)
    O.arrow(cv, (374, 300), (360, 344), 3.5, 14, BRONZE_PALE, 0.9)
    O.arrow(cv, (138, 236), (152, 192), 3.5, 14, BRONZE_PALE, 0.9)
    # Broodweaver Arrax tanked in place
    boss(cv, 256, 268, 30, PLUM)
    tank(cv, 256, 210)
    # Khalith on the circle behind the fixated player, slowed (a frost ring)
    boss(cv, 360, 210, 20, HORDE)
    ring_at(cv, 360, 210, 30, 3, FROST, 0.9)
    player(cv, 372, 262, RAID, 7)
    ring_at(cv, 372, 262, 12, 2, HORDE, 0.9)
    # melee on Arrax, ranged and healers outside the circle
    for x, y in ((218, 290), (294, 290)):
        player(cv, x, y)
    for x, y in ((96, 300), (150, 420), (360, 420), (256, 444)):
        player(cv, x, y)
    for x, y in ((110, 360), (412, 360)):
        player(cv, x, y, HEAL)
    return finish(cv)


def wellofsorrow():
    room = O.d_round_rect(30, 60, 482, 486, 60)
    cv = backdrop(room, (26, 56, 486, 490))
    # the well in the middle
    O.soft(cv, O.d_circle(256, 236, 46), (180, 160, 332, 312), HORDE, 0.35, 24)
    O.disc(cv, 256, 236, 46, WELL)
    ring_at(cv, 256, 236, 46, 4, BRONZE, 0.9)
    ring_at(cv, 256, 236, 30, 1.6, BRONZE_PALE, 0.45)
    tank(cv, 256, 166)
    # the ooze pools, one player in each
    for x, y in ((112, 404), (256, 430), (400, 404)):
        O.fill(cv, O.d_ellipse(x, y, 34, 22), (x - 36, y - 24, x + 36, y + 24), OOZE, 0.5)
        O.ring(cv, O.d_ellipse(x, y, 34, 22), (x - 37, y - 25, x + 37, y + 25), 2, OOZE, 0.9)
        player(cv, x, y)
    # the three players with Power Overwhelming, apart from the raid
    for x, y in ((80, 112), (432, 112), (80, 300)):
        ring_at(cv, x, y, 24, 2.4, HORDE, 0.9)
        O.soft(cv, O.d_circle(x, y, 24), (x - 40, y - 40, x + 40, y + 40), HORDE, 0.18, 14)
        player(cv, x, y)
    # the raid spread round the well
    for x, y in ((180, 186), (332, 186), (170, 292), (342, 292), (420, 290)):
        player(cv, x, y)
    for x, y in ((256, 330), (176, 344)):
        player(cv, x, y, HEAL)
    return finish(cv)


def amethrax():
    room = O.d_round_rect(28, 70, 484, 484, 24)
    cv = backdrop(room, (24, 66, 488, 488))
    # the north wall, thick: the tanks stand with their backs to it
    O.fill(cv, O.d_round_rect(28, 70, 484, 92, 8), (24, 66, 488, 96), ROCK)
    O.segment(cv, (40, 94), (472, 94), 3, BRONZE, 0.8)
    # the big crystal in the south-east, a dashed circle to keep away from
    dashed_circle(cv, 392, 396, 84, 56, 2.4, HORDE, 0.85)
    crystal = [(392, 336), (424, 372), (414, 430), (392, 448), (368, 428), (362, 372)]
    O.soft(cv, O.d_polygon(crystal), (330, 310, 454, 474), CRYSTAL, 0.35, 20)
    O.polygon(cv, crystal, CRYSTAL)
    O.segment(cv, (392, 336), (392, 448), 1.6, SNOW, 0.6)
    O.polygon(cv, [(340, 400), (354, 382), (360, 412), (348, 424)], CRYSTAL, 0.9)
    # the two tanks at the wall, swapping after each Crystal Breaker
    tank(cv, 204, 118)
    tank(cv, 308, 118)
    O.arrow(cv, (236, 104), (280, 104), 3, 10, BRONZE_PALE, 0.9)
    O.arrow(cv, (276, 132), (232, 132), 3, 10, BRONZE_PALE, 0.9)
    # Amethrax facing the active tank; Crystal Breaker pushes the tank into the wall
    boss(cv, 204, 196, 30, PLUM)
    O.arrow(cv, (204, 162), (204, 136), 5, 14, HORDE, 0.95)
    # the raid west and south-west, away from the crystal
    for x, y in ((166, 230), (240, 232)):
        player(cv, x, y)
    for x, y in ((96, 300), (150, 340), (90, 400), (220, 400)):
        player(cv, x, y)
    for x, y in ((130, 240), (260, 330)):
        player(cv, x, y, HEAL)
    return finish(cv)


MAPS = {'barrow_chillhowl': chillhowl, 'barrow_tangleclaw': tangleclaw, 'barrow_khalith': khalith,
        'barrow_wellofsorrow': wellofsorrow, 'barrow_amethrax': amethrax}


def render(name):
    return MAPS[name]()


def main(argv):
    bad = 0
    for name, draw in MAPS.items():
        out = TEXTURES / f'{name}.tga'
        data = draw()
        if '--check' in argv:
            same = out.exists() and out.read_bytes() == data
            print(f'{out.name}: {"the same as drawn" if same else "DIFFERS from what this script draws"}')
            bad += 0 if same else 1
        else:
            out.write_bytes(data)
            print(f'wrote {out} ({len(data)} bytes, {SIZE}x{SIZE})')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
