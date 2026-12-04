"""Check the Raid Management buffs (RaidBuffs.lua, 0.12.0): several clients in Lua 5.1 with a stub WoW API and a guild
channel.

The Buffok tab and Áttekintés' Raid buff lefedettség block show which raid buffs an event has from the classes going:
without a roster from the Jön and Talán signups (not Nem jön, not Visszavonta), with one from its teams (not the
reserve; a member without a signup by the guild roster's class). A buff nobody gives is "Hiányzik"; a talent buff is
"Valószínű", and Leader of the Pack comes only from a druid with the DPS role. Paladin blessings are not listed for a
Horde guild that has no paladin.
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

code = '\n'.join(line.split('--')[0] for line in (ADDON / 'RaidBuffs.lua').read_text(encoding='utf-8').splitlines())
for banned in ('Template', 'GameFont', 'StaticPopup', 'SetFontObject', ':CreateFontString(', ':CreateTexture('):
    check(banned not in code, f'RaidBuffs.lua uses {banned}')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: Buffok and Raid buff lefedettség from the Jön / Talán signups without a roster (Nem jön left out), from the '
      'roster\'s teams with one (the reserve left out, a member without a signup by the guild roster\'s class); missing '
      'buffs Hiányzik, talent buffs Valószínű, Leader of the Pack only from a DPS druid; no blessings for a Horde guild '
      'without a paladin; Hungarian')
