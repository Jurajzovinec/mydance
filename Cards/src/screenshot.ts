import { chromium } from "playwright";
import { PAGE, PATHS } from "./config.ts";

/**
 * Náhľad output.html ako PNG (192 dpi) – rýchla kontrola bez otvárania PDF.
 *   node src/screenshot.ts        → output.png (všetky strany pod sebou)
 *   node src/screenshot.ts 2      → output.png (iba strana 2)
 */
const only = Number(process.argv[2]) || null;
const px = (mm: number) => Math.round((mm * 96) / 25.4);

const browser = await chromium.launch();
try {
  const page = await browser.newPage({
    viewport: { width: px(PAGE.width) + px(12), height: px(PAGE.height) },
    deviceScaleFactor: 2,
  });
  await page.goto(`file://${PATHS.html}`, { waitUntil: "load" });

  if (only) {
    await page.locator(".page").nth(only - 1).screenshot({ path: PATHS.png });
  } else {
    await page.screenshot({ path: PATHS.png, fullPage: true });
  }
} finally {
  await browser.close();
}
console.log(`output.png: ${PATHS.png}${only ? ` (strana ${only})` : ""}`);
