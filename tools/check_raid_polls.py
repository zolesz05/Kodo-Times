"""Check the polls (RaidPolls.lua, 0.17.0): several clients in Lua 5.1 with a stub WoW API and a guild channel, as
tools/check_raid_admin.py runs them.

The data and the sync: an officer's poll reaches another online client and one that logs in later (its HELLO); a poll
record written by a member (a new one, an edit, a close, a delete) is dropped by the others; a vote in someone else's
name, for an unknown answer, with two answers on a single-answer poll or with none is dropped; a vote dated after the
deadline or after the officer closed the poll is dropped, one dated before the close is kept even when it comes after
it; a vote that comes before its poll is set aside and taken once the poll is here; a changed vote counts only its new
answer; on a multi-answer poll the percentages are of the voters (2 voters ticking both answers: 100% each); a poll whose
deadline passed is listed under Lezárt szavazások without anybody writing a record; after a vote the answers and the type
of a poll are locked (the form greys them out, P.Save refuses them) while the title, the question and the deadline can
still be edited.
The tab: Szavazások after Beállítások with its icon; a member sees no Új szavazás, Szerkesztés, Lezárás or Törlés; votes
cast and changed from the tab (radio buttons on a single-answer poll, check boxes on a multi-answer one, Szavazat leadása,
"Leadtad a szavazatod: ..." and Szavazat módosítása); a closed poll is read only; Lezárás and Törlés after a
confirmation; the form's errors and its answers added and removed. The TOC, the version and the README.
0.17.1: a vote of Szijas Witchking, whose client gives only "Szijas" while Szijas Saruman is in the guild too, is stored
under his full name on another client.
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_polls.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_polls.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def stubs(script, name):
    return next(node.value.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = stubs('check_volume.py', 'STUBS')
RAID_STUBS = stubs('check_raid_data.py', 'RAID_STUBS')
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
ROSTER = [('Gm-Forever', 0), ('Tiszt-Forever', 1), ('Tag-Forever', 4), ('Masik-Forever', 4), ('Uj-Forever', 4)]
BASE = 1765000000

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


def items(t):
    return dict(t.items()) if t is not None else {}


class Client:
    def __init__(self, name, rank, seed, roster=None):
        self.name = name
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(RAID_STUBS)
        self.lua.execute(f'math.randomseed({seed})')
        self.g = self.lua.globals()
        self.g.myName, self.g.rankIndex = name, rank
        self.g.SetRoster(to_lua(self.lua, [[n, r] for n, r in (roster or ROSTER)]))
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS
        self.P = self.ns.RaidPolls
        self.read = 0
        self.mk = self.lua.eval('''function(rtype, id, v, ts, author, data, deleted)
            return { type = rtype, id = id, v = v, base = v - 1, ts = ts, author = author, data = data,
                     deleted = deleted or nil }
        end''')
        self.msg = 0

    def now(self):
        return self.g.GetServerTime()

    def sent(self):
        return list(self.g.sent.values())

    def poll(self, rid=None, base=None, **kw):
        """An officer saves a poll (P.Save); returns (rec, errs)."""
        f = {'title': 'Következő guild raid időpont', 'question': 'Melyik napon tartsuk a következő guild raidet?',
             'multi': False, 'deadline': self.now() + 86400,
             'options': [{'text': 'Péntek'}, {'text': 'Szombat'}, {'text': 'Vasárnap'}]}
        f.update(kw)
        rec, errs = self.g.Try(self.P.Save, rid, to_lua(self.lua, f), base)
        return rec, items(errs)

    def vote(self, pid, *choices):
        rec, errs = self.g.Try(self.P.Submit, pid, to_lua(self.lua, list(choices)))
        return rec, items(errs)

    def receive(self, rec):
        """A REC (a record built with self.mk, or one encoded by another client) from another client, straight to this
        one; returns True when it was dropped."""
        self.msg += 1
        dropped = self.ns.RaidSync.stats.dropped
        payload = 'R~' + (rec if isinstance(rec, str) else self.ns.Raid.EncodeRecord(rec))
        for m in self.ns.RaidSync.Envelope(payload, f'{self.name}{self.msg:04d}').values():
            self.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', m, 'GUILD', 'Valaki-Forever')
        return self.ns.RaidSync.stats.dropped > dropped

    def opt_ids(self, pid):
        return [o.id for o in self.P.Options(self.ns.Raid.Get('poll', pid)).values()]

    def results(self, pid):
        r = self.P.Results(pid)
        ids = self.opt_ids(pid)
        return r.voters, [r.counts[i] for i in ids], [r.percent[i] for i in ids]

    # (inside a class, Python would mangle .__shown: the stub frames' fields are read as ['__shown'] here)
    def tab(self):
        """The Szavazások tab, opened."""
        f = self.g.KodoTimesRaidFrame
        if f is None or not f['__shown']:
            self.g.SlashCmdList.KODOTIMES('raid')
        self.g.Click(self.g.KodoTimesRaidMainTab_polls)
        return self.g.KodoTimesRaidFrame.mainPanels.polls

    def listed(self):
        """{ 'active': [poll ids], 'closed': [poll ids] } as the tab's list shows them."""
        panel = self.tab()
        out = {}
        for g in panel.groups.values():
            out[g.key] = [r.id for r in g.list.values()]
        return out

    def select(self, pid):
        panel = self.tab()
        for i in range(1, 10):
            row = self.g['KodoTimesRaidPollRow' + str(i)]
            if row['__shown'] and row.pollId == pid:
                self.g.Click(row)
                return panel
        return None

    def shown(self, name):
        b = self.g[name]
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

    def clock(self, seconds):
        """Every client's server time moves on by seconds (no timers run)."""
        for c in self.clients:
            c.g.SERVER_BASE = c.g.SERVER_BASE + seconds


