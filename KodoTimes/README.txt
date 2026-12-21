Kodo Times 0.17.1 - WoW Forever (Interface 16001)
Vicces felugró hírek a haverokról. Mindenkinek fel kell raknia, aki látni / küldeni akar.

TELEPÍTÉS
  A ZIP-ben egyetlen mappa van: a "KodoTimes" mappát másold az Interface\AddOns mappába, majd indítsd újra a klienst.
  Kipróbálás egyedül: /kodo test   (a régi /mpal és /pals parancs is működik)

FRISSÍTÉS A RÉGI VERZIÓRÓL (MotevePals 0.9.x -> KodoTimes)
  1. Töröld a régi "MotevePals" mappát az Interface\AddOns mappából, és másold be helyette a "KodoTimes" mappát.
  2. Lépj ki teljesen a játékból és indítsd újra a klienst (a /reload nem elég).
  A régi beállítások nem jönnek át: a Kodo Times alapértékekkel indul (a felugró ablak helye, mérete, a hangerő
  újra beállítandó), és minden karakternél egyszer feljön az üdvözlőablak.
  Ha a régi, teljes addon is fut mellette, a Kodo Times csendben marad és figyelmeztet a chatben
  (különben minden hír kétszer jönne): töröld a régi MotevePals mappát, és indítsd újra a játékot.
  A régi és az új verziót használó haverok továbbra is látják egymás híreit és helyét a térképen.

HOGY NÉZ KI
  Díszes WoW-szalag hírtípusonként saját háttérrel (zászló, táj, medál): balra a szereplő
  class-portréja aranygyűrűben (halálnál vöröses-szürke; craftnál/lootnál az item ikonja),
  középen "KODO TIMES - RENDKÍVÜLI KIADÁS", a színes címsor és a beszólás, jobbra a
  lüktető medál (szint, RIP, skillpont, KÉK, EPIC, LOOT). Felülről esik be, kb. 6,5 mp-ig látszik.
  A hátterek a Textures\toast_*.tga fájlok (a megadott terv alapján).

MIRŐL SZÓL
  - Szintlépés, csak 5 szintenként (5, 10, 15 ... 55) és 60-nál (kerek szintnél és 60-nál külön szövegek)
  - Halál (melyik zónában)
  - Szakma-mérföldkő: 50, 75, 100, 125 ... pontnál (csak szakmák, a fegyverskillek nem)
  - Kék vagy epic craft ("You create: ...")
  - Epic loot
  Minden eseményhez sok szöveg van, véletlenszerűen választ (kétszer egymás után nem ugyanazt).
  Hírtípusonként kikapcsolható, mi jelenjen meg nálad: Beállítások > AddOns > Kodo Times, "Milyen híreket lássak"
  (Szintlépés - a kerek és a 60-as szint is -, Halál - a legendás halálhír is -, Szakma, Kék craft, Epic craft,
  Epic loot). Ez csak a nálad megjelenő híreket szűri (felugró ablak, chatsor, hang): a haverok a te ilyen híreidet
  ugyanúgy megkapják. A kikapcsolt időben jött hírek visszakapcsolás után sem jönnek elő; a /kodo test mindig mindet mutatja.
  Ugyanitt a "Raid-beosztás" (0.12.0): a saját raidbeosztásod híre (lásd RAID MANAGEMENT, Beosztás hír).
  A szövegek a Lines.lua fájlban vannak: bátran írjátok át / bővítsétek.

CLASS-LEGENDÁK
  Halálnál nagyjából minden második alkalommal a halott classának "legendája" is beszól, pl.
  "SADISS, a paladinok istene büszke lenne rád." vagy "Chainsaw, a shamanok királya ...".
  Beállítva: Paladin = SADISS (a paladinok istene), Shaman = Chainsaw (a shamanok királya).
  Továbbiak a játékban:  /kodo legend warrior Grommash a warriorok atyja
  Lista:                 /kodo legend
  (Vagy a Lines.lua-ban a LEGENDS részben. Mindenkinél a saját beállítása számít.)

KIK KAPJÁK MEG
  A hír rejtett addon-üzenetként megy, kizárólag a guildnek (csapatnak, raidnek, barátlistának és
  suttogva soha). Guild nélkül az addon semmit nem küld. Fogadni is csak a guildtől fogad (0.12.2): suttogásból,
  csapatból vagy raidből jövő hír, PING és térképes hely nem jelenik meg, így guildön kívüli játékos nem tud nálad
  hírt, chatsort vagy pöttyöt előidézni. Csak az látja, akinek fent van az addon.

PARANCSOK (/kodo, régi formában /mpal is)
  /kodo                 állapot és súgó
  /kodo test            minta-hírek
  /kodo move            a felugró ablak mozgatása, a sarkánál (vagy görgővel) méretezés (újra /kodo move vagy a beállítások bezárása = kész)
  /kodo legend <class> <név> <cím>   class-legenda beállítása halálhírekhez
  /kodo sound           hang ki / be
  /kodo volume <0-100>  az addon saját hangjainak hangereje százalékban (alias: /kodo hangero)
  /kodo chat            a hírek a chatbe is ki / be (a névre kattintva suttoghatsz neki)
  /kodo self            a saját híreid is felugranak ki / be
  /kodo guild           a guildnek küldés ki / be (ez az egyetlen út: kikapcsolva semmi nem megy ki)
  /kodo raid            a Raid Management ablak ki / be (a minimap gomb is ezt teszi; csak guildtagoknak)
  /kodo raidhir         raidben / BG-n / arénában is menjenek a hírek (alap: nem)
  /kodo on | off        az egész ki / be

