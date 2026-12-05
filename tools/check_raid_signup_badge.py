"""Check the officers' unread signup count (0.12.6): several clients in Lua 5.1 with a stub WoW API and a guild channel.

Every character keeps KodoTimesChar.raidSignupsSeen[eventId][player] = the status it saw last. A player whose signup is
new or has another status is unread: on an officer's client the event's row in Közelgő raidek gets a "+K" pill (next to
Beosztva / Tartalék when both apply) and the Jelentkezők tab is titled "Jelentkezők (N) · +K". A role or note change is
not unread, several status changes of one player are one, a change back to the status seen is none. The officer's own
signup and one they add for someone on the Jelentkezők tab are seen at once; another officer's add is not. A character
without the table starts from every signup there is, and until the guild's first sync ever finishes (bucket.lastSync)
whatever arrives is seen. Opening the Jelentkezők tab sets the count to 0; selecting the event (Áttekintés) does not.
The state survives a /reload, is per character, and forgets deleted or unknown events. Members see no count, nor does a
draft or a past event; nothing goes to ns.Toast or the chat.
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_signup_badge.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_signup_badge.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def assigned(script, name):
    return next(node.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = assigned('check_volume.py', 'STUBS').value
RAID_STUBS = assigned('check_raid_data.py', 'RAID_STUBS').value
# the guild roster with level and class (GetGuildRosterInfo's 4th and 11th value), and a log of every ns.Toast call
EXTRA = r'''
function GetGuildRosterInfo(i)
    local m = roster[i]
    if m then return m[1], "Rang", m[2], 60, "Class", "Zone", "", "", true, 0, "WARRIOR" end
end
-- what a region is anchored to: its first point's frame, its last point's frame (nil: none)
function FirstAnchor(region) local p = region.__points[1]; return p and p[2] end
function LastAnchor(region) local p = region.__points[#region.__points]; return p and p[2] end
function Same(a, b) return rawequal(a, b) end
toasts = {}
function WatchToasts()
    local orig = NS.Toast
    NS.Toast = function(kind, ...)
        toasts[#toasts + 1] = kind
        return orig(kind, ...)
    end
end
'''
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
ROSTER = [('Gm-Forever', 0), ('Tiszt-Forever', 1), ('Tag-Forever', 4), ('Uj-Forever', 4)] + \
         [(f'Sok{i}-Forever', 4) for i in range(1, 6)]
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


def to_py(v):
    if hasattr(v, 'items') and not isinstance(v, (dict, str)):
        return {k: to_py(x) for k, x in v.items()}
    return v


# the stubs' own fields (__text, __shown) read outside a class body: inside one Python would mangle the names
def text(region):
    return region.__text


def shown(region):
    return region.__shown


class Client:
    def __init__(self, name, rank, seed, db=None, char=None):
        self.name, self.read = name, 0
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(RAID_STUBS)
        self.lua.execute(EXTRA)
        self.lua.execute(f'math.randomseed({seed})')
        self.g = self.lua.globals()
        self.g.myName, self.g.rankIndex = name, rank
        self.g.SetRoster(to_lua(self.lua, [[n, r] for n, r in ROSTER]))
        if db is not None:
            self.g.KodoTimesDB = to_lua(self.lua, db)
        if char is not None:
            self.g.KodoTimesChar = to_lua(self.lua, char)
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS
        self.S = self.ns.RaidSignups
        self.g.WatchToasts()

    def sent(self):
        return list(self.g.sent.values())

    def event(self, **kw):
        data = {'name': 'Hyjal este', 'raid': 'hyjal', 'size': 20, 'start': START, 'deadline': START - 3600,
                'targets': {'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7}, 'desc': '', 'status': 'SignupsOpen'}
        data.update(kw)
        rec, errs = self.g.Try(self.ns.Raid.Save, 'event', None, to_lua(self.lua, data), None)
        return rec

    def submit(self, eid, status, role=None, note=None):
        rec, errs = self.g.Try(self.S.Submit, eid, status, role, note)
        check(rec is not None, f'{self.name} could not submit {status}: {errs and to_py(errs)}')
        return rec

    def submit_for(self, eid, name, status, role=None):
        rec, errs = self.g.Try(self.S.SubmitFor, eid, name, status, role, None)
        check(rec is not None, f'{self.name} could not add {name} {status}: {errs and to_py(errs)}')
        return rec

    def unread(self, eid):
        return self.S.Unread(eid)

    def seen(self):
        t = self.g.KodoTimesChar.raidSignupsSeen
        return None if t is None else to_py(t)

    def window(self):
        if not (self.g.KodoTimesRaidFrame and self.g.KodoTimesRaidFrame.IsShown(self.g.KodoTimesRaidFrame)):
            self.g.SlashCmdList.KODOTIMES('raid')
        return self.g.KodoTimesRaidFrame

    def row(self, eid):
        self.ns.RaidUI.Refresh()
        return next((r for r in self.window().rows.values() if r.key == 'event:' + eid), None)

    def count(self, eid):
        """The count pill on the event's row: its text, or None when it is hidden (or the row is not listed)."""
        r = self.row(eid)
        if r is None or not shown(r.count):
            return None
        check(r.countText == text(r.count.text), f'{self.name}: row.countText {r.countText!r} is not the pill')
        return text(r.count.text)

    def select(self, eid):
        """Select the event on Áttekintés (its row clicked with Áttekintés the active tab)."""
        self.window()
        self.g.Click(self.g.KodoTimesRaidEventTab_overview)
        self.g.Click(self.row(eid))
        check(self.window().eventPanels.overview.IsShown(self.window().eventPanels.overview),
              f'{self.name}: Áttekintés is not shown after selecting the event')

    def tab(self):
        return text(self.g.KodoTimesRaidEventTab_signups.label)

    def open_signups(self, eid):
        """Open the event's Jelentkezők tab, then go back to Áttekintés (so later changes are not seen on it)."""
        self.select(eid)
        self.g.Click(self.g.KodoTimesRaidEventTab_signups)
        panel = self.window().eventPanels.signups
        check(panel.IsShown(panel), f'{self.name}: the Jelentkezők tab did not open')
        label, count = self.tab(), self.count(eid)
        self.g.Click(self.g.KodoTimesRaidEventTab_overview)
        return label, count

    def quiet(self):
        """ns.Toast calls, chat lines and SendChatMessage calls so far."""
        return len(self.g.toasts), len(self.g.printed), len(self.g.chatSent)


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


