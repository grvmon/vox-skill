# Input Modalities: A-Roll, C-Roll & Host Mode

## A-Roll (Talking-Head Video -> Collage Overlay)
1. Segment source video with `gemini-3.5-transcribe` at sentence/pause boundaries (`<=9.5s` per clip).
2. Re-style with `gemini-omni-1.2-flash` video-edit: photographic paper-cutout sticker on presenter, **never** redraw or halftone-texture the face.
3. Mux with original source audio so lip-sync stays 100% locked.

## C-Roll (One Photo / Product -> Anchored Collage)
- **Face Lock (portrait):** Photographic sticker face/hair with torn white border; body is jointed paper-doll illustration; lock clothing explicitly.
- **Product Lock:** Pixel-faithful cutout preserving exact shape and label typography.
- **Anchor Freeze (video stage):** Include `"the photographic sticker and every letter of its label is a frozen layer, pixel-identical to the still"`.

## Host Mode (Digital Presenter)
- Generate presenter plate on chroma green `#00B140` + empty world collage plate -> key together via `ffmpeg` `colorkey` + `despill`.
- Keep narration `<=9.5s` per host beat; lock camera on both plates.