def setup(seed):
    gm, tiszt, tag = Client('Gm', 0, seed), Client('Tiszt', 1, seed + 1), Client('Tag', 4, seed + 2)
    net = Guild(gm, tiszt, tag)
    gm.ns.RaidAdmin.SetOfficerRanks(to_lua(gm.lua, [1]))   # rank 1 is an officer too
    net.run(3)
    check(tiszt.ns.Raid.CanOfficer() and tag.ns.Raid.CanOfficer(1) and not tag.ns.Raid.CanOfficer(),
          'the officer setup did not reach the guild')
    return gm, tiszt, tag, net


# ---------------------------------------------------------------------------------------------------------------
# an officer's poll reaches the other online clients, and a client that logs in later through its sync
gm, tiszt, tag, net = setup(10)
check(gm.P.L.tab == 'Szavazások', 'the tab is not called Szavazások')
poll, errs = tiszt.poll()
check(poll is not None and not errs, f'the rank 1 officer could not save a poll: {errs}')
pid = poll.id
check(poll.data.creator == 'Tiszt' and poll.data.created > 0 and poll.data.multi is False
      and len(list(poll.data.options.keys())) == 3, 'the poll\'s data is not as saved')
ids = tiszt.opt_ids(pid)
check(len(ids) == 3 and all(re.fullmatch(r'o[0-9a-f]+', i) for i in ids) and len(set(ids)) == 3,
      f'the answers do not have stable ids: {ids}')
check([o.text for o in tiszt.P.Options(poll).values()] == ['Péntek', 'Szombat', 'Vasárnap'],
      'the answers are not in their order')
net.run(3)
for c in (gm, tag):
    got = c.ns.Raid.Get('poll', pid)
    check(got is not None and got.data.title == 'Következő guild raid időpont' and c.opt_ids(pid) == ids,
          f'{c.name}: the officer\'s poll did not arrive')
    check(c.listed()['active'] == [pid], f'{c.name}: the poll is not under Aktív szavazások: {c.listed()}')
uj = Client('Uj', 4, 13)
net.clients.append(uj)
check(uj.ns.Raid.Get('poll', pid) is None, 'the late client has the poll before syncing')
uj.ns.RaidSync.Resync()
net.run(20)
check(uj.ns.Raid.Get('poll', pid) is not None and uj.opt_ids(pid) == ids and uj.ns.RaidSync.Status().state == 'synced',
      'the client logging in later did not get the poll at its sync')
check(uj.listed()['active'] == [pid], 'the late client does not list the poll under Aktív szavazások')

# a member cannot save, close or delete a poll
rec, errs = tag.poll(title='Tag szavazása')
check(rec is None and errs, 'a member saved a poll')
rec, errs = tag.g.Try(tag.P.Close, pid, None)
check(rec is None, 'a member closed a poll')
rec, errs = tag.g.Try(tag.P.Delete, pid, None)
check(rec is None and tag.ns.Raid.Get('poll', pid) is not None, 'a member deleted a poll')

# ---------------------------------------------------------------------------------------------------------------
# a poll record written by a member is dropped by the receivers: a new poll, an edit, a close, a delete
cur = gm.ns.Raid.Get('poll', pid)
data = gm.ns.Raid.Copy(cur.data)
forged_new = gm.ns.Raid.Copy(cur.data)
forged_new.title = 'Hamis szavazás'
check(gm.receive(gm.mk('poll', 'tagpoll0001', 1, gm.now(), 'Tag', forged_new)) and gm.ns.Raid.Get('poll', 'tagpoll0001') is None,
      'a new poll written by a member was taken')
edit = gm.ns.Raid.Copy(cur.data)
edit.title = 'Átírva'
check(gm.receive(gm.mk('poll', pid, cur.v + 1, gm.now(), 'Tag', edit))
      and gm.ns.Raid.Get('poll', pid).data.title == 'Következő guild raid időpont', 'a member\'s edit of a poll was taken')
shut = gm.ns.Raid.Copy(cur.data)
shut.closedAt = gm.now()
check(gm.receive(gm.mk('poll', pid, cur.v + 1, gm.now(), 'Tag', shut))
      and gm.ns.Raid.Get('poll', pid).data.closedAt is None, 'a member\'s close of a poll was taken')
check(gm.receive(gm.mk('poll', pid, cur.v + 1, gm.now(), 'Tag', None, True)) and gm.ns.Raid.Get('poll', pid) is not None,
      'a member\'s delete of a poll was taken')
# the same from an officer is taken (an edit relayed by anybody), and a broken poll even from an officer is not
check(not gm.receive(gm.mk('poll', pid, cur.v + 1, gm.now(), 'Tiszt', edit)) and gm.ns.Raid.Get('poll', pid).data.title == 'Átírva',
      'an officer\'s edit of a poll was dropped')
bad = gm.ns.Raid.Copy(cur.data)
bad.options = to_lua(gm.lua, {'o1': {'text': 'Egyetlen', 'order': 1}})
check(gm.receive(gm.mk('poll', 'badpoll0001', 1, gm.now(), 'Gm', bad)) and gm.ns.Raid.Get('poll', 'badpoll0001') is None,
      'a poll with one answer was taken')
