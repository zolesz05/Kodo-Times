-- Kodo Times - the Raid Management window (/kodo raid and the minimap button), 0.11.0
-- Hungarian only, drawn only with Theme.lua's pieces (ns.Font, ns.Glass, ns.Pill, ns.Slice, ns.Tex): no Blizzard
-- template, font object or popup. The window and the minimap button remember where they are (KodoTimesDB.raid.ui).
--
-- Left: the new-event button (officers), the upcoming raids, the past raids (folded: one of the two lists is open at a
-- time) and the sync state. Right: an event's page (header with status and deadline, the officer actions, tabs) or the
-- event form. Later slices add tabs and header buttons through ns.RaidUI.RegisterTab and ns.RaidUI.RegisterAction, a
-- strip at the bottom of Áttekintés through ns.RaidUI.SetOverviewBar (RaidSignups.lua: the signup bar), and say which
-- events are past through ns.RaidUI.IsPast / ns.RaidUI.PastEvents (RaidAdmin.lua). 0.12.0: Áttekintés counts the
-- roster through ns.RaidUI.SetRosterSummary and the list rows get a badge through ns.RaidUI.RowBadge (RaidRoster.lua),
-- the files of Buffok and Taktika fill Áttekintés' blocks through ns.RaidUI.AddOverviewHook (RaidBuffs.lua,
-- RaidTactics.lua). 0.12.7: a second pill on the list rows through ns.RaidUI.RowCount (RaidSignups.lua: the officers'
-- unread signup changes). A tab registered with soon = true is greyed out with a "Hamarosan" tooltip; the built-in Roster,
-- Buffok, Taktikák and Infó / Taktika are such placeholders until those files replace them.
-- Style: Horde (the design), not Theme.lua's arcane glass: dark warm glass (C.hordeGlass), bronze edges and titles
-- (C.bronze), Horde red (C.horde) for the glow, the primary buttons and the active main tabs; the active event tab
-- (Áttekintés ...) is gold (C.gold, C.goldPale edge), as in the design. No violet, cyan or navy here.
-- 0.12.1: icons as in the design (header portrait and banners, main tabs, the event's header, Roster állapot, Raid
-- infó, the list headers' arrows, the signup bar), all of them game client textures named in UI.ICONS: nothing bundled.
-- 0.12.8: the header's second line of actions never covers the date and size (PlaceHeader: it wraps under them, the
-- header taller, when it does not fit), the event tabs share their bar's width (PlaceEventTabs), icons on the event
-- tabs, the sync line and Újraszinkronizálás; tools/check_raid_layout.py places every region and sweeps for overlaps.
-- 0.13.0: a richer material (Theme.lua ns.RaidSlice, the raid_* textures of tools/make_raid_textures.py), on the
-- background layers only, so nothing moves: panels lit from above with a faint grain (raid_panel), raised buttons and
-- list rows (raid_button: gold light and glow on hover, darker with the label 1 px lower while pressed), sunken edit
-- boxes (raid_inset), an ornate bronze frame on the window and the confirmation (raid_frame), mountains behind the
-- header (raid_header), a stronger red glow. The icons stay game client textures (UI.ICONS).
local ADDON_NAME, ns = ...
local C = ns.C
local format, floor = string.format, math.floor

local UI = {}
ns.RaidUI = UI

local L = {
    title = "Kodo Times", subtitle = "Guild Raid Manager",
    newEvent = "+  Új raid esemény", upcoming = "Közelgő raidek", past = "Korábbi raidek",
    emptyPast = "Nincs korábbi raid.",
    empty = "Nincs közelgő raid.", emptyOfficer = "Az Új raid esemény gombbal hirdethetsz egyet.",
    emptyMember = "Ha egy officer meghirdet egyet, itt jelenik meg.",
    noGuild = "Nem vagy guildben: a raidek a guilden át érkeznek.",
    guildOnly = "A raid tool csak guildtagoknak érhető el: lépj be egy guildbe.",
    pick = "Válassz egy raidet a bal oldali listából.",
    more = "+ még %d esemény",
    resync = "Újraszinkronizálás",
    state = { idle = "Szinkron: még nem indult", syncing = "Szinkronizálás folyamatban…", synced = "Szinkron: naprakész",
              noSource = "Nincs elérhető adatforrás (senki nincs online az addonnal)", noGuild = "Szinkron: nincs guild" },
    lastSync = "Utolsó sikeres szinkron: %s", never = "Utolsó sikeres szinkron: még nem volt",
    soon = "Hamarosan",
    deadline = "Határidő: %s", players = "%d fő", playersRaids = "%d fő × %d", bosses = "%d boss",
    rosterState = "Roster állapot", headcount = "létszám", shortDesc = "Rövid leírás", noDesc = "Nincs leírás.",
    raidInfo = "Raid infó", buffCoverage = "Raid buff lefedettség",
    needed = "Szükséges", neededText = "Flaskok, bájitalok, étel",
    roles = { tank = "Tank", healer = "Gyógyító", melee = "Közelharci", ranged = "Távolsági", dps = "DPS" },
    conflict = "Ütközés",
    conflictTip = "Két officer egyszerre módosította ezt az eseményt.",
    conflictKept = "Megtartott változat: %s (%s)", conflictLost = "Elvetett változat: %s (%s)",
    conflictDeleted = "törlés", conflictHint = "Ellenőrizd, és ha kell, szerkeszd újra.",
    formNew = "Új raid esemény", formEdit = "Esemény szerkesztése",
    fName = "Név", fSize = "Méret", fRaids = "Raidek száma", fStart = "Kezdés", fDeadline = "Határidő",
    kinds = { raid = "Raid", bg = "BG" },   -- 0.15.0: the form's Raid / BG switch
    fEnd = "Várható vége", fInvite = "Invite időpont", needDate = "Add meg ÉÉÉÉ.HH.NN ÓÓ:PP formában.",
    infoInvite = "Invite: %s", infoEnd = "Várható vége: %s",
    fTargets = "Role-célok", fDesc = "Rövid leírás", dateHint = "ÉÉÉÉ.HH.NN ÓÓ:PP", total = "összesen: %d / %d fő",
    totalPerRaid = "raidenként: %d / %d fő",
    saveDraft = "Mentés vázlatként", publish = "Publikálás", saveChanges = "Mentés", cancel = "Mégse",
    badDate = "Hibás dátum: ÉÉÉÉ.HH.NN ÓÓ:PP formában add meg.",
    confirmDelete = "Biztosan törlöd ezt az eseményt?\n%s", yes = "Törlés", no = "Mégse",
    minimapTip = "Kodo Times – Raidek", minimapHint = "Kattintás: ablak ki / be  ·  húzás: mozgatás",
    close = "Bezárás",
}
UI.L = L

local Trim = ns.Raid.Trim

local DAYS = { "V", "H", "K", "Sze", "Cs", "P", "Szo" }
local DAY_NAMES = { "Vasárnap", "Hétfő", "Kedd", "Szerda", "Csütörtök", "Péntek", "Szombat" }
local MONTHS = { "jan.", "febr.", "márc.", "ápr.", "máj.", "jún.", "júl.", "aug.", "szept.", "okt.", "nov.", "dec." }
-- 0.12.0: 700 high by default (was 600), so Áttekintés has room for the buff block next to Raid infó and the description.
-- 0.12.1: 920 x 740 by default, 880 x 680 at least (was 760 x 520): the taller header (icon tabs) and Raid infó (its
-- icon line, Szükséges, the Taktika and Bossok buttons) leave the Rövid leírás no room in a smaller window, and Raid
-- infó's icon line does not fit a narrower one
local W, H, MIN_W, MIN_H, MAX_W, MAX_H = 920, 740, 880, 680, 1600, 1100
local SIDE_W, HEAD_H = 250, 82
local ROWS = 9
-- 0.14.1: the sidebar list's steps (a row 50 high, a day heading 18, 4 apart), the room kept under the list for the
-- sync line and Újraszinkronizálás, the "+ még N esemény" line and the folded Korábbi raidek header
local ROW_STEP, DAY_H, DAY_STEP = 54, 18, 22
local LIST_BOTTOM, MORE_H, FOLDED_H = 100, 20, 26

-- "Sze, dec. 9. 20:00"
function UI.FormatWhen(ts)
    ts = tonumber(ts)
    if not ts then return "?" end
    local t = date("*t", ts)
    return format("%s, %s %d. %02d:%02d", DAYS[t.wday], MONTHS[t.month], t.day, t.hour, t.min)
end
-- "Szerda, dec. 16." (0.14.1: the day headings of Közelgő raidek)
function UI.FormatDay(ts)
    ts = tonumber(ts)
    if not ts then return "?" end
    local t = date("*t", ts)
    return format("%s, %s %d.", DAY_NAMES[t.wday], MONTHS[t.month], t.day)
end
-- "20:00" when ts is on the day of ref, else as UI.FormatWhen
function UI.FormatTime(ts, ref)
    ts, ref = tonumber(ts), tonumber(ref)
    if not ts then return "?" end
    if ref and date("%Y%m%d", ts) == date("%Y%m%d", ref) then return date("%H:%M", ts) end
    return UI.FormatWhen(ts)
