import { readFileSync } from "node:fs";
import { CARD, PAGE, PALETTE, PATHS, layout } from "./config.ts";
import { loadSilhouettes } from "./silhouettes.ts";
import type { Card, CategoryDB, DB } from "./types.ts";

const ESC: Record<string, string> = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ESC[c]!);

function nameClass(name: string): string {
  if (name.length > 22) return " card__name--xlong";
  if (name.length > 13) return " card__name--long";
  return "";
}

/**
 * Silueta kategórie ako vodotlač na celej karte (za názvom).
 * PNG už je prefarbený vo farbe kategórie (silhouettes.ts), pozíciu a veľkosť rieši cards.css.
 */
function silhouetteImg(cat: CategoryDB, silhouettes: Record<string, string>): string {
  const uri = silhouettes[cat.id];
  if (!uri) return "";
  return `<img class="card__silhouette" src="${uri}" alt="" aria-hidden="true">`;
}

/**
 * Karta nesie textovo IBA nadpis – normalizovaný názov prvku vycentrovaný v strede.
 * Preklad, ✨, odkaz a pod-body z db.json sa na kartu nekreslia (ostávajú len dáta),
 * kategóriu určuje farba a silueta.
 */
function cardHtml(card: Card, cat: CategoryDB, silhouettes: Record<string, string>): string {
  const p = PALETTE[cat.color] ?? PALETTE.gray;
  const style = `--bg:${p.bg};--tint:${p.tint};--text:${p.text};--sil-o:${p.sil}`;

  return `<article class="card" style="${style}">
  ${silhouetteImg(cat, silhouettes)}
  <h2 class="card__name${nameClass(card.name)}">${esc(card.name)}</h2>
</article>`;
}

/** db.json → HTML s <section class="page"> pre každú A4 stranu */
export async function renderHtml(db: DB): Promise<string> {
  const { cols, perPage } = layout();
  const silhouettes = loadSilhouettes(db.categories);
  const all = db.categories.flatMap((cat) => cat.cards.map((card) => ({ cat, card })));

  const pages: string[] = [];
  for (let i = 0; i < all.length; i += perPage) {
    const chunk = all.slice(i, i + perPage);
    const cards: string[] = [];
    for (const { cat, card } of chunk) {
      cards.push(cardHtml(card, cat, silhouettes));
    }
    pages.push(`<section class="page">\n${cards.join("\n")}\n</section>`);
  }

  const css = readFileSync(PATHS.css, "utf8");
  const vars =
    `:root{--card-w:${CARD.width}mm;--card-h:${CARD.height}mm;--gap:${PAGE.gap}mm;--cols:${cols};` +
    `--page-w:${PAGE.width}mm;--page-h:${PAGE.height}mm;--page-m:${PAGE.margin}mm}`;
  const pageRule = `@page{size:${PAGE.width}mm ${PAGE.height}mm;margin:${PAGE.margin}mm}`;

  return `<!doctype html>
<html lang="sk">
<head>
<meta charset="utf-8">
<title>mydance · Cards</title>
<style>${pageRule}</style>
<style>${vars}</style>
<style>${css}</style>
</head>
<body>
${pages.join("\n")}
</body>
</html>
`;
}
