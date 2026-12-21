-- Kodo Times - Raid Management data: KodoTimesDB.raid, the record store, permissions and event validation (0.11.0;
-- the expected end and the invite time: 0.11.3)
--
-- KodoTimesDB.raid = { schema = 1, ui = { window and minimap button }, guilds = { ["<realm>/<guild>"] = bucket } }
-- bucket = { records = { ["<type>:<id>"] = record }, lastSync = server time of the last successful sync }
-- record = { type, id, v (version, 1, 2, ...), base (the version it was edited from), ts (server time), author,
--            deleted (a tombstone: the data is gone, the record stays so offline clients learn about it), data }
-- A record may also hold conflict: the losing version of a concurrent edit, kept on this client only.
--
-- Two versions of one record are ordered by v, then ts, then author, then their digest: every client keeps the
-- same winner whatever order the versions arrive in. Two edits from the same base are concurrent: the loser is
-- kept as the winner's conflict, so the window can show it.
local ADDON_NAME, ns = ...
local format, floor, random = string.format, math.floor, math.random

local SCHEMA = 1
local NAME_MAX, DESC_MAX = 60, 3000   -- bytes
local Raid = {}
ns.Raid = Raid
Raid.SCHEMA = SCHEMA
Raid.DESC_MAX = DESC_MAX

local root            -- KodoTimesDB.raid once ADDON_LOADED ran (nil while dormant)
local types = {}      -- record type -> spec (RegisterType)
local listeners = {}  -- OnChange callbacks

---------------------------------------------------------------------------
-- Encoding: one record <-> one string. Shared with RaidSync (the wire) and the digest (ordering, duplicates).
-- Every free text is %XX-escaped, so "~", "|", ";", "=" and line breaks never reach the separators.
---------------------------------------------------------------------------
local function Esc(s)
    return (tostring(s):gsub("[%%~|;=,:{}\r\n%z]", function(c) return format("%%%02X", c:byte()) end))
end
local function Unesc(s)
    return (s:gsub("%%(%x%x)", function(h) return string.char(tonumber(h, 16)) end))
end
Raid.Esc, Raid.Unesc = Esc, Unesc

