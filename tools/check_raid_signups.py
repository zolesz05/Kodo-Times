"""Check the Raid Management signups (0.11.1): several clients in Lua 5.1 with a stub WoW API and a guild channel.

A member signs up from the signup bar under Áttekintés (Jelentkezem / Talán / Nem jövök with a role and a note; name,
class and level filled in) and the signup goes out as a REC; up to the deadline it can be changed and withdrawn, and
there is one record per player and event. After the deadline, or when the event is not SignupsOpen, the bar is greyed
out and says why. A signup from the guild for someone else, under someone else's id, dated after the deadline, to a
closed event, or a signup tombstone is dropped (one to an unknown event waits for it: 0.16.2 below). The Jelentkezők tab counts everyone but the Withdrawn and
lists them last, under a "Lejelentkezett" header and greyed out in every cell (0.12.4); its role summary (and
Áttekintés' Roster állapot) counts Attending and Tentative per Tank / Gyógyító / DPS against the targets (DPS = melee
+ ranged). More Attending signups than the size are taken, and nobody is put on a roster.
0.12.3: an officer types a guild member's name on the Jelentkezők tab, picks a role and a status and adds (or changes)
the member's signup; every client takes it (one that syncs after Lezárás too), it is in the list and the role summary,
and the member changes it later as their own. Members see no add panel; their signup for someone else is still dropped,
as is an officer's for someone outside the guild, and nothing is added to a closed event.
0.12.5: only a level 60 character signs up. At level 59 every control of the bar is greyed out with "Csak 60-as
karakter jelentkezhet." (a closed event or a passed deadline still says that instead) and Submit refuses every status;
at 60 it works as before. A level 59 signup from the guild is taken and listed grey with the level now, but Jelentkezők
(N), the role summaries and the buff sources leave it out until the guild roster says 60 (then it counts, unchanged).
0.12.6: every signup picks a talent spec of the player's class: the bar's Spec menu (our class's specs, "Spec: –" until
one is picked, starting from the shown event's signup) and the officer's spec icons (the typed member's class, starting
from their signup's spec). It is saved as given and synced; a spec of another class is refused and dropped, a signup
without one (older clients) is valid. The Jelentkezők list shows the spec's icon before the name, greyed when withdrawn.
0.12.11: a 10-player event of 2 raids (one signup for both) counts on Jelentkezők and in Roster állapot against 20,
with the role targets (per raid) twice.
0.15.0: a published Warsong Gulch event reaches a member (Közelgő raidek), who signs up as Gyógyító or DPS from a role
list without Tank; a Tank signup is refused locally and dropped from the guild; level 59 is refused; no Tank in the
role summaries or the officer's add panel; a Tank signup from before an event became a battleground does not count.
0.15.1: data.leftAt (server time): Withdrawn and Declined set it when they start leaving, every later save keeps it
(back to Attending too), an officer's Nem jön on Jelentkezők sets it; only a positive number validates, a signup without
one (an older client) is valid and taken, and the next save of an updated client dates its leaving by its ts.
0.16.2: a signup from the guild for an event this client has no record of is set aside (not stored, not counted as
dropped, counted as held); once the event arrives it is judged by the same rules (an honest one is listed on
Jelentkezők, one in someone else's name or past the deadline is dropped), and one whose event still has not come when
the next full sync ends is dropped. RaidAdmin.lua's re-registered signup type keeps the waitsFor hook.
0.16.3: data.joinedAt (server time): a new Jön / Talán (ours, an officer's add) sets it to the save time; a note, role
or spec change and Jön <-> Talán keep it; Visszavonta / Nem jön and back sets a later one (the last number); only a
positive number validates, a signup without one (an older client) is taken and numbered by its last save. S.JoinOrder
numbers the counted Jön / Talán signups 1, 2, 3 the same on every client (no number for Nem jön, Visszavonta or level
59); the list's "#" column shows it (empty on the header and unnumbered rows), the join time on hover (UI.FormatWhen),
and its "#" header toggles the list into signup order and back, the Lejelentkezett block last in both.
0.17.1: Szijas Witchking (rank 5) and Szijas Saruman (rank 4) in the roster, the Witchking client's UnitName only
"Szijas": his signup is saved as "Szijas Witchking" and another client stores and lists it; when the two cannot be told
apart, Jelentkezem stores and sends nothing and the bar shows the reason.
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_signups.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_signups.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def assigned(script, name):
    return next(node.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = assigned('check_volume.py', 'STUBS').value
RAID_STUBS = assigned('check_raid_data.py', 'RAID_STUBS').value
# the English words check_raid_data.py looks for on the window
ENGLISH = re.compile(assigned('check_raid_data.py', 'ENGLISH').args[0].value)
# font strings remember their colour and font; class colours as in the game
EXTRA = r'''
RAID_CLASS_COLORS = { MAGE = { r = 0.25, g = 0.78, b = 0.92 }, WARRIOR = { r = 0.78, g = 0.61, b = 0.43 } }
local createFrame = CreateFrame
function CreateFrame(...)
    local f = createFrame(...)
    local createFontString = f.CreateFontString
    f.CreateFontString = function(self, ...)
        local fs = createFontString(self, ...)
        fs.SetTextColor = function(s, r, g, b) s.__color = { r, g, b } end
        fs.SetFont = function(s, path, size) s.__font = path s.__size = size return true end
        fs.GetFont = function(s) return s.__font end
        return fs
    end
    return f
end
function Color(fs) local c = fs.__color or {} return c[1], c[2], c[3] end
-- the guild roster with level and class (GetGuildRosterInfo's 4th and 11th value), as tools/check_raid_roster.py
function GetGuildRosterInfo(i)
    local m = roster[i]
    if m then return m[1], "Rang", m[2], m[4], "Class", "Zone", "", "", true, 0, m[3] end
end
'''
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
ROSTER = [('Gm-Forever', 0), ('Tiszt-Forever', 1), ('Tag-Forever', 4), ('Uj-Forever', 4)] + \
         [(f'Sok{i}-Forever', 4) for i in range(1, 13)] + [('Kicsi-Forever', 4), ('Higgsbozon Lightchaser-Forever', 4)]
# class and level in the guild roster (0.12.3: an officer-added signup takes them from there; 0.12.5: whose signup
# counts is decided by this level, so the members of the checks above the 0.12.5 one are 60)
ROSTER_CLASS = {'Uj-Forever': ('MAGE', 60), 'Sok7-Forever': ('WARRIOR', 60), 'Sok8-Forever': ('PRIEST', 60),
                'Kicsi-Forever': ('WARRIOR', 59), 'Higgsbozon Lightchaser-Forever': ('PRIEST', 59)}
BASE = 1765000000
START = BASE + 3 * 86400
DEADLINE = START - 3600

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
    def __init__(self, name, rank, seed, roster=None, classes=None):
        self.name, self.online = name, True
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(RAID_STUBS)
        self.lua.execute(EXTRA)
        self.lua.execute(f'math.randomseed({seed})')
        self.g = self.lua.globals()
        self.g.myName, self.g.rankIndex = name, rank
        classes = ROSTER_CLASS if classes is None else classes
        self.g.SetRoster(to_lua(self.lua, [[n, r, *classes.get(n, ())] for n, r in (roster or ROSTER)]))
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS
        self.S = self.ns.RaidSignups
        self.read = 0

    def sent(self):
        return list(self.g.sent.values())

    def event(self, **kw):
        data = {'name': 'Hyjal este', 'raid': 'hyjal', 'size': 20, 'start': START, 'deadline': DEADLINE,
                'targets': {'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7}, 'desc': '', 'status': 'SignupsOpen'}
        data.update(kw)
        rec, errs = self.g.Try(self.ns.Raid.Save, 'event', None, to_lua(self.lua, data), None)
        return rec

    def submit(self, eid, status, role=None, note=None, spec=None):
        return self.g.Try(self.S.Submit, eid, status, role, note, spec)

    def signups(self, eid):
        return list(self.S.ForEvent(eid).values())

    def mine(self, eid, player=None):
        return self.ns.Raid.Records()[f'signup:{eid}:{player or self.name}']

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

    def open_event(self, event_id):
        """The window open on this event's page (on the tab it had); returns the Áttekintés panel."""
        if not (self.g.KodoTimesRaidFrame and self.g.KodoTimesRaidFrame.IsShown(self.g.KodoTimesRaidFrame)):
            self.g.SlashCmdList.KODOTIMES('raid')
        row = next(r for r in self.g.KodoTimesRaidFrame.rows.values() if r.key == 'event:' + event_id)
        self.g.Click(row)
        return self.g.KodoTimesRaidFrame.eventPanels.overview

    def click(self, name):
        self.g.Click(self.g[name])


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
        while t < seconds - 1e-9:
            for c in self.clients:
                c.g.Advance(step)
            self.deliver()
            t += step


def bar_state(c):
    """The signup bar: its text and which of its controls can be used."""
    bar = c.g.KodoTimesRaidFrame.eventPanels.overview.bar
    usable = {name: c.g[name].__enabled is not False for name in (
        'KodoTimesRaidSignup_attend', 'KodoTimesRaidSignup_tentative', 'KodoTimesRaidSignup_decline',
        'KodoTimesRaidSignup_withdraw', 'KodoTimesRaidSignupRole', 'KodoTimesRaidSignupSpec', 'KodoTimesRaidSignupNote')}
    return bar.state.__text, usable


gm, tag, uj, tiszt = Client('Gm', 0, 1), Client('Tag', 4, 2), Client('Uj', 4, 3), Client('Tiszt', 4, 4)
net = Guild(gm, tag, uj, tiszt)
ev = gm.event()
net.run(2)
eid = ev.id
check(tag.ns.Raid.Get('event', eid) is not None, 'the member did not get the published event')

# ---------------------------------------------------------------------------------------------------------------
# AC1: a member signs up from the bar: Attending with a role and a note; the signup goes out as a REC
tag.lua.execute('texts = {}')
ov = tag.open_event(eid)
text, usable = bar_state(tag)
check(text == 'Még nem jelentkeztél.' and all(usable[k] for k in usable if not k.endswith('withdraw'))
      and not usable['KodoTimesRaidSignup_withdraw'],
      f'before signing up the bar says {text!r}, usable {usable} (only Visszavonom should be greyed out)')
check(ov.bar.roleButton.label.__text == 'Szerep: DPS', f'the role starts as {ov.bar.roleButton.label.__text!r}')
tag.click('KodoTimesRaidSignupRole')
check(tag.g.KodoTimesRaidSignupRoleMenu.__shown, 'the Szerep button opens no list')
tag.click('KodoTimesRaidSignupRole_HEALER')
check(not tag.g.KodoTimesRaidSignupRoleMenu.__shown and ov.bar.roleButton.label.__text == 'Szerep: Gyógyító',
      'picking Gyógyító from the list did not set the role')
tag.g.KodoTimesRaidSignupNote.SetText(tag.g.KodoTimesRaidSignupNote, '  10 percet késem | bocs  ')
before = len(tag.sent())
tag.click('KodoTimesRaidSignup_attend')
rec = tag.mine(eid)
check(rec is not None and rec.v == 1 and rec.data.status == 'Attending' and rec.data.role == 'HEALER'
      and rec.data.note == '10 percet késem | bocs' and rec.data.player == 'Tag' and rec.data['class'] == 'MAGE'
      and rec.data.level == 60 and rec.data.event == eid and rec.author == 'Tag' and rec.id == f'{eid}:Tag',
      f'Jelentkezem stored {rec and dict(rec.data)}')
recs = [tag.ns.Raid.DecodeRecord(p[2:]) for p in tag.payloads(before) if p.startswith('R~')]
check(len(recs) == 1 and recs[0].type == 'signup' and recs[0].id == f'{eid}:Tag' and recs[0].data.role == 'HEALER'
      and recs[0].data.status == 'Attending', f'Jelentkezem sent {len(recs)} signup REC(s)')
check(all(s.chan == 'GUILD' for s in tag.sent()) and len(tag.g.chatSent) == 0, 'a signup went elsewhere than GUILD')
net.run(3)
for c in (gm, uj, tiszt):
    got = c.mine(eid, 'Tag')
    check(got is not None and got.data.status == 'Attending' and got.data.note == '10 percet késem | bocs',
          f'{c.name} did not take the signup')
text, usable = bar_state(tag)
check(text == 'Jelentkezésed: Jön · Gyógyító' and usable['KodoTimesRaidSignup_withdraw'],
      f'after signing up the bar says {text!r}, Visszavonom usable {usable["KodoTimesRaidSignup_withdraw"]}')

# Tentative and Declined, with their role and note
uj.open_event(eid)
uj.click('KodoTimesRaidSignupRole')
uj.click('KodoTimesRaidSignupRole_TANK')
uj.g.KodoTimesRaidSignupNote.SetText(uj.g.KodoTimesRaidSignupNote, 'ha odaérek')
uj.click('KodoTimesRaidSignup_tentative')
tiszt.open_event(eid)
tiszt.g.KodoTimesRaidSignupNote.SetText(tiszt.g.KodoTimesRaidSignupNote, 'nem érek rá')
tiszt.click('KodoTimesRaidSignup_decline')
net.run(3)
u, t = gm.mine(eid, 'Uj'), gm.mine(eid, 'Tiszt')
check(u is not None and u.data.status == 'Tentative' and u.data.role == 'TANK' and u.data.note == 'ha odaérek',
      f'Talán arrived as {u and dict(u.data)}')
check(t is not None and t.data.status == 'Declined' and t.data.role == 'DPS' and t.data.note == 'nem érek rá',
      f'Nem jövök arrived as {t and dict(t.data)}')

# ---------------------------------------------------------------------------------------------------------------
# AC2: up to the deadline the member changes role, note and status, and withdraws; one record per player and event
ov = tag.open_event(eid)
check(tag.g.KodoTimesRaidSignupNote.GetText(tag.g.KodoTimesRaidSignupNote) == '10 percet késem | bocs'
      and ov.bar.roleButton.label.__text == 'Szerep: Gyógyító', 'the bar does not start from the own signup')
tag.click('KodoTimesRaidSignupRole')
tag.click('KodoTimesRaidSignupRole_DPS')
tag.g.KodoTimesRaidSignupNote.SetText(tag.g.KodoTimesRaidSignupNote, 'mégis dps')
tag.click('KodoTimesRaidSignup_tentative')
net.run(3)
for c in (tag, gm, uj):
    got = c.mine(eid, 'Tag')
    check(got.v == 2 and got.base == 1 and got.data.status == 'Tentative' and got.data.role == 'DPS'
          and got.data.note == 'mégis dps', f'{c.name}: the change is v{got.v} {dict(got.data)}')
tag.click('KodoTimesRaidSignup_withdraw')
net.run(3)
for c in (tag, gm, uj):
    got = c.mine(eid, 'Tag')
    check(got.v == 3 and got.data.status == 'Withdrawn' and got.data.role == 'DPS',
          f'{c.name}: Visszavonom left v{got.v} {got.data.status}')
text, usable = bar_state(tag)
check(text == 'Jelentkezésed: Visszavonta · DPS' and not usable['KodoTimesRaidSignup_withdraw']
      and usable['KodoTimesRaidSignup_attend'], f'after withdrawing the bar says {text!r}, usable {usable}')
