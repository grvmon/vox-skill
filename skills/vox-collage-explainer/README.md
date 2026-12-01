# Vox-style collage explainer

Give a topic, and build a short animated explainer in a hand-made mixed-media collage style: black-and-white halftone or real-color (`--color`) cut-outs, terracotta gradient paint (`#E88D67` → `#9E3F23`) on Titanium Frost paper (`#FAFAFA`), Obsidian Black ink notes (`#2B2D31`, WCAG 7AAA `>= 7.0:1`) drawn with p5.brush, grid paper, newspaper clippings and ransom-note type. Automatically generates word-synced captions in 3–5 word chunks inside the Instagram safe area, styled in Manrope (600 weight) with dynamic terracotta pill word highlights. Researches the topic, writes a fact-checked script, generates narration and pictures, checks `VOX qc`, and renders an MP4.

> "Make a Vox-style video about why the sky is blue"
> "Explainer animation: how do noise-cancelling headphones work? 20 seconds"
> "Short collage video on why onions make you cry"

## Install

- **Claude Code / Claude desktop (Code tab):** unzip `vox-collage-explainer.skill` into `~/.claude/skills/` (you should end up with `~/.claude/skills/vox-collage-explainer/SKILL.md`), or ask Claude to install the `.skill` file for you.
- **Claude apps with skill upload:** upload the `.skill` file in Settings → Capabilities → Skills.

Claude does the rest on first use: it runs `scripts/vox.py setup`, which installs the render engine into `~/.vox-collage-explainer` (about 1 minute).

## What the computer needs

- A Claude environment that can run shell commands (Claude Code, the desktop app's Code tab, or Cowork).
- Node.js 18+, ffmpeg and Python 3. On a Mac: `brew install node ffmpeg`. Claude will tell you if they're missing.
- Any TTS and image-generation tools (`flow_narrate`, Gemini / `image-generator`, or the **ElevenLabs connector**). Without them, falls back to the OS voice (`say`) and public-domain archival images (asks before downloading).
- macOS gives the cleanest cut-outs (Apple Vision, plus `--include-objects` for nearby props); other systems use a colour-key fallback that works cleanly with the plain backdrops the prompts ask for.

## Cost

If using paid ElevenLabs generation, a 10-second video is roughly 1,000–1,500 credits (~200 for voice, ~190 per image, ~17 per extra SFX; paper/marker/typewriter/scribble SFX come bundled; optional music asks first). Gemini/`flow_*`/local renders depend on your configured quota.

## What's inside

```
SKILL.md                    the workflow Claude follows
references/storyboard.md    the storyboard format (beat types: subject, diagram, chart, stat, closer)
references/image-prompts.md prompts that produce clean cut-outs
scripts/vox.py              setup, cut-outs, timing, layout, brush rendering, final render
scripts/layout.py           beat layouts
scripts/render_brush.mjs    p5.brush renderer (headless Chrome)
engine/                     Remotion project that draws the scenes
assets/sfx/                 bundled sound effects
examples/tickle/            a complete worked example
```

## Credits and licences

- [p5.brush](https://github.com/acamposuribe/p5.brush) by Alejandro Campos (MIT) draws every mark.
- [Remotion](https://www.remotion.dev) renders the video. It is free for individuals and small teams; larger companies need a Remotion company licence (see remotion.dev/license).
- Fonts (Cormorant Garamond, IBM Plex Mono, Caveat, Archivo Black, Playfair Display, Manrope) are from Google Fonts (SIL Open Font License).
- The paper textures are generated in code. The bundled sound effects were made with ElevenLabs by the skill's author.