RAID MANAGEMENT (0.11.0)
  Magyar nyelvű raidszervező ablak: /kodo raid vagy a minimap gomb (kodo-ikon) nyitja és zárja. Mozgatható (a fejlécénél
  fogva), a jobb alsó sarkánál átméretezhető (0.13.1: ott egy jobbra lefelé mutató bronz nyíl, rámutatva arany);
  a helye, a mérete és a minimap gomb helye megmarad.
  Csak guildtagoknak (0.12.2): guild nélkül nincs minimap gomb, a /kodo raid csak kiírja, hogy lépj be egy guildbe.
  Guildbe lépéskor a gomb újratöltés nélkül megjelenik, kilépéskor eltűnik és a nyitott ablak bezárul.
  Horda-stílusú (0.11.4): sötét üveg, bronz keretek és címek, vörös fény, vörös fő gombok (Új raid esemény,
  Publikálás) és aktív fő fülek; a fejlécben "Kodo Times", alatta "Guild Raid Manager".
  Ikonok a látványterv szerint (0.12.1, mind a játékkliens saját textúrája): a fejlécben kodo-portré és két vörös
  Horda-zászló, ikonos fő fülek (Raidek, Roster, Taktikák, Beállítások), arany aktív eseményfül, naptár- és
  emberek-ikon az esemény dátuma és létszáma előtt, ikonos Szerkesztés / Törlés, szerep-ikonok és pipa a Roster
  állapotban (pipa, ha a szerep célja megvan), egysoros ikonos Raid infó "Szükséges" sorral, Taktika megnyitása és
  Bossok (N) gomb, nyíl a lista-fejléceken, nagy zöld Jelentkezem. Az ablak legalább 880 x 680 (alapból 920 x 740).
  Anyag (0.13.0, az addon saját textúrái, a Textures mappa raid_* fájljai): felülről megvilágított, finoman szemcsés
  panelek, domború gombok és listasorok (rámutatva arany él és fény, lenyomva sötétebb, a felirat 1 px-lel lejjebb),
  besüllyesztett beviteli mezők, díszes bronz keret az ablakon és a megerősítő ablakon, hegyvonulat a fejléc mögött és
  erősebb vörös fény. Az elrendezés nem változott.
  - Raidek: bal oldalt a Közelgő raidek és a Korábbi raidek lenyitható listája (egyszerre az egyik van nyitva; a
    korábbiak a lemondott, a befejezett és a kezdésük után 6 órával még meg nem jelölt események), alatta a szinkron állapota, az utolsó sikeres szinkron ideje és
    az Újraszinkronizálás gomb. A Közelgő raidek napok szerint tagolva (0.14.1): minden nap előtt napfejléc
    ("Szerda, dec. 16."), alatta az aznapi raidek kezdés szerint; annyi raid látszik, amennyi a szinkron sora fölé fér
    (legfeljebb 9, magasabb ablakban több), a többit a "+ még N esemény" sor számolja. Jobb oldalt a kiválasztott esemény: státusz (Vázlat / Jelentkezés nyitva / Jelentkezés
    lezárva / Lemondva / Befejezve), határidő, Áttekintés (Roster állapot: a roster csapatai, roster nélkül a
    jelentkezők a role-célokhoz képest, létszám; Raid buff lefedettség, raid infó a Taktika megnyitása és Bossok (N)
    gombbal, rövid leírás, alul a jelentkezősáv), Jelentkezők (N), Roster (x/méret), Buffok és Infó / Taktika.
  - Eseményt csak officer hoz létre, szerkeszt és töröl. Amíg nincs rangbeállítás, ez csak a Guild Master (rank 0).
  - Beállítások fül: a guild rangjai jelölőnégyzettel. A Guild Master bejelöli, mely rangok officerek (a változás
    azonnal eljut minden guildtaghoz, és minden kliens csak a Guild Mastertől fogadja el); másnak csak olvasható.
    Mellette a szinkron állapota, az utolsó sikeres szinkron ideje és az Újraszinkronizálás gomb.
  - Officer-műveletek az eseményen: Lezárás (a jelentkezés lezárása), Újranyitás, Lemondás (megerősítés után) és
    Befejezés (befejezettnek jelölés). A lemondott és a befejezett esemény a Korábbi raidek közé kerül.
    Katalógus: Barrow Deeps (10), Hyjal Summit (20), Onyxia's Lair (40); a méret (10 / 20 / 40) kiválasztása betölti az
    alap role-célokat (tank / gyógyító / közelharci / távolsági: 10 fő 2/3/2/3, 20 fő 2/4/7/7, 40 fő 4/8/14/14).
    Battleground (0.15.0): az űrlap bal oszlopában a Raid / BG kapcsoló. BG-n a három gomb Warsong Gulch (10),
    Arathi Basin (15) és Darkspear Islands (15); Alterac Valley szándékosan nincs. A battleground kiválasztása beállítja
    a méretet ("15 fő" felirat a méretgombok helyén) és a saját role-céljait (WSG 0/3/4/3, AB és Darkspear 0/4/6/5);
    a Raidek száma és a Tank cél nem látszik (a Tank cél mindig 0, egy csapat). A jelentkezés, a beosztás és a
    beosztás hír ugyanúgy megy, mint a raidnél, csak 60-as karakterrel, és csak Gyógyító vagy DPS szereppel: a
    szerepválasztóban, az officer felvevő dobozában és a Roster fül szerepgombjai között nincs Tank, a guildtől érkező
    Tank jelentkezést minden kliens eldobja, a Roster állapotban és a role-összesítőben nincs Tank cella. A
    battleground eseménynél nincs Buffok fül és Raid buff lefedettség doboz (a Raid infó kitölti a szélességet), a
    Bossok gomb szürke, az Infó / Taktika "Még nincs taktika"; a Taktikák fő fül továbbra is csak a három raidet
    listázza. Ha egy jelentkezőkkel rendelkező raid eseményt battleground eseménnyé szerkesztenek, a meglévő Tank
    jelentkezések szürkén maradnak, és nem számítanak bele semmibe. A régebbi verzió a battleground eseményt nem látja.
    Az űrlapon a Kezdés és a Határidő alatt a Várható vége és az Invite időpont (0.11.3, ÉÉÉÉ.HH.NN ÓÓ:PP); új
    eseménynél magától a kezdés + 3 óra és a kezdés - 15 perc (a kezdést átírva követi, amíg kézzel át nem írod),
    szerkesztéskor az esemény sajátja. A várható vége a kezdés után, az invite legkésőbb a kezdéskor lehet. Az
    adatlap Raid infó dobozában "Invite: 19:45" és "Várható vége: 23:00" látszik (a 0.11.3 előtt mentett eseménynél
    nem, de az továbbra is érvényes, listázódik és szinkronizálódik).
    Hibás űrlap nem menthető (a hibás mező pirosan keretezve, alatta az ok). Mentés vázlatként: csak az officerek látják.
    Publikálás: "Jelentkezés nyitva", mindenki látja. Törlés megerősítés után.
  - Szinkron: rejtett addon-üzenet (KODORAID) csak a guildnek, a /kodo guild kapcsolótól és a raidhir-beállítástól
    függetlenül; a chatbe nem ír, sebességkorlátos, harc közben vár. Belépés után 10 mp-cel elkéri a guildtól a
    hiányzó eseményeket (törléseket is). Nagy guildnél a válasz percekig is jöhet: amíg érkezik, a szinkron fut.
    Ha 10 mp-ig semmi nem jön (senki nem válaszol), 2 perc alatt sem jön válasz, vagy a forrás küldés közben
    kilép (kb. 30 mp csend után): "Nincs elérhető adatforrás". Ha a hiányzó adat ezután mégis megérkezik,
    "Szinkron: naprakész" lesz.
    A saját mentésed (jelentkezés, visszavonás, officer-szerkesztés) a nagy szinkronforgalom előtt megy ki (0.16.2).
    A sok darabban érkező hosszú üzenetet a kliens addig rakja össze, amíg jönnek a darabjai (60 mp csend után
    dobja el). Az eseménye előtt érkező jelentkezést félreteszi, és az esemény megérkezésekor ugyanazokkal a
    szabályokkal bírálja el; ha az esemény a következő teljes szinkron végéig sem jön meg, eldobja.
    Ha két officer egyszerre szerkeszt, minden kliens ugyanazt a változatot tartja meg, és az eseményen "Ütközés"
    jelzés mutatja (a tooltipben az elvetett változat).
  - Jelentkezés (0.11.1): az Áttekintés alján Szerep (Tank / Gyógyító / DPS), Megjegyzés, és Jelentkezem / Talán /
    Nem jövök / Visszavonom. A név, a class és a szint magától kitöltődik. A határidőig bármikor módosítható (szerep,
    megjegyzés, státusz), és Visszavonom-mal visszavonható; játékosonként és eseményenként egy jelentkezés van.
    Határidő után vagy ha az esemény nem "Jelentkezés nyitva", a sáv szürke, és kiírja az okát ("Lejárt a határidő",
    "A jelentkezés lezárva"). Mindenki csak a saját nevében jelentkezhet (kivéve az officert, lásd lent); a más nevében
    küldött, vagy a határidő után keltezett jelentkezést minden kliens eldobja. A lezárás előtt leadott jelentkezést a később szinkronizáló kliens
    is megtartja (0.11.2). A méretnél több "Jön" is lehet; a rosterbe csak officer tesz be bárkit, a jelentkezés
    magától senkit nem tesz rá (a lejelentkezés viszont leveszi, lásd Roster).
    Teljes név (0.17.1): ha a játék csak a neved első részét adja meg (pl. "Szijas" a "Szijas Witchking" helyett), az
    addon a guild rosterből keresi ki a teljes neved, és azzal ment (jelentkezés, szavazat, officer-szerkesztés). Ha
    a guildben több tag neve is így kezdődik, a karakter azonosítója, vagy a rang, a szint, a class és az online
    állapot dönt; ha így sem derül ki, melyik vagy, semmi nem mentődik, és a sáv kiírja az okát.
    Csak 60-as karakter jelentkezhet (0.12.5): 60 alatt a sáv minden gombja, a szerepválasztó és a megjegyzés is
    szürke, és kiírja: "Csak 60-as karakter jelentkezhet." (lezárt eseménynél vagy a határidő után az az ok látszik).
    A már meglévő, 60 alatti jelentkezés a Jelentkezők fülön szürkén látszik, de nem számít bele a fül számába, a
    role-összesítőbe, az Áttekintés Roster állapotába és a buffokba. Ezt a karakter mostani szintje dönti el (a sajátodé
    a játékból, másé a guild rosterből), így aki eléri a 60-at, újrajelentkezés nélkül beleszámít. A Roster fülön az
    officer szinttől függetlenül bárkit beoszthat; a rosteren lévő játékos teljes értékű.
    Spec (0.12.6): a sáv második sorában, a Nem jövök után a Spec gomb a classod talent-specjeit listázza (pl.
    paladinnál Holy / Prot / Ret; 0.12.10 óta a raiderek angol rövidítéseivel), ikonnal. Minden jelentkezésnél külön választod: a gomb az adott
    eseményre leadott jelentkezésed specjével indul, enélkül "Spec: –". Nem kötelező: spec nélkül is lehet
    jelentkezni, visszavonni vagy nemet mondani.
  - Jelentkezők (N) fül: N a visszavonók nélküli jelentkezők száma, plusz (0.16.5) a Roster fülön jelentkezés nélkül
    felvett guildtagok (csapatban vagy Tartalékban); aki mindkettőben szerepel, egyszer számít. Felül a role-összesítő
    (Tank, Gyógyító, DPS a célokhoz képest, a DPS cél = közelharci + távolsági; a "Jön" és a "Talán" számít, a "Nem jön"
    és a visszavont nem), alatta a lista class-színű névvel, szinttel, szereppel, státusszal és megjegyzéssel
    (görgethető). A név előtt a választott spec ikonja (0.12.6; spec nélkül üres). A visszavonók (0.12.4) a lista alján,
    külön "Lejelentkezett" fejléc alatt állnak, a soruk végig szürke (a spec ikonja is).
    Jelentkezési sorrend (0.16.3): a lista első, "#" oszlopa a számító "Jön" és "Talán" jelentkezőket számozza
    (1, 2, 3...) abban a sorrendben, ahogy jelentkeztek; rámutatva a jelentkezés pontos ideje látszik. A "Nem jön", a
    visszavont és a 60 alatti jelentkezés nem kap számot. A megjegyzés, a szerep, a spec módosítása és a Jön / Talán
    váltás nem változtat a helyén; aki visszavonja vagy nemet mond, majd újra jelentkezik, a sor végére kerül. Akit
    az officer vesz fel, az a felvétel pillanatában jelentkezett. A "#" fejlécre kattintva a lista jelentkezési
    sorrendbe áll (a szám nélküli aktív jelentkezők utánuk, a "Lejelentkezett" blokk továbbra is alul), újra
    kattintva visszaáll a megszokott (státusz, szerep, név szerinti) sorrendre; ez csak helyi, nem mentődik. A
    0.16.3 előtt leadott (vagy régebbi verzióval módosított) jelentkezésnek nincs jelentkezési ideje: ott az utolsó
    mentés ideje számít, ezért a sorrend csak a 0.16.3-vel leadott jelentkezéseknél megbízható.
    Kinézet (0.12.8): a role-összesítőben minden szerep (és az Összesen) ikonnal, egyenletesen elosztva, vékony
    elválasztókkal; a lista fejlécében oszloponként ikon, a sorokban a név előtt a class ikonja (utána a spec ikonja),
    a szerep előtt a szerep ikonja, a "Jön" előtt pipa, a sorok csíkozva. Az officer felvevő doboza "Jelentkezés"
    címet kapott, a szerep- és státuszgombok szélesebbek és egyenlő közökkel állnak.
    Officer felvétele (0.12.3): az officer a fülön egy guildtag nevét beírva (kétrészes névnél elég az első rész),
    szerepet (Tank / Gyógyító / DPS) és státuszt (Jön / Talán / Nem jön) választva, Hozzáadás-sal felveszi vagy
    módosítja a tag jelentkezését (például aki chatben vagy Discordon szólt). A class és a szint a guild rosterből jön;
    minden kliens elfogadja, és a tag később a saját sávjáról módosíthatja. Nem guildtag nevére "... nem guildtag.",
    lezárt eseményen vagy a határidő után a mező szürke, és kiírja az okát.
    Névjavaslat (0.12.9): gépelés közben a Név mező alatt legördül a beírt szöveggel kezdődő nevű guildtagok listája
    (kétrészes névnél a második rész elejére is), class-színnel és szinttel; a kis- és nagybetű, az ékezetes nagybetű
    és a realm nem számít. Kattintva, vagy a le / fel nyíllal kijelölve és Enterrel (Tabbal) a név a mezőbe kerül, és
    megjelennek a class spec-ikonjai. Enter kijelölés nélkül a beírt nevet veszi fel, mint eddig. Esc, a mező
    kiürítése vagy elhagyása bezárja a listát.
    A szerepek mellett (0.12.6) a beírt guildtag classának spec-ikonjai (rámutatva a nevük): egyre kattintva az lesz a
    jelentkezés specje, újra kattintva egyik sem. Ha a tagnak már van jelentkezése, annak specje van kijelölve.
    Olvasatlan változások (0.12.7, csak officernek): ha valaki jelentkezik, visszavonja vagy státuszt vált (Jön / Talán /
    Nem jön), a Közelgő raidek során "+K" jelvény (a Beosztva / Tartalék mellett), a fül címe "Jelentkezők (N) · +K".
    K azoknak a játékosoknak a száma, akiknek a jelentkezése új, vagy más a státusza, mint amikor a fület utoljára
    megnyitottad; a csak szerep- vagy megjegyzéscsere nem számít, egy játékos több váltása is 1, és ha visszaállt a
    látott státuszára, 0. A saját jelentkezésed és amit te veszel fel a fülön, nem számít (más officeré igen). A
    Jelentkezők fül megnyitása nullázza, az esemény kiválasztása (Áttekintés) nem. Karakterenként megmarad
    (/reload után is); új karakteren és a guild első sikeres szinkronjáig a meglévő jelentkezések nem számítanak.
    Vázlatnál és elmúlt eseménynél nincs számláló; felugró hír, chatsor vagy hang sincs.
  - Roster (0.12.0): az esemény Roster (x/méret) fülén az officer összeállítja a csapatokat (méret / 5 csapat, egyenként
    legfeljebb 5 fő) és a tartalékot. Bal oldalt a még be nem osztott Jön / Talán jelentkezők; a Név mezőbe írva és
    Felvétel gombbal bármelyik guildtag felvehető, jelentkezés nélkül is (a nem guildtag nem); gépelés közben
    (0.12.9) a mező alatt a passzoló guildtagok listája, ahogy a Jelentkezők fülön: a választott név a mezőbe kerül, a
    Felvétel (vagy még egy Enter) veszi fel. A kijelölt játékos
    szerepe (Tank / Gyógyító / DPS) és csapata (1-8, Tartalék) gombbal állítható, Eltávolítás kiveszi; a változás csak
    a Mentés gombbal megy el a guildnek (Elvetés: vissza a mentetthez). Másnak a fül csak olvasható. A tag szerzőjű
    rostert minden kliens eldobja, a vázlat rosterét csak az officerek látják. A roster mentése magától senkit nem
    tesz csoportba; a 0.16.0 óta az officer a Roster fülről meghívhatja a csapatokat (lásd Meghívás).
    Lejelentkezés (0.15.1): ha egy beosztott (csapatban vagy tartalékban lévő) játékos a roster mentése után
    Visszavonom-ot vagy Nem jövök-et nyom, vagy egy officer a Jelentkezők fülön "Nem jön"-re állítja, minden
    0.15.1-es kliensen azonnal lekerül a csapatából, új roster-mentés nélkül. Nem számít bele a Roster állapotba, a
    "Roster (x/méret)" címbe, a Roster fő fül létszámába és a buffokba; nála nincs "Beosztva" jelvény, felirat és
    "RAIDBEOSZTÁS" hír sem (a lejelentkezésről nincs új felugró hír vagy chatsor, az officer a megszokott "+1"-et
    látja). A Roster fülön és a Roster fő fülön, a csapatok fölött "Lejelentkezett" blokk listázza mindenkinek: név,
    korábbi hely (pl. "2. csapat" vagy "Tartalék") és "Visszavonta" / "Nem jön". Ha újra jelentkezik (Jön / Talán),
    nem a régi helyére kerül vissza, hanem a be nem osztott jelentkezők közé (a blokkból is kikerül); az officer újra
    beoszthatja, és Mentés után újra beosztottként számít. Az officer következő Mentése (a Mentés ilyenkor
    változtatás nélkül is aktív) a lejelentkezetteket a mentett rosterből is kiveszi, és a blokk kiürül. Akit
    jelentkezés nélkül vettek fel a rosterre, arra ez nem vonatkozik. A régebbi verzió ezt nem tudja: ott a
    lejelentkezett a csapatában látszik, amíg egy 0.15.1-es officer nem ment.
    Meghívás (0.16.0, csak officereknek, aki eseményt is létrehozhat): a Roster fülön a csapatok alatt, a gombsor
    fölött "Invite" (a kijelölt játékost hívja meg) és "Mass invite" (a mentett roster csapatainak minden online tagját,
    aki még nincs a csoportban és ebben a munkamenetben nem kapott invite-ot; a tartalékot soha). Két raides eseményen
    a Mass invite helyett "A raid invite" és "B raid invite": mindegyik csak a saját raidje csapatait hívja. A két
    raidet két officer vezeti, mindegyik a saját csoportjába hív (ezt az addon nem ellenőrzi). Csoport nélkül
    legfeljebb 4 invite megy ki (egy party 5 fő); amint valaki belépett, és többen jönnek, mint amennyi egy partyba
    fér, a csoport egyszer raiddé alakul, és a többiek is invite-ot kapnak (0,2 mp-enként egy). A gombok szürkék, és
    rámutatva megmondják, miért: csoportban vagy, de nem te vagy a vezető vagy a segéd; a rosteren nem mentett
    változás van ("Mentsd el előbb a rostert": mindig a mentett, a guild által látott roster megy); nincs mentett
    roster (Mass invite); a játék nem engedi az addonnak a meghívást; nincs kit meghívni. Az Invite szürke tartalékos,
    offline, már bent lévő vagy rosteren nem lévő játékosnál. Az első invite után a csapatok sorai a szerep helyett a
    játékos állapotát mutatják: "Bent", "Invite elküldve", "Offline", vagy a játék elutasító rendszerüzenete szerint
    "Elutasította", "Más csoportban van", "Nem található", "Ignorál" (keskeny csapatdobozban rövidítve, rámutatva
    teljesen). Az állapot csak a te kliensedé, nem mentődik és nem szinkronizálódik; az addon nem ír a chatbe, a
    roster és a jelentkezések nem változnak. A meghívott név a roster neve (kétrészes névnél szóközzel).
  - Beosztás hír (0.12.0): ha egy közelgő, publikált raidnél bekerülsz egy csapatba, csapatot váltasz, tartalékba
    kerülsz vagy kikerülsz, "RAIDBEOSZTÁS" felugró hír jön (változatonként egyszer; múltbeli raidnél, vázlatnál, a
    Kodo Times kikapcsolva vagy a "Raid-beosztás" kapcsoló kikapcsolva nem). A Közelgő raidek során "Beosztva" (vagy
    "Tartalék") jelvény, a jelentkezősávban "Beosztva: 2. csapat · Tank" vagy "Tartalék" felirat.
  - Roster fő fül: a kiválasztott (kiválasztás nélkül a következő publikált) raid csapatai és tartaléka, csak olvasható.
  - Buffok (0.12.0): a Buffok fül és az Áttekintés "Raid buff lefedettség" blokkja a roster csapataiból, roster nélkül
    a Jön és Talán jelentkezőkből mutatja, mely raidbuffok vannak meg (Megvan), melyek talentfüggők (Valószínű; a
    Leader of the Pack csak DPS-szerepű druidától) és melyek hiányoznak (Hiányzik). A totemek és a blessingek a saját
    frakciódnál, a másikéi csak akkor látszanak, ha van, aki adja.
  - Két raid egy eseményen (0.12.11): a 10 és 20 fős esemény űrlapján a méret mellett "Raidek száma" (1 / 2; 40 főnél
    nincs, ott mindig 1). Két raidnél mindenki egyszer jelentkezik az eseményre, és az officer a Roster fülön osztja
    őket egy "A raid" és egy "B raid" csapataiba: mindkettőben annyi csapat van, amennyi a méretnek jár (10 fő: A1, A2,
    B1, B2; 20 fő: A1-A4, B1-B4), a Tartalék közös. A méret és a role-célok raidenként értendők: a fejlécben és a
    listában "10 fő × 2", a Roster fül címe "Roster (x/20)", a Jelentkezők összesítője és a Roster állapot a méret és a
    célok kétszereséhez mér. A beosztott tag a jelentkezősávban "Beosztva: B raid · 1. csapat · Tank" feliratot és
    ugyanígy szóló hírt kap; az A-ból B-be rakás csapatváltás-hír. A Buffok fül és a Raid buff lefedettség roster
    esetén raidenként külön mutatja a buffokat (amit csak az A raidben ad valaki, az a B raidben Hiányzik); roster
    nélkül egy lista marad a jelentkezőkből. FONTOS: két raidet csak akkor használjatok, ha minden officer és tag
    0.12.11-re frissített. A régebbi verzió csak az egy raid csapatait ismeri: az ilyen rostert (B raidbe osztott
    játékossal) eldobja, így nála a roster és a beosztás hír nem jelenik meg, egy régebbi officer pedig nem tudja menteni.
  - Taktika (0.12.0): az Infó / Taktika fül és a Taktikák fő fül. Onyxia's Lair: a három fázis szerepenkénti
    teendőkkel, a Szükséges lista és saját rajzolású vázlat a teremről ("Classic alapján, WoW Forever-ben eltérhet").
    Barrow Deeps (0.14.0, Winterspring, 8 boss): a vázlat és a szöveg fölött bossonként egy gomb (Chillhowl, Elder
    Tangleclaw, Khalith the Dreadspinner, Well of Sorrow, Amethrax, Del'lynar Songwood, Ravus and Darlissa, Sonya
    Darkhallow). Az öt nyitott boss saját vázlattal, Szükséges listával, leírással és Tank / Gyógyító / DPS
    teendőkkel; a zárt börtönajtó mögötti utolsó három szürke: "Zárt ajtó mögött – még nincs taktika". A szöveg a
    guild jegyzetei és nyilvános leírások alapján a december 10-i nerf utáni WoW Forevert írja le.
    A Hyjal Summit taktikája és bossnevei még üresek: "Még nincs taktika".
  - Szavazások (0.17.0): új fő fül a Beállítások után (ikonja egy pipa). Az officer (aki eseményt is kiírhat) a
    "+ Új szavazás" gombbal szavazást ír ki: cím, kérdés, 2–10 válasz (hozzáadás és törlés), típus (Egy válasz vagy Több
    válasz) és lejárat (ÉÉÉÉ.HH.NN ÓÓ:PP, a jövőben). Bal oldalt az Aktív szavazások (a legközelebbi lejárat felül) és a
    Lezárt szavazások (a legutóbb lezárult felül), mindkettő külön összecsukható; ha több van, mint amennyi kifér, a
    "+ még N szavazás" sorra kattintva lapoz (az utolsó oldalról vissza az elejére), egérgörgővel egyesével. Jobbra a kiválasztott szavazás: cím,
    kérdés, a szavazók száma, a lejárat a hátralévő idővel, Aktív / Lezárva jelvény; a válaszok sávval, szavazatszámmal
    és százalékkal (a szavazók számához képest, így több válasznál az összeg 100% fölé mehet); alatta a Részletek
    (Létrehozta, Létrehozva, Típus, Láthatóság: Guild tagok) és a Szavazatok (N) lista (class-ikon, név, választás,
    idő). Egy válasznál választógomb, több válasznál jelölőnégyzet; a "Szavazat leadása" után "Leadtad a szavazatod: ..."
    és "Szavazat módosítása" a lejáratig. A lejárt szavazás magától a Lezártak közé kerül (nem ír új rekordot), az
    officer előbb is lezárhatja (Lezárás) vagy törölheti (Törlés), mindkettő megerősítés után. Szerkesztéskor, ha már
    érkezett szavazat, csak a cím, a kérdés és a lejárat módosítható, a válaszok és a típus nem. Tagnak nincs Új
    szavazás, Szerkesztés, Lezárás és Törlés gomb, és a tőle érkező szavazás-rekordot minden kliens eldobja; szavazatot
    csak a saját nevében, a lejárat és a lezárás előtt adhat le (a lezárás előtt leadott, később érkező szavazat
    megmarad). A szavazás és a szavazatok ugyanazon a guild-szinkronon terjednek, mint a jelentkezések.
  - Az adatok guildenként és realmenként külön mentődnek (KodoTimesDB.raid).

