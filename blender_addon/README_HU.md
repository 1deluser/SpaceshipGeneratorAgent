# Spaceship Generator — Blender addon

Procedurális, **mid-poly űrhajó-generátor Blenderhez** (4.2 / 4.3 / 4.4 / 4.5 / 5.0) —
**élő frissítéssel**: a csúszka mozgatására a hajó azonnal újraépül.
A **v1.5.0 („Overhaul 2”)** óta a generátor felületi foglaltsági rácsot
használ: minden panel, greeble, cső, szellőző, ablak, fegyver és radiátor előre
lefoglalja a maga helyét a törzsön, a pilótafülke környéke védett zóna, és minden
elem sagitta-kompenzált magassággal ül a valódi poligon-felületre — így nem lóg a
levegőben és nem süllyed a lemezek alá. A v1.4.0 („**Overhaul 1**”) óta minden
részlet, szárny és hajtómű egzakt tükörben épül, nincs hard limit egyetlen csúszkán
sem, és a törzs formákból, modulokból, facetált lapokból és lemezhézagokból áll össze.
Egy kattintásra felépül egy letisztult, aerodinamikus hajó: törzs, szárnyak,
hajtóművek, panelek, csövek, greeble-ök, pilótafülke, festés és animált lángok.
Minden paraméter csúszkával állítható, a generálás determinisztikus (mag-alapú).

A teljes kód saját, „clean-room” implementáció: nincs benne harmadik féltől
származó modell, textúra, szkript vagy márkanév. A geometria futásidőben,
matematikából épül fel (loftolt törzs, NACA-szelvényű szárnyak, esztergált
hajtóművek).

![Első példa](previews/preview_01_default.png)

---

## Telepítés

1. Töltsd le a `spaceship_generator_addon.zip` fájlt.
2. Blender → **Edit ▸ Preferences ▸ Add-ons** (4.2-ben: **Get Extensions** mellett a fogaskerék ▸ *Install from Disk…*).
3. Válaszd ki a zip-et. A „Spaceship Generator” bekapcsol.
4. Kész — nincs szükség külön .blend fájlra, bármelyik scene-ben működik.

> A zip **egyetlen** gyökér mappát tartalmaz (`spaceship_generator/`), így a
> Blender telepítője közvetlenül felismeri. Ne bontsd ki kézzel az `addons`
> mappába, hacsak nem akarod — a Preferences-es telepítés a javasolt út.

### Hol találod a panelt?

- **3D Viewport ▸ N oldalsáv ▸ „Spaceship” fül**, vagy
- **Properties ▸ Object ▸ „Spaceship Generator”** (alapból összecsukva), vagy
- **Properties ▸ Modifiers ▸ „Spaceship based geometry”** — ez a videóban látott
  modifier-fülnek megfelelő panel.

Mindhárom ugyanazt a paramétersort rajzolja ki.

---

## Munkafolyamat

1. Nyomd meg a **Generate Ship** gombot (a panel tetején).
2. Állítsd a csúszkákat — minden Generate újraépíti a hajót (a korábbi generált
   hajót automatikusan lecseréli).
3. **Randomize** — új véletlen mag (a stílus-csúszkák megmaradnak).
4. **Apply** — a hajó végleges, önálló objektummá válik (saját névvel), utána
   szabadon szerkeszthető, és a generátor már nem írja felül.
5. **Export GLB** — a kiválasztott hajót `.glb`-be menti (a .blend mellé, vagy
   mentetlen fájl esetén a temp mappába).

A generált hajó a **„Spaceship Generator”** kollekcióba kerül. A lángok külön
objektumok, a hajó gyerekei, így a hajóval együtt mozognak.

---

## Paraméterek

### 1 — Main Shape (fő forma)