# the poll's own rules: an answer id, 2-10 answers, no empty or doubled answer, a title, a question, a deadline, a type
for what, change in (('no title', {'title': ''}), ('a long title', {'title': 'x' * 61}), ('no question', {'question': ' '}),
                     ('a long question', {'question': 'k' * 201}), ('no deadline', {'deadline': None}),
                     ('no type', {'multi': None}), ('eleven answers', {'options': {f'o{i:x}': {'text': f'v{i}', 'order': min(i, 10)}
                                                                                  for i in range(1, 12)}}),
                     ('an empty answer', {'options': {'o1': {'text': 'a', 'order': 1}, 'o2': {'text': ' ', 'order': 2}}}),
                     ('a doubled answer', {'options': {'o1': {'text': 'a', 'order': 1}, 'o2': {'text': 'A', 'order': 2}}}),
                     ('a bad answer id', {'options': {'x1': {'text': 'a', 'order': 1}, 'o2': {'text': 'b', 'order': 2}}})):
    d = dict(items(cur.data))
    d.update(change)
    check(gm.P.ValidatePoll(to_lua(gm.lua, {k: v for k, v in d.items() if v is not None})) is not None,
          f'a poll with {what} is valid')
check(gm.P.ValidatePoll(cur.data) is None, 'a saved poll is not valid')

# ---------------------------------------------------------------------------------------------------------------
# votes: in someone else's name, an unknown answer, two answers on a single-answer poll, none: dropped
gm, tiszt, tag, net = setup(20)
poll, _ = gm.poll()
pid = poll.id
net.run(3)
a, b, c3 = tag.opt_ids(pid)


def vote_rec(client, voter, author, choices, ts=None, vid=None, v=1):
    d = {'poll': pid, 'player': voter, 'class': 'MAGE', 'choices': {k: True for k in choices}}
    return client.mk('vote', vid or f'{pid}:{voter}', v, ts or client.now(), author, to_lua(client.lua, d))


check(tag.receive(vote_rec(tag, 'Tiszt', 'Masik', [a])) and tag.ns.Raid.Get('vote', f'{pid}:Tiszt') is None,
      'a vote in someone else\'s name was taken')
check(tag.receive(vote_rec(tag, 'Masik', 'Masik', [a], vid=f'{pid}:Tiszt')), 'a vote under someone else\'s id was taken')
check(tag.receive(vote_rec(tag, 'Masik', 'Masik', ['o999999'])), 'a vote for an unknown answer was taken')
check(tag.receive(vote_rec(tag, 'Masik', 'Masik', [a, b])), 'a vote with two answers on a single-answer poll was taken')
check(tag.receive(vote_rec(tag, 'Masik', 'Masik', [])), 'a vote with no answer was taken')
check(tag.receive(tag.mk('vote', f'{pid}:Masik', 2, tag.now(), 'Masik', None, True)), 'a vote tombstone was taken')
check(tag.ns.Raid.Get('vote', f'{pid}:Masik') is None, 'one of the bad votes was stored')
check(not tag.receive(vote_rec(tag, 'Masik', 'Masik', [b])) and tag.results(pid)[0] == 1,
      'a good vote of another member was dropped')
# the same rules for our own vote
for choices, what in (([a, b], 'two answers'), ([], 'no answer'), (['o999999'], 'an unknown answer')):
    rec, errs = tag.vote(pid, *choices)
    check(rec is None and errs.get('choices'), f'the member saved a vote with {what}')

# ---------------------------------------------------------------------------------------------------------------
# votes dated after the deadline or after the close are dropped; one dated before the close is kept when it comes later
gm, tiszt, tag, net = setup(30)
poll, _ = gm.poll(deadline=gm.now() + 3600)
pid = poll.id
net.run(3)
a, b, c3 = tag.opt_ids(pid)
deadline = poll.data.deadline
check(tag.receive(vote_rec(tag, 'Masik', 'Masik', [a], ts=deadline + 5)), 'a vote dated after the deadline was taken')
check(tag.receive(vote_rec(tag, 'Masik', 'Masik', [a], ts=deadline)), 'a vote dated at the deadline was taken')
early = vote_rec(tag, 'Masik', 'Masik', [a])    # made now, while the poll is open; it arrives after the close
net.clock(600)
closed, errs = gm.g.Try(gm.P.Close, pid, None)
check(closed is not None and closed.data.closedAt == gm.now(), f'the officer could not close the poll: {items(errs)}')
net.run(3)
check(tag.ns.Raid.Get('poll', pid).data.closedAt == closed.data.closedAt and not tag.P.IsOpen(tag.ns.Raid.Get('poll', pid)),
      'the close did not reach the member')
check(tag.receive(vote_rec(tag, 'Masik', 'Masik', [b], ts=gm.now() + 1)), 'a vote dated after the close was taken')
check(not tag.receive(vote_rec(tag, 'Tiszt', 'Tiszt', [b], ts=gm.now() - 60)) and tag.results(pid)[1][1] == 1,
      'a vote dated before the close, arriving after it, was dropped')
check(not tag.receive(early) and tag.results(pid)[0] == 2, 'the vote made while the poll was open was dropped')
rec, errs = tag.vote(pid, a)
check(rec is None and errs.get('_') == tag.P.L.isClosed, 'the member voted on a closed poll')
rec, errs = gm.g.Try(gm.P.Close, pid, None)
check(rec is None, 'a closed poll was closed again')