KÉZI TESZTEK A JÁTÉKBAN (Raid Management)
  GM (Guild Master, rank 0):
    1. /kodo raid: megnyílik az ablak; újra /kodo raid: bezárul. A /kodo raidhir továbbra is a hírek kapcsolója.
    2. Minimap gomb: kattintásra nyit / zár; húzva körbe mozog. Az ablakot elhúzni és a sarkánál átméretezni, /reload:
       az ablak és a gomb ugyanott, ugyanakkora.
    3. Új raid esemény: Hyjal Summit, majd 40 fő -> a role-célok 4/8/14/14. A tankot 20-ra írni és Publikálás: a
       Role-célok piros, nem mentődik. A határidőt a kezdés utánra tenni: a Határidő piros. Javítás után Mentés
       vázlatként: a listában megjelenik, "Vázlat" pirula.
    4. Szerkesztés -> Publikálás: "Jelentkezés nyitva". Törlés -> Mégse: marad; Törlés -> Törlés: eltűnik.
    5. A Roster, Buffok, Taktikák és Infó / Taktika gomb használható (0.12.0 óta nem "Hamarosan").
    6. A guild chatben semmi nem jelenik meg a szinkron miatt.
  Member (nem GM guildtag, egy másik gépen / karakterrel):
    1. Nincs Új raid esemény gomb, és az eseményen nincs Szerkesztés / Törlés.
    2. A GM vázlata nem jelenik meg; a publikálás után néhány mp-en belül megjelenik "Jelentkezés nyitva" státusszal.
    3. Kilépni, közben a GM létrehoz egy eseményt és töröl egy másikat; belépés után kb. 15 mp-en belül az új esemény
       látszik, a törölt nem, és a bal alsó sarokban az utolsó sikeres szinkron ideje frissült.
    4. Egyedül online (senki más nincs fent az addonnal): kb. 10 mp után "Nincs elérhető adatforrás";
       az Újraszinkronizálás gomb újra próbálja. Ha más is online (sok eseménnyel és jelentkezéssel), belépés után
       legfeljebb kb. 2 percen belül "Szinkron: naprakész", közben nem jelenik meg a "Nincs elérhető adatforrás",
       és az utolsó sikeres szinkron ideje a belépés idejére frissül.
    5. A GM törli az eseményt, amíg a Member online: nála is eltűnik.
    6. Közvetlenül egy belépő guildtag szinkronja közben jelentkezni egy eseményre (0.16.2): egy másik officer
       Jelentkezők fülén 10 mp-en belül megjelenik, harcon kívül.
  Member jelentkezés (a GM publikált egy eseményt, a határidő még előttünk van):
    1. Az esemény Áttekintés fülén alul: "Még nem jelentkeztél.", a Visszavonom szürke. Szerep: Gyógyító, megjegyzés
       beírása, Jelentkezem: "Jelentkezésed: Jön · Gyógyító"; a GM-nél a Jelentkezők (1) fülön a név class-színnel,
       Gyógyító, Jön és a megjegyzés látszik, a role-összesítőben és a Roster állapotban a Gyógyító 1 / 4.
    2. Szerep: DPS, más megjegyzés, Talán: a GM-nél ugyanaz a sor frissül (nem lesz második), "Talán", DPS.
       Nem jövök: a sor "Nem jön", a role-összesítőből kikerül, a fül címe marad (1).
    3. Visszavonom: "Visszavonta", a fül címe Jelentkezők (0); a GM listájában a sor a "Lejelentkezett" fejléc alá
       kerül, és végig szürke (név, szint, szerep, státusz, megjegyzés). Jelentkezem: újra "Jön", a fejléc eltűnik, a
       név újra class-színű.
    4. A GM szerkesztésben a határidőt a mostani idő utánra, pár perccel későbbre teszi, és megvárjuk (az ablakot újra
       megnyitva vagy másik eseményre és vissza kattintva): a sáv szürke, "Lejárt a határidő",
       a gombok nem csinálnak semmit; a GM-nél a jelentkezés változatlan.
    5. A GM vázlatán (csak neki látszik) a sáv szürke: "A jelentkezés lezárva".
  60 alatti karakter (0.12.5; a GM és egy 59-es guildtag két gépen, a GM publikált egy eseményt):
    1. Az 59-es karakternél az esemény Áttekintés fülén a jelentkezősáv minden gombja (Jelentkezem, Talán, Nem jövök,
       Visszavonom), a Szerep gomb és a Megjegyzés mező szürke, nem csinál semmit, és a sáv kiírja: "Csak 60-as
       karakter jelentkezhet." A GM-nél a Jelentkezők fülön nem jelenik meg új sor.
    2. Ha az 59-es karakter még egy régebbi verzióval jelentkezett: a GM-nél a sora szürke (név, szint, szerep, státusz,
       megjegyzés), a Szint oszlopban a mostani szintje, és sem a Jelentkezők (N) szám, sem a role-összesítő, sem a
       Roster állapot, sem a Raid buff lefedettség nem számolja.
    3. A GM a Roster fülön a Név mezőbe beírja az 59-es karaktert, Felvétel, Tank, 1. csapat, Mentés: a Roster állapotban
       a Tank 1 / ..., mint bárki másnál.
    4. Ha az 59-es karakter eléri a 60-at: a guild roster frissülése után (az ablakot újra megnyitva) a GM-nél a sora
       színes, a Szint 60, és újrajelentkezés nélkül beleszámít; nála a sáv újra használható.
  Spec választása (0.12.6; GM és egy Member két gépen, a GM publikált egy eseményt):
    1. A Member Áttekintés sávján a Spec gomb: "Spec: –". Rákattintva a classa három specje jön fel ikonnal (pl.
       mage-nél Arcane, Fire, Frost); a Szerep gombra kattintva ez a lista bezárul. Frost: a gombon "Frost" és az ikonja.
    2. Jelentkezem: a GM-nél a Jelentkezők fülön a Member neve előtt a Frost ikonja. Egy másik eseményre kattintva a
       sávon "Spec: –", vissza erre: újra "Frost".
    3. Fire, Talán: a GM listájában az ikon Fire-ra vált. Visszavonom: a sor a "Lejelentkezett" alatt, az ikon szürke.
    4. A GM a Jelentkezők fülön beír egy warrior guildtagot: a szerepek mellett megjelenik három ikon (rámutatva
       Arms, Fury, Prot). Prot, Tank, Jön, Hozzáadás: a listában a neve előtt a Prot ikonja; a Név
       mező kiürül, az ikonok eltűnnek. A nevet újra beírva a Prot van kijelölve.
    5. Egy spec nélküli jelentkezés (régebbi verzióval leadott is) ugyanúgy látszik, csak ikon nélkül.
  Officer felvesz egy jelentkezőt (0.12.3; GM és egy Member két gépen, a Member még nem jelentkezett):
    1. A Member gépén a Jelentkezők fülön nincs Név mező és Hozzáadás gomb.
    2. A GM a Jelentkezők fülön a Név mezőbe egy nem létező nevet ír, Hozzáadás: "... nem guildtag.", semmi nem változik.
    3. A GM beírja a Member nevét, Tank, Talán, Hozzáadás: "Mentve: <név> · Talán · Tank", a Név mező kiürül, a
       listában a név class-színnel és szinttel, a role-összesítőben a Tank 1 / ..., a fül címe Jelentkezők (1). Pár
       mp-en belül a Member gépén is így látszik, és az Áttekintés sávja: "Jelentkezésed: Talán · Tank".
    4. A Member a saját sávján Nem jövök: a GM-nél a sor "Nem jön" lesz (nem lesz második sor).
    5. A GM Lezárás után a Jelentkezők fülön: a Név mező és a gombok szürkék, "A jelentkezés lezárva".
  Jelentkezési sorrend, "#" oszlop (0.16.3; a GM és legalább két Member külön gépen, mind 0.16.3-vel, egy friss
  publikált eseményen még senki nem jelentkezett):
    1. Az első Member Jelentkezem, pár mp múlva a második Talán, majd a GM a Jelentkezők fülön Hozzáadás-sal felvesz egy
       harmadik guildtagot (Jön): a GM-nél és mindkét Membernél pár mp-en belül a "#" oszlopban 1, 2, 3 ebben a
       sorrendben. A számra mutatva "1. jelentkező" és a jelentkezés ideje (pl. "Szo, dec. 6. 20:15").
    2. Az első Member módosítja a megjegyzését, a szerepét, a specjét, majd Talán és vissza Jön: a száma mindvégig 1.
    3. Az első Member Visszavonom: a sora a "Lejelentkezett" alá kerül szám nélkül, a többiek 1, 2. Jelentkezem: 3.
       Egy Member Nem jövök: nincs száma, a többieké egymás után következik.
    4. A "#" fejlécre kattintva a lista a számok sorrendjében áll (a "#" aranyabb), a "Nem jön" sorok utánuk, a
       "Lejelentkezett" blokk alul; újra kattintva visszaáll a megszokott sorrend. A másik gépen a sorrend nem változik.
  Olvasatlan jelentkezések (0.12.7; a GM és két Member két gépen, a GM publikált egy eseményt, egy Member jelentkezett,
  és a szinkron már lefutott):
    1. A GM megnyitja az esemény Jelentkezők fülét, majd visszamegy az Áttekintésre: a sorban nincs jelvény.
    2. A másik Member Jelentkezem: pár mp-en belül a GM-nél a Közelgő raidek során "+1", a fül címe
       "Jelentkezők (2) · +1". Felugró hír és chatsor nincs. A Memberek gépén se jelvény, se "· +1".
    3. A GM az eseményre kattint (Áttekintés): a "+1" marad. Megnyitja a Jelentkezők fület: a sorból és a fül címéből
       is eltűnik.
    4. Az egyik Member csak a szerepét vagy a megjegyzését módosítja: nincs jelvény. Talán, majd Nem jövök, mielőtt a GM
       megnézné: "+1" (nem "+2"); Visszavonom után is "+1"; vissza Jön-re (amit a GM látott): eltűnik.
    5. A GM saját jelentkezése, és amit a Jelentkezők fülön a Hozzáadás-sal másnak rögzít: nincs jelvény.
    6. Ha a GM egy rosteren is szerepel: a Beosztva / Tartalék jelvény és a "+1" egymás mellett látszik.
    7. /reload után a nullázott esemény jelvény nélkül marad; a következő változás után "+1".
    8. Vázlaton és befejezett (Korábbi raidek) eseményen nincs jelvény, a fül címe csak "Jelentkezők (N)".
  Névjavaslat (0.12.9; GM, egy publikált esemény, a guildben legalább két hasonló kezdetű név):
    1. A Jelentkezők fülön a Név mezőbe 2-3 betű: a mező alatt a passzoló guildtagok listája class-színnel és
       szinttel, minden leütésre frissül; egy kitalált névre eltűnik.
    2. Le nyíl kétszer, fel nyíl egyszer, Enter: az első név a mezőben, a lista bezárul, a szerepek mellett a classa
       spec-ikonjai; még nem jött létre jelentkezés. Hozzáadás: "Mentve: <név> · ...".
    3. Újra néhány betű, egy névre kattintva: ugyanígy. Néhány betű, Esc: a lista bezárul, a szöveg marad; a mezőt
       kiürítve vagy máshová kattintva is bezárul.
    4. A Roster fülön a Név mezőbe néhány betű: ugyanilyen lista (legfeljebb 4 sor); a választott név a mezőben,
       Felvétel: a Tartalékba kerül. Egy ékezetes nevű tag kisbetűvel is megtalálható (pl. "ád" -> Ádám).
    5. Lezárás után a Jelentkezők fülön nincs lista (a mező szürke); a Member gépén nincs Név mező.
  Az esemény fejléce és a kinézet (0.12.8; GM, alapméretű ablak, egy publikált 10 fős esemény néhány jelentkezővel):
    1. Raidek fül, az esemény kiválasztva: a dátum és a "10 fő" teljesen olvasható, a Lezárás (kulcs ikonnal), a
       Lemondás és a Befejezés tőlük jobbra, egy sorban áll, semmit nem takar. Az ablakot keskenyebbre húzva sem
       takarnak: ha nem férnek el, a fejléc magasabb lesz, és a gombsor a dátum alá kerül.
    2. Az esemény fülei (Áttekintés, Jelentkezők, Roster, Buffok, Infó / Taktika) ikonnal, a sor teljes szélességében.
    3. Jelentkezők fül: a role-összesítő Tank / Gyógyító / DPS / Összesen ikonnal és elválasztókkal; alatta a
       "Jelentkezés" doboz; a listában fejlécikonok, class ikon a név előtt, szerepikon, pipa a "Jön" előtt, csíkos
       sorok. Egy hosszú nevű esemény címe "..."-tal rövidül, nem lóg a Szerkesztés / Törlés gombra.
    4. Bal lent: szinkron után zöld pipa a "Szinkron: naprakész" előtt, az Újraszinkronizálás gombon frissítés ikon.
    5. Roster, Taktikák, Beállítások és az Új raid esemény űrlap: semmi nem lóg ki és nem takar mást (a Roster fülön a
       Mentés gomb nem ér az átméretező sarokra, az űrlapon a dátum-minta és az "összesen" az ablakon belül van).
  GM és Officer (rangbeállítás és az esemény életútja, 0.11.2; egy GM és egy rank 1-es tag két gépen):
    1. Beállítások fül a rank 1-es tagnál: a rangok listája szürke, nem kattintható, alatta "Csak a Guild Master
       módosíthatja". Nincs Új raid esemény gomb.
    2. A GM a Beállítások fülön bejelöli a rank 1-et: pár mp-en belül a rank 1-es tagnál is bejelölve látszik, és
       megjelenik nála az Új raid esemény gomb, az eseményen a Szerkesztés / Törlés és a Lezárás / Lemondás / Befejezés.
       A Beállítások fülön a szinkron állapota és az utolsó sikeres szinkron ideje látszik; az Újraszinkronizálás
       gomb újra lekéri az adatokat.
    3. Az officer egy publikált eseményen Lezárás: a státusz "Jelentkezés lezárva" mindkét gépen, a jelentkezősáv
       tiltott, és kiírja az okát. Újranyitás: "Jelentkezés nyitva", a sáv újra használható.
    4. Lemondás -> Mégse: nem változik; Lemondás -> Lemondás: "Lemondva", az esemény eltűnik a Közelgő raidek közül,
       és a Korábbi raidek lenyitásakor ott van. Egy másik eseményen Befejezés: "Befejezve", szintén a Korábbi raidek
       között. Egy Member gépén ugyanígy látszik, és nála nincs egyik gomb sem.
    5. A GM kiveszi a rank 1 pipáját: a rank 1-es tagnál eltűnnek az officer-gombok.
  Várható vége és invite (0.11.3; GM és egy Member két gépen):
    1. Új raid esemény: a Várható vége a kezdés + 3 óra, az Invite időpont a kezdés - 15 perc. A kezdést egy nappal
       későbbre írva mindkettő vele mozdul.
    2. A Várható vége = a kezdés: Publikálás -> a Várható vége piros, nem mentődik. Az invite a kezdés után 5 perccel:
       az Invite időpont piros. Javítva (pl. 19:45 és 23:30) Publikálás: a Raid infóban "Invite: 19:45" és
       "Várható vége: 23:30", a Membernél is.
    3. Szerkesztés: a két mező az esemény idejével töltődik ki; a végét átírva és mentve a Membernél is frissül.
    4. Egy 0.11.2-vel mentett esemény frissítés után is a listában van, megnyitható (a Raid infóban nincs invite /
       vége sor), és szerkesztéskor a két mező az alapértékkel töltődik ki.
  Kinézet (0.11.4):
    1. /kodo raid: sötét, vöröses-fekete ablak bronz kerettel és halvány vörös fénnyel; fejlécben "Kodo Times", alatta
       "Guild Raid Manager". Az aktív fő fül (Raidek) vörös (az aktív eseményfül 0.12.1 óta arany), az Új raid esemény
       és a Publikálás gomb vörös, a panelcímek (Roster állapot, Rövid leírás, Raid infó, Officer-rangok) bronz színűek.
       Sehol nincs lila vagy kék fény.
    2. /kodo test, a térkép és a beállítópanel (Beállítások > AddOns > Kodo Times) színei nem változtak.
  Roster, beosztás hír, buffok, taktika (0.12.0; frissítés után a klienst teljesen újra kell indítani):
    1. GM: egy publikált esemény Roster fülén a Member jelentkezése bal oldalt; rákattintva, majd 2: a 2. csapatban
       van. A Név mezőbe egy jelentkezés nélküli guildtag neve, Felvétel: a Tartalékba kerül; egy kitalált név: "...
       nem guildtag." Egy csapatba a 6. főt rakva: "Egy csapatban legfeljebb 5 fő lehet." Mentés: a fül címe
       Roster (x/méret), az Áttekintés Roster állapota a csapatokat számolja.
    2. Member: pár mp-en belül "RAIDBEOSZTÁS" felugró hír; a Közelgő raidek során "Beosztva" jelvény, a
       jelentkezősávban "Beosztva: 2. csapat · <szerep>". A Roster fülön nincs szerkesztőgomb. A GM átrakja a 3.
       csapatba, majd a tartalékba, majd kiveszi: mindegyikről egy hír, a jelvény "Tartalék", majd eltűnik.
    3. Buffok fül és az Áttekintés "Raid buff lefedettség" blokkja: a beosztottak (roster nélkül a Jön / Talán
       jelentkezők) classai szerint Megvan / Valószínű / Hiányzik.
    4. Onyxia's Lair esemény: Bossok (1) és Taktika megnyitása az Infó / Taktika fülre visz: a vázlatkép betöltődik
       (nem zöld vagy üres négyzet), alatta a Szükséges lista, jobbra a három fázis (egérgörgővel görgethető).
       Hyjal Summit: "Még nincs taktika", a Bossok (13) szürke.
    5. Barrow Deeps esemény (0.14.0, a kliens teljes újraindítása után): a Raid infóban "Winterspring", "10 fő",
       "8 boss"; a Bossok (8) aktív, és a Taktika megnyitásával együtt az Infó / Taktika fülre visz. A nyolc
       bossgomb közül az öt nyitottnál saját vázlatkép (nem zöld vagy fekete négyzet), Szükséges lista és szöveg; az
       utolsó három szürke, rájuk kattintva "Zárt ajtó mögött – még nincs taktika", vázlat nélkül. A Taktikák fő
       fülön a Barrow Deeps gombbal ugyanez, Onyxiára váltva a bosssor eltűnik.
    6. Az ablakot a legkisebbre (0.12.1 óta 880x680) húzva az Áttekintés blokkjai nem lógnak egymásba vagy ki az
       ablakból (ami nem fér el, levágódik).
  Lejelentkezés a rosterről (0.15.1; GM és két Member, mindhárom 0.15.1):
    1. GM: egy publikált eseményen mindkét Member jelentkezik (Jön), a GM a Roster fülön beosztja őket (pl. 1. csapat)
       és egy jelentkezés nélküli guildtagot is, Mentés. A fül címe "Roster (3/méret)".
    2. Az 1. Member Visszavonom-ot nyom: pár mp-en belül a GM-nél és a 2. Membernél is eltűnik az 1. csapatból (új
       Mentés nélkül), a fül címe "Roster (2/méret)", az Áttekintés Roster állapota, a Roster fő fül létszáma és a
       Buffok eggyel kevesebbet számol. A csapatok fölött "Lejelentkezett" blokk: a neve, "1. csapat · Visszavonta",
       a Roster fő fülön is, a GM-nél és a Membernél is. Az 1. Membernél nincs "Beosztva" jelvény és felirat,
       "RAIDBEOSZTÁS" hír sem jön; a GM a Közelgő raidek során a szokásos "+1"-et látja, más hír vagy chatsor nincs.
    3. A 2. Member Nem jövök-et nyom (vagy a GM a Jelentkezők fülön "Nem jön"-re állítja): ugyanígy lekerül,
       a blokkban "1. csapat · Nem jön". A jelentkezés nélkül felvett guildtag a helyén marad.
    4. Az 1. Member újra Jelentkezem: a GM Roster fülén bal oldalt a be nem osztott jelentkezők között van, nem a régi
       csapatában, és a blokkból is eltűnt. A GM beosztja a 2. csapatba, Mentés: újra számít, nála "Beosztva:
       2. csapat · <szerep>" és "RAIDBEOSZTÁS" hír. A Mentés után a 2. Member a mentett rosterben sincs, a blokk
       üres; a 2. Member erről sem kap hírt.
    5. Az ablakot 880 x 680-ra húzva a Lejelentkezett blokk a Roster fülön és a Roster fő fülön sem lóg ki és nem
       takar mást.
  Meghívás a rosterből (0.16.0; GM és legalább 6 online guildtag, köztük egy kétrészes nevű, pl. "Első Második"):
    1. GM: egy 10 fős, 1 raides eseményen a Roster fülön a csapatokba 7 online tag (a kétrészes nevű is) és egy
       offline, a tartalékba egy online tag, Mentés. A csapatok alatt "Invite" és "Mass invite"; egy tag (nem
       officer) ugyanezen a fülön egyiket sem látja.
    2. Csoport nélkül a kétrészes nevűt kijelölve Invite: a chatben "You have invited Első Második to join your group"
       (vagy a magyar megfelelője), "Cannot find player" hiba nincs; a sorában "Invite elküldve". Ha a játék csak
       kötőjeles névvel engedi, ide írd fel: az RaidInvite.lua I.NameFor-jában kell átírni.
    3. A tartalékost, majd az offline tagot kijelölve az Invite szürke, rámutatva "tartalék" / "offline" az ok.
    4. Valamit átrakva (Mentés nélkül) mindkét gomb szürke, rámutatva "Mentsd el előbb a rostert"; Elvetés után újra
       aktív. Egy roster nélküli eseményen a Mass invite szürke ("Még nincs mentett roster").
    5. Mass invite: csoport nélkül 4 invite megy ki. Amint az első elfogadta, a csoport raid lesz, és 60 mp-en belül
       minden online csapattag bent van; a tartalékos és az offline nem kap invite-ot, a chatlogban egyetlen név sem
       szerepel kétszer. A sorokban "Bent", az offline-nál "Offline", aki elutasította, annál "Elutasította".
    6. Újra Mass invite: szürke, "Nincs kit meghívni". Egy másik tag raidjében, vezető és segéd nélkül mindkét gomb
       szürke, rámutatva a vezetőről / segédről szóló ok.
    7. Két raides (10 × 2) eseményen "A raid invite" és "B raid invite": az A csak az A raid csapatait hívja, a B
       (egy másik officernél, a saját csoportjában) csak a B raidét.
    8. Az ablakot 880 x 680-ra húzva a gombok és a sorok állapotai sem takarják a csapatgombokat, az Elvetést, a
       Mentést és a sarkot.
  Napfejlécek a Közelgő raidek listában (0.14.1; egy guildtag, legalább 3 közelgő raid két napon, pl. kettő szerdán,
  egy csütörtökön):
    1. Raidek fül, Közelgő raidek lenyitva: "Szerda, dec. 16." fejléc, alatta a két szerdai raid kezdés szerint (a
       korábbi felül), majd "Csütörtök, dec. 17." és alatta a csütörtöki. A sorok dátuma, jelvényei ("Beosztva",
       "Tartalék", officernél "+K") és a kijelölés (arany él) ugyanúgy, mint eddig; semmi nem takar mást.
    2. A Korábbi raidek fejlécre kattintva ott nincs napfejléc; vissza a Közelgő raidekre: újra napok szerint.
    3. Sok (10+) közelgő raidnél az utolsó sor, a "+ még N esemény" és a Korábbi raidek fejléc a szinkron sora fölött
       marad; az ablakot magasabbra húzva elengedéskor több raid látszik, N ennyivel kisebb.
  Két raid egy eseményen (0.12.11; GM és egy Member két gépen, mindkettőn 0.12.11):
    1. GM: Új raid esemény, Barrow Deeps (10 fő): a méret mellett "Raidek száma" 1 kijelölve; 2-t választva az összesen
       sor "raidenként: 10 / 10 fő". 40 fő gombra kattintva a választó eltűnik, 10 főre vissza: újra 1. 2-vel
       Publikálás: a fejlécben és a listában "10 fő × 2", a Roster állapot "0 / 20". Szerkesztés: a 2 van kijelölve.
    2. Néhány karakterrel jelentkezés (egyszer, az eseményre): a Jelentkezők összesítője "Összesen x / 20".
    3. GM: Roster fül: "A raid" és "B raid" fejléc, alattuk 2-2 csapat ("1. csapat", "2. csapat"), alul a közös Tartalék;
       a gombsor A1, A2, B1, B2, Tartalék, Eltávolítás, jobbra Elvetés / Mentés, semmi nem takar mást. A B1-be a 6.
       főt rakva: "Egy csapatban legfeljebb 5 fő lehet." Mentés: a fül címe "Roster (x/20)".
    4. Member (B1-be osztva): "RAIDBEOSZTÁS" hír "B raid · 1. csapat" hellyel, a jelentkezősávban "Beosztva: B raid ·
       1. csapat · <szerep>". A GM átrakja A1-be, majd vissza B1-be: mindkettőről csapatváltás-hír.
    5. Buffok fül és az Áttekintés Raid buff lefedettség blokkja: külön "A raid" és "B raid" rész; egy csak az A
       raidben lévő mage Arcane Intellectje az A-ban Megvan, a B-ben Hiányzik.
    6. Egy 20 fős esemény 2 raiddel: a Roster fülön A1-A4 és B1-B4 gomb, a Tartalék és a Mentés is elfér, a fül címe
       "Roster (x/40)". Egy 10 fős, 1 raides eseményen minden a régi: 1, 2 gomb, nincs A / B fejléc.
  Battleground esemény (0.15.0; GM és egy Member két gépen, mindkettőn 0.15.0, plusz egy 59-es karakter):
    1. GM: Új raid esemény: a bal oszlopban Raid / BG kapcsoló, a Raid az aktív, a három raid gombja látszik. BG-re
       kattintva Warsong Gulch, Arathi Basin és Darkspear Islands látszik, Alterac Valley nincs.
    2. Arathi Basin: a méretgombok helyén "15 fő", a role-célok Gyógyító 4, Közelharci 6, Távolsági 5, Tank doboz és
       Raidek száma nincs; az összesen sor "összesen: 15 / 15 fő". Warsong Gulch-ra váltva "10 fő" és 3 / 4 / 3.
       A legkisebb (880 x 680) ablakban semmi nem lóg ki és nem takar mást.
    3. Publikálás (Warsong Gulch): a fejlécben "10 fő", az Áttekintésen Gyógyító és DPS cella (Tank nincs), nincs
       Raid buff lefedettség doboz, a Raid infó széles, a Bossok gomb szürke; a fülek között nincs Buffok.
    4. Member: belépés után 15 mp-en belül a Közelgő raidek listájában ott a Warsong Gulch esemény. A Szerep listában
       csak Gyógyító és DPS van; Jelentkezem: a GM-nél megjelenik. Az 59-es karakternél a sáv szürke, és kiírja: "Csak
       60-as karakter jelentkezhet."
    5. GM: Jelentkezők fül: a role-összesítőben és a Jelentkezés dobozban nincs Tank. Roster fül egy Arathi Basin
       eseményen: 3 csapat és Tartalék, a szerepgombok Gyógyító és DPS, a fül címe "Roster (x/15)".
    6. Szerkesztés: a BG kapcsoló aktív, a battleground kijelölve; Raid-re váltva a három raid látszik, kijelölés
       nélkül. Egy raid esemény (10 / 20 / 40, 1 vagy 2 raid) ugyanúgy működik, mint eddig (Tank, Buffok, taktika).
  Szavazások (0.17.0; GM, egy rank 1-es officer és két Member külön gépen, mind 0.17.0):
    1. GM: Szavazások fül (a Beállítások után, pipa ikonnal): "+ Új szavazás". Üresen Szavazás kiírása: a cím, a kérdés
       és a válaszok pirosak, nem mentődik. Cím, kérdés, a lejárat holnap 20:00, három válasz ("+ Válasz hozzáadása",
       egy negyediket a mellette lévő gombbal törölni), Egy válasz, Szavazás kiírása: a listában az Aktív szavazások alatt.
    2. A két Membernél és az officernél 30 mp-en belül megjelenik; egy kilépett Member belépéskor a szinkron után látja.
       A Membernél nincs "+ Új szavazás", Szerkesztés, Lezárás és Törlés gomb.
    3. Member: egy válaszra kattintva a választógomb kijelölődik, egy másikra átvált; Szavazat leadása: "Leadtad a
       szavazatod: <válasz>". A GM-nél 30 mp-en belül a Szavazatok (1) listában a neve és a választása, a sávon 100%.
    4. Member: Szavazat módosítása, másik válasz, Szavazat leadása: mindenkinél a régi válasz 0, az új 1 szavazat.
       A második Member a másikra szavaz: mindkét válasz 50%, a fejlécben "2 szavazó".
    5. GM: új szavazás Több válasz típussal: jelölőnégyzetek; két Member mindkét választ bejelöli: mindkettő 100%.
    6. GM: Szerkesztés egy szavazaton: a válaszok és a típus szürke ("Már érkezett szavazat..."), a cím, a kérdés és a
       lejárat átírható, Mentés után mindenkinél az új cím, a szavazatok a helyükön.
    7. GM: Lezárás -> Mégse: marad aktív; Lezárás -> Lezárás: mindenkinél a Lezárt szavazások közé kerül, a válaszok
       nem kattinthatók, a Membernél "Lezárult · A szavazatod: ...". Egy pár perces lejáratú szavazás a lejárat után
       magától, nyitott fülön 15 mp-en belül átkerül a Lezártak közé.
    8. GM: Törlés -> Törlés: mindenkinél eltűnik, egy közben offline Membernél is a következő belépés után.
    9. Az ablakot 880 x 680-ra húzva a lista, a részletes nézet és az űrlap sem lóg ki és nem takar mást.
   10. Sok (10+) lezárt szavazással: a Lezárt szavazások alján "+ még N szavazás"; rákattintva a következő oldal, az
       utolsón a legrégebbi is megnyitható, onnan egy kattintás vissza az elejére; a listán görgetve egyesével mozog.
   11. Egy 0.16.5-ös klienssel a guildben: annál nincs Lua-hiba, a szinkron "naprakész" lesz (a szavazásokat nem látja).
  Ikonok (0.12.1; a látványterv mellé téve):
    1. /kodo raid: a fejléc bal szélén vörös zászló, mellette a kodo-portré bronz gyűrűben, a "Kodo Times" cím; jobbra a
       négy fő fül, mindegyiken ikon a felirat fölött, mellettük a második zászló. Sehol nincs zöld "hiányzó
       textúra" négyzet.
    2. Egy eseményen: a dátum előtt naptár-, a létszám előtt emberek-ikon; a Szerkesztés és a Törlés gombon ikon; az
       Áttekintés fül arany, a Raidek fül vörös. A Roster állapot celláiban szerep-ikon; ha egy szerep célja megvan
       (pl. 1 tankos célnál egy jelentkező tank), mellette pipa.
    3. Raid infó (Hyjal Summit): egy sorban zóna, létszám és "13 boss" ikonokkal, alatta az invite és a várható vége,
       a "Szükséges" sor három ikonnal, legalul a Taktika megnyitása (könyv-ikon) és a Bossok (13) (koponya-ikon) gomb.
    4. A bal oldali listában a nyitott lista fejlécén felfelé, a csukotton lefelé mutató nyíl; a kijelölt raid arany
       keretet és halvány arany fényt kap; a lista alatt halvány Horda-címer.
    5. A jelentkezősáv: nagy zöld Jelentkezem pipával, Szerep gomb a szerep ikonjával és lefelé mutató nyíllal (másik
       szerepet választva az ikon követi), Visszavonom X-szel; alatta kisebben a Talán, a Nem jövök és a Megjegyzés.
    6. Az ablakot a legkisebbre (880 x 680) húzva sehol nincs átfedés vagy levágott magyar felirat.
  Új anyag (0.13.0; a kliens TELJES újraindítása után, a látványterv mellé téve):
    1. /kodo raid: az ablak szélén bronz díszkeret, a sarkokban vörös követ tartó bronz rombusz; a fejléc vörös
       színátmenete mögött halvány hegyvonulat; sehol nincs zöld "hiányzó textúra" négyzet és fekete doboz.
    2. A panelek (bal oldali sáv, esemény fejléce, Áttekintés blokkjai) felül kicsit világosabbak, felső élükön
       finom fény; a gombok domborúak (felül világosabb, alul sötétebb), az Új raid esemény és a Publikálás vörös.
    3. Egy gombra mutatva arany él és arany fény; lenyomva sötétebb, a felirat 1 px-lel lejjebb kerül, elengedve
       visszaáll. A szürke (Hamarosan vagy tiltott) gomb rámutatásra nem világít, csak a súgója jön fel.
    4. Az aktív fő fül vörös, az aktív eseményfül arany marad; a kijelölt listasor arany kerettel és fénnyel.
    5. A Név, dátum és leírás mezők besüllyesztettek (felül árnyék, alul világos perem); a Név mező alatti
       névjavaslat-lista, a Szerep menü és a Törlés megerősítő ablaka (díszkerettel) ugyanebből az anyagból.
    6. Az ablak 880 x 680-ra és 1600 x 1100-ra húzva a keret és az anyag nem torzul, és semmi nem mozdult el a
       0.12.11-hez képest (fülek, gombok, mezők ugyanott).
  Átméretező nyíl (0.13.1):
    1. /kodo raid: az ablak jobb alsó sarkában a lapos bronz négyzet helyett jobbra lefelé mutató (↘) bronz nyíl,
       ugyanolyan, mint a bal oldali lista-fejlécek nyila; nincs zöld "hiányzó textúra" négyzet.
    2. Rámutatva a nyíl arany és erősebb, elmozdítva az egeret újra halványabb bronz.
    3. A nyilat húzva az ablak a jobb alsó sarkánál fogva méreteződik, mint eddig; elengedve a nyíl újra bronz.
       /reload után az ablak ugyanott, ugyanakkora. A Roster fül Mentés gombja nem ér a nyílra.