end
-- "2026.12.09 20:00" <-> server time (the player's own clock and time zone)
function UI.FormatInput(ts)
    return ts and date("%Y.%m.%d %H:%M", ts) or ""
end
function UI.ParseInput(s)
    local y, mo, d, h, mi = Trim(s):match("^(%d%d%d%d)[%.%-/](%d%d?)[%.%-/](%d%d?)%.?%s+(%d%d?):(%d%d)$")
    y, mo, d, h, mi = tonumber(y), tonumber(mo), tonumber(d), tonumber(h), tonumber(mi)
    if not y or mo < 1 or mo > 12 or d < 1 or d > 31 or h > 23 or mi > 59 then return nil end
    local ts = time({ year = y, month = mo, day = d, hour = h, min = mi, sec = 0 })
    local back = ts and date("*t", ts)
    if not back or back.day ~= d or back.month ~= mo then return nil end   -- 02.31 and the like
    return ts
end
-- shown as typed: a "|" would start a WoW escape sequence in a font string
local function Plain(s) return (tostring(s or ""):gsub("|", "||")) end

-- 0.12.11: an event's size as shown: "10 fő", or "10 fő × 2" for an event of 2 raids
function UI.SizeText(d)
    local size = type(d) == "table" and tonumber(d.size) or 0
    local raids = ns.Raid.RaidCount(d)
    return raids > 1 and format(L.playersRaids, size, raids) or format(L.players, size)
end

local function IsOfficer() return ns.Raid.CanOfficer() end

-- every icon of the window (and of the files that extend it): game client textures only, nothing under Textures\
UI.ICONS = {
    kodo = "Interface\\Icons\\Ability_Mount_Kodo_01",              -- the header portrait (as the minimap button)
    crest = "Interface\\TargetingFrame\\UI-PVP-Horde",              -- on the banners, the sidebar watermark
    raids = "Interface\\Icons\\INV_Scroll_03",                     -- main tabs
    roster = "Interface\\Icons\\Spell_Holy_PrayerOfFortitude",
    tactics = "Interface\\Icons\\INV_Misc_Book_09",
    settings = "Interface\\Icons\\INV_Misc_Gear_01",
    calendar = "Interface\\Icons\\INV_Misc_PocketWatch_01",        -- the event's date
    people = "Interface\\Icons\\Spell_Holy_PrayerOfFortitude",     -- head counts
    edit = "Interface\\Icons\\INV_Misc_Note_01",
    delete = "Interface\\Buttons\\UI-GroupLoot-Pass-Up",
    tank = "Interface\\Icons\\Ability_Defend",                     -- roles (RaidSignups' TANK / HEALER / DPS too)
    healer = "Interface\\Icons\\Spell_Holy_FlashHeal",
    dps = "Interface\\Icons\\Ability_DualWield",
    check = "Interface\\Buttons\\UI-CheckBox-Check",               -- a full Roster állapot cell, Jelentkezem
    cross = "Interface\\Buttons\\UI-StopButton",                   -- Visszavonom
    zone = "Interface\\Icons\\INV_Misc_Map_01",                    -- Raid infó
    bosses = "Interface\\Icons\\INV_Misc_Bone_HumanSkull_01",
    flask = "Interface\\Icons\\INV_Potion_41",                     -- Szükséges
    potion = "Interface\\Icons\\INV_Potion_54",
    food = "Interface\\Icons\\INV_Misc_Food_14",
    arrowUp = "Interface\\Buttons\\Arrow-Up-Up",                   -- the open list's header
    arrowDown = "Interface\\Buttons\\Arrow-Down-Up",               -- a folded list's header, the role menu
    -- 0.12.8: the event tabs, the life actions, the Jelentkezők list's header, the sync line
    overview = "Interface\\Icons\\INV_Misc_Spyglass_02",
    signups = "Interface\\Icons\\INV_Letter_02",
    rosterTab = "Interface\\Icons\\INV_Shield_06",
    buffs = "Interface\\Icons\\Spell_Holy_WordFortitude",
    lock = "Interface\\Icons\\INV_Misc_Key_03",                  -- Lezárás, Újranyitás
    level = "Interface\\Icons\\Spell_ChargePositive",
    note = "Interface\\Icons\\INV_Misc_Note_01",
    refresh = "Interface\\Buttons\\UI-RefreshButton",            -- Újraszinkronizálás
    classes = "Interface\\Glues\\CharacterCreate\\UI-CharacterCreate-Classes",   -- one sheet: UI.CLASS_COORDS
    resize = "Interface\\Buttons\\Arrow-Down-Up",                  -- 0.13.1: the resize grip, turned to point ↘
    polls = "Interface\\Buttons\\UI-CheckBox-Check",               -- 0.17.0: the Szavazások main tab (RaidPolls.lua)
}
local ICONS = UI.ICONS
-- 0.12.8: each class's square on ICONS.classes (as the game's CLASS_ICON_TCOORDS)
UI.CLASS_COORDS = {
    WARRIOR = { 0, 0.25, 0, 0.25 }, MAGE = { 0.25, 0.49609375, 0, 0.25 }, ROGUE = { 0.49609375, 0.7421875, 0, 0.25 },
    DRUID = { 0.7421875, 0.98828125, 0, 0.25 }, HUNTER = { 0, 0.25, 0.25, 0.5 }, SHAMAN = { 0.25, 0.49609375, 0.25, 0.5 },
    PRIEST = { 0.49609375, 0.7421875, 0.25, 0.5 }, WARLOCK = { 0.7421875, 0.98828125, 0.25, 0.5 },
    PALADIN = { 0, 0.25, 0.5, 0.75 },
}

---------------------------------------------------------------------------
-- Widgets (Theme.lua pieces only)
---------------------------------------------------------------------------
local function Tip(owner, lines)
    ns.Tooltip:SetOwner(owner, "ANCHOR_TOP")
    ns.Tooltip:SetText(lines[1], C.gold[1], C.gold[2], C.gold[3])
    for i = 2, #lines do ns.Tooltip:AddLine(lines[i], C.text[1], C.text[2], C.text[3], true) end
    ns.ShowTooltip()
end
local function HideTip() ns.Tooltip:Hide() end

-- Theme.lua's glass in the window's colours: dark warm glass with a bronze edge unless told otherwise.
-- 0.13.0: in the window's material (Theme.lua ns.RaidSlice): opts.material = "panel" (default), "button" or "inset";
-- glass.fill and glass.line take their colours as before, glass.light is the material's light (ADD, the edge colour)
local function Glass(f, opts)
    opts = opts or {}
    opts.tint = opts.tint or C.hordeGlass
    opts.edgeColor = opts.edgeColor or C.bronze
    opts.material = opts.material or "panel"
    return ns.Glass(f, opts)
end

-- an icon's texture: a spell / item icon (Interface\Icons\) loses its baked-in border, any other texture is shown whole
-- (the Horde crest fills only the top left of its 64 x 64 texture)
local CROP = { [ICONS.crest] = { 0, 0.625, 0, 0.625 } }
local function SetIcon(t, path)
    t:SetTexture(path)
    local crop = CROP[path or ""]
    if crop then t:SetTexCoord(crop[1], crop[2], crop[3], crop[4])
    elseif type(path) == "string" and not path:find("^Interface\\Icons\\") then t:SetTexCoord(0, 1, 0, 1)
    else t:SetTexCoord(0.07, 0.93, 0.07, 0.93) end
    t.path = path
end

-- 0.12.8: a class's icon (a UnitClass token); false for an unknown class (the texture is then left as it was)
local function SetClassIcon(t, class)
    local c = UI.CLASS_COORDS[class or ""]
    if not c then return false end
    t:SetTexture(ICONS.classes)
    t:SetTexCoord(c[1], c[2], c[3], c[4])
    t.path, t.class = ICONS.classes, class
    return true
end

local function Icon(parent, size, path, layer)
    local t = ns.Tex(parent, layer or "ARTWORK")
    t:SetSize(size, size)
    SetIcon(t, path)
    return t
end

-- the light of a button in its states (0.13.0): hover (gold edge, gold light and glow), active (b.activeTint: gold,
-- else Horde red; a paler edge and light, a glow in that colour), pressed (darker), disabled or Hamarosan (no light)
local LIGHT_A, LIGHT_TINT_A = 0.3, 0.4
local function ButtonLook(b)
    local hover = b.hover and b:IsEnabled() and not b.soon
    local at = b.activeTint
    b.glass.line:SetColor(hover and C.gold or b.edge or C.bronze, hover and 0.8 or b.edgeA or 0.28)
    if hover then b.glass.light:SetColor(C.gold, 0.55)
    elseif b.active then b.glass.light:SetColor(at and C.goldPale or C.bronzePale, 0.5)
    else b.glass.light:SetColor(C.bronze, b.tint and LIGHT_TINT_A or LIGHT_A) end
    if hover then b.glow:SetColor(C.gold, 0.3) elseif b.active then b.glow:SetColor(at or C.horde, 0.28) end
    b.glow:SetShown((hover or b.active) and true or false)
    b.shade:SetShown(b.pressed and true or false)
end

-- icon (optional, a UI.ICONS path): left of the label, or above it with iconTop (the main tabs)
-- 0.13.0: in the raid_button material; the label and the icon are on b.face, which goes 1 px down while pressed
local function Button(parent, text, w, h, name, tint, icon, iconTop)
    local b = CreateFrame("Button", name, parent)
    b:SetSize(w, h)
    b.tint = tint
    b.glass = Glass(b, { radius = 8, alpha = tint and 0.85 or 0.6, shadow = false, tint = tint, material = "button",
                         light = tint and LIGHT_TINT_A or LIGHT_A })
    b.glow = ns.Slice(b, "glow", 0.5, "BACKGROUND", -8):Fit(b, 14, 6)
    b.glow:Hide()
    b.shade = ns.Slice(b, "round", 0.25, "BACKGROUND", -5):Fit(b, 8)
    b.shade:SetColor({ 0, 0, 0 }, 0.35)
    b.shade:Hide()
    b.face = CreateFrame("Frame", nil, b)
    b.face:SetPoint("TOPLEFT", 0, 0)
    b.face:SetPoint("BOTTOMRIGHT", 0, 0)
    b.label = ns.Font(b.face, "bold", 13, C.text, "CENTER")
    b.label:SetText(text)
    if icon and iconTop then
        b.icon = Icon(b.face, 22, icon)
        b.icon:SetPoint("TOP", 0, -7)
        b.label:SetPoint("BOTTOM", 0, 7)
    elseif icon then
        local size = math.min(18, h - 10)
        b.icon = Icon(b.face, size, icon)
        b.iconSize = size
        b.label:SetPoint("CENTER", floor((size + 6) / 2), 0)
        b.icon:SetPoint("RIGHT", b.label, "LEFT", -6, 0)
    else
        b.label:SetPoint("CENTER", 0, 0)
    end
    -- 0.12.8: the icon left of the label shown or not (the label centred either way)
    function b:SetIconShown(on)
        if not self.iconSize then return end
        self.icon:SetShown(on and true or false)
        self.label:ClearAllPoints()
        self.label:SetPoint("CENTER", on and floor((self.iconSize + 6) / 2) or 0, 0)
    end
    -- 0.12.8: as wide as the label (and the icon left of it) with pad on each side; returns the width
    function b:FitWidth(pad)
        local iconW = self.iconSize and self.icon:IsShown() and self.iconSize + 6 or 0
        local w = math.ceil((tonumber(self.label:GetStringWidth()) or 0) + iconW + 2 * (pad or 14))
        self:SetWidth(w)
        return w
    end
    b:SetScript("OnEnter", function(self)
        self.hover = true
        ButtonLook(self)
        if self.tip then Tip(self, self.tip) end
    end)
    b:SetScript("OnLeave", function(self)
        self.hover = nil
        ButtonLook(self)
        if self.tip then HideTip() end
    end)
    -- pressed: darker, the label (and icon) 1 px lower; back when let go
    b:SetScript("OnMouseDown", function(self)
        if not self:IsEnabled() or self.soon then return end
        self.pressed = true
        self.face:ClearAllPoints()
        self.face:SetPoint("TOPLEFT", 0, -1)
        self.face:SetPoint("BOTTOMRIGHT", 0, -1)
        ButtonLook(self)
    end)
    b:SetScript("OnMouseUp", function(self)
        if not self.pressed then return end
        self.pressed = nil
        self.face:ClearAllPoints()
        self.face:SetPoint("TOPLEFT", 0, 0)
        self.face:SetPoint("BOTTOMRIGHT", 0, 0)
        ButtonLook(self)
    end)
    function b:SetLabel(s) self.label:SetText(s) end
    -- active: Horde red with a pale bronze edge, or (b.activeTint = C.gold: the event tabs) gold with a pale gold edge
    function b:SetActive(on)
        local at = self.activeTint
        self.active = on and true or nil
        self.edge, self.edgeA = on and (at and C.goldPale or C.bronzePale) or C.bronze, on and (at and 0.9 or 0.85) or 0.28
        self.glass.fill:SetColor(on and (at or C.horde) or (tint or C.hordeGlass),
            on and (at and 0.6 or 0.9) or (tint and 0.85 or 0.6))
        self.label:SetTextColor(unpack(on and C.goldPale or C.text))
        ButtonLook(self)
    end
    return b
end

-- greyed out, does nothing, says "Hamarosan" on hover
local function Soon(b)
    b:Disable()
    b:SetAlpha(0.45)
    b.soon = true
    b.tip = { L.soon }
    if b.SetMotionScriptsWhileDisabled then b:SetMotionScriptsWhileDisabled(true) end
    b:SetScript("OnClick", nil)
    return b
end

local function Panel(parent, title)
    local p = CreateFrame("Frame", nil, parent)
    p.glass = Glass(p, { radius = 10, alpha = 0.55, shadow = false })
    if title then
        p.title = ns.Font(p, "title", 15, C.bronze)
        p.title:SetPoint("TOPLEFT", 12, -10)
        p.title:SetText(title)
    end
    return p
end

local function Edit(parent, name, w, h, multi)
    local e = CreateFrame("EditBox", name, parent)
    e:SetSize(w, h)
    e:SetAutoFocus(false)
    ns.SetFontSafe(e, ns.FONT_BODY, 13)
    e:SetTextColor(C.text[1], C.text[2], C.text[3])
    e:SetTextInsets(8, 8, 4, 4)
    if multi then e:SetMultiLine(true) end
    e.glass = Glass(e, { radius = 6, alpha = 0.5, shadow = false, material = "inset" })
    e:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    if not multi then e:SetScript("OnEnterPressed", function(self) self:ClearFocus() end) end
    return e
end

-- 0.12.9: suggestions under an edit box while the player types (the officers' Név fields). source(text, limit) gives
-- the entries { name, class, level }; a row shows the name in its class colour and the level. A click, or Up / Down
-- and then Enter or Tab, picks one: edit:SetText(name), then onPick(name, entry). Escape, empty text, any SetText
-- (not typed) and losing the focus (unless the mouse is on the list, so its click still lands) close it. The edit's
-- own OnTextChanged, OnEnterPressed and OnEscapePressed still run (Enter and Escape only when the list does not use
-- them): attach this after setting them. opts: rows (default 8), width (default the edit's, 200 at least), name (the
-- list's global name and its rows' with 1..rows after it; default the edit's name .. "Suggest").
-- Returns the list (edit.suggest): list:Close(), list.items, list.sel.
local SUGGEST_ROW_H = 20
local function Suggest(edit, source, onPick, opts)
    opts = opts or {}
    local rows = opts.rows or 8
    local base = edit:GetName()
    base = opts.name or (type(base) == "string" and base .. "Suggest" or nil)
    local box = CreateFrame("Frame", base, edit)
    box:SetPoint("TOPLEFT", edit, "BOTTOMLEFT", 0, -2)
    box:SetWidth(opts.width or math.max(200, tonumber(edit:GetWidth()) or 0))
    box:SetFrameLevel((edit:GetFrameLevel() or 1) + 50)   -- over the panels below the edit, as the role menu
    if box.SetClampedToScreen then box:SetClampedToScreen(true) end
    box:EnableMouse(true)
    box.glass = Glass(box, { radius = 6, alpha = 0.96, shadow = false })
    box.rows, box.items = {}, {}
    box:SetScript("OnEnter", function(self) self.hover = true end)
    box:SetScript("OnLeave", function(self) self.hover = nil end)
    for i = 1, rows do
        local r = CreateFrame("Button", base and base .. i, box)
        r:SetHeight(SUGGEST_ROW_H)
        r:SetPoint("TOPLEFT", 4, -4 - (i - 1) * SUGGEST_ROW_H)
        r:SetPoint("TOPRIGHT", -4, -4 - (i - 1) * SUGGEST_ROW_H)
        r.index = i
        r.hl = ns.Tex(r, "BACKGROUND", C.horde, 0.45)
        r.hl:SetAllPoints()
        r.hl:Hide()
        r.level = ns.Font(r, "body", 11, C.sub, "RIGHT")
        r.level:SetPoint("RIGHT", -6, 0)
        r.level:SetWidth(28)
        r.name = ns.Font(r, "bold", 12, C.text)
        r.name:SetPoint("LEFT", 6, 0)
        r.name:SetPoint("RIGHT", r.level, "LEFT", -4, 0)
        r.name:SetWordWrap(false)
        r:SetScript("OnClick", function(self) box:Pick(self.index) end)
        r:SetScript("OnEnter", function(self) box.hover = true; box:Highlight(self.index) end)
        r:SetScript("OnLeave", function() box.hover = nil end)
        r:Hide()
        box.rows[i] = r
    end
    box:Hide()

    function box:Close()
        self.items, self.sel, self.hover = {}, nil, nil
        self:Hide()
    end
    function box:Highlight(i)
        self.sel = self.items[i or 0] and i or nil
        for k, r in ipairs(self.rows) do r.hl:SetShown(k == self.sel) end
    end
    -- the entries for the edit's text now
    function box:Update()
        local text = Trim(edit:GetText() or "")
        local items = text ~= "" and source(text, rows) or {}
        if #items == 0 then return self:Close() end
        self.items = items
        for i, r in ipairs(self.rows) do
            local e = items[i]
            if e then
                r.name:SetText(Plain(e.name))
                r.name:SetTextColor(ns.ClassColor(e.class))
                r.level:SetText(e.level and tostring(e.level) or "")
                r:Show()
            else
                r:Hide()
            end
        end
        self:SetHeight(math.min(#items, rows) * SUGGEST_ROW_H + 8)
        self:Highlight(nil)
        self:Show()
    end
    -- Up / Down: the highlight moves, round the list
    function box:Move(step)
        local n = #self.items
        if not self:IsShown() or n == 0 then return end
        local i = self.sel and (self.sel - 1 + step) % n + 1 or (step > 0 and 1 or n)
        self:Highlight(i)
    end
    function box:Pick(i)
        local e = self.items[i or 0]
        if not e then return end
        self:Close()
        edit:SetText(e.name)
        if edit.SetCursorPosition then edit:SetCursorPosition(#e.name) end
        if onPick then onPick(e.name, e) end
    end

    -- the edit's scripts, chained (GetScript and SetScript: a stub's HookScript may not chain)
    local function Chain(script, fn)
        local orig = edit:GetScript(script)
        edit:SetScript(script, function(self, ...)
            if fn(self, ...) then return end
            if orig then return orig(self, ...) end
        end)
    end
    local textChanged = edit:GetScript("OnTextChanged")
    edit:SetScript("OnTextChanged", function(self, userInput, ...)
        if textChanged then textChanged(self, userInput, ...) end
        if userInput then box:Update() else box:Close() end
    end)
    Chain("OnEnterPressed", function()
        if box:IsShown() and box.sel then box:Pick(box.sel); return true end
        box:Close()
    end)
    Chain("OnTabPressed", function()
        if box:IsShown() and box.sel then box:Pick(box.sel); return true end
    end)
    Chain("OnEscapePressed", function()
        if box:IsShown() then box:Close(); return true end
    end)
    Chain("OnArrowPressed", function(_, key)
        if key == "UP" or key == "DOWN" then box:Move(key == "DOWN" and 1 or -1) end
    end)
    Chain("OnHide", function() box:Close() end)
    -- a click on a row takes the focus first: close a moment later, unless the edit has it again or the mouse is on us
    local function Later()
        if not box:IsShown() or (edit.HasFocus and edit:HasFocus()) then return end
        if box.hover then return C_Timer.After(0.2, Later) end
        box:Close()
    end
    Chain("OnEditFocusLost", function() C_Timer.After(0.2, Later) end)
    if edit.SetAltArrowKeyMode then edit:SetAltArrowKeyMode(false) end   -- the arrows reach OnArrowPressed
    edit.suggest = box
    return box
end

-- Soon for a button that may become usable again (Áttekintés' Taktika megnyitása while Infó / Taktika is a placeholder)
local function SetSoon(b, soon)
    b.soon = soon and true or nil
    if soon then b:Disable() else b:Enable() end
    b:SetAlpha(soon and 0.45 or 1)
    b.tip = soon and { L.soon } or nil
    if b.SetMotionScriptsWhileDisabled then b:SetMotionScriptsWhileDisabled(true) end
end

-- the same pieces for the files that extend the window (Button and RegisterTab / RegisterAction take a UI.ICONS icon)
UI.Widgets = { Glass = Glass, Button = Button, Soon = Soon, SetSoon = SetSoon, Panel = Panel, Edit = Edit, Icon = Icon,
               SetIcon = SetIcon, SetClassIcon = SetClassIcon, Tip = Tip, HideTip = HideTip, Plain = Plain,
               Suggest = Suggest }

---------------------------------------------------------------------------
-- Extension points
---------------------------------------------------------------------------
-- tabs: where = "main" (next to Raidek) or "event" (an event's page, next to Áttekintés)
-- spec = { id, label, order, soon = true (greyed out), build(panel), show(panel, rec),
--          title(rec) (an event tab's label for that event, as "Jelentkezők (14)"), icon (a UI.ICONS path),
--          width (an event tab's, default 116; 0.12.8: the event tabs share the bar's width, each as wide as its
--          label and icon at least), visible(rec) (0.15.0, an event tab: false hides it on that event, as Buffok on
--          a battleground event) }
local tabs = { main = {}, event = {} }
-- actions: buttons in an event's header. spec = { id, label, order, officer = true, onClick(rec), shown(rec),
--   row = 1 (next to the title, default) or 2 (the line below), width (default 120), tip = { lines }, icon,
--   fit = true (0.12.8: as wide as the label and icon, pad px on each side, default 14) }
local actions = {}
local overviewBar  -- the strip at the bottom of Áttekintés: { height, build(bar), show(bar, rec) }
local overviewHooks = {}  -- more on Áttekintés: { build(panel), show(panel, rec) }, after its own blocks
local rosterSummary       -- fn(rec) -> the Roster állapot counts from a roster, or nil (then the signups count)
local frame        -- the window, built on first open
local Layout       -- (re)creates tab and action buttons once the window exists
local PlaceEventTabs   -- 0.12.8: lays the event tabs out across their bar

function UI.RegisterTab(where, spec)
    assert(tabs[where], "RegisterTab: where is main or event")
    assert(type(spec) == "table" and spec.id and spec.label, "RegisterTab: id and label needed")
    local list = tabs[where]
    for i, t in ipairs(list) do if t.id == spec.id then table.remove(list, i) break end end
    list[#list + 1] = spec
    table.sort(list, function(a, b) return (a.order or 50) < (b.order or 50) end)
    if frame then Layout() end
end

function UI.RegisterAction(spec)
    assert(type(spec) == "table" and spec.id and spec.label and spec.onClick, "RegisterAction: id, label, onClick needed")
    for i, a in ipairs(actions) do if a.id == spec.id then table.remove(actions, i) break end end
    actions[#actions + 1] = spec
    table.sort(actions, function(a, b) return (a.order or 50) < (b.order or 50) end)
    if frame then Layout() end
end

-- true when the tab is registered and filled in, not a "Hamarosan" placeholder
function UI.TabReady(where, id)
    for _, t in ipairs(tabs[where] or {}) do if t.id == id then return not t.soon end end
    return false
end

-- set before the window is first opened (at load time): Áttekintés is built once
function UI.SetOverviewBar(spec)
    assert(type(spec) == "table" and tonumber(spec.height) and spec.build, "SetOverviewBar: height and build needed")
    overviewBar = spec
end
-- the strip set so far (a later file may wrap it and set it again)
function UI.OverviewBar() return overviewBar end

-- also set at load time: build(panel) runs once after Áttekintés' blocks are built (panel.buffs, panel.info,
-- panel.desc ...), show(panel, rec) every time it shows an event
function UI.AddOverviewHook(spec)
    assert(type(spec) == "table" and (spec.build or spec.show), "AddOverviewHook: build or show needed")
    overviewHooks[#overviewHooks + 1] = spec
end

-- fn(rec) -> { tank = { have, want }, healer = ..., dps = ..., have } counted from the event's roster, or nil when it
-- has none (Roster állapot then counts the signups, as before)
function UI.SetRosterSummary(fn) rosterSummary = fn end

-- the badge of an event in the list: nil, or text and colour (RaidRoster.lua: Beosztva / Tartalék)
function UI.RowBadge(rec) return nil end

-- 0.12.7: a count on an event in the list, next to the badge: nil, or text and colour (RaidSignups.lua: "+2", the
-- signup changes an officer has not seen yet)
function UI.RowCount(rec) return nil end

---------------------------------------------------------------------------
-- Window position and size
---------------------------------------------------------------------------
local function Saved() return ns.Raid.UI() or {} end

local function Clamp(v, lo, hi) v = tonumber(v) or lo; return math.max(lo, math.min(hi, v)) end

local function SavePos()
    if not frame then return end
    local ui = ns.Raid.UI()
    if not ui then return end
    local point, _, relPoint, x, y = frame:GetPoint(1)
    if point then ui.point, ui.relPoint, ui.x, ui.y = point, relPoint or point, floor((x or 0) + 0.5), floor((y or 0) + 0.5) end
    ui.w, ui.h = floor(frame:GetWidth() + 0.5), floor(frame:GetHeight() + 0.5)
end

local function RestorePos()
    local ui = Saved()
    frame:SetSize(Clamp(ui.w or W, MIN_W, MAX_W), Clamp(ui.h or H, MIN_H, MAX_H))
    frame:ClearAllPoints()
    frame:SetPoint(ui.point or "CENTER", UIParent, ui.relPoint or ui.point or "CENTER", tonumber(ui.x) or 0, tonumber(ui.y) or 0)
end

---------------------------------------------------------------------------
-- Build
---------------------------------------------------------------------------
local view = { selected = nil, eventTab = "overview", mainTab = "raids", form = nil, sideList = "upcoming" }
local Refresh, ShowForm, ShowDetail, ShowEmpty, PlaceHeader
-- 0.12.8: the event's header, and its height when the second line of actions does not fit next to the date and size
-- (then that line wraps under them)
local HEADER_H, HEADER_WRAP_H = 96, 134

local function BuildHeader(f)
    local head = CreateFrame("Frame", nil, f)
    head:SetPoint("TOPLEFT", 0, 0); head:SetPoint("TOPRIGHT", 0, 0); head:SetHeight(HEAD_H)
    head:EnableMouse(true)
    head:RegisterForDrag("LeftButton")
    head:SetScript("OnDragStart", function() f:StartMoving() end)
    head:SetScript("OnDragStop", function() f:StopMovingOrSizing(); SavePos() end)
    f.head = head
    -- 0.12.1: warm dark red fading into the window's glass, inside the window's rounded corners
    head.bg = ns.Tex(head, "BACKGROUND")
    head.bg:SetPoint("TOPLEFT", 6, -5); head.bg:SetPoint("BOTTOMRIGHT", -6, 0)
    ns.Grad(head.bg, "VERTICAL", C.hordeGlass, 0, C.hordeDeep, 0.85)
    -- 0.13.0: a mountain range behind that gradient (raid_header, its own Horde reds)
    head.art = ns.Img(head, ns.RAID_TEX.header, "BACKGROUND", -1, { 1, 1, 1 }, 0.9)
    head.art:SetPoint("TOPLEFT", head.bg, "TOPLEFT"); head.art:SetPoint("BOTTOMRIGHT", head.bg, "BOTTOMRIGHT")
    -- a hanging Horde banner (red, the crest on it): one at each end of the header
    local function Banner()
        local b = CreateFrame("Frame", nil, head)
        b:SetSize(26, 64)
        b.cloth = ns.Tex(b, "ARTWORK", C.horde, 0.9)
        b.cloth:SetAllPoints()
        b.hem = ns.Tex(b, "OVERLAY", C.bronze, 0.8)
        b.hem:SetPoint("TOPLEFT"); b.hem:SetPoint("TOPRIGHT"); b.hem:SetHeight(3)
        b.crest = Icon(b, 22, ICONS.crest, "OVERLAY")
        b.crest:SetPoint("TOP", 0, -12)
        b.crest:SetVertexColor(C.hordeGlass[1], C.hordeGlass[2], C.hordeGlass[3], 0.85)
        return b
    end
    head.flags = { Banner(), Banner() }
    head.flags[1]:SetPoint("TOPLEFT", 14, -4)
    -- the kodo portrait in a bronze ring, as the minimap button
    head.portraitBg = ns.Circle(head, "ARTWORK")
    head.portraitBg:SetSize(58, 58)
    head.portraitBg:SetPoint("LEFT", head.flags[1], "RIGHT", 10, 4)
    head.portraitBg:SetVertexColor(C.hordeGlass[1], C.hordeGlass[2], C.hordeGlass[3], 0.95)
    head.portrait = Icon(head, 40, ICONS.kodo, "OVERLAY")
    head.portrait:SetPoint("CENTER", head.portraitBg, "CENTER")
    head.ring = ns.Img(head, "circlering", "OVERLAY", 2, C.bronze, 0.95)
    head.ring:SetAllPoints(head.portraitBg)
    local title = ns.Font(head, "title", 26, C.bronzePale)
    title:SetPoint("TOPLEFT", head.portraitBg, "TOPRIGHT", 12, -4)
    title:SetText(L.title)
    local sub = ns.Font(head, "label", 13, C.bronze)
    sub:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 2, -2)
    sub:SetText(L.subtitle)
    f.titleText, f.subtitleText = title, sub

    local close = Button(head, "X", 30, 30, "KodoTimesRaidClose")
    close:SetPoint("TOPRIGHT", -12, -12)
    close.tip = { L.close }
    close:SetScript("OnClick", function() f:Hide() end)
    head.flags[2]:SetPoint("TOPRIGHT", close, "TOPLEFT", -10, 8)
    f.mainTabBar = CreateFrame("Frame", nil, head)
    f.mainTabBar:SetPoint("TOPRIGHT", head.flags[2], "TOPLEFT", -12, -2)
    f.mainTabBar:SetSize(10, 56)
    f.mainTabButtons, f.mainPanels = {}, {}
end

local function BuildSidebar(f)
    local side = Panel(f)
    side:SetPoint("TOPLEFT", 14, -HEAD_H - 8)
    side:SetPoint("BOTTOMLEFT", 14, 14)
    side:SetWidth(SIDE_W)
    f.side = side
    -- a faint Horde crest under the lists (0.12.1)
    side.crest = Icon(side, 150, ICONS.crest, "BORDER")
    side.crest:SetPoint("BOTTOM", 0, 96)
    side.crest:SetVertexColor(C.horde[1], C.horde[2], C.horde[3], 0.1)

    local new = Button(side, L.newEvent, SIDE_W - 24, 34, "KodoTimesRaidNew", C.horde)
    new:SetPoint("TOP", 0, -12)
    new:SetScript("OnClick", function() ShowForm(nil) end)
    f.newButton = new

    -- two folding lists, one open at a time: Közelgő raidek and Korábbi raidek
    local function ListHeader(name, text, which)
        local h = CreateFrame("Button", name, side)
        h:SetHeight(26)
        h.text = ns.Font(h, "title", 16, C.bronzePale)
        h.text:SetPoint("LEFT", 4, 0)
        h.text:SetText(text)
        -- up while the list is open, down while folded (PlaceList)
        h.arrow = Icon(h, 16, ICONS.arrowDown)
        h.arrow:SetPoint("RIGHT", -4, 0)
        h.arrow:SetVertexColor(C.bronze[1], C.bronze[2], C.bronze[3], 1)
        function h:SetOpen(open)
            self.open = open
            SetIcon(self.arrow, open and ICONS.arrowUp or ICONS.arrowDown)
        end
        h:SetScript("OnClick", function()
            if view.sideList == which then return end
            view.sideList = which
            Refresh()
        end)
        return h
    end
    f.upcomingHeader = ListHeader("KodoTimesRaidUpcomingHeader", L.upcoming, "upcoming")
    f.upcomingText = f.upcomingHeader.text
    f.pastHeader = ListHeader("KodoTimesRaidPastHeader", L.past, "past")

    f.rows = {}
    for i = 1, ROWS do
        local r = CreateFrame("Button", "KodoTimesRaidRow" .. i, side)
        r:SetHeight(50)
        -- 0.13.0: a raised card (raid_button)
        r.glass = Glass(r, { radius = 8, alpha = 0.5, shadow = false, material = "button" })
        -- the selected row: a gold glow around its gold edge, its light gold (Refresh)
        r.glow = ns.Slice(r, "glow", 0.5, "BACKGROUND", -8):Fit(r, 18, 8)
        r.glow:SetColor(C.gold, 0.3)
        r.glow:Hide()
        r.icon = Icon(r, 38, nil)
        r.icon:SetPoint("LEFT", 6, 0)
        r.name = ns.Font(r, "bold", 14, C.text)
        r.name:SetPoint("TOPLEFT", r.icon, "TOPRIGHT", 8, -1)
        r.name:SetPoint("RIGHT", -8, 0)
        r.when = ns.Font(r, "body", 12, C.sub)
        r.when:SetPoint("BOTTOMLEFT", r.icon, "BOTTOMRIGHT", 8, 1)
        r.size = ns.Font(r, "body", 12, C.sub, "RIGHT")
        r.size:SetPoint("BOTTOMRIGHT", -8, 7)
        -- 0.12.8: people before the size, as in the design
        r.sizeIcon = Icon(r, 14, ICONS.people)
        r.sizeIcon:SetPoint("RIGHT", r.size, "LEFT", -4, 0)
        r.flag = ns.Font(r, "bold", 14, C.kill, "RIGHT")
        r.flag:SetPoint("TOPRIGHT", -8, -6)
        -- Beosztva / Tartalék (UI.RowBadge): top right, left of the flag; the name then ends left of it
        r.badge = ns.Pill(r, 10)
        r.badge:SetPoint("TOPRIGHT", r.flag, "TOPLEFT", -4, 1)
        r.badge:Hide()
        -- the count (UI.RowCount, 0.12.7): left of the badge, or where the badge would be; placed by Refresh
        r.count = ns.Pill(r, 10)
        r.count:Hide()
        r:SetScript("OnClick", function(self)
            view.selected, view.form = self.key, nil
            Refresh()
        end)
        r:Hide()
        f.rows[i] = r
    end
    -- 0.14.1: a day heading before each day's first raid under Közelgő raidek ("Szerda, dec. 16.", a thin bronze line
    -- after it); placed and filled by Refresh / PlaceList, hidden under Korábbi raidek
    f.dayHeads = {}
    for i = 1, ROWS do
        local h = CreateFrame("Frame", "KodoTimesRaidDay" .. i, side)
        h:SetHeight(DAY_H)
        h.text = ns.Font(h, "label", 12, C.bronzePale)
        h.text:SetPoint("LEFT", 4, 0)
        h.line = ns.Tex(h, "ARTWORK", C.bronze, 0.35)
        h.line:SetHeight(1)
        h.line:SetPoint("LEFT", h.text, "RIGHT", 8, 0)
        h.line:SetPoint("RIGHT", -4, 0)
        h:Hide()
        f.dayHeads[i] = h
    end
    f.moreText = ns.Font(side, "body", 12, C.muted)
    local empty = ns.Font(side, "body", 13, C.muted)
    empty:SetWordWrap(true)
    f.emptyText = empty

    -- 0.12.8: a refresh icon on Újraszinkronizálás, the sync state after its icon (a check mark once synced: SyncLine)
    local resync = Button(side, L.resync, SIDE_W - 24, 30, "KodoTimesRaidResync", nil, ICONS.refresh)
    resync:SetPoint("BOTTOM", 0, 12)
    resync:SetScript("OnClick", function() ns.RaidSync.Resync() end)
    f.resyncButton = resync
    local last = ns.Font(side, "body", 11, C.muted)
    last:SetPoint("BOTTOMLEFT", resync, "TOPLEFT", 2, 6)
    last:SetPoint("RIGHT", -12, 0)
    f.lastSyncText = last
    local st = ns.Font(side, "bold", 12, C.sub)
    st:SetPoint("BOTTOMLEFT", last, "TOPLEFT", 20, 4)
    st:SetPoint("RIGHT", -12, 0)
    st:SetWordWrap(true)
    f.syncText = st
    f.syncIcon = Icon(side, 14, ICONS.check)
    f.syncIcon:SetPoint("RIGHT", st, "LEFT", -6, 0)
end

-- the content area: an empty note, an event's page or the form
local function BuildContent(f)
    local c = CreateFrame("Frame", nil, f)
    c:SetPoint("TOPLEFT", f.side, "TOPRIGHT", 14, 0)
    c:SetPoint("BOTTOMRIGHT", -14, 14)
    f.content = c

    local empty = Panel(c)
    empty:SetAllPoints(c)
    empty.text = ns.Font(empty, "body", 15, C.muted, "CENTER")
    empty.text:SetPoint("CENTER")
    f.emptyView = empty

    -- event page
    local d = CreateFrame("Frame", nil, c)
    d:SetAllPoints(c)
    f.detail = d
    local hd = Panel(d)
    hd:SetPoint("TOPLEFT"); hd:SetPoint("TOPRIGHT"); hd:SetHeight(HEADER_H)
    hd.icon = Icon(hd, 72, nil)
    hd.icon:SetPoint("TOPLEFT", 12, -12)   -- 0.12.8: from the top, so a taller header (PlaceHeader) keeps it in place
    hd.name = ns.Font(hd, "title", 24, C.text)
    hd.name:SetPoint("TOPLEFT", hd.icon, "TOPRIGHT", 14, -4)
    -- the date next to a calendar icon, the size next to a people icon (0.12.1)
    hd.whenIcon = Icon(hd, 18, ICONS.calendar)
    hd.whenIcon:SetPoint("BOTTOMLEFT", hd.icon, "BOTTOMRIGHT", 14, 4)
    hd.when = ns.Font(hd, "body", 14, C.sub)
    hd.when:SetPoint("LEFT", hd.whenIcon, "RIGHT", 6, 0)
    hd.sizeIcon = Icon(hd, 18, ICONS.people)
    hd.sizeIcon:SetPoint("LEFT", hd.when, "RIGHT", 22, 0)
    hd.size = ns.Font(hd, "body", 14, C.sub)
    hd.size:SetPoint("LEFT", hd.sizeIcon, "RIGHT", 6, 0)
    hd.status = ns.Pill(hd, 13)
    hd.status:SetPoint("TOPLEFT", hd.name, "TOPRIGHT", 14, 0)
    hd.deadline = ns.Font(hd, "body", 12, C.muted)
    hd.deadline:SetPoint("TOPLEFT", hd.status, "BOTTOMLEFT", 2, -6)
    hd.conflict = ns.Pill(hd, 12)
    hd.conflict:SetPoint("LEFT", hd.status, "RIGHT", 8, 0)
    hd.conflict:EnableMouse(true)
    hd.conflict:SetScript("OnEnter", function(self) if self.tip then Tip(self, self.tip) end end)
    hd.conflict:SetScript("OnLeave", HideTip)
    hd.actionBar = CreateFrame("Frame", nil, hd)
    hd.actionBar:SetPoint("TOPRIGHT", -12, -12)
    hd.actionBar:SetSize(10, 30)
    -- 0.12.8: placed again when the window is resized (the second line of actions may have to wrap or may unwrap)
    hd:SetScript("OnSizeChanged", function(self) if self.rec and self:IsShown() then PlaceHeader(self.rec) end end)
    f.actionButtons = {}
    f.header = hd

    local bar = CreateFrame("Frame", nil, d)
    bar:SetPoint("TOPLEFT", hd, "BOTTOMLEFT", 0, -10)
    bar:SetPoint("TOPRIGHT", hd, "BOTTOMRIGHT", 0, -10)
    bar:SetHeight(30)
    bar:SetScript("OnSizeChanged", function() PlaceEventTabs() end)
    f.eventTabBar, f.eventTabButtons, f.eventPanels = bar, {}, {}
    local body = CreateFrame("Frame", nil, d)
    body:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 0, -10)
    body:SetPoint("BOTTOMRIGHT", 0, 0)
    f.eventBody = body

    -- a confirmation (Törlés, Lemondás ...), inside the window: UI.Confirm
    local cf = CreateFrame("Frame", "KodoTimesRaidConfirm", f)
    cf:SetSize(380, 150)
    cf:SetPoint("CENTER")
    cf:SetFrameLevel((f:GetFrameLevel() or 1) + 40)
    cf:EnableMouse(true)
    cf.glass = Glass(cf, { radius = 12, alpha = 0.96 })
    cf.frame = ns.RaidSlice(cf, "frame", nil, "BORDER", 2):Fit(cf, 24)   -- 0.13.0: the window's frame, smaller
    cf.frame:SetColor({ 1, 1, 1 }, 0.95)
    cf.text = ns.Font(cf, "bold", 14, C.text, "CENTER")
    cf.text:SetPoint("TOP", 0, -22)
    cf.text:SetWidth(340)
    cf.text:SetWordWrap(true)
    cf.yes = Button(cf, L.yes, 140, 30, "KodoTimesRaidConfirmYes", C.kill)
    cf.yes:SetPoint("BOTTOMRIGHT", cf, "BOTTOM", -8, 18)
    cf.no = Button(cf, L.no, 140, 30, "KodoTimesRaidConfirmNo")
    cf.no:SetPoint("BOTTOMLEFT", cf, "BOTTOM", 8, 18)
    cf.no:SetScript("OnClick", function() cf:Hide() end)
    cf:Hide()
    f.confirm = cf
end

---------------------------------------------------------------------------
-- The event form
---------------------------------------------------------------------------
local function Label(parent, text, anchor, x, y)
    local fs = ns.Font(parent, "label", 13, C.goldSoft)
    fs:SetPoint("TOPLEFT", anchor, "TOPLEFT", x, y)
    fs:SetText(text)
    return fs
end
local function ErrText(parent, holder)
    local e = ns.Font(parent, "body", 11, C.kill)
    e:SetPoint("TOPLEFT", holder, "BOTTOMLEFT", 2, -2)
    e:SetText("")
    return e
end

local function BuildForm(f)
    local p = Panel(f.content)
    p:SetAllPoints(f.content)
    f.form = p
    p.heading = ns.Font(p, "title", 20, C.bronze)
    p.heading:SetPoint("TOPLEFT", 16, -14)
    local LX, FX = 16, 150   -- label column, field column
    local fields = {}
    p.fields = fields

    local function Row(key, label, y, holder)
        if label then Label(p, label, p, LX, y - 6) end
        holder:SetPoint("TOPLEFT", p, "TOPLEFT", FX, y)
        holder.err = ErrText(p, holder)
        holder.key = key
        fields[key] = holder
        return holder
    end

    Row("name", L.fName, -50, Edit(p, "KodoTimesRaidFormName", 300, 26)):SetMaxLetters(60)

    -- raid: one button per catalogue raid, in a marked group. 0.15.0: the Raid / BG switch in the label column (where
    -- the Raid label was) decides which kind's three buttons show: the raids or the battlegrounds, in the same places
    local raidBox = CreateFrame("Frame", "KodoTimesRaidFormRaid", p)
    raidBox:SetSize(3 * 150 + 8, 34)
    raidBox.glass = Glass(raidBox, { radius = 8, alpha = 0.2, shadow = false })
    raidBox.buttons = {}
    local kindBox = CreateFrame("Frame", "KodoTimesRaidFormKind", p)
    kindBox:SetSize(2 * 60 + 8, 34)
    kindBox.glass = Glass(kindBox, { radius = 8, alpha = 0.2, shadow = false })
    kindBox:SetPoint("TOPLEFT", p, "TOPLEFT", LX - 4, -96)
    kindBox.buttons = {}
    for i, kind in ipairs(ns.RaidCatalog.KINDS) do
        local b = Button(kindBox, L.kinds[kind], 56, 28, "KodoTimesRaidFormKind_" .. kind)
        b:SetPoint("LEFT", 4 + (i - 1) * 60, 0)
        b:SetScript("OnClick", function() p:PickKind(kind) end)
        kindBox.buttons[kind] = b
    end
    for _, kind in ipairs(ns.RaidCatalog.KINDS) do
        for i, r in ipairs(ns.RaidCatalog.List(kind)) do
            local b = Button(raidBox, r.name, 146, 28, "KodoTimesRaidFormRaid_" .. r.id)
            b:SetPoint("LEFT", 4 + (i - 1) * 150, 0)
            b.icon = Icon(b.face, 20, r.icon)
            b.icon:SetPoint("LEFT", 6, 0)
            b.label:ClearAllPoints()
            b.label:SetPoint("LEFT", b.icon, "RIGHT", 6, 0)
            b.raid = r
            b:SetScript("OnClick", function(self) p:SelectRaid(self.raid.id, true) end)
            raidBox.buttons[r.id] = b
        end
    end
    Row("raid", nil, -96, raidBox)

    local sizeBox = CreateFrame("Frame", "KodoTimesRaidFormSize", p)
    sizeBox:SetSize(3 * 84 + 8, 34)
    sizeBox.glass = Glass(sizeBox, { radius = 8, alpha = 0.2, shadow = false })
    sizeBox.buttons = {}
    for i, size in ipairs(ns.RaidCatalog.SIZES) do
        local b = Button(sizeBox, format(L.players, size), 80, 28, "KodoTimesRaidFormSize_" .. size)
        b:SetPoint("LEFT", 4 + (i - 1) * 84, 0)
        b:SetScript("OnClick", function() p:SelectSize(size) end)
        sizeBox.buttons[size] = b
    end
    Row("size", L.fSize, -146, sizeBox)
    -- 0.15.0: a battleground's size is its own: the size buttons give way to it as text ("15 fő")
    local sizeFixed = ns.Font(p, "bold", 14, C.text)
    sizeFixed:SetPoint("LEFT", sizeBox, "LEFT", 8, 0)
    sizeFixed:Hide()
    p.sizeFixed = sizeFixed
    -- 0.12.11: Raidek száma (1 or 2) right of the size; a 40-player event is always 1 raid, so it is hidden there
    local raidsBox = CreateFrame("Frame", "KodoTimesRaidFormRaids", p)
    raidsBox:SetSize(2 * 44 + 8, 34)
    raidsBox.glass = Glass(raidsBox, { radius = 8, alpha = 0.2, shadow = false })
    raidsBox.buttons = {}
    for n = 1, 2 do
        local b = Button(raidsBox, tostring(n), 40, 28, "KodoTimesRaidFormRaids_" .. n)
        b:SetPoint("LEFT", 4 + (n - 1) * 44, 0)
        b:SetScript("OnClick", function() p:SelectRaids(n) end)
        raidsBox.buttons[n] = b
    end
    raidsBox.label = Label(p, L.fRaids, sizeBox, 3 * 84 + 8 + 16, -6)
    raidsBox:SetPoint("TOPLEFT", sizeBox, "TOPLEFT", 3 * 84 + 8 + 116, 0)
    raidsBox.err = ErrText(p, raidsBox)
    raidsBox.key = "raids"
    fields.raids = raidsBox

    -- 0.12.8: the date fields 140 wide and closer together, so the hint after Határidő fits the default window
    Row("start", L.fStart, -196, Edit(p, "KodoTimesRaidFormStart", 140, 26))
    local dl = Edit(p, "KodoTimesRaidFormDeadline", 140, 26)
    Label(p, L.fDeadline, fields.start, 154, -6)
    dl:SetPoint("TOPLEFT", fields.start, "TOPLEFT", 222, 0)
    dl.err = ErrText(p, dl)
    dl.key = "deadline"
    fields.deadline = dl
    local hint = ns.Font(p, "body", 11, C.muted)
    hint:SetPoint("TOPLEFT", dl, "TOPRIGHT", 10, -7)
    hint:SetText(L.dateHint)
    -- the expected end and the invite time (0.11.3): on a new event both follow the start until edited by hand
    Row("end", L.fEnd, -242, Edit(p, "KodoTimesRaidFormEnd", 140, 26))
    local inv = Edit(p, "KodoTimesRaidFormInvite", 140, 26)
    Label(p, L.fInvite, fields["end"], 154, -6)
    inv:SetPoint("TOPLEFT", fields["end"], "TOPLEFT", 262, 0)
    inv.err = ErrText(p, inv)
    inv.key = "invite"
    fields.invite = inv
    fields.start:SetScript("OnTextChanged", function(self) p:FollowStart() end)
    for _, e in ipairs({ fields["end"], inv }) do
        e:SetScript("OnTextChanged", function(self, userInput) if userInput then p.follow = false end end)
    end

    local tb = CreateFrame("Frame", "KodoTimesRaidFormTargets", p)
    tb:SetSize(4 * 112, 30)
    tb.glass = Glass(tb, { radius = 8, alpha = 0.2, shadow = false })
    tb.boxes, tb.labels = {}, {}
    for i, role in ipairs(ns.RaidCatalog.ROLES) do
        local lab = ns.Font(tb, "body", 12, C.sub)
        lab:SetPoint("LEFT", 6 + (i - 1) * 112, 0)
        lab:SetText(L.roles[role])
        tb.labels[role] = lab
        local e = Edit(tb, "KodoTimesRaidFormTarget_" .. role, 38, 24)
        e:SetPoint("LEFT", lab, "RIGHT", 4, 0)
        e:SetMaxLetters(2)
        e:SetScript("OnTextChanged", function() p:UpdateTotal() end)
        tb.boxes[role] = e
    end
    Row("targets", L.fTargets, -288, tb)
    -- 0.15.0: a battleground has no tank: its Tank box is hidden (and 0), the other three move left into its place
    function tb:Place(bg)
        local i = 0
        for _, role in ipairs(ns.RaidCatalog.ROLES) do
            local shown = not (bg and role == "tank")
            self.labels[role]:SetShown(shown)
            self.boxes[role]:SetShown(shown)
            if shown then
                self.labels[role]:ClearAllPoints()
                self.labels[role]:SetPoint("LEFT", 6 + i * 112, 0)
                i = i + 1
            end
        end
        self:SetWidth(i * 112)
    end
    -- 0.12.8: under the Role-célok label (right of the boxes it ran past the default window's edge)
    tb.total = ns.Font(p, "body", 12, C.muted)
    tb.total:SetPoint("TOPLEFT", p, "TOPLEFT", LX, -288 - 26)

    local desc = Edit(p, "KodoTimesRaidFormDesc", 460, 70, true)
    desc:SetMaxBytes(ns.Raid.DESC_MAX)
    Row("desc", L.fDesc, -334, desc)

    p.general = ns.Font(p, "bold", 12, C.kill)
    p.general:SetPoint("TOPLEFT", p, "TOPLEFT", FX, -414)
    p.draft = Button(p, L.saveDraft, 170, 32, "KodoTimesRaidFormDraft")
    p.draft:SetPoint("TOPLEFT", p, "TOPLEFT", FX, -432)
    p.draft:SetScript("OnClick", function() p:Submit("Draft") end)
    p.publish = Button(p, L.publish, 150, 32, "KodoTimesRaidFormPublish", C.horde)
    p.publish:SetPoint("LEFT", p.draft, "RIGHT", 10, 0)
    p.publish:SetScript("OnClick", function() p:Submit("SignupsOpen") end)
    p.cancel = Button(p, L.cancel, 110, 32, "KodoTimesRaidFormCancel")
    p.cancel:SetPoint("LEFT", p.publish, "RIGHT", 10, 0)
    p.cancel:SetScript("OnClick", function()
        view.form = nil
        Refresh()
    end)
    -- 0.13.0: the narrowest window (880 wide) leaves the form 588 px, less than the description (460 from x 150), the
    -- three buttons and the date hint need: there the description is narrower, the buttons 160 / 140 / 100 and the
    -- hint under the Kezdés label. From 920 wide (the default) the form is as before.
    function p:Fit()
        local width = tonumber(self:GetWidth()) or 0
        if width <= FX then return end   -- not laid out yet
        desc:SetWidth(math.min(460, width - FX - 16))
        -- the buttons end at FX + 450, the hint at FX + 372 + its text
        local need = math.max(FX + 170 + 10 + 150 + 10 + 110, FX + 222 + 140 + 10 + (tonumber(hint:GetStringWidth()) or 0))
        local narrow = width < need + 8
        self.draft:SetWidth(narrow and 160 or 170)
        self.publish:SetWidth(narrow and 140 or 150)
        self.cancel:SetWidth(narrow and 100 or 110)
        hint:ClearAllPoints()
        if narrow then hint:SetPoint("TOPLEFT", p, "TOPLEFT", LX, -196 - 24)
        else hint:SetPoint("TOPLEFT", dl, "TOPRIGHT", 10, -7) end
        self.narrow = narrow
    end
    p:SetScript("OnSizeChanged", function(self) self:Fit() end)

    function p:Mark(key, msg)
        local h = fields[key]
        if not h then return end
        h.invalid = msg or nil
        h.err:SetText(msg or "")
        h.glass.line:SetColor(msg and C.kill or C.bronze, msg and 0.95 or 0.28)
    end
    function p:ClearMarks()
        for key in pairs(fields) do self:Mark(key, nil) end
        self.general:SetText("")
    end
    -- 0.15.0: which kind's buttons the form shows ("raid" or "bg"). A battleground hides the size buttons (its size is
    -- shown as text), Raidek száma and the Tank target (0).
    function p:SelectKind(kind)
        self.kind = kind == "bg" and "bg" or "raid"
        local bg = self.kind == "bg"
        for k, b in pairs(kindBox.buttons) do b:SetActive(k == self.kind) end
        for _, b in pairs(raidBox.buttons) do b:SetShown(b.raid.kind == self.kind) end
        sizeBox:SetShown(not bg)
        sizeFixed:SetShown(bg)
        tb:Place(bg)
        if bg then tb.boxes.tank:SetText("0") end
    end
    -- the switch clicked: the other kind starts with nothing picked
    function p:PickKind(kind)
        if kind == self.kind then return end
        self:SelectKind(kind)
        self.raid, self.size = nil, nil
        for _, b in pairs(raidBox.buttons) do b:SetActive(false) end
        for _, b in pairs(sizeBox.buttons) do b:SetActive(false) end
        sizeFixed:SetText("")
        for role, e in pairs(tb.boxes) do e:SetText(self.kind == "bg" and role == "tank" and "0" or "") end
        self:SelectRaids(1)
    end
    -- 0.12.11: 1 or 2 raids; only a 10- or 20-player event may be 2 (the selector is hidden for the others).
    -- 0.15.0: a battleground event is always 1 (hidden there too)
    function p:SelectRaids(n)
        local split = (tonumber(self.size) == 10 or tonumber(self.size) == 20) and self.kind ~= "bg"
        self.raids = (split and n == 2) and 2 or 1
        for k, b in pairs(raidsBox.buttons) do b:SetActive(k == self.raids) end
        raidsBox:SetShown(split)
        raidsBox.label:SetShown(split)
        self:UpdateTotal()
    end
    function p:SelectSize(size, keepTargets)
        self.size = size
        for s, b in pairs(sizeBox.buttons) do b:SetActive(s == size) end
        sizeFixed:SetText(size and format(L.players, size) or "")
        self:SelectRaids(self.raids)
        -- 0.15.0: a battleground's targets are its own (SelectRaid fills them), never the raid defaults of its size
        if not keepTargets and self.kind ~= "bg" then
            local t = ns.RaidCatalog.DefaultTargets(size) or {}
            for role, e in pairs(tb.boxes) do e:SetText(tostring(t[role] or 0)) end
        end
        self:UpdateTotal()
    end
    function p:SelectRaid(id, withSize)
        self.raid = id
        for rid, b in pairs(raidBox.buttons) do b:SetActive(rid == id) end
        local r = ns.RaidCatalog.Get(id)
        -- 0.15.0: a battleground takes its size and its own role targets (Tank 0)
        if withSize and r and r.kind == "bg" then
            self:SelectSize(r.size, true)
            local t = ns.RaidCatalog.Targets(id) or {}
            for role, e in pairs(tb.boxes) do e:SetText(tostring(t[role] or 0)) end
            self:UpdateTotal()
        elseif withSize and r then self:SelectSize(r.size) end
    end
    -- the default expected end and invite time of an event starting at start
    local function DefaultTimes(start) return start + 3 * 3600, start - 15 * 60 end
    function p:FollowStart()
        if not self.follow then return end
        local start = UI.ParseInput(fields.start:GetText())
        if not start then return end
        local finish, invite = DefaultTimes(start)
        fields["end"]:SetText(UI.FormatInput(finish))
        fields.invite:SetText(UI.FormatInput(invite))
    end
    function p:UpdateTotal()
        local sum = 0
        for _, e in pairs(tb.boxes) do sum = sum + (tonumber(e:GetText()) or 0) end
        tb.total:SetText(format(self.raids == 2 and L.totalPerRaid or L.total, sum, tonumber(self.size) or 0))
    end
    -- what the form holds, as event data (start / deadline / end / invite nil when they do not parse)
    function p:Collect()
        local t = {}
        for role, e in pairs(tb.boxes) do
            local txt = Trim(e:GetText())
            t[role] = txt == "" and 0 or tonumber(txt) or -1
        end
        return {
            name = Trim(fields.name:GetText()), raid = self.raid, size = self.size,
            raids = self.raids == 2 and 2 or nil,   -- 1 raid is left out: such an event is as before 0.12.11
            start = UI.ParseInput(fields.start:GetText()), deadline = UI.ParseInput(fields.deadline:GetText()),
            ["end"] = UI.ParseInput(fields["end"]:GetText()), invite = UI.ParseInput(fields.invite:GetText()),
            targets = t, desc = desc:GetText() or "", status = self.status,
        }
    end
    function p:Submit(status)
        self:ClearMarks()
        local data = self:Collect()
        data.status = status
        -- an event once published keeps its status when edited: Mentés does not reopen a closed or past event
        if self.rec and self.rec.data.status ~= "Draft" then data.status = self.rec.data.status end
        local errs = ns.Raid.ValidateEvent(data) or {}
        if not data.start and Trim(fields.start:GetText()) ~= "" then errs.start = L.badDate end
        if not data.deadline and Trim(fields.deadline:GetText()) ~= "" then errs.deadline = L.badDate end
        -- optional in the data (older events lack them), required on the form
        for _, key in ipairs({ "end", "invite" }) do
            if not data[key] then errs[key] = Trim(fields[key]:GetText()) ~= "" and L.badDate or L.needDate end
        end
        if next(errs) then
            for key, msg in pairs(errs) do
                if fields[key] then self:Mark(key, msg) else self.general:SetText(msg) end
            end
            return false
        end
        local rec, saveErrs = ns.Raid.Save("event", self.rec and self.rec.id, data, self.rec and self.rec.v)
        if not rec then
            for key, msg in pairs(saveErrs or {}) do
                if fields[key] then self:Mark(key, msg) else self.general:SetText(msg) end
            end
            return false
        end
        view.selected, view.form = ns.Raid.Key("event", rec.id), nil
        Refresh()
        return true
    end
    -- fill the form: rec = nil for a new event
    function p:Open(rec)
        self.rec = rec
        self:Fit()
        self:ClearMarks()
        local d = rec and rec.data or {}
        self.heading:SetText(rec and L.formEdit or L.formNew)
        fields.name:SetText(d.name or "")
        local now = ns.Raid.Now()
        local start = tonumber(d.start)
        if not start then   -- tomorrow 20:00
            local t = date("*t", now + 86400)
            start = time({ year = t.year, month = t.month, day = t.day, hour = 20, min = 0, sec = 0 })
        end
        self.follow = false
        fields.start:SetText(UI.FormatInput(start))
        fields.deadline:SetText(UI.FormatInput(tonumber(d.deadline) or (start - 3600)))
        -- from the record; an event without them (new, or saved by 0.11.0-0.11.2) gets start + 3 h and start - 15 min
        local finish, invite = DefaultTimes(start)
        fields["end"]:SetText(UI.FormatInput(tonumber(d["end"]) or finish))
        fields.invite:SetText(UI.FormatInput(tonumber(d.invite) or invite))
        self.follow = d["end"] == nil and d.invite == nil
        desc:SetText(d.desc or "")
        -- 0.15.0: editing a battleground event shows the battlegrounds; a new event starts with the raids
        self:SelectKind(ns.RaidCatalog.IsBG(d.raid) and "bg" or "raid")
        self.raid = nil
        for _, b in pairs(raidBox.buttons) do b:SetActive(false) end
        if d.raid then self:SelectRaid(d.raid, false) end
        self.size = nil
        self.raids = ns.Raid.RaidCount(d)
        for _, b in pairs(sizeBox.buttons) do b:SetActive(false) end
        if d.size then
            self:SelectSize(d.size, true)
            for role, e in pairs(tb.boxes) do e:SetText(tostring((d.targets or {})[role] or 0)) end
        else
            self:SelectRaids(1)
            sizeFixed:SetText("")
            for _, e in pairs(tb.boxes) do e:SetText("") end
        end
        self:UpdateTotal()
        local published = rec and rec.data.status ~= "Draft"
        self.draft:SetShown(not published)
        self.publish:SetLabel(published and L.saveChanges or L.publish)
    end
end

---------------------------------------------------------------------------
-- Overview tab
---------------------------------------------------------------------------
-- the Roster állapot roles: DPS stands for the melee and ranged targets together
local SUMMARY_ROLES = { "tank", "healer", "dps" }

local function BuildOverview(panel)
    local roster = Panel(panel, L.rosterState)
    roster:SetPoint("TOPLEFT"); roster:SetPoint("TOPRIGHT"); roster:SetHeight(112)
    roster.cells = {}
    for i, role in ipairs(SUMMARY_ROLES) do
        local cell = CreateFrame("Frame", nil, roster)
        cell:SetSize(124, 52)
        cell:SetPoint("TOPLEFT", 12 + (i - 1) * 130, -40)
        cell.glass = Glass(cell, { radius = 8, alpha = 0.45, shadow = false })
        -- 0.12.1: the role's icon, and a check mark once the role's target is met (ShowOverview)
        cell.icon = Icon(cell, 26, ICONS[role])
        cell.icon:SetPoint("LEFT", 8, 0)
        cell.name = ns.Font(cell, "bold", 13, C.text)
        cell.name:SetPoint("TOPLEFT", 42, -8)
        cell.name:SetText(L.roles[role])
        cell.count = ns.Font(cell, "body", 14, C.sub)
        cell.count:SetPoint("BOTTOMLEFT", 42, 8)
        cell.check = Icon(cell, 16, ICONS.check)
        cell.check:SetPoint("LEFT", cell.count, "RIGHT", 6, 0)
        cell.check:Hide()
        roster.cells[role] = cell
    end
    roster.total = ns.Font(roster, "title", 24, C.text, "CENTER")
    roster.total:SetPoint("TOPRIGHT", -24, -38)
    roster.totalLabel = ns.Font(roster, "body", 12, C.sub, "CENTER")
    roster.totalLabel:SetPoint("TOP", roster.total, "BOTTOM", 0, -2)
    roster.totalLabel:SetText(L.headcount)
    roster.barBg = ns.Tex(roster, "ARTWORK", C.hordeDeep, 0.9)
    roster.barBg:SetSize(120, 6)
    roster.barBg:SetPoint("TOPRIGHT", -16, -86)
    roster.bar = ns.Tex(roster, "OVERLAY", C.green, 0.9)
    roster.bar:SetPoint("LEFT", roster.barBg, "LEFT")
    roster.bar:SetHeight(6)
    panel.roster = roster

    -- the strip at the bottom (the signup bar), when a later file set one
    if overviewBar then
        local bar = Panel(panel)
        bar:SetPoint("BOTTOMLEFT"); bar:SetPoint("BOTTOMRIGHT"); bar:SetHeight(overviewBar.height)
        overviewBar.build(bar)
        panel.bar = bar
    end

    -- 0.12.0: left the Raid buff lefedettség block (filled by RaidBuffs.lua), right Raid infó and under it the
    -- Rövid leírás. A block too small for its content (a small window) cuts it off instead of spilling over.
    local buffs = Panel(panel, L.buffCoverage)
    buffs:SetPoint("TOPLEFT", roster, "BOTTOMLEFT", 0, -10)
    if panel.bar then buffs:SetPoint("BOTTOMRIGHT", panel.bar, "TOP", -6, 10)
    else buffs:SetPoint("BOTTOMRIGHT", panel, "BOTTOM", -6, 0) end
    if buffs.SetClipsChildren then buffs:SetClipsChildren(true) end
    panel.buffs = buffs

    local info = Panel(panel, L.raidInfo)
    info:SetPoint("TOPLEFT", roster, "BOTTOM", 6, -10)
    info:SetPoint("TOPRIGHT", roster, "BOTTOMRIGHT", 0, -10)
    info:SetHeight(138)
    -- 0.12.1: zone, size and bosses in one line, each after its icon
    local function Fact(key, anchor, gap)
        local icon = Icon(info, 16, ICONS[key])
        if anchor then icon:SetPoint("LEFT", anchor, "RIGHT", gap, 0) else icon:SetPoint("TOPLEFT", 14, -36) end
        local fs = ns.Font(info, "body", 13, C.text)
        fs:SetPoint("LEFT", icon, "RIGHT", 6, 0)
        info[key .. "Icon"] = icon
        return fs
    end
    info.zone = Fact("zone")
    info.size = Fact("people", info.zone, 12)
    info.bosses = Fact("bosses", info.size, 12)
    -- 0.11.3: empty for an event saved without them
    info.invite = ns.Font(info, "body", 13, C.text)
    info.invite:SetPoint("TOPLEFT", 14, -60)
    info.ends = ns.Font(info, "body", 13, C.text)
    info.ends:SetPoint("LEFT", info.invite, "RIGHT", 24, 0)
    -- what every raid needs (the catalogue has nothing per raid): flasks, potions, food
    info.needed = ns.Font(info, "bold", 13, C.bronze)
    info.needed:SetPoint("TOPLEFT", 14, -82)
    info.needed:SetText(L.needed)
    info.neededIcons = {}
    local prev = info.needed
    for i, key in ipairs({ "flask", "potion", "food" }) do
        local icon = Icon(info, 20, ICONS[key])
        icon:SetPoint("LEFT", prev, "RIGHT", i == 1 and 10 or 4, 0)
        info.neededIcons[i], prev = icon, icon
    end
    info.neededText = ns.Font(info, "body", 12, C.sub)
    info.neededText:SetPoint("LEFT", prev, "RIGHT", 8, 0)
    info.neededText:SetPoint("RIGHT", -12, 0)
    info.neededText:SetText(L.neededText)
    -- the bottom line (y -104 to -128) is left for buttons: RaidTactics.lua's Taktika megnyitása and Bossok (N)
    if info.SetClipsChildren then info:SetClipsChildren(true) end
    panel.info = info

    local desc = Panel(panel, L.shortDesc)
    desc:SetPoint("TOPLEFT", info, "BOTTOMLEFT", 0, -10)
    if panel.bar then desc:SetPoint("BOTTOMRIGHT", panel.bar, "TOPRIGHT", 0, 10)
    else desc:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", 0, 0) end
    desc.text = ns.Font(desc, "body", 13, C.text)
    desc.text:SetPoint("TOPLEFT", 12, -36)
    desc.text:SetPoint("BOTTOMRIGHT", -12, 10)
    desc.text:SetWordWrap(true)
    desc.text:SetJustifyV("TOP")
    if desc.SetClipsChildren then desc:SetClipsChildren(true) end
    panel.desc = desc

    for _, hook in ipairs(overviewHooks) do
        if hook.build then hook.build(panel) end
    end
end

local function ShowOverview(panel, rec)
    local d = rec.data
    -- counted from the roster's teams when the event has a roster (RaidRoster.lua), else from the signups
    -- (RaidSignups.lua): Attending and Tentative, per role against its target
    local sum = rosterSummary and rosterSummary(rec)
    if not sum then sum = ns.RaidSignups and ns.RaidSignups.RoleSummary(rec) or {} end
    -- 0.12.11: an event of 2 raids counts both: size x raids (the role targets are per raid, the summaries double them)
    local have, size = tonumber(sum.have) or 0, ns.Raid.TotalSize(d)
    -- 0.15.0: a battleground event has no tank: its cell is hidden, Gyógyító and DPS move left
    local bg = ns.Raid.IsBG(d)
    panel.roster.cells.tank:SetShown(not bg)
    local i = 0
    for _, role in ipairs(SUMMARY_ROLES) do
        local cell = panel.roster.cells[role]
        if cell:IsShown() then
            cell:ClearAllPoints()
            cell:SetPoint("TOPLEFT", 12 + i * 130, -40)
            i = i + 1
        end
    end
    for _, role in ipairs(SUMMARY_ROLES) do
        local r = sum[role] or {}
        local n, want = tonumber(r.have) or 0, tonumber(r.want) or 0
        local cell = panel.roster.cells[role]
        local full = want > 0 and n >= want
        cell.count:SetText(format("%d / %d", n, want))
        cell.count:SetTextColor(unpack(full and C.green or C.sub))
        cell.check:SetShown(full)
    end
    panel.roster.total:SetText(format("%d / %d", have, size))
    panel.roster.bar:SetWidth(math.max(1, 120 * math.min(1, size > 0 and have / size or 0)))
    local text = Trim(d.desc)
    panel.desc.text:SetText(text ~= "" and Plain(text) or L.noDesc)
    local r = ns.RaidCatalog.Get(d.raid) or {}
    panel.info.zone:SetText(r.zone or "?")
    panel.info.size:SetText(UI.SizeText(d))
    panel.info.bosses:SetText(format(L.bosses, r.bosses or 0))
    -- 0.15.0: a battleground has no bosses (the fact is hidden) and no raid buffs: Raid buff lefedettség is hidden,
    -- Raid infó and the Rövid leírás take the whole width under Roster állapot
    panel.info.bosses:SetShown(not bg)
    panel.info.bossesIcon:SetShown(not bg)
    panel.buffs:SetShown(not bg)
    panel.info:ClearAllPoints()
    if bg then panel.info:SetPoint("TOPLEFT", panel.roster, "BOTTOMLEFT", 0, -10)
    else panel.info:SetPoint("TOPLEFT", panel.roster, "BOTTOM", 6, -10) end
    panel.info:SetPoint("TOPRIGHT", panel.roster, "BOTTOMRIGHT", 0, -10)
    local invite, finish = tonumber(d.invite), tonumber(d["end"])
    panel.info.invite:SetText(invite and format(L.infoInvite, UI.FormatTime(invite, d.start)) or "")
    panel.info.ends:SetText(finish and format(L.infoEnd, UI.FormatTime(finish, d.start)) or "")
    if panel.bar and overviewBar.show then overviewBar.show(panel.bar, rec) end
    for _, hook in ipairs(overviewHooks) do
        if hook.show then hook.show(panel, rec) end
    end
end

---------------------------------------------------------------------------
-- Tabs and actions on screen
---------------------------------------------------------------------------
-- opts: iconTop (the main tabs: the icon above the label), activeTint (the event tabs: gold when active)
local function TabButton(parent, spec, name, w, h, opts)
    opts = opts or {}
    local b = Button(parent, spec.label, w, h, name, nil, spec.icon, opts.iconTop)
    b.spec, b.activeTint = spec, opts.activeTint
    if spec.soon then Soon(b) end
    return b
end

-- 0.12.8: the event tabs fill their bar: each as wide as its label and icon, what is left shared evenly. When the
-- labels are too long for the bar (a narrow window, "Jelentkezők (14) · +3"), the icons go first. Before the window is
-- laid out (no width yet) each tab is its registered width (default 116).
local TAB_GAP, TAB_PAD = 6, 10
-- 0.15.0: is an event tab shown on this event (rec nil: no event yet, every tab)
local function TabVisible(spec, rec)
    if not spec.visible or not rec then return true end
    return spec.visible(rec) and true or false
end
function PlaceEventTabs()
    local f = frame
    local list = {}
    local rec = f.header and f.header.rec
    for _, spec in ipairs(tabs.event) do
        local b = f.eventTabButtons[spec.id]
        if b then
            local vis = TabVisible(spec, rec)
            b:SetShown(vis)
            if vis then list[#list + 1] = b end
        end
    end
    if #list == 0 then return end
    local width = tonumber(f.eventTabBar:GetWidth()) or 0
    local function Natural(icons)
        local sum = (#list - 1) * TAB_GAP
        for _, b in ipairs(list) do
            b:SetIconShown(icons)
            b.natural = b:FitWidth(TAB_PAD)
            sum = sum + b.natural
        end
        return sum
    end
    local total = Natural(true)
    if width > 0 and total > width then total = Natural(false) end
    local extra = width > 0 and math.max(0, floor((width - total) / #list)) or 0
    local x = 0
    for _, b in ipairs(list) do
        local w = width > 0 and b.natural + extra or math.max(b.natural, b.spec.width or 116)
        b:SetWidth(w)
        b:ClearAllPoints()
        b:SetPoint("TOPLEFT", f.eventTabBar, "TOPLEFT", x, 0)
        x = x + w + TAB_GAP
    end
end

function Layout()
    local f = frame
    -- main tabs, right-aligned in the header: Raidek first
    local x = 0
    for i = #tabs.main, 1, -1 do
        local spec = tabs.main[i]
        local b = f.mainTabButtons[spec.id]
        if not b then
            b = TabButton(f.mainTabBar, spec, "KodoTimesRaidMainTab_" .. spec.id, 94, 56, { iconTop = true })
            if not spec.soon then b:SetScript("OnClick", function() view.mainTab = spec.id; Refresh() end) end
            f.mainTabButtons[spec.id] = b
        end
        b:ClearAllPoints()
        b:SetPoint("TOPRIGHT", f.mainTabBar, "TOPRIGHT", -x, 0)
        x = x + 100
    end
    -- event tabs (placed by PlaceEventTabs)
    for _, spec in ipairs(tabs.event) do
        local b = f.eventTabButtons[spec.id]
        if not b then
            b = TabButton(f.eventTabBar, spec, "KodoTimesRaidEventTab_" .. spec.id, spec.width or 116, 30,
                { activeTint = C.gold })
            if not spec.soon then b:SetScript("OnClick", function() view.eventTab = spec.id; Refresh() end) end
            f.eventTabButtons[spec.id] = b
        end
    end
    PlaceEventTabs()
    -- header actions, right-aligned
    for _, spec in ipairs(actions) do
        if not f.actionButtons[spec.id] then
            local b = Button(f.header.actionBar, spec.label, spec.width or 120, 30, "KodoTimesRaidAction_" .. spec.id, spec.tint,
                spec.icon)
            b.spec, b.tip = spec, spec.tip
            b:SetScript("OnClick", function(self) if self.rec then spec.onClick(self.rec) end end)
            f.actionButtons[spec.id] = b
        end
    end
end

local function ShowEventTab(rec)
    local f = frame
    local active = view.eventTab
    local spec
    -- 0.15.0: a tab hidden on this event (Buffok on a battleground event) shows Áttekintés instead
    for _, s in ipairs(tabs.event) do if s.id == active and not s.soon and TabVisible(s, rec) then spec = s end end
    if not spec then active, spec = "overview", nil
        for _, s in ipairs(tabs.event) do if s.id == "overview" then spec = s end end
    end
    for id, b in pairs(f.eventTabButtons) do
        if b.spec.title then b:SetLabel(b.spec.title(rec)) end
        b:SetActive(id == active and not b.soon)
    end
    PlaceEventTabs()   -- the titles may have changed their widths
    for id, panel in pairs(f.eventPanels) do panel:SetShown(id == active) end
    if not spec then return end
    local panel = f.eventPanels[spec.id]
    if not panel then
        panel = CreateFrame("Frame", nil, f.eventBody)
        panel:SetAllPoints(f.eventBody)
        if spec.build then spec.build(panel) end
        f.eventPanels[spec.id] = panel
    end
    panel:Show()
    if spec.show then spec.show(panel, rec) end
end

---------------------------------------------------------------------------
-- Views
---------------------------------------------------------------------------
local function ShowView(which)
    frame.emptyView:SetShown(which == "empty")
    frame.detail:SetShown(which == "detail")
    frame.form:SetShown(which == "form")
end

function ShowEmpty(text)
    ShowView("empty")
    frame.emptyView.text:SetText(text)
end

function ShowForm(rec)
    if not IsOfficer() then return end
    view.form = { rec = rec }
    ShowView("form")
    frame.form:Open(rec)
end

local STATUS_COLOR = { Draft = C.muted, SignupsOpen = C.green }
UI.STATUS_COLOR = STATUS_COLOR   -- later slices colour their statuses here

function ShowDetail(rec)
    local f = frame
    ShowView("detail")
    local d, hd = rec.data, f.header
    local r = ns.RaidCatalog.Get(d.raid) or {}
    hd.icon:SetTexture(r.icon)
    hd.name:SetText(Plain(d.name))
    hd.when:SetText(UI.FormatWhen(d.start))
    hd.size:SetText(UI.SizeText(d))
    local sc = STATUS_COLOR[d.status] or C.sub
    hd.status:Set(ns.Raid.STATUS[d.status] or tostring(d.status), sc, sc, 0.18, sc, 0.6)
    hd.status.statusKey = d.status
    hd.deadline:SetText(format(L.deadline, UI.FormatWhen(d.deadline)))
    if rec.conflict then
        local lost = rec.conflict
        local lostWhat = lost.deleted and L.conflictDeleted or Plain(lost.data and lost.data.name or "?")
        hd.conflict:Set(L.conflict, C.kill, C.kill, 0.2, C.kill, 0.7)
        hd.conflict.tip = { L.conflict, L.conflictTip,
            format(L.conflictKept, Plain(rec.author), UI.FormatWhen(rec.ts)),
            format(L.conflictLost, Plain(lost.author), UI.FormatWhen(lost.ts)) .. ": " .. lostWhat, L.conflictHint }
        hd.conflict:Show()
    else
        hd.conflict.tip = nil
        hd.conflict:Hide()
    end
    hd.rec = rec
    PlaceHeader(rec)
    ShowEventTab(rec)
end

-- the header's actions (officer ones only for officers), right-aligned in two lines: the first next to the title, the
-- second next to the date and size. 0.12.8: an action registered with fit = true is as wide as its label; the
-- second line never covers the date and size: when it would, it wraps under them and the header grows (a narrow
-- window, a long date). The title ends left of the first line's pill and buttons (cut short with "...").
local ACTION_GAP, META_GAP = 8, 14
function PlaceHeader(rec)
    local f = frame
    local hd = f.header
    local officer, x, shownRow = IsOfficer(), { 0, 0 }, { {}, {} }
    for i = #actions, 1, -1 do
        local spec = actions[i]
        local b = f.actionButtons[spec.id]
        local shown = (not spec.officer or officer) and (not spec.shown or spec.shown(rec))
        local row = spec.row == 2 and 2 or 1
        b.rec = rec
        b:SetShown(shown and true or false)
        if shown then
            local w = spec.fit and b:FitWidth(spec.pad) or (spec.width or 120)
            b.row, b.x = row, x[row]
            x[row] = x[row] + w + ACTION_GAP
            table.insert(shownRow[row], b)
        end
    end
    -- the header's inner width; unknown (0) before the window is laid out: then nothing wraps or is cut
    local width = tonumber(hd:GetWidth()) or 0
    local metaRight = 12 + 72 + 14 + 18 + 6 + (tonumber(hd.when:GetStringWidth()) or 0) + 22 + 18 + 6
        + (tonumber(hd.size:GetStringWidth()) or 0)
    local wrap = width > 0 and #shownRow[2] > 0 and metaRight + META_GAP > width - 12 - (x[2] - ACTION_GAP)
    for row = 1, 2 do
        for _, b in ipairs(shownRow[row]) do
            b:ClearAllPoints()
            local y = row == 1 and 0 or wrap and -(HEADER_H - 14) or -44
            b:SetPoint("TOPRIGHT", hd.actionBar, "TOPRIGHT", -b.x, y)
        end
    end
    local h = wrap and HEADER_WRAP_H or HEADER_H
    if hd:GetHeight() ~= h then hd:SetHeight(h) end
    hd.wrapped = wrap and true or false
    -- the title: up to the pill (and the conflict pill), which end left of the first line of actions
    hd.name:SetWidth(0)
    if width > 0 then
        local room = width - 12 - (x[1] > 0 and x[1] - ACTION_GAP + 14 or 0) - (12 + 72 + 14)
            - 14 - (tonumber(hd.status:GetWidth()) or 0) - (hd.conflict:IsShown() and 8 + (tonumber(hd.conflict:GetWidth()) or 0) or 0)
        local nameW = tonumber(hd.name:GetStringWidth()) or 0
        if nameW > room then hd.name:SetWidth(math.max(40, room)) end
    end
end

local function SyncLine()
    local st = ns.RaidSync.Status()
    frame.syncText:SetText(L.state[st.state] or L.state.idle)
    frame.syncText:SetTextColor(unpack(st.state == "noSource" and C.loot or st.state == "synced" and C.green or C.sub))
    -- 0.12.8: a check mark once synced, a cross without a source or a guild, the refresh arrows otherwise
    local icon = st.state == "synced" and ICONS.check or (st.state == "noSource" or st.state == "noGuild") and ICONS.cross
        or ICONS.refresh
    SetIcon(frame.syncIcon, icon)
    local ic = st.state == "synced" and C.green or { 1, 1, 1 }
    frame.syncIcon:SetVertexColor(ic[1], ic[2], ic[3], 1)
    frame.lastSyncText:SetText(st.lastSync and format(L.lastSync, UI.FormatWhen(st.lastSync)) or L.never)
    frame.syncState = st.state
end

-- a cancelled or completed event: not upcoming but listed under Korábbi raidek. The raid-admin slice (RaidAdmin.lua)
-- fills these in; until then nothing is past
function UI.IsPast(rec) return false end
function UI.PastEvents() return {} end

-- the raids still to come (and those started in the last UPCOMING_GRACE seconds: 6 hours), the past ones left out
UI.UPCOMING_GRACE = 6 * 3600
local function Upcoming()
    local now, list = ns.Raid.Now(), {}
    for _, rec in ipairs(ns.Raid.List("event")) do
        if (tonumber(rec.data.start) or 0) >= now - UI.UPCOMING_GRACE and not UI.IsPast(rec) then
            list[#list + 1] = rec
        end
    end
    return list
end
UI.Upcoming = Upcoming

-- the room for the open list's rows and day headings: from under its header to above the sync line, less the
-- "+ még N esemény" line and (under Közelgő raidek) the folded Korábbi raidek header; nil when the window has no size
local function ListRoom(f, past)
    local h = tonumber(f:GetHeight())
    if not h or h <= 0 then return nil end
    local sideH = h - HEAD_H - 8 - 14
    return sideH - (past and 112 or 82) - LIST_BOTTOM - MORE_H - (past and 0 or FOLDED_H)
end

-- 0.14.1: what the open list shows, in order: { kind = "day", ts = start } before each day's first raid under
-- Közelgő raidek, { kind = "event", rec = rec } for each raid; at most ROWS raids and only as many as fit the room.
-- Returns the items and the number of raids among them
local function ListItems(list, past, room)
    local items, shown, used, lastDay = {}, 0, 0, nil
    for _, rec in ipairs(list) do
        if shown >= ROWS then break end
        local start = tonumber(rec.data.start) or 0
        local day = not past and date("%Y%m%d", start) or nil
        local head = day ~= nil and day ~= lastDay
        local need = ROW_STEP + (head and DAY_STEP or 0)
        -- the last step's gap needs no room; the first raid is always shown
        if room and shown > 0 and used + need - 4 > room then break end
        if head then items[#items + 1] = { kind = "day", ts = start } end
        items[#items + 1] = { kind = "event", rec = rec }
        shown, used, lastDay = shown + 1, used + need, day or lastDay
    end
    return items, shown
end

-- the two folding list headers and, under the open one, its rows and day headings (items: ListItems) stacked
local function PlaceList(f, past, items, more)
    local side, top = f.side, -52
    local function At(region, y, h)
        region:ClearAllPoints()
        region:SetPoint("TOPLEFT", side, "TOPLEFT", 10, y)
        region:SetPoint("TOPRIGHT", side, "TOPRIGHT", -10, y)
        if h then region:SetHeight(h) end
    end
    At(f.upcomingHeader, top, 26)
    f.upcomingHeader:SetOpen(not past)
    local y = top - 30
    if past then
        At(f.pastHeader, y, 26)
        y = y - 30
    end
    local used, nRow, nDay = 0, 0, 0
    for _, item in ipairs(items) do
        if item.kind == "day" then
            nDay = nDay + 1
            At(f.dayHeads[nDay], y - used, DAY_H)
            used = used + DAY_STEP
        else
            nRow = nRow + 1
            At(f.rows[nRow], y - used)
            used = used + ROW_STEP
        end
    end
    -- the rows not used keep their old step under the last one (hidden)
    for i = nRow + 1, #f.rows do At(f.rows[i], y - used - (i - nRow - 1) * ROW_STEP) end
    At(f.emptyText, y - 6)
    At(f.moreText, y - used - 2)
    if not past then
        At(f.pastHeader, y - math.max(used, ROW_STEP) - (more and MORE_H or 0))
    end
    f.pastHeader:SetOpen(past)
end

function Refresh()
    local f = frame
    if not f or not f:IsShown() then return end
    local officer, inGuild = IsOfficer(), ns.Raid.Bucket() ~= nil
    f.newButton:SetShown(officer and inGuild)
    for id, b in pairs(f.mainTabButtons) do b:SetActive(id == view.mainTab and not b.soon) end
    SyncLine()
    -- another main tab (a later slice's): its own panel instead of the raid list and page
    local mainSpec
    for _, s in ipairs(tabs.main) do if s.id == view.mainTab and s.id ~= "raids" and not s.soon then mainSpec = s end end
    f.side:SetShown(not mainSpec)
    f.content:SetShown(not mainSpec)
    for id, panel in pairs(f.mainPanels) do panel:SetShown(mainSpec and id == mainSpec.id or false) end
    if mainSpec then
        local panel = f.mainPanels[mainSpec.id]
        if not panel then
            panel = CreateFrame("Frame", nil, f)
            panel:SetPoint("TOPLEFT", 14, -HEAD_H - 8)
            panel:SetPoint("BOTTOMRIGHT", -14, 14)
            if mainSpec.build then mainSpec.build(panel) end
            f.mainPanels[mainSpec.id] = panel
        end
        panel:Show()
        if mainSpec.show then mainSpec.show(panel) end
        return
    end

    local past = view.sideList == "past"
    local list = not inGuild and {} or past and UI.PastEvents() or Upcoming()
    local selectedRec
    local items, shown = ListItems(list, past, ListRoom(f, past))
    local recs, days = {}, {}
    for _, item in ipairs(items) do
        if item.kind == "day" then days[#days + 1] = item.ts else recs[#recs + 1] = item.rec end
    end
    for i, h in ipairs(f.dayHeads) do
        if days[i] then
            h.text:SetText(UI.FormatDay(days[i]))
            h:Show()
        else
            h:Hide()
        end
    end
    for i, row in ipairs(f.rows) do
        local rec = recs[i]
        if rec then
            local d = rec.data
            local r = ns.RaidCatalog.Get(d.raid) or {}
            row.key = ns.Raid.Key("event", rec.id)
            row.icon:SetTexture(r.icon)
            row.name:SetText(Plain(d.name))
            row.when:SetText(UI.FormatWhen(d.start))
            row.size:SetText(UI.SizeText(d))
            row.flag:SetText(rec.conflict and "!" or (d.status == "Draft" and "•" or ""))
            local badge, badgeColor = UI.RowBadge(rec)
            local count, countColor = UI.RowCount(rec)
            row.name:ClearAllPoints()
            row.name:SetPoint("TOPLEFT", row.icon, "TOPRIGHT", 8, -1)
            if badge then
                badgeColor = badgeColor or C.gold
                row.badge:Set(badge, badgeColor, badgeColor, 0.16, badgeColor, 0.6)
                row.badge:Show()
            else
                row.badge:Hide()
            end
            -- both may show: the count left of the badge; the name ends left of the leftmost
            row.count:ClearAllPoints()
            if count then
                countColor = countColor or C.kill
                row.count:Set(count, countColor, countColor, 0.16, countColor, 0.6)
                if badge then row.count:SetPoint("TOPRIGHT", row.badge, "TOPLEFT", -4, 0)
                else row.count:SetPoint("TOPRIGHT", row.flag, "TOPLEFT", -4, 1) end
                row.count:Show()
            else
                row.count:Hide()
            end
            local left = count and row.count or badge and row.badge
            if left then row.name:SetPoint("RIGHT", left, "LEFT", -4, 0) else row.name:SetPoint("RIGHT", -8, 0) end
            row.badgeText, row.countText = badge, count
            local sel = row.key == view.selected
            row.glass.line:SetColor(sel and C.gold or C.bronze, sel and 0.9 or 0.28)
            row.glass.light:SetColor(sel and C.gold or C.bronze, sel and 0.5 or 0.3)
            row.glow:SetShown(sel)
            row.selected = sel
            row:Show()
        else
            row.key, row.badgeText, row.countText = nil, nil, nil
            row:Hide()
        end
    end
    -- the selected event stays on its page when it leaves the open list (marked completed, say)
    for _, rec in ipairs(inGuild and ns.Raid.List("event") or {}) do
        if ns.Raid.Key("event", rec.id) == view.selected then selectedRec = rec end
    end
    f.moreText:SetText(#list > shown and format(L.more, #list - shown) or "")
    f.emptyText:SetText(#list == 0 and (not inGuild and L.noGuild or past and L.emptyPast
        or (L.empty .. "\n" .. (officer and L.emptyOfficer or L.emptyMember))) or "")
    PlaceList(f, past, items, #list > shown)
    f.listed = list

    if view.form and officer and inGuild then
        ShowView("form")
    elseif selectedRec then
        view.form = nil
        ShowDetail(selectedRec)
    else
        view.form = nil
        ShowEmpty(not inGuild and L.noGuild or #list > 0 and L.pick or past and L.emptyPast or L.empty)
    end
    if f.confirm:IsShown() and not selectedRec then f.confirm:Hide() end
end
UI.Refresh = function() if frame then Refresh() end end

local function Build()
    local f = CreateFrame("Frame", "KodoTimesRaidFrame", UIParent)
    frame = f
    f:SetFrameStrata("HIGH")
    f:SetToplevel(true)
    f:SetClampedToScreen(true)
    f:SetMovable(true)
    f:SetResizable(true)
    if f.SetResizeBounds then f:SetResizeBounds(MIN_W, MIN_H, MAX_W, MAX_H)
    elseif f.SetMinResize then f:SetMinResize(MIN_W, MIN_H); f:SetMaxResize(MAX_W, MAX_H) end
    f:EnableMouse(true)
    f.glass = Glass(f, { radius = 16, alpha = 0.94, edge = 0.4 })
    -- the red glow inside the edge (0.13.0: stronger, 0.08 before)
    f.slice = ns.Slice(f, "glow", 0.5, "BACKGROUND", -5):Fit(f, 40, 0)
    f.slice:SetColor(C.horde, 0.14)
    -- 0.13.0: the ornate frame (raid_frame, bronze in its own colours), over the header and the panels' edges: all
    -- of it within 14 px of the window's edge, where no control is
    f.ornament = CreateFrame("Frame", nil, f)
    f.ornament:SetPoint("TOPLEFT", 0, 0); f.ornament:SetPoint("BOTTOMRIGHT", 0, 0)
    f.ornament:SetFrameLevel((f:GetFrameLevel() or 1) + 20)
    f.frame = ns.RaidSlice(f.ornament, "frame", nil, "ARTWORK"):Fit(f, 32)
    f.frame:SetColor({ 1, 1, 1 }, 1)
    RestorePos()

    BuildHeader(f)
    BuildSidebar(f)
    BuildContent(f)
    BuildForm(f)

    -- resize from the bottom-right corner; size and place are saved when let go
    -- (0.13.1: a bronze arrow pointing ↘ as the list headers' arrows, gold while the mouse is on it)
    local grip = CreateFrame("Button", "KodoTimesRaidResize", f)
    grip:SetSize(18, 18)
    grip:SetPoint("BOTTOMRIGHT", -4, 4)
    grip.tex = Icon(grip, 14, ICONS.resize, "OVERLAY")
    grip.tex:SetPoint("CENTER", 0, 0)
    -- the down arrow turned 45 degrees counter-clockwise; a client without SetRotation shows it pointing down
    if grip.tex.SetRotation then grip.tex:SetRotation(math.pi / 4) end
    function grip:SetHover(on)
        local c = on and C.gold or C.bronze
        self.tex:SetVertexColor(c[1], c[2], c[3], on and 1 or 0.7)
    end
    grip:SetHover(false)
    grip:SetScript("OnEnter", function(self) self:SetHover(true) end)
    grip:SetScript("OnLeave", function(self) self:SetHover(false) end)
    grip:SetScript("OnMouseDown", function() f:StartSizing("BOTTOMRIGHT") end)
    -- let go away from the grip (the window followed the mouse), it goes back to bronze; the sidebar list then fits
    -- as many raids as the new height has room for (0.14.1)
    grip:SetScript("OnMouseUp", function(self)
        f:StopMovingOrSizing(); SavePos(); Refresh()
        self:SetHover(self:IsMouseOver() and true or false)
    end)
    f.grip = grip

    f:SetScript("OnShow", function() Refresh() end)
    f:SetScript("OnHide", function() f:StopMovingOrSizing(); f.confirm:Hide() end)
    if UISpecialFrames then table.insert(UISpecialFrames, "KodoTimesRaidFrame") end   -- Esc closes it
    f:Hide()
    Layout()
end

-- ask before doing it: text, the label of the yes button, what it does (the window refreshes after)
function UI.Confirm(text, yesLabel, onYes)
    if not frame then return end
    local cf = frame.confirm
    cf.text:SetText(text)
    cf.yes:SetLabel(yesLabel or L.yes)
    cf.yes:SetScript("OnClick", function()
        cf:Hide()
        onYes()
        Refresh()
    end)
    cf:Show()
end

-- /kodo raid and the minimap button. 0.12.2: guild members only; without a guild it says so and opens nothing
function UI.Toggle()
    if not ns.Raid.Ready() then return end
    if not IsInGuild() then
        if frame and frame:IsShown() then frame:Hide() end
        ns.Print(L.guildOnly)
        return
    end
    if not frame then Build() end
    if frame:IsShown() then frame:Hide() else frame:Show() end
end
function UI.Frame() return frame end

-- the event whose page is open (or was, under another main tab), when this player may still see it
function UI.SelectedEvent()
    if not view.selected or not ns.Raid.Bucket() then return nil end
    for _, rec in ipairs(ns.Raid.List("event")) do
        if ns.Raid.Key("event", rec.id) == view.selected then return rec end
    end
    return nil
end

-- open a tab of the selected event's page (Raidek main tab): "Taktika megnyitása", "Bossok (N)"
function UI.ShowEventTab(id)
    view.eventTab, view.mainTab, view.form = id, "raids", nil
    if frame then Refresh() end
end

---------------------------------------------------------------------------
-- Built-in tabs and actions
---------------------------------------------------------------------------
UI.RegisterTab("main", { id = "raids", label = "Raidek", order = 10, icon = ICONS.raids })
UI.RegisterTab("main", { id = "roster", label = "Roster", order = 20, soon = true, icon = ICONS.roster })
UI.RegisterTab("main", { id = "tactics", label = "Taktikák", order = 30, soon = true, icon = ICONS.tactics })
UI.RegisterTab("event", { id = "overview", label = "Áttekintés", order = 10, icon = ICONS.overview, build = BuildOverview,
    show = ShowOverview })
UI.RegisterTab("event", { id = "roster", label = "Roster", order = 30, soon = true, icon = ICONS.rosterTab })
UI.RegisterTab("event", { id = "buffs", label = "Buffok", order = 40, soon = true, icon = ICONS.buffs })
UI.RegisterTab("event", { id = "info", label = "Infó / Taktika", order = 50, soon = true, icon = ICONS.tactics })

UI.RegisterAction({ id = "edit", label = "Szerkesztés", order = 10, officer = true, icon = ICONS.edit,
    onClick = function(rec) ShowForm(rec) end })
UI.RegisterAction({ id = "delete", label = "Törlés", order = 20, officer = true, tint = C.hordeDeep, icon = ICONS.delete,
    onClick = function(rec)
        UI.Confirm(format(L.confirmDelete, Plain(rec.data.name)), L.yes, function()
            ns.Raid.Delete("event", rec.id, rec.v)
            view.selected = nil
        end)
    end })

ns.Raid.OnChange(function() UI.Refresh() end)

---------------------------------------------------------------------------
-- Minimap button
---------------------------------------------------------------------------
local mini
local function PlaceMini()
    local ui = Saved()
    local a = math.rad(tonumber(ui.minimapAngle) or 200)
    local parent = mini:GetParent()
    local r = ((parent and parent.GetWidth and tonumber(parent:GetWidth()) or 140) / 2) + 10
    mini:ClearAllPoints()
    mini:SetPoint("CENTER", parent, "CENTER", math.cos(a) * r, math.sin(a) * r)
end

local function DragMini()
    local parent = mini:GetParent()
    local mx, my = parent:GetCenter()
    local scale = parent:GetEffectiveScale() or 1
    local cx, cy = GetCursorPosition()
    cx, cy = cx / scale, cy / scale
    local ui = ns.Raid.UI()
    if ui and mx and my then
        ui.minimapAngle = floor(math.deg(math.atan2(cy - my, cx - mx)) % 360 + 0.5)
        PlaceMini()
    end
end

-- after ADDON_LOADED (Pals.lua): the minimap button at its saved angle
function UI.Init()
    if mini or not ns.Raid.Ready() then return end
    mini = CreateFrame("Button", "KodoTimesRaidMinimapButton", Minimap or UIParent)
    mini:SetSize(32, 32)
    mini:SetFrameStrata("MEDIUM")
    mini:SetFrameLevel(8)
    mini.bg = ns.Circle(mini, "BACKGROUND")
    mini.bg:SetAllPoints()
    mini.bg:SetVertexColor(C.hordeGlass[1], C.hordeGlass[2], C.hordeGlass[3], 0.9)
    mini.icon = Icon(mini, 20, "Interface\\Icons\\Ability_Mount_Kodo_01")
    mini.icon:SetPoint("CENTER")
    mini.ring = ns.Img(mini, "circlering", "OVERLAY", nil, C.bronze, 0.9)
    mini.ring:SetAllPoints()
    mini:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    mini:RegisterForDrag("LeftButton")
    mini:SetScript("OnClick", function() UI.Toggle() end)
    mini:SetScript("OnDragStart", function(self) self:SetScript("OnUpdate", DragMini) end)
    mini:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil); DragMini() end)
    mini:SetScript("OnEnter", function(self) Tip(self, { L.minimapTip, L.minimapHint }) end)
    mini:SetScript("OnLeave", HideTip)
    PlaceMini()
    UI.minimap = mini
    -- 0.12.2: shown in a guild only. Created hidden without one; the guild events below show it once there is one
    mini:SetShown(IsInGuild() and true or false)
end

-- 0.12.2: the minimap button follows the guild, without a reload. In a guild: shown at once. Out of one: IsInGuild()
-- can be false for a moment while logging in, so a shown button (and the open window) goes only when a look 2 s
-- later still finds no guild, and that look also shows a hidden one whose guild loaded without an event. One re-check
-- at a time (as Map.lua's guild join).
local guildCheck = { pending = false }
local function SyncGuild(confirmed)
    if not mini then return end
    if IsInGuild() then
        mini:Show()
    elseif confirmed then
        mini:Hide()
        if frame and frame:IsShown() then frame:Hide() end   -- here, never in Refresh(): it keeps "Nem vagy guildben"
    elseif not guildCheck.pending then
        guildCheck.pending = true
        C_Timer.After(2, function()
            guildCheck.pending = false
            SyncGuild(true)
        end)
    end
end

do
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_LOGIN", "PLAYER_GUILD_UPDATE", "GUILD_ROSTER_UPDATE" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function() SyncGuild(false) end)
end
