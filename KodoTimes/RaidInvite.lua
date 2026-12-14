-- Kodo Times - Raid Management invites (0.16.0): an officer invites the event's saved roster into the game's group from
-- the event's Roster tab
--
-- Invite: the selected player. Mass invite (on an event of 2 raids "A raid invite" and "B raid invite", each its own
-- raid's teams): every team member (never the reserve) of the saved roster (R.Current: those who left are not on it)
-- who is online, not in the group yet and not invited in this session. Officers only (Raid.CanOfficer, as events), and
-- only while ungrouped or the group's leader or assistant; greyed out (with the reason on hover) while the roster has
-- unsaved changes, without a saved roster (mass invite), or when the game has no invite call for addons.
-- At most 5 in a party (ourselves and the invites still open counted): once a second player is in, a group that needs
-- more is turned into a raid (once), then the rest go, GAP seconds apart. The team slots show each player's state
-- (Bent, Invite elküldve, Offline, or the game's refusal from its system message) once the officer has invited for
-- that event. Nothing here is saved, synced or written to chat: the roster and signup records do not change.
local ADDON_NAME, ns = ...
local C = ns.C
local format = string.format
local Raid, UI, R = ns.Raid, ns.RaidUI, ns.RaidRoster
local W = UI.Widgets

local I = { PARTY_MAX = 5, RAID_MAX = 40, GAP = 0.2, OPEN = 120, RETRY = 5 }
ns.RaidInvite = I

local L = {
    invite = "Invite", mass = "Mass invite", massRaid = "%s raid invite",
    inviteTip = "Meghívod a csoportodba: %s.",
    massTip = "Meghívod a mentett roster csapatainak online tagjait (a tartalékot nem), akik még nincsenek a csoportban "
        .. "és ebben a munkamenetben nem kaptak invite-ot. 5 fő fölött a csoport raiddé alakul.",
    massRaidTip = "Meghívod a(z) %s raid csapatainak online tagjait (a tartalékot nem), akik még nincsenek a csoportban "
        .. "és ebben a munkamenetben nem kaptak invite-ot. A két raidet két officer vezeti, mindegyik a saját csoportjába hív.",
    noApi = "A játék nem engedi, hogy az addon meghívjon: hívd meg kézzel (/invite).",
    notOfficer = "Csak officer hívhat meg.",
    notLead = "Csoportban vagy, de nem te vagy a vezetője vagy a segédje: csak ők hívhatnak meg.",
    dirty = "Mentsd el előbb a rostert",
    noRoster = "Még nincs mentett roster.",
    noSelection = "Válassz egy játékost a csapatokból.",
    notOnRoster = "%s nincs a mentett rosteren.",
    reserve = "%s tartalék: a tartalékot nem hívjuk meg.",
    me = "Ez te vagy.",
    offline = "%s offline.",
    inGroup = "%s már a csoportban van.",
    nobody = "Nincs kit meghívni: mindenki a csoportban van, offline vagy már kapott invite-ot.",
    queued = "Invite: %d fő.",
    group = "Bent", sent = "Invite elküldve", offlineState = "Offline",
    short = { group = "Bent", sent = "Inv.", offline = "Off", refused = "Nem" },
    refused = { declined = "Elutasította", busy = "Más csoportban van", notFound = "Nem található", ignoring = "Ignorál" },
}
I.L = L

-- the game's system messages of a refused invite (their global strings, so any client language): kind by global
local REFUSALS = { { "ERR_DECLINE_GROUP_S", "declined" }, { "ERR_ALREADY_IN_GROUP_S", "busy" },
                   { "ERR_BAD_PLAYER_NAME_S", "notFound" }, { "ERR_IGNORING_YOU_S", "ignoring" } }

local function Norm(name) return (tostring(name or ""):gsub("%-[^%s]*$", ""):lower()) end

---------------------------------------------------------------------------
-- The game's calls, looked up when used (C_PartyInfo first, the old globals else)
---------------------------------------------------------------------------
local function InviteFn()
    if type(C_PartyInfo) == "table" and type(C_PartyInfo.InviteUnit) == "function" then return C_PartyInfo.InviteUnit end
    if type(InviteUnit) == "function" then return InviteUnit end
    return nil
end
local function ConvertFn()
    if type(C_PartyInfo) == "table" and type(C_PartyInfo.ConvertToRaid) == "function" then return C_PartyInfo.ConvertToRaid end
    if type(ConvertToRaid) == "function" then return ConvertToRaid end
    return nil
end

-- how many are in our group (ourselves too); 0 ungrouped
local function Size()
    if GetNumGroupMembers then return tonumber((GetNumGroupMembers())) or 0 end
    local raid = GetNumRaidMembers and tonumber((GetNumRaidMembers())) or 0
    if raid > 0 then return raid end
    local party = GetNumPartyMembers and tonumber((GetNumPartyMembers())) or 0
    return party > 0 and party + 1 or 0
end
local function InRaid()
    if IsInRaid then return IsInRaid() and true or false end
    return (GetNumRaidMembers and tonumber((GetNumRaidMembers())) or 0) > 0
end
local function Leads()
    if UnitIsGroupLeader then
        return (UnitIsGroupLeader("player") or (UnitIsGroupAssistant and UnitIsGroupAssistant("player"))) and true or false
    end
    return ((IsRaidLeader and IsRaidLeader()) or (IsRaidOfficer and IsRaidOfficer()) or (IsPartyLeader and IsPartyLeader()))
        and true or false
end
local function IsLeader()
    if UnitIsGroupLeader then return UnitIsGroupLeader("player") and true or false end
    return ((IsRaidLeader and IsRaidLeader()) or (IsPartyLeader and IsPartyLeader())) and true or false
end

-- the names in our group (Norm), from the unit tokens; cached until the group changes or time moves on
local groupCache, groupAt
local function Group()
    local t = GetTime and GetTime() or 0
    if groupCache and groupAt == t then return groupCache end
    local set, n = {}, Size()
    if n > 0 and UnitName then
        local raid = InRaid()
        for i = 1, raid and n or 4 do
            local name = UnitName(raid and ("raid" .. i) or ("party" .. i))
            if type(name) == "string" and name ~= "" then set[Norm(name)] = true end
        end
    end
    groupCache, groupAt = set, t
    return set
end
local function InGroup(name)
    if Raid.IsMe(name) then return Size() > 0 end
    return Group()[Norm(name)] == true
end

-- the name the invite call gets: the roster's (realm dropped; a two-part name with its space). One place to change if
-- the game wants another form.
function I.NameFor(name) return name end

---------------------------------------------------------------------------
-- Rules
---------------------------------------------------------------------------
-- may we invite at all: true, or false and why (Hungarian)
function I.CanInvite()
    if not InviteFn() then return false, L.noApi end
    if not Raid.CanOfficer() then return false, L.notOfficer end
    if Size() > 0 and not Leads() then return false, L.notLead end
    return true
end

-- this session's invites, by Norm(name): { name, at = GetTime(), refused = kind }; the events invited for (the slots
-- show the states only there); the queue of names still to invite ({ name, force }, force: the Invite button's)
local sent, active, queue = {}, {}, {}
local scheduled, converted = false, false   -- scheduled: the next invite's timer runs
local panelRef

-- an invite still waiting for an answer (it holds a place in the group)
local function Open(k, s)
    return not s.refused and not Group()[k] and ((GetTime and GetTime() or 0) - s.at) < I.OPEN
end
local function OpenCount()
    local n = 0
    for k, s in pairs(sent) do if Open(k, s) then n = n + 1 end end
    return n
end

local function Queued(name)
    local k = Norm(name)
    for _, q in ipairs(queue) do if Norm(q.name) == k then return true end end
    return false
end

-- would mass invite take this team member: not us, online, not in the group, not invited (or queued) this session
local function Wanted(name)
    return not Raid.IsMe(name) and R.MemberOnline(name) == true and not InGroup(name) and not sent[Norm(name)]
        and not Queued(name)
end

local function EventData(eventId)
    local ev = Raid.Get("event", eventId)
    return ev and type(ev.data) == "table" and ev.data or {}
end

-- the names mass invite would invite now on this event: the saved roster's team members (raid: "A" or "B", that
-- raid's teams only), in the roster's order
function I.Targets(eventId, raid)
    local rec = R.Get(eventId)
    local out = {}
    if not rec then return out end
    local d = EventData(eventId)
    for _, m in ipairs(R.Members(R.Current(rec))) do
        if m.team > 0 and (raid == nil or R.TeamPlace(m.team, d.size, d.raids) == raid) and Wanted(m.name) then
            out[#out + 1] = m.name
        end
    end
    return out
end

-- why the Invite button cannot invite name on this event's saved roster (nil: it can)
local function OneBlocked(eventId, name)
    if not name then return L.noSelection end
    local rec = R.Get(eventId)
    local key = rec and R.Find(R.Current(rec), name)
    if not key then return format(L.notOnRoster, W.Plain(name)) end
    local _, team = R.Parse(R.Current(rec)[key])
    if team == 0 then return format(L.reserve, W.Plain(key)) end
    if Raid.IsMe(key) then return L.me end
    if InGroup(key) then return format(L.inGroup, W.Plain(key)) end
    if R.MemberOnline(key) ~= true then return format(L.offline, W.Plain(key)) end
    return nil
end

---------------------------------------------------------------------------
-- Inviting
---------------------------------------------------------------------------
local function Redraw()
    if panelRef and panelRef.ed and panelRef.ed.ev and (not panelRef.IsVisible or panelRef:IsVisible()) then
        panelRef:Draw()
    end
end

local Pump
-- the next invite GAP seconds on (at once without C_Timer)
local function Later()
    if scheduled then return end
    if C_Timer and C_Timer.After then
        scheduled = true
        C_Timer.After(I.GAP, function()
            scheduled = false
            Pump()
        end)
    else
        Pump()
    end
end
-- a look again RETRY seconds on, while the group is full of open invites (one may run out unanswered)
local retrying = false
local function Retry()
    if retrying or not (C_Timer and C_Timer.After) then return end
    retrying = true
    C_Timer.After(I.RETRY, function()
        retrying = false
        if not scheduled then Pump() end
    end)
end

local function Send(name)
    local fn = InviteFn()
    if not fn then return end
    sent[Norm(name)] = { name = name, at = GetTime and GetTime() or 0 }
    pcall(fn, I.NameFor(name))
end

-- one invite from the queue, then the next GAP seconds later; waits (for the group to change) while it is full
Pump = function()
    if #queue == 0 then return end
    if not I.CanInvite() then
        queue = {}
        return Redraw()
    end
    groupCache = nil
    -- who joined, went offline or was invited meanwhile comes off the queue
    local i = 1
    while queue[i] do
        local q = queue[i]
        local k = Norm(q.name)
        if Raid.IsMe(q.name) or InGroup(q.name) or R.MemberOnline(q.name) ~= true or (sent[k] and not q.force) then
            table.remove(queue, i)
        else
            i = i + 1
        end
    end
    if #queue == 0 then return Redraw() end
    local n, open = math.max(1, Size()), OpenCount()
    local raid = InRaid() or converted
    -- a party that cannot hold everyone becomes a raid once a second player is in (only its leader can do that)
    if not raid and n >= 2 and n + open + #queue > I.PARTY_MAX and IsLeader() then
        local fn = ConvertFn()
        if fn then
            pcall(fn)
            converted, raid = true, true
        end
    end
    if (raid and I.RAID_MAX or I.PARTY_MAX) - n - open <= 0 then
        -- full: the group changing (or an answer) pumps again; an open invite may also run out unanswered
        if open > 0 then Retry() else queue = {} end
        return Redraw()
    end
    local q = table.remove(queue, 1)
    Send(q.name)
    Redraw()
    if #queue > 0 then Later() end
end

local function Kick() if not scheduled then Pump() end end

-- the Invite button: the selected player (again, even if invited before)
function I.InviteOne(eventId, name)
    local ok = I.CanInvite()
    if not ok or OneBlocked(eventId, name) then return false end
    active[eventId] = true
    table.insert(queue, 1, { name = R.Find(R.Current(R.Get(eventId)), name) or name, force = true })
    Kick()
    return true
end

-- mass invite (raid: "A" or "B" on an event of 2 raids): how many were queued
function I.Mass(eventId, raid)
    if not I.CanInvite() then return 0 end
    local list = I.Targets(eventId, raid)
    active[eventId] = true
    for _, name in ipairs(list) do queue[#queue + 1] = { name = name } end
    Kick()
    return #list
end

-- a team slot's state on the event's Roster tab, once the officer has invited for it
function I.State(name, eventId)
    if not active[eventId] or not Raid.CanOfficer() then return nil end
    if InGroup(name) then return { text = L.group, short = L.short.group, color = C.green } end
    if R.MemberOnline(name) == false then return { text = L.offlineState, short = L.short.offline, color = C.muted } end
    local s = sent[Norm(name)]
    if s and s.refused then return { text = L.refused[s.refused], short = L.short.refused, color = C.kill } end
    if s then return { text = L.sent, short = L.short.sent, color = C.gold } end
    return nil
end
R.SetSlotStatus(I.State)

-- a system message: a refusal of one of our invites ("%s declines your group invitation." ...) marks that player
local patterns
local function Patterns()
    if patterns then return patterns end
    local list = {}
    for _, r in ipairs(REFUSALS) do
        local s = _G[r[1]]
        if type(s) == "string" and s:find("%%%d*%$?s") then
            local p = s:gsub("%%%d*%$?s", "\1"):gsub("[%^%$%(%)%%%.%[%]%*%+%-%?]", "%%%0"):gsub("\1", "(.+)")
            list[#list + 1] = { "^" .. p .. "$", r[2] }
        end
    end
    if #list > 0 then patterns = list end   -- kept once the game's strings are there
    return list
end
function I.OnSystem(msg)
    if type(msg) ~= "string" then return end
    for _, p in ipairs(Patterns()) do
        local who = msg:match(p[1])
        local s = who and sent[Norm(who)]
        if s then
            s.refused = p[2]
            Redraw()
            Kick()
            return p[2]
        end
    end
end

---------------------------------------------------------------------------
-- The buttons on the event's Roster tab (officers only: they sit on its tools)
---------------------------------------------------------------------------
-- enabled, or greyed out with why on hover
local function SetUsable(b, why, tip)
    if why then b:Disable() else b:Enable() end
    b:SetAlpha(why and 0.45 or 1)
    b.tip = { b.label:GetText(), why or tip }
    if b.SetMotionScriptsWhileDisabled then b:SetMotionScriptsWhileDisabled(true) end
end

local lastRequest
local function RequestGuild()
    local t = GetTime and GetTime() or 0
    if lastRequest and t - lastRequest < 10 then return end
    lastRequest = t
    if C_GuildInfo and C_GuildInfo.GuildRoster then pcall(C_GuildInfo.GuildRoster)
    elseif GuildRoster then pcall(GuildRoster) end
end

R.AddToolsHook({
    build = function(tools, panel)
        panelRef = panel
        local row = tools.extra
        local one = W.Button(row, L.invite, 70, 26, "KodoTimesRaidRosterInvite")
        one:FitWidth(14)
        one:SetPoint("LEFT", row, "LEFT", 0, 0)
        one:SetScript("OnClick", function()
            local ed = panel.ed
            if ed.ev and I.InviteOne(ed.ev.id, ed.sel) then panel:Draw() end
        end)
        local function Mass(raid)
            local ed = panel.ed
            if not ed.ev then return end
            RequestGuild()
            local n = I.Mass(ed.ev.id, raid)
            panel:Message(format(L.queued, n), C.green)
            panel:Draw()
        end
        local all = W.Button(row, L.mass, 110, 26, "KodoTimesRaidRosterInviteAll")
        all:FitWidth(14)
        all:SetScript("OnClick", function() Mass(nil) end)
        local byRaid = {}
        for _, letter in ipairs(R.RAIDS) do
            local b = W.Button(row, format(L.massRaid, letter), 110, 26, "KodoTimesRaidRosterInvite" .. letter)
            b:FitWidth(14)
            b:SetScript("OnClick", function() Mass(letter) end)
            byRaid[letter] = b
        end
        tools.invite = { one = one, all = all, raids = byRaid }
    end,
    draw = function(tools, panel, ev, ed)
        local b = tools.invite
        if not b or not ev then return end
        RequestGuild()
        groupCache = nil
        local two = Raid.RaidCount(ev.data) == 2
        local _, why = I.CanInvite()
        if not why and ed.dirty then why = L.dirty end
        SetUsable(b.one, why or OneBlocked(ev.id, ed.sel), ed.sel and format(L.inviteTip, W.Plain(ed.sel)) or nil)
        local hasRoster = R.Get(ev.id) ~= nil
        local function MassWhy(raid)
            if why then return why end
            if not hasRoster then return L.noRoster end
            if #I.Targets(ev.id, raid) == 0 then return L.nobody end
            return nil
        end
        b.all:SetShown(not two)
        local prev = b.one
        if not two then
            SetUsable(b.all, MassWhy(nil), L.massTip)
            b.all:ClearAllPoints()
            b.all:SetPoint("LEFT", prev, "RIGHT", 6, 0)
        end
        for _, letter in ipairs(R.RAIDS) do
            local rb = b.raids[letter]
            rb:SetShown(two)
            if two then
                SetUsable(rb, MassWhy(letter), format(L.massRaidTip, letter))
                rb:ClearAllPoints()
                rb:SetPoint("LEFT", prev, "RIGHT", 6, 0)
                prev = rb
            end
        end
    end,
})

---------------------------------------------------------------------------
-- Events: the group changing pumps the queue and redraws; a refusal; the guild roster's online states
---------------------------------------------------------------------------
local evf = CreateFrame("Frame")
for _, e in ipairs({ "GROUP_ROSTER_UPDATE", "PARTY_MEMBERS_CHANGED", "RAID_ROSTER_UPDATE", "CHAT_MSG_SYSTEM",
                     "GUILD_ROSTER_UPDATE" }) do
    pcall(evf.RegisterEvent, evf, e)
end
evf:SetScript("OnEvent", function(_, e, msg)
    if not Raid.Ready() then return end   -- dormant next to an old install, or not loaded yet
    if e == "CHAT_MSG_SYSTEM" then return I.OnSystem(msg) end
    if e == "GUILD_ROSTER_UPDATE" then
        if panelRef and panelRef.ed and panelRef.ed.ev then
            R.ForgetGuild()
            Redraw()
        end
        return
    end
    groupCache = nil
    if Size() == 0 then converted = false end
    Kick()
    Redraw()
end)