check(tag.submit(eid, 'Withdrawn')[0] is None, 'withdrawing twice made a new version')
tag.click('KodoTimesRaidSignup_attend')   # back again, still before the deadline
net.run(3)
for c in (tag, gm, uj, tiszt):
    mine = [r for r in c.signups(eid) if r.data.player == 'Tag']
    keys = [k for k in c.ns.Raid.Records().keys() if k.startswith('signup:') and k.endswith(':Tag')]
    check(len(mine) == 1 and len(keys) == 1 and mine[0].v == 4 and mine[0].data.status == 'Attending',
          f'{c.name}: Tag has {len(mine)} signup(s) for the event ({keys}), v{mine and mine[0].v}')

# ---------------------------------------------------------------------------------------------------------------
# AC4: the receiving clients drop a signup in someone else's name, under someone else's id, dated after the deadline,
# to an event that is not SignupsOpen, and a signup tombstone (0.16.2: one to an unknown event waits for it, see below)
draft = gm.event(name='Vázlat', status='Draft')
net.run(2)
forge = uj.lua.eval('''function(id, author, player, ev, ts, deleted)
    return { type = "signup", id = id, v = 9, base = 0, ts = ts, author = author, deleted = deleted or nil,
             data = not deleted and { event = ev, player = player, class = "MAGE", level = 10, role = "DPS",
                                      note = "hamis", status = "Attending" } or nil }
end''')
now = BASE + int(uj.g.now)
cases = [
    ('in Tag\'s name from Uj', f'{eid}:Tag', 'Uj', 'Tag', eid, now, False),
    ('Uj\'s own under Tag\'s id', f'{eid}:Tag', 'Uj', 'Uj', eid, now, False),
    ('dated after the deadline', f'{eid}:Uj', 'Uj', 'Uj', eid, DEADLINE + 1, False),
    ('to a draft event', f'{draft.id}:Uj', 'Uj', 'Uj', draft.id, now, False),
    ('a tombstone of Tag\'s signup', f'{eid}:Tag', 'Tag', 'Tag', eid, now, True),
    ('from someone outside the guild', f'{eid}:Idegen', 'Idegen', 'Idegen', eid, now, False),
]
for what, rid, author, player, event_id, ts, deleted in cases:
    before = {c.name: (c.ns.Raid.Records()[f'signup:{rid}'], c.ns.RaidSync.stats.dropped) for c in (gm, tag, tiszt)}
    uj.ns.RaidSync.Broadcast(forge(rid, author, player, event_id, ts, deleted))
    net.run(3)
    for c in (gm, tag, tiszt):
        old, dropped = before[c.name]
        cur = c.ns.Raid.Records()[f'signup:{rid}']
        same = (old is None and cur is None) or (old is not None and cur is not None and c.ns.Raid.Digest(old) == c.ns.Raid.Digest(cur))
        check(same and c.ns.RaidSync.stats.dropped == dropped + 1, f'{c.name} took a signup {what}')
# the same forger's honest signup, dated by the deadline, is taken: the drops above were about the rule broken
honest = forge(f'{eid}:Uj', 'Uj', 'Uj', eid, DEADLINE, False)
uj.ns.Raid.Merge(honest)   # as if Uj had written it: its own client keeps it too
uj.ns.RaidSync.Broadcast(honest)
net.run(3)
check(gm.mine(eid, 'Uj').v == 9 and gm.mine(eid, 'Uj').data.note == 'hamis', 'a signup dated at the deadline was dropped')
# and locally: no signup in someone else's name, nor to a draft
lua_rec, errs = tag.g.Try(tag.ns.Raid.Save, 'signup', f'{eid}:Uj', tag.lua.table_from(
    {'event': eid, 'player': 'Uj', 'role': 'DPS', 'status': 'Attending', 'note': ''}), None)
check(lua_rec is None, 'a client saved a signup in someone else\'s name')
check(gm.submit(draft.id, 'Attending', 'DPS', '')[0] is None, 'a signup to a draft was saved')

# ---------------------------------------------------------------------------------------------------------------
# AC5: the Jelentkezők tab: its title counts all but the Withdrawn; the role summary counts Attending and Tentative
# against the targets (DPS = melee + ranged), not Declined or Withdrawn. Áttekintés' Roster állapot counts the same.
# Now: Tag Attending DPS, Uj Attending DPS (the honest REC above), Tiszt Declined DPS; add Gm Tentative TANK and
# a withdrawn Sok1 (HEALER).
gm.submit(eid, 'Tentative', 'TANK', 'talán')
uj.submit(eid, 'Attending', 'HEALER', '')       # Uj changes to healer
sok = Client('Sok1', 4, 5)   # comes online later: gets the event and the signups from the guild
net.clients.append(sok)
sok.ns.RaidSync.Resync()
net.run(20)
check(sok.ns.Raid.Get('event', eid) is not None and len(sok.signups(eid)) == 4, 'the late client did not sync the signups')
sok.submit(eid, 'Attending', 'HEALER', '')
net.run(3)
sok.submit(eid, 'Withdrawn')
net.run(3)
for c in (gm, tag, sok):
    summary = c.S.RoleSummary(c.ns.Raid.Get('event', eid))
    got = {k: (summary[k].have, summary[k].want) for k in ('tank', 'healer', 'dps')}
    check(got == {'tank': (1, 2), 'healer': (1, 4), 'dps': (1, 14)} and summary.have == 3 and summary.size == 20
          and summary.tentative == 1 and c.S.Count(eid) == 4,
          f'{c.name}: role summary {got}, have {summary.have}, tentative {summary.tentative}, count {c.S.Count(eid)}')
tag.lua.execute('texts = {}')
ov = tag.open_event(eid)
tab = tag.g.KodoTimesRaidEventTab_signups
check(tab is not None and tab.label.__text == 'Jelentkezők (4)', f'the tab is titled {tab and tab.label.__text!r}')
check(ov.roster.cells.tank.count.__text == '1 / 2' and ov.roster.cells.healer.count.__text == '1 / 4'
      and ov.roster.cells.dps.count.__text == '1 / 14' and ov.roster.total.__text == '3 / 20',
      'Áttekintés\' Roster állapot does not count the signups: '
      + str([ov.roster.cells[k].count.__text for k in ('tank', 'healer', 'dps')] + [ov.roster.total.__text]))
# 0.12.1: each cell shows its role's icon; no target is met yet, so no check mark (one met: tools/check_raid_data.py)
icons = tag.ns.RaidUI.ICONS
check(all(ov.roster.cells[k].icon.__texture == icons[k] and not ov.roster.cells[k].check.__shown
          for k in ('tank', 'healer', 'dps')), 'a Roster állapot cell lacks its role icon or shows a check mark below its target')
tag.g.Click(tab)
panel = tag.g.KodoTimesRaidFrame.eventPanels.signups
check(panel is not None and panel.IsShown(panel) and not ov.IsShown(ov), 'the Jelentkezők tab does not open')
cells = {k: panel.summary.cells[k].__text for k in ('tank', 'healer', 'dps', 'total')}
check(cells == {'tank': 'Tank  1 / 2', 'healer': 'Gyógyító  1 / 4', 'dps': 'DPS  1 / 14', 'total': 'Összesen  3 / 20'}
      and panel.summary.maybe.__text == 'ebből talán: 1', f'the role summary shows {cells}, {panel.summary.maybe.__text!r}')
rows = [r for r in panel.list.rows.values() if r.__shown]
shown = [(r.name.__text, r.role.__text, r.status.__text, r.note.__text) for r in rows]
check(shown == [('Uj', 'Gyógyító', 'Jön', ''), ('Tag', 'DPS', 'Jön', 'mégis dps'), ('Gm', 'Tank', 'Talán', 'talán'),
                ('Tiszt', 'DPS', 'Nem jön', 'nem érek rá'), ('Lejelentkezett', '', '', ''),
                ('Sok1', 'Gyógyító', 'Visszavonta', '')],
      f'the list shows {shown}')
check(tag.g.Color(rows[1].name) == (0.25, 0.78, 0.92), f'the name is not in the class colour: {tag.g.Color(rows[1].name)}')
check(rows[1].level.__text == '60', 'the level is not listed')
# 0.12.4: the withdrawn are a section of their own: the "Lejelentkezett" header (label font, gold) after the active
# signups, and every cell of a withdrawn row in the muted colour, the name not in its class colour
COLS = ('name', 'level', 'role', 'status', 'note')
C = tag.ns.C
MUTED, TEXT, GOLD = (tuple(C[k].values()) for k in ('muted', 'text', 'goldSoft'))
CLASS = (0.25, 0.78, 0.92)


def colors(row):
    return {k: tag.g.Color(row[k]) for k in COLS}


def row_ok(row, active):
    """An active row: its name in the class colour, the rest in the text colour (the status in its own); a
    withdrawn one: every cell muted. Either way in the row font and size (bold 13), not the header's (label 12);
    FONT_LABEL is the same file as FONT_BODY_BOLD, so the size is what tells them apart."""
    got = colors(row)
    if row.name.__font != tag.ns.FONT_BODY_BOLD or row.name.__size != 13:
        return False
    if not active:
        return all(c == MUTED for c in got.values())
    return got['name'] == CLASS and all(got[k] == TEXT for k in ('level', 'role', 'note')) and got['status'] != MUTED


check(len(rows) == 6 and rows[4].name.__font == tag.ns.FONT_LABEL and rows[4].name.__size == 12
      and tag.g.Color(rows[4].name) == GOLD,
      'the Lejelentkezett header is not a gold label after the active rows')
check(len(rows) == 6 and rows[5].level.__text == '60' and row_ok(rows[5], False),
      f'the withdrawn row is not greyed out: {[colors(r) for r in rows[4:]]}')
check(all(row_ok(r, True) for r in rows[:4]), f'an active row is greyed out: {[colors(r) for r in rows[:4]]}')
check(tab.label.__text == 'Jelentkezők (4)', f'with the Lejelentkezett section the tab is titled {tab.label.__text!r}')
# Tiszt withdraws too: the header moves up a row, both withdrawn rows are grey, sorted as before
tiszt.submit(eid, 'Withdrawn')
net.run(3)
rows = [r for r in panel.list.rows.values() if r.__shown]
shown = [r.name.__text for r in rows]
check(shown == ['Uj', 'Tag', 'Gm', 'Lejelentkezett', 'Sok1', 'Tiszt'] and tab.label.__text == 'Jelentkezők (3)'
      and row_ok(rows[4], False) and row_ok(rows[5], False) and row_ok(rows[2], True),
      f'after a second withdrawal the list shows {shown}, titled {tab.label.__text!r}')
cells = {k: panel.summary.cells[k].__text for k in ('tank', 'healer', 'dps', 'total')}
check(cells == {'tank': 'Tank  1 / 2', 'healer': 'Gyógyító  1 / 4', 'dps': 'DPS  1 / 14', 'total': 'Összesen  3 / 20'},
      f'a withdrawn (once Declined) signup changed the role summary: {cells}')
# both sign up again: no header, and the row frames that were the header or grey are back in the row font and colours
sok.submit(eid, 'Attending', 'HEALER', '')
tiszt.submit(eid, 'Declined', 'DPS', 'nem érek rá')
net.run(3)
rows = [r for r in panel.list.rows.values() if r.__shown]
shown = [(r.name.__text, r.status.__text) for r in rows]
check(shown == [('Sok1', 'Jön'), ('Uj', 'Jön'), ('Tag', 'Jön'), ('Gm', 'Talán'), ('Tiszt', 'Nem jön')]
      and all(row_ok(r, True) for r in rows), f'signed up again, the list shows {shown}: {[colors(r) for r in rows]}')
sok.submit(eid, 'Withdrawn')   # back to the state the checks below start from
net.run(3)
rows = [r for r in panel.list.rows.values() if r.__shown]
# a "|" in a note is shown as typed
tag.submit(eid, 'Attending', 'DPS', 'a | b')
net.run(1)
check(rows[1].note.__text == 'a || b', f'a note with "|" shows {rows[1].note.__text!r}')
on_screen = [t for t in tag.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t)})
check(not english, f'English words on the signup bar or the Jelentkezők tab: {english}')

