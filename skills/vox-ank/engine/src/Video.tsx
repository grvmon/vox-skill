// Renders a scene.json built by scripts/vox.py + scripts/layout.py.
// Supports classic Vox & custom themes (ank-editorial, ank-warm), 16:9 / 9:16 / 1:1 / 4:5,
// music ducking, kinetic captions, and passe-partout gallery mats.
import React, { createContext, useContext, useMemo } from "react";
import { AbsoluteFill, Audio, Easing, Img, interpolate, OffthreadVideo, random, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { DocTitle, DocTitleProps } from "./DocTitles";
import { loadFont as loadCaslon } from "@remotion/google-fonts/LibreCaslonText";
import { loadFont as loadMarker } from "@remotion/google-fonts/PermanentMarker";
import { loadFont as loadElite } from "@remotion/google-fonts/SpecialElite";
import { loadFont as loadAnton } from "@remotion/google-fonts/Anton";
import { loadFont as loadPlayfair } from "@remotion/google-fonts/PlayfairDisplay";
import { loadFont as loadSourceSerif } from "@remotion/google-fonts/SourceSerif4";
import { loadFont as loadJetBrains } from "@remotion/google-fonts/JetBrainsMono";
import { loadFont as loadJosefin } from "@remotion/google-fonts/JosefinSans";
import { loadFont as loadBarlowCond } from "@remotion/google-fonts/BarlowCondensed";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadCormorant } from "@remotion/google-fonts/CormorantGaramond";
import { loadFont as loadManrope } from "@remotion/google-fonts/Manrope";
import { boil, BrushLayer, clamp, Layer, LayersProvider, progress, Tex, Typed, useStepped } from "./kit";

