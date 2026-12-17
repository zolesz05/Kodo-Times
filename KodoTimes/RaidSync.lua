-- Kodo Times - Raid Management sync over the guild (0.11.0)
--
-- Prefix KODORAID, GUILD addon messages only: never a whisper, party, raid or chat line. Unlike the news
-- (MOTEVEPAL), it does not depend on /kodo guild or on being in a raid / battleground: the raid plans always sync.
--
-- Every message: <proto>~<msgid>~<i>~<n>~<chunk>. A longer message is cut into n chunks (each whole message at most
-- 255 bytes, never inside a UTF-8 character) and put together again on the other side. A message from another
-- protocol version is dropped. The joined payload is one of
--   H~<nonce>                         HELLO: I came online, who has the raid data?
--   I~<nonce>~<token>~<key,v,digest;...>  INDEX: what I hold (one answer per HELLO: the others see it and stay quiet)
--   Q~<token>~<key;key;...>           REQ: the INDEX's sender (token) sends these records
--   R~<record>                        REC: one record (RaidData's encoding), on every save and on request
-- Sending goes through a token bucket and waits while in combat; a failed send is tried again.
-- 0.16.1: a large guild's INDEX and records can take longer than 10 s to arrive at 1 message a second, so the
-- receiving side waits for progress, not for a fixed time: the HELLO gives up only after 10 s of silence (or at
-- SYNC_MAX_WAIT), a REQ round counts as a try only when none of its records came in and its source sent nothing (a
-- record with a long description alone takes 10+ s), and records that arrive after the give-up still finish the
-- sync. The messages themselves are unchanged (PROTO 1).
-- 0.16.2: a record saved on this client (a signup, a withdrawal, an officer's edit) is queued urgent: ahead of the bulk
-- sync traffic (INDEX, the answers to a REQ, catch-up re-broadcasts, HELLO, REQ), after the urgent ones already waiting;
-- the bucket and the combat wait stay. A half-built message is kept while its chunks keep coming (PARTIAL_TTL counts
-- from the last new chunk). A record whose type says it waitsFor a record this client has none of (a signup before its
-- event) is set aside, judged again once that record arrives, and dropped at the end of the next full sync.
local ADDON_NAME, ns = ...
local format, random = string.format, math.random

local PREFIX, PROTO = "KODORAID", "1"
local MAX_BYTES = 255
local BUCKET_MAX, BUCKET_RATE = 8, 1      -- at most 8 at once, then 1 message a second
local NO_SOURCE_AFTER = 10                -- seconds without an INDEX, and without any message, after our HELLO: no source
local SYNC_MAX_WAIT = 120                 -- 0.16.1: seconds after our HELLO when it gives up even while messages still come
local REQ_RETRY_AFTER, REQ_TRIES = 10, 3  -- a REQ round with no record coming in is sent again, at most 3 times in all
local SEND_TRIES, SEND_RETRY_AFTER = 3, 2 -- a message the client refused: tried again 2 s later, 3 times in all
local PARTIAL_TTL, SEEN_TTL = 60, 300
local HELD_MAX = 200

local Sync = { PREFIX = PREFIX, PROTO = PROTO, MAX_BYTES = MAX_BYTES, BUCKET_MAX = BUCKET_MAX, BUCKET_RATE = BUCKET_RATE,
    NO_SOURCE_AFTER = NO_SOURCE_AFTER, SYNC_MAX_WAIT = SYNC_MAX_WAIT, stats = { dropped = 0, held = 0, sent = 0 } }
ns.RaidSync = Sync

local token                       -- this session's id: our own messages come back to us over GUILD
local counter = 0
local queue, queued = {}, {}      -- messages waiting for the bucket; queued: REC payloads already waiting
local tokens, lastRefill = BUCKET_MAX, nil
local pumpAt                      -- when the next pump is scheduled
local state = "idle"              -- idle | syncing | synced | noSource | noGuild
local hello                       -- our last HELLO: { nonce, answered, source }
local wants, reqTries, gen = {}, 0, 0
local partial, seen, replyFor, held = {}, {}, {}, {}
local waiting, waitingCount = {}, 0  -- 0.16.2: key of the record they wait for -> records set aside (at most HELD_MAX)
local lastPrune = 0
local lastHeard                   -- 0.16.1: GetTime() of the last chunk from another client (a sync still arriving)
local heard = {}                  -- 0.16.1: session token -> GetTime() of its last chunk (is a REQ's source still sending)
local progressAt = 0              -- 0.16.1: GetTime() of our HELLO or of the last record asked for that came in

local function Token()
    if not token then
        local seed = tostring(UnitName and UnitName("player")) .. tostring(GetTime()) .. tostring(random(0, 0x7FFFFFFF))
        token = ns.Raid.Hash(seed):sub(1, 6)
    end
    return token
end
local function NextId()
    counter = counter + 1
    return Token() .. format("%x", counter)
end

local function InCombat()
    return (InCombatLockdown and InCombatLockdown()) or (UnitAffectingCombat and UnitAffectingCombat("player")) or false
end

local function Changed()
    if ns.RaidUI and ns.RaidUI.Refresh then pcall(ns.RaidUI.Refresh) end
end

---------------------------------------------------------------------------
-- Sending
---------------------------------------------------------------------------
-- one finished message out to the guild; true when it left (or when there is no guild to send to)
local function RawSend(text)
    if not IsInGuild or not IsInGuild() then return true end
    local send = C_ChatInfo and C_ChatInfo.SendAddonMessage or SendAddonMessage
    if not send then return false end
    local ok, res = pcall(send, PREFIX, text, "GUILD")
    return ok and (res == nil or res == true or res == 0)
end

local Pump
local function Schedule(delay)
    local at = GetTime() + math.max(delay, 0.05)
    if pumpAt and pumpAt <= at then return end
    pumpAt = at
    C_Timer.After(at - GetTime(), function()
        if pumpAt ~= at then return end
        pumpAt = nil
        Pump()
    end)
end

function Pump()
    if #queue == 0 or InCombat() then return end   -- combat: PLAYER_REGEN_ENABLED pumps again
    local t = GetTime()
    if lastRefill then tokens = math.min(BUCKET_MAX, tokens + (t - lastRefill) * BUCKET_RATE) end
    lastRefill = t
    while #queue > 0 and tokens >= 1 do
        local item = queue[1]
        tokens = tokens - 1
        if RawSend(item.text) then
            table.remove(queue, 1)
            Sync.stats.sent = Sync.stats.sent + 1
            if item.last and item.done then item.done() end
            if item.last and item.key then queued[item.key] = nil end
        else
            item.tries = (item.tries or 0) + 1
            if item.tries >= SEND_TRIES then
                -- give up on the whole message: its other chunks would be useless. 0.16.2: every chunk of it, wherever
                -- it waits (urgent messages are queued ahead of the bulk ones, so nothing may assume they are adjacent)
                local id = item.id
                for k = #queue, 1, -1 do
                    local q = queue[k]
                    if q.id == id then
                        if q.key then queued[q.key] = nil end
                        table.remove(queue, k)
                    end
                end
            else
                Schedule(SEND_RETRY_AFTER)
                return
            end
        end
        if InCombat() then return end
    end
    if #queue > 0 then Schedule((1 - tokens) / BUCKET_RATE) end
end

-- cut a payload into whole messages of at most MAX_BYTES, never inside a UTF-8 character
function Sync.Envelope(payload, msgid)
    local digits = 1
    while true do
        local room = MAX_BYTES - (#PROTO + 1 + #msgid + 1 + digits + 1 + digits + 1)
        local parts, pos, len = {}, 1, #payload
        while pos <= len do
            local stop = math.min(pos + room - 1, len)
            while stop < len and stop > pos do
                local b = payload:byte(stop + 1)
                if b >= 0x80 and b < 0xC0 then stop = stop - 1 else break end
            end
            parts[#parts + 1] = payload:sub(pos, stop)
            pos = stop + 1
        end
        if #parts == 0 then parts[1] = "" end
        if #tostring(#parts) <= digits then
            local out = {}
            for i, p in ipairs(parts) do out[i] = table.concat({ PROTO, msgid, i, #parts, p }, "~") end
            return out
        end
        digits = #tostring(#parts)
    end
end

-- a raid sync message to the guild (queued, chunked, rate limited); done() runs once its last chunk has left.
-- 0.16.2: urgent (a save made here) goes before the first message that is not urgent, after the urgent ones already
-- waiting, so the urgent ones always lead the queue in the order they came; the rest goes to the end
function ns.RaidSend(payload, done, key, urgent)
    local id = NextId()
    local msgs = Sync.Envelope(payload, id)
    local at = #queue + 1
    if urgent then
        at = 1
        while queue[at] and queue[at].urgent do at = at + 1 end
    end
    for i, text in ipairs(msgs) do
        table.insert(queue, at + i - 1, { text = text, id = id, last = i == #msgs, done = done, key = key,
            urgent = urgent and true or nil })
    end
    Pump()
end

-- one record to every guild member running the addon (every save, and the answer to a REQ); urgent (0.16.2): only a
-- save made on this client (RaidData's Write), never the bulk sync traffic
function Sync.Broadcast(rec, urgent)
    if not rec then return end
    local key = ns.Raid.Key(rec.type, rec.id) .. "@" .. ns.Raid.Digest(rec)
    if queued[key] then return end   -- the very same version is already waiting
    queued[key] = true
    ns.RaidSend("R~" .. ns.Raid.EncodeRecord(rec), nil, key, urgent)
end

---------------------------------------------------------------------------
-- Sync state
---------------------------------------------------------------------------
local function Bucket() return ns.Raid.Ready() and ns.Raid.Bucket() or nil end

local function Pending()
    local n = 0
    for _ in pairs(wants) do n = n + 1 end
    return n
end

local function Done()
    -- 0.16.2: what still waits for a record the full sync did not bring is dropped
    for dep, list in pairs(waiting) do
        Sync.stats.dropped = Sync.stats.dropped + #list
        waiting[dep] = nil
    end
    waitingCount = 0
    state = "synced"
    local b = Bucket()
    if b then b.lastSync = ns.Raid.Now() end
    Changed()
end

-- state: idle | syncing | synced | noSource | noGuild; lastSync: server time of the last successful sync
function Sync.Status()
    local b = Bucket()
    return { state = (ns.Raid.Ready() and not b) and "noGuild" or state, lastSync = b and b.lastSync or nil,
        pending = Pending(), queued = #queue }
end

local function SendReq(source, my)
    local keys = {}
    for key in pairs(wants) do keys[#keys + 1] = ns.Raid.Esc(key) end
    if #keys == 0 then return end
    table.sort(keys)
    reqTries = reqTries + 1
    -- 0.16.1: a round in which records came in, or the source kept sending (its queue is in order: ours come after
    -- what it sends now), is not a try; the source's sending alone counts until SYNC_MAX_WAIT after the HELLO or the
    -- last record that came in
    local left = #keys
    local function Check()
        if gen ~= my or not next(wants) then return end
        local now, t = Pending(), GetTime()
        local sending = heard[source] and t - heard[source] < REQ_RETRY_AFTER and t - progressAt < SYNC_MAX_WAIT
        if now < left or sending then
            left = now
            C_Timer.After(REQ_RETRY_AFTER, Check)
        elseif reqTries < REQ_TRIES then SendReq(source, my)
        else
            -- 0.16.1: wants stay, so a record that still comes in finishes the sync (Settle)
            state = "noSource"
            Changed()
        end
    end
    ns.RaidSend("Q~" .. source .. "~" .. table.concat(keys, ";"), function() C_Timer.After(REQ_RETRY_AFTER, Check) end)
end

-- ask the guild for the raid data (at login, and with the Újraszinkronizálás button)
function Sync.Resync()
    if not ns.Raid.Ready() then return false end
    if not Bucket() then state = "noGuild"; Changed(); return false end
    gen = gen + 1
    local my = gen
    wants, reqTries, progressAt = {}, 0, GetTime()
    hello = { nonce = NextId(), answered = false }
    state = "syncing"
    Changed()
    local h = hello
    ns.RaidSend("H~" .. h.nonce, function()
        -- counted from when the HELLO really left (combat may hold it back)
        local left = GetTime()
        local function Check()
            if gen ~= my or h.answered then return end
            -- 0.16.1: messages still coming in (a long INDEX, say): wait until 10 s of silence, at most SYNC_MAX_WAIT
            local now = GetTime()
            if lastHeard and now - lastHeard < NO_SOURCE_AFTER and now - left < SYNC_MAX_WAIT then
                C_Timer.After(math.min(lastHeard + NO_SOURCE_AFTER, left + SYNC_MAX_WAIT) - now, Check)
                return
            end
            state = "noSource"
            Changed()
        end
        C_Timer.After(NO_SOURCE_AFTER, Check)
    end)
    return true
end

---------------------------------------------------------------------------
-- Receiving
---------------------------------------------------------------------------
local function SendIndex(nonce)
    local entries = {}
    for key, rec in pairs(ns.Raid.Records()) do
        entries[#entries + 1] = ns.Raid.Esc(key) .. "," .. rec.v .. "," .. ns.Raid.Digest(rec)
    end
    table.sort(entries)
    ns.RaidSend("I~" .. nonce .. "~" .. Token() .. "~" .. table.concat(entries, ";"))
end

local function OnHello(nonce)
    if not nonce or nonce == "" or not Bucket() then return end
    -- only a client that has something to give (or has synced) answers; the first answer silences the others
    if not next(ns.Raid.Records()) and state ~= "synced" then return end
    replyFor[nonce] = true
    C_Timer.After(1 + random() * 3, function()
        if not replyFor[nonce] then return end
        replyFor[nonce] = nil
        SendIndex(nonce)
    end)
end

local function OnIndex(rest)
    local nonce, source, list = rest:match("^([^~]*)~([^~]*)~(.*)$")
    if not nonce then return end
    replyFor[nonce] = nil                       -- somebody answered that HELLO: no need for ours
    if not hello or nonce ~= hello.nonce or source == "" then return end
    local first = not hello.answered
    hello.answered = true
    local records, remote = ns.Raid.Records(), {}
    for entry in list:gmatch("[^;]+") do
        local k, v, d = entry:match("^([^,]+),(%d+),(%x+)$")
        if k then remote[ns.Raid.Unesc(k)] = { v = tonumber(v), d = d } end
    end
    local added = false
    for key, r in pairs(remote) do
        local mine = records[key]
        local same = mine and (ns.Raid.Digest(mine) == r.d or (mine.conflict and ns.Raid.Digest(mine.conflict) == r.d))
        if not wants[key] and (not mine or r.v > mine.v or (r.v == mine.v and not same)) then
            wants[key] = true
            added = true
        end
    end
    -- what the source lacks or holds older (an officer who edited offline): send it to the guild
    for key, rec in pairs(records) do
        local r = remote[key]
        if not r or rec.v > r.v or (rec.v == r.v and ns.Raid.Digest(rec) ~= r.d) then Sync.Broadcast(rec) end
    end
    if added then
        if first then reqTries = 0 end
        -- 0.16.1: an answer after the give-up: syncing again
        if state == "noSource" then state = "syncing"; Changed() end
        SendReq(source, gen)
    elseif not next(wants) then
        Done()
    end
end

local function OnReq(rest)
    local target, list = rest:match("^([^~]*)~(.*)$")
    if not target or target ~= Token() then return end
    local records = ns.Raid.Records()
    for k in list:gmatch("[^;]+") do
        local rec = records[ns.Raid.Unesc(k)]
        if rec then Sync.Broadcast(rec) end
    end
end

-- a record we asked for has arrived, taken or not: it is no longer missing (a rejected one would
-- otherwise be asked for again and again until the sync gave up as noSource). 0.16.1: the last one finishes the sync
-- even after the give-up (noSource), as the records that were asked for kept coming
local function Settle(rtype, id)
    local key = ns.Raid.Key(rtype, id)
    if wants[key] then
        wants[key] = nil
        progressAt = GetTime()
        if (state == "syncing" or state == "noSource") and not next(wants) then Done() end
    end
end

local function Accept(rec)
    -- 0.16.2: decided by a record this client has none of yet (a signup before its event): set aside until it arrives
    local spec = ns.Raid.Type(rec.type)
    local dep = spec and spec.waitsFor and spec.waitsFor(rec)
    if dep then
        local list = waiting[dep] or {}
        local digest, dup = ns.Raid.Digest(rec), false
        -- the very same version already set aside (sent again, or answering a REQ) is not kept twice
        for _, r in ipairs(list) do dup = dup or ns.Raid.Digest(r) == digest end
        if dup then return Settle(rec.type, rec.id) end
        if waitingCount < HELD_MAX then
            list[#list + 1] = rec
            waiting[dep] = list
            waitingCount = waitingCount + 1
            Sync.stats.held = Sync.stats.held + 1
        else
            Sync.stats.dropped = Sync.stats.dropped + 1
        end
        Settle(rec.type, rec.id)
        return
    end
    local ok = ns.Raid.Authorize(rec)
    if ok == nil then
        -- the roster is not loaded yet: decided on the next GUILD_ROSTER_UPDATE
        if #held < HELD_MAX then held[#held + 1] = rec; Sync.stats.held = Sync.stats.held + 1 end
    elseif ok then
        ns.Raid.Merge(rec)
    else
        Sync.stats.dropped = Sync.stats.dropped + 1   -- its author may not write this (a member's event, say)
    end
    Settle(rec.type, rec.id)
end

local function OnRec(rest)
    local rec = ns.Raid.DecodeRecord(rest)
    if not rec then
        Sync.stats.dropped = Sync.stats.dropped + 1
        -- unreadable (a later version's data, say), yet its key may be one we asked for
        local rtype, id = rest:match("^([^~]+)~([^~]+)~")
        if rtype then Settle(ns.Raid.Unesc(rtype), ns.Raid.Unesc(id)) end
        return
    end
    local spec = ns.Raid.Type(rec.type)
    if not rec.deleted and spec and spec.validate and spec.validate(rec.data) then
        Sync.stats.dropped = Sync.stats.dropped + 1   -- not a valid record of its type
        Settle(rec.type, rec.id)
        return
    end
    Accept(rec)
end

local function Prune(now)
    if now - lastPrune < 30 then return end
    lastPrune = now
    for k, p in pairs(partial) do if now - p.t > PARTIAL_TTL then partial[k] = nil end end
    for k, t in pairs(seen) do if now - t > SEEN_TTL then seen[k] = nil end end
    for k, t in pairs(heard) do if now - t > SEEN_TTL then heard[k] = nil end end
end

-- 0.16.2: the record they wait for has arrived: the records set aside for it are judged as if they came now, a frame
-- later (not inside the Merge that fired this, so no merge runs inside another)
ns.Raid.OnChange(function(rec)
    local dep = rec and ns.Raid.Key(rec.type, rec.id)
    local list = dep and waiting[dep]
    if not list then return end
    waiting[dep] = nil
    waitingCount = waitingCount - #list
    C_Timer.After(0, function()
        for _, r in ipairs(list) do Accept(r) end
    end)
end)

local HANDLERS = { H = OnHello, I = OnIndex, Q = OnReq, R = OnRec }
local secret = issecretvalue or function() return false end

-- CHAT_MSG_ADDON with our prefix (forwarded by Pals.lua)
function Sync.OnMessage(prefix, msg, chan, sender)
    if prefix ~= PREFIX or chan ~= "GUILD" or not ns.Raid.Ready() then return end
    if type(msg) ~= "string" or type(sender) ~= "string" or secret(msg) or secret(sender) then return end
    local proto, msgid, i, n, chunk = msg:match("^([^~]*)~([^~]+)~(%d+)~(%d+)~(.*)$")
    if proto ~= PROTO then Sync.stats.dropped = Sync.stats.dropped + 1; return end   -- other version or garbage
    if msgid:sub(1, #Token()) == Token() then return end                          -- our own, echoed back
    i, n = tonumber(i), tonumber(n)
    if i < 1 or i > n or n > 500 then return end
    local now = GetTime()
    lastHeard = now   -- 0.16.1: a chunk of a longer message counts too: the HELLO keeps waiting while it comes
    heard[msgid:sub(1, #Token())] = now
    Prune(now)
    local key = sender .. "\001" .. msgid
    if seen[key] then return end
    local payload
    if n == 1 then
        payload = chunk
    else
        local p = partial[key]
        if not p then p = { n = n, parts = {}, got = 0, t = now }; partial[key] = p end
        if p.n ~= n then return end
        -- 0.16.2: PARTIAL_TTL counts from the last new chunk, so a long message is kept while its chunks keep coming
        if not p.parts[i] then p.parts[i] = chunk; p.got = p.got + 1; p.t = now end
        if p.got < n then return end
        partial[key] = nil
        payload = table.concat(p.parts)
    end
    seen[key] = now
    local kind, rest = payload:match("^(%u)~(.*)$")
    local handler = kind and HANDLERS[kind]
    if handler then handler(rest) end
end

---------------------------------------------------------------------------
-- Events
---------------------------------------------------------------------------
local function RequestRoster()
    if C_GuildInfo and C_GuildInfo.GuildRoster then pcall(C_GuildInfo.GuildRoster)
    elseif GuildRoster then pcall(GuildRoster) end
end

local ev = CreateFrame("Frame")
for _, e in ipairs({ "PLAYER_LOGIN", "GUILD_ROSTER_UPDATE", "PLAYER_REGEN_ENABLED" }) do pcall(ev.RegisterEvent, ev, e) end
ev:SetScript("OnEvent", function(_, e)
    if not ns.Raid.Ready() then return end   -- dormant next to an old install, or not loaded yet
    if e == "PLAYER_LOGIN" then
        RequestRoster()
        -- full sync once the guild and its roster are known; later changes come one REC at a time
        C_Timer.After(10, function() Sync.Resync() end)
    elseif e == "GUILD_ROSTER_UPDATE" then
        if #held > 0 and ns.Raid.RosterReady() then
            local list = held
            held = {}
            for _, rec in ipairs(list) do Accept(rec) end
        end
    elseif e == "PLAYER_REGEN_ENABLED" then
        C_Timer.After(1, Pump)
    end
end)
