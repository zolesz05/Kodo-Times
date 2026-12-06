"""Check the Raid Management window's material (0.13.0): the raid_* textures in KodoTimes/Textures/.

raid_panel, raid_button, raid_inset, raid_frame and raid_header.tga are there, each a 32-bit uncompressed TGA (type 2,
no ID or colour map) of power-of-two sizes with the descriptor byte of glow.tga, and tools/make_raid_textures.py draws
them again byte for byte (its --check exits 0). What they are drawn to be:
- raid_panel / raid_button / raid_inset: 128 x 64, a body cell and a light cell of round.tga's shape (so roundline
  fits them); the body is grey (Theme.lua tints it), the panel's and the button's are lighter at the top than at the
  bottom (the button more), the inset's darker under its top edge (sunken); the light is brighter on the top rim than
  on the bottom one for the panel and the button, on the bottom lip for the inset.
- raid_frame: 128 x 128, nothing more than 14 texels from the edge (where the window's content starts), a bronze line,
  a Horde red stone in each corner, the four corners alike.
- raid_header: 512 x 128, transparent at the bottom row and at both ends, the mountains in the middle.
And the code uses them: Theme.lua names them in ns.RAID_TEX and leaves ns.Glass on round / roundline / shadow without a
material. (Where the window puts them is tools/check_raid_layout.py.) Standard library only:
    python tools/check_raid_textures.py
"""
from pathlib import Path
import importlib.util
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
TEX = root / 'KodoTimes' / 'Textures'
NAMES = ('raid_panel', 'raid_button', 'raid_inset', 'raid_frame', 'raid_header')
SIZES = {'raid_panel': (128, 64), 'raid_button': (128, 64), 'raid_inset': (128, 64), 'raid_frame': (128, 128),
         'raid_header': (512, 128)}

failures = []


def check(cond, what):
    if not cond:
        failures.append(what)


class Tga:
    def __init__(self, data):
        self.data = data
        self.w, self.h = data[12] | data[13] << 8, data[14] | data[15] << 8

    def px(self, x, y):
        """(r, g, b, a) 0-255 at x, y from the top left (the rows are stored from the bottom up)."""
        i = 18 + ((self.h - 1 - y) * self.w + x) * 4
        b, g, r, a = self.data[i:i + 4]
        return r, g, b, a

    def mean(self, xs, ys, k):
        vals = [self.px(x, y)[k] for y in ys for x in xs]
        return sum(vals) / len(vals)


glow = (TEX / 'glow.tga').read_bytes()
round_ = Tga((TEX / 'round.tga').read_bytes())
tgas = {}
for name in NAMES:
    path = TEX / f'{name}.tga'
    check(path.exists(), f'{path.name} is missing')
    if not path.exists():
        continue
    data = path.read_bytes()
    t = Tga(data)
    tgas[name] = t
    pow2 = all(v > 0 and v & (v - 1) == 0 for v in (t.w, t.h))
    check(data[0] == 0 and data[1] == 0 and data[2] == 2 and data[16] == 32 and len(data) == 18 + t.w * t.h * 4,
          f'{path.name}: id length {data[0]}, colour map {data[1]}, type {data[2]}, {data[16]} bit, {len(data)} bytes '
          f'(not a 32-bit uncompressed TGA)')
    check(pow2, f'{path.name} is {t.w} x {t.h}: not powers of two')
    check((t.w, t.h) == SIZES[name], f'{path.name} is {t.w} x {t.h}, expected {SIZES[name]}')
    check(data[17] == glow[17], f'{path.name} has descriptor {data[17]:#x}, glow.tga {glow[17]:#x}')

# drawn again byte for byte, and the script's own --check agrees
spec = importlib.util.spec_from_file_location('make_raid_textures', root / 'tools' / 'make_raid_textures.py')
maker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(maker)
drawn = maker.render()
check(sorted(drawn) == sorted(NAMES), f'make_raid_textures.py draws {sorted(drawn)}')
for name in NAMES:
    path = TEX / f'{name}.tga'
    check(path.exists() and drawn.get(name) == path.read_bytes(),
          f'tools/make_raid_textures.py does not draw {path.name} again byte for byte')
run = subprocess.run([sys.executable, str(root / 'tools' / 'make_raid_textures.py'), '--check'], capture_output=True,
                     text=True)
check(run.returncode == 0, f'make_raid_textures.py --check exits {run.returncode}: {run.stdout.strip()}')