// Always load the 4 core Vox fonts immediately; load extra theme fonts lazily on demand.
const loadedFamilies: Record<string, string> = {
  LibreCaslonText: loadCaslon("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  PermanentMarker: loadMarker("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  SpecialElite: loadElite("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  Anton: loadAnton("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
};

const EXTRA_LOADERS: Record<string, () => string> = {
  PlayfairDisplay: () => loadPlayfair("normal", { weights: ["400", "700", "900"], subsets: ["latin"] }).fontFamily,
  SourceSerif4: () => loadSourceSerif("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  JetBrainsMono: () => loadJetBrains("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  JosefinSans: () => loadJosefin("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  BarlowCondensed: () => loadBarlowCond("normal", { weights: ["600", "700"], subsets: ["latin"] }).fontFamily,
  Inter: () => loadInter("normal", { weights: ["400", "600", "700"], subsets: ["latin"] }).fontFamily,
  CormorantGaramond: () => loadCormorant("normal", { weights: ["400", "600", "700"], subsets: ["latin"] }).fontFamily,
  Manrope: () => loadManrope("normal", { weights: ["400", "600", "700"], subsets: ["latin"] }).fontFamily,
};

const resolveFontFamily = (name: string): string => {
  if (loadedFamilies[name]) return loadedFamilies[name];
  if (EXTRA_LOADERS[name]) {
    loadedFamilies[name] = EXTRA_LOADERS[name]();
    return loadedFamilies[name];
  }
  return loadedFamilies.LibreCaslonText;
};

type Palette = {
  board: string; ink: string; accent: string; beige: string; paper: string;
  tileLight: string; slidePaper: string; clippingInk: string; mutedInk: string; sourceInk: string; shadow: string;
};
type Theme = {
  preset?: string;
  palette: Palette;
  fonts: { serif: string; marker: string; elite: string; anton: string };
  frame: { matColor?: string | null; matPadding?: [number, number]; paperGrainOpacity: number; specksOpacity: number; gridOverlay: boolean; vignette: boolean; bengaluruRe?: boolean };
};

const DEFAULT_THEME: Theme = {
  preset: "vox-classic",
  palette: {
    board: "#FAFAFA", ink: "#2B2D31", accent: "#E88D67", beige: "#F0F0F2", paper: "#FAFAFA",
    tileLight: "#FAFAFA", slidePaper: "#F4F4F6", clippingInk: "#2B2D31",
    mutedInk: "#55555A", sourceInk: "#55555A", shadow: "rgba(43,45,49,0.22)",
  },
  fonts: { serif: "LibreCaslonText", marker: "PermanentMarker", elite: "SpecialElite", anton: "Anton" },
  frame: { matColor: null, matPadding: [0, 0], paperGrainOpacity: 0.34, specksOpacity: 0.28, gridOverlay: true, vignette: true },
};

const ThemeCtx = createContext<Theme>(DEFAULT_THEME);
const useTheme = () => useContext(ThemeCtx);

const hexToRgb = (hx: string) => {
  const clean = hx.replace("#", "");
  if (clean.length !== 6) return "29,28,32";
  return `${parseInt(clean.slice(0, 2), 16)},${parseInt(clean.slice(2, 4), 16)},${parseInt(clean.slice(4, 6), 16)}`;
};

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type El = Record<string, any>;
type Beat = { start: number; end: number; dots?: boolean; push?: number; cam_move?: string; shake_at?: number[]; bg_video?: string; doc_title?: DocTitleProps; elements: El[]; top?: El[] };
type MusicCfg = { src: string; volume: number; duckTo: number; fadeOut: number; speechSpans: [number, number][] };
type CapWord = { w: string; s: number; e: number };
type CapCfg = { style: string; words: CapWord[] };
type Safe = { left: number; right: number; top: number; bottom: number };

export type Scene = {
  fps: number; width: number; height: number; duration: number;
  format?: string; safe?: Safe; theme?: Theme;
  voice?: { src: string; start: number };
  music?: MusicCfg;
  captions?: CapCfg;
  layers: Layer[]; beats: Beat[]; sfx: [string, number, number, number][];
};

/* ---------------- board, camera, overlay ---------------- */

const Board: React.FC<{ dots?: boolean; bg?: string; bgStyle?: string }> = ({ dots, bg, bgStyle }) => {
  const { palette, frame } = useTheme();
  const inkRgb = hexToRgb(palette.ink);
  return (
    <AbsoluteFill style={{ background: bg || palette.board }}>
      <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: frame.paperGrainOpacity }} />
      {bgStyle === "ledger" && (
        <AbsoluteFill style={{
          opacity: 0.12,
          backgroundImage: "linear-gradient(to right, #A48C72 1px, transparent 1px)",
          backgroundSize: "90px 100%",
        }} />
      )}
      {bgStyle === "studio_wash" && (
        <AbsoluteFill style={{
          background: "linear-gradient(180deg, rgba(250,250,250,0) 0%, rgba(237,229,216,0.75) 100%)",
        }} />
      )}
      {dots && (
        <AbsoluteFill style={{
          backgroundImage: `radial-gradient(circle, rgba(${inkRgb},0.55) 1.7px, transparent 2.3px)`,
          backgroundSize: "96px 96px", backgroundPosition: "30px 40px",
        }} />
      )}
      {/* bengaluruRe uses Board's #FAFAFA + paper/specks textures without an opaque cover */}
    </AbsoluteFill>
  );
};

const Camera: React.FC<{ id: string; children: React.ReactNode; push: number; dur: number; move?: string; shakeAt?: number[] }> = ({
  id, children, push, dur, move = "push_in", shakeAt = [],
}) => {
  const step = useStepped(2);
  const t = Math.min(1, step / Math.max(1, dur));
  const s = move === "static" ? 1 : move === "pull_out" ? 1 + push * (1 - t) : 1 + push * t;
  const tx = move === "pan_right" ? -28 * t : move === "pan_left" ? 28 * t : 0;
  const whipX = move === "whip_in" && step < 8 ? interpolate(step, [0, 8], [180, 0], { ...clamp, easing: Easing.out(Easing.cubic) }) : 0;
  let sx = 0, sy = 0;
  for (const hit of shakeAt) {
    if (step >= hit && step < hit + 12) {
      const d = (step - hit) / 30;
      const amp = 7 * Math.exp(-10 * d);
      sx += amp * Math.sin(d * 65);
      sy += amp * Math.cos(d * 55);
    }
  }
  const j = boil(`cam${id}`, Math.floor(step / 6), 0.7);
  return (
    <AbsoluteFill style={{ transform: `translate(${j.x + tx + whipX + sx}px, ${j.y + sy}px) scale(${s}) rotate(${j.r * 0.2}deg)` }}>
      {children}
    </AbsoluteFill>
  );
};

const PaperOverlay: React.FC = () => {
  const { frame } = useTheme();
  const step = Math.floor(useCurrentFrame() / 12);
  const ox = Math.floor(random(`sx${step}`) * 200), oy = Math.floor(random(`sy${step}`) * 120);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {frame.gridOverlay && (
        <AbsoluteFill style={{
          mixBlendMode: "multiply",
          backgroundImage:
            "repeating-linear-gradient(0deg, rgba(85,85,90,0.08) 0 1px, transparent 1px 4px), repeating-linear-gradient(90deg, rgba(85,85,90,0.08) 0 1px, transparent 1px 4px)",
        }} />
      )}
      {frame.specksOpacity > 0 && (
        <Tex src="tex/specks.jpg" style={{ mixBlendMode: "multiply", opacity: frame.specksOpacity, transform: `scale(1.25) translate(${-ox / 5}px, ${-oy / 5}px)` }} />
      )}
      {frame.vignette && (
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 60%, rgba(60,45,20,0.08) 100%)" }} />
      )}
    </AbsoluteFill>
  );
};

