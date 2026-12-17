"""Check the Raid Management sync (KODORAID, 0.11.0): several clients in Lua 5.1 with a stub WoW API and a guild channel.

Drafts only for officers and publishing (REC to the guild), a long description cut into chunks of at most 255 bytes and
put together unchanged, the token bucket, GUILD addon messages only (no chat), the returning client's HELLO / INDEX /
REQ / REC with tombstones, duplicates and an unknown protocol version, noSource after 10 s with Resync and lastSync,
and two officers editing from the same base: the same winner everywhere and the loser kept as the conflict.
0.16.1 (#68): a slow sync (an INDEX over 10 s, records over 30 s) is no noSource while it comes and ends synced, a
give-up is undone by the late records, a source gone offline mid-transfer and a HELLO nobody answers among other
messages still end as noSource (the latter at the cap), and the docs describe it.
0.16.2: a signup saved behind a long bulk queue (catch-up re-broadcasts) arrives within 5 s, the bucket still kept and
the bulk messages in their order; a message given up after 3 refused sends leaves none of its chunks in the queue, even
with urgent ones between them; a 120+ chunk INDEX at one chunk a second is put together, a half-built message silent for
more than 60 s is dropped (59 s: kept).
Uses the stubs of tools/check_volume.py (STUBS) and tools/check_raid_data.py (RAID_STUBS).
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_sync.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_sync.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def stubs(script, name):
    return next(node.value.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = stubs('check_volume.py', 'STUBS')
RAID_STUBS = stubs('check_raid_data.py', 'RAID_STUBS')
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
ROSTER = [('Gm-Forever', 0), ('Tiszt-Forever', 1), ('Tag-Forever', 4), ('Uj-Forever', 4)]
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
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS
        self.read = 0   # how many of its sent messages the guild has heard

    def sent(self):
        return list(self.g.sent.values())

    def event(self, **kw):
        data = {'name': 'Hyjal este', 'raid': 'hyjal', 'size': 20, 'start': START, 'deadline': START - 3600,
                'targets': {'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7}, 'desc': '', 'status': 'SignupsOpen'}
        data.update(kw)
        return to_lua(self.lua, data)

    def save(self, rid=None, base=None, **kw):
        rec, errs = self.g.Try(self.ns.Raid.Save, 'event', rid, self.event(**kw), base)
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


class Guild:
    """The GUILD addon channel: every message reaches every online client, its sender too (as WoW echoes it)."""

    def __init__(self, *clients):
        self.clients = list(clients)
        self.paused = False   # a split: messages wait until it is over

    def deliver(self):
        if self.paused:
            return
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


def names(c):
    return sorted(r.data.name for r in c.ns.Raid.List('event').values())


# ---------------------------------------------------------------------------------------------------------------
# a draft: officers list it, members do not; publishing makes it SignupsOpen and sends it as a REC
gm, tag = Client('Gm', 0, 1), Client('Tag', 4, 2)
net = Guild(gm, tag)
draft = gm.save(name='Vázlat raid', status='Draft')
net.run(2)
check(names(gm) == ['Vázlat raid'], f'the officer lists {names(gm)}, expected the draft')
check(names(tag) == [] and tag.ns.Raid.Records()['event:' + draft.id] is not None,
      f'the member lists {names(tag)} (the draft must be stored but not listed)')
before = len(gm.sent())
gm.g.SlashCmdList.KODOTIMES('raid')
gm.g.Click(gm.g.KodoTimesRaidRow1)
gm.g.Click(gm.g.KodoTimesRaidAction_edit)
gm.g.Click(gm.g.KodoTimesRaidFormPublish)
pub = gm.ns.Raid.Get('event', draft.id)
check(pub.data.status == 'SignupsOpen' and pub.v == 2, f'after Publikálás the status is {pub.data.status}, v{pub.v}')
recs = [p for p in gm.payloads(before) if p.startswith('R~')]
decoded = [gm.ns.Raid.DecodeRecord(p[2:]) for p in recs]
check(len(recs) == 1 and decoded[0].id == draft.id and decoded[0].data.status == 'SignupsOpen' and decoded[0].v == 2,
      f'publishing sent {len(recs)} REC message(s)')
net.run(2)
check(names(tag) == ['Vázlat raid'] and tag.ns.Raid.Get('event', draft.id).data.status == 'SignupsOpen',
      f'after publishing the member lists {names(tag)}')

# a 1000+ character description with accents, "~", "|", "%" and a line break: chunks of at most 255 bytes, unchanged
desc = ('Árvíztűrő tükörfúrógép ~ ŐŰ őű | %41 ;=, és {}:\n' * 30)[:1100]
check(len(desc) >= 1000, 'the test description is too short')
before = len(gm.sent())
long_rec = gm.save(name='Hosszú', desc=desc)
net.run(30)
chunks = [s for s in gm.sent()[before:] if s.prefix == 'KODORAID']
check(len(chunks) > 4, f'the long description went in {len(chunks)} message(s)')
check(max(s.len for s in chunks) <= 255, f'a chunk is {max(s.len for s in chunks)} bytes')
got = tag.ns.Raid.Get('event', long_rec.id)
check(got is not None and got.data.desc == desc, 'the long description did not arrive unchanged')
check(all(s.utf8 for s in chunks), 'a chunk is cut inside a UTF-8 character')
# the cutting itself, with every alignment of 2- and 3-byte letters: whole characters, <= 255 bytes, joined unchanged
cut = gm.lua.eval('''function(text)
    local whole, longest, joined = true, 0, {}
    for _, m in ipairs(NS.RaidSync.Envelope(text, "abc1234")) do
        whole = whole and Utf8(m)
        longest = math.max(longest, #m)
        joined[#joined + 1] = m:match("^[^~]*~[^~]*~[^~]*~[^~]*~(.*)$")
    end
    return whole, longest, table.concat(joined) == text
end''')
for text in ('ő' * 400, 'a' + 'ő' * 400, '€' * 300, 'a' + '€' * 300, 'aa' + '€' * 300):
    whole, longest, same = cut(text)
    check(whole and longest <= 255 and same, f'Envelope of {text[:3]!r}...: whole characters {whole}, longest {longest} bytes, '
          f'joined unchanged {same}')

# token bucket, GUILD only, nothing to the chat; even with /kodo guild off and inside a raid instance
gm.g.KodoTimesDB.guild = False
gm.lua.execute('function IsInInstance() return true, "raid" end')
before = len(gm.sent())
for i in range(6):
    gm.save(name=f'Sok {i}', desc=desc[:600])
net.run(60)
burst = [s for s in gm.sent()[before:]]
times = [s.t for s in burst]
check(len(burst) > 20, f'only {len(burst)} messages for six long events')
B, R = gm.ns.RaidSync.BUCKET_MAX, gm.ns.RaidSync.BUCKET_RATE
over = [(times[i], times[j], j - i + 1) for i in range(len(times)) for j in range(i, len(times))
        if j - i + 1 > B + R * (times[j] - times[i]) + 1e-6]
check(not over, f'the token bucket ({B} + {R}/s) was exceeded: {over[:3]}')
check(all(s.chan == 'GUILD' and s.target is None for c in (gm, tag) for s in c.sent()),
      f'a message went elsewhere than GUILD: {[(s.prefix, s.chan) for c in (gm, tag) for s in c.sent() if s.chan != "GUILD"]}')
check(all(s.prefix in ('KODORAID', 'MOTEVEPAL') for c in (gm, tag) for s in c.sent()), 'an unknown prefix was used')
check(len(gm.g.chatSent) == 0 and len(tag.g.chatSent) == 0, 'something went to the chat (SendChatMessage)')
check(sorted(names(tag)) == sorted(names(gm)), f'with /kodo guild off in a raid the member got {len(names(tag))} of {len(names(gm))}')
gm.g.KodoTimesDB.guild = True

# in combat nothing leaves; after combat it does. A refused send is tried again.
gm.g.inCombat = True
before = len(gm.sent())
c1 = gm.save(name='Harc közben')
net.run(5)
check(len(gm.sent()) == before, 'a message left in combat')
gm.g.inCombat = False
gm.g.FireEvent('PLAYER_REGEN_ENABLED')
net.run(3)
check(tag.ns.Raid.Get('event', c1.id) is not None, 'the record saved in combat did not arrive after combat')
gm.g.sendFails = 2
c2 = gm.save(name='Újrapróba')
net.run(8)
check(tag.ns.Raid.Get('event', c2.id) is not None, 'a refused send was not tried again')

# no guild: nothing is sent at all
gm.g.inGuild = False
before = len(gm.sent())
gm.ns.RaidSync.Resync()
net.run(3)
check(len(gm.sent()) == before and gm.ns.RaidSync.Status().state == 'noGuild', 'without a guild a HELLO went out')
gm.g.inGuild = True

# ---------------------------------------------------------------------------------------------------------------
# a client back from offline: HELLO at login, then the missing records and the tombstones
gm, tiszt = Client('Gm', 0, 11), Client('Tiszt', 1, 12)
net = Guild(gm, tiszt)
keep = gm.save(name='Marad')
gone = gm.save(name='Törölt')
gm.ns.Raid.Delete('event', gone.id, None)
net.run(2)
uj = Client('Uj', 4, 13)
uj.online = False
net.clients.append(uj)
later = gm.save(name='Közben')
net.run(2)
uj.online, uj.read = True, len(uj.sent())
check(names(uj) == [], 'the offline client got records')
uj.g.FireEvent('PLAYER_LOGIN')
net.run(9.5)
check(not any(p.startswith('H~') for p in uj.payloads()), 'the HELLO went out before 10 s')
net.run(1)
check(any(p.startswith('H~') for p in uj.payloads()), 'no HELLO 10 s after login')
net.run(30)
check(names(uj) == ['Közben', 'Marad'], f'after the HELLO the returning client lists {names(uj)}')
tomb = uj.ns.Raid.Records()['event:' + gone.id]
check(tomb is not None and tomb.deleted and tomb.v == 2, 'the returning client did not get the tombstone')
check(uj.ns.RaidSync.Status().state == 'synced' and uj.ns.RaidSync.Status().lastSync is not None,
      f'after the sync the state is {uj.ns.RaidSync.Status().state}')
indexes = [p for c in (gm, tiszt) for p in c.payloads() if p.startswith('I~')]
check(len(indexes) == 1, f'{len(indexes)} INDEX answers to one HELLO, expected 1 (the others stay quiet)')

# a duplicated REC changes nothing (a new envelope, so it is not the transport's duplicate)
changes = uj.lua.eval('(function() local n = {0} NS.Raid.OnChange(function() n[1] = n[1] + 1 end) return n end)()')
rec_payload = 'R~' + gm.ns.Raid.EncodeRecord(gm.ns.Raid.Get('event', keep.id))
for msgid in ('dup0001', 'dup0002'):
    for m in uj.ns.RaidSync.Envelope(rec_payload, msgid).values():
        uj.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', m, 'GUILD', 'Gm-Forever')
check(names(uj) == ['Közben', 'Marad'] and changes[1] == 0 and uj.ns.Raid.Get('event', keep.id).v == 1,
      f'a duplicated REC changed something: {names(uj)}, {changes[1]} change(s)')
# another protocol version is dropped
newer = gm.ns.Raid.Get('event', keep.id)
other = 'R~' + gm.ns.Raid.EncodeRecord(gm.lua.eval('''function(r) local c = NS.Raid.Copy(r); c.v = 9; c.base = 1
    c.data.name = "Jövő"; return c end''')(newer))
dropped = uj.ns.RaidSync.stats.dropped
for m in uj.ns.RaidSync.Envelope(other, 'vers001').values():
    uj.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', '2' + m[1:], 'GUILD', 'Gm-Forever')
check(uj.ns.Raid.Get('event', keep.id).data.name == 'Marad' and uj.ns.RaidSync.stats.dropped > dropped,
      'a message of protocol version 2 was not dropped')
for m in uj.ns.RaidSync.Envelope(other, 'vers002').values():   # the same with our version: taken (the check is fair)
    uj.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', m, 'GUILD', 'Gm-Forever')
check(uj.ns.Raid.Get('event', keep.id).data.name == 'Jövő', 'the same message with protocol version 1 was not taken')
# a whisper or a raid message on the prefix is ignored
for m in uj.ns.RaidSync.Envelope('R~' + gm.ns.Raid.EncodeRecord(gm.save(name='Suttogás')), 'whsp001').values():
    uj.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', m, 'WHISPER', 'Gm-Forever')
check('Suttogás' not in names(uj), 'a whispered KODORAID record was taken')

# ---------------------------------------------------------------------------------------------------------------
# nobody answers: noSource after 10 s, Resync sends the HELLO again; a sync with an answer sets lastSync
alone = Client('Gm', 0, 21)
net = Guild(alone)
alone.ns.RaidSync.Resync()
net.run(9.5)
check(alone.ns.RaidSync.Status().state == 'syncing', f'before 10 s the state is {alone.ns.RaidSync.Status().state}')
net.run(1)
st = alone.ns.RaidSync.Status()
check(st.state == 'noSource' and st.lastSync is None, f'after 10 s without an answer the state is {st.state}')
alone.g.SlashCmdList.KODOTIMES('raid')
check('Nincs elérhető adatforrás' in alone.g.KodoTimesRaidFrame.syncText.__text, 'the window does not show noSource')
check(alone.g.KodoTimesRaidFrame.lastSyncText.__text == 'Utolsó sikeres szinkron: még nem volt', 'the window shows a last sync')
hellos = sum(p.startswith('H~') for p in alone.payloads())
alone.g.Click(alone.g.KodoTimesRaidResync)
net.run(1)
check(sum(p.startswith('H~') for p in alone.payloads()) == hellos + 1, 'Újraszinkronizálás did not send the HELLO again')
alone.save(name='Egyedül')
friend = Client('Tiszt', 1, 22)
net.clients.append(friend)
friend.ns.RaidSync.Resync()
net.run(15)
st = friend.ns.RaidSync.Status()
check(st.state == 'synced' and st.lastSync and abs(st.lastSync - friend.g.GetServerTime()) <= 15 and names(friend) == ['Egyedül'],
      f'a sync with an answer: state {st.state}, lastSync {st.lastSync}, events {names(friend)}')
first = st.lastSync
net.run(30)
friend.ns.RaidSync.Resync()
net.run(15)
check(friend.ns.RaidSync.Status().lastSync > first, 'a second successful sync did not move lastSync')
friend.g.SlashCmdList.KODOTIMES('raid')
check(friend.g.KodoTimesRaidFrame.syncText.__text == 'Szinkron: naprakész'
      and friend.g.KodoTimesRaidFrame.lastSyncText.__text.startswith('Utolsó sikeres szinkron: '), 'the window does not show the sync')
# the source holds an event this client rejects (a status of a later release): it is dropped, the sync still ends
# as synced with lastSync, and no REQ is repeated for it
friend.online = False   # alone is the only source
later_rel = alone.save(name='Lezárt')
net.run(2)
alone.lua.eval('''function(id) local r = NS.Raid.Records()["event:" .. id]; r.v = r.v + 1; r.base = r.v - 1
    r.data.status = "Closed" end''')(later_rel.id)
newer_cl = Client('Uj', 4, 23)
net.clients.append(newer_cl)
newer_cl.ns.RaidSync.Resync()
net.run(15)
st = newer_cl.ns.RaidSync.Status()
check(st.state == 'synced' and st.lastSync is not None and st.pending == 0 and names(newer_cl) == ['Egyedül'],
      f'with a record it rejects the sync ended as {st.state}, lastSync {st.lastSync}, pending {st.pending}, '
      f'events {names(newer_cl)}')
reqs = [p for p in newer_cl.payloads() if p.startswith('Q~')]
check(len(reqs) == 1, f'{len(reqs)} REQ(s) for a sync with one rejected record, expected 1')
net.run(60)
check(newer_cl.ns.RaidSync.Status().state == 'synced', 'the sync fell back to noSource after a rejected record')
# the same with a record whose data this client cannot even read (a later release's value encoding, made here by
# wrapping the source's EncodeRecord): its key, still readable, settles the request
alone.lua.eval('''function(id) local r = NS.Raid.Records()["event:" .. id]; r.v = r.v + 1; r.base = r.v - 1
    r.data.status = "SignupsOpen"
    local enc = NS.Raid.EncodeRecord
    NS.Raid.EncodeRecord = function(rec)
        local s = enc(rec)
        if rec.id == id then s = s:gsub("~[^~]*$", "~zLater") end
        return s
    end end''')(later_rel.id)
check(alone.ns.Raid.EncodeRecord(alone.ns.Raid.Get('event', later_rel.id)).endswith('~zLater')
      and newer_cl.ns.Raid.DecodeRecord(alone.ns.Raid.EncodeRecord(alone.ns.Raid.Get('event', later_rel.id))) is None,
      'the test record is still readable')
newer_cl.ns.RaidSync.Resync()
net.run(15)
st = newer_cl.ns.RaidSync.Status()
check(st.state == 'synced' and st.pending == 0 and names(newer_cl) == ['Egyedül'],
      f'with an unreadable record the sync ended as {st.state}, pending {st.pending}, events {names(newer_cl)}')

# ---------------------------------------------------------------------------------------------------------------
# 0.16.1: a large guild's sync arrives slowly (1 message a second): the client waits while it comes, finishes it even
# after a give-up, and still gives up when nothing comes (the source went offline) or at the cap


def made(seed, count, desc=''):
    """count events saved by a client in no guild channel (nothing it sends is heard): their encodings."""
    maker = Client('Gm', 0, seed)
    return [maker.ns.Raid.EncodeRecord(maker.save(name=f'Régi {i:03}', desc=desc)) for i in range(count)]


def give(c, encoded):
    """Put records into a client's store without sending anything (as if it had them from an earlier sync)."""
    for e in encoded:
        c.ns.Raid.Merge(c.ns.Raid.DecodeRecord(e))


