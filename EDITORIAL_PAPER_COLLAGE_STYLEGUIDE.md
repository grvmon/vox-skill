# acre&key Editorial Paper-Collage Styleguide & 100-Video Guardrails
## Tactile Architectural Print Collage & Bengaluru Micro-Market Intelligence

> **Style Version:** 1.0  
> **Target Format:** 9:16 Vertical (`1080 × 1920 px`)  
> **Aesthetic DNA:** Warm Architectural Print Editorial (*Monocle* / *Architectural Digest*) × Tactile Paper-Cutout Collage × Urban Data Journalism

---

## 1. Canvas, Borders & Framing

* **Output Aspect Ratio:** `9:16` vertical (`1080 × 1920 px`).
* **Outer Passe-Partout Mat Border:**
  * **Color:** Flat, untextured Warm Ivory (`#F7F3EC`).
  * **Thickness:** `~12%` of canvas width on left/right (`~130 px`), `~12.5%` of canvas height on top/bottom (`~240 px`).
  * **Edge Treatment:** Razor-sharp `90°` rectangular inner cutout. **No** rounded corners, **no** inner border stroke, and **no** drop shadow between the mat and the inner artwork (flush gallery-mat look).
* **Inner Artwork Canvas (`~820 × 1440 px`):**
  * **Base Gradient:** Soft radial/vertical wash from **Warm Peach-Cream** (`#F6E4D6`) in the upper-center to **Apricot-Blush** (`#F1D6C3`) at the mid-edges and **Warm Terracotta-Sand** (`#EBCBB5`) near the bottom horizon.
  * **Surface Texture:** Fine matte cotton / cold-press watercolor paper grain (`3–5%` opacity) across the entire inner canvas.

---

## 2. Color Tokens

| Token | Hex | Role & Usage |
| :--- | :--- | :--- |
| `--obsidian-black` | `#2B2D31` | Primary editorial ink, display headings, logo box & dark breakout surfaces (`13.22:1` AAA on Titanium Frost) |
| `--titanium-frost` | `#FAFAFA` | Foundation canvas, torn paper boxes, HUD surfaces & text on Obsidian Black (`13.22:1` AAA) |
| `--cta-gradient` | `#E88D67 → #9E3F23` | Primary Copper CTA buttons only (`0 1px 2px rgba(43,45,49,0.35)` text-shadow) |
| `--text-copper-aaa` | `#9E3F23` | Section kickers, valuation metrics & Terracotta Copper highlight boxes (`6.31:1` AA on Titanium Frost) |
| `--highlight-peach` | `#E88D67` | Accents, focus rings & kickers on dark `--obsidian-black` surfaces only |
| `--neutral-grey` | `#55555A` | Muted Slate for analytical body copy, captions & secondary ledger labels (`7.10:1` AAA on Titanium Frost) |
| `--mat-ivory` | `#F7F3EC` | Outer passe-partout frame (flat, untextured) |
| `--paper-peach` | `#F4DFCF` | Inner canvas base paper (`#F6E4D6` → `#EBCBB5`) |
| `--paper-warm` | `#EBCBB5` | Lower-canvas atmospheric warmth |
| `--card-parchment` | `#F9EFE6` | Label plaques & torn-map base (`#F3E2D2`) |
| `--torn-rim` | `#FAF4EC` | Deckled off-white torn paper edge (`3–5 px`) |
| `--taupe-line` | `#9E8E82` | Cadastral plot grids, topographic contours (`#A8968A`) |
| `--skyline-pink` | `#E896A4` | Tabebuia / blossom accent tree |
| `--shadow-paper` | `rgba(43, 45, 49, 0.22)` | Soft ambient + directional drop shadow under cutouts |

