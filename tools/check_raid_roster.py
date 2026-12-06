"""Check the Raid Management roster (RaidRoster.lua, 0.12.0): several clients in Lua 5.1 with a stub WoW API and a
guild channel.

An officer's roster (type "roster", id = the event's, members = { [name] = "TANK:2" }) reaches the other clients; a
roster from a member is dropped. A sixth player in a team or an unknown role cannot be saved; a name outside the guild
cannot be added, a guild member without a signup can. The roster of a draft is not seen by members. The event's Roster
tab is active, titled "Roster (x/size)", and has no editing controls for members. With a roster, Áttekintés' Roster
állapot and headcount count its teams; without one the signups, as before. Being put in a team, moved, put in the
reserve and taken off each queue one "raidroster" news; the same version again, a past or draft event and
db.enabled = false queue none. The player's row in Közelgő raidek has a Beosztva badge and the signup bar says
"Beosztva: <n>. csapat · <role>" or "Tartalék". The Roster main tab shows the selected event's teams and reserve,
read only. Also: the size of a full 40-player roster on the wire. 0.12.5: a level 59 guild member (who cannot sign
up) is put on the roster by an officer and counts in their team. 0.12.9: R.SuggestMembers finds guild members by a
typed name (case, realm and accented capitals ignored, two-part names by either word, at most a limit), and both officer
Név fields (Roster and Jelentkezők) list them under the field while typing; a click, or Down / Up and Enter, fills the
name (on Jelentkezők with the member's spec icons); Escape, empty text, focus loss and a closed event close the list.
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_roster.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_roster.py')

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
         [(f'Sok{i}-Forever', 4, 'ROGUE') for i in range(1, 41)] + [('Kicsi-Forever', 4, 'WARRIOR')]
# the guild roster's level where it is not 60 (0.12.5: a level 59 member, who cannot sign up, can be put on the roster)
ROSTER_LEVEL = {'Kicsi-Forever': 59}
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
        self.g.SetRoster(to_lua(self.lua, [[n, r, c] + ([ROSTER_LEVEL[n]] if n in ROSTER_LEVEL else [])
                                           for n, r, c in ROSTER]))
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


def grid(panel):
    """A grid's teams and reserve as on screen: {team: [(name, role), ...]}, 0 = the reserve."""
    out = {}
    for t, box in panel.grid.teams.items():
        if box.__shown:
            out[t] = [(s.name.__text, s.role.__text) for s in box.slots.values() if s.member]
    out[0] = [(s.name.__text, s.role.__text) for s in panel.grid.reserve.slots.values() if s.member]
    return out


gm, tag, uj = Client('Gm', 0, 1), Client('Tag', 4, 2, 'WARRIOR'), Client('Uj', 4, 3, 'MAGE')
net = Guild(gm, tag, uj)
ev = gm.event()
eid = ev.id
net.run(2)
check(tag.ns.Raid.Get('event', eid) is not None, 'the member did not get the published event')
tag.ns.RaidSignups.Submit(eid, 'Attending', 'TANK', '')
net.run(2)

# ---------------------------------------------------------------------------------------------------------------
# AC1: an officer's roster reaches the other clients; a member's roster is dropped by the receiving clients
rec, errs = gm.save(eid, {'Tag': 'TANK:2', 'Gm': 'HEALER:1'})
check(rec is not None and rec.type == 'roster' and rec.id == eid and rec.data.event == eid,
      f'the officer could not save a roster: {errs and dict(errs.items())}')
before = len(gm.sent())
net.run(3)
recs = [p for p in gm.payloads(before - 10 if before > 10 else 0) if p.startswith('R~roster~')]
check(len(recs) >= 1, 'the roster was not sent as a REC')
for c in (tag, uj):
    check(c.roster(eid) == {'Tag': 'TANK:2', 'Gm': 'HEALER:1'} and c.ns.Raid.Get('roster', eid).v == 1,
          f'{c.name} has the roster as {c.roster(eid)}')
# a member cannot save one, and one from a member (forged and broadcast) is dropped everywhere
mine, errs = tag.save(eid, {'Tag': 'TANK:1'})
check(mine is None and tag.roster(eid) == {'Tag': 'TANK:2', 'Gm': 'HEALER:1'}, 'a member saved a roster')
forge = tag.lua.eval('''function(id, author, v, members)
    return { type = "roster", id = id, v = v, base = v - 1, ts = GetServerTime(), author = author,
             data = { event = id, members = members } }
end''')
for c in (gm, uj):
    c.dropped0 = c.ns.RaidSync.stats.dropped
tag.ns.RaidSync.Broadcast(forge(eid, 'Tag', 5, to_lua(tag.lua, {'Tag': 'TANK:1', 'Uj': 'DPS:1'})))
net.run(3)
for c in (gm, uj):
    check(c.roster(eid) == {'Tag': 'TANK:2', 'Gm': 'HEALER:1'} and c.ns.RaidSync.stats.dropped == c.dropped0 + 1,
          f'{c.name} took a roster from a member: {c.roster(eid)}')
# a malformed roster from the officer's name is dropped too (seven in a team)
bad = gm.lua.eval('''function(id) local m = {} for i = 1, 7 do m["Sok" .. i] = "DPS:3" end
    return { type = "roster", id = id, v = 7, base = 1, ts = GetServerTime(), author = "Gm", data = { event = id, members = m } }
end''')
gm.ns.RaidSync.Broadcast(bad(eid))
net.run(3)
check(uj.roster(eid) == {'Tag': 'TANK:2', 'Gm': 'HEALER:1'}, f'a roster with seven in a team was taken: {uj.roster(eid)}')

