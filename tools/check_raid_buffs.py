"""Check the Raid Management buffs (RaidBuffs.lua, 0.12.0): several clients in Lua 5.1 with a stub WoW API and a guild
channel.

The Buffok tab and Áttekintés' Raid buff lefedettség block show which raid buffs an event has from the classes going:
without a roster from the Jön and Talán signups (not Nem jön, not Visszavonta), with one from its teams (not the
reserve; a member without a signup by the guild roster's class). A buff nobody gives is "Hiányzik"; a talent buff is
"Valószínű", and Leader of the Pack comes only from a druid with the DPS role. Paladin blessings are not listed for a
Horde guild that has no paladin. 0.12.11: on an event of 2 raids with a roster the Buffok tab and the block show
the A raid's and the B raid's coverage apart; without a roster they stay one list from the signups.
0.15.1: a rostered player who withdraws or declines after the roster's save gives no buff (signed up again, unplaced,
neither); one on the roster without a signup still does.
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_buffs.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_buffs.py')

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




def coverage(c, eid):
    cov = c.ns.RaidBuffs.Coverage(c.ns.Raid.Get('event', eid))
    return {row.buff.name: (row.state, sorted(row['from'].values())) for row in cov.list.values()}, cov


def tab_rows(c):
    """The Buffok tab as on screen: {buff name: (state text, givers text)}, the source line, the counts line."""
    p = c.window().eventPanels.buffs
    rows = {}
    while True:
        for r in p.list.rows.values():
            if r.__shown:
                rows[r.name.__text] = (r.state.__text, r['from'].__text)
        if p.list.offset + len(list(p.list.rows.values())) >= len(list(p.list['items'].values())):
            break
        c.g.Run(p.list, 'OnMouseWheel', -1)
    return rows, p.source.__text, p.count.__text


def block(c):
    """Áttekintés' block: {buff id: state} of the icons shown, and its counts line."""
    box = c.window().eventPanels.overview.buffs
    return {f.buff.id: f.state for f in box.icons.values() if f.__shown}, box.count.__text, box.title.__text


# Sok3 is a warlock here (no signup: the class comes from the guild roster)
ROSTER = [(n, r, 'WARLOCK' if n == 'Sok3-Forever' else c) for n, r, c in ROSTER]
gm = Client('Gm', 0, 1, 'WARRIOR')
mage, priest, druid = Client('Uj', 4, 2, 'MAGE'), Client('Tiszt', 1, 3, 'PRIEST'), Client('Higgsbozon Lightchaser', 4, 4, 'DRUID')
hunter, shaman = Client('Sok1', 4, 5, 'HUNTER'), Client('Sok2', 4, 6, 'SHAMAN')
net = Guild(gm, mage, priest, druid, hunter, shaman)
ev = gm.event(raid='onyxia', size=40, name='Onyxia', targets={'tank': 4, 'healer': 8, 'melee': 14, 'ranged': 14})
eid = ev.id
net.run(3)
mage.ns.RaidSignups.Submit(eid, 'Attending', 'DPS', '')
priest.ns.RaidSignups.Submit(eid, 'Tentative', 'HEALER', '')
druid.ns.RaidSignups.Submit(eid, 'Attending', 'DPS', '')
hunter.ns.RaidSignups.Submit(eid, 'Declined', 'DPS', '')
shaman.ns.RaidSignups.Submit(eid, 'Attending', 'HEALER', '')
net.run(5)

