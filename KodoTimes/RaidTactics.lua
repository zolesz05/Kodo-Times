-- Kodo Times - Raid Management tactics (0.12.0): a fixed table by raid id, shown on an event's Infó / Taktika tab and on
-- the Taktikák main tab, with Áttekintés' "Taktika megnyitása" and "Bossok (N)" buttons leading there.
--
-- Only Onyxia's Lair has one yet: its three phases with what tanks, healers and damage dealers do, what to bring
-- (Szükséges) and our own sketch of the lair (Textures\onyxia_map.tga, drawn by tools/make_onyxia_map.py). It is written
-- from the Classic fight and says so: WoW Forever may differ. Hyjal Summit says "Még nincs taktika" until the guild
-- writes its own (its boss names are empty too). Nothing here is stored or synced.
--
-- 0.14.0: Barrow Deeps has one per boss (a tactic's optional encounters list): a row of boss buttons above the sketch
-- and the text, each open boss with its own sketch (Textures\barrow_*.tga, drawn by tools/make_barrow_maps.py),
-- Szükséges and text; the three bosses behind the locked prison door by name only ("Zárt ajtó mögött – még nincs
-- taktika"). Written from the guild's notes and public guides, as WoW Forever is after the December 10 nerf.
local ADDON_NAME, ns = ...
local C = ns.C
local format = string.format
local UI = ns.RaidUI
local W = UI.Widgets

local T = {}
ns.RaidTactics = T

local I = "Interface\\Icons\\"
local TACTICS = {
    onyxia = {
        source = "Classic alapján, WoW Forever-ben eltérhet.",
        image = "onyxia_map",
        bosses = { "Onyxia" },
        legend = "A vázlaton: vörös sárkány – Onyxia (1. és 3. fázis), bronz kör – a main tank, fehér pöttyök – a raid "
            .. "(a közelharciak az oldalán), zöld – gyógyítók, vörös sáv – Deep Breath, szaggatott kör – a repülése "
            .. "(2. fázis), narancs nyilak – whelpek a tojásbarlangokból, narancs repedések – láva (3. fázis).",
        phases = {
            { title = "1. fázis (100–65%)",
              text = "Onyxia a terem északi végében, a földön harcol. A main tank a fal felé fordítja, a raid az "
                .. "oldaláról üt. Elöl Flame Breath (tűzlehelet), hátul Tail Sweep (hátracsap és ellök), közel "
                .. "Wing Buffet (hátralök, aggrót vesz el) és Cleave.",
              roles = {
                  TANK = "Fordítsd a fal felé, és ne mozdulj oldalra. Wing Buffet után azonnal vedd vissza az aggrót; "
                      .. "a tűzállóság (fire resistance) sokat segít.",
                  HEALER = "A main tankon legyen folyamatos gyógyítás; a raid itt még alig kap sebzést.",
                  DPS = "Csak oldalról: se elé, se mögé ne állj. Az első percben hagyj időt az aggróra; 65% körül "
                      .. "figyeld a raidleader jelét.",
              } },
            { title = "2. fázis (65–40%)",
              text = "Onyxia felszáll, és a terem fölött köröz. Véletlen játékosokra Fireballt lő (területre is "
                .. "sebez), időnként Deep Breath-t fúj végig a termen: aki a sávjában áll, könnyen meghal. A két oldalsó "
                .. "barlangból Onyxian Whelpek (kis sárkányok) özönlenek.",
              roles = {
                  TANK = "A whelpeket szedd össze, és tartsd távol őket a casterektől. A main tank álljon készen a "
                      .. "leszállásra.",
                  HEALER = "Szórt pozíció, a Fireball-találatokat gyógyítsd. Ne állj a terem közepén.",
                  DPS = "Távolsági: Onyxiát lövöd, egymástól legalább 10 méterre. Közelharci: a whelpek. Deep "
                      .. "Breath-nél azonnal ki a sávból, oldalra.",
              } },
            { title = "3. fázis (40–0%)",
              text = "Onyxia leszáll, és újra a földön harcol, mint az 1. fázisban. Bellowing Roar: nagyjából 30 "
                .. "másodpercenként fear az egész raidre, és közben a padló repedéseiből láva tör fel. Whelpek "
                .. "továbbra is jöhetnek.",
              roles = {
                  TANK = "Vedd vissza gyorsan az aggrót. A fear ellen Berserker Rage, Fear Ward vagy Tremor Totem.",
                  HEALER = "A fear után először a tankot gyógyítsd, utána a lávától sérülteket.",
                  DPS = "Az aggró visszavételéig várj pár másodpercet. Ne állj a repedéseken; a fear előtt húzódj a "
                      .. "Tremor Totem közelébe.",
              } },
        },
        needs = {
            { name = "Greater Fire Protection Potion", note = "főleg a tankoknak", icon = I .. "INV_Potion_24" },
            { name = "Major Healing Potion", icon = I .. "INV_Potion_54" },
            { name = "Major Mana Potion", note = "gyógyítók, casterek", icon = I .. "INV_Potion_76" },
            { name = "Flask of the Titans", note = "tank", icon = I .. "INV_Potion_62" },
            { name = "Elixir of the Mongoose", note = "közelharci", icon = I .. "INV_Potion_32" },
            { name = "Greater Arcane Elixir", note = "caster", icon = I .. "INV_Potion_25" },
        },
    },
    -- 0.14.0: from the guild's notes (barrow_deeps.txt) and public guides; ability names in English as in-game
    barrow = {
        source = "WoW Forever, a december 10-i nerf utáni állapot: a guild jegyzetei és nyilvános leírások alapján, "
            .. "a további hangolással még változhat.",
        bosses = { "Chillhowl", "Elder Tangleclaw", "Khalith the Dreadspinner", "Well of Sorrow", "Amethrax",
                   "Del'lynar Songwood", "Ravus and Darlissa", "Sonya Darkhallow" },
        encounters = {
            { name = "Chillhowl", short = "Chillhowl", image = "barrow_chillhowl",
              legend = "A vázlaton: kék – Chillhowl a terem szélén, bronz kör – a két tank, fehér pöttyök – a raid, "
                  .. "zöld – gyógyítók, fehér foltok – hótócsák, szaggatott kör – 20 méter (Frigid Squall), "
                  .. "nyilak – kifutás és arrébhúzás.",
              phases = {
                  { title = "Chillhowl",
                    text = "Előbb a jégelementálokat takarítsátok el, csak utána húzzátok a bosst. Chillhowl "
                        .. "halmozódó fagy-debuffot rak a tankra, és hógolyókat dob. Frigid Squall alatt mindenki "
                        .. "fusson 20 méternél messzebb tőle; a vihar hótócsákat hagy, ezekből a bosst húzzátok arrébb.",
                    roles = {
                        TANK = "A terem szélén tartsd, a raidtől elfordítva. Tankcsere 10–15 stacknél (a guild "
                            .. "megállapodása); a tócsákból húzd ki a bosst.",
                        HEALER = "A csere előtt a stackes tankra figyelj. Frigid Squall alatt te is 20 méteren túlra "
                            .. "fuss, és onnan gyógyíts.",
                        DPS = "A hógolyók elől lépj ki. Frigid Squall: azonnal 20 méteren túlra. Hótócsában ne "
                            .. "állj; kövesd a bosst, ha a tank arrébb húzza.",
                    } },
              },
              needs = {
                  { name = "Greater Frost Protection Potion", note = "főleg a tankoknak", icon = I .. "INV_Potion_20" },
                  { name = "Major Healing Potion", icon = I .. "INV_Potion_54" },
                  { name = "Major Mana Potion", note = "gyógyítók, casterek", icon = I .. "INV_Potion_76" },
              } },
            { name = "Elder Tangleclaw", short = "Tangleclaw", image = "barrow_tangleclaw",
              legend = "A vázlaton: zöld – Elder Tangleclaw, bronz kör – a tank, négy totem, alattuk a pöttyök "
                  .. "száma a leütési sorrend (1 Fire, 2 Wind, 3 Water, 4 Earth), fehér pöttyök halvány körrel – a "
                  .. "távolságiak 5 méterre szórva, zöld – gyógyítók.",
              phases = {
                  { title = "Elder Tangleclaw (100–30%)",
                    text = "A guild jegyzete szerint egy tank viszi (egyes leírások kettőt írnak). Négy totemet "
                        .. "idéz, ezeket célzott varázslatokkal kell leütni. Fire: területi sebzés, ez a "
                        .. "legveszélyesebb. Wind: a boss gyorsabban üt (haste). Water: egy társat buborékba zár, a "
                        .. "buborékot is le kell ütni. Earth: addokat hív. Chain Lightning miatt a távolságiak "
                        .. "legalább 5 méterre álljanak egymástól.",
                    roles = {
                        TANK = "Tartsd a bosst egy helyben, a raidtől elfordítva; az Earth totem addjait vedd fel.",
                        HEALER = "Szórt pozíció, legalább 5 méter (Chain Lightning). A buborékba zárt társat "
                            .. "gyógyítsd, amíg kiszabadítják.",
                        DPS = "Totem-sorrend: Fire, Wind, Water, Earth. A Water totem buborékját azonnal üsd le; "
                            .. "a távolságiak 5 méterre szórva.",
                    } },
                  { title = "30%-tól: mind a négy totem",
                    text = "30%-nál mind a négy totem egyszerre jön: ide tartogassátok a cooldownokat. A sorrend "
                        .. "most is Fire, Wind, Water, Earth.",
                    roles = {
                        TANK = "Az Earth addjait tartsd magadon, amíg a totemek el nem tűnnek.",
                        HEALER = "Itt jön a legtöbb sebzés: gyógyító cooldownok most.",
                        DPS = "Cooldownok most; Fire, Wind, Water, Earth, utána újra a boss.",
                    } },
              },
              needs = {
                  { name = "Greater Nature Protection Potion", note = "Chain Lightning", icon = I .. "INV_Potion_22" },
                  { name = "Major Healing Potion", icon = I .. "INV_Potion_54" },
                  { name = "Major Mana Potion", note = "gyógyítók, casterek", icon = I .. "INV_Potion_76" },
              } },
            { name = "Khalith the Dreadspinner", short = "Khalith", image = "barrow_khalith",
              legend = "A vázlaton: lila – Broodweaver Arrax a tankkal, vörös – Khalith, kék gyűrű – a lassítás, "
                  .. "vörös gyűrűs pötty – a fixált játékos, szaggatott kör – az útja Arrax körül, fehér pöttyök – "
                  .. "a raid, zöld – gyógyítók.",
              phases = {
                  { title = "Khalith the Dreadspinner és Broodweaver Arrax",
                    text = "Két boss. Arraxot a tank egy helyben tartja; Khalith egy játékosra fixál, és üldözi. A "
                        .. "fixált játékos körben vezeti Khalitht Arrax körül, hogy a kettő közel maradjon "
                        .. "egymáshoz. Lassítva (slow) Khalith szinte veszélytelen. A Ruinous Blight méreg: azonnal "
                        .. "tisztítsátok (cleanse). Arrax időnként nagyot üt a tankra (a jegyzetben: „dreadful "
                        .. "pity”).",
                    roles = {
                        TANK = "Arraxot tartsd egy helyben, a raidtől elfordítva. A nagy ütésére védekező "
                            .. "cooldownt használj.",
                        HEALER = "Ruinous Blight: azonnal cleanse. A fixált játékos folyamatosan mozog: őt is "
                            .. "tartsd életben.",
                        DPS = "Ha Khalith rád fixál, fuss körben Arrax körül, ne vidd messzire. Lassítsátok "
                            .. "Khalitht (Frostbolt, Hamstring, Wing Clip, Crippling Poison).",
                    } },
              },
              needs = {
                  { name = "Greater Nature Protection Potion", note = "méreg", icon = I .. "INV_Potion_22" },
                  { name = "Greater Stoneshield Potion", note = "tank", icon = I .. "INV_Potion_69" },
                  { name = "Major Healing Potion", icon = I .. "INV_Potion_54" },
              } },
            { name = "Well of Sorrow", short = "Well of Sorrow", image = "barrow_wellofsorrow",
              legend = "A vázlaton: sötét kút – Well of Sorrow, bronz kör – a tank, zöld tócsák – az ooze-ok "
                  .. "helye, egy tócsánál egy ember, vörös gyűrű – a három Power Overwhelming-os játékos, fehér "
                  .. "pöttyök – a szórt raid.",
              phases = {
                  { title = "Well of Sorrow",
                    text = "DPS-ellenőrzés: 4 perc után enrage. Három játékos Power Overwhelming debuffot kap (a "
                        .. "jegyzetben: „vael debuff”), körülöttük időnként sebzés megy: ők álljanak külön. Mindenkire "
                        .. "halmozódó debuff jön. Három ooze add jön; ha megölitek, tócsát hagy, ami leveszi a "
                        .. "stackeket. Ne azonnal lépjetek bele, csak ha már sok a stack; egy tócsába egy ember. 30% "
                        .. "alatt már nem tisztítjátok a stackeket: mindenki csak üt. Fagyállóság (frost "
                        .. "resistance) segíthet.",
                    roles = {
                        TANK = "Egyedül viszed. A raid szórva áll: a bosst tartsd a helyén.",
                        HEALER = "A Power Overwhelming-os három játékos körül több a sebzés. 30% alatt nincs "
                            .. "tisztítás, a sebzés nő: gyógyító cooldownok ide.",
                        DPS = "Öld meg az ooze-okat, de a tócsába csak sok stacknél lépj, egy tócsába egy ember. "
                            .. "30% alatt ne tisztítsd a stackeket, csak üss: 4 percnél enrage.",
                    } },
              },
              needs = {
                  { name = "Greater Frost Protection Potion", note = "ha kell", icon = I .. "INV_Potion_20" },
                  { name = "Major Healing Potion", icon = I .. "INV_Potion_54" },
                  { name = "Major Mana Potion", note = "gyógyítók, casterek", icon = I .. "INV_Potion_76" },
                  { name = "Elixir of the Mongoose", note = "közelharci", icon = I .. "INV_Potion_32" },
                  { name = "Greater Arcane Elixir", note = "caster", icon = I .. "INV_Potion_25" },
              } },
            { name = "Amethrax", short = "Amethrax", image = "barrow_amethrax",
              legend = "A vázlaton: lila – Amethrax, bronz körök – a két tank háttal a falnak, bronz nyilak – a "
                  .. "csere, vörös nyíl – a Crystal Breaker lökése, nagy kristály szaggatott vörös körrel – ide ne "
                  .. "menjetek, fehér pöttyök – a raid, zöld – gyógyítók.",
              phases = {
                  { title = "Amethrax",
                    text = "Két tank. A tank háttal álljon a falnak, hogy a Crystal Breaker lökése ne repítse el. "
                        .. "A Crystal Breaker hátralök és nagyot sebez, egymás után háromszor jön: minden Crystal "
                        .. "Breaker után tankcsere. A bosst és a raidet tartsátok távol a nagy kristálytól.",
                    roles = {
                        TANK = "Hátad a falnak. Minden Crystal Breaker után csere: a másik tank azonnal vegye át, "
                            .. "háromszor egymás után.",
                        HEALER = "A Crystal Breaker nagyot üt: a tank a következő előtt legyen tele; a csere után "
                            .. "az új tankot gyógyítsd.",
                        DPS = "Maradj távol a nagy kristálytól, és ne állj a lökés útjába a boss előtt.",
                    } },
              },
              needs = {
                  { name = "Greater Stoneshield Potion", note = "tank", icon = I .. "INV_Potion_69" },
                  { name = "Flask of the Titans", note = "tank", icon = I .. "INV_Potion_62" },
                  { name = "Major Healing Potion", icon = I .. "INV_Potion_54" },
                  { name = "Major Mana Potion", note = "gyógyítók, casterek", icon = I .. "INV_Potion_76" },
              } },
            { name = "Del'lynar Songwood", short = "Del'lynar", locked = true },
            { name = "Ravus and Darlissa", short = "Ravus", locked = true },
            { name = "Sonya Darkhallow", short = "Sonya", locked = true },
        },
    },
}
T.TACTICS = TACTICS

local L = {
    none = "Még nincs taktika", noneHint = "Ehhez a raidhez a guild később tölti fel a taktikát és a bossokat.",
    needs = "Szükséges", bosses = "Bossok (%d)", bossLine = "Bossok: %s", open = "Taktika megnyitása",
    roles = { TANK = "Tank", HEALER = "Gyógyító", DPS = "DPS" }, info = "Infó / Taktika", main = "Taktikák",
    header = "%s · %s · %d fő", locked = "Zárt ajtó mögött – még nincs taktika",
}
T.L = L
local ROLE_ORDER = { "TANK", "HEALER", "DPS" }

-- the tactic of a raid id, or nil
function T.Get(raidId) return raidId and TACTICS[raidId] or nil end

---------------------------------------------------------------------------
-- The view: the sketch and Szükséges on the left, the phases (scrolling with the mouse wheel) on the right
---------------------------------------------------------------------------
local LEFT_W, IMG, NEED_H = 214, 206, 20
local BOSS_H, BOSS_GAP = 26, 4   -- 0.14.0: the boss row (a tactic with encounters), 8 px above the panels

local function BuildView(parent, name)
    local v = CreateFrame("Frame", nil, parent)
    v.none = ns.Font(v, "title", 18, C.bronze, "CENTER")
    v.none:SetPoint("CENTER", 0, 12)
    v.none:SetText(L.none)
    v.noneHint = ns.Font(v, "body", 13, C.muted, "CENTER")
    v.noneHint:SetPoint("TOP", v.none, "BOTTOM", 0, -8)
    v.noneHint:SetText(L.noneHint)

    -- 0.14.0: the boss buttons of a tactic with encounters (made as needed, placed by PlaceBosses)
    local row = CreateFrame("Frame", nil, v)
    row:SetPoint("TOPLEFT"); row:SetPoint("TOPRIGHT")
    row:SetHeight(BOSS_H)
    row:Hide()
    v.bossRow, v.bossButtons = row, {}

    local left = W.Panel(v)
    left:SetPoint("TOPLEFT"); left:SetPoint("BOTTOMLEFT")
    left:SetWidth(LEFT_W)
    if left.SetClipsChildren then left:SetClipsChildren(true) end
    v.left = left
    v.image = ns.Img(left, "onyxia_map", "ARTWORK")
    v.image:SetSize(IMG, IMG)
    v.image:SetPoint("TOP", 0, -4)
    -- a locked boss: a key where the sketch would be
    v.lock = W.Icon(left, 48, UI.ICONS.lock)
    v.lock:SetPoint("TOP", 0, -(IMG - 48) / 2)
    v.lock:SetAlpha(0.5)
    v.lock:Hide()
    v.needsTitle = ns.Font(left, "title", 14, C.bronze)
    v.needsTitle:SetPoint("TOPLEFT", 10, -IMG - 10)
    v.needsTitle:SetText(L.needs)
    v.needs = {}
    for i = 1, 8 do
        local row = CreateFrame("Frame", nil, left)
        row:SetHeight(NEED_H)
        row:SetPoint("TOPLEFT", 8, -IMG - 32 - (i - 1) * NEED_H)
        row:SetPoint("TOPRIGHT", -8, -IMG - 32 - (i - 1) * NEED_H)
        row.icon = W.Icon(row, NEED_H - 3, nil)
        row.icon:SetPoint("LEFT", 0, 0)
        row.text = ns.Font(row, "body", 11, C.text)
        row.text:SetPoint("LEFT", row.icon, "RIGHT", 5, 0)
        row.text:SetPoint("RIGHT", 0, 0)
        row:Hide()
        v.needs[i] = row
    end

    local right = W.Panel(v)
    right:SetPoint("TOPLEFT", left, "TOPRIGHT", 10, 0)
    right:SetPoint("BOTTOMRIGHT")
    v.right = right
    local scroll = CreateFrame("ScrollFrame", name and (name .. "Scroll") or nil, right)
    scroll:SetPoint("TOPLEFT", 12, -10)
    scroll:SetPoint("BOTTOMRIGHT", -10, 10)
    local child = CreateFrame("Frame", nil, scroll)
    child:SetSize(300, 10)
    scroll:SetScrollChild(child)
    v.scroll, v.child, v.lines, v.used = scroll, child, {}, {}

    -- one line of the text: kind = note | head | text | role | legend
    local STYLE = {
        note = { "bold", 12, C.loot, 6 }, bosses = { "bold", 13, C.goldSoft, 6 }, legend = { "body", 11, C.muted, 12 },
        head = { "title", 16, C.bronze, 4 }, text = { "body", 13, C.text, 6 }, role = { "body", 12, C.sub, 4 },
    }
    function v:Line(i, kind, text)
        local fs = self.lines[i]
        if not fs then
            fs = ns.Font(child, "body", 13, C.text)
            fs:SetWordWrap(true)
            fs:SetJustifyV("TOP")
            self.lines[i] = fs
        end
        local st = STYLE[kind]
        ns.SetFontKind(fs, st[1], st[2])
        fs:SetTextColor(st[3][1], st[3][2], st[3][3])
        fs:SetText(text)
        fs.gap, fs.kind = st[4], kind
        fs:Show()
        return fs
    end

    function v:Reflow()
        local w = (tonumber(scroll:GetWidth()) or 0) - 6
        if w < 120 then w = 300 end
        child:SetWidth(w)
        local y = 0
        for _, fs in ipairs(self.used) do
            fs:ClearAllPoints()
            fs:SetPoint("TOPLEFT", child, "TOPLEFT", 0, -y)
            fs:SetWidth(w)
            y = y + (tonumber(fs:GetStringHeight()) or 14) + (fs.gap or 6)
        end
        child:SetHeight(math.max(1, y))
    end
    scroll:SetScript("OnSizeChanged", function() v:Reflow() end)

    -- the boss row: the buttons share the row's width, each its label's width and an equal part of what is left
    function v:PlaceBosses()
        local n = self.bossCount or 0
        if n == 0 then return end
        local widths, sum = {}, 0
        for i = 1, n do
            widths[i] = math.ceil(tonumber(self.bossButtons[i].label:GetStringWidth()) or 0)
            sum = sum + widths[i]
        end
        local avail = tonumber(row:GetWidth()) or 0
        local extra = math.floor((avail - sum - (n - 1) * BOSS_GAP) / n)
        if extra < 12 then extra = 12 end
        local x = 0
        for i = 1, n do
            local b = self.bossButtons[i]
            b:ClearAllPoints()
            b:SetPoint("TOPLEFT", row, "TOPLEFT", x, 0)
            b:SetWidth(widths[i] + extra)
            x = x + widths[i] + extra + BOSS_GAP
        end
    end
    row:SetScript("OnSizeChanged", function() v:PlaceBosses() end)

    function v:BossButton(i)
        local b = self.bossButtons[i]
        if b then return b end
        b = W.Button(row, "", 60, BOSS_H, name and (name .. "Boss" .. i) or nil)
        ns.SetFontKind(b.label, "bold", 12)
        b:SetScript("OnClick", function() v:ShowTactic(v.raid, i) end)
        self.bossButtons[i] = b
        return b
    end
    scroll:EnableMouseWheel(true)
    scroll:SetScript("OnMouseWheel", function(self, delta)
        local max = math.max(0, (tonumber(child:GetHeight()) or 0) - (tonumber(self:GetHeight()) or 0))
        local at = (tonumber(self:GetVerticalScroll()) or 0) - delta * 40
        self:SetVerticalScroll(math.max(0, math.min(max, at)))
    end)

    -- show the tactic of a raid id (or "Még nincs taktika"); boss: the index of one of its encounters to show (kept
    -- while the raid stays the same, the first one when it changes)
    function v:ShowTactic(raidId, boss)
        local t = T.Get(raidId)
        if raidId ~= self.raid then self.boss = 1 end
        if boss then self.boss = boss end
        self.raid, self.tactic = raidId, t
        self.none:SetShown(t == nil)
        self.noneHint:SetShown(t == nil)
        self.left:SetShown(t ~= nil)
        self.right:SetShown(t ~= nil)
        for _, fs in ipairs(self.lines) do fs:Hide() end
        self.used = {}
        local list = t and t.encounters
        local n = list and #list or 0
        if n > 0 and (self.boss or 0) > n then self.boss = 1 end
        for i = 1, math.max(n, #self.bossButtons) do
            if i <= n then
                local b, e = self:BossButton(i), list[i]
                b.boss = e.name
                b:SetLabel(e.short or e.name)
                b.tip = { e.name, e.locked and L.locked or nil }
                b:SetActive(i == self.boss)
                b:SetAlpha(e.locked and 0.45 or 1)   -- behind the locked door: greyed out, still shows its name
                b:Show()
            else
                self.bossButtons[i]:Hide()
            end
        end
        self.bossCount = n
        self.bossRow:SetShown(n > 0)
        self.left:SetPoint("TOPLEFT", 0, n > 0 and -(BOSS_H + 8) or 0)
        self:PlaceBosses()
        if not t then return end
        -- what the sketch, Szükséges and the text show: the chosen encounter, or the tactic itself
        local e = n > 0 and list[self.boss] or t
        self.image:SetShown(not e.locked)
        self.lock:SetShown(e.locked and true or false)
        self.needsTitle:SetShown(not e.locked)
        if e.image then self.image:SetTexture(ns.TEX(e.image)) end
        for i, row in ipairs(self.needs) do
            local need = not e.locked and e.needs and e.needs[i]
            if need then
                row.icon:SetTexture(need.icon)
                row.text:SetText(need.note and (need.name .. " (" .. need.note .. ")") or need.name)
                row:Show()
            else
                row:Hide()
            end
        end
        local k = 0
        local function Add(kind, text)
            k = k + 1
            self.used[k] = self:Line(k, kind, text)
        end
        Add("note", t.source)
        -- the boss list in the text only without a boss row (Onyxia)
        if n == 0 and t.bosses and #t.bosses > 0 then
            Add("bosses", format(L.bossLine, table.concat(t.bosses, ", ")))
        end
        if e.locked then
            Add("head", e.name)
            Add("text", L.locked)
        end
        if e.legend then Add("legend", e.legend) end
        for _, ph in ipairs(e.phases or {}) do
            Add("head", ph.title)
            Add("text", ph.text)
            for _, role in ipairs(ROLE_ORDER) do
                if ph.roles and ph.roles[role] then
                    Add("role", ns.Hex(C.goldSoft) .. L.roles[role] .. ":|r " .. ph.roles[role])
                end
            end
        end
        self:Reflow()
        scroll:SetVerticalScroll(0)
    end
    return v
end
T.BuildView = BuildView

-- the visible text of a view, line by line (the checks read it)
function T.Text(view)
    local out = {}
    for i, fs in ipairs(view.used or {}) do out[i] = fs:GetText() end
    return out
end

---------------------------------------------------------------------------
-- An event's Infó / Taktika tab
---------------------------------------------------------------------------
local function BuildInfo(panel)
    panel.head = ns.Font(panel, "bold", 13, C.sub)
    panel.head:SetPoint("TOPLEFT", 4, -2)
    panel.head:SetPoint("RIGHT", -4, 0)
    panel.view = BuildView(panel, "KodoTimesRaidInfoTactics")
    panel.view:SetPoint("TOPLEFT", 0, -22)
    panel.view:SetPoint("BOTTOMRIGHT")
end

local function ShowInfo(panel, ev)
    local r = ns.RaidCatalog.Get(ev.data.raid) or {}
    panel.head:SetText(format(L.header, r.name or "?", r.zone or "?", tonumber(ev.data.size) or 0))
    panel.view:ShowTactic(ev.data.raid)
end

UI.RegisterTab("event", { id = "info", label = L.info, order = 50, icon = UI.ICONS.tactics, build = BuildInfo,
    show = ShowInfo })

---------------------------------------------------------------------------
-- The Taktikák main tab: a raid of the catalogue (the selected event's at first) and its tactic
---------------------------------------------------------------------------
local function BuildMain(panel)
    panel.buttons = {}
    -- 0.15.0: the raids only (the battlegrounds have no tactics, and six buttons would not fit)
    for i, r in ipairs(ns.RaidCatalog.List("raid")) do
        local b = W.Button(panel, r.name, 170, 30, "KodoTimesRaidTacticsRaid_" .. r.id)
        b:SetPoint("TOPLEFT", (i - 1) * 178, 0)
        b.icon = W.Icon(b.face, 20, r.icon)
        b.icon:SetPoint("LEFT", 6, 0)
        b.label:ClearAllPoints()
        b.label:SetPoint("LEFT", b.icon, "RIGHT", 6, 0)
        b:SetScript("OnClick", function()
            panel.raid = r.id
            UI.Refresh()
        end)
        panel.buttons[r.id] = b
    end
    panel.view = BuildView(panel, "KodoTimesRaidTacticsMain")
    panel.view:SetPoint("TOPLEFT", 0, -40)
    panel.view:SetPoint("BOTTOMRIGHT")
end

local function ShowMain(panel)
    if not panel.raid then
        local ev = UI.SelectedEvent()
        panel.raid = ev and panel.buttons[ev.data.raid] and ev.data.raid or "onyxia"
    end
    for id, b in pairs(panel.buttons) do b:SetActive(id == panel.raid) end
    panel.view:ShowTactic(panel.raid)
end

UI.RegisterTab("main", { id = "tactics", label = L.main, order = 30, icon = UI.ICONS.tactics, build = BuildMain,
    show = ShowMain })

---------------------------------------------------------------------------
-- Áttekintés: "Taktika megnyitása" and "Bossok (N)" in the Raid infó block, both open Infó / Taktika
---------------------------------------------------------------------------
-- 0.12.1: on Raid infó's bottom line with their icons (the line above is RaidUI's zone / size / bosses); both greyed
-- out with a "Hamarosan" tooltip while Infó / Taktika is a placeholder (a later file registering it with soon = true)
UI.AddOverviewHook({
    build = function(panel)
        local info = panel.info
        local function Open(self) if not self.soon then UI.ShowEventTab("info") end end
        local bosses = W.Button(info, format(L.bosses, 0), 104, 24, "KodoTimesRaidBosses", nil, UI.ICONS.bosses)
        bosses:SetPoint("BOTTOMRIGHT", -12, 10)
        bosses:SetScript("OnClick", Open)
        local open = W.Button(info, L.open, 136, 24, "KodoTimesRaidTacticsOpen", nil, UI.ICONS.tactics)
        open:SetPoint("BOTTOMLEFT", 12, 10)
        open:SetPoint("RIGHT", bosses, "LEFT", -6, 0)
        open:SetScript("OnClick", Open)
        info.tacticsButton, info.bossButton = open, bosses
    end,
    show = function(panel, ev)
        local r = ns.RaidCatalog.Get(ev.data.raid) or {}
        local t = T.Get(ev.data.raid)
        local b = panel.info.bossButton
        b:SetLabel(format(L.bosses, tonumber(r.bosses) or 0))
        local ready = UI.TabReady("event", "info")
        W.SetSoon(panel.info.tacticsButton, not ready)
        W.SetSoon(b, not ready)
        -- only a raid whose bosses are written down (Onyxia's Lair for now)
        local active = t ~= nil and t.bosses ~= nil and #t.bosses > 0
        if ready and not active then
            b:Disable()
            b:SetAlpha(0.45)
        end
    end,
})