# ---------------------------------------------------------------------------------------------------------------
# a vote that comes before its poll is set aside and taken once the poll is here
fresh = Client('Masik', 4, 40)
gm2 = Client('Gm', 0, 41)
poll, _ = gm2.poll()
pid = poll.id
a, b, c3 = gm2.opt_ids(pid)
held = fresh.ns.RaidSync.stats.held
dropped = fresh.ns.RaidSync.stats.dropped
fresh.receive(vote_rec(fresh, 'Tag', 'Tag', [b]))
check(fresh.ns.RaidSync.stats.held == held + 1 and fresh.ns.RaidSync.stats.dropped == dropped
      and fresh.ns.Raid.Get('vote', f'{pid}:Tag') is None, 'a vote before its poll was not set aside')
fresh.receive(gm2.ns.Raid.EncodeRecord(gm2.ns.Raid.Get('poll', pid)))
fresh.g.Advance(0.1)
got = fresh.ns.Raid.Get('vote', f'{pid}:Tag')
check(got is not None and fresh.results(pid)[1] == [0, 1, 0], 'the vote set aside was not taken once its poll arrived')
# ... but a vote for a deleted poll (its tombstone is here) is dropped, not set aside
gm2.g.Try(gm2.P.Delete, pid, None)
fresh.receive(gm2.ns.Raid.EncodeRecord(gm2.ns.Raid.Records()[f'poll:{pid}']))
check(fresh.ns.Raid.Get('poll', pid) is None, 'the officer\'s delete did not remove the poll')
check(fresh.receive(vote_rec(fresh, 'Uj', 'Uj', [a])), 'a vote for a deleted poll was not dropped')

# ---------------------------------------------------------------------------------------------------------------
# votes from the tab: a changed vote counts only its new answer; the percentages; the bar; read only once closed
gm, tiszt, tag, net = setup(50)
masik = Client('Masik', 4, 53)
net.clients.append(masik)
masik.ns.RaidSync.Resync()
net.run(15)
poll, _ = gm.poll()
pid = poll.id
net.run(3)
a, b, c3 = tag.opt_ids(pid)
panel = tag.select(pid)
check(panel is not None and panel.detail['__shown'], 'the member could not open the poll')
bar = panel.detail.bar
check(tag.shown('KodoTimesRaidPollSubmit') and tag.g.KodoTimesRaidPollSubmit.__enabled is False
      and not tag.shown('KodoTimesRaidPollChange'), 'before picking an answer Szavazat leadása is not shown greyed out')
opts = [tag.g['KodoTimesRaidPollOption' + str(i)] for i in (1, 2, 3)]
check(all(o['__shown'] and o.round['__shown'] and not o.square['__shown'] and o.__enabled is not False for o in opts)
      and [o.text.__text for o in opts] == ['Péntek', 'Szombat', 'Vasárnap'] and not tag.shown('KodoTimesRaidPollOption4'),
      'a single-answer poll does not show its three answers with radio buttons')
tag.g.Click(opts[0])
tag.g.Click(opts[1])
check([bool(o.ticked) for o in opts] == [False, True, False], 'a single-answer poll keeps more than one answer picked')
tag.g.Click(tag.g.KodoTimesRaidPollSubmit)
mine = tag.P.MyVote(pid)
check(mine is not None and list(mine.data.choices.keys()) == [b], 'Szavazat leadása did not save the vote for Szombat')
check(bar.text.__text.endswith('Szombat') and 'Leadtad a szavazatod:' in bar.text.__text
      and tag.shown('KodoTimesRaidPollChange') and not tag.shown('KodoTimesRaidPollSubmit')
      and all(o.__enabled is False for o in opts), f'after voting the bar says {bar.text.__text!r}')
net.run(3)
check(gm.results(pid) == (1, [0, 1, 0], [0, 100, 0]), f'the officer counts {gm.results(pid)}')
votes = gm.select(pid).detail.votes
check(votes.title.__text == 'Szavazatok (1)' and votes.rows[1].name.__text == 'Tag'
      and votes.rows[1].choice.__text == 'Szombat', 'the officer\'s Szavazatok list does not show the member\'s vote')
# change it: Szavazat módosítása, Péntek, Szavazat leadása
tag.select(pid)
tag.g.Click(tag.g.KodoTimesRaidPollChange)
check(tag.shown('KodoTimesRaidPollSubmit') and tag.shown('KodoTimesRaidPollCancelVote') and opts[1].ticked
      and opts[0].__enabled is not False, 'Szavazat módosítása does not start from the vote with the answers usable')
tag.g.Click(opts[0])
tag.g.Click(tag.g.KodoTimesRaidPollSubmit)
net.run(3)
for c in (gm, tag, masik):
    check(c.results(pid) == (1, [1, 0, 0], [100, 0, 0]), f'{c.name}: after the change the result is {c.results(pid)}')
check(tag.P.MyVote(pid).v == 2 and list(tag.P.MyVote(pid).data.choices.keys()) == [a], 'the changed vote is not v2 for Péntek')
masik.vote(pid, b)
net.run(3)
check(gm.results(pid) == (2, [1, 1, 0], [50, 50, 0]), f'two voters on two answers give {gm.results(pid)}')
check(gm.select(pid).detail.header.voters.__text == '2 szavazó', 'the header does not say 2 szavazó')

