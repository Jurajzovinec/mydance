# Cards

Tlačiteľné karty 9×5 cm (V×Š) zo základov v `../Breakdance/Basics.md`.
Farby: Top Rocks modrá · Footwork žltá · Freeze zelená · Moves červená.

Karta obsahuje **iba nadpis** – normalizovaný názov prvku vycentrovaný v strede –
siluetu kategórie z `silhouettes/` ako vodotlač vo farbe kategórie a farebný motív kategórie
(rámček + podklad + farba textu). Žiadne podnadpisy, odrážky, čísla ani QR kódy.

## Pracovný postup

1. Uprav `Basics.md` v Obsidiane.
2. `npm run cards` → vygeneruje `db.json` a `output.pdf` (5 strán A4, 9 kariet na stranu).

## Skripty

| Príkaz                | Čo robí                                    |
| --------------------- | ------------------------------------------ |
| `npm run parse`       | `Basics.md` → `db.json`                    |
| `npm run build`       | `db.json` → `output.pdf` + `output.html`   |
| `npm run preview [N]` | náhľad do `output.png` (N = číslo strany)  |
| `npm run check`       | PDF cez CoreGraphics → `/tmp/cg-N.png` (len macOS; takto to vidí Preview) |
| `npm run cards`       | parse + build                              |

## Ako sa Basics.md stane kartou

- nadpis `##` / `###` = kategória (podľa názvu → farba + silueta)
- odrážka 1. úrovne = karta (názov sa normalizuje: biely znak, `✨`, `(preklad)` a odkaz `[1](url)` / `[1]` sa oddelia do vlastných polí; prvé písmeno veľké – `shuffle` → `Shuffle`, `CC` a `2 step` zostanú)
- odsadená odrážka = pod-body, ktoré idú **len do `db.json`** (`details`) – na kartu sa nekreslia
- `translation`, `link`, `starred` tiež ostávajú len v `db.json` ako dáta

## Siluety

- `silhouettes/<Kategória>.png` – tmavá figúra na priehľadnom podklade (alfakanál).
- Meno súboru sa spáruje s kategóriou podľa id, popisku alebo nadpisu, s toleranciou na koncovku: `Toprock.png` → „Top rocks“.
- Pri build-e sa figúra oreže na svoj ohraničujúci obdĺžnik (prázdne okolie okolo nevyžaduje ručnú úpravu) a prefarbí do farby kategórie z `PALETTE`. Pôvodné PNG sa nemenia.
- Chýbajúci súbor pre kategóriu len vypíše varovanie a karta bude bez siluety.

## Úprava vzhľadu

- `src/config.ts` – rozmery karty a strany, farby (`PALETTE`, vrátane `sil` = nepriehľadnosť siluety), mapovanie kategórií
- `src/silhouettes.ts` – načítanie, orez a prefarbenie PNG siluiet
- `src/cards.css` – vzhľad karty (`.card__silhouette` = veľkosť a priehľadnosť vodotlače, `.card__name*` = veľkosť písma)

Poznámka k PDF: výsledok kontroluj v Preview (CoreGraphics) alebo cez `npm run check` (`scripts/cgrender.swift`), nie len v náhľade v prehliadači. `text-shadow` s blur-om sa tam rozsype do obdĺžnikov, `-webkit-text-stroke` robí hranaté bloky a CSS `mask` zanechá pruh na okraji – preto je orys textu urobený z tieňov s nulovým blur-om a silueta ide ako obyčajný `<img>` už prefarbený.