const PassePartout: React.FC = () => {
  const { frame } = useTheme();
  if (!frame.matColor) return null;
  const [px, py] = frame.matPadding ?? [32, 44];
  if (px <= 0 && py <= 0) return null;
  const col = frame.matColor;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: py, background: col }} />
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: py, background: col }} />
      <div style={{ position: "absolute", left: 0, top: py, bottom: py, width: px, background: col }} />
      <div style={{ position: "absolute", right: 0, top: py, bottom: py, width: px, background: col }} />
    </AbsoluteFill>
  );
};

/* ---------------- element types ---------------- */

const Slapped: React.FC<{ id: string; el: El; children: React.ReactNode; shadow?: boolean }> = ({ id, el, children, shadow = true }) => {
  const { palette } = useTheme();
  const step = useStepped(2);
  const at = el.at ?? 0;
  if (step < at) return null;
  const s = interpolate(step - at, [0, 6], [1.08, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const b = boil(id, Math.floor(step / 6), 0.8);
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, width: el.w, height: el.h,
      transform: `translate(${b.x}px, ${b.y}px) rotate(${(el.rot ?? 0) + b.r}deg) scale(${s})`,
      filter: shadow ? `drop-shadow(0 10px 14px ${palette.shadow})` : undefined,
    }}>{children}</div>
  );
};

const Cutout: React.FC<{ el: El; id: string }> = ({ el, id }) => {
  const step = useStepped(2);
  const wg = el.wiggle;
  let rot = 0;
  if (wg && step >= wg.from && step < wg.to) rot = [-6, 3, -3, 6, -5, 2][Math.floor(step / 4) % 6];
  return (
    <Slapped id={id} el={el}>
      <Img src={staticFile(el.src)} style={{ width: "100%", height: "100%" }} />
      {wg && (
        <Img src={staticFile(wg.src)} style={{
          position: "absolute", left: wg.x, top: wg.y, width: wg.w, height: wg.h,
          transformOrigin: `${wg.pivot[0] - wg.x}px ${wg.pivot[1] - wg.y}px`,
          transform: `rotate(${rot}deg)`, filter: "drop-shadow(0 4px 5px rgba(40,30,10,0.3))",
        }} />
      )}
    </Slapped>
  );
};