| Paraméter | Mit csinál |
|---|---|
| Main Seed | A generátor magja. Ugyanaz a mag + ugyanazok a csúszkák = ugyanaz a hajó. |
| Shape Amount | Hány kiegészítő hajótest-dudor (blister) kerüljön a törzsre, tükrözött párban. |
| Shape Scale | A dudorok mérete. |
| Random Scale | Mennyire térjenek el egymástól a dudorok. |
| Offset | A dudorok kiülésének iránya (befelé / kifelé). |
| Quality | Low / Mid / High hálósűrűség (a törzs gyűrű- és keresztmetszet-száma). |

**Base Hull** (összecsukható): Length, Width, Height, Roundness, Nose, Tail
Taper, Spine Curve, Flat Belly — a törzs arányai és profilja.

### 2–3 — Main / Secondary Engines

- **Type**: *Linear* (szívócsatornás), *Ion ring* (fénygyűrűs), *Vector cluster*
  (három fúvókás köteg).
- **Model**: 4 anyag/szín-variáns családonként (`Model 1…4`).
- **Amount**: fő hajtóművek száma (1–4), illetve segéd hajtómű **párok** száma (0–3).
- **Scale / Spread / Offset X-Y-Z**: méret, széttartás, eltolás.

A fő hajtóművek a farok alá, a segéd hajtóművek a törzs oldalára (szárnytőhöz)
kerülnek, a fúvókáknál fénylő koronggal.

### 4–5 — Big / Small Wings

- **Enable**: be/ki.
- **Wing Amount**: szárnyak száma oldalanként (tükrözött párban épülnek).
- **Wing Scale**: fesztáv és húr.
- **Wing Angle**: állásszög (felfelé pozitív).
- **X Shape Rotation**: X-elrendezés — a szárnyak négyes osztásban fordulnak el
  (X-szárny kinézet 2+ szárnynál).

A szárnyak NACA-jellegű, ívelt szelvényből loftolt felületek, a külső harmaduk
festésszínt kap. A faroknál két, kifelé döntött vezérsík mindig épül.

### 6–9 — Random Booleans / Panels / Pipes / Greebles

| Paraméter | Mit csinál |
|---|---|
| Disable All Booleans | Kikapcsolja a dudorokat és mélyedéseket. |
| Amount / Scale / Randomness | A dudorok (domború félgömb) és mélyedések (sötét kráter) mennyisége, mérete, szórása. |
| Panels: Amount / Scale / Randomness | A törzsre simuló, kiemelt panelszeletek. |
| Pipes: Length / Radius / Amount | A törzs felületét követő csövek. |
| Greebles: Amount / Scale | Apró dobozok, hengerek, kupolák. |
| Disable All Details | Egy kapcsolóval kikapcsol minden díszítőelemet (gyors előnézethez). |
| Canopy | A pilótafülke mérete. |

### 10 — Paint

- **Main Color** — a törzs alapszíne.
- **Paint Pattern** — a festésminta (háti sáv + szárnyvégek) színe.
- **Name Color** — a hajónév/kiegészítő szín (oldalsó csíkok, kisebb panelek).
- **Metallic / Roughness** — Principled BSDF értékek, „Multiply” matek-nodeokon
  keresztül, ahogy a videóban.
- **Top Gradient** — felülről lefelé tartó színátmenet ereje (ColorRamp + Generated
  koordináta).
- **Bump** — felületi zaj (Noise → Bump) erőssége.
- **Thrust Color** — a hajtóműfény színe.

Az anyagok egy **„SG Paint Controls”** nevű, címkézett node groupból kapják az
értékeket, így egy helyen állíthatók.

### 11–12 — Ship Name / Animation

- **Name** — a hajó neve (objektumnév az Apply után, GLB fájlnév az exportnál).
- **Engine Animation** — a lángok lüktetése (keyframe-elt scale, ciklikus
  F-curve módosítóval) + a hajtóműfény erősség-animációja, 96 képkockás ciklus.
- **Flame Pulse / Flame Length** — a lüktetés ereje és a láng hossza.

---

## Hogyan épül fel a hajó (kód)

