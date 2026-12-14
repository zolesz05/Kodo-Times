"""Check the roster's invites (RaidInvite.lua, 0.16.0): officers in Lua 5.1 with a stub WoW API, a stub group and a
guild channel. The stub group API records every invite and every convert-to-raid call. On the event's Roster tab an
officer's Invite invites the selected online, ungrouped team member once, by the roster's name (a two-part name
whole); it is greyed out for the reserve and an offline player. Mass invite on an event of 1 raid invites the team
members only (never the reserve); on an event of 2 raids "A raid invite" and "B raid invite" each invite their own
raid's teams. Offline players, players in the group and players invited earlier in the session are not invited
(again). Ungrouped, at most 4 invites go; once a second player is in (GROUP_ROSTER_UPDATE), the group is turned into a
raid once and the rest are invited (unanswered invites run out after 2 minutes, then the next ones go). A member sees
none of the buttons. Greyed out, with the reason on hover: in a group but neither its leader nor assistant, unsaved
roster changes ("Mentsd el előbb a rostert"), no saved roster (mass invite), no invite call in the game (neither
C_PartyInfo.InviteUnit nor InviteUnit; InviteUnit alone works). The team slots show Bent, Invite elküldve, Offline and
a refusal from a system message (CHAT_MSG_SYSTEM), the short form in a narrow box with the whole on hover. Nothing
goes to chat, and no roster or signup record changes. The docs: README.txt no longer says the roster never sets the
game's group, and has the invites' description, manual test and 0.16.0 entry.
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_invite.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_invite.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def assigned(script, name):
    return next(node.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = assigned('check_volume.py', 'STUBS').value
RAID_STUBS = assigned('check_raid_data.py', 'RAID_STUBS').value
# the guild roster with level, online (offline[name]) and class; the group: the other members' names in order (raid1 is
# us in a raid), raid or party, our lead; the invite and convert calls recorded; the game's refusal strings
EXTRA = r'''
offline = {}
function GetGuildRosterInfo(i)
    local m = roster[i]
    if m then return m[1], "Rang", m[2], 60, "Class", "Zone", "", "", not offline[m[1]], 0, m[3] end
end
group = { members = {}, raid = false, leader = true, assistant = false }
invites, converts = {}, 0
function GetNumGroupMembers() if #group.members == 0 then return 0 end return #group.members + 1 end
function IsInRaid() return group.raid end
function UnitIsGroupLeader() return group.leader end
function UnitIsGroupAssistant() return group.assistant end
function UnitName(unit)
    if type(unit) == "string" then
        local i = unit:match("^raid(%d+)$")
        if i then i = tonumber(i); if i == 1 then return myName end return group.members[i - 1] end
        i = unit:match("^party(%d+)$")
        if i then return group.members[tonumber(i)] end
    end
    return myName
end
function SetGroup(list, raid) group.members, group.raid = list or {}, raid and true or false; FireEvent("GROUP_ROSTER_UPDATE") end
function InviteApi(kind)
    C_PartyInfo, InviteUnit, ConvertToRaid = nil, nil, nil
    local function Invite(name) invites[#invites + 1] = name end
    local function Convert() converts = converts + 1 end
    if kind == "c" then C_PartyInfo = { InviteUnit = Invite, ConvertToRaid = Convert }
    elseif kind == "g" then InviteUnit, ConvertToRaid = Invite, Convert end
end
InviteApi("c")
ERR_DECLINE_GROUP_S = "%s declines your group invitation."
ERR_ALREADY_IN_GROUP_S = "%s is already in a group."
ERR_BAD_PLAYER_NAME_S = "Cannot find player '%s'."
ERR_IGNORING_YOU_S = "%s is ignoring you."
'''
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
ROSTER = [('Gm-Forever', 0, 'WARRIOR'), ('Tag-Forever', 4, 'WARRIOR'), ('Uj-Forever', 4, 'MAGE'),
          ('Higgsbozon Lightchaser-Forever', 4, 'DRUID')] + [(f'Sok{i}-Forever', 4, 'ROGUE') for i in range(1, 21)]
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
    def __init__(self, name, rank, seed):
        self.name = name
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(RAID_STUBS)
        self.lua.execute(EXTRA)
        self.lua.execute(f'math.randomseed({seed})')
        self.g = self.lua.globals()
        self.g.myName, self.g.rankIndex = name, rank
        self.g.SetRoster(to_lua(self.lua, [list(m) for m in ROSTER]))
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS
        self.R, self.I = self.ns.RaidRoster, self.ns.RaidInvite
        self.read = 0

    def sent(self):
        return list(self.g.sent.values())

    def event(self, **kw):
        data = {'name': 'Barrow este', 'raid': 'barrow', 'size': 10, 'start': START, 'deadline': START - 3600,
                'targets': {'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3}, 'desc': '', 'status': 'SignupsOpen'}
        data.update(kw)
        rec, errs = self.g.Try(self.ns.Raid.Save, 'event', None, to_lua(self.lua, data), None)
        assert rec, dict(errs.items()) if errs else errs
        return rec

    def save(self, eid, members):
        rec, errs = self.g.Try(self.R.Save, eid, to_lua(self.lua, members), None)
        assert rec, dict(errs.items()) if errs else errs
        return rec

    def window(self):
        if not (self.g.KodoTimesRaidFrame and self.g.KodoTimesRaidFrame.IsShown(self.g.KodoTimesRaidFrame)):
            self.g.SlashCmdList.KODOTIMES('raid')
        return self.g.KodoTimesRaidFrame

    def open_roster(self, event_id, width=600):
        """The window open on this event's Roster tab; the grid width wide (the stub frames have no layout)."""
        f = self.window()
        self.click('KodoTimesRaidMainTab_raids')
        if not any(r.key == 'event:' + event_id for r in f.rows.values()):
            f.SetSize(f, 1600, 1100)
            self.click('KodoTimesRaidMainTab_raids')
        self.g.Click(next(r for r in f.rows.values() if r.key == 'event:' + event_id))
        self.click('KodoTimesRaidEventTab_roster')
        p = f.eventPanels.roster
        p.grid.SetWidth(p.grid, width)
        p.Draw(p)
        return p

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

    def enabled(self, name):
        b = self.g[name]
        return b['__enabled'] is not False and b['__alpha'] == 1  # (item access: no name mangling here)

    def tip(self, name):
        """The tooltip lines of a control on hover."""
        self.g.Run(self.g[name], 'OnEnter')
        lines = list(self.g.tooltip.lines.values())
        self.g.Run(self.g[name], 'OnLeave')
        return lines

    def invites(self):
        return list(self.g.invites.values())

    def slot(self, panel, name):
        """The team slot showing name on the Roster tab, or None."""
        for box in panel.grid.teams.values():
            for s in box.slots.values():
                if s.member == name:
                    return s
        return None

    def state(self, panel, name):
        s = self.slot(panel, name)
        return s.status['__text'] if s is not None else None

    def select(self, panel, name):
        s = self.slot(panel, name)
        if s is None:
            s = next(r for r in panel.grid.reserve.slots.values() if r.member == name)
        self.g.Click(s)

    def offline(self, name, off=True):
        self.g.offline[name + '-Forever'] = off or None
        self.g.FireEvent('GUILD_ROSTER_UPDATE')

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
        t = 0.0
        while t < seconds - 1e-9 or (t < seconds + 120 and any(c.ns.RaidSync.Status().queued > 0 for c in self.clients)):
            for c in self.clients:
                c.g.Advance(step)
            self.deliver()
            t += step


