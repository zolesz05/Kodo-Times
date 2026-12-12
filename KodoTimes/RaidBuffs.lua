-- Kodo Times - Raid Management buffs (0.12.0): which raid buffs an event will have, from the classes going
--
-- Worked out on this client from a fixed class -> buff table: nothing is stored or synced. Who counts: the roster's
-- teams (RaidRoster.lua; the reserve does not count), or while the event has no roster, the Jön and Talán signups.
-- A buff a talent gives (Leader of the Pack, Blessing of Kings ...) is only "Valószínű": the client cannot see another
-- player's talents. Leader of the Pack counts only from a druid with the DPS role (a feral damage dealer).
-- Shaman totems and paladin blessings are listed for the player's faction, the others' only when someone gives them.
-- Shown on the Buffok tab and in Áttekintés' Raid buff lefedettség block.
-- 0.12.11: an event of 2 raids with a roster shows the A raid's and the B raid's coverage apart (a buff helps only
-- the raid its giver is in); without a roster it stays one list from the signups, which belong to no raid.
local ADDON_NAME, ns = ...
local C = ns.C
local format = string.format
local Raid, UI, S, RR = ns.Raid, ns.RaidUI, ns.RaidSignups, ns.RaidRoster
local W = UI.Widgets

local B = {}
ns.RaidBuffs = B

local I = "Interface\\Icons\\"
-- talent: a talent gives it (Valószínű at best); role: only from players with this role; faction: listed for it only
local BUFFS = {
    { id = "intellect", name = "Arcane Intellect", class = "MAGE", icon = I .. "Spell_Holy_MagicalSentry" },
    { id = "fortitude", name = "Power Word: Fortitude", class = "PRIEST", icon = I .. "Spell_Holy_WordFortitude" },
    { id = "spirit", name = "Divine Spirit", class = "PRIEST", talent = true, icon = I .. "Spell_Holy_DivineSpirit" },
    { id = "shadowprot", name = "Shadow Protection", class = "PRIEST", icon = I .. "Spell_Shadow_AntiShadow" },
    { id = "wild", name = "Mark of the Wild", class = "DRUID", icon = I .. "Spell_Nature_Regeneration" },
    { id = "pack", name = "Leader of the Pack", class = "DRUID", role = "DPS", talent = true,
      icon = I .. "Spell_Nature_UnyeildingStamina" },
    { id = "shout", name = "Battle Shout", class = "WARRIOR", icon = I .. "Ability_Warrior_BattleShout" },
    { id = "trueshot", name = "Trueshot Aura", class = "HUNTER", talent = true, icon = I .. "Ability_TrueShot" },
    { id = "bloodpact", name = "Blood Pact", class = "WARLOCK", icon = I .. "Spell_Shadow_BloodBoil" },
    { id = "windfury", name = "Windfury Totem", class = "SHAMAN", faction = "Horde", icon = I .. "Spell_Nature_Windfury" },
    { id = "strength", name = "Strength of Earth Totem", class = "SHAMAN", faction = "Horde",
      icon = I .. "Spell_Nature_EarthBindTotem" },
    { id = "grace", name = "Grace of Air Totem", class = "SHAMAN", faction = "Horde", icon = I .. "Spell_Nature_InvisibilityTotem" },
    { id = "manaspring", name = "Mana Spring Totem", class = "SHAMAN", faction = "Horde",
      icon = I .. "Spell_Nature_ManaRegenTotem" },
    { id = "might", name = "Blessing of Might", class = "PALADIN", faction = "Alliance", icon = I .. "Spell_Holy_FistOfJustice" },
    { id = "wisdom", name = "Blessing of Wisdom", class = "PALADIN", faction = "Alliance", icon = I .. "Spell_Holy_SealOfWisdom" },
    { id = "kings", name = "Blessing of Kings", class = "PALADIN", faction = "Alliance", talent = true,
      icon = I .. "Spell_Magic_MageArmor" },
    { id = "salvation", name = "Blessing of Salvation", class = "PALADIN", faction = "Alliance",
      icon = I .. "Spell_Holy_SealOfSalvation" },
}
B.BUFFS = BUFFS

