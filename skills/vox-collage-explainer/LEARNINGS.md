# Skill Learnings & Evolution Log (`vox-collage-explainer`)

Every user correction, QC failure, or production improvement is logged here and **graduated** through three tiers so the same mistake cannot happen twice:

1. **Tier 1 — Guardrail (`SKILL.md`):** Documented as an explicit rule.
2. **Tier 2 — Default (`layout.py` / `Video.tsx`):** Baked into template/engine defaults.
3. **Tier 3 — Hard Gate (`vox.py qc` / `vox.py selftest`):** Enforced automatically with non-zero exit (`ERROR:`).

---

## Active Learnings

| ID | Date | Symptom | Root Cause | Permanent Fix & Rule | Enforced By |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **L-001** | 2026-11-30 | Audible 60Hz hum & shrill FM squeak in audio | Synthetic `sfx_room.mp3` (60/120Hz) & `sfx_squeak.mp3` (FM chirp) | Removed both files; use organic mid-frequency foley (`sfx_marker`, `sfx_tape`, `sfx_sheet`, `sfx_slap`). | `assets/sfx/` + `vox.py selftest` |
| **L-002** | 2026-11-30 | Heavy box behind captions | Old pill-box caption styling | Replicated `vox-ank` floating 3-word captions (`bottom: 72px` 16:9 / `295px` 9:16), terracotta active-word highlight. | `Video.tsx` + `SKILL.md` |
| **L-003** | 2026-11-30 | Inconsistent `Newsreader` & `Ransom` cutout blocks | Mixed fonts (`Newsreader`, `Playfair`, `Archivo`) on headlines & `stat`/`closer` | Standardized on **Cormorant Garamond Bold (700)** across headlines, clippings, closer cards, and `#FAFAFA` pill-backed `stat` numbers. | `Video.tsx` + `layout.py` |
| **L-004** | 2026-12-01 | Descending terracotta chart stroke crossed `69-POINT SCORE` pill (`2.64:1`) | `series[1]` brush layer emitted after `series[0]` pill tag | Defer all chart `tag`/`label` pills into `post_els` after all `brush` strokes; place lower-series tag below start dot when another series starts higher. | `layout.py` + `vox.py qc` |
| **L-005** | 2026-12-01 | Text clipped near top/right/bottom platform UI in 9:16 & 16:9 | `qc_scene` used `top: 100` (too high for Reels header) | Embedded `safe` (`16:9`: `60/60/80/120`, `9:16`: `60/140/220/420`) and promoted violations to hard `ERROR:`. | `layout.py` + `vox.py qc` + `SKILL.md` |
| **L-006** | 2026-12-01 | `Source:` (`19px`) & `xlabels` (`22px`) too small at phone size | Desktop-sized labels reused in 9:16 mobile | Enforced `24px` (16:9) / `26px` (9:16) `elite` floor, `24px` `tag`, `44px` `hand`, `44px` `9:16` captions as hard `ERROR:`. | `Video.tsx` + `layout.py` + `vox.py qc` |
| **L-007** | 2026-12-01 | Soft cutouts (`1.52×–1.66×` upscale warnings) | Source crops < 1400px wide or downscaled before `VOX cutout` | Prepare 2K (`2048px+`) sharpened sources or native 1:1 crops so every cutout stays `<= 1.4×`. | `vox.py qc --strict` + `SKILL.md` |
| **L-008** | 2026-12-01 | Flat single-plane camera & static sticker edges | Single-plane `Camera`, tight `stat` pill, no `whip`/`peel` | Added 3-plane parallax (`CamCtx`), `Cutout` breath, masking tape corners, framed `stat` card, `whip`/`peel` transitions, and `apply_focus` zoom. | `Video.tsx` + `layout.py` |
| **L-009** | 2026-12-01 | Arrows crossing faces, chart labels, or clippings | Uncircled `arrow_to` into cutout interior; chart `label.at` or `clipping` in arrow path | Added geometric arrow-clearance checks in `vox.py` (`qc_scene` + `selftest`) rejecting arrows that cross text/labels, clippings, or uncircled cutout interiors/faces; documented Guardrail 12. | `vox.py` + `layout.py` + `SKILL.md` |
| **L-010** | 2026-12-01 | 9:16 `FIG.` tags & left titles drifting outside `safe` by beat end | `Camera` `push`/`pan` scales elements outward from center; `qc_scene` only checked `t=0` | Updated `qc_scene` to validate `t=1` camera-pushed bounds, shifted portrait `title_column` / `beat_chart` margins inward (`x>=92, y>=268`), clamped `beat_diagram` label `x<=620`, and raised 9:16 `Captions` to `safe.bottom - 55`. | `vox.py` + `layout.py` + `Video.tsx` |
| **L-011** | 2026-12-01 | Meta Ads 9:16 safe-zone (`14%` top, `35%` bottom, `6%` sides) | Previous `220/420/60/140` left 49px top & 252px bottom short of Meta Ads spec | Enforced dynamic Meta Ads 9:16 `default_safe` (`269/672/65/140` at `1080×1920`), compressed all 5 portrait beat layouts into `y ∈ [269, 1248]`, and raised `Captions` to `safe.bottom + 8`. | `vox.py` + `layout.py` + `Video.tsx` + `SKILL.md` |
| **L-012** | 2026-12-01 | 9:16 `Captions` overlapping bottom cutouts, clippings & chart x-labels | `Captions` at `y=1183..1240` shared the same bottom band as beat elements (`y<=1248`) | Reserved `y ∈ [1182, 1248]` exclusively for `9:16` `Captions`, shifted all portrait beat elements/cutouts to `y <= 1160`, and added a caption-band overlap `ERROR` gate in `qc_scene`. | `vox.py` + `layout.py` + `SKILL.md` |
| **L-013** | 2026-12-02 | Empty Frame-1 hook (`f24`), `69` descender clip, flat `9:16` margins, & arrow touching left sheet edge | Beat 1 `stat` delayed `69` until `0.8s`; `card` bottom padding `14px` clipped `9`; `Board` had flat `#FAFAFA` in `14%/35%` margins; `left_edge` `ctrl_x=48` touched sheet border | Added `9:16` Sheet-on-Desk framing (`#ECE5D8` desk + taped `#FAFAFA` drafting sheet), `26px` card bottom padding, `ctrl_x >= 62` arrow margin, and Guardrail 13 (`Beat 1 <= f8`, no `3×` VO repetition). | `Video.tsx` + `layout.py` + `SKILL.md` |