def last_sync(c):
    return c.ns.RaidSync.Status().lastSync


# ---------------------------------------------------------------------------------------------------------------
# Until the guild's first sync ever has finished, what arrives is seen: Gm publishes, Tag signs up before anyone synced
gm, tag, uj = Client('Gm', 0, 1), Client('Tag', 4, 2), Client('Uj', 4, 3)
net = Guild(gm, tag, uj)
gm.ns.RaidAdmin.SetOfficerRanks(to_lua(gm.lua, [1]))   # rank 1 (Tiszt) is an officer too
ev = gm.event()
eid = ev.id
net.run(2)
tag.submit(eid, 'Attending', 'DPS', '')
net.run(3)
check(gm.ns.Raid.Get('signup', f'{eid}:Tag') is not None, 'the officer did not get the signup')
check(last_sync(gm) is None and gm.unread(eid) == 0 and gm.count(eid) is None,
      f'before the first sync a signup is unread: lastSync {last_sync(gm)}, unread {gm.unread(eid)}, '
      f'pill {gm.count(eid)!r}')
check((gm.seen() or {}).get(eid) == {'Tag': 'Attending'}, f'before the first sync the signup is not seen: {gm.seen()}')
for c in (gm, tag, uj):
    c.ns.RaidSync.Resync()
    net.run(15)
    check(last_sync(c) is not None, f'{c.name}: the sync did not finish')
check(gm.unread(eid) == 0 and gm.count(eid) is None, f'after the first sync the old signup is unread: {gm.unread(eid)}')

# an officer who was offline syncs for the first time: what the sync brings is not unread (its table exists, empty)
tiszt = Client('Tiszt', 1, 4, char={'raidSignupsSeen': {}})
check(tiszt.seen() == {}, f'Tiszt does not start with an empty raidSignupsSeen: {tiszt.seen()}')
net.clients.append(tiszt)
tiszt.ns.RaidSync.Resync()
net.run(20)
check(tiszt.ns.Raid.Get('signup', f'{eid}:Tag') is not None and tiszt.ns.Raid.CanOfficer() and last_sync(tiszt),
      'Tiszt did not sync the event, the signup and the officer ranks')