# ---------------------------------------------------------------------------------------------------------------
# without a roster: the Jön and Talán signups (the hunter said Nem jön: no Trueshot Aura)
cov, raw = coverage(gm, eid)
want = {
    'Arcane Intellect': ('have', ['Uj']), 'Power Word: Fortitude': ('have', ['Tiszt']),
    'Divine Spirit': ('likely', ['Tiszt']), 'Shadow Protection': ('have', ['Tiszt']),
    'Mark of the Wild': ('have', ['Higgsbozon Lightchaser']), 'Leader of the Pack': ('likely', ['Higgsbozon Lightchaser']),
    'Battle Shout': ('missing', []), 'Trueshot Aura': ('missing', []), 'Blood Pact': ('missing', []),
    'Windfury Totem': ('have', ['Sok2']), 'Strength of Earth Totem': ('have', ['Sok2']),
    'Grace of Air Totem': ('have', ['Sok2']), 'Mana Spring Totem': ('have', ['Sok2']),
}
check(cov == want, f'from the signups the coverage is {cov}')
check(raw['from'] == 'signups' and raw.players == 4 and (raw.have, raw.likely, raw.missing) == (8, 2, 3),
      f'from the signups: {raw["from"]}, {raw.players} players, {raw.have}/{raw.likely}/{raw.missing}')
gm.lua.execute('texts = {}')
ov = gm.open_event(eid)
icons, count, title = block(gm)
check(title == 'Raid buff lefedettség', f'the Áttekintés block is titled {title!r}')
check(icons == {gm.ns.RaidBuffs.BUFFS[i].id: s for i in range(1, 18) for name, (s, _) in want.items()
                if gm.ns.RaidBuffs.BUFFS[i].name == name}, f'the block\'s icons are {icons}')
check(count == 'Megvan: 8 · Valószínű: 2 · Hiányzik: 3', f'the block says {count!r}')
check(not any(k in icons for k in ('might', 'wisdom', 'kings', 'salvation')), 'a Horde guild without paladins lists blessings')
missing_icon = gm.g.KodoTimesRaidBuffIcon_shout
check(missing_icon.icon.__alpha < 1, 'a missing buff\'s icon is not dimmed')
gm.g.Run(missing_icon, 'OnEnter')
check(list(gm.g.tooltip.lines.values())[:2] == ['Battle Shout', 'Hiányzik'], f'the tooltip is {list(gm.g.tooltip.lines.values())}')
gm.click('KodoTimesRaidEventTab_buffs')
rows, source, counts = tab_rows(gm)
check(source == 'Még nincs roster: a Jön és Talán jelentkezők alapján (4 fő).', f'the Buffok tab says {source!r}')
check(counts == 'Megvan: 8 · Valószínű: 2 · Hiányzik: 3', f'the Buffok tab counts {counts!r}')
STATE = {'have': 'Megvan', 'likely': 'Valószínű', 'missing': 'Hiányzik'}
check(rows == {name: (STATE[s], ', '.join(who)) for name, (s, who) in want.items()}, f'the Buffok tab shows {rows}')
check(gm.window().eventPanels.buffs.note.__text.startswith('Valószínű: tehetségfától'), 'the tab does not explain Valószínű')
on_screen = [t for t in gm.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t.replace('Kodo Times', '').replace('Guild Raid Manager', ''))})
check(not english, f'English words on the Buffok tab / block: {english}')

# a druid signed up as a tank gives no Leader of the Pack
druid.ns.RaidSignups.Submit(eid, 'Attending', 'TANK', '')
net.run(3)
cov, _ = coverage(gm, eid)
check(cov['Leader of the Pack'] == ('missing', []) and cov['Mark of the Wild'][0] == 'have',
      f'a druid tank gives Leader of the Pack: {cov["Leader of the Pack"]}')

# ---------------------------------------------------------------------------------------------------------------
# with a roster: its teams only (the priest in the reserve does not count; Sok3, a warlock by the guild roster,
# without a signup does)
gm.save(eid, {'Gm': 'TANK:1', 'Uj': 'DPS:1', 'Higgsbozon Lightchaser': 'DPS:2', 'Sok3': 'DPS:2', 'Tiszt': 'HEALER:0'})
net.run(5)
for c in (gm, mage):
    cov, raw = coverage(c, eid)
    check(raw['from'] == 'roster' and raw.players == 4, f'{c.name}: with a roster it counts {raw["from"]}, {raw.players}')
    check(cov['Battle Shout'] == ('have', ['Gm']) and cov['Blood Pact'] == ('have', ['Sok3'])
          and cov['Leader of the Pack'] == ('likely', ['Higgsbozon Lightchaser'])
          and cov['Power Word: Fortitude'] == ('missing', []) and cov['Windfury Totem'] == ('missing', []),
          f'{c.name}: from the roster the coverage is {cov}')
