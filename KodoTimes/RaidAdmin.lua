-- Kodo Times - Raid Management administration (0.11.2): the Guild Master's officer ranks and an event's life
--
-- The config record ("config:guild", data = { officerRanks = { 1, 3 } }) names the guild ranks besides the Guild
-- Master (rank 0, always an officer) that are officers. Only rank 0 writes it, and every client takes it only from an
-- author whose rank is 0 in its own guild roster (RaidData's Authorize, through this type's canWrite); ns.Raid.CanOfficer
-- reads it, so the same synced record decides who is an officer on every client. Without it only the Guild Master is.
--
-- An event's life, set by an officer from its page and saved through ns.Raid.Save from the version on screen:
--   SignupsOpen -> SignupsClosed (Lezárás) -> SignupsOpen (Újranyitás)
--   SignupsOpen / SignupsClosed -> Cancelled (Lemondás, after a confirmation) or Completed (Befejezés)
-- Cancelled and Completed events, and published ones started over 6 hours ago without being marked, leave Közelgő
-- raidek and are listed under Korábbi raidek. Beállítások (a main tab):
-- the rank list (the Guild Master ticks ranks, the others only see them), the sync state and Újraszinkronizálás.
local ADDON_NAME, ns = ...
local C = ns.C
local format, floor = string.format, math.floor
local Raid, UI = ns.Raid, ns.RaidUI
local W = UI.Widgets

local Admin = {}
ns.RaidAdmin = Admin

local MAX_RANK = 9       -- a guild has ranks 0 (Guild Master) to 9
local RANK_ROWS = MAX_RANK + 1
local CONFIG_ID = "guild"

local L = {
    settings = "Beállítások",
    officers = "Officer-rangok",
    officersHelp = "A bejelölt rangok tagjai is officerek: eseményt hozhatnak létre, szerkeszthetnek és törölhetnek, "
        .. "lezárhatják és újranyithatják a jelentkezést, lemondhatják vagy befejezettnek jelölhetik az eseményt.",
    gmAlways = "%s (mindig officer)",
    gmEdit = "Kattints egy rangra a be- vagy kikapcsoláshoz: a változás minden guildtaghoz eljut.",
    readOnly = "Csak a Guild Master módosíthatja, neked csak olvasható.",
    noRanks = "A guild rangjai még nem töltődtek be.",
    rankN = "%d. rang",
    changedBy = "Utoljára módosította: %s, %s",
    unset = "Még nincs rangbeállítás: csak a Guild Master officer.",
    sync = "Szinkron",
    close = "Lezárás", closeTip = { "Jelentkezés lezárása", "A jelentkezősáv tiltott lesz, amíg újra nem nyitod." },
    reopen = "Újranyitás", reopenTip = { "Jelentkezés újranyitása", "A jelentkezősáv újra használható." },
    cancel = "Lemondás", cancelTip = { "Lemondás", "Az esemény elmarad, és a Korábbi raidek közé kerül." },
    complete = "Befejezés", completeTip = { "Befejezettnek jelölés", "Az esemény a Korábbi raidek közé kerül." },
    confirmCancel = "Biztosan lemondod ezt az eseményt?\n%s",
    noEvent = "Nincs ilyen esemény.", badStatus = "Ismeretlen státusz.",
    badStep = "Ebből az állapotból ez nem állítható be.",
}
Admin.L = L

---------------------------------------------------------------------------
-- Statuses: the event's life
---------------------------------------------------------------------------
Raid.STATUS.SignupsClosed = "Jelentkezés lezárva"
Raid.STATUS.Cancelled = "Lemondva"
Raid.STATUS.Completed = "Befejezve"
UI.STATUS_COLOR.SignupsClosed = C.loot
UI.STATUS_COLOR.Cancelled = C.kill
UI.STATUS_COLOR.Completed = C.goldSoft