# the size of a full 40-player roster on the wire (flat members: one string per player)
ev40 = gm.event(name='Onyxia', raid='onyxia', size=40, start=START + 86400, deadline=START + 86400 - 3600,
                targets={'tank': 4, 'healer': 8, 'melee': 14, 'ranged': 14})
full = {f'Sok{i}': f'{"TANK" if i <= 4 else "HEALER" if i <= 12 else "DPS"}:{(i - 1) // 5 + 1}' for i in range(1, 41)}
r40, errs = gm.save(ev40.id, full)
check(r40 is not None, f'a full 40-player roster was not saved: {errs and dict(errs.items())}')
wire = 'R~' + gm.ns.Raid.EncodeRecord(r40)
chunks = len(list(gm.ns.RaidSync.Envelope(wire, 'abcdef01').values()))
check(len(wire) < 2000 and chunks <= 8, f'a 40-player roster is {len(wire)} bytes, {chunks} messages')
net.run(12)
check(uj.roster(ev40.id) == full, 'the 40-player roster did not arrive whole')
SIZE40 = (len(wire), chunks)

# ---------------------------------------------------------------------------------------------------------------
# AC2: a sixth player in a team and an unknown role cannot be saved; a name outside the guild cannot be added, a
# guild member without a signup can
six = {f'Sok{i}': 'DPS:1' for i in range(1, 7)}
r, errs = gm.save(eid, six)
check(r is None and errs is not None and errs.members == 'Egy csapatban legfeljebb 5 fő lehet.',
      f'six in a team: {r}, {errs and dict(errs.items())}')
r, errs = gm.save(eid, {'Tag': 'MAGE:1'})
check(r is None and errs is not None and errs.members == 'Ismeretlen szerep: MAGE.',
      f'an unknown role: {r}, {errs and dict(errs.items())}')
r, errs = gm.save(eid, {'Tag': 'TANK:5'})   # a 20-player event has 4 teams
check(r is None and errs is not None and 'csapat' in errs.members, f'team 5 of a 20-player event: {r}')
check(gm.ns.Raid.Get('roster', eid).v == 1, 'a refused roster changed the record')

# the editor: an officer on the event's Roster tab
gm.lua.execute('texts = {}')
p = gm.open_event(eid, 'roster')
check(gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (2/20)',
      f'the tab is titled {gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')
check(grid(p)[1] == [('Gm', 'Gyógy.')] and grid(p)[2] == [('Tag', 'Tank')] and grid(p)[0] == [],
      f'the officer sees the teams as {grid(p)}')
check(not gm.shown('KodoTimesRaidRosterTeam_5') and gm.shown('KodoTimesRaidRosterTeam_4')
      and gm.shown('KodoTimesRaidRosterTeam_0'), 'a 20-player event does not offer teams 1-4 and Tartalék')
gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, 'Kívülálló')
gm.click('KodoTimesRaidRosterAdd')
check(p.state.__text == 'Kívülálló nem guildtag.' and 'Kívülálló' not in dict(p.ed.members.items()),
      f'a name outside the guild: {p.state.__text!r}, members {dict(p.ed.members.items())}')
gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, 'uj')      # no signup; case does not matter
gm.click('KodoTimesRaidRosterAdd')
check(dict(p.ed.members.items()).get('Uj') == 'DPS:0' and p.ed.sel == 'Uj',
      f'a guild member without a signup was not added to the reserve: {dict(p.ed.members.items())}')
gm.click('KodoTimesRaidRosterRole_HEALER')
gm.click('KodoTimesRaidRosterTeam_1')
check(dict(p.ed.members.items()).get('Uj') == 'HEALER:1', f'Uj was not put in team 1: {dict(p.ed.members.items())}')
# a two-part name by its first part, kept whole
gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, 'Higgsbozon')
gm.click('KodoTimesRaidRosterAdd')
check(dict(p.ed.members.items()).get('Higgsbozon Lightchaser') == 'DPS:0',
      f'a two-part name by its first part: {dict(p.ed.members.items())}')
gm.click('KodoTimesRaidRosterTeam_1')
for i in (1, 2):
    gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, f'Sok{i}')
    gm.click('KodoTimesRaidRosterAdd')
    gm.click('KodoTimesRaidRosterTeam_1')
check(len(grid(p)[1]) == 5, f'team 1 is {grid(p)[1]}')
gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, 'Sok3')
gm.click('KodoTimesRaidRosterAdd')
gm.click('KodoTimesRaidRosterTeam_1')
check(dict(p.ed.members.items()).get('Sok3') == 'DPS:0' and p.state.__text == 'Egy csapatban legfeljebb 5 fő lehet.',
      f'a sixth in team 1 through the window: {dict(p.ed.members.items()).get("Sok3")}, {p.state.__text!r}')
check(gm.ns.Raid.Get('roster', eid).v == 1 and p.state.__text != '', 'editing saved before Mentés')
gm.click('KodoTimesRaidRosterSave')
check(gm.ns.Raid.Get('roster', eid).v == 2 and p.state.__text == 'Mentve, a guild megkapja.',
      f'Mentés: v{gm.ns.Raid.Get("roster", eid).v}, {p.state.__text!r}')