gm, tag = Client('Gm', 0, 1), Client('Tag', 4, 2)
net = Guild(gm, tag)
# a 10-player event of 1 raid: teams 1 and 2, two in the reserve (one of them online)
ONE = {'Gm': 'TANK:1', 'Tag': 'TANK:1', 'Uj': 'HEALER:1', 'Higgsbozon Lightchaser': 'DPS:1', 'Sok1': 'DPS:1',
       'Sok2': 'HEALER:2', 'Sok3': 'DPS:2', 'Sok4': 'DPS:2', 'Sok5': 'DPS:2', 'Sok6': 'DPS:2',
       'Sok7': 'DPS:0', 'Sok8': 'HEALER:0'}
# a 10-player event of 2 raids: teams 1-2 the A raid, 3-4 the B raid
TWO = {'Sok10': 'TANK:1', 'Sok11': 'DPS:1', 'Sok12': 'DPS:2', 'Sok13': 'HEALER:3', 'Sok14': 'DPS:3', 'Sok15': 'DPS:4',
       'Sok16': 'DPS:0'}
one = gm.event()
two = gm.event(name='Két raid', raids=2, start=START + 86400, deadline=START + 86400 - 3600)
bare = gm.event(name='Roster nélkül', start=START + 2 * 86400, deadline=START + 2 * 86400 - 3600)
gm.save(one.id, ONE)
gm.save(two.id, TWO)
net.run(15)
check(tag.R.Get(one.id) is not None and tag.R.Get(two.id) is not None, 'the member did not get the rosters')
gm.offline('Sok6')
before = gm.digest()
chat0, printed0 = len(gm.g.chatSent), len(gm.g.printed)
roster_sent0 = len([s for s in gm.sent() if 'roster' in s.msg or 'signup' in s.msg])