def step(net, before_deliver=None, dt=0.25):
    for c in net.clients:
        c.g.Advance(dt)
    if before_deliver:
        before_deliver()
    net.deliver()


def watch(net, c, seconds, every=None):
    """Run the guild, noting c's sync state after every step: [(c's GetTime(), state)]. every(t) runs before a step."""
    states, t = [], 0.0
    while t < seconds - 1e-9:
        if every:
            every(t)
        step(net)
        t += 0.25
        states.append((c.g.GetTime(), c.ns.RaidSync.Status().state))
    return states


def sent_at(c, kind, start=0):
    """GetTime() of every first chunk c sent of a kind of message (H, I, Q, R) since index start."""
    return [s.t for s in c.sent()[start:] if s.prefix == 'KODORAID' and s.msg.split('~', 4)[2] == '1'
            and s.msg.split('~', 4)[4].startswith(kind + '~')]


def chunks_at(c, kind, start=0):
    """GetTime() of every chunk c sent of the messages of a kind since index start."""
    ids = {s.msg.split('~', 4)[1] for s in c.sent()[start:] if s.prefix == 'KODORAID'
           and s.msg.split('~', 4)[2] == '1' and s.msg.split('~', 4)[4].startswith(kind + '~')}
    return [s.t for s in c.sent()[start:] if s.prefix == 'KODORAID' and s.msg.split('~', 4)[1] in ids]