TUDNIVALÓK
  - Dungeonban / raidben harc közben a játék korlátozhatja az addon-üzeneteket; ilyenkor a hír
    elmaradhat (pl. halálnál), harcon kívül minden megy.
  - Betűtípusok: Marcellus és Barlow (SIL Open Font License).

0.4.1: a felugró hír bezárható (X a jobb felső sarokban / bal klikk; jobb klikk vagy Shift+X a sorban állókat is eldobja),
       amíg rajta az egér, nem tűnik el, és /mpal time <mp> paranccsal állítható, meddig marad kint (alap: 6,5 mp).

0.5.0: haverok a térképen. Aki fut az addon, 5 mp-enként (csak ha mozdult, különben 30 mp-enként) elküldi a helyét
       a guildnek / csapatnak / crew csatornának, a csak barátlistás haveroknak suttogva.
       A világtérképen class-ikonos, class-színű jelölő + név; zóna- és kontinenstérképen is. Egér rá: szint, zóna, frissítés.
       Halott haver: szürke-vörös ikon (RIP). 90 mp után halvány, 5 perc után eltűnik. Instance-ben csak a zóna megy át.
       /mpal hol   - lista: ki hol van
       /mpal map   - jelölők ki/be      /mpal share - a saját helyed megosztása ki/be