### Brand Wordmark & Header Lockup (9:16 Reels)
* **Logo Box (`acre&key`):** Separate unit on the top-right (`top: 184px; right: 56px`), `Josefin Sans` weight `400`, `#FAFAFA` (`--titanium-frost`) on `#2B2D31` (`--obsidian-black`) box (`13.22:1` AAA).
* **Series Pill (`DAY 1/30`):** Centered at `top: 185px` in `#2B2D31` (`--obsidian-black`) with `#E88D67` (`--highlight-peach`) text.
* **3-Box Stacked Hero Headline:** Centered (`left: 64px; right: 64px; top: 256px`), *Playfair Display* `900` — Box 1 `#2B2D31` on `#FAFAFA` grid paper, Box 2 `#FAFAFA` on `#9E3F23` Terracotta Copper, Box 3 `#FAFAFA` on `#2B2D31` Obsidian Black.

---

## 3. Background Technical & Print Micro-Elements

All background motifs sit **flat on the paper** (no drop shadows) at low-to-medium contrast so they never compete with the foreground:

1. **Top-Left Halftone Dot Matrix:** Diagonal fade of tiny terracotta-copper dots (`#9E3F23`, `1.5–2 px` dots at `35%` opacity, `6–8 px` grid) densest at the top-left corner, dissolving smoothly inward.
2. **Mid-Right Halftone Dot Matrix:** Vertical cluster of matching dots hugging the right inner edge (`~38–55%` down), fading inward.
3. **Top-Right CAD Floor Plan:** Architectural room/wall blueprint fragment tilted `~40°`, clipped at the top-right corner, drawn in thin charcoal ink (`0.75–1 px`) with a subtle dashed amber bounding box (`#D89A6C`).
4. **Lower-Right CAD Site Detail:** Small tilted (`~30°`) architectural/furniture plan fragment at `~68–76%` down on the right edge.
5. **Upper-Left Hatching:** Subtle horizontal cluster of fine wavy taupe lines just below the top-left halftone dots.
6. **Lower-Left Topographic Contours:** Delicate, concentric organic elevation contour curves in faint warm taupe (`~40%` opacity) hugging the left edge (`~62–78%` down).
7. **Registration Crosshairs (`+` / `✦`):** 4 tiny, ultra-thin 4-point star/crosshair marks (`15–22 px` span) scattered sparsely in open corners as drafting registration cues.

---

## 4. Foreground Elements & Layer Hierarchy

* **Upper Negative Space (`Top 0–28%` of inner canvas):**
  * Kept completely clean and open for **headline typography**, **Instagram top UI safe zone**, or **animated title reveals**.
* **Mid-Left Edge Cutout (`~22–44%` down):**
  * A crisp, illustrated paper-cutout **modern 4–5 story apartment building** (warm sand/beige facade, glass balconies, base greenery) emerging from the left inner border, grounded with a thin ink shadow line.
* **Hero Focal Cluster (`~32–64%` down, centered):**
  * **Layout:** Balanced `2 × 2` grid (or `1` hero island + `2–3` stat plaques for deep-dive slides).
  * **Torn-Paper Map Islands:** Irregular organic silhouettes with a **deckled, ragged off-white torn paper rim** (`3–5 px`, `#FAF4EC`) and a **soft 3D drop shadow** (`0px 8px 18px rgba(40, 24, 14, 0.22)`).
  * **Map Interior:** Cream parchment (`#F3E2D2`), fine grey-taupe cadastral parcel grid, **thick curving charcoal arterial roads** (`3–5 px`), and **2–3 bold burnt-orange (`#F26B21`) filled polygonal zoning blocks**.
  * **Label Plaques:** Rectangular parchment strip (`#F9EFE6`) centered over each map with a soft shadow (`0px 4px 10px rgba(30, 20, 12, 0.22)`), a **vertical burnt-orange accent bar** (`8–10 px` wide) flush on the left edge, and **bold high-contrast editorial serif** typography (*Playfair Display* / *Source Serif 4* Bold, `#1A1412`).
