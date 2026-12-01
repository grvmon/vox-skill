import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const puppeteer = require("/Users/gauravmongia/.vox-collage-explainer/engine/node_modules/puppeteer-core");

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.join(ROOT, "..", "out", "preview", "v2_scene1");
fs.mkdirSync(OUT_DIR, { recursive: true });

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

  for (const id of ["concept-a", "concept-b", "concept-c"]) {
    await page.evaluate((cid) => window.__showConcept(cid), id);
    await new Promise(r => setTimeout(r, 80));
    await page.screenshot({ path: path.join(OUT_DIR, `scene1_${id}.png`), type: "png" });
  }
  console.log("Rendered 3 concepts to", OUT_DIR);
} finally {
  await browser.close();
}