0.5.1: kapcsolat-teszt. /mpal ping (minden csatornán) vagy /mpal ping <név> (közvetlenül neki) - a másik
       automatikusan válaszol (PONG), így azonnal kiderül, eljut-e az üzenet. /mpal debug: minden küldés/fogadás a chatbe.
       A crew csatornába lépést ellenőrzi és jelzi, ha nem sikerült. Belépéskor szól, ha semmin át nem éred el a többieket.

0.6.0: a saját híreid már csak a haverok kapják meg (nálad: /mpal self). Magadat nem látod a térképen.
       Új térképjelölő: arany jelölőtű class-színű kerettel, névtábla, élő jelnél "sonar" pulzálás.
       Tooltip: szint + class, zóna + koordináta, jel állapota (Élő jel / Utolsó jel / A jel megszakadt).
       Első indításkor "Kezdődjön a kaland!" ablak: egy kattintással beléptet a haverok csatornájába (MPhaverok),
       utána minden indításkor magától belép. Újra elővehető: /mpal welcome

0.7.0: új felugró design: sötét, egyszínű tábla típusonként színezett fém kerettel, bal oldalt portré-gyűrű,
       jobb oldalt iránytű-medál (craft/loot: drágakő + felirat). Nagyobb, jobban olvasható betűk, a szöveg
       mögött nincs tájkép, így nem vész bele a háttérbe.

