-- Kodo Times - Raid Management roster (0.12.0): the roster record type, the event's Roster tab (officers edit it),
-- the Roster main tab (read only), the Beosztva badge and bar line, and the roster news
--
-- One record per event: type "roster", id = the event's id, data = { event, members = { [name] = "TANK:2" } }: the role
-- (TANK | HEALER | DPS, as in a signup) and the team (1..8; 0 is the reserve, Tartalék). Flat on purpose: RaidData's
-- encoding escapes every table level again, so a table per player would make a 40-player record several times longer.
-- Class and level are not stored: they come from the player's signup or the guild roster.
-- 0.12.11: an event of 2 raids (data.raids = 2, a 10- or 20-player event; RaidData's Raid.RaidCount) keeps this record
-- as it is: with k = size / 5 teams per raid, teams 1..k are the A raid and k+1..2k the B raid (2 x 20 = 8 teams,
-- TEAM_MAX). The reserve (0) is shared. An older client knows only k teams for such an event: it drops a roster with
-- a player in the B raid and cannot save one, so every officer and member needs 0.12.11 before an event uses it.
-- Officers write it (Raid.CanOfficer, as events); every client checks that on a roster from the guild, and that its
-- data is well formed. Its event does not have to be here (the sync may bring the roster first); a roster whose event is
-- a draft, or is not here yet, is seen only by officers. An officer may put any guild member on it, signed up or not.
-- The roster only tells who goes where: nobody is put in a raid group by it, and signups do not change. 0.16.0: an
-- officer may invite the saved roster's teams into the game's group from the Roster tab (RaidInvite.lua, which adds its
-- buttons with R.AddToolsHook and the slots' invite state with R.SetSlotStatus); the record does not change by it.
-- 0.15.1: but a member who leaves (their signup turns Withdrawn or Declined, RaidSignups' leftAt) after the roster's
-- save is off it on every updated client at once, without a new save (only officers write the record): R.LeftAfter
-- decides it from the roster's ts and the signup. They are not counted, have no Beosztva, are listed under
-- Lejelentkezett, and come back as an unplaced candidate if they sign up again. An officer's next Mentés leaves them
-- out of the record. An older client knows none of this: it shows them in their team until that save.
local ADDON_NAME, ns = ...
local C = ns.C
local format, floor = string.format, math.floor
local Raid, UI, S = ns.Raid, ns.RaidUI, ns.RaidSignups

local R = { TEAM_MAX = 8, TEAM_SIZE = 5, MEMBERS_MAX = 60, ROLES = { "TANK", "HEALER", "DPS" } }
ns.RaidRoster = R

local L = {
    roles = { TANK = "Tank", HEALER = "Gyógyító", DPS = "DPS" },
    short = { TANK = "Tank", HEALER = "Gyógy.", DPS = "DPS" },
    team = "%d. csapat", reserve = "Tartalék", reserveLower = "tartalék",
    teamIn = "%s raid · %d. csapat", teamButton = "%s%d", raidHead = "%s raid", raidCount = "%d/%d fő",
    tab = "Roster (%d/%d)", mainTab = "Roster",
    placed = "Beosztva: %s · %s", placedReserve = "Tartalék",
    badge = "Beosztva", badgeReserve = "Tartalék",
    candidates = "Jelentkezők", noCandidates = "Nincs beosztatlan jelentkező.", more = "Görgess: %d–%d / %d",
    name = "Név", add = "Felvétel", remove = "Eltávolítás", save = "Mentés", revert = "Elvetés",
    selected = "Kijelölt: %s", noSelection = "Válassz egy játékost a listából vagy a csapatokból.",
    notMember = "%s nem guildtag.", already = "%s már a rosteren van.", typeName = "Írj be egy nevet.",
    teamFull = "Egy csapatban legfeljebb %d fő lehet.", badRole = "Ismeretlen szerep: %s.", badTeam = "Nincs %s. csapat.",
    badName = "Hibás név a rosteren.", tooMany = "Legfeljebb %d fő lehet a rosteren.", noEvent = "Nincs ilyen esemény.",
    noMembers = "Hiányzó rostertagok.",
    dirty = "Nem mentett változás: Mentés gombbal küldheted el.", saved = "Mentve, a guild megkapja.",
    leftSave = "Lejelentkeztek: Mentés gombbal a rosterből is kikerülnek.",
    readOnly = "A rostert az officerek állítják össze.", empty = "Még nincs roster.",
    noEvents = "Nincs közelgő publikált raid: válassz egyet a Raidek fülön.",
    status = { Attending = "Jön", Tentative = "Talán", Declined = "Nem jön" },
    left = "Lejelentkezett", leftStatus = { Withdrawn = "Visszavonta", Declined = "Nem jön" }, leftPlace = "%s · %s",
    mainHead = "%s · %s", mainCount = "Beosztva: %d / %d fő · tartalék: %d",
    mainCountRaids = "Beosztva: %d / %d fő (A raid: %d · B raid: %d) · tartalék: %d",
}
R.L = L

local ROLE_SET, ROLE_ORDER = {}, {}
for i, r in ipairs(R.ROLES) do ROLE_SET[r], ROLE_ORDER[r] = true, i end
local SUMMARY_KEY = { TANK = "tank", HEALER = "healer", DPS = "dps" }

-- realm suffix and case ignored, as RaidData compares names
local function Norm(name) return (tostring(name or ""):gsub("%-[^%s]*$", ""):lower()) end
local function Bare(name) return (tostring(name or ""):gsub("%-[^%s]*$", "")) end

---------------------------------------------------------------------------
-- Rules
---------------------------------------------------------------------------
-- "TANK:2" -> "TANK", 2; nil when it is not a role and a team 0..8
function R.Parse(v)
    if type(v) ~= "string" then return nil end
    local role, team = v:match("^(%u+):(%d)$")
    team = tonumber(team)
    if not ROLE_SET[role or ""] or not team or team > R.TEAM_MAX then return nil end
    return role, team
end
function R.Value(role, team) return tostring(role) .. ":" .. tostring(team) end

-- the teams of one raid this size: 5 players each, 1 to 8
function R.PerRaid(size)
    return math.max(1, math.min(R.TEAM_MAX, floor((tonumber(size) or 0) / R.TEAM_SIZE)))
end
-- the teams of an event this size: 5 players each, 1 to 8. 0.12.11: raids = 2 (a 10- or 20-player event of 2 raids)
-- doubles them, the A raid's teams first
function R.Teams(size, raids)
    local k = R.PerRaid(size)
    if Raid.RaidCount({ size = size, raids = raids }) == 2 then return math.min(R.TEAM_MAX, 2 * k) end
    return k
end

-- 0.12.11: where a team is: its raid's letter ("A" or "B"; nil on an event of 1 raid, or for the reserve) and its
-- number in that raid (team itself on an event of 1 raid). A team past the B raid's (an edited event) counts in B.
R.RAIDS = { "A", "B" }
function R.TeamPlace(team, size, raids)
    team = tonumber(team) or 0
    if team <= 0 or Raid.RaidCount({ size = size, raids = raids }) ~= 2 then return nil, team end
    local k = R.PerRaid(size)
    if team <= k then return "A", team end
    return "B", team - k
end
-- "B raid · 1. csapat" on an event of 2 raids, else "1. csapat"
function R.TeamLabel(team, size, raids)
    local raid, n = R.TeamPlace(team, size, raids)
    if raid then return format(L.teamIn, raid, n) end
    return format(L.team, tonumber(team) or 0)
end
-- a team button's label: "B1" on an event of 2 raids, else "1"
function R.TeamButton(team, size, raids)
    local raid, n = R.TeamPlace(team, size, raids)
    if raid then return format(L.teamButton, raid, n) end
    return tostring(team)
end

-- nil when the roster is fine, else { field = message }. teams: the event's team count (our own save; a roster from the
-- guild is checked against 8, as its event may be missing or edited on this client)
function R.Validate(d, teams)
    if type(d) ~= "table" then return { _ = "Hiányzó adatok." } end
    local e = {}
    if type(d.event) ~= "string" or d.event == "" or #d.event > 40 then e.event = L.noEvent end
    if type(d.members) ~= "table" then
        e.members = L.noMembers
        return e
    end
    teams = tonumber(teams) or R.TEAM_MAX
    local count, per = 0, {}
    for name, v in pairs(d.members) do
        count = count + 1
        if type(name) ~= "string" or name == "" or #name > 64 or name:find("[|\r\n]") then e.members = L.badName; break end
        local role, team = R.Parse(v)
        if not role then
            local r, t = tostring(v):match("^([^:]*):?(.*)$")
            if not ROLE_SET[r or ""] then e.members = format(L.badRole, tostring(r))
            else e.members = format(L.badTeam, tostring(t)) end
            break
        end
        if team > teams then e.members = format(L.badTeam, tostring(team)); break end
        per[team] = (per[team] or 0) + 1
        if team > 0 and per[team] > R.TEAM_SIZE then e.members = format(L.teamFull, R.TEAM_SIZE); break end
    end
    if not e.members and count > R.MEMBERS_MAX then e.members = format(L.tooMany, R.MEMBERS_MAX) end
    if next(e) then return e end
    return nil
end

-- officers only (as events). A roster from the guild (rec) must also be well formed and name the event of its id; our
-- own save is checked by validate, which says what is wrong.
function R.CanWrite(rank, data, rec)
    if not Raid.CanOfficer(rank) then return false end
    if not rec or rec.deleted then return true end
    if R.Validate(data) then return false end
    return rec.id == data.event
end

-- the roster of a draft (or of an event not here yet) is seen only by those who may publish it
function R.Visible(rec)
    if Raid.CanOfficer() then return true end
    local ev = rec and Raid.Get("event", rec.id)
    return ev ~= nil and type(ev.data) == "table" and ev.data.status ~= "Draft"
end

local function EventTeams(eventId)
    local ev = type(eventId) == "string" and Raid.Get("event", eventId)
    return ev and type(ev.data) == "table" and R.Teams(ev.data.size, ev.data.raids) or nil
end

Raid.RegisterType("roster", {
    canWrite = R.CanWrite,
    validate = function(d) return R.Validate(d, EventTeams(type(d) == "table" and d.event)) end,
    visible = R.Visible,
})

---------------------------------------------------------------------------
-- Reading
---------------------------------------------------------------------------
-- the roster of an event this player may see, or nil
function R.Get(eventId)
    local rec = eventId and Raid.Get("roster", eventId)
    if rec and type(rec.data) == "table" and type(rec.data.members) == "table" and R.Visible(rec) then return rec end
    return nil
end

-- { name, role, team } of every member, by team (the reserve last), role, then name
function R.Members(members)
    local list = {}
    for name, v in pairs(type(members) == "table" and members or {}) do
        local role, team = R.Parse(v)
        if role then list[#list + 1] = { name = name, role = role, team = team } end
    end
    table.sort(list, function(a, b)
        local ta, tb = a.team == 0 and 99 or a.team, b.team == 0 and 99 or b.team
        if ta ~= tb then return ta < tb end
        if ROLE_ORDER[a.role] ~= ROLE_ORDER[b.role] then return ROLE_ORDER[a.role] < ROLE_ORDER[b.role] end
        return a.name:lower() < b.name:lower()
    end)
    return list
end

-- the key of a name in a members table (realm and case ignored; our own name also as the game gives it)
function R.Find(members, name)
    if type(members) ~= "table" then return nil end
    local me, want = Raid.IsMe(name), Norm(name)
    for n in pairs(members) do
        if Norm(n) == want or (me and Raid.IsMe(n)) then return n end
    end
    return nil
end

-- 0.15.1: the signup data of a player who left the event later than ts (server time): their signup's leftAt is later,
-- or (a signup an older client wrote, without leftAt) it is Withdrawn or Declined and was saved later. nil when not,
-- and always for a player without a signup (an officer may put anyone on the roster: they never leave by this)
function R.LeftSince(eventId, name, ts)
    local sg = S and type(eventId) == "string" and type(name) == "string" and Raid.Get("signup", S.Id(eventId, name))
    local d = sg and type(sg.data) == "table" and sg.data or nil
    if not d then return nil end
    ts = tonumber(ts) or 0
    if type(d.leftAt) == "number" then return d.leftAt > ts and d or nil end
    if S.LEAVING[d.status] and (tonumber(sg.ts) or 0) > ts then return d end
    return nil
end
-- has this member of a roster record left since the record was saved: their signup's data, or nil
function R.LeftAfter(rec, name)
    if not rec or rec.deleted or type(rec.data) ~= "table" then return nil end
    return R.LeftSince(rec.id, name, rec.ts)
end

-- 0.15.1: a roster record's members still on it ({ [name] = "TANK:2" }, those who left after its save left out)
function R.Current(rec)
    local out = {}
    if not rec or rec.deleted or type(rec.data) ~= "table" or type(rec.data.members) ~= "table" then return out end
    for name, v in pairs(rec.data.members) do
        if not R.LeftAfter(rec, name) then out[name] = v end
    end
    return out
end

-- 0.15.1: does the record still hold anyone who left after its save (an officer's Mentés takes them off)
function R.HasLeft(rec)
    if not rec or rec.deleted or type(rec.data) ~= "table" or type(rec.data.members) ~= "table" then return false end
    for name in pairs(rec.data.members) do
        if R.LeftAfter(rec, name) then return true end
    end
    return false
end

-- 0.15.1: the Lejelentkezett list: the members who left after the record's save and are still Withdrawn or Declined
-- ({ name, role, team, status }, by name). One who signed up again is a candidate instead.
function R.Left(rec)
    local list = {}
    if not rec or rec.deleted or type(rec.data) ~= "table" then return list end
    for _, m in ipairs(R.Members(rec.data.members)) do
        local d = R.LeftAfter(rec, m.name)
        if d and S.LEAVING[d.status] then
            m.status = d.status
            list[#list + 1] = m
        end
    end
    table.sort(list, function(a, b) return a.name:lower() < b.name:lower() end)
    return list
end

-- 0.16.5: the names of the members of an event's saved roster (teams and Tartalék) who have no signup to it at all (an
-- officer put them on with Felvétel), by name; the signups' players are matched as R.Find does (realm and case ignored).
-- {} when the event has no roster this player may see. One with a signup (Withdrawn and Declined too) is not listed.
function R.WithoutSignup(eventId)
    local rec, list = R.Get(eventId), {}
    if not rec or not S then return list end
    local players = {}
    for _, sg in ipairs(S.ForEvent(eventId)) do players[sg.data.player] = true end
    for name in pairs(R.Current(rec)) do
        if not R.Find(players, name) then list[#list + 1] = name end
    end
    table.sort(list, function(a, b) return a:lower() < b:lower() end)
    return list
end
-- RaidSignups' Jelentkezők (N) counts them too (S.Count)
if S then S.RosterOnly = R.WithoutSignup end

-- a player's role and team on a roster record (nil, nil when not on it; 0.15.1: or when they left after its save)
function R.PlaceIn(rec, name)
    if not rec or rec.deleted or type(rec.data) ~= "table" then return nil end
    local key = R.Find(rec.data.members, name)
    if not key or R.LeftAfter(rec, key) then return nil end
    return R.Parse(rec.data.members[key])
end
function R.MyPlace(eventId) return R.PlaceIn(R.Get(eventId), Raid.Me()) end

-- the Roster állapot counts from the roster's teams (the reserve is not counted), or nil when the event has none.
-- 0.12.11: on an event of 2 raids size and role targets count for both (size x raids, targets x raids), and
-- raids = { A = { have, size }, B = { have, size } } counts each raid (nil on an event of 1 raid).
-- 0.15.1: those who left after the roster's save are not counted.
function R.Summary(ev)
    local rec = ev and R.Get(ev.id)
    if not rec then return nil end
    local d = type(ev.data) == "table" and ev.data or {}
    local t = type(d.targets) == "table" and d.targets or {}
    local count = Raid.RaidCount(d)
    local function N(v) return (tonumber(v) or 0) * count end
    local sum = { tank = { have = 0, want = N(t.tank) }, healer = { have = 0, want = N(t.healer) },
                  dps = { have = 0, want = N(t.melee) + N(t.ranged) }, have = 0, size = Raid.TotalSize(d), reserve = 0 }
    if count == 2 then
        local size = tonumber(d.size) or 0
        sum.raids = { A = { have = 0, size = size }, B = { have = 0, size = size } }
    end
    for _, m in ipairs(R.Members(R.Current(rec))) do
        if m.team > 0 then
            sum[SUMMARY_KEY[m.role]].have = sum[SUMMARY_KEY[m.role]].have + 1
            sum.have = sum.have + 1
            local raid = sum.raids and R.TeamPlace(m.team, d.size, d.raids)
            if raid then sum.raids[raid].have = sum.raids[raid].have + 1 end
        else
            sum.reserve = sum.reserve + 1
        end
    end
    return sum
end

-- the guild roster by name (a few seconds cached: the window asks for many names at once). 0.16.0: with online (the
-- 9th value of GetGuildRosterInfo)
local guildCache, guildAt
local function Guild()
    local t = GetTime and GetTime() or 0
    if guildCache and guildAt and t - guildAt < 5 then return guildCache end
    guildCache, guildAt = { byName = {}, byFirst = {} }, t
    if GetNumGuildMembers and GetGuildRosterInfo then
        for i = 1, tonumber((GetNumGuildMembers())) or 0 do
            local n, _, _, level, _, _, _, _, online, _, class = GetGuildRosterInfo(i)
            if type(n) == "string" and n ~= "" then
                local entry = { name = Bare(n), level = tonumber(level), class = type(class) == "string" and class or nil,
                                online = online and true or false }
                guildCache.byName[Norm(n)] = entry
                local first = Norm(n):match("^(%S+)")
                if first then
                    guildCache.byFirst[first] = guildCache.byFirst[first] == nil and entry or false   -- false: not unique
                end
            end
        end
    end
    return guildCache
end
function R.ForgetGuild() guildCache = nil end

-- 0.16.0: is a guild member online now (we are); nil when the guild roster does not know the name
function R.MemberOnline(name)
    if Raid.IsMe(name) then return true end
    local hit = Guild().byName[Norm(name)]
    if hit then return hit.online end
    return nil
end

-- 0.12.5: RaidSignups' level rule asks for a guild member's level now (nil when the guild roster does not know it)
if S then
    S.MemberLevel = function(name)
        local hit = Guild().byName[Norm(name)]
        return hit and hit.level or nil
    end
end

-- a guild member's name as the roster stores it (realm dropped), or nil when nobody in the guild has it. A name that
-- matches only the first part of exactly one member's name counts (characters here may have two-part names).
function R.ResolveMember(name)
    name = Raid.Trim(name)
    if name == "" then return nil end
    if Raid.IsMe(name) then return Raid.Me() end
    if Raid.RankOf(name) == nil then return nil end
    R.ForgetGuild()
    local g = Guild()
    local hit = g.byName[Norm(name)]
    if hit then return hit.name end
    hit = g.byFirst[Norm(name):match("^(%S+)") or ""]
    return hit and hit.name or nil
end

-- 0.12.9: case folded for the suggestions: string.lower leaves accented capitals as they are, so Latin-1's (Á, É, Ö
-- ... as UTF-8, C3 80-9E but ×) and Hungarian's Ő, Ű are lowered here too
local function Fold(s)
    return (Norm(s):gsub("\195([\128-\158])", function(b)
        return b == "\151" and "\195\151" or "\195" .. string.char(b:byte() + 32)
    end):gsub("\197([\144\176])", function(b) return "\197" .. string.char(b:byte() + 1) end))
end
local function StartsWith(s, prefix) return s:sub(1, #prefix) == prefix end

-- 0.12.9: the guild members whose name starts with text (realm, case and accented capitals ignored), then those with
-- a later word of a two-part name starting with it; each group by name, at most limit (default 8) entries
-- { name, class, level }. Empty text: none. Feeds the officers' Név fields' suggestions (UI.Widgets.Suggest).
function R.SuggestMembers(text, limit)
    local want = Fold(Raid.Trim(text))
    limit = tonumber(limit) or 8
    if want == "" or limit < 1 then return {} end
    local first, word = {}, {}
    for key, m in pairs(Guild().byName) do
        local folded = Fold(key)
        if StartsWith(folded, want) then
            first[#first + 1] = { name = m.name, class = m.class, level = m.level, key = folded }
        else
            for w in folded:gmatch("%s+(%S+)") do
                if StartsWith(w, want) then
                    word[#word + 1] = { name = m.name, class = m.class, level = m.level, key = folded }
                    break
                end
            end
        end
    end
    local function ByName(a, b) return a.key < b.key end
    table.sort(first, ByName)
    table.sort(word, ByName)
    local list = {}
    for _, group in ipairs({ first, word }) do
        for _, e in ipairs(group) do
            if #list >= limit then return list end
            e.key = nil
            list[#list + 1] = e
        end
    end
    return list
end

-- class and level of a player for an event: from their signup, else the guild roster (nil when unknown)
function R.ClassOf(eventId, name)
    local sg = S and eventId and Raid.Get("signup", S.Id(eventId, name))
    if sg and type(sg.data) == "table" and sg.data.class then return sg.data.class, sg.data.level end
    if Raid.IsMe(name) and UnitClass then
        local _, class = UnitClass("player")
        return class, tonumber(UnitLevel and UnitLevel("player"))
    end
    local hit = Guild().byName[Norm(name)]
    if hit then return hit.class, hit.level end
    return nil
end

UI.SetRosterSummary(R.Summary)

---------------------------------------------------------------------------
-- Writing
---------------------------------------------------------------------------
-- save an event's roster from members ({ [name] = "TANK:2" }); base: the version the edit started from
function R.Save(eventId, members, base)
    if not Raid.Get("event", eventId) then return nil, { _ = L.noEvent } end
    return Raid.Save("roster", eventId, { event = eventId, members = Raid.Copy(members or {}) }, base)
end

---------------------------------------------------------------------------
-- The roster news: put in a team, moved, put in the reserve, taken off (once per event and roster version)
---------------------------------------------------------------------------
-- KodoTimesChar.raidRoster[eventId] = { v = the roster version last looked at, place = "TANK:2" or false }
local function Upcoming(ev)
    return not UI.IsPast(ev) and (tonumber(ev.data.start) or 0) >= Raid.Now() - (UI.UPCOMING_GRACE or 0)
end

function R.Notify(rec)
    local db, char = ns.DB and ns.DB(), ns.Char and ns.Char()
    if not db or not char or not rec or rec.type ~= "roster" then return end
    local ev = Raid.Get("event", rec.id)
    -- no event yet, or a draft: nothing is noted, so its publishing (or arrival) still brings the news
    if not ev or type(ev.data) ~= "table" or ev.data.status == "Draft" then return end
    if type(char.raidRoster) ~= "table" then char.raidRoster = {} end
    -- forget the events this guild no longer has (deleted ones keep a tombstone, so they stay until it goes)
    local records = Raid.Records()
    for id in pairs(char.raidRoster) do
        if not records[Raid.Key("event", id)] then char.raidRoster[id] = nil end
    end
    local seen = char.raidRoster[rec.id]
    if type(seen) == "table" and seen.v == rec.v then
        -- 0.15.1: we left since (our signup): the place noted goes quietly, so being put back later is news again
        if seen.place and not R.PlaceIn(rec, Raid.Me()) then seen.place = false end
        return
    end
    local role, team = R.PlaceIn(rec, Raid.Me())
    local oldRole, oldTeam = R.Parse(type(seen) == "table" and seen.place or nil)
    char.raidRoster[rec.id] = { v = rec.v, place = role and R.Value(role, team) or false }
    if not Upcoming(ev) or Raid.IsMe(rec.author) then return end   -- our own save: we know it
    if not db.enabled or not ns.WantsKind("raidroster") then return end
    if team == oldTeam then return end                              -- the same place (or only the role changed)
    -- 0.15.1: off it while our signup says we are not coming (we left): no news, we know
    local mine = team == nil and S and S.Mine(rec.id)
    if mine and type(mine.data) == "table" and S.LEAVING[mine.data.status] then return end
    local lines
    if team == nil then lines = "raidrosterout"
    elseif team == 0 then lines = "raidrosterbench"
    elseif oldTeam == nil or oldTeam == 0 then lines = "raidroster"
    else lines = "raidrostermove" end
    local _, class = UnitClass("player")
    local raid = ns.RaidCatalog.Get(ev.data.raid) or {}
    ns.Toast("raidroster", { name = Raid.Me(), class = class, event = tostring(ev.data.name or "?"),
        team = team == nil and "" or (team == 0 and L.reserveLower or R.TeamLabel(team, ev.data.size, ev.data.raids)) },
        raid.icon, lines)
    return lines
end

Raid.OnChange(function(rec)
    if type(rec) ~= "table" then return end
    if rec.type == "roster" then R.Notify(rec)
    elseif rec.type == "event" then
        local roster = Raid.Records()[Raid.Key("roster", rec.id)]
        if roster then R.Notify(roster) end
    elseif rec.type == "signup" and type(rec.data) == "table" and Raid.IsMe(rec.data.player) then
        -- 0.15.1: our own signup (ours or an officer's save): leaving takes us off the roster
        local roster = Raid.Records()[Raid.Key("roster", tostring(rec.data.event))]
        if roster then R.Notify(roster) end
    end
end)

---------------------------------------------------------------------------
-- The badge in the list and the line on the signup bar
---------------------------------------------------------------------------
function UI.RowBadge(ev)
    if type(ev.data) ~= "table" or ev.data.status == "Draft" then return nil end
    local role, team = R.MyPlace(ev.id)
    if not role then return nil end
    if team == 0 then return L.badgeReserve, C.loot end
    return L.badge, C.green
end

-- "Beosztva: 2. csapat · Tank" (0.12.11: "Beosztva: B raid · 1. csapat · Tank" on an event of 2 raids) or
-- "Tartalék"; "" when not on the roster
function R.PlaceText(ev)
    if not ev or type(ev.data) ~= "table" or ev.data.status == "Draft" then return "" end
    local role, team = R.MyPlace(ev.id)
    if not role then return "" end
    if team == 0 then return L.placedReserve end
    return format(L.placed, R.TeamLabel(team, ev.data.size, ev.data.raids), L.roles[role])
end

-- RaidSignups.lua's bar is left as it is: its spec is wrapped, the way RaidAdmin.lua wraps the signup type
local barSpec = UI.OverviewBar()
if barSpec then
    UI.SetOverviewBar({
        height = barSpec.height,
        build = function(bar)
            barSpec.build(bar)
            bar.placed = ns.Font(bar, "bold", 12, C.gold, "RIGHT")
            bar.placed:SetPoint("TOPRIGHT", -14, -10)
            if bar.state then
                bar.state:ClearAllPoints()
                bar.state:SetPoint("TOPLEFT", 14, -10)
                bar.state:SetPoint("RIGHT", bar.placed, "LEFT", -12, 0)
            end
        end,
        show = function(bar, ev)
            if barSpec.show then barSpec.show(bar, ev) end
            local text = R.PlaceText(ev)
            bar.placed:SetText(text)
            bar.placed:SetTextColor(unpack(text == L.placedReserve and C.loot or C.gold))
        end,
    })
end

---------------------------------------------------------------------------
-- The team grid (the event's Roster tab and the Roster main tab)
---------------------------------------------------------------------------
local W = UI.Widgets
local SLOT_H, BOX_H, RES_COLS, RES_ROWS, HEAD_H = 17, 24 + 5 * 17 + 6, 5, 2, 24
local LEFT_W = 300   -- 0.15.1: the width of a Lejelentkezett column (name, former place, status)
local STATUS_WIDE = 150   -- 0.16.0: a team box at least this wide shows a slot's status whole, a narrower one its short form

-- 0.16.0: fn(name, eventId) -> nil or { text, short, color }: a team slot's state on the event's Roster tab (RaidInvite.lua:
-- Bent, Invite elküldve, Offline ...), shown instead of the role
local slotStatus
function R.SetSlotStatus(fn) slotStatus = fn end

local function SlotButton(parent, name, onClick)
    local s = CreateFrame("Button", name, parent)
    s:SetHeight(SLOT_H)
    s.hl = ns.Tex(s, "BACKGROUND", C.horde, 0.45)
    s.hl:SetAllPoints()
    s.hl:Hide()
    s.name = ns.Font(s, "bold", 12, C.text)
    s.name:SetPoint("LEFT", 4, 0)
    s.name:SetPoint("RIGHT", -44, 0)
    s.role = ns.Font(s, "body", 11, C.sub, "RIGHT")
    s.role:SetPoint("RIGHT", -4, 0)
    s.status = ns.Font(s, "body", 11, C.sub, "RIGHT")
    s.status:SetPoint("RIGHT", -4, 0)
    s:SetScript("OnClick", function(self) if self.member and onClick then onClick(self.member) end end)
    -- 0.16.0: the whole status on hover (a narrow box shows its short form)
    s:SetScript("OnEnter", function(self) if self.st and self.member then W.Tip(self, { W.Plain(self.member), self.st.text }) end end)
    s:SetScript("OnLeave", function(self) if self.st then W.HideTip() end end)
    -- 0.16.0: the status (self.st) right of the name, instead of the role; whole, or short in a narrow team box
    function s:ShowStatus()
        local st = self.st
        self.name:ClearAllPoints()
        self.name:SetPoint("LEFT", 4, 0)
        if not st then
            self.status:SetText("")
            self.name:SetPoint("RIGHT", -44, 0)
            return
        end
        local parentBox = self:GetParent()
        self.status:SetText(parentBox and parentBox.narrow and st.short or st.text)
        self.status:SetTextColor(unpack(st.color or C.sub))
        self.name:SetPoint("RIGHT", self.status, "LEFT", -4, 0)
    end
    -- withStatus (0.16.0): ask slotStatus for the member's state (the event's Roster tab, a team slot)
    function s:Set(m, eventId, selected, withStatus)
        self.member = m and m.name or nil
        self.st = m and withStatus and slotStatus and slotStatus(m.name, eventId) or nil
        if not m then
            self.name:SetText("")
            self.role:SetText("")
            self.hl:Hide()
            self:ShowStatus()
            return
        end
        self.name:SetText(W.Plain(m.name))
        self.name:SetTextColor(ns.ClassColor((R.ClassOf(eventId, m.name))))
        self.role:SetText(self.st and "" or (L.short[m.role] or "?"))
        self.hl:SetShown(selected ~= nil and Norm(selected) == Norm(m.name))
        self:ShowStatus()
    end
    return s
end

-- name: the global name prefix of the slots (nil: none); onClick(name) when a member is clicked (nil: read only)
-- The teams and the reserve sit on a scroll child: a long reserve (up to MEMBERS_MAX) grows the reserve panel and the
-- mouse wheel scrolls the grid. g.status = true (0.16.0, the event's Roster tab): the team slots show slotStatus.
local function BuildGrid(parent, name, onClick)
    local g = CreateFrame("Frame", nil, parent)
    local scroll = CreateFrame("ScrollFrame", name and (name .. "Scroll") or nil, g)
    scroll:SetAllPoints()
    local content = CreateFrame("Frame", nil, scroll)
    content:SetSize(300, 10)
    scroll:SetScrollChild(content)
    g.scroll, g.content = scroll, content
    g.teams = {}
    for t = 1, R.TEAM_MAX do
        local box = W.Panel(content)
        box.title = ns.Font(box, "title", 13, C.bronze)
        box.title:SetPoint("TOPLEFT", 8, -6)
        box.title:SetText(format(L.team, t))
        box.count = ns.Font(box, "body", 11, C.muted, "RIGHT")
        box.count:SetPoint("TOPRIGHT", -8, -8)
        box.slots = {}
        for i = 1, R.TEAM_SIZE do
            local s = SlotButton(box, name and (name .. t .. "_" .. i) or nil, onClick)
            s:SetPoint("TOPLEFT", 4, -24 - (i - 1) * SLOT_H)
            s:SetPoint("TOPRIGHT", -4, -24 - (i - 1) * SLOT_H)
            box.slots[i] = s
        end
        box:SetHeight(BOX_H)
        if box.SetClipsChildren then box:SetClipsChildren(true) end
        g.teams[t] = box
    end
    local res = W.Panel(content, L.reserve)
    res.count = ns.Font(res, "body", 11, C.muted, "RIGHT")
    res.count:SetPoint("TOPRIGHT", -8, -10)
    res.slots = {}
    for i = 1, R.MEMBERS_MAX do   -- everyone may be in the reserve
        res.slots[i] = SlotButton(res, name and (name .. "0_" .. i) or nil, onClick)
    end
    res.rows = RES_ROWS
    res:SetHeight(30 + RES_ROWS * SLOT_H + 6)
    if res.SetClipsChildren then res:SetClipsChildren(true) end
    g.reserve = res
    -- 0.15.1: Lejelentkezett: who left after the roster's save (name, former place, status), read only; over the teams
    -- while there is anyone in it
    local gone = W.Panel(content, L.left)
    gone.count = ns.Font(gone, "body", 11, C.muted, "RIGHT")
    gone.count:SetPoint("TOPRIGHT", -8, -10)
    gone.rows, gone.n = {}, 0
    for i = 1, R.MEMBERS_MAX do
        local r = CreateFrame("Frame", name and (name .. "Left" .. i) or nil, gone)
        r:SetHeight(SLOT_H)
        r.info = ns.Font(r, "body", 11, C.sub, "RIGHT")
        r.info:SetPoint("RIGHT", -4, 0)
        r.name = ns.Font(r, "bold", 12, C.text)
        r.name:SetPoint("LEFT", 4, 0)
        r.name:SetPoint("RIGHT", r.info, "LEFT", -6, 0)
        r:Hide()
        gone.rows[i] = r
    end
    if gone.SetClipsChildren then gone:SetClipsChildren(true) end
    gone:Hide()
    g.left = gone
    -- 0.12.11: the A raid's and the B raid's heading (an event of 2 raids), with how many are in its teams
    g.heads = {}
    for i, letter in ipairs(R.RAIDS) do
        local head = CreateFrame("Frame", name and (name .. "Raid" .. letter) or nil, content)
        head:SetHeight(HEAD_H - 4)
        head.title = ns.Font(head, "title", 15, C.gold)
        head.title:SetPoint("LEFT", 4, 0)
        head.title:SetText(format(L.raidHead, letter))
        head.count = ns.Font(head, "body", 11, C.muted, "RIGHT")
        head.count:SetPoint("RIGHT", -8, 0)
        head:Hide()
        g.heads[i] = head
    end

    -- teams in rows of up to 4, the reserve under them (as many rows as it needs). Everything is anchored to the
    -- scroll child (never to the grid frame): only frames anchored to it move when the ScrollFrame scrolls.
    -- 0.12.11: split = the teams of one raid on an event of 2 raids (nil otherwise): the A raid's teams (1..split) and
    -- the B raid's (the rest) each in their own rows, under their heading
    function g:Place(teams, split)
        local cols = math.min(4, split or teams)
        local w = tonumber(self:GetWidth()) or 0
        content:SetWidth(math.max(1, w))
        local bw = cols > 0 and math.max(60, (w - (cols - 1) * 8) / cols) or w
        local groups = split and { { 1, math.min(split, teams) }, { split + 1, teams } } or { { 1, teams } }
        for _, box in ipairs(self.teams) do
            box:ClearAllPoints()
            box:Hide()
        end
        local y = 0
        -- 0.15.1: Lejelentkezett first, as many columns as fit, as many rows as it needs
        gone:ClearAllPoints()
        gone:SetShown(gone.n > 0)
        if gone.n > 0 then
            local lc = math.max(1, math.min(3, floor(w / LEFT_W)))
            local lw = math.max(60, (w - 8) / lc)
            for i, r in ipairs(gone.rows) do
                local col, row = (i - 1) % lc, floor((i - 1) / lc)
                r:ClearAllPoints()
                r:SetPoint("TOPLEFT", gone, "TOPLEFT", 4 + col * lw, -30 - row * SLOT_H)
                r:SetWidth(lw - 4)
                r:SetShown(i <= gone.n)
            end
            local h = 30 + math.ceil(gone.n / lc) * SLOT_H + 6
            gone:SetPoint("TOPLEFT", content, "TOPLEFT", 0, 0)
            gone:SetPoint("TOPRIGHT", content, "TOPRIGHT", 0, 0)
            gone:SetHeight(h)
            y = h + 8
        end
        for i, head in ipairs(self.heads) do
            head:ClearAllPoints()
            head:SetShown(split ~= nil and groups[i] ~= nil)
        end
        for i, grp in ipairs(groups) do
            local first, last = grp[1], grp[2]
            if split then
                local head = self.heads[i]
                head:SetPoint("TOPLEFT", content, "TOPLEFT", 0, -y)
                head:SetPoint("TOPRIGHT", content, "TOPRIGHT", 0, -y)
                y = y + HEAD_H
            end
            for t = first, last do
                local box = self.teams[t]
                local col, row = (t - first) % cols, floor((t - first) / cols)
                box:SetPoint("TOPLEFT", content, "TOPLEFT", col * (bw + 8), -y - row * (BOX_H + 8))
                box:SetWidth(bw)
                box:Show()
                box.narrow = bw < STATUS_WIDE
                for _, s in ipairs(box.slots) do s:ShowStatus() end
            end
            y = y + math.ceil(math.max(0, last - first + 1) / cols) * (BOX_H + 8)
        end
        local top = y
        res:ClearAllPoints()
        res:SetPoint("TOPLEFT", content, "TOPLEFT", 0, -top)
        res:SetPoint("TOPRIGHT", content, "TOPRIGHT", 0, -top)
        local sw = math.max(60, (w - 8) / RES_COLS)
        for i, s in ipairs(res.slots) do
            local col, row = (i - 1) % RES_COLS, floor((i - 1) / RES_COLS)
            s:ClearAllPoints()
            s:SetPoint("TOPLEFT", res, "TOPLEFT", 4 + col * sw, -30 - row * SLOT_H)
            s:SetWidth(sw - 4)
            s:SetShown(row < res.rows)
        end
        local resH = 30 + res.rows * SLOT_H + 6
        res:SetHeight(resH)
        content:SetHeight(top + resH)
        local max = math.max(0, top + resH - (tonumber(scroll:GetHeight()) or 0))
        if (tonumber(scroll:GetVerticalScroll()) or 0) > max then scroll:SetVerticalScroll(max) end
        self.placed, self.split = teams, split
    end
    g:SetScript("OnSizeChanged", function(self) if self.placed then self:Place(self.placed, self.split) end end)
    scroll:EnableMouseWheel(true)
    scroll:SetScript("OnMouseWheel", function(self, delta)
        local max = math.max(0, (tonumber(content:GetHeight()) or 0) - (tonumber(self:GetHeight()) or 0))
        local at = (tonumber(self:GetVerticalScroll()) or 0) - delta * 40
        self:SetVerticalScroll(math.max(0, math.min(max, at)))
    end)

    -- members: { [name] = "TANK:2" }; teams: how many to show (more when a member is in a higher one); split: the
    -- teams of one raid on an event of 2 raids (nil otherwise); left (0.15.1): R.Left's list, for Lejelentkezett
    function g:Draw(members, teams, eventId, selected, split, left)
        left = left or {}
        gone.n = math.min(#left, #gone.rows)
        local ev = Raid.Get("event", eventId)
        local ed_ = ev and type(ev.data) == "table" and ev.data or {}
        for i, r in ipairs(gone.rows) do
            local m = left[i]
            if m then
                r.name:SetText(W.Plain(m.name))
                r.name:SetTextColor(ns.ClassColor((R.ClassOf(eventId, m.name))))
                local place = m.team == 0 and L.reserve or R.TeamLabel(m.team, ed_.size, ed_.raids)
                r.info:SetText(format(L.leftPlace, place, L.leftStatus[m.status] or "?"))
                r.member = m.name
            else
                r.name:SetText("")
                r.info:SetText("")
                r.member = nil
            end
        end
        gone.count:SetText(tostring(#left))
        local list = R.Members(members)
        for _, m in ipairs(list) do if m.team > teams then teams = m.team end end
        local byTeam = {}
        for _, m in ipairs(list) do
            byTeam[m.team] = byTeam[m.team] or {}
            table.insert(byTeam[m.team], m)
        end
        res.rows = math.max(RES_ROWS, math.ceil(#(byTeam[0] or {}) / RES_COLS))
        self:Place(teams, split)
        local inRaid = { 0, 0 }
        for t, box in ipairs(self.teams) do
            local in_ = byTeam[t] or {}
            for i, s in ipairs(box.slots) do s:Set(in_[i], eventId, selected, self.status) end
            box.count:SetText(format("%d/%d", #in_, R.TEAM_SIZE))
            -- on an event of 2 raids a team is named by its number in its raid
            local raid = split and (t > split and 2 or 1)
            box.title:SetText(format(L.team, raid == 2 and t - split or t))
            if raid then inRaid[raid] = inRaid[raid] + #in_ end
        end
        for i, head in ipairs(self.heads) do
            head.count:SetText(split and format(L.raidCount, inRaid[i], split * R.TEAM_SIZE) or "")
        end
        local reserve = byTeam[0] or {}
        for i, s in ipairs(res.slots) do s:Set(reserve[i], eventId, selected) end
        res.count:SetText(#reserve > #res.slots and format("%d (+%d)", #reserve, #reserve - #res.slots) or tostring(#reserve))
        self.list = list
    end
    return g
end
R.BuildGrid = BuildGrid

---------------------------------------------------------------------------
-- The event's Roster tab: officers put signups or any guild member in a team or the reserve and save it at once
---------------------------------------------------------------------------
local SIDE_W, CAND_ROWS, CAND_H = 196, 10, 20
local TOOLS_H, EXTRA_H = 70, 30   -- the officers' tools under the grid; 0.16.0: and the row over them (R.AddToolsHook)

-- 0.16.0: more on the officers' tools: hook = { build(tools, panel), draw(tools, panel, ev, ed) }. build puts its
-- controls on tools.extra, a row over the tools right of Jelentkezők (shown only to officers, as the tools); draw runs
-- at the end of every officer Draw. RaidInvite.lua adds the invite buttons with it.
local toolsHooks = {}
function R.AddToolsHook(hook) toolsHooks[#toolsHooks + 1] = hook end

local function Candidates(eventId, members)
    local list = {}
    for _, rec in ipairs(S and S.ForEvent(eventId) or {}) do
        local d = rec.data
        if (d.status == "Attending" or d.status == "Tentative") and not R.Find(members, d.player) then
            list[#list + 1] = d
        end
    end
    return list
end

local function BuildTab(panel)
    -- placed (0.15.1): when a member was put on the roster in this edit (Raid.Now(), by name); baseTs: the loaded
    -- record's ts (the members from the record left when they left after it)
    local ed = { members = {}, placed = {} }
    panel.ed = ed

    panel.state = ns.Font(panel, "bold", 12, C.sub)
    panel.state:SetPoint("TOPLEFT", 4, -2)
    panel.state:SetPoint("TOPRIGHT", -4, -2)

    -- left (officers): the signups not on the roster yet, and a name to add
    local side = W.Panel(panel, L.candidates)
    side:SetPoint("TOPLEFT", 0, -22)
    side:SetWidth(SIDE_W)
    panel.side = side
    side.rows = {}
    for i = 1, CAND_ROWS do
        local r = CreateFrame("Button", "KodoTimesRaidRosterCand" .. i, side)
        r:SetHeight(CAND_H)
        r:SetPoint("TOPLEFT", 6, -32 - (i - 1) * CAND_H)
        r:SetPoint("TOPRIGHT", -6, -32 - (i - 1) * CAND_H)
        r.hl = ns.Tex(r, "BACKGROUND", C.horde, 0.45)
        r.hl:SetAllPoints()
        r.hl:Hide()
        r.name = ns.Font(r, "bold", 12, C.text)
        r.name:SetPoint("LEFT", 4, 0)
        r.name:SetPoint("RIGHT", -62, 0)
        r.info = ns.Font(r, "body", 11, C.sub, "RIGHT")
        r.info:SetPoint("RIGHT", -4, 0)
        r:SetScript("OnClick", function(self) if self.player then panel:Select(self.player, self.role) end end)
        r:Hide()
        side.rows[i] = r
    end
    side.empty = ns.Font(side, "body", 12, C.muted)
    side.empty:SetPoint("TOPLEFT", 10, -36)
    side.empty:SetPoint("RIGHT", -10, 0)
    side.empty:SetWordWrap(true)
    side.empty:SetText(L.noCandidates)
    side.more = ns.Font(side, "body", 11, C.muted)
    side.more:SetPoint("TOPLEFT", 10, -36 - CAND_ROWS * CAND_H)
    side.offset = 0
    side:EnableMouseWheel(true)
    side:SetScript("OnMouseWheel", function(self, delta)
        self.offset = self.offset - (delta > 0 and 3 or -3)
        panel:Draw()
    end)
    local nameLabel = ns.Font(side, "label", 12, C.goldSoft)
    nameLabel:SetPoint("BOTTOMLEFT", 10, 44)
    nameLabel:SetText(L.name)
    local edit = W.Edit(side, "KodoTimesRaidRosterName", SIDE_W - 20, 24)
    edit:SetPoint("BOTTOMLEFT", 10, 12)
    edit:SetMaxLetters(48)
    edit:SetPoint("RIGHT", side, "RIGHT", -92, 0)
    local add = W.Button(side, L.add, 76, 24, "KodoTimesRaidRosterAdd")
    add:SetPoint("BOTTOMRIGHT", -10, 12)
    add:SetScript("OnClick", function() panel:AddByName(edit:GetText() or "") end)
    edit:SetScript("OnEnterPressed", function(self) self:ClearFocus(); panel:AddByName(self:GetText() or "") end)
    -- 0.12.9: the guild members matching the typed name, under the field (4 rows: the window ends soon below it); a
    -- pick only fills the name, Felvétel (or Enter) still adds it
    W.Suggest(edit, R.SuggestMembers, nil, { rows = 4, name = "KodoTimesRaidRosterNameSuggest" })
    panel.nameEdit, panel.addButton = edit, add

    -- bottom (officers): the selected player's role and team, remove, save
    local tools = CreateFrame("Frame", nil, panel)
    tools:SetPoint("BOTTOMLEFT"); tools:SetPoint("BOTTOMRIGHT"); tools:SetHeight(64)
    panel.tools = tools
    tools.sel = ns.Font(tools, "bold", 12, C.text)
    tools.sel:SetPoint("TOPLEFT", 4, -8)
    tools.sel:SetWidth(150)
    tools.roles = {}
    local prev
    for _, r in ipairs(R.ROLES) do
        local b = W.Button(tools, L.roles[r], 74, 26, "KodoTimesRaidRosterRole_" .. r)
        if prev then b:SetPoint("LEFT", prev, "RIGHT", 6, 0) else b:SetPoint("TOPLEFT", 160, -2) end
        b:SetScript("OnClick", function() panel:SetRole(r) end)
        tools.roles[r] = b
        prev = b
    end
    local remove = W.Button(tools, L.remove, 100, 26, "KodoTimesRaidRosterRemove", C.hordeDeep)
    remove:SetPoint("LEFT", prev, "RIGHT", 10, 0)
    -- 0.15.0: the event's roles only (no Tank on a battleground event), Eltávolítás right after the last
    function tools:PlaceRoles(bg)
        local last
        for _, r in ipairs(R.ROLES) do
            local b = self.roles[r]
            local on = not (bg and r == "TANK")
            b:SetShown(on)
            if on then
                b:ClearAllPoints()
                if last then b:SetPoint("LEFT", last, "RIGHT", 6, 0) else b:SetPoint("TOPLEFT", 160, -2) end
                last = b
            end
        end
        self.remove:ClearAllPoints()
        self.remove:SetPoint("LEFT", last, "RIGHT", 10, 0)
    end
    remove:SetScript("OnClick", function() panel:Remove() end)
    tools.remove = remove
    tools.teams = {}
    for t = 0, R.TEAM_MAX do
        local b = W.Button(tools, t == 0 and L.reserve or tostring(t), t == 0 and 76 or 30, 26, "KodoTimesRaidRosterTeam_" .. t)
        if t == 1 then b:SetPoint("BOTTOMLEFT", 4, 2) end
        b.tip = { t == 0 and L.reserve or format(L.team, t) }
        b:SetScript("OnClick", function() panel:Put(t) end)
        tools.teams[t] = b
    end
    local save = W.Button(tools, L.save, 90, 26, "KodoTimesRaidRosterSave", C.horde)
    save:SetPoint("BOTTOMRIGHT", -16, 2)   -- 0.12.8: clear of the window's resize grip
    save:SetScript("OnClick", function() panel:Save() end)
    local revert = W.Button(tools, L.revert, 80, 26, "KodoTimesRaidRosterRevert")
    revert:SetPoint("RIGHT", save, "LEFT", -6, 0)
    revert:SetScript("OnClick", function() panel:Reset(true) end)
    tools.save, tools.revert = save, revert
    -- 0.16.0: the row over the tools, right of Jelentkezők, for the hooks' controls (72-98 px over the tab's bottom:
    -- the grid ends at TOOLS_H + EXTRA_H)
    local extra = CreateFrame("Frame", nil, tools)
    extra:SetPoint("BOTTOMLEFT", tools, "TOPLEFT", SIDE_W + 10, 8)
    extra:SetPoint("BOTTOMRIGHT", tools, "TOPRIGHT", -16, 8)
    extra:SetHeight(26)
    tools.extra = extra

    panel.grid = BuildGrid(panel, "KodoTimesRaidRosterSlot", function(n) panel:Select(n) end)
    panel.grid.status = true
    for _, hook in ipairs(toolsHooks) do if hook.build then hook.build(tools, panel) end end

    function panel:Message(text, color) ed.msg, ed.msgColor = text, color end

    -- 0.15.1: those who left drop out of the edit: a member from the record when they left after its save, one put
    -- on the roster in this edit when they left after that. Not a change of its own: the next Mentés leaves them out.
    function panel:Prune()
        for name in pairs(ed.members) do
            if R.LeftSince(ed.eventId, name, ed.placed[name] or ed.baseTs) then
                ed.members[name], ed.placed[name] = nil, nil
                if ed.sel and Norm(ed.sel) == Norm(name) then ed.sel = nil end
            end
        end
    end

    -- start again from the record (keep: the selection stays)
    function panel:Reset(keepSel)
        local rec = R.Get(ed.eventId)
        ed.members = rec and Raid.Copy(rec.data.members) or {}
        ed.base = rec and rec.v or nil
        ed.baseTs = rec and tonumber(rec.ts) or 0
        ed.placed = {}
        ed.stamp = ed.eventId .. "@" .. (rec and rec.v or 0)
        ed.dirty = false
        if not keepSel then ed.sel, ed.role = nil, nil end
        ed.msg = nil
        self:Draw()
    end

    function panel:Select(name, role)
        if not Raid.CanOfficer() then return end   -- members only look
        ed.sel = name
        local key = R.Find(ed.members, name)
        local placedRole = key and R.Parse(ed.members[key])
        ed.role = placedRole or role or ed.role or "DPS"
        -- 0.15.0: no Tank on a battleground event (a signup or roster from before it became one)
        if ed.role == "TANK" and ed.ev and Raid.IsBG(ed.ev.data) and not placedRole then ed.role = "DPS" end
        ed.msg = nil
        self:Draw()
    end

    function panel:SetRole(r)
        ed.role = r
        local key = ed.sel and R.Find(ed.members, ed.sel)
        if key then
            local _, team = R.Parse(ed.members[key])
            ed.members[key] = R.Value(r, team or 0)
            ed.dirty = true
        end
        self:Draw()
    end

    -- put the selected player in team t (0: the reserve)
    function panel:Put(t)
        if not ed.sel then self:Message(L.noSelection, C.kill); return self:Draw() end
        local key = R.Find(ed.members, ed.sel) or ed.sel
        if t > 0 then
            local n = 0
            for name, v in pairs(ed.members) do
                local _, team = R.Parse(v)
                if team == t and name ~= key then n = n + 1 end
            end
            if n >= R.TEAM_SIZE then self:Message(format(L.teamFull, R.TEAM_SIZE), C.kill); return self:Draw() end
        end
        ed.members[key] = R.Value(ed.role or "DPS", t)
        ed.placed[key] = Raid.Now()
        ed.sel, ed.dirty, ed.msg = key, true, nil
        self:Draw()
    end

    function panel:Remove()
        local key = ed.sel and R.Find(ed.members, ed.sel)
        if key then
            ed.members[key], ed.placed[key] = nil, nil
            ed.dirty = true
        end
        ed.sel, ed.msg = nil, nil
        self:Draw()
    end

    -- any guild member by name, signed up or not: into the reserve, selected, so a team button puts them in a team
    function panel:AddByName(text)
        text = Raid.Trim(text)
        if text == "" then self:Message(L.typeName, C.kill); return self:Draw() end
        local name = R.ResolveMember(text)
        if not name then self:Message(format(L.notMember, W.Plain(text)), C.kill); return self:Draw() end
        local key = R.Find(ed.members, name)
        if key then
            self:Select(key)
            self:Message(format(L.already, W.Plain(key)), C.loot)
            return self:Draw()
        end
        local count = 0
        for _ in pairs(ed.members) do count = count + 1 end
        if count >= R.MEMBERS_MAX then self:Message(format(L.tooMany, R.MEMBERS_MAX), C.kill); return self:Draw() end
        local sg = S and Raid.Get("signup", S.Id(ed.eventId, name))
        local role = (sg and sg.data.role) or "DPS"
        if role == "TANK" and ed.ev and Raid.IsBG(ed.ev.data) then role = "DPS" end   -- 0.15.0
        ed.members[name] = R.Value(role, 0)
        ed.placed[name] = Raid.Now()
        ed.sel, ed.dirty = name, true
        self.nameEdit:SetText("")
        self:Select(name)
    end

    function panel:Save()
        self:Prune()   -- 0.15.1: who left since the last Draw stays out too
        local rec, errs = R.Save(ed.eventId, ed.members, ed.base)
        if not rec then
            local msg
            for _, m in pairs(errs or {}) do msg = m end
            self:Message(msg or "?", C.kill)
            return self:Draw()
        end
        ed.base, ed.stamp, ed.dirty = rec.v, ed.eventId .. "@" .. rec.v, false
        ed.baseTs, ed.placed = tonumber(rec.ts) or 0, {}
        self:Message(L.saved, C.green)
        UI.Refresh()
    end

    function panel:Draw()
        local ev = ed.ev
        if not ev then return end
        local officer = Raid.CanOfficer()
        local rec = R.Get(ev.id)
        local teams = R.Teams(ev.data.size, ev.data.raids)
        local split = Raid.RaidCount(ev.data) == 2 and R.PerRaid(ev.data.size) or nil
        side:SetShown(officer)
        tools:SetShown(officer)
        if not officer then self.nameEdit.suggest:Close() end
        local grid = self.grid
        grid:ClearAllPoints()
        grid:SetPoint("TOPLEFT", self, "TOPLEFT", officer and SIDE_W + 10 or 0, -22)
        local bottom = TOOLS_H + (#toolsHooks > 0 and EXTRA_H or 0)
        grid:SetPoint("BOTTOMRIGHT", self, "BOTTOMRIGHT", 0, officer and bottom or 0)
        side:ClearAllPoints()
        side:SetPoint("TOPLEFT", 0, -22)
        side:SetPoint("BOTTOMLEFT", 0, TOOLS_H)
        side:SetWidth(SIDE_W)
        local left = R.Left(rec)
        if officer then
            self:Prune()
            grid:Draw(ed.members, teams, ev.id, ed.sel, split, left)
            -- the signups not on the roster yet
            local cands = Candidates(ev.id, ed.members)
            side.offset = math.max(0, math.min(side.offset, #cands - CAND_ROWS))
            for i, r in ipairs(side.rows) do
                local d = cands[side.offset + i]
                r.player, r.role = d and d.player or nil, d and d.role or nil
                if d then
                    r.name:SetText(W.Plain(d.player))
                    r.name:SetTextColor(ns.ClassColor(d.class))
                    r.info:SetText((L.short[d.role] or "?") .. " · " .. (L.status[d.status] or "?"))
                    r.hl:SetShown(ed.sel ~= nil and Norm(ed.sel) == Norm(d.player))
                    r:Show()
                else
                    r:Hide()
                end
            end
            side.empty:SetShown(#cands == 0)
            side.more:SetText(#cands > CAND_ROWS and format(L.more, side.offset + 1, side.offset + CAND_ROWS, #cands) or "")
            local selKey = ed.sel and R.Find(ed.members, ed.sel)
            local selTeam
            if selKey then selTeam = select(2, R.Parse(ed.members[selKey])) end
            tools.sel:SetText(ed.sel and format(L.selected, W.Plain(ed.sel)) or L.noSelection)
            tools:PlaceRoles(Raid.IsBG(ev.data))
            for r, b in pairs(tools.roles) do b:SetActive(ed.sel ~= nil and ed.role == r) end
            for t, b in pairs(tools.teams) do
                b:SetShown(t <= teams)
                if t > 0 and t <= teams then
                    -- 0.12.11: A1..B4 on an event of 2 raids, else 1..8
                    b:SetLabel(R.TeamButton(t, ev.data.size, ev.data.raids))
                    b.tip = { R.TeamLabel(t, ev.data.size, ev.data.raids) }
                    b:ClearAllPoints()
                    if t == 1 then b:SetPoint("BOTTOMLEFT", 4, 2)
                    else b:SetPoint("LEFT", tools.teams[t - 1], "RIGHT", 4, 0) end
                end
                b:SetActive(selTeam == t)
                if ed.sel then b:Enable() else b:Disable() end
                b:SetAlpha(ed.sel and 1 or 0.45)
            end
            tools.teams[0]:ClearAllPoints()
            tools.teams[0]:SetPoint("LEFT", tools.teams[teams], "RIGHT", 10, 0)
            if selKey then tools.remove:Enable() else tools.remove:Disable() end
            tools.remove:SetAlpha(selKey and 1 or 0.45)
            -- 0.15.1: Mentés also takes those who left off the record, with nothing else changed
            local canSave = ed.dirty or R.HasLeft(rec)
            if canSave then tools.save:Enable() else tools.save:Disable() end
            tools.save:SetAlpha(canSave and 1 or 0.45)
            tools.revert:SetShown(ed.dirty and true or false)
            local msg, color = ed.msg, ed.msgColor
            if not msg and ed.dirty then msg, color = L.dirty, C.loot end
            if not msg and canSave then msg, color = L.leftSave, C.loot end
            self.state:SetText(msg or "")
            self.state:SetTextColor(unpack(color or C.sub))
            for _, hook in ipairs(toolsHooks) do if hook.draw then hook.draw(tools, self, ev, ed) end end
        else
            grid:Draw(R.Current(rec), teams, ev.id, nil, split, left)
            self.state:SetText(rec and L.readOnly or L.empty)
            self.state:SetTextColor(unpack(C.sub))
        end
    end
end

local function ShowTab(panel, ev)
    local ed = panel.ed
    local rec = R.Get(ev.id)
    local stamp = ev.id .. "@" .. (rec and rec.v or 0)
    ed.ev = ev
    -- a new event, or a new version from the guild while nothing is being edited: start from the record
    if ed.eventId ~= ev.id then
        ed.eventId = ev.id
        panel.side.offset = 0
        panel:Reset(false)
    elseif ed.stamp ~= stamp and not ed.dirty then
        panel:Reset(true)
    else
        panel:Draw()
    end
end

local function TabTitle(ev)
    local sum = R.Summary(ev)
    return format(L.tab, sum and sum.have or 0, Raid.TotalSize(ev.data))
end

UI.RegisterTab("event", { id = "roster", label = format(L.tab, 0, 0), order = 30, title = TabTitle,
    icon = UI.ICONS.rosterTab, build = BuildTab, show = ShowTab })

---------------------------------------------------------------------------
-- The Roster main tab: the selected event's (or the next published one's) teams and reserve, read only
---------------------------------------------------------------------------
local function BuildMain(panel)
    local head = W.Panel(panel)
    head:SetPoint("TOPLEFT"); head:SetPoint("TOPRIGHT"); head:SetHeight(64)
    head.icon = W.Icon(head, 40, nil)
    head.icon:SetPoint("LEFT", 12, 0)
    head.name = ns.Font(head, "title", 18, C.text)
    head.name:SetPoint("TOPLEFT", head.icon, "TOPRIGHT", 10, -2)
    head.name:SetPoint("RIGHT", -12, 0)
    head.count = ns.Font(head, "body", 13, C.sub)
    head.count:SetPoint("BOTTOMLEFT", head.icon, "BOTTOMRIGHT", 10, 2)
    panel.head = head
    panel.empty = ns.Font(panel, "body", 15, C.muted, "CENTER")
    panel.empty:SetPoint("CENTER")
    panel.note = ns.Font(panel, "body", 13, C.muted)
    panel.note:SetPoint("TOPLEFT", head, "BOTTOMLEFT", 4, -8)
    panel.grid = BuildGrid(panel, "KodoTimesRaidRosterView", nil)
    panel.grid:SetPoint("TOPLEFT", head, "BOTTOMLEFT", 0, -10)
    panel.grid:SetPoint("BOTTOMRIGHT")
end

-- the event shown: the one selected under Raidek, else the next published upcoming one
function R.MainEvent()
    local ev = UI.SelectedEvent()
    if ev then return ev end
    for _, rec in ipairs(UI.Upcoming()) do
        if rec.data.status ~= "Draft" then return rec end
    end
    return nil
end

local function ShowMain(panel)
    local ev = Raid.Bucket() and R.MainEvent() or nil
    panel.ev = ev
    panel.head:SetShown(ev ~= nil)
    panel.grid:SetShown(ev ~= nil)
    panel.empty:SetShown(ev == nil)
    if not ev then
        panel.empty:SetText(L.noEvents)
        panel.note:SetText("")
        return
    end
    local d = ev.data
    local r = ns.RaidCatalog.Get(d.raid) or {}
    panel.head.icon:SetTexture(r.icon)
    panel.head.name:SetText(format(L.mainHead, W.Plain(d.name), UI.FormatWhen(d.start)))
    local rec = R.Get(ev.id)
    local sum = R.Summary(ev)
    if sum and sum.raids then
        panel.head.count:SetText(format(L.mainCountRaids, sum.have, sum.size, sum.raids.A.have, sum.raids.B.have, sum.reserve))
    else
        panel.head.count:SetText(format(L.mainCount, sum and sum.have or 0, Raid.TotalSize(d), sum and sum.reserve or 0))
    end
    panel.note:SetText(rec and "" or L.empty)
    panel.grid:ClearAllPoints()
    panel.grid:SetPoint("TOPLEFT", panel.head, "BOTTOMLEFT", 0, rec and -10 or -30)
    panel.grid:SetPoint("BOTTOMRIGHT")
    panel.grid:Draw(R.Current(rec), R.Teams(d.size, d.raids), ev.id, nil,
        Raid.RaidCount(d) == 2 and R.PerRaid(d.size) or nil, R.Left(rec))
end

UI.RegisterTab("main", { id = "roster", label = L.mainTab, order = 20, icon = UI.ICONS.roster, build = BuildMain,
    show = ShowMain })
