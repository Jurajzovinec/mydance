import path from "node:path";
import { fileURLToPath } from "node:url";
import type { Category, Palette } from "./types.ts";

const here = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(here, "..");

export const PATHS = {
  basics: path.resolve(ROOT, "..", "Breakdance", "Basics.md"),
  db: path.resolve(ROOT, "db.json"),
  html: path.resolve(ROOT, "output.html"),
  pdf: path.resolve(ROOT, "output.pdf"),
  png: path.resolve(ROOT, "output.png"),
  css: path.resolve(here, "cards.css"),
  silhouettes: path.resolve(ROOT, "silhouettes"),
};

export const SOURCE_REL = "../Breakdance/Basics.md";

/** Rozmer karty v mm: 9x5 cm (Výška x Šírka) */
export const CARD = { width: 50, height: 90 } as const;

/** A4 strana v mm */
export const PAGE = { width: 210, height: 297, margin: 8, gap: 4 } as const;

/** Kľúč = nadpis v Basics.md (malé písmená) */
export const CATEGORY_BY_HEADING: Record<string, Category> = {
  "top rocks": { id: "top-rocks", label: "Top Rocks", color: "blue" },
  footwork: { id: "footwork", label: "Footwork", color: "yellow" },
  freeze: { id: "freeze", label: "Freeze", color: "green" },
  moves: { id: "moves", label: "Akro", color: "red" },
};

export const FALLBACK_CATEGORY: Category = { id: "other", label: "Other", color: "gray" };

/** sil = nepriehľadnosť siluety na karte (žltá potrebuje viac, inak na svetlej žltej nie je vidieť) */
export const PALETTE: Record<string, Palette> = {
  blue: { bg: "#1d4ed8", tint: "#dbeafe", text: "#1e3a8a", sil: 0.32 },
  yellow: { bg: "#eab308", tint: "#fef3c7", text: "#854d0e", sil: 0.6 },
  green: { bg: "#16a34a", tint: "#dcfce7", text: "#14532d", sil: 0.32 },
  red: { bg: "#dc2626", tint: "#fee2e2", text: "#7f1d1d", sil: 0.32 },
  gray: { bg: "#6b7280", tint: "#f3f4f6", text: "#374151", sil: 0.32 },
};

/** Koľko kariet sa zmestí na jednu A4 stranu podľa CARD a PAGE */
export function layout() {
  const cols = Math.floor((PAGE.width - 2 * PAGE.margin + PAGE.gap) / (CARD.width + PAGE.gap));
  const rows = Math.floor((PAGE.height - 2 * PAGE.margin + PAGE.gap) / (CARD.height + PAGE.gap));
  if (cols < 1 || rows < 1) {
    throw new Error(`Karta ${CARD.width}x${CARD.height} mm sa nezmestí na stranu ${PAGE.width}x${PAGE.height} mm`);
  }
  return { cols, rows, perPage: cols * rows };
}
