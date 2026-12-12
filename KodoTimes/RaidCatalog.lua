-- Kodo Times - the raids an event can be made for (Raid Management, 0.11.0)
-- Each raid: its in-game icon (a game texture path, nothing bundled), where it is, its boss count and its usual size.
-- 0.14.0: Barrow Deeps at the Winterspring entrance the guild uses, with its 8 bosses (5 open, 3 behind a locked door)
-- 0.15.0: each entry has a kind, "raid" or "bg" (a battleground: Warsong Gulch, Arathi Basin, Darkspear Islands; no
-- Alterac Valley, on purpose). A battleground has a fixed size, no bosses and its own role targets (no tank): an event
-- for it takes that size and starts from those targets. The battleground's id goes into an event's data.raid as a
-- raid's does.
local ADDON_NAME, ns = ...

local RAIDS = {
    { id = "barrow", kind = "raid", name = "Barrow Deeps", size = 10, zone = "Winterspring", bosses = 8,
      icon = "Interface\\Icons\\Spell_Arcane_PortalDarnassus" },
    { id = "hyjal", kind = "raid", name = "Hyjal Summit", size = 20, zone = "Mount Hyjal", bosses = 13,
      icon = "Interface\\Icons\\Spell_Nature_Tranquility" },
    { id = "onyxia", kind = "raid", name = "Onyxia's Lair", size = 40, zone = "Dustwallow Marsh", bosses = 1,
      icon = "Interface\\Icons\\INV_Misc_Head_Dragon_01" },
    -- 0.15.0: the battlegrounds (the zone is where the Horde enters them); targets: tank / healer / melee / ranged
    { id = "wsg", kind = "bg", name = "Warsong Gulch", size = 10, zone = "The Barrens",
      icon = "Interface\\Icons\\INV_Misc_Rune_07", targets = { tank = 0, healer = 3, melee = 4, ranged = 3 } },
    { id = "ab", kind = "bg", name = "Arathi Basin", size = 15, zone = "Arathi Highlands",
      icon = "Interface\\Icons\\INV_Jewelry_Amulet_07", targets = { tank = 0, healer = 4, melee = 6, ranged = 5 } },
    { id = "darkspear", kind = "bg", name = "Darkspear Islands", size = 15, zone = "Durotar",
      icon = "Interface\\Icons\\INV_Misc_Head_Troll_01", targets = { tank = 0, healer = 4, melee = 6, ranged = 5 } },
}
local BY_ID = {}
for _, r in ipairs(RAIDS) do BY_ID[r.id] = r end

-- the role targets a size starts with: tank / healer / melee dps / ranged dps (they always add up to the size)
local TARGETS = {
    [10] = { tank = 2, healer = 3, melee = 2, ranged = 3 },
    [20] = { tank = 2, healer = 4, melee = 7, ranged = 7 },
    [40] = { tank = 4, healer = 8, melee = 14, ranged = 14 },
}

-- a copy, its tables (a battleground's targets) copied too
local function Copy(t)
    local c = {}
    for k, v in pairs(t) do
        if type(v) == "table" then
            local inner = {}
            for k2, v2 in pairs(v) do inner[k2] = v2 end
            v = inner
        end
        c[k] = v
    end
    return c
end

ns.RaidCatalog = {
    SIZES = { 10, 20, 40 },   -- a raid's sizes (the form's size buttons); a battleground's size is its own
    ROLES = { "tank", "healer", "melee", "ranged" },
    KINDS = { "raid", "bg" },
}

-- every entry of the catalogue, in a fixed order (copies: the catalogue itself cannot be changed through them).
-- 0.15.0: kind "raid" or "bg" lists only that kind; no kind lists everything, the raids first.
function ns.RaidCatalog.List(kind)
    local list = {}
    for _, r in ipairs(RAIDS) do
        if kind == nil or r.kind == kind then list[#list + 1] = Copy(r) end
    end
    return list
end

-- 0.15.0: true when id is a battleground of the catalogue (an event's data.raid)
function ns.RaidCatalog.IsBG(id)
    local r = id and BY_ID[id]
    return r ~= nil and r.kind == "bg"
end

-- 0.15.0: a fresh table of the role targets an event for this entry starts from: a battleground's own, a raid's by
-- its size (DefaultTargets); nil for an unknown id
function ns.RaidCatalog.Targets(id)
    local r = id and BY_ID[id]
    if not r then return nil end
    if r.targets then return Copy(r.targets) end
    return ns.RaidCatalog.DefaultTargets(r.size)
end

function ns.RaidCatalog.Get(id)
    local r = id and BY_ID[id]
    return r and Copy(r) or nil
end

-- a fresh table of the default role targets of a 10, 20 or 40 player raid; nil for any other size
function ns.RaidCatalog.DefaultTargets(size)
    local t = TARGETS[tonumber(size) or 0]
    return t and Copy(t) or nil
end
