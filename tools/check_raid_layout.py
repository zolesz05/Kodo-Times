"""Check the Raid Management window's layout (0.12.8): nothing overlaps or sticks out at 920 x 740 (0.13.0: and 880 x 680).

The addon runs in Lua 5.1 with the stub WoW API of tools/check_raid_data.py; the stub frames remember their points
and sizes, and this check adds what a layout needs: SetAllPoints, the font and size of a font string (its width is
measured with the advance widths of the bundled TTF fonts, read here with the standard library), its justification
and word wrap, and a texture's draw layer. From these it places every region on the screen as WoW does (two points
on an axis stretch it, one point and a size place it) and sweeps the window: no two visible controls (buttons, edit
boxes, pills, texts, icons) overlap unless one holds the other, and every one of them stays inside the button, edit
box, pill or panel that holds it (a button's label in the button, a list row in its panel ...).
Swept as an officer (the Guild Master) and as a member, on an event taking signups with 8 signups (Lezárás, Lemondás
and Befejezés in the header's second line): every event tab (Áttekintés, Jelentkezők, Roster, Buffok, Infó /
Taktika), the main tabs (Roster, Taktikák, Beállítások), the event form, and the header of a closed event
(Újranyitás). The header's second line of actions starts right of "10 fő".
0.12.8, the look of the design: icons on the event tabs and the life actions (Lezárás with a lock), the Jelentkezők
tab's role summary with an icon per role and Összesen and separators between them, evenly spread; its add panel
titled "Jelentkezés" with wider role and status buttons, evenly spaced; the list's header with an icon per column,
a class icon before each name, the role's icon, a check mark before "Jön", striped rows; the sidebar's sync line with
a check mark when synced, Újraszinkronizálás with a refresh icon.
0.12.11: the form with Raidek száma shown (right of the size buttons), and events of 2 raids with a roster swept as
officer and member: 10 x 2 (Áttekintés with the A and B raid's buffs, Roster with the A raid and B raid headings,
Buffok, the Roster main tab) and 20 x 2's Roster tab with A1-B4, Tartalék, Eltávolítás and Mentés in its rows.
0.13.0, the material: the stub textures remember their texture coordinates and blend mode. UI.Widgets.Button's fill is
raid_button (Panel raid_panel, Edit raid_inset, Glass raid_panel: the body cell, the light cell added over it), the
window's frame raid_frame (and the confirmation's), the header's background raid_header behind its gradient, every
raid_* texture on a background layer; ns.Glass without a material is round / roundline / shadow. A button lights up
gold on hover, goes darker with its label (and icon) 1 px lower while pressed and back when let go, a Hamarosan one
does neither; the active main tab stays Horde red, the active event tab gold. Everything is swept again at the
smallest window, 880 x 680 (every OnSizeChanged run, as WoW does): officer and member, every event tab, the main
tabs, a closed event, a long name, the form (with Raidek száma), 10 x 2 and 20 x 2. There the form is narrower (the
description, 160 / 140 / 100 px buttons, the date hint under Kezdés) and the Buffok list shows 12 rows, at 920 x 740
as before (13). A frame that clips its children (SetClipsChildren: the Áttekintés blocks) cuts what is seen of them.
0.13.1: the resize grip (KodoTimesRaidResize, 18 x 18 at the bottom right) shows ICONS.resize, the list headers' down
arrow turned 45 degrees to point down-right, bronze at 0.7, gold at 1 on hover; pressed it sizes the window from the
corner, let go it saves the size and turns bronze again. The stub textures remember their alpha and rotation.
0.14.1 (#60): Közelgő raidek grouped by day: a heading (UI.FormatDay, "Szerda, dec. 16.") before each day's first
raid, the day's raids under it by start, keeping their date, selection, Beosztva / Tartalék and "+1"; headings and rows
stacked without overlap, as many raids as fit above the sync line (at most 9) at 920 x 740, 880 x 680 and 1600 x 1100
(letting go of the resize grip fills the list again), "+ még N esemény" counting the rest; none under Korábbi raidek.
0.15.1 (#61): the 10 x 2 and 20 x 2 rosters have players who left after the save (2 and 4): the Lejelentkezett block
over the teams on the Roster tab and the Roster main tab, swept with the rest at 920 x 740 and 880 x 680 (officer and
member), inside its grid and above the A raid's heading.
0.16.0 (#66): the invite buttons in their row over the Roster tab's tools (Invite and Mass invite; A raid invite and
B raid invite on an event of 2 raids) and the team slots' invite states (Bent, Invite elküldve, Offline, a refusal;
short in a narrow box), with and without Elvetés, swept at 880 x 680 and 920 x 740 on 10 x 1, 20 x 1, 10 x 2 and
20 x 2 events: none of them overlaps the team buttons, Tartalék, Eltávolítás, Elvetés, Mentés or the resize grip.
0.16.3 (#71): the Jelentkezők list's header, left to right, is #, Név, Szint, Szerep, Státusz, Megjegyzés, none
running into the next column, the "#" header inside its sort button and each row's number (and its hover frame) left of
its class icon, at 920 x 740 and 880 x 680 (officer and member); the list swept in signup order at both sizes too.
0.17.0 (#78): the Szavazások main tab is the fifth, right of Beállítások (its icon UI.ICONS.polls), the five in one row
right of the title; swept at 920 x 740 and 880 x 680 as an officer and as a member: the list (folded and open), a poll
with 10 answers (6 rows at 920 x 740, 5 at 880 x 680, the rest scrolled), a multi-answer, a closed and the longest poll,
the vote bar while picking, voted and changing, Részletek and Szavazatok (N); the officer's form (10 answers and their
errors, an edit with the answers locked). Új szavazás, Szerkesztés, Lezárás and Törlés show for the officer only.
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_raid_layout.py
"""
from pathlib import Path
import ast
import math
import struct
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_raid_layout.py')

root = Path(__file__).resolve().parents[1]
ADDON = root / 'KodoTimes'


def assigned(script, name):
    return next(node.value for node in ast.parse((root / 'tools' / script).read_text(encoding='utf-8')).body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == name)


STUBS = assigned('check_volume.py', 'STUBS').value
RAID_STUBS = assigned('check_raid_data.py', 'RAID_STUBS').value
FILES = [line.strip() for line in (ADDON / 'KodoTimes.toc').read_text(encoding='utf-8').splitlines()
         if line.strip() and not line.startswith('#')]
FONTS = ['Marcellus-Regular.ttf', 'Barlow-Regular.ttf', 'Barlow-SemiBold.ttf']


def advance_widths(data):
    """{code point: advance width in em} of a TrueType font: its cmap (formats 4 and 12), hmtx, hhea and head."""
    tables = {}
    for i in range(struct.unpack_from('>H', data, 4)[0]):
        tag, _, offset, length = struct.unpack_from('>4sIII', data, 12 + 16 * i)
        tables[tag] = offset
    units = struct.unpack_from('>H', data, tables[b'head'] + 18)[0]
    metrics = struct.unpack_from('>H', data, tables[b'hhea'] + 34)[0]
    advances = [struct.unpack_from('>H', data, tables[b'hmtx'] + 4 * i)[0] for i in range(metrics)]
    base = tables[b'cmap']
    glyphs = {}
    for i in range(struct.unpack_from('>H', data, base + 2)[0]):
        platform, encoding, offset = struct.unpack_from('>HHI', data, base + 4 + 8 * i)
        if platform not in (0, 3):
            continue
        sub = base + offset
        fmt = struct.unpack_from('>H', data, sub)[0]
        if fmt == 4:
            segs = struct.unpack_from('>H', data, sub + 6)[0] // 2
            ends = struct.unpack_from(f'>{segs}H', data, sub + 14)
            starts = struct.unpack_from(f'>{segs}H', data, sub + 16 + 2 * segs)
            deltas = struct.unpack_from(f'>{segs}h', data, sub + 16 + 4 * segs)
            ro_at = sub + 16 + 6 * segs
            ranges = struct.unpack_from(f'>{segs}H', data, ro_at)
            for s in range(segs):
                for cp in range(starts[s], ends[s] + 1):
                    if cp == 0xFFFF:
                        continue
                    if ranges[s] == 0:
                        gid = (cp + deltas[s]) & 0xFFFF
                    else:
                        at = ro_at + 2 * s + ranges[s] + 2 * (cp - starts[s])
                        gid = struct.unpack_from('>H', data, at)[0]
                        gid = (gid + deltas[s]) & 0xFFFF if gid else 0
                    if gid:
                        glyphs.setdefault(cp, gid)
        elif fmt == 12:
            for g in range(struct.unpack_from('>I', data, sub + 12)[0]):
                start, end, gid = struct.unpack_from('>III', data, sub + 16 + 12 * g)
                for cp in range(start, end + 1):
                    glyphs.setdefault(cp, gid + cp - start)
    return {cp: advances[min(gid, metrics - 1)] / units for cp, gid in glyphs.items()}


