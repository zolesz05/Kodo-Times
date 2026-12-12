-- Kodo Times - the raids an event can be made for (Raid Management, 0.11.0)
-- Each raid: its in-game icon (a game texture path, nothing bundled), where it is, its boss count and its usual size.
-- 0.14.0: Barrow Deeps at the Winterspring entrance the guild uses, with its 8 bosses (5 open, 3 behind a locked door)
local ADDON_NAME, ns = ...

local RAIDS = {
    { id = "barrow", name = "Barrow Deeps", size = 10, zone = "Winterspring", bosses = 8,
      icon = "Interface\\Icons\\Spell_Arcane_PortalDarnassus" },
    { id = "hyjal", name = "Hyjal Summit", size = 20, zone = "Mount Hyjal", bosses = 13,
      icon = "Interface\\Icons\\Spell_Nature_Tranquility" },
    { id = "onyxia", name = "Onyxia's Lair", size = 40, zone = "Dustwallow Marsh", bosses = 1,
      icon = "Interface\\Icons\\INV_Misc_Head_Dragon_01" },
}
local BY_ID = {}
for _, r in ipairs(RAIDS) do BY_ID[r.id] = r end

-- the role targets a size starts with: tank / healer / melee dps / ranged dps (they always add up to the size)
local TARGETS = {
    [10] = { tank = 2, healer = 3, melee = 2, ranged = 3 },
    [20] = { tank = 2, healer = 4, melee = 7, ranged = 7 },
    [40] = { tank = 4, healer = 8, melee = 14, ranged = 14 },
}

local function Copy(t)
    local c = {}
    for k, v in pairs(t) do c[k] = v end
    return c
end

ns.RaidCatalog = {
    SIZES = { 10, 20, 40 },
    ROLES = { "tank", "healer", "melee", "ranged" },
}

-- every raid of the catalogue, in a fixed order (copies: the catalogue itself cannot be changed through them)
function ns.RaidCatalog.List()
    local list = {}
    for i, r in ipairs(RAIDS) do list[i] = Copy(r) end
    return list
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
