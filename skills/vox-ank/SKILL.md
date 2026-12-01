---
name: vox-ank
description: Unified Google-API-first Vox-style editorial collage & documentary video studio. Hybrid rendering (Gemini Nano Banana 2.1 / 3 Pro Image + Gemini Omni 1.2 Flash + Remotion + p5.brush + Documentary Title Cards) with Gemini 3.8 TTS, Lyria 3.5 music, Gemini 3.5 Transcribe word alignment, and automated multi-gate QC. Defaults to 16:9 (1920x1080) with center-safe 9:16 Reels crop margins.
---

# vox-ank Studio

Turn any topic, photo, or talking-head video into a broadcast-grade Vox-style explainer, documentary, or reel.

## Core Defaults
- **Engine (`--mode`):** `hybrid` (default: Google AI moving plates/cutouts + Remotion/`p5.brush` typography, charts, & doc-titles), `ai` (pure `gemini-omni-1.2-flash` + `ffmpeg`), `code` (pure Remotion + `p5.brush`).
- **Subjects & Palette:** All subjects (buildings, humans, products, props) are **natural full color** (`--color-mode color` default). Canvas: `#FAFAFA`, Anchor Ink: `#2B2D31`, Body/Decor: `#55555A`, Accent: `#E88D67 → #9E3F23`.
- **Format (`--format`):** `16:9` (`1920×1080`) default, **center-safe `9:16` crop zone** (`608×1080` center strip). Native `9:16` (`1080×1920`) enforces the **Instagram Reels safe-area guardrail** (`left=60, right=120, top=250, bottom=400` → `900×1270` safe content area; subtitles above bottom `400px`, no text near right `120px` engagement icons). Also supports `1:1`, `4:5`.
- **Google API Stack (`GEMINI_API_KEY`):** `gemini-4-hydrogen` (research/script), `gemini-nano-banana-2.1` / `gemini-3-pro-image` (keyframes/cutouts), `gemini-omni-1.2-flash` (motion/diorama/A-roll), `gemini-3.8-flash-tts` (`Charon` documentary default; `gemini-3.8-flash-lite-tts` for drafts), `lyria-3.5` (ducked music), `gemini-3.5-transcribe` (word timings), `gemini-decision-1` (QC).

## Operating Mode: Every-Stage Alignment (Ask 1-by-1)
Stop at **each of the 4 stages** below and ask decisions **1 question at a time** before proceeding:
1. **Stage 1 — Story & Script:** Research with `google_search` (3–5 sources, save `research.md`). Pick narrative arc (`references/story-arcs.md`) + `<=3s` hook + through-line object. Draft script (`~2.5` words/sec). **Ask/confirm script & arc.**
2. **Stage 2 — Style & Keyframes:** Pick from Core 4 (`vox-classic`, `ank-editorial`, `doc-titles`, `diorama`) or 10+ Era/Culture Presets (`references/prompts-look.md`). Optionally run a 1-frame style bake-off. Generate keyframes/cutouts (`VOX grid` → `VOX cutout`). **Ask/confirm style & contact sheet.**
3. **Stage 3 — Audio & Captions:** Generate narration (`gemini-3.8-flash-tts`), word timings (`gemini-3.5-transcribe`), and music (`lyria-3.5` or SFX-only for `<=15s`). **Ask which caption style to use:** `vox-highlighter`, `vox-kinetic-bold`, `vox-dymo-tape`, or `clean + .srt`.
4. **Stage 4 — Render & Multi-Gate QC:** Run `VOX build` → `VOX debug` (`<0.5s` wireframe) → `VOX check` (safe-zone/overlap/contrast/face-box gate) → `VOX brush` → `VOX render`. **Mandatory Every-Frame Image QC:** inspect `out/contact.jpg` via `read_file` and verify **every frame/beat** (safe-area clearance, zero text clipping, background cohesion, cutout edges, and caption contrast) + run fresh-eyes Reviewer (`>=8/10` bar) before delivering.

## CLI (`VOX = ~/.vox-ank/venv/bin/python3 ~/.gemini/config/skills/vox-ank/scripts/vox.py`)
- `VOX doctor` / `VOX setup` — verify/install Python `>=3.10` (`google-genai>=3.5.0`), Remotion + Chrome, Apple Vision `subject_mask`.
- `VOX new <project> --title "<t>" [--format 16:9] [--theme vox-classic] [--mode hybrid]`
- `VOX grid <image>` / `VOX cutout <project> <name> <image> --kind photo|engraving|props [--color-mode bw|color|halftone-color|duotone] [--deshadow] [--wiggle x0,y0,x1,y1]`
- `VOX audio <project> [--fast-tts] [--no-music]` — runs `gemini-3.8-flash-tts` + `lyria-3.5` + `gemini-3.5-transcribe` (or use **Flow MCP** `flow_voices` + `flow_narrate` for studio documentary narration).
- `VOX build <project>` / `VOX debug <project>` / `VOX check <project> [--strict]`
- `VOX render <project> [--draft] [--beat N]` / `VOX make <project>`

## References (Load Only When Needed)
- `references/schema.md` — `storyboard.json` schema, all 9 beat types + `doc_title` + `ai_plate`.
- `references/prompts-look.md` — Core 4 + 10 Era Presets, 5-part image & 5-axis motion prompt templates.
- `references/story-arcs.md` — 14 narrative arcs, hook patterns, 2-shot cadence, anti-monotony rhythm.
- `references/doc-titles.md` — 6 Documentary Title Archetypes & foley map.
- `references/modes-aroll-croll-host.md` — A-roll, C-roll locks, Host 2-plate recipes.