# ---------------------------------------------------------------------------------------------------------------
# AC6: more Attending signups than the size are all taken, and nobody is put on a roster
small = gm.event(name='Barrow', raid='barrow', size=10, targets={'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3})
net.run(2)
before = {k: tag.ns.Raid.Digest(r) for k, r in tag.ns.Raid.Records().items() if not k.startswith('signup:')}
for i in range(1, 13):
    sok.g.myName = f'Sok{i}'
    rec, errs = sok.submit(small.id, 'Attending', 'DPS', '')
    check(rec is not None, f'signup {i} of 12 to a 10-player event was refused: {errs and dict(errs)}')
net.run(30)
for c in (tag, gm):
    att = [r for r in c.signups(small.id) if r.data.status == 'Attending']
    summary = c.S.RoleSummary(c.ns.Raid.Get('event', small.id))
    check(len(att) == 12 and summary.have == 12 and summary.dps.have == 12 and summary.dps.want == 5,
          f'{c.name}: {len(att)} Attending of 12, summary {summary.have} (dps {summary.dps.have} / {summary.dps.want})')
after = {k: tag.ns.Raid.Digest(r) for k, r in tag.ns.Raid.Records().items() if not k.startswith('signup:')}
check(after == before, 'signing up changed or added a record other than signups (a roster?)')
check({r.type for r in tag.ns.Raid.Records().values()} == {'event', 'signup'}, 'a record type other than event/signup')
check(tag.ns.Raid.Get('event', small.id).data.roster is None and tag.ns.Raid.Get('event', small.id).v == 1,
      'the event got a roster')

# 0.12.11 (#51): a 10-player event of 2 raids is signed up to once; its Jelentkezők summary and Roster állapot count
# against 20, the role targets (per raid) twice
two = gm.event(name='Két Barrow', raid='barrow', size=10, raids=2, start=START + 3600,
               targets={'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3})
check(two is not None, 'a 10-player event of 2 raids was not saved')
net.run(3)
tag.submit(two.id, 'Attending', 'TANK', '')
uj.submit(two.id, 'Tentative', 'HEALER', '')
net.run(3)
for c in (gm, tag):
    summary = c.S.RoleSummary(c.ns.Raid.Get('event', two.id))
    got = {k: (summary[k].have, summary[k].want) for k in ('tank', 'healer', 'dps')}
    check(got == {'tank': (1, 4), 'healer': (1, 6), 'dps': (0, 10)} and summary.have == 2 and summary.size == 20,
          f'{c.name}: the summary of 10 x 2 is {got}, {summary.have} / {summary.size}')
ov = tag.open_event(two.id)
tag.click('KodoTimesRaidEventTab_overview')
check(ov.roster.total.__text == '2 / 20' and ov.roster.cells.tank.count.__text == '1 / 4',
      f'Roster állapot of 10 x 2 without a roster: {ov.roster.total.__text}, {ov.roster.cells.tank.count.__text}')
tag.click('KodoTimesRaidEventTab_signups')
panel = tag.g.KodoTimesRaidFrame.eventPanels.signups
cells = {k: panel.summary.cells[k].__text for k in ('tank', 'healer', 'dps', 'total')}
check(cells == {'tank': 'Tank  1 / 4', 'healer': 'Gyógyító  1 / 6', 'dps': 'DPS  0 / 10', 'total': 'Összesen  2 / 20'},
      f'the Jelentkezők summary of 10 x 2 shows {cells}')

# ---------------------------------------------------------------------------------------------------------------
# 0.12.3 (#37): an officer types a guild member's name on the Jelentkezők tab, picks a role and a status, Hozzáadás:
# the signup is saved in the member's name, goes to the guild and every client takes it; the member is in the list and
# the role summary, and can change it later as their own. A member's forged signup for someone else is still dropped,
# and nothing is added to a closed event (a late client keeps what was added while it was open).
oev = gm.event(name='Officer teszt')
net.run(2)
oid = oev.id


def signups_tab(c, event_id):
    c.open_event(event_id)
    c.g.Click(c.g.KodoTimesRaidEventTab_signups)
    return c.g.KodoTimesRaidFrame.eventPanels.signups


def add_state(c):
    """The officer's add panel: shown, its message and which of its controls can be used."""
    add = c.g.KodoTimesRaidFrame.eventPanels.signups.add
    names = ['KodoTimesRaidSignupAddName', 'KodoTimesRaidSignupAdd'] + \
        [f'KodoTimesRaidSignupAddRole_{r}' for r in ('TANK', 'HEALER', 'DPS')] + \
        [f'KodoTimesRaidSignupAddStatus_{s}' for s in ('Attending', 'Tentative', 'Declined')] + \
        [f'KodoTimesRaidSignupAddSpec{i}' for i in (1, 2, 3)]
    return add.__shown, add.msg.__text, {n: c.g[n].__enabled is not False for n in names}


def add_via_tab(c, name, role, status):
    c.g.KodoTimesRaidSignupAddName.SetText(c.g.KodoTimesRaidSignupAddName, name)
    c.click(f'KodoTimesRaidSignupAddRole_{role}')
    c.click(f'KodoTimesRaidSignupAddStatus_{status}')
    c.click('KodoTimesRaidSignupAdd')


# a member sees no add panel, and the list keeps its 12 rows
panel = signups_tab(tag, oid)
check(not panel.add.__shown and panel.list.visible == 12, 'a member sees the officer\'s add panel on Jelentkezők')
# the Guild Master (rank 0, always an officer) does, every control usable on an open event
gm.lua.execute('texts = {}')
panel = signups_tab(gm, oid)
shown, msg, usable = add_state(gm)
check(shown and msg == '' and all(usable.values()) and panel.list.visible == 9,
      f'the officer\'s add panel: shown {shown}, message {msg!r}, usable {usable}, rows {panel.list.visible}')
check(gm.g.KodoTimesRaidSignupAddRole_DPS.label.__text == 'DPS'
      and gm.g.KodoTimesRaidSignupAddStatus_Attending.label.__text == 'Jön'
      and gm.g.KodoTimesRaidSignupAddStatus_Tentative.label.__text == 'Talán'
      and gm.g.KodoTimesRaidSignupAddStatus_Declined.label.__text == 'Nem jön'
      and gm.g.KodoTimesRaidSignupAdd.label.__text == 'Hozzáadás', 'the add panel\'s buttons are not labelled as designed')
# an empty or unknown name: refused, nothing sent
before = len(gm.sent())
add_via_tab(gm, '   ', 'TANK', 'Attending')
check(add_state(gm)[1] == 'Írj be egy nevet.', f'an empty name says {add_state(gm)[1]!r}')
add_via_tab(gm, 'Idegen', 'TANK', 'Attending')
check(add_state(gm)[1] == 'Idegen nem guildtag.' and len(gm.sent()) == before
      and gm.ns.Raid.Records()[f'signup:{oid}:Idegen'] is None, f'a name outside the guild says {add_state(gm)[1]!r}')
# Uj (typed in lower case) as Talán, Tank: saved in Uj's name, class and level from the guild roster, sent as a REC
add_via_tab(gm, 'uj', 'TANK', 'Tentative')
rec = gm.mine(oid, 'Uj')
check(rec is not None and rec.v == 1 and rec.author == 'Gm' and rec.id == f'{oid}:Uj' and rec.data.player == 'Uj'
      and rec.data.role == 'TANK' and rec.data.status == 'Tentative' and rec.data['class'] == 'MAGE'
      and rec.data.level == 60 and rec.data.note == '', f'Hozzáadás stored {rec and dict(rec.data)}')
check(add_state(gm)[1] == 'Mentve: Uj · Talán · Tank' and gm.g.KodoTimesRaidSignupAddName.GetText(
      gm.g.KodoTimesRaidSignupAddName) == '', f'after Hozzáadás the panel says {add_state(gm)[1]!r}')
recs = [gm.ns.Raid.DecodeRecord(p[2:]) for p in gm.payloads(before) if p.startswith('R~')]
check(len(recs) == 1 and recs[0].type == 'signup' and recs[0].id == f'{oid}:Uj' and recs[0].author == 'Gm',
      f'Hozzáadás sent {len(recs)} signup REC(s)')
# Sok7 as Jön, DPS
add_via_tab(gm, 'Sok7', 'DPS', 'Attending')
dropped = {c.name: c.ns.RaidSync.stats.dropped for c in (tag, uj, tiszt)}
net.run(3)
for c in (tag, uj, tiszt):
    u, s7 = c.mine(oid, 'Uj'), c.mine(oid, 'Sok7')
    check(u is not None and u.author == 'Gm' and u.data.status == 'Tentative' and u.data.role == 'TANK'
          and s7 is not None and s7.data.status == 'Attending' and s7.data.role == 'DPS'
          and s7.data['class'] == 'WARRIOR' and s7.data.level == 60
          and c.ns.RaidSync.stats.dropped == dropped[c.name], f'{c.name} did not take the officer-added signups')
    summary = c.S.RoleSummary(c.ns.Raid.Get('event', oid))
    check(summary.tank.have == 1 and summary.dps.have == 1 and summary.have == 2 and summary.tentative == 1
          and c.S.Count(oid) == 2, f'{c.name}: the role summary does not count the officer-added signups')
# on a member's client: in the list (class colour, level) and the role summary, the tab titled Jelentkezők (2)
panel = signups_tab(tag, oid)
rows = [(r.name.__text, r.level.__text, r.role.__text, r.status.__text) for r in panel.list.rows.values() if r.__shown]
check(rows == [('Sok7', '60', 'DPS', 'Jön'), ('Uj', '60', 'Tank', 'Talán')], f'the member\'s list shows {rows}')
cells = {k: panel.summary.cells[k].__text for k in ('tank', 'healer', 'dps', 'total')}
check(cells == {'tank': 'Tank  1 / 2', 'healer': 'Gyógyító  0 / 4', 'dps': 'DPS  1 / 14', 'total': 'Összesen  2 / 20'},
      f'the member\'s role summary shows {cells}')
check(tag.g.KodoTimesRaidEventTab_signups.label.__text == 'Jelentkezők (2)',
      f'the tab is titled {tag.g.KodoTimesRaidEventTab_signups.label.__text!r}')
# the officer changes it: the same record, a new version (the role picked stays Tank)
signups_tab(gm, oid)
add_via_tab(gm, 'Uj', 'TANK', 'Attending')
net.run(3)
for c in (gm, tag, uj):
    u = c.mine(oid, 'Uj')
    keys = [k for k in c.ns.Raid.Records().keys() if k.startswith(f'signup:{oid}:')]
    check(u.v == 2 and u.base == 1 and u.data.status == 'Attending' and u.data.role == 'TANK' and len(keys) == 2,
          f'{c.name}: the officer\'s change is v{u.v} {dict(u.data)}, {len(keys)} signups')
# the member sees it as their own signup on the bar, and changes it there
uj.open_event(oid)
uj.g.Click(uj.g.KodoTimesRaidEventTab_overview)
text, _ = bar_state(uj)
check(text == 'Jelentkezésed: Jön · Tank', f'the member\'s bar says {text!r} for the signup an officer added')
uj.g.KodoTimesRaidSignupNote.SetText(uj.g.KodoTimesRaidSignupNote, 'csak 22-ig')
uj.click('KodoTimesRaidSignup_decline')
net.run(3)
for c in (gm, tag, tiszt):
    u = c.mine(oid, 'Uj')
    check(u.v == 3 and u.author == 'Uj' and u.data.status == 'Declined' and u.data.role == 'TANK'
          and u.data.note == 'csak 22-ig', f'{c.name}: the member\'s own change is v{u.v} {dict(u.data)}')
# a rank the Guild Master ticks as officer adds too, and every client takes it
tiszt.g.rankIndex = 1   # Tiszt is rank 1 in the roster; its client has said 4 so far (a plain member above)
gm.ns.RaidAdmin.SetOfficerRanks(gm.lua.table_from([1]))
net.run(3)
check(tiszt.ns.Raid.CanOfficer(), 'rank 1 did not become an officer')
rec, errs = tiszt.g.Try(tiszt.S.SubmitFor, oid, 'Sok8', 'Tentative', 'HEALER', None)
net.run(3)
for c in (gm, tag, uj):
    s8 = c.mine(oid, 'Sok8')
    check(s8 is not None and s8.author == 'Tiszt' and s8.data.status == 'Tentative' and s8.data.role == 'HEALER',
          f'{c.name} did not take the signup a rank 1 officer added ({errs and dict(errs)})')
# a member still cannot: not locally, and a forged REC is dropped everywhere
rec, errs = tag.g.Try(tag.S.SubmitFor, oid, 'Sok9', 'Attending', 'DPS', None)
check(rec is None and dict(errs.items()) == {'_': 'Ehhez nincs jogosultságod.'}, 'a member added someone else\'s signup')
rec, errs = tag.g.Try(tag.ns.Raid.Save, 'signup', f'{oid}:Sok9', tag.lua.table_from(
    {'event': oid, 'player': 'Sok9', 'role': 'DPS', 'status': 'Attending', 'note': ''}), None)
check(rec is None, 'a member saved a signup in someone else\'s name')
# (forge is a function of Uj's client: the RECs below go out from there, whoever they name as author)
forged = forge(f'{oid}:Sok9', 'Tag', 'Sok9', oid, BASE + int(uj.g.now), False)
before = {c.name: c.ns.RaidSync.stats.dropped for c in (gm, tag, tiszt)}
uj.ns.RaidSync.Broadcast(forged)
net.run(3)
for c in (gm, tag, tiszt):
    check(c.ns.Raid.Records()[f'signup:{oid}:Sok9'] is None and c.ns.RaidSync.stats.dropped == before[c.name] + 1,
          f'{c.name} took a member\'s signup for someone else')
# an officer's signup for someone outside the guild is dropped too
forged = forge(f'{oid}:Idegen', 'Gm', 'Idegen', oid, BASE + int(uj.g.now), False)
before = {c.name: c.ns.RaidSync.stats.dropped for c in (gm, tag, tiszt)}
uj.ns.RaidSync.Broadcast(forged)
net.run(3)
for c in (gm, tag, tiszt):
    check(c.ns.Raid.Records()[f'signup:{oid}:Idegen'] is None and c.ns.RaidSync.stats.dropped == before[c.name] + 1,
          f'{c.name} took an officer\'s signup for someone outside the guild')
# closed: the add panel is greyed out and says why, and nothing is added
check(gm.ns.RaidAdmin.SetStatus(oid, 'SignupsClosed') is not None, 'Lezárás failed')
net.run(3)
panel = signups_tab(gm, oid)
shown, msg, usable = add_state(gm)
check(shown and msg == 'A jelentkezés lezárva' and not any(usable.values()),
      f'on a closed event the add panel says {msg!r}, usable {usable}')
before = len(gm.sent())
gm.g.KodoTimesRaidSignupAddName.SetText(gm.g.KodoTimesRaidSignupAddName, 'Sok10')
gm.click('KodoTimesRaidSignupAdd')
rec, errs = gm.g.Try(gm.S.SubmitFor, oid, 'Sok10', 'Attending', 'DPS', None)
check(rec is None and dict(errs.items()) == {'_': 'A jelentkezés lezárva'} and len(gm.sent()) == before
      and gm.ns.Raid.Records()[f'signup:{oid}:Sok10'] is None, 'an officer added a signup to a closed event')
# a client that syncs after Lezárás keeps the signups officers added while it was open
late = Client('Sok2', 4, 6)
net.clients.append(late)
late.ns.RaidSync.Resync()
net.run(40)
s7, s8 = late.mine(oid, 'Sok7'), late.mine(oid, 'Sok8')
check(late.ns.Raid.Get('event', oid).data.status == 'SignupsClosed' and s7 is not None and s7.author == 'Gm'
      and s8 is not None and s8.author == 'Tiszt' and late.S.Count(oid) == 3,
      f'the late client has {late.S.Count(oid)} signups of the closed event (Sok7 {s7 is not None}, Sok8 {s8 is not None})')
on_screen = [t for t in gm.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t)})
check(not english, f'English words on the officer\'s Jelentkezők tab: {english}')
net.clients.remove(late)

# ---------------------------------------------------------------------------------------------------------------
# 0.12.5 (#39): a raid is for level 60 characters. Below 60 the signup bar is greyed out with the reason and S.Submit
# refuses every status; a signup of a player below 60 from the guild (an older client sent it) is taken and listed
# grey with the level now, but Jelentkezők (N), the role summaries and the buffs leave it out until the guild roster
# says 60, without a new signup.
LOW = 'Csak 60-as karakter jelentkezhet.'
lev = gm.event(name='Szint teszt')
net.run(2)
lid = lev.id
gm.submit(lid, 'Attending', 'TANK', '')
kicsi = Client('Kicsi', 4, 7)
kicsi.g.myLevel = 59
net.clients.append(kicsi)
kicsi.ns.RaidSync.Resync()
net.run(40)
check(kicsi.ns.Raid.Get('event', lid) is not None and kicsi.mine(lid, 'Gm') is not None,
      'the level 59 client did not sync the event and its signups')
# the rule: 60 and above may, below it or unknown may not
S = gm.S
check(S.LEVEL_MIN == 60 and S.LevelReason(59) == LOW and S.LevelReason(60) is None and S.LevelReason(70) is None
      and S.LevelReason(None) == LOW, f'LevelReason: 59 {S.LevelReason(59)!r}, 60 {S.LevelReason(60)!r}, '
      f'nil {S.LevelReason(None)!r}')
# the level now: ours from the game, a guild member's from the guild roster (two-part names too), else the one saved
def level_of(c, player, saved):
    return c.S.LevelOf(c.lua.table_from({'data': c.lua.table_from({'player': player, 'level': saved})}))
check(level_of(gm, 'Gm', 10) == 60, f'our own level is {level_of(gm, "Gm", 10)}, not the game\'s 60')
gm.g.myLevel = 59
check(level_of(gm, 'Gm', 60) == 59, f'our own level is {level_of(gm, "Gm", 60)}, not the game\'s 59')
gm.g.myLevel = None
check(level_of(gm, 'Kicsi', 60) == 59 and level_of(gm, 'Higgsbozon Lightchaser', 60) == 59,
      f'a guild member\'s level is {level_of(gm, "Kicsi", 60)} / {level_of(gm, "Higgsbozon Lightchaser", 60)}, not the '
      f'guild roster\'s 59')
check(level_of(gm, 'Tag', 60) == 60 and level_of(gm, 'Idegen', 42) == 42 and level_of(gm, 'Idegen', None) is None,
      'without a level in the game or the guild roster the saved one does not decide')
# the bar of a level 59 character: every control greyed out, the reason shown
kicsi.lua.execute('texts = {}')
kicsi.open_event(lid)
text, usable = bar_state(kicsi)
check(text == LOW and not any(usable.values()), f'at level 59 the bar says {text!r}, usable {usable}')
check(kicsi.g.Color(kicsi.g.KodoTimesRaidFrame.eventPanels.overview.bar.state) == tuple(kicsi.ns.C.kill.values())[:3],
      'the level reason is not in the kill colour')
before = len(kicsi.sent())
for b in ('attend', 'tentative', 'decline', 'withdraw'):
    kicsi.click('KodoTimesRaidSignup_' + b)
for status in ('Attending', 'Tentative', 'Declined', 'Withdrawn'):
    rec, errs = kicsi.submit(lid, status, 'DPS', '')
    check(rec is None and errs is not None and dict(errs.items()) == {'_': LOW},
          f'at level 59 Submit({status}) gave {rec is not None}, {errs and dict(errs.items())}')
check(len(kicsi.sent()) == before and kicsi.mine(lid) is None, 'at level 59 a signup was saved or sent')
# closed or past the deadline: the event's reason comes first (the deadline: AC3 below)
kicsi.lua.execute(f'NS.Raid.Get("event", "{lid}").data.status = "SignupsClosed"')
kicsi.ns.RaidUI.Refresh()
text, usable = bar_state(kicsi)
check(text == 'A jelentkezés lezárva' and not any(usable.values()), f'closed, at level 59 the bar says {text!r}')
kicsi.lua.execute(f'NS.Raid.Get("event", "{lid}").data.status = "SignupsOpen"')
kicsi.ns.RaidUI.Refresh()
# a signup at level 59 from an older client: every client takes it, it is listed grey with the level now
dropped = {c.name: c.ns.RaidSync.stats.dropped for c in (gm, tag)}
rec, errs = kicsi.g.Try(kicsi.ns.Raid.Save, 'signup', f'{lid}:Kicsi', to_lua(kicsi.lua, {
    'event': lid, 'player': 'Kicsi', 'class': 'WARRIOR', 'level': 59, 'role': 'DPS', 'status': 'Attending', 'note': ''}),
    None)
check(rec is not None, f'the older client\'s level 59 signup was not saved: {errs and dict(errs.items())}')
net.run(3)
MUTED = tuple(gm.ns.C.muted.values())[:3]


def counted(c):
    """What the event's signups count on c: Jelentkezők (N), the role summary and the buff sources."""
    ev = c.ns.Raid.Get('event', lid)
    summary = c.S.RoleSummary(ev)
    sources, _ = c.ns.RaidBuffs.Sources(ev)
    return (c.S.Count(lid), (summary.tank.have, summary.healer.have, summary.dps.have, summary.have),
            sorted(p.name for p in sources.values()))


for c in (gm, tag):
    got = c.mine(lid, 'Kicsi')
    check(got is not None and got.data.level == 59 and c.ns.RaidSync.stats.dropped == dropped[c.name],
          f'{c.name} did not take the level 59 signup from the guild')
    check(counted(c) == (1, (1, 0, 0, 1), ['Gm']), f'{c.name}: a level 59 signup counts: {counted(c)}')
panel = signups_tab(gm, lid)
rows = {r.name.__text: r for r in panel.list.rows.values() if r.__shown}
low = rows.get('Kicsi')
check(low is not None and low.level.__text == '59' and all(
      gm.g.Color(low[k]) == MUTED for k in ('name', 'level', 'role', 'status', 'note')),
      f'the level 59 row is not all grey: {low and [gm.g.Color(low[k]) for k in ("name", "level", "role", "status", "note")]}')
check('Gm' in rows and gm.g.Color(rows['Gm'].status) == tuple(gm.ns.C.green.values())[:3]
      and gm.g.Color(rows['Gm'].name) != MUTED and gm.g.Color(rows['Gm'].role) != MUTED,
      'a level 60 row is grey')
check(gm.g.KodoTimesRaidEventTab_signups.label.__text == 'Jelentkezők (1)'
      and panel.summary.cells.total.__text == 'Összesen  1 / 20' and panel.summary.cells.dps.__text == 'DPS  0 / 14',
      f'the tab counts the level 59 signup: {gm.g.KodoTimesRaidEventTab_signups.label.__text!r}, '
      f'{panel.summary.cells.total.__text!r}')
ov = tag.open_event(lid)
tag.g.Click(tag.g.KodoTimesRaidEventTab_overview)
check(ov.roster.total.__text == '1 / 20', f'Áttekintés\' Roster állapot counts the level 59 signup: {ov.roster.total.__text}')
# the guild roster says 60: the same signup (no new one) counts everywhere, listed in colour with the level now
for c in (gm, tag):
    c.lua.execute('for _, m in ipairs(roster) do if m[1] == "Kicsi-Forever" then m[4] = 60 end end')
    c.ns.RaidRoster.ForgetGuild()
    check(c.mine(lid, 'Kicsi').v == 1 and counted(c) == (2, (1, 0, 1, 2), ['Gm', 'Kicsi']),
          f'{c.name}: at guild roster level 60 the signup does not count: {counted(c)}')
tag.ns.RaidUI.Refresh()
check(ov.roster.total.__text == '2 / 20', f'at level 60 Áttekintés\' Roster állapot shows {ov.roster.total.__text}')
gm.ns.RaidUI.Refresh()
rows = {r.name.__text: r for r in panel.list.rows.values() if r.__shown}
low = rows.get('Kicsi')
check(low is not None and low.level.__text == '60' and gm.g.Color(low.name) == (0.78, 0.61, 0.43)
      and gm.g.Color(low.status) == tuple(gm.ns.C.green.values())[:3] and gm.g.Color(low.role) != MUTED,
      f'at guild roster level 60 the row is {low and (low.level.__text, gm.g.Color(low.name), gm.g.Color(low.status))}')
check(gm.g.KodoTimesRaidEventTab_signups.label.__text == 'Jelentkezők (2)',
      f'at level 60 the tab is titled {gm.g.KodoTimesRaidEventTab_signups.label.__text!r}')
# at level 60 signing up, changing and withdrawing work as before
kicsi.g.myLevel = 60
lev60 = gm.event(name='Szint 60')
net.run(3)
kicsi.open_event(lev60.id)
text, usable = bar_state(kicsi)
check(text == 'Még nem jelentkeztél.' and all(usable[k] for k in usable if not k.endswith('withdraw')),
      f'at level 60 the bar says {text!r}, usable {usable}')
kicsi.click('KodoTimesRaidSignup_attend')
first = kicsi.mine(lev60.id)
rec, errs = kicsi.submit(lev60.id, 'Tentative', 'HEALER', 'késő')
second = kicsi.mine(lev60.id)
rec, errs = kicsi.submit(lev60.id, 'Withdrawn')
net.run(3)
got = gm.mine(lev60.id, 'Kicsi')
check(first is not None and first.v == 1 and first.data.status == 'Attending' and first.data.level == 60
      and second.v == 2 and second.data.role == 'HEALER' and second.data.note == 'késő'
      and got is not None and got.v == 3 and got.data.status == 'Withdrawn',
      f'at level 60 sign up / change / withdraw gave {first and first.v}, {second and second.v}, {got and dict(got.data)}')
text, usable = bar_state(kicsi)
check(text == 'Jelentkezésed: Visszavonta · Gyógyító' and usable['KodoTimesRaidSignup_attend'],
      f'at level 60 after withdrawing the bar says {text!r}')
kicsi.g.myLevel = 59
on_screen = [t for t in kicsi.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t)})
check(not english, f'English words on the level 59 bar: {english}')
kicsi.open_event(lid)
kicsi.g.Click(kicsi.g.KodoTimesRaidEventTab_overview)