# a multi-answer poll: check boxes; 2 voters both ticking both answers: 100% each
multi, _ = gm.poll(title='Mit farmoljunk?', multi=True, options=[{'text': 'Onyxia'}, {'text': 'Barrow'}, {'text': 'BG'}])
mid = multi.id
net.run(3)
m1, m2, m3 = tag.opt_ids(mid)
tag.select(mid)
mopts = [tag.g['KodoTimesRaidPollOption' + str(i)] for i in (1, 2, 3)]
check(all(o.square['__shown'] and not o.round['__shown'] for o in mopts), 'a multi-answer poll has no check boxes')
tag.g.Click(mopts[0])
tag.g.Click(mopts[1])
check([bool(o.ticked) for o in mopts] == [True, True, False], 'two answers cannot be ticked on a multi-answer poll')
tag.g.Click(tag.g.KodoTimesRaidPollSubmit)
masik.vote(mid, m1, m2)
net.run(3)
for c in (gm, tag, masik):
    check(c.results(mid) == (2, [2, 2, 0], [100, 100, 0]), f'{c.name}: the multi-answer result is {c.results(mid)}')
gm.select(mid)
check([gm.g['KodoTimesRaidPollOption' + str(i)].pct.__text for i in (1, 2, 3)] == ['100%', '100%', '0%'],
      'the tab does not show 100% / 100% / 0%')
rec, errs = masik.vote(mid)
check(rec is None, 'an empty vote was saved on a multi-answer poll')

# a poll whose deadline passed: under Lezárt szavazások without a new record; read only, the vote still shown
short, _ = gm.poll(title='Gyors kérdés', deadline=gm.now() + 600)
sid = short.id
net.run(3)
tag.vote(sid, tag.opt_ids(sid)[0])
net.run(3)
before = [len(c.sent()) for c in net.clients]
records = [len(list(c.ns.Raid.Records().keys())) for c in net.clients]
check(all(sid in c.listed()['active'] for c in net.clients), 'the short poll is not active before its deadline')
net.clock(601)
for c in net.clients:
    got = c.listed()
    check(sid in got['closed'] and sid not in got['active'], f'{c.name}: the expired poll is listed {got}')
check([len(c.sent()) for c in net.clients] == before and [len(list(c.ns.Raid.Records().keys())) for c in net.clients] == records,
      'a client wrote or sent something when the poll expired')
panel = tag.select(sid)
check(not tag.shown('KodoTimesRaidPollSubmit') and not tag.shown('KodoTimesRaidPollChange')
      and all(tag.g['KodoTimesRaidPollOption' + str(i)].__enabled is False for i in (1, 2, 3))
      and tag.P.L.yours in panel.detail.bar.text.__text and panel.detail.header.status.text.__text == 'Lezárva',
      f'the expired poll is not read only for the member: {panel.detail.bar.text.__text!r}')
before_v = tag.P.MyVote(sid).v
tag.g.Click(tag.g.KodoTimesRaidPollOption2)
tag.g.Run(tag.g.KodoTimesRaidPollSubmit, 'OnClick')
check(tag.P.MyVote(sid).v == before_v, 'a vote was changed on an expired poll')
panel = masik.select(sid)
check(panel.detail.bar.text.__text == masik.P.L.notVoted, 'a member who did not vote is not told so on a closed poll')

# ---------------------------------------------------------------------------------------------------------------
# the officer's buttons: none for a member; Lezárás and Törlés after a confirmation; the form
for c, officer in ((gm, True), (tiszt, True), (tag, False)):
    c.select(pid)
    for name in ('KodoTimesRaidPollNew', 'KodoTimesRaidPollEdit', 'KodoTimesRaidPollClose', 'KodoTimesRaidPollDelete'):
        check(c.shown(name) == officer, f'{c.name}: {name} shown is {c.shown(name)}')
    c.select(sid)
    check(not c.shown('KodoTimesRaidPollClose') and c.shown('KodoTimesRaidPollEdit') == officer,
          f'{c.name}: Lezárás on a closed poll, or Szerkesztés wrong')
check(gm.g.KodoTimesRaidMainTab_polls.icon.__texture == gm.ns.RaidUI.ICONS.polls, 'the Szavazások tab has no icon')
gm.select(pid)
gm.g.Click(gm.g.KodoTimesRaidPollClose)
check(gm.g.KodoTimesRaidConfirm['__shown'], 'Lezárás did not ask first')
gm.g.Click(gm.g.KodoTimesRaidConfirmNo)
check(gm.P.IsOpen(gm.ns.Raid.Get('poll', pid)), 'Mégse closed the poll')
gm.g.Click(gm.g.KodoTimesRaidPollClose)
gm.g.Click(gm.g.KodoTimesRaidConfirmYes)
net.run(3)
for c in (gm, tag):
    check(not c.P.IsOpen(c.ns.Raid.Get('poll', pid)) and pid in c.listed()['closed'],
          f'{c.name}: Lezárás did not close the poll for everybody')
gm.select(pid)
gm.g.Click(gm.g.KodoTimesRaidPollDelete)
gm.g.Click(gm.g.KodoTimesRaidConfirmYes)
net.run(3)
for c in (gm, tag, masik):
    rec = c.ns.Raid.Records()[f'poll:{pid}']
    check(rec is not None and rec.deleted and c.ns.Raid.Get('poll', pid) is None
          and pid not in c.listed()['active'] + c.listed()['closed'], f'{c.name}: Törlés did not leave a tombstone')

