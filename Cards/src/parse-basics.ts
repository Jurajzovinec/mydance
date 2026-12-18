import { readFileSync, writeFileSync } from "node:fs";
import { CATEGORY_BY_HEADING, FALLBACK_CATEGORY, PATHS, SOURCE_REL } from "./config.ts";
import type { Card, CategoryDB, DB, Inline } from "./types.ts";

const HEADING = /^(#{1,6})\s+(.+?)\s*$/;
const BULLET = /^(\s*)[-*+]\s+(.+?)\s*$/;
const LINK = /\[([^\]]*)\]\(([^)\s]+)\)/g;
/** Pozerací odkaz bez URL na konci riadku: `shuffle [1]` / `shuffle [^1]` */
const FOOTNOTE_REF = /\s*\[\^?\d+\]\s*$/;
const TRAILING_PARENS = /^(.*?)\s*\(([^()]+)\)$/;

/** Prvé písmeno veľké, zvyšok bezo zmeny: "shuffle" → "Shuffle", "CC" a "2 step" zostanú. */
export function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** Z jedného riadku vytiahne názov, preklad v zátvorke, odkaz a ✨ */
export function parseInline(raw: string): Inline {
  let text = raw;
  let link: string | null = null;

  text = text.replace(LINK, (_m, _label: string, url: string) => {
    link = url;
    return "";
  });
  text = text.replace(FOOTNOTE_REF, "");

  let starred = false;
  if (text.includes("✨")) {
    starred = true;
    text = text.replaceAll("✨", "");
  }
  text = text.trim().replace(/\s+/g, " ");

  let translation: string | null = null;
  const parens = text.match(TRAILING_PARENS);
  if (parens) {
    text = parens[1].trim();
    translation = parens[2].trim();
  }

  return { name: text, translation, link, starred };
}

export function slug(s: string): string {
  return s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

/**
 * Nadpis = kategória, odrážka = karta, odsadená odrážka = detail karty (len dáta, na kartu ide iba názov).
 * Názov karty je len text prvku – odkaz, ✨ a (preklad) idú do vlastných polí,
 * pod-body sa do názvu nikdy nedostanú.
 */
export function parseBasics(md: string): DB {
  const categories: CategoryDB[] = [];
  let cat: CategoryDB | null = null;
  let card: Card | null = null;

  for (const line of md.split(/\r?\n/)) {
    const heading = line.match(HEADING);
    if (heading) {
      const name = heading[2].trim();
      const def = CATEGORY_BY_HEADING[name.toLowerCase()] ?? FALLBACK_CATEGORY;
      if (def === FALLBACK_CATEGORY) console.warn(`! Neznáma kategória "${name}" → šedá`);
      cat = { id: def.id, name, label: def.label, color: def.color, cards: [] };
      categories.push(cat);
      card = null;
      continue;
    }

    const bullet = line.match(BULLET);
    if (!bullet || !cat) continue;

    const indent = bullet[1].replace(/\t/g, "  ").length;
    const inline = parseInline(bullet[2]);

    if (indent >= 2) {
      if (card) card.details.push(inline);
      else console.warn(`! Detail "${inline.name}" bez nadradenej karty v "${cat.name}"`);
      continue;
    }

    // Názov karty sa normalizuje (prvé písmeno veľké); pod-body necháme ako v zdroji.
    const name = capitalize(inline.name);
    card = { id: `${cat.id}/${slug(name)}`, ...inline, name, details: [] };
    cat.cards.push(card);
  }

  return { version: 1, source: SOURCE_REL, categories };
}

function main() {
  const md = readFileSync(PATHS.basics, "utf8");
  const db = parseBasics(md);
  writeFileSync(PATHS.db, JSON.stringify(db, null, 2) + "\n");

  const total = db.categories.reduce((n, c) => n + c.cards.length, 0);
  console.log(`db.json: ${total} kariet v ${db.categories.length} kategóriách`);
  for (const c of db.categories) {
    console.log(`  ${c.label.padEnd(10)} ${String(c.cards.length).padStart(2)}  (${c.color})`);
  }
}

main();