# ---------------------------------------------------------------------------------------------------------------
# a member's Roster tab has no Invite and no mass invite button
for eid in (one.id, two.id):
    tag.open_roster(eid)
    for b in ('KodoTimesRaidRosterInvite', 'KodoTimesRaidRosterInviteAll', 'KodoTimesRaidRosterInviteA',
              'KodoTimesRaidRosterInviteB'):
        check(not tag.shown(b), f'the member sees {b}')
check(tag.state(tag.window().eventPanels.roster, 'Sok10') in (None, ''), 'the member sees an invite state')

# ---------------------------------------------------------------------------------------------------------------
# mass invite, ungrouped: 4 invites (the party), the teams only, the offline one and the one invited before skipped;
# a second player in: turned into a raid once, the rest invited
p = gm.open_roster(one.id)
check(gm.shown('KodoTimesRaidRosterInvite') and gm.shown('KodoTimesRaidRosterInviteAll')
      and not gm.shown('KodoTimesRaidRosterInviteA') and not gm.shown('KodoTimesRaidRosterInviteB'),
      'an event of 1 raid does not show Invite and Mass invite (only)')
check(gm.g.KodoTimesRaidRosterInviteAll.label.__text == 'Mass invite' and gm.g.KodoTimesRaidRosterInvite.label.__text == 'Invite',
      'the invite buttons are not labelled Invite / Mass invite')
check(all(s.status.__text in (None, '') for b in p.grid.teams.values() for s in b.slots.values()),
      'the slots show a state before anyone was invited')
gm.click('KodoTimesRaidRosterInviteAll')
gm.g.Advance(5)
first = gm.invites()
check(first == ['Tag', 'Uj', 'Higgsbozon Lightchaser', 'Sok1'], f'ungrouped, mass invite invited {first}')
check(gm.g.converts == 0, 'a party was turned into a raid before anyone was in')
gm.g.SetGroup(to_lua(gm.lua, ['Tag']), False)
gm.g.Advance(5)
check(gm.g.converts == 1, f'convert-to-raid was called {gm.g.converts} times with 2 in the group')
rest = gm.invites()[4:]
check(rest == ['Sok2', 'Sok3', 'Sok4', 'Sok5'], f'after the convert mass invite invited {rest}')
gm.g.SetGroup(to_lua(gm.lua, ['Tag', 'Uj']), True)
gm.g.Advance(5)
invited = gm.invites()
check(gm.g.converts == 1 and len(invited) == 8 and len(set(invited)) == 8, f'the raid: {gm.g.converts} converts, {invited}')
check(not set(invited) & {'Sok6', 'Sok7', 'Sok8', 'Gm'}, f'mass invite invited the reserve, an offline player or us: {invited}')
# again: nobody left to invite
tip = gm.tip('KodoTimesRaidRosterInviteAll')
check(not gm.enabled('KodoTimesRaidRosterInviteAll') and 'Nincs kit' in tip[1], f'Mass invite again: {tip}')
check(gm.I.Mass(one.id, None) == 0, 'mass invite queued players invited before')
gm.g.Advance(5)
check(len(gm.invites()) == 8, f'a second mass invite invited again: {gm.invites()}')

