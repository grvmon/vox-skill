import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const puppeteer = require("/Users/gauravmongia/.vox-collage-explainer/engine/node_modules/puppeteer-core");

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.join(ROOT, "..", "out", "feedback_s1");
fs.mkdirSync(OUT_DIR, { recursive: true });

// Vox-ank / vox-collage-explainer 9:16 Safe Boundaries
// vox-ank: left=60, right=120, top=250, bottom=400 (x in [60,960], y in [250,1520])
// vox-collage-explainer Meta Reels strict: left=65, right=140, top=269, bottom=480+ clear
const SAFE = { left: 65, top: 265, right: 945, bottom: 1450 };

function boxOverlap(a, b) {
  const x0 = Math.max(a.left, b.left), y0 = Math.max(a.top, b.top);
  const x1 = Math.min(a.right, b.right), y1 = Math.min(a.bottom, b.bottom);
  if (x1 <= x0 || y1 <= y0) return 0;
  return (x1 - x0) * (y1 - y0);
}

const browser = await puppeteer.launch({
  executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: "new",
  args: ["--no-sandbox", "--disable-setuid-sandbox", "--allow-file-access-from-files"],
});

try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
  await page.goto(pathToFileURL(path.join(ROOT, "index.html")).href, { waitUntil: "networkidle0" });
  await page.evaluate(() => document.fonts.ready);

  for (const beat of [1, 2]) {
    await page.evaluate((b) => window.__setBeat(b), beat);
    await new Promise(r => setTimeout(r, 80));
    const fname = beat === 1 ? "s1_vox_fixed_1.25s.png" : "s1_vox_fixed_3.85s.png";
    await page.screenshot({ path: path.join(OUT_DIR, fname), type: "png" });

    const boxes = await page.evaluate(() => window.__collectBoxes());
    console.log(`\n=== VOX QC AUDIT: Scene 1 Beat ${beat} (${fname}) ===`);
    const errors = [];
    for (const [id, r] of Object.entries(boxes)) {
      if (id === "el-grid" || id === "el-hero") continue;
      if (r.left < SAFE.left || r.top < SAFE.top || r.right > SAFE.right || r.bottom > SAFE.bottom) {
        errors.push(`SAFE-ZONE VIOLATION: ${id} box [${r.left},${r.top},${r.right},${r.bottom}] outside [${SAFE.left},${SAFE.top},${SAFE.right},${SAFE.bottom}]`);
      }
    }
    if (boxes["el-headline"] && boxes["el-headline"].fontSize < 48) {
      errors.push(`MIN-FONT VIOLATION: headline ${boxes["el-headline"].fontSize}px < 48px`);
    }
    if (boxes["el-fig"] && boxes["el-fig"].fontSize < 24) {
      errors.push(`MIN-FONT VIOLATION: fig tag ${boxes["el-fig"].fontSize}px < 24px`);
    }
    if (boxes["el-note"] && boxes["el-note"].fontSize < 38) {
      errors.push(`NOTE-SIZE WARNING: note ${boxes["el-note"].fontSize}px`);
    }
    const textIds = ["el-fig", "el-headline", "el-note", "el-strip"].filter(k => boxes[k]);
    for (let i = 0; i < textIds.length; i++) {
      for (let j = i + 1; j < textIds.length; j++) {
        const a = boxes[textIds[i]], b = boxes[textIds[j]];
        const ov = boxOverlap(a, b);
        const minA = Math.min((a.right - a.left) * (a.bottom - a.top), (b.right - b.left) * (b.bottom - b.top));
        if (ov / minA > 0.02) {
          errors.push(`OVERLAP: ${textIds[i]} & ${textIds[j]} overlap ${(ov / minA * 100).toFixed(1)}%`);
        }
      }
    }
    // Check note vs hero intersection margin and hero vs strip gap
    if (boxes["el-hero"] && boxes["el-strip"] && boxes["el-hero"].bottom > boxes["el-strip"].top - 6) {
      console.log(`GAP INFO: hero bottom=${boxes["el-hero"].bottom}, strip top=${boxes["el-strip"].top}`);
    }
    console.log("Boxes:", JSON.stringify(boxes));
    console.log("QC Errors:", errors.length ? errors : "0 ERRORS (PASSED)");
  }
} finally {
  await browser.close();
}