check(tiszt.unread(eid) == 0 and tiszt.count(eid) is None and tiszt.seen().get(eid) == {'Tag': 'Attending'},
      f'what the first sync brought is unread for Tiszt: {tiszt.unread(eid)}, {tiszt.seen()}')

# ---------------------------------------------------------------------------------------------------------------
# A new signup from another guild member: "+1" on the officer's row, "Jelentkezők (2) · +1" on the tab; no toast, no chat
gm.select(eid)
quiet = {c.name: c.quiet() for c in net.clients}
uj.submit(eid, 'Attending', 'HEALER', '')
net.run(3)
check(gm.unread(eid) == 1 and gm.count(eid) == '+1', f'a new signup: unread {gm.unread(eid)}, pill {gm.count(eid)!r}')
check(gm.tab() == 'Jelentkezők (2) · +1', f'a new signup: the tab is titled {gm.tab()!r}')
pill_color = gm.row(eid).count.text.__textColor
check(pill_color is not None and list(pill_color.values()) == list(gm.ns.C.kill.values()),
      f'the pill is not in C.kill: {pill_color and list(pill_color.values())}')
check(tiszt.count(eid) == '+1', f'a new signup on the other officer\'s row: {tiszt.count(eid)!r}')
# selecting the event (Áttekintés) is not seeing it, nor is a refresh
gm.select(eid)
gm.ns.RaidUI.Refresh()
check(gm.unread(eid) == 1 and gm.count(eid) == '+1' and gm.tab() == 'Jelentkezők (2) · +1',
      f'selecting the event on Áttekintés set the count to {gm.unread(eid)} ({gm.tab()!r})')
# opening Jelentkezők: gone from the tab and the row at once
label, pill = gm.open_signups(eid)
check(label == 'Jelentkezők (2)' and pill is None and gm.unread(eid) == 0,
      f'after opening Jelentkezők the tab is {label!r}, the pill {pill!r}, unread {gm.unread(eid)}')
check(gm.seen().get(eid) == {'Tag': 'Attending', 'Uj': 'Attending'}, f'raidSignupsSeen after opening: {gm.seen()}')
check(tiszt.unread(eid) == 1, 'one officer opening the tab set another officer\'s count')
for c in net.clients:
    check(c.quiet() == quiet[c.name], f'{c.name}: a signup change made a toast or a chat line: {quiet[c.name]} -> {c.quiet()}')
tiszt.open_signups(eid)

# ---------------------------------------------------------------------------------------------------------------
# Withdrawn and each status change is one; a role or a note change is none
for who, status, role, note in ((uj, 'Withdrawn', None, None), (tag, 'Tentative', None, None),
                                (tag, 'Declined', None, None)):
    who.submit(eid, status, role, note)
    net.run(3)
    check(gm.unread(eid) == 1 and gm.count(eid) == '+1',
          f'{who.name} -> {status}: unread {gm.unread(eid)}, pill {gm.count(eid)!r}')
    gm.open_signups(eid)
tag.submit(eid, 'Declined', 'TANK', None)
net.run(3)
check(gm.unread(eid) == 0 and gm.count(eid) is None, f'a role change is unread: {gm.unread(eid)}')
tag.submit(eid, 'Declined', None, 'mégsem érek rá')
net.run(3)
check(gm.unread(eid) == 0 and gm.count(eid) is None and gm.tab() == 'Jelentkezők (1)',
      f'a note change is unread: {gm.unread(eid)}, {gm.tab()!r}')

# several changes before looking are one; back to the status seen is none
for status in ('Attending', 'Tentative', 'Declined'):
    uj.submit(eid, status)
    net.run(3)
check(gm.unread(eid) == 1 and gm.count(eid) == '+1', f'three changes of one player count {gm.unread(eid)}')
uj.submit(eid, 'Withdrawn')
net.run(3)
check(gm.unread(eid) == 0 and gm.count(eid) is None, f'back to the status seen counts {gm.unread(eid)}')