0.7.1: a bannerek kerete, medálja és portré-gyűrűje most egy az egyben a minta-designból jön (díszes fém keret,
       sarok-tüskék, iránytű-medál, drágakő a craft/loot medálban), a szöveg továbbra is sötét, nyugodt háttéren.

0.8.0: design a második minta alapján: bal oldalt Horda-zászló rúddal, díszes keret, portré-gyűrű,
       iránytű-medál. A szöveg nagyobb sötét mezőn, hosszabb sornál automatikusan kisebb betűvel (3 sorig).

0.8.1: a visszajelzés alapján átírt szövegek (törlések, cserék, új sorok), új címek: DONG!, RIP BALFASZ, EPIC LOOT.
0.8.2: új első-indítás ablak: "ÜDV A FASZOS KLÁNBAN!", Let's go! / Kösz, nem gombok, szellősebb elrendezés.

0.9.0: voice-over. Minden felugró hírnél és az üdvözlő ablaknál a Sounds mappából szól egy hang:
       welcome, levelup, levelround, level60, death (a legendás halálnál is), skill, craftblue, craftepic, epicloot (.ogg).
       Saját felvételre bármikor cserélhető (ugyanazzal a névvel), de új/cserélt hangfájl után a játékot
       TELJESEN újra kell indítani (a /reload nem elég). Ki/be: /mpal voice  (a /mpal sound mindent néma).

0.9.1: kisebb térképjelölő: kis kerek class-ikon class-színű kerettel, mellette kis név (nincs tű és névtábla).
       /mpal nevek - a nevek ki/be a térképen (egér rá: tooltip).
0.9.2: a térképen alapból csak a pöttyök látszanak, név és minden infó egérrel rámutatva. /mpal nevek: nevek kiírva.
0.9.3: raidben, battlegroundon és arénában nem küld hírt (dungeonban igen). /mpal raidhir: ott is küldjön.
0.9.4: halálhírnél a bal oldali körben koponya van a class-ikon helyett.
0.9.5: a halálhír koponyája a játék saját koponya-ikonja (INV_Misc_Bone_HumanSkull_01), enyhén vöröses tónussal.
0.9.6: voice-over kivéve (Sounds mappa törölve), marad a sima játékhang (/mpal sound).
0.9.7: saját ikon minden hírtípusnak (class-ikon helyett), szakmánál a szakma ikonja, craft/lootnál az item.
       Halálnál a hír végén: "Tettes: <mob> (szint)" - az a mob, amelyik épp téged ütött/targetelt.
       Térkép: class-színű pötty (a régi class-ikon lap ezen a kliensen hibás képet adott).
0.9.8: saját hangeffekt minden hírtípushoz (Sounds mappa): fanfár, gong, szomorú harsona stb. Ki/be: /mpal sound.
       Új hangfájlok után a játékot teljesen újra kell indítani.
0.9.9: saját hangeffektek kivéve (Sounds mappa törölve), helyettük a WoW saját hangjai típusonként:
       halál = a régi raid warning, szintlépés = WoW level up, kerek/60 = level up + ready check / BG-dob,
       szakma/craft = quest complete, epic loot = érme + quest complete, üdvözlés = BG-dob.
0.9.10: egyszerűbb hangok: szinteknél WoW level up, minden másnál quest complete, halálnál marad a raid warning.
0.9.11: a kétrészes karakternevekből a második részt írja ki (hírek, térkép, /mpal hol).
0.9.12: a saját név a teljes kétrészes névből jön (a kliens UnitName-je csak az első részt adta: "Miss").
0.9.13: az üdvözlő ablak karakterenként jön fel (minden új karakternél egyszer); a csatornába csak az elfogadás után lép be.
0.9.14: a csatornába magától belép, ha a fiókon már egyszer elfogadtátok (új karakteren is), az üdvözlő ablak mellette feljön.
        Az üzenetekben a teljes név is utazik (a kliens a hosszú neveket levágva adja át), a suttogás ezzel megy.
        Akivel pingeltetek, annak suttogva is megy a pozíció. /mpal: kiírja, bent vagy-e a csatornában.
0.9.15: /mpal diag - kapcsolat-diagnosztika (csatorna, saját hely, elküldött/kapott helyek).
0.9.16: a szerver az egyéni csatornán nem továbbítja az addon-üzeneteket, ezért a hely suttogásban megy:
        akit egyszer megismert (barátlista, ping, bármilyen üzenet), azt megjegyzi, és belépéskor magától megkeresi.
0.9.17: a hírek is mennek suttogásban azoknak a haveroknak, akiket pinggel/korábbról ismer. /mpal kuld: teszt-hír a többieknek.
0.9.18: harc közben (halál, szintlépés kill után) a hírek várakoznak, és a harc vége után mennek ki; sikertelen küldést 3x újrapróbál.
0.9.19: layer-infó: a környező NPC-k azonosítójából felismeri, melyik layeren vagy, és elküldi a többieknek.
        Térképes tooltipben és /mpal hol-ban: "Layer: ugyanazon, mint te" / "MÁS layer". /mpal diag: a saját layered.
0.9.20: saját oldal a Beállítások > Kiegészítők listában, minden ki/be kapcsolóval, hír-idővel és gyors gombokkal. /mpal opciok
0.9.21: MORE WEED! (Beállítások > Grafika vagy /mpal weed): groundEffectDensity 256, groundEffectFade 370, groundEffectDist 500; kikapcsolva alapérték.
0.9.22: "Jó fények" kapcsoló (Beállítások > Grafika vagy /mpal feny): Contrast 80, Brightness 49, Gamma 1.2; kikapcsolva alapérték.
0.9.23: a beállítások oldal két oszlopos, nem lóg ki a gombok alá.

0.9.24: magyar ő/ű javítása a térképes és beállítási tooltipekben, valamint a beállítások feliratain; saját Barlow betűtípus, a játék többi tooltipjének módosítása nélkül.
0.9.25: guildbe lépés után azonnal átáll a guildre (/reload nélkül): rejtett hello és hely-küldés a guildnek, és egy helyi üzenet a chatben.
0.9.26: a felugró ablak mozgatáskor át is méretezhető: jobb alsó sarkánál húzva vagy egérgörgővel arányosan (0,5-2x),
        jobb klikk a sarokra = eredeti méret; a méret a hellyel együtt mentődik. A beállításokból kikerült a haveroknak
        teszt-hírt küldő gomb, a gombok rendezve.
0.9.27: a beállítások bezárásakor (vagy másik oldalra váltáskor) a felugró ablak mozgatása is befejeződik; a hely és a méret megmarad.
0.9.28: belépés után a „Felugró ablak mozgatása” (és a /mpal move) már az első kattintásra megmutatja a felugró ablakot, hiba nélkül.
0.9.29: Alliance karakternél Alliance-zászlós bannerek; új textúrafájlok után a játékot teljesen újra kell indítani.
0.9.30: a felugró hír alapból a képernyő bal szélén, a chat fölött jelenik meg, kisebb méretben (0,67x). Akinél még soha
        nem volt mozgatva vagy átméretezve, egyszer odakerül; az elhúzott vagy átméretezett hely és méret megmarad.
0.9.31: új és átírt beszólások (szintlépés, 60-as szint, halál, szakma, epic loot); a 10., 20., 30., 40. és 50. szint
        saját sort is kapott, ami csak azon a szinten jöhet ki. Az új sorokat csak az látja, akinél már a 0.9.31 fut.
0.9.32: szintlépés-hír (a haveroknak és a saját értesítő is) csak 5 szintenként (5, 10, 15 ... 55) és 60-nál megy ki;
        a többi szintnél nincs hír. A régebbi verziójú haverok szintlépései továbbra is minden szintnél megjelennek.
0.9.33: 12 új halál-beszólás.
0.9.34: hangerő az addon saját hangjainak (Beállítások > Hírek > Hangerő csúszka, vagy /mpal volume <0-100>), mentve.
        0% = néma, 100% = olyan hangos, mint eddig; a játék többi hangja és a Master hangerő nem változik.
        A WoW-os hangnak nincs hangerő-paramétere, ezért 1-99%-nál a hang egy ritkán használt csatornán szól
        (Párbeszéd, ha az ki van kapcsolva: Környezet, végül Effektek), aminek a hangerejét kb. 4 mp-re átállítja,
        utána (és kilépéskor / /reload-kor) visszaállítja. Ezalatt a csatorna többi hangja is ezen a hangerőn szól.
        Ha a játék közben összeomlik, a csatorna hangereje a hang beállításokban állítható vissza.
0.9.35: a chatbe írt [Pals] hírekben a karakter neve kattintható: bal kattintásra suttogás neki (/w Név), jobb kattintásra
        a szokásos menü. A felugró ablak szövege nem változott.
0.9.36: 1-99%-nál az addon már soha nem állítja az Effektek csatorna hangerejét: azon szólnak a játék saját zsákmány-,
        szakma- és tárgykészítés-hangjai, amelyek a hírrel egy időben indulnak, és eddig halkabban kezdődtek,
        a végükön pedig felhangosodtak. Ha a Párbeszéd és a Környezet csatorna sem használható, az addon hangja a
        Masteren szól, teljes hangerőn (mint 100%-nál). A kölcsönvett csatorna hangereje most pontosan addig marad
        átállítva, amíg az addon hangja szól (halál kb. 2 mp, szintlépés kb. 5 mp, a többi kb. 9 mp), nem fix 4 mp-ig.
0.9.37: az első indításkor (és /mpal welcome-ra) felugró ablak a guildhez igazítva: DUDE, WHERE IS MY KODO? /
        ÜDV A KODÓKERESŐK KÖZÖTT!, új leírással. A cím és a leírás kisebb betűvel jelenik meg, ha nem férne ki a sávba.
0.9.38: a szintlépés-beszólások harmadik személyben szólnak (a haverok róla olvasnak, nem hozzájuk beszél), plusz
        11 új szintlépés-sor; a 10., 20. és 50. szint saját sora is átírva. Az új sorokat csak az látja, akinél már a 0.9.38 fut.
0.9.39: a chatbe írt [Pals] hírekben a kattintható név a karakter kasztszínében jelenik meg (ismeretlen kasztnál
        világos homokszínben), így elválik a szövegtől. A felugró ablak szövege nem változott.
0.10.0: az addon új neve Kodo Times: a mappa KodoTimes, a parancs /kodo (a /mpal és a /pals is marad), a chatben
        [Kodo Times] a hírek előtt, a beállításokban Kiegészítők > Kodo Times. A régi beállítások egyszer átjönnek
        (a ZIP-ben lévő kis MotevePals híd tölti be őket), a régi és az új verziót használók továbbra is látják egymást.
        A címek és a medálok a csomagban lévő Marcellus betűt használják: az ÜDV A KODÓKERESŐK KÖZÖTT! címben
        az Ő már nem üres négyzet. Ha a régi, teljes addon is fut mellette, a Kodo Times csendben marad és szól.
0.10.1: új telepítésnél a felugró hír alapmérete 0,8x (eddig 0,67x), így a szövege jobban olvasható. A hely nem
        változik; akinél már van mentett méret (a korábbi 0,67x is), annál az marad.
0.10.2: a felugró hír felső, kis arany sora a régi név helyett már "KODO TIMES - RENDKÍVÜLI KIADÁS".
0.10.3: a ZIP-ben már csak a KodoTimes mappa van, a MotevePals híd megszűnt: telepítéskor egy mappát kell bemásolni.
        A 0.9.x-es beállítások már nem jönnek át (a Kodo Times alapértékekkel indul). A régi MotevePals mappát
        töröld: ha a régi, teljes addon is fut mellette, a Kodo Times csendben marad, és erre figyelmeztet.