net.run(5)
check(uj.roster(eid) == gm.roster(eid) and uj.roster(eid).get('Sok3') == 'DPS:0'
      and uj.roster(eid).get('Higgsbozon Lightchaser') == 'DPS:1',
      f'the saved roster arrived as {uj.roster(eid)}')
check(gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (6/20)',
      f'after saving the tab is titled {gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')
# the signups not on the roster are offered on the left: Tag is on it, so nobody here
check(not gm.g.KodoTimesRaidRosterCand1.__shown, 'a placed signup is still offered on the left')
gm.ns.RaidSignups.Submit(eid, 'Tentative', 'DPS', '')   # the officer's own signup: already on the roster too
net.run(2)
sok4 = Client('Sok4', 4, 9, 'HUNTER')
net.clients.append(sok4)
sok4.ns.RaidSync.Resync()
net.run(15)
sok4.ns.RaidSignups.Submit(eid, 'Attending', 'DPS', 'jövök')
net.run(3)
gm.ns.RaidUI.Refresh()
check(gm.g.KodoTimesRaidRosterCand1.__shown and gm.g.KodoTimesRaidRosterCand1.player == 'Sok4'
      and not gm.g.KodoTimesRaidRosterCand2.__shown, 'the unplaced signup Sok4 is not offered (alone) on the left')
gm.click('KodoTimesRaidRosterCand1')
gm.click('KodoTimesRaidRosterTeam_3')
check(dict(p.ed.members.items()).get('Sok4') == 'DPS:3', 'a signup picked on the left was not put in team 3')
gm.click('KodoTimesRaidRosterRevert')
check(dict(p.ed.members.items()).get('Sok4') is None and not p.ed.dirty, 'Elvetés did not go back to the record')

# ---------------------------------------------------------------------------------------------------------------
# AC3: the roster of a draft is not seen by members (an officer sees it)
draft = gm.event(name='Titkos', status='Draft', start=START + 2 * 86400, deadline=START + 2 * 86400 - 3600)
gm.save(draft.id, {'Tag': 'TANK:1', 'Uj': 'DPS:1'})
net.run(4)
check(tag.ns.Raid.Records()[f'roster:{draft.id}'] is not None, 'the draft roster did not reach the member at all')
check(tag.roster(draft.id) is None and uj.roster(draft.id) is None and gm.roster(draft.id) is not None,
      'a member sees the roster of a draft (or the officer does not)')
check(all(r.id != draft.id for r in tag.ns.Raid.List('roster').values()), 'Raid.List lists a draft roster to a member')
# a roster whose event is not here yet: hidden for members until the event arrives
late = Client('Sok5', 4, 10, 'ROGUE')
orphan = gm.lua.eval('function(id) return NS.Raid.Get("roster", id) end')(eid)
late.ns.Raid.Merge(late.lua.eval('function(s) return NS.Raid.DecodeRecord(s) end')(gm.ns.Raid.EncodeRecord(orphan)))
check(late.roster(eid) is None, 'a roster without its event is shown to a member')
late.ns.Raid.Merge(late.lua.eval('function(s) return NS.Raid.DecodeRecord(s) end')(
    gm.ns.Raid.EncodeRecord(gm.ns.Raid.Get('event', eid))))
check(late.roster(eid) is not None, 'once its event is here the roster is still hidden')

# ---------------------------------------------------------------------------------------------------------------
# AC4: the event's Roster tab: active, "Roster (x/size)", no editing for members
tag.lua.execute('texts = {}')
tp = tag.open_event(eid, 'roster')
tb = tag.g.KodoTimesRaidEventTab_roster
check(tb.__enabled is not False and not tb.soon and tb.label.__text == 'Roster (6/20)' and tp.__shown,
      f'the member\'s Roster tab: {tb.label.__text!r}, shown {tp.__shown}')
for name in ('KodoTimesRaidRosterSave', 'KodoTimesRaidRosterAdd', 'KodoTimesRaidRosterName', 'KodoTimesRaidRosterRemove',
             'KodoTimesRaidRosterTeam_1', 'KodoTimesRaidRosterRole_TANK', 'KodoTimesRaidRosterCand1'):
    check(not tag.shown(name), f'a member sees {name}')
check(tp.state.__text == 'A rostert az officerek állítják össze.', f'the member\'s tab says {tp.state.__text!r}')
check(grid(tp)[2] == [('Tag', 'Tank')] and len(grid(tp)[1]) == 5 and grid(tp)[0] == [('Sok3', 'DPS')],
      f'the member sees {grid(tp)}')
before = tag.digest()
tag.g.Click(tp.grid.teams[1].slots[1])
check(tag.digest() == before and tp.ed.sel is None, 'a member clicking a slot changed something')
on_screen = [t for t in tag.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t.replace('Kodo Times', '').replace('Guild Raid Manager', ''))})
check(not english, f'English words on the Roster tab: {english}')

# ---------------------------------------------------------------------------------------------------------------
# AC5: with a roster, Roster állapot and the headcount count its teams; without one the signups, as before
ov = tag.open_event(eid)
cells = {k: ov.roster.cells[k].count.__text for k in ('tank', 'healer', 'dps')}
# the roster: Gm HEALER:1, Uj HEALER:1, Higgsbozon DPS:1, Sok1 DPS:1, Sok2 DPS:1, Tag TANK:2; Sok3 in the reserve
check(cells == {'tank': '1 / 2', 'healer': '2 / 4', 'dps': '3 / 14'} and ov.roster.total.__text == '6 / 20',
      f'with a roster Roster állapot is {cells}, {ov.roster.total.__text}')