const Grid: React.FC<{ el: El }> = ({ el }) => {
  const { palette } = useTheme();
  const inkRgb = hexToRgb(palette.ink);
  const a = el.alpha ?? 0.32, p = el.pitch ?? 38;
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, width: el.w, height: el.h, transform: `rotate(${el.rot ?? 0}deg)`,
      backgroundImage: `repeating-linear-gradient(0deg, rgba(${inkRgb},${a}) 0 1.5px, transparent 1.5px ${p}px), repeating-linear-gradient(90deg, rgba(${inkRgb},${a}) 0 1.5px, transparent 1.5px ${p}px)`,
    }} />
  );
};

const Clipping: React.FC<{ el: El; id: string }> = ({ el, id }) => {
  const { palette, fonts } = useTheme();
  const serif = resolveFontFamily(fonts.serif);
  return (
    <Slapped id={id} el={el}>
      <div style={{
        position: "absolute", inset: 0, background: palette.paper, padding: "22px 24px", color: palette.clippingInk, overflow: "hidden",
        clipPath: "polygon(0 0, 100% 1%, 99% 96%, 92% 98%, 84% 96%, 74% 99%, 63% 97%, 52% 100%, 40% 97%, 28% 99%, 16% 96%, 6% 99%, 0 97%)",
      }}>
        <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.4 }} />
        <div style={{ position: "relative", fontFamily: serif, fontWeight: 700, fontSize: el.hsize ?? 28, lineHeight: 1.05, textTransform: "uppercase" }}>
          {el.headline}
        </div>
        <div style={{ position: "relative", height: 1, background: palette.clippingInk, margin: "10px 0 8px" }} />
        {el.dek && <div style={{ position: "relative", fontFamily: serif, fontStyle: "italic", fontSize: 16, marginBottom: 8 }}>{el.dek}</div>}
        <div style={{ position: "relative", fontFamily: serif, fontSize: 13, lineHeight: 1.32, columnCount: 2, columnGap: 16, textAlign: "justify" }}>
          {el.body}
        </div>
      </div>
    </Slapped>
  );
};

const Tag: React.FC<{ el: El }> = ({ el }) => {
  const { palette, fonts } = useTheme();
  const elite = resolveFontFamily(fonts.elite);
  const step = useStepped(2);
  if (step < el.at) return null;
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, background: el.bg ?? palette.accent, padding: "6px 14px 4px",
      transform: `rotate(${el.rot ?? -2}deg)`, fontFamily: elite, fontSize: el.size ?? 24,
      letterSpacing: "0.14em", color: el.fg ?? palette.ink, whiteSpace: "pre",
      boxShadow: `0 2px 3px ${palette.shadow}`,
    }}>
      <Typed text={el.text} from={el.at} cps={3} />
    </div>
  );
};

const TypedLines: React.FC<{ el: El }> = ({ el }) => {
  const { palette, fonts } = useTheme();
  const f = useCurrentFrame();
  const fontStyles: Record<string, React.CSSProperties> = {
    serif: { fontFamily: resolveFontFamily(fonts.serif) },
    serifBold: { fontFamily: resolveFontFamily(fonts.serif), fontWeight: 700 },
    elite: { fontFamily: resolveFontFamily(fonts.elite), letterSpacing: "0.10em" },
    marker: { fontFamily: resolveFontFamily(fonts.marker) },
    anton: { fontFamily: resolveFontFamily(fonts.anton) },
  };
  const col = el.color === "muted" ? palette.mutedInk : el.color === "source" ? palette.sourceInk : palette.ink;
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, color: col,
      textAlign: el.align ?? "left", transform: el.align === "center" ? "translateX(-50%)" : undefined,
    }}>
      {el.lines.map((ln: El, i: number) => {
        const start = ln.at ?? i * 5;
        const t = interpolate(f, [start, start + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
        return (
          <div key={i} style={{ overflow: "hidden", lineHeight: el.lh ?? 1.15, paddingBottom: "0.14em", marginBottom: "-0.14em" }}>
            <div style={{
              ...fontStyles[el.font ?? "serif"], fontSize: el.size, lineHeight: el.lh ?? 1.15,
              transform: `translateY(${(1 - t) * 105}%)`, opacity: interpolate(t, [0, 0.35], [0, 1], clamp),
            }}>
              {ln.text}
            </div>
          </div>
        );
      })}
    </div>
  );
};