```
spaceship_generator/
├── __init__.py          # bl_info, register/unregister
├── props.py             # PropertyGroup + alapértékek + UI-elrendezés
├── operators.py         # Generate / Randomize / Apply / Delete / Export GLB
├── panels.py            # N-panel, Object panel, Modifier-fül panel
└── generator/
    ├── rng.py           # determinisztikus FNV-xorshift generátor + easing
    ├── mesh.py          # MeshBuilder (anyag-index, smooth flag), vektor-matek
    ├── hull.py          # loftolt szuperellipszis-törzs, festésréteg, dudorok
    ├── wings.py         # NACA-szelvény, sweep/dihedral/csavarás, szárnykészletek
    ├── engines.py       # esztergált hajtóművek (3 család × 4 modell), tóruszok
    ├── details.py       # pilótafülke, csövek, panelek, greeble-ök, dudorok
    ├── materials.py     # Principled anyagok, node group, gradiens, bump
    └── build.py         # összeállítás → Blender mesh objektumok + animáció
```

A geometria nagy része `bpy`-mentes, tiszta matematika — ezért gyors és
tesztelhető. A törzs keresztmetszete szuperellipszis, a pontok ívhossz szerint
egyenletesen oszlanak el (szép sima árnyalás). A háló minden face-e anyagindexet
és smooth-flaget kap, a végén `bmesh` újraszámolja a normálisokat.

**Teljesítmény:** a sűrűbb alap-beállítás miatt a kész hajó ~24–29 ezer poligon
(Low 24k / Mid 27k / High 29k — a minőség a hálófelbontást és a részletek
számát is skálázza). Egy generálás tipikusan 0,15–0,3 másodperc.

---

## Változások

### v1.8.0 — részlet-átépítés: csőkötegek, árbocok, dudorok

- **Csövek = kötegek.** A fő cső mellé 0–2 vékonyabb kísérőcső kerül, a
  köteget mindkét végén **osztófej (manifold)** fogja össze — így a csővezetés
  szerelt rendszernek látszik, nem egy magányos rúdnak.
- **Nyeregkonzolok.** A korábbi „oszlop + gyűrű” (korlát-baluszter) helyett
  széles, rövid gépészeti talp fogja a csövet, a végeken pedig **karimás
  fitting** (lemez + gallér) ül a bőrön.
- **Csak a hajóoldalakon.** A csövek a hátgerincen már nem futnak végig (az
  olvasódott „korlátnak”), csak a flanksávban, rövid keresztszökelléssel a
  kanyaroknál; hosszú futás nem mehet át a kabinon vagy övgyűrűn.
- **Antennák újraépítve.** Lépcsős talapzat + háromlábú merevítés + kúposodó,
  két szakaszos árboc + valódi műszerfej: vagy **szenzorkar** szkennelő
  fejjel és ostorantennával, vagy **tányér** (járom, perem, feed-horn).
- **Dudorok.** Minden dudor süllyesztett **gallérba** ül, **elliptikus**,
  áramvonalas profillal (nem ragasztott félgömb), és klaszterezve
  (szervizgerinc, hajtómű-környék) kerül a testre — foglaltsági ráccsal,
  hogy ne csússzanak egymásra.
- **Greeble-ök „társai”.** A fő egység mellé 0–2 kisebb elem (tartály,
  bekötődoboz kábelcsonkkal, lépcsős blokk) kerül, mert a gépészet valódi
  hajón is szettekben érkezik.
- **Alapértékek:** `Bumps Amount` 0.8 → azonos csúszka mellett 26 helyett
  ~26 próbálkozás/elem (sűrűbb, de rendezett dudorozás).

### v1.7.0 — tiszta kabin, vezetett csövek, kábelek

- **Kabin javítás.** Kikerült a két keresztmerevítő rúd az üvegből és a kabin
  elé/ala parkolt lemez — a pilótafülke most egyetlen tiszta buborék, a
  gumitömítés-gyűrűvel.