ov = tag.open_event(ev40.id)
cells = {k: ov.roster.cells[k].count.__text for k in ('tank', 'healer', 'dps')}
check(cells == {'tank': '4 / 4', 'healer': '8 / 8', 'dps': '28 / 28'} and ov.roster.total.__text == '40 / 40',
      f'the full roster counts {cells}, {ov.roster.total.__text}')
nor = gm.event(name='Roster nélkül', start=START + 3 * 86400, deadline=START + 3 * 86400 - 3600)
net.run(2)
tag.ns.RaidSignups.Submit(nor.id, 'Attending', 'TANK', '')
uj.ns.RaidSignups.Submit(nor.id, 'Tentative', 'HEALER', '')
net.run(3)
ov = tag.open_event(nor.id)
cells = {k: ov.roster.cells[k].count.__text for k in ('tank', 'healer', 'dps')}
check(cells == {'tank': '1 / 2', 'healer': '1 / 4', 'dps': '0 / 14'} and ov.roster.total.__text == '2 / 20',
      f'without a roster Roster állapot is {cells}, {ov.roster.total.__text} (the signups)')
check(tag.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (0/20)', 'an event without a roster is not Roster (0/20)')

# ---------------------------------------------------------------------------------------------------------------
# AC6: the roster news. Put in a team, moved, put in the reserve, taken off: one "raidroster" each.
news = gm.event(name='Hírek', start=START + 4 * 86400, deadline=START + 4 * 86400 - 3600)
net.run(2)


def toasts_since(c, n):
    return c.toasts()[n:]


n0 = len(tag.toasts())
steps = [({'Tag': 'TANK:2'}, 'raidroster', '2. csapat'), ({'Tag': 'TANK:3'}, 'raidrostermove', '3. csapat'),
         ({'Tag': 'TANK:0'}, 'raidrosterbench', 'tartalék'), ({'Uj': 'DPS:1'}, 'raidrosterout', '')]
for members, lines, team in steps:
    k = len(tag.toasts())
    printed = len(list(tag.g.printed.values()))
    gm.save(news.id, members)
    net.run(3)
    got = toasts_since(tag, k)
    check(len(got) == 1 and got[0]['kind'] == 'raidroster' and got[0]['lines'] == lines and got[0]['team'] == team
          and got[0]['event'] == 'Hírek', f'{members}: the member got {got}, expected one {lines} ({team!r})')
    chat = list(tag.g.printed.values())[printed:]
    check(len(chat) == 1 and '[Kodo Times]' in chat[0], f'{members}: the news chat line is {chat}')
check(tag.g.KodoTimesToast.title.__text == 'RAIDBEOSZTÁS', f'the banner says {tag.g.KodoTimesToast.title.__text!r}')
check(any(t['icon'] == tag.ns.RaidCatalog.Get('hyjal').icon for t in toasts_since(tag, n0)),
      'the news does not show the raid\'s icon')
# the same version again: replayed on the wire (a new envelope), or handed over again: nothing
k = len(tag.toasts())
gm.save(news.id, {'Tag': 'HEALER:4'})
net.run(3)
check(len(tag.toasts()) == k + 1, 'putting the member back in a team brought no news')
k = len(tag.toasts())
payload = 'R~' + gm.ns.Raid.EncodeRecord(gm.ns.Raid.Get('roster', news.id))
for msgid in ('rep0001', 'rep0002'):
    for m in tag.ns.RaidSync.Envelope(payload, msgid).values():
        tag.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', m, 'GUILD', 'Gm-Forever')
check(tag.R.Notify(tag.ns.Raid.Get('roster', news.id)) is None, 'the same version handed over again made news')
check(len(tag.toasts()) == k, 'the same roster version again brought news')
# only the role changed: same place, no news
gm.save(news.id, {'Tag': 'DPS:4'})
net.run(3)
check(len(tag.toasts()) == k, 'a role change in the same team brought news')
# the officer's own save brings no news to the officer
check(not [t for t in gm.toasts() if t['event'] == 'Hírek'], 'the officer got news of their own roster')
# a past event: no news
past = gm.event(name='Múltkori', start=BASE - 2 * 86400, deadline=BASE - 2 * 86400 - 3600)
net.run(2)
k = len(tag.toasts())
gm.save(past.id, {'Tag': 'TANK:1'})
net.run(3)
check(len(tag.toasts()) == k and tag.roster(past.id) == {'Tag': 'TANK:1'}, 'a past event\'s roster brought news')
# a draft: no news, not for an officer either (Tiszt becomes one); its publishing then brings it
tiszt = Client('Tiszt', 1, 11, 'PRIEST')
net.clients.append(tiszt)
tiszt.ns.RaidSync.Resync()
net.run(15)
gm.ns.RaidAdmin.SetOfficerRanks(to_lua(gm.lua, [1]))
net.run(3)
check(tiszt.ns.Raid.CanOfficer(), 'rank 1 did not become an officer')
dr = gm.event(name='Vázlat', status='Draft', start=START + 5 * 86400, deadline=START + 5 * 86400 - 3600)
gm.save(dr.id, {'Tiszt': 'HEALER:1', 'Tag': 'TANK:1'})
net.run(3)
kt, kg = len(tiszt.toasts()), len(tag.toasts())
check(tiszt.roster(dr.id) is not None and kt == len([t for t in tiszt.toasts()]) and
      not [t for t in tiszt.toasts() if t['event'] == 'Vázlat'] and not [t for t in tag.toasts() if t['event'] == 'Vázlat'],
      'a draft\'s roster brought news')
pub = dict(gm.ns.Raid.Get('event', dr.id).data.items())
pub['targets'] = dict(pub['targets'].items())
pub['status'] = 'SignupsOpen'
gm.event(rid=dr.id, base=gm.ns.Raid.Get('event', dr.id).v, **pub)
net.run(3)
check([t['lines'] for t in tiszt.toasts()[kt:]] == ['raidroster'] and [t['lines'] for t in tag.toasts()[kg:]] == ['raidroster'],
      f'publishing the draft brought {tiszt.toasts()[kt:]} / {tag.toasts()[kg:]}')
# db.enabled = false: no news (and none later for that version)
tag.g.KodoTimesDB.enabled = False
k = len(tag.toasts())
gm.save(news.id, {'Tag': 'TANK:1'})
net.run(3)
check(len(tag.toasts()) == k, 'with db.enabled = false the news came')
tag.g.KodoTimesDB.enabled = True
tag.ns.RaidUI.Refresh()
check(len(tag.toasts()) == k, 'switching back on brought the missed news')
# the Raid-beosztás switch (showRaid) hides it too
tag.g.KodoTimesDB.showRaid = False
gm.save(news.id, {'Tag': 'TANK:2'})
net.run(3)
check(len(tag.toasts()) == k, 'with showRaid = false the news came')
tag.g.KodoTimesDB.showRaid = True
check(tag.g.KodoTimesChar.raidRoster[news.id].v == gm.ns.Raid.Get('roster', news.id).v,
      'KodoTimesChar does not remember the last roster version looked at')

# ---------------------------------------------------------------------------------------------------------------
# AC7: the Beosztva badge in Közelgő raidek and the line on the signup bar
tag.open_event(eid)
bar = tag.window().eventPanels.overview.bar
check(bar.placed.__text == 'Beosztva: 2. csapat · Tank', f'the bar says {bar.placed.__text!r}')
row = tag.row(eid)
check(row.badge.__shown and row.badge.text.__text == 'Beosztva' and row.badgeText == 'Beosztva',
      'no Beosztva badge on the placed event\'s row')
check(not tag.row(nor.id).badge.__shown, 'a Beosztva badge on an event without the player on its roster')
gm.save(eid, dict(gm.roster(eid), Tag='TANK:0'))
net.run(4)
tag.ns.RaidUI.Refresh()
check(bar.placed.__text == 'Tartalék' and tag.row(eid).badge.text.__text == 'Tartalék',
      f'in the reserve the bar says {bar.placed.__text!r}, the badge {tag.row(eid).badge.text.__text!r}')
check(tag.g.KodoTimesRaidSignup_attend.__enabled is not False, 'the signup bar stopped working')
uj.open_event(eid)
check(uj.window().eventPanels.overview.bar.placed.__text == 'Beosztva: 1. csapat · Gyógyító',
      f'Uj\'s bar says {uj.window().eventPanels.overview.bar.placed.__text!r}')
tag.open_event(nor.id)
check(bar.placed.__text == '', f'an event without the player says {bar.placed.__text!r}')

# ---------------------------------------------------------------------------------------------------------------
# AC8: the Roster main tab shows the selected event's teams and reserve, read only
tag.open_event(eid)
tag.click('KodoTimesRaidMainTab_roster')
mp = tag.window().mainPanels.roster
check(mp.__shown and tag.g.KodoTimesRaidMainTab_roster.__enabled is not False and not tag.g.KodoTimesRaidMainTab_roster.soon,
      'the Roster main tab is not active')
g_ = grid(mp)
check(g_[0] == [('Tag', 'Tank'), ('Sok3', 'DPS')] or g_[0] == [('Sok3', 'DPS'), ('Tag', 'Tank')],
      f'the main tab\'s reserve is {g_[0]}')
check(len(g_[1]) == 5 and g_[2] == [] and set(g_) == {0, 1, 2, 3, 4}, f'the main tab\'s teams are {g_}')
check(mp.head.name.__text.startswith('Hyjal este') and 'Beosztva: 5 / 20' in mp.head.count.__text,
      f'the main tab heads {mp.head.name.__text!r} / {mp.head.count.__text!r}')
before = tag.digest()
for s in mp.grid.teams[1].slots.values():
    tag.g.Click(s)
check(tag.digest() == before, 'clicking the main tab\'s grid changed something')
# the officer's main tab is read only as well
gm.open_event(ev40.id)
gm.click('KodoTimesRaidMainTab_roster')
gmp = gm.window().mainPanels.roster
check(all(len(v) == 5 for t, v in grid(gmp).items() if t) and len(grid(gmp)) == 9, f'the 40-player grid is {grid(gmp)}')
for name in ('KodoTimesRaidRosterSave', 'KodoTimesRaidRosterAdd', 'KodoTimesRaidRosterTeam_1'):
    check(not gm.shown(name), f'the Roster main tab shows {name}')
# a long reserve (14 benched of 24): every reserve player is drawn, on screen, and the officer can select each one
evb = gm.event(name='Pad', raid='onyxia', size=40, start=START + 2 * 86400, deadline=START + 2 * 86400 - 3600)
bench = {f'Sok{i}': f'DPS:{(i - 1) // 5 + 1}' for i in range(1, 11)}
bench.update({f'Sok{i}': 'DPS:0' for i in range(11, 25)})
rb, errs = gm.save(evb.id, bench)
check(rb is not None, f'a roster with 14 in the reserve was not saved: {errs and dict(errs.items())}')
net.run(10)
want = sorted(f'Sok{i}' for i in range(11, 25))
pb = gm.open_event(evb.id, 'roster')
check(sorted(n for n, _ in grid(pb)[0]) == want, f'the editor draws the reserve as {grid(pb)[0]}')
for i in range(1, 15):
    slot = f'KodoTimesRaidRosterSlot0_{i}'
    check(gm.shown(slot), f'reserve slot {i} of 14 is not shown in the editor')
    gm.click(slot)
    check(pb.ed.sel == gm.g[slot].member and pb.ed.sel in want, f'reserve slot {i} selects {pb.ed.sel!r}')
check(not gm.shown('KodoTimesRaidRosterSlot0_16'), 'an empty reserve row past the last player is shown')
# the teams and the reserve hang on the scroll child, so scrolling the grid moves them (anchored to the grid they stay put)
on_content = gm.lua.eval("""function(f, content)
    if #f.__points == 0 then return false end
    for _, p in ipairs(f.__points) do if p[2] ~= content then return false end end
    return true
end""")
for what, f in [(f'team {t}', pb.grid.teams[t]) for t in range(1, 9)] + [('the reserve', pb.grid.reserve)]:
    if f.__shown:
        check(on_content(f, pb.grid.content), f'{what} of the grid is not anchored to its scroll child')
check(pb.grid.reserve.count.__text == '14',
      f'the reserve count says {pb.grid.reserve.count.__text!r}')
tag.open_event(evb.id)
tag.click('KodoTimesRaidMainTab_roster')
check(sorted(n for n, _ in grid(mp)[0]) == want and all(tag.shown(f'KodoTimesRaidRosterView0_{i}') for i in range(1, 15)),
      f'the main tab draws the reserve as {grid(mp)[0]}')
# nothing selected: the next published upcoming event (not a draft)
fresh = Client('Uj', 4, 12, 'MAGE')
net.clients.append(fresh)
fresh.ns.RaidSync.Resync()
net.run(20)
fresh.window()
fresh.click('KodoTimesRaidMainTab_roster')
fp = fresh.window().mainPanels.roster
check(fp.head.name.__text.startswith('Hyjal este') and len(grid(fp)[1]) == 5,
      f'with nothing selected the main tab shows {fp.head.name.__text!r}')

# ---------------------------------------------------------------------------------------------------------------
# 0.12.5 (#39): a level 59 guild member cannot sign up, but an officer still puts them on the roster, and there they
# count in their team like anyone else
kev = gm.event(name='Kicsi este', start=START + 5 * 86400, deadline=START + 5 * 86400 - 3600)
net.run(3)
check(gm.ns.RaidSignups.LevelReason(gm.R.ClassOf(kev.id, 'Kicsi')[1]) == 'Csak 60-as karakter jelentkezhet.',
      f'Kicsi is not below 60 in the guild roster: {gm.R.ClassOf(kev.id, "Kicsi")}')
check(gm.R.ResolveMember('kicsi') == 'Kicsi', f'a level 59 guild member resolves as {gm.R.ResolveMember("kicsi")!r}')
kp = gm.open_event(kev.id, 'roster')
gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, 'kicsi')
gm.click('KodoTimesRaidRosterAdd')
gm.click('KodoTimesRaidRosterRole_TANK')
gm.click('KodoTimesRaidRosterTeam_1')
gm.click('KodoTimesRaidRosterSave')
net.run(5)
check(gm.ns.Raid.Get('roster', kev.id) is not None and kp.state.__text == 'Mentve, a guild megkapja.',
      f'the roster with a level 59 member was not saved: {kp.state.__text!r}')