def count(c):
    return len(list(c.ns.Raid.Records().keys()))


def first_state(states, state):
    return next((t for t, s in states if s == state), None)


big = made(71, 200)   # 200 records: an INDEX of 20+ chunks, longer than 10 s at 1 message a second
SYNC_MAX_WAIT = gm.ns.RaidSync.SYNC_MAX_WAIT
check(SYNC_MAX_WAIT >= 60 and gm.ns.RaidSync.NO_SOURCE_AFTER == 10, f'the cap is {SYNC_MAX_WAIT} s')

# the source's INDEX takes longer than 10 s: no noSource while it comes, then synced with every record
src, back = Client('Gm', 0, 72), Client('Uj', 4, 73)
give(src, big)
give(back, big[:195])
net = Guild(src, back)
back.ns.RaidSync.Resync()
states = watch(net, back, 90)
hello_t = sent_at(back, 'H')[0]
index_end = max(chunks_at(src, 'I'))
check(index_end - hello_t > 10, f'the test INDEX arrived {index_end - hello_t:.1f} s after the HELLO, expected over 10 s')
st = back.ns.RaidSync.Status()
check(st.state == 'synced' and st.pending == 0 and st.lastSync is not None
      and count(back) == count(src) == 200,
      f'after an INDEX of {index_end - hello_t:.1f} s the sync ended as {st.state}, pending {st.pending}, '
      f'{count(back)} of {count(src)} records')