0.10.4: új telepítésnél vagy visszaállított beállításoknál a felugró hír alapmérete 0,9x (eddig 0,8x). A hely nem
        változik; akinél már van mentett méret (a korábbi 0,8x és 0,67x is), annál az marad.
0.10.5: a kétrészes karakternevekből már az első részt írja ki (felugró hír, chat, térkép, tooltip, /kodo hol),
        pl. "Higgsbozon Lightchaser" helyett "Higgsbozon". A névre kattintva ugyanannak a karakternek nyílik suttogás.
0.10.6: a beállításokban új "Milyen híreket lássak" blokk: hírtípusonként (szintlépés, halál, szakma, kék craft,
        epic craft, epic loot) kikapcsolható, mi jelenjen meg nálad. A küldés nem változik: a haverok minden hírt megkapnak.
0.10.7: megszűnt a haverok közös rejtett csatornája (MPhaverok, /kodo crew <név>): a hírek és a térképes helyek már
        csak a guilden, a csapaton / raiden és a barátlistán át (meg a korábban megismert haveroknak suttogva) mennek.
        Az üdvözlőablak senkit nem léptet be csatornába, és belépéskor sem lép be az addon. Aki bent volt a régi
        csatornában, azt minden karakteren egyszer kilépteti. A /kodo crew már csak annyit ír, hogy a csatorna megszűnt.
0.10.8: az addon csak a guilden át kommunikál: a hírek, a térképes hely, a hello és a ping (PONG is) csak a guildnek
        mennek, suttogás, csapat- és raidüzenet nincs. Guild nélkül semmit nem küld, így nincs több "No player named
        '...' is currently playing." sor a chatben. A /kodo ping <név> is a guildbe megy, és csak ő válaszol. A beállítások
        "Csapat / raid" és "Barátlista (suttogva)" kapcsolója megszűnt, a /kodo group és /kodo friends csak ezt írja ki.
0.11.0: Raid Management. Új, magyar nyelvű raidszervező ablak (/kodo raid vagy a minimap gomb; a hírek raides
        kapcsolója mostantól csak /kodo raidhir): a Guild Master raid eseményt hirdet (Barrow Deeps, Hyjal Summit,
        Onyxia's Lair; 10 / 20 / 40 fő, alap role-célokkal), vázlatként menti vagy publikálja, szerkeszti és törli.
        A guildtagok a Közelgő raidek listában látják a publikált eseményeket. Az adatok guildszinten szinkronizálódnak
        (KODORAID addon-üzenetek, csak guildnek, chat nélkül, sebességkorláttal); belépéskor a hiányzó események és
        törlések megjönnek egy online guildtagtól, az ütköző szerkesztést "Ütközés" jelzi. A Roster, Buffok, Taktikák
        és Infó / Taktika még "Hamarosan".
0.11.1: Jelentkezés raideseményre. Az Áttekintés alján jelentkezősáv: szerep (Tank / Gyógyító / DPS), megjegyzés,
        Jelentkezem / Talán / Nem jövök / Visszavonom; a határidőig módosítható, utána (vagy ha az esemény nem
        "Jelentkezés nyitva") szürke, és kiírja az okát. Új Jelentkezők (N) fül role-összesítővel (DPS = közelharci +
        távolsági cél) és class-színű listával; a Roster állapot (most Tank / Gyógyító / DPS) a jelentkezésekből
        számol. A jelentkezés guildszinten szinkronizálódik; mindenki csak a saját nevében, a határidőig jelentkezhet.
0.11.2: Raid Management: officer-rangok és az esemény életútja. Az új Beállítások fülön a Guild Master kijelöli, mely
        guildrangok officerek (minden guildtaghoz eljut, és csak a Guild Mastertől fogadja el bármelyik kliens); másnak
        csak olvasható, mellette a szinkron állapota, ideje és az Újraszinkronizálás gomb. Az officer lezárhatja és újranyithatja a jelentkezést, lemondhatja (megerősítéssel)
        vagy befejezettnek jelölheti az eseményt; a lemondott és a befejezett események a Közelgő raidek helyett a
        lenyitható Korábbi raidek listában vannak, a kezdése után 6 órával a meg nem jelölt esemény is (ott még
        befejezettnek jelölhető vagy lemondható). A lezárás előtt leadott jelentkezés a később szinkronizáló
        klienseken is megmarad. Egy már publikált esemény szerkesztése nem állítja vissza a státuszát.
0.11.3: Raid Management: az esemény űrlapján Várható vége és Invite időpont (ÉÉÉÉ.HH.NN ÓÓ:PP; új eseménynél a kezdés
        + 3 óra és a kezdés - 15 perc, szerkesztéskor az esemény sajátja). A vége csak a kezdés után, az invite
        legkésőbb a kezdéskor lehet, különben a mező piros és nem menthető. Az adatlap Raid infó dobozában látszik az
        invite és a várható vége. A korábban, ezek nélkül mentett események ugyanúgy érvényesek és szinkronizálódnak.
0.11.4: A Raid Management ablak a látványterv Horda-stílusában: sötét üveg, bronz keretek és panelcímek, vörös fény,
        vörös Új raid esemény és Publikálás gomb és aktív fülek (lila, cián és sötétkék helyett); a fejlécben "Kodo
        Times", alatta "Guild Raid Manager". A felugró hírek, a térkép és a beállítópanel színei nem változtak.
0.12.0: Raid Management: roster, beosztás hír, buffok és Onyxia-taktika; a Roster, Buffok, Taktikák és Infó / Taktika
        már nem "Hamarosan". Új textúra (Textures\onyxia_map.tga) van benne: frissítés után a klienst teljesen újra kell
        indítani, a /reload nem elég (különben a vázlatkép nem töltődik be). Az officer az esemény Roster (x/méret)
        fülén csapatokba (méret / 5, egyenként 5 fő) és tartalékba osztja a jelentkezőket vagy bármelyik guildtagot, és
        egy Mentés gombbal küldi el a guildnek; a beosztott játékos "RAIDBEOSZTÁS" felugró hírt kap (bekerülés,
        csapatváltás, tartalék, kikerülés; a Beállításokban "Raid-beosztás" kapcsolóval), a Közelgő raidek során
        "Beosztva" jelvényt, a jelentkezősávban "Beosztva: 2. csapat · Tank" feliratot lát. Az Áttekintés Roster
        állapota a rosterből számol, ha van. Új Roster fő fül (csak olvasható csapatrács), Buffok fül és "Raid buff
        lefedettség" blokk (Megvan / Valószínű / Hiányzik), Infó / Taktika és Taktikák fül az Onyxia's Lair három
        fázisával, a Szükséges listával és saját vázlatképpel ("Classic alapján, WoW Forever-ben eltérhet"); a Barrow
        Deeps és a Hyjal Summit taktikája még üres. Az ablak alapmérete 920x700 (eddig 920x600).
0.12.1: A Raid Management ablak ikonjai a látványterv szerint, csak a játékkliens textúráival (új fájl nincs): a
        fejlécben kodo-portré és két Horda-zászló, ikonos fő fülek (Raidek, Roster, Taktikák, Beállítások), arany
        aktív eseményfül, naptár- és emberek-ikon az esemény fejlécében, ikonos Szerkesztés és Törlés, szerep-ikonok és
        pipa a Roster állapotban, egysoros ikonos Raid infó "Szükséges" sorral, alatta ikonos Taktika megnyitása és
        Bossok (N) gomb, nyíl a lista-fejléceken, arany fény a kijelölt raidon, Horda-címer vízjel. A jelentkezősávban
        nagy zöld Jelentkezem, ikonos Szerep-választó és Visszavonom, kisebben a Talán, a Nem jövök és a Megjegyzés. Az
        ablak alapmérete 920 x 740, a legkisebb 880 x 680 (eddig 760 x 520). A működés nem változott.
0.12.2: Csak a guild: az addon a híreket, a PING / PONG-ot és a térképes helyeket csak a GUILD csatornáról fogadja,
        suttogásból, csapatból vagy raidből jövőt eldob (nincs felugró hír, chatsor, PONG, pötty). A raid tool csak
        guildtagoknak érhető el: guild nélkül nincs minimap gomb, a /kodo raid nem nyit ablakot, hanem kiírja: "A raid
        tool csak guildtagoknak érhető el: lépj be egy guildbe." Guildbe lépéskor a gomb újratöltés nélkül megjelenik,
        kilépéskor eltűnik és a nyitott raid ablak bezárul. Guild nélkül is megmarad a /kodo test, az üdvözlőablak, a
        weed / fény, a hang és a beállítások. A régi (0.9.x) kliensek suttogott hírei nem jönnek át többé: frissítsetek.
0.12.3: Az officer felveheti egy guildtag jelentkezését: a Jelentkezők fülön Név, szerep (Tank / Gyógyító / DPS),
        státusz (Jön / Talán / Nem jön) és Hozzáadás; egy meglévő jelentkezést ugyanígy módosít. A jelentkezés a tag
        nevén megy ki, minden kliens elfogadja (a lezárás után szinkronizáló is), a listában és a role-összesítőben
        megjelenik, és a tag később a saját sávjáról módosíthatja. Nem officer továbbra is csak magát jelentkezteti;
        a más nevében küldött jelentkezést minden kliens eldobja.
0.12.4: Jelentkezők fül: a visszavont jelentkezések nem keverednek a többi közé, hanem a lista alján, külön
        "Lejelentkezett" fejléc alatt állnak, és a soruk végig szürke (a név sem class-színű). A fül címe és a
        role-összesítő ugyanúgy nem számolja őket.
0.12.5: Raidjelentkezés csak 60-as karakterrel: 60 alatt a jelentkezősáv minden gombja, a szerepválasztó és a
        megjegyzés is szürke, és kiírja: "Csak 60-as karakter jelentkezhet." A 60 alatti jelentkezések a Jelentkezők
        fülön szürkén látszanak, és nem számítanak bele a fül számába, a role-összesítőbe, a Roster állapotba és a
        buffokba, amíg a karakter (a guild roster szerint) el nem éri a 60-at; utána újrajelentkezés nélkül számítanak.
        A guildből érkező jelentkezést továbbra is minden kliens elfogadja, és az officer a Roster fülön szinttől
        függetlenül bárkit beoszthat. Amíg nem frissített mindenki, a régi kliensek még beszámolják a 60 alattiakat.
0.12.6: Spec a raidjelentkezésben: a jelentkezősávon a Spec gomb a classod talent-specjeit listázza ikonnal (Classic:
        pl. Fegyvermester / Düh / Védelem, Szent / Védelem / Megtorlás), az officer a Jelentkezők fülön a beírt
        guildtag classának spec-ikonjaiból választ. Minden jelentkezésnél külön választható, a jelentkezéssel együtt
        mentődik, és a Jelentkezők listában a név előtt a spec ikonja látszik. Nem kötelező: a spec nélküli (a régebbi
        verziókból jövő) jelentkezés is érvényes, más class specjével küldöttet viszont minden kliens eldob.
0.12.7: Olvasatlan jelentkezési változások az officereknek: ha valaki jelentkezik, visszavonja vagy státuszt vált, a
        Közelgő raidek során "+1" (stb.) jelvény jelenik meg a Beosztva / Tartalék mellett, a fül címe
        "Jelentkezők (N) · +1". A Jelentkezők fül megnyitása nullázza, az Áttekintés nem; a szerep- és
        megjegyzéscsere, a saját és a magad által felvett jelentkezés nem számít. Karakterenként mentve
        (KodoTimesChar), új karakteren és az első szinkronig a meglévő jelentkezések nem olvasatlanok. Tagoknak,
        vázlatnál és elmúlt eseménynél nincs számláló; felugró hír és chatsor sincs.
0.12.8: A raid ablak fejléce és kinézete: az esemény fejlécében a Lezárás / Lemondás / Befejezés sor nem takarja
        többé a dátumot és a létszámot ("10 fő"): a gombok olyan szélesek, mint a feliratuk, és ha nem férnek el
        mellettük, a fejléc magasabb lesz, és a sor a dátum alá kerül; a túl hosszú eseménynév "..."-tal rövidül.
        Ikonok az esemény fülein, a Lezárás / Újranyitás gombon, a Jelentkezők fül role-összesítőjében (elválasztókkal,
        egyenletesen elosztva), a lista fejlécében és soraiban (class ikon, szerepikon, pipa a "Jön" előtt, csíkos
        sorok), a szinkron soron és az Újraszinkronizálás gombon; az officer felvevő doboza "Jelentkezés" címet és
        szélesebb gombokat kapott. Átfedések javítva: a Roster fül Mentés gombja és az átméretező sarok, az űrlap
        dátum-mintája és "összesen" sora (kilógtak az alapméretű ablakból).
0.12.9: Névjavaslat az officer Név mezőiben (Jelentkezők fül: Hozzáadás, Roster fül: Felvétel): gépelés közben a mező
        alatt a beírt szöveggel kezdődő nevű guildtagok (kétrészes névnél a második rész elejére is) class-színnel és
        szinttel; a kis- és nagybetű, az ékezet nagybetűje és a realm nem számít. Kattintás, vagy le / fel nyíl és
        Enter (Tab) a mezőbe írja a nevet (a Jelentkezők fülön a spec-ikonokkal együtt); Esc, üres mező, a mező
        elhagyása és a lezárt esemény bezárja a listát. Enter kijelölés nélkül ugyanúgy felvesz, mint eddig.
0.12.10: A specek neve angol rövidítés, ahogy a raiderek mondják (a Spec menüben, a Spec gombon és az officer
        spec-ikonjainak súgójában): Warrior Arms / Fury / Prot, Paladin Holy / Prot / Ret, Hunter BM / MM / Surv,
        Rogue Assa / Combat / Sub, Priest Disc / Holy / Shadow, Shaman Ele / Enh / Resto, Mage Arcane / Fire / Frost,
        Warlock Affli / Demo / Destro, Druid Balance / Feral / Resto. A mentett jelentkezések nem változnak.
0.12.11: Két raid egy eseményen: a 10 és 20 fős esemény űrlapján "Raidek száma" (1 / 2). Két raidnél egyszer kell
        jelentkezni, a Roster fülön az officer egy A és egy B raid csapataiba oszt (10 fő: A1, A2, B1, B2; 20 fő: A1-A4,
        B1-B4), közös Tartalékkal. "10 fő × 2" a fejlécben és a listában, "Roster (x/20)", a Jelentkezők és a Roster
        állapot a méret és a role-célok kétszereséhez mér; a jelentkezősáv és a beosztás hír "B raid · 1. csapat"-ot ír;
        a buffok roster esetén raidenként külön. A roster formája nem változott (a B raid csapatai a 3-4., 20 főnél az
        5-8. csapat), de a régebbi verzió az ilyen rostert eldobja: két raidet csak akkor használjatok, ha minden officer
        és tag frissített.
0.13.0: Új anyag a Raid Management ablakon a látványterv alapján: textúrás, felülről megvilágított panelek,
        domború gombok és listasorok (rámutatva arany él és fény, lenyomva sötétebb, a felirat 1 px-lel lejjebb),
        besüllyesztett beviteli mezők, díszes bronz keret az ablakon és a megerősítő ablakon, hegyvonulat a fejléc
        mögött, erősebb vörös fény. Az aktív fő fül vörös, az aktív eseményfül arany maradt; az elrendezés, a fülek és
        a gombok helye nem változott, a felugró hír, a térkép és a beállítások sem. A legkisebb (880 x 680) ablakban
        az esemény űrlapjának gombjai és leírása keskenyebb, a dátumminta a Kezdés felirat alá kerül, a Buffok lista
        12 sort mutat (eddig ott kilógtak az ablakból, illetve takarták a "Görgess" sort). Öt új textúrafájl
        (Textures\raid_*): a klienst TELJESEN újra kell indítani (a /reload nem elég), különben a panelek és a gombok
        helyén fekete vagy zöld négyzet látszik.
0.13.1: A Raid Management ablak jobb alsó sarkában az átméretező fogantyú lapos, halvány bronz négyzet helyett
        jobbra lefelé mutató bronz nyíl (a lista-fejlécek nyila, a kliens saját textúrája elforgatva), rámutatva arany.
        A húzás és a méret mentése nem változott.
0.14.0: Barrow Deeps taktika bossonként az Infó / Taktika fülön és a Taktikák fő fülön: a vázlat és a szöveg fölött
        nyolc bossgomb. Chillhowl, Elder Tangleclaw, Khalith the Dreadspinner, Well of Sorrow és Amethrax saját
        vázlattal, Szükséges listával, leírással és Tank / Gyógyító / DPS teendőkkel (a guild jegyzetei és nyilvános
        leírások alapján, a december 10-i nerf utáni állapot); Del'lynar Songwood, Ravus and Darlissa és Sonya
        Darkhallow a zárt ajtó mögött szürke gomb: "Zárt ajtó mögött – még nincs taktika". A Barrow Deeps helyszíne
        Winterspring (a guild által használt bejárat), bossszáma 8, így a Bossok (8) gomb aktív. Az Onyxia-taktika és a
        Hyjal Summit ("Még nincs taktika") nem változott; semmi nem szinkronizálódik, a régebbi verzió továbbra is "Még
        nincs taktika"-t mutat. Öt új textúrafájl (Textures\barrow_*): a klienst teljesen újra kell indítani (a
        /reload nem elég), különben a vázlatok helyén fekete vagy zöld négyzet látszik.