* **Bottom Cityscape Panorama (`Bottom ~22%` of inner canvas):**
  * Full-width illustrated **Bengaluru skyline** that feathers softly into the peach-cream sky:
    * *Left-center:* **Vidhana Soudha** (sunlit sandstone/cream).
    * *Center-right:* Lush green avenue trees + **pink-blossoming Tabebuia tree**.
    * *Right:* **Namma Metro** elevated concrete viaduct with a purple-and-white train + **modern high-rise residential towers**.
    * *Bottom edge:* Clean, thin sunlit roadway strip terminating flush at the bottom inner border.

---

## 5. Master Prompt Template (Copy-Paste)

Replace the **`[BRACKETED]`** slots for each new slide or scene:

```text
Vertical 9:16 editorial architectural paper-collage infographic, framed inside a wide, flat, untextured warm ivory passe-partout mat border (#F7F3EC) with crisp 90-degree inner corners and no inner stroke.

INNER CANVAS & BACKGROUND:
Warm peach-blush and apricot-cream matte cotton paper background (#F4DFCF to #EBCBB5) with subtle fine paper grain. Flat-printed low-contrast drafting details on the paper: a fading charcoal halftone dot-grid matrix in the top-left corner and along the mid-right edge; a tilted architectural CAD floor-plan line drawing in thin charcoal ink clipped at the top-right corner and a smaller site-plan detail at the lower-right; delicate wavy taupe topographic contour lines along the lower-left edge; and four tiny thin 4-point drafting registration crosshairs scattered sparsely.

LAYOUT & SAFE ZONE:
Leave the upper 28% of the inner peach paper canvas completely clean and empty as negative space for typography.

MID-LEFT EDGE ANCHOR:
Emerging from the left inner border is a crisp paper-cutout illustration of a [modern warm-beige mid-rise apartment building with glass balconies and lush green shrubs at its base].

HERO FOCAL CLUSTER (CENTER):
Arranged in the center in a balanced [2x2 grid] are [four] irregular, hand-torn paper map islands with ragged deckled off-white paper edges and soft realistic drop shadows lifting them off the background. Each torn map shows a cream cadastral street-and-plot grid, bold curving charcoal-black arterial roads, and 2–3 vibrant burnt-terracotta orange (#F26B21) highlighted polygonal land parcels.
Centered across each torn map is a crisp rectangular parchment label strip (#F9EFE6) with a soft drop shadow and a solid vertical burnt-orange accent bar on its left edge, displaying bold high-contrast black editorial serif text reading:
- "[LABEL 1]"
- "[LABEL 2]"
- "[LABEL 3]"
- "[LABEL 4]"

BOTTOM HORIZON PANORAMA:
Spanning the bottom 22% of the inner canvas is a sunlit, editorial illustrated panorama of Bengaluru seamlessly blending into the peach-cream sky: Vidhana Soudha on the left-center, lush green avenue trees and a pink-blossoming Tabebuia tree in the center-right, and an elevated Namma Metro concrete viaduct with a purple-and-white metro train passing in front of modern glass high-rise residential towers on the right, grounded by a clean thin roadway strip at the bottom inner edge.

STYLE & CONSTRAINTS:
Tactile editorial print collage, Monocle and Architectural Digest aesthetic, clean sharp serif typography, warm daylight palette, zero neon, zero glossy 3D, zero stock-photo clutter, zero watermarks.

NEGATIVE / AVOID:
pure white #FFFFFF background, dark mode, black background, neon colors, cyan, bright red, glossy 3D renders, photorealistic stock photos, rounded inner frame corners, drop shadow on outer mat, cluttered text, unreadable gibberish labels, futuristic sci-fi HUD, anime style, watermark, signature, extra borders inside the mat.
```

---

## 6. Multi-Slide & Scene Adaptation Rules

1. **Slide 1 (Cover / Overview):** Use the `2 × 2` torn-map grid + add a 2-line bold editorial serif headline in the upper `28%` negative space.
2. **Slides 2–5 (Single Micro-Market Deep Dive):**
   * Keep the **exact same** ivory mat frame, peach paper, halftone dots, CAD corners, and bottom Bengaluru skyline.
   * Replace the `2 × 2` grid with **1 larger central torn-paper map island** + **2–3 smaller parchment stat plaques** (each with the same left burnt-orange vertical tab) for key metrics (e.g., *Avg. Price/sq.ft*, *Metro Timeline*, *Rental Yield*).