const Hand: React.FC<{ el: El }> = ({ el }) => {
  const { palette, fonts } = useTheme();
  const marker = resolveFontFamily(fonts.marker);
  const frame = useCurrentFrame();
  const p = progress(frame, el.from, el.to, Easing.linear);
  if (p <= 0) return null;
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, fontFamily: marker, fontSize: el.size, color: palette.ink, whiteSpace: "pre",
      lineHeight: 1.05, transform: `rotate(${el.rot ?? -3}deg)`, clipPath: `inset(-30% ${(1 - p) * 110 - 10}% -30% -5%)`,
    }}>{el.text}</div>
  );
};

const Ransom: React.FC<{ el: El }> = ({ el }) => {
  const { palette, fonts, frame } = useTheme();
  const serif = resolveFontFamily(fonts.serif);
  const elite = resolveFontFamily(fonts.elite);
  const anton = resolveFontFamily(fonts.anton);
  const step = useStepped(1);
  if (frame.bengaluruRe) {
    return (
      <div style={{
        position: "absolute", left: el.x, top: el.y,
        fontFamily: serif, fontWeight: 700, fontSize: el.size * 1.08,
        letterSpacing: "0.14em", color: palette.ink, lineHeight: 1.0,
        borderBottom: `2px solid ${palette.accentDark ?? palette.accent}`,
        paddingBottom: 6,
        transform: el.align === "center" ? "translateX(-50%)" : undefined,
      }}>
        {el.text}
      </div>
    );
  }
  const styles: React.CSSProperties[] = [
    { background: palette.ink, color: palette.tileLight, fontFamily: serif, fontWeight: 700 },
    { background: palette.tileLight, color: palette.ink, fontFamily: anton },
    { background: palette.accent, color: palette.ink, fontFamily: serif, fontWeight: 700 },
    { background: palette.tileLight, color: palette.ink, fontFamily: elite },
    { background: palette.ink, color: palette.accent, fontFamily: anton },
  ];
  const chars: string[] = Array.from(el.text);
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, display: "flex", alignItems: "flex-end", gap: Math.round(el.size * 0.05),
      transform: el.align === "center" ? "translateX(-50%)" : undefined,
    }}>
      {chars.map((ch, i) => {
        const at = el.at + i;
        if (ch === " ") return <div key={i} style={{ width: el.size * 0.35 }} />;
        if (step < at) return <div key={i} style={{ visibility: "hidden", fontFamily: anton, fontSize: el.size, padding: "8px 10px 4px" }}>{ch}</div>;
        const st = styles[(i * 3 + 1) % styles.length];
        const rot = (random(`rr${el.text}${i}`) - 0.5) * 12;
        const dy = (random(`ry${el.text}${i}`) - 0.5) * el.size * 0.18;
        const pop = interpolate(step - at, [0, 3], [1.25, 1], clamp);
        return (
          <div key={i} style={{
            ...st, fontSize: el.size * (0.9 + random(`rs${el.text}${i}`) * 0.22), lineHeight: 1,
            padding: `${el.size * 0.1}px ${el.size * 0.13}px ${el.size * 0.05}px`,
            transform: `translateY(${dy}px) rotate(${rot}deg) scale(${pop})`, boxShadow: `0 3px 4px ${palette.shadow}`,
          }}>{ch}</div>
        );
      })}
    </div>
  );
};

const Sheet: React.FC<{ el: El }> = ({ el }) => {
  const { palette } = useTheme();
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, width: el.w, height: el.h, background: el.color === "paper" ? palette.paper : palette.beige,
      clipPath: "polygon(2% 0, 100% 0, 100% 100%, 0 100%, 1.5% 90%, 0.4% 80%, 2.2% 70%, 0.6% 60%, 2% 50%, 0.3% 40%, 1.8% 30%, 0.5% 20%, 2.4% 10%)",
      filter: `drop-shadow(-6px 0 10px ${palette.shadow})`,
    }}>
      <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.45 }} />
    </div>
  );
};