check(first_state(states, 'noSource') is None, f'noSource at {first_state(states, "noSource")} while the INDEX still came')

# the records asked for take longer than 30 s (10 long ones, about 11 s each): one REQ, synced, the window shows it
longs = made(74, 20, desc=desc)
src, back = Client('Gm', 0, 75), Client('Uj', 4, 76)
give(src, longs)
give(back, longs[:10])
net = Guild(src, back)
back.ns.RaidSync.Resync()
states = watch(net, back, 150)
req_t = sent_at(back, 'Q')
rec_end = max(chunks_at(src, 'R'))
check(req_t and rec_end - req_t[0] > 30, f'the requested records arrived {rec_end - req_t[0]:.1f} s after the REQ, '
      'expected over 30 s')
st = back.ns.RaidSync.Status()
check(st.state == 'synced' and st.pending == 0 and count(back) == 20,
      f'after records of {rec_end - req_t[0]:.1f} s the sync ended as {st.state}, pending {st.pending}, '
      f'{count(back)} of 20 records')
check(first_state(states, 'noSource') is None, f'noSource at {first_state(states, "noSource")} while the records still came')
check(len(req_t) == 1, f'{len(req_t)} REQs while the records kept coming, expected 1 (a round with progress is no try)')
back.g.SlashCmdList.KODOTIMES('raid')
check(back.g.KodoTimesRaidFrame.syncText.__text == 'Szinkron: naprakész',
      f'after the slow sync the window shows {back.g.KodoTimesRaidFrame.syncText.__text!r}')

