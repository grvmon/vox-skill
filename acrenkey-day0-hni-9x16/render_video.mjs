#!/usr/bin/env node
/**
 * Deterministic 30fps HTML5/GSAP renderer -> 1080x1920 MP4 via Puppeteer + ffmpeg pipe.
 * Usage:
 *   node render_video.mjs preview   -> renders keyframe QC PNGs across all 16 scenes into out/preview/
 *   node render_video.mjs full      -> renders 1074 frames & muxes master_hni_35s.wav -> out/acre-key-day0-hni-9x16.mp4
 */

import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const puppeteer = require("/Users/gauravmongia/.vox-collage-explainer/engine/node_modules/puppeteer-core");

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.join(ROOT, "out");
const PREVIEW_DIR = path.join(OUT_DIR, "preview");
const HTML_URL = pathToFileURL(path.join(ROOT, "index.html")).href;
const AUDIO_WAV = path.join(ROOT, "audio", "master_hni_35s.wav");
const FINAL_MP4 = path.join(OUT_DIR, "acre-key-day0-hni-9x16.mp4");

const CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const FPS = 30;
const DURATION = 35.80;
const TOTAL_FRAMES = Math.round(FPS * DURATION); // 1074

async function main() {
  const mode = process.argv[2] || "preview";
  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.mkdirSync(PREVIEW_DIR, { recursive: true });

  const browser = await puppeteer.launch({
    executablePath: CHROME_PATH,
    headless: "new",
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-dev-shm-usage",
      "--allow-file-access-from-files",
    ],
  });

  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
    await page.goto(HTML_URL, { waitUntil: "networkidle0" });
    await page.evaluate(() => document.fonts.ready);

    if (mode === "preview") {
      const times = [
        0.95, 3.85, 6.60, 10.10,
        11.45, 13.50, 15.45,
        18.20, 20.25,
        22.20, 25.25, 28.05, 29.35,
        31.65, 34.40,
      ];
      for (const t of times) {
        await page.evaluate((sec) => window.__seek(sec), t);
        const out = path.join(PREVIEW_DIR, `uhni_${t.toFixed(2).padStart(5, "0")}s.png`);
        await page.screenshot({ path: out, type: "png", optimizeForSpeed: true });
        console.log("Preview saved:", out);
      }
      return;
    }

    console.log(`Rendering ${TOTAL_FRAMES} frames @ ${FPS}fps -> ${FINAL_MP4}`);
    const ff = spawn("ffmpeg", [
      "-y",
      "-loglevel", "error",
      "-f", "image2pipe",
      "-vcodec", "png",
      "-r", String(FPS),
      "-i", "-",
      "-i", AUDIO_WAV,
      "-c:v", "libx264",
      "-pix_fmt", "yuv420p",
      "-crf", "16",
      "-preset", "medium",
      "-c:a", "aac",
      "-b:a", "192k",
      "-shortest",
      "-movflags", "+faststart",
      FINAL_MP4,
    ], { stdio: ["pipe", "inherit", "inherit"] });

    for (let f = 0; f < TOTAL_FRAMES; f++) {
      const t = f / FPS;
      await page.evaluate((sec) => window.__seek(sec), t);
      const buf = await page.screenshot({ type: "png", optimizeForSpeed: true });
      if (!ff.stdin.write(buf)) {
        await new Promise((res) => ff.stdin.once("drain", res));
      }
      if ((f + 1) % 90 === 0 || f === TOTAL_FRAMES - 1) {
        console.log(`Rendered frame ${f + 1}/${TOTAL_FRAMES} (t=${t.toFixed(2)}s)`);
      }
    }
    ff.stdin.end();
    const code = await new Promise((res) => ff.on("close", res));
    if (code !== 0) throw new Error(`ffmpeg exited with code ${code}`);
    console.log("DONE:", FINAL_MP4);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