# the form: errors, answers added and removed, a new poll published
panel = gm.tab()
gm.g.Click(gm.g.KodoTimesRaidPollNew)
form = panel.form
check(form['__shown'] and form.heading.__text == 'Új szavazás' and gm.shown('KodoTimesRaidPollFormOpt2')
      and not gm.shown('KodoTimesRaidPollFormOpt3') and not gm.shown('KodoTimesRaidPollFormOptDel1'),
      'the new poll form does not start with two answers that cannot be removed')
gm.g.KodoTimesRaidPollFormDeadline.SetText(gm.g.KodoTimesRaidPollFormDeadline, 'holnap')
gm.g.Click(gm.g.KodoTimesRaidPollFormSave)
check(gm.g.KodoTimesRaidPollFormTitle.err.__text == gm.P.L.needTitle
      and gm.g.KodoTimesRaidPollFormQuestion.err.__text == gm.P.L.needQuestion
      and gm.g.KodoTimesRaidPollFormDeadline.err.__text == gm.P.L.badDate and form.optErr.__text == gm.P.L.emptyOption,
      'the empty form did not mark the title, the question, the date and the answers')
gm.g.KodoTimesRaidPollFormTitle.SetText(gm.g.KodoTimesRaidPollFormTitle, 'Loot szabály')
gm.g.KodoTimesRaidPollFormQuestion.SetText(gm.g.KodoTimesRaidPollFormQuestion, 'Milyen loot legyen Onyxián?')
past = gm.ns.RaidUI.FormatInput(gm.now() - 3600)
gm.g.KodoTimesRaidPollFormDeadline.SetText(gm.g.KodoTimesRaidPollFormDeadline, past)
for i in range(3):
    gm.g.Click(gm.g.KodoTimesRaidPollFormOptAdd)
check(form.count == 5 and gm.shown('KodoTimesRaidPollFormOpt5') and gm.shown('KodoTimesRaidPollFormOptDel1'),
      'Válasz hozzáadása did not add answers')
for i, text in enumerate(['Rotáció', 'Need / greed', 'DKP', 'Loot council', 'Törlendő'], 1):
    gm.g['KodoTimesRaidPollFormOpt' + str(i)].SetText(gm.g['KodoTimesRaidPollFormOpt' + str(i)], text)
gm.g.Click(gm.g.KodoTimesRaidPollFormOptDel3)
check(form.count == 4 and [gm.g['KodoTimesRaidPollFormOpt' + str(i)].GetText(gm.g['KodoTimesRaidPollFormOpt' + str(i)])
                           for i in range(1, 5)] == ['Rotáció', 'Need / greed', 'Loot council', 'Törlendő'],
      'removing the third answer did not move the others up')
gm.g.Click(gm.g.KodoTimesRaidPollFormOptDel4)
gm.g.Click(gm.g.KodoTimesRaidPollFormSave)
check(gm.g.KodoTimesRaidPollFormDeadline.err.__text == gm.P.L.pastDeadline, 'a deadline in the past was not marked')
gm.g.KodoTimesRaidPollFormDeadline.SetText(gm.g.KodoTimesRaidPollFormDeadline, gm.ns.RaidUI.FormatInput(gm.now() + 7200))
gm.g.Click(gm.g.KodoTimesRaidPollFormKind_multi)
gm.g.Click(gm.g.KodoTimesRaidPollFormSave)
new = [r for r in gm.ns.Raid.List('poll').values() if r.data.title == 'Loot szabály']
check(len(new) == 1 and new[0].data.multi is True and [o.text for o in gm.P.Options(new[0]).values()]
      == ['Rotáció', 'Need / greed', 'Loot council'] and not form['__shown'] and panel.detail['__shown']
      and panel.detail.rec.id == new[0].id, 'the form did not publish the multi-answer poll with three answers')
lid = new[0].id
net.run(3)
check(tag.ns.Raid.Get('poll', lid) is not None, 'the published poll did not reach the member')

# ---------------------------------------------------------------------------------------------------------------
# Szerkesztés after a vote: the answers and the type locked, the title, the question and the deadline still editable
before_ids = gm.opt_ids(lid)
gm.select(lid)
gm.g.Click(gm.g.KodoTimesRaidPollEdit)
check(form['__shown'] and form.heading.__text == 'Szavazás szerkesztése' and not form.locked
      and gm.g.KodoTimesRaidPollFormOpt1.__enabled is not False, 'without votes the answers are locked')
gm.g.Click(gm.g.KodoTimesRaidPollFormCancel)
tag.vote(lid, tag.opt_ids(lid)[1])
net.run(3)
gm.select(lid)
gm.g.Click(gm.g.KodoTimesRaidPollEdit)
check(form.locked and all(gm.g['KodoTimesRaidPollFormOpt' + str(i)].__enabled is False for i in (1, 2, 3))
      and not gm.shown('KodoTimesRaidPollFormOptAdd') and not any(gm.shown(f'KodoTimesRaidPollFormOptDel{i}') for i in (1, 2, 3))
      and gm.g.KodoTimesRaidPollFormKind_single.__enabled is False and form.lockNote['__shown'],
      'after a vote the form does not lock the answers and the type')