local L = {
    tab = "Buffok", have = "Megvan", likely = "Valószínű", missing = "Hiányzik",
    fromRoster = "A roster csapatai alapján (%d fő).", fromSignups = "Még nincs roster: a Jön és Talán jelentkezők alapján (%d fő).",
    nobody = "Még nincs kit számolni: se roster, se Jön / Talán jelentkező.",
    count = "Megvan: %d · Valószínű: %d · Hiányzik: %d",
    likelyNote = "Valószínű: tehetségfától (talent) függ, a kliens nem látja a másik játékos talentjeit.",
    cols = { buff = "Buff", from = "Ki adja", state = "Állapot" },
    more = "Görgess: %d–%d / %d",
    raid = "%s raid", raidCount = "%s raid · Megvan: %d · Valószínű: %d · Hiányzik: %d",
    split = "Raidenként: az A raid %d, a B raid %d fő.",
}
B.L = L
local STATE_TEXT = { have = L.have, likely = L.likely, missing = L.missing }
local STATE_COLOR = { have = C.green, likely = C.loot, missing = C.kill }
B.STATE_TEXT = STATE_TEXT

-- 0.12.11: true when the event is 2 raids and has a roster: its coverage is shown per raid
function B.Split(ev)
    return Raid.RaidCount(ev and ev.data) == 2 and RR ~= nil and RR.Get(ev.id) ~= nil
end