const Slide: React.FC<{ el: El }> = ({ el }) => {
  const { palette } = useTheme();
  const { width, height } = useVideoConfig();
  const frame = useCurrentFrame();
  const at = el.at ?? 0;
  const targetLeft = Math.round(width * 0.036);
  const left = interpolate(frame, [at, at + 7], [width + 80, targetLeft], { ...clamp, easing: Easing.out(Easing.cubic) });
  const clipPoly = useMemo(() => {
    const torn = Array.from({ length: 24 }, (_, i) => `${(random(`torn${i}`) * 2.2).toFixed(2)}% ${(100 - i * 100 / 23).toFixed(2)}%`);
    return `polygon(3% 0, 100% 0, 100% 100%, ${torn.join(", ")})`;
  }, []);
  const inkRgb = hexToRgb(palette.ink);
  return (
    <div style={{ position: "absolute", left, top: -60, width: width + 80, height: height + 120, filter: `drop-shadow(-10px 0 14px ${palette.shadow})` }}>
      <div style={{ position: "absolute", inset: 0, background: palette.slidePaper, clipPath: clipPoly }}>
        <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.35 }} />
        {el.grid && (
          <div style={{
            position: "absolute", left: 80, top: 0, right: 0, bottom: 0,
            backgroundImage:
              `repeating-linear-gradient(0deg, rgba(${inkRgb},0.2) 0 1px, transparent 1px 32px), repeating-linear-gradient(90deg, rgba(${inkRgb},0.2) 0 1px, transparent 1px 32px)`,
          }} />
        )}
      </div>
    </div>
  );
};

const Dots: React.FC<{ el: El }> = ({ el }) => {
  const { palette } = useTheme();
  const step = useStepped(2);
  return (
    <>
      {el.pts.map((p: number[], i: number) => step >= el.at + i * (el.every ?? 1) ? (
        <div key={i} style={{
          position: "absolute", left: p[0] - el.r, top: p[1] - el.r, width: el.r * 2, height: el.r * 2, borderRadius: "50%",
          background: palette.ink, boxShadow: `0 0 0 3px ${palette.board}`,
        }} />
      ) : null)}
    </>
  );
};

const Cards: React.FC<{ el: El; id: string }> = ({ el, id }) => {
  const { palette, fonts } = useTheme();
  const serif = resolveFontFamily(fonts.serif);
  const elite = resolveFontFamily(fonts.elite);
  return (
    <>
      {el.items.map((cd: El, idx: number) => {
        const compact = (cd.h ?? 360) < 300;
        return (
          <Slapped key={idx} id={`${id}c${idx}`} el={cd}>
            <div style={{
              position: "absolute", inset: 0, background: palette.paper, borderLeft: `10px solid ${palette.accent}`,
              padding: compact ? "16px 18px" : "22px 24px", color: palette.ink, overflow: "hidden",
              clipPath: "polygon(0 0, 100% 0, 99% 98%, 90% 99%, 75% 97%, 55% 100%, 35% 97%, 15% 99%, 0 98%)",
            }}>
              <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.35 }} />
              {cd.fig && <div style={{ position: "relative", fontFamily: elite, fontSize: compact ? 14 : 16, letterSpacing: "0.12em", color: palette.accent, marginBottom: compact ? 4 : 8 }}>{cd.fig}</div>}
              {cd.stat && <div style={{ position: "relative", fontFamily: serif, fontWeight: 700, fontSize: compact ? 36 : 46, lineHeight: 1.0, marginBottom: compact ? 6 : 8 }}>{cd.stat}</div>}
              {cd.title && <div style={{ position: "relative", fontFamily: serif, fontWeight: 700, fontSize: compact ? 30 : 38, lineHeight: 1.08, marginBottom: compact ? 8 : 12 }}>{cd.title}</div>}
              {cd.body && <div style={{ position: "relative", fontFamily: serif, fontSize: compact ? 20 : 24, lineHeight: 1.32, color: palette.mutedInk }}>{cd.body}</div>}
            </div>
          </Slapped>
        );
      })}
    </>
  );
};