# the slots: Bent, Invite elküldve, Offline, a refusal; they follow the group and the guild roster
for name, want in (('Tag', 'Bent'), ('Uj', 'Bent'), ('Sok1', 'Invite elküldve'), ('Sok6', 'Offline'), ('Gm', 'Bent')):
    check(gm.state(p, name) == want, f'{name}\'s slot says {gm.state(p, name)!r}, not {want!r}')
check(gm.slot(p, 'Sok1').role.__text == '', 'the role is shown next to the state')
check(all(s.status.__text in (None, '') for s in p.grid.reserve.slots.values()), 'a reserve slot shows a state')
gm.g.FireEvent('CHAT_MSG_SYSTEM', 'Sok2 declines your group invitation.')
check(gm.state(p, 'Sok2') == 'Elutasította', f'a refusal: Sok2\'s slot says {gm.state(p, "Sok2")!r}')
gm.g.FireEvent('CHAT_MSG_SYSTEM', 'Sok3 is already in a group.')
check(gm.state(p, 'Sok3') == 'Más csoportban van', f'already in a group: Sok3\'s slot says {gm.state(p, "Sok3")!r}')
gm.g.FireEvent('CHAT_MSG_SYSTEM', "Cannot find player 'Higgsbozon Lightchaser'.")
check(gm.state(p, 'Higgsbozon Lightchaser') == 'Nem található', 'a two-part name\'s refusal is not on its slot')
gm.g.SetGroup(to_lua(gm.lua, ['Tag', 'Uj', 'Sok1']), True)
check(gm.state(p, 'Sok1') == 'Bent', f'Sok1 joined: the slot says {gm.state(p, "Sok1")!r}')
gm.offline('Sok4')
check(gm.state(p, 'Sok4') == 'Offline', f'Sok4 went offline: the slot says {gm.state(p, "Sok4")!r}')
gm.offline('Sok4', False)
check(gm.state(p, 'Sok4') == 'Invite elküldve', f'Sok4 back online: the slot says {gm.state(p, "Sok4")!r}')
# a narrow team box: the short form, the whole on hover
gm.open_roster(one.id, 300)
s = gm.slot(p, 'Sok4')
check(s.status.__text == 'Inv.', f'a narrow box shows {s.status.__text!r}')
gm.g.Run(s, 'OnEnter')
check(list(gm.g.tooltip.lines.values()) == ['Sok4', 'Invite elküldve'], f'the slot\'s hover: {list(gm.g.tooltip.lines.values())}')
gm.g.Run(s, 'OnLeave')

# ---------------------------------------------------------------------------------------------------------------
# in a group, not its leader or assistant: greyed out, why in Hungarian; an assistant may invite
gm.g.group.leader = False
p = gm.open_roster(one.id)
gm.select(p, 'Sok5')
for b in ('KodoTimesRaidRosterInvite', 'KodoTimesRaidRosterInviteAll'):
    tip = gm.tip(b)
    check(not gm.enabled(b) and 'nem te vagy a vezetője vagy a segédje' in tip[1], f'{b}, not the leader: {tip}')
gm.g.group.assistant = True
p.Draw(p)
tip = gm.tip('KodoTimesRaidRosterInvite')
check('vezetője' not in tip[1], f'an assistant: {tip}')
gm.g.group.leader, gm.g.group.assistant = True, False
gm.g.SetGroup(to_lua(gm.lua, []), False)

# no saved roster: mass invite greyed out
gm.open_roster(bare.id)
tip = gm.tip('KodoTimesRaidRosterInviteAll')
check(not gm.enabled('KodoTimesRaidRosterInviteAll') and 'Még nincs mentett roster' in tip[1], f'no roster: {tip}')

# unsaved changes: both greyed out with "Mentsd el előbb a rostert"
p = gm.open_roster(one.id)
gm.select(p, 'Sok7')
gm.click('KodoTimesRaidRosterTeam_2')   # team 2 is full: nothing changes
gm.select(p, 'Sok5')
gm.click('KodoTimesRaidRosterTeam_0')
check(p.ed.dirty, 'the edit is not dirty')
for b in ('KodoTimesRaidRosterInvite', 'KodoTimesRaidRosterInviteAll'):
    tip = gm.tip(b)
    check(not gm.enabled(b) and tip[1] == 'Mentsd el előbb a rostert', f'{b} with unsaved changes: {tip}')