local EncodeValue
local function SortedKeys(t)
    local keys, enc = {}, {}
    for k in pairs(t) do
        local tk = type(k)
        if tk == "string" or tk == "number" then
            keys[#keys + 1] = k
            enc[k] = EncodeValue(k)
        end
    end
    table.sort(keys, function(a, b) return enc[a] < enc[b] end)
    return keys, enc
end
function EncodeValue(v, depth)
    local t = type(v)
    if t == "string" then return "s" .. Esc(v)
    elseif t == "number" then return "n" .. format("%.17g", v)
    elseif t == "boolean" then return v and "b1" or "b0"
    elseif t == "table" and (depth or 0) < 4 then
        local keys, enc = SortedKeys(v)
        local parts = {}
        for _, k in ipairs(keys) do
            local ev = EncodeValue(v[k], (depth or 0) + 1)
            if ev then parts[#parts + 1] = enc[k] .. "=" .. ev end
        end
        return "t" .. Esc(table.concat(parts, ";"))
    end
    return nil
end

local function DecodeValue(s, depth)
    if type(s) ~= "string" or s == "" then return nil end
    local tag, body = s:sub(1, 1), s:sub(2)
    if tag == "s" then return Unesc(body)
    elseif tag == "n" then return tonumber(body)
    elseif tag == "b" then return body == "1"
    elseif tag == "t" and (depth or 0) < 4 then
        local t, inner = {}, Unesc(body)
        if inner == "" then return t end
        for pair in (inner .. ";"):gmatch("(.-);") do
            local k, v = pair:match("^([^=]*)=(.*)$")
            local dk, dv = DecodeValue(k, 5), DecodeValue(v, (depth or 0) + 1)
            if dk == nil or dv == nil then return nil end
            t[dk] = dv
        end
        return t
    end
    return nil
end
Raid.EncodeValue, Raid.DecodeValue = EncodeValue, DecodeValue

-- type~id~v~base~ts~author~deleted~data
function Raid.EncodeRecord(rec)
    return table.concat({ Esc(rec.type), Esc(rec.id), tostring(rec.v), tostring(rec.base), tostring(rec.ts),
        Esc(rec.author or ""), rec.deleted and "1" or "0", rec.deleted and "" or (EncodeValue(rec.data or {}) or "") }, "~")
end

function Raid.DecodeRecord(s)
    if type(s) ~= "string" then return nil end
    local f = {}
    for part in (s .. "~"):gmatch("(.-)~") do f[#f + 1] = part end
    if #f ~= 8 then return nil end
    local rec = { type = Unesc(f[1]), id = Unesc(f[2]), v = tonumber(f[3]), base = tonumber(f[4]), ts = tonumber(f[5]),
        author = Unesc(f[6]), deleted = f[7] == "1" or nil }
    if rec.type == "" or rec.id == "" or not rec.v or not rec.base or not rec.ts or rec.author == ""
        or rec.v < 1 or rec.v ~= floor(rec.v) or rec.base < 0 or rec.base >= rec.v then
        return nil
    end
    if not rec.deleted then
        rec.data = DecodeValue(f[8])
        if type(rec.data) ~= "table" then return nil end
    end
    return rec
end

-- a short, stable fingerprint of a record's shared fields (not of the local conflict)
local function Hash(s)
    local h = 5381
    for i = 1, #s do h = (h * 33 + s:byte(i)) % 4294967296 end
    return format("%08x", h)
end
Raid.Hash = Hash
function Raid.Digest(rec) return Hash(Raid.EncodeRecord(rec)) end

---------------------------------------------------------------------------
-- Saved variables
---------------------------------------------------------------------------
-- KodoTimesDB.raid: created at schema 1; a table without a schema (never written by a release) starts over
local function MigrateRaid(db)
    local r = db.raid
    if type(r) ~= "table" or r.schema == nil then
        r = { schema = SCHEMA }
        db.raid = r
    end
    if type(r.ui) ~= "table" then r.ui = {} end
    if type(r.guilds) ~= "table" then r.guilds = {} end
    for _, bucket in pairs(r.guilds) do
        if type(bucket) == "table" and type(bucket.records) ~= "table" then bucket.records = {} end
    end
    return r
end
Raid.Migrate = MigrateRaid

-- called from Pals.lua's ADDON_LOADED (not while the addon stays dormant)
function Raid.Init(db)
    root = MigrateRaid(db)
    return root
end
function Raid.Ready() return root ~= nil end
function Raid.UI() return root and root.ui end

function Raid.Now() return (GetServerTime and GetServerTime()) or time() end

-- the data of one guild on one realm: nil without a guild (or before the client knows its name)
local function BucketKey()
    if not IsInGuild or not IsInGuild() then return nil end
    local guild = GetGuildInfo and GetGuildInfo("player")
    if not guild or guild == "" then return nil end
    local realm = GetRealmName and GetRealmName() or "?"
    return tostring(realm) .. "/" .. tostring(guild)
end
function Raid.Bucket()
    if not root then return nil end
    local key = BucketKey()
    if not key then return nil end
    local b = root.guilds[key]
    if type(b) ~= "table" then
        b = { records = {} }
        root.guilds[key] = b
    end
    return b
end

---------------------------------------------------------------------------
-- Guild ranks and permissions
---------------------------------------------------------------------------
local function Norm(name)
    return (tostring(name or ""):gsub("%-[^%s]*$", ""):lower())
end
-- 0.17.1: our full name for the raid data. On this server UnitName("player") can be only the first part ("Szijas"),
-- and ns.MyName's UnitPVPName fallback misses it when a title stands in front or there is no PvP name. Every
-- receiver looks the author up in the guild roster (Raid.RankOf) and drops a short name that is the first part of two
-- members, so a short name is looked up here: the roster entries whose first part it is. One: that one. More: by
-- UnitGUID against the roster's 17th value (when the client gives both), else those that do not contradict our rank,
-- level, class (3rd, 4th, 11th value) and that we are online (9th); exactly one left wins, otherwise it stays short.
-- Only a found name is cached (per short name), cleared on GUILD_ROSTER_UPDATE: a roster not loaded at login never
-- fixes the short name in place.
local resolved = {}   -- short name -> the roster's full name, realm dropped

-- the full name of the only roster entry that can be us, or nil and how many entries share the first part
local function Resolve(short)
    if not GetNumGuildMembers or not GetGuildRosterInfo then return nil, 0 end
    local want = Norm(short)
    local list = {}
    for i = 1, tonumber((GetNumGuildMembers())) or 0 do
        local n, _, rank, level, _, _, _, _, online, _, class, _, _, _, _, _, guid = GetGuildRosterInfo(i)
        if type(n) == "string" then
            local full = n:gsub("%-[^%s]*$", "")
            if full:lower():match("^(%S+)") == want then
                list[#list + 1] = { name = full, rank = tonumber(rank), level = tonumber(level), online = online,
                    class = type(class) == "string" and class or nil, guid = type(guid) == "string" and guid or nil }
            end
        end
    end
    if #list == 1 then return list[1].name, 1 end
    if #list == 0 then return nil, 0 end
    local myGuid = UnitGUID and UnitGUID("player")
    if type(myGuid) ~= "string" or myGuid == "" then myGuid = nil end
    if myGuid then
        local hit, hits = nil, 0
        for _, m in ipairs(list) do
            if m.guid == myGuid then hit, hits = m, hits + 1 end
        end
        if hits == 1 then return hit.name, #list end
    end
    local rank, level = Raid.MyRankIndex(), tonumber(UnitLevel and UnitLevel("player"))
    local class = UnitClass and select(2, UnitClass("player")) or nil
    if type(class) ~= "string" then class = nil end
    local hit, hits = nil, 0
    for _, m in ipairs(list) do
        local fits = not (myGuid and m.guid and m.guid ~= myGuid)
            and not (rank and m.rank and m.rank ~= rank)
            and not (level and m.level and m.level ~= level)
            and not (class and m.class and m.class ~= class)
            and m.online ~= false
        if fits then hit, hits = m, hits + 1 end
    end
    if hits == 1 then return hit.name, #list end
    return nil, #list
end

local function ShortName()
    return (ns.MyName and ns.MyName()) or (UnitName and UnitName("player")) or "?"
end
function Raid.Me()
    local n = ShortName()
    if type(n) ~= "string" or n == "?" or n:find(" ") then return n end
    if resolved[n] then return resolved[n] end
    local full = Resolve(n)
    if full then resolved[n] = full return full end
    return n
end

-- nil, or (in Hungarian) why nothing may be saved: our name is only its first part and two or more members of the
-- loaded guild roster share it, so no other client would take a record of ours (Raid.Authorize drops it)
function Raid.MyNameProblem()
    local n = ShortName()
    if type(n) ~= "string" or n == "?" or n:find(" ") or resolved[n] then return nil end
    local full, count = Resolve(n)
    if full then
        resolved[n] = full
        return nil
    end
    if count < 2 then return nil end
    return format("A játék csak a neved első részét adja meg (%s), és a guildben %d tag neve kezdődik így, ezért nem "
        .. "derül ki, melyikük vagy. Így a mentést senki más nem látná, ezért nem mentettem el.", n, count)
end

do
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterEvent, ev, "GUILD_ROSTER_UPDATE")
    ev:SetScript("OnEvent", function() resolved = {} end)
end
function Raid.IsMe(name)
    local n = Norm(name)
    return n ~= "" and (n == Norm(Raid.Me()) or n == Norm(UnitName and UnitName("player")))
end

-- our own rank index (0 = Guild Master); nil outside a guild
function Raid.MyRankIndex()
    if not IsInGuild or not IsInGuild() or not GetGuildInfo then return nil end
    local _, _, rankIndex = GetGuildInfo("player")
    return tonumber(rankIndex)
end

function Raid.RosterReady()
    return (GetNumGuildMembers and (tonumber((GetNumGuildMembers())) or 0) or 0) > 0
end

-- the rank index of a guild member by name (realm suffix and case ignored; characters here may have two-part
-- names, so a name that matches exactly one member's first part counts too); nil when not in the roster
function Raid.RankOf(name)
    if Raid.IsMe(name) then return Raid.MyRankIndex() end
    if not GetNumGuildMembers or not GetGuildRosterInfo then return nil end
    local want = Norm(name)
    local wantFirst = want:match("^(%S+)")
    local firstHit, firstCount = nil, 0
    for i = 1, tonumber((GetNumGuildMembers())) or 0 do
        local n, _, rankIndex = GetGuildRosterInfo(i)
        if n then
            local have = Norm(n)
            if have == want then return tonumber(rankIndex) end
            if wantFirst and have:match("^(%S+)") == wantFirst then
                firstHit, firstCount = tonumber(rankIndex), firstCount + 1
            end
        end
    end
    if firstCount == 1 then return firstHit end
    return nil
end

-- the guild's raid settings (raid-admin sets officerRanks; nobody can yet, so only the Guild Master is an officer)
local function Config()
    local b = Raid.Bucket()
    local rec = b and b.records["config:guild"]
    return rec and not rec.deleted and rec.data or nil
end

-- may this rank create, edit and delete events: rank 0 always, others only when the config names them
function Raid.CanOfficer(rankIndex)
    if rankIndex == nil then rankIndex = Raid.MyRankIndex() end
    rankIndex = tonumber(rankIndex)
    if rankIndex == nil then return false end
    if rankIndex == 0 then return true end
    local cfg = Config()
    if cfg and type(cfg.officerRanks) == "table" then
        for _, r in pairs(cfg.officerRanks) do
            if tonumber(r) == rankIndex then return true end
        end
    end
    return false
end

---------------------------------------------------------------------------
-- Record types
---------------------------------------------------------------------------
-- spec: canWrite(rankIndex, data, rec) -> may this rank write (create, change, delete) it;
--       validate(data) -> nil or { field = message }; visible(rec) -> listed here (default: yes)
--       waitsFor(rec) (0.16.2, optional) -> the key of a record an incoming rec is decided by, while this client has
--       no record at all under that key (a tombstone counts as one); RaidSync sets rec aside until it arrives
function Raid.RegisterType(name, spec)
    assert(type(name) == "string" and name:match("^%w+$"), "record type: letters and digits only")
    assert(type(spec) == "table" and type(spec.canWrite) == "function", "record type needs canWrite")
    types[name] = spec
end
function Raid.Type(name) return types[name] end

local function Copy(t)
    if type(t) ~= "table" then return t end
    local c = {}
    for k, v in pairs(t) do c[k] = Copy(v) end
    return c
end
local function Strip(rec)
    local c = Copy(rec)
    c.conflict = nil
    return c
end
Raid.Copy = Copy

function Raid.OnChange(fn) listeners[#listeners + 1] = fn end
local function Fire(rec)
    for _, fn in ipairs(listeners) do pcall(fn, rec) end
end

local function Key(rtype, id) return tostring(rtype) .. ":" .. tostring(id) end
Raid.Key = Key

-- true when version a wins over version b (the same total order on every client)
function Raid.Wins(a, b)
    if a.v ~= b.v then return a.v > b.v end
    if a.ts ~= b.ts then return a.ts > b.ts end
    if (a.author or "") ~= (b.author or "") then return (a.author or "") > (b.author or "") end
    return Raid.Digest(a) > Raid.Digest(b)
end
-- neither was edited from the other: both started from an older version
local function Concurrent(a, b)
    return not (a.base >= b.v) and not (b.base >= a.v)
end

-- may this incoming record be stored: true, false, or nil while the guild roster is not loaded yet
function Raid.Authorize(rec)
    local spec = types[rec.type]
    if not spec then return false end
    if not Raid.IsMe(rec.author) and not Raid.RosterReady() then return nil end
    local rank = Raid.RankOf(rec.author)
    if rank == nil then return false end
    return spec.canWrite(rank, rec.data, rec) and true or false
end

-- take a record from another client (already authorized). Returns "new", "updated", "older", "dup" or "noguild".
function Raid.Merge(rec)
    local b = Raid.Bucket()
    if not b then return "noguild" end
    local key = Key(rec.type, rec.id)
    local old = b.records[key]
    rec = Strip(rec)
    if not old then
        b.records[key] = rec
        Fire(rec)
        return "new"
    end
    local digest = Raid.Digest(rec)
    if Raid.Digest(old) == digest or (old.conflict and Raid.Digest(old.conflict) == digest) then return "dup" end
    local concurrent = Concurrent(rec, old)
    if Raid.Wins(rec, old) then
        rec.conflict = concurrent and Strip(old) or nil
        b.records[key] = rec
        Fire(rec)
        return "updated"
    end
    if concurrent then
        old.conflict = rec
        Fire(old)
    end
    return "older"
end

-- every record of this guild, tombstones too (the sync index)
function Raid.Records()
    local b = Raid.Bucket()
    return b and b.records or {}
end

local function NewId()
    return format("%08x%04x", Raid.Now() % 4294967296, random(0, 0xFFFF))
end

local function Write(rtype, id, data, base, deleted)
    local spec = types[rtype]
    if not spec then return nil, { _ = "Ismeretlen adattípus." } end
    local b = Raid.Bucket()
    if not b then return nil, { _ = "Nem vagy guildben." } end
    -- 0.17.1: a record under a short name two members share would be dropped by everyone else: say so, save nothing
    local nameProblem = Raid.MyNameProblem()
    if nameProblem then return nil, { _ = nameProblem } end
    if not spec.canWrite(Raid.MyRankIndex(), data, nil) then return nil, { _ = "Ehhez nincs jogosultságod." } end
    if not deleted and spec.validate then
        local errs = spec.validate(data)
        if errs and next(errs) then return nil, errs end
    end
    id = id or NewId()
    local key = Key(rtype, id)
    local old = b.records[key]
    local oldV = old and old.v or 0
    base = tonumber(base) or oldV
    local rec = { type = rtype, id = id, v = math.max(oldV, base) + 1, base = base, ts = Raid.Now(), author = Raid.Me(),
        deleted = deleted or nil, data = not deleted and Copy(data) or nil }
    -- someone else's version came in since this edit started: it stays visible as the conflict
    if old and base < oldV then rec.conflict = Strip(old) end
    b.records[key] = rec
    Fire(rec)
    -- 0.16.2: urgent: a save made here goes out ahead of the bulk sync traffic
    if ns.RaidSync and ns.RaidSync.Broadcast then ns.RaidSync.Broadcast(rec, true) end
    return rec
end

-- save (create or change) a record; base: the version the edit started from (nil: the current one)
function Raid.Save(rtype, id, data, base) return Write(rtype, id, data, base, false) end

-- delete: a tombstone with a new version, so the deletion reaches clients that were offline
function Raid.Delete(rtype, id, base)
    local b = Raid.Bucket()
    local old = b and b.records[Key(rtype, id)]
    if not old or old.deleted then return nil, { _ = "Nincs ilyen esemény." } end
    return Write(rtype, id, old.data, base, true)
end

-- a live (not deleted) record, with its conflict if it has one
function Raid.Get(rtype, id)
    local rec = Raid.Records()[Key(rtype, id)]
    if not rec or rec.deleted then return nil end
    return rec
end

-- the live records of a type this player may see, by start time
function Raid.List(rtype)
    local spec, list = types[rtype], {}
    if not spec then return list end
    for _, rec in pairs(Raid.Records()) do
        if rec.type == rtype and not rec.deleted and (not spec.visible or spec.visible(rec)) then list[#list + 1] = rec end
    end
    table.sort(list, function(a, b)
        local sa, sb = tonumber(a.data.start) or 0, tonumber(b.data.start) or 0
        if sa ~= sb then return sa < sb end
        return a.id < b.id
    end)
    return list
end

---------------------------------------------------------------------------
-- Events
---------------------------------------------------------------------------
-- statuses an event may have; later slices add theirs here
Raid.STATUS = { Draft = "Vázlat", SignupsOpen = "Jelentkezés nyitva" }

local function Trim(s) return (tostring(s or ""):gsub("^%s+", ""):gsub("%s+$", "")) end
Raid.Trim = Trim

-- 0.12.11: data.raids, how many raids the event is (optional: missing is 1). A 10- or 20-player event may be 2 raids
-- (A and B, each of that size, the role targets per raid): one signup, the Roster splits them. 2 only for 10 or 20.
local function SplitSize(size) return size == 10 or size == 20 end
-- 0.15.0: an event for a battleground of the catalogue (data.raid is "wsg", "ab", "darkspear")
local function IsBG(d) return type(d) == "table" and ns.RaidCatalog ~= nil and ns.RaidCatalog.IsBG(d.raid) end
Raid.IsBG = IsBG
-- 1 or 2 (2 only when data.raids is 2 and the size 10 or 20; 0.15.0: a battleground event is always 1)
function Raid.RaidCount(d)
    if type(d) == "table" and tonumber(d.raids) == 2 and SplitSize(tonumber(d.size)) and not IsBG(d) then return 2 end
    return 1
end
-- every raid's players together: size x raids (0 when the size is missing)
function Raid.TotalSize(d)
    return (type(d) == "table" and tonumber(d.size) or 0) * Raid.RaidCount(d)
end

-- nil when the event is fine, else { field = message } for each bad field.
-- data = { name, raid, size, raids (optional), start, deadline, end (expected end, optional), invite (optional),
--          targets, desc, status }
function Raid.ValidateEvent(d)
    local e = {}
    if type(d) ~= "table" then return { _ = "Hiányzó adatok." } end
    local name = type(d.name) == "string" and Trim(d.name) or ""
    if name == "" then e.name = "Add meg az esemény nevét."
    elseif #name > NAME_MAX then e.name = format("A név legfeljebb %d karakter lehet.", NAME_MAX) end
    local raid = ns.RaidCatalog and ns.RaidCatalog.Get(d.raid)
    if not raid then e.raid = "Válassz raidet." end
    -- 0.15.0: a battleground event is its battleground's size, 1 raid and has no tank target; a raid's as before
    local bg = raid ~= nil and raid.kind == "bg"
    local size = tonumber(d.size)
    if bg then
        if size ~= raid.size then e.size = format("A(z) %s csak %d fős lehet.", raid.name, raid.size) end
    elseif not ns.RaidCatalog.DefaultTargets(size) then e.size = "A méret 10, 20 vagy 40 fő lehet." end
    if d.raids ~= nil then
        local raids = d.raids
        if raids ~= 1 and raids ~= 2 then e.raids = "A raidek száma 1 vagy 2 lehet."
        elseif raids == 2 and bg then e.raids = "Battlegroundra csak egy csapat mehet: a raidek száma 1."
        elseif raids == 2 and not SplitSize(size) then e.raids = "Két raid csak 10 vagy 20 fős eseménynél lehet." end
    end
    local start, deadline = tonumber(d.start), tonumber(d.deadline)
    if not start or start <= 0 then e.start = "Add meg a kezdést (ÉÉÉÉ.HH.NN ÓÓ:PP)." end
    if not deadline or deadline <= 0 then e.deadline = "Add meg a határidőt (ÉÉÉÉ.HH.NN ÓÓ:PP)."
    elseif start and deadline > start then e.deadline = "A határidő nem lehet a kezdés után." end
    -- the expected end and the invite time (0.11.3): optional, so events saved by 0.11.x without them stay valid
    local finish, invite = d["end"], d.invite
    if finish ~= nil then
        finish = tonumber(finish)
        if not finish or finish <= 0 then e["end"] = "Add meg a várható véget (ÉÉÉÉ.HH.NN ÓÓ:PP)."
        elseif start and finish <= start then e["end"] = "A várható vége a kezdés után legyen." end
    end
    if invite ~= nil then
        invite = tonumber(invite)
        if not invite or invite <= 0 then e.invite = "Add meg az invite időpontját (ÉÉÉÉ.HH.NN ÓÓ:PP)."
        elseif start and invite > start then e.invite = "Az invite nem lehet a kezdés után." end
    end
    local t, sum = d.targets, 0
    if type(t) ~= "table" then
        e.targets = "Add meg a role-célokat."
    else
        for _, role in ipairs(ns.RaidCatalog.ROLES) do
            local n = tonumber(t[role])
            if not n or n < 0 or n ~= floor(n) then e.targets = "A role-célok nemnegatív egész számok."; break end
            sum = sum + n
        end
        if not e.targets and size and sum > size then
            e.targets = format("A role-célok összege (%d) több, mint a méret (%d).", sum, size)
        end
        if not e.targets and bg and tonumber(t.tank) ~= 0 then
            e.targets = "Battlegroundon nincs tank: a Tank cél 0 legyen."
        end
    end
    if d.desc ~= nil and (type(d.desc) ~= "string" or #d.desc > DESC_MAX) then
        e.desc = format("A leírás legfeljebb %d bájt lehet.", DESC_MAX)
    end
    if not Raid.STATUS[d.status or ""] then e.status = "Ismeretlen státusz." end
    if next(e) then return e end
    return nil
end

Raid.RegisterType("event", {
    canWrite = function(rank) return Raid.CanOfficer(rank) end,
    validate = Raid.ValidateEvent,
    -- a draft is seen only by those who may publish it
    visible = function(rec) return rec.data.status ~= "Draft" or Raid.CanOfficer() end,
})
-- the guild's raid settings: only the Guild Master writes them
Raid.RegisterType("config", {
    canWrite = function(rank) return tonumber(rank) == 0 end,
    validate = function(d)
        if type(d) ~= "table" or (d.officerRanks ~= nil and type(d.officerRanks) ~= "table") then
            return { officerRanks = "Hibás rangbeállítás." }
        end
    end,
    visible = function() return false end,
})