-- who counts for an event: { name, class, role } and where they come from ("roster" or "signups").
-- raid ("A" or "B", 0.12.11): only that raid's teams on an event of 2 raids with a roster (ignored otherwise)
function B.Sources(ev, raid)
    local list = {}
    local rec = RR and RR.Get(ev.id)
    if rec then
        local d = type(ev.data) == "table" and ev.data or {}
        -- 0.15.1: not those who left after the roster's save (RaidRoster.lua's R.Current)
        for _, m in ipairs(RR.Members(RR.Current(rec))) do
            local inRaid = not raid or Raid.RaidCount(d) ~= 2 or RR.TeamPlace(m.team, d.size, d.raids) == raid
            if m.team > 0 and inRaid then
                list[#list + 1] = { name = m.name, class = (RR.ClassOf(ev.id, m.name)), role = m.role }
            end
        end
        return list, "roster"
    end
    for _, sg in ipairs(S and S.ForEvent(ev.id) or {}) do
        local d = sg.data
        -- 0.12.5: not a player below level 60 now (one on the roster above counts whatever their level)
        if (d.status == "Attending" or d.status == "Tentative") and S.Eligible(sg) then
            list[#list + 1] = { name = d.player, class = d.class, role = d.role }
        end
    end
    return list, "signups"
end

-- every buff listed for this event: { buff, state = have | likely | missing, from = { names } }, and the counts.
-- raid: as B.Sources
function B.Coverage(ev, raid)
    local players, from = B.Sources(ev, raid)
    local faction = UnitFactionGroup and UnitFactionGroup("player")
    local out = { from = from, players = #players, list = {}, have = 0, likely = 0, missing = 0 }
    for _, buff in ipairs(BUFFS) do
        local givers = {}
        for _, p in ipairs(players) do
            if p.class == buff.class and (not buff.role or p.role == buff.role) then givers[#givers + 1] = p.name end
        end
        if #givers > 0 or not buff.faction or buff.faction == faction then
            local state = #givers == 0 and "missing" or (buff.talent and "likely" or "have")
            out[state] = out[state] + 1
            out.list[#out.list + 1] = { buff = buff, state = state, from = givers }
        end
    end
    return out
end

---------------------------------------------------------------------------
-- Áttekintés: the Raid buff lefedettség block (RaidUI builds the panel, panel.buffs)
---------------------------------------------------------------------------
local ICON, GAP, PER_ROW = 24, 4, 8

-- one line of counts and a set of icons: the block has one (an event of 1 raid, or no roster yet) and a second for
-- the B raid (0.12.11; its icons named KodoTimesRaidBuffIconB_<id>)
local function BuildIcons(box, prefix)
    local icons = {}
    for i, buff in ipairs(BUFFS) do
        local f = CreateFrame("Frame", prefix .. buff.id, box)
        f:SetSize(ICON, ICON)
        f.icon = W.Icon(f, ICON - 2, buff.icon)
        f.icon:SetPoint("CENTER")
        f.mark = ns.Tex(f, "BACKGROUND", C.kill, 0.9)
        f.mark:SetPoint("TOPLEFT", -1, 1)
        f.mark:SetPoint("BOTTOMRIGHT", 1, -1)
        f.buff = buff
        f:EnableMouse(true)
        f:SetScript("OnEnter", function(self)
            if not self.state then return end
            local lines = { self.buff.name, STATE_TEXT[self.state] }
            if #self.from > 0 then lines[#lines + 1] = table.concat(self.from, ", ") end
            if self.state == "likely" then lines[#lines + 1] = L.likelyNote end
            W.Tip(self, lines)
        end)
        f:SetScript("OnLeave", W.HideTip)
        f:Hide()
        icons[i] = f
    end
    return icons
end

local function BuildBlock(panel)
    local box = panel.buffs
    box.count = ns.Font(box, "body", 12, C.sub)
    box.count:SetPoint("TOPLEFT", 12, -32)
    box.count:SetPoint("RIGHT", -12, 0)
    box.icons = BuildIcons(box, "KodoTimesRaidBuffIcon_")
    box.countB = ns.Font(box, "body", 12, C.sub)
    box.countB:SetPoint("TOPLEFT", 12, -110)
    box.countB:SetPoint("RIGHT", -12, 0)
    box.countB:Hide()
    box.iconsB = BuildIcons(box, "KodoTimesRaidBuffIconB_")
end

-- a coverage's icons from y down (nil cov: all hidden); returns the y under the last line
local function PlaceIcons(box, icons, cov, y)
    local shown = {}
    for _, row in ipairs(cov and cov.list or {}) do shown[row.buff.id] = row end
    local n = 0
    for _, f in ipairs(icons) do
        local row = shown[f.buff.id]
        f.state, f.from = row and row.state or nil, row and row.from or {}
        if row then
            local col, line = n % PER_ROW, math.floor(n / PER_ROW)
            f:ClearAllPoints()
            f:SetPoint("TOPLEFT", box, "TOPLEFT", 12 + col * (ICON + GAP), y - line * (ICON + GAP))
            f.icon:SetDesaturated(row.state == "missing")
            f.icon:SetAlpha(row.state == "missing" and 0.35 or (row.state == "likely" and 0.75 or 1))
            local c = STATE_COLOR[row.state]
            f.mark:SetVertexColor(c[1], c[2], c[3], row.state == "have" and 0.5 or 0.9)
            f:Show()
            n = n + 1
        else
            f:Hide()
        end
    end
    return y - math.ceil(n / PER_ROW) * (ICON + GAP)
end

local function ShowBlock(panel, ev)
    local box = panel.buffs
    -- 0.15.0: a battleground event has no raid buffs: RaidUI hides the block, nothing to count
    if Raid.IsBG(ev.data) then return end
    if B.Split(ev) then
        -- 0.12.11: the A raid's counts and icons, then the B raid's under them
        local a, b = B.Coverage(ev, "A"), B.Coverage(ev, "B")
        box.count:SetText(format(L.raidCount, "A", a.have, a.likely, a.missing))
        local y = PlaceIcons(box, box.icons, a, -50)
        box.countB:ClearAllPoints()
        box.countB:SetPoint("TOPLEFT", box, "TOPLEFT", 12, y - 4)
        box.countB:SetPoint("RIGHT", -12, 0)
        box.countB:SetText(format(L.raidCount, "B", b.have, b.likely, b.missing))
        box.countB:Show()
        PlaceIcons(box, box.iconsB, b, y - 22)
        box.coverage, box.coverageB = a, b
        return
    end
    local cov = B.Coverage(ev)
    box.count:SetText(format(L.count, cov.have, cov.likely, cov.missing))
    box.coverage, box.coverageB = cov, nil
    PlaceIcons(box, box.icons, cov, -54)
    box.countB:SetText("")
    box.countB:Hide()
    PlaceIcons(box, box.iconsB, nil, 0)
end

UI.AddOverviewHook({ build = BuildBlock, show = ShowBlock })

---------------------------------------------------------------------------
-- Buffok tab
---------------------------------------------------------------------------
local ROWS, ROW_H = 13, 22

local function BuildTab(panel)
    panel.source = ns.Font(panel, "bold", 13, C.sub)
    panel.source:SetPoint("TOPLEFT", 4, -2)
    panel.source:SetPoint("RIGHT", -4, 0)
    panel.count = ns.Font(panel, "body", 12, C.muted)
    panel.count:SetPoint("TOPLEFT", panel.source, "BOTTOMLEFT", 0, -4)
    local list = W.Panel(panel)
    list:SetPoint("TOPLEFT", 0, -42)
    list:SetPoint("BOTTOMRIGHT", 0, 22)
    local heads = { { "buff", 40 }, { "from", 240 }, { "state", -12 } }
    for _, h in ipairs(heads) do
        local fs = ns.Font(list, "label", 12, C.goldSoft, h[2] < 0 and "RIGHT" or "LEFT")
        if h[2] < 0 then fs:SetPoint("TOPRIGHT", h[2], -10) else fs:SetPoint("TOPLEFT", h[2], -10) end
        fs:SetText(L.cols[h[1]])
    end
    list.rows = {}
    for i = 1, ROWS do
        local row = CreateFrame("Frame", nil, list)
        row:SetHeight(ROW_H)
        row:SetPoint("TOPLEFT", 0, -30 - (i - 1) * ROW_H)
        row:SetPoint("TOPRIGHT", 0, -30 - (i - 1) * ROW_H)
        row.icon = W.Icon(row, ROW_H - 4, nil)
        row.icon:SetPoint("LEFT", 12, 0)
        row.name = ns.Font(row, "bold", 13, C.text)
        row.name:SetPoint("LEFT", 40, 0)
        row.name:SetWidth(194)
        row.from = ns.Font(row, "body", 12, C.sub)
        row.from:SetPoint("LEFT", 240, 0)
        row.from:SetPoint("RIGHT", -100, 0)
        row.state = ns.Font(row, "bold", 12, C.text, "RIGHT")
        row.state:SetPoint("RIGHT", -12, 0)
        row:Hide()
        list.rows[i] = row
    end
    list.more = ns.Font(list, "body", 11, C.muted, "RIGHT")
    list.more:SetPoint("BOTTOMRIGHT", -12, 8)
    list.offset = 0
    -- 0.13.0: as many rows as fit above the "Görgess" line (12 in the smallest window, 680 high; 13 from 740)
    function list:Visible()
        local h = tonumber(self:GetHeight()) or 0
        if h <= 0 then return ROWS end   -- not laid out yet
        return math.max(1, math.min(ROWS, math.floor((h - 30 - 22) / ROW_H)))
    end
    list:SetScript("OnSizeChanged", function(self) if self.items then self:Draw() end end)
    list:EnableMouseWheel(true)
    list:SetScript("OnMouseWheel", function(self, delta)
        self.offset = self.offset - (delta > 0 and 3 or -3)
        self:Draw()
    end)
    function list:Draw()
        local items = self.items or {}
        local shown = self:Visible()
        self.offset = math.max(0, math.min(self.offset, #items - shown))
        for i, row in ipairs(self.rows) do
            local it = i <= shown and items[self.offset + i]
            if it and it.head then
                -- 0.12.11: a raid's heading (an event of 2 raids): "A raid" and its counts
                row.icon:Hide()
                row.name:SetText(it.head)
                row.name:SetTextColor(unpack(C.gold))
                row.from:SetText(format(L.count, it.cov.have, it.cov.likely, it.cov.missing))
                row.state:SetText("")
                row.item = it
                row:Show()
            elseif it then
                row.icon:Show()
                row.icon:SetTexture(it.buff.icon)
                row.icon:SetDesaturated(it.state == "missing")
                row.name:SetText(it.buff.name)
                row.name:SetTextColor(unpack(it.state == "missing" and C.muted or C.text))
                row.from:SetText(W.Plain(table.concat(it.from, ", ")))
                row.state:SetText(STATE_TEXT[it.state])
                row.state:SetTextColor(unpack(STATE_COLOR[it.state]))
                row.item = it
                row:Show()
            else
                row.item = nil
                row:Hide()
            end
        end
        self.more:SetText(#items > shown and format(L.more, self.offset + 1, self.offset + shown, #items) or "")
    end
    panel.list = list
    panel.note = ns.Font(panel, "body", 11, C.muted)
    panel.note:SetPoint("BOTTOMLEFT", 4, 4)
    panel.note:SetPoint("RIGHT", -4, 0)
    panel.note:SetText(L.likelyNote)
end

local function ShowTab(panel, ev)
    local cov = B.Coverage(ev)
    if cov.players == 0 then panel.source:SetText(L.nobody)
    else panel.source:SetText(format(cov.from == "roster" and L.fromRoster or L.fromSignups, cov.players)) end
    panel.count:SetText(format(L.count, cov.have, cov.likely, cov.missing))
    panel.coverage, panel.coverageB = cov, nil
    local items = cov.list
    if B.Split(ev) then
        -- 0.12.11: an event of 2 raids with a roster: the A raid's buffs under its heading, then the B raid's
        local a, b = B.Coverage(ev, "A"), B.Coverage(ev, "B")
        panel.count:SetText(format(L.split, a.players, b.players))
        panel.coverage, panel.coverageB = a, b
        items = {}
        for _, part in ipairs({ { "A", a }, { "B", b } }) do
            items[#items + 1] = { head = format(L.raid, part[1]), raid = part[1], cov = part[2] }
            for _, it in ipairs(part[2].list) do items[#items + 1] = it end
        end
    end
    local list = panel.list
    if list.eventId ~= ev.id then list.eventId, list.offset = ev.id, 0 end
    list.items = items
    list:Draw()
end

-- 0.15.0: not on a battleground event (no raid buffs there)
UI.RegisterTab("event", { id = "buffs", label = L.tab, order = 40, icon = UI.ICONS.buffs, build = BuildTab,
    show = ShowTab, visible = function(ev) return not Raid.IsBG(ev.data) end })