# ---------------------------------------------------------------------------------------------------------------
# 0.12.6 (#42): every signup picks a talent spec of the player's class (the bar's Spec menu, the officer's spec icons);
# it is saved on the record as given (no carry-over from the old signup unless passed again) and the Jelentkezők list
# shows its icon before the name. A signup without one (older clients) is still valid; a spec of another class is not.
S = gm.S
SPEC_CLASSES = ('WARRIOR', 'PALADIN', 'HUNTER', 'ROGUE', 'PRIEST', 'SHAMAN', 'MAGE', 'WARLOCK', 'DRUID')
specs = {c: [(sp.id, sp.label, sp.icon) for sp in S.SPECS[c].values()] for c in SPEC_CLASSES}
check(set(S.SPECS.keys()) == set(SPEC_CLASSES) and all(len(v) == 3 for v in specs.values()),
      f'S.SPECS has {sorted(S.SPECS.keys())}, sizes {[len(v) for v in specs.values()]}')
check([i for i, _, _ in specs['PALADIN']] == ['HOLY', 'PROTECTION', 'RETRIBUTION']
      and [i for i, _, _ in specs['WARRIOR']] == ['ARMS', 'FURY', 'PROTECTION']
      and [i for i, _, _ in specs['PRIEST']] == ['DISCIPLINE', 'HOLY', 'SHADOW'], 'the Classic specs are not as designed')
bad = [(c, i, icon) for c, v in specs.items() for i, _, icon in v
       if not str(icon).startswith('Interface\\Icons\\') or str(icon).lower().startswith('interface\\addons\\')]
check(not bad, f'spec icons that are not game client Interface\\Icons textures: {bad}')
# 0.12.10 (#50): the labels are the English short forms raiders use, not Hungarian translations
SPEC_LABELS = {'WARRIOR': ['Arms', 'Fury', 'Prot'], 'PALADIN': ['Holy', 'Prot', 'Ret'], 'HUNTER': ['BM', 'MM', 'Surv'],
               'ROGUE': ['Assa', 'Combat', 'Sub'], 'PRIEST': ['Disc', 'Holy', 'Shadow'], 'SHAMAN': ['Ele', 'Enh', 'Resto'],
               'MAGE': ['Arcane', 'Fire', 'Frost'], 'WARLOCK': ['Affli', 'Demo', 'Destro'],
               'DRUID': ['Balance', 'Feral', 'Resto']}
labels = {c: [label for _, label, _ in v] for c, v in specs.items()}
check(labels == SPEC_LABELS, f'the spec labels are not the English short forms: {labels}')
check(all(S.SpecOf(c, i).label == label for c, v in specs.items() for i, label, _ in v),
      'S.SpecOf does not give the spec\'s label')
FROST, FIRE = S.SpecIcon('MAGE', 'FROST'), S.SpecIcon('MAGE', 'FIRE')
PROT_WARRIOR = S.SpecIcon('WARRIOR', 'PROTECTION')
check(FROST == 'Interface\\Icons\\Spell_Frost_FrostBolt02' and S.SpecIcon('PALADIN', 'HOLY') is not None
      and S.SpecIcon('MAGE', 'HOLY') is None and S.SpecIcon(None, 'FROST') is None and S.SpecIcon('MAGE', None) is None,
      f'SpecIcon: MAGE FROST {FROST!r}, MAGE HOLY {S.SpecIcon("MAGE", "HOLY")!r}')
# validation: no spec (an older client's signup) or one of the class's specs; a spec of another class, of no known
# class or not a string is refused. RaidAdmin's wrapped signup type keeps this validate.
base = {'event': 'e1', 'player': 'Tag', 'class': 'MAGE', 'level': 60, 'role': 'DPS', 'status': 'Attending', 'note': ''}
BAD_SPEC = 'Ez a spec nem ehhez a classhoz tartozik.'


def validate(c, **kw):
    errs = c.ns.Raid.Type('signup').validate(to_lua(c.lua, {**base, **kw}))
    return dict(errs.items()) if errs is not None else None


check(gm.lua.eval('NS.Raid.Type("signup").validate == NS.RaidSignups.Validate'), 'RaidAdmin\'s signup type does not keep RaidSignups\' validate')
check(validate(gm) is None and validate(gm, spec='FROST') is None and validate(gm, **{'class': 'PALADIN'}, spec='HOLY') is None,
      'a signup with no spec or with its class\'s spec is refused')
for what, kw in (('another class\'s spec', {'spec': 'HOLY'}), ('a spec of no known class', {'class': None, 'spec': 'FROST'}),
                 ('an unknown spec', {'spec': 'FAGY'}), ('a spec that is not a string', {'spec': 3})):
    check(validate(gm, **kw) == {'spec': BAD_SPEC}, f'{what} is not refused: {validate(gm, **kw)}')

sev = gm.event(name='Spec teszt')
net.run(2)
sid = sev.id
# the bar: "Spec: –" until a spec is picked from the menu of our class's specs (the stub's class: MAGE)
tag.g.Click(tag.g.KodoTimesRaidEventTab_overview)
ov = tag.open_event(sid)
bar = ov.bar
text, usable = bar_state(tag)
check(text == 'Még nem jelentkeztél.' and usable['KodoTimesRaidSignupSpec'], f'the Spec button is not usable: {usable}')
check(bar.specButton.label.__text == 'Spec: –' and not bar.specButton.icon.__shown and bar.spec is None,
      f'before picking, the Spec button says {bar.specButton.label.__text!r} (icon shown {bar.specButton.icon.__shown})')
tag.click('KodoTimesRaidSignupSpec')
menu = tag.g.KodoTimesRaidSignupSpecMenu
items = [(n, tag.g['KodoTimesRaidSignupSpec_' + n]) for n in ('ARCANE', 'FIRE', 'FROST')]
same = tag.lua.eval('function(a, b) return rawequal(a, b) end')   # a Lua table's identity (lupa wraps it anew)
check(menu.__shown and all(b is not None and same(b.__parent, menu) for _, b in items)
      and [b.label.__text for _, b in items] == ['Arcane', 'Fire', 'Frost']
      and [b.icon.__texture for _, b in items] == [S.SpecIcon('MAGE', n) for n, _ in items]
      and tag.g.KodoTimesRaidSignupSpec_HOLY is None, 'the Spec menu does not list the three mage specs with their icons')
tag.click('KodoTimesRaidSignupRole')
check(tag.g.KodoTimesRaidSignupRoleMenu.__shown and not menu.__shown, 'opening the role list did not close the spec list')
tag.click('KodoTimesRaidSignupSpec')
check(menu.__shown and not tag.g.KodoTimesRaidSignupRoleMenu.__shown, 'opening the spec list did not close the role list')
tag.click('KodoTimesRaidSignupSpec_FROST')
check(not menu.__shown and bar.spec == 'FROST' and bar.specButton.label.__text == 'Frost'
      and bar.specButton.icon.__shown and bar.specButton.icon.__texture == FROST,
      f'picking Frost set {bar.spec!r}, label {bar.specButton.label.__text!r}')
before = len(tag.sent())
tag.click('KodoTimesRaidSignup_attend')
rec = tag.mine(sid)
check(rec is not None and rec.data.spec == 'FROST' and rec.data['class'] == 'MAGE' and rec.data.status == 'Attending',
      f'Jelentkezem stored {rec and dict(rec.data)}')
recs = [tag.ns.Raid.DecodeRecord(p[2:]) for p in tag.payloads(before) if p.startswith('R~')]
check(len(recs) == 1 and recs[0].data.spec == 'FROST', 'the signup REC does not carry the spec')
net.run(3)
for c in (gm, uj, tiszt):
    got = c.mine(sid, 'Tag')
    check(got is not None and got.data.spec == 'FROST', f'{c.name} has Tag\'s signup as {got and dict(got.data)}')
# the form starts from the signup of the event shown: Frost here, none on an event signed up without a spec
check(bar.specButton.label.__text == 'Frost' and bar.spec == 'FROST', 'after saving, the bar lost the spec')
tag.open_event(eid)
check(tag.mine(eid).data.spec is None and bar.spec is None and bar.specButton.label.__text == 'Spec: –'
      and not bar.specButton.icon.__shown, f'on another event the bar keeps the spec {bar.spec!r}')