0.14.1: A Raidek fül Közelgő raidek listája napok szerint tagolva: minden nap előtt napfejléc (pl. "Szerda, dec.
        16."), alatta az aznapi raidek kezdés szerint. A lenyitás, a kijelölés, a jelvények (Beosztva, Tartalék, +K)
        és az üres lista szövege nem változott. Annyi raid látszik, amennyi a szinkron sora fölé fér (legfeljebb 9, az
        ablak méretétől függően; eddig sok raidnél a lista a szinkron sorára lógott), a többit a "+ még N esemény" sor
        számolja; az ablak átméretezése után a lista újra kitöltődik. A Korábbi raidek lista napfejléc nélkül, ugyanígy
        fér el. Semmi nem szinkronizálódik másképp.
0.15.0: Battleground események: az esemény űrlapján Raid / BG kapcsoló; BG-n Warsong Gulch (10), Arathi Basin (15)
        és Darkspear Islands (15) hirdethető (Alterac Valley nem). A méret és a role-célok a battlegroundé (Tank 0,
        Raidek száma nincs). Jelentkezni csak 60-as karakterrel, Gyógyító vagy DPS szereppel lehet (a guildtől jövő
        Tank jelentkezést minden kliens eldobja); a Roster fülön 3 csapat (15 fő), Tank szerepgomb nincs. Battleground
        eseménynél nincs Buffok fül és buff-lefedettség doboz, a Bossok gomb szürke; a Taktikák fül marad a három
        raidé. A battleground események és a jelentkezések csak a 0.15.0-s és újabb verzión látszanak: a régebbi
        verzió eldobja őket, ezért aki battleground eseményt akar látni vagy szerkeszteni, frissítsen.
0.15.1: Aki a roster mentése után visszavonja a jelentkezését vagy "Nem jön"-t mond (vagy az officer állítja "Nem
        jön"-re), minden 0.15.1-es kliensen azonnal lekerül a csapatából, új roster-mentés nélkül: nem számít bele a
        Roster állapotba, a "Roster (x/méret)" címbe, a Roster fő fül létszámába és a buffokba, nincs "Beosztva"
        jelvénye, felirata és "RAIDBEOSZTÁS" híre. A Roster fülön és a Roster fő fülön mindenkinek látható
        "Lejelentkezett" blokk listázza (név, korábbi hely, "Visszavonta" / "Nem jön"). Újrajelentkezve a be nem
        osztott jelentkezők közé kerül, nem a régi helyére; az officer következő Mentése a mentett rosterből is
        kiveszi. A jelentkezés új, nem kötelező mezőt kap (mikor jelentkezett le utoljára), a régebbi verzió is
        elfogadja; a régebbi verzió viszont a lejelentkezettet a csapatában mutatja, amíg egy 0.15.1-es officer nem
        ment. Új felugró hír vagy chatsor nincs, a "+1" a régi.
0.16.0: Meghívás a rosterből: az esemény Roster fülén az officer (aki eseményt is létrehozhat) "Invite" gombbal a
        kijelölt játékost, "Mass invite" gombbal a mentett roster csapatainak minden online tagját hívja meg, aki még
        nincs a csoportban és ebben a munkamenetben nem kapott invite-ot (a tartalékot soha); két raides eseményen
        "A raid invite" és "B raid invite" raidenként. Csoport nélkül legfeljebb 4 invite, az első belépő után a
        csoport egyszer raiddé alakul, és a többiek is invite-ot kapnak. A gombok szürkék (rámutatva az okkal), ha nem
        te vagy a csoport vezetője vagy segédje, ha a rosteren nem mentett változás van ("Mentsd el előbb a
        rostert"), ha nincs mentett roster, vagy ha a játék nem engedi az addonnak a meghívást. A csapatok sorai a
        meghívás után "Bent" / "Invite elküldve" / "Offline" / elutasítás állapotot mutatnak. Az állapot csak helyi:
        nem mentődik, nem szinkronizálódik, a roster és a jelentkezések nem változnak, chatbe nem ír. A régebbi
        verzióval minden kompatibilis (új adat nem megy a guildnek).
0.16.1: Raid szinkron nagy guildben: a "Nincs elérhető adatforrás" csak akkor jelenik meg, ha tényleg semmi nem
        érkezik. Belépés után a válaszra addig vár, amíg jönnek az üzenetek (10 mp csend vagy 2 perc után adja fel),
        a hiányzó eseményeket és jelentkezéseket pedig addig kéri, amíg érkeznek (egy hosszú leírású esemény is
        10 mp felett jöhet). Ha a feladás után mégis megjön az utolsó hiányzó adat, "Szinkron: naprakész" lesz, és
        az utolsó sikeres szinkron ideje frissül; nem kell újra és újra az Újraszinkronizálásra kattintani. Az
        üzenetek nem változtak: a régebbi verzióval kompatibilis, a javítás annál látszik, aki frissít.
0.16.2: Gyorsabb jelentkezés: a saját mentésed (jelentkezés, visszavonás, officer-szerkesztés) a sorban álló nagy
        szinkronforgalom (eseménylista, kért és pótolt rekordok) előtt megy ki, így pár mp alatt odaér; a
        sebességkorlát (8 üzenet egyszerre, utána 1 másodpercenként) és a harc közbeni várakozás marad. A sok
        darabban küldött hosszú üzenet (pl. egy nagy guild eseménylistája) addig rakódik össze, amíg jönnek a
        darabjai; csak 60 mp csend után vész el. Az eseménye előtt érkező jelentkezés nem vész el: félreteszi, és az
        esemény megérkezésekor ugyanazokkal a szabályokkal bírálja el (más nevében vagy határidő után küldött továbbra
        is eldobva); ha az esemény a következő teljes szinkron végéig sem jön meg, eldobja. Az üzenetek nem
        változtak: a régebbi verzióval kompatibilis, a javítás annál látszik, aki frissít.
0.16.3: Jelentkezési sorrend a Jelentkezők fülön: új "#" oszlop a lista elején számozza a "Jön" és "Talán"
        jelentkezőket (1, 2, 3...) a jelentkezésük sorrendjében, rámutatva a jelentkezés idejével; a "Nem jön", a
        visszavont és a 60 alatti nem kap számot. A megjegyzés, a szerep, a spec és a Jön / Talán váltás nem mozdít rajta,
        a visszavonás vagy nemet mondás utáni újrajelentkezés a sor végére tesz, az officer felvétele a felvétel ideje.
        A "#" fejlécre kattintva a lista jelentkezési sorrendbe áll, újra kattintva visszaáll (csak helyi). A jelentkezés
        új, nem kötelező mezőt kap (mikor jelentkezett), a régebbi verzió is elfogadja, de a saját mentésével elhagyja:
        ilyenkor (és a 0.16.3 előtti jelentkezéseknél) az utolsó mentés ideje számít, ezért a sorrend csak a 0.16.3-vel
        leadott jelentkezéseknél megbízható.
0.16.4: A beállítások panel (Options > AddOns > Kodo Times) címe mellett halványan látszik az addon verziója, pl.
        "Kodo Times 0.16.4", így hibajelentéskor könnyen kiderül, melyik verzió fut. A szám a KodoTimes.toc Version
        sorából jön; ha a kliens nem adja meg, a cím marad "Kodo Times". A kategória neve az AddOns listában és a
        /kodo parancsok nem változtak.
0.16.5: A Jelentkezők (N) fül száma a Roster fülön jelentkezés nélkül felvett guildtagokat (csapatban vagy
        Tartalékban) is beleszámolja, így annyit mutat, ahányan jönnek; aki jelentkezett és a rosteren is van, egyszer
        számít. A role-összesítő és az officer "+K" jelvénye továbbra is csak a jelentkezéseket számolja. Az üzenetek
        nem változtak: a régebbi verzióval kompatibilis, a javítás annál látszik, aki frissít.
0.17.0: Szavazások fül a Raid Management ablakban a Beállítások után: az officer szavazást ír ki a guildnek (cím,
        kérdés, 2–10 válasz, egy vagy több választható válasz, lejárat), a guildtagok a lejáratig szavaznak és
        módosíthatják a szavazatukat, mindenki látja az állást sávval és százalékkal, és hogy ki mire szavazott. A lejárt
        szavazás magától lezárul, az officer előbb is lezárhatja vagy törölheti. Két új rekordtípus (poll, vote) a
        meglévő guild-szinkronon; a protokoll nem változott. A régebbi verzió a szavazásokat nem látja és eldobja, de
        hibát nem ad; amíg ilyen kliens is van a guildben, a szinkronnál a szavazás-rekordok újra és újra átmennek.
        A sok lezárt szavazás a lista "+ még N szavazás" sorával lapozható.
0.17.1: Raid-szinkron: ha a játék csak a karaktered nevének első részét adja meg (pl. "Szijas" a "Szijas Witchking"
        helyett), és a guildben két tag neve is így kezdődik, a jelentkezésed, a szavazatod és az officer-szerkesztésed
        eddig csak nálad látszott, mert a többi kliens csendben eldobta. Most az addon mentés előtt kikeresi a teljes
        neved a guild rosterből (a karakter azonosítója, vagy a rang, a szint, a class és az online állapot alapján), és
        azzal ment. Ha nem derül ki, melyik tag vagy, nem ment, és kiírja az okát. A korábban a rövid névvel mentett
        jelentkezéseid nálad megmaradnak, a többiek továbbra sem látják őket: jelentkezz újra. Az üzenetek nem
        változtak, a javítás annál látszik, aki frissít.
