# Spaceship Generator — procedurális mid-poly űrhajó-generátor

Végtelen variációjú, letisztult, aerodinamikus űrhajók böngészőben — minden részlet
csúszkákkal állítható, a kész modell pedig GLB / OBJ / STL / PNG formában letölthető
(Blenderbe, Unitybe, Unrealbe vagy 3D nyomtatásra).

![Spaceship Generator](docs/hero.png)

A projekt egy korábban látott, Blender-alapú procedurális hajógenerátor
*funkciókészletét* gondolja újra: saját, original kódból, böngészőben futó
implementációként. Nem tartalmaz semmilyen harmadik féltől származó modellt,
textúrát, szkriptet vagy márkanevet — a teljes geometria, anyag és felület
futásidőben, kódból generálódik.

---

## v1.8.0 — részlet-átépítés

- **Csőkötegek**: a fő cső mellé 0–2 kísérőcső, mindkét végén osztófejjel (manifold) — szerelt csővezetés.
- **Nyeregkonzolok**: széles gépészeti talp a korlát-baluszter helyett, karimás végfittingekkel.
- **Csak flanksáv**: a csövek nem futnak végig a hátgerincen; hosszú futás nem mehet át a kabinon.
- **Antennák**: lépcsős talapzat + háromláb + kúposodó árboc + valódi műszerfej (szenzorkar vagy tányér feed-hornnal).
- **Dudorok**: süllyesztett gallér, elliptikus áramvonalas profil, klaszterezett elhelyezés, foglaltsági rács.
- **Greeble-társak**: tartály / bekötődoboz / lépcsős blokk a fő egység mellett.
- Mérve: 45 konfiguráció hiba nélkül, 19,0–25,9 ezer poligon, részlet-tükör 100%.

## v1.7.0 — tiszta kabin, vezetett csövek, kábelek

- **Kabin**: a 2 keresztmerevítő rúd és a kabin előtti lemez kikerült — tiszta buborék.
- **Csövek**: fitting → felfutás → hosszú egyenes → 90°-os kanyarok (`90° Bends`) → vissza a testre, konzolokkal.
- **Kábelek**: új elemcsalád (`Amount` / `Thickness` / `Color`), végig a felületen fekszenek, saját anyaggal.
- **Panelek**: sötét perem → valódi lemez-árnyékvonal.

## v1.6.0 — „Overhaul 3”

- **Strukturális övgyűrűk** (`Trim Bands`): letört élű szerkezeti övek a törzsön — a loftolt test összeszerelt szerkezetnek látszik.
- **Keretezett, süllyesztett panelek** (`Panel Style`): emelt keret + alacsonyabb belső lemez + csavarok; sorokba/oszlopokba rendezett lemezelés.
- **Klaszterezett greeble-ök** (`Clustering`): sűrű gépezet a hajtómű/hangár/szenzordek körül, tiszta felület máshol.
- **Szárny-gyökér fairing** és új torony-modell (dob + mantlet + csőgallér).
- Mérve: 45 konfiguráció hiba nélkül, 16,7–31 ezer poligon, 99,2–100% tükörszimmetria.

## v1.5.0 — „Overhaul 2”

- **Foglaltsági rács**: minden felületi elem lefoglalja a helyét a törzsön — nem csúsznak egymásra.
- **Pilótafülke védett zóna**, a kabin mozgatható; semmi nem lóg bele az üvegbe.
- **Sagitta-kompenzáció + állítható kiemelkedés**: a panelek/dudorok a valódi felületre ülnek, nem félig elsüllyedve.
- **Illesztési logika** hajtóműnél, szárnynál, fegyvernél, radiátornál, RCS-nél.
- **Új változatok**: 8 szárnyforma (BAT, LAMBDA), 8 hajtómű (M6, M7), HAMMERHEAD/SPINDLE törzs,
  radiátor FIN/SOLAR/WING/MIXED, szellőző-lamellák, BEAM/MINIGUN/PLASMA fegyverek.
- Mérve: 99,4–100% tükörszimmetria, 22–32 ezer poligon, ~0,2 s generálás.

## v1.4.0 — „Overhaul 1”

- Szimmetria: minden részlet, szárny és hajtómű egzakt X-tükörben (95–100%).
- Nincs hard limit egyetlen csúszkán sem.
- Hajótest-formák, moduláris törzs, facetálás, panelvonalak, oldalgondolák, konténerek.
- Ablakok, pilótafülke-változatok, kipufogó-csövek, szellőzőrácsok, fegyverek bárhová.
- Szárnyformák + hal/sugaras elrendezés páratlan úszószámmal; 6 hajtómű-modell + warp ring.

## 🚀 Blender addon (v1.5.0)

