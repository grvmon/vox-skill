---
name: vox-collage-explainer
description: Turn any topic into a short Vox-style animated explainer video, end to end. Researches the topic, writes a fact-checked voiceover script, generates narration and collage images (B&W halftone or real-color `--color` cut-outs, `#E88D67` → `#9E3F23` terracotta gradient paint blocks, Titanium Frost `#FAFAFA` paper, `#2B2D31` Obsidian Black ink notes drawn with p5.brush, grid paper, newspaper clippings, ransom-note type, WCAG 7AAA `>= 7.0:1` text contrast), and renders a stop-motion MP4 with Remotion. Use whenever someone asks for a Vox-style video, explainer animation, collage/cut-out video, or animated reel/short about any subject.
---

# Vox-style collage explainer

The user gives a topic. You deliver a finished MP4 (1920x1080, H.264/AAC, default ~10 s) in the house collage style, plus the script and sources. The user should not have to do anything else: install, research, write, generate and render yourself, and only stop to ask when something genuinely needs their decision (for example, approving a download from a website, or spending a lot of credits).

## The look (why it works)

It is a paper collage animated by hand. On a crisp Titanium Frost (`#FAFAFA`) board, a black-and-white photo or engraving is cut out with a thin `#FAFAFA` edge and a newspaper halftone dot screen, and slapped down on a painted terracotta gradient block (`#E88D67` → `#9E3F23`). Obsidian Black (`#2B2D31`) felt-pen notes circle and point at things, gradient brush underlines sit cleanly beneath key words, a grid panel and a clipped newspaper column sit behind, and big serif titles type on. The last beat lands on a ransom-note word. Everything moves "on twos", while the textures and line jitter move slowly, so it feels handmade rather than jittery, and every text element maintains WCAG 7AAA (`>= 7.0:1`) contrast. `#E88D67` → `#9E3F23` is the only accent gradient—don't use a dark background.

### Word-synced captions (`vox-ank` style)
Every video automatically generates word-synced captions rendered above the beats:
- **Chunking:** 3-word chunks grouped cleanly and aligned to word-level timestamps in `timing.json`.
- **Safe area:** Placed cleanly inside platform safe bounds (`bottom: 72px` in 16:9 YouTube; `bottom: 295px` in 9:16 Instagram Reels / YouTube Shorts, centered between `safe.left` and `width - safe.right`).
- **Typography & contrast:** Rendered in **Cormorant Garamond Bold (700)** (`~38px` in 16:9, `~44px` in 9:16) with `#2B2D31` Obsidian Black resting text and zero pill container box.
- **Highlighter wash:** The currently spoken word highlights with `linear-gradient(135deg, #E88D67, #9E3F23)` terracotta gradient fill, `#FFFFFF` text, and subtle ambient shadow.

The engine handles all of this; your job is the story, the pictures and where the notes point.

## Workflow

Paths below use `SKILL_DIR` for this skill's folder and `VOX` for `python3 "$SKILL_DIR/scripts/vox.py"`.

### 1. Set up (first run only)

Run `VOX doctor`. If anything is missing, run `VOX setup`. It installs the engine (Remotion, p5.brush, headless Chrome) and a Python venv into `~/.vox-collage-explainer` and takes about a minute. It needs Node 18+ and ffmpeg. If those are missing, install them (on macOS `brew install node ffmpeg`) and re-run.

### 2. Research the topic

Use web search to find how the thing actually works. Aim for 3–5 solid sources: primary papers, university or agency pages, reputable journalism. Pick **one** surprising, concrete mechanism or fact that fits in the time. A good explainer answers a question the viewer already half-wonders about ("why can't you tickle yourself?"). Save notes with links to `<project>/research.md`. Every claim in the script must trace to a source. If a fact is contested, either say so or pick a different fact.

### 3. Write the script (Humanizer Editorial Rules)

Write like a sharp, curious human journalist with dry wit—never like a textbook or corporate chatbot.

- **Banned AI Vocabulary:** NEVER use filler words or AI clichés: *"in today's world"*, *"delve into"*, *"testament"*, *"tapestry"*, *"pivotal"*, *"furthermore"*, *"it turns out"*, *"a closer look reveals"*, *"seamlessly"*, *"revolutionize"*, *"crucial role"*.
- **Sentence Tempo & Conversational Architecture:**
  1. **The Cold Hook (Beat 1):** Punchy, unexpected observation (3–6 words). Drop the viewer directly into a tangible scene.
  2. **The Mechanism / Tension (Beats 2–3):** Relatable, concrete facts. Use short, rhythmic sentences (one breath each). Avoid dry abstractions; show physical objects (a missing chicken, an inverted bowl, a tickled foot).
  3. **The Deadpan Payoff (Final Beat):** Contrast the serious documentary framing (`FIG. 01`, forensic charts, alibi audits) with absurd human or canine reality. The sentence lands squarely on the final ransom-note word.