gm.g.Click(gm.g.KodoTimesRaidPollFormKind_single)
check(form.multi is True, 'the type changed on a locked form')
gm.g.KodoTimesRaidPollFormTitle.SetText(gm.g.KodoTimesRaidPollFormTitle, 'Loot szabály (javítva)')
gm.g.KodoTimesRaidPollFormQuestion.SetText(gm.g.KodoTimesRaidPollFormQuestion, 'Melyik loot legyen?')
later = gm.ns.Raid.Get('poll', lid).data.deadline + 86400
gm.g.KodoTimesRaidPollFormDeadline.SetText(gm.g.KodoTimesRaidPollFormDeadline, gm.ns.RaidUI.FormatInput(later))
gm.g.Click(gm.g.KodoTimesRaidPollFormSave)
net.run(3)
for c in (gm, tag):
    got = c.ns.Raid.Get('poll', lid)
    check(got.data.title == 'Loot szabály (javítva)' and got.data.question == 'Melyik loot legyen?'
          and got.data.deadline == later and c.opt_ids(lid) == before_ids and got.data.multi is True,
          f'{c.name}: the edit after a vote did not change the title, question and deadline only')
check(tag.results(lid)[1] == [0, 1, 0], 'the vote moved after the edit')
# the API refuses changed answers or type once a vote is here
cur = gm.ns.Raid.Get('poll', lid)
same = [{'id': o.id, 'text': o.text} for o in gm.P.Options(cur).values()]
for what, kw in (('an added answer', {'options': same + [{'text': 'Új'}]}), ('a removed answer', {'options': same[:2]}),
                 ('a renamed answer', {'options': [dict(same[0], text='Más')] + same[1:]}), ('the type', {'multi': False})):
    f = {'title': cur.data.title, 'question': cur.data.question, 'deadline': cur.data.deadline, 'multi': True, 'options': same}
    f.update(kw)
    rec, errs = gm.g.Try(gm.P.Save, lid, to_lua(gm.lua, f), None)
    check(rec is None and items(errs).get('options') == gm.P.L.lockedErr, f'P.Save changed {what} after a vote')
f = {'title': 'Csak a cím', 'question': cur.data.question, 'deadline': cur.data.deadline, 'multi': True, 'options': same}
rec, errs = gm.g.Try(gm.P.Save, lid, to_lua(gm.lua, f), None)
check(rec is not None and gm.opt_ids(lid) == before_ids, 'P.Save refused a title change after a vote')

# ---------------------------------------------------------------------------------------------------------------
# more closed polls than the list has rows: the paging line and the mouse wheel bring the oldest into view, it opens
gm, tiszt, tag, net = setup(70)
made = []
for i in range(12):
    rec, errs = gm.poll(title=f'Régi kérdés {i + 1}', deadline=gm.now() + 600 + i * 60)
    check(rec is not None, f'the officer could not save poll {i + 1}: {errs}')
    made.append(rec.id)
net.run(30)
net.clock(3600)
oldest, newest = made[0], made[-1]


def side_rows(c):
    out = []
    for i in range(1, 10):
        row = c.g['KodoTimesRaidPollRow' + str(i)]
        if row['__shown']:
            out.append(row.pollId)
    return out


for c in (gm, tag):
    check(c.listed()['closed'] == list(reversed(made)), f'{c.name}: the closed polls are not newest first')
    first = side_rows(c)
    fit = len(first)
    check(0 < fit < 12 and first[0] == newest and oldest not in first,
          f'{c.name}: the first page of Lezárt szavazások is {first}')
    more = c.g.KodoTimesRaidPollMoreClosed
    check(c.shown('KodoTimesRaidPollMoreClosed') and more.text.__text == f'+ még {12 - fit} szavazás',
          f'{c.name}: the paging line says {more.text.__text!r}')
    c.g.Click(more)
    page2 = side_rows(c)
    check(page2 and page2[-1] == oldest and len(page2) == fit,
          f'{c.name}: the paging line did not bring the oldest closed poll into view: {page2}')
    check(more.text.__text == f'{13 - fit}–12 / 12 · vissza az elejére', f'{c.name}: on the last page the line says '
          f'{more.text.__text!r}')
    panel = c.select(oldest)
    check(panel is not None and panel.detail.rec.id == oldest and panel.detail['__shown']
          and panel.detail.header.title.__text == 'Régi kérdés 1', f'{c.name}: the oldest closed poll does not open')
    c.g.Click(more)
    check(side_rows(c) == first, f'{c.name}: from the last page the paging line did not go back to the first')
    # the mouse wheel over the group's rows: one poll down, and back up
    c.g.Run(c.g.KodoTimesRaidPollRow1, 'OnMouseWheel', -1)
    check(side_rows(c) == list(reversed(made))[1:fit + 1], f'{c.name}: the mouse wheel did not move the list one down')
    check(more.text.__text == f'2–{fit + 1} / 12 · tovább', f'{c.name}: the scrolled line says {more.text.__text!r}')
    for _ in range(20):
        c.g.Run(c.g.KodoTimesRaidPollRow1, 'OnMouseWheel', -1)
    check(side_rows(c)[-1] == oldest, f'{c.name}: the mouse wheel does not reach the oldest closed poll')
    for _ in range(20):
        c.g.Run(c.g.KodoTimesRaidPollRow1, 'OnMouseWheel', 1)
    check(side_rows(c) == first, f'{c.name}: the mouse wheel does not go back to the newest')
# a deleted poll shrinks the list: the page stays within it
c.g.Click(more)
for pid in made[:4]:
    gm.g.Try(gm.P.Delete, pid, None)
