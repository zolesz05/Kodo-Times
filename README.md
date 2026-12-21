# Kodo Times

**Kodo Times** (korábbi nevén Moteve Pals) egy közösségi World of Warcraft addon a WoW Forever klienshez. Vicces, díszes felugró híreket mutat a haverok szintlépéseiről, halálairól, szakma-mérföldköveiről és értékes tárgyairól, valamint megjeleníti az addont használó társakat a világtérképen.

[![Legfrissebb kiadás](https://img.shields.io/github/v/release/zolesz05/Kodo-Times?label=Aktu%C3%A1lis%20verzi%C3%B3)](https://github.com/zolesz05/Kodo-Times/releases/latest)

[Legfrissebb addon letöltése (ZIP)](https://github.com/zolesz05/Kodo-Times/releases/latest/download/KodoTimes.zip)

A link mindig a legutóbbi kiadás `KodoTimes.zip` fájlját tölti le, így frissítéskor is ugyanaz használható. A korábbi verziók a [Releases oldalon](https://github.com/zolesz05/Kodo-Times/releases) érhetők el. A korábbi, a repositoryba feltöltött ZIP-re mutató letöltési link megszűnt, helyette ezt használd. A ZIP egyetlen mappát tartalmaz: `KodoTimes`.

## Telepítés és első indítás

1. Töltsd le és csomagold ki a fenti ZIP-et.
2. Másold a ZIP-ben lévő `KodoTimes` mappát a játék `Interface/AddOns/` könyvtárába.
3. A karakterválasztón engedélyezd a **Kodo Times** addont, majd lépj be.
4. A beállításokat a `/kodo opciok` paranccsal nyithatod meg. Egyedül a `/kodo test` paranccsal próbálhatod ki a felugró híreket. A régi `/mpal` és `/pals` parancs is működik.

```text
Interface/
└── AddOns/
    └── KodoTimes/
        ├── KodoTimes.toc
        ├── Pals.lua
        ├── Map.lua
        ├── Fonts/
        └── Textures/
```

A mappaneveket tartsd meg: a `KodoTimes.toc` közvetlenül a `KodoTimes` mappában legyen. Ha egy új addon még nem jelenik meg a listában, indítsd újra a klienst. Meglévő addon frissítése után `/reload` használható, kivéve ha a frissítés új textúrafájlokat hoz (pl. 0.9.29): ilyenkor a klienst teljesen újra kell indítani, különben az új képek nem töltődnek be. A `WTF` könyvtárat tartsd meg, mert abban vannak a mentett beállítások.

### Frissítés a Moteve Pals-ról (0.9.x)

Az addon új neve **Kodo Times**, a mappája `KodoTimes`. Frissítéskor:

1. Töröld a régi `MotevePals` mappát az `Interface/AddOns/` könyvtárból, és másold be helyette a `KodoTimes` mappát.
2. Lépj ki teljesen a játékból, és indítsd újra a klienst (a `/reload` nem elég, mert új addonmappa jött).

A régi (0.9.x) beállítások nem jönnek át: a Kodo Times alapértékekkel indul (hangerő, a felugró ablak helye és mérete és a kapcsolók újra beállítandók), és minden karakternél egyszer feljön az üdvözlőablak.

Ha a régi, teljes addon is a helyén marad, a Kodo Times nem csinál semmit (különben minden hír kétszer jelenne meg), csak egy figyelmeztetést ír a chatbe: ilyenkor töröld a régi `MotevePals` mappát, és indítsd újra a klienst. A régi (0.9.x) és az új verziót használó haverok továbbra is látják egymás híreit és térképes helyét.

## Milyen hírek jelennek meg?

| Esemény | Megjelenítés |
| --- | --- |
| Szintlépés | Csak 5 szintenként (5, 10, 15 … 55) és 60-nál; külön szövegek kerek szinteknél és 60-nál |
| Halál | Halálhír, zóna és az elérhető támadóadatok |
| Szakma-mérföldkő | Szakmapontok, szakmaikonnal; fegyverskillek nélkül |
| Kék / epic craft | Elkészített tárgy, tárgyikonnal |
| Epic loot | Megszerzett tárgy, tárgyikonnal |

A hírek véletlenszerű humoros szövegeket kapnak, és ugyanaz a sor nem ismétlődik közvetlenül egymás után. Halálnál kaszthoz kötött „legendák” beszólásai is megjelenhetnek. A szövegek a [Lines.lua](KodoTimes/Lines.lua) fájlban bővíthetők; a kasztlegendák játékbeli paranccsal is beállíthatók.

## Felugró hírek kezelése

Az értesítések díszes fantasy keretet, hírtípusonként saját hátteret, bal oldali ikont és jobb oldali medált használnak. Alapból körülbelül **6,5 másodpercig** maradnak láthatók. Az egérmutatót rajtuk tartva nem tűnnek el.

- A felugró hír az **X** gombbal bezárható.
- Jobb kattintás vagy Shift + X a sorban várakozó híreket is eldobja.
- Alapból a képernyő bal szélén, a chat fölött jelenik meg, kisebb (0,9×) méretben.
- A `/kodo move` paranccsal mozgatható, és közben a jobb alsó sarkánál fogva vagy egérgörgővel arányosan átméretezhető (0,5–2×; jobb kattintás a sarokra = 1,0× méret); újra kiadva vagy a beállítások bezárásával befejezhető a mozgatás. A méret és a hely mentődik.
- A láthatósági idő **1–60 másodperc** között állítható, például `/kodo time 8`.
- A játék saját hangeffektjei, a chatbe kiírás és a saját hírek megjelenítése külön kapcsolhatók.
- A chatbe írt `[Kodo Times]` hírekben a karakter neve a kasztszínében jelenik meg (ismeretlen kasztnál világos homokszínben), és kattintható: bal kattintásra suttogást nyit neki, mint a játék saját névlinkjei.
- Az addon saját hangjainak hangereje **0–100%** között állítható (a beállítópanelen vagy például `/kodo volume 50`); 0% néma, 100% az eddigi hangerő, a játék többi hangja nem változik.

## Haverok elérése

**Minden résztvevőnél fusson az addon**, aki híreket vagy helyzetadatokat szeretne küldeni és látni. Az addon a 0.10.8 óta kizárólag a guilden át kommunikál: a hírek, a térképes helyek és a kapcsolatteszt is csak a guildnek mennek, suttogást, csapat- vagy raidüzenetet nem küld.

Közös egyéni csatornát az addon a 0.10.7 óta nem használ: a korábbi haveri csatornából minden karakter egyszer automatikusan kilép. Guild nélküli karakteren az addon semmit nem küld, így offline társak miatt sem jelenik meg „No player named '…' is currently playing.” sor a chatben. Akik látni szeretnék egymást, lépjenek be egy közös guildbe. A 0.12.2 óta az addon fogadni is csak a guildtől fogad: a suttogásból, csapatból vagy raidből érkező hírt, PING-et és térképes helyet eldobja, így guildön kívüli játékos nem tud nálad felugró hírt, chatsort vagy térképes pöttyöt előidézni. A régi (0.9.x) kliensek suttogott hírei ezért már nem jönnek át.

Kapcsolatellenőrzéshez `/kodo ping <név>`, részletes állapothoz `/kodo diag` használható. Harc közben a hírek várakozhatnak, és harc után mennek ki. Raidben, battlegroundon és arénában a hírek küldése alapból ki van kapcsolva; a `/kodo raidhir` paranccsal állítható.

## Térképes helyzetjelzés

A térképes és beállítási tooltipek, valamint a beállítások feliratai magyar ékezeteket (ő/ű) is tartalmazó Barlow betűtípust használnak.

A világtérképen a társakat kis, kasztszínű pontok jelzik. Rámutatáskor név, szint, zóna, elérhető koordináták és a jel állapota látható. A nevek állandó megjelenítése külön kapcsolható.

- Mozgáskor körülbelül 5 másodpercenként, álló helyzetben ritkábban küld helyzetet.
- A régi jel halványul, majd körülbelül 5 perc után eltűnik.
- Instance-ben csak a zónaadat továbbítható.
- A layerjelzés a környező NPC-k azonosítóiból következtet; pontossága az elérhető adatoktól függ.
- A térképes jelölők és a saját hely megosztása egymástól függetlenül kapcsolhatók.

## Raid Management (raidszervezés)

A 0.11.0 óta a Kodo Times-ban magyar nyelvű raidszervező ablak is van. A `/kodo raid` paranccsal vagy a minimap gombbal (kodo-ikon) nyitható és zárható. Az ablak a fejlécénél fogva mozgatható, a jobb alsó sarkánál átméretezhető (a 0.13.1 óta ott egy jobbra lefelé mutató bronz nyíl jelzi, rámutatva arany). A helye, a mérete és a minimap gomb helye megmarad. A 0.12.2 óta a raid tool csak guildtagoknak érhető el: guild nélkül nincs minimap gomb, és a `/kodo raid` csak kiírja, hogy lépj be egy guildbe. Guildbe lépéskor a gomb újratöltés nélkül megjelenik, kilépéskor eltűnik, és a nyitott ablak bezárul. A `/kodo test`, az üdvözlőablak és a többi helyi funkció guild nélkül is működik. A 0.11.4 óta az ablak a látványterv Horda-stílusát követi: sötét üveg, bronz keretek és panelcímek, vörös fény, vörös fő gombok és aktív fő fülek; a fejlécben *Kodo Times*, alatta *Guild Raid Manager*. A 0.12.1 óta az ablak a látványterv ikonjait is hozza, mind a játékkliens saját textúrája: kodo-portré és két Horda-zászló a fejlécben, ikonos fő fülek, arany aktív eseményfül, ikonos esemény-fejléc, Roster állapot (pipával, ha a szerep célja megvan) és Raid infó, *Taktika megnyitása* és *Bossok (N)* gomb, nyilas lista-fejlécek és nagy zöld *Jelentkezem*. A 0.13.0 óta az ablak saját anyagot kap (`Textures/raid_*.tga`, a `tools/make_raid_textures.py` rajzolja): felülről megvilágított, finoman szemcsés panelek, domború gombok és listasorok (rámutatva arany él és fény, lenyomva sötétebbek, a felirat 1 px-lel lejjebb), besüllyesztett beviteli mezők, díszes bronz keret az ablakon és a megerősítő ablakon, hegyvonulat a fejléc mögött és erősebb vörös fény; az elrendezés nem változott. Az új textúrák miatt frissítés után a klienst teljesen újra kell indítani. Az ablak alapmérete 920 × 740, legalább 880 × 680 képpont.

- **Raidek fül:** bal oldalt a **Közelgő raidek** és a **Korábbi raidek** (a lemondott, a befejezett és a kezdésük után 6 órával még meg nem jelölt események) lenyitható listája, egyszerre az egyik nyitva. Alattuk a szinkron állapota, az utolsó sikeres szinkron ideje és az **Újraszinkronizálás** gomb. A 0.14.1 óta a Közelgő raidek napok szerint tagolva: minden nap előtt napfejléc (pl. *Szerda, dec. 16.*), alatta az aznapi raidek kezdés szerint; annyi raid látszik, amennyi a szinkron sora fölé fér (legfeljebb 9), a többit a *+ még N esemény* sor számolja. Jobb oldalt a kiválasztott esemény adatlapja: státusz (*Vázlat*, *Jelentkezés nyitva*, *Jelentkezés lezárva*, *Lemondva* vagy *Befejezve*), határidő, valamint az **Áttekintés** a role-célokkal, a raid buff lefedettséggel, a raid adataival és a rövid leírással. Az ablak alapmérete a 0.12.0 óta 920×700, a 0.12.1 óta 920×740. A 0.12.8 óta az esemény fejlécében a *Lezárás* / *Lemondás* / *Befejezés* sor nem takarja a dátumot és a létszámot: ha nem fér el mellettük, a fejléc magasabb lesz, és a sor alájuk kerül; az esemény fülein, a *Lezárás* gombon, a szinkron során és az **Újraszinkronizálás** gombon ikon van.
- **Eseményt csak officer hoz létre, szerkeszt és töröl.** Amíg nincs rangbeállítás, ez csak a Guild Master (rank 0). Másnál nem jelenik meg az *Új raid esemény*, a *Szerkesztés* és a *Törlés* gomb, és a tőle érkező eseményt, módosítást vagy törlést a többi kliens eldobja.
- **Beállítások fül (0.11.2):** a guild rangjai jelölőnégyzettel. A Guild Master bejelöli, mely rangok officerek; a beállítás minden guildtaghoz eljut, és minden kliens csak olyan szerzőtől fogadja el, aki a saját guild rosterében rank 0. Másnak a lista csak olvasható. Mellette a szinkron állapota, az utolsó sikeres szinkron ideje és az **Újraszinkronizálás** gomb.
- **Szavazások fül (0.17.0):** a Beállítások utáni fő fül. Az officer (aki eseményt is kiírhat) a **+ Új szavazás** gombbal szavazást ír ki: cím, kérdés, 2–10 válasz, típus (*Egy válasz* vagy *Több válasz*) és lejárat. Bal oldalt az *Aktív szavazások* és a *Lezárt szavazások* külön összecsukható listája, jobbra a kiválasztott szavazás: a válaszok sávval, szavazatszámmal és százalékkal (a szavazók számához képest, így több válasznál az összeg 100% fölé mehet), alatta a *Részletek* és a *Szavazatok (N)* lista (ki mire szavazott). A guildtag a lejáratig szavaz (**Szavazat leadása**) és módosíthat (**Szavazat módosítása**). A lejárt szavazás magától a Lezártak közé kerül, az officer előbb is lezárhatja (**Lezárás**) vagy törölheti (**Törlés**), mindkettőt megerősítés után. Ha már érkezett szavazat, szerkesztéskor csak a cím, a kérdés és a lejárat módosítható. Tagnál nincs officer-gomb, és a tőle érkező szavazás-rekordot, a más nevében vagy a lejárat / lezárás után leadott szavazatot minden kliens eldobja. A szavazások a jelentkezésekkel azonos guild-szinkronon terjednek; a 0.17.0 előtti kliens nem látja őket.
- **Az esemény életútja (0.11.2):** az officer az adatlapon lezárhatja (**Lezárás**, *Jelentkezés lezárva*) és újranyithatja (**Újranyitás**) a jelentkezést, lemondhatja (**Lemondás**, megerősítés után) vagy befejezettnek jelölheti (**Befejezés**) az eseményt. A lemondott és a befejezett esemény a Korábbi raidek közé kerül; oda kerül a kezdése után 6 órával a meg nem jelölt publikált esemény is, ahol az officer még befejezettnek jelölheti vagy lemondhatja. Egy publikált esemény szerkesztése nem változtat a státuszán.
- **Katalógus:** Barrow Deeps (10), Hyjal Summit (20), Onyxia's Lair (40). A méret (10, 20 vagy 40 fő) kiválasztása betölti az alapértelmezett role-célokat (tank / gyógyító / közelharci / távolsági; 10 fő: 2/3/2/3, 20 fő: 2/4/7/7, 40 fő: 4/8/14/14), amelyek módosíthatók. Hibás űrlap (hiányzó név vagy raid, a kezdés utáni határidő, a méretnél nagyobb role-összeg) nem menthető, a hibás mező pirosan jelölve van.
- **Battleground események (0.15.0):** az űrlap bal oszlopában **Raid / BG** kapcsoló. BG-n *Warsong Gulch* (10), *Arathi Basin* (15) és *Darkspear Islands* (15) hirdethető; Alterac Valley szándékosan nincs. A battleground kiválasztása beállítja a méretet és a saját role-céljait (Warsong Gulch: 0/3/4/3, Arathi Basin és Darkspear Islands: 0/4/6/5); a *Raidek száma* és a Tank cél nem látszik (mindig egy csapat, Tank 0). Jelentkezni csak 60-as karakterrel, *Gyógyító* vagy *DPS* szereppel lehet: a szerepválasztóban, az officer felvevő dobozában és a Roster fül szerepgombjai között nincs Tank, a guildtől érkező Tank jelentkezést minden kliens eldobja, a Roster állapotban és a role-összesítőben nincs Tank cella. Battleground eseménynél nincs **Buffok** fül és *Raid buff lefedettség* doboz, a *Bossok* gomb szürke, a **Taktikák** fő fül továbbra is csak a három raidet listázza. A régebbi verziók a battleground eseményeket és jelentkezéseiket eldobják: csak a 0.15.0-s és újabb verzión látszanak.
- **Várható vége és invite (0.11.3):** az űrlapon a *Kezdés* és a *Határidő* alatt a *Várható vége* és az *Invite időpont* (ÉÉÉÉ.HH.NN ÓÓ:PP). Új eseménynél a kezdés + 3 óra és a kezdés − 15 perc (a kezdés átírását követik, amíg kézzel át nem írod őket), szerkesztéskor az esemény sajátja. A vége csak a kezdés után, az invite legkésőbb a kezdéskor lehet, különben a mező piros, és az űrlap nem menthető. Az adatlap *Raid infó* dobozában „Invite: 19:45” és „Várható vége: 23:00” látszik. A 0.11.3 előtt, ezek nélkül mentett esemény továbbra is érvényes, listázódik és szinkronizálódik.
- **Vázlat és publikálás:** a vázlatot csak az officerek látják, a publikált esemény *Jelentkezés nyitva* státusszal minden online, addont használó guildtagnál megjelenik.
- **Szinkron:** rejtett `KODORAID` addon-üzenetek, kizárólag a guildnek, a `/kodo guild` és a `/kodo raidhir` beállítástól függetlenül. A chatbe nem ír, sebességkorlátot tart (legfeljebb 8 üzenet egyszerre, utána 1 üzenet másodpercenként), harc közben vár. Belépés után 10 másodperccel elkéri a guildtól a hiányzó eseményeket és törléseket. Nagy guildnél a válasz percekig is tarthat: amíg üzenetek érkeznek, a szinkron fut. Ha 10 másodpercig semmi nem érkezik (senki nem válaszol), 2 perc alatt sem jön válasz, vagy a forrás küldés közben kilép (kb. 30 másodperc csend után), az ablak *Nincs elérhető adatforrás* állapotot mutat; ha a hiányzó adat ezután mégis megérkezik, *Szinkron: naprakész* lesz (0.16.1). A 0.16.2 óta a saját mentésed (jelentkezés, visszavonás, officer-szerkesztés) a sorban álló szinkronforgalom előtt megy ki; a sok darabban érkező hosszú üzenet addig rakódik össze, amíg jönnek a darabjai (60 másodperc csend után vész el); az eseménye előtt érkező jelentkezést a kliens félreteszi, és az esemény megérkezésekor ugyanazokkal a szabályokkal bírálja el, a következő teljes szinkron végéig meg nem jött eseményét eldobja. A 0.17.1 óta, ha a játék csak a neved első részét adja meg (pl. *Szijas* a *Szijas Witchking* helyett), az addon a guild rosterből keresi ki a teljes neved, és azzal ment; ha több tag neve is így kezdődik, a karakter azonosítója, vagy a rang, a szint, a class és az online állapot dönt, és ha így sem derül ki, melyik vagy, semmi nem mentődik, és az addon kiírja az okát (különben a többi kliens csendben eldobná a mentést).
- **Jelentkezés (0.11.1):** az **Áttekintés** alján a jelentkezősáv: *Szerep* (Tank / Gyógyító / DPS), *Megjegyzés*, valamint *Jelentkezem*, *Talán*, *Nem jövök* és *Visszavonom*. A név, a class és a szint magától kitöltődik. A határidőig a szerep, a megjegyzés és a státusz módosítható, és a jelentkezés visszavonható; játékosonként és eseményenként egy jelentkezés van. Határidő után, vagy ha az esemény nem *Jelentkezés nyitva*, a sáv szürke, és kiírja az okát (*Lejárt a határidő*, *A jelentkezés lezárva*). Mindenki csak a saját nevében jelentkezhet (kivéve az officert, lásd a Jelentkezők fület): a más nevében küldött vagy a határidő után keltezett jelentkezést a többi kliens eldobja. A lezárás előtt leadott jelentkezést a később szinkronizáló kliens is megtartja. A méretnél több jelentkező is lehet, a rosterbe senki nem kerül magától. A 0.12.5 óta csak 60-as karakter jelentkezhet: 60 alatt a sáv minden gombja, a szerepválasztó és a megjegyzés is szürke, és kiírja: *Csak 60-as karakter jelentkezhet.* A már meglévő, 60 alatti jelentkezés a Jelentkezők fülön szürkén látszik, de nem számít bele a fül számába, a role-összesítőbe, a Roster állapotba és a buffokba. Ezt a mostani szint dönti el (másé a guild rosterből), így aki eléri a 60-at, újrajelentkezés nélkül beleszámít. A Roster fülön az officer szinttől függetlenül bárkit beoszthat. A 0.12.6 óta a sáv második sorában a *Spec* gomb a classod talent-specjeit listázza ikonnal (pl. paladinnál *Holy* / *Prot* / *Ret*; a 0.12.10 óta a raiderek angol rövidítéseivel); minden jelentkezésnél külön választod, a gomb az adott eseményre leadott jelentkezésed specjével indul (enélkül *Spec: –*). Nem kötelező, és a spec nélküli (régebbi verzióból jövő) jelentkezés is érvényes.
- **Jelentkezők (N) fül:** N a visszavonók nélküli jelentkezők száma, plusz (0.16.5) a Roster fülön jelentkezés nélkül felvett guildtagok (csapatban vagy Tartalékban); aki mindkettőben szerepel, egyszer számít. Felül a role-összesítő (Tank, Gyógyító, DPS a célokhoz képest, a DPS cél a közelharci és a távolsági cél összege; a *Jön* és a *Talán* számít, a *Nem jön* és a visszavont nem), alatta a görgethető lista class-színű névvel, szinttel, szereppel, státusszal és megjegyzéssel. A név előtt a választott spec ikonja (0.12.6; spec nélkül üres). A visszavont jelentkezések (0.12.4) a lista alján, külön *Lejelentkezett* fejléc alatt, végig szürkén állnak (a spec ikonja is). Az Áttekintés **Roster állapot** blokkja ugyanígy számol. A 0.12.3 óta az officer a fülön egy guildtag nevét beírva, szerepet (Tank / Gyógyító / DPS) és státuszt (*Jön* / *Talán* / *Nem jön*) választva, **Hozzáadás**-sal felveszi vagy módosítja a tag jelentkezését (például aki chatben vagy Discordon szólt). A 0.12.6 óta a szerepek mellett a beírt guildtag classának spec-ikonjai is választhatók (újra kattintva egyik sem; ha már van jelentkezése, annak specje van kijelölve). A class és a szint a guild rosterből jön, a jelentkezést minden kliens elfogadja (a lezárás után szinkronizáló is), és a tag később a saját sávjáról módosíthatja. Lezárt eseményen vagy a határidő után a mező szürke. A 0.12.9 óta gépelés közben a *Név* mező alatt legördül a beírt szöveggel kezdődő nevű guildtagok listája (kétrészes névnél a második részre is) class-színnel és szinttel; a kis- és nagybetű, az ékezetes nagybetű és a realm nem számít. Kattintva, vagy nyilakkal kijelölve és Enterrel a név a mezőbe kerül, és megjelennek a spec-ikonjai; Esc, a mező kiürítése vagy elhagyása bezárja. A 0.12.7 óta az officer látja, hol van teendő: ha valaki jelentkezik, visszavonja vagy státuszt vált, a **Közelgő raidek** során *+K* jelvény (a *Beosztva* / *Tartalék* mellett), a fül címe *Jelentkezők (N) · +K*. K azoknak a játékosoknak a száma, akiknek a jelentkezése új, vagy más a státusza, mint amikor a fület utoljára megnyitotta; a szerep- vagy megjegyzéscsere nem számít, egy játékos több váltása is 1. A saját és az általa felvett jelentkezés nem számít, más officeré igen. A fül megnyitása nullázza, az esemény kiválasztása nem. Karakterenként mentve (`KodoTimesChar`), új karakteren és a guild első sikeres szinkronjáig a meglévő jelentkezések nem számítanak. Tagoknak, vázlatnál és elmúlt eseménynél nincs számláló, felugró hír és chatsor sincs. A 0.12.8 óta a role-összesítőben minden szerep (és az Összesen) ikonnal, egyenletesen elosztva és elválasztókkal áll, a lista fejlécében oszloponként ikon, a sorokban a név előtt a class ikonja, a szerep előtt a szerep ikonja, a *Jön* előtt pipa látszik, a sorok csíkosak; az officer felvevő doboza *Jelentkezés* címet és szélesebb, egyenlő közű gombokat kapott.
- **Ütközés:** ha két officer egyszerre szerkeszti ugyanazt az eseményt, minden kliens ugyanazt a változatot tartja meg, és az eseményen *Ütközés* jelzés látszik; a tooltip az elvetett változatot is megnevezi.
- **Roster (0.12.0):** az esemény **Roster (x/méret)** fülén az officer csapatokba (a méret / 5 csapat, egyenként legfeljebb 5 fő) és a tartalékba osztja a játékosokat. Bal oldalt a még be nem osztott *Jön* és *Talán* jelentkezők, alattuk a *Név* mező és a **Felvétel** gomb: így bármelyik guildtag felvehető, jelentkezés nélkül is, nem guildtag viszont nem. A 0.12.9 óta gépelés közben a mező alatt a passzoló guildtagok listája jelenik meg (ahogy a Jelentkezők fülön); a választott név a mezőbe kerül, a **Felvétel** veszi fel. A kijelölt játékos szerepe (Tank / Gyógyító / DPS) és csapata (1–8, *Tartalék*) gombbal állítható, az **Eltávolítás** kiveszi. A változás csak a **Mentés** gombbal megy el a guildnek, az **Elvetés** visszaáll a mentettre. A rostert csak officer menti: a tag szerzőjű vagy hibás (6 fő egy csapatban, ismeretlen szerep) rostert minden kliens eldobja, a vázlat esemény rosterét csak az officerek látják. Másnak a fül csak olvasható. Ha van roster, az Áttekintés **Roster állapot** blokkja és a létszám a csapatokat számolja (a tartalékot nem), különben a jelentkezőket. A **Roster** fő fül a kiválasztott (kiválasztás nélkül a következő publikált közelgő) raid csapatait és tartalékát mutatja, csak olvashatóan.
- **Jelentkezési sorrend (0.16.3):** a **Jelentkezők** fül listájának első, **#** oszlopa a *Jön* és *Talán* jelentkezőket (60-as szinttől) számozza 1, 2, 3… a jelentkezésük sorrendjében; a számra mutatva a jelentkezés pontos ideje látszik. A *Nem jön*, a visszavont és a 60 alatti jelentkezés nem kap számot. A megjegyzés, a szerep, a spec és a *Jön* / *Talán* váltás nem mozdít a helyén; aki visszavonja vagy nemet mond, majd újra jelentkezik, a sor végére kerül, az officer által felvett tag a felvétel pillanatában jelentkezett. A **#** fejlécre kattintva a lista jelentkezési sorrendbe áll (a *Lejelentkezett* blokk továbbra is alul), újra kattintva visszaáll; ez csak helyi. A jelentkezés új, nem kötelező mezőt kap (mikor jelentkezett), amit a régebbi verzió is elfogad, de a saját mentésével elhagy: ilyenkor, és a 0.16.3 előtti jelentkezéseknél, az utolsó mentés ideje számít, ezért a sorrend csak a 0.16.3-vel leadott jelentkezéseknél megbízható.
- **Lejelentkezés a rosterről (0.15.1):** ha egy beosztott játékos a roster mentése után *Visszavonom*-ot vagy *Nem jövök*-et nyom, vagy egy officer a **Jelentkezők** fülön *Nem jön*-re állítja, minden 0.15.1-es kliensen azonnal lekerül a csapatából, új roster-mentés nélkül (a rostert csak officer írhatja, ezért ezt minden kliens maga dönti el a roster mentési idejéből és a jelentkezésből). Nem számít bele a **Roster állapot**ba, a *Roster (x/méret)* címbe, a **Roster** fő fül létszámába és a buffokba; nála nincs *Beosztva* jelvény, felirat és *RAIDBEOSZTÁS* hír. A **Roster** fülön és a **Roster** fő fülön a csapatok fölött mindenkinek látható **Lejelentkezett** blokk listázza: név, korábbi hely (*2. csapat* vagy *Tartalék*) és *Visszavonta* / *Nem jön*. Ha újra jelentkezik (*Jön* / *Talán*), a be nem osztott jelentkezők közé kerül, nem a régi helyére; az officer újra beoszthatja. Az officer következő **Mentés**e (ilyenkor változtatás nélkül is aktív) a lejelentkezetteket a mentett rosterből is kiveszi. Akit jelentkezés nélkül vettek fel, arra ez nem vonatkozik. Új felugró hír vagy chatsor nincs, az officer a megszokott *+1*-et látja. A jelentkezés új, nem kötelező mezőt kap (mikor jelentkezett le utoljára), amit a régebbi verzió is elfogad; a régebbi verzió viszont a lejelentkezettet a csapatában mutatja, amíg egy 0.15.1-es officer nem ment.
- **Meghívás a rosterből (0.16.0):** az esemény **Roster** fülén, a csapatok alatt az officer (aki eseményt is létrehozhat) az **Invite** gombbal a kijelölt játékost, a **Mass invite** gombbal a mentett roster csapatainak minden online tagját hívja meg a játékbeli csoportba, aki még nincs benne és ebben a munkamenetben nem kapott invite-ot; a tartalékot soha. Két raides eseményen a Mass invite helyett **A raid invite** és **B raid invite**, mindegyik csak a saját raidje csapataival (a két raidet két officer vezeti, mindegyik a saját csoportjába hív). Csoport nélkül legfeljebb 4 invite megy ki; amint valaki belépett, és többen jönnek, mint amennyi egy partyba fér, a csoport egyszer raiddé alakul, és a többiek is invite-ot kapnak (0,2 mp-enként egy). A gombok szürkék, és rámutatva megmondják az okát, ha csoportban vagy, de nem te vagy a vezető vagy a segéd, ha a rosteren nem mentett változás van (*Mentsd el előbb a rostert*: mindig a mentett roster megy), ha nincs mentett roster, ha a játék nem engedi az addonnak a meghívást, vagy ha nincs kit meghívni; az Invite tartalékos, offline vagy már bent lévő játékosnál is. Az első invite után a csapatok sorai a szerep helyett az állapotot mutatják: *Bent*, *Invite elküldve*, *Offline*, vagy a játék elutasító üzenete szerint *Elutasította*, *Más csoportban van*, *Nem található*, *Ignorál* (keskeny dobozban rövidítve, rámutatva teljesen). Az állapot csak helyi: nem mentődik, nem szinkronizálódik, a roster és a jelentkezések nem változnak, és az addon nem ír a chatbe. Tagok egyik gombot sem látják.
- **Beosztás hír (0.12.0):** ha egy közelgő, publikált raidnél egy officer beoszt egy csapatba, átrak egy másikba, tartalékba tesz vagy kivesz a rosterből, *RAIDBEOSZTÁS* felugró hírt kapsz (a raid ikonjával). Rosterváltozatonként egyszer szól; múltbeli raidnél, vázlatnál, kikapcsolt Kodo Times-szal vagy a beállítások *Raid-beosztás* kapcsolójával kikapcsolva nem. A **Közelgő raidek** során *Beosztva* (vagy *Tartalék*) jelvény, a jelentkezősávban „Beosztva: 2. csapat · Tank” vagy „Tartalék” felirat látszik.
- **Két raid egy eseményen (0.12.11):** a 10 és 20 fős esemény űrlapján a méret mellett **Raidek száma** (1 / 2; 40 főnél nincs, ott mindig 1). Két raidnél mindenki egyszer jelentkezik az eseményre, és az officer a **Roster** fülön egy *A raid* és egy *B raid* csapataiba osztja őket: mindkettőben annyi csapat van, amennyi a méretnek jár (10 fő: A1, A2, B1, B2; 20 fő: A1–A4, B1–B4), a *Tartalék* közös. A méret és a role-célok raidenként értendők: a fejlécben és a listában „10 fő × 2”, a fül címe „Roster (x/20)”, a Jelentkezők összesítője és a Roster állapot a méret és a célok kétszereséhez mér. A beosztott tag a jelentkezősávban „Beosztva: B raid · 1. csapat · Tank” feliratot és ugyanígy szóló *RAIDBEOSZTÁS* hírt kap; az A-ból B-be rakás csapatváltás. A **Buffok** fül és a *Raid buff lefedettség* blokk roster esetén raidenként külön mutatja a buffokat (amit csak az A raidben ad valaki, az a B raidben *Hiányzik*); roster nélkül egy lista marad a jelentkezőkből. A roster formája nem változott (a B raid csapatai a 3–4., 20 főnél az 5–8. csapat). **Fontos:** két raidet csak akkor használjatok, ha minden officer és tag 0.12.11-re frissített: a régebbi verzió az ilyen rostert (B raidbe osztott játékossal) eldobja, így nála a roster és a beosztás hír nem jelenik meg, egy régebbi officer pedig nem tudja menteni.
- **Buffok (0.12.0):** a **Buffok** fül és az Áttekintés **Raid buff lefedettség** blokkja a roster csapataiból, roster nélkül a *Jön* és *Talán* jelentkezőkből mutatja, mely raidbuffok vannak meg (*Megvan*, ki adja), melyek talentfüggők (*Valószínű*: a kliens nem látja a talenteket; a Leader of the Pack csak DPS-szerepű druidától) és melyek hiányoznak (*Hiányzik*). A shaman totemek és a paladin blessingek a saját frakciódnál, a másikéi csak akkor látszanak, ha van, aki adja.
- **Taktika (0.12.0):** az esemény **Infó / Taktika** fülén és a **Taktikák** fő fülön. Az Onyxia's Lairhez a három fázis (100–65%, 65–40%, 40–0%) a tank, a gyógyító és a DPS teendőivel, a *Szükséges* lista (consumable-ök ikonnal) és egy saját rajzolású vázlat a teremről (`Textures/onyxia_map.tga`, a `tools/make_onyxia_map.py` rajzolja). A szöveg „Classic alapján, WoW Forever-ben eltérhet” jelölésű. Az Áttekintés *Raid infó* blokkjában a **Taktika megnyitása** és a **Bossok (N)** gomb erre a fülre visz; a Bossok csak taktikával rendelkező raidnél aktív. A 0.14.0 óta a Barrow Deeps (Winterspring, 8 boss) taktikája bossonként szerepel: a vázlat és a szöveg fölött nyolc bossgomb (Chillhowl, Elder Tangleclaw, Khalith the Dreadspinner, Well of Sorrow, Amethrax, Del'lynar Songwood, Ravus and Darlissa, Sonya Darkhallow). Az öt nyitott bossnál saját vázlat (`Textures/barrow_*.tga`, a `tools/make_barrow_maps.py` rajzolja), Szükséges lista, leírás és Tank / Gyógyító / DPS teendők; a zárt börtönajtó mögötti utolsó három szürke gomb, „Zárt ajtó mögött – még nincs taktika” felirattal. A szöveg a guild jegyzetei és nyilvános leírások alapján a december 10-i nerf utáni WoW Forevert írja le.
- Az adatok `/reload` és újraindítás után is megmaradnak, guildenként és realmenként külön (`KodoTimesDB.raid`).

Korlátozások:

- A Hyjal Summit taktikája és bossnevei még üresek („Még nincs taktika”): ezeket a guild később tölti fel. A Barrow Deeps-taktika a megjelenés utáni hetek leírásaiból és a december 10-i nerf utáni állapotból készült, a további hangolással elavulhat; egyes adatai (Khalith, Well of Sorrow, Amethrax) egyetlen forrásból valók, a vázlatok pedig a szövegből rajzolt sémák, nem a valódi termek. Az Onyxia-taktika a Classic leírásokból készült, a WoW Forever-ben (küszöbök, Deep Breath, fear) eltérhet.
- A roster mentése magától senkit nem tesz csoportba, és a jelentkezést sem módosítja; a csoportot az officer a 0.16.0 óta a Roster fül meghívó gombjaival hívja össze. Hogy a WoW Forever kliens engedi-e az addonnak a meghívást és a raiddé alakítást, és a kétrészes neveket szóközzel vagy kötőjellel várja-e, még nincs a játékban kipróbálva; ha nem engedi, a gombok szürkék maradnak, és kézzel kell meghívni. Raidcsoportokat (subgroup) az addon nem állít.
- A 0.12.0 és a 0.14.0 új textúrát hoz: frissítés után a klienst teljesen újra kell indítani, a `/reload` nem elég.
- A szinkronhoz legalább egy online, addont használó guildtag kell. A jogosultságot a kliensek a rekord szerzőjének guildrangja alapján, a guild roster szerint ellenőrzik; aláírás nincs, így egy módosított kliens szerzőnek más nevét is megadhatja.
- A raid ikonjai a játék saját ikonjai. A Barrow Deeps helyszíne a guild által használt winterspringi bejárat.
- Az ablak a játékban még nem volt kipróbálva: a viselkedését Lua 5.1-ben, a WoW API csonkjaival futó ellenőrzések igazolják.

## Beállítások és parancsok

A beállítópanel a **Beállítások → Kiegészítők → Kodo Times** oldalon vagy a `/kodo opciok` paranccsal érhető el. Két oszlopban tartalmazza a hír-, küldési, térképes és grafikai kapcsolókat.

| Parancs | Művelet |
| --- | --- |
| `/kodo` | Állapot és súgó (a régi `/mpal` és `/pals` is működik) |
| `/kodo opciok` | Beállítások |
| `/kodo test` | Helyi mintahírek |
| `/kodo move` | Felugró ablak mozgatása és méretezése (sarok / görgő) |
| `/kodo time 8` | Megjelenítési idő: 8 másodperc |
| `/kodo sound` | Hang kapcsolása |
| `/kodo volume 50` / `/kodo hangero 50` | Az addon hangjainak hangereje: 50% |
| `/kodo chat` | Chatbe kiírás kapcsolása (a névre kattintva suttogás) |
| `/kodo self` | Saját hírek megjelenítésének kapcsolása |
| `/kodo guild` / `/kodo group` / `/kodo friends` | Küldés kapcsolása az adott kapcsolatok felé |
| `/kodo ping <név>` | Kapcsolat ellenőrzése egy társsal |
| `/kodo diag` | Kapcsolati és helyzetdiagnosztika |
| `/kodo debug` | Küldési és fogadási hibakereső kiírás kapcsolása |
| `/kodo hol` | Ismert társak helyzetének listája |
| `/kodo map` | Térképjelölők kapcsolása |
| `/kodo share` | Saját hely megosztásának kapcsolása |
| `/kodo nevek` | Térképes nevek kapcsolása |
| `/kodo raid` | Raid Management ablak megnyitása és bezárása |
| `/kodo raidhir` | Hírek küldése raidben / PvP-területeken |
| `/kodo welcome` | Üdvözlőablak megnyitása |
| `/kodo legend` | Kasztlegendák listázása |
| `/kodo legend <class> <név> <cím>` | Kasztlegenda beállítása |
| `/kodo on` / `/kodo off` | Addon be- és kikapcsolása |

### Grafikai kapcsolók

A `/kodo weed` a sűrűbb, távolabb látszó növényzetet kapcsolja (`groundEffectDensity 256`, `groundEffectFade 370`, `groundEffectDist 500`). A `/kodo feny` a „Jó fények” profilt kapcsolja (`Contrast 80`, `Brightness 49`, `Gamma 1.2`). Kikapcsoláskor a kliens alapértékeit, illetve ha azok nem kérdezhetők le, a korábban eltárolt értékeket használja.

## Kompatibilitás és ellenőrzés

A célkliens **WoW Forever**, a TOC Interface-értéke **16001**. A mentések neve `KodoTimesDB` és karakterenként `KodoTimesChar`; a 0.9.x-es `MotevePalsDB`/`MotevePalsChar` mentést a 0.10.3 óta nem olvassa. A TOC `OptionalDeps: MotevePals` sora csak a betöltési sorrendet állítja: így egy bent maradt régi, teljes addon előbb töltődik be, és a Kodo Times csendben marad mellette. A címek és a medálok a csomagban lévő Marcellus betűtípust használják, mert a játék Morpheus betűjéből hiányzik az Ő/Ű.

A csomag a fenti aktuális verzió forrásából készül. Feltöltés előtt a fájlok azonosságát, a Lua-szintaxist és a ZIP tartalmát ellenőriztük. Az élő játékbeli működést és a játékosok közötti üzenetküldést a feltöltéskor nem teszteltük újra. A kliens és a szerver korlátozásai befolyásolhatják az üzenetek és helyzetadatok kézbesítését.

## Hibajelentés és források

Hibát az [Issues oldalon](https://github.com/zolesz05/Kodo-Times/issues) jelezhetsz. Add meg a kliens és az addon verzióját, a reprodukálás lépéseit és az érintett hír- vagy térképfunkciót. Kapcsolati hibánál a `/kodo diag` kimenete segíthet.

A teljes addon a [KodoTimes](KodoTimes/) mappában található. A [részletes leírás és változásnapló](KodoTimes/README.txt) a korábbi változásokat is felsorolja. A Marcellus és Barlow betűtípusok SIL Open Font License fájljai a `KodoTimes/Fonts/` mappában szerepelnek.

## Csomag frissítése

A telepíthető ZIP-et a GitHub Actions építi a `main` ágból, kézzel nem kell újraépíteni vagy feltölteni:

1. Az addon (`KodoTimes/` mappa) minden változásánál emeld a verziót a `KodoTimes/KodoTimes.toc` `## Version` sorában és a `KodoTimes/README.txt` első sorában, és írj a változásnaplóba egy `<verzió>:` bejegyzést.
2. A pull requesten a `checks` workflow lefuttatja az összes `tools/check_*.py` szkriptet, és piros lesz, ha a `KodoTimes/` alatt változott valami, de a verzió nem emelkedett.
3. A merge után a `release` workflow létrehozza a `v<verzió>` kiadást a `KodoTimes.zip` fájllal, a változásnapló-bejegyzéssel mint kiadási jegyzettel. Ha a `v<verzió>` tag már létezik, nem csinál semmit.

A verzió fejlécét, a változásnapló-bejegyzést és a verzióemelést helyben így ellenőrzi (`--notes`: a kiadási jegyzet):

```sh
python tools/check_version.py --base origin/main
python tools/check_version.py --notes
```

A ZIP helyben is elkészíthető, a `dist/KodoTimes.zip` fájlba (ezt a git nem követi):

```sh
python tools/package_addon.py
```

Az addon hangerő-kezelését (mentés, 0/100%, a kölcsönvett hangcsatorna visszaállítása, `/kodo volume`, beállítópanel) Lua 5.1-ben, a WoW API csonkjaival futtatva ellenőrzi:

```sh
uv run --with lupa python tools/check_volume.py
```

A chatbe írt hírek névlinkjét (kasztszín, suttogási cél, más realmről érkezőnél a realm is, a felugró szöveg változatlan) így ellenőrzi:

```sh
uv run --with lupa python tools/check_chatlink.py
```

Az első indításkor felugró üdvözlő ablak szövegeit, a cím és a leírás betűméretének kicsinyítését (hogy kiférjen a sávba) és a gombok működését (csatornába nem léptet) így ellenőrzi:

```sh
uv run --with lupa python tools/check_welcome.py
```

A telepítést (a TOC, a ZIP-ben csak a `KodoTimes` mappa, nincs `MotevePals` mappa, friss telepítésnél alapértékek és üdvözlőablak, a régi 0.9.x mentést figyelmen kívül hagyja és érintetlenül hagyja, a mentett méret megmarad, régi addon mellett csendes mód a mappa törlésére figyelmeztetve), a megtartott `MOTEVEPAL` üzenetelőtagot és a `/kodo` `/mpal` `/pals` parancsot így ellenőrzi:

```sh
uv run --with lupa python tools/check_install.py
```

A Raid Management adatmodelljét és jogosultságait (katalógus és role-célok, `KodoTimesDB.raid` guildenként és realmenként, hibás esemény nem menthető és a mező jelölve van, csak a rank 0 officer, tag szerzőjű bejövő esemény eldobva, `/kodo raid` és `/kodo raidhir`, minimap gomb, mentett ablakhely és -méret, a Roster, Buffok, Taktikák és Infó / Taktika már nem „Hamarosan”, magyar feliratok, csak Theme.lua elemek), illetve a szinkronját (vázlat és publikálás, 255 bájtos darabok, token-bucket, csak GUILD, HELLO utáni pótlás tombstone-okkal, duplikátum és ismeretlen protokollverzió, noSource és Újraszinkronizálás, lassan érkező nagy szinkron noSource nélkül, késve megjött adat a feladás után, a 0.16.2 óta a saját mentés a tömeges szinkronforgalom előtt a sebességkorláton belül, a feladott üzenet minden darabja kikerül a sorból, a 120+ darabos lassan érkező üzenet összeáll, 60 mp csend után eldobva, ütköző officer-szerkesztések) így ellenőrzi:

```sh
uv run --with lupa python tools/check_raid_data.py
uv run --with lupa python tools/check_raid_sync.py
```

Az officer-rangokat és az esemény életútját (rangbeállítás nélkül csak a rank 0 officer, a GM által kijelölt rang a fogadó klienseken is officer, nem GM szerzőjű rangbeállítás eldobva, a Beállítások fül nem GM-nek csak olvasható, Lezárás / Újranyitás / Lemondás / Befejezés és a szinkronjuk, a jelentkezősáv lezárva tiltott és újranyitva aktív, a lezárás előtti jelentkezés a később szinkronizáló kliensen is megmarad, Korábbi raidek, tag szerzőjű státuszmódosítás eldobva, a fül szinkronállapota és Újraszinkronizálás gombja) így ellenőrzi:

```sh
uv run --with lupa python tools/check_raid_admin.py
```

A jelentkezést (Jön / Talán / Nem jön szereppel és megjegyzéssel, REC üzenetként a guildnek, módosítás és visszavonás a határidőig, eseményenként egy rekord játékosonként, a más nevében, más azonosítóval, határidő után keltezett vagy nem nyitott eseményre szóló jelentkezés eldobása, a Jelentkezők (N) fül és a role-összesítő, a méretnél több jelentkező, a szürke jelentkezősáv és az oka; 0.12.3: az officer felvett jelentkezője, amit minden kliens elfogadja és a tag később módosíthat, a tag más nevében küldött jelentkezésének eldobása, lezárt eseményre nincs felvétel; 0.12.5: 60 alatt tiltott sáv és elutasított jelentkezés, a 60 alatti jelentkezés szürkén és számolás nélkül, a guild roster szerinti 60-as szinttel újra számolva; 0.12.6: a spec választása a sávon és az officer ikonjaival, a mentett és szinkronizált spec, a más class specjének elutasítása, a spec ikonja a listában; 0.16.2: az eseménye előtt érkező jelentkezés félretéve, az esemény megérkezésekor ugyanazokkal a szabályokkal elbírálva és a Jelentkezők fülön, a hamisak eldobva, a meg nem jött eseményé a következő teljes szinkron végén eldobva) így ellenőrzi:

```sh
uv run --with lupa python tools/check_raid_signups.py
```

Az officerek olvasatlan-számlálóját (új jelentkezés, visszavonás és státuszváltás +1, a szerep- és megjegyzéscsere nem, egy játékos több váltása 1, a saját és a saját felvétel nem, más officeré igen, az első szinkronig és új karakteren nincs olvasatlan, az Áttekintés nem, a Jelentkezők fül nulláz, /reload után megmarad, a törölt és ismeretlen események kitakarítva, tagnak, vázlatnál és elmúlt eseménynél nincs számláló, a Beosztva jelvény mellett is látszik, nincs felugró hír és chatsor) így ellenőrzi:

```sh
uv run --with lupa python tools/check_raid_signup_badge.py
```

A raid ablak elrendezését (0.12.8: alapméretben, officerként és tagként az összes eseményfülön, fő fülön, az űrlapon, lezárt és hosszú nevű eseménynél semmi nem fedi egymást és nem lóg ki a gombjából vagy dobozából; a betűk szélességét a csomagolt TTF fájlokból méri; a fejléc Lezárás / Lemondás / Befejezés sora a „10 fő” után kezdődik, szélesebb betűvel a dátum alá törik; a terv ikonjai, a role-összesítő elválasztói, a Jelentkezés doboz, a lista fejlécikonjai, class ikonjai, pipája és csíkozása; 0.13.0: ugyanez 880 × 680-on is, a raid_* textúrák a gombokon, paneleken, mezőkön, a kereten és a fejlécen, csak háttérrétegen, a gomb rámutatva, lenyomva és Hamarosan állapotban, az aktív fő fül vörös, az aktív eseményfül arany) így ellenőrzi:

```sh
uv run --with lupa python tools/check_raid_layout.py
```

A rostert (officer menti, a tag szerzőjű eldobva, 6 fő egy csapatban és ismeretlen szerep nem menthető, nem guildtag nem vehető fel, jelentkezés nélküli guildtag igen, a vázlat rosterét a tag nem látja, a Roster (x/méret) fül tagnak csak olvasható, a Roster állapot a csapatokból, a beosztás hír bekerüléskor, csapatváltáskor, tartaléknál és kikerüléskor, de nem ugyanarra a változatra, múltbeli vagy vázlat eseménynél és kikapcsolt Kodo Times-szal, a Beosztva jelvény és felirat, a Roster fő fül, 0.12.9: a névjavaslat kis- és nagybetű, realm és ékezet nélkül, kétrészes névnél mindkét részre, legfeljebb a megadott számú, a Roster és a Jelentkezők Név mezője alatt gépelés közben, kattintásra és nyilakkal + Enterrel kitöltve, a Jelentkezők fülön a spec-ikonokkal, Esc, üres mező, a fókusz elvesztése és lezárt esemény bezárja, 0.12.11: két raidnél A1–B2 / A1–B4 gombok, A és B raid fejléc, „Roster (x/20)”, „B raid · 1. csapat” a sávban és a hírben, egy raidnél a régi, 0.15.1: a roster mentése után visszavonó vagy nemet mondó beosztott új mentés nélkül lekerül, nem számít, nincs Beosztva és hír, a Lejelentkezett blokkban látszik, újrajelentkezve beosztatlan jelentkező, az officer Mentése kiveszi, a jelentkezés nélkül felvett és a régebbi kliens leftAt nélküli visszavonása is helyesen kezelve), a buffokat (rosterből és roster nélkül a Jön / Talán jelentkezőkből, Hiányzik, Valószínű, a Leader of the Pack csak DPS druidától, 0.12.11: két raidnél raidenként külön) és a taktikát (Onyxia három fázisa és a vázlatkép, a Bossok (1) és a Taktika megnyitása gomb, a többi raidnél „Még nincs taktika”, a TGA 512×512 és a rajzoló szkript ugyanazt a fájlt állítja elő) így ellenőrzi:

```sh
uv run --with lupa python tools/check_raid_roster.py
uv run --with lupa python tools/check_raid_buffs.py
uv run --with lupa python tools/check_raid_tactics.py
```

A rosterből való meghívást (0.16.0: az Invite a kijelölt online, csoporton kívüli csapattagot egyszer, a roster szerinti néven hívja meg, kétrészes nevet egészben; a Mass invite csak a csapatokat, a tartalékot soha, két raidnél az A raid invite és a B raid invite a saját raidjét; offline, már bent lévő és már meghívott játékos nem kap újra invite-ot; csoport nélkül 4 invite, a második belépő után egyszeri raiddé alakítás és a többiek; tag nem látja a gombokat; szürke gomb okkal: nem vezető vagy segéd, nem mentett változás, nincs mentett roster, nincs meghívó hívás a játékban; a sorok állapota Bent / Invite elküldve / Offline / elutasítás; nincs chat, a rekordok nem változnak) így ellenőrzi (a stub csoport-API rögzíti a hívásokat):

```sh
uv run --with lupa python tools/check_raid_invite.py
```

A szavazásokat (0.17.0: a tiszt szavazása eljut az online és a később belépő guildtagokhoz; a tag által írt szavazás-rekordot, a más nevében, ismeretlen válaszra, egyszeres szavazásnál két válaszra, üresen vagy a lejárat / lezárás után leadott szavazatot a fogadó eldobja, a lezárás előtt leadott, később érkezőt megtartja; a szavazás előtt érkező szavazat félretéve, majd elfogadva; módosítás után csak az új választás számít; a százalék a szavazók számához viszonyít; a lejárt szavazás új rekord nélkül a Lezártak közé kerül; szavazat után a válaszok és a típus zárolva, a cím, a kérdés és a lejárat szerkeszthető; a fül, a gombok és az űrlap) ugyanígy ellenőrzi:

```sh
uv run --with lupa python tools/check_raid_polls.py
```

Az Onyxia vázlatképet (`KodoTimes/Textures/onyxia_map.tga`) függőség nélküli Python-szkript rajzolja; újrarajzolás és ellenőrzés:

```sh
python tools/make_onyxia_map.py
python tools/make_onyxia_map.py --check
```

A Barrow Deeps öt bossvázlatát (0.14.0: `barrow_chillhowl`, `barrow_tangleclaw`, `barrow_khalith`, `barrow_wellofsorrow`, `barrow_amethrax`) ugyanígy függőség nélküli szkript rajzolja, a `tools/check_raid_tactics.py` bájtra összeveti:

```sh
python tools/make_barrow_maps.py
python tools/make_barrow_maps.py --check
```

A raid ablak anyagát (0.13.0: `raid_panel`, `raid_button`, `raid_inset`, `raid_frame`, `raid_header`) szintén függőség nélküli szkript rajzolja; a `tools/check_raid_textures.py` ellenőrzi, hogy 32 bites, tömörítetlen, kettő hatványa méretű TGA-k a `glow.tga` descriptor byte-jával, és hogy a szkript bájtra ugyanezeket rajzolja:

```sh
python tools/make_raid_textures.py
python tools/make_raid_textures.py --check
python tools/check_raid_textures.py
```

A megszűnt crew csatornát (semmi nem megy `CHANNEL`-re, a régi `db.crew` átkerül a `db.legacyCrew`-ba, minden karakter egyszer kilép a régi csatornából, a `/kodo crew` és a `/kodo ping` kiírása) így ellenőrzi:

```sh
uv run --with lupa python tools/check_crew.py
```

A betűtípusok ő/ű/Ő/Ű karaktereit (és hogy egy Lua-fájl se használja a Morpheust), illetve a régi nevek eltűnését így:

```sh
python tools/check_fonts.py
python tools/check_rename.py
```

A csomagoló ellenőrzi a TOC bejegyzéseit és a ZIP tartalmát, és csak a `KodoTimes` mappát teszi a ZIP-be (alapból `dist/KodoTimes.zip`, a `--out` kapcsolóval máshová). A `check_install.py` ugyanígy, ideiglenes mappába építi és vizsgálja a ZIP-et.