for c in (gm, tag):
    rev = c.ns.Raid.Get('event', kev.id)
    summary = c.R.Summary(rev)
    check(c.roster(kev.id) == {'Kicsi': 'TANK:1'} and summary is not None and summary.tank.have == 1
          and summary.have == 1 and summary.reserve == 0,
          f'{c.name}: the level 59 member on the roster: {c.roster(kev.id)}, counted {summary and summary.have}')
ov = tag.open_event(kev.id)
check(ov.roster.cells.tank.count.__text == '1 / 2' and ov.roster.total.__text == '1 / 20',
      f'Roster állapot with a level 59 member in team 1: {ov.roster.cells.tank.count.__text}, {ov.roster.total.__text}')
check(tag.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (1/20)',
      f'the tab is titled {tag.g.KodoTimesRaidEventTab_roster.label.__text!r}')

# ---------------------------------------------------------------------------------------------------------------
# 0.12.9 (#47): R.SuggestMembers lists the guild members matching a typed name, and both officer Név fields (Roster's
# and Jelentkezők') show them under the field while typing: a click, or Down / Up and Enter, fills the field; on
# Jelentkezők the pick also gives the spec icons (add:Resolve). Escape, empty text, losing the focus and a closed event
# close it. The accented names are on the GM's client only (the checks above do not see them).
gm.lua.execute('RAID_CLASS_COLORS = { ROGUE = { r = 1, g = 0.96, b = 0.41 }, DRUID = { r = 1, g = 0.49, b = 0.04 }, '
               'PALADIN = { r = 0.96, g = 0.55, b = 0.73 }, MAGE = { r = 0.25, g = 0.78, b = 0.92 } }')