tag.open_event(sid)
check(bar.spec == 'FROST' and bar.specButton.label.__text == 'Frost', 'back on the event the bar does not show its spec')
# picked again on a change: Fire, Talán
tag.click('KodoTimesRaidSignupSpec')
tag.click('KodoTimesRaidSignupSpec_FIRE')
tag.click('KodoTimesRaidSignup_tentative')
rec = tag.mine(sid)
check(rec.v == 2 and rec.data.spec == 'FIRE' and rec.data.status == 'Tentative', f'Talán stored {dict(rec.data)}')
# saved as given: a signup without a spec has none, the old one is not carried over
rec, errs = tag.submit(sid, 'Declined', 'DPS', '')
check(rec is not None and rec.v == 3 and rec.data.spec is None, f'a signup without a spec kept {rec and rec.data.spec!r}')
check(bar.spec is None and bar.specButton.label.__text == 'Spec: –', 'the bar did not start from the signup\'s (no) spec')
rec, errs = tag.g.Try(tag.S.Submit, sid, 'Attending', 'DPS', '', 'HOLY')
check(rec is None and dict(errs.items()) == {'spec': BAD_SPEC} and tag.mine(sid).v == 3,
      f'a priest spec on a mage\'s signup gave {errs and dict(errs.items())}')
tag.click('KodoTimesRaidSignupSpec')
tag.click('KodoTimesRaidSignupSpec_FROST')
tag.click('KodoTimesRaidSignup_attend')
net.run(3)
check(gm.mine(sid, 'Tag').v == 4 and gm.mine(sid, 'Tag').data.spec == 'FROST', 'the GM did not get the new spec')
# a level 59 character's Spec button is greyed out with the rest of the bar
kicsi.open_event(sid)
check(not bar_state(kicsi)[1]['KodoTimesRaidSignupSpec'], 'at level 59 the Spec button is usable')
kicsi.open_event(lid)
# from the guild: a signup with another class's spec is dropped, the same signup with its own class's spec is taken
spec_rec = uj.lua.eval('''function(id, v, ev, ts, spec)
    return { type = "signup", id = id, v = v, base = v - 1, ts = ts, author = "Uj",
             data = { event = ev, player = "Uj", class = "MAGE", level = 60, role = "DPS", note = "", status = "Attending",
                      spec = spec } }
end''')
before = {c.name: c.ns.RaidSync.stats.dropped for c in (gm, tag)}
uj.ns.RaidSync.Broadcast(spec_rec(f'{sid}:Uj', 1, sid, BASE + int(uj.g.now), 'RETRIBUTION'))
net.run(3)
for c in (gm, tag):
    check(c.mine(sid, 'Uj') is None and c.ns.RaidSync.stats.dropped == before[c.name] + 1,
          f'{c.name} took a mage signup with a paladin spec')
uj.ns.RaidSync.Broadcast(spec_rec(f'{sid}:Uj', 1, sid, BASE + int(uj.g.now), 'ARCANE'))
net.run(3)
for c in (gm, tag):
    check(c.mine(sid, 'Uj') is not None and c.mine(sid, 'Uj').data.spec == 'ARCANE', f'{c.name} dropped Uj\'s Arcane signup')

# the officer: the typed member's class gives the spec icons (the name on hover); Sok7 is a warrior
panel = signups_tab(gm, sid)
add = panel.add
slots = [gm.g[f'KodoTimesRaidSignupAddSpec{i}'] for i in (1, 2, 3)]
check(not any(b.__shown for b in slots) and add.spec is None, 'spec icons are shown before a name is typed')
gm.g.KodoTimesRaidSignupAddName.SetText(gm.g.KodoTimesRaidSignupAddName, 'Idegen')
check(not any(b.__shown for b in slots), 'spec icons are shown for a name outside the guild')
gm.g.KodoTimesRaidSignupAddName.SetText(gm.g.KodoTimesRaidSignupAddName, 'sok7')
check(all(b.__shown for b in slots) and [b.icon.__texture for b in slots] == [icon for _, _, icon in specs['WARRIOR']]
      and [b.tip[1] for b in slots] == ['Arms', 'Fury', 'Prot'] and add.spec is None,
      f'for Sok7 the spec icons are {[b.icon.__texture for b in slots]}')
gm.click('KodoTimesRaidSignupAddSpec2')
check(add.spec == 'FURY' and gm.g.Color(slots[1].label) == tuple(C['goldPale'].values()), 'Fury is not picked')
gm.click('KodoTimesRaidSignupAddSpec2')
check(add.spec is None, 'picking Fury again did not pick none')
gm.click('KodoTimesRaidSignupAddSpec3')
gm.click('KodoTimesRaidSignupAddRole_TANK')
gm.click('KodoTimesRaidSignupAddStatus_Attending')
gm.click('KodoTimesRaidSignupAdd')
check(add.msg.__text == 'Mentve: Sok7 · Jön · Tank' and add.spec is None and not any(b.__shown for b in slots),
      f'after Hozzáadás the panel says {add.msg.__text!r}, spec {add.spec!r}')
net.run(3)
for c in (gm, tag, uj):
    s7 = c.mine(sid, 'Sok7')
    check(s7 is not None and s7.author == 'Gm' and s7.data['class'] == 'WARRIOR' and s7.data.spec == 'PROTECTION',
          f'{c.name} has the officer-added Sok7 as {s7 and dict(s7.data)}')
# typed again: the icons start from the member's signup's spec; another member's class gives other icons
gm.g.KodoTimesRaidSignupAddName.SetText(gm.g.KodoTimesRaidSignupAddName, 'Sok7')
check(add.spec == 'PROTECTION', f'typing Sok7 again picked {add.spec!r}')
gm.g.KodoTimesRaidSignupAddName.SetText(gm.g.KodoTimesRaidSignupAddName, 'Sok8')
check([b.icon.__texture for b in slots] == [icon for _, _, icon in specs['PRIEST']] and add.spec is None,
      'Sok8 (a priest) does not get the priest spec icons')
# the change without a spec saves none; a wrong spec is refused, nothing sent
gm.click('KodoTimesRaidSignupAddRole_HEALER')
gm.click('KodoTimesRaidSignupAdd')
check(gm.mine(sid, 'Sok8') is not None and gm.mine(sid, 'Sok8').data.spec is None, 'Sok8 was added with a spec')
before = len(gm.sent())
rec, errs = gm.g.Try(gm.S.SubmitFor, sid, 'Sok8', 'Attending', 'HEALER', None, 'PROTECTION')
check(rec is None and dict(errs.items()) == {'spec': BAD_SPEC} and len(gm.sent()) == before,
      f'a warrior spec for a priest gave {errs and dict(errs.items())}')
rec, errs = gm.g.Try(gm.S.SubmitFor, sid, 'Sok8', 'Attending', 'HEALER', None, 'HOLY')
check(rec is not None and rec.data.spec == 'HOLY' and rec.v == 2, f'SubmitFor did not save Holy: {errs and dict(errs.items())}')
# the list: the spec's icon before the name (the name moved right), none without a spec, greyed for the withdrawn
tag.submit(sid, 'Withdrawn', None, None, 'FROST')
sok.g.myName = 'Sok1'
sok.submit(sid, 'Attending', 'HEALER', '')
net.run(3)
panel = signups_tab(gm, sid)
rows = {r.name.__text: r for r in panel.list.rows.values() if r.__shown}
check(list(rows) == ['Sok7', 'Sok1', 'Sok8', 'Uj', 'Lejelentkezett', 'Tag'], f'the list shows {list(rows)}')
# 0.12.8: the class icon first (tools/check_raid_layout.py checks it), the spec's icon right after it, then the name;
# 0.16.3: all three 34 px further right, after the "#" column
CLASS_AT, ICON_AT, NAME_AT = ('LEFT', 40, 0), ('LEFT', 60, 0), ('LEFT', 80, 0)
check(all(r['class'].GetPoint(r['class'], 1) == CLASS_AT and r.spec.GetPoint(r.spec, 1) == ICON_AT
          and r.name.GetPoint(r.name, 1) == NAME_AT for r in rows.values()),
      'the spec icon is not between the class icon and the name')
for name, icon in (('Sok7', PROT_WARRIOR), ('Uj', S.SpecIcon('MAGE', 'ARCANE')), ('Sok8', S.SpecIcon('PRIEST', 'HOLY'))):
    r = rows[name]
    check(r.spec.__shown and r.spec.__texture == icon and r.spec.__alpha == 1,
          f'{name}\'s row shows the spec icon {r.spec.__texture!r} (shown {r.spec.__shown}, alpha {r.spec.__alpha})')
check(not rows['Sok1'].spec.__shown and not rows['Lejelentkezett'].spec.__shown,
      'a signup without a spec, or the Lejelentkezett header, shows a spec icon')
check(rows['Tag'].spec.__shown and rows['Tag'].spec.__texture == FROST and rows['Tag'].spec.__alpha == 0.45,
      f'the withdrawn row\'s spec icon is not greyed: alpha {rows["Tag"].spec.__alpha}')
on_screen = [t for t in gm.g.texts.values() if isinstance(t, str)] + [t for t in tag.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t)})
check(not english, f'English words with the specs: {english}')
gm.g.KodoTimesRaidSignupAddName.SetText(gm.g.KodoTimesRaidSignupAddName, '')

# ---------------------------------------------------------------------------------------------------------------
# 0.15.1 (#61): data.leftAt, when the player last left (server time). Withdrawn and Declined set it (from another
# status), a later save keeps it (back to Attending too), an officer's "Nem jön" sets it; a signup without one (an older
# client) still validates and is taken, and a newer client's next save dates its leaving by that signup's ts
lev = gm.event(name='Lejelentkezés', start=START + 86400, deadline=DEADLINE + 86400)
net.run(2)


def left_at(c, player):
    rec = c.mine(lev.id, player)
    return rec.data.leftAt if rec is not None else 'none'


tag.submit(lev.id, 'Attending', 'DPS', '')
net.run(2)
check(left_at(tag, 'Tag') is None, f'an Attending signup has leftAt {left_at(tag, "Tag")}')
withdrawn_at = tag.g.GetServerTime()
rec, errs = tag.submit(lev.id, 'Withdrawn')
net.run(2)
check(rec is not None and left_at(tag, 'Tag') == withdrawn_at and left_at(gm, 'Tag') == withdrawn_at,
      f'Withdrawn set leftAt {left_at(tag, "Tag")} (the officer has {left_at(gm, "Tag")}), expected {withdrawn_at}')
net.run(3)
tag.submit(lev.id, 'Attending', 'DPS', 'mégis jövök')
net.run(2)
check(tag.mine(lev.id).data.status == 'Attending' and left_at(tag, 'Tag') == withdrawn_at
      and left_at(gm, 'Tag') == withdrawn_at, f'a later Attending save did not keep leftAt: {left_at(gm, "Tag")}')
net.run(3)
declined_at = tag.g.GetServerTime()
tag.submit(lev.id, 'Declined')
net.run(2)
check(declined_at > withdrawn_at and left_at(gm, 'Tag') == declined_at, f'Declined set leftAt {left_at(gm, "Tag")}')
net.run(3)
tag.submit(lev.id, 'Declined', None, 'csak a megjegyzés')
tag.submit(lev.id, 'Withdrawn')
net.run(2)
check(left_at(gm, 'Tag') == declined_at, f'staying away (a note, then Withdrawn) moved leftAt: {left_at(gm, "Tag")}')
# the officer sets someone "Nem jön" on the Jelentkezők tab
gm.S.SubmitFor(lev.id, 'Uj', 'Attending', 'DPS', '')
net.run(3)
check(left_at(gm, 'Uj') is None, 'an officer\'s Jön set leftAt')
f = gm.g.KodoTimesRaidFrame
if f is not None and next((r for r in f.rows.values() if r.key == 'event:' + lev.id), None) is None:
    f.SetSize(f, 1600, 1100)
    gm.ns.RaidUI.Refresh()
signups_tab(gm, lev.id)
nem_at = gm.g.GetServerTime()
add_via_tab(gm, 'Uj', 'DPS', 'Declined')
net.run(2)
check(gm.mine(lev.id, 'Uj').data.status == 'Declined' and left_at(gm, 'Uj') == nem_at and left_at(uj, 'Uj') == nem_at,
      f'the officer\'s Nem jön set leftAt {left_at(gm, "Uj")} (Uj has {left_at(uj, "Uj")}), expected {nem_at}')
# validation: a positive number or nothing
for bad in (0, -5, 'tegnap'):
    errs = gm.S.Validate(to_lua(gm.lua, {'event': lev.id, 'player': 'Uj', 'role': 'DPS', 'status': 'Withdrawn',
                                         'leftAt': bad}))
    check(errs is not None and errs.leftAt is not None, f'leftAt = {bad!r} was accepted')
check(gm.S.Validate(to_lua(gm.lua, {'event': lev.id, 'player': 'Uj', 'role': 'DPS', 'status': 'Withdrawn'})) is None,
      'a signup without leftAt does not validate')
# an older client: its Withdrawn carries no leftAt, and every client still takes it
tiszt.lua.execute('NewLeftAt = NS.RaidSignups.LeftAt; NS.RaidSignups.LeftAt = function() return nil end')
tiszt.submit(lev.id, 'Attending', 'HEALER', '')
net.run(3)
tiszt.submit(lev.id, 'Withdrawn')
old_ts = tiszt.mine(lev.id).ts
net.run(3)
check(gm.mine(lev.id, 'Tiszt') is not None and gm.mine(lev.id, 'Tiszt').data.status == 'Withdrawn'
      and left_at(gm, 'Tiszt') is None, f'an older client\'s Withdrawn (no leftAt) was not taken: {left_at(gm, "Tiszt")}')
# updated, its next save (back to Jön) dates the leaving by the old signup's ts
tiszt.lua.execute('NS.RaidSignups.LeftAt = NewLeftAt')
net.run(3)
tiszt.submit(lev.id, 'Attending', 'HEALER', '')
net.run(3)
check(left_at(gm, 'Tiszt') == old_ts and old_ts < gm.g.GetServerTime(),
      f'the re-signup after an older client\'s Withdrawn has leftAt {left_at(gm, "Tiszt")}, expected {old_ts}')

# ---------------------------------------------------------------------------------------------------------------
# 0.16.3 (#71): data.joinedAt, when the player joined (server time). A new Jön / Talán (S.Submit, an officer's
# S.SubmitFor) sets it to the save time, a note / role / spec change and Jön <-> Talán keep it, Visszavonta or Nem jön
# and back sets a later one; S.JoinOrder numbers the counted Jön / Talán signups 1, 2, 3 by it (an older client's signup
# without one by its last save), the same on every client; the Jelentkezők list shows the number in a "#" column (the
# join time on hover) and its "#" header toggles the list into that order and back, the withdrawn last either way
# (it starts first, so its row is listed in Közelgő raidek among the many events above)
jev = gm.event(name='Sorrend', start=START - 1800, deadline=DEADLINE - 1800)
net.run(2)
jid = jev.id


def joined(c, player):
    rec = c.mine(jid, player)
    return rec.data.joinedAt if rec is not None else 'none'


def join_order(c):
    return dict(c.S.JoinOrder(jid).items())


def everyone_has(player, value):
    return all(joined(c, player) == value for c in (gm, tag, uj, tiszt))


# a new Jön and a new Talán (S.Submit): joinedAt is the save time; three players in turn
t_tag = tag.g.GetServerTime()
rec, errs = tag.submit(jid, 'Attending', 'DPS', '')
check(rec is not None and rec.data.joinedAt == t_tag and rec.ts == t_tag,
      f'a new Jön has joinedAt {rec and rec.data.joinedAt}, saved at {rec and rec.ts}')
net.run(3)
t_uj = uj.g.GetServerTime()
rec, errs = uj.submit(jid, 'Tentative', 'HEALER', '')
check(rec is not None and rec.data.joinedAt == t_uj and rec.ts == t_uj,
      f'a new Talán has joinedAt {rec and rec.data.joinedAt}, saved at {rec and rec.ts}')