# fallen back to noSource (the source is busy: in combat it sends nothing), then the records come: synced, lastSync moves
src, back = Client('Gm', 0, 77), Client('Uj', 4, 78)
three = made(79, 3)
give(src, three[:1])
give(back, three[:1])
net = Guild(src, back)
back.ns.RaidSync.Resync()
net.run(15)
first = back.ns.RaidSync.Status().lastSync
check(back.ns.RaidSync.Status().state == 'synced' and first is not None, 'the first sync did not end as synced')
give(src, three[1:])
net.run(30)
start_src, start_back = len(src.sent()), len(back.sent())
back.ns.RaidSync.Resync()
for _ in range(80):   # until the source's whole INDEX has left; then it goes into combat before anyone hears it
    if any(p.startswith('I~') for p in src.payloads(start_src)):
        break
    step(net, lambda: any(p.startswith('I~') for p in src.payloads(start_src)) and setattr(src.g, 'inCombat', True))
check(src.g.inCombat, 'the source sent no INDEX')
net.run(45)
st = back.ns.RaidSync.Status()
check(st.state == 'noSource' and st.pending == 2 and st.lastSync == first,
      f'with the answer held back 45 s: {st.state}, pending {st.pending}, lastSync moved {st.lastSync != first}')
check(len(sent_at(back, 'Q', start_back)) == 3, f'{len(sent_at(back, "Q", start_back))} REQs before the give-up, expected 3')
back.g.SlashCmdList.KODOTIMES('raid')
check('Nincs elérhető adatforrás' in back.g.KodoTimesRaidFrame.syncText.__text, 'the window does not show the give-up')
src.g.inCombat = False
src.g.FireEvent('PLAYER_REGEN_ENABLED')
net.run(10)
st = back.ns.RaidSync.Status()
check(st.state == 'synced' and st.pending == 0 and st.lastSync is not None and st.lastSync > first
      and count(back) == 3,
      f'the late records left the sync as {st.state}, pending {st.pending}, lastSync {first} -> {st.lastSync}, '
      f'{count(back)} of 3 records')
check(back.g.KodoTimesRaidFrame.syncText.__text == 'Szinkron: naprakész',
      f'after the late records the window shows {back.g.KodoTimesRaidFrame.syncText.__text!r}')

# the source goes offline in the middle of its INDEX: noSource 10 s after the last chunk, well within the cap
src, back = Client('Gm', 0, 81), Client('Uj', 4, 82)
give(src, big)
net = Guild(src, back)
back.ns.RaidSync.Resync()
states = watch(net, back, 60, every=lambda t: t >= 8 and setattr(src, 'online', False))
hello_t = sent_at(back, 'H')[0]
gave_up = first_state(states, 'noSource')
check(gave_up is not None and gave_up - hello_t <= SYNC_MAX_WAIT and states[-1][1] == 'noSource'
      and count(back) == 0,
      f'offline in the middle of the INDEX: noSource at {gave_up and gave_up - hello_t} s, ends {states[-1][1]}')
check(gave_up is not None and gave_up - hello_t > 10,
      f'offline in the middle of the INDEX: noSource {gave_up and gave_up - hello_t} s after the HELLO, while it still came')

# the source goes offline in the middle of the records: three REQs without progress, then noSource within the cap
src, back = Client('Gm', 0, 83), Client('Uj', 4, 84)
give(src, longs)
net = Guild(src, back)
back.ns.RaidSync.Resync()
states = watch(net, back, SYNC_MAX_WAIT + 30, every=lambda t: 0 < back.ns.RaidSync.Status().pending < 20
               and setattr(src, 'online', False))
hello_t = sent_at(back, 'H')[0]
gave_up = first_state(states, 'noSource')
got = count(back)
check(0 < got < 20, f'the source went offline after {got} of 20 records, expected in the middle')
check(gave_up is not None and gave_up - hello_t <= SYNC_MAX_WAIT and states[-1][1] == 'noSource'
      and back.ns.RaidSync.Status().pending == 20 - got,
      f'offline in the middle of the records: noSource at {gave_up and gave_up - hello_t} s, ends {states[-1][1]}, '
      f'pending {back.ns.RaidSync.Status().pending}')
check(len(sent_at(back, 'Q')) == 3, f'{len(sent_at(back, "Q"))} REQs after the source went offline, expected 3')