mage.open_event(eid, 'buffs')
rows, source, counts = tab_rows(mage)
check(source == 'A roster csapatai alapján (4 fő).', f'with a roster the Buffok tab says {source!r}')
check(rows['Power Word: Fortitude'] == ('Hiányzik', '') and rows['Battle Shout'] == ('Megvan', 'Gm')
      and rows['Leader of the Pack'] == ('Valószínű', 'Higgsbozon Lightchaser'), f'with a roster the tab shows {rows}')
mage.open_event(eid)
icons, count, _ = block(mage)
check(icons['fortitude'] == 'missing' and icons['shout'] == 'have' and icons['bloodpact'] == 'have'
      and icons['pack'] == 'likely', f'with a roster the block shows {icons}')
_, raw = coverage(mage, eid)
check(count == f'Megvan: {raw.have} · Valószínű: {raw.likely} · Hiányzik: {raw.missing}', f'the block says {count!r}')

# a paladin on the roster: his blessings are listed (Kings as Valószínű), even for a Horde guild
gm.lua.execute('roster[#roster + 1] = { "Lovag-Forever", 4, "PALADIN" }')
gm.ns.RaidRoster.ForgetGuild()
gm.save(eid, {'Gm': 'TANK:1', 'Lovag': 'HEALER:1'})
cov, _ = coverage(gm, eid)
check(cov.get('Blessing of Might') == ('have', ['Lovag']) and cov.get('Blessing of Kings') == ('likely', ['Lovag']),
      f'a paladin on the roster: {cov.get("Blessing of Might")}, {cov.get("Blessing of Kings")}')

# nobody to count: no roster, no signups
empty = gm.event(name='Üres', start=START + 86400, deadline=START + 86400 - 3600)
gm.open_event(empty.id, 'buffs')
_, source, counts = tab_rows(gm)
_, raw = coverage(gm, empty.id)
check(source.startswith('Még nincs kit számolni') and raw.have == 0 and raw.likely == 0 and raw.missing == 13,
      f'nobody going: {source!r}, {raw.have}/{raw.likely}/{raw.missing}')

# ---------------------------------------------------------------------------------------------------------------
# 0.12.11 (#51): an event of 2 raids. Without a roster: one list from the Jön / Talán signups (they belong to no
# raid). With a roster: the A raid's and the B raid's coverage apart, on the Buffok tab and in the Áttekintés block; a
# buff given only in the A raid is Megvan there and Hiányzik in the B raid.
def tab_items(c):
    """The Buffok tab's rows in order, scrolled through: [(name, state, from)]; a raid's heading has state ''."""
    p = c.window().eventPanels.buffs
    lst = p.list
    lst.offset = 0
    lst.Draw(lst)
    got = {}
    while True:
        for i, r in enumerate(lst.rows.values()):
            if r.__shown:
                got[lst.offset + i] = (r.name.__text, r.state.__text, r['from'].__text)
        if lst.offset + len(list(lst.rows.values())) >= len(list(lst['items'].values())):
            break
        c.g.Run(lst, 'OnMouseWheel', -1)
    return [got[k] for k in sorted(got)]


def sections(items):
    out, cur = {}, None
    for name, state, who in items:
        if state == '' and name in ('A raid', 'B raid'):
            cur = name
            out[cur] = {'_count': who}
        else:
            out.setdefault(cur, {})[name] = (state, who)
    return out