# ---------------------------------------------------------------------------------------------------------------
# The officer's own signup and one they add on the Jelentkezők tab are seen; another officer's add is not
tiszt.open_signups(eid)
gm.submit(eid, 'Attending', 'TANK', '')
net.run(3)
check(gm.unread(eid) == 0 and gm.count(eid) is None, f'the officer\'s own signup counts {gm.unread(eid)}')
check(tiszt.unread(eid) == 1, f'the Guild Master\'s signup is not unread for the other officer: {tiszt.unread(eid)}')
gm.submit_for(eid, 'Sok1', 'Attending', 'DPS')
net.run(3)
check(gm.ns.Raid.Get('signup', f'{eid}:Sok1').author == 'Gm', 'the add was not written by Gm')
check(gm.unread(eid) == 0 and gm.count(eid) is None, f'the officer\'s add counts {gm.unread(eid)} for themself')
check(tiszt.unread(eid) == 2 and tiszt.count(eid) == '+2', f'Gm\'s add on Tiszt\'s row: {tiszt.count(eid)!r}')
tiszt.submit_for(eid, 'Sok2', 'Tentative', 'HEALER')
net.run(3)
check(gm.unread(eid) == 1 and gm.count(eid) == '+1', f'another officer\'s add counts {gm.unread(eid)}')
check(tiszt.unread(eid) == 2, f'Tiszt\'s own add counts for Tiszt: {tiszt.unread(eid)}')

# ---------------------------------------------------------------------------------------------------------------
# A member sees no count, though their own table says something is new
check(tag.unread(eid) > 0, f'the member has nothing unread to hide: {tag.unread(eid)}')
tag.select(eid)
check(tag.count(eid) is None and tag.tab() == 'Jelentkezők (4)',
      f'a member sees the pill {tag.count(eid)!r}, the tab {tag.tab()!r}')
check(tag.S.UnreadShown(tag.ns.Raid.Get('event', eid)) == 0, 'UnreadShown is not 0 for a member')

# ---------------------------------------------------------------------------------------------------------------
# Beosztva and the count on the same row
rr, errs = gm.g.Try(gm.ns.RaidRoster.Save, eid, to_lua(gm.lua, {'Gm': 'TANK:1'}), None)
check(rr is not None, f'the roster was not saved: {errs and to_py(errs)}')
net.run(3)
r = gm.row(eid)
check(r.badge.__shown and r.badge.text.__text == 'Beosztva' and r.count.__shown and r.count.text.__text == '+1',
      f'badge {r.badge.__shown} {r.badgeText!r}, count {r.count.__shown} {r.countText!r}')
check(gm.g.Same(gm.g.FirstAnchor(r.count), r.badge) and gm.g.Same(gm.g.LastAnchor(r.name), r.count),
      'the count is not left of the badge, or the name does not end left of the count')
gm.open_signups(eid)
r = gm.row(eid)
check(r.badge.__shown and not r.count.__shown and gm.g.Same(gm.g.LastAnchor(r.name), r.badge),
      'without a count the badge is gone or the name does not end left of the badge')

# ---------------------------------------------------------------------------------------------------------------
# A draft and a past event get no count
draft = gm.event(name='Vázlat', status='Draft', start=START + 86400, deadline=START + 86400 - 3600)
forged = gm.lua.eval('''function(ev)
    return { type = "signup", id = ev .. ":Sok3", v = 1, base = 0, ts = GetServerTime(), author = "Sok3",
             data = { event = ev, player = "Sok3", class = "ROGUE", level = 60, role = "DPS", note = "",
                      status = "Attending" } }
end''')
gm.ns.Raid.Merge(forged(draft.id))   # as if it had come in; a draft takes no signup from the guild
check(gm.unread(draft.id) == 1 and gm.count(draft.id) is None, f'a draft gets the pill {gm.count(draft.id)!r}')
gm.select(draft.id)
check(gm.tab() == 'Jelentkezők (1)', f'a draft\'s tab is titled {gm.tab()!r}')
past = gm.event(name='Múlt', start=START + 2 * 86400, deadline=START + 2 * 86400 - 3600)
net.run(3)
uj.submit(past.id, 'Attending', 'DPS', '')
net.run(3)
check(gm.count(past.id) == '+1', f'the event to be completed has no pill: {gm.count(past.id)!r}')
gm.ns.RaidAdmin.SetStatus(past.id, 'Completed', gm.ns.Raid.Get('event', past.id).v)
net.run(3)
check(gm.unread(past.id) == 1 and gm.S.UnreadShown(gm.ns.Raid.Get('event', past.id)) == 0,
      'a completed event still shows a count')
gm.g.Click(gm.g.KodoTimesRaidPastHeader)
check(gm.row(past.id) is not None and gm.count(past.id) is None,
      f'a past event in Korábbi raidek: row {gm.row(past.id) is not None}, pill {gm.count(past.id)!r}')