-- the status an officer may set -> the statuses it may be set from (publishing a draft is the form's)
local STEPS = {
    SignupsClosed = { SignupsOpen = true },
    SignupsOpen = { SignupsClosed = true },
    Cancelled = { SignupsOpen = true, SignupsClosed = true },
    Completed = { SignupsOpen = true, SignupsClosed = true },
}
Admin.STEPS = STEPS
local PAST = { Cancelled = true, Completed = true }
Admin.PAST = PAST

function Admin.CanStep(rec, status)
    return rec ~= nil and rec.data ~= nil and STEPS[status] ~= nil and STEPS[status][rec.data.status] == true
end

-- set an event's status; base: the version the officer saw (nil: the current one). Returns rec or nil, errors
function Admin.SetStatus(id, status, base)
    local rec = Raid.Get("event", id)
    if not rec then return nil, { _ = L.noEvent } end
    if not STEPS[status] then return nil, { status = L.badStatus } end
    if not Admin.CanStep(rec, status) then return nil, { status = L.badStep } end
    local data = Raid.Copy(rec.data)
    data.status = status
    return Raid.Save("event", id, data, base or rec.v)
end

-- cancelled or completed, or published and started more than UI.UPCOMING_GRACE ago without being marked: such an
-- event has left Közelgő raidek, so it is listed under Korábbi raidek, where an officer can still open it and mark it
-- Completed or Cancelled (a draft is not listed there)
function Admin.IsPast(rec)
    if rec == nil or type(rec.data) ~= "table" then return false end
    if PAST[rec.data.status] then return true end
    return rec.data.status ~= "Draft" and (tonumber(rec.data.start) or 0) < Raid.Now() - UI.UPCOMING_GRACE
end

-- the cancelled, completed and overdue events this player may see, the latest first (Korábbi raidek)
function Admin.Past()
    local list = {}
    local all = Raid.List("event")
    for i = #all, 1, -1 do
        if Admin.IsPast(all[i]) then list[#list + 1] = all[i] end
    end
    return list
end
UI.IsPast, UI.PastEvents = Admin.IsPast, Admin.Past

-- Signups made while the event was open stay valid after it is closed, cancelled or completed: RaidSignups' canWrite
-- checks an incoming signup against the event's current status, so a client that syncs later would drop them. These
-- statuses are reached only from SignupsOpen (STEPS), so the event record's ts is when it stopped being open: a signup
-- from the guild dated by then (and by the deadline) is judged as if the event were still open. RaidSignups.lua itself
-- is left as it is; its type is wrapped here, the same way this file re-registers config over RaidData's.
local AFTER_OPEN = { SignupsClosed = true, Cancelled = true, Completed = true }
Admin.AFTER_OPEN = AFTER_OPEN
local signupType, RS = Raid.Type("signup"), ns.RaidSignups
if signupType and RS then
    local baseCanWrite = signupType.canWrite
    Raid.RegisterType("signup", {
        canWrite = function(rank, data, rec)
            if baseCanWrite(rank, data, rec) then return true end
            -- only a signup from the guild, by its own player or (0.12.3) an officer for a guild member, under its own
            -- id (as RaidSignups checks)
            if rank == nil or not rec or rec.deleted or type(data) ~= "table" then return false end
            if type(data.event) ~= "string" or type(data.player) ~= "string" then return false end
            if not RS.AuthorMayWrite(rank, data, rec.author) or rec.id ~= RS.Id(data.event, data.player) then
                return false
            end
            local ev, at = Raid.Get("event", data.event), tonumber(rec.ts)
            if not ev or ev.deleted or type(ev.data) ~= "table" or not AFTER_OPEN[ev.data.status] then return false end
            -- 0.15.0: never as Tank to a battleground event (RaidSignups' rule, also after the event closed)
            if not RS.RoleAllowed(ev, data.role) then return false end
            if not at or at > (tonumber(ev.ts) or 0) then return false end
            return RS.ClosedReason({ data = { status = "SignupsOpen", deadline = ev.data.deadline } }, at) == nil
        end,
        validate = signupType.validate,
        visible = signupType.visible,
        waitsFor = signupType.waitsFor,   -- 0.16.2: a signup before its event is set aside, not dropped
    })
end

---------------------------------------------------------------------------
-- Officer ranks: the config record
---------------------------------------------------------------------------
local function ValidRank(r)
    r = tonumber(r)
    return r ~= nil and r >= 1 and r <= MAX_RANK and r == floor(r)
end

-- nil when fine; officerRanks is a list of rank indexes 1-9 (rank 0 is an officer anyway), each once
function Admin.ValidateConfig(d)
    local bad = { officerRanks = "Hibás rangbeállítás." }
    if type(d) ~= "table" or type(d.officerRanks) ~= "table" then return bad end
    local n, seen = 0, {}
    for _ in pairs(d.officerRanks) do n = n + 1 end
    for i = 1, n do
        local r = d.officerRanks[i]
        if not ValidRank(r) or seen[r] then return bad end
        seen[r] = true
    end
    return nil
end

-- the guild's raid settings: written by the Guild Master (rank 0) only, here and on every receiving client
Raid.RegisterType("config", {
    canWrite = function(rank) return tonumber(rank) == 0 end,
    validate = Admin.ValidateConfig,
    visible = function() return false end,
})

function Admin.Config() return Raid.Get("config", CONFIG_ID) end

-- the rank indexes the config names (sorted; empty without a config)
function Admin.OfficerRanks()
    local rec, out = Admin.Config(), {}
    if rec and type(rec.data.officerRanks) == "table" then
        for _, r in ipairs(rec.data.officerRanks) do
            if ValidRank(r) then out[#out + 1] = tonumber(r) end
        end
    end
    table.sort(out)
    return out
end

-- the Guild Master saves the officer ranks (any order, duplicates and rank 0 left out); goes to the guild as a REC
function Admin.SetOfficerRanks(ranks)
    local seen, out = {}, {}
    for _, r in pairs(type(ranks) == "table" and ranks or {}) do
        r = tonumber(r)
        if ValidRank(r) and not seen[r] then seen[r] = true; out[#out + 1] = r end
    end
    table.sort(out)
    local cur = Admin.Config()
    return Raid.Save("config", CONFIG_ID, { officerRanks = out }, cur and cur.v or 0)
end

-- the guild's ranks: { { index = 0, name = "Guild Master" }, ... } from the guild settings, else from the roster;
-- a rank the config names that the guild no longer has is listed too, so it can be unticked
function Admin.Ranks()
    local byIndex = {}
    local n = GuildControlGetNumRanks and tonumber((GuildControlGetNumRanks())) or 0
    for i = 1, math.min(n, RANK_ROWS) do
        local name = GuildControlGetRankName and GuildControlGetRankName(i)
        byIndex[i - 1] = (name and name ~= "") and name or format(L.rankN, i - 1)
    end
    if n == 0 and GetNumGuildMembers and GetGuildRosterInfo then
        for i = 1, tonumber((GetNumGuildMembers())) or 0 do
            local _, rankName, rankIndex = GetGuildRosterInfo(i)
            rankIndex = tonumber(rankIndex)
            if rankIndex and rankIndex >= 0 and rankIndex <= MAX_RANK and not byIndex[rankIndex] then
                byIndex[rankIndex] = (rankName and rankName ~= "") and rankName or format(L.rankN, rankIndex)
            end
        end
    end
    for _, r in ipairs(Admin.OfficerRanks()) do
        if not byIndex[r] then byIndex[r] = format(L.rankN, r) end
    end
    local list = {}
    for i = 0, MAX_RANK do
        if byIndex[i] then list[#list + 1] = { index = i, name = byIndex[i] } end
    end
    return list
end

---------------------------------------------------------------------------
-- Event page: the life actions (officers only)
---------------------------------------------------------------------------
local function Step(status)
    return function(rec) Admin.SetStatus(rec.id, status, rec.v) end
end
-- 0.12.8: as wide as their labels (fit), Lezárás / Újranyitás with a key as in the design; the header wraps this line
-- under the date and size when it does not fit next to them (RaidUI's PlaceHeader)
UI.RegisterAction({ id = "close", label = L.close, tip = L.closeTip, order = 30, row = 2, fit = true, officer = true,
    icon = UI.ICONS.lock, shown = function(rec) return Admin.CanStep(rec, "SignupsClosed") end,
    onClick = Step("SignupsClosed") })
UI.RegisterAction({ id = "reopen", label = L.reopen, tip = L.reopenTip, order = 31, row = 2, fit = true, officer = true,
    icon = UI.ICONS.lock, shown = function(rec) return Admin.CanStep(rec, "SignupsOpen") end,
    onClick = Step("SignupsOpen") })
UI.RegisterAction({ id = "cancel", label = L.cancel, tip = L.cancelTip, order = 32, row = 2, fit = true, officer = true,
    tint = C.hordeDeep, shown = function(rec) return Admin.CanStep(rec, "Cancelled") end,
    onClick = function(rec)
        UI.Confirm(format(L.confirmCancel, W.Plain(rec.data.name)), L.cancel, function()
            Admin.SetStatus(rec.id, "Cancelled", rec.v)
        end)
    end })
UI.RegisterAction({ id = "complete", label = L.complete, tip = L.completeTip, order = 33, row = 2, fit = true,
    officer = true, shown = function(rec) return Admin.CanStep(rec, "Completed") end, onClick = Step("Completed") })

---------------------------------------------------------------------------
-- Beállítások tab
---------------------------------------------------------------------------
local function BuildSettings(panel)
    local ranks = W.Panel(panel, L.officers)
    ranks:SetPoint("TOPLEFT"); ranks:SetPoint("BOTTOMRIGHT", panel, "BOTTOM", -6, 0)
    ranks.help = ns.Font(ranks, "body", 13, C.sub)
    ranks.help:SetPoint("TOPLEFT", 14, -38)
    ranks.help:SetPoint("RIGHT", -14, 0)
    ranks.help:SetWordWrap(true)
    ranks.help:SetText(L.officersHelp)
    ranks.rows = {}
    for i = 1, RANK_ROWS do
        local row = CreateFrame("Button", "KodoTimesRaidRank" .. (i - 1), ranks)
        row:SetHeight(26)
        row:SetPoint("TOPLEFT", 14, -104 - (i - 1) * 30)
        row:SetPoint("RIGHT", -14, 0)
        row.box = CreateFrame("Frame", nil, row)
        row.box:SetSize(20, 20)
        row.box:SetPoint("LEFT", 0, 0)
        row.box.glass = W.Glass(row.box, { radius = 5, alpha = 0.6, shadow = false })
        row.mark = ns.Tex(row.box, "OVERLAY", C.gold, 0.95)
        row.mark:SetPoint("TOPLEFT", 5, -5)
        row.mark:SetPoint("BOTTOMRIGHT", -5, 5)
        row.label = ns.Font(row, "bold", 13, C.text)
        row.label:SetPoint("LEFT", row.box, "RIGHT", 10, 0)
        row:SetScript("OnClick", function(self)
            if Raid.MyRankIndex() ~= 0 or not self.rank or self.rank == 0 then return end
            local list = {}
            for _, r in ipairs(Admin.OfficerRanks()) do
                if r ~= self.rank then list[#list + 1] = r end
            end
            if not self.checked then list[#list + 1] = self.rank end
            Admin.SetOfficerRanks(list)
        end)
        row:Hide()
        ranks.rows[i] = row
    end
    ranks.note = ns.Font(ranks, "bold", 12, C.goldSoft)
    ranks.note:SetPoint("BOTTOMLEFT", 14, 34)
    ranks.note:SetPoint("RIGHT", -14, 0)
    ranks.note:SetWordWrap(true)
    ranks.changed = ns.Font(ranks, "body", 11, C.muted)
    ranks.changed:SetPoint("BOTTOMLEFT", 14, 14)
    ranks.changed:SetPoint("RIGHT", -14, 0)
    panel.ranks = ranks

    local sync = W.Panel(panel, L.sync)
    sync:SetPoint("TOPLEFT", panel, "TOP", 6, 0); sync:SetPoint("TOPRIGHT"); sync:SetHeight(150)
    sync.state = ns.Font(sync, "bold", 13, C.sub)
    sync.state:SetPoint("TOPLEFT", 14, -40)
    sync.state:SetPoint("RIGHT", -14, 0)
    sync.state:SetWordWrap(true)
    sync.last = ns.Font(sync, "body", 12, C.muted)
    sync.last:SetPoint("TOPLEFT", sync.state, "BOTTOMLEFT", 0, -8)
    sync.resync = W.Button(sync, UI.L.resync, 200, 30, "KodoTimesRaidSettingsResync")
    sync.resync:SetPoint("BOTTOMLEFT", 14, 14)
    sync.resync:SetScript("OnClick", function() ns.RaidSync.Resync() end)
    panel.sync = sync
end

local function ShowSettings(panel)
    local gm = Raid.MyRankIndex() == 0
    local on = {}
    for _, r in ipairs(Admin.OfficerRanks()) do on[r] = true end
    local list = Admin.Ranks()
    for i, row in ipairs(panel.ranks.rows) do
        local r = list[i]
        if r then
            row.rank = r.index
            row.checked = r.index == 0 or on[r.index] == true
            row.label:SetText(r.index == 0 and format(L.gmAlways, W.Plain(r.name)) or W.Plain(r.name))
            row.mark:SetShown(row.checked)
            -- read-only for everybody but the Guild Master; rank 0 is not a choice
            local editable = gm and r.index ~= 0
            if editable then row:Enable() else row:Disable() end
            row:SetAlpha(editable and 1 or 0.6)
            row.box.glass.line:SetColor(row.checked and C.gold or C.bronze, row.checked and 0.85 or 0.4)
            row:Show()
        else
            row.rank, row.checked = nil, nil
            row:Hide()
        end
    end
    panel.ranks.note:SetText(#list == 0 and L.noRanks or gm and L.gmEdit or L.readOnly)
    local cfg = Admin.Config()
    panel.ranks.changed:SetText(cfg and format(L.changedBy, W.Plain(cfg.author), UI.FormatWhen(cfg.ts)) or L.unset)

    local st = ns.RaidSync.Status()
    panel.sync.state:SetText(UI.L.state[st.state] or UI.L.state.idle)
    panel.sync.state:SetTextColor(unpack(st.state == "noSource" and C.loot or st.state == "synced" and C.green or C.sub))
    panel.sync.last:SetText(st.lastSync and format(UI.L.lastSync, UI.FormatWhen(st.lastSync)) or UI.L.never)
    panel.syncState = st.state
end

UI.RegisterTab("main", { id = "settings", label = L.settings, order = 40, icon = UI.ICONS.settings,
    build = BuildSettings, show = ShowSettings })
