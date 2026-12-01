# Unified `storyboard.json` Schema

## Top-Level Fields
```json
{
  "title": "Why Cities Build Skyscrapers",
  "format": "16:9",
  "safe_zone": "reels_crop",
  "mode": "hybrid",
  "theme": { "preset": "vox-classic" },
  "captions": { "enabled": true, "style": "vox-highlighter" },
  "music": { "src": "audio/bgm.mp3", "volume": 0.25, "duck_to": 0.08 },
  "voice": "audio/vo.mp3",
  "source": "Primary Source (Year)",
  "beats": []
}
```
- `captions.style`: `"vox-highlighter"` | `"vox-kinetic-bold"` | `"vox-dymo-tape"` | `"none"` (with `.srt` always exported).
- `safe_zone`: `"reels_crop"` (16:9 with 9:16 center-safe `608x1080` + Reels margins), `"reels"`, `"shorts"`, `"none"`.

## Beat Types
1. **Classic & Structured Code Beats:** `subject`, `diagram`, `chart`, `stat`, `closer`, `versus`, `document`, `timeline`, `cards`.
2. **`doc_title` (6 Documentary Title Archetypes):**
   ```json
   { "type": "doc_title", "archetype": "investigation_thread", "top_tag": "THE", "hero_word": "SKYLINE", "highlight_word": "PARADOX", "badge_text": "A DOCUMENTARY SERIES", "line": "..." }
   ```
   Archetypes: `investigation_thread`, `typographic_echo`, `archival_portrait`, `wiretap_waveform`, `courtroom_lasso`, `biographical_arch`.
3. **AI / Hybrid Plate Fields (any beat):**
   - `bg_video`: `"video/beat1.mp4"` (renders `gemini-omni-1.2-flash` clip as background layer inside Remotion!).
   - `ai_prompt`: scene/motion prompt for `VOX ai-plates`.