# the materials: round.tga's shape in both cells, the relief and the light where they belong
TOP, BOTTOM, MID = range(0, 3), range(61, 64), range(24, 40)
for name in ('raid_panel', 'raid_button', 'raid_inset'):
    t = tgas.get(name)
    if not t or (t.w, t.h) != (128, 64):
        continue
    worst = max(abs(t.px(cell + x, y)[3] - round_.px(x, y)[3]) for cell in (0, 64) for y in range(64) for x in range(64))
    check(worst <= 40, f'{name}: a cell\'s shape differs from round.tga by up to {worst} in alpha')
    grey = all(t.px(x, y)[0] == t.px(x, y)[1] == t.px(x, y)[2] for y in range(64) for x in range(128))
    check(grey, f'{name} is not grey (its body and light are tinted by Theme.lua)')
    body_top, body_bottom = t.mean(MID, TOP, 0), t.mean(MID, BOTTOM, 0)
    light_top, light_bottom = t.mean(range(88, 104), TOP, 0), t.mean(range(88, 104), BOTTOM, 0)
    middle_top, middle_bottom = t.mean(MID, range(16, 20), 0), t.mean(MID, range(44, 48), 0)
    if name == 'raid_inset':
        check(body_top < body_bottom - 40, f'{name}: not shaded under its top edge ({body_top:.0f} vs {body_bottom:.0f})')
        check(light_bottom > light_top + 40, f'{name}: no light on the lower lip ({light_bottom:.0f} vs {light_top:.0f})')
    else:
        check(light_top > light_bottom + 40, f'{name}: the top rim is not the lit one ({light_top:.0f} vs {light_bottom:.0f})')
        step = 30 if name == 'raid_button' else 10
        check(middle_top > middle_bottom + step,
              f'{name}: the body is not lighter at the top ({middle_top:.0f} vs {middle_bottom:.0f}, by {step} at least)')
    check(body_top > 0 and t.mean(MID, MID, 0) > 150, f'{name}: the body is too dark to take the fill colour')
button, panel = tgas.get('raid_button'), tgas.get('raid_panel')
if button and panel:
    def drop(t):
        return t.mean(MID, range(16, 20), 0) - t.mean(MID, range(44, 48), 0)
    check(drop(button) > drop(panel), 'the button is not more raised than the panel')

# the frame: within 14 texels of the edge, bronze with a red stone, the same at every corner
t = tgas.get('raid_frame')
if t and (t.w, t.h) == (128, 128):
    inner = max(t.px(x, y)[3] for y in range(14, 114) for x in range(14, 114))
    check(inner == 0, f'raid_frame draws {inner} alpha more than 14 texels from the edge')
    r, g, b, a = t.px(64, 2)
    check(a > 200 and r > g > b and r > 150, f'raid_frame\'s top line is {(r, g, b, a)}, not bronze')
    r, g, b, a = t.px(7, 7)
    check(a > 200 and r > 2 * g and r > 2 * b, f'raid_frame\'s corner stone is {(r, g, b, a)}, not Horde red')
    sym = all(t.px(x, y)[3] == t.px(127 - x, y)[3] == t.px(x, 127 - y)[3] == t.px(y, x)[3]
              for y in range(32) for x in range(32))
    check(sym, 'raid_frame\'s corners are not alike')

# the header: fades out at the bottom and the ends, mountains in the middle
t = tgas.get('raid_header')
if t and (t.w, t.h) == (512, 128):
    edge = max([t.px(x, 127)[3] for x in range(512)] + [t.px(0, y)[3] for y in range(128)]
               + [t.px(511, y)[3] for y in range(128)])
    check(edge == 0, f'raid_header is not transparent at the bottom and both ends ({edge})')
    middle = t.mean(range(200, 320), range(70, 90), 3)
    check(middle > 100, f'raid_header has no mountains in the middle (alpha {middle:.0f})')
    r, g, b, _ = t.px(256, 80)
    check(r > g and r > b, f'raid_header\'s mountains are {(r, g, b)}, not Horde red')

# the code: Theme.lua names them, ns.Glass without a material is as before
theme = (root / 'KodoTimes' / 'Theme.lua').read_text(encoding='utf-8')
names = dict(re.findall(r'(\w+) = "(raid_\w+)"', theme[theme.find('ns.RAID_TEX'):]))
check(names == {'panel': 'raid_panel', 'button': 'raid_button', 'inset': 'raid_inset', 'frame': 'raid_frame',
                'header': 'raid_header'}, f'Theme.lua ns.RAID_TEX is {names}')
for piece in ('ns.Slice(f, "shadow", 0.5, "BACKGROUND", -8):Fit(f, r + 18, 18)',
              'g.fill = ns.Slice(f, "round", 0.25, "BACKGROUND", -7):Fit(f, r)',
              'g.line = ns.Slice(f, "roundline", 0.25, "BORDER", -7):Fit(f, r)'):
    check(piece in theme, f'Theme.lua ns.Glass no longer has {piece}')

if failures:
    print('FAIL:')
    for f_ in failures:
        print('  -', f_)
    sys.exit(1)
print('PASS: raid_panel, raid_button, raid_inset (128 x 64), raid_frame (128 x 128) and raid_header (512 x 128) are '
      '32-bit uncompressed TGAs with glow.tga\'s descriptor, drawn again byte for byte by tools/make_raid_textures.py '
      '(--check exits 0); the materials have round.tga\'s shape, grey bodies lit from above (the button more than the '
      'panel, the inset sunken) and their light on the right rim; the frame stays within 14 texels with a bronze line '
      'and a red stone in each alike corner; the header fades out at the bottom and the ends; Theme.lua names them in '
      'ns.RAID_TEX and ns.Glass keeps round, roundline and shadow without a material')