gm.select(past.id)
check(gm.tab() == 'Jelentkezők (1)', f'a past event\'s tab is titled {gm.tab()!r}')
gm.g.Click(gm.g.KodoTimesRaidUpcomingHeader)

# ---------------------------------------------------------------------------------------------------------------
# Per character, kept across a /reload; deleted and unknown events are forgotten
check('raidSignupsSeen' not in to_py(gm.g.KodoTimesDB) and 'raidSignupsSeen' not in to_py(gm.g.KodoTimesDB.raid),
      'raidSignupsSeen is in the account-wide KodoTimesDB')
check(gm.seen().get(eid) != tiszt.seen().get(eid), 'two characters share one seen state')
gm.open_signups(eid)
gm.S.MarkSeen(past.id)
gm.g.KodoTimesChar.raidSignupsSeen['nincs-ilyen'] = to_lua(gm.lua, {'Tag': 'Attending'})
saved, char = to_py(gm.g.KodoTimesDB), to_py(gm.g.KodoTimesChar)
net.clients.remove(gm)
gm = Client('Gm', 0, 5, db=saved, char=char)   # /reload
net.clients.append(gm)
gm.read = len(gm.sent())
check(gm.unread(eid) == 0 and gm.count(eid) is None and gm.seen().get(eid) == char['raidSignupsSeen'][eid],
      f'after a /reload the seen state is {gm.seen()} (unread {gm.unread(eid)})')
tag.submit(eid, 'Attending', None, None)
net.run(3)
check(gm.unread(eid) == 1 and gm.count(eid) == '+1', f'after a /reload the next change counts {gm.unread(eid)}')
check('nincs-ilyen' not in gm.seen(), f'an unknown event was not forgotten: {sorted(gm.seen())}')
check(eid in gm.seen() and past.id in gm.seen(), f'a live event was forgotten: {sorted(gm.seen())}')
gm.ns.Raid.Delete('event', past.id, gm.ns.Raid.Get('event', past.id).v)
net.run(3)
check(past.id not in gm.seen(), f'a deleted event was not forgotten: {sorted(gm.seen())}')

# a new character (no raidSignupsSeen) of an account that has synced: the signups there are not unread
alt = Client('Gm', 0, 6, db=to_py(gm.g.KodoTimesDB), char={})
check(alt.seen() is None and last_sync(alt) is not None, 'the new character already has a seen state, or no lastSync')
check(alt.unread(eid) == 0 and alt.count(eid) is None, f'a new character finds {alt.unread(eid)} unread')
check(alt.seen() is not None and alt.seen().get(eid, {}).get('Tag') == 'Attending',
      f'the new character did not start from the signups there are: {alt.seen()}')

# the window rules: the TOC, README.txt (description, manual test, changelog entry of 0.12.6)
toc = (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8')
version = re.search(r'^## Version:\s*(\S+)', toc, re.MULTILINE).group(1)
check('## SavedVariablesPerCharacter: KodoTimesChar' in toc, 'KodoTimesChar is not per character')
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
entry = re.search(r'^0\.12\.6:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in version.split('.')) >= (0, 12, 6) and entry and '+1' in entry.group(0),
      f'README.txt has no 0.12.6 changelog entry for the unread count (version {version})')
tests = readme.split('KÉZI TESZTEK')[1].split('TUDNIVALÓK')[0] if 'KÉZI TESZTEK' in readme else ''
check('Olvasatlan jelentkezések' in tests and 'Jelentkezők (2) · +1' in tests,
      'README.txt has no manual test of the unread count')
check('Jelentkezők (N) · +K' in readme.split('KÉZI TESZTEK')[0], 'README.txt does not describe the unread count')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: a new signup, a withdrawal and each status change are +1 on the officer\'s row and "Jelentkezők (N) · +1" '
      'on the tab, a role or note change none, several changes of one player one, back to the status seen none; the '
      'officer\'s own signup and add are seen, another officer\'s add is not; nothing unread before the first sync or '
      'on a new character; Áttekintés keeps the count, Jelentkezők clears it on the row and the tab; kept per character '
      'across a /reload, deleted and unknown events forgotten; no count for members, drafts or past events; Beosztva '
      'and the count side by side; no toast, no chat line; TOC, version, README')
