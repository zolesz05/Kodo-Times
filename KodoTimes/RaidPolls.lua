-- Kodo Times - Raid Management polls (0.17.0): an officer puts a question to the guild, the members vote and everybody
-- sees the result, on the Szavazások main tab (after Beállítások).
--
-- Two record types, synced as the signups are (RaidSync's REC, INDEX and REQ; the protocol does not change):
--   poll: id NewId, data = { title, question, options = { [optId] = { text, order } }, multi (true: more than one answer
--         may be ticked), deadline (server time), closedAt (optional: an officer closed it early), created, creator }.
--         Only an officer (Raid.CanOfficer, as for an event) writes, closes or deletes one; every client checks that
--         again on a poll from the guild, and its data too. The answers have stable ids ("o" and hex digits), never
--         their place, so editing a poll never moves a vote to another answer.
--   vote: id "<pollId>:<player>", data = { poll, player, class, choices = { [optId] = true } }: exactly one answer on a
--         single-answer poll, at least one on a multi-answer one, each an answer of the poll. Only the player writes
--         their own, and only while the poll is open: dated (rec.ts, or now for our own save) before its deadline and
--         before its closedAt. A vote stays valid after the poll closed, so a client that syncs later keeps it; a vote
--         that comes before its poll is set aside until the poll arrives (waitsFor). Votes are never deleted: changing
--         a vote saves it again.
-- A poll is closed by its deadline when shown (nothing is written then: no extra sync traffic) or by its closedAt. The
-- percentages are of the voters, so on a multi-answer poll they may add up to more than 100%.
-- Once a vote for a poll is here, its answers and its type are locked: an edit may change the title, the question and
-- the deadline only. (A vote this client has not received yet cannot lock it; the stable ids keep such a vote on its
-- own answer, or out of the count if that answer was removed.)
local ADDON_NAME, ns = ...
local C = ns.C
local format, floor = string.format, math.floor
local Raid = ns.Raid

local P = {
    TITLE_MAX = 60,       -- bytes, as an event's name
    QUESTION_MAX = 200,
    OPTION_MAX = 60,
    OPTIONS_MIN = 2,
    OPTIONS_MAX = 10,
}
ns.RaidPolls = P

local L = {
    tab = "Szavazások",
    new = "+  Új szavazás",
    active = "Aktív szavazások", closed = "Lezárt szavazások",
    noActive = "Nincs aktív szavazás.", noClosed = "Nincs lezárt szavazás.",
    more = "+ még %d szavazás", moreNext = "%d–%d / %d · tovább", moreFirst = "%d–%d / %d · vissza az elejére",
    none = "Még nincs szavazás.", noneOfficer = "Az Új szavazás gombbal kiírhatsz egyet.",
    noneMember = "Ha egy tiszt kiír egyet, itt jelenik meg.",
    pick = "Válassz egy szavazást a bal oldali listából.",
    noGuild = "Nem vagy guildben: a szavazások a guilden át érkeznek.",
    ends = "Lejár: %s", ended = "Lezárva: %s", left = "%s (%s)",
    voters = "%d szavazó", votes = "%d szavazat",
    open = "Aktív", shut = "Lezárva",
    edit = "Szerkesztés", close = "Lezárás", delete = "Törlés",
    editTip = { "Szerkesztés", "A cím, a kérdés és a lejárat; amíg nincs szavazat, a válaszok és a típus is." },
    closeTip = { "Lezárás", "A szavazás most lezárul: több szavazat nem adható le." },
    deleteTip = { "Törlés", "A szavazás és az eredménye mindenkinél eltűnik." },
    confirmClose = "Biztosan lezárod ezt a szavazást?\n%s",
    confirmDelete = "Biztosan törlöd ezt a szavazást?\n%s",
    pickSingle = "Jelölj meg egy választ, majd add le a szavazatod.",
    pickMulti = "Jelölj meg egy vagy több választ, majd add le a szavazatod.",
    submit = "Szavazat leadása", change = "Szavazat módosítása", cancel = "Mégse",
    voted = "Leadtad a szavazatod:", yours = "Lezárult · A szavazatod:", notVoted = "A szavazás lezárult: nem szavaztál.",
    details = "Részletek", votesTitle = "Szavazatok (%d)", page = "%d–%d / %d", noVotes = "Még senki nem szavazott.",
    creator = "Létrehozta:", created = "Létrehozva:", kind = "Típus:", visibility = "Láthatóság:",
    single = "Egyszeres választás", multi = "Többes választás", guild = "Guild tagok",
    -- the form
    formNew = "Új szavazás", formEdit = "Szavazás szerkesztése",
    fTitle = "Cím", fQuestion = "Kérdés", fKind = "Típus", fDeadline = "Lejárat", fOptions = "Válaszok",
    kindSingle = "Egy válasz", kindMulti = "Több válasz", dateHint = "ÉÉÉÉ.HH.NN ÓÓ:PP",
    addOption = "+  Válasz hozzáadása", removeTip = { "Válasz törlése" },
    publish = "Szavazás kiírása", save = "Mentés",
    locked = "Már érkezett szavazat: a válaszok és a típus nem módosíthatók.",
    -- errors
    needTitle = "Add meg a szavazás címét.", longTitle = "A cím legfeljebb %d bájt lehet.",
    needQuestion = "Add meg a kérdést.", longQuestion = "A kérdés legfeljebb %d bájt lehet.",
    badOptions = "Adj meg %d–%d választ.", emptyOption = "Egy válasz sem lehet üres.",
    longOption = "Egy válasz legfeljebb %d bájt lehet.", sameOption = "Két válasz nem lehet ugyanaz.",
    badKind = "Válaszd ki a típust.", needDeadline = "Add meg a lejáratot (ÉÉÉÉ.HH.NN ÓÓ:PP).",
    badDate = "Hibás dátum: ÉÉÉÉ.HH.NN ÓÓ:PP formában add meg.", pastDeadline = "A lejárat a jövőben legyen.",
    badTime = "Hibás időpont.", badData = "Hiányzó adatok.",
    noPoll = "Nincs ilyen szavazás.", noRight = "Ehhez nincs jogosultságod.", isClosed = "A szavazás már lezárult.",
    pickOne = "Jelölj meg egy választ.", onlyOne = "Ennél a szavazásnál csak egy válasz jelölhető.",
    unknown = "Ismeretlen válasz.", lockedErr = "Már érkezett szavazat: a válaszok és a típus nem módosíthatók.",
}
P.L = L

local Trim, Copy = Raid.Trim, Raid.Copy

function P.VoteId(pollId, player) return tostring(pollId) .. ":" .. tostring(player) end

local function IsOptId(k) return type(k) == "string" and #k >= 2 and #k <= 8 and k:match("^o%x+$") ~= nil end
P.IsOptId = IsOptId

---------------------------------------------------------------------------
-- Rules
---------------------------------------------------------------------------
-- nil when the poll is fine, else { field = message } for each bad field
function P.ValidatePoll(d)
    if type(d) ~= "table" then return { _ = L.badData } end
    local e = {}
    local title = type(d.title) == "string" and Trim(d.title) or ""
    if title == "" then e.title = L.needTitle
    elseif #title > P.TITLE_MAX then e.title = format(L.longTitle, P.TITLE_MAX) end
    local question = type(d.question) == "string" and Trim(d.question) or ""
    if question == "" then e.question = L.needQuestion
    elseif #question > P.QUESTION_MAX then e.question = format(L.longQuestion, P.QUESTION_MAX) end
    if type(d.options) ~= "table" then
        e.options = format(L.badOptions, P.OPTIONS_MIN, P.OPTIONS_MAX)
    else
        local n, texts = 0, {}
        for k, o in pairs(d.options) do
            n = n + 1
            local text = type(o) == "table" and type(o.text) == "string" and Trim(o.text) or ""
            local order = type(o) == "table" and tonumber(o.order)
            if not IsOptId(k) or not order or order < 1 or order > P.OPTIONS_MAX or order ~= floor(order) then
                e.options = format(L.badOptions, P.OPTIONS_MIN, P.OPTIONS_MAX)
            elseif text == "" then e.options = e.options or L.emptyOption
            elseif #text > P.OPTION_MAX then e.options = e.options or format(L.longOption, P.OPTION_MAX)
            elseif texts[text:lower()] then e.options = e.options or L.sameOption end
            texts[text:lower()] = true
        end
        if n < P.OPTIONS_MIN or n > P.OPTIONS_MAX then e.options = format(L.badOptions, P.OPTIONS_MIN, P.OPTIONS_MAX) end
    end
    if type(d.multi) ~= "boolean" then e.multi = L.badKind end
    local deadline = d.deadline
    if type(deadline) ~= "number" or deadline <= 0 then e.deadline = L.needDeadline end
    if d.closedAt ~= nil and (type(d.closedAt) ~= "number" or d.closedAt <= 0) then e.closedAt = L.badTime end
    if type(d.created) ~= "number" or d.created <= 0 then e.created = L.badTime end
    if d.creator ~= nil and (type(d.creator) ~= "string" or d.creator == "" or #d.creator > 64) then e.creator = L.badData end
    if next(e) then return e end
    return nil
end

-- only an officer writes, closes or deletes a poll; one from the guild is checked here (its author's rank, its data)
function P.CanWritePoll(rank, data, rec)
    if not Raid.CanOfficer(rank) then return false end
    if rec == nil or rec.deleted then return true end   -- our own save is validated by Raid.Save; a tombstone has no data
    return P.ValidatePoll(data) == nil
end

-- the moment a poll stopped (or will stop) taking votes: its deadline, or its closedAt when that is earlier
function P.EndedAt(poll)
    local d = poll and type(poll.data) == "table" and poll.data or {}
    local deadline, closedAt = tonumber(d.deadline) or 0, tonumber(d.closedAt)
    if closedAt and closedAt < deadline then return closedAt end
    return deadline
end

-- does the poll take votes at time at (default: now): before its deadline and before its closedAt
function P.IsOpen(poll, at)
    if not poll or poll.deleted or type(poll.data) ~= "table" then return false end
    return (tonumber(at) or Raid.Now()) < P.EndedAt(poll)
end

-- nil when the vote's own fields are fine (whatever its poll says), else { field = message }
function P.ValidateVote(d)
    if type(d) ~= "table" then return { _ = L.badData } end
    local e = {}
    if type(d.poll) ~= "string" or d.poll == "" or #d.poll > 40 then e.poll = L.noPoll end
    if type(d.player) ~= "string" or d.player == "" or #d.player > 64 then e.player = L.badData end
    if d.class ~= nil and (type(d.class) ~= "string" or #d.class > 20) then e.class = L.badData end
    if type(d.choices) ~= "table" then
        e.choices = L.pickOne
    else
        local n = 0
        for k, v in pairs(d.choices) do
            n = n + 1
            if not IsOptId(k) or v ~= true then e.choices = L.unknown end
        end
        if n == 0 then e.choices = L.pickOne elseif n > P.OPTIONS_MAX then e.choices = L.unknown end
    end
    if next(e) then return e end
    return nil
end

-- why these choices are no vote on this poll (nil when they are): each an answer of the poll, one on a single-answer
-- poll, at least one on a multi-answer one
function P.ChoicesReason(poll, choices)
    if not poll or type(poll.data) ~= "table" or type(poll.data.options) ~= "table" then return L.noPoll end
    local n = 0
    for k in pairs(type(choices) == "table" and choices or {}) do
        if not poll.data.options[k] then return L.unknown end
        n = n + 1
    end
    if n == 0 then return L.pickOne end
    if not poll.data.multi and n > 1 then return L.onlyOne end
    return nil
end

-- who may write a vote (rec: the incoming record; nil for our own save, which is ours and dated now): the player
-- themself, under the id of that poll and player, with valid choices, to a poll this client has, dated while it was
-- open. Votes are never deleted.
function P.CanWriteVote(rank, data, rec)
    if rank == nil or type(data) ~= "table" or (rec and rec.deleted) then return false end
    if P.ValidateVote(data) then return false end
    local author = rec and rec.author or Raid.Me()
    if data.player ~= author then return false end
    if rec and rec.id ~= P.VoteId(data.poll, data.player) then return false end
    local poll = Raid.Get("poll", data.poll)
    if not poll or P.ChoicesReason(poll, data.choices) then return false end
    return P.IsOpen(poll, rec and rec.ts or Raid.Now())
end

-- a vote from the guild for a poll this client has no record of at all (not even its tombstone) waits for the poll
-- (RaidSync sets it aside) instead of being dropped; it is judged by P.CanWriteVote once the poll is there
function P.WaitsFor(rec)
    local d = rec and rec.data
    if not rec or rec.deleted or type(d) ~= "table" or type(d.poll) ~= "string" or d.poll == "" then return nil end
    local key = Raid.Key("poll", d.poll)
    if Raid.Records()[key] == nil then return key end
    return nil
end

Raid.RegisterType("poll", { canWrite = P.CanWritePoll, validate = P.ValidatePoll })
Raid.RegisterType("vote", { canWrite = P.CanWriteVote, validate = P.ValidateVote, waitsFor = P.WaitsFor })

---------------------------------------------------------------------------
-- Reading
---------------------------------------------------------------------------
-- a poll's answers in their order: { { id, text }, ... }
function P.Options(poll)
    local list = {}
    local opts = poll and type(poll.data) == "table" and type(poll.data.options) == "table" and poll.data.options or {}
    for id, o in pairs(opts) do
        if type(o) == "table" then list[#list + 1] = { id = id, text = tostring(o.text or ""), order = tonumber(o.order) or 99 } end
    end
    table.sort(list, function(a, b)
        if a.order ~= b.order then return a.order < b.order end
        return a.id < b.id
    end)
    return list
end

-- every vote for a poll, the earliest first
function P.Votes(pollId)
    local list = {}
    for _, rec in pairs(Raid.Records()) do
        if rec.type == "vote" and not rec.deleted and type(rec.data) == "table" and rec.data.poll == pollId then
            list[#list + 1] = rec
        end
    end
    table.sort(list, function(a, b)
        if a.ts ~= b.ts then return a.ts < b.ts end
        return a.id < b.id
    end)
    return list
end

-- has any vote for this poll reached this client (its answers and type are then locked)
function P.HasVotes(pollId)
    for _, rec in pairs(Raid.Records()) do
        if rec.type == "vote" and not rec.deleted and type(rec.data) == "table" and rec.data.poll == pollId then return true end
    end
    return false
end

-- { voters, counts = { [optId] = n }, percent = { [optId] = 0-100 }, votes = { the counted vote records } }: a vote
-- counts with its choices that are answers of the poll (one for an answer removed since counts for nothing); the
-- percentages are of the voters, so on a multi-answer poll they may add up to more than 100
function P.Results(pollId)
    local poll = Raid.Get("poll", pollId)
    local opts = poll and type(poll.data.options) == "table" and poll.data.options or {}
    local res = { voters = 0, counts = {}, percent = {}, votes = {} }
    for id in pairs(opts) do res.counts[id] = 0 end
    for _, rec in ipairs(P.Votes(pollId)) do
        local any = false
        for id in pairs(type(rec.data.choices) == "table" and rec.data.choices or {}) do
            if opts[id] then res.counts[id] = res.counts[id] + 1; any = true end
        end
        if any then
            res.voters = res.voters + 1
            res.votes[#res.votes + 1] = rec
        end
    end
    for id, n in pairs(res.counts) do
        res.percent[id] = res.voters > 0 and floor(n * 100 / res.voters + 0.5) or 0
    end
    return res
end

-- our own vote for a poll, or nil
function P.MyVote(pollId) return Raid.Get("vote", P.VoteId(pollId, Raid.Me())) end

-- the polls this client has: open ones (Aktív, the next deadline first) and closed ones (Lezárt, the latest first),
-- at time now (default: now); a poll whose deadline passed is closed without anybody writing anything
function P.Split(now)
    now = tonumber(now) or Raid.Now()
    local open, shut = {}, {}
    for _, rec in ipairs(Raid.List("poll")) do
        if P.IsOpen(rec, now) then open[#open + 1] = rec else shut[#shut + 1] = rec end
    end
    table.sort(open, function(a, b)
        local x, y = P.EndedAt(a), P.EndedAt(b)
        if x ~= y then return x < y end
        return a.id < b.id
    end)
    table.sort(shut, function(a, b)
        local x, y = P.EndedAt(a), P.EndedAt(b)
        if x ~= y then return x > y end
        return a.id < b.id
    end)
    return open, shut
end

-- the answer texts of a vote, in the poll's order ("Péntek, Szombat")
function P.ChoiceText(poll, choices)
    local out = {}
    for _, o in ipairs(P.Options(poll)) do
        if type(choices) == "table" and choices[o.id] then out[#out + 1] = o.text end
    end
    return table.concat(out, ", ")
end

-- how long until a deadline: "1 nap 1 óra", "3 óra 20 perc", "12 perc", "1 percen belül"
function P.Left(seconds)
    seconds = math.max(0, tonumber(seconds) or 0)
    local d, h, m = floor(seconds / 86400), floor(seconds % 86400 / 3600), floor(seconds % 3600 / 60)
    if d > 0 then return format("%d nap %d óra", d, h) end
    if h > 0 then return format("%d óra %d perc", h, m) end
    if m > 0 then return format("%d perc", m) end
    return "1 percen belül"
end

---------------------------------------------------------------------------
-- Writing
---------------------------------------------------------------------------
local function NewOptId(used)
    for _ = 1, 50 do
        local id = format("o%06x", math.random(0, 0xFFFFFF))
        if not used[id] then return id end
    end
    return nil
end

local function SameOptions(a, b)
    a, b = type(a) == "table" and a or {}, type(b) == "table" and b or {}
    for id, o in pairs(a) do
        local p = b[id]
        if type(p) ~= "table" or Trim(p.text) ~= Trim(o.text) or tonumber(p.order) ~= tonumber(o.order) then return false end
    end
    for id in pairs(b) do if not a[id] then return false end end
    return true
end

-- an officer creates (id nil) or edits a poll. fields = { title, question, multi, deadline, options = { { id, text },
-- ... } in their order (id nil for a new answer; an existing one keeps its id) }; base: the version the edit started
-- from (nil: the current one). Once a vote for the poll is here its answers and type must stay as they are.
-- Returns the record, or nil and { field = message }.
function P.Save(id, fields, base)
    if not Raid.CanOfficer() then return nil, { _ = L.noRight } end
    fields = type(fields) == "table" and fields or {}
    local old = id and Raid.Get("poll", id)
    if id and not old then return nil, { _ = L.noPoll } end
    local oldOpts = old and old.data.options or {}
    local used, options = {}, {}
    for k in pairs(oldOpts) do used[k] = true end
    for i, o in ipairs(type(fields.options) == "table" and fields.options or {}) do
        local oid = type(o) == "table" and o.id
        if not (oid and oldOpts[oid]) then oid = NewOptId(used) end
        if oid then
            used[oid] = true
            options[oid] = { text = Trim(type(o) == "table" and o.text or o), order = i }
        end
    end
    local data = {
        title = Trim(fields.title), question = Trim(fields.question), options = options,
        multi = fields.multi and true or false, deadline = tonumber(fields.deadline),
        closedAt = old and old.data.closedAt or nil,
        created = old and old.data.created or Raid.Now(), creator = old and old.data.creator or Raid.Me(),
    }
    if old and P.HasVotes(id) and (not SameOptions(oldOpts, data.options) or (old.data.multi and true or false) ~= data.multi) then
        return nil, { options = L.lockedErr }
    end
    return Raid.Save("poll", id, data, base or (old and old.v))
end

-- an officer closes an open poll now (closedAt); base: the version on screen
function P.Close(id, base)
    local poll = Raid.Get("poll", id)
    if not poll then return nil, { _ = L.noPoll } end
    if not P.IsOpen(poll) then return nil, { _ = L.isClosed } end
    local data = Copy(poll.data)
    data.closedAt = Raid.Now()
    return Raid.Save("poll", id, data, base or poll.v)
end

-- an officer deletes a poll (a tombstone, so it goes on the clients that were offline too)
function P.Delete(id, base)
    if not Raid.Get("poll", id) then return nil, { _ = L.noPoll } end
    return Raid.Delete("poll", id, base)
end

-- vote, or change our vote: choices = a list of answer ids or a set ({ [optId] = true }). Name and class come from the
-- player. Returns the record, or nil and { field = message }.
function P.Submit(pollId, choices)
    local poll = Raid.Get("poll", pollId)
    if not poll then return nil, { _ = L.noPoll } end
    if not P.IsOpen(poll) then return nil, { _ = L.isClosed } end
    local set = {}
    for k, v in pairs(type(choices) == "table" and choices or {}) do
        local oid = v == true and k or v
        if type(oid) == "string" then set[oid] = true end
    end
    local why = P.ChoicesReason(poll, set)
    if why then return nil, { choices = why } end
    local me = Raid.Me()
    local vid = P.VoteId(pollId, me)
    local old = Raid.Get("vote", vid)
    local _, class = UnitClass("player")
    local data = { poll = pollId, player = me, class = type(class) == "string" and class or nil, choices = set }
    return Raid.Save("vote", vid, data, old and old.v)
end

---------------------------------------------------------------------------
-- Szavazások main tab
---------------------------------------------------------------------------
local UI = ns.RaidUI
if not UI then return end
local W = UI.Widgets
local ICONS = UI.ICONS
local Plain = W.Plain

local SIDE_W, LIST_ROWS, ROW_H, ROW_STEP, MORE_H = 250, 9, 50, 54, 20
local HEADER_H, BAR_H, BOTTOM_H, DETAILS_W = 112, 44, 150, 230
local OPT_ROWS, OPT_H, OPT_STEP = P.OPTIONS_MAX, 38, 42
local VOTE_ROWS, VOTE_ROW_H = 5, 20
local FORM_LX, FORM_FX = 16, 120

-- what the tab shows: the poll selected, the form (nil or { rec }), the folded groups, our vote being changed
local pv = { selected = nil, form = nil, folded = {}, offset = { active = 0, closed = 0 }, editing = false, pending = {}, pendingFor = nil, err = nil }
P.view = pv

-- greyed out and not clickable (an edit box also stops taking the mouse), as RaidSignups' bar
local function SetUsable(w, on)
    if on and w.Enable then w:Enable() elseif not on and w.Disable then w:Disable() end
    if w.GetObjectType and w:GetObjectType() == "EditBox" and w.EnableMouse then w:EnableMouse(on) end
    w:SetAlpha(on and 1 or 0.45)
end

local Show   -- fills the tab again (the panel given)
local function Redraw(panel) if panel and panel:IsShown() then Show(panel) end end

local function BuildSide(panel)
    local side = W.Panel(panel)
    side:SetPoint("TOPLEFT"); side:SetPoint("BOTTOMLEFT"); side:SetWidth(SIDE_W)
    panel.side = side
    side.new = W.Button(side, L.new, SIDE_W - 24, 34, "KodoTimesRaidPollNew", C.horde)
    side.new:SetPoint("TOP", 0, -12)
    side.new:SetScript("OnClick", function()
        if not Raid.CanOfficer() then return end
        pv.form = { rec = nil }
        panel.form:Open(nil)
        UI.Refresh()
    end)
    -- the two groups' headers: the arrow up while open, down while folded (each folds on its own)
    local function Header(name, text, key)
        local h = CreateFrame("Button", name, side)
        h:SetHeight(26)
        h.text = ns.Font(h, "title", 16, C.bronzePale)
        h.text:SetPoint("LEFT", 4, 0)
        h.text:SetText(text)
        h.arrow = W.Icon(h, 16, ICONS.arrowUp)
        h.arrow:SetPoint("RIGHT", -4, 0)
        h.arrow:SetVertexColor(C.bronze[1], C.bronze[2], C.bronze[3], 1)
        h.key = key
        function h:SetOpen(open)
            self.open = open
            W.SetIcon(self.arrow, open and ICONS.arrowUp or ICONS.arrowDown)
        end
        h:SetScript("OnClick", function(self)
            pv.folded[self.key] = not pv.folded[self.key]
            Redraw(panel)
        end)
        return h
    end
    side.heads = { active = Header("KodoTimesRaidPollActiveHeader", L.active, "active"),
                   closed = Header("KodoTimesRaidPollClosedHeader", L.closed, "closed") }
    side.empty = { active = ns.Font(side, "body", 13, C.muted), closed = ns.Font(side, "body", 13, C.muted) }
    side.empty.active:SetText(L.noActive)
    side.empty.closed:SetText(L.noClosed)
    -- a group's paging line (when more polls are in it than fit): a click shows its next page, from its last page the
    -- first one again; the mouse wheel over the line or the group's rows moves the group by one poll
    local function Scroll(key, delta)
        pv.offset[key] = math.max(0, (pv.offset[key] or 0) - (delta > 0 and 1 or -1))
        Redraw(panel)
    end
    local function More(name, key)
        local b = CreateFrame("Button", name, side)
        b:SetHeight(MORE_H - 2)
        b.text = ns.Font(b, "body", 12, C.muted)
        b.text:SetPoint("LEFT", 0, 0)
        b.text:SetPoint("RIGHT", 0, 0)
        b.key = key
        b:SetScript("OnClick", function(self)
            local off, fit = pv.offset[self.key] or 0, self.fit or 1
            pv.offset[self.key] = off + fit >= (self.total or 0) and 0 or off + fit
            Redraw(panel)
        end)
        b:SetScript("OnEnter", function(self) self.text:SetTextColor(unpack(C.gold)) end)
        b:SetScript("OnLeave", function(self) self.text:SetTextColor(unpack(C.muted)) end)
        b:EnableMouseWheel(true)
        b:SetScript("OnMouseWheel", function(self, delta) Scroll(self.key, delta) end)
        b:Hide()
        return b
    end
    side.more = { active = More("KodoTimesRaidPollMoreActive", "active"), closed = More("KodoTimesRaidPollMoreClosed", "closed") }
    side.rows = {}
    for i = 1, LIST_ROWS do
        local r = CreateFrame("Button", "KodoTimesRaidPollRow" .. i, side)
        r:SetHeight(ROW_H)
        r.glass = W.Glass(r, { radius = 8, alpha = 0.5, shadow = false, material = "button" })
        r.glow = ns.Slice(r, "glow", 0.5, "BACKGROUND", -8):Fit(r, 18, 8)
        r.glow:SetColor(C.gold, 0.3)
        r.glow:Hide()
        r.icon = W.Icon(r, 38, ICONS.note)
        r.icon:SetPoint("LEFT", 6, 0)
        r.name = ns.Font(r, "bold", 14, C.text)
        r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 8, -1)
        r.name:SetPoint("RIGHT", -8, 0)
        r.when = ns.Font(r, "body", 12, C.sub)
        r.when:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 8, 1)
        r.when:SetPoint("RIGHT", -8, 0)
        r:SetScript("OnClick", function(self)
            pv.selected, pv.form = self.pollId, nil
            Redraw(panel)
        end)
        r:EnableMouseWheel(true)
        r:SetScript("OnMouseWheel", function(self, delta) if self.group then Scroll(self.group, delta) end end)
        r:Hide()
        side.rows[i] = r
    end
end

-- the groups' headers, rows, "nothing here" and "+ még N" lines stacked from the top, as many rows as fit
local function PlaceSide(panel, groups, officer)
    local side = panel.side
    local h = tonumber(side:GetHeight()) or 0
    local function Room(y, reserve)
        if h <= 0 then return math.huge end
        return h - 12 + y - reserve
    end
    local function At(region, y, height)
        region:ClearAllPoints()
        region:SetPoint("TOPLEFT", side, "TOPLEFT", 10, y)
        region:SetPoint("TOPRIGHT", side, "TOPRIGHT", -10, y)
        if height then region:SetHeight(height) end
    end
    local y, used = officer and -52 or -12, 0
    for gi, g in ipairs(groups) do
        local head, open = side.heads[g.key], not pv.folded[g.key]
        At(head, y, 26)
        head:SetOpen(open)
        head.count = #g.list
        y = y - 30
        side.empty[g.key]:SetShown(open and #g.list == 0)
        local more = side.more[g.key]
        more:Hide()
        if open and #g.list == 0 then
            At(side.empty[g.key], y - 4)
            y = y - 26
        elseif open then
            local reserve = gi < #groups and 30 or 0   -- the next group's header stays on the panel
            local n, fit = #g.list, 0
            while fit < n and used + fit < LIST_ROWS do
                local k = fit + 1
                if k * ROW_STEP - 4 + (k < n and MORE_H or 0) > Room(y, reserve) then break end
                fit = k
            end
            -- the page of the group shown: from its offset (kept within the list), as many as fit
            local off = math.max(0, math.min(pv.offset[g.key] or 0, n - fit))
            pv.offset[g.key] = off
            for k = 1, fit do
                local row = side.rows[used + k]
                At(row, y - (k - 1) * ROW_STEP, ROW_H)
                row.rec, row.group = g.list[off + k], g.key
            end
            used = used + fit
            y = y - fit * ROW_STEP
            if fit < n then
                At(more, y - 2, MORE_H - 2)
                more.fit, more.total = math.max(1, fit), n
                if off == 0 then more.text:SetText(format(L.more, n - fit))
                elseif off + fit < n then more.text:SetText(format(L.moreNext, off + 1, off + fit, n))
                else more.text:SetText(format(L.moreFirst, off + 1, off + fit, n)) end
                more:Show()
                y = y - MORE_H
            end
            g.shown, g.offset = fit, off
        end
    end
    for i = used + 1, LIST_ROWS do
        local row = side.rows[i]
        row.rec, row.pollId, row.group = nil, nil, nil
        row:Hide()
    end
    for i = 1, used do
        local row, rec = side.rows[i], side.rows[i].rec
        local open = P.IsOpen(rec)
        row.pollId = rec.id
        W.SetIcon(row.icon, open and ICONS.note or ICONS.check)
        row.name:SetText(Plain(rec.data.title))
        row.when:SetText(format(open and L.ends or L.ended, UI.FormatWhen(P.EndedAt(rec))))
        local sel = rec.id == pv.selected and not pv.form
        row.glass.line:SetColor(sel and C.gold or C.bronze, sel and 0.9 or 0.28)
        row.glass.light:SetColor(sel and C.gold or C.bronze, sel and 0.5 or 0.3)
        row.glow:SetShown(sel)
        row.selected = sel
        row:Show()
    end
end

local function BuildHeader(panel, detail)
    local hd = W.Panel(detail)
    hd:SetPoint("TOPLEFT"); hd:SetPoint("TOPRIGHT"); hd:SetHeight(HEADER_H)
    hd.icon = W.Icon(hd, 56, ICONS.note)
    hd.icon:SetPoint("TOPLEFT", 12, -12)
    hd.title = ns.Font(hd, "title", 22, C.text)
    hd.title:SetPoint("TOPLEFT", hd.icon, "TOPRIGHT", 14, 0)
    hd.question = ns.Font(hd, "body", 13, C.sub)
    hd.question:SetPoint("TOPLEFT", hd.icon, "TOPRIGHT", 14, -30)
    hd.question:SetPoint("RIGHT", -12, 0)
    hd.question:SetHeight(32)
    hd.question:SetWordWrap(true)
    hd.question:SetJustifyV("TOP")
    if hd.question.SetMaxLines then hd.question:SetMaxLines(2) end
    hd.peopleIcon = W.Icon(hd, 16, ICONS.people)
    hd.peopleIcon:SetPoint("TOPLEFT", hd.icon, "TOPRIGHT", 14, -74)
    hd.voters = ns.Font(hd, "body", 13, C.sub)
    hd.voters:SetPoint("LEFT", hd.peopleIcon, "RIGHT", 6, 0)
    hd.clockIcon = W.Icon(hd, 16, ICONS.calendar)
    hd.clockIcon:SetPoint("LEFT", hd.voters, "RIGHT", 18, 0)
    hd.when = ns.Font(hd, "body", 13, C.sub)
    hd.when:SetPoint("LEFT", hd.clockIcon, "RIGHT", 6, 0)
    hd.status = ns.Pill(hd, 12)
    hd.status:SetPoint("RIGHT", hd, "TOPRIGHT", -12, -94)
    -- the officers' buttons, right-aligned on the title's line (placed by PlaceHeader)
    local function Action(key, label, icon, tint, tip, name)
        local b = W.Button(hd, label, 110, 28, name, tint, icon)
        b.tip = tip
        hd[key] = b
        return b
    end
    Action("edit", L.edit, ICONS.edit, nil, L.editTip, "KodoTimesRaidPollEdit"):SetScript("OnClick", function(self)
        if not self.rec or not Raid.CanOfficer() then return end
        pv.form = { rec = self.rec }
        panel.form:Open(self.rec)
        UI.Refresh()
    end)
    Action("close", L.close, ICONS.lock, nil, L.closeTip, "KodoTimesRaidPollClose"):SetScript("OnClick", function(self)
        local rec = self.rec
        if not rec then return end
        UI.Confirm(format(L.confirmClose, Plain(rec.data.title)), L.close, function() P.Close(rec.id, rec.v) end)
    end)
    Action("delete", L.delete, ICONS.delete, C.hordeDeep, L.deleteTip, "KodoTimesRaidPollDelete"):SetScript("OnClick",
        function(self)
            local rec = self.rec
            if not rec then return end
            UI.Confirm(format(L.confirmDelete, Plain(rec.data.title)), L.delete, function()
                P.Delete(rec.id, rec.v)
                if pv.selected == rec.id then pv.selected = nil end
            end)
        end)
    hd.actions = { hd.edit, hd.close, hd.delete }
    return hd
end

-- the header's buttons (officers only; Lezárás while the poll is open) right-aligned, the title up to them and the
-- date up to the status pill (both cut short with "..." when they do not fit)
local ACTION_GAP = 8
local function PlaceHeader(hd, rec, officer)
    local x = 0
    for i = #hd.actions, 1, -1 do
        local b = hd.actions[i]
        local shown = officer and (b ~= hd.close or P.IsOpen(rec))
        b.rec = rec
        b:SetShown(shown and true or false)
        if shown then
            local w = b:FitWidth(10)
            b:ClearAllPoints()
            b:SetPoint("TOPRIGHT", hd, "TOPRIGHT", -12 - x, -12)
            x = x + w + ACTION_GAP
        end
    end
    local width = tonumber(hd:GetWidth()) or 0
    hd.title:SetWidth(0)
    hd.when:SetWidth(0)
    if width > 0 then
        local left = 12 + 56 + 14
        local room = width - left - 12 - (x > 0 and x - ACTION_GAP + 14 or 0)
        if (tonumber(hd.title:GetStringWidth()) or 0) > room then hd.title:SetWidth(math.max(40, room)) end
        local whenLeft = left + 16 + 6 + (tonumber(hd.voters:GetStringWidth()) or 0) + 18 + 16 + 6
        local whenRoom = width - 12 - (tonumber(hd.status:GetWidth()) or 0) - 12 - whenLeft
        if (tonumber(hd.when:GetStringWidth()) or 0) > whenRoom then hd.when:SetWidth(math.max(40, whenRoom)) end
    end
end

local function BuildOptions(panel, detail)
    local opts = W.Panel(detail)
    detail.opts = opts
    opts.rows, opts.offset = {}, 0
    for i = 1, OPT_ROWS do
        local row = CreateFrame("Button", "KodoTimesRaidPollOption" .. i, opts)
        row:SetHeight(OPT_H)
        row:SetPoint("TOPLEFT", 10, -10 - (i - 1) * OPT_STEP)
        row:SetPoint("TOPRIGHT", -10, -10 - (i - 1) * OPT_STEP)
        row.glass = W.Glass(row, { radius = 8, alpha = 0.45, shadow = false, material = "button" })
        -- the radio button (a single-answer poll) or the check box (a multi-answer one)
        row.round = CreateFrame("Frame", nil, row)
        row.round:SetSize(22, 22)
        row.round:SetPoint("LEFT", 10, 0)
        row.round.glass = W.Glass(row.round, { radius = 11, alpha = 0.6, shadow = false, material = "inset" })
        row.dot = ns.Circle(row.round, "OVERLAY")
        row.dot:SetSize(10, 10)
        row.dot:SetPoint("CENTER")
        row.dot:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 1)
        row.square = CreateFrame("Frame", nil, row)
        row.square:SetSize(22, 22)
        row.square:SetPoint("LEFT", 10, 0)
        row.square.glass = W.Glass(row.square, { radius = 5, alpha = 0.6, shadow = false, material = "inset" })
        row.check = W.Icon(row.square, 18, ICONS.check, "OVERLAY")
        row.check:SetPoint("CENTER")
        row.text = ns.Font(row, "bold", 14, C.text)
        row.text:SetPoint("TOPLEFT", 42, -6)
        row.text:SetPoint("RIGHT", -150, 0)
        row.count = ns.Font(row, "body", 12, C.sub, "RIGHT")
        row.count:SetPoint("TOPRIGHT", -70, -7)
        row.count:SetWidth(78)
        row.pct = ns.Font(row, "bold", 16, C.text, "RIGHT")
        row.pct:SetPoint("RIGHT", -12, 0)
        row.pct:SetWidth(52)
        row.track = ns.Tex(row, "ARTWORK", C.hordeDeep, 0.9)
        row.track:SetPoint("BOTTOMLEFT", 42, 8)
        row.track:SetPoint("BOTTOMRIGHT", -70, 8)
        row.track:SetHeight(8)
        row.fill = ns.Tex(row, "OVERLAY", C.gold, 0.95)
        row.fill:SetPoint("BOTTOMLEFT", row.track, "BOTTOMLEFT", 0, 0)
        row.fill:SetHeight(8)
        row:SetScript("OnClick", function(self)
            if not self.optId then return end
            if self.multi then
                pv.pending[self.optId] = not pv.pending[self.optId] or nil
            else
                pv.pending = { [self.optId] = true }
            end
            pv.err = nil
            Redraw(panel)
        end)
        row:Hide()
        opts.rows[i] = row
    end
    opts.more = ns.Font(opts, "body", 11, C.muted, "RIGHT")
    opts.more:SetPoint("BOTTOMRIGHT", -12, 6)
    -- as many rows as fit (5 at 880 x 680, 6 at 920 x 740); the rest by the mouse wheel
    function opts:Visible(n)
        local h = tonumber(self:GetHeight()) or 0
        if h <= 0 then return OPT_ROWS end
        local k = floor((h - 20 + 4) / OPT_STEP)
        if k < n then k = floor((h - 20 - 16 + 4) / OPT_STEP) end
        return math.max(1, math.min(OPT_ROWS, k))
    end
    opts:EnableMouseWheel(true)
    opts:SetScript("OnMouseWheel", function(self, delta)
        self.offset = self.offset - (delta > 0 and 1 or -1)
        Redraw(panel)
    end)
    opts:SetScript("OnSizeChanged", function() Redraw(panel) end)
    return opts
end

local function BuildBar(panel, detail)
    local bar = W.Panel(detail)
    detail.bar = bar
    bar:SetPoint("BOTTOMLEFT", detail, "BOTTOMLEFT", 0, BOTTOM_H + 8)
    bar:SetPoint("BOTTOMRIGHT", detail, "BOTTOMRIGHT", 0, BOTTOM_H + 8)
    bar:SetHeight(BAR_H)
    bar.icon = W.Icon(bar, 16, ICONS.check)
    bar.icon:SetPoint("LEFT", 14, 0)
    bar.text = ns.Font(bar, "bold", 13, C.text)
    bar.submit = W.Button(bar, L.submit, 160, 30, "KodoTimesRaidPollSubmit", C.horde)
    bar.submit:SetPoint("RIGHT", -8, 0)
    bar.submit:SetScript("OnClick", function()
        local rec = panel.detail.rec
        if not rec then return end
        local saved, errs = P.Submit(rec.id, pv.pending)
        if saved then
            pv.editing, pv.pending, pv.err = false, {}, nil
        else
            local msg
            for _, m in pairs(errs or {}) do msg = m end
            pv.err = msg
        end
        Redraw(panel)
    end)
    bar.cancel = W.Button(bar, L.cancel, 90, 30, "KodoTimesRaidPollCancelVote")
    bar.cancel:SetPoint("RIGHT", bar.submit, "LEFT", -8, 0)
    bar.cancel:SetScript("OnClick", function()
        pv.editing, pv.pending, pv.err = false, {}, nil
        Redraw(panel)
    end)
    bar.change = W.Button(bar, L.change, 190, 30, "KodoTimesRaidPollChange", nil, ICONS.refresh)
    bar.change:SetPoint("RIGHT", -8, 0)
    bar.change:SetScript("OnClick", function()
        local rec = panel.detail.rec
        local mine = rec and P.MyVote(rec.id)
        pv.editing, pv.err = true, nil
        pv.pending = mine and Copy(mine.data.choices) or {}
        Redraw(panel)
    end)
    return bar
end

local function BuildBottom(detail)
    local info = W.Panel(detail, L.details)
    info:SetPoint("BOTTOMLEFT"); info:SetSize(DETAILS_W, BOTTOM_H)
    info.labels, info.values = {}, {}
    for i, key in ipairs({ "creator", "created", "kind", "visibility" }) do
        local lab = ns.Font(info, "body", 12, C.muted)
        lab:SetPoint("TOPLEFT", 14, -40 - (i - 1) * 22)
        lab:SetText(L[key])
        local val = ns.Font(info, "bold", 12, C.text)
        val:SetPoint("TOPLEFT", 100, -40 - (i - 1) * 22)
        val:SetPoint("RIGHT", -12, 0)
        info.labels[key], info.values[key] = lab, val
    end
    detail.info = info

    local votes = W.Panel(detail, format(L.votesTitle, 0))
    votes:SetPoint("BOTTOMLEFT", info, "BOTTOMRIGHT", 8, 0)
    votes:SetPoint("BOTTOMRIGHT")
    votes:SetHeight(BOTTOM_H)
    votes.page = ns.Font(votes, "body", 11, C.muted, "RIGHT")
    votes.page:SetPoint("TOPRIGHT", -12, -13)
    votes.empty = ns.Font(votes, "body", 12, C.muted)
    votes.empty:SetPoint("TOPLEFT", 14, -40)
    votes.empty:SetText(L.noVotes)
    votes.rows, votes.offset = {}, 0
    for i = 1, VOTE_ROWS do
        local r = CreateFrame("Frame", nil, votes)
        r:SetHeight(VOTE_ROW_H)
        r:SetPoint("TOPLEFT", 10, -36 - (i - 1) * VOTE_ROW_H)
        r:SetPoint("TOPRIGHT", -10, -36 - (i - 1) * VOTE_ROW_H)
        r.stripe = ns.Tex(r, "BACKGROUND", C.bronze, i % 2 == 0 and 0.06 or 0)
        r.stripe:SetAllPoints()
        r.icon = W.Icon(r, 16, nil)
        r.icon:SetPoint("LEFT", 4, 0)
        r.name = ns.Font(r, "bold", 12, C.text)
        r.name:SetPoint("LEFT", 26, 0)
        r.name:SetWidth(104)
        r.choice = ns.Font(r, "body", 12, C.sub)
        r.choice:SetPoint("LEFT", 136, 0)
        r.choice:SetPoint("RIGHT", -56, 0)
        r.time = ns.Font(r, "body", 11, C.muted, "RIGHT")
        r.time:SetPoint("RIGHT", -4, 0)
        r.time:SetWidth(48)
        r:Hide()
        votes.rows[i] = r
    end
    votes:EnableMouseWheel(true)
    votes:SetScript("OnMouseWheel", function(self, delta)
        self.offset = self.offset - (delta > 0 and 1 or -1)
        if self.draw then self:draw() end
    end)
    detail.votes = votes
end

-- "19:02" for a vote of today, else its day ("dec. 9.")
local function VoteTime(ts)
    local now = Raid.Now()
    if date("%Y%m%d", ts) == date("%Y%m%d", now) then return date("%H:%M", ts) end
    return (UI.FormatDay(ts):match(", (.+)$")) or UI.FormatDay(ts)
end

local function ShowVotes(votes, poll, res)
    local list = res.votes
    votes.title:SetText(format(L.votesTitle, res.voters))
    local function draw(self)
        local n = #list
        self.offset = math.max(0, math.min(self.offset, n - VOTE_ROWS))
        for i, r in ipairs(self.rows) do
            local rec = list[self.offset + i]
            if rec then
                local d = rec.data
                if not W.SetClassIcon(r.icon, d.class) then W.SetIcon(r.icon, ICONS.people) end
                r.name:SetText(Plain(d.player))
                r.name:SetTextColor(ns.ClassColor(d.class))
                r.choice:SetText(Plain(P.ChoiceText(poll, d.choices)))
                r.time:SetText(VoteTime(rec.ts))
                r.rec = rec
                r:Show()
            else
                r.rec = nil
                r:Hide()
            end
        end
        self.page:SetText(n > VOTE_ROWS and format(L.page, self.offset + 1, self.offset + VOTE_ROWS, n) or "")
        self.empty:SetShown(n == 0)
    end
    votes.draw = draw
    draw(votes)
end

local function ShowDetail(panel, rec, officer, inGuild)
    local detail = panel.detail
    local hd, opts, bar = detail.header, detail.opts, detail.bar
    local d = rec.data
    local now = Raid.Now()
    local open = P.IsOpen(rec, now)
    if detail.rec == nil or detail.rec.id ~= rec.id then opts.offset, detail.votes.offset = 0, 0 end
    detail.rec = rec
    if pv.pendingFor ~= rec.id then pv.pendingFor, pv.pending, pv.editing, pv.err = rec.id, {}, false, nil end
    local mine = P.MyVote(rec.id)
    local voting = open and inGuild and (mine == nil or pv.editing)
    if not voting then pv.editing = false end
    local res = P.Results(rec.id)

    -- header
    W.SetIcon(hd.icon, open and ICONS.note or ICONS.check)
    hd.title:SetText(Plain(d.title))
    hd.question:SetText(Plain(d.question))
    hd.voters:SetText(format(L.voters, res.voters))
    local ended = P.EndedAt(rec)
    if open then hd.when:SetText(format(L.left, format(L.ends, UI.FormatWhen(ended)), P.Left(ended - now)))
    else hd.when:SetText(format(L.ended, UI.FormatWhen(ended))) end
    local sc = open and C.green or C.muted
    hd.status:Set(open and L.open or L.shut, sc, sc, 0.18, sc, 0.6)
    hd.rec = rec
    PlaceHeader(hd, rec, officer)

    -- the answers: a radio button or a check box, the bar, the count and the percentage
    local list = P.Options(rec)
    local ticked = voting and pv.pending or (mine and mine.data.choices) or {}
    local shown = opts:Visible(#list)
    opts.offset = math.max(0, math.min(opts.offset, #list - shown))
    for i, row in ipairs(opts.rows) do
        local o = i <= shown and list[opts.offset + i]
        if o then
            row.optId, row.multi = o.id, d.multi and true or false
            row.round:SetShown(not row.multi)
            row.square:SetShown(row.multi)
            local on = ticked[o.id] == true
            row.dot:SetShown(on and not row.multi)
            row.check:SetShown(on and row.multi)
            row.ticked = on
            row.text:SetText(Plain(o.text))
            row.count:SetText(format(L.votes, res.counts[o.id] or 0))
            local pct = res.percent[o.id] or 0
            row.pct:SetText(pct .. "%")
            local trackW = (tonumber(row.track:GetWidth()) or 0)
            row.fill:SetWidth(math.max(1, trackW * pct / 100))
            row.fill:SetShown(pct > 0)
            row.glass.line:SetColor(on and C.gold or C.bronze, on and 0.8 or 0.28)
            if voting then row:Enable() else row:Disable() end
            row:Show()
        else
            row.optId, row.ticked = nil, nil
            row:Hide()
        end
    end
    opts.more:SetText(#list > shown and format(L.page, opts.offset + 1, opts.offset + shown, #list) or "")

    -- the bar: vote (Szavazat leadása), our vote (Szavazat módosítása) or the poll closed
    local right
    bar.submit:SetShown(voting)
    bar.cancel:SetShown(voting and pv.editing)
    bar.change:SetShown(open and inGuild and not voting and mine ~= nil)
    bar.icon:SetShown(not voting and mine ~= nil)
    if voting then
        SetUsable(bar.submit, next(pv.pending) ~= nil)
        right = pv.editing and bar.cancel or bar.submit
        bar.text:SetText(pv.err or (d.multi and L.pickMulti or L.pickSingle))
        bar.text:SetTextColor(unpack(pv.err and C.kill or C.sub))
    elseif mine then
        right = open and bar.change or nil
        bar.text:SetText(format("%s%s|r %s", ns.Hex(C.green), open and L.voted or L.yours,
            Plain(P.ChoiceText(rec, mine.data.choices))))
        bar.text:SetTextColor(unpack(C.text))
    else
        bar.text:SetText(L.notVoted)
        bar.text:SetTextColor(unpack(C.muted))
    end
    bar.icon:SetVertexColor(C.green[1], C.green[2], C.green[3], 1)
    bar.glass.line:SetColor(mine and not voting and C.green or C.bronze, mine and not voting and 0.6 or 0.28)
    bar.text:ClearAllPoints()
    if bar.icon:IsShown() then bar.text:SetPoint("LEFT", bar.icon, "RIGHT", 8, 0) else bar.text:SetPoint("LEFT", 14, 0) end
    if right then bar.text:SetPoint("RIGHT", right, "LEFT", -10, 0) else bar.text:SetPoint("RIGHT", -14, 0) end
    bar.voting = voting

    -- Részletek and Szavazatok (N)
    local v = detail.info.values
    v.creator:SetText(Plain(d.creator or rec.author))
    v.created:SetText(UI.FormatWhen(d.created))
    v.kind:SetText(d.multi and L.multi or L.single)
    v.visibility:SetText(L.guild)
    ShowVotes(detail.votes, rec, res)
end

---------------------------------------------------------------------------
-- The form: a new poll or an edit (officers)
---------------------------------------------------------------------------
local function BuildForm(panel, content)
    local p = W.Panel(content)
    p:SetAllPoints(content)
    panel.form = p
    p.heading = ns.Font(p, "title", 20, C.bronze)
    p.heading:SetPoint("TOPLEFT", 16, -14)
    local fields = {}
    p.fields = fields
    local function Label(text, y)
        local fs = ns.Font(p, "label", 13, C.goldSoft)
        fs:SetPoint("TOPLEFT", p, "TOPLEFT", FORM_LX, y - 6)
        fs:SetText(text)
        return fs
    end
    local function Err(holder)
        local e = ns.Font(p, "body", 11, C.kill)
        e:SetPoint("TOPLEFT", holder, "BOTTOMLEFT", 2, -2)
        e:SetText("")
        return e
    end
    local function Row(key, label, y, holder)
        Label(label, y)
        holder:SetPoint("TOPLEFT", p, "TOPLEFT", FORM_FX, y)
        holder.err = Err(holder)
        fields[key] = holder
        return holder
    end
    Row("title", L.fTitle, -50, W.Edit(p, "KodoTimesRaidPollFormTitle", 300, 26))
    fields.title:SetMaxBytes(P.TITLE_MAX)
    Row("question", L.fQuestion, -94, W.Edit(p, "KodoTimesRaidPollFormQuestion", 420, 26))
    fields.question:SetMaxBytes(P.QUESTION_MAX)

    local kind = CreateFrame("Frame", "KodoTimesRaidPollFormKind", p)
    kind:SetSize(2 * 124 + 8, 34)
    kind.glass = W.Glass(kind, { radius = 8, alpha = 0.2, shadow = false })
    kind.buttons = {}
    for i, key in ipairs({ "single", "multi" }) do
        local b = W.Button(kind, key == "multi" and L.kindMulti or L.kindSingle, 120, 28, "KodoTimesRaidPollFormKind_" .. key)
        b:SetPoint("LEFT", 4 + (i - 1) * 124, 0)
        b:SetScript("OnClick", function() p:SelectKind(key == "multi") end)
        kind.buttons[key] = b
    end
    Row("multi", L.fKind, -138, kind)

    Row("deadline", L.fDeadline, -186, W.Edit(p, "KodoTimesRaidPollFormDeadline", 140, 26))
    p.hint = ns.Font(p, "body", 11, C.muted)
    p.hint:SetPoint("LEFT", fields.deadline, "RIGHT", 10, 0)
    p.hint:SetText(L.dateHint)

    -- the answers: two columns of five, each with its delete button; "+ Válasz hozzáadása" under them
    Label(L.fOptions, -232)
    p.opts = {}
    for i = 1, P.OPTIONS_MAX do
        local e = W.Edit(p, "KodoTimesRaidPollFormOpt" .. i, 190, 26)
        e:SetMaxBytes(P.OPTION_MAX)
        local del = W.Button(p, "", 26, 26, "KodoTimesRaidPollFormOptDel" .. i, nil, ICONS.delete)
        del.tip = L.removeTip
        del.index = i
        del:SetScript("OnClick", function(self) p:RemoveOption(self.index) end)
        e.del = del
        p.opts[i] = e
    end
    p.add = W.Button(p, L.addOption, 190, 26, "KodoTimesRaidPollFormOptAdd")
    p.add:SetPoint("TOPLEFT", p, "TOPLEFT", FORM_FX, -394)
    p.add:SetScript("OnClick", function() p:AddOption() end)
    p.lockNote = ns.Font(p, "body", 12, C.goldSoft)
    p.lockNote:SetPoint("TOPLEFT", p, "TOPLEFT", FORM_FX, -400)
    p.lockNote:SetPoint("RIGHT", -16, 0)
    p.lockNote:SetText(L.locked)
    p.optErr = ns.Font(p, "body", 11, C.kill)
    p.optErr:SetPoint("TOPLEFT", p, "TOPLEFT", FORM_FX, -424)
    p.optErr:SetPoint("RIGHT", -16, 0)
    p.general = ns.Font(p, "bold", 12, C.kill)
    p.general:SetPoint("TOPLEFT", p, "TOPLEFT", FORM_FX, -440)
    p.general:SetPoint("RIGHT", -16, 0)
    p.save = W.Button(p, L.publish, 170, 32, "KodoTimesRaidPollFormSave", C.horde)
    p.save:SetPoint("TOPLEFT", p, "TOPLEFT", FORM_FX, -458)
    p.save:SetScript("OnClick", function() p:Submit() end)
    p.cancel = W.Button(p, L.cancel, 110, 32, "KodoTimesRaidPollFormCancel")
    p.cancel:SetPoint("LEFT", p.save, "RIGHT", 10, 0)
    p.cancel:SetScript("OnClick", function()
        pv.form = nil
        UI.Refresh()
    end)

    -- the columns as wide as the panel lets them (two of 190 + 30 px from 880 wide on)
    function p:Fit()
        local width = tonumber(self:GetWidth()) or 0
        if width <= FORM_FX then return end
        fields.question:SetWidth(math.min(420, width - FORM_FX - 16))
        local colW = floor((width - FORM_FX - 16 - 12) / 2)
        self.colW = colW
        for i, e in ipairs(self.opts) do
            local col, line = i <= 5 and 0 or 1, (i - 1) % 5
            e:SetWidth(colW - 30)
            e:ClearAllPoints()
            e:SetPoint("TOPLEFT", self, "TOPLEFT", FORM_FX + col * (colW + 12), -232 - line * 32)
            e.del:ClearAllPoints()
            e.del:SetPoint("LEFT", e, "RIGHT", 4, 0)
        end
    end
    p:SetScript("OnSizeChanged", function(self) self:Fit() end)

    function p:Mark(key, msg)
        local h = fields[key]
        if not h then return end
        h.err:SetText(msg or "")
        h.glass.line:SetColor(msg and C.kill or C.bronze, msg and 0.95 or 0.28)
    end
    function p:ClearMarks()
        for key in pairs(fields) do self:Mark(key, nil) end
        for _, e in ipairs(self.opts) do e.glass.line:SetColor(C.bronze, 0.28) end
        self.optErr:SetText("")
        self.general:SetText("")
    end
    function p:SelectKind(multi)
        if self.locked then return end
        self.multi = multi and true or false
        kind.buttons.single:SetActive(not self.multi)
        kind.buttons.multi:SetActive(self.multi)
    end
    -- how many answers are shown, their ids kept with them (self.ids[i]: the stable id, nil for a new answer)
    function p:ShowOptions()
        for i, e in ipairs(self.opts) do
            local on = i <= self.count
            e:SetShown(on)
            e.del:SetShown(on and not self.locked and self.count > P.OPTIONS_MIN)
            SetUsable(e, not self.locked)
        end
        self.add:SetShown(not self.locked and self.count < P.OPTIONS_MAX)
        self.lockNote:SetShown(self.locked and true or false)
        SetUsable(kind.buttons.single, not self.locked)
        SetUsable(kind.buttons.multi, not self.locked)
    end
    function p:AddOption()
        if self.locked or self.count >= P.OPTIONS_MAX then return end
        self.count = self.count + 1
        self.ids[self.count] = nil
        self.opts[self.count]:SetText("")
        self:ShowOptions()
    end
    function p:RemoveOption(i)
        if self.locked or self.count <= P.OPTIONS_MIN or i > self.count then return end
        for k = i, self.count - 1 do
            self.opts[k]:SetText(self.opts[k + 1]:GetText() or "")
            self.ids[k] = self.ids[k + 1]
        end
        self.opts[self.count]:SetText("")
        self.ids[self.count] = nil
        self.count = self.count - 1
        self:ShowOptions()
    end
    -- fill the form: rec = nil for a new poll (two empty answers, single, tomorrow 20:00)
    function p:Open(rec)
        self.rec = rec
        self:Fit()
        self:ClearMarks()
        local d = rec and rec.data or {}
        self.heading:SetText(rec and L.formEdit or L.formNew)
        fields.title:SetText(d.title or "")
        fields.question:SetText(d.question or "")
        local deadline = tonumber(d.deadline)
        if not deadline then
            local t = date("*t", Raid.Now() + 86400)
            deadline = time({ year = t.year, month = t.month, day = t.day, hour = 20, min = 0, sec = 0 })
        end
        fields.deadline:SetText(UI.FormatInput(deadline))
        self.locked = false
        self:SelectKind(d.multi)
        self.ids = {}
        local list = P.Options(rec)
        self.count = math.max(P.OPTIONS_MIN, #list)
        for i, e in ipairs(self.opts) do
            e:SetText(list[i] and list[i].text or "")
            self.ids[i] = list[i] and list[i].id or nil
        end
        self.locked = rec ~= nil and P.HasVotes(rec.id)
        self:ShowOptions()
        self.save:SetLabel(rec and L.save or L.publish)
    end
    function p:Submit()
        self:ClearMarks()
        local deadlineText = Trim(fields.deadline:GetText())
        local deadline = UI.ParseInput(deadlineText)
        local options = {}
        for i = 1, self.count do
            options[#options + 1] = { id = self.ids[i], text = Trim(self.opts[i]:GetText()) }
        end
        local f = { title = fields.title:GetText(), question = fields.question:GetText(), multi = self.multi,
                    deadline = deadline, options = options }
        local errs = {}
        if not deadline then errs.deadline = deadlineText ~= "" and L.badDate or L.needDeadline
        elseif deadline <= Raid.Now() and (not self.rec or deadline ~= tonumber(self.rec.data.deadline)) then
            errs.deadline = L.pastDeadline
        end
        -- the poll's own rules on what is typed (the answers under stand-in ids), so every field is marked at once
        local typed = {}
        for i, o in ipairs(options) do typed[format("o%x", i)] = { text = o.text, order = i } end
        local check = P.ValidatePoll({ title = f.title, question = f.question, multi = f.multi, deadline = deadline or 1,
                                       created = 1, options = typed }) or {}
        for k, m in pairs(check) do if not errs[k] then errs[k] = m end end
        local rec, saveErrs
        if not next(errs) then
            rec, saveErrs = P.Save(self.rec and self.rec.id, f, self.rec and self.rec.v)
            errs = saveErrs or {}
        end
        if not rec then
            for key, msg in pairs(errs) do
                if key == "options" then
                    self.optErr:SetText(msg)
                    for i = 1, self.count do
                        if Trim(self.opts[i]:GetText()) == "" or msg ~= L.emptyOption then
                            self.opts[i].glass.line:SetColor(C.kill, 0.95)
                        end
                    end
                elseif fields[key] then self:Mark(key, msg)
                else self.general:SetText(msg) end
            end
            return false
        end
        pv.form, pv.selected = nil, rec.id
        UI.Refresh()
        return true
    end
    return p
end

local function Build(panel)
    BuildSide(panel)
    local content = CreateFrame("Frame", nil, panel)
    content:SetPoint("TOPLEFT", panel.side, "TOPRIGHT", 14, 0)
    content:SetPoint("BOTTOMRIGHT")
    panel.content = content
    local empty = W.Panel(content)
    empty:SetAllPoints(content)
    empty.text = ns.Font(empty, "body", 15, C.muted, "CENTER")
    empty.text:SetPoint("CENTER")
    empty.text:SetWidth(360)
    empty.text:SetWordWrap(true)
    panel.empty = empty
    local detail = CreateFrame("Frame", nil, content)
    detail:SetAllPoints(content)
    panel.detail = detail
    detail.header = BuildHeader(panel, detail)
    BuildOptions(panel, detail)
    BuildBar(panel, detail)
    BuildBottom(detail)
    detail.opts:SetPoint("TOPLEFT", detail.header, "BOTTOMLEFT", 0, -8)
    detail.opts:SetPoint("TOPRIGHT", detail.header, "BOTTOMRIGHT", 0, -8)
    detail.opts:SetPoint("BOTTOMLEFT", detail.bar, "TOPLEFT", 0, 8)
    detail.opts:SetPoint("BOTTOMRIGHT", detail.bar, "TOPRIGHT", 0, 8)
    BuildForm(panel, content)
    -- a deadline passing moves the poll to Lezárt szavazások while the tab is open: looked at every 15 s
    panel.tick = 0
    panel:SetScript("OnUpdate", function(self, elapsed)
        self.tick = self.tick + (tonumber(elapsed) or 0)
        if self.tick < 15 then return end
        self.tick = 0
        if not pv.form then Show(self) end
    end)
end

function Show(panel)
    local officer, inGuild = Raid.CanOfficer(), Raid.Bucket() ~= nil
    if not officer or not inGuild then pv.form = nil end
    panel.side.new:SetShown(officer and inGuild)
    local active, closed = {}, {}
    if inGuild then active, closed = P.Split() end
    local selected
    for _, list in ipairs({ active, closed }) do
        for _, rec in ipairs(list) do if rec.id == pv.selected then selected = rec end end
    end
    if not selected and not pv.form then
        selected = active[1] or closed[1]
        pv.selected = selected and selected.id or nil
    end
    local groups = { { key = "active", list = active }, { key = "closed", list = closed } }
    PlaceSide(panel, groups, officer and inGuild)
    panel.groups = groups
    panel.form:SetShown(pv.form ~= nil)
    panel.detail:SetShown(pv.form == nil and selected ~= nil)
    panel.empty:SetShown(pv.form == nil and selected == nil)
    if pv.form then return end
    if selected then
        ShowDetail(panel, selected, officer, inGuild)
    else
        panel.detail.rec = nil
        panel.empty.text:SetText(not inGuild and L.noGuild
            or (#active + #closed == 0) and (L.none .. "\n" .. (officer and L.noneOfficer or L.noneMember)) or L.pick)
    end
end
P.Show = Show

UI.RegisterTab("main", { id = "polls", label = L.tab, order = 50, icon = UI.ICONS.polls, build = Build, show = Show })