gm.g.SetRoster(to_lua(gm.lua, [[n, r, c] + ([ROSTER_LEVEL[n]] if n in ROSTER_LEVEL else []) for n, r, c in ROSTER]
                      + [['Ádám-Forever', 4, 'PALADIN', 58], ['Őrs-Forever', 4, 'MAGE'], ['Lilla-Forever', 4, 'MAGE'],
                         ['Ödön-Forever', 4, 'ROGUE']]))
gm.R.ForgetGuild()


def suggest(text, limit=None):
    return [(e.name, e['class'], e.level) for e in gm.R.SuggestMembers(text, limit).values()]


sok = [f'Sok{i}' for i in (1, 10, 11, 12, 13, 14, 15, 16)]
check([n for n, _, _ in suggest('sok1')] == sok, f'"sok1" suggests {suggest("sok1")}')
check(suggest('SOK1')[0] == ('Sok1', 'ROGUE', 60) and suggest('  Sok1  ') == suggest('sok1'),
      f'case and spaces: {suggest("SOK1")[:1]}, {suggest("  Sok1  ")[:1]}')
check(len(suggest('sok', 3)) == 3 and len(suggest('sok')) == 8, f'limits: {len(suggest("sok", 3))}, {len(suggest("sok"))}')
check(suggest('') == [] and suggest('   ') == [] and suggest('zzz') == [],
      f'empty or unknown text: {suggest("")}, {suggest("   ")}, {suggest("zzz")}')
