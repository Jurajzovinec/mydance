import { readFileSync, writeFileSync } from "node:fs";
import { chromium } from "playwright";
import { PATHS, layout } from "./config.ts";
import { renderHtml } from "./render.ts";
import type { DB } from "./types.ts";

const db = JSON.parse(readFileSync(PATHS.db, "utf8")) as DB;
const html = await renderHtml(db);
writeFileSync(PATHS.html, html);

const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.setContent(html, { waitUntil: "load" });
  await page.pdf({
    path: PATHS.pdf,
    format: "A4",
    printBackground: true,
    preferCSSPageSize: true,
  });
} finally {
  await browser.close();
}

const total = db.categories.reduce((n, c) => n + c.cards.length, 0);
console.log(`output.pdf: ${total} kariet na ${Math.ceil(total / layout().perPage)} stranách A4 (aj output.html)`);