- **Csövek új vonalvezetéssel.** A girbe-gurba, szinuszos csövek helyett
  mérnöki útvonal: fitting a bőrön → felfutás → **hosszú egyenes szakasz** →
  **90°-os kanyarok** (`90° Bends` csúszka, 0–3) → lefutás és újra érintkezés a
  hajótesttel. A cső végig állandó magasságban követi a (görbült) felületet, a
  konzolok pedig ténylegesen a testhez rögzítik.
- **Kábelek (új elemcsalád).** `Cables` szekció: `Amount`, `Thickness`,
  `Color`. A kábelek random helyre kerülnek, de **végig a felületen fekszenek**
  (a cső sugara a stand-off), bilincsekkel rögzítve; saját anyaguk van
  (`SG Cable`), aminek a színét a `Color` csúszka állítja.
- **Panelek árnyékvonala.** A lemezek alatt sötét perem fut ki, így a panel
  valódi lemeznek látszik, nem a felületre ragasztott foltnak.
- **Alapértékek:** `Pipes Amount` 1 → 3, `Pipe Radius` 1.2, `Panel Protrusion`
  1.35, `Cable Thickness` 1.2.

### v1.6.0 „Overhaul 3” — felületi nyelv: övgyűrűk, keretezett panelek, klaszterek

![Overhaul 3](previews/v160_overhaul3.png)

- **Strukturális övgyűrűk (`Trim Bands`).** A törzs mostantól 3–5 vastag,
  letört élű szerkezeti övet kap (a modulhatárokon és fix állomásokon). Minden öv
  három külön csíkra bontva épül (emelkedő letörés, korona, lefutó letörés), ezért
  az élek **élesek** maradnak, nem olvadnak el a simított árnyalásban. Ez az a
  részlet, amitől a loftolt törzs összeszerelt szerkezetnek látszik.
- **Keretezett, süllyesztett panelek (`Panel Style`).** Új panelmotívum: emelt
  keret + alacsonyabban fekvő belső lemez + sarok-csavarok. A `Panel Style`
  csúszkával váltható: *Framed inset* / *Raised plate* / *Mixed*.
- **Rácsos panelkiosztás.** A panelek már nem véletlenszerűen szóródnak, hanem
  sorokba és oszlopokba rendeződnek (a törzs hossza mentén 3–9 sor, körben 2–6
  oszlop, következetes hézagokkal) — ez adja a „tervezett" lemezelést.
  A panelek és a greeble-ök automatikusan kikerülik az övgyűrűket.
- **Klaszterezett greeble-ök (`Clustering`).** A gépezet oda kerül, ahol egy
  valódi hajón van: hajtóműgondola, hangár, középső szervizgerinc, szenzordek.
  A `Clustering` csúszkával 0 (egyenletes) és 1 (csoportos) között állítható —
  a sűrű/üres ritmus az, ami a „AI-szerű" hatást megszünteti.