- **Pacing Math:** About 2.6 spoken words per second: 10 s ≈ 25 words in 4 beats, 20 s ≈ 50 words in 6–7 beats, 30 s ≈ 75 words in 9–10 beats.
- Show the user the script in one line before generating anything paid. Don't wait for approval unless they asked to review it.

### Tactile Foley & Soundscape
Every video layers tactile analog audio so the collage feels physically assembled on a desk:
- **Tape Peels (`sfx_tape`):** Crisp adhesive pull-and-stick snaps accompany every tape tag and figure label.
- **Marker Strokes (`sfx_marker`):** Soft, natural felt-pen drag sounds accompany handwritten circles and underlines.
- **Paper Rustle (`sfx_sheet` & `sfx_slide`):** Cotton paper sliding friction triggers when sheets and charts enter.
- **Card Slap (`sfx_slap`):** Tactile dull thuds when cut-out photos and ransom letters drop into place.

### 4. Storyboard

Create the project with `VOX new <project> --title "<title>"`, then write `<project>/storyboard.json`. Read `references/storyboard.md` now for the beat types, every field and a complete example. In short:

| beat type | use it for | centre of the frame |
|---|---|---|
| `subject` | the hook, a person or object doing the thing | a cut-out photo on a terracotta gradient block, title column on the right |
| `diagram` | how it works inside (anatomy, machine, map) | an engraving on a terracotta gradient disc, with ink arrows, circles and labels |
| `chart` | a signal, a trend, before/after numbers | graph paper with a terracotta highlight series and an ink series |
| `stat` | one striking number | ransom-note number on a terracotta gradient block, caption |
| `closer` | the payoff, usually last | a cut-out on terracotta gradient, beige sheet with headline + ransom word + source |

Each beat's `line` must be exactly its sentence of the script, in order, because timings come from matching those words. Cues like `"cue": "cerebellum"` fire when that word is spoken. Images are listed per beat and generated next.

### 5. Voiceover

Generate the voiceover with any available TTS tool (`flow_narrate`, Gemini TTS, ElevenLabs `creative_generate_speech` with `eleven_v4`, or as a last resort `VOX say <project>`). Save to `<project>/public/audio/vo.mp3`.

