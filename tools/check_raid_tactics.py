"""Check the Raid Management tactics (RaidTactics.lua, 0.12.0) and the 0.12.0 release: Lua 5.1 with a stub WoW API.

An Onyxia's Lair event's Infó / Taktika tab shows the three phases (with what tanks, healers and damage dealers do),
the Szükséges list and our own sketch, Textures/onyxia_map.tga, marked as written from Classic; Áttekintés' "Bossok (1)"
and "Taktika megnyitása" open that tab. Hyjal Summit says "Még nincs taktika" (its Bossok button is greyed out).
The Taktikák main tab shows the same per raid. The texture is a 512 x 512 TGA that tools/make_onyxia_map.py draws again
byte for byte. The TOC is 0.12.0, README.txt's changelog says a full client restart is needed, README.md describes the
roster, its news, the buffs and the Onyxia tactic.
0.14.0: a tactic with encounters shows a row of boss buttons (checked first with a stub of an open and a locked boss);
Barrow Deeps is at Winterspring with 8 bosses, Bossok (8) opens its tactic: Chillhowl, Elder Tangleclaw, Khalith the
Dreadspinner, Well of Sorrow and Amethrax each with its barrow_* sketch (redrawn byte for byte by
tools/make_barrow_maps.py), Szükséges, text and Tank / Gyógyító / DPS lines; Del'lynar Songwood, Ravus and Darlissa and
Sonya Darkhallow greyed out, "Zárt ajtó mögött – még nincs taktika". TOC 0.14.0, its changelog says a full restart.
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_tactics.py
"""
from pathlib import Path
import ast
import importlib.util
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_tactics.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def assigned(script, name):
    return next(node.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = assigned('check_volume.py', 'STUBS').value
RAID_STUBS = assigned('check_raid_data.py', 'RAID_STUBS').value
ENGLISH = re.compile(assigned('check_raid_data.py', 'ENGLISH').args[0].value)
# the guild roster with level and class (GetGuildRosterInfo's 4th and 11th value), each client its own class, and a
# log of the news this client queued (ns.Toast is wrapped: the roster news goes through it)
EXTRA = r'''
function GetGuildRosterInfo(i)
    local m = roster[i]
    if m then return m[1], "Rang", m[2], m[4] or 60, "Class", "Zone", "", "", true, 0, m[3] end
end
myClass = "WARRIOR"
function UnitClass() return myClass, myClass end
toasts = {}
function WatchToasts()
    local orig = NS.Toast
    NS.Toast = function(kind, fields, icon, lines)
        toasts[#toasts + 1] = { kind = kind, lines = lines, team = fields.team, event = fields.event, icon = icon }
        return orig(kind, fields, icon, lines)
    end
end
'''
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
ROSTER = [('Gm-Forever', 0, 'WARRIOR'), ('Tiszt-Forever', 1, 'PRIEST'), ('Tag-Forever', 4, 'WARRIOR'),
          ('Uj-Forever', 4, 'MAGE'), ('Higgsbozon Lightchaser-Forever', 4, 'DRUID')] + \
         [(f'Sok{i}-Forever', 4, 'ROGUE') for i in range(1, 41)]
BASE = 1765000000
START = BASE + 3 * 86400

failures = []


def check(cond, what):
    if not cond:
        failures.append(what)


def to_lua(lua, v):
    if isinstance(v, dict):
        return lua.table_from({k: to_lua(lua, x) for k, x in v.items()})
    if isinstance(v, (list, tuple)):
        return lua.table_from([to_lua(lua, x) for x in v])
    return v


class Client:
    def __init__(self, name, rank, seed, cls='WARRIOR'):
        self.name = name
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(RAID_STUBS)
        self.lua.execute(EXTRA)
        self.lua.execute(f'math.randomseed({seed})')
        self.g = self.lua.globals()
        self.g.myName, self.g.rankIndex, self.g.myClass = name, rank, cls
        self.g.SetRoster(to_lua(self.lua, [[n, r, c] for n, r, c in ROSTER]))
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS
        self.R = self.ns.RaidRoster
        self.g.WatchToasts()
        self.read = 0

    def sent(self):
        return list(self.g.sent.values())

    def event(self, rid=None, base=None, **kw):
        data = {'name': 'Hyjal este', 'raid': 'hyjal', 'size': 20, 'start': START, 'deadline': START - 3600,
                'targets': {'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7}, 'desc': '', 'status': 'SignupsOpen'}
        data.update(kw)
        rec, errs = self.g.Try(self.ns.Raid.Save, 'event', rid, to_lua(self.lua, data), base)
        return rec

    def save(self, eid, members, base=None):
        return self.g.Try(self.R.Save, eid, to_lua(self.lua, members), base)

    def roster(self, eid):
        rec = self.R.Get(eid)
        return dict(rec.data.members.items()) if rec is not None else None

    def toasts(self):
        return [dict(t.items()) for t in self.g.toasts.values()]

    def payloads(self, start=0):
        parts, out = {}, []
        for s in self.sent()[start:]:
            if s.prefix != 'KODORAID':
                continue
            proto, msgid, i, n, chunk = s.msg.split('~', 4)
            parts.setdefault(msgid, {})[int(i)] = chunk
            if len(parts[msgid]) == int(n):
                out.append(''.join(parts[msgid][k] for k in range(1, int(n) + 1)))
        return out

    def window(self):
        if not (self.g.KodoTimesRaidFrame and self.g.KodoTimesRaidFrame.IsShown(self.g.KodoTimesRaidFrame)):
            self.g.SlashCmdList.KODOTIMES('raid')
        return self.g.KodoTimesRaidFrame

    def row(self, event_id):
        f = self.window()
        return next((r for r in f.rows.values() if r.key == 'event:' + event_id), None)

    def open_event(self, event_id, tab=None):
        """The window open on this event's page; tab: an event tab to click. Returns that tab's panel."""
        f = self.window()
        self.click('KodoTimesRaidMainTab_raids')
        self.g.Click(self.row(event_id))
        self.click('KodoTimesRaidEventTab_' + (tab or 'overview'))
        return f.eventPanels[tab or 'overview']

    def click(self, name):
        self.g.Click(self.g[name])

    def shown(self, name):
        """The widget and every frame above it, up to the window, are shown."""
        return self.lua.eval('''function(n)
            local w = _G[n]
            if type(w) ~= "table" then return false end
            while type(w) == "table" do
                if not rawget(w, "__shown") then return false end
                if w == KodoTimesRaidFrame then return true end
                w = rawget(w, "__parent")
            end
            return true
        end''')(name)

    def digest(self):
        return {k: self.ns.Raid.Digest(r) for k, r in self.ns.Raid.Records().items()}


class Guild:
    """The GUILD addon channel: every message reaches every online client, its sender too (as WoW echoes it)."""

    def __init__(self, *clients):
        self.clients = list(clients)

    def deliver(self):
        moved = True
        while moved:
            moved = False
            for c in self.clients:
                msgs = c.sent()[c.read:]
                c.read += len(msgs)
                for m in msgs:
                    moved = True
                    for d in self.clients:
                        d.g.FireEvent('CHAT_MSG_ADDON', m.prefix, m.msg, m.chan, c.name + '-Forever')

    def run(self, seconds, step=0.25):
        """At least seconds, then on until every client's send queue is empty (the bucket sends 1 message a second)."""
        t = 0.0
        while t < seconds - 1e-9 or (t < seconds + 120 and any(c.ns.RaidSync.Status().queued > 0 for c in self.clients)):
            for c in self.clients:
                c.g.Advance(step)
            self.deliver()
            t += step




def view_state(view):
    """What a tactic view shows: (none shown, image texture or None, lines of text, Szükséges rows)."""
    lines = [t for t in view.used.values()] if view.used else []
    texts = [fs.__text for fs in lines if fs.__shown]
    needs = [r.text.__text for r in view.needs.values() if r.__shown] if view.left.__shown else []
    image = view.image.__texture if view.left.__shown and view.image.__shown else None
    return view.none.__shown, image, texts, needs


gm = Client('Gm', 0, 1, 'WARRIOR')
tag = Client('Tag', 4, 2, 'WARRIOR')
net = Guild(gm, tag)
onyxia = gm.event(raid='onyxia', size=40, name='Onyxia kedd', targets={'tank': 4, 'healer': 8, 'melee': 14, 'ranged': 14})
barrow = gm.event(raid='barrow', size=10, name='Barrow', start=START + 86400, deadline=START + 86400 - 3600,
                  targets={'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3})
hyjal = gm.event(raid='hyjal', size=20, name='Hyjal', start=START + 2 * 86400, deadline=START + 2 * 86400 - 3600)
net.run(5)
T = tag.ns.RaidTactics.TACTICS
PHASES = [p.title for p in T.onyxia.phases.values()]

# ---------------------------------------------------------------------------------------------------------------
# Onyxia's Lair: Infó / Taktika shows the three phases and the sketch; Bossok (1) and Taktika megnyitása lead there
tag.lua.execute('texts = {}')
ov = tag.open_event(onyxia.id)
bosses, opener = tag.g.KodoTimesRaidBosses, tag.g.KodoTimesRaidTacticsOpen
check(bosses.label.__text == 'Bossok (1)' and bosses.__enabled is not False and bosses.__alpha == 1,
      f'Onyxia\'s Bossok button: {bosses.label.__text!r}, enabled {bosses.__enabled}')
check(opener.label.__text == 'Taktika megnyitása' and tag.shown('KodoTimesRaidTacticsOpen'), 'no Taktika megnyitása button')
for button in ('KodoTimesRaidBosses', 'KodoTimesRaidTacticsOpen'):
    tag.click('KodoTimesRaidEventTab_overview')
    tag.click(button)
    f = tag.window()
    info = f.eventPanels.info
    check(info is not None and info.__shown and not f.eventPanels.overview.__shown, f'{button} did not open Infó / Taktika')
    fill = tag.g.KodoTimesRaidEventTab_info.glass.fill[1].__vertex   # (0.12.1: an active event tab is gold)
    check([round(x * 255) for x in fill.values()] == [round(tag.ns.C.gold[i] * 255) for i in (1, 2, 3)],
          f'after {button} the Infó / Taktika tab is not the active one')
none, image, texts, needs = view_state(info.view)
check(not none and image is not None and image.endswith('Textures\\onyxia_map'), f'the Onyxia tab\'s image is {image!r}')
check(PHASES == ['1. fázis (100–65%)', '2. fázis (65–40%)', '3. fázis (40–0%)'], f'the phases are {PHASES}')
for ph in T.onyxia.phases.values():
    check(ph.title in texts and ph.text in texts, f'{ph.title}: its title or text is not shown')
    for role, label in (('TANK', 'Tank'), ('HEALER', 'Gyógyító'), ('DPS', 'DPS')):
        check(any(t.endswith(label + ':|r ' + ph.roles[role]) for t in texts), f'{ph.title}: the {label} line is not shown')
check(texts[0] == 'Classic alapján, WoW Forever-ben eltérhet.', f'the tactic is not marked as Classic: {texts[:1]}')
check('Bossok: Onyxia' in texts, 'the boss is not named')
check(any('Deep Breath' in t for t in texts) and any('Bellowing Roar' in t for t in texts), 'Deep Breath / the fear is missing')
check(len(needs) == 6 and needs[0].startswith('Greater Fire Protection Potion'), f'Szükséges lists {needs}')
check(info.head.__text == "Onyxia's Lair · Dustwallow Marsh · 40 fő", f'the tab heads {info.head.__text!r}')
on_screen = [t for t in tag.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t.replace('Kodo Times', '').replace('Guild Raid Manager', ''))})
check(not english, f'English words on the tactic: {english}')

check(not info.view.bossRow.__shown, 'the Onyxia tactic shows a boss row')

# ---------------------------------------------------------------------------------------------------------------
# 0.14.0, the boss row: a stub tactic of two bosses (one open, one locked) put into TACTICS for a moment
view = info.view
tag.lua.execute(r"""NS.RaidTactics.TACTICS.teszt = { source = "Teszt forrás", bosses = { "Egyik boss", "Másik boss" },
    encounters = {
        { name = "Egyik boss", short = "Egyik", image = "teszt_vazlat", legend = "Jelmagyarázat",
          needs = { { name = "Bájital", icon = "Interface\\Icons\\INV_Potion_54" } },
          phases = { { title = "Egyik fázis", text = "Leírás", roles = { TANK = "t", HEALER = "h", DPS = "d" } } } },
        { name = "Másik boss", short = "Másik", locked = true },
    } }""")
view.ShowTactic(view, 'teszt')
stub = [tag.g['KodoTimesRaidInfoTacticsBoss' + str(i)] for i in (1, 2)]
check(view.bossRow.__shown and all(tag.shown('KodoTimesRaidInfoTacticsBoss' + str(i)) for i in (1, 2)),
      'the stub tactic shows no row of two boss buttons')
check([b.label.__text for b in stub] == ['Egyik', 'Másik'] and [b.boss for b in stub] == ['Egyik boss', 'Másik boss'],
      f'the stub\'s boss buttons are {[b.label.__text for b in stub]}')
check(stub[0].__alpha == 1 and stub[1].__alpha < 1 and stub[0].active and not stub[1].active,
      'the stub: the open boss is not chosen at full alpha, or the locked one is not greyed out')
check(view.bossButtons[3] is None or not view.bossButtons[3].__shown, 'the stub shows a third boss button')
none, image, texts, needs = view_state(view)
check(not none and image is not None and image.endswith('Textures\\teszt_vazlat') and needs == ['Bájital']
      and 'Leírás' in texts and 'Jelmagyarázat' in texts and texts[0] == 'Teszt forrás',
      f'the stub\'s open boss shows {image}, {needs}, {texts}')
check(all(any(t.endswith(label + ':|r ' + v) for t in texts) for label, v in (('Tank', 't'), ('Gyógyító', 'h'), ('DPS', 'd'))),
      f'the stub\'s open boss has no Tank / Gyógyító / DPS lines: {texts}')
check(not any(t.startswith('Bossok:') for t in texts), 'a tactic with a boss row still lists its bosses in the text')
tag.click('KodoTimesRaidInfoTacticsBoss2')
none, image, texts, needs = view_state(view)
check(not none and image is None and needs == [] and not view.needsTitle.__shown and view.lock.__shown
      and 'Másik boss' in texts and 'Zárt ajtó mögött – még nincs taktika' in texts and 'Leírás' not in texts
      and stub[1].active and not stub[0].active, f'the stub\'s locked boss shows {image}, {needs}, {texts}')
tag.click('KodoTimesRaidInfoTacticsBoss1')
none, image, texts, needs = view_state(view)
check(image is not None and image.endswith('teszt_vazlat') and needs == ['Bájital'] and not view.lock.__shown
      and 'Leírás' in texts, 'back on the stub\'s open boss its sketch, Szükséges and text are not shown again')
tag.click('KodoTimesRaidInfoTacticsBoss2')
view.ShowTactic(view, 'onyxia')
none, image, texts, needs = view_state(view)
check(not view.bossRow.__shown and not stub[0].__shown and image.endswith('onyxia_map') and len(needs) == 6
      and 'Bossok: Onyxia' in texts, 'after the stub, Onyxia shows a boss row or not its own tactic')
view.ShowTactic(view, 'teszt')
check(stub[0].active and view_state(view)[1].endswith('teszt_vazlat'), 'a new raid does not start on its first boss')
tag.lua.execute('NS.RaidTactics.TACTICS.teszt = nil')

# ---------------------------------------------------------------------------------------------------------------
# 0.14.0, Barrow Deeps: Winterspring, 8 bosses; Bossok (8) and Taktika megnyitása open its tactic, one per boss
r = tag.ns.RaidCatalog.Get('barrow')
check(r.zone == 'Winterspring' and r.bosses == 8, f'Barrow Deeps is at {r.zone} with {r.bosses} bosses')
ov = tag.open_event(barrow.id)
check((ov.info.zone.__text, ov.info.size.__text, ov.info.bosses.__text) == ('Winterspring', '10 fő', '8 boss'),
      f'Barrow\'s Raid infó: {ov.info.zone.__text!r}, {ov.info.size.__text!r}, {ov.info.bosses.__text!r}')
b = tag.g.KodoTimesRaidBosses
check(b.label.__text == 'Bossok (8)' and b.__enabled is not False and b.__alpha == 1,
      f'Barrow\'s Bossok button: {b.label.__text!r}, enabled {b.__enabled}, alpha {b.__alpha}')
for button in ('KodoTimesRaidBosses', 'KodoTimesRaidTacticsOpen'):
    tag.click('KodoTimesRaidEventTab_overview')
    tag.click(button)
    f = tag.window()
    check(f.eventPanels.info.__shown and not f.eventPanels.overview.__shown, f'Barrow: {button} did not open Infó / Taktika')
info = tag.window().eventPanels.info
view = info.view
check(info.head.__text == 'Barrow Deeps · Winterspring · 10 fő', f'Barrow\'s tab heads {info.head.__text!r}')
BOSSES = ['Chillhowl', 'Elder Tangleclaw', 'Khalith the Dreadspinner', 'Well of Sorrow', 'Amethrax',
          "Del'lynar Songwood", 'Ravus and Darlissa', 'Sonya Darkhallow']
NAMES = ['KodoTimesRaidInfoTacticsBoss' + str(i) for i in range(1, 9)]
buttons = [tag.g[n] for n in NAMES]
check(view.bossRow.__shown and all(tag.shown(n) for n in NAMES), 'Barrow: the row of eight boss buttons is not shown')
check([b.boss for b in buttons] == BOSSES, f'Barrow\'s boss buttons are {[b.boss for b in buttons]}')
check(all(b.__alpha == 1 for b in buttons[:5]) and all(b.__alpha < 1 for b in buttons[5:]),
      f'Barrow: not the last three greyed out: {[b.__alpha for b in buttons]}')
check(view.bossButtons[9] is None, 'Barrow has a ninth boss button')
xs = [tag.lua.eval('function(b) local _, _, _, x = b:GetPoint(1); return x end')(b) for b in buttons]
check(xs == sorted(xs) and len(set(xs)) == 8, f'Barrow\'s boss buttons are not in one row from the left: {xs}')
BARROW = tag.ns.RaidTactics.TACTICS.barrow
SOURCE = BARROW.source
check('WoW Forever' in SOURCE and 'december 10' in SOURCE and 'nerf' in SOURCE,
      f'Barrow\'s source line does not name WoW Forever after the December 10 nerf: {SOURCE!r}')
check(list(BARROW.bosses.values()) == BOSSES, f'Barrow\'s bosses are {list(BARROW.bosses.values())}')
IMAGES = ['barrow_chillhowl', 'barrow_tangleclaw', 'barrow_khalith', 'barrow_wellofsorrow', 'barrow_amethrax']
tag.lua.execute('texts = {}')
shown_text = {}
for i, (boss, img) in enumerate(zip(BOSSES, IMAGES), 1):
    tag.click(NAMES[i - 1])
    none, image, texts, needs = view_state(view)
    enc = BARROW.encounters[i]
    shown_text[boss] = ' '.join(texts)
    check(not none and image is not None and image.endswith('Textures\\' + img), f'{boss}: the sketch is {image!r}')
    check(len(needs) >= 1 and view.needsTitle.__shown and not view.lock.__shown, f'{boss}: Szükséges lists {needs}')
    check(texts and texts[0] == SOURCE, f'{boss}: the first line is {texts[:1]}')
    check(enc.legend in texts, f'{boss}: no legend of the sketch')
    for ph in enc.phases.values():
        check(ph.title in texts and ph.text in texts, f'{boss}: {ph.title!r}, its title or description is not shown')
    for label in ('Tank', 'Gyógyító', 'DPS'):
        check(any((label + ':|r ') in t for t in texts), f'{boss}: no {label} line')
    check(buttons[i - 1].active and sum(1 for b in buttons if b.active) == 1, f'{boss}: its button is not the chosen one')
check('Fire, Wind, Water, Earth' in shown_text['Elder Tangleclaw'] and '30%' in shown_text['Elder Tangleclaw']
      and 'mind a négy totem' in shown_text['Elder Tangleclaw'], 'Elder Tangleclaw: no totem order or the 30% burst')
check('Tankcsere 10–15 stacknél' in shown_text['Chillhowl'], 'Chillhowl: no tank swap at 10–15 stacks')
check('4 perc után enrage' in shown_text['Well of Sorrow'] and '30% alatt ne tisztítsd a stackeket' in shown_text['Well of Sorrow'],
      'Well of Sorrow: no 4-minute enrage, or clearing stacks below 30% is not ruled out')
check('háttal álljon a falnak' in shown_text['Amethrax'] and 'minden Crystal Breaker után tankcsere' in shown_text['Amethrax'],
      'Amethrax: no back to the wall, or no swap after each Crystal Breaker')
check('jégelementálokat' in shown_text['Chillhowl'] and '20 méter' in shown_text['Chillhowl'],
      'Chillhowl: the ice elementals first or the 20 yd run-out are missing')
check('5 méter' in shown_text['Elder Tangleclaw'] and 'Chain Lightning' in shown_text['Elder Tangleclaw'],
      'Elder Tangleclaw: no 5 yd spread for Chain Lightning')
check('Ruinous Blight' in shown_text['Khalith the Dreadspinner'] and 'Lassítsátok' in shown_text['Khalith the Dreadspinner']
      and 'Broodweaver Arrax' in shown_text['Khalith the Dreadspinner'], 'Khalith: no slow, Ruinous Blight cleanse or Arrax')
check('Power Overwhelming' in shown_text['Well of Sorrow'], 'Well of Sorrow: no Power Overwhelming')
for i in (6, 7, 8):
    tag.click(NAMES[i - 1])
    none, image, texts, needs = view_state(view)
    check(not none and image is None and needs == [] and not view.needsTitle.__shown and view.lock.__shown
          and BOSSES[i - 1] in texts and 'Zárt ajtó mögött – még nincs taktika' in texts and texts[0] == SOURCE
          and buttons[i - 1].active, f'{BOSSES[i - 1]}: shows {image}, {needs}, {texts}')
on_screen = [t for t in tag.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t.replace('Kodo Times', '').replace('Guild Raid Manager', ''))})
check(not english, f'English words on the Barrow tactic: {english}')
check(not any(ENGLISH.search(b.label.__text) or ENGLISH.search(b.boss) for b in buttons), 'English words on a boss button')
# the chosen boss stays through a refresh; another raid and back starts on the first boss again
tag.click(NAMES[2])
tag.ns.RaidUI.Refresh()
check(buttons[2].active and view_state(view)[1].endswith('barrow_khalith'), 'a refresh lost the chosen boss')
tag.open_event(onyxia.id, 'info')
check(not view.bossRow.__shown and view_state(view)[1].endswith('onyxia_map'), 'Onyxia after Barrow shows a boss row')
tag.open_event(barrow.id, 'info')
check(buttons[0].active and view_state(view)[1].endswith('barrow_chillhowl'), 'back on Barrow it is not on Chillhowl')

# ---------------------------------------------------------------------------------------------------------------
# Hyjal Summit: "Még nincs taktika", its Bossok button greyed out
for ev, n in ((hyjal, 13),):
    tag.open_event(ev.id)
    b = tag.g.KodoTimesRaidBosses
    check(b.label.__text == f'Bossok ({n})' and b.__enabled is False and b.__alpha < 1,
          f'{ev.data.name}: Bossok is {b.label.__text!r}, enabled {b.__enabled}')
    tag.click('KodoTimesRaidBosses')
    check(tag.window().eventPanels.overview.__shown, f'{ev.data.name}: the greyed-out Bossok did something')
    tag.click('KodoTimesRaidTacticsOpen')
    info = tag.window().eventPanels.info
    none, image, texts, needs = view_state(info.view)
    check(info.__shown and none and info.view.none.__text == 'Még nincs taktika' and image is None and texts == []
          and needs == [], f'{ev.data.name}: Infó / Taktika shows {none}, {image}, {texts}, {needs}')
    check(not info.view.bossRow.__shown, f'{ev.data.name}: a boss row')
    tag.open_event(ev.id, 'info')
    check(tag.window().eventPanels.info.view.none.__shown, f'{ev.data.name}: the tab, opened directly, has a tactic')
# and back to Onyxia: the same panel shows its tactic again
tag.open_event(onyxia.id, 'info')
check(not tag.window().eventPanels.info.view.none.__shown and view_state(tag.window().eventPanels.info.view)[1],
      'back on Onyxia the tactic is not shown again')

# the Taktikák main tab: the selected event's raid, then any raid of the catalogue
tag.click('KodoTimesRaidMainTab_tactics')
mp = tag.window().mainPanels.tactics
check(mp.__shown and mp.raid == 'onyxia' and not mp.view.none.__shown, 'the Taktikák tab does not show the selected Onyxia')
tag.click('KodoTimesRaidTacticsRaid_barrow')
none, image, texts, needs = view_state(mp.view)
check(mp.raid == 'barrow' and not none and mp.view.bossRow.__shown and image.endswith('barrow_chillhowl')
      and all(tag.shown('KodoTimesRaidTacticsMainBoss' + str(i)) for i in range(1, 9)) and needs and texts[0] == SOURCE,
      'Taktikák: Barrow Deeps does not show its tactic with the boss row')
check([tag.g['KodoTimesRaidTacticsMainBoss' + str(i)].boss for i in range(1, 9)] == BOSSES, 'Taktikák: Barrow\'s bosses')
tag.click('KodoTimesRaidTacticsMainBoss5')
check(view_state(mp.view)[1].endswith('barrow_amethrax'), 'Taktikák: choosing Amethrax does not show its sketch')
tag.click('KodoTimesRaidTacticsRaid_hyjal')
check(mp.view.none.__shown and mp.view.none.__text == 'Még nincs taktika', 'Taktikák: Hyjal Summit has a tactic')
check(not mp.view.bossRow.__shown, 'Taktikák: Hyjal Summit shows a boss row')
tag.click('KodoTimesRaidTacticsRaid_onyxia')
none, image, texts, _ = view_state(mp.view)
check(not none and image.endswith('onyxia_map') and all(p in texts for p in PHASES), 'Taktikák: Onyxia is not shown')
check(not mp.view.bossRow.__shown and not tag.shown('KodoTimesRaidTacticsMainBoss1'), 'Taktikák: Onyxia shows the boss row')

# 0.15.0: a battleground event (Warsong Gulch): Bossok greyed out, Infó / Taktika says "Még nincs taktika"; the
# Taktikák main tab still lists only the three raids (Onyxia when the selected event is a battleground)
wsg = gm.event(raid='wsg', size=10, name='WSG', start=START + 3 * 86400, deadline=START + 3 * 86400 - 3600,
               targets={'tank': 0, 'healer': 3, 'melee': 4, 'ranged': 3})
check(wsg is not None, 'the Warsong Gulch event was not saved')
net.run(3)
tag.open_event(wsg.id)
b = tag.g.KodoTimesRaidBosses
check(b.__enabled is False and b.__alpha < 1, f'Warsong Gulch: Bossok is {b.label.__text!r}, enabled {b.__enabled}')
tag.click('KodoTimesRaidTacticsOpen')
info = tag.window().eventPanels.info
none, image, texts, needs = view_state(info.view)
check(info.__shown and none and info.view.none.__text == 'Még nincs taktika' and image is None and texts == [],
      f'Warsong Gulch: Infó / Taktika shows {none}, {image}, {texts}')
check(info.head.__text == 'Warsong Gulch · The Barrens · 10 fő', f'the Warsong Gulch tab heads {info.head.__text!r}')
fresh = Client('Tag', 4, 9, 'WARRIOR')
fresh_net = Guild(gm, fresh)
fresh.ns.RaidSync.Resync()
fresh_net.run(20)
fresh.open_event(wsg.id)
fresh.click('KodoTimesRaidMainTab_tactics')
fp = fresh.window().mainPanels.tactics
buttons = sorted(k for k in fp.buttons.keys())
check(buttons == ['barrow', 'hyjal', 'onyxia'] and fresh.g.KodoTimesRaidTacticsRaid_wsg is None
      and fresh.g.KodoTimesRaidTacticsRaid_ab is None and fresh.g.KodoTimesRaidTacticsRaid_darkspear is None,
      f'the Taktikák tab lists {buttons}')
check(fp.raid == 'onyxia' and not fp.view.none.__shown, f'Taktikák on a selected battleground event shows {fp.raid!r}')

# the files: Theme.lua pieces only; the sketch through ns.Img
for name in ('RaidRoster.lua', 'RaidBuffs.lua', 'RaidTactics.lua'):
    code = '\n'.join(line.split('--')[0] for line in (ADDON / name).read_text(encoding='utf-8').splitlines())
    for banned in ('Template', 'GameFont', 'StaticPopup', 'SetFontObject', ':CreateFontString(', ':CreateTexture(', 'Morpheus'):
        check(banned not in code, f'{name} uses {banned}')
check('ns.Img(left, "onyxia_map"' in (ADDON / 'RaidTactics.lua').read_text(encoding='utf-8'), 'the sketch is not an ns.Img')

# ---------------------------------------------------------------------------------------------------------------
# the texture: a 512 x 512 TGA (32-bit, uncompressed, as the other textures), drawn again byte for byte
tga = (ADDON / 'Textures' / 'onyxia_map.tga').read_bytes()
width, height = tga[12] | tga[13] << 8, tga[14] | tga[15] << 8
check(tga[2] == 2 and tga[16] == 32 and (width, height) == (512, 512) and len(tga) == 18 + 512 * 512 * 4,
      f'onyxia_map.tga: type {tga[2]}, {width}x{height}, {tga[16]} bit, {len(tga)} bytes')
glow = (ADDON / 'Textures' / 'glow.tga').read_bytes()
check(tga[17] == glow[17], f'onyxia_map.tga has descriptor {tga[17]:#x}, the other textures {glow[17]:#x}')
spec = importlib.util.spec_from_file_location('make_onyxia_map', root / 'tools' / 'make_onyxia_map.py')
maker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(maker)
check(maker.render() == tga, 'tools/make_onyxia_map.py does not draw KodoTimes/Textures/onyxia_map.tga again byte for byte')
# 0.14.0: the five Barrow Deeps sketches, the same kind of file, drawn again byte for byte by tools/make_barrow_maps.py
spec = importlib.util.spec_from_file_location('make_barrow_maps', root / 'tools' / 'make_barrow_maps.py')
barrow_maker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(barrow_maker)
check(sorted(barrow_maker.MAPS) == sorted(IMAGES), f'tools/make_barrow_maps.py draws {sorted(barrow_maker.MAPS)}')
for img in IMAGES:
    path = ADDON / 'Textures' / f'{img}.tga'
    tga = path.read_bytes() if path.exists() else b'\0' * 18
    width, height = tga[12] | tga[13] << 8, tga[14] | tga[15] << 8
    check(tga[2] == 2 and tga[16] == 32 and (width, height) == (512, 512) and len(tga) == 18 + 512 * 512 * 4,
          f'{img}.tga: type {tga[2]}, {width}x{height}, {tga[16]} bit, {len(tga)} bytes')
    check(tga[17] == glow[17], f'{img}.tga has descriptor {tga[17]:#x}, the other textures {glow[17]:#x}')
    check(barrow_maker.render(img) == tga, f'tools/make_barrow_maps.py does not draw {img}.tga again byte for byte')

# ---------------------------------------------------------------------------------------------------------------
# the release: 0.12.0 in the TOC and README.txt, the changelog says a full restart; README.md describes it
toc = (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8')
version = re.search(r'^## Version:\s*(\S+)', toc, re.MULTILINE).group(1)
check(tuple(int(x) for x in version.split('.')) >= (0, 12, 0), f'the version {version} is not 0.12.0 or later')
check(FILES.index('RaidRoster.lua') == FILES.index('RaidAdmin.lua') + 1 and FILES.index('RaidBuffs.lua') ==
      FILES.index('RaidRoster.lua') + 1 and FILES.index('RaidTactics.lua') == FILES.index('RaidBuffs.lua') + 1,
      f'KodoTimes.toc lists {FILES}')
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
entry = re.search(r'^0\.12\.0:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
entry = re.sub(r'\s+', ' ', entry.group(0)) if entry else ''
check('teljesen újra kell indítani' in entry and '/reload nem elég' in entry,
      'README.txt\'s 0.12.0 entry does not say the client must be restarted fully')
for word in ('roster', 'Buffok', 'Onyxia', 'Hamarosan'):
    check(word.lower() in entry.lower(), f'README.txt\'s 0.12.0 entry does not mention {word}')
md = (root / 'README.md').read_text(encoding='utf-8')
raid = md.split('## Raid Management')[1].split('\n## ')[0] if '## Raid Management' in md else ''
for words in (('Roster', 'csapat', 'tartalék'), ('felugró hír', 'Beosztva'), ('Buffok', 'Raid buff lefedettség', 'Valószínű'),
              ('Onyxia', 'Infó / Taktika', 'Classic alapján')):
    check(all(w in raid for w in words), f'README.md\'s Raid Management part does not describe {words}')
limits = raid.split('Korlátozások:')[1] if 'Korlátozások:' in raid else ''
check('Hamarosan' not in limits and 'Még nincs taktika' in limits, 'README.md\'s Korlátozások still lists Hamarosan tabs')

# 0.14.0: the TOC and README.txt's changelog, which says a full restart (new textures); README.md describes the tactic
check(tuple(int(x) for x in version.split('.')) >= (0, 14, 0), f'the version {version} is not 0.14.0 or later')
entry = re.search(r'^0\.14\.0:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
entry = re.sub(r'\s+', ' ', entry.group(0)) if entry else ''
check('teljesen újra kell indítani' in entry and '/reload nem elég' in entry,
      'README.txt\'s 0.14.0 entry does not say the client must be restarted fully')
for word in ('Barrow Deeps', 'Winterspring', 'Zárt ajtó mögött'):
    check(word in entry, f'README.txt\'s 0.14.0 entry does not mention {word}')
for words in (('Barrow Deeps', 'Winterspring', 'december 10', 'Zárt ajtó mögött'),):
    check(all(w in raid for w in words), f'README.md\'s Raid Management part does not describe {words}')
check('Teldrassil' not in md and 'Teldrassil' not in readme,
      'README.md or README.txt still puts Barrow Deeps in Teldrassil')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: Onyxia\'s Lair: Infó / Taktika shows the three phases with Tank / Gyógyító / DPS, Szükséges and the '
      'onyxia_map sketch, marked Classic, no boss row; Bossok (1) and Taktika megnyitása open it; 0.14.0: a boss row '
      'for a tactic with encounters (a stub of an open and a locked boss); Barrow Deeps at Winterspring with Bossok (8) '
      'opening its tactic: eight boss buttons, the five open ones with their barrow_* sketch, Szükséges, text and '
      'Tank / Gyógyító / DPS, the last three greyed out and "Zárt ajtó mögött", after the December 10 nerf, no English '
      'word; Hyjal Summit says Még nincs taktika (Bossok greyed out); Taktikák per raid with the boss row for Barrow '
      'only; onyxia_map.tga and the five barrow_*.tga 512x512 and redrawn byte for byte; TOC 0.14.0, README.txt full '
      'restart, README.md')
