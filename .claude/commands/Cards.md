# Popis

Karty nám pomáhajú memorovať kroky a prvky.
Karty existujú vo fyzickej podobe.
Karty sa reprezentujú základné body spomenuté v ./Breakdance/Basics.
Karty sú rozdelené podľa farieb:
- Top Rocks - modré
- Footwork - žlté
- Freeze - zelené
- Moves - červené
Každá karta je veľká 9x5 cm (Výška x Šírka).
Obsahuje názov prvku, siluetu kategórie a je v téme farby kategórie.


# Postup

Tvoj pracovný priečinok je `./Cards`
Použivaj javascript / typescript. Uprav scripty pokiaľ nie sú odlišujú od inštrukcií.
Používaj playwright.
Spracuj kategorizácie kariet do `./Cards/db.json` na základe `./Breakdance/Basics`.
Vytváraj skripty, ktoré ti pomôžu realizovať tento proces opakovane.
Použi siluety `./Cards/silhouettes/*`.
Názvy prvkov sú normalizované a vycentrované v strede kartičky.
Z textového hľadiska, karta obsahuje IBA nadpis.
Neobsahuje podnadpisy a to aj napriek tomu že prvok má odrážky vo vstupnom dokumente.
Vytvor `./Cards/output.pdf` čo bude viac stranový dokument vo formáte A4.