- Keep spoken words identical to the storyboard lines (`...` or stage directions shouldn't alter words).
- **Recommended for crisp beat timing (especially without `whisper-cli`):** generate **one short audio clip per beat** (so pacing inside each beat can breathe naturally), then stitch them with explicit `>= 0.50s` inter-beat gaps via `VOX join <project> clip1.mp3 clip2.mp3 ... --gaps 0.60 --trail 0.60`. If generating one continuous file, leave `>= 0.50s` silence between beat sentences (`silencedetect` splits on the `N-1` longest pauses, so long internal commas can otherwise steal a beat boundary).

### 6. Images

Read `references/image-prompts.md` for prompt templates that cut out cleanly. Typically you need 1–2 **photos** (`--kind photo`), 1 **engraving** (`--kind engraving`) and 1 **props** sheet (`--kind props`). Generate bespoke 16:9 images (`>= 1280×720`) per beat using `image-generator`, `flow_generate`, ElevenLabs `creative_generate_image`, or (after asking the user) public-domain archival images. Save each to `<project>/work/src/<name>.png`.

For each image:
1. Run `VOX grid <image>` and **look at the `_grid.jpg`** to read source-pixel coordinates of key points (`face`, `hands`, diagram parts, arrow endpoints).
2. Cut it out:
   - `VOX cutout <project> <name> <image> --kind photo` (add `--wiggle x0,y0,x1,y1 --pivot px,py` for a rotating hand/limb).
   - Add `--color --halftone 0` (or `--color --halftone 0.08`) for warm real color instead of B&W archival halftone.
   - Add `--include-objects` when a subject appears next to props (bowls, plates, kibble) that Apple Vision foreground segmentation alone drops, and adjust `--min-frac` (`0.0005` to keep small props/crumbs, `0.01` to drop noise). Use `--edge 4` for tighter borders over terracotta discs, and `--shadow-lift 0.08` so dark wood or shadow detail doesn't crush to flat black.
   - `--kind engraving` for illustrations on plain paper; `--kind props --names a,b,c` for a multi-object sheet named left to right.
3. **Inspect `<project>/public/img/<name>.png` immediately** before moving on.
4. Put the points in the storyboard (source px from `_grid.jpg`).

### 7. Render and check

1. Run `VOX make <project> --draft` first (timing + layout + brush cache + half-res preview) and **inspect `<project>/out/contact.jpg`**: check for overlaps, cut-off hands/tags, stray cutout background, and beat sync.
2. Fix points/cues/pan/push in `storyboard.json` and run full `VOX make <project>`.
3. **Run `VOX qc <project>`** to audit `scene.json` geometry/bounds/overlaps and measure WCAG 7AAA (`>= 7.0:1`) contrast across rendered `1080p` frames (`ERROR:` exits non-zero). Inspect specific frames with `VOX sheet <project> <frames…>`.

### 8. Deliver

Give the user:
- the final MP4 from `<project>/out/<slug>.mp4`;
- the script;
- 2–4 source links;
- a summary of generated assets (and approximate credit cost if using a paid connector like ElevenLabs — ~200 credits/voice take, ~190/image, ~430/reference edit, ~17/SFX; optional music bed asks first).

### 9. Post-Delivery Evolution (Self-Learning Loop)

Whenever the user corrects an output, requests a reusable visual/audio change, or `VOX qc` surfaces a new defect class:
1. **Log (`LEARNINGS.md`):** Add a new `L-0XX` entry with symptom, root cause, invariant, and enforcement tier.
2. **Graduate to Code:** Port reusable fixes from project `storyboard.json` into `layout.py` / `Video.tsx` / `vox.py qc` (promote new failure modes to `ERROR:` gates so they can never recur).
3. **Verify (`VOX selftest`):** Run `VOX selftest` and `npx tsc --noEmit` to confirm skill ↔ runtime engine parity, clean SFX audio, and 0 errors in both `16:9` and `9:16`.
4. **Publish:** Sync `~/.vox-collage-explainer/` via `VOX setup` and push updated skill files to git (`grvmon/heygen`).

## Guardrails & Mandatory QC

Follow these non-negotiable rules learned from production runs:

1. **Never upscale photo crops `> 1.4×`:** Generate a dedicated wide composition per beat rather than slicing a tiny corner crop out of one image (`VOX cutout` warns when `scale > 1.4×`).
2. **Always inspect cutouts via `read_file`:** Never trust an uninspected `VOX cutout` result. Use `--include-objects` whenever Apple Vision drops non-living props beside a subject.
3. **Protect beat splits (`>= 0.50s` gaps via `VOX join`):** When `whisper-cli` is absent, `by_silence()` picks the `N-1` longest silences. Internal dramatic pauses (`~0.35s`) will mis-split beats unless inter-beat gaps are clearly longer (`>= 0.50s`). Inspect `timing.json` after `VOX timing`.
4. **Enforce WCAG 7AAA (`>= 7.0:1`) strictly:**
   - Use ONLY `#FAFAFA` (Titanium Frost), `#2B2D31` (Obsidian Black), `#E4DAC6` (beige sheet), and `#E88D67` → `#9E3F23` (terracotta gradient). No yellow (`#F4C430`), no muted grey text (`color='muted'`), no dark backgrounds.
   - **Never place text directly on top of `#E88D67` → `#9E3F23` gradient fills** (`2.1:1–6.3:1` fails 7AAA). Gradient belongs only behind cutouts, on chart strokes, as `<Tag>`/`<Ransom>` borders/tabs, or as baseline underlines set well below descenders (`y + size * 1.18`). Use `pill: true` (`#FAFAFA` backing) over charts and dense grid marks.
5. **Camera stability & grid coordinates:** Read points from `_grid.jpg`, never guess. Set `push: 0.0`, `pan`, or `freeze_at` when sharp composition holds matter.
6. **HNI editorial restraint & pacing:**
   - Never repeat the same beat framing or "head-in-a-circle" composition across consecutive beats (`subject` -> `diagram` -> `chart`/`stat` -> `closer`).
   - Leave `"annotate": []` on `closer` when a costume, frame, or witness box already isolates the subject cleanly; leave `closer` `scribble` omitted (`false` by default) unless intentional.
   - Every prop must literally match the script noun (e.g., chicken drumstick for chicken case, not a generic femur) and clear all 60px frame margins.
   - Keep arrows, tags, and circles non-intersecting—extend arrows to within `15–20px` of their target and place diagram tags clear of disc borders.
7. **Mandatory `VOX qc` gate:** Never deliver before running `VOX make <project>` -> visually inspecting `contact.jpg` & full-res frames -> running `VOX qc <project>` cleanly with `0 errors`.
8. **Keep global edits clean:** Prefer `storyboard.json` or prompt fixes for one-off tweaks. Only edit `engine/` for reusable bugs, and run `VOX setup` afterward to sync `~/.vox-collage-explainer/engine/`.
9. **Platform Safe Areas (Hard `VOX qc` Error Gate):**
   - **16:9 (`1920×1080` YouTube / Desktop):** `safe = { left: 60, right: 60, top: 80, bottom: 120 }` → all text (`typed`, `tag`, `hand`, `clipping`, `num`) must stay inside `x ∈ [60, 1860]`, `y ∈ [80, 960]` to clear player bars and `vox-ank` captions.
   - **9:16 (`1080×1920` Meta Ads / Instagram Reels / YouTube Shorts):** Set `"format": "9:16"` in `storyboard.json`; **Meta Ads Guardrail (`14%` top, `35%` bottom, `6%` sides)** → `safe = { left: 65, right: 140, top: 269, bottom: 672 }` (`x ∈ [65, 940]`, `y ∈ [269, 1248]`) to clear Meta Ads top/bottom UI, CTA overlays, and right-side Reels icons. When captions are enabled, `y ∈ [1182, 1248]` is reserved exclusively for `Captions`, and all beat text, clippings, and cutouts stay above `y ≤ 1165` so subtitles never overlap frame elements.
   - `VOX qc` rejects any text crossing `safe` (both at `t=0` and after `Camera` `push`/`pan` at `t=1`) as an **`ERROR:`** (non-zero exit).
10. **Desktop & Mobile Minimum Font Sizes (Hard `VOX qc` Error Gate):**
   - **Titles / Headlines (`serif`):** `>= 48px` (`54–96px` typical; use Cormorant Garamond Bold 700, including `#FAFAFA` pill-backed `stat` numbers and `closer` cards instead of `Ransom` cutouts).
   - **Handwritten Notes (`hand`):** `>= 44px` (`48–64px` typical).
   - **Tags (`tag`):** `>= 24px`.
   - **Labels / X-Axis / Source (`typed` `elite`):** `>= 24px` in `16:9` and `>= 26px` in `9:16` so text stays legible at phone size (`390px` wide). *(Newspaper `clipping` body copy is exempted as decorative archival texture.)*
   - **`vox-ank` Captions:** `~38px` in `16:9`, `~44px` in `9:16`.
11. **Chart Label Z-Order:** In `beat_chart`, always emit `tag` and `label` pills after all `brush` layers so morphed strokes never cross over pill text.
12. **Arrow Routing & Obstacle Clearance (Hard `VOX qc` Error Gate):**
   - Never set `arrow_to` on an uncircled person/face point inside a cutout — arrows may only target **circled** elements (stopping at the outer rim), chart series points, or non-cutout targets.
   - Ensure chart `label` (`at`) and `clipping` boxes do not sit in the path of a `note` arrow.
   - `VOX qc` rejects any `_arrow` stroke that crosses non-source text/labels, crosses a `clipping`, targets an uncircled cutout interior, or slices across a cutout's head/face zone as an **`ERROR:`**.
13. **Frame-1 Hook Timing & `9:16` Editorial Framing:**
   - **Never leave Beat 1's hero element empty past `f8` (`0.27s`)** — cap Beat 1's first reveal (`number_cue` / `title_cues[0]`) at `<= 8` so Frame `0.5s` hooks immediately, and avoid repeating the spoken VO verbatim across center serif + bottom captions (`3×` duplication).
   - **`9:16` Sheet-on-Desk (`Board` in `Video.tsx`):** Render the active `9:16` safe zone as a taped `#FAFAFA` drafting sheet over a warm `#ECE5D8` parchment desk so Meta Ads `14% / 35%` unsafe margins look intentional; `stat` `card: true` boxes include `26px` bottom padding so descenders (`9`, `g`, `y`) never clip the border.

## Good judgment calls

- **Fewer, bigger ideas.** One mechanism per video. If the research is rich, save the rest for a follow-up rather than cramming it in.
- **Real copy only.** Clipping text, labels and numbers must be true and sourced. Never invent a statistic to fill a `stat` beat. Use one from the research, or pick another beat type.
- **People and likeness.** Generated "archival" people are fictional. Don't generate images of real, identifiable people or brand logos. For a real historical figure, use a genuine public-domain photo (ask before downloading), or show their work or objects instead.
- **Points come from looking.** Always read coordinates off the grid image rather than guessing. A circle that misses the face looks broken.
- **When something looks off,** prefer changing the storyboard over editing engine code. The beat layouts are tuned. If you do change the engine, the source is in `engine/`, and `VOX setup` copies it into place.

## Files

- `scripts/vox.py`: the CLI for everything above (`VOX -h`).
- `scripts/layout.py`: beat layouts, mapping storyboard to scene.
- `scripts/render_brush.mjs`: p5.brush layer renderer.
- `engine/`: the Remotion project that draws scenes.
- `references/storyboard.md`: the storyboard format with a full example (read before step 4).
- `references/image-prompts.md`: image prompt templates (read before step 6).
- `examples/tickle/`: a complete worked example (research, script, storyboard).
- `assets/sfx/`: paper, marker, typewriter and scribble sounds, cued automatically.