check(suggest('uj-Forever') == [('Uj', 'MAGE', 60)], f'a realm typed is ignored: {suggest("uj-Forever")}')
check(suggest('ád') == [('Ádám', 'PALADIN', 58)] and suggest('ÁD') == suggest('ád') and suggest('Á') == suggest('ád'),
      f'accented names: {suggest("ád")}, {suggest("ÁD")}, {suggest("Á")}')
check(suggest('őr') == [('Őrs', 'MAGE', 60)] and suggest('Ő') == suggest('őr') and suggest('ö') == [('Ödön', 'ROGUE', 60)],
      f'Hungarian accents: {suggest("őr")}, {suggest("Ő")}, {suggest("ö")}')
check(suggest('higgs') == [('Higgsbozon Lightchaser', 'DRUID', 60)],
      f'a two-part name by its first part: {suggest("higgs")}')
check([n for n, _, _ in suggest('li')] == ['Lilla', 'Higgsbozon Lightchaser'],
      f'names starting with the text first, then two-part names by their second word: {suggest("li")}')

# typing: the text, then OnTextChanged with userInput (a SetText runs it without)
gm.lua.execute('''
function Type(edit, text) edit.__text = text; Run(edit, "OnTextChanged", true) end
function Rows(box)
    local out = {}
    for _, r in ipairs(box.rows) do
        if r.__shown then out[#out + 1] = { r.name.__text, r.level.__text, r.name.__textColor[1], r.hl.__shown } end
    end
    return out
end
''')


same = gm.lua.eval('function(a, b) return a == b end')   # the same Lua table (lupa wraps each access anew)


def rows(box):
    return [tuple(r.values()) for r in gm.g.Rows(box).values()]


sev = gm.event(name='Javaslat este', start=START + 6 * 86400, deadline=START + 6 * 86400 - 3600)
net.run(3)
sp = gm.open_event(sev.id, 'roster')
name = gm.g.KodoTimesRaidRosterName
box = gm.g.KodoTimesRaidRosterNameSuggest
check(box is not None and same(name.suggest, box) and not box.__shown,
      'the Roster tab\'s Név field has no closed suggestion list')
name.SetText(name, 'sok')
check(not box.__shown, 'a SetText (not typed) opened the suggestions')
gm.g.Type(name, 'sok1')
check(box.__shown and rows(box) == [('Sok1', '60', 1, False), ('Sok10', '60', 1, False), ('Sok11', '60', 1, False),
                                    ('Sok12', '60', 1, False)],
      f'typing "sok1" on the Roster tab lists {rows(box)} (shown {box.__shown})')
gm.g.Type(name, 'sok2')
check([r[0] for r in rows(box)] == ['Sok2', 'Sok20', 'Sok21', 'Sok22'], f'the next keystroke ("sok2") lists {rows(box)}')
for key in ('DOWN', 'DOWN', 'UP', 'DOWN'):
    gm.g.Run(name, 'OnArrowPressed', key)
check(box.sel == 2 and [r[3] for r in rows(box)] == [False, True, False, False], f'Down, Down, Up, Down: row {box.sel}')
gm.g.Run(name, 'OnEnterPressed')
check(name.__text == 'Sok20' and not box.__shown and 'Sok20' not in dict(sp.ed.members.items()),
      f'Enter on a highlighted row: {name.__text!r}, list shown {box.__shown}, members {dict(sp.ed.members.items())}')
gm.click('KodoTimesRaidRosterAdd')
check(dict(sp.ed.members.items()).get('Sok20') == 'DPS:0', f'Felvétel after a pick: {dict(sp.ed.members.items())}')
gm.g.Type(name, 'Sok3')
gm.g.Run(name, 'OnEnterPressed')
check(dict(sp.ed.members.items()).get('Sok3') == 'DPS:0' and not box.__shown and name.__text == '',
      f'Enter with no highlight adds as before: {dict(sp.ed.members.items())}, list shown {box.__shown}')