ab = gm.event(name='Két Barrow', raid='barrow', size=10, raids=2, start=START + 2 * 3600, deadline=START - 3600,
              targets={'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3})
check(ab is not None and ab.data.raids == 2, 'the event of 2 raids was not saved')
net.run(3)
mage.ns.RaidSignups.Submit(ab.id, 'Attending', 'DPS', '')
priest.ns.RaidSignups.Submit(ab.id, 'Tentative', 'HEALER', '')
hunter.ns.RaidSignups.Submit(ab.id, 'Declined', 'DPS', '')
net.run(5)
# no roster yet: one list, from the signups
cov, raw = coverage(gm, ab.id)
check(not gm.ns.RaidBuffs.Split(gm.ns.Raid.Get('event', ab.id)) and raw['from'] == 'signups' and raw.players == 2
      and cov['Arcane Intellect'] == ('have', ['Uj']) and cov['Power Word: Fortitude'] == ('have', ['Tiszt'])
      and cov['Trueshot Aura'] == ('missing', []),
      f'10 x 2 without a roster: {raw["from"]}, {raw.players}, {cov}')
mage.open_event(ab.id)
icons, count, _ = block(mage)
box = mage.window().eventPanels.overview.buffs
check(count.startswith('Megvan: ') and not box.countB.__shown and not any(f.__shown for f in box.iconsB.values())
      and icons['intellect'] == 'have' and icons['fortitude'] == 'have',
      f'the block of 10 x 2 without a roster: {count!r}, B shown {box.countB.__shown}, {icons}')
mage.click('KodoTimesRaidEventTab_buffs')
items = tab_items(mage)
check(not [i for i in items if i[1] == ''] and len(items) == raw.have + raw.likely + raw.missing
      and mage.window().eventPanels.buffs.source.__text == 'Még nincs roster: a Jön és Talán jelentkezők alapján (2 fő).',
      f'the Buffok tab of 10 x 2 without a roster: {items}')

# with a roster: the mage and the warrior in the A raid (teams 1, 2), the priest in the B raid (team 3), the
# hunter in the reserve (counts nowhere)
r, errs = gm.save(ab.id, {'Uj': 'DPS:1', 'Gm': 'TANK:2', 'Tiszt': 'HEALER:3', 'Sok1': 'DPS:0'})
check(r is not None, f'the roster of 10 x 2 was not saved: {errs and dict(errs.items())}')
net.run(5)
for c in (gm, mage):
    ev2 = c.ns.Raid.Get('event', ab.id)
    a = {row.buff.name: (row.state, sorted(row['from'].values())) for row in c.ns.RaidBuffs.Coverage(ev2, 'A').list.values()}
    b = {row.buff.name: (row.state, sorted(row['from'].values())) for row in c.ns.RaidBuffs.Coverage(ev2, 'B').list.values()}
    check(c.ns.RaidBuffs.Split(ev2), f'{c.name}: an event of 2 raids with a roster is not split')
    check(a['Arcane Intellect'] == ('have', ['Uj']) and b['Arcane Intellect'] == ('missing', [])
          and a['Battle Shout'] == ('have', ['Gm']) and b['Battle Shout'] == ('missing', [])
          and a['Power Word: Fortitude'] == ('missing', []) and b['Power Word: Fortitude'] == ('have', ['Tiszt'])
          and b['Divine Spirit'] == ('likely', ['Tiszt']) and a['Trueshot Aura'] == b['Trueshot Aura'] == ('missing', []),
          f'{c.name}: A raid {a}, B raid {b}')
    whole, raw = coverage(c, ab.id)
    check(raw['from'] == 'roster' and raw.players == 3 and whole['Arcane Intellect'] == ('have', ['Uj']),
          f'{c.name}: the whole roster counts {raw.players} ({raw["from"]})')
# Áttekintés: the A raid's counts and icons, the B raid's under them
mage.open_event(ab.id)
box = mage.window().eventPanels.overview.buffs
icons_a = {f.buff.id: f.state for f in box.icons.values() if f.__shown}
icons_b = {f.buff.id: f.state for f in box.iconsB.values() if f.__shown}
ev2 = mage.ns.Raid.Get('event', ab.id)
ca, cb = mage.ns.RaidBuffs.Coverage(ev2, 'A'), mage.ns.RaidBuffs.Coverage(ev2, 'B')
check(icons_a['intellect'] == 'have' and icons_b['intellect'] == 'missing' and icons_a['fortitude'] == 'missing'
      and icons_b['fortitude'] == 'have' and icons_a['shout'] == 'have' and icons_b['shout'] == 'missing',
      f'the block of 10 x 2: A {icons_a}, B {icons_b}')
check(box.count.__text == f'A raid · Megvan: {ca.have} · Valószínű: {ca.likely} · Hiányzik: {ca.missing}'
      and box.countB.__shown
      and box.countB.__text == f'B raid · Megvan: {cb.have} · Valószínű: {cb.likely} · Hiányzik: {cb.missing}',
      f'the block of 10 x 2 counts {box.count.__text!r} / {box.countB.__text!r}')
lowest_a = min(f.__points[1][5] for f in box.icons.values() if f.__shown)
check(box.countB.__points[1][5] < lowest_a and all(f.__points[1][5] < box.countB.__points[1][5]
                                                   for f in box.iconsB.values() if f.__shown),
      'the B raid\'s line and icons are not under the A raid\'s')
mage.g.Run(mage.g.KodoTimesRaidBuffIconB_intellect, 'OnEnter')
check(list(mage.g.tooltip.lines.values())[:2] == ['Arcane Intellect', 'Hiányzik'],
      f'the B raid\'s Arcane Intellect tooltip is {list(mage.g.tooltip.lines.values())}')
# the Buffok tab: an A raid and a B raid section
mage.lua.execute('texts = {}')
mage.click('KodoTimesRaidEventTab_buffs')
sec = sections(tab_items(mage))
bp = mage.window().eventPanels.buffs
check(set(sec) == {'A raid', 'B raid'} and sec['A raid']['Arcane Intellect'] == ('Megvan', 'Uj')
      and sec['B raid']['Arcane Intellect'] == ('Hiányzik', '') and sec['B raid']['Power Word: Fortitude'] == ('Megvan', 'Tiszt')
      and sec['A raid']['Power Word: Fortitude'] == ('Hiányzik', '') and sec['A raid']['Battle Shout'] == ('Megvan', 'Gm'),
      f'the Buffok tab of 10 x 2: {sec}')
check(sec['A raid']['_count'] == f'Megvan: {ca.have} · Valószínű: {ca.likely} · Hiányzik: {ca.missing}'
      and bp.source.__text == 'A roster csapatai alapján (3 fő).'
      and bp.count.__text == 'Raidenként: az A raid 2, a B raid 1 fő.',
      f'the Buffok tab of 10 x 2 heads {sec["A raid"]["_count"]!r}, {bp.source.__text!r}, {bp.count.__text!r}')
on_screen = [t for t in mage.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t.replace('Kodo Times', '').replace('Guild Raid Manager', ''))})
check(not english, f'English words on the Buffok tab of 2 raids: {english}')
# an event of 1 raid with a roster stays one list
gm.open_event(eid, 'buffs')
check(not [i for i in tab_items(gm) if i[1] == ''] and not gm.ns.RaidBuffs.Split(gm.ns.Raid.Get('event', eid)),
      'an event of 1 raid with a roster shows raid sections')