gm.click('KodoTimesRaidRosterRevert')
check(not p.ed.dirty, 'Elvetés did not undo the change')

# no invite call in the game: greyed out, saying so; InviteUnit alone is enough
gm.g.InviteApi(None)
p.Draw(p)
for b in ('KodoTimesRaidRosterInvite', 'KodoTimesRaidRosterInviteAll'):
    tip = gm.tip(b)
    check(not gm.enabled(b) and 'A játék nem engedi' in tip[1], f'{b} without an invite call: {tip}')
gm.g.InviteApi('g')

# ---------------------------------------------------------------------------------------------------------------
# a new session (the officer's client again, after /reload, with its own copy of the events and rosters): an event of
# 2 raids, A raid invite and B raid invite each their raid's teams; those already in the group are not invited
gm2 = Client('Gm', 0, 3)
gm2.g.InviteApi('g')
two = gm2.event(name='Két raid', raids=2, start=START + 86400, deadline=START + 86400 - 3600)
one = gm2.event()
gm2.save(one.id, ONE)
gm2.save(two.id, TWO)
gm2.offline('Sok6')
# ---------------------------------------------------------------------------------------------------------------
# Invite: the selected online, ungrouped team member, once, by the roster's name (a two-part name whole)
p = gm2.open_roster(one.id)
check(not gm2.enabled('KodoTimesRaidRosterInvite') and 'Válassz' in gm2.tip('KodoTimesRaidRosterInvite')[1],
      'Invite without a selection is not greyed out')
gm2.select(p, 'Higgsbozon Lightchaser')
check(gm2.enabled('KodoTimesRaidRosterInvite'), f'Invite is greyed out: {gm2.tip("KodoTimesRaidRosterInvite")}')
gm2.click('KodoTimesRaidRosterInvite')
gm2.g.Advance(2)
check(gm2.invites() == ['Higgsbozon Lightchaser'], f'Invite called {gm2.invites()}')
check(gm2.state(p, 'Higgsbozon Lightchaser') == 'Invite elküldve', f'the slot says {gm2.state(p, "Higgsbozon Lightchaser")!r}')
# greyed out for the reserve and an offline player
for name, word in (('Sok7', 'tartalék'), ('Sok6', 'offline')):
    gm2.select(p, name)
    tip = gm2.tip('KodoTimesRaidRosterInvite')
    check(not gm2.enabled('KodoTimesRaidRosterInvite') and word in tip[1], f'Invite for {name}: {tip}')
    gm2.click('KodoTimesRaidRosterInvite')
check(gm2.invites() == ['Higgsbozon Lightchaser'], f'a greyed Invite invited: {gm2.invites()}')

gm2.g.invites = gm2.lua.table_from([])
gm2.g.SetGroup(to_lua(gm2.lua, ['Sok11']), True)
p2 = gm2.open_roster(two.id)
check(not gm2.shown('KodoTimesRaidRosterInviteAll') and gm2.shown('KodoTimesRaidRosterInviteA')
      and gm2.shown('KodoTimesRaidRosterInviteB'), 'an event of 2 raids does not show A raid invite and B raid invite')
check((gm2.g.KodoTimesRaidRosterInviteA.label.__text, gm2.g.KodoTimesRaidRosterInviteB.label.__text)
      == ('A raid invite', 'B raid invite'), 'the two mass invites are not labelled A raid invite / B raid invite')
gm2.click('KodoTimesRaidRosterInviteA')
gm2.g.Advance(5)
check(gm2.invites() == ['Sok10', 'Sok12'], f'A raid invite invited {gm2.invites()}')
gm2.click('KodoTimesRaidRosterInviteB')
gm2.g.Advance(5)
check(gm2.invites()[2:] == ['Sok13', 'Sok14', 'Sok15'], f'B raid invite invited {gm2.invites()[2:]}')
check(gm2.g.converts == 0, 'a raid was converted again')
# the one raid's event in this session: who is in the group already is not invited
gm2.g.SetGroup(to_lua(gm2.lua, ['Sok11', 'Tag', 'Uj']), True)
gm2.open_roster(one.id)
gm2.g.invites = gm2.lua.table_from([])
gm2.click('KodoTimesRaidRosterInviteAll')
gm2.g.Advance(5)
check(gm2.invites() == ['Sok1', 'Sok2', 'Sok3', 'Sok4', 'Sok5'],
      f'with Tag and Uj in the group and Higgsbozon Lightchaser invited before, mass invite invited {gm2.invites()}')

