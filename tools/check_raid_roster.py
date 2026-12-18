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
0.12.11: an event of 2 raids (10 or 20 players, raids = 2): A1, A2, B1, B2 (20: A1-A4, B1-B4) and Tartalék, teams 3
and 4 of a 10-player event save, a sixth in a team or a team past them do not; the grid has an A raid and a B raid
heading with their teams in rows of their own, the boxes numbered within the raid; the tab is "Roster (x/20)"; the
member's bar line and news name "B raid · 1. csapat", A1 -> B1 is a raidrostermove; a 10-player event of 1 raid
(raids missing or 1) still refuses team 3 and draws teams 1 and 2 as before.
0.15.1: a rostered player who presses Visszavonom or Nem jövök (or whom an officer sets to Nem jön on Jelentkezők)
after the roster's save is off it on the officer's and another member's client without a new save: not in their team,
not counted in Roster állapot, the tab's title, the main tab's count or the buffs, no Beosztva badge, bar line or news
on their own client (the officer's "+1" as before, no chat line), listed under Lejelentkezett (name, former place,
status) on the Roster tab and the main tab, for officer and member. Signed up again (Jön / Talán) they are an unplaced
candidate; placed again and saved they count, with a raidroster news; that save leaves the others out of the record
(and a save while someone declines does not put them back). Someone put on without a signup is unaffected; an older
client's Withdrawn (no leftAt) newer than the roster's save counts as leaving.
0.16.0: R.MemberOnline says whether a guild member is online (the guild roster's 9th value), we are, an unknown name is
nil.
0.16.5: Jelentkezők (N) counts the guild members put on the saved roster without a signup (R.WithoutSignup, through
RaidSignups' S.RosterOnly), in a team or Tartalék, each player once (a signup and a roster key in another case are one
player); a Withdrawn signup is not counted, nor one who withdrew after the roster's save, nor one taken off the roster.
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
# the guild roster with level, online (0.16.0: offline[name] says not) and class (GetGuildRosterInfo's 4th, 9th and 11th
# value), each client its own class, and a log of the news this client queued (ns.Toast is wrapped: the roster news
# goes through it)
EXTRA = r'''
offline = {}
function GetGuildRosterInfo(i)
    local m = roster[i]
    if m then return m[1], "Rang", m[2], m[4] or 60, "Class", "Zone", "", "", not offline[m[1]], 0, m[3] end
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
        if self.row(event_id) is None:
            # 0.14.1: day headings take room in the sidebar list, so a later raid may not fit it; a taller window lists it
            f.SetSize(f, 1600, 1100)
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

# ---------------------------------------------------------------------------------------------------------------
# 0.12.11 (#51): an event of 2 raids (a 10- or 20-player event with raids = 2). One signup; the Roster splits the
# players into an A raid (teams 1..k) and a B raid (k+1..2k), k = size / 5, sharing the Tartalék. An event of 1 raid
# (or without raids) is as before.
R = gm.R
check((R.Teams(10, 2), R.Teams(20, 2), R.Teams(10), R.Teams(10, 1), R.Teams(20), R.Teams(40, 2)) == (4, 8, 2, 2, 4, 8),
      f'R.Teams: {(R.Teams(10, 2), R.Teams(20, 2), R.Teams(10), R.Teams(10, 1), R.Teams(20), R.Teams(40, 2))}')
check(R.TeamPlace(3, 10, 2) == ('B', 1) and R.TeamPlace(2, 10, 2) == ('A', 2) and R.TeamPlace(5, 20, 2) == ('B', 1)
      and R.TeamPlace(3, 10, None) == (None, 3) and R.TeamPlace(0, 10, 2) == (None, 0),
      f'R.TeamPlace: {R.TeamPlace(3, 10, 2)}, {R.TeamPlace(5, 20, 2)}, {R.TeamPlace(3, 10, None)}')
check(R.TeamLabel(3, 10, 2) == 'B raid · 1. csapat' and R.TeamLabel(1, 20, 2) == 'A raid · 1. csapat'
      and R.TeamLabel(3, 20, None) == '3. csapat' and R.TeamLabel(3, 20, 1) == '3. csapat',
      f'R.TeamLabel: {R.TeamLabel(3, 10, 2)!r}, {R.TeamLabel(3, 20, None)!r}')
TEN = {'raid': 'barrow', 'size': 10, 'targets': {'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3}}
# (early starts: the sidebar lists 9 events, by start)
ab = gm.event(name='Két Barrow', raids=2, start=START + 2 * 3600, deadline=START - 3600, **TEN)
check(ab is not None and ab.data.raids == 2, 'an event of 2 raids was not saved')
net.run(3)
check(tag.ns.Raid.Get('event', ab.id) is not None and tag.ns.Raid.Get('event', ab.id).data.raids == 2,
      'the member did not get the event of 2 raids')

# the rules: teams 3 and 4 save, a sixth in a team and team 5 do not
r, errs = gm.save(ab.id, {f'Sok{i}': 'DPS:3' for i in range(1, 7)})
check(r is None and errs is not None and errs.members == 'Egy csapatban legfeljebb 5 fő lehet.',
      f'six in team 3 of 10 x 2: {r}, {errs and dict(errs.items())}')
r, errs = gm.save(ab.id, {'Tag': 'TANK:5'})
check(r is None and errs is not None and errs.members == 'Nincs 5. csapat.', f'team 5 of 10 x 2: {errs and dict(errs.items())}')
k_tag = len(tag.toasts())
r, errs = gm.save(ab.id, {'Tag': 'TANK:3', 'Gm': 'HEALER:1', 'Sok1': 'DPS:4', 'Uj': 'DPS:2'})
check(r is not None, f'a roster with teams 3 and 4 of 10 x 2 was not saved: {errs and dict(errs.items())}')
net.run(4)
for c in (tag, uj):
    check(c.roster(ab.id) == {'Tag': 'TANK:3', 'Gm': 'HEALER:1', 'Sok1': 'DPS:4', 'Uj': 'DPS:2'},
          f'{c.name} got the roster of 2 raids as {c.roster(ab.id)}')
# the member placed in team 3: the news and the bar name the B raid's first team
got = tag.toasts()[k_tag:]
check(len(got) == 1 and got[0]['lines'] == 'raidroster' and got[0]['team'] == 'B raid · 1. csapat',
      f'put in team 3 of 10 x 2 the member got {got}')
tag.open_event(ab.id)
bar = tag.window().eventPanels.overview.bar
check(bar.placed.__text == 'Beosztva: B raid · 1. csapat · Tank', f'the bar says {bar.placed.__text!r}')
# Roster állapot: against 20, the role targets twice
ov = tag.window().eventPanels.overview
check(ov.roster.total.__text == '4 / 20' and ov.roster.cells.tank.count.__text == '1 / 4'
      and ov.roster.cells.dps.count.__text == '2 / 10',
      f'Roster állapot of 10 x 2: {ov.roster.total.__text}, {ov.roster.cells.tank.count.__text}, {ov.roster.cells.dps.count.__text}')
summary = tag.R.Summary(tag.ns.Raid.Get('event', ab.id))
check(summary.size == 20 and summary.have == 4 and summary.raids.A.have == 2 and summary.raids.B.have == 2
      and summary.raids.A.size == 10, f'R.Summary of 10 x 2: {summary.size}, {summary.have}, A {summary.raids.A.have}')
check(tag.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (4/20)',
      f'the Roster tab of 10 x 2 is titled {tag.g.KodoTimesRaidEventTab_roster.label.__text!r}')
# moved from A1 to B1: raidrostermove naming the B raid
for team, lines, label in ((1, 'raidrostermove', 'A raid · 1. csapat'), (3, 'raidrostermove', 'B raid · 1. csapat')):
    k = len(tag.toasts())
    gm.save(ab.id, dict(gm.roster(ab.id), Tag=f'TANK:{team}'), gm.ns.Raid.Get('roster', ab.id).v)
    net.run(3)
    got = tag.toasts()[k:]
    check(len(got) == 1 and got[0]['lines'] == lines and got[0]['team'] == label,
          f'moved to team {team} of 10 x 2 the member got {got}')
tag.ns.RaidUI.Refresh()
check(bar.placed.__text == 'Beosztva: B raid · 1. csapat · Tank', f'back in B1 the bar says {bar.placed.__text!r}')

# the officer's editor: A1, A2, B1, B2 and Tartalék; the A raid and the B raid each under its heading
pa = gm.open_event(ab.id, 'roster')
check(gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (4/20)',
      f'the officer\'s tab is titled {gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')
labels = [gm.g[f'KodoTimesRaidRosterTeam_{t}'].label.__text for t in range(1, 5)]
check(labels == ['A1', 'A2', 'B1', 'B2'] and all(gm.shown(f'KodoTimesRaidRosterTeam_{t}') for t in range(0, 5))
      and not gm.shown('KodoTimesRaidRosterTeam_5'), f'10 x 2 offers the team buttons {labels}')
check(gm.g.KodoTimesRaidRosterTeam_3.tip[1] == 'B raid · 1. csapat', f'B1\'s tooltip is {gm.g.KodoTimesRaidRosterTeam_3.tip[1]!r}')
heads = [(h.title.__text, h.count.__text) for h in pa.grid.heads.values() if h.__shown]
check(heads == [('A raid', '2/10 fő'), ('B raid', '2/10 fő')], f'the grid\'s raid headings are {heads}')
titles = [pa.grid.teams[t].title.__text for t in range(1, 5)]
check(titles == ['1. csapat', '2. csapat', '1. csapat', '2. csapat'], f'the team boxes are titled {titles}')
gb = grid(pa)
check(set(gb) == {0, 1, 2, 3, 4} and gb[3] == [('Tag', 'Tank')] and gb[4] == [('Sok1', 'DPS')], f'the 10 x 2 grid is {gb}')
top = gm.lua.eval('function(f) return f.__points[1][5] end')
check(top(pa.grid.teams[3]) < top(pa.grid.teams[2]) and top(pa.grid.teams[3]) == top(pa.grid.teams[4])
      and top(pa.grid.heads[2]) < top(pa.grid.teams[2]) and top(pa.grid.reserve) < top(pa.grid.teams[4]),
      'the B raid\'s teams are not in a row of their own under the A raid')
# through the window: four more in B1, a sixth refused
for i in range(2, 6):
    gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, f'Sok{i}')
    gm.click('KodoTimesRaidRosterAdd')
    gm.click('KodoTimesRaidRosterTeam_3')
check(len(grid(pa)[3]) == 5, f'B1 is {grid(pa)[3]}')
gm.g.KodoTimesRaidRosterName.SetText(gm.g.KodoTimesRaidRosterName, 'Sok6')
gm.click('KodoTimesRaidRosterAdd')
gm.click('KodoTimesRaidRosterTeam_3')
check(dict(pa.ed.members.items()).get('Sok6') == 'DPS:0' and pa.state.__text == 'Egy csapatban legfeljebb 5 fő lehet.',
      f'a sixth in B1: {dict(pa.ed.members.items()).get("Sok6")}, {pa.state.__text!r}')
gm.click('KodoTimesRaidRosterTeam_4')
gm.click('KodoTimesRaidRosterSave')
check(pa.state.__text == 'Mentve, a guild megkapja.' and gm.roster(ab.id).get('Sok6') == 'DPS:4',
      f'Mentés of 10 x 2: {pa.state.__text!r}, {gm.roster(ab.id)}')
net.run(5)
check(uj.roster(ab.id) == gm.roster(ab.id), f'the saved roster of 2 raids arrived as {uj.roster(ab.id)}')
check(gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (9/20)',
      f'after saving the tab is titled {gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')
# the Roster main tab: the same split, read only, the per-raid counts in its head
tag.open_event(ab.id)
tag.click('KodoTimesRaidMainTab_roster')
mp = tag.window().mainPanels.roster
heads = [(h.title.__text, h.count.__text) for h in mp.grid.heads.values() if h.__shown]
check(heads == [('A raid', '2/10 fő'), ('B raid', '7/10 fő')] and set(grid(mp)) == {0, 1, 2, 3, 4},
      f'the main tab of 10 x 2: {heads}, {set(grid(mp))}')
check(mp.head.count.__text == 'Beosztva: 9 / 20 fő (A raid: 2 · B raid: 7) · tartalék: 0',
      f'the main tab of 10 x 2 counts {mp.head.count.__text!r}')

# 20 x 2: eight teams, A1-A4 and B1-B4
a20 = gm.event(name='Két Hyjal', raids=2, start=START + 3 * 3600, deadline=START - 3600)
r, errs = gm.save(a20.id, {'Tag': 'TANK:8', 'Gm': 'HEALER:5', 'Uj': 'DPS:4'})
check(r is not None, f'team 8 of 20 x 2 was not saved: {errs and dict(errs.items())}')
p20 = gm.open_event(a20.id, 'roster')
labels = [gm.g[f'KodoTimesRaidRosterTeam_{t}'].label.__text for t in range(1, 9)]
check(labels == ['A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3', 'B4'] and all(gm.shown(f'KodoTimesRaidRosterTeam_{t}')
                                                                        for t in range(0, 9)),
      f'20 x 2 offers the team buttons {labels}')
check(set(grid(p20)) == set(range(0, 9)) and grid(p20)[8] == [('Tag', 'Tank')]
      and [p20.grid.teams[t].title.__text for t in (4, 5, 8)] == ['4. csapat', '1. csapat', '4. csapat'],
      f'the 20 x 2 grid is {grid(p20)}')
check(gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (3/40)',
      f'the 20 x 2 tab is titled {gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')
# Tartalék right after B4
check(gm.lua.eval('KodoTimesRaidRosterTeam_0.__points[1][2] == KodoTimesRaidRosterTeam_8'), 'Tartalék is not after B4')

# an event of 1 raid (10 players, with or without raids = 1): as before - team 3 refused, 1 and 2, no headings
for n, kw in enumerate(({}, {'raids': 1})):
    one = gm.event(name='Egy Barrow', start=START + (4 + n) * 3600, deadline=START - 3600, **dict(TEN, **kw))
    r, errs = gm.save(one.id, {'Tag': 'TANK:3'})
    check(r is None and errs is not None and errs.members == 'Nincs 3. csapat.',
          f'team 3 of a 10-player event {kw}: {errs and dict(errs.items())}')
    gm.save(one.id, {'Tag': 'TANK:2'})
    p1 = gm.open_event(one.id, 'roster')
    labels = [gm.g[f'KodoTimesRaidRosterTeam_{t}'].label.__text for t in (1, 2)]
    heads = [h for h in p1.grid.heads.values() if h.__shown]
    check(labels == ['1', '2'] and not gm.shown('KodoTimesRaidRosterTeam_3') and gm.shown('KodoTimesRaidRosterTeam_0')
          and not heads and [p1.grid.teams[t].title.__text for t in (1, 2)] == ['1. csapat', '2. csapat']
          and set(grid(p1)) == {0, 1, 2} and top(p1.grid.teams[1]) == 0 and top(p1.grid.teams[2]) == 0,
          f'a 10-player event {kw}: buttons {labels}, {len(heads)} headings, grid {grid(p1)}')
    check(gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (1/10)',
          f'a 10-player event {kw} is titled {gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')

# ---------------------------------------------------------------------------------------------------------------
# 0.15.1 (#61): a rostered player who withdraws or says "Nem jövök" (or whom an officer sets to "Nem jön") after the
# roster's save is off it on every client at once, without a new save: not in their team, not counted (Roster állapot,
# the tab's title, the main tab, the buffs), no Beosztva and no news for them, listed under Lejelentkezett (officer and
# member, event tab and main tab). Signed up again they are an unplaced candidate; placed and saved they count again; the
# officer's next save leaves the others out of the record. Someone put on without a signup is unaffected; an older
# client's Withdrawn (no leftAt) newer than the roster's save counts as leaving too.
sok6 = Client('Sok6', 4, 13, 'PRIEST')   # an older client: its signups carry no leftAt
sok6.lua.execute('NS.RaidSignups.LeftAt = function() return nil end')
net.clients.append(sok6)
# one server clock for all (the stub's starts when a client is made): leaving is judged against the roster's ts
for c in net.clients:
    if c.g.now < gm.g.now:
        c.g.Advance(gm.g.now - c.g.now)
check(len({c.g.GetServerTime() for c in net.clients}) == 1, 'the clients\' server clocks differ')
sok6.ns.RaidSync.Resync()
net.run(15)
lev = gm.event(name='Lelépők', start=START + 1800, deadline=START - 3600)   # early: listed in the sidebar
lid = lev.id
net.run(3)
for c, role in ((tag, 'TANK'), (uj, 'HEALER'), (sok4, 'DPS'), (sok6, 'HEALER')):
    c.ns.RaidSignups.Submit(lid, 'Attending', role, '')
net.run(4)
LEV = {'Tag': 'TANK:1', 'Uj': 'HEALER:1', 'Sok4': 'DPS:1', 'Sok6': 'HEALER:2', 'Kicsi': 'DPS:2', 'Gm': 'HEALER:3'}
rec, errs = gm.save(lid, LEV)
check(rec is not None, f'the roster of Lelépők was not saved: {errs and dict(errs.items())}')
net.run(4)
check(all(c.roster(lid) == LEV for c in (tag, uj, sok4)), 'the roster of Lelépők did not reach the members')


def lev_state(c, main=False):
    """What c sees of Lelépők: the grid's names by team, the Lejelentkezett rows, the counts."""
    if main:
        c.open_event(lid)
        c.click('KodoTimesRaidMainTab_roster')
        panel = c.window().mainPanels.roster
    else:
        panel = c.open_event(lid, 'roster')
    left = panel.grid.left
    rows = [(r.name.__text, r.info.__text) for r in left.rows.values() if r.__shown]
    return {'teams': {t: [n for n, _ in v] for t, v in grid(panel).items()}, 'left': rows if left.__shown else None,
            'title': left.title.__text, 'count': left.count.__text, 'panel': panel}


def placed(c):
    return {n for t, v in lev_state(c)['teams'].items() for n in v}


def lev_counts(c):
    ev_ = c.ns.Raid.Get('event', lid)
    sm = c.R.Summary(ev_)
    ov = c.open_event(lid)
    title = c.g.KodoTimesRaidEventTab_roster.label.__text
    cells = {k: ov.roster.cells[k].count.__text for k in ('tank', 'healer', 'dps')}
    c.click('KodoTimesRaidMainTab_roster')
    main = c.window().mainPanels.roster.head.count.__text
    buffs = sorted(p_.name for p_ in c.ns.RaidBuffs.Sources(ev_)[0].values())
    return sm.have, title, cells, ov.roster.total.__text, main, buffs


base_toasts = {c.name: len(c.toasts()) for c in (gm, tag, uj, sok4, sok6)}
check(lev_counts(uj)[0] == 6 and placed(uj) == set(LEV), f'before anyone leaves Uj sees {lev_counts(uj)}, {placed(uj)}')
# the officer has seen every signup: from here each change is +1 (once the guild's first sync is over: before it, what
# arrives counts as seen; this officer has not run one in this check)
gm.ns.Raid.Bucket().lastSync = gm.g.GetServerTime()
gm.open_event(lid, 'signups')
check(gm.ns.RaidSignups.Unread(lid) == 0, 'the officer has unread signups after opening Jelentkezők')
gm.open_event(lid)   # off Jelentkezők, where a change is seen as it comes
net.run(3)

# Tag presses Visszavonom on the signup bar
printed0 = {c.name: len(list(c.g.printed.values())) for c in (gm, tag, uj)}
tag.open_event(lid)
tag.click('KodoTimesRaidSignup_withdraw')
net.run(4)
check(tag.ns.RaidSignups.Mine(lid).data.status == 'Withdrawn', 'Tag did not withdraw')
for c in (gm, uj):
    check(c.ns.Raid.Get('roster', lid).v == rec.v and c.roster(lid) == LEV, f'{c.name}: the roster record changed')
    st = lev_state(c)
    check('Tag' not in placed(c) and st['teams'][2] == ['Sok6', 'Kicsi'] and st['left'] == [('Tag', '1. csapat · Visszavonta')]
          and st['title'] == 'Lejelentkezett' and st['count'] == '1',
          f'{c.name} after Tag withdrew: teams {st["teams"]}, Lejelentkezett {st["left"]}')
    have, title, cells, total, main, buffs = lev_counts(c)
    check(have == 5 and title == 'Roster (5/20)' and cells['tank'] == '0 / 2' and total == '5 / 20'
          and 'Beosztva: 5 / 20' in main and 'Tag' not in buffs and 'Uj' in buffs,
          f'{c.name}: Tag is still counted: {have}, {title!r}, {cells}, {total!r}, {main!r}, buffs {buffs}')
    mst = lev_state(c, main=True)
    check('Tag' not in {n for v in mst['teams'].values() for n in v} and mst['left'] == [('Tag', '1. csapat · Visszavonta')],
          f'{c.name}: the Roster main tab shows {mst["teams"]}, Lejelentkezett {mst["left"]}')
# Tag's own client: no Beosztva, no bar line, no news; the officer's "+1" as before, no new popup or chat line
tag.open_event(lid)
check(tag.window().eventPanels.overview.bar.placed.__text == '' and not tag.row(lid).badge.__shown
      and tag.R.MyPlace(lid) is None, f'Tag still sees {tag.window().eventPanels.overview.bar.placed.__text!r}')
check(gm.ns.RaidSignups.Unread(lid) == 1 and gm.row(lid).countText == '+1',
      f'the officer\'s unread count after a withdrawal is {gm.ns.RaidSignups.Unread(lid)}')
check(all(len(c.toasts()) == base_toasts[c.name] for c in (gm, tag, uj)),
      f'a withdrawal brought news: {[c.toasts()[base_toasts[c.name]:] for c in (gm, tag, uj)]}')
check(all(len(list(c.g.printed.values())) == printed0[c.name] for c in (gm, tag, uj)), 'a withdrawal printed a chat line')

# Sok4 presses Nem jövök; the officer sets Uj to Nem jön on Jelentkezők
sok4.open_event(lid)
sok4.click('KodoTimesRaidSignup_decline')
gm.open_event(lid, 'signups')
gm.g.KodoTimesRaidSignupAddName.SetText(gm.g.KodoTimesRaidSignupAddName, 'Uj')
gm.click('KodoTimesRaidSignupAddRole_HEALER')
gm.click('KodoTimesRaidSignupAddStatus_Declined')
gm.click('KodoTimesRaidSignupAdd')
net.run(4)
check(uj.ns.RaidSignups.Mine(lid).data.status == 'Declined' and sok4.ns.RaidSignups.Mine(lid).data.status == 'Declined',
      'Uj (by the officer) or Sok4 did not decline')
want_left = [('Sok4', '1. csapat · Nem jön'), ('Tag', '1. csapat · Visszavonta'), ('Uj', '1. csapat · Nem jön')]
for c in (gm, tag):
    st = lev_state(c)
    check(st['teams'][1] == [] and st['left'] == want_left and st['count'] == '3',
          f'{c.name} after the declines: teams {st["teams"]}, Lejelentkezett {st["left"]}')
    check(lev_counts(c)[:2] == (3, 'Roster (3/20)'), f'{c.name}: the declines are counted: {lev_counts(c)}')
for c in (uj, sok4):
    c.open_event(lid)
    check(c.window().eventPanels.overview.bar.placed.__text == '' and not c.row(lid).badge.__shown,
          f'{c.name} still sees Beosztva after declining')
    check(len(c.toasts()) == base_toasts[c.name], f'{c.name} got news for declining: {c.toasts()[base_toasts[c.name]:]}')

# an older client's Withdrawn (no leftAt), newer than the roster's save: left as well
sok6.open_event(lid)
sok6.click('KodoTimesRaidSignup_withdraw')
net.run(4)
sg6 = gm.ns.Raid.Get('signup', f'{lid}:Sok6')
check(sg6.data.status == 'Withdrawn' and sg6.data.leftAt is None, 'the older client\'s Withdrawn carries leftAt')
st = lev_state(uj)
check(st['teams'][2] == ['Kicsi'] and ('Sok6', '2. csapat · Visszavonta') in st['left'],
      f'an older client\'s Withdrawn after the save: teams {st["teams"]}, Lejelentkezett {st["left"]}')
check(gm.R.LeftSince(lid, 'Sok6', sg6.ts) is None and gm.R.LeftSince(lid, 'Sok6', sg6.ts - 1) is not None,
      'an older client\'s Withdrawn is not judged by its ts against the roster\'s')
# Kicsi was put on without a signup: unaffected; and so the counts: Kicsi and Gm
check(placed(uj) == {'Kicsi', 'Gm'} and uj.R.LeftAfter(uj.ns.Raid.Get('roster', lid), 'Kicsi') is None
      and lev_counts(uj)[:2] == (2, 'Roster (2/20)'), f'without a signup Kicsi is affected: {placed(uj)}')

# Tag signs up again (Jön) and Sok4 says Talán: unplaced candidates, not in their team, not under Lejelentkezett
tag.open_event(lid)
tag.click('KodoTimesRaidSignup_attend')
sok4.open_event(lid)
sok4.click('KodoTimesRaidSignup_tentative')
net.run(4)
gp = gm.open_event(lid, 'roster')
cands = [gm.g[f'KodoTimesRaidRosterCand{i}'].player for i in range(1, 11) if gm.g[f'KodoTimesRaidRosterCand{i}'].__shown]
st = lev_state(gm)
check(sorted(cands) == ['Sok4', 'Tag'] and 'Tag' not in placed(gm) and 'Sok4' not in placed(gm)
      and [n for n, _ in st['left']] == ['Sok6', 'Uj'],
      f'signed up again: candidates {cands}, teams {st["teams"]}, Lejelentkezett {st["left"]}')
check(dict(gp.ed.members.items()) == {'Kicsi': 'DPS:2', 'Gm': 'HEALER:3'},
      f'the officer\'s editor still holds who left: {dict(gp.ed.members.items())}')
check(gm.shown('KodoTimesRaidRosterSave') and gm.g.KodoTimesRaidRosterSave.__enabled is not False
      and gp.state.__text == 'Lejelentkeztek: Mentés gombbal a rosterből is kikerülnek.',
      f'Mentés is not offered to take those who left off the record: {gp.state.__text!r}')
st = lev_state(uj)
check('Tag' not in placed(uj) and [n for n, _ in st['left']] == ['Sok6', 'Uj'],
      f'the member sees Tag after the re-signup: {st["teams"]}, {st["left"]}')
tag.open_event(lid)
check(tag.window().eventPanels.overview.bar.placed.__text == '' and not tag.row(lid).badge.__shown,
      'Tag is back in their old team after signing up again')

# the officer puts Tag in team 2 and saves: Tag counts again; those who left are not in the record any more
gp = gm.open_event(lid, 'roster')
n = next(i for i in range(1, 11) if gm.g[f'KodoTimesRaidRosterCand{i}'].player == 'Tag')
gm.click(f'KodoTimesRaidRosterCand{n}')
gm.click('KodoTimesRaidRosterTeam_2')
gm.click('KodoTimesRaidRosterSave')
net.run(4)
saved = {'Kicsi': 'DPS:2', 'Gm': 'HEALER:3', 'Tag': 'TANK:2'}
check(gm.roster(lid) == saved and uj.roster(lid) == saved, f'the saved record is {gm.roster(lid)} (Uj has {uj.roster(lid)})')
for c in (gm, uj):
    st = lev_state(c)
    have, title, cells, total, main, buffs = lev_counts(c)
    check(st['teams'][2] == ['Tag', 'Kicsi'] and st['left'] is None and have == 3 and title == 'Roster (3/20)'
          and cells['tank'] == '1 / 2' and 'Tag' in buffs,
          f'{c.name} after the save: teams {st["teams"]}, Lejelentkezett {st["left"]}, {have}, {title!r}, {cells}')
tag.open_event(lid)
check(tag.window().eventPanels.overview.bar.placed.__text == 'Beosztva: 2. csapat · Tank' and tag.row(lid).badge.__shown,
      f'Tag placed again says {tag.window().eventPanels.overview.bar.placed.__text!r}')
check([t['lines'] for t in tag.toasts()[base_toasts['Tag']:]] == ['raidroster'],
      f'Tag put back brought {tag.toasts()[base_toasts["Tag"]:]}')
for c in (uj, sok4, sok6):
    check(not [t for t in c.toasts()[base_toasts[c.name]:] if t['event'] == 'Lelépők'],
          f'{c.name} left on their own and still got news when the save took them off: {c.toasts()[base_toasts[c.name]:]}')
# the officer edits while someone leaves: the save does not put them back
gp = gm.open_event(lid, 'roster')
gm.click('KodoTimesRaidRosterSlot3_1')   # Gm in team 3
gm.click('KodoTimesRaidRosterTeam_4')
check(gp.ed.dirty, 'moving Gm did not make the roster dirty')
tag.open_event(lid)
tag.click('KodoTimesRaidSignup_decline')
net.run(3)
gm.click('KodoTimesRaidRosterSave')
net.run(3)
check(gm.roster(lid) == {'Kicsi': 'DPS:2', 'Gm': 'HEALER:4'}, f'a save during a decline kept Tag: {gm.roster(lid)}')

# 0.16.0: R.MemberOnline from the guild roster's online value (cached a few seconds; R.ForgetGuild drops it); we are
# online, a name the guild does not know is nil
gm.R.ForgetGuild()
check(gm.R.MemberOnline('Tag') is True and gm.R.MemberOnline('tag-Forever') is True, 'an online member is not online')
gm.g.offline['Tag-Forever'] = True
check(gm.R.MemberOnline('Tag') is True, 'the cached guild roster was read again at once')
gm.R.ForgetGuild()
check(gm.R.MemberOnline('Tag') is False, 'an offline member is online')
check(gm.R.MemberOnline('Higgsbozon Lightchaser') is True, 'a two-part name is not online')
check(gm.R.MemberOnline('Kívülálló') is None and gm.R.MemberOnline('Gm') is True,
      'a name outside the guild is not unknown, or we are not online')
gm.g.offline['Tag-Forever'] = None
gm.R.ForgetGuild()

# the docs: README.txt's 0.12.11 changelog entry, its Roster description and manual test, README.md; all of them say
# that everyone must update before an event uses 2 raids
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
toc_version = re.search(r'^## Version:\s*(\S+)', (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8'), re.MULTILINE).group(1)
entry = re.search(r'^0\.12\.11:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in toc_version.split('.')) >= (0, 12, 11) and entry and 'Raidek száma' in entry.group(0)
      and 'frissít' in entry.group(0), f'README.txt has no 0.12.11 changelog entry for 2 raids (version {toc_version})')
manual = readme.split('KÉZI TESZTEK')[1].split('TUDNIVALÓK')[0] if 'KÉZI TESZTEK' in readme else ''
check('Raidek száma' in readme.split('KÉZI TESZTEK')[0] and 'Beosztva: B raid' in readme.split('KÉZI TESZTEK')[0]
      and '0.12.11-re frissített' in readme.split('KÉZI TESZTEK')[0],
      'README.txt does not describe 2 raids (and that everyone must update)')
check('A1, A2, B1, B2' in manual and 'Roster (x/20)' in manual, 'README.txt has no manual test of 2 raids')
md = (root / 'README.md').read_text(encoding='utf-8')
check('Két raid egy eseményen' in md and '0.12.11-re frissített' in md, 'README.md does not describe 2 raids')
# 0.15.1 (#61): the docs describe leaving the roster, and no longer say signups never change it
desc = readme.split('KÉZI TESZTEK')[0]
entry = re.search(r'^0\.15\.1:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in toc_version.split('.')) >= (0, 15, 1) and entry and 'Lejelentkezett' in entry.group(0),
      f'README.txt has no 0.15.1 changelog entry for leaving the roster (version {toc_version})')
check('Lejelentkezés (0.15.1)' in desc and 'Lejelentkezett' in desc and 'újra jelentkezik' in desc,
      'README.txt\'s Roster description does not describe leaving the roster')
check('a jelentkezést sem módosítja' not in readme and 'a rosterbe nem kerül senki magától' not in readme,
      'README.txt still says signups never change the roster')
check('Lejelentkezés a rosterről (0.15.1' in manual and '880 x 680' in manual.split('Lejelentkezés a rosterről')[1][:2500],
      'README.txt has no manual test of leaving the roster')
check('Lejelentkezés a rosterről (0.15.1)' in md and 'Lejelentkezett' in md, 'README.md does not describe leaving the roster')
code = (ADDON / 'RaidRoster.lua').read_text(encoding='utf-8')
check('R.LeftAfter' in code.split('local ADDON_NAME')[0],
      'RaidRoster.lua\'s header does not say that leaving takes a member off the roster')

# ---------------------------------------------------------------------------------------------------------------
# 0.15.0: an Arathi Basin event (15 players, a battleground): 3 teams and Tartalék, "Roster (x/15)", no Tank role
# button in the editor (Gyógyító and DPS, Eltávolítás right after them); the member sees the same 3 teams and title
b_gm, b_tag = Client('Gm', 0, 21), Client('Tag', 4, 22, 'WARRIOR')
bnet = Guild(b_gm, b_tag)
ab = b_gm.event(name='AB premade', raid='ab', size=15, targets={'tank': 0, 'healer': 4, 'melee': 6, 'ranged': 5})
check(ab is not None, 'the officer could not publish an Arathi Basin event')
bnet.run(3)
check(b_gm.R.Teams(15) == 3 and b_gm.R.Teams(15, 2) == 3, f'a 15-player event has {b_gm.R.Teams(15)} teams')
p = b_gm.open_event(ab.id, 'roster')
check(b_gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (0/15)',
      f'the Arathi Basin Roster tab is titled {b_gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')
check(all(b_gm.shown(f'KodoTimesRaidRosterTeam_{t}') for t in (0, 1, 2, 3)) and not b_gm.shown('KodoTimesRaidRosterTeam_4')
      and sorted(grid(p)) == [0, 1, 2, 3], f'the Arathi Basin roster offers the teams {sorted(grid(p))}')
check(not b_gm.shown('KodoTimesRaidRosterRole_TANK') and b_gm.shown('KodoTimesRaidRosterRole_HEALER')
      and b_gm.shown('KodoTimesRaidRosterRole_DPS'), 'the Arathi Basin roster editor shows a Tank role button')
after_dps = b_gm.lua.eval('''function()
    local rm, dps, heal = KodoTimesRaidRosterRemove, KodoTimesRaidRosterRole_DPS, KodoTimesRaidRosterRole_HEALER
    local p, h = rm.__points[1], heal.__points[1]
    return p[2] == dps and h[1] == "TOPLEFT" and h[2] == 160
end''')
check(after_dps(), 'Gyógyító does not take the Tank button\'s place, or Eltávolítás is not right of DPS')
b_gm.g.KodoTimesRaidRosterName.SetText(b_gm.g.KodoTimesRaidRosterName, 'Tag')
b_gm.click('KodoTimesRaidRosterAdd')
b_gm.click('KodoTimesRaidRosterRole_HEALER')
b_gm.click('KodoTimesRaidRosterTeam_3')
b_gm.click('KodoTimesRaidRosterSave')
bnet.run(5)
check(b_gm.roster(ab.id) == {'Tag': 'HEALER:3'} and b_tag.roster(ab.id) == {'Tag': 'HEALER:3'},
      f'the Arathi Basin roster is {b_gm.roster(ab.id)} / {b_tag.roster(ab.id)}')
check(b_gm.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (1/15)',
      f'after saving the tab is titled {b_gm.g.KodoTimesRaidEventTab_roster.label.__text!r}')
tp = b_tag.open_event(ab.id, 'roster')
check(b_tag.g.KodoTimesRaidEventTab_roster.label.__text == 'Roster (1/15)' and sorted(grid(tp)) == [0, 1, 2, 3]
      and grid(tp)[3] == [('Tag', 'Gyógy.')], f'the member sees {b_tag.g.KodoTimesRaidEventTab_roster.label.__text!r}, '
      f'{grid(tp)}')
# a raid event keeps its Tank button
hy = b_gm.event(name='Hyjal AB után')
bnet.run(2)
b_gm.open_event(hy.id, 'roster')
first_tank = b_gm.lua.eval('''function()
    local t = KodoTimesRaidRosterRole_TANK.__points[1]
    return KodoTimesRaidRosterRemove.__points[1][2] == KodoTimesRaidRosterRole_DPS and t[1] == "TOPLEFT" and t[2] == 160
end''')
check(b_gm.shown('KodoTimesRaidRosterRole_TANK') and first_tank(), 'a raid event lost the Tank role button')

# ---------------------------------------------------------------------------------------------------------------
# 0.16.5 (#74): Jelentkezők (N) also counts the guild members an officer put on the roster without a signup (the
# Roster tab's Név and Felvétel), each player once: 7 signups waiting on the left + 9 signups on the roster + 6 on it
# without one (one in Tartalék, one of level 59) = 22, on the officer's and a member's client. A rostered signup
# written in another case is not counted twice; a Withdrawn signup is not counted, on the roster or not; one who
# withdraws after the roster's save drops out; taking a hand-added member off the roster takes them out of the count.
h_gm, h_tag = Client('Gm', 0, 31), Client('Tag', 4, 32, 'WARRIOR')
hnet = Guild(h_gm, h_tag)
hv = h_gm.event(name='Hyjal vasárnap')
hid = hv.id
hnet.run(3)
HS = h_gm.ns.RaidSignups
check(HS.Count(hid) == 0 and list(HS.RosterOnly(hid).values()) == [], 'a new event counts someone')
h_tag.ns.RaidSignups.Submit(hid, 'Tentative', 'TANK', '')
for i in range(11, 26):   # Sok11-Sok17 wait on the left, Sok18-Sok25 go on the roster
    rec, errs = h_gm.g.Try(HS.SubmitFor, hid, f'Sok{i}', 'Attending', 'DPS', '')
    check(rec is not None, f'the officer could not sign up Sok{i}: {errs and dict(errs.items())}')
HS.SubmitFor(hid, 'Sok26', 'Attending', 'DPS', '')
HS.SubmitFor(hid, 'Sok26', 'Withdrawn', None, None)   # withdrawn, not on the roster: not counted
hnet.run(4)
check(HS.Count(hid) == 16, f'16 signups count {HS.Count(hid)} before the roster')
HAND = ['Sok30', 'Sok31', 'Sok32', 'Sok33']   # put on without a signup (Sok34 below through the Roster tab)
HROSTER = {'Tag': 'TANK:1', 'sok19': 'DPS:1'}   # Sok19's signup, the roster's key in lower case: still one player
HROSTER.update({f'Sok{i}': f'DPS:{1 + (i - 18) // 4}' for i in (18, 20, 21, 22, 23, 24, 25)})
HROSTER.update({n: 'DPS:3' for n in HAND})
HROSTER['Kicsi'] = 'DPS:0'   # level 59, in Tartalék: put on by the officer, counts too
rec, errs = h_gm.save(hid, HROSTER)
check(rec is not None, f'the Hyjal roster was not saved: {errs and dict(errs.items())}')
hp = h_gm.open_event(hid, 'roster')
h_gm.g.KodoTimesRaidRosterName.SetText(h_gm.g.KodoTimesRaidRosterName, 'Sok34')
h_gm.click('KodoTimesRaidRosterAdd')
h_gm.click('KodoTimesRaidRosterTeam_4')
h_gm.click('KodoTimesRaidRosterSave')
hnet.run(4)
check(h_gm.roster(hid).get('Sok34') == 'DPS:4' and h_tag.roster(hid) == h_gm.roster(hid),
      f'Sok34 was not put on the roster by hand: {h_gm.roster(hid)}')
check(h_gm.ns.Raid.Get('signup', HS.Id(hid, 'Sok34')) is None, 'Felvétel made a signup for Sok34')
only = sorted(HS.RosterOnly(hid).values())
check(only == sorted(HAND + ['Kicsi', 'Sok34']), f'the roster members without a signup are {only}')


def signups_title(c):
    c.open_event(hid, 'roster')
    return c.g.KodoTimesRaidEventTab_signups.label.__text


for c in (h_gm, h_tag):
    title = signups_title(c)
    check(c.ns.RaidSignups.Count(hid) == 22 and title.startswith('Jelentkezők (22)'),
          f'{c.name}: 7 waiting + 9 rostered signups + 6 added by hand count {c.ns.RaidSignups.Count(hid)}, '
          f'the tab says {title!r}')
# Sok21 (rostered, signed up) withdraws after the save: off the roster and out of the count
h_gm.g.Advance(5)
h_tag.g.Advance(5)
HS.SubmitFor(hid, 'Sok21', 'Withdrawn', None, None)
hnet.run(4)
for c in (h_gm, h_tag):
    title = signups_title(c)
    check(c.ns.RaidSignups.Count(hid) == 21 and title.startswith('Jelentkezők (21)'),
          f'{c.name}: after Sok21 withdrew the count is {c.ns.RaidSignups.Count(hid)}, the tab says {title!r}')
# a hand-added member taken off the roster is no longer counted
left = dict(h_gm.roster(hid))
del left['Sok30']
rec, errs = h_gm.save(hid, left, h_gm.ns.Raid.Get('roster', hid).v)
check(rec is not None, f'the roster without Sok30 was not saved: {errs and dict(errs.items())}')
hnet.run(4)
for c in (h_gm, h_tag):
    check(c.ns.RaidSignups.Count(hid) == 20, f'{c.name}: with Sok30 off the roster the count is '
          f'{c.ns.RaidSignups.Count(hid)}')
# the docs say the hand-added members are counted
check('felvett' in readme.split('Jelentkezők (N) fül:')[1][:400]
      and 'felvett' in (root / 'README.md').read_text(encoding='utf-8').split('Jelentkezők (N) fül:')[1][:400],
      'README.txt / README.md do not say Jelentkezők (N) counts the members put on the roster by hand')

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
      'Enter without a highlight adds as before, Escape, empty text, focus loss and a closed event close the list; '
      '0.12.11: 10 x 2 offers A1-B2 (20 x 2 A1-B4), saves teams 3-4, refuses a sixth in a team, heads the A and B '
      'raid, titles "Roster (x/20)", the bar and news say "B raid · 1. csapat", A1 -> B1 is raidrostermove; 1 raid '
      'as before; 0.15.1: a player who withdraws, declines or is set to Nem jön after the roster\'s save drops out of '
      'their team on every client without a save (not counted, no Beosztva or news, listed under Lejelentkezett), '
      'signed up again is an unplaced candidate, placed and saved counts again, the officer\'s save leaves the others '
      'out of the record; no signup: unaffected; an older client\'s Withdrawn counts by its ts; 0.16.0: '
      'R.MemberOnline from the guild roster\'s online value; 0.16.5: Jelentkezők (N) counts the members put on the '
      'roster without a signup, each player once')