# 0.15.1 (#61): a rostered player who withdraws or says Nem jön after the roster's save gives no buff any more, on
# every client and without a new save; signed up again (unplaced) still none. One put on without a signup still counts.
lev = gm.event(raid='onyxia', size=40, name='Lelépők', start=START + 2 * 86400, deadline=START + 2 * 86400 - 3600,
               targets={'tank': 4, 'healer': 8, 'melee': 14, 'ranged': 14})
net.run(3)
mage.ns.RaidSignups.Submit(lev.id, 'Attending', 'DPS', '')
shaman.ns.RaidSignups.Submit(lev.id, 'Attending', 'HEALER', '')
net.run(4)
gm.save(lev.id, {'Gm': 'TANK:1', 'Uj': 'DPS:1', 'Sok2': 'HEALER:1', 'Sok3': 'DPS:2'})
net.run(4)
cov, raw = coverage(priest, lev.id)
check(raw.players == 4 and cov['Arcane Intellect'] == ('have', ['Uj']) and cov['Windfury Totem'] == ('have', ['Sok2']),
      f'before anyone leaves the coverage is {raw.players} players, {cov}')
mage.ns.RaidSignups.Submit(lev.id, 'Withdrawn')
shaman.ns.RaidSignups.Submit(lev.id, 'Declined')
net.run(4)
for c in (gm, priest):
    cov, raw = coverage(c, lev.id)
    check(raw['from'] == 'roster' and raw.players == 2 and cov['Arcane Intellect'] == ('missing', [])
          and cov['Windfury Totem'] == ('missing', []) and cov['Blood Pact'] == ('have', ['Sok3'])
          and c.ns.Raid.Get('roster', lev.id).v == 1,
          f'{c.name}: after the mage withdrew and the shaman declined: {raw.players} players, {cov}')