# a third session, ungrouped: nobody answers the 4 invites; once they run out (2 minutes) the next 4 go, none twice
gm3 = Client('Gm', 0, 4)
one = gm3.event()
gm3.save(one.id, ONE)
gm3.offline('Sok6')
gm3.open_roster(one.id)
gm3.click('KodoTimesRaidRosterInviteAll')
gm3.g.Advance(60)
check(len(gm3.invites()) == 4, f'unanswered, more than 4 invites went within a minute: {gm3.invites()}')
gm3.g.Advance(70)
check(len(gm3.invites()) == 8 and len(set(gm3.invites())) == 8,
      f'after the open invites ran out the rest did not go (once each): {gm3.invites()}')

# ---------------------------------------------------------------------------------------------------------------
# nothing to chat, no record changed, no roster or signup on the wire
net.run(5)
check(len(gm.g.chatSent) == chat0 and len(gm2.g.chatSent) == 0, 'the invites wrote to chat')
check(len(gm.g.printed) == printed0, f'the invites printed: {list(gm.g.printed.values())[printed0:]}')
check(gm.digest() == before, 'the invites changed a record')
check(len([s for s in gm.sent() if 'roster' in s.msg or 'signup' in s.msg]) == roster_sent0,
      'the invites sent a roster or signup record')

# ---------------------------------------------------------------------------------------------------------------
# the docs: README.txt no longer says the roster never sets the game's group, describes the invites, has a manual test
# (with a two-part name) and a 0.16.0 changelog entry; README.md describes them
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
toc_version = re.search(r'^## Version:\s*(\S+)', (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8'), re.MULTILINE).group(1)
entry = re.search(r'^0\.16\.0:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in toc_version.split('.')) >= (0, 16, 0) and entry is not None
      and 'Mass invite' in entry.group(0) and 'A raid invite' in entry.group(0),
      f'README.txt has no 0.16.0 changelog entry for the invites (version {toc_version})')
check('raidcsoportot nem állítja' not in readme and 'raidcsoportot nem\n' not in readme,
      'README.txt still says the roster never sets the game\'s group')
desc = readme.split('KÉZI TESZTEK')[0]
check('Meghívás (0.16.0' in desc and 'Mentsd el előbb a rostert' in desc, 'README.txt\'s Roster part does not describe the invites')
manual = readme.split('KÉZI TESZTEK')[1] if 'KÉZI TESZTEK' in readme else ''
check('Meghívás a rosterből (0.16.0' in manual and 'kétrészes' in manual.split('Meghívás a rosterből')[1][:1500],
      'README.txt has no manual test of the invites with a two-part name')
md = (root / 'README.md').read_text(encoding='utf-8')
check('Meghívás a rosterből (0.16.0)' in md and 'nem állítja a játékbeli raidcsoportot' not in md,
      'README.md does not describe the invites')

if failures:
    print('FAIL:')
    for f in failures:
        print('  ' + f)
    sys.exit(1)
print('PASS: an officer\'s Invite invites the selected online, ungrouped team member once by the roster\'s name (a two-part '
      'name whole), greyed out for the reserve and an offline player; Mass invite (1 raid) the teams only, A raid invite / '
      'B raid invite (2 raids) their own raid; offline, grouped and already invited players skipped; ungrouped 4 invites, '
      'with a second player in one convert-to-raid and the rest, unanswered the next 4 after 2 minutes; a member sees no '
      'button; greyed out with the reason (not leader or assistant, Mentsd el előbb a rostert, no saved roster, no invite call; InviteUnit alone works); '
      'slots show Bent / Invite elküldve / Offline / a refusal (short in a narrow box, whole on hover); nothing to chat, '
      'no record changed; README.txt (no "never sets the group", 0.16.0 entry, manual test) and README.md')
