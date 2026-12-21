"""Check Raid Management's data, permissions and window (0.11.0) by running the addon in Lua 5.1 with a stub WoW API.

The catalogue and its default role targets, KodoTimesDB.raid (schema 1, per realm and guild), event validation and the
marked form fields, who is an officer (rank 0 until a config names more ranks) and that a member's event, edit or
tombstone from the guild is dropped, /kodo raid vs /kodo raidhir, the minimap button, the saved window place and size
after a /reload, that the window is Hungarian and drawn with Theme.lua only. 0.12.0: Roster, Buffok, Taktikák and
Infó / Taktika are no longer greyed out with "Hamarosan" (they were until 0.11.4).
0.11.3: the expected end and the invite time (form defaults, marks, save, edit, Raid infó, RaidSync encoding) and that
events saved without them still validate, list and sync.
0.11.4: the Horde style: dark glass, bronze edges and titles, Horde red glow, primary buttons and active tabs, no violet,
cyan or navy, while Theme.lua's colours for the news, map and options stay as they were.
0.12.1: the icons of the design, all game client textures named in RaidUI.ICONS (KodoTimes/Textures/ gets nothing new):
the header's kodo portrait and two banners, the main tabs, Szerkesztés / Törlés, the event's date and size, the Roster
állapot roles with a check mark once a target above zero is met, Raid infó in one line, Szükséges, Bossok (N) and
Taktika megnyitása (greyed out "Hamarosan" until Infó / Taktika is filled in, then they open it), the selected row's
glow; the active event tab is gold (the active main tab stays Horde red); the window is at least 880 x 680.
0.12.2: guild members only - without a guild the minimap button is hidden and /kodo raid opens nothing but says so;
joining a guild shows the button without a reload, leaving hides it after a 2 s re-check and closes the window.
0.12.11: an event's raids (how many raids it is): missing, 1, or 2 for a 10- or 20-player event; the form's Raidek
száma 1 / 2 (hidden for 40 players, back to 1 there) is saved and shown again when editing; the header and the list
row say "10 fő × 2", Roster állapot counts against size x raids.
0.13.0: KodoTimes/Textures/ also ships the raid window's material (raid_panel, raid_button, raid_inset, raid_frame,
raid_header; SHIPPED below); the drawing of those is tools/check_raid_textures.py.
0.15.0: battleground events: List("raid") the three raids, List("bg") Warsong Gulch (10), Arathi Basin (15) and Darkspear
Islands (15) with their own targets (no Alterac Valley); ValidateEvent takes a battleground event at its size with tank 0
and 1 raid and says why otherwise; the form's Raid / BG switch, a battleground's size and targets, no Raidek száma or
Tank box; Áttekintés without Tank cell, buff block, boss count and Buffok tab; no English word in those views; the
README.txt changelog says battleground events show only on the new version.
0.17.1: Raid.Me when UnitName gives only the first part of the name (a title-prefixed or missing PvP name): the guild
roster's full name (one match, else GUID, rank, level, class, online), short and refused by Write (Raid.MyNameProblem,
nothing stored or sent) when two members cannot be split, found after the roster loads, cached until GUILD_ROSTER_UPDATE.
The sync itself (chunks, rate limit, HELLO, conflicts) is tools/check_raid_sync.py; it reuses RAID_STUBS from here.
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_data.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_data.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'
# the stub WoW API is shared with check_volume.py (importing it would run its checks)
STUBS = next(node.value.value for node in ast.parse((root / 'tools' / 'check_volume.py').read_text(encoding='utf-8')).body
             if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == 'STUBS')
# every file of the TOC, in its order
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]

# a guild with a roster, server time, addon messages, and frames that remember their texts, points, sizes and shown state
RAID_STUBS = r'''
myName, myRealm, guildName, rankIndex, inGuild, inCombat, sendFails = "Tester", "Forever", "Kodo Klan", 0, true, false, 0
roster, sent, registered, chatSent, texts, tooltip, cursor = {}, {}, {}, {}, {}, { lines = {} }, { 0, 0 }
SERVER_BASE = 1765000000
function GetServerTime() return SERVER_BASE + math.floor(now) end
function GetRealmName() return myRealm end
function UnitName() return myName end
-- 0.12.5: raid signups take a level 60 character; a check sets myLevel for a lower one (check_volume.py's stub says 10)
function UnitLevel() return myLevel or 60 end
function IsInGuild() return inGuild end
function GetGuildInfo() if not inGuild then return nil end return guildName, "Rang", rankIndex end
function GetNumGuildMembers() return #roster, #roster end
function GetGuildRosterInfo(i) local m = roster[i]; if m then return m[1], "Rang", m[2] end end
C_GuildInfo = { GuildRoster = function() end }
function InCombatLockdown() return inCombat end
function UnitAffectingCombat() return inCombat end
function SendChatMessage(...) chatSent[#chatSent + 1] = { ... } end
function Ambiguate(name) return (name:gsub("%-.*$", "")) end
function UnitFactionGroup() return "Horde", "Horde" end
function CreateColor(r, g, b, a) return { r = r, g = g, b = b, a = a } end
function GetCursorPosition() return cursor[1], cursor[2] end
date, time = os.date, os.time
UISpecialFrames = {}
-- true when s is whole UTF-8 (a chunk cut inside a character is not)
function Utf8(s)
    local i, n = 1, #s
    while i <= n do
        local c = s:byte(i)
        local len = c < 0x80 and 1 or (c >= 0xC2 and c < 0xE0) and 2 or (c >= 0xE0 and c < 0xF0) and 3
            or (c >= 0xF0 and c < 0xF5) and 4 or nil
        if not len or i + len - 1 > n then return false end
        for k = i + 1, i + len - 1 do
            local d = s:byte(k)
            if d < 0x80 or d > 0xBF then return false end
        end
        i = i + len
    end
    return true
end
C_ChatInfo = {
    RegisterAddonMessagePrefix = function(p) registered[#registered + 1] = p; return true end,
    SendAddonMessage = function(p, msg, chan, target)
        if sendFails > 0 then sendFails = sendFails - 1; return false end
        sent[#sent + 1] = { prefix = p, msg = msg, chan = chan, target = target, t = now, len = #msg, utf8 = Utf8(msg) }
        return true
    end,
}

local baseCreateFrame = CreateFrame
-- like a real frame, a field nobody set (lower case: rec, tip ...) is nil; methods (Capitalised) still answer
local function Widget(f, parent)
    local base = getmetatable(f).__index
    setmetatable(f, { __index = function(t, k)
        if type(k) == "string" and k:match("^[%l_]") then return nil end
        return base(t, k)
    end })
    f.__shown, f.__points, f.__parent, f.__w, f.__h = true, {}, parent, 0, 0
    f.Show = function(self)
        if self.__shown then return end
        self.__shown = true
        if self.__scripts.OnShow then self.__scripts.OnShow(self) end
    end
    f.Hide = function(self)
        if not self.__shown then return end
        self.__shown = false
        if self.__scripts.OnHide then self.__scripts.OnHide(self) end
    end
    f.SetShown = function(self, v) if v then self:Show() else self:Hide() end end
    f.IsShown = function(self) return self.__shown end
    f.SetPoint = function(self, ...) self.__points[#self.__points + 1] = { ... } end
    f.ClearAllPoints = function(self) self.__points = {} end
    f.GetPoint = function(self, i) local p = self.__points[i or 1]; if p then return unpack(p) end end
    f.SetSize = function(self, w, h) self.__w, self.__h = w, h end
    f.SetWidth = function(self, w) self.__w = w end
    f.SetHeight = function(self, h) self.__h = h end
    f.GetWidth = function(self) return self.__w end
    f.GetHeight = function(self) return self.__h end
    f.GetParent = function(self) return self.__parent end
    f.GetText = function(self) return self.__text end
    f.IsEnabled = function(self) return self.__enabled end
    f.GetAlpha = function(self) return self.__alpha end
    f.SetTexture = function(self, path) self.__texture = path end
    -- colours: the last one, and every one in colorLog while a check sets it to a table
    f.SetVertexColor = function(self, r, g, b)
        self.__vertex = { r, g, b }
        if colorLog then colorLog[#colorLog + 1] = { region = self, r = r, g = g, b = b } end
    end
    f.SetTextColor = function(self, r, g, b)
        self.__textColor = { r, g, b }
        if colorLog then colorLog[#colorLog + 1] = { region = self, r = r, g = g, b = b } end
    end
    f.GetStringWidth = function(self) return #(self.__text or "") * 7 end
    f.CreateFontString = function(self)
        local fs = Widget(baseCreateFrame("FontString"), self)
        fs.SetText = function(s, text) s.__text = text; texts[#texts + 1] = text end
        return fs
    end
    f.CreateTexture = function(self) return Widget(baseCreateFrame("Texture"), self) end
    return f
end
function CreateFrame(kind, name, parent, template)
    local f = Widget(baseCreateFrame(kind, name, parent, template), parent)
    f.__template = template
    if kind == "EditBox" then
        f.SetText = function(self, s)
            self.__text = s
            if self.__scripts.OnTextChanged then self.__scripts.OnTextChanged(self, false) end
        end
    elseif kind == "GameTooltip" then
        f.SetText = function(self, s) tooltip.lines = { s } end
        f.AddLine = function(self, s) tooltip.lines[#tooltip.lines + 1] = s end
        f.NumLines = function() return #tooltip.lines end
    end
    return f
end
Minimap = CreateFrame("Frame", "Minimap")
Minimap:SetSize(140, 140)
Minimap.GetCenter = function() return 1000, 600 end
Minimap.GetEffectiveScale = function() return 1 end

-- helpers for the checks
function Click(f) if f.__enabled ~= false and f.__scripts.OnClick then f.__scripts.OnClick(f, "LeftButton") end end
function Run(f, script, ...) local s = f.__scripts[script]; if s then return s(f, ...) end end
function SetRoster(list) roster = list end
function Try(fn, ...) local a, b = fn(...) return a, b end   -- always two values (lupa unpacks them)
function Count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
'''

failures = []


def check(cond, what):
    if not cond:
        failures.append(what)


def to_py(v):
    if hasattr(v, 'items') and not isinstance(v, (dict, str)):
        return {k: to_py(x) for k, x in v.items()}
    return v


def to_lua(lua, v):
    if isinstance(v, dict):
        return lua.table_from({k: to_lua(lua, x) for k, x in v.items()})
    if isinstance(v, (list, tuple)):
        return lua.table_from([to_lua(lua, x) for x in v])
    return v


def client(name='Gm', rank=0, roster=None, saved=None, seed=1, guild='Kodo Klan', log_colors=False, in_guild=True):
    """A client start: the TOC's files loaded, ADDON_LOADED fired with these saved variables; returns lua, globals, ns.
    log_colors: every SetVertexColor / SetTextColor from the start goes into colorLog. in_guild: IsInGuild() from the start."""
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(STUBS)
    lua.execute(RAID_STUBS)
    if log_colors:
        lua.execute('colorLog = {}')
    lua.execute(f'math.randomseed({seed})')
    g = lua.globals()
    g.myName, g.rankIndex, g.guildName, g.inGuild = name, rank, guild, in_guild
    g.SetRoster(to_lua(lua, [[n, r] for n, r in (roster or [('Gm-Forever', 0), ('Tiszt-Forever', 1), ('Tag-Forever', 4)])]))
    if saved is not None:
        g.KodoTimesDB = to_lua(lua, saved)
    for file in FILES:
        g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
    g.FireEvent('ADDON_LOADED', 'KodoTimes')
    return lua, g, g.NS


def event(lua, **kw):
    """Event data: a valid Hyjal Summit night unless changed."""
    start = 1765000000 + 3 * 86400
    data = {'name': 'Hyjal este', 'raid': 'hyjal', 'size': 20, 'start': start, 'deadline': start - 3600,
            'end': start + 3 * 3600, 'invite': start - 15 * 60, 'targets': {'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7}, 'desc': 'Hozzatok consumable-t!',
            'status': 'SignupsOpen'}
    data.update(kw)
    return to_lua(lua, {k: v for k, v in data.items() if v is not None})


def records(lua):
    return lua.eval('(function() local n = 0 for _ in pairs(NS.Raid.Records()) do n = n + 1 end return n end)()')


def frame(g, name):
    return g[name]


# ---------------------------------------------------------------------------------------------------------------
# catalogue: three raids with their sizes, default role targets per size
lua, g, ns = client()
# 0.15.0: List("raid") is the three raids as before, List("bg") the three battlegrounds (no Alterac Valley), List()
# all six, the raids first
cat = [(r.id, r.name, r.size) for r in ns.RaidCatalog.List('raid').values()]
check(cat == [('barrow', 'Barrow Deeps', 10), ('hyjal', 'Hyjal Summit', 20), ('onyxia', "Onyxia's Lair", 40)],
      f'the catalogue lists {cat}')
for r in ns.RaidCatalog.List('raid').values():
    check(str(r.icon).startswith('Interface\\Icons\\') and r.zone and r.bosses >= 1,
          f'{r.id}: icon {r.icon!r}, zone {r.zone!r}, bosses {r.bosses!r}')
bgs = [(r.id, r.name, r.size, r.kind) for r in ns.RaidCatalog.List('bg').values()]
check(bgs == [('wsg', 'Warsong Gulch', 10, 'bg'), ('ab', 'Arathi Basin', 15, 'bg'), ('darkspear', 'Darkspear Islands', 15, 'bg')],
      f'the battlegrounds are {bgs}')
BG_TARGETS = {'wsg': (0, 3, 4, 3), 'ab': (0, 4, 6, 5), 'darkspear': (0, 4, 6, 5)}
for r in ns.RaidCatalog.List('bg').values():
    t = ns.RaidCatalog.Targets(r.id)
    check(str(r.icon).startswith('Interface\\Icons\\') and r.zone and ns.RaidCatalog.IsBG(r.id)
          and (t.tank, t.healer, t.melee, t.ranged) == BG_TARGETS[r.id] and sum(BG_TARGETS[r.id]) == r.size,
          f'{r.id}: icon {r.icon!r}, zone {r.zone!r}, targets {to_py(t)}')
everything = [r.id for r in ns.RaidCatalog.List().values()]
check(everything == ['barrow', 'hyjal', 'onyxia', 'wsg', 'ab', 'darkspear'], f'List() lists {everything}')
check(not any('alterac' in (str(r.id) + str(r.name)).lower() for r in ns.RaidCatalog.List().values()),
      'the catalogue has Alterac Valley')
check(all(r.kind == 'raid' and not ns.RaidCatalog.IsBG(r.id) for r in ns.RaidCatalog.List('raid').values())
      and not ns.RaidCatalog.IsBG('nope') and not ns.RaidCatalog.IsBG(None), 'IsBG says a raid is a battleground')
check(to_py(ns.RaidCatalog.Targets('hyjal')) == {'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7}
      and ns.RaidCatalog.Targets('nope') is None, 'Targets of a raid are not its size\'s defaults')
ns.RaidCatalog.Get('ab').targets.healer = 9
ns.RaidCatalog.List('bg')[2].targets.healer = 9
ns.RaidCatalog.Targets('ab').healer = 9
check(ns.RaidCatalog.Targets('ab').healer == 4, 'changing a battleground\'s targets changed the catalogue')
check(ns.RaidCatalog.Get('hyjal').zone == 'Mount Hyjal' and ns.RaidCatalog.Get('nope') is None, 'RaidCatalog.Get')
for size, want in [(10, (2, 3, 2, 3)), (20, (2, 4, 7, 7)), (40, (4, 8, 14, 14))]:
    t = ns.RaidCatalog.DefaultTargets(size)
    got = (t.tank, t.healer, t.melee, t.ranged)
    check(got == want, f'DefaultTargets({size}) is {got}, expected {want}')
check(ns.RaidCatalog.DefaultTargets(25) is None, 'DefaultTargets(25) is not nil')
ns.RaidCatalog.DefaultTargets(10).tank = 9
check(ns.RaidCatalog.DefaultTargets(10).tank == 2, 'changing a DefaultTargets result changed the catalogue')

# ---------------------------------------------------------------------------------------------------------------
# KodoTimesDB.raid: schema 1, kept across a reload, one store per realm and guild
raid = g.KodoTimesDB.raid
check(raid.schema == 1 and to_py(raid.ui) == {} and to_py(raid.guilds) == {}, f'fresh KodoTimesDB.raid is {to_py(raid)}')
check(list(g.registered.values()) == ['MOTEVEPAL', 'KODORAID'], f'registered prefixes {list(g.registered.values())}')
rec = ns.Raid.Save('event', None, event(lua), None)
check(rec is not None and rec.v == 1 and rec.base == 0 and rec.author == 'Gm' and rec.ts == g.GetServerTime(),
      'Save did not make version 1 with base 0, the author and the server time')
saved = to_py(g.KodoTimesDB)
check(list(saved['raid']['guilds']) == ['Forever/Kodo Klan'], f'records went to {list(saved["raid"]["guilds"])}')
lua, g, ns = client(saved=saved)
check(len(ns.Raid.List('event')) == 1 and ns.Raid.Get('event', rec.id).data.name == 'Hyjal este',
      'after a reload the event is gone')
lua, g, ns = client(saved=saved, guild='Masik Guild')
check(len(ns.Raid.List('event')) == 0, 'another guild on the same realm sees the event')
lua, g, ns = client(saved=dict(saved, raid=dict(saved['raid'], schema=None, guilds={'x': 1})))
check(g.KodoTimesDB.raid.schema == 1 and to_py(g.KodoTimesDB.raid.guilds) == {}, 'a raid table without a schema was kept')
lua.execute('inGuild = false')
r, errs = g.Try(ns.Raid.Save, 'event', None, event(lua), None)
check(r is None and errs['_'], 'Save without a guild did not fail')

# ---------------------------------------------------------------------------------------------------------------
# validation: deadline after start, targets over the size, no name, no raid -> not saved, the field is named
lua, g, ns = client()
start = 1765000000 + 3 * 86400
bad = [
    ('deadline', event(lua, deadline=start + 60)),
    ('targets', event(lua, targets={'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 8})),
    ('name', event(lua, name='   ')),
    ('raid', event(lua, raid=None)),
    ('raid', event(lua, raid='naxx')),
    ('size', event(lua, size=25)),
    ('status', event(lua, status='Whatever')),
    ('end', event(lua, end=start)),                 # 0.11.3: the expected end must be after the start
    ('end', event(lua, end=start - 60)),
    ('end', event(lua, end='holnap')),
    ('invite', event(lua, invite=start + 60)),      # the invite may not be after the start
    ('invite', event(lua, invite=0)),
]
for field, data in bad:
    r, errs = g.Try(ns.Raid.Save, 'event', None, data, None)
    check(r is None and errs is not None and errs[field], f'an event with a bad {field} was saved or not marked: {to_py(errs)}')
check(records(lua) == 0, f'invalid events were stored: {records(lua)}')
check(ns.Raid.ValidateEvent(event(lua)) is None, f'a valid event fails: {to_py(ns.Raid.ValidateEvent(event(lua)))}')
check(ns.Raid.ValidateEvent(event(lua, invite=start)) is None, 'an invite at the start time fails')
errs = to_py(ns.Raid.ValidateEvent(event(lua, end=start, invite=start + 1)))
check(set(errs) == {'end', 'invite'}, f'a bad end and invite are marked as {errs}')
# 0.12.11: raids, how many raids the event is: missing (1), 1, or 2 for 10 and 20 players; nothing else
TEN = {'raid': 'barrow', 'size': 10, 'targets': {'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3}}
FORTY = {'raid': 'onyxia', 'size': 40, 'targets': {'tank': 4, 'healer': 8, 'melee': 14, 'ranged': 14}}
for kw, count in [({}, 1), ({'raids': 1}, 1), (dict(TEN, raids=1), 1), (dict(TEN, raids=2), 2), ({'raids': 2}, 2),
                  (dict(FORTY, raids=1), 1)]:
    data = event(lua, **kw)
    check(ns.Raid.ValidateEvent(data) is None, f'an event with {kw} fails: {to_py(ns.Raid.ValidateEvent(data))}')
    check(ns.Raid.RaidCount(data) == count and ns.Raid.TotalSize(data) == count * data.size,
          f'{kw}: RaidCount {ns.Raid.RaidCount(data)}, TotalSize {ns.Raid.TotalSize(data)}')
for kw in (dict(FORTY, raids=2), {'raids': 3}, {'raids': 0}, {'raids': 1.5}, {'raids': 'x'}, {'raids': '2'},
           dict(TEN, raids=3)):
    errs = to_py(ns.Raid.ValidateEvent(event(lua, **kw)))
    check(errs is not None and set(errs) == {'raids'} and errs['raids'], f'an event with {kw} is marked as {errs}')
    r, errs = g.Try(ns.Raid.Save, 'event', None, event(lua, **kw), None)
    check(r is None and errs is not None and errs.raids, f'an event with {kw} was saved')
check(to_py(ns.Raid.ValidateEvent(event(lua, **dict(FORTY, raids=2))))['raids']
      == 'Két raid csak 10 vagy 20 fős eseménynél lehet.', 'raids = 2 at 40 players does not say why')
check(ns.Raid.RaidCount(event(lua, **dict(FORTY, raids=2))) == 1, 'a 40-player event counts as 2 raids')
check(records(lua) == 0, f'events with a bad raids were stored: {records(lua)}')

# the form: the size loads DefaultTargets, picking a raid takes its size, a bad field is marked and nothing is saved
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidNew)
check(g.KodoTimesRaidFrame.form.__shown, 'the Új raid esemény button did not open the form')
g.Click(g.KodoTimesRaidFormSize_40)
boxes = [g['KodoTimesRaidFormTarget_' + r].GetText(g['KodoTimesRaidFormTarget_' + r]) for r in ('tank', 'healer', 'melee', 'ranged')]
check(boxes == ['4', '8', '14', '14'], f'40 fő filled the targets with {boxes}')
g.Click(g.KodoTimesRaidFormRaid_barrow)
boxes = [g['KodoTimesRaidFormTarget_' + r].GetText(g['KodoTimesRaidFormTarget_' + r]) for r in ('tank', 'healer', 'melee', 'ranged')]
check(boxes == ['2', '3', '2', '3'], f'Barrow Deeps filled the targets with {boxes}')
check(g.KodoTimesRaidFormSize_10.label.__text == '10 fő', 'size buttons are not "10 fő"')
g.KodoTimesRaidFormTarget_tank.SetText(g.KodoTimesRaidFormTarget_tank, '5')   # 5 + 3 + 2 + 3 = 13 > 10
g.KodoTimesRaidFormName.SetText(g.KodoTimesRaidFormName, '')
g.KodoTimesRaidFormDeadline.SetText(g.KodoTimesRaidFormDeadline, '2099.01.01 20:00')
g.Click(g.KodoTimesRaidFormPublish)
for name in ('Name', 'Targets', 'Deadline'):
    f = g['KodoTimesRaidForm' + name]
    check(f.invalid and f.err.__text, f'the form did not mark the bad {name} field')
check(not g.KodoTimesRaidFormRaid.invalid and not g.KodoTimesRaidFormSize.invalid, 'a good field was marked')
check(records(lua) == 0, 'the bad form was saved')
g.KodoTimesRaidFormDeadline.SetText(g.KodoTimesRaidFormDeadline, '2099.02.31 20:00')
g.Click(g.KodoTimesRaidFormDraft)
check(g.KodoTimesRaidFormDeadline.invalid and 'Hibás dátum' in g.KodoTimesRaidFormDeadline.err.__text,
      'an impossible date (02.31) was not marked')
# no raid picked: a new form, a name, publish
g.Click(g.KodoTimesRaidFormCancel)
g.Click(g.KodoTimesRaidNew)
g.KodoTimesRaidFormName.SetText(g.KodoTimesRaidFormName, 'Raid raid nélkül')
g.Click(g.KodoTimesRaidFormPublish)
check(g.KodoTimesRaidFormRaid.invalid and g.KodoTimesRaidFormSize.invalid, 'a form without raid and size was not marked')
check(records(lua) == 0, 'a form without a raid was saved')
# fixed: it saves, the marks go away, the page shows it
g.Click(g.KodoTimesRaidFormRaid_onyxia)
g.Click(g.KodoTimesRaidFormDraft)
lst = ns.Raid.List('event')
check(len(lst) == 1 and lst[1].data.raid == 'onyxia' and lst[1].data.size == 40 and lst[1].data.status == 'Draft'
      and lst[1].data.targets.melee == 14, 'the fixed form did not save an Onyxia draft with its targets')
check(not g.KodoTimesRaidFrame.form.__shown and g.KodoTimesRaidFrame.detail.__shown, 'after saving the page is not shown')
check(g.KodoTimesRaidFrame.header.status.text.__text == 'Vázlat', 'the draft has no Vázlat pill')
check(g.KodoTimesRaidFrame.header.deadline.__text.startswith('Határidő: '), 'the page shows no deadline')

# ---------------------------------------------------------------------------------------------------------------
# officers: without a rank setting only rank 0; the officer buttons; a config naming rank 1 makes it an officer
for rank, officer in [(0, True), (1, False), (4, False)]:
    lua, g, ns = client(name=['Gm', 'Tiszt', 'Tag'][[0, 1, 4].index(rank)], rank=rank, saved=saved)
    check(bool(ns.Raid.CanOfficer()) == officer and ns.Raid.MyRankIndex() == rank, f'rank {rank}: CanOfficer is {ns.Raid.CanOfficer()}')
    g.SlashCmdList.KODOTIMES('raid')
    g.Click(g.KodoTimesRaidRow1)
    check(g.KodoTimesRaidFrame.detail.__shown, f'rank {rank}: clicking the row did not open the event')
    for btn in ('KodoTimesRaidNew', 'KodoTimesRaidAction_edit', 'KodoTimesRaidAction_delete'):
        check(bool(g[btn].__shown) == officer, f'rank {rank}: {btn} shown is {g[btn].__shown}, expected {officer}')
    r, errs = g.Try(ns.Raid.Save, 'event', None, event(lua, status='Draft'), None)
    check((r is not None) == officer, f'rank {rank}: saving a draft {"failed" if officer else "worked"}')
lua, g, ns = client(name='Tiszt', rank=1)
lua.execute('''NS.Raid.Bucket().records["config:guild"] = { type = "config", id = "guild", v = 1, base = 0, ts = 1,
    author = "Gm", data = { officerRanks = { 1 } } }''')
check(ns.Raid.CanOfficer() and ns.Raid.CanOfficer(1) and not ns.Raid.CanOfficer(2), 'officerRanks = {1} did not make rank 1 an officer')

# incoming: a member's new event, change or tombstone is dropped; the Guild Master's is taken


def incoming(lua, g, rec_lua, sender, msgid):
    payload = 'R~' + lua.globals().NS.Raid.EncodeRecord(rec_lua)
    for msg in g.NS.RaidSync.Envelope(payload, msgid).values():
        g.FireEvent('CHAT_MSG_ADDON', 'KODORAID', msg, 'GUILD', sender)


lua, g, ns = client(name='Tag', rank=4)
mk = lua.eval('''function(id, v, base, author, deleted, name)
    local d = { name = name, raid = "hyjal", size = 20, start = 1765259200, deadline = 1765255600,
        targets = { tank = 2, healer = 4, melee = 7, ranged = 7 }, status = "SignupsOpen" }
    return { type = "event", id = id, v = v, base = base, ts = 1765000100, author = author, deleted = deleted, data = d }
end''')
incoming(lua, g, mk('m1', 1, 0, 'Tag', None, 'Tag eseménye'), 'Tag2-Forever', 'aaaaaa1')
check(ns.Raid.Get('event', 'm1') is None, "a member's new event was stored")
incoming(lua, g, mk('e1', 1, 0, 'Gm', None, 'GM eseménye'), 'Gm-Forever', 'bbbbbb1')
check(ns.Raid.Get('event', 'e1') and ns.Raid.Get('event', 'e1').data.name == 'GM eseménye', "the Guild Master's event was not stored")
incoming(lua, g, mk('e1', 2, 1, 'Tag', None, 'átírva'), 'Tag-Forever', 'aaaaaa2')
check(ns.Raid.Get('event', 'e1').data.name == 'GM eseménye' and ns.Raid.Get('event', 'e1').v == 1, "a member's edit was taken")
incoming(lua, g, mk('e1', 2, 1, 'Tag', True, None), 'Tag-Forever', 'aaaaaa3')
check(ns.Raid.Get('event', 'e1') is not None, "a member's tombstone deleted the event")
incoming(lua, g, mk('e1', 2, 1, 'Ismeretlen', True, None), 'Tag-Forever', 'aaaaaa4')
check(ns.Raid.Get('event', 'e1') is not None, 'a tombstone from someone outside the roster deleted the event')
check(g.NS.RaidSync.stats.dropped == 4, f'dropped {g.NS.RaidSync.stats.dropped}, expected 4')
incoming(lua, g, mk('e1', 2, 1, 'Gm', True, None), 'Tag-Forever', 'aaaaaa5')   # relayed by a member: the author counts
check(ns.Raid.Get('event', 'e1') is None, "the Guild Master's tombstone (relayed by a member) did not delete the event")

# ---------------------------------------------------------------------------------------------------------------
# /kodo raid opens and closes the window and leaves the news switch alone; /kodo raidhir still flips it
lua, g, ns = client()
before = g.KodoTimesDB.quietRaidPvp
g.SlashCmdList.KODOTIMES('raid')
check(g.KodoTimesRaidFrame is not None and g.KodoTimesRaidFrame.__shown, '/kodo raid did not open the window')
g.SlashCmdList.KODOTIMES('raid')
check(not g.KodoTimesRaidFrame.__shown, 'a second /kodo raid did not close the window')
check(g.KodoTimesDB.quietRaidPvp == before, '/kodo raid changed db.quietRaidPvp')
g.SlashCmdList.KODOTIMES('raidhir')
check(g.KodoTimesDB.quietRaidPvp == (not before), '/kodo raidhir did not flip db.quietRaidPvp')
g.SlashCmdList.KODOTIMES('')
check(any('/kodo raid ' in line for line in g.printed.values()), 'the /kodo help has no /kodo raid line')

# the minimap button toggles the window; dragging it, moving and resizing the window are saved and come back
mini = g.KodoTimesRaidMinimapButton
check(lua.eval('KodoTimesRaidMinimapButton ~= nil and KodoTimesRaidMinimapButton:GetParent() == Minimap'), 'no minimap button on the minimap')
g.Click(mini)
check(g.KodoTimesRaidFrame.__shown, 'the minimap button did not open the window')
g.Click(mini)
check(not g.KodoTimesRaidFrame.__shown, 'the minimap button did not close the window')
g.cursor[1], g.cursor[2] = 1000, 680   # straight above the minimap's centre: 90 degrees
g.Run(mini, 'OnDragStart')
g.Run(mini, 'OnUpdate', 0.1)
g.Run(mini, 'OnDragStop')
check(g.KodoTimesDB.raid.ui.minimapAngle == 90, f'the dragged minimap angle is {g.KodoTimesDB.raid.ui.minimapAngle}, expected 90')
g.Click(mini)
f = g.KodoTimesRaidFrame
f.ClearAllPoints(f)
f.SetPoint(f, 'TOPLEFT', g.UIParent, 'BOTTOMLEFT', 120, 700)
g.Run(f.head, 'OnDragStop')
f.SetSize(f, 1000, 720)   # (0.12.1: 640 was below the new minimum height, 680)
g.Run(g.KodoTimesRaidResize, 'OnMouseUp')
ui = to_py(g.KodoTimesDB.raid.ui)
check((ui.get('point'), ui.get('relPoint'), ui.get('x'), ui.get('y'), ui.get('w'), ui.get('h')) ==
      ('TOPLEFT', 'BOTTOMLEFT', 120, 700, 1000, 720), f'KodoTimesDB.raid.ui after moving and resizing is {ui}')
lua, g, ns = client(saved=to_py(g.KodoTimesDB))   # /reload
g.SlashCmdList.KODOTIMES('raid')
f = g.KodoTimesRaidFrame
point = f.GetPoint(f, 1)
check((point[0], point[2], point[3], point[4]) == ('TOPLEFT', 'BOTTOMLEFT', 120, 700) and (f.GetWidth(f), f.GetHeight(f)) == (1000, 720),
      f'after a reload the window is at {point[0], point[2], point[3], point[4]}, {f.GetWidth(f)}x{f.GetHeight(f)}')
mp = g.KodoTimesRaidMinimapButton.GetPoint(g.KodoTimesRaidMinimapButton, 1)
check(abs(mp[3]) < 0.01 and abs(mp[4] - 80) < 0.01, f'after a reload the minimap button is at {mp[3]}, {mp[4]}, expected 0, 80')
# (0.12.1: at least 880 x 680, was 760 x 520: the icon header and Raid infó need the room)
for w, h, want in [(99999, 1, (1600, 680)), (1, 99999, (880, 1100))]:
    lua, g, ns = client(saved={'raid': {'schema': 1, 'ui': {'w': w, 'h': h}}})
    g.SlashCmdList.KODOTIMES('raid')
    got = (g.KodoTimesRaidFrame.GetWidth(g.KodoTimesRaidFrame), g.KodoTimesRaidFrame.GetHeight(g.KodoTimesRaidFrame))
    check(got == want, f'a saved size of {w} x {h} was clamped to {got}, expected {want}')
lua, g, ns = client()
g.SlashCmdList.KODOTIMES('raid')
got = (g.KodoTimesRaidFrame.GetWidth(g.KodoTimesRaidFrame), g.KodoTimesRaidFrame.GetHeight(g.KodoTimesRaidFrame))
check(got == (920, 740), f'the window opens at {got}, expected 920 x 740')

# guild members only (0.12.2): without a guild the minimap button is hidden and /kodo raid (or a click) opens nothing
# but says so in Hungarian; joining a guild shows the button without a reload, leaving hides it and closes the window
GUILD_ONLY = 'A raid tool csak guildtagoknak érhető el: lépj be egy guildbe.'


def said(g, n):
    return [line for line in list(g.printed.values())[n:] if line.endswith(': ' + GUILD_ONLY)]


lua, g, ns = client(in_guild=False)
mini = g.KodoTimesRaidMinimapButton
check(mini is not None and not mini.__shown, 'without a guild the minimap button is shown')
n = len(g.printed)
g.SlashCmdList.KODOTIMES('raid')
check(g.KodoTimesRaidFrame is None, 'without a guild /kodo raid built the raid window')
check(len(said(g, n)) == 1, f'without a guild /kodo raid printed {list(g.printed.values())[n:]}')
n = len(g.printed)
g.Click(mini)
check(g.KodoTimesRaidFrame is None and len(said(g, n)) == 1, 'without a guild a click on the minimap button opened something')
g.FireEvent('PLAYER_LOGIN')
g.Advance(3)
check(not mini.__shown, 'without a guild the minimap button showed up after the login')
g.inGuild = True
g.FireEvent('PLAYER_GUILD_UPDATE')
check(mini.__shown, 'after joining a guild (PLAYER_GUILD_UPDATE) the minimap button is still hidden')
g.SlashCmdList.KODOTIMES('raid')
check(g.KodoTimesRaidFrame is not None and g.KodoTimesRaidFrame.__shown, 'after joining a guild /kodo raid did not open the window')
g.inGuild = False
g.FireEvent('PLAYER_GUILD_UPDATE')
g.Advance(1.9)
check(mini.__shown, 'leaving the guild hid the minimap button before the 2 s re-check')
g.Advance(0.2)
check(not mini.__shown, 'after leaving the guild the minimap button is still shown')
check(not g.KodoTimesRaidFrame.__shown, 'after leaving the guild the raid window is still open')
n = len(g.printed)
g.SlashCmdList.KODOTIMES('raid')
check(not g.KodoTimesRaidFrame.__shown and len(said(g, n)) == 1, 'after leaving the guild /kodo raid opened the window')
# a guild that only finishes loading: IsInGuild() false for a moment at login - the button comes once it is true and
# never goes away in between (a shown one waits for the 2 s re-check, which then finds the guild)
lua, g, ns = client(in_guild=False)
mini = g.KodoTimesRaidMinimapButton
g.FireEvent('PLAYER_LOGIN')
g.Advance(1)
g.inGuild = True   # no event: the 2 s re-check finds it
g.Advance(1.1)
check(mini.__shown, 'a guild that loaded without an event: the 2 s re-check did not show the minimap button')
lua, g, ns = client()
mini = g.KodoTimesRaidMinimapButton
hidden = []
g.inGuild = False
g.FireEvent('PLAYER_LOGIN')
for _ in range(10):
    g.Advance(0.15)
    hidden.append(not mini.__shown)
g.inGuild = True
g.FireEvent('GUILD_ROSTER_UPDATE')
g.Advance(3)
hidden.append(not mini.__shown)
check(not any(hidden), f"a guild member's minimap button blinked off at login: {hidden}")

# ---------------------------------------------------------------------------------------------------------------
# Roster, Buffok, Taktikák, Infó / Taktika: no longer "Hamarosan" (0.12.0: RaidRoster.lua, RaidBuffs.lua,
# RaidTactics.lua): enabled, no Hamarosan tooltip, and a click opens them (what they show: tools/check_raid_roster.py,
# check_raid_buffs.py, check_raid_tactics.py)
lua, g, ns = client(saved=saved)
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidRow1)
f = g.KodoTimesRaidFrame
for name, label, where, tab in [('KodoTimesRaidEventTab_roster', 'Roster (0/20)', 'eventPanels', 'roster'),
                                ('KodoTimesRaidEventTab_buffs', 'Buffok', 'eventPanels', 'buffs'),
                                ('KodoTimesRaidEventTab_info', 'Infó / Taktika', 'eventPanels', 'info'),
                                ('KodoTimesRaidMainTab_roster', 'Roster', 'mainPanels', 'roster'),
                                ('KodoTimesRaidMainTab_tactics', 'Taktikák', 'mainPanels', 'tactics')]:
    b = g[name]
    check(b is not None, f'{name} is missing')
    if b is None:
        continue
    if where == 'eventPanels':
        g.Click(g.KodoTimesRaidMainTab_raids)
    check(b.__enabled is not False and b.__alpha == 1 and not b.soon, f'{label} ({name}) is still greyed out')
    check(b.__scripts.OnClick is not None, f'{label} ({name}) has no OnClick')
    g.tooltip.lines = lua.table()
    g.Run(b, 'OnEnter')
    check('Hamarosan' not in list(g.tooltip.lines.values()), f'{label} ({name}) still says Hamarosan')
    g.Click(b)
    check(b.label.__text == label, f'{name} is labelled {b.label.__text!r}, not {label!r}')
    panel = f[where][tab]
    check(panel is not None and panel.__shown, f'clicking {label} ({name}) did not open it')
    # (0.12.1: an active event tab is gold, an active main tab Horde red)
    active = ns.C.gold if where == 'eventPanels' else ns.C.horde
    fill = b.glass.fill[1].__vertex
    check(fill is not None and [round(x * 255) for x in fill.values()] == [round(active[i] * 255) for i in (1, 2, 3)],
          f'{label} is not the active tab')
    if where == 'mainPanels':
        check(not f.side.__shown and not f.content.__shown, f'{label} left the raid list and page on screen')
g.Click(g.KodoTimesRaidMainTab_raids)
g.Click(g.KodoTimesRaidEventTab_overview)
check(f.detail.__shown and f.side.__shown and f.eventPanels.overview.__shown, 'back on Raidek / Áttekintés the page is not shown')
check(g.KodoTimesRaidEventTab_overview.__enabled and g.KodoTimesRaidMainTab_raids.__enabled, 'Áttekintés or Raidek is disabled')

# the overview: role targets, the short description (a "|" shown as typed), raid info
lua, g, ns = client()
ns.Raid.Save('event', None, event(lua, desc='Gyertek | időben'), None)
lua.execute('texts = {}')
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidRow1)
ov = g.KodoTimesRaidFrame.eventPanels.overview
# (0.11.1: Tank / Gyógyító / DPS as in the design, DPS against melee + ranged; the counts are tools/check_raid_signups.py)
check(ov.roster.cells.tank.count.__text == '0 / 2' and ov.roster.cells.dps.count.__text == '0 / 14'
      and ov.roster.total.__text == '0 / 20', 'the Roster állapot does not show the role targets')
check(ov.desc.text.__text == 'Gyertek || időben', f'the description shows {ov.desc.text.__text!r}')
check(ov.info.zone.__text == 'Mount Hyjal' and ov.info.bosses.__text == '13 boss' and ov.info.size.__text == '20 fő',
      'the Raid infó is wrong')
check(g.KodoTimesRaidFrame.header.status.text.__text == 'Jelentkezés nyitva', 'a published event has no Jelentkezés nyitva pill')

# delete: asks first, deletes on yes (a tombstone stays for the offline ones)
rid = ns.Raid.List('event')[1].id
g.Click(g.KodoTimesRaidAction_delete)
check(g.KodoTimesRaidConfirm.__shown and ns.Raid.Get('event', rid) is not None, 'Törlés deleted without asking')
g.Click(g.KodoTimesRaidConfirmNo)
check(not g.KodoTimesRaidConfirm.__shown and ns.Raid.Get('event', rid) is not None, 'Mégse did not keep the event')
g.Click(g.KodoTimesRaidAction_delete)
g.Click(g.KodoTimesRaidConfirmYes)
tomb = lua.eval(f'NS.Raid.Records()["event:{rid}"]')
check(ns.Raid.Get('event', rid) is None and tomb.deleted and tomb.v == 2, 'the confirmed delete left no tombstone')
check(g.KodoTimesRaidFrame.emptyView.__shown, 'after deleting the page still shows the event')

# edit: the form opens filled in; saving makes version 2 from base 1
ns.Raid.Save('event', None, event(lua, name='Ony'), None)
g.Click(g.KodoTimesRaidRow1)
g.Click(g.KodoTimesRaidAction_edit)
check(g.KodoTimesRaidFormName.GetText(g.KodoTimesRaidFormName) == 'Ony' and not g.KodoTimesRaidFormDraft.__shown
      and g.KodoTimesRaidFormPublish.label.__text == 'Mentés', 'editing a published event did not fill the form')
g.KodoTimesRaidFormName.SetText(g.KodoTimesRaidFormName, 'Ony 2')
g.Click(g.KodoTimesRaidFormPublish)
e = ns.Raid.List('event')[1]
check(e.data.name == 'Ony 2' and e.v == 2 and e.base == 1 and e.data.status == 'SignupsOpen', 'editing did not save version 2')
check(e.data.raids is None and g.KodoTimesRaidFrame.header.size.__text == '20 fő',
      f'an event of 1 raid saved raids = {e.data.raids!r}, shows {g.KodoTimesRaidFrame.header.size.__text!r}')

# ---------------------------------------------------------------------------------------------------------------
# 0.12.11: Raidek száma. Shown for 10 and 20 players (1 picked), hidden for 40 (and back to 1 there); a published
# event keeps 2, the header and the list row say "10 fő × 2", Roster állapot counts against 20; editing shows 2 again,
# and 1 saves the event without raids again
lua, g, ns = client()
lua.execute('texts = {}')
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidNew)
form = g.KodoTimesRaidFrame.form
check(not g.KodoTimesRaidFormRaids.__shown, 'Raidek száma is shown before a size is picked')
g.Click(g.KodoTimesRaidFormRaid_barrow)
check(g.KodoTimesRaidFormRaids.__shown and form.raids == 1 and g.KodoTimesRaidFormRaids_1.label.__text == '1'
      and g.KodoTimesRaidFormRaids_2.label.__text == '2' and 'Raidek száma' in list(g.texts.values()),
      f'a 10-player form: Raidek száma shown {g.KodoTimesRaidFormRaids.__shown}, raids {form.raids}')
g.Click(g.KodoTimesRaidFormRaids_2)
check(form.raids == 2, 'Raidek száma 2 was not picked')
total_text = [t for t in g.texts.values() if isinstance(t, str) and t.startswith('raidenként')]
check(total_text and total_text[-1] == 'raidenként: 10 / 10 fő', f'with 2 raids the targets total says {total_text}')
g.Click(g.KodoTimesRaidFormSize_40)
check(not g.KodoTimesRaidFormRaids.__shown and form.raids == 1, f'40 players: Raidek száma shown, raids {form.raids}')
g.Click(g.KodoTimesRaidFormSize_20)
check(g.KodoTimesRaidFormRaids.__shown and form.raids == 1, f'back to 20 players the raids are {form.raids}')
g.Click(g.KodoTimesRaidFormRaid_barrow)
g.Click(g.KodoTimesRaidFormRaids_2)
g.KodoTimesRaidFormName.SetText(g.KodoTimesRaidFormName, 'Két Barrow')
g.Click(g.KodoTimesRaidFormPublish)
lst = ns.Raid.List('event')
check(len(lst) == 1 and lst[1].data.raids == 2 and lst[1].data.size == 10 and lst[1].data.targets.tank == 2,
      f'the published event has raids {lst[1].data.raids if len(lst) else None!r}')
eid2 = lst[1].id if len(lst) else None
hd = g.KodoTimesRaidFrame.header
check(hd.size.__text == '10 fő × 2', f'the header says {hd.size.__text!r}')
check(g.KodoTimesRaidRow1.size.__text == '10 fő × 2', f'the list row says {g.KodoTimesRaidRow1.size.__text!r}')
ov = g.KodoTimesRaidFrame.eventPanels.overview
check(ov.roster.total.__text == '0 / 20' and ov.roster.cells.tank.count.__text == '0 / 4'
      and ov.roster.cells.dps.count.__text == '0 / 10' and ov.info.size.__text == '10 fő × 2',
      f'Roster állapot of 10 x 2: {ov.roster.total.__text}, tank {ov.roster.cells.tank.count.__text}, '
      f'dps {ov.roster.cells.dps.count.__text}, info {ov.info.size.__text!r}')
# it travels: the encoding keeps raids
back = ns.Raid.DecodeRecord(ns.Raid.EncodeRecord(lst[1]))
check(back is not None and back.data.raids == 2 and ns.Raid.ValidateEvent(back.data) is None,
      'raids does not survive the encoding')
# editing: Raidek száma shows 2 again; picking 1 saves the event without raids
g.Click(g.KodoTimesRaidAction_edit)
check(g.KodoTimesRaidFormRaids.__shown and form.raids == 2, f'editing shows raids {form.raids}')
g.Click(g.KodoTimesRaidFormRaids_1)
g.Click(g.KodoTimesRaidFormPublish)
e = ns.Raid.Get('event', eid2)
check(e.v == 2 and e.data.raids is None and hd.size.__text == '10 fő' and g.KodoTimesRaidRow1.size.__text == '10 fő',
      f'picking 1 raid saved raids {e.data.raids!r}, header {hd.size.__text!r}')
g.Click(g.KodoTimesRaidAction_edit)
check(form.raids == 1, f'editing an event of 1 raid shows raids {form.raids}')
g.Click(g.KodoTimesRaidFormRaids_2)
g.Click(g.KodoTimesRaidFormPublish)
check(ns.Raid.Get('event', eid2).data.raids == 2 and hd.size.__text == '10 fő × 2', 'picking 2 again was not saved')

# ---------------------------------------------------------------------------------------------------------------
# the expected end and the invite time (0.11.3): the form pre-fills, marks and saves them, the page shows them,
# editing fills them from the record; events without them (saved by 0.11.0-0.11.2) still validate, list and sync
lua, g, ns = client()


def text(f):
    return f.GetText(f)


def ts(s):
    return ns.RaidUI.ParseInput(s)


g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidNew)
fin, inv, st = g.KodoTimesRaidFormEnd, g.KodoTimesRaidFormInvite, g.KodoTimesRaidFormStart
s0 = ts(text(st))
check(fin is not None and inv is not None and ts(text(fin)) == s0 + 3 * 3600 and ts(text(inv)) == s0 - 15 * 60,
      f'a new form has end {text(fin)!r} and invite {text(inv)!r} for the start {text(st)!r}')
check(text(fin) == ns.RaidUI.FormatInput(s0 + 3 * 3600) and re.fullmatch(r'\d{4}\.\d\d\.\d\d \d\d:\d\d', text(inv)),
      f'the end / invite inputs are not in ÉÉÉÉ.HH.NN ÓÓ:PP form: {text(fin)!r}, {text(inv)!r}')
labels_on_form = [t for t in g.texts.values() if isinstance(t, str)]
check('Várható vége' in labels_on_form and 'Invite időpont' in labels_on_form, 'the form has no Várható vége / Invite időpont label')
st.SetText(st, '2030.03.10 21:00')   # the defaults follow the start until edited by hand
check(text(fin) == '2030.03.11 00:00' and text(inv) == '2030.03.10 20:45',
      f'after a new start the end / invite are {text(fin)!r}, {text(inv)!r}')
inv.SetText(inv, '2030.03.10 20:30')
g.Run(inv, 'OnTextChanged', True)    # typed by the player
st.SetText(st, '2030.03.10 20:00')
check(text(inv) == '2030.03.10 20:30' and text(fin) == '2030.03.11 00:00', 'a hand-edited invite was overwritten by the start')
g.Click(g.KodoTimesRaidFormRaid_hyjal)
g.KodoTimesRaidFormName.SetText(g.KodoTimesRaidFormName, 'Hyjal vége')
g.KodoTimesRaidFormDeadline.SetText(g.KodoTimesRaidFormDeadline, '2030.03.09 20:00')
# a bad end (not after the start) and a bad invite (after the start): both marked, nothing saved
fin.SetText(fin, '2030.03.10 20:00')
inv.SetText(inv, '2030.03.10 20:05')
g.Click(g.KodoTimesRaidFormPublish)
check(fin.invalid and fin.err.__text and inv.invalid and inv.err.__text, 'a bad end / invite was not marked on the form')
check(not g.KodoTimesRaidFormStart.invalid and not g.KodoTimesRaidFormName.invalid, 'a good field was marked with the bad end')
check(records(lua) == 0, 'a form with a bad end / invite was saved')
fin.SetText(fin, '')
inv.SetText(inv, '2030.02.31 19:45')
g.Click(g.KodoTimesRaidFormDraft)
check(fin.invalid and 'ÉÉÉÉ.HH.NN' in fin.err.__text and inv.invalid and 'Hibás dátum' in inv.err.__text,
      f'an empty end / impossible invite is marked {fin.err.__text!r}, {inv.err.__text!r}')
check(records(lua) == 0, 'a form without an end was saved')
fin.SetText(fin, '2030.03.10 23:30')
inv.SetText(inv, '2030.03.10 19:45')
g.Click(g.KodoTimesRaidFormPublish)
lst = ns.Raid.List('event')
check(len(lst) == 1 and lst[1].data['end'] == ts('2030.03.10 23:30') and lst[1].data.invite == ts('2030.03.10 19:45')
      and not fin.invalid and not inv.invalid, 'the fixed form did not save the end and the invite')
# the page: Raid infó shows the invite time and the expected end
info = g.KodoTimesRaidFrame.eventPanels.overview.info
check(info.invite.__text == 'Invite: 19:45' and info.ends.__text == 'Várható vége: 23:30',
      f'the Raid infó shows {info.invite.__text!r}, {info.ends.__text!r}')
check(ns.RaidUI.FormatTime(ts('2030.03.11 01:00'), ts('2030.03.10 20:00')) == ns.RaidUI.FormatWhen(ts('2030.03.11 01:00')),
      'an end on the next day is shown without its day')
# edit: filled from the record; a new end saves version 2
g.Click(g.KodoTimesRaidAction_edit)
check(text(fin) == '2030.03.10 23:30' and text(inv) == '2030.03.10 19:45',
      f'editing filled the end / invite with {text(fin)!r}, {text(inv)!r}')
st.SetText(st, '2030.03.10 20:30')   # a recorded end does not follow the start
check(text(fin) == '2030.03.10 23:30', 'editing the start moved the recorded end')
fin.SetText(fin, '2030.03.11 00:15')
g.Click(g.KodoTimesRaidFormPublish)
e = ns.Raid.List('event')[1]
check(e.v == 2 and e.data['end'] == ts('2030.03.11 00:15') and e.data.invite == ts('2030.03.10 19:45')
      and e.data.start == ts('2030.03.10 20:30'), 'editing did not save the new end in version 2')
check(info.ends.__text == 'Várható vége: ' + ns.RaidUI.FormatWhen(ts('2030.03.11 00:15')),
      f'the edited end shows as {info.ends.__text!r}')
# RaidSync encoding: the fields round-trip, and a received event keeps them
back = ns.Raid.DecodeRecord(ns.Raid.EncodeRecord(e))
check(back is not None and back.data['end'] == e.data['end'] and back.data.invite == e.data.invite
      and ns.Raid.Digest(back) == ns.Raid.Digest(e), 'the end / invite do not round-trip through EncodeRecord / DecodeRecord')
gm_saved, wire_str = to_py(g.KodoTimesDB), ns.Raid.EncodeRecord(e)

lua, g, ns = client(name='Tag', rank=4)
back = ns.Raid.DecodeRecord(wire_str)   # this client's own copy
incoming(lua, g, back, 'Gm-Forever', 'cccccc1')
got = ns.Raid.Get('event', back.id)
check(got is not None and got.data['end'] == back.data['end'] and got.data.invite == back.data.invite,
      'a received event lost its end / invite')
# a received event without them (from a 0.11.0-0.11.2 client) is taken; one with a bad end is dropped
mk = lua.eval('''function(id, extra)
    local d = { name = "Régi", raid = "hyjal", size = 20, start = 1765259200, deadline = 1765255600,
        targets = { tank = 2, healer = 4, melee = 7, ranged = 7 }, status = "SignupsOpen" }
    for k, v in pairs(extra or {}) do d[k] = v end
    return { type = "event", id = id, v = 1, base = 0, ts = 1765000100, author = "Gm", data = d }
end''')
incoming(lua, g, mk('old1'), 'Gm-Forever', 'cccccc2')
check(ns.Raid.Get('event', 'old1') is not None and ns.Raid.Get('event', 'old1').data['end'] is None,
      'an event without end / invite from the guild was not taken')
incoming(lua, g, mk('bad1', to_lua(lua, {'end': 1765259200})), 'Gm-Forever', 'cccccc3')
incoming(lua, g, mk('bad2', to_lua(lua, {'invite': 1765259260})), 'Gm-Forever', 'cccccc4')
check(ns.Raid.Get('event', 'bad1') is None and ns.Raid.Get('event', 'bad2') is None,
      'an event with its end at the start or the invite after the start was taken from the guild')
check(len(ns.Raid.List('event')) == 2, f'the member lists {len(ns.Raid.List("event"))} events, expected 2')

# saved by 0.11.x without them: still valid after a reload, listed, shown (no invite / end line), editable, and sent
old = event(lua, end=None, invite=None)
check(ns.Raid.ValidateEvent(old) is None, f'an event without end / invite fails: {to_py(ns.Raid.ValidateEvent(old))}')
key = 'event:0bad0bad0001'
gm_saved['raid']['guilds']['Forever/Kodo Klan']['records'][key] = {
    'type': 'event', 'id': '0bad0bad0001', 'v': 1, 'base': 0, 'ts': 1765000050, 'author': 'Gm',
    'data': {k: v for k, v in to_py(old).items()}}
lua, g, ns = client(saved=gm_saved)
check(len(ns.Raid.List('event')) == 2 and ns.Raid.Get('event', '0bad0bad0001') is not None,
      'an event saved without end / invite is not listed after a reload')
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidRow1)   # by start: the old one (3 days on) comes first
info = g.KodoTimesRaidFrame.eventPanels.overview.info
check(g.KodoTimesRaidFrame.header.name.__text == 'Hyjal este' and info.invite.__text == '' and info.ends.__text == '',
      f'an event without end / invite shows {info.invite.__text!r}, {info.ends.__text!r}')
g.Click(g.KodoTimesRaidAction_edit)
fin, inv, st = g.KodoTimesRaidFormEnd, g.KodoTimesRaidFormInvite, g.KodoTimesRaidFormStart
s0 = ts(text(st))
check(ts(text(fin)) == s0 + 3 * 3600 and ts(text(inv)) == s0 - 15 * 60,
      f'editing an event without end / invite pre-fills {text(fin)!r}, {text(inv)!r}')
g.Click(g.KodoTimesRaidFormCancel)
wire = ns.Raid.DecodeRecord(ns.Raid.EncodeRecord(ns.Raid.Get('event', '0bad0bad0001')))
check(wire is not None and ns.Raid.ValidateEvent(wire.data) is None, 'an event without end / invite does not survive the encoding')

# ---------------------------------------------------------------------------------------------------------------
# Hungarian only: no English word on screen, through every view
ENGLISH = re.compile(r'\b(Save|Delete|Edit|Cancel|Publish|Raids|Upcoming|Overview|Signups?|Status|Draft|Sync|Settings|'
                     r'Deadline|Players?|Close|Healer|Coming|soon|Error|Name|Size|Start|Description|Conflict|'
                     r'Last|Open|Event|None|Tactics)\b')
# names, not words to translate: the header of the design, "Kodo Times" with the subtitle "Guild Raid Manager"
NAMES = ('Kodo Times', 'Guild Raid Manager')


def without_names(text):
    for name in NAMES:
        text = text.replace(name, '')
    return text


lua.execute('''local e = NS.Raid.List("event")[1]
e.conflict = { type = "event", id = e.id, v = 2, base = 1, ts = e.ts, author = "Tiszt", data = { name = "Másik" } }''')
ns.RaidUI.Refresh()
check(g.KodoTimesRaidFrame.header.conflict.__shown and g.KodoTimesRaidFrame.header.conflict.text.__text == 'Ütközés',
      'a record with a conflict shows no Ütközés pill')
g.Run(g.KodoTimesRaidFrame.header.conflict, 'OnEnter')
check(any('Másik' in line for line in g.tooltip.lines.values()), 'the Ütközés tooltip does not name the lost version')
g.Click(g.KodoTimesRaidNew)
g.Click(g.KodoTimesRaidFormCancel)
lua.execute('inGuild = false')
ns.RaidUI.Refresh()
on_screen = [t for t in g.texts.values() if isinstance(t, str)]
check(g.KodoTimesRaidFrame.titleText.__text == 'Kodo Times' and g.KodoTimesRaidFrame.subtitleText.__text == 'Guild Raid Manager',
      f'the header is {g.KodoTimesRaidFrame.titleText.__text!r} / {g.KodoTimesRaidFrame.subtitleText.__text!r}, '
      'not Kodo Times / Guild Raid Manager')
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(without_names(t))})
check(not english, f'English words on the window: {english}')
check('Nem vagy guildben: a raidek a guilden át érkeznek.' in on_screen, 'without a guild the window does not say so')
labels = re.findall(r'"([^"]*)"', (ADDON / 'RaidUI.lua').read_text(encoding='utf-8').split('local L = {')[1].split('\n}')[0])
check(not [s for s in labels if ENGLISH.search(without_names(s))], 'RaidUI.lua L has English text')

# Theme.lua pieces only: no Blizzard template, font object, popup or raw font string / texture
src = (ADDON / 'RaidUI.lua').read_text(encoding='utf-8')
code = '\n'.join(line.split('--')[0] for line in src.splitlines())
for banned in ('Template', 'GameFont', 'StaticPopup', 'SetFontObject', ':CreateFontString(', ':CreateTexture(', 'Morpheus'):
    check(banned not in code, f'RaidUI.lua uses {banned}')
for used in ('ns.Font(', 'ns.Glass(', 'ns.Pill(', 'ns.Slice('):
    check(used in code, f'RaidUI.lua does not use {used}')

# ---------------------------------------------------------------------------------------------------------------
# Horde style (0.11.4): Theme.lua keeps its arcane-glass colours for the news, the map and the options panel, and adds
# Horde red and bronze; the raid window is drawn with those, never with violet, cyan or navy
THEME = {'cyan': '7FD8FF', 'cyanPale': 'DFF4FF', 'violet': 'A88BFF', 'violetPale': 'CDBBFF', 'gold': 'FFCF5A',
         'goldPale': 'FFF1C2', 'goldSoft': 'FFE8A6', 'text': 'EEF2FF', 'sub': 'B9C2E6', 'muted': '9AA4C7', 'low': '7D86A8',
         'glass': '10142C', 'navy': '121834', 'edge': '96B4FF', 'ink': '2A2140', 'green': '7FE3B0', 'dungeon': 'A88BFF',
         'kill': 'FF6B81', 'loot': 'FFB45A', 'pickup': '7CE38B', 'mint': '6FE3D6'}
NOT_HORDE = ('violet', 'violetPale', 'cyan', 'cyanPale', 'dungeon', 'navy', 'glass', 'edge', 'ink')


def rgb(c):
    """A Lua colour ({ r, g, b } from 0 to 1) as 0-255 integers, or None."""
    return tuple(round(float(c[i]) * 255) for i in (1, 2, 3)) if c is not None else None


def color(region, *path):
    """The colour last set on region.path[0].path[1]...: a texture's vertex colour or a font string's text colour."""
    for key in path:
        region = region[key] if region is not None else None
    if region is None:
        return None
    return rgb(region['__vertex'] if region['__vertex'] is not None else region['__textColor'])


lua, g, ns = client(log_colors=True)
C = ns.C
for key, hexa in THEME.items():
    want = tuple(int(hexa[i:i + 2], 16) for i in (0, 2, 4))
    check(rgb(C[key]) == want, f'Theme.lua C.{key} is {rgb(C[key])}, not {want} (#{hexa}) any more')
HORDE = {k: rgb(C[k]) for k in ('horde', 'hordeDeep', 'hordeGlass', 'bronze', 'bronzePale') if C[k] is not None}
check(len(HORDE) == 5, f'Theme.lua lacks some of C.horde, C.hordeDeep, C.hordeGlass, C.bronze, C.bronzePale: {sorted(HORDE)}')
if len(HORDE) == 5:
    red, green, blue = HORDE['horde']
    check(red > 2 * green and red > 2 * blue, f'C.horde {HORDE["horde"]} is not red')
    check(HORDE['bronze'][0] > HORDE['bronze'][1] > HORDE['bronze'][2], f'C.bronze {HORDE["bronze"]} is not bronze')
    check(max(HORDE['hordeGlass']) < 40, f'C.hordeGlass {HORDE["hordeGlass"]} is not dark')

    # every view: an event's Áttekintés (with the signup bar and its role menu) and Jelentkezők, hovering, the form
    # with a marked field, Beállítások, the confirmation
    ns.Raid.Save('event', None, event(lua), None)
    g.SlashCmdList.KODOTIMES('raid')
    f = g.KodoTimesRaidFrame
    g.Click(g.KodoTimesRaidRow1)
    g.Click(g.KodoTimesRaidSignupRole)
    g.Click(g.KodoTimesRaidEventTab_signups)
    # 0.12.0: the roster editor (a player picked and put in a team), Buffok, Infó / Taktika and the two main tabs
    g.Click(g.KodoTimesRaidEventTab_roster)
    g.KodoTimesRaidRosterName.SetText(g.KodoTimesRaidRosterName, 'Tag')
    g.Click(g.KodoTimesRaidRosterAdd)
    g.Click(g.KodoTimesRaidRosterTeam_1)
    g.Click(g.KodoTimesRaidEventTab_buffs)
    g.Click(g.KodoTimesRaidEventTab_info)
    g.Click(g.KodoTimesRaidMainTab_roster)
    g.Click(g.KodoTimesRaidMainTab_tactics)
    g.Click(g.KodoTimesRaidTacticsRaid_onyxia)
    g.Click(g.KodoTimesRaidMainTab_raids)
    g.Click(g.KodoTimesRaidEventTab_overview)
    for button in (g.KodoTimesRaidRow1, g.KodoTimesRaidNew):
        g.Run(button, 'OnEnter')
        g.Run(button, 'OnLeave')
    g.Click(g.KodoTimesRaidNew)
    form_heading = color(f, 'form', 'heading')
    new_fill = color(g.KodoTimesRaidNew, 'glass', 'fill', 1)
    publish_fill = color(g.KodoTimesRaidFormPublish, 'glass', 'fill', 1)
    g.KodoTimesRaidFormName.SetText(g.KodoTimesRaidFormName, '')
    g.Click(g.KodoTimesRaidFormPublish)
    check(g.KodoTimesRaidFormName.err.__text != '', 'the form with no name marked nothing (the colour walk missed it)')
    g.Click(g.KodoTimesRaidFormCancel)
    g.Click(g.KodoTimesRaidMainTab_settings)
    settings_title = color(f, 'mainPanels', 'settings', 'ranks', 'title')
    g.Click(g.KodoTimesRaidMainTab_raids)
    g.Click(g.KodoTimesRaidAction_delete)
    g.Click(g.KodoTimesRaidConfirmNo)

    lua.execute('function InRaidWindow(r)\n'
                '    while type(r) == "table" do\n'
                '        if r == KodoTimesRaidFrame or r == KodoTimesRaidMinimapButton then return true end\n'
                '        r = rawget(r, "__parent")\n'
                '    end\n'
                '    return false\n'
                'end')
    names = {}
    for k in NOT_HORDE:
        names.setdefault(rgb(C[k]), []).append(k)
    raid_colors, wrong = 0, set()
    for entry in g.colorLog.values():
        if g.InRaidWindow(entry.region):
            raid_colors += 1
            col = (round(entry.r * 255), round(entry.g * 255), round(entry.b * 255))
            if col in names:
                wrong.add(' = C.'.join(names[col]))
    check(raid_colors > 300, f'only {raid_colors} colours set on the raid window: the colour log does not see it')
    check(not wrong, f'the raid window uses C.{", C.".join(sorted(wrong))}')

    # the parts the design names: glow, edges, glass, primary buttons, active tabs, panel titles, header
    # (0.12.1: the active event tab is gold as in the design, the active main tab stays Horde red)
    WANT = dict(HORDE, gold=rgb(C.gold), goldPale=rgb(C.goldPale))
    for what, got, want in [
            ('the glow', color(f, 'slice', 1), 'horde'),
            ('the window edge', color(f, 'glass', 'line', 1), 'bronze'),
            ('the window glass', color(f, 'glass', 'fill', 1), 'hordeGlass'),
            ('the side panel edge', color(f, 'side', 'glass', 'line', 1), 'bronze'),
            ('Új raid esemény', new_fill, 'horde'),
            ('Publikálás', publish_fill, 'horde'),
            ('the active Raidek tab', color(g.KodoTimesRaidMainTab_raids, 'glass', 'fill', 1), 'horde'),
            ('the active Raidek tab edge', color(g.KodoTimesRaidMainTab_raids, 'glass', 'line', 1), 'bronzePale'),
            ('the active Áttekintés tab', color(g.KodoTimesRaidEventTab_overview, 'glass', 'fill', 1), 'gold'),
            ('the active Áttekintés tab edge', color(g.KodoTimesRaidEventTab_overview, 'glass', 'line', 1), 'goldPale'),
            ('the Jelentkezők tab (not active)', color(g.KodoTimesRaidEventTab_signups, 'glass', 'fill', 1), 'hordeGlass'),
            ('the Beállítások tab (not active)', color(g.KodoTimesRaidMainTab_settings, 'glass', 'fill', 1), 'hordeGlass'),
            ('the Roster állapot title', color(f, 'eventPanels', 'overview', 'roster', 'title'), 'bronze'),
            ('the Rövid leírás title', color(f, 'eventPanels', 'overview', 'desc', 'title'), 'bronze'),
            ('the Raid infó title', color(f, 'eventPanels', 'overview', 'info', 'title'), 'bronze'),
            ('the form heading', form_heading, 'bronze'),
            ('the Officer-rangok title', settings_title, 'bronze'),
            ('the window title', color(f, 'titleText'), 'bronzePale'),
            ('the subtitle', color(f, 'subtitleText'), 'bronze'),
            ('the minimap button', color(g.KodoTimesRaidMinimapButton, 'bg'), 'hordeGlass')]:
        check(got == WANT[want], f'{what} is {got}, not C.{want} {WANT[want]}')

# and in the source: no arcane-glass colour named in the raid window's files
NOT_HORDE_SRC = re.compile(r'\bC\.(' + '|'.join(NOT_HORDE) + r')\b')
for name in ('RaidUI.lua', 'RaidSignups.lua', 'RaidAdmin.lua', 'RaidRoster.lua', 'RaidBuffs.lua', 'RaidTactics.lua'):
    code = '\n'.join(line.split('--')[0] for line in (ADDON / name).read_text(encoding='utf-8').splitlines())
    used = sorted({m.group(0) for m in NOT_HORDE_SRC.finditer(code)})
    check(not used, f'{name} uses {used}')

# ---------------------------------------------------------------------------------------------------------------
# icons (0.12.1): every one a game client texture named in RaidUI.ICONS, nothing new under KodoTimes/Textures/; the
# header's kodo portrait and two banners, the main tabs, Szerkesztés / Törlés, the event's date and size, the Roster
# állapot roles and their check mark, Raid infó in one line, Szükséges, Taktika megnyitása and Bossok (N)
lua, g, ns = client()
# Infó / Taktika a placeholder again (as before RaidTactics.lua): Taktika megnyitása and Bossok greyed out, "Hamarosan"
lua.execute('NS.RaidUI.RegisterTab("event", { id = "info", label = "Infó / Taktika", order = 50, soon = true })')
ICONS = {k: v for k, v in ns.RaidUI.ICONS.items()}
check(len(ICONS) >= 20, f'RaidUI.ICONS has {len(ICONS)} icons')
bad = sorted(k for k, v in ICONS.items() if not isinstance(v, str) or not v.startswith('Interface\\')
             or v.lower().startswith('interface\\addons\\'))
check(not bad, f'RaidUI.ICONS entries not a game client texture (Interface\\...): {bad}')
# the textures the addon ships; the icons add none (a new one is a decision: add it here with its reason).
# onyxia_map: the Onyxia sketch of Infó / Taktika (0.12.0, tools/make_onyxia_map.py)
# raid_*: the raid window's material (0.13.0, tools/make_raid_textures.py): no client texture gives a 9-slice body
# with its own light in the Horde palette, an ornate frame or the header's mountains; still no icon among them
# barrow_*: the per-boss Barrow Deeps sketches of Infó / Taktika (0.14.0, tools/make_barrow_maps.py): positions drawn
# from our tactic text, which no client texture shows
SHIPPED = {'circle', 'circlering', 'glow', 'pin_fill', 'pin_frame', 'pin_gloss', 'pin_rim', 'pin_shadow', 'round',
           'roundline', 'shadow', 'onyxia_map'} | {f'toast_{k}{a}' for k in ('craftblue', 'craftepic', 'death', 'epicloot',
                                                                            'level60', 'levelround', 'levelup', 'skill')
                                                   for a in ('', '_alliance')} \
    | {f'raid_{k}' for k in ('panel', 'button', 'inset', 'frame', 'header')} \
    | {f'barrow_{k}' for k in ('chillhowl', 'tangleclaw', 'khalith', 'wellofsorrow', 'amethrax')}
textures = {t.stem for t in (ADDON / 'Textures').iterdir() if t.suffix.lower() == '.tga'}
check(textures == SHIPPED, f'KodoTimes/Textures/ changed: new {sorted(textures - SHIPPED)}, gone {sorted(SHIPPED - textures)}')
check(not [t for t in (ADDON / 'Textures').iterdir() if t.suffix.lower() != '.tga'], 'KodoTimes/Textures/ has a non-TGA file')
lua.execute('function Anchored(region, point, rel, relPoint)   -- region\'s first point is (point, rel, relPoint)\n'
            '    local p, r, rp = region:GetPoint(1)\n'
            '    return p == point and r == rel and rp == relPoint\n'
            'end\n'
            'function Shown(r)   -- shown, and so are its parents up to the window\n'
            '    while type(r) == "table" do\n'
            '        if not r.__shown then return false end\n'
            '        if r == KodoTimesRaidFrame then return true end\n'
            '        r = rawget(r, "__parent")\n'
            '    end\n'
            '    return false\n'
            'end')
start = 1765000000 + 3 * 86400
ns.Raid.Save('event', None, event(lua, targets={'tank': 1, 'healer': 0, 'melee': 7, 'ranged': 7}), None)
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidRow1)
f = g.KodoTimesRaidFrame
icons = set(ICONS.values())

# the header: title and subtitle as before, the kodo portrait in its ring, two banners with the crest
head = f.head
check(f.titleText.__text == 'Kodo Times' and f.subtitleText.__text == 'Guild Raid Manager',
      f'the header is {f.titleText.__text!r} / {f.subtitleText.__text!r}')
check(head.portrait is not None and head.portrait.__texture == 'Interface\\Icons\\Ability_Mount_Kodo_01'
      and ICONS['kodo'] == head.portrait.__texture and g.Shown(head.portrait),
      f'the header portrait is {head.portrait and head.portrait.__texture!r}')
check(head.ring is not None and g.Shown(head.ring), 'the portrait has no ring')
flags = list(head.flags.values()) if head.flags is not None else []
check(len(flags) == 2 and all(g.Shown(b) and g.Shown(b.cloth) and b.crest.__texture == ICONS['crest'] for b in flags),
      f'the header has {len(flags)} visible banners with the crest, expected 2')
if len(flags) == 2:
    check(flags[0].GetPoint(flags[0], 1)[0] == 'TOPLEFT' and flags[1].GetPoint(flags[1], 1)[0] == 'TOPRIGHT',
          'the banners are not one at each end of the header')
# the main tabs: an icon (a UI.ICONS path) above the label
for tab in ('raids', 'roster', 'tactics', 'settings'):
    b = g['KodoTimesRaidMainTab_' + tab]
    check(b is not None and b.icon is not None and b.icon.__texture in icons and g.Shown(b.icon),
          f'KodoTimesRaidMainTab_{tab} has no icon from UI.ICONS: {b and b.icon and b.icon.__texture!r}')
    if b is not None and b.icon is not None:
        check(b.icon.GetPoint(b.icon, 1)[0] == 'TOP' and b.label.GetPoint(b.label, 1)[0] == 'BOTTOM',
              f'KodoTimesRaidMainTab_{tab}: the icon is not above the label')
check(g.KodoTimesRaidMainTab_raids.icon.__texture == ICONS['raids']
      and g.KodoTimesRaidMainTab_settings.icon.__texture == ICONS['settings'], 'Raidek / Beállítások have the wrong icon')
# Szerkesztés and Törlés
for action in ('edit', 'delete'):
    b = g['KodoTimesRaidAction_' + action]
    check(b.icon is not None and b.icon.__texture == ICONS[action] and g.Shown(b.icon)
          and g.Anchored(b.icon, 'RIGHT', b.label, 'LEFT'), f'KodoTimesRaidAction_{action} has no {action} icon left of its label')
# the event's date next to a calendar, its size next to people
hd = f.header
check(hd.whenIcon.__texture == ICONS['calendar'] and g.Anchored(hd.when, 'LEFT', hd.whenIcon, 'RIGHT')
      and hd.when.__text == ns.RaidUI.FormatWhen(start), f'the date {hd.when.__text!r} has no calendar icon before it')
check(hd.sizeIcon.__texture == ICONS['people'] and g.Anchored(hd.size, 'LEFT', hd.sizeIcon, 'RIGHT')
      and hd.size.__text == '20 fő', f'the size {hd.size.__text!r} has no people icon before it')
# Roster állapot: the role icons; the check mark only on a cell that reached its target above zero
ov = f.eventPanels.overview


def marks():
    return {r: bool(ov.roster.cells[r].check.__shown) for r in ('tank', 'healer', 'dps')}


for role in ('tank', 'healer', 'dps'):
    cell = ov.roster.cells[role]
    check(cell.icon.__texture == ICONS[role] and g.Shown(cell.icon) and cell.check.__texture == ICONS['check'],
          f'the {role} cell has the icon {cell.icon.__texture!r}')
counts = [ov.roster.cells[r].count.__text for r in ('tank', 'healer', 'dps')]
check(counts == ['0 / 1', '0 / 0', '0 / 14'] and marks() == {'tank': False, 'healer': False, 'dps': False},
      f'with nobody signed up the cells are {counts} with check marks {marks()}')
ns.RaidSignups.Submit(ns.Raid.List('event')[1].id, 'Attending', 'TANK', '')
counts = [ov.roster.cells[r].count.__text for r in ('tank', 'healer', 'dps')]
check(counts == ['1 / 1', '0 / 0', '0 / 14'] and marks() == {'tank': True, 'healer': False, 'dps': False},
      f'with the tank target met the cells are {counts} with check marks {marks()} (only Tank expected)')
check(g.Shown(ov.roster.cells.tank.check), 'the Tank check mark is not visible')
ns.RaidSignups.Submit(ns.Raid.List('event')[1].id, 'Declined', None, None)
check(ov.roster.cells.tank.count.__text == '0 / 1' and not marks()['tank'], 'the check mark stayed after the tank declined')
# Raid infó: zone, size and bosses in one line, each after its icon; the invite and end lines still there
info = ov.info
check(info.zoneIcon.__texture == ICONS['zone'] and info.peopleIcon.__texture == ICONS['people']
      and info.bossesIcon.__texture == ICONS['bosses'], 'the Raid infó line lacks its icons')
check(g.Anchored(info.zone, 'LEFT', info.zoneIcon, 'RIGHT') and g.Anchored(info.peopleIcon, 'LEFT', info.zone, 'RIGHT')
      and g.Anchored(info.size, 'LEFT', info.peopleIcon, 'RIGHT') and g.Anchored(info.bossesIcon, 'LEFT', info.size, 'RIGHT')
      and g.Anchored(info.bosses, 'LEFT', info.bossesIcon, 'RIGHT'), 'zone, size and bosses are not in one line')
check((info.zone.__text, info.size.__text, info.bosses.__text) == ('Mount Hyjal', '20 fő', '13 boss'),
      f'the Raid infó line is {info.zone.__text!r} {info.size.__text!r} {info.bosses.__text!r}')
check(info.invite.__text == 'Invite: ' + ns.RaidUI.FormatTime(start - 15 * 60, start)
      and info.ends.__text == 'Várható vége: ' + ns.RaidUI.FormatTime(start + 3 * 3600, start)
      and g.Shown(info.invite) and g.Shown(info.ends), f'the invite / end lines are {info.invite.__text!r}, {info.ends.__text!r}')
check(info.needed.__text == 'Szükséges' and [i.__texture for i in info.neededIcons.values()]
      == [ICONS['flask'], ICONS['potion'], ICONS['food']] and info.neededText.__text, 'Raid infó has no Szükséges line')
# Bossok (N) from the catalogue; with Infó / Taktika a placeholder both buttons are greyed out and say so
tactic, bosses = g.KodoTimesRaidTacticsOpen, g.KodoTimesRaidBosses
check(bosses.label.__text == 'Bossok (13)', f'the bosses button is {bosses.label.__text!r}')
check(tactic.label.__text == 'Taktika megnyitása' and tactic.icon.__texture == ICONS['tactics']
      and bosses.icon.__texture == ICONS['bosses'] and g.Shown(tactic.icon) and g.Shown(bosses.icon),
      'Taktika megnyitása / Bossok have no label or icon')
for b in (tactic, bosses):
    g.tooltip.lines = lua.table()
    g.Run(b, 'OnEnter')
    check(b.__enabled is False and b.__alpha < 1 and list(g.tooltip.lines.values()) == ['Hamarosan'],
          f'{b.label.__text} is not greyed out with Hamarosan while Infó / Taktika is (tooltip {list(g.tooltip.lines.values())})')
    g.Run(b, 'OnClick')
    check(ov.__shown and not f.eventPanels.info, f'{b.label.__text} changed the tab while Infó / Taktika is Hamarosan')
# Onyxia: its own boss count
ony = ns.Raid.Save('event', None, event(lua, name='Ony', raid='onyxia', size=40, start=start + 86400, deadline=start,
                                        end=start + 86400 + 3 * 3600, invite=start + 86400 - 900,
                                        targets={'tank': 4, 'healer': 8, 'melee': 14, 'ranged': 14}), None)
g.Click(g.KodoTimesRaidRow2)
check(ony is not None and f.header.name.__text == 'Ony', 'the Onyxia event could not be opened')
want = ns.RaidCatalog.Get('onyxia').bosses
check(bosses.label.__text == f'Bossok ({want})', f'Onyxia shows {bosses.label.__text!r}')
# the selected row glows gold, the others do not
check(g.KodoTimesRaidRow2.glow[1].__shown and not g.KodoTimesRaidRow1.glow[1].__shown, 'the selected row has no glow')

# with Infó / Taktika filled in (RaidTactics.lua): both buttons usable on Onyxia (its bosses are written) and open it
lua, g, ns = client()
ns.Raid.Save('event', None, event(lua, name='Ony', raid='onyxia', size=40,
                                  targets={'tank': 4, 'healer': 8, 'melee': 14, 'ranged': 14}), None)
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidRow1)
f = g.KodoTimesRaidFrame
for b in ('KodoTimesRaidTacticsOpen', 'KodoTimesRaidBosses'):
    check(g[b].__enabled is not False and g[b].__alpha == 1 and g[b].tip is None, f'{b} is greyed out though Infó / Taktika is there')
    g.Click(g[b])
    panel = f.eventPanels.info
    check(panel is not None and panel.__shown and not f.eventPanels.overview.__shown, f'{b} did not open Infó / Taktika')
    check(color(g.KodoTimesRaidEventTab_info, 'glass', 'fill', 1) == rgb(ns.C.gold)
          and color(g.KodoTimesRaidEventTab_overview, 'glass', 'fill', 1) == rgb(ns.C.hordeGlass),
          f'after {b} the Infó / Taktika tab is not the active (gold) one')
    g.Click(g.KodoTimesRaidEventTab_overview)
    check(f.eventPanels.overview.__shown, 'Áttekintés did not come back')
# the Roster and Taktikák main tabs keep their icons when their files register the real tabs
check(g.KodoTimesRaidMainTab_roster.icon.__texture == ICONS['roster'] and not g.KodoTimesRaidMainTab_roster.soon
      and g.KodoTimesRaidMainTab_tactics.icon.__texture == ICONS['tactics'] and not g.KodoTimesRaidMainTab_tactics.soon,
      'the Roster / Taktikák main tabs lost their icons')

# ---------------------------------------------------------------------------------------------------------------
# 0.15.0: battleground events. ValidateEvent takes a Warsong Gulch event of 10 with tank 0 and refuses a battleground
# event with another size, a tank target or raids = 2, each with its Hungarian message; RaidCount is 1 for them
lua, g, ns = client()
WSG = {'name': 'WSG premade', 'raid': 'wsg', 'size': 10, 'targets': {'tank': 0, 'healer': 3, 'melee': 4, 'ranged': 3}}
AB = {'name': 'AB premade', 'raid': 'ab', 'size': 15, 'targets': {'tank': 0, 'healer': 4, 'melee': 6, 'ranged': 5}}
for kw in (WSG, dict(WSG, raids=1), AB, dict(AB, raid='darkspear'), dict(WSG, targets={'tank': 0, 'healer': 2, 'melee': 2, 'ranged': 2})):
    errs = ns.Raid.ValidateEvent(event(lua, **kw))
    check(errs is None, f'a battleground event {kw} fails: {to_py(errs)}')
    check(ns.Raid.RaidCount(event(lua, **kw)) == 1 and ns.Raid.IsBG(event(lua, **kw)), f'{kw} is not a battleground of 1 raid')
BG_BAD = [
    (dict(WSG, size=15), 'size', 'A(z) Warsong Gulch csak 10 fős lehet.'),
    (dict(AB, size=10, targets={'tank': 0, 'healer': 3, 'melee': 4, 'ranged': 3}), 'size', 'A(z) Arathi Basin csak 15 fős lehet.'),
    (dict(AB, size=40, targets={'tank': 0, 'healer': 8, 'melee': 14, 'ranged': 14}), 'size', 'A(z) Arathi Basin csak 15 fős lehet.'),
    (dict(WSG, targets={'tank': 1, 'healer': 3, 'melee': 3, 'ranged': 3}), 'targets', 'Battlegroundon nincs tank: a Tank cél 0 legyen.'),
    (dict(AB, targets={'tank': 2, 'healer': 4, 'melee': 4, 'ranged': 5}), 'targets', 'Battlegroundon nincs tank: a Tank cél 0 legyen.'),
    (dict(WSG, raids=2), 'raids', 'Battlegroundra csak egy csapat mehet: a raidek száma 1.'),
]
for kw, field, msg in BG_BAD:
    errs = to_py(ns.Raid.ValidateEvent(event(lua, **kw)))
    check(errs is not None and set(errs) == {field} and errs[field] == msg, f'a battleground event {kw} is marked as {errs}')
    r, errs = g.Try(ns.Raid.Save, 'event', None, event(lua, **kw), None)
    check(r is None and errs is not None and errs[field], f'a bad battleground event {kw} was saved')
check(ns.Raid.RaidCount(event(lua, **dict(WSG, raids=2))) == 1, 'a Warsong Gulch event with raids = 2 counts as 2 raids')
# raid events as before: 15 players is no raid size, a tank target is fine, 10 and 20 may be 2 raids
RAID15 = {'raid': 'barrow', 'size': 15, 'targets': {'tank': 2, 'healer': 3, 'melee': 5, 'ranged': 5}}
check(set(to_py(ns.Raid.ValidateEvent(event(lua, **RAID15)))) == {'size'}
      and to_py(ns.Raid.ValidateEvent(event(lua, **RAID15)))['size'] == 'A méret 10, 20 vagy 40 fő lehet.',
      'a 15-player raid event is not refused as before')
check(records(lua) == 0, f'bad battleground events were stored: {records(lua)}')

# the form: the Raid / BG switch shows the raids (new event) or exactly the three battlegrounds; Arathi Basin takes 15
# and 0 / 4 / 6 / 5, hides the size buttons ("15 fő" instead), Raidek száma and the Tank box; published it is saved as
# such; editing shows BG again; switching back to Raid shows the raids with nothing picked
lua.execute('texts = {}')
g.SlashCmdList.KODOTIMES('raid')
g.Click(g.KodoTimesRaidNew)
form = g.KodoTimesRaidFrame.form
RAID_IDS, BG_IDS = ('barrow', 'hyjal', 'onyxia'), ('wsg', 'ab', 'darkspear')


def raid_buttons():
    return [i for i in RAID_IDS + BG_IDS if g['KodoTimesRaidFormRaid_' + i].__shown]


def targets():
    return [text(g['KodoTimesRaidFormTarget_' + r]) for r in ('tank', 'healer', 'melee', 'ranged')]


check(g.KodoTimesRaidFormKind_raid.label.__text == 'Raid' and g.KodoTimesRaidFormKind_bg.label.__text == 'BG'
      and g.KodoTimesRaidFormKind_raid.active and not g.KodoTimesRaidFormKind_bg.active and form.kind == 'raid',
      'a new event\'s form does not start on Raid')
check(raid_buttons() == list(RAID_IDS), f'the Raid switch shows {raid_buttons()}')
g.Click(g.KodoTimesRaidFormKind_bg)
check(g.KodoTimesRaidFormKind_bg.active and not g.KodoTimesRaidFormKind_raid.active and form.kind == 'bg',
      'BG is not the active switch')
check(raid_buttons() == list(BG_IDS), f'the BG switch shows {raid_buttons()}')
check([g['KodoTimesRaidFormRaid_' + i].label.__text for i in BG_IDS] == ['Warsong Gulch', 'Arathi Basin', 'Darkspear Islands']
      and all(g['KodoTimesRaidFormRaid_' + i].icon.__texture.startswith('Interface\\Icons\\') for i in BG_IDS),
      'the battleground buttons are not named Warsong Gulch / Arathi Basin / Darkspear Islands with their icons')
check(not g.KodoTimesRaidFormRaids.__shown and not g.KodoTimesRaidFormTarget_tank.__shown
      and not g.KodoTimesRaidFormSize.__shown, 'BG before a pick: Raidek száma, the Tank box or the size buttons shown')
g.Click(g.KodoTimesRaidFormRaid_ab)
check(form.raid == 'ab' and form.size == 15 and targets() == ['0', '4', '6', '5'] and g.KodoTimesRaidFormRaid_ab.active,
      f'Arathi Basin picked: raid {form.raid}, size {form.size}, targets {targets()}')
check(not g.KodoTimesRaidFormRaids.__shown and not g.KodoTimesRaidFormTarget_tank.__shown
      and g.KodoTimesRaidFormTarget_healer.__shown and form.sizeFixed.__shown and form.sizeFixed.__text == '15 fő'
      and not g.KodoTimesRaidFormSize.__shown,
      'with Arathi Basin Raidek száma, the Tank box or the size buttons are shown, or the size does not say 15 fő')
tank_label = g.KodoTimesRaidFormTargets.labels.tank
check(not tank_label.__shown, 'the Tank target label is shown with BG')
g.Click(g.KodoTimesRaidFormRaid_wsg)
check(form.size == 10 and targets() == ['0', '3', '4', '3'] and not g.KodoTimesRaidFormRaids.__shown
      and form.sizeFixed.__text == '10 fő', f'Warsong Gulch picked: size {form.size}, targets {targets()}, '
      f'Raidek száma shown {g.KodoTimesRaidFormRaids.__shown}')
g.Click(g.KodoTimesRaidFormRaid_ab)
g.KodoTimesRaidFormName.SetText(g.KodoTimesRaidFormName, 'AB csütörtök')
g.Click(g.KodoTimesRaidFormPublish)
lst = ns.Raid.List('event')
d = lst[1].data if len(lst) == 1 else None
check(d is not None and d.raid == 'ab' and d.size == 15 and d.raids is None
      and to_py(d.targets) == {'tank': 0, 'healer': 4, 'melee': 6, 'ranged': 5} and d.status == 'SignupsOpen',
      f'the published Arathi Basin event is {to_py(d) if d else None}')
f = g.KodoTimesRaidFrame
ov = f.eventPanels.overview
check(f.header.size.__text == '15 fő' and f.header.icon.__texture == ns.RaidCatalog.Get('ab').icon,
      f'the header of the Arathi Basin event says {f.header.size.__text!r}')
check(not ov.roster.cells.tank.__shown and ov.roster.cells.healer.__shown and ov.roster.cells.dps.__shown
      and ov.roster.cells.healer.count.__text == '0 / 4' and ov.roster.cells.dps.count.__text == '0 / 11'
      and ov.roster.total.__text == '0 / 15', 'Roster állapot of a battleground event shows a Tank cell or wrong counts')
check(not ov.buffs.__shown and ov.info.__shown and not ov.info.bosses.__shown and ov.info.zone.__text == 'Arathi Highlands',
      'a battleground event shows Raid buff lefedettség or a boss count')
check(not g.KodoTimesRaidEventTab_buffs.__shown and all(g['KodoTimesRaidEventTab_' + t].__shown
                                                        for t in ('overview', 'signups', 'roster', 'info')),
      'a battleground event shows the Buffok tab or lost another tab')
bosses = g.KodoTimesRaidBosses
check(bosses.__enabled is False and bosses.__alpha == 0.45, 'Bossok is not greyed out on a battleground event')
g.Click(g.KodoTimesRaidEventTab_signups)
g.Click(g.KodoTimesRaidEventTab_roster)
g.Click(g.KodoTimesRaidEventTab_info)
# editing: BG is the switch, Arathi Basin picked, the Tank box hidden; Raid shows the raids again, nothing picked
g.Click(g.KodoTimesRaidAction_edit)
check(form.kind == 'bg' and g.KodoTimesRaidFormKind_bg.active and raid_buttons() == list(BG_IDS)
      and g.KodoTimesRaidFormRaid_ab.active and form.size == 15 and targets() == ['0', '4', '6', '5']
      and not g.KodoTimesRaidFormTarget_tank.__shown and not g.KodoTimesRaidFormRaids.__shown,
      f'editing the Arathi Basin event: kind {form.kind}, buttons {raid_buttons()}, targets {targets()}')
g.Click(g.KodoTimesRaidFormKind_raid)
check(form.kind == 'raid' and raid_buttons() == list(RAID_IDS) and form.raid is None and form.size is None
      and g.KodoTimesRaidFormTarget_tank.__shown and g.KodoTimesRaidFormSize.__shown and not form.sizeFixed.__shown,
      f'back to Raid: kind {form.kind}, buttons {raid_buttons()}, raid {form.raid}, size {form.size}')
g.Click(g.KodoTimesRaidFormRaid_barrow)
check(targets() == ['2', '3', '2', '3'] and g.KodoTimesRaidFormRaids.__shown, 'Barrow Deeps after BG does not fill 2/3/2/3')
g.Click(g.KodoTimesRaidFormCancel)
# Hungarian only in the battleground views (the form with BG, Áttekintés, Jelentkezők, Roster, Infó / Taktika)
on_screen = [t for t in g.texts.values() if isinstance(t, str)]
english = sorted({m.group(0) for t in on_screen for m in ENGLISH.finditer(without_names(t))})
check(not english, f'English words in the battleground views: {english}')
# a Buffok tab left open goes to Áttekintés on a battleground event, and is back on a raid event
hy = ns.Raid.Save('event', None, event(lua, start=start + 86400, deadline=start, end=start + 86400 + 3 * 3600,
                                       invite=start + 86400 - 900), None)
ns.RaidUI.Refresh()
row_of = {r.key: r for r in f.rows.values() if r.key}
g.Click(row_of['event:' + hy.id])
g.Click(g.KodoTimesRaidEventTab_buffs)
check(f.eventPanels.buffs.__shown and g.KodoTimesRaidEventTab_buffs.__shown,
      'Buffok does not open on a raid event')
g.Click(row_of['event:' + lst[1].id])
check(not f.eventPanels.buffs.__shown and ov.__shown and not g.KodoTimesRaidEventTab_buffs.__shown,
      'Buffok stays open on a battleground event')
g.Click(row_of['event:' + hy.id])
check(f.eventPanels.buffs.__shown and g.KodoTimesRaidEventTab_buffs.__shown and not bool(f.eventPanels.overview.__shown),
      'Buffok is not back on the raid event')
g.Click(g.KodoTimesRaidEventTab_overview)
check(ov.buffs.__shown and ov.roster.cells.tank.__shown and ov.info.bosses.__shown, 'a raid event after a battleground lost its Tank cell, buffs or bosses')
# the release: TOC 0.15.0 or later, its README.txt changelog entry says battleground events show only on the new version
readme = (ADDON / 'README.txt').read_text(encoding='utf-8')
entry = re.search(r'^0\.15\.0: .*?(?=^\S|\Z)', readme, re.S | re.M)
check(entry is not None and 'Battleground' in entry.group(0) and 'csak a 0.15.0-s és újabb verzión látszanak' in entry.group(0)
      and 'Alterac Valley' in entry.group(0), 'README.txt has no 0.15.0 changelog entry saying battleground events show only on the new version')
check('Battleground esemény (0.15.0' in readme.split('KÉZI TESZTEK')[1] if 'KÉZI TESZTEK' in readme else False,
      'README.txt has no manual test of battleground events')

# ---------------------------------------------------------------------------------------------------------------
# 0.17.1 (#80): our full name. On this server UnitName("player") may be only the first part ("Szijas") and the PvP name
# may have a title in front or be missing; when that first part is two members' (Szijas Witchking rank 5, Szijas Saruman
# rank 4), every other client drops our records. Raid.Me finds the full name in the guild roster: one match, else by
# GUID (17th value), else by rank, level, class and online (3rd, 4th, 11th, 9th); otherwise it stays short, and
# Raid.MyNameProblem says why Write saves nothing. Only a found name is cached, and GUILD_ROSTER_UPDATE clears it.
NAME_STUBS = r'''
function GetGuildRosterInfo(i)
    local m = roster[i]
    if m then
        return m[1], "Rang", m[2], m.level, "Class", "Zone", "", "", m.online, 0, m.class, 0, 0, false, false, 4, m.guid
    end
end
function UnitPVPName() return pvpName end
function UnitGUID() return myGuid end
'''
WITCHKING = {1: 'Szijas Witchking-Forever', 2: 5, 'level': 60, 'class': 'MAGE', 'online': True, 'guid': 'Player-1-0001'}
SARUMAN = {1: 'Szijas Saruman-Forever', 2: 4, 'level': 60, 'class': 'MAGE', 'online': True, 'guid': 'Player-1-0002'}
OTHERS = [{1: 'Gm-Forever', 2: 0}, {1: 'Tag-Forever', 2: 4}]


def name_client(members, name='Szijas', rank=5, pvp=None, guid=None, level=None, roster_event=True):
    """A client whose UnitName is name (and UnitPVPName pvp, UnitGUID guid), with these roster entries (dicts: 1 name,
    2 rank, level, class, online, guid); roster_event: GUILD_ROSTER_UPDATE fired once the roster is in."""
    lua, g, ns = client(name=name, rank=rank, roster=[])
    lua.execute(NAME_STUBS)
    g.pvpName, g.myGuid, g.myLevel = pvp, guid, level
    g.SetRoster(to_lua(lua, members))
    if roster_event:
        g.FireEvent('GUILD_ROSTER_UPDATE')
    return lua, g, ns


def kodoraid(g):
    return [s for s in g.sent.values() if s.prefix == 'KODORAID']


two = [*OTHERS, WITCHKING, SARUMAN]
# split by rank (Witchking is rank 5, Saruman rank 4), with a title in front of the PvP name and with none
for pvp in ('Private Szijas Witchking', None):
    lua, g, ns = name_client(two, pvp=pvp)
    check(ns.MyName() == 'Szijas', f'ns.MyName with PvP name {pvp!r} is {ns.MyName()!r} (the case of the ticket: short)')
    check(ns.Raid.Me() == 'Szijas Witchking' and ns.Raid.MyNameProblem() is None,
          f'Raid.Me with PvP name {pvp!r} on Szijas Witchking (rank 5) is {ns.Raid.Me()!r}')
    check(ns.Raid.IsMe('Szijas Witchking') and ns.Raid.IsMe('Szijas') and not ns.Raid.IsMe('Szijas Saruman'),
          'IsMe on Szijas Witchking: his full name, his short name yes, Szijas Saruman no')
    r, errs = g.Try(ns.Raid.Save, 'event', None, event(lua), None)
    check(r is None and errs['_'] == 'Ehhez nincs jogosultságod.', f'a rank 5 member saving an event: {to_py(errs)}')
lua, g, ns = name_client(two, rank=4)
check(ns.Raid.Me() == 'Szijas Saruman', f'Raid.Me on Szijas Saruman (rank 4) is {ns.Raid.Me()!r}')
# one match: the only member whose first part it is
lua, g, ns = name_client([*OTHERS, WITCHKING], rank=4)
check(ns.Raid.Me() == 'Szijas Witchking', f'Raid.Me with one Szijas in the roster is {ns.Raid.Me()!r}')
# two matches split by GUID only (same rank, level, class, both online)
same = [*OTHERS, {**WITCHKING, 2: 4}, SARUMAN]
for guid, want in (('Player-1-0001', 'Szijas Witchking'), ('Player-1-0002', 'Szijas Saruman')):
    lua, g, ns = name_client(same, rank=4, guid=guid)
    check(ns.Raid.Me() == want, f'Raid.Me with GUID {guid} is {ns.Raid.Me()!r}, expected {want!r}')
# ... by level, by class, by the online flag (same rank, no GUID from the client)
for what, a, b in (('level', {'level': 60}, {'level': 42}), ('class', {'class': 'MAGE'}, {'class': 'WARRIOR'}),
                   ('online', {'online': True}, {'online': False})):
    members = [*OTHERS, {**WITCHKING, 2: 4, **a}, {**SARUMAN, **b}]
    lua, g, ns = name_client(members, rank=4)
    check(ns.Raid.Me() == 'Szijas Witchking' and ns.Raid.MyNameProblem() is None,
          f'two Szijas split by {what}: Raid.Me is {ns.Raid.Me()!r}')
# two matches that cannot be split (same rank, level, class, both online, no GUID): short, and nothing is saved
lua, g, ns = name_client([*OTHERS, {**WITCHKING, 2: 0}, {**SARUMAN, 2: 0}], rank=0)
problem = ns.Raid.MyNameProblem()
check(ns.Raid.Me() == 'Szijas' and isinstance(problem, str) and 'Szijas' in problem and 'nem mentettem el' in problem,
      f'two Szijas that cannot be split: Raid.Me {ns.Raid.Me()!r}, MyNameProblem {problem!r}')
before = len(kodoraid(g))
r, errs = g.Try(ns.Raid.Save, 'event', None, event(lua), None)
check(r is None and errs is not None and errs['_'] == problem and records(lua) == 0 and len(kodoraid(g)) == before,
      f'an event saved under the ambiguous short name: stored {records(lua)}, errs {to_py(errs)}, '
      f'{len(kodoraid(g)) - before} KODORAID message(s)')
# the same client given a GUID the roster has: resolved (and saving works again)
g.myGuid = 'Player-1-0002'
check(ns.Raid.Me() == 'Szijas Saruman' and ns.Raid.MyNameProblem() is None, f'with a GUID Raid.Me is {ns.Raid.Me()!r}')
rec = ns.Raid.Save('event', None, event(lua), None)
check(rec is not None and rec.author == 'Szijas Saruman', 'after resolving, the officer\'s event is not saved under the full name')
# the roster not loaded at login: short (and no refusal) until GUILD_ROSTER_UPDATE brings it, then the full name
lua, g, ns = name_client([], roster_event=False)
check(ns.Raid.Me() == 'Szijas' and ns.Raid.MyNameProblem() is None and not ns.Raid.RosterReady(),
      f'before the roster: Raid.Me {ns.Raid.Me()!r}, MyNameProblem {ns.Raid.MyNameProblem()!r}')
g.SetRoster(to_lua(lua, two))
g.FireEvent('GUILD_ROSTER_UPDATE')
check(ns.Raid.Me() == 'Szijas Witchking', f'after GUILD_ROSTER_UPDATE Raid.Me is {ns.Raid.Me()!r}')
# a found name is cached until the next GUILD_ROSTER_UPDATE, which looks again
g.SetRoster(to_lua(lua, [*OTHERS, {1: 'Szijas Masik-Forever', 2: 5}]))
check(ns.Raid.Me() == 'Szijas Witchking', f'the found name was not kept until the next roster update: {ns.Raid.Me()!r}')
g.FireEvent('GUILD_ROSTER_UPDATE')
check(ns.Raid.Me() == 'Szijas Masik', f'GUILD_ROSTER_UPDATE did not clear the found name: {ns.Raid.Me()!r}')
# a name that already has a space is kept as it is (from UnitName, or from a PvP name without a title)
lua, g, ns = name_client(two, name='Szijas Witchking', rank=4)
check(ns.Raid.Me() == 'Szijas Witchking', f'a two-part UnitName became {ns.Raid.Me()!r}')
lua, g, ns = name_client(two, pvp='Szijas Saruman', rank=5)
check(ns.Raid.Me() == 'Szijas Saruman', f'a PvP name without a title became {ns.Raid.Me()!r}')
# a single-part name nobody else shares, and one that is in no roster entry at all
lua, g, ns = name_client(two, name='Tag', rank=4)
check(ns.Raid.Me() == 'Tag' and ns.Raid.MyNameProblem() is None, f'Tag became {ns.Raid.Me()!r}')
lua, g, ns = name_client(two, name='Senki', rank=4)
check(ns.Raid.Me() == 'Senki' and ns.Raid.MyNameProblem() is None, f'a name outside the roster became {ns.Raid.Me()!r}')
# RankOf / Authorize still drop an ambiguous author on receive
lua, g, ns = name_client(two, name='Gm', rank=0)
check(ns.Raid.RankOf('Szijas') is None and ns.Raid.RankOf('Szijas Witchking') == 5,
      f'RankOf of the short name {ns.Raid.RankOf("Szijas")!r}, of the full name {ns.Raid.RankOf("Szijas Witchking")!r}')
# the release: 0.17.1 or later, its README.txt changelog entry
version = re.search(r'^## Version:\s*(\S+)', (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8'), re.M).group(1)
check(tuple(int(x) for x in version.split('.')) >= (0, 17, 1), f'the version {version} is not 0.17.1 or later')
entry = re.search(r'^0\.17\.1: .*?(?=^\S|\Z)', readme, re.S | re.M)
check(entry is not None and 'Szijas' in entry.group(0) and 'guild' in entry.group(0),
      'README.txt has no 0.17.1 changelog entry about the full name of two members sharing a first name')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print('PASS: catalogue (10/20/40, DefaultTargets 2/3/2/3, 2/4/7/7, 4/8/14/14); KodoTimesDB.raid schema 1 per realm/guild, '
      'kept after reload; bad events not saved, fields marked; only rank 0 (or a configured rank) is an officer, '
      'guild members only (no minimap button or window without a guild, shown / hidden on joining / leaving), '
      "a member's event/edit/tombstone dropped; /kodo raid toggles the window, /kodo raidhir the news; minimap "
      'button, window place and size saved and restored; Roster/Buffok/Taktikák/Infó active, no Hamarosan; '
      'Hungarian (header Kodo Times / Guild Raid Manager), Theme.lua only; end / invite pre-filled (start + 3 h, '
      'start - 15 min), marked when bad, saved, edited, shown in Raid infó, round-tripped and received; events without '
      'them still valid, listed and synced; Horde style: red glow, bronze edges and titles, red primary buttons and '
      'active main tabs, gold active event tab, no violet/cyan/navy, Theme.lua colours of the news/map/options kept; '
      'icons (0.12.1): all RaidUI.ICONS are Interface\\ client textures, Textures/ as SHIPPED (0.13.0: + the raid_* '
      'material), kodo portrait and two '
      'banners, main tab / Szerkesztés / Törlés / date / size / role / Raid infó icons, check mark only on a met target, '
      'Bossok (13), Taktika megnyitása Hamarosan or opening Infó / Taktika; at least 880 x 680; 0.12.11: raids '
      'missing / 1 / 2 (10 and 20 players) valid, 2 at 40, 3, 0, 1.5, "x" refused; Raidek száma 1 / 2 on the form '
      '(hidden at 40), saved, shown again when editing; "10 fő × 2" in the header and the list row; 0.15.0: '
      'List("raid") / List("bg") (Warsong Gulch 10, Arathi Basin 15, Darkspear Islands 15, no Alterac Valley), battleground '
      'events valid at their size with tank 0 and 1 raid, refused with a Hungarian message otherwise; the form\'s Raid / BG '
      'switch (Arathi Basin: 15, 0/4/6/5, no Raidek száma or Tank box), edited as BG; no Tank cell, buff block, boss count '
      'or Buffok tab on a battleground event (Buffok back on a raid event); Hungarian; README.txt changelog; 0.17.1: a short '
      'UnitName resolved to the roster\'s full name (one match, GUID, rank, level, class, online; a title-prefixed or '
      'missing PvP name), kept short and refused with a Hungarian message (nothing stored or sent) when two members '
      'cannot be split, resolved after the roster loads, cached until GUILD_ROSTER_UPDATE; RankOf still drops the short '
      'name')
