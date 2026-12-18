import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { PNG } from "pngjs";
import { PALETTE, PATHS } from "./config.ts";
import type { CategoryDB } from "./types.ts";

/**
 * Siluety kategórií ležia ako PNG v Cards/silhouettes/<Kategória>.png –
 * tmavá figúra na priehľadnom podklade. Pri načítaní sa figúra oreže na svoj
 * ohraničujúci obdĺžnik (okolo je veľa prázdna) a prefarbí do farby kategórie
 * z PALETTE (alfa kanál zostáva). Do HTML ide ako data URI pre <img> –
 * účelne ako obyčajný obrázok a nie CSS maska: maska ide do PDF ako transparency
 * group, ktorú CoreGraphics (Preview) na spodnom okraji vyplní pruhom.
 */

/** Pixel s alfou nad touto hodnotou patrí figúre (pod ňou je to šum / vyhladenie). */
const ALPHA_THRESHOLD = 24;
/** Okraj okolo figúry v px, aby sa neodrezali vyhladené hrany. */
const CROP_PADDING = 2;

const norm = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");

/** Oreže RGBA PNG na obdĺžnik nepriehľadných pixelov (plus malý okraj). */
export function cropToAlpha(src: PNG): PNG {
  let left = src.width;
  let top = src.height;
  let right = -1;
  let bottom = -1;
  for (let y = 0; y < src.height; y++) {
    for (let x = 0; x < src.width; x++) {
      if (src.data[(y * src.width + x) * 4 + 3]! > ALPHA_THRESHOLD) {
        if (x < left) left = x;
        if (x > right) right = x;
        if (y < top) top = y;
        if (y > bottom) bottom = y;
      }
    }
  }
  if (right < left) throw new Error("Silueta je celá priehľadná");

  left = Math.max(0, left - CROP_PADDING);
  top = Math.max(0, top - CROP_PADDING);
  right = Math.min(src.width - 1, right + CROP_PADDING);
  bottom = Math.min(src.height - 1, bottom + CROP_PADDING);

  const out = new PNG({ width: right - left + 1, height: bottom - top + 1 });
  for (let y = top; y <= bottom; y++) {
    const from = (y * src.width + left) * 4;
    src.data.copy(out.data, (y - top) * out.width * 4, from, from + out.width * 4);
  }
  return out;
}

/** Všetkým pixelom nastaví jednu farbu, alfa zostáva (premaľovanie tmavej siluety). */
export function tint(png: PNG, hex: string): PNG {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  for (let i = 0; i < png.data.length; i += 4) {
    png.data[i] = r;
    png.data[i + 1] = g;
    png.data[i + 2] = b;
  }
  return png;
}

export function silhouetteDataUri(file: string, color: string): string {
  const cropped = cropToAlpha(PNG.sync.read(readFileSync(file)));
  return `data:image/png;base64,${PNG.sync.write(tint(cropped, color)).toString("base64")}`;
}

/** Meno súboru (bez prípony) sedí s kategóriou, ak sa rovná id, popisku alebo nadpisu – s toleranciou na koncovku ("Toprock" ↔ "Top Rocks"). */
function fileMatchesCategory(file: string, cat: CategoryDB): boolean {
  const f = norm(file);
  if (f.length < 3) return false;
  return [cat.id, cat.label, cat.name].some((c) => {
    const n = norm(c);
    return n === f || n.startsWith(f) || f.startsWith(n);
  });
}

/** Každej kategórii priradí jej siluetu vo farbe kategórie ako data URI: { [cat.id]: "data:image/png;base64,…" }. */
export function loadSilhouettes(categories: CategoryDB[]): Record<string, string> {
  const dir = PATHS.silhouettes;
  const files = existsSync(dir) ? readdirSync(dir).filter((f) => /\.png$/i.test(f)).sort() : [];
  const out: Record<string, string> = {};
  const used = new Set<string>();

  for (const cat of categories) {
    const file = files.find((f) => fileMatchesCategory(path.basename(f, path.extname(f)), cat));
    if (!file) {
      console.warn(`! Chýba silueta pre kategóriu "${cat.name}" (očakávaný súbor v ${dir})`);
      continue;
    }
    used.add(file);
    out[cat.id] = silhouetteDataUri(path.join(dir, file), (PALETTE[cat.color] ?? PALETTE.gray).bg);
  }
  for (const f of files) {
    if (!used.has(f)) console.warn(`! ${f} nepatrí žiadnej kategórii – preskočené`);
  }
  return out;
}
