# Look Layer: Themes & Prompt Formulas

## Core 4 Presets
- `vox-classic`: Titanium Frost `#FAFAFA` canvas, Obsidian Black `#2B2D31` anchor ink, Muted Slate `#55555A` body/arrows/underlines, `--cta-gradient` terracotta `#E88D67 → #9E3F23` accent, **natural full-color subjects** (buildings, humans, objects), `LibreCaslonText` + `PermanentMarker` + `SpecialElite`.
- `ank-editorial`: Warm peach `#F4DFCF`, `#F26B21` burnt-orange accent, `#F7F3EC` passe-partout mat, `PlayfairDisplay` + `JetBrainsMono`.
- `bengaluru-re`: Titanium Frost `#FAFAFA` + Namma Metro/ORR schematic watermark + `12.9716° N, 77.5946° E` cadastre ticks + `--cta-gradient` (`#E88D67 → #9E3F23`) + earthy supporting tokens (`sand #DCC8AF`, `clay #C98A67`, `terracotta #9E3F23`, `olive #8C8F6E`, `warmTaupe #A48C72`, `darkUmber #9E3F23`).
- `doc-titles`: Warm manila `#F4EFE6`, kraft `#C29B6B`, graph paper `#F9F9F8`, `#D92323` red + `#FFE600` yellow, cyan/red anaglyph fringe.
- `diorama`: Sepia newsprint 3D miniature world, censor-bar figures, burnt-orange accent, tungsten macro tilt-shift.

## 10 Era / Culture Presets (Style Bake-Off)
`american-retro`, `swiss-modern`, `punk-zine`, `soviet-constructivist`, `wpa-propaganda`, `70s-groovy`, `chinese-ink`, `atomic-age`, `newsprint-editorial`, `gilded-deco`.

## 5-Part Image Prompt (`gemini-nano-banana-2.1` / `gemini-3-pro-image`)
1. **Style Block (verbatim across beats):** Mixed-media hand-cut paper collage, torn/scissor edges, tape corners, halftone dots, real paper drop shadows, printed texture, NOT 3D/CGI.
2. **Scene (separable pieces):** Distinct cut-outs with clear edges and shadows so Omni Flash can parallax them.
3. **Background:** One bold flat color per beat.
4. **Text:** Omit in `hybrid` mode (Remotion renders crisp type); bake in quotes `"HEADLINE"` only in pure `ai` mode.
5. **Tech:** `16:9`, `2K`.

## 5-Axis Motion Prompt (`gemini-omni-1.2-flash`)
- **Camera (1 move only):** `static` | `push_in` | `pull_out` | `pan` | `tilt` | `parallax`.
- **Element Motion:** Rich rigid-paper movement (bob, slide, flap, hinge, scatter, pulse).
- **Aesthetic + Feel + Color:** Preserve torn paper, halftone, and flat background.
- **Constraints:** Flat 2D, no 3D rotation, no morph/melt, single continuous shot, no scene cuts.
- **Empty-to-Assembled (`gbro` B-roll):** Pass blank `first-frame.png` + approved `last-frame.png` (`3s`–`10s`).