# The layout: fonts, justification, wrap, all points and layers remembered; regions placed on a 1920 x 1080 screen
LAYOUT = r'''
FONT_W = FONT_W or {}
RAID_CLASS_COLORS = {
    WARRIOR = { r = 0.78, g = 0.61, b = 0.43 }, PALADIN = { r = 0.96, g = 0.55, b = 0.73 },
    HUNTER = { r = 0.67, g = 0.83, b = 0.45 }, ROGUE = { r = 1, g = 0.96, b = 0.41 },
    PRIEST = { r = 1, g = 1, b = 1 }, SHAMAN = { r = 0, g = 0.44, b = 0.87 }, MAGE = { r = 0.25, g = 0.78, b = 0.92 },
    WARLOCK = { r = 0.53, g = 0.53, b = 0.93 }, DRUID = { r = 1, g = 0.49, b = 0.04 },
}
function GetGuildRosterInfo(i)
    local m = roster[i]
    if m then return m[1], "Rang", m[2], m[4] or 60, "Class", "Zone", "", "", true, 0, m[3] or "WARRIOR" end
end

-- the width of a text in a font (a path ending in one of the bundled TTF files) at a size; WoW's escapes left out
function Measure(path, size, text)
    local file = tostring(path or ""):match("([^\\/]+)$") or ""
    local w = FONT_W[file] or FONT_W["Barlow-Regular.ttf"] or {}
    text = tostring(text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("||", "|")
    local sum = 0
    for ch in text:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
        local cp, n = ch:byte(1), #ch
        if n == 2 then cp = (cp % 32) * 64 + ch:byte(2) % 64
        elseif n == 3 then cp = (cp % 16) * 4096 + (ch:byte(2) % 64) * 64 + ch:byte(3) % 64
        elseif n == 4 then cp = (cp % 8) * 262144 + (ch:byte(2) % 64) * 4096 + (ch:byte(3) % 64) * 64 + ch:byte(4) % 64 end
        sum = sum + (w[cp] or 0.55)
    end
    return sum * (size or 12) * (FONT_SCALE or 1)
end

local function Patch(r, layer)
    r.__layer = layer
    r.SetAllPoints = function(self, rel)
        rel = rel or self.__parent
        self.__points = { { "TOPLEFT", rel, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel, "BOTTOMRIGHT", 0, 0 } }
    end
    r.SetFont = function(self, path, size) self.__font, self.__size = path, size; return true end
    r.GetFont = function(self) return self.__font, self.__size end
    r.SetJustifyH = function(self, j) self.__justifyH = j end
    r.SetJustifyV = function(self, j) self.__justifyV = j end
    r.SetWordWrap = function(self, on) self.__wrap = on and true or false end
    r.SetClipsChildren = function(self, on) self.__clips = on and true or false end
    r.GetStringWidth = function(self) return Measure(self.__font, self.__size, self.__text) end
    -- 0.14.0: as WoW, the height of the text wrapped into its width (the tactic text stacks its lines by it)
    r.GetStringHeight = function(self)
        local tw, w, lines = self:GetStringWidth(), self:GetWidth(), 1
        if self.__wrap and w and w > 0 and tw > w then lines = math.ceil(tw / w) end
        return (self.__size or 12) * lines
    end
    r.GetObjectType = function(self) return self.__kind end
    -- as WoW: an anchored region's size is where its points put it
    r.GetWidth = function(self)
        cache = {}
        local l, _, rt = Rect(self)
        return l and rt - l or self.__w
    end
    r.GetHeight = function(self)
        cache = {}
        local l, b, _, t = Rect(self)
        return l and t - b or self.__h
    end
    -- a scroll child hangs from its scroll frame's top left (scrolled up by the vertical scroll)
    r.SetScrollChild = function(self, child)
        self.__child = child
        child.__points = { { "TOPLEFT", self, "TOPLEFT", 0, 0 } }
    end
    r.SetVerticalScroll = function(self, v)
        self.__scroll = v
        if self.__child then self.__child.__points = { { "TOPLEFT", self, "TOPLEFT", 0, v } } end
    end
    r.GetVerticalScroll = function(self) return self.__scroll or 0 end
    local createFontString, createTexture = r.CreateFontString, r.CreateTexture
    if createFontString then
        r.CreateFontString = function(self, name, fsLayer, ...)
            local fs = createFontString(self, name, fsLayer, ...)
            fs.__kind = "FontString"
            return Patch(fs, fsLayer or "ARTWORK")
        end
    end
    if createTexture then
        r.CreateTexture = function(self, name, texLayer, template, sub)
            local t = createTexture(self, name, texLayer, template, sub)
            t.__kind, t.__sub = "Texture", sub or 0
            local setTexture = t.SetTexture
            t.SetTexture = function(s, path) setTexture(s, path) end
            -- 0.13.0: which part of the texture (a raid_* cell) and how it is blended (the material's light: ADD)
            t.SetTexCoord = function(s, l, r, top, bottom) s.__coords = { l, r, top, bottom } end
            t.SetBlendMode = function(s, mode) s.__blend = mode end
            -- 0.13.1: the alpha of the vertex colour (the resize grip's arrow) and the turn (SetRotation, radians)
            local setVertexColor = t.SetVertexColor
            t.SetVertexColor = function(s, r, g, b, a) setVertexColor(s, r, g, b); s.__vertexA = a or 1 end
            t.SetRotation = function(s, radians) s.__rotation = radians end
            return Patch(t, texLayer or "ARTWORK")
        end
    end
    return r
end
local layoutCreateFrame = CreateFrame
function CreateFrame(kind, ...)
    local f = layoutCreateFrame(kind, ...)
    f.__kind = kind
    return Patch(f)
end

SCREEN_W, SCREEN_H = 1920, 1080
cache = {}
SLOTS = { "TOPLEFT", "TOP", "TOPRIGHT", "LEFT", "CENTER", "RIGHT", "BOTTOMLEFT", "BOTTOM", "BOTTOMRIGHT" }
local function H(point) return point:find("LEFT") and "L" or point:find("RIGHT") and "R" or "C" end
local function V(point) return point:find("TOP") and "T" or point:find("BOTTOM") and "B" or "C" end

-- the text's lines and its width: wrapped into the box's width, or cut at it
local function TextSize(r, boxW)
    local tw, lines = r:GetStringWidth(), 1
    if boxW and boxW > 0 and tw > boxW then
        if r.__wrap then lines = math.ceil(tw / boxW) end
        tw = boxW
    end
    return tw, lines
end

-- left, bottom, right, top of a region on the screen; nil when it is not anchored (up to the screen)
function Rect(r, depth)
    if r == nil then return nil end
    if rawequal(r, UIParent) then return 0, 0, SCREEN_W, SCREEN_H end
    if cache[r] then return unpack(cache[r]) end
    depth = (depth or 0) + 1
    if depth > 60 or type(r) ~= "table" or not rawget(r, "__points") or #r.__points == 0 then return nil end
    -- as WoW: one anchor per point (set again, it replaces the old one); two anchors giving the same edge or centre
    -- (LEFT and RIGHT both give the vertical centre) - the first in SLOTS order counts
    local byPoint = {}
    for _, p in ipairs(r.__points) do byPoint[p[1]] = p end
    local x, y = {}, {}
    for _, slot in ipairs(SLOTS) do
        local p = byPoint[slot]
        if p then
        local point, rel, relPoint, ox, oy = p[1], p[2], p[3], p[4], p[5]
        if type(rel) == "number" then rel, relPoint, ox, oy = nil, nil, rel, relPoint
        elseif type(relPoint) == "number" then relPoint, ox, oy = nil, relPoint, ox end
        if type(rel) == "string" then rel = _G[rel] end
        rel = rel or r.__parent
        relPoint = relPoint or point
        local l, b, rt, t = Rect(rel, depth)
        if not l then return nil end
        local h, v = H(relPoint), V(relPoint)
        local ax = (h == "L" and l) or (h == "R" and rt) or (l + rt) / 2
        local ay = (v == "T" and t) or (v == "B" and b) or (b + t) / 2
        x[H(point)] = x[H(point)] or ax + (ox or 0)
        y[V(point)] = y[V(point)] or ay + (oy or 0)
        end
    end
    local fs = r.__kind == "FontString"
    local w = (x.L and x.R) and (x.R - x.L) or (r.__w or 0)
    local lines = 1
    if fs and not (x.L and x.R) and w == 0 then w = r:GetStringWidth() end
    if fs then local _; _, lines = TextSize(r, w) end
    local h = (y.T and y.B) and (y.T - y.B) or (r.__h or 0)
    if fs and not (y.T and y.B) and h == 0 then h = (r.__size or 12) * lines end
    local L = x.L or (x.R and x.R - w) or (x.C and x.C - w / 2)
    local T = y.T or (y.B and y.B + h) or (y.C and y.C + h / 2)
    if not L or not T then return nil end
    cache[r] = { L, T - h, L + w, T }
    return L, T - h, L + w, T
end

-- what is seen of a region: cut by the scroll frames above it, and (0.13.0) by the frames that clip their children
-- (SetClipsChildren: the Áttekintés blocks of a small window cut off what does not fit); nil when nothing is
local function Clip(r, l, b, rt, t)
    local p = r.__parent
    while l and type(p) == "table" and not rawequal(p, UIParent) do
        if p.__kind == "ScrollFrame" or rawget(p, "__clips") then
            local pl, pb, pr, pt = Rect(p)
            if pl then
                l, b, rt, t = math.max(l, pl), math.max(b, pb), math.min(rt, pr), math.min(t, pt)
                if rt - l < 1 or t - b < 1 then return nil end
            end
        end
        p = rawget(p, "__parent")
    end
    return l, b, rt, t
end

-- where a font string's text is drawn: its box narrowed to the text (justified), its lines from the top or middle
function Ink(r)
    local l, b, rt, t = Rect(r)
    if not l then return nil end
    if r.__kind ~= "FontString" then return Clip(r, l, b, rt, t) end
    local tw, lines = TextSize(r, rt - l)
    local j = r.__justifyH or "CENTER"
    if j == "LEFT" then rt = l + tw elseif j == "RIGHT" then l = rt - tw
    else l = (l + rt - tw) / 2; rt = l + tw end
    local th = math.min(t - b, (r.__size or 12) * lines)
    if r.__justifyV == "TOP" then b = t - th
    elseif r.__justifyV == "BOTTOM" then t = b + th
    else b = (b + t - th) / 2; t = b + th end
    return Clip(r, l, b, rt, t)
end

function Visible(r)
    while type(r) == "table" do
        if not rawget(r, "__shown") then return false end
        if rawequal(r, KodoTimesRaidFrame) then return true end
        r = rawget(r, "__parent")
    end
    return false
end

local function Text(r) return r.__text and tostring(r.__text):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") or "" end
-- a control: a button, an edit box, a pill, a text, an icon (a game client texture above the background)
function IsLeaf(r)
    local k = r.__kind
    if k == "Button" or k == "EditBox" then return true end
    if k == "Frame" then return r.padX ~= nil end   -- ns.Pill
    if k == "FontString" then return Text(r):match("%S") ~= nil end
    if k == "Texture" then
        local tex = r.__texture
        return type(tex) == "string" and tex:find("^Interface\\") and not tex:find("AddOns") and not tex:find("WHITE8X8")
            and r.__layer ~= "BACKGROUND" and r.__layer ~= "BORDER" and (r.__w or 0) > 0 and true or false
    end
    return false
end
-- what holds a control: the nearest button, edit box, pill or glass panel above it
local function Holder(r)
    local p = r.__parent
    while type(p) == "table" and not rawequal(p, UIParent) do
        if p.__kind == "Button" or p.__kind == "EditBox" or p.padX ~= nil or rawget(p, "glass") then return p end
        if rawequal(p, KodoTimesRaidFrame) then return p end
        p = p.__parent
    end
    return nil
end
function Above(a, b)   -- a holds b (is one of its parents)
    local p = b.__parent
    while type(p) == "table" do
        if rawequal(p, a) then return true end
        p = rawget(p, "__parent")
    end
    return false
end

-- a readable name: the global name, else the parent's name and the field holding it
function NameOf(r, depth)
    depth = depth or 0
    if r.__name and type(r.__name) == "string" and r.__name:match("^KodoTimes") then return r.__name end
    local p = r.__parent
    if type(p) ~= "table" or depth > 8 then return "?" end
    local key
    for k, v in pairs(p) do if rawequal(v, r) and type(k) == "string" then key = k break end end
    if not key then
        for k, v in pairs(p) do
            if type(v) == "table" and not rawequal(v, p.__parent) then
                for k2, v2 in pairs(v) do if rawequal(v2, r) then key = tostring(k) .. "." .. tostring(k2) break end end
            end
            if key then break end
        end
    end
    local text = r.__kind == "FontString" and ("'" .. Text(r) .. "'") or ""
    return NameOf(p, depth + 1) .. "." .. (key or r.__kind or "?") .. text
end

-- every overlap and every control out of its holder among the visible controls of the window (or of root, a part
-- of it)
function Sweep(root)
    cache = {}
    local leaves = {}
    for _, r in ipairs(frames) do
        if type(r) == "table" and r.__kind and IsLeaf(r) and Visible(r) and Ink(r) and (not root or Above(root, r)) then
            leaves[#leaves + 1] = r
        end
    end
    local out = {}
    local function Fmt(a, b, c, d) return string.format("(%d,%d %d,%d)", a, b, c, d) end
    for _, r in ipairs(leaves) do
        local h = Holder(r)
        if h then
            local l, b, rt, t = Ink(r)
            local hl, hb, hr, ht = Rect(h)
            if hl and (l < hl - 1 or rt > hr + 1 or b < hb - 1 or t > ht + 1) then
                out[#out + 1] = "out of its holder: " .. NameOf(r) .. " " .. Fmt(l, b, rt, t) .. " in " .. NameOf(h)
                    .. " " .. Fmt(hl, hb, hr, ht)
            end
        end
    end
    for i = 1, #leaves do
        local a = leaves[i]
        local al, ab, ar, at = Ink(a)
        for j = i + 1, #leaves do
            local b = leaves[j]
            if not Above(a, b) and not Above(b, a) then
                local bl, bb, br, bt = Ink(b)
                if math.min(ar, br) - math.max(al, bl) > 1 and math.min(at, bt) - math.max(ab, bb) > 1 then
                    out[#out + 1] = "overlap: " .. NameOf(a) .. " " .. Fmt(al, ab, ar, at) .. " and " .. NameOf(b) .. " "
                        .. Fmt(bl, bb, br, bt)
                end
            end
        end
    end
    return out
end
function Leaves()
    cache = {}
    local n = 0
    for _, r in ipairs(frames) do
        if type(r) == "table" and r.__kind and IsLeaf(r) and Visible(r) and Ink(r) then n = n + 1 end
    end
    return n
end
function Box(r) cache = {} return Ink(r) end
'''

ROSTER = [('Gm-Forever', 0, 'WARRIOR'), ('Tiszt-Forever', 1, 'PRIEST'), ('Tag-Forever', 4, 'MAGE'),
          ('Mcimbty Kodorider-Forever', 4, 'WARRIOR'), ('Aravir Unkas-Forever', 4, 'DRUID'),
          ('Lazarus-Forever', 4, 'PALADIN'), ('Suku-Forever', 4, 'PALADIN'), ('Burnout Lexo-Forever', 4, 'MAGE'),
          ('Dragu Zakhaar-Forever', 4, 'WARLOCK'), ('Ferimihaly Pecás-Forever', 4, 'ROGUE'),
          ('Windchaser Higgsbozon-Forever', 4, 'SHAMAN')]
# who signs up to the event: the design's list
SIGNUPS = [('Mcimbty Kodorider', 'TANK', '', 'PROTECTION'), ('Aravir Unkas', 'HEALER', '', 'RESTORATION'),
           ('Lazarus', 'HEALER', 'Retriként is tudok jönni ha melee kell', 'HOLY'), ('Suku', 'HEALER', '', 'HOLY'),
           ('Burnout Lexo', 'DPS', '180-220 AOE DPS', 'FIRE'), ('Dragu Zakhaar', 'DPS', '', 'DESTRUCTION'),
           ('Ferimihaly Pecás', 'DPS', 'fosos', 'COMBAT'), ('Windchaser Higgsbozon', 'DPS', '', 'ELEMENTAL')]
BASE = 1765000000
START = BASE + 3 * 86400

failures = []


def check(cond, what):
    if not cond:
        failures.append(what)


def to_lua(lua, v):
    if isinstance(v, dict):
        return lua.table_from({k: to_lua(lua, x) for k, x in v.items()})
    if isinstance(v, (list, tuple)):
        return lua.table_from([to_lua(lua, x) for x in v])
    return v


WIDTHS = {name: advance_widths((ADDON / 'Fonts' / name).read_bytes()) for name in FONTS}