net.run(3)
t_tiszt = tiszt.g.GetServerTime()
rec, errs = tiszt.submit(jid, 'Attending', 'HEALER', '')
check(rec is not None and rec.data.joinedAt == t_tiszt, f'the third signup has joinedAt {rec and rec.data.joinedAt}')
net.run(3)
check(t_tag < t_uj < t_tiszt and everyone_has('Tag', t_tag) and everyone_has('Uj', t_uj)
      and everyone_has('Tiszt', t_tiszt), 'joinedAt did not reach every client as saved')
# numbered 1, 2, 3 on a client that did not write any of them (the officer's), and on a late one after its sync
check(join_order(gm) == {'Tag': 1, 'Uj': 2, 'Tiszt': 3}, f'after sync the officer numbers them {join_order(gm)}')
# an officer adds a member: the officer's add time is the join time
t_sok7 = gm.g.GetServerTime()
rec, errs = gm.g.Try(gm.S.SubmitFor, jid, 'Sok7', 'Attending', 'DPS', '', None)
check(rec is not None and rec.author == 'Gm' and rec.data.joinedAt == t_sok7 and rec.ts == t_sok7,
      f'the officer\'s add has joinedAt {rec and rec.data.joinedAt}, saved at {rec and rec.ts}')
net.run(3)
check(everyone_has('Sok7', t_sok7) and join_order(tag) == {'Tag': 1, 'Uj': 2, 'Tiszt': 3, 'Sok7': 4},
      f'after the officer\'s add the member numbers them {join_order(tag)}')
# a note, a role, a spec change, Jön <-> Talán (ours and the officer's) keep joinedAt
for what, action in (
        ('a note change', lambda: tag.submit(jid, 'Attending', None, 'késem 10 percet')),
        ('a role change', lambda: tag.submit(jid, 'Attending', 'HEALER', None)),
        ('a spec change', lambda: tag.submit(jid, 'Attending', None, None, 'FROST')),
        ('Jön -> Talán', lambda: tag.submit(jid, 'Tentative', None, None, 'FROST')),
        ('Talán -> Jön', lambda: tag.submit(jid, 'Attending', 'DPS', None, 'FROST')),
        ('the officer\'s note change', lambda: gm.g.Try(gm.S.SubmitFor, jid, 'Tag', 'Attending', None, 'jön', 'FROST')),
        ('the officer\'s Jön -> Talán', lambda: gm.g.Try(gm.S.SubmitFor, jid, 'Sok7', 'Tentative', None, None, None)),
        ('Talán -> Jön of the officer-added member', lambda: gm.g.Try(gm.S.SubmitFor, jid, 'Sok7', 'Attending', None, None, None))):
    v = {p: gm.mine(jid, p).v for p in ('Tag', 'Sok7')}
    rec, errs = action()
    net.run(3)
    who = rec.data.player if rec is not None else '?'
    check(rec is not None and gm.mine(jid, who).v == v[who] + 1 and everyone_has('Tag', t_tag)
          and everyone_has('Sok7', t_sok7), f'{what} moved joinedAt: Tag {joined(gm, "Tag")} (was {t_tag}), '
          f'Sok7 {joined(gm, "Sok7")} (was {t_sok7})')
check(tag.mine(jid).data.note == 'jön' and tag.mine(jid).data.spec == 'FROST' and gm.mine(jid, 'Sok7').data.status == 'Attending',
      'the edits above did not all land')
check(join_order(uj) == {'Tag': 1, 'Uj': 2, 'Tiszt': 3, 'Sok7': 4}, f'after the edits the order is {join_order(uj)}')
# Visszavonta and back: a later joinedAt than everyone else's, the last number; Nem jön and back (Talán) the same
tag.submit(jid, 'Withdrawn')
net.run(3)
check(joined(gm, 'Tag') == t_tag and 'Tag' not in join_order(gm) and join_order(gm) == {'Uj': 1, 'Tiszt': 2, 'Sok7': 3},
      f'withdrawn, Tag still has a number: {join_order(gm)}')
back_tag = tag.g.GetServerTime()
tag.submit(jid, 'Attending', 'DPS', '')
net.run(3)
others = [joined(gm, p) for p in ('Uj', 'Tiszt', 'Sok7')]
check(everyone_has('Tag', back_tag) and all(back_tag > t for t in others)
      and join_order(gm) == {'Uj': 1, 'Tiszt': 2, 'Sok7': 3, 'Tag': 4},
      f'signed up again after Visszavonta, Tag has joinedAt {joined(gm, "Tag")} (others {others}), order {join_order(gm)}')
uj.submit(jid, 'Declined', None, 'mégsem')
net.run(3)
check('Uj' not in join_order(gm), f'Nem jön kept a number: {join_order(gm)}')
back_uj = uj.g.GetServerTime()
uj.submit(jid, 'Tentative', None, 'talán mégis')
net.run(3)
others = [joined(gm, p) for p in ('Tag', 'Tiszt', 'Sok7')]
check(everyone_has('Uj', back_uj) and all(back_uj > t for t in others)
      and join_order(tiszt) == {'Tiszt': 1, 'Sok7': 2, 'Tag': 3, 'Uj': 4},
      f'Talán again after Nem jön, Uj has joinedAt {joined(gm, "Uj")} (others {others}), order {join_order(tiszt)}')
# no number for Nem jön (a first Declined has no joinedAt either), Visszavonta, or a player below level 60 now
rec, errs = gm.g.Try(gm.S.SubmitFor, jid, 'Sok8', 'Declined', 'DPS', '', None)
check(rec is not None and rec.data.joinedAt is None, f'a first Nem jön has joinedAt {rec and rec.data.joinedAt}')
rec, errs = gm.g.Try(gm.S.SubmitFor, jid, 'Higgsbozon', 'Attending', 'DPS', '', None)
low_name = rec.data.player if rec is not None else None
check(rec is not None and low_name == 'Higgsbozon Lightchaser' and not gm.S.Eligible(rec),
      f'the level 59 member\'s signup was not saved as not counted: {rec and dict(rec.data)}')
gm.submit(jid, 'Attending', 'TANK', '')
net.run(3)
gm.submit(jid, 'Withdrawn')
net.run(3)
for c in (gm, tag, uj, tiszt):
    got = join_order(c)
    check(got == {'Tiszt': 1, 'Sok7': 2, 'Tag': 3, 'Uj': 4} and sorted(got.values()) == list(range(1, len(got) + 1)),
          f'{c.name}: with a Nem jön, a level 59 and a withdrawn signup the numbers are {got}')
# validation: a positive number or nothing
for bad in (0, -5, 'tegnap', True):
    errs = gm.S.Validate(to_lua(gm.lua, {'event': jid, 'player': 'Uj', 'role': 'DPS', 'status': 'Attending',
                                         'joinedAt': bad}))
    check(errs is not None and errs.joinedAt is not None, f'joinedAt = {bad!r} was accepted')
for ok in (None, t_tag):
    data = {'event': jid, 'player': 'Uj', 'role': 'DPS', 'status': 'Attending'}
    if ok is not None:
        data['joinedAt'] = ok
    check(gm.S.Validate(to_lua(gm.lua, data)) is None, f'a signup with joinedAt = {ok!r} does not validate')
# an older client: its save carries no joinedAt; every client takes it and numbers it by its last save (ts)
tiszt.lua.execute('NewJoinedAt = NS.RaidSignups.JoinedAt; NS.RaidSignups.JoinedAt = function() return nil end')
dropped = {c.name: c.ns.RaidSync.stats.dropped for c in (gm, tag, uj)}
tiszt.submit(jid, 'Attending', 'HEALER', 'régi kliens')
old_ts = tiszt.mine(jid).ts
net.run(3)
for c in (gm, tag, uj):
    got = c.mine(jid, 'Tiszt')
    check(got is not None and got.data.note == 'régi kliens' and got.data.joinedAt is None and got.ts == old_ts
          and c.ns.RaidSync.stats.dropped == dropped[c.name] and c.S.JoinedTime(got) == old_ts
          and join_order(c) == {'Sok7': 1, 'Tag': 2, 'Uj': 3, 'Tiszt': 4},
          f'{c.name}: an older client\'s signup without joinedAt was not taken or numbered by its save: '
          f'{got and dict(got.data)}, order {join_order(c)}')
# its numbers on the list, the "#" column, the time on hover (UI.FormatWhen)
f = gm.g.KodoTimesRaidFrame
if f is not None and next((r for r in f.rows.values() if r.key == 'event:' + jid), None) is None:
    f.SetSize(f, 1600, 1100)
    gm.ns.RaidUI.Refresh()
panel = signups_tab(gm, jid)
lst = panel.list
check(lst.head.num.__text == '#' and not lst.byJoin, f'the list\'s first header is {lst.head.num.__text!r}')


def list_rows():
    return [r for r in lst.rows.values() if r.__shown]


ORDER = join_order(gm)
active = [r.data.player for r in gm.signups(jid) if r.data.status != 'Withdrawn']
withdrawn = [r.data.player for r in gm.signups(jid) if r.data.status == 'Withdrawn']
DEFAULT = active + ['Lejelentkezett'] + withdrawn
BY_JOIN = sorted((p for p in active if p in ORDER), key=ORDER.get) + [p for p in active if p not in ORDER] + \
    ['Lejelentkezett'] + withdrawn
check(DEFAULT == ['Tiszt', 'Higgsbozon Lightchaser', 'Sok7', 'Tag', 'Uj', 'Sok8', 'Lejelentkezett', 'Gm']
      and BY_JOIN == ['Sok7', 'Tag', 'Uj', 'Tiszt', 'Higgsbozon Lightchaser', 'Sok8', 'Lejelentkezett', 'Gm'],
      f'the expected orders are {DEFAULT} / {BY_JOIN}')
rows = list_rows()
check([r.name.__text for r in rows] == DEFAULT, f'the default list is {[r.name.__text for r in rows]}')
cells = {r.name.__text: r.num.__text for r in rows}
check(cells == {'Tiszt': '4', 'Higgsbozon Lightchaser': '', 'Sok7': '1', 'Tag': '2', 'Uj': '3', 'Sok8': '',
                'Lejelentkezett': '', 'Gm': ''}, f'the "#" cells are {cells}')
check(all(r.numHit.__shown == (r.num.__text != '') for r in rows), 'a row without a number takes the mouse over "#"')
by_name = {r.name.__text: r for r in rows}
FW = gm.ns.RaidUI.FormatWhen
for name, n, when in (('Sok7', 1, t_sok7), ('Tag', 2, back_tag), ('Uj', 3, back_uj)):
    gm.lua.execute('tooltip.lines = {}')
    gm.g.Run(by_name[name].numHit, 'OnEnter')
    lines = list(gm.g.tooltip.lines.values())
    check(lines == [f'{n}. jelentkező', FW(when)], f'hovering {name}\'s number shows {lines}, expected {FW(when)!r}')
gm.lua.execute('tooltip.lines = {}')
gm.g.Run(by_name['Tiszt'].numHit, 'OnEnter')
lines = list(gm.g.tooltip.lines.values())
check(lines[:2] == ['4. jelentkező', FW(old_ts)] and len(lines) == 3 and 'Régebbi verzió' in lines[2],
      f'hovering an older client\'s number shows {lines}')
gm.lua.execute('tooltip.lines = {}')
gm.g.Run(by_name['Sok8'].numHit, 'OnEnter')
check(len(list(gm.g.tooltip.lines.values())) == 0, 'a row without a number shows a join time')
GOLD_SOFT, GOLD = tuple(C['goldSoft'].values())[:3], tuple(C['gold'].values())[:3]
check(gm.g.Color(lst.head.num) == GOLD_SOFT, 'the "#" header is lit before it is clicked')
# the "#" header: signup order (the numbered by number, then Nem jön / level 59 as before, the withdrawn last), and back
gm.click('KodoTimesRaidSignupSortJoin')
rows = list_rows()
check(lst.byJoin and [r.name.__text for r in rows] == BY_JOIN and [r.num.__text for r in rows][:4] == ['1', '2', '3', '4']
      and gm.g.Color(lst.head.num) == GOLD, f'after a click on "#" the list is {[r.name.__text for r in rows]}')
check(rows[6].name.__font == gm.ns.FONT_LABEL and gm.g.Color(rows[6].name) == GOLD_SOFT and rows[6].num.__text == '',
      'in signup order the Lejelentkezett header is not a header row')
# the order follows a change while it is shown: Tiszt (an older client's save, last) signs up again on the new version
tiszt.lua.execute('NS.RaidSignups.JoinedAt = NewJoinedAt')
tiszt.submit(jid, 'Attending', 'HEALER', 'frissítve')
net.run(3)
check(joined(gm, 'Tiszt') == old_ts and [r.name.__text for r in list_rows()] == BY_JOIN,
      f'updated, the older client\'s next save has joinedAt {joined(gm, "Tiszt")} (expected its last save {old_ts}), '
      f'list {[r.name.__text for r in list_rows()]}')
gm.click('KodoTimesRaidSignupSortJoin')
rows = list_rows()
check(not lst.byJoin and [r.name.__text for r in rows] == DEFAULT and gm.g.Color(lst.head.num) == GOLD_SOFT,
      f'a second click on "#" left the list as {[r.name.__text for r in rows]}')
# a member's list has the same column and toggle (nothing saved or sent)
before = len(uj.sent())
upanel = signups_tab(uj, jid)
uj.click('KodoTimesRaidSignupSortJoin')
urows = [r for r in upanel.list.rows.values() if r.__shown]
check([r.name.__text for r in urows] == BY_JOIN and [r.num.__text for r in urows][:4] == ['1', '2', '3', '4']
      and len(uj.sent()) == before, f'a member\'s list in signup order is {[r.name.__text for r in urows]}')
uj.click('KodoTimesRaidSignupSortJoin')
on_screen = [t for t in gm.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t)})
check(not english, f'English words with the "#" column: {english}')

# ---------------------------------------------------------------------------------------------------------------
# AC3: when the event is not SignupsOpen, or after the deadline, the bar is greyed out and says why
gm.open_event(draft.id)   # the draft is listed for the officer
gm.g.Click(gm.g.KodoTimesRaidEventTab_overview)
check(gm.g.KodoTimesRaidFrame.header.name.__text == 'Vázlat', 'the officer did not open the draft')
text, usable = bar_state(gm)
check(text == 'A jelentkezés lezárva' and not any(usable.values()), f'on a draft the bar says {text!r}, usable {usable}')
# a status a later version adds (closed by an officer): the same
tag.g.Click(tag.g.KodoTimesRaidEventTab_overview)
tag.open_event(eid)
tag.lua.execute(f'NS.Raid.Get("event", "{eid}").data.status = "SignupsClosed"')
tag.ns.RaidUI.Refresh()
text, usable = bar_state(tag)
check(text == 'A jelentkezés lezárva' and not any(usable.values()), f'on a closed event the bar says {text!r}, usable {usable}')
before = len(tag.sent())
tag.click('KodoTimesRaidSignup_attend')
check(tag.submit(eid, 'Declined')[0] is None and len(tag.sent()) == before, 'a closed event took a signup')
tag.lua.execute(f'NS.Raid.Get("event", "{eid}").data.status = "SignupsOpen"')
tag.ns.RaidUI.Refresh()
text, usable = bar_state(tag)
check(text.startswith('Jelentkezésed:') and all(usable[k] for k in usable), f'reopened, the bar says {text!r}, usable {usable}')
# past the deadline
for c in net.clients:
    c.g.Advance(DEADLINE - BASE - c.g.now + 1)