net.run(30)
tag.tab()
rows_now = side_rows(tag)
check(oldest not in rows_now and len(rows_now) == min(fit, 8) and rows_now[-1] == made[4],
      f'after deleting the four oldest the member lists {rows_now}')

# ---------------------------------------------------------------------------------------------------------------
# Hungarian, Theme.lua pieces only (as the window, tools/check_raid_data.py)
ENGLISH = re.compile(r'\b(Poll|Polls|Vote[sd]?|Voting|Save|Delete|Edit|Cancel|Close[d]?|Open|Active|Answer[s]?|Question|'
                     r'Title|Deadline|Error|None|Submit|Results?)\b')
src = (ADDON / 'RaidPolls.lua').read_text(encoding='utf-8')
strings = re.findall(r'"([^"]*)"', src.split('local L = {')[1].split('\n}')[0])
check(strings and not [s for s in strings if ENGLISH.search(s)],
      f'RaidPolls.lua L has English text: {[s for s in strings if ENGLISH.search(s)]}')
code = '\n'.join(line.split('--')[0] for line in src.splitlines())
for banned in ('Template', 'GameFont', 'StaticPopup', 'SetFontObject', ':CreateFontString(', ':CreateTexture(', 'Morpheus'):
    check(banned not in code, f'RaidPolls.lua uses {banned}')
check('C.violet' not in code and 'C.cyan' not in code and 'C.navy' not in code, 'RaidPolls.lua uses an arcane-glass colour')

# ---------------------------------------------------------------------------------------------------------------
# the TOC loads RaidPolls.lua after RaidInvite.lua, the version is after 0.16.5, the README has its parts
toc = (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8')
version = re.search(r'^## Version:\s*(\S+)', toc, re.MULTILINE).group(1)
check('RaidPolls.lua' in FILES and FILES.index('RaidPolls.lua') == FILES.index('RaidInvite.lua') + 1,
      f'KodoTimes.toc lists {FILES}')
check(tuple(int(x) for x in version.split('.')) >= (0, 17, 0), f'the version {version} is not 0.17.0 or later')
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
entry = re.search(r'^0\.17\.0:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(entry is not None and 'Szavazások' in entry.group(0), 'README.txt has no 0.17.0 changelog entry about Szavazások')
check(re.search(r'^  - Szavazások \(0\.17\.0\)', readme, re.MULTILINE) is not None, 'README.txt does not describe Szavazások')
check(re.search(r'^  Szavazások \(0\.17\.0.*\n(    \d\. .*\n(       .*\n)*){6}', readme, re.MULTILINE) is not None,
      'README.txt has no manual Szavazások test case')

# ---------------------------------------------------------------------------------------------------------------
# 0.17.1 (#80): two members share the first name Szijas (Szijas Witchking rank 5, Szijas Saruman rank 4) and the game
# gives Szijas Witchking's client only "Szijas", with a title in front of his PvP name or none: his vote is saved under
# "Szijas Witchking" (found in the guild roster), and the other client stores and counts it
SZ_ROSTER = ROSTER + [('Szijas Witchking-Forever', 5), ('Szijas Saruman-Forever', 4)]
for seed, pvp in ((70, 'Private Szijas Witchking'), (72, None)):
    s_gm, sz = Client('Gm', 0, seed, roster=SZ_ROSTER), Client('Szijas', 5, seed + 1, roster=SZ_ROSTER)
    sz.lua.execute('function UnitPVPName() return pvpName end')
    sz.g.pvpName = pvp
    s_net = Guild(s_gm, sz)
    poll, errs = s_gm.poll()
    s_net.run(3)
    pid = poll.id
    check(sz.ns.Raid.Get('poll', pid) is not None and sz.ns.Raid.Me() == 'Szijas Witchking',
          f'PvP name {pvp!r}: Szijas has the poll {sz.ns.Raid.Get("poll", pid) is not None}, Raid.Me {sz.ns.Raid.Me()!r}')
    dropped = s_gm.ns.RaidSync.stats.dropped
    first = sz.opt_ids(pid)[0]
    rec, errs = sz.vote(pid, first)
    s_net.run(3)
    got = s_gm.ns.Raid.Get('vote', f'{pid}:Szijas Witchking')
    check(rec is not None and not errs and got is not None and got.author == 'Szijas Witchking'
          and got.data.player == 'Szijas Witchking' and items(got.data.choices) == {first: True}
          and s_gm.ns.RaidSync.stats.dropped == dropped and s_gm.results(pid)[0] == 1,
          f'PvP name {pvp!r}: the other client stored {got and (got.author, got.data.player)}, errs {errs}, '
          f'dropped +{s_gm.ns.RaidSync.stats.dropped - dropped}')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: an officer\'s poll reaches the online guild and a client logging in later; member-written polls (new, edit, '
      'close, delete) dropped; votes in another\'s name, for an unknown answer, two answers on a single-answer poll or '
      'none dropped; votes dated after the deadline or the close dropped, one dated before the close kept when it comes '
      'later; a vote before its poll set aside and taken; a changed vote counts its new answer only; multi-answer '
      'percentages of the voters (100% / 100%); an expired poll under Lezárt szavazások with nothing written; the answers '
      'and the type locked after a vote, title, question and deadline still editable; members see no officer buttons; '
      'Lezárás and Törlés confirmed and synced; older closed polls paged and scrolled into view and opened; the form\'s errors, answers added and removed; 0.17.1: '
      'a vote of Szijas Witchking, whose client says only "Szijas", stored and counted on another client; TOC, version and README')