class Client:
    def __init__(self, name, rank):
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUBS)
        self.lua.execute(RAID_STUBS)
        self.g = self.lua.globals()
        self.g.FONT_W = to_lua(self.lua, {n: self.lua.table_from(w) for n, w in WIDTHS.items()})
        self.lua.execute(LAYOUT)
        self.g.myName, self.g.rankIndex = name, rank
        self.g.SetRoster(to_lua(self.lua, [list(m) + [60] for m in ROSTER]))
        for file in FILES:
            self.g.LoadAddonFile((ADDON / file).read_text(encoding='utf-8'), file)
        self.g.FireEvent('ADDON_LOADED', 'KodoTimes')
        self.ns = self.g.NS

    def event(self, **kw):
        data = {'name': 'Első raid', 'raid': 'barrow', 'size': 10, 'start': START, 'deadline': START - 3600,
                'end': START + 3 * 3600, 'invite': START - 15 * 60,
                'targets': {'tank': 2, 'healer': 3, 'melee': 2, 'ranged': 3}, 'desc': 'Hozzatok consumable-t!',
                'status': 'SignupsOpen'}
        data.update(kw)
        rec, errs = self.g.Try(self.ns.Raid.Save, 'event', None, to_lua(self.lua, data), None)
        assert rec, dict(errs.items()) if errs else errs
        return rec

    def window(self):
        f = self.g.KodoTimesRaidFrame
        if f is None or not f['__shown']:
            self.g.SlashCmdList.KODOTIMES('raid')
        return self.g.KodoTimesRaidFrame

    def click(self, name):
        self.g.Click(self.g[name])

    def open_event(self, eid, tab='overview'):
        f = self.window()
        self.click('KodoTimesRaidMainTab_raids')
        self.click('KodoTimesRaidUpcomingHeader')
        row = next(r for r in f.rows.values() if r.key == 'event:' + eid)
        self.g.Click(row)
        self.click('KodoTimesRaidEventTab_' + tab)
        return f

    def sweep(self, what, root=None):
        problems = list(self.g.Sweep(root).values())
        check(self.g.Leaves() > 20, f'{what}: only {self.g.Leaves()} controls found on the window')
        for p in problems:
            failures.append(f'{what}: {p}')
        return problems

    def box(self, region):
        return self.g.Box(region)


def sweep_all(c, eid, who):
    for tab in ['overview', 'signups', 'roster', 'buffs', 'info']:
        c.open_event(eid, tab)
        c.sweep(f'{who}, {tab} tab')
    for tab in ['roster', 'tactics', 'settings', 'polls']:
        c.click('KodoTimesRaidMainTab_' + tab)
        c.sweep(f'{who}, main tab {tab}')
    c.click('KodoTimesRaidMainTab_raids')


def inside(inner, outer):
    return inner[0] >= outer[0] - 0.5 and inner[1] >= outer[1] - 0.5 and inner[2] <= outer[2] + 0.5 and inner[3] <= outer[3] + 0.5


def barrow_bosses(c, eid, who):
    """0.14.0: Barrow Deeps' tactic boss by boss, on Infó / Taktika and on the Taktikák main tab: the row of eight boss
    buttons in one line above the panels, inside the window; each boss's sketch, Szükséges and text swept. Then Onyxia's
    tactic on the main tab (no boss row)."""
    for where, prefix in (('info tab', 'KodoTimesRaidInfoTactics'), ('main tab tactics', 'KodoTimesRaidTacticsMain')):
        if where == 'info tab':
            f = c.open_event(eid, 'info')
            view = f.eventPanels.info.view
        else:
            c.click('KodoTimesRaidMainTab_tactics')
            c.click('KodoTimesRaidTacticsRaid_barrow')
            view = c.window().mainPanels.tactics.view
        win, vbox = c.box(c.window()), c.box(view)
        names = [f'{prefix}Boss{i}' for i in range(1, 9)]
        boxes = [c.box(c.g[n]) if c.g[n] is not None else None for n in names]
        if not all(boxes):
            failures.append(f'{who}, {where}: not all eight Barrow boss buttons are placed: {boxes}')
            continue
        for n, b in zip(names, boxes):
            check(inside(b, win) and inside(b, vbox), f'{who}, {where}: {n} {b} sticks out of the window {win} or the view {vbox}')
        for (n1, a), (n2, b) in zip(zip(names, boxes), zip(names[1:], boxes[1:])):
            check(a[2] <= b[0] and (a[1], a[3]) == (b[1], b[3]), f'{who}, {where}: {n1} {a} and {n2} {b} are not side by side in one row')
        left, right = c.box(view.left), c.box(view.right)
        check(all(b[1] >= left[3] and b[1] >= right[3] for b in boxes),
              f'{who}, {where}: the boss row reaches into the panels {left} / {right}')
        for i, n in enumerate(names, 1):
            c.click(n)
            c.sweep(f'{who}, {where}, Barrow boss {i} ({c.g[n].boss})')
            if view.image['__shown']:
                img, title = c.box(view.image), c.box(view.needsTitle)
                check(inside(img, left) and img[1] >= title[3],
                      f'{who}, {where}, Barrow boss {i}: the sketch {img} is not in the panel {left} above Szükséges {title}')
    c.click('KodoTimesRaidTacticsRaid_onyxia')
    view = c.window().mainPanels.tactics.view
    check(not view.bossRow['__shown'], f'{who}: Onyxia\'s tactic shows a boss row')
    c.sweep(f'{who}, main tab tactics, Onyxia')
    c.click('KodoTimesRaidMainTab_raids')


class Guild:
    """The GUILD addon channel: every message reaches every client, its sender too (as WoW echoes it)."""

    def __init__(self, *clients):
        self.clients, self.read = list(clients), {id(c): 0 for c in clients}

    def run(self, seconds, step=0.25):
        t = 0.0
        while t < seconds - 1e-9:
            for c in self.clients:
                c.g.Advance(step)
            moved = True
            while moved:
                moved = False
                for c in self.clients:
                    msgs = list(c.g.sent.values())[self.read[id(c)]:]
                    self.read[id(c)] += len(msgs)
                    for m in msgs:
                        moved = True
                        for d in self.clients:
                            d.g.FireEvent('CHAT_MSG_ADDON', m.prefix, m.msg, m.chan, c.name + '-Forever')
            t += step


def texture(region):
    return region['__texture'] if region is not None else None


def shown(region):
    return region is not None and bool(region['__shown'])


# ---------------------------------------------------------------------------------------------------------------
gm, tag = Client('Gm', 0), Client('Tag', 4)
gm.name, tag.name = 'Gm', 'Tag'
net = Guild(gm, tag)
ev = gm.event()
for name, role, note, spec in SIGNUPS:
    rec, errs = gm.g.Try(gm.ns.RaidSignups.SubmitFor, ev.id, name, 'Attending', role, note, spec)
    check(rec is not None, f'the signup of {name} was not saved: {errs and dict(errs.items())}')
net.run(5)
for c in (gm, tag):
    c.ns.RaidSync.Resync()
net.run(20)
check(gm.ns.RaidSync.Status().state == 'synced' and len(list(tag.ns.RaidSignups.ForEvent(ev.id).values())) == 8,
      f'the guild did not sync: {gm.ns.RaidSync.Status().state}, the member has '
      f'{len(list(tag.ns.RaidSignups.ForEvent(ev.id).values()))} signups')
f = gm.window()
check((f.GetWidth(f), f.GetHeight(f)) == (920, 740), f'the window opens at {f.GetWidth(f)} x {f.GetHeight(f)}')
ICONS = gm.ns.RaidUI.ICONS

# the bug: the header's second line (Lezárás, Lemondás, Befejezés) starts right of "10 fő", in the same line
gm.open_event(ev.id)
hd = f.header
row2 = [gm.g['KodoTimesRaidAction_' + a] for a in ('close', 'cancel', 'complete')]
check(all(b['__shown'] for b in row2), 'an officer does not see Lezárás, Lemondás and Befejezés on a published event')
size_box = gm.box(hd.size)
left = min(gm.box(b)[0] for b in row2)
check(hd.size.__text == '10 fő' and left >= size_box[2] + 8,
      f'the second line of actions starts at x {left}, left of the end of {hd.size.__text!r} (x {size_box[2]})')
check(not hd.wrapped and all(gm.box(b)[1] < size_box[1] < size_box[3] < gm.box(b)[3] for b in row2),
      'in the default window the second line of actions is not next to the date and size')
check(gm.box(hd.sizeIcon)[0] > gm.box(hd.when)[2], 'the size icon overlaps the date')
# with 35 % wider text (the game's fallback font, say) the second line wraps under the date and size, the header
# grows, and still nothing overlaps
gm.g.FONT_SCALE = 1.35
gm.open_event(ev.id)
check(hd.wrapped and gm.g.Box(hd)[3] - gm.g.Box(hd)[1] > 96 and min(gm.box(b)[3] for b in row2) < gm.box(hd.size)[1],
      'with wider text the second line of actions does not wrap under the date and size')
gm.sweep('officer, wider text, the header', hd)
gm.g.FONT_SCALE = 1
gm.open_event(ev.id)
check(not hd.wrapped and gm.g.Box(hd)[3] - gm.g.Box(hd)[1] == 96, 'the header does not go back to one line')

sweep_all(gm, ev.id, 'officer')
sweep_all(tag, ev.id, 'member')
barrow_bosses(gm, ev.id, 'officer')

# a closed event: Újranyitás instead of Lezárás
closed = gm.event(name='Lezárt raid', status='SignupsClosed')
gm.open_event(closed.id)
check(gm.g.KodoTimesRaidAction_reopen['__shown'], 'Újranyitás is not shown on a closed event')
gm.sweep('officer, a closed event')
# a long name: cut short before the status pill and Szerkesztés / Törlés
long = gm.event(name='Nagyon hosszú nevű raid esemény a guild minden tagjának')
gm.open_event(long.id)
gm.sweep('officer, an event with a long name')
# the event form
gm.click('KodoTimesRaidNew')
gm.sweep('officer, the event form')
gm.click('KodoTimesRaidFormCancel')

# 0.12.11 (#51): the form with Raidek száma shown (10 players, 2 raids picked)
gm.click('KodoTimesRaidNew')
gm.click('KodoTimesRaidFormRaid_barrow')
gm.click('KodoTimesRaidFormRaids_2')
check(shown(gm.g.KodoTimesRaidFormRaids) and gm.window().form.raids == 2, 'Raidek száma is not shown for 10 players')
rb, sb = gm.box(gm.g.KodoTimesRaidFormRaids), gm.box(gm.g.KodoTimesRaidFormSize)
check(rb[0] > sb[2] and rb[1] == sb[1], f'Raidek száma is not right of the size buttons: {rb}, {sb}')
gm.sweep('officer, the event form with Raidek száma')
gm.click('KodoTimesRaidFormCancel')
# events of 2 raids with a roster: "10 fő × 2" in the header, the A and B raid headings over their teams, the 8 team
# buttons of 20 x 2 (A1-B4, Tartalék, Eltávolítás, Elvetés / Mentés), the buff coverage per raid
TEAM = {'Mcimbty Kodorider': 'TANK:1', 'Aravir Unkas': 'HEALER:1', 'Burnout Lexo': 'DPS:2', 'Dragu Zakhaar': 'DPS:2',
        'Lazarus': 'HEALER:3', 'Suku': 'HEALER:3', 'Ferimihaly Pecás': 'DPS:4', 'Windchaser Higgsbozon': 'DPS:4',
        'Tag': 'DPS:0'}