**[⬇︎ spaceship_generator_addon.zip](https://github.com/1deluser/SpaceshipGeneratorAgent/raw/v1.5.0/release/spaceship_generator_addon.zip)** — vagy a
[v1.5.0 release](https://github.com/1deluser/SpaceshipGeneratorAgent/releases/tag/v1.5.0) oldaláról.

A projekt fő szállítása egy **valódi Blender addon**: telepítsd a
`spaceship_generator_addon.zip`-et (*Preferences ▸ Add-ons ▸ Install from Disk*),
és a *3D Viewport ▸ N ▸ Spaceship* panelen (vagy a *Modifiers* fülön) generálhatsz
letisztult, mid-poly űrhajókat. **Élő frissítés**: a csúszka mozgatására a hajó azonnal
átépül; külön „Position & Offsets” szekcióval minden alkatrész mozgatható. Blender
**4.2 – 5.0**. Részletek:
[`blender_addon/README_HU.md`](blender_addon/README_HU.md).

![Blender addon](blender_addon/previews/preview_02_ion.png)

A korábbi, böngészőben futó változat változatlanul elérhető lentebb
(`release/index.html`).

---

## Tartalom

- [Mit tud?](#mit-tud)
- [Gyors indítás](#gyors-indítás)
- [A generátor felépítése](#a-generátor-felépítése)
- [Paraméter-referencia](#paraméter-referencia)
- [Export és Blender workflow](#export-és-blender-workflow)
- [Fájlok](#fájlok)
- [Fejlesztés és tesztek](#fejlesztés-és-tesztek)
- [Szerzői jog / licenc](#szerzői-jog--licenc)

---

## Mit tud?

- **Teljes parametrizálás** — 7 szekció, **84 vezérlő** (csúszka, kapcsoló, szín,
  seed, legördülő): testforma, hajtóművek, szárnyak, részletek, pilótafülke,
  festés/anyag, hajónév.
- **Determinisztikus** — minden hajó egyetlen seedből épül fel, ugyanaz a seed
  mindig ugyanazt a hajót adja vissza (a link is ezt kódolja).
- **Élő újragenerálás** — a csúszkák húzásakor a modell azonnal újraépül
  (40 ms debounce), a nagy részlet-kapcsolókkal pedig gyorsítható a szerkesztés.
- **Randomizálás** — egy gombbal teljesen új hajó, de szekciónként is van
  „kocka” és visszaállítás.
- **6 előbeállítás** — Aero Interceptor, Delta Dart, Heavy Hauler, Deep Space
  Scout, Ring Runner, Long Range Lancer.
- **Élő anyag-előnézet** — fémesség, érdesség, panelbump, top-down gradiens,
  üveg pilótafülke, hajtómű-glow, animált hajtómű-láng.
- **Export** — GLB (textúrával, Blender/Unity/Unreal), OBJ, STL (3D nyomtatás),
  átlátszó PNG render, JSON (seed + összes paraméter).
- **Megosztható link** — az összes beállítás bekerül az URL-hash-be.
- **Mid-poly** — jellemzően 4 000–20 000 háromszög, low/mid/high felbontás.
- **Reszponzív** — mobilon a vezérlőpanel behúzható, az érintésre is működik.

![Előbeállítások](docs/presets.png)

## Letöltés

A teljes csomag (app + példamodellek + forrás + dokumentáció) egy ZIP-ben:

**→ [spaceship-generator.zip](https://github.com/1deluser/SpaceshipGeneratorAgent/releases/latest/download/spaceship-generator.zip)**

A ZIP-en belül az `index.html` a kész alkalmazás — dupla kattintás, és fut.

## Gyors indítás

1. Nyisd meg az **`index.html`** (vagy a repóban: `release/index.html`) fájlt bármely modern böngészőben
   (Chrome, Edge, Firefox, Safari). Nincs build, nincs szerver, nincs hálózat —
   a teljes app egyetlen önálló HTML-fájl (Three.js is bele van építve).
2. Húzd a csúszkákat, vagy nyomj egy **Randomizálást** (`R` billentyű).
3. **Letöltés → GLB**, és a modell már vihető is Blenderbe.

> Tipp: a „Link” gomb a vágólapra másol egy URL-t, ami pontosan ezt a hajót
> nyitja meg később. A beállítások a böngésző tárolójában is megmaradnak.

---

## A generátor felépítése

Minden hajó öt rétegből áll, ebben a sorrendben épül:

| Réteg | Mit csinál |
| --- | --- |
| **Hajótest** (`src/gen/hull.js`) | Super-ellipszis keresztmetszetű, hossz mentén loftolt test. A seed vezérli az orr- és farprofilt, a teltséget, a gerinc ívét, a has lapítását. Kiegészítő testtérfogatok („formaelemek”) és **kifestő héjak** (éles festési élek) tartoznak hozzá. |
| **Szárnyak** (`src/gen/wings.js`) | NACA-jellegű, zárt szelvény, amelyet a fesztáv mentén loftolunk: nyilazás, V-szög, húr-, vastagság- és csavarás-eloszlás, lekerekített tő és tővég. Ugyanez a modul adja a kacsaszárnyakat és a vezérsíkokat. |
| **Hajtóművek** (`src/gen/engines.js`) | 3 típus (lineáris, ion-gyűrű, vektor-fúvóka) × 4 modellváltozat. Forgásfelület (lathe) profilok, fúvókák, gyűrűk, emisszív korongok, lángkúpok. |
| **Részletek** (`src/gen/details.js`) | Felületre illesztett süllyesztések („boolean” helyett valódi, illeszkedő panelek), csövek a bőrön, greeble-ök, antennák, pilótafülke. |
| **Anyag és festés** (`src/gen/textures.js`, `materials.js`) | Kódból rajzolt paneltextúra (varratok, szegecsek, szellőzők), csúcspont-színezés (festés, gradiens), PBR anyagok. |

A teljes test egyetlen, csúcspont-színezett geometriába olvad össze
(`mergeParts`), így a jelenet mindössze 3-4 draw call.

## Paraméter-referencia

<details>
<summary><b>Fő forma</b> — test, orr, far, formaelemek</summary>

| Vezérlő | Alap | Mit csinál |
| --- | --- | --- |
| Forma seed | 4021 | A sziluettet vezérlő seed: orr/far hossz, teltség, aszimmetria. |
| Hossz | 11.5 | A test teljes hossza. |
| Szélesség / Magasság | 1.9 / 1.0 | A törzs arányai. |
| Kerekség | 0.85 | 0 = lapos, szögletes szelvény, 1 = cső alakú. |
| Orr hegyessége | 0.9 | Az orrkúp hosszú és hegyes vagy rövid és tompa. |
| Far kúposság | 0.45 | Mennyire fut el a far. |
| Gerinc ívelése | 0.15 | A törzs felső vonalának domborúsága. |
| Has lapítása | 0.7 | Lapos has (repülőgép-érzés). |
| Formaelemek | 2 | Kiegészítő testtérfogatok száma. |
| Formaelem méret / random / eltolás | 0.32 / 0.35 / 0.25 | Azok mérete, méretbeli szórása, kitolása a bőr alól. |

</details>

<details>
<summary><b>Hajtóművek</b></summary>

| Vezérlő | Alap | Mit csinál |
| --- | --- | --- |
| Típus / modell | Lineáris / Mk II | 3 típus × 4 modell (más hossz, átmérő, bordák, gyűrűk). |
| Darabszám | 2 | 1–4 elsődleges hajtómű. |
| Méret / szórás | 1.05 / 0.45 | Nacelle mérete és egymástól való távolsága. |
| Eltolás Y / Z | 0 / 0 | Finom pozicionálás. |
| Hajtómű fény + fényerő | #6fe3ff / 1.5 | A fúvókák emisszív színe és erőssége. |
| Másodlagos hajtóművek | be | Típus, modell, darabszám, méret, szórás, Y-eltolás. |

</details>

<details>
<summary><b>Szárnyak</b></summary>

| Vezérlő | Alap | Mit csinál |
| --- | --- | --- |
| Nagy szárnyak | be | Fő szárnykészlet ki/be. |
| Szárny seed | 771 | Szárnyankénti planform-változat. |
| Szárnyszám | 2 | 1–8; 4+ esetén X-elrendezés. |
| Méret / fesztáv / húr | 1.05 / 1.25 / 0.4 | Geometriai arányok. |
| Beállási szög | 0 | A szárnyak „bedöntése” a törzs körül. |
| X-formáció | be | Kikapcsolva a szárnyak szöge egymáshoz igazodik. |
| Nyilazás / V-szög | 33° / 3° | Alapvető aerodinamikai jellemzők. |
| Vastagság | 0.14 | Szelvényvastagság a húrhoz képest. |
| Kis szárnyak | be | Kacsaszárny-készlet (seed, db, méret, szög, pozíció). |
| Vezérsíkok | ki | Függőleges vezérsíkok (db, méret, szög). |

</details>

<details>
<summary><b>Részletek</b></summary>

| Vezérlő | Alap | Mit csinál |
| --- | --- | --- |
| Részletek be / Süllyesztések be | be / be | Fő kapcsolók gyors szerkesztéshez. |
| Süllyesztés seed / db / méret / random | 9182 / 6 / 0.3 / 0.5 | Felületi panelek, rések, szellőzők. |
| Panel seed / sűrűség / méret / random | 3311 / 0.55 / 1 / 0.5 | A paneltextúra generálása. |
| Cső seed / db / hossz / vastagság | 505 / 4 / 0.45 / 0.35 | Bőrön futó csövek. |
| Greeble seed / db / méret | 6604 / 10 / 0.14 | Kis technikai elemek. |
| Antennák | 1 | Szenzor-masztok az orron. |

</details>

<details>
<summary><b>Pilótafülke, festés, név</b></summary>

| Vezérlő | Alap | Mit csinál |
| --- | --- | --- |
| Pilótafülke / méret / pozíció / üvegszín | be / 0.85 / 0.28 / #6ec8ff | Buborékfülke. |
| Fő szín / festés / kiegészítő | #ccd6e0 / #22303d / #ff7a2e | Alap livery. |
| Fémesség / érdesség / bump | 0.72 / 0.3 / 0.45 | Anyagjellemzők. |
| Gradiens + szín | 0.35 / #1b2536 | Felülről lefelé sötétedés. |
| Hajónév / név a törzsön / méret / szín | auto / be / 1 / #f2f6fb | A név a hajó oldalára kerül. |

</details>

## Export és Blender workflow

| Formátum | Mire jó |
| --- | --- |
| **GLB** | Teljes modell anyagokkal, beágyazott paneltextúrával. Blender: *File → Import → glTF 2.0*. |
| **OBJ** | Univerzális geometria (anyag nélkül). |
| **STL** | 3D nyomtatás (zárt, vékony fal nélküli héjak). |
| **PNG** | Átlátszó hátterű render a jelenlegi kamerából. |
| **JSON** | Seed + minden paraméter, hogy később pontosan visszakapd a hajót. |

Blenderben a GLB anyagai `Principled BSDF`-ként jelennek meg; a festés
csúcspont-színben (`Color Attribute`) van, ezért ha saját anyagot építesz,
kapcsold be a *Color Attribute* csomópontot a Base Color bemenetre.

## Fájlok

```
release/index.html        a kész, önálló alkalmazás (ezt nyisd meg)
spaceship-generator.zip   minden egyben: app + példák + forrás + doksi
samples/*.glb|.png|.obj   kész példahajók (Aero Interceptor, Delta Dart, …)
samples/*.json            a példák paraméterei + seedje
src/                      forráskód (lásd lent)
docs/                     képek a dokumentációhoz
tools/                    fejlesztői eszközök (headless render, tesztek)
index.html, vite.config.js  fejlesztői belépő és build config
```

Forráskód:

```
src/core/rng.js        determinisztikus véletlen (seed → hajó)
src/core/geo.js        loft, merge, tükrözés, szín-attribútum segédek
src/gen/hull.js        test + festőhéjak
src/gen/wings.js       szárny/szárnyszelvény
src/gen/engines.js     hajtóművek
src/gen/details.js     részletek, pilótafülke
src/gen/textures.js    panel- és névtextúra (canvas)
src/gen/materials.js   PBR anyagok
src/gen/ship.js        összeállítás
src/params.js          teljes paraméterséma + randomizálás + presetek
src/ui.js              vezérlőpanel
src/viewer.js          Three.js jelenet, kamera, fények
src/export.js          GLB/OBJ/STL/PNG/JSON export
src/main.js            összekötés, állapot, URL/localStorage
```

## Fejlesztés és tesztek

```bash
npm install
npm run dev        # fejlesztői szerver (http://localhost:5173)
npm run build      # önálló egyfájlos build → release/index.html

npm test                 # geometriai stressz-teszt + UI smoke-teszt (jsdom)
node tools/preview.mjs   # headless software-render PNG (böngésző nélkül)
```

A headless böngészős tesztekhez (`tools/e2e.mjs`, `tools/shoot.mjs`,
`tools/make-samples.mjs`) ezen felül kell:

```bash
npm i -D puppeteer-core @sparticuz/chromium
```

## Szerzői jog / licenc

- A kód **saját munka**, MIT licenc alatt (lásd `LICENSE`).
- A geometria, a textúrák és az anyagok **100%-ban kódból generálódnak**;
  a repóban nincs feltöltött modell, kép, textúra vagy harmadik féltől származó
  eszköz.
- A projekt a *funkcióötletet* (test / hajtómű / szárny / részletek / festés
  csoportosítás, seed-alapú generálás) viszi tovább saját megvalósításban, és
  szándékosan **eltérő vizuális irányt** követ: letisztult, aerodinamikus,
  mid-poly űrhajók a zajos, greeble-tömény stílus helyett.
- Nincs kapcsolat a ProductionCrate-tel vagy bármely más kereskedelmi
  eszközzel; a márkanevek és a videó nem részei a csomagnak.