gm.g.Type(name, 'higgs')
gm.g.Click(gm.g.KodoTimesRaidRosterNameSuggest1)
check(name.__text == 'Higgsbozon Lightchaser' and not box.__shown, f'a click on a row: {name.__text!r}')
gm.g.Type(name, 'sok')
gm.g.Run(name, 'OnEscapePressed')
check(not box.__shown and name.__text == 'sok', f'Escape: list shown {box.__shown}, text {name.__text!r}')
gm.g.Type(name, 'sok')
gm.g.Type(name, '')
check(not box.__shown, 'clearing the field left the list open')
gm.g.Type(name, 'xyz')
check(not box.__shown, 'a name nobody has opened the list')
gm.g.Type(name, 'sok')
gm.g.Run(name, 'OnEditFocusLost')
gm.g.Advance(0.5)
check(not box.__shown, 'the list stayed open after the field lost the focus')
gm.g.Type(name, 'lil')
gm.g.Run(gm.g.KodoTimesRaidRosterNameSuggest1, 'OnEnter')   # the mouse on a row: its click still lands
gm.g.Run(name, 'OnEditFocusLost')
gm.g.Advance(0.5)
check(box.__shown, 'the list closed under the mouse before its click')
gm.g.Click(gm.g.KodoTimesRaidRosterNameSuggest1)
check(name.__text == 'Lilla' and not box.__shown, f'a click after the focus was lost: {name.__text!r}')

# Jelentkezők: the pick also gives the member's spec icons (add:Resolve)
pa = gm.open_event(sev.id, 'signups')
add = pa.add
aname = gm.g.KodoTimesRaidSignupAddName
abox = gm.g.KodoTimesRaidSignupAddNameSuggest
check(abox is not None and same(aname.suggest, abox) and not abox.__shown,
      'the Jelentkezők Név field has no suggestion list')
gm.g.Type(aname, 'hig')
check(abox.__shown and rows(abox) == [('Higgsbozon Lightchaser', '60', 1, False)] and add.player is None
      and not gm.g.KodoTimesRaidSignupAddSpec1.__shown,
      f'typing "hig" on Jelentkezők lists {rows(abox)}, resolved {add.player!r}')
gm.g.Run(aname, 'OnArrowPressed', 'DOWN')
gm.g.Run(aname, 'OnEnterPressed')
druid = [e.id for e in gm.ns.RaidSignups.SpecsOf('DRUID').values()]
check(aname.__text == 'Higgsbozon Lightchaser' and not abox.__shown and add.player == 'Higgsbozon Lightchaser'
      and add['class'] == 'DRUID' and [add.specs[i].specId for i in (1, 2, 3)] == druid
      and all(add.specs[i].__shown for i in (1, 2, 3)) and len(gm.ns.RaidSignups.ForEvent(sev.id)) == 0,
      f'Down and Enter on Jelentkezők: {aname.__text!r}, {add.player!r}, {add["class"]!r}, specs '
      f'{[add.specs[i].specId for i in (1, 2, 3)]}')
gm.g.Type(aname, 'őr')
gm.g.Click(gm.g.KodoTimesRaidSignupAddNameSuggest1)
mage = [e.id for e in gm.ns.RaidSignups.SpecsOf('MAGE').values()]
check(aname.__text == 'Őrs' and not abox.__shown and add['class'] == 'MAGE'
      and [add.specs[i].specId for i in (1, 2, 3)] == mage, f'a click on Jelentkezők: {aname.__text!r}, {add["class"]!r}')
gm.g.Type(aname, 'sok')
gm.g.Run(aname, 'OnEscapePressed')
check(not abox.__shown, 'Escape left the Jelentkezők list open')
gm.g.Type(aname, 'Sok5')
gm.g.Run(aname, 'OnEnterPressed')
check(add.msg.__text == 'Mentve: Sok5 · Jön · DPS' and not abox.__shown,
      f'Enter with no highlight on Jelentkezők submits as before: {add.msg.__text!r}')
gm.g.Type(aname, 'sok')
check(abox.__shown, 'typing "sok" on Jelentkezők listed nobody')
check(gm.ns.RaidAdmin.SetStatus(sev.id, 'SignupsClosed') is not None, 'Lezárás failed')
gm.ns.RaidUI.Refresh()
check(not abox.__shown, 'the suggestions stayed open on a closed event')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print(f'PASS: an officer\'s roster reaches the guild, a member\'s (or a malformed one) is dropped; 40 players are '
      f'{SIZE40[0]} bytes in {SIZE40[1]} messages; 6 in a team, an unknown role and a missing team refused; a name '
      'outside the guild cannot be added, a member without a signup can (two-part names by their first part); a draft\'s '
      'roster hidden from members; the Roster tab titled Roster (x/size), read only for members; Roster állapot from '
      'the teams, from the signups without a roster; one raidroster news for put in / moved / reserve / taken off, '
      'none for the same version, a role change, a past or draft event, db.enabled = false or showRaid = false; '
      'Beosztva badge and bar line (Tartalék); the Roster main tab read only, the selected or next published event; '
      '0.12.5: a level 59 guild member put on the roster counts in their team; 0.12.9: guild members suggested by '
      'a typed name (case, realm and accents ignored, two-part names by either word, a limit), under both officer '
      'Név fields while typing; a click or Down / Up and Enter fills the name (and the spec icons on Jelentkezők), '
      'Enter without a highlight adds as before, Escape, empty text, focus loss and a closed event close the list')