tag.ns.RaidUI.Refresh()
text, usable = bar_state(tag)
check(text == 'Lejárt a határidő' and not any(usable.values()), f'after the deadline the bar says {text!r}, usable {usable}')
before = len(tag.sent())
for b in ('attend', 'tentative', 'decline', 'withdraw'):
    tag.click('KodoTimesRaidSignup_' + b)
rec, errs = tag.submit(eid, 'Declined')
check(rec is None and dict(errs.items()) == {'_': 'Lejárt a határidő'} and len(tag.sent()) == before,
      'after the deadline a signup was saved or sent')
# 0.12.5: at level 59 too the deadline is the reason shown
kicsi.ns.RaidUI.Refresh()
text, usable = bar_state(kicsi)
check(text == 'Lejárt a határidő' and not any(usable.values()), f'after the deadline at level 59 the bar says {text!r}')

# ---------------------------------------------------------------------------------------------------------------
# AC7 and the window rules: the TOC loads RaidSignups.lua after RaidUI.lua; README.txt has the version, its changelog
# entry and the Member signup test; Theme.lua pieces only
toc = (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8')
version = re.search(r'^## Version:\s*(\S+)', toc, re.MULTILINE).group(1)
check(FILES.index('RaidSignups.lua') == FILES.index('RaidUI.lua') + 1, f'KodoTimes.toc lists {FILES}')
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
# the signups came with 0.11.1: its changelog entry, whatever the version is now
entry = re.search(r'^0\.11\.1:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in version.split('.')) >= (0, 11, 1) and entry and 'Jelentkez' in entry.group(0),
      f'README.txt has no 0.11.1 signup changelog entry (version {version})')
# the officer's add came with 0.12.3
entry = re.search(r'^0\.12\.3:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in version.split('.')) >= (0, 12, 3) and entry and 'Hozzáadás' in entry.group(0),
      f'README.txt has no 0.12.3 changelog entry for the officer\'s add (version {version})')
tests = readme.split('KÉZI TESZTEK')[1].split('TUDNIVALÓK')[0] if 'KÉZI TESZTEK' in readme else ''
check('Jelentkezem' in tests and 'Visszavonom' in tests and 'Lejárt a határidő' in tests,
      'README.txt has no manual Member signup test')
check('Officer felvesz egy jelentkezőt' in tests and 'Hozzáadás' in tests,
      'README.txt has no manual test of the officer\'s add')
# the level rule came with 0.12.5: its changelog entry and a manual step with a level 59 character
entry = re.search(r'^0\.12\.5:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in version.split('.')) >= (0, 12, 5) and entry and '60-as' in entry.group(0),
      f'README.txt has no 0.12.5 changelog entry for the level 60 rule (version {version})')
check('59-es' in tests and 'Csak 60-as' in tests, 'README.txt has no manual test with a level 59 character')
# the spec came with 0.12.6: its changelog entry and a manual step
entry = re.search(r'^0\.12\.6:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in version.split('.')) >= (0, 12, 6) and entry and 'Spec' in entry.group(0),
      f'README.txt has no 0.12.6 changelog entry for the spec (version {version})')
check('Spec választása' in tests and 'Spec: –' in tests, 'README.txt has no manual test of the spec choice')
# the English spec labels came with 0.12.10: its changelog entry, and the manual step uses them
entry = re.search(r'^0\.12\.10:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in version.split('.')) >= (0, 12, 10) and entry and 'Arms / Fury / Prot' in entry.group(0),
      f'README.txt has no 0.12.10 changelog entry for the English spec labels (version {version})')
check('Arcane, Fire, Frost' in tests and 'Arms, Fury, Prot' in tests and 'Fegyvermester' not in tests,
      'README.txt\'s manual test of the spec choice does not use the English spec labels')
check('Csak 60-as karakter jelentkezhet' in readme.split('KÉZI TESZTEK')[0], 'README.txt does not describe the level 60 rule')
# the signup order came with 0.16.3: its changelog entry, the feature text and a manual step for the "#" column
entry = re.search(r'^0\.16\.3:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in version.split('.')) >= (0, 16, 3) and entry and '"#"' in entry.group(0)
      and 'Jelentkezési sorrend' in entry.group(0), f'README.txt has no 0.16.3 changelog entry for the "#" column (version {version})')
check('Jelentkezési sorrend (0.16.3)' in readme.split('KÉZI TESZTEK')[0], 'README.txt does not describe the "#" column')
check('Jelentkezési sorrend, "#" oszlop' in tests and '"#" fejlécre kattintva' in tests and '1, 2, 3' in tests,
      'README.txt has no manual test of the "#" column')
code = '\n'.join(line.split('--')[0] for line in (ADDON / 'RaidSignups.lua').read_text(encoding='utf-8').splitlines())
for banned in ('Template', 'GameFont', 'StaticPopup', 'SetFontObject', ':CreateFontString(', ':CreateTexture('):
    check(banned not in code, f'RaidSignups.lua uses {banned}')

# ---------------------------------------------------------------------------------------------------------------
# 0.15.0: battleground events. A published Warsong Gulch event reaches a member, who finds it in Közelgő raidek and
# signs up as Gyógyító or DPS from a role list without Tank; a Tank signup (ours refused, one from the guild dropped)
# is never stored; a level 59 character is refused with the level rule; the officer's add panel and both role
# summaries have no Tank; a Tank signup from before the event became a battleground is listed grey and not counted
b_gm, b_tag, b_uj, b_kicsi = Client('Gm', 0, 11), Client('Tag', 4, 12), Client('Uj', 4, 13), Client('Kicsi', 4, 14)
b_kicsi.g.myLevel = 59
bnet = Guild(b_gm, b_tag, b_uj, b_kicsi)
WSG_TARGETS = {'tank': 0, 'healer': 3, 'melee': 4, 'ranged': 3}
wsg = b_gm.event(name='WSG premade', raid='wsg', size=10, targets=WSG_TARGETS)
check(wsg is not None, 'the officer could not publish a Warsong Gulch event')
bnet.run(3)
wid = wsg.id
check(all(c.ns.Raid.Get('event', wid) is not None for c in (b_tag, b_uj, b_kicsi)),
      'a member did not get the published Warsong Gulch event')
b_tag.lua.execute('texts = {}')
b_tag.g.SlashCmdList.KODOTIMES('raid')
frame = b_tag.g.KodoTimesRaidFrame
rows = [r for r in frame.rows.values() if r.key == 'event:' + wid and r.__shown]
check(len(rows) == 1 and rows[0].name.__text == 'WSG premade', 'the Warsong Gulch event is not in the member\'s Közelgő raidek')
ov = b_tag.open_event(wid)
text, usable = bar_state(b_tag)
check(text == 'Még nem jelentkeztél.' and usable['KodoTimesRaidSignup_attend'] and usable['KodoTimesRaidSignupRole'],
      f'a member\'s bar on the Warsong Gulch event says {text!r}, usable {usable}')
b_tag.click('KodoTimesRaidSignupRole')
menu = b_tag.g.KodoTimesRaidSignupRoleMenu
shown_roles = [r for r in ('TANK', 'HEALER', 'DPS') if b_tag.g['KodoTimesRaidSignupRole_' + r].__shown]
check(menu.__shown and shown_roles == ['HEALER', 'DPS'] and menu.GetHeight(menu) == 2 * 28 + 8,
      f'the role list of a battleground event offers {shown_roles} (height {menu.GetHeight(menu)})')
b_tag.click('KodoTimesRaidSignupRole_HEALER')
b_tag.click('KodoTimesRaidSignup_attend')
b_uj.open_event(wid)
b_uj.click('KodoTimesRaidSignupRole')
b_uj.click('KodoTimesRaidSignupRole_DPS')
b_uj.click('KodoTimesRaidSignup_tentative')
bnet.run(3)
t_rec, u_rec = b_gm.mine(wid, 'Tag'), b_gm.mine(wid, 'Uj')
check(t_rec is not None and t_rec.data.role == 'HEALER' and t_rec.data.status == 'Attending',
      f'the member\'s Gyógyító signup to Warsong Gulch arrived as {t_rec and dict(t_rec.data)}')
check(u_rec is not None and u_rec.data.role == 'DPS' and u_rec.data.status == 'Tentative',
      f'the member\'s DPS signup to Warsong Gulch arrived as {u_rec and dict(u_rec.data)}')
text, _ = bar_state(b_tag)
check(text == 'Jelentkezésed: Jön · Gyógyító', f'after signing up to Warsong Gulch the bar says {text!r}')
# Tank: refused on our own client (with why), and a forged one from the guild is dropped everywhere
NO_TANK = 'Battlegroundra csak Gyógyító vagy DPS jelentkezhet.'
rec, errs = b_tag.submit(wid, 'Attending', 'TANK', '')
check(rec is None and errs is not None and dict(errs.items()) == {'role': NO_TANK} and b_tag.mine(wid).data.role == 'HEALER',
      f'a Tank signup to Warsong Gulch gave {rec is not None}, {errs and dict(errs.items())}')
rec, errs = b_gm.g.Try(b_gm.S.SubmitFor, wid, 'Tiszt', 'Attending', 'TANK', '', None)
check(rec is None and errs is not None and dict(errs.items()) == {'role': NO_TANK} and b_gm.mine(wid, 'Tiszt') is None,
      f'an officer\'s Tank add to Warsong Gulch gave {rec is not None}, {errs and dict(errs.items())}')
rec, errs = b_uj.g.Try(b_uj.ns.Raid.Save, 'signup', f'{wid}:Uj', to_lua(b_uj.lua, {
    'event': wid, 'player': 'Uj', 'class': 'MAGE', 'level': 60, 'role': 'TANK', 'status': 'Attending', 'note': ''}), None)
check(rec is None, 'a client saved a Tank signup to a battleground event')
forge = b_uj.lua.eval('''function(id, player, ev, ts, v)
    return { type = "signup", id = id, v = v, base = 0, ts = ts, author = player,
             data = { event = ev, player = player, class = "MAGE", level = 60, role = "TANK", note = "tank",
                      status = "Attending" } }
end''')
now = BASE + int(b_uj.g.now)
for rid, player, v in ((f'{wid}:Uj', 'Uj', 9), (f'{wid}:Kicsi', 'Kicsi', 1)):
    before = {c.name: (c.ns.Raid.Records()[f'signup:{rid}'], c.ns.RaidSync.stats.dropped) for c in (b_gm, b_tag)}
    b_uj.ns.RaidSync.Broadcast(forge(rid, player, wid, now, v))
    bnet.run(3)
    for c in (b_gm, b_tag):
        old, dropped = before[c.name]
        cur = c.ns.Raid.Records()[f'signup:{rid}']
        same = (old is None and cur is None) or (old is not None and cur is not None and c.ns.Raid.Digest(old) == c.ns.Raid.Digest(cur))
        check(same and c.ns.RaidSync.stats.dropped == dropped + 1, f'{c.name} stored a Tank signup to Warsong Gulch from {player}')
check(b_gm.mine(wid, 'Uj').data.role == 'DPS', 'the forged Tank signup replaced the DPS one')
# the same signup as DPS from the guild is taken (the drop was about the Tank role)
honest = b_uj.lua.eval('''function(id, ev, ts)
    return { type = "signup", id = id, v = 1, base = 0, ts = ts, author = "Kicsi",
             data = { event = ev, player = "Kicsi", class = "WARRIOR", level = 59, role = "DPS", note = "",
                      status = "Attending" } }
end''')(f'{wid}:Kicsi', wid, now)
b_uj.ns.RaidSync.Broadcast(honest)
bnet.run(3)
check(b_gm.mine(wid, 'Kicsi') is not None and b_gm.mine(wid, 'Kicsi').data.role == 'DPS',
      'a DPS signup to Warsong Gulch from the guild was dropped')
# level 59: the bar says the level rule, Submit refuses it
LOW = 'Csak 60-as karakter jelentkezhet.'
b_kicsi.open_event(wid)
text, usable = bar_state(b_kicsi)
check(text == LOW and not any(usable.values()), f'at level 59 the Warsong Gulch bar says {text!r}, usable {usable}')
for role in ('HEALER', 'DPS'):
    rec, errs = b_kicsi.submit(wid, 'Attending', role, '')
    check(rec is None and errs is not None and dict(errs.items()) == {'_': LOW},
          f'at level 59 a {role} signup to Warsong Gulch gave {rec is not None}, {errs and dict(errs.items())}')
# the role summaries: no Tank cell; Gyógyító 1 / 3, DPS 1 / 7 (Kicsi's level 59 one does not count)
b_gm.lua.execute('texts = {}')
ov = b_gm.open_event(wid)
check(not ov.roster.cells.tank.__shown and ov.roster.cells.healer.count.__text == '1 / 3'
      and ov.roster.cells.dps.count.__text == '1 / 7' and ov.roster.total.__text == '2 / 10',
      f'Roster állapot of Warsong Gulch: tank shown {ov.roster.cells.tank.__shown}, healer '
      f'{ov.roster.cells.healer.count.__text}, dps {ov.roster.cells.dps.count.__text}, total {ov.roster.total.__text}')
b_gm.click('KodoTimesRaidEventTab_signups')
tab = b_gm.g.KodoTimesRaidFrame.eventPanels.signups
cells = tab.summary.cells
check(not cells.tank.__shown and not tab.summary.icons.tank.__shown and cells.healer.__text == 'Gyógyító  1 / 3'
      and cells.dps.__text == 'DPS  1 / 7' and cells.total.__text == 'Összesen  2 / 10',
      f'the Warsong Gulch role summary: tank shown {cells.tank.__shown}, {cells.healer.__text!r}, {cells.dps.__text!r}, '
      f'{cells.total.__text!r}')
add_roles = [r for r in ('TANK', 'HEALER', 'DPS') if b_gm.g['KodoTimesRaidSignupAddRole_' + r].__shown]
check(add_roles == ['HEALER', 'DPS'], f'the officer\'s add panel offers {add_roles} on Warsong Gulch')
on_screen = [t for t in b_gm.g.texts.values() if isinstance(t, str)] + [t for t in b_tag.g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(t)})
check(not english, f'English words on the battleground signup views: {english}')
# a raid event keeps Tank everywhere
hy = b_gm.event(name='Hyjal BG után')
bnet.run(2)
b_gm.open_event(hy.id)
check(b_gm.g.KodoTimesRaidSignupAddRole_TANK.__shown and tab.summary.cells.tank.__shown, 'a raid event lost the Tank role on Jelentkezők')
b_gm.click('KodoTimesRaidEventTab_overview')
check(b_gm.g.KodoTimesRaidSignupRole_TANK.__shown, 'a raid event\'s role list lost Tank')
# a Tank signup from before the event became a battleground: kept, listed grey, not counted
conv = b_gm.event(name='Átalakuló', raid='barrow', size=10, targets={'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3})
rec, errs = b_gm.submit(conv.id, 'Attending', 'TANK', '')
check(rec is not None and b_gm.S.Count(conv.id) == 1, 'a Tank signup to a raid event was not taken')
data = {k: v for k, v in b_gm.ns.Raid.Get('event', conv.id).data.items()}
data.update({'raid': 'wsg', 'targets': b_gm.lua.table_from(WSG_TARGETS)})
saved, errs = b_gm.g.Try(b_gm.ns.Raid.Save, 'event', conv.id, b_gm.lua.table_from(data), None)
check(saved is not None, f'the event could not become a Warsong Gulch event: {errs and dict(errs.items())}')
summary = b_gm.S.RoleSummary(b_gm.ns.Raid.Get('event', conv.id))
check(b_gm.mine(conv.id) is not None and b_gm.S.Count(conv.id) == 0 and summary.have == 0 and summary.tank.have == 0
      and not b_gm.S.Eligible(b_gm.mine(conv.id)), 'a Tank signup to an event that became a battleground still counts')
# a closed battleground event: RaidAdmin's after-open path (a signup dated before Lezárás) still refuses Tank; the
# same signup as DPS is taken through that path, so the drop is about the role
shut = b_gm.event(name='WSG lezárt', raid='wsg', size=10, targets=WSG_TARGETS)
bnet.run(3)
check(b_gm.ns.RaidAdmin.SetStatus(shut.id, 'SignupsClosed') is not None, 'Lezárás of a Warsong Gulch event failed')
bnet.run(3)
closed = b_gm.ns.Raid.Get('event', shut.id)
check(closed.data.status == 'SignupsClosed' and b_tag.ns.Raid.Get('event', shut.id).data.status == 'SignupsClosed',
      'the closed Warsong Gulch event did not reach the member')
before_close = int(closed.ts) - 1
rid = f'{shut.id}:Uj'
dropped = {c.name: c.ns.RaidSync.stats.dropped for c in (b_gm, b_tag)}
b_uj.ns.RaidSync.Broadcast(forge(rid, 'Uj', shut.id, before_close, 1))
bnet.run(3)
for c in (b_gm, b_tag):
    check(c.ns.Raid.Records()[f'signup:{rid}'] is None and c.ns.RaidSync.stats.dropped == dropped[c.name] + 1,
          f'{c.name} stored a pre-close Tank signup to a closed Warsong Gulch event')
late_dps = b_uj.lua.eval('''function(id, ev, ts)
    return { type = "signup", id = id, v = 2, base = 0, ts = ts, author = "Uj",
             data = { event = ev, player = "Uj", class = "MAGE", level = 60, role = "DPS", note = "",
                      status = "Attending" } }
end''')(rid, shut.id, before_close)
b_uj.ns.RaidSync.Broadcast(late_dps)
bnet.run(3)
for c in (b_gm, b_tag):
    got = c.ns.Raid.Records()[f'signup:{rid}']
    check(got is not None and got.data.role == 'DPS', f'{c.name} dropped a pre-close DPS signup to a closed Warsong Gulch event')

# ---------------------------------------------------------------------------------------------------------------
# 0.16.2 (#70): a signup that arrives before its event is set aside, not dropped: not stored, not counted as dropped,
# counted as held. Once the event arrives it is judged by the same rules: the honest one is stored and listed on
# Jelentkezők, the forged ones (in someone else's name, past the deadline) are dropped. One whose event never comes
# is dropped, and counted, when the next full sync ends.
w_gm, w_tag, w_uj = Client('Gm', 0, 81), Client('Tag', 4, 82), Client('Uj', 4, 83)
wnet = Guild(w_tag, w_uj)   # w_gm is not in the guild channel yet: its event does not reach the others
late_ev = w_gm.event(name='Később érkezik')
w_gm.read = len(w_gm.sent())
check(w_tag.ns.Raid.Records()['event:' + late_ev.id] is None, 'the event reached the member too early')
hook = w_tag.lua.eval('''(function() local t = NS.Raid.Type("signup")
    return t.waitsFor ~= nil and t.waitsFor == NS.RaidSignups.WaitsFor, t.canWrite ~= NS.RaidSignups.CanWrite end)()''')
check(hook == (True, True), f'the signup type re-registered by RaidAdmin.lua lost the waitsFor hook: {hook}')
wforge = w_uj.lua.eval('''function(id, author, player, ev, ts)
    return { type = "signup", id = id, v = 1, base = 0, ts = ts, author = author,
             data = { event = ev, player = player, class = "MAGE", level = 60, role = "DPS", note = "korai",
                      status = "Attending" } }
end''')
wnow = BASE + int(w_uj.g.now)
early = [
    ('honest', f'{late_ev.id}:Uj', 'Uj', 'Uj', wnow),
    ('in Tag\'s name from Uj', f'{late_ev.id}:Tag', 'Uj', 'Tag', wnow),
    ('dated after the deadline', f'{late_ev.id}:Sok1', 'Sok1', 'Sok1', DEADLINE + 1),
]
stats0 = w_tag.ns.RaidSync.stats
dropped0, held0 = stats0.dropped, stats0.held
for what, rid, author, player, ts in early:
    w_uj.ns.RaidSync.Broadcast(wforge(rid, author, player, late_ev.id, ts))
wnet.run(3)
st = w_tag.ns.RaidSync.stats
check(all(w_tag.ns.Raid.Records()[f'signup:{rid}'] is None for _, rid, *_ in early)
      and st.dropped == dropped0 and st.held == held0 + 3,
      f'signups before their event: stored {[w_tag.ns.Raid.Records()[f"signup:{rid}"] is not None for _, rid, *_ in early]}, '
      f'dropped +{st.dropped - dropped0}, held +{st.held - held0} (expected none stored, +0, +3)')
# the event arrives (the source's catch-up re-broadcast): the set-aside signups are judged now
wnet.clients.append(w_gm)
w_gm.ns.RaidSync.Broadcast(w_gm.ns.Raid.Get('event', late_ev.id))
wnet.run(3)
check(w_tag.ns.Raid.Get('event', late_ev.id) is not None, 'the event did not arrive')
got = w_tag.mine(late_ev.id, 'Uj')
check(got is not None and got.data.note == 'korai' and got.author == 'Uj',
      'the honest signup set aside before its event was not stored once the event arrived')
check(w_tag.mine(late_ev.id, 'Tag') is None and w_tag.mine(late_ev.id, 'Sok1') is None
      and st.dropped == dropped0 + 2 and st.held == held0 + 3,
      f'after the event arrived: the forged ones stored {w_tag.mine(late_ev.id, "Tag") is not None} / '
      f'{w_tag.mine(late_ev.id, "Sok1") is not None}, dropped +{st.dropped - dropped0} (expected +2)')
panel = signups_tab(w_tag, late_ev.id)
listed = [r.name.__text for r in panel.list.rows.values() if r.__shown]
check(listed == ['Uj'] and w_tag.g.KodoTimesRaidEventTab_signups.label.__text == 'Jelentkezők (1)',
      f'the event\'s Jelentkezők tab lists {listed} ({w_tag.g.KodoTimesRaidEventTab_signups.label.__text!r})')
# a signup to an event that never comes: set aside, then dropped when the next full sync ends
w_uj.ns.RaidSync.Broadcast(wforge('sohanincs:Uj', 'Uj', 'Uj', 'sohanincs', wnow))
wnet.run(3)
check(w_tag.ns.Raid.Records()['signup:sohanincs:Uj'] is None and st.dropped == dropped0 + 2 and st.held == held0 + 4,
      f'a signup to a missing event: dropped +{st.dropped - dropped0}, held +{st.held - held0} (expected +2, +4)')
w_tag.ns.RaidSync.Resync()
wnet.run(20)
check(w_tag.ns.RaidSync.Status().state == 'synced' and w_tag.ns.Raid.Records()['signup:sohanincs:Uj'] is None
      and st.dropped == dropped0 + 3 and w_tag.mine(late_ev.id, 'Uj') is not None,
      f'after the next full sync ({w_tag.ns.RaidSync.Status().state}) the waiting signup: dropped '
      f'+{st.dropped - dropped0} (expected +3)')
# and no later arrival of that event brings it back: it was dropped, not kept
w_tag.ns.RaidSync.Resync()
wnet.run(20)
check(st.dropped == dropped0 + 3, 'a second full sync dropped the waiting signup again')

# ---------------------------------------------------------------------------------------------------------------
# 0.17.1 (#80): two members share the first name Szijas (Szijas Witchking rank 5, Szijas Saruman rank 4) and the game
# gives Szijas Witchking's client only "Szijas" (UnitName), with a title in front of his PvP name or none. His signup
# is saved under "Szijas Witchking" (found in the guild roster), so another client takes it and lists him; when the
# two cannot be told apart (same rank, level and class, no GUID), Jelentkezem saves and sends nothing and the bar says why.
SZ_ROSTER = ROSTER + [('Szijas Witchking-Forever', 5), ('Szijas Saruman-Forever', 4)]
SZ_CLASS = dict(ROSTER_CLASS, **{'Szijas Witchking-Forever': ('MAGE', 60), 'Szijas Saruman-Forever': ('MAGE', 60)})


def szijas_guild(rank, pvp, seed, roster=SZ_ROSTER):
    s_gm = Client('Gm', 0, seed, roster=roster, classes=SZ_CLASS)
    sz = Client('Szijas', rank, seed + 1, roster=roster, classes=SZ_CLASS)
    sz.lua.execute('function UnitPVPName() return pvpName end')
    sz.g.pvpName = pvp
    s_net = Guild(s_gm, sz)
    s_ev = s_gm.event(name='Szijas teszt')
    s_net.run(2)
    check(sz.ns.Raid.Get('event', s_ev.id) is not None, 'Szijas did not get the event')
    return s_gm, sz, s_net, s_ev.id


for seed, pvp in ((61, 'Private Szijas Witchking'), (63, None)):
    s_gm, sz, s_net, sid = szijas_guild(5, pvp, seed)
    check(sz.ns.MyName() == 'Szijas' and sz.ns.Raid.Me() == 'Szijas Witchking',
          f'PvP name {pvp!r}: ns.MyName {sz.ns.MyName()!r}, Raid.Me {sz.ns.Raid.Me()!r} (expected Szijas / Szijas Witchking)')
    dropped = s_gm.ns.RaidSync.stats.dropped
    sz.open_event(sid)
    sz.click('KodoTimesRaidSignup_attend')
    s_net.run(3)
    own = sz.mine(sid, 'Szijas Witchking')
    got = s_gm.mine(sid, 'Szijas Witchking')
    check(own is not None and own.author == 'Szijas Witchking' and sz.mine(sid, 'Szijas') is None,
          f'PvP name {pvp!r}: Szijas saved {own and (own.id, own.author)}')
    check(got is not None and got.author == 'Szijas Witchking' and got.data.player == 'Szijas Witchking'
          and got.data.status == 'Attending' and s_gm.ns.RaidSync.stats.dropped == dropped,
          f'PvP name {pvp!r}: the other client stored {got and (got.author, got.data.player)}, '
          f'dropped +{s_gm.ns.RaidSync.stats.dropped - dropped}')
    panel = signups_tab(s_gm, sid)
    listed = [r.name.__text for r in panel.list.rows.values() if r.__shown]
    check(listed == ['Szijas Witchking'] and s_gm.g.KodoTimesRaidEventTab_signups.label.__text == 'Jelentkezők (1)',
          f'PvP name {pvp!r}: the other client\'s Jelentkezők lists {listed}')
    text, _ = bar_state(sz)
    check(text == 'Jelentkezésed: Jön · DPS', f'PvP name {pvp!r}: Szijas\'s own bar says {text!r}')

# the two Szijas cannot be told apart (both rank 4, level 60 mages, online, no GUID from the client)
same = ROSTER + [('Szijas Witchking-Forever', 4), ('Szijas Saruman-Forever', 4)]
s_gm, sz, s_net, sid = szijas_guild(4, None, 65, roster=same)
problem = sz.ns.Raid.MyNameProblem()
check(sz.ns.Raid.Me() == 'Szijas' and isinstance(problem, str) and 'nem mentettem el' in problem,
      f'two Szijas that cannot be split: Raid.Me {sz.ns.Raid.Me()!r}, MyNameProblem {problem!r}')
before, stored = len(sz.sent()), sz.ns.Raid.Records()
rec, errs = sz.submit(sid, 'Attending', 'DPS')
check(rec is None and errs is not None and errs['_'] == problem and sz.mine(sid, 'Szijas') is None
      and len(sz.sent()) == before, f'Submit under the ambiguous name: {rec}, {errs and dict(errs)}, '
      f'{len(sz.sent()) - before} message(s)')
sz.open_event(sid)
before = len(sz.sent())
sz.click('KodoTimesRaidSignup_attend')
text, _ = bar_state(sz)
check(text == problem, f'after Jelentkezem the bar says {text!r}, expected the reason')
check(sz.mine(sid, 'Szijas') is None and sz.mine(sid, 'Szijas Witchking') is None
      and not any(s.prefix == 'KODORAID' for s in sz.sent()[before:]),
      'Jelentkezem under the ambiguous name stored a signup or sent a KODORAID message')
s_net.run(3)
check(not any(k.startswith('signup:') for k in s_gm.ns.Raid.Records().keys()), 'the other client got a Szijas signup')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: a member signs up Attending / Tentative / Declined with role and note from the bar (name, class, level '
      'filled in) and a signup REC goes out; up to the deadline role, note and status change and Withdrawn withdraws, '
      'one record per player and event everywhere; a signup in another name, under another id, dated after the '
      'deadline, to a draft event, a tombstone or from outside the guild is dropped; Jelentkezők (N) counts '
      'all but Withdrawn, the role summary and Roster állapot count Attending + Tentative against Tank / Gyógyító / '
      'DPS (melee + ranged); 12 Attending on a 10-player event taken, no roster; the bar is greyed out with '
      '"A jelentkezés lezárva" / "Lejárt a határidő"; 0.12.3: an officer adds or changes a guild member\'s signup '
      'from Jelentkezők, every client (a late one after Lezárás too) takes it, list and role summary count it, the '
      'member changes it as their own; no add panel for members, their forged signups and an officer\'s for an '
      'outsider dropped, no add to a closed event; 0.12.5: at level 59 the bar is greyed out with the reason (closed / '
      'deadline first) and Submit refuses all four statuses, at 60 sign up / change / withdraw work; a level 59 signup '
      'from the guild is taken, listed grey with the level now and left out of Count, the role summaries and the buff '
      'sources until the guild roster says 60; 0.12.6: the spec is picked on the bar (our class\'s specs) and on the '
      'officer\'s add (the member\'s class), saved as given and synced, another class\'s spec refused and dropped, '
      'its icon before the name in the list (none without a spec, greyed when withdrawn); 0.12.11: a 10-player event '
      'of 2 raids counts its signups against 20 (targets twice); 0.15.0: a Warsong Gulch event reaches the member, '
      'Gyógyító / DPS only (no Tank in the role list, the add panel or the summaries), a Tank signup refused and dropped '
      'from the guild, level 59 refused, an old Tank signup not counted; 0.15.1: Withdrawn / Declined set leftAt, later '
      'saves keep it, the officer\'s Nem jön sets it, a signup without it (older client) is valid; 0.16.2: a signup '
      'before its event is set aside (not stored, not dropped, held), judged by the same rules when the event arrives '
      '(listed on Jelentkezők, forged ones dropped), dropped at the end of the next full sync if its event never came, '
      'and RaidAdmin.lua keeps the waitsFor hook; 0.16.3: joinedAt set by a new'
      '  Jön / Talán and an officer\'s add, kept by note / role / spec / Jön <-> Talán, later after leaving and '
      'back, validated, an older client\'s signup numbered by its save; the "#" column numbers the counted Jön / Talán '
      '1, 2, 3 on every client, the join time on hover, the "#" header toggles signup order and back (Lejelentkezett '
      'last); 0.17.1: Szijas Witchking, whose client says only "Szijas" (title-prefixed or no PvP name), signs up as '
      '"Szijas Witchking" and the other client stores and lists it; when the two Szijas cannot be split, Jelentkezem '
      'stores and sends nothing and the bar shows why; TOC, version, README')