two = gm.event(name='Két raid', raids=2)
two20 = gm.event(name='Két Hyjal', raid='hyjal', size=20, raids=2,
                 targets={'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7})
for eid_, members in ((two.id, TEAM), (two20.id, dict(TEAM, Gm='TANK:8', Tiszt='HEALER:6'))):
    rec, errs = gm.g.Try(gm.ns.RaidRoster.Save, eid_, to_lua(gm.lua, members), None)
    check(rec is not None, f'the roster of 2 raids was not saved: {errs and dict(errs.items())}')
net.run(10)
# 0.15.1 (#61): rostered players who left after the save (signed up, then Visszavonta / Nem jön): the Lejelentkezett
# block over the teams, on the Roster tab and the Roster main tab (the long "B raid · 2. csapat · Visszavonta" too)
LEFT = {two.id: [('Windchaser Higgsbozon', 'Withdrawn'), ('Lazarus', 'Declined')],
        two20.id: [('Windchaser Higgsbozon', 'Withdrawn'), ('Lazarus', 'Declined'), ('Burnout Lexo', 'Declined'),
                   ('Ferimihaly Pecás', 'Withdrawn')]}
for eid_, who_left in LEFT.items():
    for name, _ in who_left:
        role = TEAM[name].split(':')[0]
        gm.g.Try(gm.ns.RaidSignups.SubmitFor, eid_, name, 'Attending', role, '', None)
net.run(5)
for eid_, who_left in LEFT.items():
    for name, status in who_left:
        rec, errs = gm.g.Try(gm.ns.RaidSignups.SubmitFor, eid_, name, status, None, None, None)
        check(rec is not None, f'{name} could not leave: {errs and dict(errs.items())}')
net.run(10)
for c in (gm, tag):
    for eid_, who_left in LEFT.items():
        rec = c.ns.Raid.Get('roster', eid_)
        check(sorted(m.name for m in c.ns.RaidRoster.Left(rec).values()) == sorted(n for n, _ in who_left),
              f'{c.name}: Lejelentkezett lists {[m.name for m in c.ns.RaidRoster.Left(rec).values()]}')
for c, who in ((gm, 'officer'), (tag, 'member')):
    for tab in ('overview', 'roster', 'buffs'):
        c.open_event(two.id, tab)
        c.sweep(f'{who}, 10 x 2, {tab} tab')
    c.click('KodoTimesRaidMainTab_roster')
    c.sweep(f'{who}, 10 x 2, main tab roster')
    c.open_event(two20.id, 'roster')
    c.sweep(f'{who}, 20 x 2, roster tab')
    left = c.window().eventPanels.roster.grid.left
    check(shown(left) and len([r for r in left.rows.values() if shown(r)]) == 4,
          f'{who}: the 20 x 2 Roster tab does not show the 4 who left under Lejelentkezett')
    c.open_event(two.id)
    c.click('KodoTimesRaidMainTab_roster')
    left = c.window().mainPanels.roster.grid.left
    rows_ = [(r.name.__text, r.info.__text) for r in left.rows.values() if shown(r)]
    check(shown(left) and rows_ == [('Lazarus', 'B raid · 1. csapat · Nem jön'),
                                    ('Windchaser Higgsbozon', 'B raid · 2. csapat · Visszavonta')],
          f'{who}: the Roster main tab of 10 x 2 lists {rows_}')
c = gm.open_event(two.id)
check(f.header.size.__text == '10 fő × 2', f'the header says {f.header.size.__text!r}')
box = f.eventPanels.overview.buffs
check(shown(box.countB) and all(gm.box(i)[3] <= gm.box(box)[3] for i in box.iconsB.values() if shown(i)),
      'the B raid\'s buffs do not fit the Raid buff lefedettség block')
gm.open_event(two20.id, 'roster')
row = [gm.g[f'KodoTimesRaidRosterTeam_{t}'] for t in list(range(1, 9)) + [0]]
check([b.label.__text for b in row[:8]] == ['A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3', 'B4']
      and gm.box(row[-1])[2] < gm.box(gm.g.KodoTimesRaidRosterSave)[0],
      'the 20 x 2 team buttons do not fit left of Mentés')

# ---------------------------------------------------------------------------------------------------------------
# the look of the design
gm.open_event(ev.id)
for tab in ('overview', 'signups', 'roster', 'buffs', 'info'):
    b = gm.g['KodoTimesRaidEventTab_' + tab]
    check(b.icon is not None and shown(b.icon) and texture(b.icon) in ICONS.values(),
          f'the {tab} event tab has no icon: {texture(b.icon)!r}')
for tab in ('raids', 'roster', 'tactics', 'settings', 'polls'):
    b = gm.g['KodoTimesRaidMainTab_' + tab]
    check(b.icon is not None and shown(b.icon), f'the {tab} main tab has no icon')
# 0.17.0 (#78): Szavazások is the last main tab, right of Beállítások, with its own icon (UI.ICONS.polls), all five
# in one row right of the window title
main_tabs = [gm.box(gm.g['KodoTimesRaidMainTab_' + t]) for t in ('raids', 'roster', 'tactics', 'settings', 'polls')]
check(all(a[2] < b[0] and a[1] == b[1] for a, b in zip(main_tabs, main_tabs[1:])) and main_tabs[0][0] > gm.box(f.titleText)[2],
      f'the main tabs are not in one row Raidek ... Beállítások, Szavazások right of the title: {main_tabs}')
check(texture(gm.g.KodoTimesRaidMainTab_polls.icon) == ICONS['polls'] and gm.g.KodoTimesRaidMainTab_polls.label.__text
      == 'Szavazások', f'the Szavazások tab shows {texture(gm.g.KodoTimesRaidMainTab_polls.icon)!r}')
for action, icon in (('edit', 'edit'), ('delete', 'delete'), ('close', 'lock')):
    b = gm.g['KodoTimesRaidAction_' + action]
    check(texture(b.icon) == ICONS[icon] and shown(b.icon), f'{b.label.__text} has the icon {texture(b.icon)!r}')
check(texture(gm.g.KodoTimesRaidAction_reopen.icon) == ICONS['lock'], 'Újranyitás has no key icon')
# the sidebar: a check mark before the sync state, the refresh arrows on Újraszinkronizálás
check(f.syncText.__text == 'Szinkron: naprakész' and texture(f.syncIcon) == ICONS['check'] and shown(f.syncIcon)
      and gm.box(f.syncIcon)[2] <= gm.box(f.syncText)[0], f'the sync line {f.syncText.__text!r} has the icon {texture(f.syncIcon)!r}')
check(texture(gm.g.KodoTimesRaidResync.icon) == ICONS['refresh'], 'Újraszinkronizálás has no refresh icon')

panel = gm.open_event(ev.id, 'signups').eventPanels.signups
top = panel.summary
xs = []
for k, icon in (('tank', 'tank'), ('healer', 'healer'), ('dps', 'dps'), ('total', 'people')):
    ib, cb = gm.box(top.icons[k]), gm.box(top.cells[k])
    check(texture(top.icons[k]) == ICONS[icon] and ib[2] < cb[0], f'the {k} summary has no {icon} icon before it')
    xs.append(ib[0])
seps = [gm.box(top.seps[i]) for i in (2, 3, 4)]
check(all(sb[2] - sb[0] <= 1 and sb[3] - sb[1] >= 16 for sb in seps), 'the role summary has no thin separators')
check(all(xs[i] < seps[i][0] < xs[i + 1] for i in range(3)), 'the separators are not between the roles')
steps = [xs[i + 1] - xs[i] for i in range(3)]
check(max(steps) - min(steps) <= 1 and steps[0] > (gm.box(top)[2] - gm.box(top)[0]) / 5,
      f'the role summary is not spread evenly over the panel: {steps}')
add = panel.add
check(add.title is not None and add.title.__text == 'Jelentkezés', 'the add panel is not titled Jelentkezés')
for group, names in (('roles', ('TANK', 'HEALER', 'DPS')), ('statuses', ('Attending', 'Tentative', 'Declined'))):
    boxes = [gm.box(add[group][n]) for n in names]
    gaps = [boxes[i + 1][0] - boxes[i][2] for i in range(2)]
    check(all(b[2] - b[0] >= 96 for b in boxes) and gaps[0] == gaps[1] and gaps[0] >= 8,
          f'the add panel\'s {group} are {[b[2] - b[0] for b in boxes]} wide with gaps {gaps}')
lst = panel.list
LIST_COLS = (('num', 'calendar'), ('name', 'people'), ('level', 'level'), ('role', 'rosterTab'), ('status', 'check'),
             ('note', 'note'))
for col, icon in LIST_COLS:
    ib, hb = gm.box(lst.headIcons[col]), gm.box(lst.head[col])
    check(texture(lst.headIcons[col]) == ICONS[icon] and ib[2] <= hb[0], f'the {col} column\'s header has no icon')


def list_header(c, who):
    """0.16.3: the Jelentkezők list's header, left to right: "#", Név, Szint, Szerep, Státusz, Megjegyzés, each after its
    icon, none reaching the next one's icon; the "#" header (icon and text) inside its sort button; each row's "#" cell
    left of its class icon and its hover frame over it"""
    lst_ = c.window().eventPanels.signups.list
    heads = [(c.box(lst_.headIcons[k]), c.box(lst_.head[k]), lst_.head[k].__text) for k, _ in LIST_COLS]
    heads.sort(key=lambda h: h[0][0])
    check([h[2] for h in heads] == ['#', 'Név', 'Szint', 'Szerep', 'Státusz', 'Megjegyzés'],
          f'{who}: the list\'s header is {[h[2] for h in heads]}, not #, Név, Szint, Szerep, Státusz, Megjegyzés')
    for (ib, hb, t), (nib, _, nt) in zip(heads, heads[1:]):
        check(ib[2] <= hb[0] and hb[2] < nib[0], f'{who}: the {t!r} header {hb} runs into the {nt!r} column at {nib[0]}')
    sb = c.box(lst_.sort)
    check(inside(heads[0][0], sb) and inside(heads[0][1], sb) and sb[2] < heads[1][0][0],
          f'{who}: the "#" header {heads[0][:2]} is not inside its sort button {sb} left of Név')
    rows_ = [r for r in lst_.rows.values() if shown(r)]
    check(rows_ and all(r.num.__text for r in rows_), f'{who}: a row of the 8 Jön / Talán signups shows no number')
    for r in rows_:
        nb, cb, hit = c.box(r.num), c.box(r['class']), c.box(r.numHit)
        check(nb[2] < cb[0] and inside(nb, hit) and hit[2] <= cb[0],
              f'{who}: {r.name.__text}\'s number {nb} (hover {hit}) is not left of its class icon {cb}')


list_header(gm, 'officer, 920 x 740')
rows = [r for r in lst.rows.values() if shown(r)]
check(len(rows) == 8, f'the list shows {len(rows)} rows, expected 8')
check(sorted(int(r.num.__text or 0) for r in rows) == list(range(1, 9)),
      f'the 8 signups are numbered {[r.num.__text for r in rows]}')
# in signup order (the "#" header clicked) the swept list fits too
gm.click('KodoTimesRaidSignupSortJoin')
check([r.num.__text for r in lst.rows.values() if shown(r)] == [str(i) for i in range(1, 9)],
      f'in signup order the numbers are {[r.num.__text for r in lst.rows.values() if shown(r)]}')
gm.sweep('officer, 920 x 740, Jelentkezők in signup order')
gm.click('KodoTimesRaidSignupSortJoin')
CLASS = dict((n.split('-')[0], c) for n, _, c in ROSTER)
ROLE_ICON = {'Tank': 'tank', 'Gyógyító': 'healer', 'DPS': 'dps'}
for i, r in enumerate(rows):
    name = r.name.__text
    cl, nb = r['class'], gm.box(r.name)
    check(shown(cl) and texture(cl) == ICONS['classes'] and cl['class'] == CLASS.get(name) and gm.box(cl)[2] <= nb[0],
          f'{name}: no {CLASS.get(name)} class icon before the name')
    check(shown(r.roleIcon) and texture(r.roleIcon) == ICONS[ROLE_ICON[r.role.__text]]
          and gm.box(r.roleIcon)[2] <= gm.box(r.role)[0], f'{name}: no role icon before {r.role.__text!r}')
    check(r.status.__text == 'Jön' and shown(r.statusIcon) and texture(r.statusIcon) == ICONS['check']
          and gm.box(r.statusIcon)[2] <= gm.box(r.status)[0], f'{name}: no check mark before {r.status.__text!r}')
    check(bool(shown(r.stripe)) == (i % 2 == 1), f'row {i + 1} ({name}) is striped: {shown(r.stripe)}')
check([r.name.__text for r in rows][-1] == 'Windchaser Higgsbozon', 'the list is not in signup order')
# a Talán has no check mark
gm.g.Try(gm.ns.RaidSignups.SubmitFor, ev.id, 'Suku', 'Tentative', 'HEALER', '', 'HOLY')
gm.open_event(ev.id, 'signups')
suku = next(r for r in lst.rows.values() if shown(r) and r.name.__text == 'Suku')
check(suku.status.__text == 'Talán' and not shown(suku.statusIcon), 'Talán has a check mark')

# ---------------------------------------------------------------------------------------------------------------
# 0.13.0: the material. The widgets' fills are the raid_* textures (the body cell, tinted as before) with the light
# cell added over them; the window's frame, the confirmation's frame and the header's mountains; all on background
# layers (BACKGROUND / BORDER, the frame on its own frame that takes no mouse), so no control moved
TEXDIR = 'Interface\\AddOns\\KodoTimes\\Textures\\'
gm.open_event(ev.id)
W = gm.ns.RaidUI.Widgets


def material(region, name, what):
    """region (a widget with .glass) is drawn with raid_<name>: the fill is the body cell, the light the light cell."""
    glass = region.glass if region is not None else None
    fill, light = glass and glass.fill, glass and glass.light
    check(fill is not None and texture(fill[1]) == TEXDIR + 'raid_' + name,
          f'{what}: its fill is {texture(fill[1]) if fill else None!r}, not raid_{name}')
    check(light is not None and texture(light[1]) == TEXDIR + 'raid_' + name and light[1].__blend == 'ADD',
          f'{what}: no raid_{name} light (ADD) over the fill')
    if fill is not None and light is not None:
        fu = [fill[i].__coords[k] for i in range(1, 10) for k in (1, 2)]
        lu = [light[i].__coords[k] for i in range(1, 10) for k in (1, 2)]
        check(max(fu) <= 0.5 and min(lu) >= 0.5, f'{what}: the body and the light are not the left and right cells')


material(gm.g.KodoTimesRaidNew, 'button', 'Új raid esemény (UI.Widgets.Button)')
material(gm.g.KodoTimesRaidMainTab_raids, 'button', 'the Raidek main tab')
material(gm.g.KodoTimesRaidEventTab_signups, 'button', 'the Jelentkezők event tab')
material(gm.g.KodoTimesRaidAction_edit, 'button', 'Szerkesztés')
material(gm.g.KodoTimesRaidRow1, 'button', 'a list row')
material(f.side, 'panel', 'the sidebar (UI.Widgets.Panel)')
material(f.header, 'panel', 'the event\'s header (Panel)')
material(gm.g.KodoTimesRaidSignupRoleMenu, 'panel', 'the role menu (UI.Widgets.Glass)')
material(f.confirm, 'panel', 'the confirmation')
gm.click('KodoTimesRaidNew')
material(gm.g.KodoTimesRaidFormName, 'inset', 'the form\'s Név (UI.Widgets.Edit)')
gm.click('KodoTimesRaidFormCancel')
gm.click('KodoTimesRaidMainTab_roster')
material(gm.g.KodoTimesRaidRosterName, 'inset', 'the Roster tab\'s Név')
material(gm.g.KodoTimesRaidRosterNameSuggest, 'panel', 'the name suggestions (UI.Widgets.Suggest)')
gm.click('KodoTimesRaidMainTab_raids')
gm.open_event(ev.id)
frame_tex = f.frame[1] if f.frame is not None else None
check(texture(frame_tex) == TEXDIR + 'raid_frame' and shown(f.ornament) and shown(frame_tex)
      and gm.lua.eval('rawequal')(frame_tex.__parent, f.ornament), f'KodoTimesRaidFrame\'s frame is {texture(frame_tex)!r}')
check(f.ornament is not None and not f.ornament.__scripts.OnMouseDown and not f.ornament.__scripts.OnEnter,
      'the frame\'s ornament takes the mouse')
check(texture(f.confirm.frame and f.confirm.frame[1]) == TEXDIR + 'raid_frame', 'the confirmation has no raid_frame')
art, bg = f.head.art, f.head.bg
check(texture(art) == TEXDIR + 'raid_header' and shown(art) and art.__layer == 'BACKGROUND' and art.__sub < bg.__sub
      and gm.box(art) == gm.box(bg), f'the header\'s background is {texture(art)!r}, not raid_header behind the gradient')
plain = gm.ns.Glass(gm.g.KodoTimesRaidTestPlain or gm.g.CreateFrame('Frame', 'KodoTimesRaidTestPlain', gm.g.UIParent),
                    gm.lua.table())
check(texture(plain.fill[1]) == TEXDIR + 'round' and texture(plain.line[1]) == TEXDIR + 'roundline'
      and texture(plain.shadow[1]) == TEXDIR + 'shadow' and plain.light is None,
      'ns.Glass without a material is not round / roundline / shadow any more')
placed = gm.lua.eval('''function()
    local bad = {}
    for _, r in ipairs(frames) do
        local tex = rawget(r, "__texture")
        if type(tex) == "string" and tex:find("Textures\\raid_") and r.__layer ~= "BACKGROUND" and r.__layer ~= "BORDER"
                and r.__parent ~= KodoTimesRaidFrame.ornament then
            bad[#bad + 1] = NameOf(r) .. " " .. tostring(r.__layer)
        end
    end
    return table.concat(bad, ", ")
end''')()
check(placed == '', f'raid_* textures off the background layers: {placed}')

# the button's states: hover (gold edge, gold light and glow), pressed (darker, the label 1 px lower, back when let
# go), Hamarosan (no light, no press); the active main tab stays Horde red, the active event tab gold
C = gm.ns.C


def rgb(region):
    v = region.__vertex if region is not None else None
    return tuple(round(v[i] * 255) for i in (1, 2, 3)) if v is not None else None


def col(c):
    return tuple(round(c[i] * 255) for i in (1, 2, 3))


new = gm.g.KodoTimesRaidNew
before = gm.box(new.label)
gm.g.Run(new, 'OnEnter')
check(rgb(new.glass.line[1]) == col(C.gold) and rgb(new.glass.light[1]) == col(C.gold) and shown(new.glow[1])
      and rgb(new.glow[1]) == col(C.gold), 'hovering a button does not light it gold')
gm.g.Run(new, 'OnMouseDown', 'LeftButton')
down = gm.box(new.label)
check(down[3] == before[3] - 1 and down[1] == before[1] - 1 and down[0] == before[0] and shown(new.shade[1]),
      f'pressed, the label is at {down} (was {before}), the shade shown: {shown(new.shade[1])}')
check(rgb(new.glass.fill[1]) == col(C.horde), 'pressing Új raid esemény changed its fill colour')
gm.g.Run(new, 'OnMouseUp', 'LeftButton')
check(gm.box(new.label) == before and not shown(new.shade[1]), f'let go, the label is at {gm.box(new.label)}, not {before}')
gm.g.Run(new, 'OnLeave')
check(rgb(new.glass.line[1]) == col(C.bronze) and not shown(new.glow[1]), 'leaving a button does not put out its light')
resync = gm.g.KodoTimesRaidResync
ib = gm.box(resync.icon)
gm.g.Run(resync, 'OnMouseDown', 'LeftButton')
check(gm.box(resync.icon)[3] == ib[3] - 1, 'pressed, the icon left of the label does not go down with it')
gm.g.Run(resync, 'OnMouseUp', 'LeftButton')


def press_moves(name, parts):
    """Pressing the button called name moves each of its parts (label, icons the caller added) 1 px down, and
    letting go puts them back: a part the caller created on the button itself instead of b.face stays put."""
    b = gm.g[name]
    check(b is not None, f'no {name}')
    regions = [(p, getattr(b, p)) for p in parts]
    before = {p: gm.box(r) for p, r in regions}
    gm.g.Run(b, 'OnMouseDown', 'LeftButton')
    for p, r in regions:
        bx, d = before[p], gm.box(r)
        check(d[0] == bx[0] and d[1] == bx[1] - 1 and d[3] == bx[3] - 1,
              f'{name}: pressed, its {p} is at {d} (was {bx}), not 1 px lower')
    gm.g.Run(b, 'OnMouseUp', 'LeftButton')
    for p, r in regions:
        check(gm.box(r) == before[p], f'{name}: let go, its {p} is at {gm.box(r)}, not back at {before[p]}')


press_moves('KodoTimesRaidSignupRole', ('label', 'icon', 'arrow'))
press_moves('KodoTimesRaidSignupSpec', ('label', 'icon', 'arrow'))
press_moves('KodoTimesRaidSignupAddSpec1', ('icon',))
first_raid = gm.ns.RaidCatalog.List()[1].id
gm.click('KodoTimesRaidNew')
press_moves('KodoTimesRaidFormRaid_' + first_raid, ('label', 'icon'))
gm.click('KodoTimesRaidFormCancel')
gm.click('KodoTimesRaidMainTab_tactics')
press_moves('KodoTimesRaidTacticsRaid_' + first_raid, ('label', 'icon'))
gm.click('KodoTimesRaidMainTab_raids')
gm.open_event(ev.id)
soon = W.Button(f.side, 'Teszt', 100, 30, 'KodoTimesRaidTestSoon')
soon.SetPoint(soon, 'TOPLEFT', 20, -20)
W.SetSoon(soon, True)
sb = gm.box(soon.label)
gm.g.tooltip.lines = gm.lua.table()
gm.g.Run(soon, 'OnEnter')
gm.g.Run(soon, 'OnMouseDown', 'LeftButton')
check(gm.box(soon.label) == sb and not shown(soon.shade[1]) and not shown(soon.glow[1])
      and rgb(soon.glass.line[1]) == col(C.bronze) and list(gm.g.tooltip.lines.values()) == ['Hamarosan'],
      'a Hamarosan button lights up or goes down, or does not say Hamarosan')
gm.g.Run(soon, 'OnMouseUp', 'LeftButton')
gm.g.Run(soon, 'OnLeave')
soon.Hide(soon)
for name, want, edge in (('KodoTimesRaidMainTab_raids', C.horde, C.bronzePale),
                         ('KodoTimesRaidEventTab_overview', C.gold, C.goldPale)):
    b = gm.g[name]
    for script in ('OnEnter', 'OnMouseDown', 'OnMouseUp', 'OnLeave'):
        gm.g.Run(b, script, 'LeftButton')
    check(rgb(b.glass.fill[1]) == col(want) and rgb(b.glass.line[1]) == col(edge) and shown(b.glow[1])
          and rgb(b.glow[1]) == col(want), f'{name} is not active in {col(want)} after hover and a press')
idle = gm.g.KodoTimesRaidEventTab_signups
check(rgb(idle.glass.fill[1]) == col(C.hordeGlass) and not shown(idle.glow[1]), 'an inactive event tab glows')
row = gm.g.KodoTimesRaidRow1
check(row.selected and shown(row.glow[1]) and rgb(row.glass.light[1]) == col(C.gold), 'the selected row has no gold light')

# 0.13.1, the resize grip: 18 x 18 in the bottom-right corner, the list headers' down arrow (a client texture) turned
# 45 degrees counter-clockwise to point down-right, bronze at 0.7; gold at full alpha while the mouse is on it, bronze
# again when it leaves. Pressed it sizes the window from that corner; let go it stops, saves the size and the place,
# and goes back to bronze when the mouse is no longer on it
grip = gm.g.KodoTimesRaidResize
arrow = grip.tex
gp = grip.GetPoint(grip, 1)
check(gm.lua.eval('KodoTimesRaidResize:GetParent() == KodoTimesRaidFrame') and (grip.GetWidth(grip), grip.GetHeight(grip)) == (18, 18)
      and tuple(gp) == ('BOTTOMRIGHT', -4, 4), f'the resize grip is {grip.GetWidth(grip)} x {grip.GetHeight(grip)} at {gp}')
check(texture(arrow) == ICONS['resize'] == ICONS['arrowDown'] and shown(arrow) and arrow.__layer == 'OVERLAY',
      f'the resize grip shows {texture(arrow)!r}, not the arrow {ICONS["resize"]!r}')
check(arrow.__rotation is not None and abs(arrow.__rotation - math.pi / 4) < 1e-9,
      f'the resize grip\'s arrow is turned {arrow.__rotation} radians, not pi / 4 (down turned to down-right)')
gb, ab = gm.box(grip), gm.box(arrow)
check(gb[0] <= ab[0] and gb[1] <= ab[1] and ab[2] <= gb[2] and ab[3] <= gb[3] and (ab[2] - ab[0]) >= 12,
      f'the resize grip\'s arrow {ab} is not inside the grip {gb}')


def grip_look():
    return rgb(arrow), round(float(arrow.__vertexA), 2)


rest = (col(C.bronze), 0.7)
check(grip_look() == rest, f'the resize grip\'s arrow rests as {grip_look()}, not bronze at 0.7')
gm.g.Run(grip, 'OnEnter')
check(grip_look() == (col(C.gold), 1.0), f'hovered, the resize grip\'s arrow is {grip_look()}, not gold at 1')
gm.g.Run(grip, 'OnLeave')
check(grip_look() == rest, f'left, the resize grip\'s arrow is {grip_look()}, not bronze at 0.7 again')
gm.lua.execute('''gripCalls = {}
KodoTimesRaidFrame.StartSizing = function(self, point) gripCalls[#gripCalls + 1] = "size " .. tostring(point) end
KodoTimesRaidFrame.StopMovingOrSizing = function(self) gripCalls[#gripCalls + 1] = "stop" end
KodoTimesRaidResize.IsMouseOver = function() return false end''')
gm.g.Run(grip, 'OnEnter')
gm.g.Run(grip, 'OnMouseDown', 'LeftButton')
check(list(gm.g.gripCalls.values()) == ['size BOTTOMRIGHT'], f'pressing the grip did {list(gm.g.gripCalls.values())}')
f.SetSize(f, 1000, 760)   # the window followed the mouse, which left the grip
gm.g.Run(grip, 'OnMouseUp', 'LeftButton')
ui = gm.g.KodoTimesDB.raid.ui
check(list(gm.g.gripCalls.values()) == ['size BOTTOMRIGHT', 'stop'] and (ui.w, ui.h) == (1000, 760),
      f'letting go of the grip did {list(gm.g.gripCalls.values())} and saved {ui.w} x {ui.h}, not 1000 x 760')
check(grip_look() == rest, f'let go away from the grip, its arrow is {grip_look()}, not bronze at 0.7')
f.SetSize(f, 920, 740)
gm.g.Run(grip, 'OnMouseUp', 'LeftButton')



def form_and_buffs(c, narrow, rows):
    """The form as in the default window or narrowed (880 wide), and the Buffok list's rows (17 buffs listed)."""
    c.click('KodoTimesRaidNew')
    form = c.window().form
    widths = tuple(c.box(c.g[n])[2] - c.box(c.g[n])[0] for n in ('KodoTimesRaidFormDraft', 'KodoTimesRaidFormPublish',
                                                                'KodoTimesRaidFormCancel', 'KodoTimesRaidFormDesc'))
    hint = next(r for r in c.g.frames.values() if r['__kind'] == 'FontString' and r['__text'] == 'ÉÉÉÉ.HH.NN ÓÓ:PP')
    start = c.box(c.g.KodoTimesRaidFormStart)
    under = c.box(hint)[0] == c.box(form)[0] + 16 and c.box(hint)[2] < start[0] and c.box(hint)[3] <= start[3] - 20
    after = c.box(hint)[0] > c.box(c.g.KodoTimesRaidFormDeadline)[2]
    want = (160, 140, 100, c.box(form)[2] - c.box(form)[0] - 166) if narrow else (170, 150, 110, 460)
    check(bool(form.narrow) == narrow and widths == want and (under if narrow else after),
          f'the form ({"narrow" if narrow else "default"}): buttons and description {widths}, expected {want}; the '
          f'date hint {"under Kezdés" if narrow else "after Határidő"}: {under if narrow else after}')
    c.click('KodoTimesRaidFormCancel')
    lst = c.open_event(ev.id, 'buffs').eventPanels.buffs.list
    n = len([r for r in lst.rows.values() if shown(r)])
    check(n == rows and lst.more.__text == f'Görgess: 1–{rows} / 17', f'the Buffok list shows {n} rows, '
          f'"{lst.more.__text}" (expected {rows})')
    c.open_event(ev.id)


form_and_buffs(gm, False, 13)

# 0.15.0: an Arathi Basin event (15 players, a battleground) with Gyógyító / DPS signups and a roster: Áttekintés
# (no Tank cell, no Raid buff lefedettség: Raid infó as wide as Roster állapot), Jelentkezők (no Tank in the summary or
# the add panel), Roster (3 teams, no Tank button); and the form with BG picked (no Raidek száma, no Tank box)
# (first in Közelgő raidek: the smallest window lists fewer rows)
ab_ev = gm.event(name='AB premade', raid='ab', size=15, targets={'tank': 0, 'healer': 4, 'melee': 6, 'ranged': 5},
              start=START - 1200, invite=START - 1500)
for name, role, note, spec in SIGNUPS:
    if role != 'TANK':
        rec, errs = gm.g.Try(gm.ns.RaidSignups.SubmitFor, ab_ev.id, name, 'Attending', role, note, spec)
        check(rec is not None, f'the Arathi Basin signup of {name} was not saved: {errs and dict(errs.items())}')
rec, errs = gm.g.Try(gm.ns.RaidRoster.Save, ab_ev.id, to_lua(gm.lua, {'Aravir Unkas': 'HEALER:1', 'Burnout Lexo': 'DPS:1',
                                                                  'Lazarus': 'HEALER:2', 'Suku': 'HEALER:3',
                                                                  'Dragu Zakhaar': 'DPS:3', 'Tag': 'DPS:0'}), None)
check(rec is not None, f'the Arathi Basin roster was not saved: {errs and dict(errs.items())}')
net.run(10)
BG_TABS = ('overview', 'signups', 'roster')


def sweep_bg(size):
    for c, who in ((gm, 'officer'), (tag, 'member')):
        for tab in BG_TABS:
            c.open_event(ab_ev.id, tab)
            c.sweep(f'{who}, {size}, Arathi Basin, {tab} tab')
        ov = c.window().eventPanels.overview
        check(not shown(c.g.KodoTimesRaidEventTab_buffs) and not shown(ov.buffs) and not shown(ov.roster.cells.tank)
              and c.box(ov.info)[0] == c.box(ov.roster)[0] and c.box(ov.info)[2] == c.box(ov.roster)[2],
              f'{who}, {size}: the Arathi Basin Áttekintés shows Buffok, the buff block or a Tank cell, or Raid infó is '
              f'not as wide as Roster állapot ({c.box(ov.info)}, {c.box(ov.roster)})')
        tabs = [c.box(c.g['KodoTimesRaidEventTab_' + t]) for t in ('overview', 'signups', 'roster', 'info')]
        check(all(a[2] < b[0] for a, b in zip(tabs, tabs[1:])) and tabs[-1][2] <= c.box(c.window().eventTabBar)[2],
              f'{who}, {size}: the Arathi Basin event tabs are not laid out in a row within their bar: {tabs}')
    gm.click('KodoTimesRaidNew')
    gm.click('KodoTimesRaidFormKind_bg')
    gm.click('KodoTimesRaidFormRaid_ab')
    check(not shown(gm.g.KodoTimesRaidFormRaids) and not shown(gm.g.KodoTimesRaidFormTarget_tank)
          and [b for b in ('wsg', 'ab', 'darkspear', 'barrow', 'hyjal', 'onyxia') if shown(gm.g['KodoTimesRaidFormRaid_' + b])]
          == ['wsg', 'ab', 'darkspear'], f'{size}: the form with BG shows Raidek száma, the Tank box or a raid')
    gm.sweep(f'officer, {size}, the event form with BG (Arathi Basin)')
    gm.click('KodoTimesRaidFormCancel')


sweep_bg('920 x 740')

# the smallest window, 880 x 680: as WoW does on a resize, every OnSizeChanged runs; then the same sweeps
for c in (gm, tag):
    w = c.window()
    w.SetSize(w, 880, 680)
    c.lua.execute('for _, r in ipairs(frames) do local s = rawget(r, "__scripts") and r.__scripts.OnSizeChanged; '
                  'if s then s(r, r:GetWidth(), r:GetHeight()) end end')
    box = c.box(w)
    check((box[2] - box[0], box[3] - box[1]) == (880, 680), f'the window is {box} after resizing to 880 x 680')
form_and_buffs(gm, True, 12)
sweep_all(gm, ev.id, 'officer, 880 x 680')
sweep_all(tag, ev.id, 'member, 880 x 680')
for c, who in ((gm, 'officer'), (tag, 'member')):
    c.open_event(ev.id, 'signups')
    list_header(c, f'{who}, 880 x 680')
    c.click('KodoTimesRaidSignupSortJoin')
    c.sweep(f'{who}, 880 x 680, Jelentkezők in signup order')
    c.click('KodoTimesRaidSignupSortJoin')
barrow_bosses(gm, ev.id, 'officer, 880 x 680')
barrow_bosses(tag, ev.id, 'member, 880 x 680')
gm.open_event(closed.id)
gm.sweep('officer, 880 x 680, a closed event')
gm.open_event(long.id)
gm.sweep('officer, 880 x 680, an event with a long name')
gm.click('KodoTimesRaidNew')
gm.sweep('officer, 880 x 680, the event form')
gm.click('KodoTimesRaidFormRaid_barrow')
gm.click('KodoTimesRaidFormRaids_2')
gm.sweep('officer, 880 x 680, the event form with Raidek száma')
gm.click('KodoTimesRaidFormCancel')
for c, who in ((gm, 'officer'), (tag, 'member')):
    for tab in ('overview', 'roster', 'buffs'):
        c.open_event(two.id, tab)
        c.sweep(f'{who}, 880 x 680, 10 x 2, {tab} tab')
    c.open_event(two20.id, 'roster')
    c.sweep(f'{who}, 880 x 680, 20 x 2, roster tab')
    # 0.15.1: the Lejelentkezett block, swept on its own too: inside the grid, clear of the teams under it
    grid_ = c.window().eventPanels.roster.grid
    check(shown(grid_.left) and inside(c.box(grid_.left), c.box(grid_)) and c.box(grid_.left)[1] >= c.box(grid_.heads[1])[3],
          f'{who}, 880 x 680: the Lejelentkezett block {c.box(grid_.left)} is not inside the grid {c.box(grid_)} over the A raid')
    c.sweep(f'{who}, 880 x 680, 20 x 2, Lejelentkezett', grid_.left)
    c.open_event(two20.id)
    c.click('KodoTimesRaidMainTab_roster')
    c.sweep(f'{who}, 880 x 680, 20 x 2, main tab roster')
    mgrid = c.window().mainPanels.roster.grid
    check(shown(mgrid.left) and inside(c.box(mgrid.left), c.box(mgrid)),
          f'{who}, 880 x 680: the main tab\'s Lejelentkezett block {c.box(mgrid.left)} is not inside its grid {c.box(mgrid)}')
sweep_bg('880 x 680')

# ---------------------------------------------------------------------------------------------------------------
# 0.14.1 (#60): Közelgő raidek grouped by day. A heading ("Szerda, dec. 16.") before each day's first raid, the day's
# raids under it by start; the rows keep their selection, badge and count; the headings and rows stack without
# overlapping, "+ még N esemény" counts the raids left out, and the list, that line and the folded Korábbi raidek
# header stay above the sync line at 920 x 740, 880 x 680 and 1600 x 1100; Korábbi raidek shows no heading
lua_time = 'time({year=%d, month=%d, day=%d, hour=%d, min=0, sec=0})'
check(gm.ns.RaidUI.FormatDay(gm.lua.eval(lua_time % (2026, 12, 16, 20))) == 'Szerda, dec. 16.'
      and gm.ns.RaidUI.FormatDay(gm.lua.eval(lua_time % (2026, 12, 20, 0))) == 'Vasárnap, dec. 20.'
      and gm.ns.RaidUI.FormatDay(gm.lua.eval(lua_time % (2027, 3, 1, 23))) == 'Hétfő, márc. 1.',
      'UI.FormatDay does not say "Szerda, dec. 16." (the full day name, the month short, the day)')
dg, dt = Client('Gm', 0), Client('Tag', 4)
dg.name, dt.name = 'Gm', 'Tag'
dnet = Guild(dg, dt)


def day_at(c, days, hour):
    """START's day plus days, at hour:00 (local time, as the addon's date() reads it)."""
    return c.lua.eval(f'(function() local t = date("*t", {START}); t.day = t.day + {days}; '
                      f't.hour, t.min, t.sec = {hour}, 0, 0; return time(t) end)()')


def sidebar(c):
    """What the open list shows, top to bottom: ('day', text, box) and ('event', key, box)."""
    f = c.window()
    items = [('day', h.text.__text, c.box(h)) for h in f.dayHeads.values() if shown(h)]
    items += [('event', r.key, c.box(r)) for r in f.rows.values() if shown(r)]
    return sorted(items, key=lambda it: -it[2][3])


def stacked(c, who):
    """Nothing in the list overlaps the next; the more line, the folded header and the list stay above the sync line."""
    f = c.window()
    items = sidebar(c)
    for a, b in zip(items, items[1:]):
        check(a[2][1] >= b[2][3], f'{who}: {a[:2]} {a[2]} overlaps {b[:2]} {b[2]}')
    sync_top = c.box(f.syncText)[3]
    lowest = [it[2][1] for it in items]
    if f.moreText.__text:
        lowest.append(c.box(f.moreText)[1])
    if f.upcomingHeader.open and shown(f.pastHeader) and items:
        past = c.box(f.pastHeader)
        check(past[3] <= items[-1][2][1], f'{who}: Korábbi raidek {past} is not under the list (last {items[-1][2]})')
        lowest.append(past[1])
    check(not lowest or min(lowest) >= sync_top, f'{who}: the list reaches down to {min(lowest)}, under the sync line\'s top {sync_top}')
    c.sweep(f'{who}, the sidebar list', f.side)
    return items


f2 = dg.window()
dg.click('KodoTimesRaidMainTab_raids')
check(f2.emptyText.__text.startswith('Nincs közelgő raid.') and not any(shown(h) for h in f2.dayHeads.values()),
      f'an empty Közelgő raidek says {f2.emptyText.__text!r} with day headings {[h.text.__text for h in f2.dayHeads.values() if shown(h)]}')
# three raids on two days, saved out of order: Wednesday 20:00, Thursday 19:00, Wednesday 18:00
e20 = dg.event(name='Esti raid', start=day_at(dg, 0, 20), deadline=day_at(dg, 0, 17), end=day_at(dg, 0, 23), invite=day_at(dg, 0, 19))
e2 = dg.event(name='Másnapi raid', start=day_at(dg, 1, 19), deadline=day_at(dg, 1, 17), end=day_at(dg, 1, 22), invite=day_at(dg, 1, 18))
e18 = dg.event(name='Korai raid', start=day_at(dg, 0, 18), deadline=day_at(dg, 0, 16), end=day_at(dg, 0, 21), invite=day_at(dg, 0, 17))
rec, errs = dg.g.Try(dg.ns.RaidRoster.Save, e2.id, to_lua(dg.lua, {'Gm': 'TANK:1'}), None)
check(rec is not None, f'the roster of the second day was not saved: {errs and dict(errs.items())}')
rec, errs = dg.g.Try(dg.ns.RaidRoster.Save, e20.id, to_lua(dg.lua, {'Gm': 'TANK:0'}), None)
check(rec is not None, f'the roster of the evening raid was not saved: {errs and dict(errs.items())}')
dnet.run(10)
for c in (dg, dt):   # after the first sync a member's signup is unread for the officer
    c.ns.RaidSync.Resync()
    dnet.run(15)
check(all(c.ns.RaidSync.Status().lastSync for c in (dg, dt)), 'the day-heading guild did not sync')
rec, errs = dt.g.Try(dt.ns.RaidSignups.Submit, e18.id, 'Attending', 'DPS', '', 'FROST')
check(rec is not None, f'the member\'s signup was not saved: {errs and dict(errs.items())}')
dnet.run(5)
dg.click('KodoTimesRaidMainTab_raids')
want = [('day', dg.ns.RaidUI.FormatDay(e18.data.start)), ('event', 'event:' + e18.id), ('event', 'event:' + e20.id),
        ('day', dg.ns.RaidUI.FormatDay(e2.data.start)), ('event', 'event:' + e2.id)]
got = [it[:2] for it in stacked(dg, '#60, 3 raids on 2 days')]
check(got == want, f'3 raids on 2 days are listed as {got}, expected {want}')
check(want[0][1] != want[3][1] and want[0][1].endswith('.') and ', ' in want[0][1], f'the day headings say {want[0][1]!r} / {want[3][1]!r}')
rows = {r.key: r for r in f2.rows.values() if shown(r)}
check(rows['event:' + e18.id].when.__text == dg.ns.RaidUI.FormatWhen(e18.data.start)
      and rows['event:' + e18.id].countText == '+1' and rows['event:' + e18.id].badgeText is None
      and rows['event:' + e20.id].badgeText == 'Tartalék' and rows['event:' + e2.id].badgeText == 'Beosztva',
      'the rows under the day headings lost their own date, "+1", "Tartalék" or "Beosztva": '
      f'{[(r.name.__text, r.when.__text, r.badgeText, r.countText) for r in rows.values()]}')
check(f2.moreText.__text == '' and list(f2.listed.values())[0].id == e18.id and len(list(f2.listed.values())) == 3,
      f'with 3 raids "{f2.moreText.__text}" is shown, or f.listed is not the 3 raids')
# selection: the row of the second day lights up and opens its page, the heading does not move it
dg.g.Click(rows['event:' + e2.id])
check(rows['event:' + e2.id].selected and shown(rows['event:' + e2.id].glow[1]) and dg.ns.RaidUI.SelectedEvent() is not None
      and dg.ns.RaidUI.SelectedEvent().id == e2.id, 'clicking the second day\'s raid did not select it')
check([it[:2] for it in sidebar(dg)] == want, 'selecting a raid changed the grouping')
# Korábbi raidek: no day heading; folding back brings them again
dg.click('KodoTimesRaidPastHeader')
check(not any(shown(h) for h in f2.dayHeads.values()) and f2.emptyText.__text == 'Nincs korábbi raid.',
      'Korábbi raidek shows day headings')
dg.click('KodoTimesRaidUpcomingHeader')
check([it[:2] for it in sidebar(dg)] == want, 'Közelgő raidek opened again is not grouped by day')
# a member sees the same grouping
dt.window()
dt.click('KodoTimesRaidMainTab_raids')
got = [it[:2] for it in stacked(dt, '#60, member, 3 raids on 2 days')]
check(got == want, f'the member\'s list is {got}, expected {want}')

# twelve more raids on twelve days: as many as fit (at most 9), "+ még N esemény" for the rest, nothing under the sync line
for i in range(12):
    dg.event(name=f'Napi raid {i + 1}', start=day_at(dg, 2 + i, 20), deadline=day_at(dg, 2 + i, 17),
             end=day_at(dg, 2 + i, 23), invite=day_at(dg, 2 + i, 19))
counts = {}
for size in ((920, 740), (880, 680), (1600, 1100)):
    f2.SetSize(f2, *size)
    dg.g.Run(dg.g.KodoTimesRaidResize, 'OnMouseUp', 'LeftButton')   # let go of the grip: the list fits the new height
    items = stacked(dg, f'#60, 15 raids at {size[0]} x {size[1]}')
    events = [it for it in items if it[0] == 'event']
    days = [it for it in items if it[0] == 'day']
    counts[size] = len(events)
    check(items and items[0][0] == 'day' and 1 <= len(events) <= 9 and len(days) == len(events) - 1,
          f'at {size}: {len(events)} raids and {len(days)} day headings shown')
    check(f2.moreText.__text == f'+ még {15 - len(events)} esemény',
          f'at {size} with {len(events)} of 15 raids shown the more line says {f2.moreText.__text!r}')
check(counts[(880, 680)] <= counts[(920, 740)] < counts[(1600, 1100)],
      f'a taller window does not list more raids: {counts}')
f2.SetSize(f2, 920, 740)
dg.g.Run(dg.g.KodoTimesRaidResize, 'OnMouseUp', 'LeftButton')
dg.click('KodoTimesRaidPastHeader')
check(not any(shown(h) for h in f2.dayHeads.values()), 'Korábbi raidek shows day headings with 15 raids')
dg.click('KodoTimesRaidUpcomingHeader')

# ---------------------------------------------------------------------------------------------------------------
# 0.16.0 (#66): the invite buttons in their row over the Roster tab's tools (Invite and Mass invite; Invite, A raid
# invite and B raid invite on an event of 2 raids) and the team slots' invite states (Bent, Invite elküldve, Offline,
# a refusal; the short form in a narrow box), at 880 x 680 and 920 x 740, on events of 1 raid (10 and 20 players) and
# of 2 raids (10 x 2, 20 x 2), with and without Elvetés: no overlap with the team buttons, Tartalék, Eltávolítás,
# Elvetés, Mentés or the resize grip, everything inside the window
INVITE_STUBS = r"""
group = { members = {}, raid = false }
invites, offline = {}, {}
C_PartyInfo = { InviteUnit = function(n) invites[#invites + 1] = n end, ConvertToRaid = function() end }
ERR_DECLINE_GROUP_S = "%s declines your group invitation."
function GetNumGroupMembers() if #group.members == 0 then return 0 end return #group.members + 1 end
function IsInRaid() return group.raid end
function UnitIsGroupLeader() return true end
function UnitName(unit)
    if type(unit) == "string" then
        local i = unit:match("^raid(%d+)$")
        if i then i = tonumber(i); if i == 1 then return myName end return group.members[i - 1] end
        i = unit:match("^party(%d+)$")
        if i then return group.members[tonumber(i)] end
    end
    return myName
end
local guildInfo = GetGuildRosterInfo
function GetGuildRosterInfo(i)
    local a, b, c, d, e, f, g, h, online, j, k = guildInfo(i)
    if a and offline[a] then online = false end
    return a, b, c, d, e, f, g, h, online, j, k
end
function SetGroup(list) group.members, group.raid = list, #list > 0; FireEvent("GROUP_ROSTER_UPDATE") end
"""
gm.lua.execute(INVITE_STUBS)
INV10 = {'Gm': 'TANK:1', 'Mcimbty Kodorider': 'TANK:1', 'Aravir Unkas': 'HEALER:1', 'Burnout Lexo': 'DPS:1',
         'Windchaser Higgsbozon': 'DPS:1', 'Lazarus': 'HEALER:2', 'Suku': 'HEALER:2', 'Ferimihaly Pecás': 'DPS:2',
         'Dragu Zakhaar': 'DPS:2', 'Tag': 'DPS:2', 'Tiszt': 'DPS:0'}
INV20 = dict(INV10, **{'Burnout Lexo': 'DPS:2', 'Windchaser Higgsbozon': 'DPS:3', 'Lazarus': 'HEALER:3',
                       'Suku': 'HEALER:4', 'Ferimihaly Pecás': 'DPS:4', 'Dragu Zakhaar': 'DPS:4', 'Tag': 'DPS:4'})
inv10 = gm.event(name='Invite próba', start=START - 2400, invite=START - 2700)
inv20 = gm.event(name='Invite Hyjal', raid='hyjal', size=20, start=START - 1800, invite=START - 2100,
                 targets={'tank': 2, 'healer': 4, 'melee': 7, 'ranged': 7})
for eid_, members in ((inv10.id, INV10), (inv20.id, INV20)):
    rec, errs = gm.g.Try(gm.ns.RaidRoster.Save, eid_, to_lua(gm.lua, members), None)
    check(rec is not None, f'the invite roster was not saved: {errs and dict(errs.items())}')
INVITE_EVENTS = ((inv10, '10 x 1', (None,)), (inv20, '20 x 1', (None,)), (two, '10 x 2', ('A', 'B')),
                 (two20, '20 x 2', ('A', 'B')))


def resize(c, size):
    w = c.window()
    w.SetSize(w, *size)
    c.lua.execute('for _, r in ipairs(frames) do local s = rawget(r, "__scripts") and r.__scripts.OnSizeChanged; '
                  'if s then s(r, r:GetWidth(), r:GetHeight()) end end')


def invite_roster(c, eid_, size):
    """The Roster tab of an event at size (a tall window first: a later event may not fit the sidebar's list)."""
    resize(c, (1600, 1100))
    c.open_event(eid_, 'roster')
    resize(c, size)
    c.ns.RaidUI.Refresh()   # the sidebar's list fits the window again (as when the resize grip is let go)
    p_ = c.window().eventPanels.roster
    p_.Draw(p_)
    return p_


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 1 and min(a[3], b[3]) - max(a[1], b[1]) > 1


gm.g.SetGroup(gm.lua.table_from([]))
for size in ((880, 680), (920, 740)):
    label = f'{size[0]} x {size[1]}'
    for ev_, what, raids in INVITE_EVENTS:
        p_ = invite_roster(gm, ev_.id, size)
        for raid in raids:
            gm.ns.RaidInvite.Mass(ev_.id, raid)
        gm.g.Advance(3)
        gm.g.SetGroup(to_lua(gm.lua, ['Mcimbty Kodorider', 'Aravir Unkas']))
        gm.g.Advance(3)
        gm.g.offline['Suku-Forever'] = True
        gm.g.FireEvent('GUILD_ROSTER_UPDATE')
        gm.g.FireEvent('CHAT_MSG_SYSTEM', 'Ferimihaly Pecás declines your group invitation.')
        p_ = invite_roster(gm, ev_.id, size)
        states = {s.member: s.status['__text'] for b in p_.grid.teams.values() for s in b.slots.values()
                  if s.member and s.status['__text']}
        check({'Bent', 'Invite elküldve', 'Inv.'} & set(states.values()) and 'Bent' in states.values(),
              f'officer, {label}, {what}: the team slots show no invite state: {states}')
        buttons = ['KodoTimesRaidRosterInvite'] + (['KodoTimesRaidRosterInviteAll'] if raids == (None,) else
                                                   ['KodoTimesRaidRosterInviteA', 'KodoTimesRaidRosterInviteB'])
        check(all(shown(gm.g[b]) for b in buttons), f'officer, {label}, {what}: not all of {buttons} are shown')
        gm.select = None
        slot = next(s for b in p_.grid.teams.values() for s in b.slots.values() if s.member == 'Mcimbty Kodorider')
        gm.g.Click(slot)
        gm.sweep(f'officer, {label}, {what}, the invite buttons and states')
        # Elvetés shows with a change: still clear of the invite row
        gm.click('KodoTimesRaidRosterTeam_0')
        check(shown(gm.g.KodoTimesRaidRosterRevert), f'officer, {label}, {what}: no Elvetés after a change')
        gm.sweep(f'officer, {label}, {what}, the invite buttons with Elvetés')
        teams = [n for n in (f'KodoTimesRaidRosterTeam_{t}' for t in range(0, 9)) if shown(gm.g[n])]
        others = teams + ['KodoTimesRaidRosterRemove', 'KodoTimesRaidRosterRevert', 'KodoTimesRaidRosterSave',
                          'KodoTimesRaidResize'] + [f'KodoTimesRaidRosterRole_{r}' for r in ('TANK', 'HEALER', 'DPS')]
        win, grid_box = gm.box(gm.window()), gm.box(p_.grid)
        for b in buttons:
            bb = gm.box(gm.g[b])
            check(inside(bb, win) and bb[1] >= grid_box[1] - 30 and bb[3] <= grid_box[1],
                  f'officer, {label}, {what}: {b} {bb} is not in its row under the grid {grid_box}, in the window {win}')
            for o in others:
                check(not overlap(bb, gm.box(gm.g[o])), f'officer, {label}, {what}: {b} {bb} overlaps {o} {gm.box(gm.g[o])}')
        gm.click('KodoTimesRaidRosterRevert')
        gm.g.offline['Suku-Forever'] = None
        gm.g.SetGroup(gm.lua.table_from([]))
    # a narrow team box (20 players: 4 in a row) shows the short form
    p_ = invite_roster(gm, inv20.id, size)
    narrow = [s.status['__text'] for b in p_.grid.teams.values() for s in b.slots.values() if s.member and s.status['__text']]
    check(narrow and all(t in ('Bent', 'Inv.', 'Off', 'Nem') for t in narrow),
          f'officer, {label}, 20 x 1: the narrow team boxes show {narrow}')
check(gm.g.chatSent is None or len(list(gm.g.chatSent.values())) == 0, 'the invites wrote to chat')


# ---------------------------------------------------------------------------------------------------------------
# 0.17.0 (#78): the Szavazások main tab at 920 x 740 and 880 x 680, as an officer and as a member: the list (Aktív and
# Lezárt szavazások, folded and open), a poll with 10 answers (scrolled too), a multi-answer one, a closed one and one
# with the longest title and question, the vote bar in each state, Részletek and Szavazatok (N) with 7 votes; the
# officer's form (new with 10 answers and its errors, an edit with the answers locked). A member sees no Új szavazás,
# Szerkesztés, Lezárás or Törlés, an officer does.
POLL_OPTS = ['Péntek, dec. 22. – 19:00', 'Szombat, dec. 23. – 18:00', 'Vasárnap, dec. 24. – 18:00',
             'Hétfő, dec. 25. – 20:00 (ha mindenki ráér akkor is)', 'Kedd, dec. 26. – 20:00',
             'Szerda, dec. 27. – 19:30', 'Csütörtök, dec. 28. – 20:00', 'Péntek, dec. 29. – 18:00',
             'Szombat, dec. 30. – 17:00', 'Egyik sem jó nekem, írok Discordon']
LONG_TITLE = 'Nagyon hosszú című szavazás a guild összes tagjának!!'
LONG_QUESTION = ('Ez egy nagyon hosszú kérdés, amely két sorban is alig fér el: melyik napon és hány órakor tartsuk a '
                 'következő guild raidet, ha a karácsonyi szünetben mindenki máskor ér rá?')
pg, pt = Client('Gm', 0), Client('Tag', 4)
pg.name, pt.name = 'Gm', 'Tag'
pnet = Guild(pg, pt)


def save_poll(**kw):
    f_ = {'title': 'Következő guild raid időpont', 'question': 'Melyik napon tartsuk a következő guild raidet?',
          'multi': False, 'deadline': pg.g.GetServerTime() + 90000, 'options': [{'text': t} for t in POLL_OPTS]}
    f_.update(kw)
    rec_, errs_ = pg.g.Try(pg.ns.RaidPolls.Save, None, to_lua(pg.lua, f_), None)
    assert rec_, dict(errs_.items()) if errs_ else errs_
    return rec_


poll10 = save_poll()
pmulti = save_poll(title='Onyxia – rotációs loot szabály', multi=True, deadline=pg.g.GetServerTime() + 100000,
                   options=[{'text': 'Rotáció'}, {'text': 'Need / greed'}, {'text': 'Loot council'}])
pclosed = save_poll(title='Barrow Deeps – jövő heti cél', options=[{'text': 'Igen'}, {'text': 'Nem'}])
pg.g.Try(pg.ns.RaidPolls.Close, pclosed.id, None)
plong = save_poll(title=LONG_TITLE, question=LONG_QUESTION, deadline=pg.g.GetServerTime() + 200000,
                  options=[{'text': POLL_OPTS[3]}, {'text': POLL_OPTS[9]}])
check(len(LONG_TITLE.encode()) <= 60 and len(LONG_QUESTION.encode()) <= 200, 'the long poll is longer than a poll may be')
pnet.run(3)
for c in (pg, pt):
    c.ns.RaidSync.Resync()
pnet.run(20)
check(pt.ns.Raid.Get('poll', poll10.id) is not None and pt.ns.Raid.Get('poll', plong.id) is not None,
      'the polls did not reach the member')
# seven votes on the 10-answer poll (straight into both clients' records: the layout only needs them there)
VOTERS = [('Mcimbty Kodorider', 'WARRIOR', 1), ('Aravir Unkas', 'DRUID', 1), ('Ferimihaly Pecás', 'ROGUE', 2),
          ('Windchaser Higgsbozon', 'SHAMAN', 4), ('Burnout Lexo', 'MAGE', 10), ('Lazarus', 'PALADIN', 1),
          ('Dragu Zakhaar', 'WARLOCK', 3)]
MERGE_VOTE = """function(poll, player, class, opt, ts)
    return NS.Raid.Merge({ type = "vote", id = poll .. ":" .. player, v = 1, base = 0, ts = ts, author = player,
                           data = { poll = poll, player = player, class = class, choices = { [opt] = true } } })
end"""
for c in (pg, pt):
    ids_ = [o.id for o in c.ns.RaidPolls.Options(c.ns.Raid.Get('poll', poll10.id)).values()]
    merge = c.lua.eval(MERGE_VOTE)
    for i, (name, cls, k) in enumerate(VOTERS):
        merge(poll10.id, name, cls, ids_[k - 1], c.g.GetServerTime() - 3600 + i * 60)
check(pt.ns.RaidPolls.Results(poll10.id).voters == 7, 'the member does not count the seven votes')
pg.g.Try(pg.ns.RaidPolls.Submit, pmulti.id, to_lua(pg.lua, [o.id for o in pg.ns.RaidPolls.Options(pmulti).values()][:2]))
pnet.run(3)


def poll_tab(c):
    w = c.window()
    c.click('KodoTimesRaidMainTab_polls')
    return w.mainPanels.polls


def pick_poll(c, pid):
    panel_ = poll_tab(c)
    row_ = next((r for r in panel_.side.rows.values() if shown(r) and r.pollId == pid), None)
    if row_ is None:
        failures.append(f'{c.name}: the poll {pid} is not listed')
        return panel_
    c.g.Click(row_)
    return panel_


def polls_layout(c, who, size):
    officer = who == 'officer'
    panel_ = poll_tab(c)
    check(shown(panel_) and shown(panel_.side) and not shown(c.window().side),
          f'{who}, {size}: the Szavazások tab did not open its own panel')
    listed = [r.pollId for r in panel_.side.rows.values() if shown(r)]
    check(listed == [poll10.id, pmulti.id, plong.id, pclosed.id],
          f'{who}, {size}: the list is {listed}, not the three active polls by deadline and then the closed one')
    check(shown(c.g.KodoTimesRaidPollNew) == officer, f'{who}, {size}: Új szavazás shown is {shown(c.g.KodoTimesRaidPollNew)}')
    for pid, what in ((poll10.id, 'a poll with 10 answers'), (pmulti.id, 'a multi-answer poll'),
                      (plong.id, 'the longest title and question'), (pclosed.id, 'a closed poll')):
        pick_poll(c, pid)
        for name in ('KodoTimesRaidPollEdit', 'KodoTimesRaidPollDelete'):
            check(shown(c.g[name]) == officer, f'{who}, {size}, {what}: {name} shown is {shown(c.g[name])}')
        check(shown(c.g.KodoTimesRaidPollClose) == (officer and pid != pclosed.id),
              f'{who}, {size}, {what}: Lezárás shown is {shown(c.g.KodoTimesRaidPollClose)}')
        c.sweep(f'{who}, {size}, Szavazások, {what}')
    # the 10 answers: as many rows as fit, the rest by the mouse wheel
    panel_ = pick_poll(c, poll10.id)
    opts = panel_.detail.opts
    rows_ = [r for r in opts.rows.values() if shown(r)]
    want_rows = 5 if size == '880 x 680' else 6
    check(len(rows_) == want_rows and opts.more.__text == f'1–{want_rows} / 10',
          f'{who}, {size}: {len(rows_)} answers shown, "{opts.more.__text}" (expected {want_rows})')
    for _ in range(10):
        c.g.Run(opts, 'OnMouseWheel', -1)
    check(opts.more.__text == f'{11 - want_rows}–10 / 10', f'{who}, {size}: scrolled down, "{opts.more.__text}"')
    c.sweep(f'{who}, {size}, Szavazások, 10 answers scrolled down')
    votes, n_ = panel_.detail.votes, c.ns.RaidPolls.Results(poll10.id).voters   # 7, and the officer's own after the 1st pass
    check(n_ >= 7 and votes.title.__text == f'Szavazatok ({n_})' and len([r for r in votes.rows.values() if shown(r)]) == 5
          and votes.page.__text == f'1–5 / {n_}', f'{who}, {size}: Szavazatok shows {votes.title.__text!r}, {votes.page.__text!r}')
    # the vote bar: picking (Szavazat leadása), voted (Szavazat módosítása), changing (with Mégse)
    if c.ns.RaidPolls.MyVote(poll10.id) is None:
        c.click('KodoTimesRaidPollOption1')
    else:
        c.click('KodoTimesRaidPollChange')
    check(shown(c.g.KodoTimesRaidPollSubmit), f'{who}, {size}: no Szavazat leadása while voting')
    c.sweep(f'{who}, {size}, Szavazások, picking an answer')
    c.click('KodoTimesRaidPollSubmit')
    check(shown(c.g.KodoTimesRaidPollChange), f'{who}, {size}: no Szavazat módosítása after voting')
    c.sweep(f'{who}, {size}, Szavazások, voted')
    c.click('KodoTimesRaidPollChange')
    check(shown(c.g.KodoTimesRaidPollCancelVote), f'{who}, {size}: no Mégse while changing the vote')
    c.sweep(f'{who}, {size}, Szavazások, changing the vote')
    c.click('KodoTimesRaidPollCancelVote')
    # the groups folded and open again
    c.click('KodoTimesRaidPollActiveHeader')
    check(not any(shown(r) and r.pollId == poll10.id for r in panel_.side.rows.values()),
          f'{who}, {size}: folding Aktív szavazások left its polls listed')
    c.sweep(f'{who}, {size}, Szavazások, Aktív szavazások folded')
    c.click('KodoTimesRaidPollClosedHeader')
    c.sweep(f'{who}, {size}, Szavazások, both groups folded')
    c.click('KodoTimesRaidPollActiveHeader')
    c.click('KodoTimesRaidPollClosedHeader')
    if not officer:
        return
    # the form: new, 10 answers, its errors; an edit with the answers locked (the poll has votes)
    c.click('KodoTimesRaidPollNew')
    c.sweep(f'{who}, {size}, Szavazások, the new poll form')
    for _ in range(8):
        c.click('KodoTimesRaidPollFormOptAdd')
    check(shown(c.g.KodoTimesRaidPollFormOpt10) and not shown(c.g.KodoTimesRaidPollFormOptAdd),
          f'{who}, {size}: the form does not show 10 answers without Válasz hozzáadása')
    c.click('KodoTimesRaidPollFormSave')
    check(panel_.form.optErr.__text != '' and c.g.KodoTimesRaidPollFormTitle.err.__text != '',
          f'{who}, {size}: the empty form marked nothing')
    c.sweep(f'{who}, {size}, Szavazások, the form with 10 answers and its errors')
    c.click('KodoTimesRaidPollFormCancel')
    pick_poll(c, poll10.id)
    c.click('KodoTimesRaidPollEdit')
    check(panel_.form.locked and shown(panel_.form.lockNote), f'{who}, {size}: the edit of a voted poll is not locked')
    c.sweep(f'{who}, {size}, Szavazások, the edit form with the answers locked')
    c.click('KodoTimesRaidPollFormCancel')


for size in ((920, 740), (880, 680)):
    label = f'{size[0]} x {size[1]}'
    for c, who in ((pg, 'officer'), (pt, 'member')):
        c.window()
        resize(c, size)
        polls_layout(c, who, label)

# more closed polls than fit: the Lezárt group's paging line fits under its rows, and each page of it too
for i in range(12):
    old_ = save_poll(title=f'Régi kérdés {i + 1}', options=[{'text': 'Igen'}, {'text': 'Nem'}])
    pg.g.Try(pg.ns.RaidPolls.Close, old_.id, None)
pnet.run(30)
for size in ((920, 740), (880, 680)):
    label = f'{size[0]} x {size[1]}'
    for c, who in ((pg, 'officer'), (pt, 'member')):
        c.window()
        resize(c, size)
        c.ns.RaidPolls.view.offset.closed = 0   # the first page (the previous size left it paged)
        panel_ = poll_tab(c)
        more_ = panel_.side.more.closed
        check(shown(more_) and more_.text.__text.startswith('+ még '),
              f'{who}, {label}: 13 closed polls but the paging line shows {more_.text.__text!r}')
        c.sweep(f'{who}, {label}, Szavazások, 13 closed polls, the first page')
        seen = set()
        for _ in range(4):
            seen |= {r.pollId for r in panel_.side.rows.values() if shown(r)}
            c.click('KodoTimesRaidPollMoreClosed')
            c.sweep(f'{who}, {label}, Szavazások, 13 closed polls, paged')
        check(pclosed.id in seen, f'{who}, {label}: paging Lezárt szavazások never reached the oldest closed poll')

if failures:
    print('FAIL:')
    for f_ in failures:
        print('  -', f_)
    sys.exit(1)
print('PASS: at 920 x 740, as an officer and as a member, nothing overlaps or sticks out of its button or panel on '
      'any event tab, main tab, the form, a closed event or an event with a long name; the header\'s second line of '
      'actions (Lezárás, Lemondás, Befejezés) starts right of "10 fő" and wraps under it (the header taller) with '
      'wider text; icons on the event and main tabs, Szerkesztés / Törlés / Lezárás / Újranyitás, the role summary '
      '(Tank / Gyógyító / DPS / Összesen) spread evenly with separators, the add panel titled Jelentkezés with 96 px '
      'roles and statuses evenly spaced, icons in the list\'s header, a class icon before each name, the role\'s icon, '
      'a check mark before Jön only, striped rows; the sync line\'s check mark and Újraszinkronizálás\' refresh icon; '
      '0.12.11: the form with Raidek száma, 10 x 2 and 20 x 2 events with a roster (headings, A1-B4, buffs per raid); '
      '0.13.0: raid_button / raid_panel / raid_inset / raid_frame / raid_header where they belong, on background layers; '
      'hover lights a button gold, pressed its label goes 1 px down and back, Hamarosan stays dark; the active main tab '
      'red, the active event tab gold; 0.13.1: the resize grip a bronze arrow turned to down-right, gold on hover, '
      'sizing from the corner and saving on release; the same sweeps at 880 x 680 pass (the form narrower, 12 Buffok rows); '
      '0.14.0: Barrow Deeps\' eight boss buttons in one row above the panels and every boss\'s sketch, Szükséges and text, '
      'on Infó / Taktika and the Taktikák tab, at both sizes; Onyxia\'s tactic without a boss row; 0.14.1: Közelgő raidek '
      'grouped by day ("Szerda, dec. 16." before each day, its raids by start, rows keeping their date, selection, '
      'Beosztva / Tartalék / +1), as many as fit above the sync line at 920 x 740, 880 x 680 and 1600 x 1100 with '
      '"+ még N esemény" for the rest, no day heading under Korábbi raidek; '
      '0.15.0: an Arathi Basin event\'s Áttekintés (no Tank cell, no buff block, Raid infó full width), Jelentkezők and '
      'Roster (3 teams, no Tank) and the form with BG picked, at both sizes; 0.15.1: the Lejelentkezett block on the '
      'Roster tab and the Roster main tab fits (no overlap, inside its grid) at 920 x 740 and 880 x 680; 0.16.0: the '
      'invite buttons (Invite, Mass invite / A raid invite, B raid invite) and the team slots\' invite states fit '
      '(no overlap with the team buttons, Tartalék, Eltávolítás, Elvetés, Mentés or the resize grip; short states in '
      'narrow boxes) on 10 x 1, 20 x 1, 10 x 2 and 20 x 2 events at 880 x 680 and 920 x 740; 0.16.3: the Jelentkezők '
      'list\'s header is #, Név, Szint, Szerep, Státusz, Megjegyzés without overlap (the "#" in its sort button, each '
      'number left of its class icon) and the list in signup order fits, at 920 x 740 and 880 x 680; 0.17.0: the '
      'Szavazások main tab (after Beállítások, with its icon) fits as an officer and as a member at 920 x 740 and '
      '880 x 680: the list folded and open, a 10-answer poll (scrolled), a multi-answer, a closed and the longest poll, '
      'the vote bar in each state, Részletek and Szavazatok (N), the form with 10 answers and errors, a locked edit; '
      'members see no Új szavazás, Szerkesztés, Lezárás or Törlés')
