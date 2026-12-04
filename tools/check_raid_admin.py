"""Check Raid Management administration (RaidAdmin.lua, 0.11.2): several clients in Lua 5.1 with a stub WoW API and a
guild channel, as tools/check_raid_sync.py runs them.

Officer ranks: without a config only rank 0 is an officer; the Guild Master ticks a rank on the Beállítások tab, the
config record goes to the guild and the receiving clients (a returning one too) count that rank as officers; a config
written by anybody but rank 0 is dropped, and the tab is read-only for them. An event's life: Lezárás (SignupsClosed),
Újranyitás (SignupsOpen), Lemondás (Cancelled, after a confirmation) and Befejezés (Completed) saved from the version on
screen and synced, the signup bar (RaidSignups.lua) greyed out while closed and usable again once reopened, a signup
made while open kept by a client that syncs after Lezárás (one dated later dropped); cancelled and completed events
under Korábbi raidek, not Közelgő raidek (0.12.1: the headers' arrow up on the open list, down on the folded one); a
member's status change is dropped and members see no life buttons. The tab's sync state, last sync and
Újraszinkronizálás. The TOC and README. 0.12.1: the signup bar as in the design (six controls, a green Jelentkezem with
a check mark, Visszavonom with a cross, the Szerep button's icon of the picked role).
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_admin.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_admin.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def stubs(script, name):
    return next(node.value.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = stubs('check_volume.py', 'STUBS')
RAID_STUBS = stubs('check_raid_data.py', 'RAID_STUBS')
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
ROSTER = [('Gm-Forever', 0), ('Tiszt-Forever', 1), ('Veteran-Forever', 2), ('Tag-Forever', 4), ('Uj-Forever', 4)]
# the guild's rank names (GuildControlGetRankName is 1-based: 1 is rank 0)
RANKS = ['Guild Master', 'Tiszt', 'Veterán', 'Tag', 'Újonc']
START = 1765000000 + 3 * 86400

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
        self.name, self.online = name, True
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(RAID_STUBS)
        self.lua.execute(f'math.randomseed({seed})')
        self.g = self.lua.globals()
        self.g.myName, self.g.rankIndex = name, rank
        self.g.SetRoster(to_lua(self.lua, [[n, r] for n, r in ROSTER]))
        self.g.rankNames = to_lua(self.lua, RANKS)
        self.lua.execute('function GuildControlGetNumRanks() return #rankNames end\n'
                         'function GuildControlGetRankName(i) return rankNames[i] end')
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS
        self.read = 0   # how many of its sent messages the guild has heard

    def sent(self):
        return list(self.g.sent.values())

    def save(self, rid=None, base=None, **kw):
        data = {'name': 'Hyjal este', 'raid': 'hyjal', 'size': 20, 'start': START, 'deadline': START - 3600,
                'targets': {'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7}, 'desc': '', 'status': 'SignupsOpen'}
        data.update(kw)
        rec, errs = self.g.Try(self.ns.Raid.Save, 'event', rid, to_lua(self.lua, data), base)
        return rec

    def payloads(self, start=0):
        """Every whole message this client sent since index start, chunks put together: list of payloads."""
        parts, out = {}, []
        for s in self.sent()[start:]:
            if s.prefix != 'KODORAID':
                continue
            proto, msgid, i, n, chunk = s.msg.split('~', 4)
            parts.setdefault(msgid, {})[int(i)] = chunk
            if len(parts[msgid]) == int(n):
                out.append(''.join(parts[msgid][k] for k in range(1, int(n) + 1)))
        return out

    def recs(self, start=0):
        """The records this client sent as REC since index start."""
        return [self.ns.Raid.DecodeRecord(p[2:]) for p in self.payloads(start) if p.startswith('R~')]

    def receive(self, encoded, sender, msgid):
        """A REC (a record as RaidData encodes it) from another client, straight to this one."""
        payload = 'R~' + encoded
        for m in self.ns.RaidSync.Envelope(payload, msgid).values():
            self.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', m, 'GUILD', sender)

    # (inside a class, Python would mangle .__shown: the stub frames' fields are read as ['__shown'] here)
    def open(self):
        if self.g.KodoTimesRaidFrame is None or not self.g.KodoTimesRaidFrame['__shown']:
            self.g.SlashCmdList.KODOTIMES('raid')
        return self.g.KodoTimesRaidFrame

    def settings(self):
        """The Beállítások tab, opened."""
        self.open()
        self.g.Click(self.g.KodoTimesRaidMainTab_settings)
        return self.g.KodoTimesRaidFrame.mainPanels.settings

    def page(self, rid, past=False):
        """The event's page from the Raidek tab's list (Korábbi raidek when past); False when it is not listed."""
        f = self.open()
        self.g.Click(self.g.KodoTimesRaidMainTab_raids)
        self.g.Click(self.g.KodoTimesRaidPastHeader if past else self.g.KodoTimesRaidUpcomingHeader)
        for i in range(1, 10):
            row = self.g['KodoTimesRaidRow' + str(i)]
            if row['__shown'] and row.key == 'event:' + rid:
                self.g.Click(row)
                return f.detail['__shown']
        return False

    def listed(self, past=False):
        """The event ids on the open list (Közelgő raidek, or Korábbi raidek when past)."""
        self.open()
        self.g.Click(self.g.KodoTimesRaidMainTab_raids)
        self.g.Click(self.g.KodoTimesRaidPastHeader if past else self.g.KodoTimesRaidUpcomingHeader)
        return [self.g['KodoTimesRaidRow' + str(i)].key.split(':', 1)[1] for i in range(1, 10)
                if self.g['KodoTimesRaidRow' + str(i)]['__shown']]

    def shown(self, button):
        b = self.g['KodoTimesRaidAction_' + button]
        return b is not None and bool(b['__shown'])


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
                if not c.online:
                    continue
                for m in msgs:
                    moved = True
                    for d in self.clients:
                        if d.online:
                            d.g.FireEvent('CHAT_MSG_ADDON', m.prefix, m.msg, m.chan, c.name + '-Forever')

    def run(self, seconds, step=0.25):
        t = 0.0
        while t < seconds - 1e-9:
            for c in self.clients:
                c.g.Advance(step)
            self.deliver()
            t += step


def bar_state(c):
    """The signup bar under Áttekintés (RaidSignups.lua): its text and whether any of its controls can be used."""
    bar = c.g.KodoTimesRaidFrame.eventPanels.overview.bar
    usable = [c.g[name].__enabled is not False for name in (
        'KodoTimesRaidSignup_attend', 'KodoTimesRaidSignup_tentative', 'KodoTimesRaidSignup_decline',
        'KodoTimesRaidSignup_withdraw', 'KodoTimesRaidSignupRole', 'KodoTimesRaidSignupNote')]
    return bar.state.__text, usable


def ranks_ticked(panel):
    return {r.rank: bool(r.checked) for r in panel.ranks.rows.values() if r.__shown}


LIFE = ('close', 'reopen', 'cancel', 'complete')

# ---------------------------------------------------------------------------------------------------------------
# officer ranks: without a config only rank 0; the Guild Master ticks rank 1, the config goes out, receivers count it
gm, tiszt, tag = Client('Gm', 0, 1), Client('Tiszt', 1, 2), Client('Tag', 4, 3)
net = Guild(gm, tiszt, tag)
for c in (gm, tiszt, tag):
    check(c.ns.Raid.CanOfficer(0) and not c.ns.Raid.CanOfficer(1) and not c.ns.Raid.CanOfficer(2),
          f'{c.name}: without a config another rank than 0 is an officer')
check(gm.ns.Raid.CanOfficer() and not tiszt.ns.Raid.CanOfficer() and not tag.ns.Raid.CanOfficer(),
      'without a config the officers are not only the Guild Master')
check(tiszt.save(name='Korai') is None, 'rank 1 saved an event before any rank setting')
check(tiszt.ns.RaidAdmin.Config() is None and list(tiszt.ns.RaidAdmin.OfficerRanks().values()) == [],
      'a fresh client has a config')

panel = gm.settings()
check(gm.g.KodoTimesRaidFrame.mainPanels.settings is not None and panel.__shown and not gm.g.KodoTimesRaidFrame.side.__shown,
      'the Beállítások tab did not open its own panel')
check(gm.g.KodoTimesRaidMainTab_settings.label.__text == 'Beállítások', 'the tab is not called Beállítások')
check(ranks_ticked(panel) == {0: True, 1: False, 2: False, 3: False, 4: False},
      f'the Guild Master sees the ranks {ranks_ticked(panel)}')
labels = [r.label.__text for r in panel.ranks.rows.values() if r.__shown]
check(labels == ['Guild Master (mindig officer)', 'Tiszt', 'Veterán', 'Tag', 'Újonc'], f'the rank labels are {labels}')
check(gm.g.KodoTimesRaidRank0.__enabled is False and all(gm.g['KodoTimesRaidRank' + str(i)].__enabled for i in range(1, 5)),
      'for the Guild Master rank 0 is a choice or another rank is not')
before = len(gm.sent())
gm.g.Click(gm.g.KodoTimesRaidRank1)
cfg = gm.ns.RaidAdmin.Config()
check(cfg is not None and list(cfg.data.officerRanks.values()) == [1] and cfg.author == 'Gm' and cfg.v == 1,
      'ticking rank 1 did not save the config { officerRanks = { 1 } }')
out = [r for r in gm.recs(before) if r.type == 'config']
check(len(out) == 1 and out[0].id == 'guild' and list(out[0].data.officerRanks.values()) == [1],
      f'ticking rank 1 sent {len(out)} config REC(s)')
check(ranks_ticked(panel)[1] and gm.ns.Raid.CanOfficer(1), 'after ticking, rank 1 is not ticked / not an officer')
net.run(3)
for c in (tiszt, tag):
    check(c.ns.Raid.CanOfficer(1) and not c.ns.Raid.CanOfficer(2) and not c.ns.Raid.CanOfficer(4),
          f'{c.name}: after the config arrived CanOfficer(1) is {c.ns.Raid.CanOfficer(1)}')
check(tiszt.ns.Raid.CanOfficer() and not tag.ns.Raid.CanOfficer(), 'the receiving rank 1 member is not an officer')
check(ranks_ticked(tiszt.settings())[1], 'the receiving client does not show rank 1 ticked')
# the officer of rank 1 creates an event: the member's client takes it (the author's rank is an officer rank there)
ev = tiszt.save(name='Tiszt raidje')
check(ev is not None, 'rank 1 could not save an event after the config named it')
net.run(3)
check(tag.ns.Raid.Get('event', ev.id) is not None and gm.ns.Raid.Get('event', ev.id) is not None,
      "the rank 1 officer's event was not taken by the receivers")
# a client that was offline gets the config at its HELLO and counts rank 1 too
uj = Client('Uj', 4, 4)
net.clients.append(uj)
check(not uj.ns.Raid.CanOfficer(1), 'the returning client counts rank 1 before syncing')
uj.ns.RaidSync.Resync()
net.run(20)
check(uj.ns.Raid.CanOfficer(1) and uj.ns.Raid.Get('event', ev.id) is not None,
      'the returning client did not get the config (rank 1 not an officer) or the rank 1 event')
# unticking takes it back everywhere
gm.settings()
gm.g.Click(gm.g.KodoTimesRaidRank1)
net.run(3)
check(all(not c.ns.Raid.CanOfficer(1) for c in (gm, tiszt, tag, uj)), 'unticking rank 1 did not take the officer right back')
check(tiszt.save(name='Megint') is None, 'rank 1 still saves events after unticking')
gm.g.Click(gm.g.KodoTimesRaidRank1)
gm.g.Click(gm.g.KodoTimesRaidRank2)
net.run(3)
check(list(tag.ns.RaidAdmin.OfficerRanks().values()) == [1, 2] and tag.ns.Raid.CanOfficer(2),
      f'two ticked ranks arrived as {list(tag.ns.RaidAdmin.OfficerRanks().values())}')
# SetOfficerRanks: sorted, without duplicates and rank 0
rec, errs = gm.g.Try(gm.ns.RaidAdmin.SetOfficerRanks, to_lua(gm.lua, [3, 1, 3, 0, 12]))
check(rec is not None and list(rec.data.officerRanks.values()) == [1, 3], 'SetOfficerRanks did not keep only 1 and 3, sorted')
net.run(3)
# a bad config is not valid
for bad in ({}, {'officerRanks': 'x'}, {'officerRanks': [0]}, {'officerRanks': [1, 1]}, {'officerRanks': [10]},
            {'officerRanks': [1.5]}, {'officerRanks': {'a': 1}}):
    check(gm.ns.RaidAdmin.ValidateConfig(to_lua(gm.lua, bad)) is not None, f'the config {bad} is valid')
check(gm.ns.RaidAdmin.ValidateConfig(to_lua(gm.lua, {'officerRanks': []})) is None, 'an empty rank list is not valid')

# ---------------------------------------------------------------------------------------------------------------
# a config written by anybody but rank 0 is dropped by the receiver; the tab is read-only for them
mk = tag.lua.eval('''function(author, v, ranks)
    return { type = "config", id = "guild", v = v, base = v - 1, ts = GetServerTime(), author = author,
             data = { officerRanks = ranks } }
end''')
cur = tag.ns.RaidAdmin.Config()
for author, sender, msgid in (('Tiszt', 'Tiszt-Forever', 'forge01'), ('Tag', 'Tag-Forever', 'forge02'),
                              ('Veteran', 'Veteran-Forever', 'forge03')):
    dropped = tag.ns.RaidSync.stats.dropped
    tag.receive(tag.ns.Raid.EncodeRecord(mk(author, cur.v + 5, to_lua(tag.lua, [2, 3, 4]))), sender, msgid)
    now_cfg = tag.ns.RaidAdmin.Config()
    check(now_cfg.v == cur.v and now_cfg.author == 'Gm' and tag.ns.RaidSync.stats.dropped == dropped + 1,
          f'a config written by {author} was not dropped')
check(not tag.ns.Raid.CanOfficer(4) and not tag.ns.Raid.CanOfficer(), "a member's config made rank 4 an officer")
# relayed by somebody else, the Guild Master's config is still taken (the author's rank decides)
tag.receive(tag.ns.Raid.EncodeRecord(mk('Gm', cur.v + 1, to_lua(tag.lua, [1, 3]))), 'Tiszt-Forever', 'relay01')
check(tag.ns.RaidAdmin.Config().v == cur.v + 1, "the Guild Master's config relayed by an officer was not taken")
# the officer of rank 1 cannot save a config either
rec, errs = tiszt.g.Try(tiszt.ns.RaidAdmin.SetOfficerRanks, to_lua(tiszt.lua, [4]))
check(rec is None and errs is not None, 'an officer of rank 1 saved the officer ranks')
# read-only tab for a non Guild Master (an officer and a member)
for c in (tiszt, tag):
    before, cfg_v = len(c.sent()), c.ns.RaidAdmin.Config().v
    p = c.settings()
    ticked = ranks_ticked(p)
    check(all(c.g['KodoTimesRaidRank' + str(i)].__enabled is False for i in range(5)),
          f'{c.name}: a rank on the Beállítások tab can be clicked')
    for i in range(5):
        c.g.Click(c.g['KodoTimesRaidRank' + str(i)])
        c.g.Run(c.g['KodoTimesRaidRank' + str(i)], 'OnClick')   # even if the click got through
    check(ranks_ticked(p) == ticked and c.ns.RaidAdmin.Config().v == cfg_v and len(c.sent()) == before,
          f'{c.name}: clicking the read-only ranks changed something')
    check(p.ranks.note.__text == 'Csak a Guild Master módosíthatja, neked csak olvasható.',
          f'{c.name}: the tab does not say it is read-only: {p.ranks.note.__text!r}')
    check(p.ranks.changed.__text.startswith('Utoljára módosította: Gm, '), f'{c.name}: the tab does not say who set it')
net.run(3)

# ---------------------------------------------------------------------------------------------------------------
# an event's life: Lezárás, Újranyitás (the officer of rank 1, from its page); the receivers follow
gm, tiszt, tag = Client('Gm', 0, 11), Client('Tiszt', 1, 12), Client('Tag', 4, 13)
net = Guild(gm, tiszt, tag)
gm.ns.RaidAdmin.SetOfficerRanks(to_lua(gm.lua, [1]))
e1 = gm.save(name='Első')
e2 = gm.save(name='Második', start=START + 86400, deadline=START + 86400 - 3600)
draft = gm.save(name='Vázlat', status='Draft', start=START + 2 * 86400, deadline=START + 2 * 86400 - 3600)
net.run(5)
check(tiszt.ns.Raid.CanOfficer() and tiszt.ns.Raid.Get('event', e1.id) is not None, 'the officer setup did not sync')
# the member signs up while it is open (the signup bar of RaidSignups.lua)
check(tag.page(e1.id), "the member could not open the event's page")
tag.g.Click(tag.g.KodoTimesRaidEventTab_overview)
# the bar as in the design (0.12.1): all six controls; a big green Jelentkezem with a check mark, Visszavonom with a
# cross, Talán / Nem jövök smaller; the Szerep button shows the picked role's icon and a down arrow
ICONS = tag.ns.RaidUI.ICONS
SIX = ('KodoTimesRaidSignup_attend', 'KodoTimesRaidSignup_tentative', 'KodoTimesRaidSignup_decline',
       'KodoTimesRaidSignup_withdraw', 'KodoTimesRaidSignupRole', 'KodoTimesRaidSignupNote')
check(all(tag.g[n] is not None and tag.g[n].__shown for n in SIX), f'the signup bar lacks {[n for n in SIX if tag.g[n] is None]}')
attend, withdraw, role = tag.g.KodoTimesRaidSignup_attend, tag.g.KodoTimesRaidSignup_withdraw, tag.g.KodoTimesRaidSignupRole
fill = tuple(round(float(attend.glass.fill[1].__vertex[i]) * 255) for i in (1, 2, 3))
green = tuple(round(float(tag.ns.RaidSignups.GREEN[i]) * 255) for i in (1, 2, 3))
check(fill == green and fill[1] > fill[0] and fill[1] > fill[2], f'Jelentkezem is filled with {fill}, not green')
check(attend.icon is not None and attend.icon.__texture == ICONS.check, 'Jelentkezem has no check mark icon')
check(withdraw.icon is not None and withdraw.icon.__texture == ICONS.cross, 'Visszavonom has no cross icon')
tentative = tag.g.KodoTimesRaidSignup_tentative
check(attend.GetHeight(attend) > tentative.GetHeight(tentative) and attend.GetWidth(attend) > tentative.GetWidth(tentative),
      'Jelentkezem is not bigger than Talán')
check(role.icon.__texture == ICONS.dps and role.arrow.__texture == ICONS.arrowDown and role.label.__text == 'Szerep: DPS',
      f'the Szerep button shows {role.icon.__texture!r} for {role.label.__text!r}')
for r, key in (('HEALER', 'healer'), ('TANK', 'tank'), ('DPS', 'dps')):
    tag.g.Click(role)
    tag.g.Click(tag.g['KodoTimesRaidSignupRole_' + r])
    check(role.icon.__texture == ICONS[key] and tag.g['KodoTimesRaidSignupRole_' + r].icon.__texture == ICONS[key],
          f'after picking {r} the Szerep button shows {role.icon.__texture!r}, expected UI.ICONS.{key}')
tag.g.Click(tag.g.KodoTimesRaidSignup_attend)
net.run(3)
signup = tag.ns.RaidSignups.Id(e1.id, 'Tag')
check(tag.ns.Raid.Get('signup', signup) is not None and gm.ns.Raid.Get('signup', signup) is not None,
      'the member could not sign up to the open event')
check(tiszt.page(e1.id), "the officer could not open the event's page")
check(tiszt.shown('close') and not tiszt.shown('reopen') and tiszt.shown('cancel') and tiszt.shown('complete'),
      f'on an open event the officer sees {[b for b in LIFE if tiszt.shown(b)]}')
before = len(tiszt.sent())
tiszt.g.Click(tiszt.g.KodoTimesRaidAction_close)
r = tiszt.ns.Raid.Get('event', e1.id)
check(r.data.status == 'SignupsClosed' and r.v == 2 and r.base == 1 and r.author == 'Tiszt' and r.data.name == 'Első',
      f'Lezárás saved status {r.data.status}, v{r.v} base {r.base}')
check([(x.id, x.data.status) for x in tiszt.recs(before)] == [(e1.id, 'SignupsClosed')], 'Lezárás did not send one REC')
check(tiszt.g.KodoTimesRaidFrame.header.status.text.__text == 'Jelentkezés lezárva', 'the page does not say Jelentkezés lezárva')
check(not tiszt.shown('close') and tiszt.shown('reopen') and tiszt.shown('cancel') and tiszt.shown('complete'),
      f'on a closed event the officer sees {[b for b in LIFE if tiszt.shown(b)]}')
net.run(3)
for c in (gm, tag):
    check(c.ns.Raid.Get('event', e1.id).data.status == 'SignupsClosed', f'{c.name} did not get SignupsClosed')
check(e1.id in tag.listed(), 'a closed event left Közelgő raidek')
# the member's signup bar is greyed out and takes nothing
check(tag.page(e1.id), "the member could not open the closed event's page")
tag.g.Click(tag.g.KodoTimesRaidEventTab_overview)
text, usable = bar_state(tag)
check(text == 'A jelentkezés lezárva' and not any(usable), f'after Lezárás the bar says {text!r}, usable {usable}')
before = len(tag.sent())
tag.g.Click(tag.g.KodoTimesRaidSignup_decline)
check(len(tag.sent()) == before and tag.ns.Raid.Get('signup', signup).data.status == 'Attending',
      'the bar of a closed event changed the signup')
# a client that syncs only now keeps the signup made while the event was open
uj = Client('Uj', 4, 14)
net.clients.append(uj)
uj.ns.RaidSync.Resync()
net.run(20)
check(uj.ns.Raid.Get('event', e1.id).data.status == 'SignupsClosed', 'the late client did not get the closed event')
check(uj.ns.Raid.Get('signup', signup) is not None, 'the late client dropped the signup made before Lezárás')
# one dated after the close is still dropped
forged = tag.ns.Raid.EncodeRecord(to_lua(tag.lua, {
    'type': 'signup', 'id': tag.ns.RaidSignups.Id(e1.id, 'Uj'), 'v': 1, 'base': 0, 'author': 'Uj',
    'ts': uj.ns.Raid.Get('event', e1.id).ts + 60, 'deleted': False,
    'data': {'event': e1.id, 'player': 'Uj', 'role': 'DPS', 'status': 'Attending'}}))
check(uj.ns.Raid.Get('event', e1.id).ts + 60 < uj.ns.Raid.Get('event', e1.id).data.deadline, 'the forged signup is not before the deadline')
gm.receive(forged, 'Uj-Forever', 'forged1')
check(gm.ns.Raid.Get('signup', tag.ns.RaidSignups.Id(e1.id, 'Uj')) is None, 'a signup dated after Lezárás was taken')
tiszt.g.Click(tiszt.g.KodoTimesRaidAction_reopen)
r = tiszt.ns.Raid.Get('event', e1.id)
check(r.data.status == 'SignupsOpen' and r.v == 3 and r.base == 2, f'Újranyitás saved status {r.data.status}, v{r.v}')
check(tiszt.g.KodoTimesRaidFrame.header.status.text.__text == 'Jelentkezés nyitva' and tiszt.shown('close')
      and not tiszt.shown('reopen'), 'after Újranyitás the page is not open again')
net.run(3)
check(tag.page(e1.id), "the member could not open the reopened event's page")
tag.g.Click(tag.g.KodoTimesRaidEventTab_overview)
text, usable = bar_state(tag)
check(text.startswith('Jelentkezésed:') and all(usable), f'after Újranyitás the bar says {text!r}, usable {usable}')
tag.g.Click(tag.g.KodoTimesRaidSignup_decline)
check(tag.ns.Raid.Get('signup', signup).data.status == 'Declined', 'the bar of a reopened event took nothing')
net.run(3)
for c in (gm, tag):
    check(c.ns.Raid.Get('event', e1.id).data.status == 'SignupsOpen', f'{c.name} did not get SignupsOpen back')
# only the steps of the life: no reopening an open event, no life for a draft
rec, errs = gm.g.Try(gm.ns.RaidAdmin.SetStatus, e1.id, 'SignupsOpen', None)
check(rec is None and errs is not None, 'an open event was "reopened"')
rec, errs = gm.g.Try(gm.ns.RaidAdmin.SetStatus, e1.id, 'Draft', None)
check(rec is None and errs is not None, 'SetStatus set Draft')
check(gm.page(draft.id) and not any(gm.shown(b) for b in LIFE), f'a draft shows {[b for b in LIFE if gm.shown(b)]}')
# the base is the version on screen: an older one leaves the other version as the conflict
stale = gm.ns.Raid.Get('event', e2.id).v
gm.save(rid=e2.id, base=stale, name='Második (új)')
rec, errs = tiszt.g.Try(tiszt.ns.RaidAdmin.SetStatus, e2.id, 'SignupsClosed', stale)
check(rec is not None and rec.base == stale, 'SetStatus did not save from the given base')
net.run(3)
check(tiszt.ns.Raid.Get('event', e2.id).conflict is not None, 'a status change from an old base kept no conflict')
gm.ns.RaidAdmin.SetStatus(e2.id, 'SignupsOpen', None)
net.run(3)

# ---------------------------------------------------------------------------------------------------------------
# Lemondás (after a confirmation) and Befejezés: under Korábbi raidek, no longer under Közelgő raidek
check(set(tag.listed()) == {e1.id, e2.id} and tag.listed(past=True) == [], 'before the life steps the lists are wrong')
check(tag.g.KodoTimesRaidFrame.emptyText.__text == 'Nincs korábbi raid.', 'an empty Korábbi raidek says nothing')
check(gm.page(e1.id), "the Guild Master could not open the event's page")
gm.g.Click(gm.g.KodoTimesRaidAction_cancel)
cf = gm.g.KodoTimesRaidConfirm
check(cf.__shown and gm.g.KodoTimesRaidConfirmYes.label.__text == 'Lemondás' and 'Első' in cf.text.__text
      and gm.ns.Raid.Get('event', e1.id).data.status == 'SignupsOpen', 'Lemondás did not ask first')
gm.g.Click(gm.g.KodoTimesRaidConfirmNo)
check(not cf.__shown and gm.ns.Raid.Get('event', e1.id).data.status == 'SignupsOpen', 'Mégse cancelled the event')
gm.g.Click(gm.g.KodoTimesRaidAction_cancel)
gm.g.Click(gm.g.KodoTimesRaidConfirmYes)
check(gm.ns.Raid.Get('event', e1.id).data.status == 'Cancelled' and gm.g.KodoTimesRaidFrame.detail.__shown
      and gm.g.KodoTimesRaidFrame.header.status.text.__text == 'Lemondva', 'Lemondás did not show the cancelled event')
check(not any(gm.shown(b) for b in LIFE), f'a cancelled event shows {[b for b in LIFE if gm.shown(b)]}')
check(gm.page(e2.id), 'the second event could not be opened')
gm.g.Click(gm.g.KodoTimesRaidAction_complete)
check(gm.ns.Raid.Get('event', e2.id).data.status == 'Completed'
      and gm.g.KodoTimesRaidFrame.header.status.text.__text == 'Befejezve', 'Befejezés did not set Completed')
net.run(3)
for c in (gm, tiszt, tag):
    up, past = c.listed(), c.listed(past=True)
    check(e1.id not in up and e2.id not in up, f'{c.name}: a cancelled or completed event is still in Közelgő raidek')
    check(set(past) == {e1.id, e2.id}, f'{c.name}: Korábbi raidek lists {past}')
    check([x.id for x in c.ns.RaidUI.Upcoming().values()] == ([draft.id] if c.ns.Raid.CanOfficer() else []),
          f'{c.name}: RaidUI.Upcoming() still has a past event')
check(tag.page(e2.id, past=True) and tag.g.KodoTimesRaidFrame.header.status.text.__text == 'Befejezve',
      'a member cannot open a past event from Korábbi raidek')
# (0.12.1: an arrow texture, up on the open list's header and down on the folded one, instead of a "–" / "+")


def arrows():
    return (tag.g.KodoTimesRaidUpcomingHeader.arrow.__texture, tag.g.KodoTimesRaidPastHeader.arrow.__texture)


check(arrows() == (ICONS.arrowDown, ICONS.arrowUp) and tag.g.KodoTimesRaidPastHeader.open
      and not tag.g.KodoTimesRaidUpcomingHeader.open, f'with Korábbi raidek open the arrows are {arrows()}')
tag.g.Click(tag.g.KodoTimesRaidUpcomingHeader)
check(arrows() == (ICONS.arrowUp, ICONS.arrowDown) and tag.g.KodoTimesRaidUpcomingHeader.open
      and not tag.g.KodoTimesRaidPastHeader.open, f'with Közelgő raidek open the arrows are {arrows()}')
tag.g.Click(tag.g.KodoTimesRaidPastHeader)
check(arrows() == (ICONS.arrowDown, ICONS.arrowUp), f'with Korábbi raidek open again the arrows are {arrows()}')
# no way back from the past, and editing it keeps its status (Mentés does not reopen it)
rec, errs = gm.g.Try(gm.ns.RaidAdmin.SetStatus, e2.id, 'SignupsOpen', None)
check(rec is None, 'a completed event was reopened')
gm.page(e2.id, past=True)
gm.g.Click(gm.g.KodoTimesRaidAction_edit)
gm.g.KodoTimesRaidFormName.SetText(gm.g.KodoTimesRaidFormName, 'Második, javítva')
gm.g.Click(gm.g.KodoTimesRaidFormPublish)
r = gm.ns.Raid.Get('event', e2.id)
check(r.data.name == 'Második, javítva' and r.data.status == 'Completed', f'editing a completed event made it {r.data.status}')
e3 = gm.save(name='Harmadik')
gm.ns.RaidAdmin.SetStatus(e3.id, 'SignupsClosed', None)
gm.page(e3.id)
gm.g.Click(gm.g.KodoTimesRaidAction_edit)
gm.g.Click(gm.g.KodoTimesRaidFormPublish)
check(gm.ns.Raid.Get('event', e3.id).data.status == 'SignupsClosed', 'editing a closed event reopened it')
net.run(3)

# ---------------------------------------------------------------------------------------------------------------
# a member's status change is dropped by the receivers; members (and ranks not named) see no life buttons
e4 = gm.save(name='Negyedik')
net.run(3)
lone = Client('Tiszt', 1, 14)   # rank 1 on a client that never got the config
lone.receive(gm.ns.Raid.EncodeRecord(gm.ns.Raid.Get('event', e4.id)), 'Gm-Forever', 'lone001')
for c in (tag, lone):
    check(c.page(e4.id), f'{c.name}: the event page did not open')
    check(not any(c.shown(b) for b in LIFE + ('edit', 'delete')),
          f'{c.name} (not an officer) sees {[b for b in LIFE if c.shown(b)]}')
before = len(tag.sent())
for status in ('SignupsClosed', 'Cancelled', 'Completed'):
    rec, errs = tag.g.Try(tag.ns.RaidAdmin.SetStatus, e4.id, status, None)
    check(rec is None and errs is not None, f'a member set {status}')
check(len(tag.sent()) == before and tag.ns.Raid.Get('event', e4.id).data.status == 'SignupsOpen',
      "a member's refused status change was sent or stored")
forge = tag.lua.eval('''function(id, author, status)
    local r = NS.Raid.Copy(NS.Raid.Get("event", id))
    r.base, r.v, r.ts, r.author, r.conflict = r.v, r.v + 1, GetServerTime(), author, nil
    r.data.status = status
    return r
end''')
for status in ('SignupsClosed', 'Cancelled', 'Completed'):
    for c in (gm, tiszt):
        dropped = c.ns.RaidSync.stats.dropped
        c.receive(tag.ns.Raid.EncodeRecord(forge(e4.id, 'Tag', status)), 'Tag-Forever', 'mem' + status[:4])
        check(c.ns.Raid.Get('event', e4.id).data.status == 'SignupsOpen' and c.ns.RaidSync.stats.dropped == dropped + 1,
              f"{c.name} took the member's {status}")
# the same from the officer of rank 1 is taken (the check is fair)
gm.receive(tag.ns.Raid.EncodeRecord(forge(e4.id, 'Tiszt', 'Completed')), 'Tiszt-Forever', 'offcomp')
check(gm.ns.Raid.Get('event', e4.id).data.status == 'Completed', "the rank 1 officer's Completed was not taken")

# ---------------------------------------------------------------------------------------------------------------
# an event nobody marked: 5 hours after its start it is still under Közelgő raidek, 7 hours after it is under Korábbi
# raidek, where an officer can still open it and mark it Completed (or Cancelled); a draft is not listed there
e5 = gm.save(name='Ötödik', start=START + 3 * 86400, deadline=START + 3 * 86400 - 3600)
e6 = gm.save(name='Hatodik', start=START + 3 * 86400, deadline=START + 3 * 86400 - 3600)
old_draft = gm.save(name='Régi vázlat', status='Draft', start=START + 3 * 86400, deadline=START + 3 * 86400 - 3600)
net.run(3)


def clock_to(seconds_after_start):
    for c in net.clients:
        c.g.SERVER_BASE = c.g.SERVER_BASE + (START + 3 * 86400 + seconds_after_start) - c.g.GetServerTime()


clock_to(5 * 3600)
check(e5.id in tiszt.listed() and e5.id not in tiszt.listed(past=True), '5 hours after its start the event left Közelgő')
clock_to(7 * 3600)
for c in (gm, tiszt, tag):
    up, past = c.listed(), c.listed(past=True)
    check(e5.id not in up and e5.id in past and e6.id in past,
          f'{c.name}: 7 hours after its start the unmarked event is not under Korábbi raidek ({up} / {past})')
    check(old_draft.id not in past, f'{c.name}: a draft is listed under Korábbi raidek')
check(tiszt.page(e5.id, past=True) and tiszt.shown('complete') and tiszt.shown('cancel'),
      'the officer cannot open the overdue event and mark it')
tiszt.g.Click(tiszt.g.KodoTimesRaidAction_complete)
check(tiszt.ns.Raid.Get('event', e5.id).data.status == 'Completed', 'Befejezés on the overdue event did not set Completed')
check(tiszt.page(e6.id, past=True), 'the officer cannot open the second overdue event')
tiszt.g.Click(tiszt.g.KodoTimesRaidAction_cancel)
tiszt.g.Click(tiszt.g.KodoTimesRaidConfirmYes)
check(tiszt.ns.Raid.Get('event', e6.id).data.status == 'Cancelled', 'Lemondás on the overdue event did not set Cancelled')
net.run(3)
for c in (gm, tag):
    check(c.ns.Raid.Get('event', e5.id).data.status == 'Completed' and c.ns.Raid.Get('event', e6.id).data.status
          == 'Cancelled' and {e5.id, e6.id} <= set(c.listed(past=True)), f'{c.name} did not get the overdue events marked')

# ---------------------------------------------------------------------------------------------------------------
# the tab's sync state and last successful sync; Újraszinkronizálás calls ns.RaidSync.Resync
alone = Client('Gm', 0, 21)
net = Guild(alone)
p = alone.settings()
check(p.sync.state.__text == 'Szinkron: még nem indult' and p.sync.last.__text == 'Utolsó sikeres szinkron: még nem volt',
      f'a fresh tab shows {p.sync.state.__text!r} / {p.sync.last.__text!r}')
calls = alone.lua.eval('''(function()
    local n, resync = { 0 }, NS.RaidSync.Resync
    NS.RaidSync.Resync = function(...) n[1] = n[1] + 1; return resync(...) end
    return n
end)()''')
hellos = sum(x.startswith('H~') for x in alone.payloads())
alone.g.Click(alone.g.KodoTimesRaidSettingsResync)
check(calls[1] == 1, f'Újraszinkronizálás called ns.RaidSync.Resync {calls[1]} time(s)')
check(p.sync.state.__text == 'Szinkronizálás folyamatban…', f'while syncing the tab shows {p.sync.state.__text!r}')
net.run(1)
check(sum(x.startswith('H~') for x in alone.payloads()) == hellos + 1, 'Újraszinkronizálás sent no HELLO')
net.run(11)
check('Nincs elérhető adatforrás' in p.sync.state.__text and p.sync.last.__text == 'Utolsó sikeres szinkron: még nem volt',
      f'without a source the tab shows {p.sync.state.__text!r} / {p.sync.last.__text!r}')
alone.save(name='Egyedül')
friend = Client('Tag', 4, 22)
net.clients.append(friend)
fp = friend.settings()
friend.g.Click(friend.g.KodoTimesRaidSettingsResync)
net.run(15)
st = friend.ns.RaidSync.Status()
check(st.state == 'synced' and st.lastSync is not None, f'the friend did not sync: {st.state}')
check(fp.sync.state.__text == 'Szinkron: naprakész'
      and fp.sync.last.__text == 'Utolsó sikeres szinkron: ' + friend.ns.RaidUI.FormatWhen(st.lastSync),
      f'after a sync the tab shows {fp.sync.state.__text!r} / {fp.sync.last.__text!r}')

# ---------------------------------------------------------------------------------------------------------------
# Hungarian ("Officer" is the guild's word here too), Theme.lua pieces only, as the window (tools/check_raid_data.py)
ENGLISH = re.compile(r'\b(Save|Delete|Edit|Cancel|Close|Reopen|Complete[d]?|Cancelled|Settings|Ranks?|Sync|'
                     r'Last|Open|Closed|Status|Read|only|Past|Raids|Error|None)\b')
src = (ADDON / 'RaidAdmin.lua').read_text(encoding='utf-8')
strings = re.findall(r'"([^"]*)"', src.split('local L = {')[1].split('\n}')[0])
check(strings and not [s for s in strings if ENGLISH.search(s)], f'RaidAdmin.lua L has English text: '
      f'{[s for s in strings if ENGLISH.search(s)]}')
code = '\n'.join(line.split('--')[0] for line in src.splitlines())
for banned in ('Template', 'GameFont', 'StaticPopup', 'SetFontObject', ':CreateFontString(', ':CreateTexture(', 'Morpheus'):
    check(banned not in code, f'RaidAdmin.lua uses {banned}')
on_screen = [t for c in (gm, tag, alone) for t in c.g.texts.values() if isinstance(t, str)]
english = sorted({t for t in on_screen if re.search(r'\b(Settings|Cancelled|Completed|SignupsClosed|Closed)\b', t)})
check(not english, f'English on the window: {english}')

# ---------------------------------------------------------------------------------------------------------------
# the TOC loads RaidAdmin.lua after RaidUI.lua and RaidSignups.lua, the version is 0.11.2 or later, the README has its
# entry and tests
toc = (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8')
version = re.search(r'^## Version:\s*(\S+)', toc, re.MULTILINE).group(1)
check('RaidAdmin.lua' in FILES and FILES.index('RaidAdmin.lua') == FILES.index('RaidSignups.lua') + 1
      and FILES.index('RaidSignups.lua') == FILES.index('RaidUI.lua') + 1,
      f'KodoTimes.toc lists {FILES}')
check(tuple(int(x) for x in version.split('.')) >= (0, 11, 2), f'the version {version} is not 0.11.2 or later')
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
# the officer ranks and the event's life came with 0.11.2: its changelog entry, whatever the version is now
entry = re.search(r'^0\.11\.2:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(entry is not None and 'Beállítások' in entry.group(0) and 'Korábbi raidek' in entry.group(0),
      'README.txt has no 0.11.2 changelog entry about Beállítások and Korábbi raidek')
check(re.search(r'^  GM és Officer .*\n(    \d\. .*\n(       .*\n)*){5}', readme, re.MULTILINE) is not None,
      'README.txt has no manual GM and Officer test case')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: only rank 0 is an officer until the Guild Master ticks a rank on Beállítások; the config REC reaches the '
      'guild (a returning client too) and receivers count the rank; configs from other ranks dropped, the tab read-only '
      'for them; Lezárás / Újranyitás set SignupsClosed / SignupsOpen from the version on screen and sync, the signup bar greyed out '
      'while closed and usable reopened, a signup made while open kept by a late client; Lemondás '
      '(confirmed) and Befejezés move the event from Közelgő to Korábbi raidek everywhere; a member cannot set a status, '
      'theirs is dropped, no life buttons for members; the tab shows the sync state and last sync, Újraszinkronizálás '
      'calls Resync; RaidAdmin.lua in the TOC after RaidUI.lua and RaidSignups.lua, version and README entry; '
      '0.12.1: the list headers\' arrows follow the open list, the signup bar has its six controls, a green Jelentkezem '
      'with a check mark, Visszavonom with a cross, the Szerep icon of the picked role')