const Element: React.FC<{ el: El; id: string }> = ({ el, id }) => {
  const { frame } = useTheme();
  switch (el.t) {
    case "grid": return frame.bengaluruRe ? null : <Grid el={el} />;
    case "clipping": return <Clipping el={el} id={id} />;
    case "cutout": return <Cutout el={el} id={id} />;
    case "brush": return <BrushLayer id={el.id} from={el.from} to={el.to} until={el.until} ease={el.ease} />;
    case "tag": return <Tag el={el} />;
    case "typed": return <TypedLines el={el} />;
    case "hand": return <Hand el={el} />;
    case "ransom": return <Ransom el={el} />;
    case "sheet": return <Sheet el={el} />;
    case "slide": return <Slide el={el} />;
    case "dots": return <Dots el={el} />;
    case "cards": return <Cards el={el} id={id} />;
    default: return null;
  }
};

/* ---------------- captions & music ---------------- */

const Captions: React.FC<{ cfg: CapCfg; safe: Safe }> = ({ cfg, safe }) => {
  const { palette, fonts } = useTheme();
  const { width, height } = useVideoConfig();
  const frame = useCurrentFrame();
  const elite = resolveFontFamily(fonts.elite);
  const serif = resolveFontFamily(fonts.serif);

  // Group into chunks of 3 words
  const chunks = useMemo(() => {
    const out: CapWord[][] = [];
    for (let i = 0; i < cfg.words.length; i += 3) out.push(cfg.words.slice(i, i + 3));
    return out;
  }, [cfg.words]);

  const active = chunks.find((ch) => frame >= ch[0].s && frame <= ch[ch.length - 1].e + 4);
  if (!active || cfg.style === "none") return null;

  const bottom = height > width ? Math.max(48, safe.bottom - 105) : 72;
  const cx = (safe.left + width - safe.right) / 2;
  const anton = resolveFontFamily(fonts.anton);
  const fSize = height > width ? 36 : 34;

  if (cfg.style === "vox-dymo-tape") {
    return (
      <div style={{
        position: "absolute", left: cx, bottom, transform: "translateX(-50%) rotate(-1.5deg)",
        display: "flex", gap: 8, padding: "8px 18px", background: "#161616",
        boxShadow: `0 6px 14px ${palette.shadow}`, pointerEvents: "none", whiteSpace: "nowrap",
      }}>
        {active.map((wd, i) => {
          const spoken = frame >= wd.s && frame <= wd.e + 2;
          return (
            <span key={i} style={{
              fontFamily: elite, fontWeight: 700, fontSize: fSize * 0.85, letterSpacing: "0.14em",
              color: spoken ? palette.accent : "#FFFFFF", textTransform: "uppercase",
            }}>{wd.w}</span>
          );
        })}
      </div>
    );
  }

  if (cfg.style === "vox-kinetic-bold") {
    return (
      <div style={{
        position: "absolute", left: cx, bottom, transform: "translateX(-50%)",
        display: "flex", gap: 12, pointerEvents: "none", whiteSpace: "nowrap",
      }}>
        {active.map((wd, i) => {
          const spoken = frame >= wd.s && frame <= wd.e + 2;
          return (
            <span key={i} style={{
              fontFamily: anton, fontSize: fSize * 1.25, textTransform: "uppercase",
              color: spoken ? palette.accent : "#FFFFFF",
              WebkitTextStroke: "2px #141414", textShadow: "0 4px 10px rgba(0,0,0,0.45)",
              transform: spoken ? "scale(1.08)" : "scale(1)",
            }}>{wd.w}</span>
          );
        })}
      </div>
    );
  }

  // Default: vox-highlighter (no box, hand-painted highlighter swipe behind active word)
  return (
    <div style={{
      position: "absolute", left: cx, bottom, transform: "translateX(-50%)",
      display: "flex", gap: 12, pointerEvents: "none", whiteSpace: "nowrap",
    }}>
      {active.map((wd, i) => {
        const spoken = frame >= wd.s && frame <= wd.e + 2;
        return (
          <span key={i} style={{
            fontFamily: serif, fontWeight: 900, fontSize: fSize * 1.05, padding: "2px 8px",
            background: spoken ? "linear-gradient(135deg, #E88D67, #9E3F23)" : "transparent",
            color: spoken ? "#FFFFFF" : palette.ink,
            boxShadow: spoken ? `0 3px 8px ${palette.shadow}` : undefined,
          }}>{wd.w}</span>
        );
      })}
    </div>
  );
};