# the source keeps sending (its own new events) but never the records asked for (it lost them after its INDEX): the
# source's sending holds the REQ off only until the cap, then three REQs without progress give noSource
src, back = Client('Gm', 0, 87), Client('Uj', 4, 88)
give(src, three)
net = Guild(src, back)
start_src = len(src.sent())
back.ns.RaidSync.Resync()
wipe = 'local r = NS.Raid.Records() for k in pairs(r) do r[k] = nil end'
for _ in range(80):   # the whole INDEX has left: the records go before anyone hears it
    if any(p.startswith('I~') for p in src.payloads(start_src)):
        break
    step(net, lambda: any(p.startswith('I~') for p in src.payloads(start_src)) and src.lua.execute(wipe))
check(count(src) == 0 and back.ns.RaidSync.Status().pending == 3, 'the source did not lose the records after its INDEX')
states = watch(net, back, SYNC_MAX_WAIT + 60, every=lambda t: t % 5 == 0 and src.save(name=f'Új {t}'))
hello_t = sent_at(back, 'H')[0]
gave_up = first_state(states, 'noSource')
check(gave_up is not None and SYNC_MAX_WAIT <= gave_up - hello_t <= SYNC_MAX_WAIT + 40 and states[-1][1] == 'noSource'
      and len(sent_at(back, 'Q')) == 3,
      f'with a source that sends, but not the records: noSource {gave_up and gave_up - hello_t} s after the HELLO, '
      f'{len(sent_at(back, "Q"))} REQs')

# messages keep coming, yet nobody answers the HELLO (another client without data, calling HELLO every 5 s): the cap
lonely, talker = Client('Gm', 0, 85), Client('Tag', 4, 86)
net = Guild(lonely, talker)
lonely.ns.RaidSync.Resync()
states = watch(net, lonely, SYNC_MAX_WAIT + 20, every=lambda t: t % 5 == 0 and talker.ns.RaidSync.Resync())
hello_t = sent_at(lonely, 'H')[0]
gave_up = first_state(states, 'noSource')
check(gave_up is not None and SYNC_MAX_WAIT - 10 < gave_up - hello_t <= SYNC_MAX_WAIT + 1 and states[-1][1] == 'noSource',
      f'with other messages but no answer: noSource {gave_up and gave_up - hello_t} s after the HELLO, '
      f'expected at the {SYNC_MAX_WAIT} s cap')

# ---------------------------------------------------------------------------------------------------------------
# two officers save from the same base at the same time: the same winner on both, the loser kept as the conflict


def officers(seed):
    a, b = Client('Gm', 0, seed), Client('Tiszt', 1, seed + 1)
    net = Guild(a, b)
    a.ns.Raid.Save('config', 'guild', to_lua(a.lua, {'officerRanks': [1]}), None)
    base = a.save(name='Eredeti')
    net.run(3)
    return a, b, net, base


for order in ('same time', 'b first', 'split'):
    a, b, net, base = officers({'same time': 31, 'b first': 41, 'split': 61}[order])
    check(b.ns.Raid.CanOfficer() and b.ns.Raid.Get('event', base.id) is not None, 'the second officer did not get the event')
    if order == 'same time':   # neither has heard the other
        a.save(rid=base.id, base=1, name='A változata')
        b.save(rid=base.id, base=1, name='B változata')
    elif order == 'split':      # neither hears the other for a while; B saves 2 s later
        net.paused = True
        a.save(rid=base.id, base=1, name='A változata')
        net.run(2)
        b.save(rid=base.id, base=1, name='B változata')
        net.run(2)
        net.paused = False
    else:                       # B's edit arrives first; A saves a form opened at version 1
        b.save(rid=base.id, base=1, name='B változata')
        net.run(3)
        a.save(rid=base.id, base=1, name='A változata')
    net.run(5)
    ra, rb = a.ns.Raid.Get('event', base.id), b.ns.Raid.Get('event', base.id)
    check(ra.data.name == rb.data.name and a.ns.Raid.Digest(ra) == b.ns.Raid.Digest(rb),
          f'{order}: the officers keep different versions: {ra.data.name!r} and {rb.data.name!r}')
    lost = {'A változata', 'B változata'} - {ra.data.name}
    check(ra.conflict is not None and rb.conflict is not None and {ra.conflict.data.name} == lost == {rb.conflict.data.name},
          f'{order}: the losing version is not kept as the conflict on both')
    if order == 'b first':
        check(ra.data.name == 'A változata', 'a later save from an older form did not win (it is the newest version)')
    if order == 'split':
        check(ra.data.name == 'B változata', 'of two saves from the same base the later one did not win')
    a.g.SlashCmdList.KODOTIMES('raid')
    a.g.Click(a.g.KodoTimesRaidRow1)
    check(a.g.KodoTimesRaidFrame.header.conflict.__shown, f'{order}: the window shows no Ütközés')
    # resolving it: a new edit from the winner clears the conflict everywhere
    a.save(rid=base.id, base=ra.v, name='Rendezve')
    net.run(5)
    check(a.ns.Raid.Get('event', base.id).conflict is None and b.ns.Raid.Get('event', base.id).conflict is None
          and b.ns.Raid.Get('event', base.id).data.name == 'Rendezve', f'{order}: a newer edit did not clear the conflict')

