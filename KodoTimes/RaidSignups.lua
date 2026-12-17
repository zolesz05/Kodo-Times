-- Kodo Times - Raid Management signups: the signup record type, the signup bar under Áttekintés and the
-- Jelentkezők tab (0.11.1)
--
-- One record per player and event: type "signup", id "<eventId>:<player>", data = { event, player, class, level,
-- role = TANK | HEALER | DPS, note, status = Attending | Tentative | Declined | Withdrawn }. The name, class and level
-- are filled in from the player; withdrawing is a status (Withdrawn), a signup is never deleted.
-- Only the player writes their own signup, and only to a SignupsOpen event, up to its deadline. Every client checks
-- that again on a signup from the guild: the author is the player the record is for and it is dated by the deadline.
-- 0.12.3: an officer (Raid.CanOfficer) may also write the signup of any guild member, from the Jelentkezők tab (someone
-- who said in chat they are coming); the member can change it later as their own.
-- Nothing here puts anyone on the roster: any number of Attending signups is taken.
-- 0.12.5: a raid is for level 60 characters. Below it the signup bar is greyed out (S.Submit refuses too), and a signup
-- of a player below it (S.LevelOf: their level now, not the one saved) is listed grey but not counted (S.Eligible).
-- Signups from the guild are still taken whatever their level: they count once the player is 60, without a new one.
-- 0.12.6: data.spec (optional) is a talent spec of data.class, an id of S.SPECS (PALADIN: HOLY, PROTECTION,
-- RETRIBUTION ...). It is picked on every signup (the bar's Spec menu, the officer's spec icons) and saved as given;
-- the Jelentkezők list shows its icon before the name. A signup without one (older clients) is still valid.
-- 0.12.7: an officer sees how many signups changed since they last opened an event's Jelentkezők tab ("+2" on the
-- event's row, "Jelentkezők (N) · +2" on the tab): kept per character in KodoTimesChar.raidSignupsSeen, nothing synced.
-- 0.12.8: the Jelentkezők tab as in the design: icons in the role summary (spread evenly, separators) and in the list
-- (its header, the class before the name, the role, a check mark before "Jön", striped rows), the add panel titled.
-- 0.15.1: data.leftAt (optional, server time) is when the player last left: set when a save makes the status Withdrawn
-- or Declined from another one, then carried over on every later save (back to Attending too). RaidRoster.lua drops a
-- roster member whose leftAt is later than the roster's save, so they come back unassigned if they sign up again.
-- 0.16.3: data.joinedAt (optional, server time) is when the player joined: set when a save makes the status Attending or
-- Tentative from none or from Withdrawn / Declined (S.LEAVING), then carried over on every later save (a note, role or
-- spec change, Jön <-> Talán, leaving too). S.JoinOrder numbers the counted Jön / Talán signups 1, 2, 3 by it (the
-- last save's ts without one: an older client wrote it); the Jelentkezők list shows that number in its "#" column.
local ADDON_NAME, ns = ...
local C = ns.C
local format = string.format
local Raid = ns.Raid

local S = {
    ROLES = { "TANK", "HEALER", "DPS" },
    STATUSES = { "Attending", "Tentative", "Declined", "Withdrawn" },
    NOTE_MAX = 120,   -- bytes
    LEVEL_MIN = 60,   -- 0.12.5: who may sign up, and whose signup counts
}
ns.RaidSignups = S

-- 0.12.6: the talent specs of each class (UnitClass's token), in the talent frame's order: { id, label, icon }; the
-- icons are game client textures (the talent tabs' icons), as RaidUI.ICONS; 0.12.10: the labels are the English short
-- forms raiders use (Arms / Fury / Prot), shown by the Spec menu and button and the officer's spec icon tooltips
local function Spec(id, label, icon) return { id = id, label = label, icon = "Interface\\Icons\\" .. icon } end
S.SPECS = {
    WARRIOR = {
        Spec("ARMS", "Arms", "Ability_Warrior_SavageBlow"),
        Spec("FURY", "Fury", "Ability_Warrior_InnerRage"),
        Spec("PROTECTION", "Prot", "Ability_Warrior_DefensiveStance"),
    },
    PALADIN = {
        Spec("HOLY", "Holy", "Spell_Holy_HolyBolt"),
        Spec("PROTECTION", "Prot", "Spell_Holy_DevotionAura"),
        Spec("RETRIBUTION", "Ret", "Spell_Holy_AuraOfLight"),
    },
    HUNTER = {
        Spec("BEASTMASTERY", "BM", "Ability_Hunter_BeastTaming"),
        Spec("MARKSMANSHIP", "MM", "Ability_Marksmanship"),
        Spec("SURVIVAL", "Surv", "Ability_Hunter_SwiftStrike"),
    },
    ROGUE = {
        Spec("ASSASSINATION", "Assa", "Ability_Rogue_Eviscerate"),
        Spec("COMBAT", "Combat", "Ability_BackStab"),
        Spec("SUBTLETY", "Sub", "Ability_Stealth"),
    },
    PRIEST = {
        Spec("DISCIPLINE", "Disc", "Spell_Holy_WordFortitude"),
        Spec("HOLY", "Holy", "Spell_Holy_Renew"),
        Spec("SHADOW", "Shadow", "Spell_Shadow_ShadowWordPain"),
    },
    SHAMAN = {
        Spec("ELEMENTAL", "Ele", "Spell_Nature_Lightning"),
        Spec("ENHANCEMENT", "Enh", "Spell_Nature_LightningShield"),
        Spec("RESTORATION", "Resto", "Spell_Nature_MagicImmunity"),
    },
    MAGE = {
        Spec("ARCANE", "Arcane", "Spell_Holy_MagicalSentry"),
        Spec("FIRE", "Fire", "Spell_Fire_FireBolt02"),
        Spec("FROST", "Frost", "Spell_Frost_FrostBolt02"),
    },
    WARLOCK = {
        Spec("AFFLICTION", "Affli", "Spell_Shadow_DeathCoil"),
        Spec("DEMONOLOGY", "Demo", "Spell_Shadow_Metamorphosis"),
        Spec("DESTRUCTION", "Destro", "Spell_Shadow_RainOfFire"),
    },
    DRUID = {
        Spec("BALANCE", "Balance", "Spell_Nature_StarFall"),
        Spec("FERAL", "Feral", "Ability_Racial_BearForm"),
        Spec("RESTORATION", "Resto", "Spell_Nature_HealingTouch"),
    },
}
local NO_SPECS = {}

-- the specs of a class token (an empty list for an unknown class)
function S.SpecsOf(class) return S.SPECS[class or ""] or NO_SPECS end

-- a spec of a class: { id, label, icon }, or nil when the class has no such spec
function S.SpecOf(class, spec)
    for _, sp in ipairs(S.SpecsOf(class)) do
        if sp.id == spec then return sp end
    end
    return nil
end

-- the icon of a class's spec (a game client texture), or nil
function S.SpecIcon(class, spec)
    local sp = S.SpecOf(class, spec)
    return sp and sp.icon or nil
end

local L = {
    roles = { TANK = "Tank", HEALER = "Gyógyító", DPS = "DPS" },
    status = { Attending = "Jön", Tentative = "Talán", Declined = "Nem jön", Withdrawn = "Visszavonta" },
    closed = "A jelentkezés lezárva", late = "Lejárt a határidő", noEvent = "Nincs ilyen esemény.",
    nothing = "Nincs mit visszavonni.",
    role = "Szerep: %s", note = "Megjegyzés", pickRole = "Válassz szerepet.",
    attend = "Jelentkezem", tentative = "Talán", decline = "Nem jövök", withdraw = "Visszavonom",
    mine = "Jelentkezésed: %s · %s", notYet = "Még nem jelentkeztél.",
    tab = "Jelentkezők (%d)", summary = "Role-összesítő", total = "Összesen", maybe = "ebből talán: %d",
    cols = { num = "#", name = "Név", level = "Szint", role = "Szerep", status = "Státusz", note = "Megjegyzés" },
    empty = "Még senki nem jelentkezett.", more = "Görgess: %d–%d / %d",
    -- 0.12.3: an officer adds a guild member on the Jelentkezők tab
    noRight = "Ehhez nincs jogosultságod.", typeName = "Írj be egy nevet.", notMember = "%s nem guildtag.",
    addName = "Név", add = "Hozzáadás", added = "Mentve: %s · %s · %s",
    addTitle = "Jelentkezés",                           -- 0.12.8: the add panel's title
    -- 0.12.4: the withdrawn signups' header on the Jelentkezők tab
    withdrawn = "Lejelentkezett",
    lowLevel = "Csak 60-as karakter jelentkezhet.",   -- 0.12.5
    noSpec = "Spec: –", badSpec = "Ez a spec nem ehhez a classhoz tartozik.",   -- 0.12.6
    unread = " · +%d",                                  -- 0.12.7: after the tab's title
    noTank = "Battlegroundra csak Gyógyító vagy DPS jelentkezhet.",   -- 0.15.0
    -- 0.16.3: the "#" column: a number's tooltip, the header's tooltip
    joinedNth = "%d. jelentkező", joinedOld = "Régebbi verzióval mentve: az utolsó mentés ideje, nem a jelentkezésé.",
    byJoin = "Jelentkezési sorrend", byJoinOn = "Kattints: vissza a státusz, szerep és név szerinti sorrendhez.",
    byJoinOff = "Kattints: a jelentkezők a jelentkezés sorrendjében.",
}
S.L = L

local ROLE_SET, STATUS_SET, ROLE_ORDER, STATUS_ORDER = {}, {}, {}, {}
for i, r in ipairs(S.ROLES) do ROLE_SET[r], ROLE_ORDER[r] = true, i end
for i, s in ipairs(S.STATUSES) do STATUS_SET[s], STATUS_ORDER[s] = true, i end
-- 0.15.1: the statuses that take a player off the roster (RaidRoster.lua's R.LeftAfter)
S.LEAVING = { Withdrawn = true, Declined = true }
-- the summary key of each role (RaidUI's Roster állapot cells)
local SUMMARY_KEY = { TANK = "tank", HEALER = "healer", DPS = "dps" }

function S.Id(eventId, player) return tostring(eventId) .. ":" .. tostring(player) end

---------------------------------------------------------------------------
-- Rules
---------------------------------------------------------------------------
-- why signing up to this event is not possible at time at (default: now); nil while it is
function S.ClosedReason(ev, at)
    if not ev or ev.deleted or type(ev.data) ~= "table" then return L.noEvent end
    if ev.data.status ~= "SignupsOpen" then return L.closed end
    local deadline = tonumber(ev.data.deadline)
    if not deadline or (tonumber(at) or Raid.Now()) > deadline then return L.late end
    return nil
end

-- 0.12.5: why a character of this level may not sign up (an unknown level may not either); nil at LEVEL_MIN and above
function S.LevelReason(level)
    if (tonumber(level) or 0) >= S.LEVEL_MIN then return nil end
    return L.lowLevel
end

-- a guild member's level now, or nil when unknown. RaidRoster.lua (loaded after this file) sets it from the guild
-- roster.
function S.MemberLevel(name) return nil end

-- the level now of the player a signup is for: ours from the game, anyone's from the guild roster, else the one saved
function S.LevelOf(rec)
    local d = rec and type(rec.data) == "table" and rec.data or {}
    local level
    if type(d.player) == "string" and Raid.IsMe(d.player) then level = tonumber(UnitLevel and UnitLevel("player")) end
    if level == nil and type(d.player) == "string" then level = tonumber(S.MemberLevel(d.player)) end
    if level == nil then level = tonumber(d.level) end
    return level
end

-- 0.15.0: may this role sign up to the event: on a battleground event only HEALER and DPS (no tank there)
function S.RoleAllowed(ev, role)
    if role == "TANK" and ev and type(ev.data) == "table" and Raid.IsBG(ev.data) then return false end
    return true
end
-- the roles the event takes, in order (S.ROLES without TANK on a battleground event)
function S.RolesFor(ev)
    local list = {}
    for _, r in ipairs(S.ROLES) do if S.RoleAllowed(ev, r) then list[#list + 1] = r end end
    return list
end

-- does this signup count (Jelentkezők (N), the role summaries, the buffs): its player is LEVEL_MIN now. 0.15.0: a
-- Tank signup to a battleground event (saved before the event became one) does not count either: listed grey.
function S.Eligible(rec)
    if S.LevelReason(S.LevelOf(rec)) ~= nil then return false end
    local d = rec and type(rec.data) == "table" and rec.data or {}
    if d.role == "TANK" and type(d.event) == "string" and not S.RoleAllowed(Raid.Get("event", d.event), d.role) then
        return false
    end
    return true
end

-- nil when the signup is fine, else { field = message }
function S.Validate(d)
    if type(d) ~= "table" then return { _ = "Hiányzó adatok." } end
    local e = {}
    if type(d.event) ~= "string" or d.event == "" or #d.event > 40 then e.event = L.noEvent end
    if type(d.player) ~= "string" or d.player == "" or #d.player > 64 then e.player = "Hiányzó név." end
    if d.class ~= nil and (type(d.class) ~= "string" or #d.class > 20) then e.class = "Hibás class." end
    if d.level ~= nil and (type(d.level) ~= "number" or d.level < 0 or d.level > 200) then e.level = "Hibás szint." end
    if not ROLE_SET[d.role or ""] then e.role = L.pickRole end
    if not STATUS_SET[d.status or ""] then e.status = "Ismeretlen státusz." end
    -- 0.12.6: optional (older clients send none); else one of the specs of the signup's class
    if d.spec ~= nil and (type(d.spec) ~= "string" or not S.SpecOf(d.class, d.spec)) then e.spec = L.badSpec end
    -- 0.15.1: optional (older clients send none); a server time
    if d.leftAt ~= nil and (type(d.leftAt) ~= "number" or d.leftAt <= 0) then e.leftAt = "Hibás időpont." end
    -- 0.16.3: optional (older clients send none); a server time
    if d.joinedAt ~= nil and (type(d.joinedAt) ~= "number" or d.joinedAt <= 0) then e.joinedAt = "Hibás időpont." end
    if d.note ~= nil and (type(d.note) ~= "string" or #d.note > S.NOTE_MAX) then
        e.note = format("A megjegyzés legfeljebb %d bájt lehet.", S.NOTE_MAX)
    end
    if next(e) then return e end
    return nil
end

-- may author (whose rank is rank) write data's signup: the player themself, or (0.12.3) an officer for any guild member
-- (the player in this client's guild roster). The officer rule is the same synced config on every client.
function S.AuthorMayWrite(rank, data, author)
    if type(data) ~= "table" or type(data.player) ~= "string" then return false end
    if data.player == author then return true end
    return rank ~= nil and Raid.CanOfficer(rank) and Raid.RankOf(data.player) ~= nil
end

-- who may write a signup (rec: the incoming record; nil for our own save, which is ours and dated now):
-- a guild member for themself, or an officer for a guild member, under the id of that player and event, to a
-- SignupsOpen event by its deadline. 0.15.0: never as Tank to a battleground event (S.Validate has no event, so
-- that is checked here: a Tank signup from the guild to such an event is not stored).
function S.CanWrite(rank, data, rec)
    -- a tombstone has no data: signups are never deleted (withdrawing is a status)
    if rank == nil or type(data) ~= "table" or (rec and rec.deleted) then return false end
    if type(data.event) ~= "string" or type(data.player) ~= "string" then return false end
    local author = rec and rec.author or Raid.Me()
    if not S.AuthorMayWrite(rank, data, author) then return false end
    if rec and rec.id ~= S.Id(data.event, data.player) then return false end
    local ev = Raid.Get("event", data.event)
    if not S.RoleAllowed(ev, data.role) then return false end
    return S.ClosedReason(ev, rec and rec.ts or Raid.Now()) == nil
end

-- 0.16.2: a signup from the guild for an event this client has no record of at all (not even its tombstone) waits for
-- the event (RaidSync sets it aside) instead of being dropped; it is judged by S.CanWrite once the event is there
function S.WaitsFor(rec)
    local d = rec and rec.data
    if not rec or rec.deleted or type(d) ~= "table" or type(d.event) ~= "string" or d.event == "" then return nil end
    local key = Raid.Key("event", d.event)
    if Raid.Records()[key] == nil then return key end
    return nil
end

Raid.RegisterType("signup", { canWrite = S.CanWrite, validate = S.Validate, waitsFor = S.WaitsFor })

---------------------------------------------------------------------------
-- Reading
---------------------------------------------------------------------------
-- every signup of an event (Withdrawn too): Attending, Tentative, Declined, Withdrawn; by role, then by name
function S.ForEvent(eventId)
    local list = {}
    for _, rec in pairs(Raid.Records()) do
        if rec.type == "signup" and not rec.deleted and type(rec.data) == "table" and rec.data.event == eventId then
            list[#list + 1] = rec
        end
    end
    table.sort(list, function(a, b)
        local x, y = a.data, b.data
        local sa, sb = STATUS_ORDER[x.status] or 9, STATUS_ORDER[y.status] or 9
        if sa ~= sb then return sa < sb end
        local ra, rb = ROLE_ORDER[x.role] or 9, ROLE_ORDER[y.role] or 9
        if ra ~= rb then return ra < rb end
        local na, nb = tostring(x.player):lower(), tostring(y.player):lower()
        if na ~= nb then return na < nb end
        return a.id < b.id
    end)
    return list
end

-- 0.16.4: the names of the players an officer put on the event's roster without a signup ({ name, ... }). RaidRoster.lua
-- (loaded after this file) sets it from the saved roster; none without it.
function S.RosterOnly(eventId) return {} end

-- the players the Jelentkezők tab counts: every signup but the Withdrawn (0.12.5: and those below level 60 now), and
-- (0.16.4) everyone on the saved roster without a signup (S.RosterOnly), each player once
function S.Count(eventId)
    local n = 0
    for _, rec in ipairs(S.ForEvent(eventId)) do
        if rec.data.status ~= "Withdrawn" and S.Eligible(rec) then n = n + 1 end
    end
    return n + #S.RosterOnly(eventId)
end

-- 0.16.3: when a signup's player joined: its joinedAt, else (an older client wrote it) its last save
function S.JoinedTime(rec)
    local d = rec and type(rec.data) == "table" and rec.data or {}
    if type(d.joinedAt) == "number" and d.joinedAt > 0 then return d.joinedAt end
    return tonumber(rec and rec.ts) or 0
end

-- 0.16.3: { player = n }: the counted Jön and Talán signups of an event (S.Eligible: level 60, no Tank on a
-- battleground) numbered 1, 2, 3 by when they joined (S.JoinedTime; the same second by id). Nem jön, Visszavonta and
-- the signups that do not count have no number.
function S.JoinOrder(eventId)
    local list = {}
    for _, rec in ipairs(S.ForEvent(eventId)) do
        local s = rec.data.status
        if (s == "Attending" or s == "Tentative") and S.Eligible(rec) then list[#list + 1] = rec end
    end
    table.sort(list, function(a, b)
        local x, y = S.JoinedTime(a), S.JoinedTime(b)
        if x ~= y then return x < y end
        return a.id < b.id
    end)
    local order = {}
    for i, rec in ipairs(list) do order[rec.data.player] = i end
    return order
end

-- our own signup to an event, or nil
function S.Mine(eventId)
    return Raid.Get("signup", S.Id(eventId, Raid.Me()))
end

-- per role { have, want } (tank, healer, dps: its target is melee + ranged), have = everyone counted, size,
-- tentative = how many of them are Tentative. Attending and Tentative count; Declined and Withdrawn do not, nor
-- (0.12.5) a player below level 60 now. 0.12.11: an event of 2 raids is signed up to once, so its size and role
-- targets (both per raid) count twice: size x raids, targets x raids.
function S.RoleSummary(ev)
    local d = ev and type(ev.data) == "table" and ev.data or {}
    local t = type(d.targets) == "table" and d.targets or {}
    local raids = Raid.RaidCount(d)
    local function N(v) return (tonumber(v) or 0) * raids end
    local sum = { tank = { have = 0, want = N(t.tank) }, healer = { have = 0, want = N(t.healer) },
                  dps = { have = 0, want = N(t.melee) + N(t.ranged) }, have = 0, size = Raid.TotalSize(d),
                  tentative = 0 }
    if not ev then return sum end
    for _, rec in ipairs(S.ForEvent(ev.id)) do
        local s, r = rec.data.status, sum[SUMMARY_KEY[rec.data.role] or ""]
        if r and (s == "Attending" or s == "Tentative") and S.Eligible(rec) then   -- 0.15.0: no Tank on a battleground
            r.have = r.have + 1
            sum.have = sum.have + 1
            if s == "Tentative" then sum.tentative = sum.tentative + 1 end
        end
    end
    return sum
end

---------------------------------------------------------------------------
-- Unread signup changes (0.12.7)
---------------------------------------------------------------------------
-- KodoTimesChar.raidSignupsSeen[eventId][player] = the status this character saw last: when it opened the event's
-- Jelentkezők tab, or wrote the signup itself. A player whose signup is new, or whose status is another now, is
-- unread (as many changes as they made, they are one); a role or note change is not, nor a change back to the status
-- seen. Per character, nothing on the wire, no toast and no chat line: only the count on the row and the tab.

-- note a signup's status as seen; true when that changed anything
local function Note(seen, rec)
    if type(rec) ~= "table" or rec.type ~= "signup" or rec.deleted or type(rec.data) ~= "table" then return false end
    local d = rec.data
    if type(d.event) ~= "string" or type(d.player) ~= "string" then return false end
    local saw = seen[d.event]
    if type(saw) ~= "table" then saw = {}; seen[d.event] = saw end
    if saw[d.player] == d.status then return false end
    saw[d.player] = d.status
    return true
end

-- forget the events this guild no longer has or has deleted (as RaidRoster.lua's KodoTimesChar.raidRoster)
local function Forget(seen)
    local records = Raid.Records()
    for id in pairs(seen) do
        local ev = records[Raid.Key("event", id)]
        if not ev or ev.deleted then seen[id] = nil end
    end
end

-- this character's table; nil without a guild (or while dormant). A character without one (new, or from before
-- 0.12.7) starts from every signup there is: none of them is unread.
local function Seen()
    local char = ns.Char and ns.Char()
    if type(char) ~= "table" or not Raid.Bucket() then return nil end
    local seen = char.raidSignupsSeen
    if type(seen) ~= "table" then
        seen = {}
        for _, rec in pairs(Raid.Records()) do Note(seen, rec) end
        char.raidSignupsSeen = seen
    end
    return seen
end

-- how many players' signups to the event are new or have another status than this character saw last
function S.Unread(eventId)
    local seen = Seen()
    if not seen then return 0 end
    local saw = type(seen[eventId]) == "table" and seen[eventId] or {}
    local n = 0
    for _, rec in ipairs(S.ForEvent(eventId)) do
        if saw[rec.data.player] ~= rec.data.status then n = n + 1 end
    end
    return n
end

-- every signup to the event is seen now (the Jelentkezők tab is open on it). Returns how many were unread.
function S.MarkSeen(eventId)
    local seen = Seen()
    if not seen then return 0 end
    local n, saw = S.Unread(eventId), {}
    for _, rec in ipairs(S.ForEvent(eventId)) do saw[rec.data.player] = rec.data.status end
    seen[eventId] = saw
    Forget(seen)
    return n
end

-- the count an officer is shown for an event: 0 for anyone else, and on a draft or a past event
function S.UnreadShown(ev)
    if type(ev) ~= "table" or ev.deleted or type(ev.data) ~= "table" or ev.data.status == "Draft" then return 0 end
    if not Raid.CanOfficer() then return 0 end
    local UI = ns.RaidUI
    if UI and (UI.IsPast(ev) or (tonumber(ev.data.start) or 0) < Raid.Now() - (UI.UPCOMING_GRACE or 0)) then
        return 0
    end
    return S.Unread(ev.id)
end

-- what this character writes (its signup, or one it adds for someone on the Jelentkezők tab) it knows already; and
-- until this guild's first sync ever has finished (bucket.lastSync), what arrives is what was there before: both are
-- seen at once. RaidUI.lua's own listener has refreshed the window before this one: refresh it again if that changed.
Raid.OnChange(function(rec)
    local seen = type(rec) == "table" and Seen()
    if not seen then return end
    Forget(seen)
    if rec.type ~= "signup" then return end
    local b = Raid.Bucket()
    if (Raid.IsMe(rec.author) or not (b and b.lastSync)) and Note(seen, rec) and ns.RaidUI then ns.RaidUI.Refresh() end
end)

---------------------------------------------------------------------------
-- Writing
---------------------------------------------------------------------------
-- 0.15.1: the leftAt of a signup saved with status over old (the record before, or nil): now when it starts leaving
-- (Withdrawn or Declined from another status or from none), else the old one's. An old signup that left without one
-- (an older client wrote it) left when it was saved.
function S.LeftAt(old, status)
    local od = old and type(old.data) == "table" and old.data or nil
    local was = od ~= nil and S.LEAVING[od.status] == true
    if S.LEAVING[status] and not was then return Raid.Now() end
    if od and type(od.leftAt) == "number" and od.leftAt > 0 then return od.leftAt end
    if was and tonumber(old.ts) and old.ts > 0 then return tonumber(old.ts) end
    return nil
end

-- 0.16.3: the joinedAt of a signup saved with status over old (the record before, or nil): now when it joins
-- (Attending or Tentative over none or over Withdrawn / Declined), else the old one's. An old signup that had joined
-- without one (an older client wrote it) joined when it was saved. A first Declined has none until the player joins.
function S.JoinedAt(old, status)
    local od = old and type(old.data) == "table" and old.data or nil
    local was = od ~= nil and S.LEAVING[od.status] == true
    if not S.LEAVING[status] and (od == nil or was) then return Raid.Now() end
    if od and type(od.joinedAt) == "number" and od.joinedAt > 0 then return od.joinedAt end
    if od and not was and tonumber(old.ts) and old.ts > 0 then return tonumber(old.ts) end
    return nil
end

-- sign up to an event, or change the signup: status, role (nil: the one we had) and note (nil: the one we had).
-- Name, class and level come from the player. Returns the record, or nil and { field = message }.
-- 0.12.5: nothing (not even Withdrawn) below level 60.
-- 0.12.6: spec (an id of S.SPECS for our class, or nil for none) is saved as given: it is picked on every signup, the
-- old signup's spec is kept only when it is passed again (the bar starts from it)
function S.Submit(eventId, status, role, note, spec)
    local why = S.ClosedReason(Raid.Get("event", eventId)) or S.LevelReason(UnitLevel and UnitLevel("player"))
    if why then return nil, { _ = why } end
    local me = Raid.Me()
    local id = S.Id(eventId, me)
    local old = Raid.Get("signup", id)
    if status == "Withdrawn" and (not old or old.data.status == "Withdrawn") then return nil, { _ = L.nothing } end
    local _, class = UnitClass("player")
    local level = tonumber(UnitLevel and UnitLevel("player"))
    local data = {
        event = eventId, player = me, class = type(class) == "string" and class or nil, level = level,
        role = role or (old and old.data.role) or nil,
        note = note ~= nil and Raid.Trim(note) or (old and old.data.note) or "",
        status = status, spec = spec, leftAt = S.LeftAt(old, status), joinedAt = S.JoinedAt(old, status),
    }
    if not S.RoleAllowed(Raid.Get("event", eventId), data.role) then return nil, { role = L.noTank } end
    return Raid.Save("signup", id, data, old and old.v)
end

-- 0.12.3: an officer signs up a guild member (typed name; first part of a two-part name is enough) or changes their
-- signup: status, role (nil: the one they had, else DPS) and note (nil: the one they had). Class and level come from
-- the member's signup or the guild roster. Returns the record, or nil and { field = message }.
-- 0.12.6: spec (an id of S.SPECS for the member's class, or nil) is saved as given, as in S.Submit.
function S.SubmitFor(eventId, name, status, role, note, spec)
    if not Raid.CanOfficer() then return nil, { _ = L.noRight } end
    local why = S.ClosedReason(Raid.Get("event", eventId))
    if why then return nil, { _ = why } end
    local text = Raid.Trim(name or "")
    if text == "" then return nil, { player = L.typeName } end
    local RR = ns.RaidRoster
    local player = RR and RR.ResolveMember(text)
    if not player then return nil, { player = format(L.notMember, (text:gsub("|", "||"))) } end
    if Raid.IsMe(player) then
        return S.Submit(eventId, status, role or (S.Mine(eventId) == nil and "DPS" or nil), note, spec)
    end
    local id = S.Id(eventId, player)
    local old = Raid.Get("signup", id)
    if status == "Withdrawn" and (not old or old.data.status == "Withdrawn") then return nil, { _ = L.nothing } end
    local class, level = nil, nil
    if RR and RR.ClassOf then class, level = RR.ClassOf(eventId, player) end
    local data = {
        event = eventId, player = player, class = type(class) == "string" and class or nil, level = tonumber(level),
        role = role or (old and old.data.role) or "DPS",
        note = note ~= nil and Raid.Trim(note) or (old and old.data.note) or "",
        status = status, spec = spec, leftAt = S.LeftAt(old, status), joinedAt = S.JoinedAt(old, status),
    }
    if not S.RoleAllowed(Raid.Get("event", eventId), data.role) then return nil, { role = L.noTank } end
    return Raid.Save("signup", id, data, old and old.v)
end

---------------------------------------------------------------------------
-- The signup bar at the bottom of Áttekintés
---------------------------------------------------------------------------
local UI = ns.RaidUI
if not UI then return end
local W = UI.Widgets
local ICONS = UI.ICONS
local GREEN = { 0.18, 0.46, 0.28 }
S.GREEN = GREEN

-- greyed out and not clickable (an edit box also stops taking the mouse, in case its client cannot disable it)
local function SetUsable(w, on)
    if on and w.Enable then w:Enable() elseif not on and w.Disable then w:Disable() end
    if w.GetObjectType and w:GetObjectType() == "EditBox" and w.EnableMouse then w:EnableMouse(on) end
    w:SetAlpha(on and 1 or 0.45)
end

-- 0.12.1, as in the design: a big green Jelentkezem, the role picker (its icon, a down arrow) and Visszavonom in the
-- first line; Talán, Nem jövök and the note smaller and quieter in the second
local function BuildBar(bar)
    bar.state = ns.Font(bar, "bold", 12, C.sub)
    bar.state:SetPoint("TOPLEFT", 14, -10)
    bar.state:SetPoint("RIGHT", -14, 0)

    local role = W.Button(bar, "", 176, 30, "KodoTimesRaidSignupRole", nil, ICONS.dps)
    role.arrow = W.Icon(role.face, 14, ICONS.arrowDown)
    role.arrow:SetPoint("RIGHT", -8, 0)
    role.arrow:SetVertexColor(C.bronze[1], C.bronze[2], C.bronze[3], 1)
    role.label:ClearAllPoints()
    role.label:SetPoint("CENTER", 4, 0)   -- the icon stays left of it, the arrow right
    bar.roleButton = role
    local menu = CreateFrame("Frame", "KodoTimesRaidSignupRoleMenu", bar)
    menu:SetSize(176, 3 * 28 + 8)
    menu:SetPoint("BOTTOMLEFT", role, "TOPLEFT", 0, 2)
    menu:SetFrameLevel((bar:GetFrameLevel() or 1) + 30)
    menu:EnableMouse(true)
    menu.glass = W.Glass(menu, { radius = 8, alpha = 0.96, shadow = false })
    menu.buttons = {}
    for i, r in ipairs(S.ROLES) do
        local b = W.Button(menu, L.roles[r], 168, 26, "KodoTimesRaidSignupRole_" .. r, nil, ICONS[SUMMARY_KEY[r]])
        b:SetPoint("TOP", 0, -4 - (i - 1) * 28)
        b:SetScript("OnClick", function()
            menu:Hide()
            bar:SelectRole(r)
        end)
        menu.buttons[r] = b
    end
    -- 0.15.0: the roles the event takes (no Tank on a battleground event), the menu as tall as they need
    function menu:Place(ev)
        local roles = S.RolesFor(ev)
        for _, b in pairs(self.buttons) do b:Hide() end
        for i, r in ipairs(roles) do
            local b = self.buttons[r]
            b:ClearAllPoints()
            b:SetPoint("TOP", 0, -4 - (i - 1) * 28)
            b:Show()
        end
        self:SetHeight(#roles * 28 + 8)
    end
    menu:Hide()
    bar.roleMenu = menu

    -- 0.12.6: the spec picker (in the second line, after Nem jövök), the same kind of button and list as the role's,
    -- listing the specs of our class; "Spec: –" until one is picked
    local _, myClass = UnitClass("player")
    bar.specs = S.SpecsOf(myClass)
    local spec = W.Button(bar, L.noSpec, 150, 24, "KodoTimesRaidSignupSpec", nil, ICONS.dps)
    ns.SetFontKind(spec.label, "body", 12)
    spec.arrow = W.Icon(spec.face, 12, ICONS.arrowDown)
    spec.arrow:SetPoint("RIGHT", -7, 0)
    spec.arrow:SetVertexColor(C.bronze[1], C.bronze[2], C.bronze[3], 1)
    spec.label:ClearAllPoints()
    spec.label:SetPoint("CENTER", 4, 0)
    bar.specButton = spec
    local specMenu = CreateFrame("Frame", "KodoTimesRaidSignupSpecMenu", bar)
    specMenu:SetSize(176, #bar.specs * 28 + 8)
    specMenu:SetPoint("BOTTOMLEFT", spec, "TOPLEFT", 0, 2)
    specMenu:SetFrameLevel((bar:GetFrameLevel() or 1) + 30)
    specMenu:EnableMouse(true)
    specMenu.glass = W.Glass(specMenu, { radius = 8, alpha = 0.96, shadow = false })
    for i, sp in ipairs(bar.specs) do
        local b = W.Button(specMenu, sp.label, 168, 26, "KodoTimesRaidSignupSpec_" .. sp.id, nil, sp.icon)
        b:SetPoint("TOP", 0, -4 - (i - 1) * 28)
        b:SetScript("OnClick", function()
            specMenu:Hide()
            bar:SelectSpec(sp.id)
        end)
    end
    specMenu:Hide()
    bar.specMenu = specMenu
    role:SetScript("OnClick", function()
        specMenu:Hide()
        menu:SetShown(not menu:IsShown())
    end)
    spec:SetScript("OnClick", function()
        menu:Hide()
        specMenu:SetShown(not specMenu:IsShown())
    end)

    local function Send(status)
        bar.roleMenu:Hide()
        bar.specMenu:Hide()
        local rec, errs = S.Submit(bar.eventId, status, bar.role, bar.note:GetText() or "", bar.spec)
        if not rec then
            local msg
            for _, m in pairs(errs or {}) do msg = m end
            bar.error = msg
            bar.state:SetText(msg or "")
            bar.state:SetTextColor(unpack(C.kill))
            return
        end
        bar.error = nil
        UI.Refresh()
    end
    bar.buttons = {}
    local function SignupButton(id, label, w, h, status, tint, icon)
        local b = W.Button(bar, label, w, h, "KodoTimesRaidSignup_" .. id, tint, icon)
        b:SetScript("OnClick", function() Send(status) end)
        bar.buttons[status] = b
        return b
    end
    local attend = SignupButton("attend", L.attend, 150, 36, "Attending", GREEN, ICONS.check)
    attend:SetPoint("TOPLEFT", 12, -30)
    ns.SetFontKind(attend.label, "bold", 15)
    role:SetPoint("LEFT", attend, "RIGHT", 12, 0)
    local withdraw = SignupButton("withdraw", L.withdraw, 136, 30, "Withdrawn", C.hordeDeep, ICONS.cross)
    withdraw:SetPoint("TOPRIGHT", -12, -33)
    -- the quiet ones: smaller, body font, softer text
    local tentative = SignupButton("tentative", L.tentative, 70, 24, "Tentative")
    tentative:SetPoint("TOPLEFT", 12, -72)
    local decline = SignupButton("decline", L.decline, 96, 24, "Declined")
    decline:SetPoint("LEFT", tentative, "RIGHT", 8, 0)
    for _, b in ipairs({ tentative, decline }) do
        ns.SetFontKind(b.label, "body", 12)
        b.label:SetTextColor(unpack(C.sub))
    end

    spec:SetPoint("LEFT", decline, "RIGHT", 12, 0)

    local noteLabel = ns.Font(bar, "body", 12, C.goldSoft)
    noteLabel:SetPoint("LEFT", spec, "RIGHT", 14, 0)
    noteLabel:SetText(L.note)
    local note = W.Edit(bar, "KodoTimesRaidSignupNote", 200, 24)
    note:SetPoint("LEFT", noteLabel, "RIGHT", 8, 0)
    note:SetPoint("RIGHT", bar, "RIGHT", -12, 0)
    note:SetMaxBytes(S.NOTE_MAX)
    bar.note = note

    -- the label says the role ("Szerep: DPS"), the icon shows it
    function bar:SelectRole(r)
        self.role = ROLE_SET[r or ""] and r or nil
        self.roleButton:SetLabel(format(L.role, self.role and L.roles[self.role] or "–"))
        W.SetIcon(self.roleButton.icon, ICONS[SUMMARY_KEY[self.role or ""] or "dps"])
        self.roleButton.icon:SetShown(self.role ~= nil)
    end
    -- 0.12.6: the label is the spec's name ("Spec: –" for none), the icon its talent tab's
    function bar:SelectSpec(id)
        local sp = S.SpecOf(myClass, id)
        self.spec = sp and sp.id or nil
        self.specButton:SetLabel(sp and sp.label or L.noSpec)
        if sp then W.SetIcon(self.specButton.icon, sp.icon) end
        self.specButton.icon:SetShown(sp ~= nil)
    end
end

local function ShowBar(bar, ev)
    local mine = S.Mine(ev.id)
    -- the form starts from our signup; refreshes in between (records from the guild) keep what is being typed
    local stamp = ev.id .. "@" .. (mine and mine.v or 0)
    if bar.stamp ~= stamp then
        bar.stamp, bar.eventId, bar.error = stamp, ev.id, nil
        bar:SelectRole(mine and mine.data.role or bar.role or "DPS")
        -- 0.12.6: the spec of our signup to this event, else none (picked again on every signup)
        bar:SelectSpec(mine and mine.data.spec or nil)
        bar.note:SetText(mine and mine.data.note or "")
        bar.roleMenu:Hide()
        bar.specMenu:Hide()
    end
    -- 0.15.0: Tank is not offered on a battleground event (picked on another event, or a signup from before)
    bar.roleMenu:Place(ev)
    if not S.RoleAllowed(ev, bar.role) then bar:SelectRole("DPS") end
    -- the event's reason first (closed, past the deadline), then ours (0.12.5: below level 60)
    local why = S.ClosedReason(ev) or S.LevelReason(UnitLevel and UnitLevel("player"))
    local open = why == nil
    SetUsable(bar.roleButton, open)
    SetUsable(bar.specButton, open and #bar.specs > 0)
    SetUsable(bar.note, open)
    if not open then bar.note:ClearFocus(); bar.roleMenu:Hide(); bar.specMenu:Hide() end
    for status, b in pairs(bar.buttons) do
        local usable = open
        if status == "Withdrawn" then usable = open and mine ~= nil and mine.data.status ~= "Withdrawn" end
        SetUsable(b, usable)
    end
    if why then
        bar.state:SetText(why)
        bar.state:SetTextColor(unpack(C.kill))
    elseif bar.error then
        bar.state:SetText(bar.error)
        bar.state:SetTextColor(unpack(C.kill))
    elseif mine then
        bar.state:SetText(format(L.mine, L.status[mine.data.status] or "?", L.roles[mine.data.role] or "?"))
        bar.state:SetTextColor(unpack(C.green))
    else
        bar.state:SetText(L.notYet)
        bar.state:SetTextColor(unpack(C.sub))
    end
end

UI.SetOverviewBar({ height = 104, build = BuildBar, show = ShowBar })

---------------------------------------------------------------------------
-- Jelentkezők tab
---------------------------------------------------------------------------
-- The list: the active signups (Jön / Talán / Nem jön), then, if anyone withdrew, a "Lejelentkezett" header row and
-- the withdrawn signups below it, greyed out in every cell (0.12.4)
local ROWS, ROW_H = 12, 24
local OFFICER_ROWS = 9   -- with the officer's add panel above the list (when the list's height is not known yet)
local LIST_TOP, LIST_BOTTOM = 32, 24   -- the header line above the rows, the "more" line under them
local ADD_STATUSES = { "Attending", "Tentative", "Declined" }
local STATUS_COLOR = { Attending = C.green, Tentative = C.loot, Declined = C.kill, Withdrawn = C.muted }
-- 0.12.8: the columns: key, x, width (the last one to the right edge), the header's icon. A cell's text starts after
-- its icons: the class and spec icons before the name, the role's icon, a check mark before "Jön". 0.16.3: "#" first,
-- the signup order (S.JoinOrder); its header toggles the list between that order and the default one
local COLS = { { "num", 12, 30, ICONS.calendar }, { "name", 46, 200, ICONS.people }, { "level", 250, 46, ICONS.level },
               { "role", 300, 104, ICONS.rosterTab }, { "status", 408, 92, ICONS.check }, { "note", 504, nil, ICONS.note } }
local COL = {}
for _, col in ipairs(COLS) do COL[col[1]] = col end
local SPEC_ICON = 16   -- 0.12.6: the spec's icon before the name; 0.12.8: the class icon before it
local CELL_ICON = 14   -- 0.12.8: the role's icon, the check mark before "Jön"
local SHIFT = { name = 2 * (SPEC_ICON + 4), role = CELL_ICON + 4, status = CELL_ICON + 4 }
local ADD_SPECS = 3    -- 0.12.6: the add panel's spec icons (every class has 3 specs)
local SUMMARY_ICON = { tank = ICONS.tank, healer = ICONS.healer, dps = ICONS.dps, total = ICONS.people }

-- a thin vertical line (the role summary's separators)
local function VLine(parent, h)
    local t = ns.Tex(parent, "ARTWORK", C.bronze, 0.35)
    t:SetSize(1, h)
    return t
end

local function BuildTab(panel)
    -- 0.12.8, as in the design: each role (and Összesen) after its icon, the four spread evenly over the panel's width
    -- with a thin line between them (Place, on every show and resize)
    local top = W.Panel(panel, L.summary)
    top:SetPoint("TOPLEFT"); top:SetPoint("TOPRIGHT"); top:SetHeight(72)
    top.cells, top.icons, top.seps = {}, {}, {}
    local keys = { { "tank", L.roles.TANK }, { "healer", L.roles.HEALER }, { "dps", L.roles.DPS }, { "total", L.total } }
    top.keys = keys
    for i, k in ipairs(keys) do
        local icon = W.Icon(top, 18, SUMMARY_ICON[k[1]])
        local cell = ns.Font(top, "bold", 14, C.text)
        cell:SetPoint("LEFT", icon, "RIGHT", 8, 0)
        cell.label = k[2]
        top.cells[k[1]], top.icons[k[1]] = cell, icon
        if i > 1 then top.seps[i] = VLine(top, 22) end
    end
    -- 0.15.0: self.noTank (a battleground event): the Tank cell is hidden, the other three spread over the width
    function top:Place()
        local w = tonumber(self:GetWidth()) or 0
        local shown = {}
        for i, k in ipairs(keys) do
            local on = not (self.noTank and k[1] == "tank")
            self.icons[k[1]]:SetShown(on)
            self.cells[k[1]]:SetShown(on)
            if self.seps[i] then self.seps[i]:Hide() end
            if on then shown[#shown + 1] = i end
        end
        local cw = w > 0 and (w - 28) / #shown or 130
        for n, i in ipairs(shown) do
            local k = keys[i]
            local x = 14 + (n - 1) * cw
            self.icons[k[1]]:ClearAllPoints()
            self.icons[k[1]]:SetPoint("LEFT", self, "TOPLEFT", x, -48)
            if n > 1 and self.seps[i] then
                self.seps[i]:ClearAllPoints()
                self.seps[i]:SetPoint("CENTER", self, "TOPLEFT", x - 14, -48)
                self.seps[i]:Show()
            end
        end
    end
    top:SetScript("OnSizeChanged", function(self) self:Place() end)
    top:Place()
    top.maybe = ns.Font(top, "body", 12, C.muted, "RIGHT")
    top.maybe:SetPoint("TOPRIGHT", -14, -12)
    panel.summary = top

    -- 0.12.3, officers only: a guild member's name, a role and a status, Hozzáadás (a signup in their name, or a
    -- change of theirs). Shown by ShowTab. 0.12.8: titled Jelentkezés as in the design, the name, the roles (and the
    -- specs) in the first line, the statuses, Hozzáadás and its message in the second, wider and evenly spaced
    local add = W.Panel(panel, L.addTitle)
    add:SetPoint("TOPLEFT", top, "BOTTOMLEFT", 0, -10)
    add:SetPoint("TOPRIGHT", top, "BOTTOMRIGHT", 0, -10)
    add:SetHeight(108)
    local nameLabel = ns.Font(add, "label", 12, C.goldSoft)
    nameLabel:SetPoint("TOPLEFT", 14, -44)
    nameLabel:SetText(L.addName)
    local edit = W.Edit(add, "KodoTimesRaidSignupAddName", 150, 26)
    edit:SetPoint("TOPLEFT", 44, -38)
    edit:SetMaxLetters(48)
    add.name = edit
    add.roles, add.statuses = {}, {}
    local prev = edit
    for _, r in ipairs(S.ROLES) do
        local b = W.Button(add, L.roles[r], 96, 26, "KodoTimesRaidSignupAddRole_" .. r, nil, ICONS[SUMMARY_KEY[r]])
        b:SetPoint("LEFT", prev, "RIGHT", prev == edit and 12 or 8, 0)
        b:SetScript("OnClick", function() add:Pick(r, add.status) end)
        add.roles[r], prev = b, b
    end
    -- 0.12.6: the specs of the typed member's class as icons (the name on hover), after the roles; none until the
    -- name is a guild member's
    add.specs = {}
    for i = 1, ADD_SPECS do
        local b = W.Button(add, "", 26, 26, "KodoTimesRaidSignupAddSpec" .. i)
        b.icon = W.Icon(b.face, 18, nil)
        b.icon:SetPoint("CENTER")
        b:SetPoint("LEFT", prev, "RIGHT", i == 1 and 8 or 4, 0)
        b:SetScript("OnClick", function(self) add:PickSpec(add.spec ~= self.specId and self.specId or nil) end)
        b:Hide()
        add.specs[i], prev = b, b
    end
    prev = nil
    for _, st in ipairs(ADD_STATUSES) do
        local b = W.Button(add, L.status[st], 96, 26, "KodoTimesRaidSignupAddStatus_" .. st)
        if prev then b:SetPoint("LEFT", prev, "RIGHT", 10, 0) else b:SetPoint("TOPLEFT", 12, -72) end
        b:SetScript("OnClick", function() add:Pick(add.role, st) end)
        add.statuses[st], prev = b, b
    end
    local send = W.Button(add, L.add, 124, 26, "KodoTimesRaidSignupAdd", GREEN, ICONS.check)
    send:SetPoint("LEFT", prev, "RIGHT", 14, 0)
    add.send = send
    add.msg = ns.Font(add, "body", 12, C.sub)
    add.msg:SetPoint("LEFT", send, "RIGHT", 12, 0)
    add.msg:SetPoint("RIGHT", -12, 0)
    add.msg:SetWordWrap(true)

    -- the picked role and status are the active buttons
    -- 0.15.0: the event's roles only (no Tank on a battleground event), the first one right of the name
    function add:PlaceRoles(ev)
        local prev = edit
        for _, r in ipairs(S.ROLES) do
            local b = self.roles[r]
            local allowed = S.RoleAllowed(ev, r)
            b:SetShown(allowed)
            if allowed then
                b:ClearAllPoints()
                b:SetPoint("LEFT", prev, "RIGHT", prev == edit and 12 or 8, 0)
                prev = b
            end
        end
        self.specs[1]:ClearAllPoints()
        self.specs[1]:SetPoint("LEFT", prev, "RIGHT", 8, 0)
        if not S.RoleAllowed(ev, self.role) then self:Pick("DPS", self.status) end
    end
    function add:Pick(r, st)
        self.role, self.status = r, st
        for k, b in pairs(self.roles) do b:SetActive(k == r) end
        for k, b in pairs(self.statuses) do b:SetActive(k == st) end
    end
    -- 0.12.6: the picked spec is the active icon (picking it again picks none)
    function add:PickSpec(id)
        self.spec = S.SpecOf(self.class, id) and id or nil
        for _, b in ipairs(self.specs) do b:SetActive(b.specId ~= nil and b.specId == self.spec) end
    end
    -- the typed name's class (its signup's, else the guild roster's) gives the spec icons; a new class starts from the
    -- member's signup's spec, the same class keeps the picked one
    function add:Resolve()
        local RR = ns.RaidRoster
        local text = self.name:GetText() or ""
        local player = RR and RR.ResolveMember and Raid.Trim(text) ~= "" and RR.ResolveMember(text) or nil
        local class = player and RR.ClassOf and (RR.ClassOf(self.eventId, player)) or nil
        if class == self.class and player == self.player then return end
        self.class, self.player = class, player
        for i, b in ipairs(self.specs) do
            local sp = S.SpecsOf(class)[i]
            b.specId, b.tip = sp and sp.id or nil, sp and { sp.label } or nil
            if sp then W.SetIcon(b.icon, sp.icon) end
            b:SetShown(sp ~= nil)
        end
        local old = player and self.eventId and Raid.Get("signup", S.Id(self.eventId, player))
        self:PickSpec(old and type(old.data) == "table" and old.data.spec or nil)
    end
    function add:Message(text, color)
        self.msg:SetText(text or "")
        self.msg:SetTextColor(unpack(color or C.sub))
    end
    function add:Submit()
        self.name:ClearFocus()
        self:Resolve()
        local rec, errs = S.SubmitFor(self.eventId, self.name:GetText() or "", self.status, self.role, nil, self.spec)
        if not rec then
            local msg
            for _, m in pairs(errs or {}) do msg = m end
            self.error, self.done = msg, nil
            return UI.Refresh()
        end
        self.error = nil
        self.name:SetText("")
        local d = rec.data
        self.done = format(L.added, W.Plain(d.player), L.status[d.status] or "?", L.roles[d.role] or "?")
        UI.Refresh()
    end
    send:SetScript("OnClick", function() add:Submit() end)
    edit:SetScript("OnEnterPressed", function() add:Submit() end)
    edit:SetScript("OnTextChanged", function() add:Resolve() end)
    -- 0.12.9: the guild members matching the typed name, under the field; a pick fills it and gives its spec icons
    -- (Enter picks a highlighted suggestion, else submits as before)
    W.Suggest(edit, function(text, n)
        local RR = ns.RaidRoster
        return RR and RR.SuggestMembers and RR.SuggestMembers(text, n) or {}
    end, function() add:Resolve() end, { name = "KodoTimesRaidSignupAddNameSuggest" })
    add:Pick("DPS", "Attending")
    add:Hide()
    panel.add = add

    local list = W.Panel(panel)
    list:SetPoint("TOPLEFT", top, "BOTTOMLEFT", 0, -10)
    list:SetPoint("BOTTOMRIGHT")
    list.visible = ROWS
    -- 0.16.3: the "#" header is a button: a click shows the active signups in signup order (S.JoinOrder), another
    -- the default order (status, role, name) again. Per list, not saved, not synced.
    local sort = CreateFrame("Button", "KodoTimesRaidSignupSortJoin", list)
    sort:SetPoint("TOPLEFT", COL.num[2] - 4, -6)
    sort:SetSize(COL.num[3] + 4, 24)
    sort:SetScript("OnClick", function()
        list.byJoin = not list.byJoin
        list.offset = 0
        UI.Refresh()
    end)
    sort:SetScript("OnEnter", function(self) W.Tip(self, { L.byJoin, list.byJoin and L.byJoinOn or L.byJoinOff }) end)
    sort:SetScript("OnLeave", W.HideTip)
    list.sort = sort
    -- 0.12.8: an icon before each column's name, a line under them
    list.head, list.headIcons = {}, {}
    for _, col in ipairs(COLS) do
        local holder = col[1] == "num" and sort or list
        local icon = W.Icon(holder, CELL_ICON, col[4])
        icon:SetPoint("TOPLEFT", list, "TOPLEFT", col[2], -11)
        local h = ns.Font(holder, "label", 12, C.goldSoft)
        h:SetPoint("LEFT", icon, "RIGHT", 5, 0)
        h:SetText(L.cols[col[1]])
        list.head[col[1]], list.headIcons[col[1]] = h, icon
    end
    list.rule = ns.Rule(list, C.bronze, 0.5)
    list.rule:SetPoint("TOPLEFT", 10, -LIST_TOP + 2)
    list.rule:SetPoint("TOPRIGHT", -10, -LIST_TOP + 2)
    list.rows = {}
    for i = 1, ROWS do
        local row = CreateFrame("Frame", nil, list)
        row:SetHeight(ROW_H)
        row:SetPoint("TOPLEFT", 6, -LIST_TOP - (i - 1) * ROW_H)
        row:SetPoint("TOPRIGHT", -6, -LIST_TOP - (i - 1) * ROW_H)
        -- 0.12.8: every other row striped
        row.stripe = ns.Tex(row, "BACKGROUND", C.bronze, 0.07)
        row.stripe:SetAllPoints()
        row.stripe:SetShown(i % 2 == 0)
        -- 0.12.8: the class icon, then (0.12.6) the spec's icon, the name after them
        row.class = W.Icon(row, SPEC_ICON, nil)
        row.class:SetPoint("LEFT", COL.name[2] - 6, 0)
        row.class:Hide()
        row.spec = W.Icon(row, SPEC_ICON, nil)
        row.spec:SetPoint("LEFT", COL.name[2] - 6 + SPEC_ICON + 4, 0)
        row.spec:Hide()
        -- 0.12.8: the role's icon, a check mark before "Jön"
        row.roleIcon = W.Icon(row, CELL_ICON, nil)
        row.roleIcon:SetPoint("LEFT", COL.role[2] - 6, 0)
        row.roleIcon:Hide()
        row.statusIcon = W.Icon(row, CELL_ICON, ICONS.check)
        row.statusIcon:SetPoint("LEFT", COL.status[2] - 6, 0)
        row.statusIcon:Hide()
        for _, col in ipairs(COLS) do
            local fs = ns.Font(row, col[1] == "name" and "bold" or "body", 13, C.text)
            local shift = SHIFT[col[1]] or 0
            fs:SetPoint("LEFT", col[2] - 6 + shift, 0)
            if col[3] then fs:SetWidth(col[3] - 6 - shift) else fs:SetPoint("RIGHT", -6, 0) end
            row[col[1]] = fs
        end
        -- 0.16.3: over the "#" cell: when the player joined (UI.FormatWhen) on hover; row.numHit.n = nil without a number
        local hit = CreateFrame("Frame", nil, row)
        hit:SetPoint("LEFT", COL.num[2] - 6, 0)
        hit:SetSize(COL.num[3] - 2, ROW_H)
        hit:EnableMouse(true)
        hit:SetScript("OnEnter", function(self)
            if not self.n then return end
            local lines = { format(L.joinedNth, self.n), UI.FormatWhen(self.when) }
            if self.old then lines[3] = L.joinedOld end
            W.Tip(self, lines)
        end)
        hit:SetScript("OnLeave", W.HideTip)
        hit:Hide()
        row.numHit = hit
        row:Hide()
        list.rows[i] = row
    end
    list.empty = ns.Font(list, "body", 13, C.muted)
    list.empty:SetPoint("TOPLEFT", 14, -LIST_TOP - 6)
    list.empty:SetText(L.empty)
    list.more = ns.Font(list, "body", 11, C.muted, "RIGHT")
    list.more:SetPoint("BOTTOMRIGHT", -12, 8)
    list.offset = 0
    list:EnableMouseWheel(true)
    list:SetScript("OnMouseWheel", function(self, delta)
        self.offset = self.offset - (delta > 0 and 3 or -3)
        self:Draw()
    end)
    -- 0.12.8: as many rows as fit between the header and the "more" line (up to ROWS); fallback while the list has no
    -- height yet (not laid out)
    function list:Fit(fallback)
        local h = tonumber(self:GetHeight()) or 0
        if h <= 0 then return fallback end
        return math.max(1, math.min(ROWS, math.floor((h - LIST_TOP - LIST_BOTTOM) / ROW_H)))
    end
    list:SetScript("OnSizeChanged", function(self)
        local n = self:Fit(self.visible)
        if n ~= self.visible then self.visible = n; self:Draw() end
    end)
    function list:Draw()
        local items, n = self.items or {}, self.visible
        self.offset = math.max(0, math.min(self.offset, #items - n))
        for i, row in ipairs(self.rows) do
            local rec = i <= n and items[self.offset + i]
            -- a row frame is reused for any item: its font and every colour are set again each time
            if rec and rec.header then
                ns.SetFontKind(row.name, "label", 12)
                row.name:SetText(L.withdrawn)
                row.name:SetTextColor(unpack(C.goldSoft))
                for _, k in ipairs({ "num", "level", "role", "status", "note" }) do row[k]:SetText("") end
                row.numHit.n = nil
                row.numHit:Hide()
                row.spec:Hide()
                row.class:Hide()
                row.roleIcon:Hide()
                row.statusIcon:Hide()
                row:Show()
            elseif rec then
                local d = rec.data
                -- 0.12.5: the level now; a player below 60 is listed all grey (and not counted), like a withdrawn
                -- signup (0.12.4)
                local level = S.LevelOf(rec)
                ns.SetFontKind(row.name, "bold", 13)
                -- 0.16.3: the signup order (counted Jön / Talán only), the join time on hover
                local n = (self.order or {})[d.player]
                row.num:SetText(n and tostring(n) or "")
                row.numHit.n, row.numHit.when = n, n and S.JoinedTime(rec) or nil
                row.numHit.old = n ~= nil and type(d.joinedAt) ~= "number"
                row.numHit:SetShown(n ~= nil)
                row.name:SetText(W.Plain(d.player))
                row.level:SetText(level and tostring(level) or "")
                row.role:SetText(L.roles[d.role] or "?")
                row.status:SetText(L.status[d.status] or "?")
                row.note:SetText(W.Plain(d.note or ""))
                -- 0.12.6: the spec's icon before the name (none without a spec), greyed with the row
                local grey = d.status == "Withdrawn" or not S.Eligible(rec)
                local icon = S.SpecIcon(d.class, d.spec)
                if icon then
                    W.SetIcon(row.spec, icon)
                    if row.spec.SetDesaturated then row.spec:SetDesaturated(grey) end
                    row.spec:SetAlpha(grey and 0.45 or 1)
                end
                row.spec:SetShown(icon ~= nil)
                -- 0.12.8: the class icon before it, the role's icon, a check mark before "Jön"; greyed with the row
                row.class:SetShown(W.SetClassIcon(row.class, d.class))
                local roleIcon = ICONS[SUMMARY_KEY[d.role or ""] or ""]
                if roleIcon then W.SetIcon(row.roleIcon, roleIcon) end
                row.roleIcon:SetShown(roleIcon ~= nil)
                row.statusIcon:SetShown(d.status == "Attending")
                for _, t in ipairs({ row.class, row.roleIcon, row.statusIcon }) do
                    if t.SetDesaturated then t:SetDesaturated(grey) end
                    t:SetAlpha(grey and 0.45 or 1)
                end
                local check = grey and C.muted or C.green
                row.statusIcon:SetVertexColor(check[1], check[2], check[3], 1)
                if grey then
                    for _, k in ipairs({ "num", "name", "level", "role", "status", "note" }) do
                        row[k]:SetTextColor(unpack(C.muted))
                    end
                else
                    row.name:SetTextColor(ns.ClassColor(d.class))
                    for _, k in ipairs({ "num", "level", "role", "note" }) do row[k]:SetTextColor(unpack(C.text)) end
                    row.status:SetTextColor(unpack(STATUS_COLOR[d.status] or C.sub))
                end
                row:Show()
            else
                row.numHit.n = nil
                row:Hide()
            end
        end
        self.empty:SetShown(#items == 0)
        self.more:SetText(#items > n and format(L.more, self.offset + 1, self.offset + n, #items) or "")
    end
    panel.list = list
end

local function ShowTab(panel, ev)
    -- 0.12.7: the open tab shows every signup: seen. The row and this tab's title were drawn before: draw again.
    local shown = S.UnreadShown(ev)
    S.MarkSeen(ev.id)
    if shown > 0 then return UI.Refresh() end
    local sum = S.RoleSummary(ev)
    local cells = panel.summary.cells
    for _, k in ipairs({ "tank", "healer", "dps" }) do
        local r = sum[k]
        cells[k]:SetText(format("%s  %d / %d", cells[k].label, r.have, r.want))
        cells[k]:SetTextColor(unpack(r.want > 0 and r.have >= r.want and C.green or C.text))
    end
    cells.total:SetText(format("%s  %d / %d", cells.total.label, sum.have, sum.size))
    panel.summary.noTank = not S.RoleAllowed(ev, "TANK")
    panel.summary:Place()
    panel.summary.maybe:SetText(sum.tentative > 0 and format(L.maybe, sum.tentative) or "")
    local list, add = panel.list, panel.add
    if list.eventId ~= ev.id then
        list.eventId, list.offset = ev.id, 0
        add.eventId, add.error, add.done = ev.id, nil, nil
        add.name:SetText("")
    end
    -- the add panel: officers only, usable while the event takes signups
    local officer = Raid.CanOfficer()
    add:SetShown(officer)
    add:PlaceRoles(ev)
    if not officer or S.ClosedReason(ev) then add.name.suggest:Close() end   -- 0.12.9: no suggestions then
    list:ClearAllPoints()
    list:SetPoint("TOPLEFT", officer and add or panel.summary, "BOTTOMLEFT", 0, -10)
    list:SetPoint("BOTTOMRIGHT")
    list.visible = list:Fit(officer and OFFICER_ROWS or ROWS)
    if officer then
        local why = S.ClosedReason(ev)
        local open = why == nil
        SetUsable(add.name, open)
        SetUsable(add.send, open)
        for _, b in pairs(add.roles) do SetUsable(b, open) end
        for _, b in pairs(add.statuses) do SetUsable(b, open) end
        for _, b in ipairs(add.specs) do SetUsable(b, open) end
        if not open then add.name:ClearFocus() end
        if why then add:Message(why, C.kill)
        elseif add.error then add:Message(add.error, C.kill)
        elseif add.done then add:Message(add.done, C.green)
        else add:Message("") end
    end
    -- the active signups, then the "Lejelentkezett" header and the withdrawn ones (the header row scrolls with them)
    local items, withdrawn = {}, {}
    for _, rec in ipairs(S.ForEvent(ev.id)) do
        local into = rec.data.status == "Withdrawn" and withdrawn or items
        into[#into + 1] = rec
    end
    -- 0.16.3: the "#" header's order: the numbered by their number, then the active ones without a number (Nem jön,
    -- below level 60) as before; the withdrawn stay last either way
    local order = S.JoinOrder(ev.id)
    if list.byJoin then
        local numbered, rest = {}, {}
        for _, rec in ipairs(items) do
            local into = order[rec.data.player] and numbered or rest
            into[#into + 1] = rec
        end
        table.sort(numbered, function(a, b) return order[a.data.player] < order[b.data.player] end)
        for _, rec in ipairs(rest) do numbered[#numbered + 1] = rec end
        items = numbered
    end
    list.head.num:SetTextColor(unpack(list.byJoin and C.gold or C.goldSoft))
    if #withdrawn > 0 then
        items[#items + 1] = { header = true }
        for _, rec in ipairs(withdrawn) do items[#items + 1] = rec end
    end
    list.items, list.order = items, order
    list:Draw()
end

-- 0.12.7: "Jelentkezők (N) · +K" for an officer while K signups changed unseen (136 px wide for that)
UI.RegisterTab("event", { id = "signups", label = format(L.tab, 0), order = 20, width = 136, icon = ICONS.signups,
    title = function(ev)
        local k = S.UnreadShown(ev)
        return format(L.tab, S.Count(ev.id)) .. (k > 0 and format(L.unread, k) or "")
    end, build = BuildTab, show = ShowTab })

-- 0.12.7: "+K" on an upcoming, published event's row for an officer (next to Beosztva / Tartalék)
function UI.RowCount(ev)
    local k = S.UnreadShown(ev)
    if k > 0 then return "+" .. k, C.kill end
    return nil
end