const MusicTrack: React.FC<{ cfg: MusicCfg; duration: number }> = ({ cfg, duration }) => {
  const volumeFn = (f: number) => {
    let target = cfg.volume;
    for (const [s, e] of cfg.speechSpans) {
      if (f >= s - 6 && f <= e + 6) {
        if (f < s) target = Math.min(target, interpolate(f, [s - 6, s], [cfg.volume, cfg.duckTo], clamp));
        else if (f > e) target = Math.min(target, interpolate(f, [e, e + 6], [cfg.duckTo, cfg.volume], clamp));
        else target = cfg.duckTo;
      }
    }
    if (cfg.fadeOut > 0 && f > duration - cfg.fadeOut) {
      target *= interpolate(f, [duration - cfg.fadeOut, duration], [1, 0], clamp);
    }
    return target;
  };
  return <Audio src={staticFile(cfg.src)} volume={volumeFn} loop />;
};

/* ---------------- main ---------------- */

const BeatView: React.FC<{ beat: Beat; index: number }> = ({ beat, index }) => (
  <AbsoluteFill>
    <Board dots={beat.dots} bg={beat.bg} bgStyle={beat.bgStyle} />
    {beat.bg_video && (
      <OffthreadVideo src={staticFile(beat.bg_video)} muted style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover" }} />
    )}
    {beat.doc_title && <DocTitle {...beat.doc_title} />}
    <Camera id={`b${index}`} dur={beat.end - beat.start} push={beat.push ?? 0.035} move={beat.cam_move} shakeAt={beat.shake_at}>
      {beat.elements.map((el, k) => <Element key={k} el={el} id={`b${index}e${k}`} />)}
    </Camera>
    {/* PaperOverlay removed from foreground so text and cutouts stay razor-sharp */}
    {(beat.top ?? []).map((el, k) => <Element key={k} el={el} id={`b${index}t${k}`} />)}
  </AbsoluteFill>
);

export const Main: React.FC<Scene> = (scene) => {
  const theme = useMemo(() => {
    const t = scene.theme ?? DEFAULT_THEME;
    Object.values(t.fonts).forEach(resolveFontFamily);
    return t;
  }, [scene.theme]);

  const safe = scene.safe ?? { left: 60, right: 60, top: 56, bottom: 56 };

  return (
    <ThemeCtx.Provider value={theme}>
      <LayersProvider layers={scene.layers}>
        <AbsoluteFill style={{ background: theme.palette.board }}>
          {scene.beats.map((b, i) => (
            <Sequence key={i} from={b.start} durationInFrames={Math.max(1, b.end - b.start)}><BeatView beat={b} index={i} /></Sequence>
          ))}
          <PassePartout />
          {scene.captions && <Captions cfg={scene.captions} safe={safe} />}
          {scene.music && <MusicTrack cfg={scene.music} duration={scene.duration} />}
          {scene.voice && <Sequence from={scene.voice.start}><Audio src={staticFile(scene.voice.src)} /></Sequence>}
          {scene.sfx.map(([name, at, len, vol], i) => (
            <Sequence key={`s${i}`} from={at} durationInFrames={len}>
              <Audio src={staticFile(`audio/sfx_${name}.mp3`)} volume={(f) => vol * interpolate(f, [len - 6, len], [1, 0], clamp)} />
            </Sequence>
          ))}
        </AbsoluteFill>
      </LayersProvider>
    </ThemeCtx.Provider>
  );
};