# a delete against an edit from the same base: still one winner everywhere
a, b, net, base = officers(51)
a.ns.Raid.Delete('event', base.id, 1)
b.save(rid=base.id, base=1, name='B változata')
net.run(5)
ra, rb = a.ns.Raid.Records()['event:' + base.id], b.ns.Raid.Records()['event:' + base.id]
check(a.ns.Raid.Digest(ra) == b.ns.Raid.Digest(rb) and ra.conflict is not None and rb.conflict is not None,
      'a delete and an edit from the same base ended differently or without a conflict')

# 0.16.1 (#68): the docs describe the new timeout: README.txt's sync paragraph, manual test and changelog, README.md
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
toc_version = re.search(r'^## Version:\s*(\S+)', (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8'), re.MULTILINE).group(1)
entry = re.search(r'^0\.16\.1:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in toc_version.split('.')) >= (0, 16, 1) and entry and 'Nincs elérhető adatforrás' in entry.group(0)
      and '2 perc' in entry.group(0), f'README.txt has no 0.16.1 changelog entry for the sync timeout (version {toc_version})')
desc_part = readme.split('KÉZI TESZTEK')[0]
check('ha 10 mp alatt senki nem válaszol' not in desc_part and '2 perc alatt sem jön válasz' in desc_part
      and 'mégis megérkezik' in desc_part, 'README.txt\'s sync paragraph does not describe the new timeout')
manual = readme.split('KÉZI TESZTEK')[1] if 'KÉZI TESZTEK' in readme else ''
check('2 percen belül "Szinkron: naprakész"' in manual, 'README.txt has no manual test of a slow sync')
md = (root / 'README.md').read_text(encoding='utf-8')
check('Ha 10 másodpercen belül senki nem válaszol' not in md and '2 perc alatt sem jön válasz' in md
      and 'mégis megérkezik' in md, 'README.md does not describe the new sync timeout')
# ---------------------------------------------------------------------------------------------------------------
# 0.16.2 (#70): a save made here (a signup) goes out ahead of the bulk sync traffic already queued, the bucket still
# kept; only the bulk traffic stays behind it


def bucket_over(c, msgs):
    times = [s.t for s in msgs]
    B, R = c.ns.RaidSync.BUCKET_MAX, c.ns.RaidSync.BUCKET_RATE
    return [(times[i], times[j], j - i + 1) for i in range(len(times)) for j in range(i, len(times))
            if j - i + 1 > B + R * (times[j] - times[i]) + 1e-6]


def msgid(s):
    return s.msg.split('~', 4)[1]


gm, tag = Client('Gm', 0, 71), Client('Tag', 4, 72)
net = Guild(gm, tag)
bulk = [gm.save(name=f'Tömeg {i}', desc=desc) for i in range(6)]
net.run(90)
check(gm.ns.RaidSync.Status().queued == 0 and len(names(tag)) == 6, 'the long events did not reach the member first')
before = len(gm.sent())
# the catch-up re-broadcasts of OnIndex (Sync.Broadcast without urgent): a long bulk queue
for rec in bulk:
    gm.ns.RaidSync.Broadcast(rec)
net.run(2)
queued_bulk = gm.ns.RaidSync.Status().queued
check(queued_bulk > 40, f'only {queued_bulk} bulk chunks wait, the test needs a long bulk queue')
saved_at = gm.g.now
signed, errs = gm.g.Try(gm.ns.RaidSignups.Submit, bulk[0].id, 'Attending', 'DPS', 'sürgős', None)
check(signed is not None, f'the signup was not saved: {errs}')
arrived = None
for _ in range(400):
    net.run(0.25)
    if tag.ns.Raid.Records()[f'signup:{bulk[0].id}:Gm'] is not None:
        arrived = gm.g.now - saved_at
        break
left = gm.ns.RaidSync.Status().queued
check(arrived is not None and arrived <= 5 and left > 20,
      f'the signup saved behind {queued_bulk} bulk chunks arrived after {arrived} s with {left} chunks still queued')
net.run(90)
burst = [s for s in gm.sent()[before:] if s.prefix == 'KODORAID']
over = bucket_over(gm, burst)
check(gm.ns.RaidSync.Status().queued == 0 and not over, f'with an urgent save the token bucket was exceeded: {over[:3]}')
# the bulk messages kept their order: apart from the signup (which may land between two chunks of one, the receiver
# joins chunks by message id), each one's chunks left in a row, in the order the re-broadcasts were queued
sig_id = next(msgid(s) for s in burst if s.msg.split('~', 4)[4].startswith('R~signup'))
order = []
for s in burst:
    if msgid(s) != sig_id and (not order or order[-1] != msgid(s)):
        order.append(msgid(s))
bulk_ids = order
check(len(bulk_ids) == len(set(bulk_ids)) == 6 and bulk_ids == sorted(bulk_ids, key=lambda i: int(i[6:], 16)),
      f'the bulk messages were reordered or split: {order}')

# a message given up after 3 refused sends leaves none of its chunks in the queue, even with urgent ones between them
# (the queue is taken from RaidSend's upvalue and the urgent chunks moved in between the bulk message's own)
upvalue = gm.lua.eval('''function(fn, name)
    local i = 1
    while true do
        local n, v = debug.getupvalue(fn, i)
        if not n then return nil end
        if n == name then return v end
        i = i + 1
    end
end''')
gm.g.inCombat = True
lost = gm.lua.eval('''function(r) local c = NS.Raid.Copy(r); c.id = "elveszo0001"; c.data.name = "Elvész"
    return c end''')(bulk[1])
gm.ns.RaidSync.Broadcast(lost)
urgent_rec = gm.save(name='Sürgős közben')
queue = upvalue(gm.ns.RaidSend, 'queue')
items = list(queue.values())
check(items and items[0].urgent and not items[-1].urgent, 'the urgent save was not queued ahead of the bulk message')
gm.lua.eval('''function(q)
    local urgent, bulk = {}, {}
    for _, it in ipairs(q) do if it.urgent then urgent[#urgent + 1] = it else bulk[#bulk + 1] = it end end
    for k = #q, 1, -1 do q[k] = nil end
    for k = 1, 2 do q[#q + 1] = bulk[k] end
    for _, it in ipairs(urgent) do q[#q + 1] = it end
    for k = 3, #bulk do q[#q + 1] = bulk[k] end
end''')(queue)
items = list(queue.values())
lost_id = items[0].id
check(len(items) > 4 and items[2].urgent and items[-1].id == lost_id, 'the test queue is not bulk, urgent, bulk')
before = len(gm.sent())
gm.g.sendFails = 3
gm.g.inCombat = False
gm.g.FireEvent('PLAYER_REGEN_ENABLED')
net.run(15)
left = [it.id for it in queue.values()]
check(lost_id not in left and not left, f'chunks of the given up message stayed in the queue: {left}')
check(all(msgid(s) != lost_id for s in gm.sent()[before:]), 'a chunk of the given up message was sent')
check(tag.ns.Raid.Get('event', urgent_rec.id) is not None and tag.ns.Raid.Records()['event:elveszo0001'] is None,
      'after the give-up the urgent save did not arrive, or the given up message did')

# ---------------------------------------------------------------------------------------------------------------
# 0.16.2 (#70): a half-built message is kept while its chunks keep coming: a 120+ chunk INDEX at one chunk a second is
# put together; one that gets no new chunk for more than 60 s is dropped (59 s: still kept)


def index_for(c, entries):
    """c asks (HELLO); returns the INDEX payload answering it with that many made-up records."""
    c.ns.RaidSync.Resync()
    c.g.Advance(1)
    nonce = next(p[2:] for p in c.payloads() if p.startswith('H~'))
    return 'I~' + nonce + '~srcabc~' + ';'.join(f'event%3A{i:012x},1,abcd1234' for i in range(entries))


def feed(c, chunks, gap=1.0):
    for m in chunks:
        c.g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', m, 'GUILD', 'Gm-Forever')
        c.g.Advance(gap)


big = Client('Uj', 4, 75)
payload = index_for(big, 1100)
chunks = list(big.ns.RaidSync.Envelope(payload, 'srcabc1').values())
check(120 <= len(chunks) <= 500, f'the long INDEX is {len(chunks)} chunks, the test needs 120 to 500')
feed(big, chunks)
st = big.ns.RaidSync.Status()
check(st.pending == 1100, f'a {len(chunks)}-chunk INDEX at one chunk a second was not put together: pending {st.pending}')
for gap, kept in ((61, False), (59, True)):
    c = Client('Uj', 4, 76 + gap)
    payload = index_for(c, 100)
    chunks = list(c.ns.RaidSync.Envelope(payload, 'srcabc2').values())
    feed(c, chunks[:-1])
    c.g.Advance(gap)
    feed(c, chunks[-1:])
    st = c.ns.RaidSync.Status()
    check((st.pending == 100) == kept, f'{len(chunks)} chunks, the last {gap} s after the others: pending {st.pending}, '
          f'expected the message {"kept" if kept else "dropped"}')

# 0.16.2 (#70): the changelog entry and the sync paragraph describe the urgent saves, the reassembly and early signups
entry = re.search(r'^0\.16\.2:.*?(?=^\S|\Z)', readme, re.MULTILINE | re.DOTALL)
check(tuple(int(x) for x in toc_version.split('.')) >= (0, 16, 2) and entry and 'előtt megy ki' in entry.group(0)
      and '60 mp csend' in entry.group(0) and 'eseménye előtt' in entry.group(0),
      f'README.txt has no 0.16.2 changelog entry for the urgent saves (version {toc_version})')
check('nagy szinkronforgalom előtt megy ki' in desc_part, 'README.txt\'s sync paragraph does not describe the urgent saves')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: drafts only for officers, publishing sends a SignupsOpen REC; a 1100-character description in <= 255-byte '
      'chunks arrives unchanged; token bucket kept, GUILD addon messages only, no chat, combat waits, refused sends '
      'retried; a returning client gets records and tombstones after HELLO, one INDEX per HELLO, duplicates and protocol 2 '
      'dropped; noSource after 10 s, Resync sends HELLO, lastSync moves; 0.16.1: an INDEX over 10 s and records over '
      '30 s end synced with no noSource and one REQ, late records undo a give-up, a source gone offline mid-transfer '
      'gives noSource, a HELLO without an answer gives noSource at the cap, docs describe it; 0.16.2: a signup saved '
      'behind a long bulk queue arrives within 5 s, bucket kept, bulk order kept, a given up message leaves no chunk, '
      'a 120+ chunk INDEX at 1/s is put together, 60+ s of silence drops a half-built message, docs describe it; '
      'concurrent officer edits converge with the loser as conflict')