- **Szárny-gyökér fairing.** A szárny gyökere megvastagodik és hosszabb lesz
  („root glove"), így a szárny a törzsből nő ki, nem bele van dugva.
- **Új torony-modell.** Forgó dob + páncélozott test + homloklemez (mantlet),
  csőgallérral és csőszájfékkel, oldalsó optikával és lőszer-adagoló csővel
  (TURRET és PD méretben).
- **Mérve:** 45 véletlen konfiguráció hiba nélkül, 16 655 – 31 003 poligon;
  részlet-tükörszimmetria 99,2–100 %.

### v1.5.0 „Overhaul 2” — illesztés, foglaltsági rács, sok új változat

- **Felületi foglaltsági rács (`SurfaceGrid`).** Minden felületi elem — panel,
  greeble, dudor, szellőző, ablak, fénycsík, antenna, fegyver, radiátor, RCS,
  konténer — a `(t, θ)` törzs-koordinátán előre *lefoglalja* a lábnyomát. A rács
  mind-vagy-semmit dönt: ha a hely foglalt, az elem máshova kerül vagy kimarad.
  Ettől szűnt meg a „minden egymásra csúszik” hatás.
- **Pilótafülke-védett zóna.** A kabin 6 állomása körül (±0,95 radián) foglalt
  sáv van, ezért cső, panel, fegyver nem fut bele az üvegbe. A kabin maga
  csúszkával mozgatható (pozíció, méret, forma) — nem random elem.
- **Sagitta-kompenzáció.** A törzs analitikus felülete és a tényleges
  poligon-háló közötti különbséget (`sagitta`) minden elem kompenzálja, ezért a
  panelek/dudorok a valódi lapra ülnek, nem félig a lemez alá.
- **Állítható kiemelkedés (stand-off).** Új csúszkák: `Panel Lift`,
  `Greeble Lift`, `Bump Height`, `Vent Depth`, `Window Lift`,
  `Pipe Protrusion`, `Pipe Wander` — a véletlen elemek is szabályozottan
  emelkednek ki a felületből.
- **Illesztési logika.** Hajtómű: collar csak akkor, ha a hajtómű a törzsbe ér,
  pylon ha kint áll, félig kilógó hajtóműnél is szépen ül. Szárny-gyökér,
  fegyver-talapzat, radiátor-szárny és RCS-dob mind a felszínre simul.
- **Szárnyak:** 8 planform — DELTA, SWEPT, STRAIGHT, ELLIPTICAL, FORWARD,
  SCYTHE, **BAT**, **LAMBDA** — farok- és hasi úszókkal, páros/hal/sugaras
  elrendezésben, páratlan úszószámmal is.
- **Hajtóművek:** 8 modell (M0–M7). Új: **M6** (három fúvóka + hátúszók) és
  **M7** (hatszögű lemezköpeny szorítógyűrűkkel).
- **Hajótestek:** két új archetípus — **HAMMERHEAD** (kalapácsfejű orr) és
  **SPINDLE** (orsó alakú, keskeny derékkal).
- **Radiátorok — nem egy csupasz lemez:** `FIN` (rétegezett lamellák),
  `SOLAR` (cellarács kerettel, kék cellákkal), `WING` (bordázott panel) és
  `MIXED`. Mindegyik gyökér-fairinggel, kihajló szárral és csuklódobbal épül.
- **Szellőzők:** valódi lamella-rács geometria (GRILLES/EXHAUST/MIXED/HOSES
  csőstílusokkal), nem festett csík.
- **Fegyverek:** CANNON, TURRET, MISSILE, RAILGUN, PD, **BEAM**, **MINIGUN**,
  **PLASMA** — talapzattal, köpennyel, csőhosszal; pozíció bárhol
  (SIDES / TOP / BOTTOM / NOSE / ANYWHERE), szög- és oldaleltolással.
- **Mérve:** 40 véletlen konfiguráció hiba nélkül, 22–32 ezer poligon;
  a részlet-geometria **99,4–100%-a** pontos tükörpár minden
  szárnyelrendezésnél (PAIRS / FISH / RADIAL).

### v1.4.0 „Overhaul 1” — szimmetria, szabad értékek, hajótest-variációk, ablakok, fegyverek

- **Szimmetria-javítás (a legfontosabb).** Eddig a részletek véletlen helyre, kis
  példányban kerültek, ezért gyakran csak az egyik oldalon látszottak. Most minden
  felületi elem (panelek, dudorok, csövek, greeble-ök, szellőzők, ablakok, fegyverek,
  radiátorok, RCS, antennák, oldalgondolák, konténerek), valamint a **szárnyak és a
  hajtóművek** is egzaktul tükrözve épülnek (X-tükör, helyes normálokkal). Mérve:
  a részlet-geometria **95–100%-a** pontos tükörpár minden szárnyelrendezésnél.
  A `Details → Symmetry → Mirror Details` kapcsolóval kikapcsolható (ekkor szándékosan
  aszimmetrikus hajót kapsz).
- **Nincs több hard limit.** Minden csúszkáról lekerült a `min`/`max`: bármilyen
  értéket beírhatsz (a generátor belül védi magát a nullával/osztással szemben).
- **Hajótest-formák** (`Base Hull → Shape`): Needle, Dart, Brick, Pod, Bulb, Slug,
  Cigar — teljesen más orr/farok/törzs-profil.
- **Moduláris törzs**: `Modules` (0–9+) a törzset különálló gyűrűkre/modulokra tagolja,
  `Seam Depth` a vállak mélysége, `Module Variance` a modulok méret-szórása.
  `Swell` / `Waist` a törzs közepének dudorítása vagy derekazása.
- **Facetált törzs** (`Facets`): 0 = sima, 6–16 = szögletes, hard-surface lapok —
  ez adja a „valódi 3D concept art” élt.
- **Panelvonalak** (`Panel Lines`): bevésett lemezhézagok hossz- és keresztirányban.
- **Oldalgondolák, konténerek, tartószerkezet**: `Outriggers` (tartókon kinyúló
  hajtómű-/tehergondolák), `Cargo Blocks` (bordázott konténerek), `Truss`
  (exponált rácsos szerkezet a faroknál).
- **Ablakok**: `Windows` darabszám, `Window Style` (Deck strip / Round / Rectangular /
  Porthole), méret és hosszanti szórás — a törzs oldalán, tükrözve, a gondolákon is.
- **Pilótafülke**: 3 forma (Bubble / Slit / Bridge) és **több példány** is
  (`Canopies`), így kaphatsz híd + megfigyelő ablak kombinációt.
- **Csövek és szellőzők**: `Pipe Style` = Tubes / **Exhaust** (vastag, a farok mögé
  kilógó, fúvóka-peremes kipufogók) / **Vents** (lamellás szellőzőrácsok) / Mixed;
  `Pipe Protrude` (kiülés) és `Pipe Wander` (kanyargás). Külön `Vents` darabszám.
- **Fegyverek** — bárhová szerelhetők: 5 típus (gépágyú, torony, rakétakonténer,
  railgun, pontvédelem) × 5 elhelyezés (oldal, hát, has, orr, bárhol) + döntés és
  hosszirányú eltolás csúszka.
- **Szárnyformák**: Delta, Swept, Straight, Elliptical, Forward swept, Scythe.
- **Szárnyelrendezés** (`Wing Layout`):
  - `Pairs` — hagyományos, tükrözött párok,
  - `Fish` — hát-, has-, farok- és mellúszók, **páratlan darabszámmal is**
    (`Fish Fins`), halhoz hasonló elrendezés,
  - `Radial` — sugaras, tetszőleges (páratlan) úszószámmal a törzs körül.
- **Hajtóművek**: új **Warp ring** család (nagy gyűrű vékony küllőkkel), és a
  modellek száma 4 → **6** (M0–M5; M5 = ikerfúvóka, M6 = gyűrűs hosszú nyak).
- **Extrák** (valós űrhajó-anatómia alapján): `Radiators` (vékony hőleadó lapok),
  `RCS` manőverfúvóka-kötegek, `Light Strips` (világító csíkok az éleken).

### v1.3.0 — élő frissítés, pozíciók, halott csúszkák javítása

- **Live Update** (a Main Shape szekció tetején, alapból be): a csúszkák mozgatására a
  hajó ~0,2 s múlva magától újraépül, nem kell Generate-t nyomni. Timer-alapú,
  debounce-olt (drag közben nem generál folyamatosan), és csak akkor fut, ha van
  generált hajó. Kikapcsolható.
- **Pozíció-csúszkák minden alkatrészhez** — új „Position & Offsets” szekció:
  - egész hajó: X/Y/Z eltolás + függőleges elforgatás (a lángok szülőként követik),
  - nagy szárnyak, kis szárnyak: X/Y/Z,
  - vezérsíkok: méret (`Fin Scale`) + Y/Z,
  - fő hajtóművek: X/Y/Z (már volt), segéd hajtóművek: X/Y/Z,
  - pilótafülke: Y/Z.
- **Halott csúszkák javítva** (valódi Blender 5.0.1-ben mérve, melyik paraméter nem
  változtatott egyetlen vertexet sem):
  - `Engine Model` / `Secondary Model`: eddig csak az anyagot váltotta → most a
    geometria is változik (szegmensek, gyűrűk száma, bordák, podok száma, fúvóka-hossz),
  - `Secondary Spread`: egyáltalán nem volt bekötve → most a segéd hajtóművek
    oldalirányú távolságát állítja,
  - `Booleans → Randomness`: nem hatott semmire → most a dudorok méretét és
    elhelyezését is szórja.
- A `Generate` státuszüzenete kiírja a tényleges értékeket
  (`7452 poligon · 2+1 szárny · 2+2 hajtómű`), hogy lásd, mit generált.

### v1.2.1 — a generálás javítása (rossz irányú shader-link)

- A festés-vezérlő node groupban a „Top Gradient” kontroll egy **input→input**
  linkkel volt bekötve (`ctrl.inputs[...]` → `node.inputs[0]`). A Blender 4.2 ezt
  elnézte (a C-kód két különböző socket irány-mezőjének *címét* hasonlította össze,
  ami sosem egyezik), a **4.5/5.0 viszont helyesen elutasítja**:
  `Error: Same input/output direction of sockets` — ezért a `Generate` elhasalt.
- Javítás: minden vezérlő (7 db) **outputként is** megjelenik a groupon, a gradiens
  erőssége pedig a group *output* oldaláról olvasódik. A korábbi, hiányos groupot a
  `ensure_group()` felismeri és újraépíti.
- A `Randomize` már nem engedi tovább a `RuntimeError`-t tracebackként; magyar
  hibaüzenetet ír a státuszsávba.
- Új: `blender_addon/tools/check_api.py` — Blender nélkül futó statikus ellenőrző,
  ami a három visszatérő hibaosztályt fogja meg (link-irány, puszta ikon-literál,
  közvetlen `Action.fcurves`).

### v1.2.0 — Blender 5.0 kompatibilitás

- A panel `IMAGE_REFRESH` ikonja nem létezik a Blender 5.0-ban (a `draw()` ilyenkor
  `TypeError`-ral elszállt). Helyette verziófüggetlen ikonválasztó segédfüggvény
  (`icon()`): ha egy ikon hiányzik, automatikusan tartalék ikonra vagy `NONE`-ra esik vissza.
- A Blender 5.0 **eltávolította az `Action.fcurves` gyűjteményt** (slotted actions,
  4.4-től). A láng-animáció ciklusolása mostantól `action.layers ▸ strips ▸ channelbags ▸ fcurves`
  útvonalon is működik, a régi API-t megtartva (4.2–5.0 ugyanaz a kód).
- A panelek `draw()`-ja védőhálót kapott: hiba esetén a panel hibaüzenetet ír ki a
  néma összeomlás helyett.
- A **Generate** hibája már nem ömlik a felhasználóra tracebackként: a konzolra
  kiíródik a részletes hiba, a státuszsávban magyar üzenet jelenik meg.
- Verzió: 1.2.0 (a korábbi zip `bl_info`-ban még 1.0.0-t írt).

### v1.1.0

- Panel-feliratok, előnézeti renderelések, csomagolás, 5.0 előtti utolsó kiadás.

---

## Ismert korlátok

- A törzs nem szerkeszthető Edit Mode-ban úgy, mint a videóban: a generátor
  minden alkalommal újraépíti. Ha kézi módosítást akarsz, nyomd meg az
  **Apply**-t — onnantól a háló közönséges, szabadon szerkeszthető mesh.
- A „booleans” nem igazi Boolean modifier-ek, hanem geometriai dudorok/mélyedések
  (gyorsabb, kiszámíthatóbb, nem töri el a hálót).
- A hajónév dekorációként nem kerül fel a törzsre (nincs textúra/decal), a
  szín- és objektumnév-szerepét tölti be.
- A generált hajó +Z fel = „fel”, +Y = orr irány; a GLB export ezt viszi tovább.

---

## Licenc

MIT. A kód saját implementáció, a videó csak funkció-referenciaként szolgált.