priest.open_event(lev.id, 'buffs')
rows, source, _ = tab_rows(priest)
check(source == 'A roster csapatai alapján (2 fő).' and rows['Arcane Intellect'] == ('Hiányzik', ''),
      f'the Buffok tab after two left says {source!r}, {rows.get("Arcane Intellect")}')
mage.ns.RaidSignups.Submit(lev.id, 'Attending', 'DPS', '')
net.run(4)
cov, raw = coverage(priest, lev.id)
check(raw.players == 2 and cov['Arcane Intellect'] == ('missing', []),
      f'the mage signed up again (unplaced) gives a buff: {raw.players}, {cov["Arcane Intellect"]}')

code = '\n'.join(line.split('--')[0] for line in (ADDON / 'RaidBuffs.lua').read_text(encoding='utf-8').splitlines())
for banned in ('Template', 'GameFont', 'StaticPopup', 'SetFontObject', ':CreateFontString(', ':CreateTexture('):
    check(banned not in code, f'RaidBuffs.lua uses {banned}')

# ---------------------------------------------------------------------------------------------------------------
# 0.15.0: a battleground event (Arathi Basin) with signups: no Buffok tab and no Raid buff lefedettség block (Raid infó
# takes the width); a raid event opened after it has both again
ab = gm.event(raid='ab', size=15, name='AB', start=START + 86400, deadline=START + 86400 - 3600,
              targets={'tank': 0, 'healer': 4, 'melee': 6, 'ranged': 5})
check(ab is not None, 'the Arathi Basin event was not saved')
net.run(3)
mage.ns.RaidSignups.Submit(ab.id, 'Attending', 'DPS', '')
shaman.ns.RaidSignups.Submit(ab.id, 'Attending', 'HEALER', '')
net.run(5)
for c in (gm, mage):
    ov = c.open_event(ab.id)
    check(not c.g.KodoTimesRaidEventTab_buffs.__shown and not ov.buffs.__shown and ov.info.__shown,
          f'{c.name}: the Arathi Basin event shows the Buffok tab or the Raid buff lefedettség block')
    c.click('KodoTimesRaidEventTab_buffs')   # the hidden tab cannot be reached: Áttekintés stays
    f = c.window()
    check(ov.__shown and (f.eventPanels.buffs is None or not f.eventPanels.buffs.__shown),
          f'{c.name}: the Buffok panel opened on a battleground event')
    ov = c.open_event(eid)
    check(c.g.KodoTimesRaidEventTab_buffs.__shown and ov.buffs.__shown, f'{c.name}: the raid event lost Buffok')
    c.open_event(eid, 'buffs')
    check(c.window().eventPanels.buffs.__shown, f'{c.name}: Buffok does not open on the raid event')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: Buffok and Raid buff lefedettség from the Jön / Talán signups without a roster (Nem jön left out), from the '
      'roster\'s teams with one (the reserve left out, a member without a signup by the guild roster\'s class); missing '
      'buffs Hiányzik, talent buffs Valószínű, Leader of the Pack only from a DPS druid; no blessings for a Horde guild '
      'without a paladin; Hungarian; 0.12.11: an event of 2 raids with a roster shows the A and the B raid apart (a buff '
      'given only in A is Megvan there, Hiányzik in B), without a roster one list from the signups; 0.15.1: a player who '
      'left after the roster\'s save (Withdrawn or Declined, signed up again too) gives no buff')