3. **Edge Cutout Swaps:** Swap the mid-left cutout per slide theme (e.g., *tech park glass tower* for Whitefield, *airport expressway flyover* for Hebbal, *villa roofline* for Sarjapur).

---

## 7. 100-Video Consistency Guardrails

### A. Hard Visual & Color Locks
* **No Pure White/Black:** Never use `#FFFFFF` or `#000000`. Always use `#F7F3EC`, `#F9EFE6`, and `#1E1916`.
* **Single Accent Rule:** `#F26B21` (Burnt Orange) is the **only** high-saturation accent color allowed.
* **Paper-First Rule:** Every background must retain the peach-cream gradient and `3–5%` matte cotton grain.

### B. Frame & Border Locks
* **Locked Passe-Partout Ratio:** Keep `#F7F3EC` outer mat at `~12%` horizontal (`130 px`) and `~12.5%` vertical (`240 px`).
* **Sharp Corner Lock:** Crisp `90°` inner corners only—no rounded corners, no border strokes, no mat drop shadows.
* **No Bleed Into Mat:** Nothing may cross into the `#F7F3EC` outer mat.

### C. Background & Safe-Zone Locks
* **Upper 28% Sanctuary:** Keep the top `28%` of the inner canvas 100% free of CAD plans, halftone dots, and buildings.
* **Flat-Printed Background:** Halftones, CAD plans, contours, and crosshairs must never have drop shadows or `>45%` opacity.
* **Density Cap:** Max `2` halftone clusters, `2` CAD fragments, and `4` registration crosshairs per frame.

### D. Hero Cutout & Plaque Locks
* **Torn-Paper Rim:** Every map/photo cutout must have a `3–5 px` `#FAF4EC` deckled rim and soft downward-right shadow.
* **Mandatory Plaque Anatomy:** Parchment strip (`#F9EFE6`) + flush left vertical burnt-orange bar (`8–10 px`, `#F26B21`) + bold editorial serif (`#1E1916`).
* **Grid Discipline:** Max `4` torn-map islands (`2 × 2`) on overview frames, or `1` hero island + `3` stat plaques on deep-dive frames.

### E. Horizon & Illustration Locks
* **22% Horizon Ceiling:** Bottom skyline stays within the bottom `22%` and feathers softly into the peach sky.
* **Unified Illustration Style:** Warm sunlit editorial illustration only—never mix raw photorealistic stock cutouts or glossy 3D renders.

### F. Motion & Animation Locks (For Video / Reels)
* **Tactile Paper Physics Only:** Smooth damped ease-out slides/lifts (`cubic-bezier(0.22, 1, 0.36, 1)`, `0.4s–0.6s`). **Ban** bouncy springs, glitch transitions, whip-pans, and motion blur.
* **Staggered Reveal Order:**
  1. `0.0s`: Base paper + horizon skyline settled (with subtle `1–2%` camera drift or Metro train gliding).
  2. `0.3s–1.2s`: Torn-paper map islands land sequentially (`120 ms` stagger).
  3. `1.2s–1.8s`: Label plaques slide/unfold; orange parcels pulse subtly when spoken.
* **Static Mat Rule:** Keep the outer `#F7F3EC` mat static across the entire video; animate **only** inside the inner canvas.

---

## 8. Pre-Render QC Gate (5-Point Pass/Fail)

1. **Mat Check:** Is the `#F7F3EC` border exact, flat, and `90°`-cornered?
2. **Palette Check:** Are `#F26B21` and `#1E1916` the only high-contrast accents?
3. **Top-Zone Check:** Is the upper `28%` clean for headline / Reels UI?
4. **Plaque Check:** Does every label strip have the parchment fill, left orange tab, and bold serif type?
5. **Skyline Check:** Does the bottom `22%` blend softly into the peach paper without photorealistic clashes?
