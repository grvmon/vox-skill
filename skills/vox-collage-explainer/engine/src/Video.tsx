// Renders a scene.json built by scripts/vox.py: a list of beats, each a z-ordered list of collage elements
// in 1920x1080 px with frame timings relative to the beat start. All layout decisions are made in Python;
// this file only knows how to draw each element type.
import React, { useMemo } from "react";
import { AbsoluteFill, Audio, Easing, Img, interpolate, random, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { boil, BrushLayer, clamp, Layer, LayersProvider, progress, Tex, Typed, useStepped } from "./kit";
import { loadFont as loadCormorant } from "@remotion/google-fonts/CormorantGaramond";
import { loadFont as loadMono } from "@remotion/google-fonts/IBMPlexMono";
import { loadFont as loadCaveat } from "@remotion/google-fonts/Caveat";
import { loadFont as loadArchivo } from "@remotion/google-fonts/ArchivoBlack";
import { loadFont as loadPlayfair } from "@remotion/google-fonts/PlayfairDisplay";
import { loadFont as loadManrope } from "@remotion/google-fonts/Manrope";

const { fontFamily: cormorant } = loadCormorant("normal", { weights: ["600", "700"], subsets: ["latin"] });
loadCormorant("italic", { weights: ["600", "700"], subsets: ["latin"] });
const { fontFamily: mono } = loadMono("normal", { weights: ["500", "600", "700"], subsets: ["latin"] });
const { fontFamily: caveat } = loadCaveat("normal", { weights: ["600", "700"], subsets: ["latin"] });
const { fontFamily: archivo } = loadArchivo("normal", { weights: ["400"], subsets: ["latin"] });
const { fontFamily: playfair } = loadPlayfair("normal", { weights: ["700", "800", "900"], subsets: ["latin"] });
loadPlayfair("italic", { weights: ["700", "800"], subsets: ["latin"] });
const { fontFamily: manrope } = loadManrope("normal", { weights: ["600", "700"], subsets: ["latin"] });

// Palette: Titanium Frost canvas (#FAFAFA), Obsidian Black ink (#2B2D31), CTA gradient (#E88D67 -> #9E3F23), Kraft paper for closer sheets.
const BOARD = "#FAFAFA";
const INK = "#2B2D31";
const YEL = "#E88D67";
const CTA_GRADIENT = "linear-gradient(135deg, #E88D67 0%, #9E3F23 100%)";
const BEIGE = "#E4DAC6";
const PAPER = "#FAFAFA";
const FONTS: Record<string, React.CSSProperties> = {
  serif: { fontFamily: cormorant, fontWeight: 700, letterSpacing: "-0.015em" },
  serifBold: { fontFamily: cormorant, fontWeight: 700, letterSpacing: "-0.02em" },
  serifBody: { fontFamily: cormorant, fontWeight: 600 },
  elite: { fontFamily: mono, fontWeight: 600, letterSpacing: "0.08em", fontVariantNumeric: "tabular-nums" },
  marker: { fontFamily: caveat, fontWeight: 700 },
  anton: { fontFamily: archivo, fontWeight: 400 },
  playfair: { fontFamily: playfair, fontWeight: 800 },
  caption: { fontFamily: manrope, fontWeight: 600 },
};

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type El = Record<string, any>;
type Beat = { start: number; end: number; dots?: boolean; push?: number; pan?: [number, number]; origin?: [number, number]; freeze_at?: number; whip?: boolean; peel?: boolean; elements: El[]; top?: El[] };
export type CapWord = { w: string; s: number; e: number };
export type CapCfg = { style: string; words: CapWord[] };
export type Safe = { left: number; right: number; top: number; bottom: number };

export type Scene = {
  fps: number; width: number; height: number; duration: number;
  format?: string; safe?: Safe;
  voice?: { src: string; start: number }; layers: Layer[]; beats: Beat[]; sfx: [string, number, number, number][];
  captions?: CapCfg;
};

/* ---------------- board, camera, overlay ---------------- */

const Board: React.FC<{ dots?: boolean }> = ({ dots }) => {
  const { width, height } = useVideoConfig();
  const isPortrait = height > width;
  return (
    <AbsoluteFill style={{ background: isPortrait ? "#F5F2EB" : BOARD }}>
      <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.14 }} />
      {isPortrait && (
        <AbsoluteFill style={{
          backgroundImage:
            "linear-gradient(to right, rgba(43,45,49,0.036) 1px, transparent 1px), linear-gradient(to bottom, rgba(43,45,49,0.036) 1px, transparent 1px)",
          backgroundSize: "64px 64px",
        }} />
      )}
      {isPortrait && (
        <AbsoluteFill style={{
          background: "radial-gradient(ellipse at 50% 44%, rgba(250,248,242,0.55) 0%, rgba(232,224,208,0.38) 100%)",
          pointerEvents: "none",
        }} />
      )}
      {dots && (
        <AbsoluteFill style={{
          backgroundImage: "radial-gradient(circle, rgba(43,45,49,0.45) 1.5px, transparent 2.1px)",
          backgroundSize: "96px 96px", backgroundPosition: "30px 40px",
        }} />
      )}
    </AbsoluteFill>
  );
};

const CamCtx = React.createContext<{ dx: number; dy: number; ds: number }>({ dx: 0, dy: 0, ds: 0 });

// Eased stepped push-in with entry settle, focal origin, optional linear pan, and freeze frame.
const Camera: React.FC<{ id: string; children: React.ReactNode; push: number; dur: number; pan?: [number, number]; origin?: [number, number]; freezeAt?: number; whip?: boolean }> = ({ id, children, push, dur, pan, origin, freezeAt, whip }) => {
  const { width } = useVideoConfig();
  const raw = useStepped(2);
  const step = freezeAt !== undefined ? Math.min(raw, freezeAt) : raw;
  const t = Math.min(1, step / Math.max(1, dur));
  const easeT = Easing.out(Easing.quad)(t);
  const settle = interpolate(step, [0, 8], [0.018, 0], clamp);
  const ds = push * easeT + settle;
  const s = 1 + ds;
  const whipX = whip ? interpolate(step, [0, 6], [width * 0.14, 0], { ...clamp, easing: Easing.out(Easing.cubic) }) : 0;
  const px = (pan?.[0] ?? 0) * easeT + whipX;
  const py = (pan?.[1] ?? 0) * easeT;
  const j = boil(`cam${id}`, Math.floor(step / 6), 0.8);
  const ox = origin ? `${origin[0]}%` : "50%";
  const oy = origin ? `${origin[1]}%` : "50%";
  return (
    <CamCtx.Provider value={{ dx: px, dy: py, ds }}>
      <AbsoluteFill style={{ transformOrigin: `${ox} ${oy}`, transform: `translate(${j.x + px}px, ${j.y + py}px) scale(${s}) rotate(${j.r * 0.2}deg)` }}>
        {children}
      </AbsoluteFill>
    </CamCtx.Provider>
  );
};

// Screen-print mesh + paper specks over everything. The specks only move every 12 frames.
const PaperOverlay: React.FC = () => {
  const step = Math.floor(useCurrentFrame() / 12);
  const ox = Math.floor(random(`sx${step}`) * 200), oy = Math.floor(random(`sy${step}`) * 120);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{
        mixBlendMode: "multiply",
        backgroundImage:
          "repeating-linear-gradient(0deg, rgba(70,60,45,0.05) 0 1px, transparent 1px 4px), repeating-linear-gradient(90deg, rgba(70,60,45,0.05) 0 1px, transparent 1px 4px)",
      }} />
      <Tex src="tex/specks.jpg" style={{ mixBlendMode: "multiply", opacity: 0.18, transform: `scale(1.25) translate(${-ox / 5}px, ${-oy / 5}px)` }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 60%, rgba(30,30,35,0.06) 100%)" }} />
    </AbsoluteFill>
  );
};

/* ---------------- element types ---------------- */

// Something stuck down by hand: drops in slightly large on twos, then sits with a slow wobble.
const Slapped: React.FC<{ id: string; el: El; children: React.ReactNode; shadow?: boolean }> = ({ id, el, children, shadow = true }) => {
  const step = useStepped(2);
  const at = el.at ?? 0;
  if (step < at) return null;
  const s = interpolate(step - at, [0, 6], [1.08, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const b = boil(id, Math.floor(step / 6), 0.8);
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, width: el.w, height: el.h,
      transform: `translate(${b.x}px, ${b.y}px) rotate(${(el.rot ?? 0) + b.r}deg) scale(${s})`,
      filter: shadow ? "drop-shadow(0 10px 14px rgba(40,30,10,0.22))" : undefined,
    }}>{children}</div>
  );
};

const Cutout: React.FC<{ el: El; id: string }> = ({ el, id }) => {
  const step = useStepped(2);
  const at = el.at ?? 0;
  const wg = el.wiggle;
  let rot = 0;
  if (wg && step >= wg.from && step < wg.to) rot = [-6, 3, -3, 6, -5, 2][Math.floor(step / 4) % 6];
  const breathY = step > at + 8 ? Math.sin((step - at) * 0.14) * 1.3 : 0;
  return (
    <Slapped id={id} el={el}>
      <Img src={staticFile(el.src)} style={{ width: "100%", height: "100%", transform: `translateY(${breathY}px)` }} />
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
  const a = el.alpha ?? 0.16, p = el.pitch ?? 38;
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, width: el.w, height: el.h, transform: `rotate(${el.rot ?? 0}deg)`,
      backgroundImage: `repeating-linear-gradient(0deg, rgba(43,45,49,${a}) 0 1.25px, transparent 1.25px ${p}px), repeating-linear-gradient(90deg, rgba(43,45,49,${a}) 0 1.25px, transparent 1.25px ${p}px)`,
    }} />
  );
};

// A clipped newspaper column with translucent masking tape on top corners.
const Clipping: React.FC<{ el: El; id: string }> = ({ el, id }) => (
  <Slapped id={id} el={el}>
    <div style={{
      position: "absolute", inset: 0, background: PAPER, padding: "22px 24px", color: INK, overflow: "hidden",
      clipPath: "polygon(0 0, 100% 1%, 99% 96%, 92% 98%, 84% 96%, 74% 99%, 63% 97%, 52% 100%, 40% 97%, 28% 99%, 16% 96%, 6% 99%, 0 97%)",
    }}>
      <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.25 }} />
      <div style={{ position: "relative", fontFamily: cormorant, fontWeight: 700, fontSize: el.hsize ?? 30, lineHeight: 1.06, letterSpacing: "-0.015em", textTransform: "uppercase" }}>
        {el.headline}
      </div>
      <div style={{ position: "relative", height: 1, background: INK, margin: "10px 0 8px" }} />
      {el.dek && <div style={{ position: "relative", fontFamily: cormorant, fontWeight: 600, fontStyle: "italic", fontSize: 17, lineHeight: 1.3, marginBottom: 8 }}>{el.dek}</div>}
      <div style={{ position: "relative", fontFamily: cormorant, fontWeight: 600, fontSize: 15, lineHeight: 1.38, columnCount: 2, columnGap: 16, textAlign: "justify" }}>
        {el.body}
      </div>
    </div>
    <div style={{ position: "absolute", left: 18, top: -8, width: 64, height: 18, background: "rgba(242,232,208,0.78)", transform: "rotate(-14deg)", boxShadow: "0 1px 2px rgba(40,30,10,0.14)" }} />
    <div style={{ position: "absolute", right: 16, top: -6, width: 58, height: 18, background: "rgba(242,232,208,0.78)", transform: "rotate(11deg)", boxShadow: "0 1px 2px rgba(40,30,10,0.14)" }} />
  </Slapped>
);

// Tape label with typewriter text: Titanium Frost face framed by CTA gradient border for WCAG 7AAA contrast.
const Tag: React.FC<{ el: El }> = ({ el }) => {
  const step = useStepped(2);
  if (step < el.at) return null;
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, background: CTA_GRADIENT, padding: "3px 3px 3px 9px",
      transform: `rotate(${el.rot ?? -2}deg)`, boxShadow: "0 2px 3px rgba(40,30,10,0.18)",
    }}>
      <div style={{
        background: "#FAFAFA", padding: "3px 9px 1px",
        fontFamily: mono, fontWeight: 600, fontSize: el.size ?? 23, letterSpacing: "0.08em", fontVariantNumeric: "tabular-nums", color: INK, whiteSpace: "pre",
      }}>
        <Typed text={el.text} from={el.at} cps={3} />
      </div>
    </div>
  );
};

const TypedLines: React.FC<{ el: El }> = ({ el }) => {
  const step = useStepped(2);
  const hasStarted = el.lines.some((ln: El) => step >= ln.at);
  const showPill = Boolean(el.pill && hasStarted);
  const showCard = Boolean(el.card && hasStarted);
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, color: INK,
      textAlign: el.align ?? "left",
      transform: `${el.align === "center" ? "translateX(-50%) " : ""}${showCard ? "rotate(-1.5deg)" : ""}`.trim() || undefined,
      ...(showPill && !showCard ? { background: "#FAFAFA", padding: "4px 12px 2px", boxShadow: "0 1px 2px rgba(40,30,10,0.12)" } : {}),
      ...(showCard ? { background: "#FAFAFA", padding: "16px 36px 26px", border: "3px solid #9E3F23", boxShadow: "inset 0 0 0 2px #E88D67, 0 8px 18px rgba(40,30,10,0.22)" } : {}),
    }}>
      {el.lines.map((ln: El, i: number) => (
        <Typed key={i} text={ln.text} from={ln.at} cps={el.cps ?? 2}
          style={{ ...FONTS[el.font ?? "serif"], fontSize: el.size, lineHeight: el.lh ?? 1.12 }} />
      ))}
    </div>
  );
};

// Margin handwriting revealed left to right.
const Hand: React.FC<{ el: El }> = ({ el }) => {
  const frame = useCurrentFrame();
  const p = progress(frame, el.from, el.to, Easing.linear);
  if (p <= 0) return null;
  return (
    <div style={{
      position: "absolute", left: el.x, top: el.y, fontFamily: caveat, fontWeight: 700, fontSize: Math.round(el.size * 1.1), color: INK, whiteSpace: "pre",
      lineHeight: 1.05, transform: `rotate(${el.rot ?? -3}deg)`, clipPath: `inset(-30% ${(1 - p) * 110 - 10}% -30% -5%)`,
      ...(el.pill ? { background: "#FAFAFA", padding: "4px 12px 2px", boxShadow: "0 1px 2px rgba(40,30,10,0.12)" } : {}),
    }}>{el.text}</div>
  );
};

// Ransom-note letters cut from high-contrast editorial faces, stuck down one per frame.
const Ransom: React.FC<{ el: El }> = ({ el }) => {
  const step = useStepped(1);
  const styles: React.CSSProperties[] = [
    { background: INK, color: "#FAFAFA", fontFamily: playfair, fontWeight: 800 },
    { background: "#FAFAFA", color: INK, fontFamily: archivo, fontWeight: 400 },
    { background: "#FAFAFA", color: INK, fontFamily: playfair, fontWeight: 700, fontStyle: "italic", border: "4px solid #9E3F23", boxShadow: "inset 0 0 0 2px #E88D67, 0 3px 4px rgba(40,30,10,0.25)" },
    { background: "#FAFAFA", color: INK, fontFamily: mono, fontWeight: 700 },
    { background: INK, color: "#FAFAFA", fontFamily: archivo, fontWeight: 400, borderTop: "5px solid #9E3F23", borderBottom: "5px solid #E88D67" },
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
        if (step < at) return <div key={i} style={{ visibility: "hidden", fontFamily: playfair, fontWeight: 800, fontSize: el.size, padding: "8px 10px 4px" }}>{ch}</div>;
        const st = styles[(i * 3 + 1) % styles.length];
        const rot = (random(`rr${el.text}${i}`) - 0.5) * 12;
        const dy = (random(`ry${el.text}${i}`) - 0.5) * el.size * 0.18;
        const pop = interpolate(step - at, [0, 3], [1.25, 1], clamp);
        return (
          <div key={i} style={{
            ...st, fontSize: el.size * (0.9 + random(`rs${el.text}${i}`) * 0.22), lineHeight: 1, padding: `${el.size * 0.1}px ${el.size * 0.13}px ${el.size * 0.05}px`,
            transform: `translateY(${dy}px) rotate(${rot}deg) scale(${pop})`, boxShadow: st.boxShadow ?? "0 3px 4px rgba(40,30,10,0.25)",
          }}>{ch}</div>
        );
      })}
    </div>
  );
};

// Beige sheet with a torn left edge and corner tape.
const Sheet: React.FC<{ el: El }> = ({ el }) => (
  <div style={{
    position: "absolute", left: el.x, top: el.y, width: el.w, height: el.h, background: el.color === "paper" ? PAPER : BEIGE,
    clipPath: "polygon(2% 0, 100% 0, 100% 100%, 0 100%, 1.5% 90%, 0.4% 80%, 2.2% 70%, 0.6% 60%, 2% 50%, 0.3% 40%, 1.8% 30%, 0.5% 20%, 2.4% 10%)",
    filter: "drop-shadow(-6px 0 10px rgba(40,30,10,0.2))",
  }}>
    <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.45 }} />
    <div style={{ position: "absolute", right: 26, top: 10, width: 72, height: 20, background: "rgba(242,232,208,0.78)", transform: "rotate(12deg)", boxShadow: "0 1px 2px rgba(40,30,10,0.14)" }} />
  </div>
);

// A big sheet of warm paper that slides in from the right with its torn edge leading; optional graph grid.
const Slide: React.FC<{ el: El }> = ({ el }) => {
  const { width, height } = useVideoConfig();
  const frame = useCurrentFrame();
  const at = el.at ?? 0;
  const targetX = width > height ? 70 : 30;
  const left = interpolate(frame, [at, at + 7], [width + 80, targetX], { ...clamp, easing: Easing.out(Easing.cubic) });
  const rot = interpolate(frame, [at, at + 8], [1.2, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  const torn = Array.from({ length: 24 }, (_, i) => `${(random(`torn${i}`) * 2.2).toFixed(2)}% ${(100 - i * 100 / 23).toFixed(2)}%`);
  return (
    <div style={{ position: "absolute", left, top: -60, width: width + 80, height: height + 120, transform: `rotate(${rot}deg)`, filter: "drop-shadow(-10px 0 14px rgba(40,30,10,0.25))" }}>
      <div style={{ position: "absolute", inset: 0, background: "#FAFAFA", clipPath: `polygon(3% 0, 100% 0, 100% 100%, ${torn.join(", ")})` }}>
        <Tex src="tex/paper.jpg" style={{ mixBlendMode: "multiply", opacity: 0.18 }} />
        {el.grid && (
          <div style={{
            position: "absolute", left: 80, top: 0, right: 0, bottom: 0,
            backgroundImage:
              "repeating-linear-gradient(0deg, rgba(43,45,49,0.14) 0 1.25px, transparent 1.25px 32px), repeating-linear-gradient(90deg, rgba(43,45,49,0.14) 0 1.25px, transparent 1.25px 32px)",
          }} />
        )}
      </div>
    </div>
  );
};

// Ink dots on data points, stamped in one after another.
const Dots: React.FC<{ el: El }> = ({ el }) => {
  const step = useStepped(2);
  return (
    <>
      {el.pts.map((p: number[], i: number) => step >= el.at + i * (el.every ?? 1) ? (
        <div key={i} style={{
          position: "absolute", left: p[0] - el.r, top: p[1] - el.r, width: el.r * 2, height: el.r * 2, borderRadius: "50%",
          background: INK, boxShadow: `0 0 0 3px ${BOARD}`,
        }} />
      ) : null)}
    </>
  );
};

const Element: React.FC<{ el: El; id: string }> = ({ el, id }) => {
  const { dx, dy, ds } = React.useContext(CamCtx);
  const isBg = el.t === "grid" || el.t === "sheet" || (el.t === "brush" && (String(el.id).endsWith("_block") || String(el.id).endsWith("_disc")));
  const isFg = el.t === "hand" || el.t === "tag";
  const depth = isBg ? -0.35 : isFg ? 0.16 : 0;
  const node = (() => {
    switch (el.t) {
      case "grid": return <Grid el={el} />;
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
      default: return null;
    }
  })();
  if (!node || depth === 0) return node;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", transform: `translate(${dx * depth}px, ${dy * depth}px) scale(${1 + ds * depth * 0.45})` }}>
      {node}
    </AbsoluteFill>
  );
};

const BeatView: React.FC<{ beat: Beat; index: number }> = ({ beat, index }) => {
  const step = useStepped(2);
  const p = beat.peel ? interpolate(step, [0, 8], [0, 100], { ...clamp, easing: Easing.out(Easing.cubic) }) : 100;
  const clip = beat.peel && p < 100 ? `polygon(0 0, ${p * 1.4}% 0, 0 ${p * 1.4}%)` : undefined;
  return (
    <AbsoluteFill style={{ clipPath: clip }}>
      <Board dots={beat.dots} />
      <Camera id={`b${index}`} dur={beat.end - beat.start} push={beat.push ?? 0.03} pan={beat.pan} origin={beat.origin} freezeAt={beat.freeze_at} whip={beat.whip}>
        {beat.elements.map((el, k) => <Element key={k} el={el} id={`b${index}e${k}`} />)}
      </Camera>
      <PaperOverlay />
      {(beat.top ?? []).map((el, k) => <Element key={k} el={el} id={`b${index}t${k}`} />)}
    </AbsoluteFill>
  );
};

const Captions: React.FC<{ cfg: CapCfg; safe?: Safe }> = ({ cfg, safe = { left: 60, right: 120, top: 40, bottom: 400 } }) => {
  const { width, height } = useVideoConfig();
  const frame = useCurrentFrame();

  // Group into chunks of 3 words
  const chunks = useMemo(() => {
    const out: CapWord[][] = [];
    for (let i = 0; i < cfg.words.length; i += 3) out.push(cfg.words.slice(i, i + 3));
    return out;
  }, [cfg.words]);

  const active = chunks.find((ch) => frame >= ch[0].s && frame <= ch[ch.length - 1].e + 4);
  if (!active || cfg.style === "none") return null;

  const bottom = height > width ? Math.max(48, safe.bottom - 92) : 72;
  const cx = (safe.left + width - safe.right) / 2;
  const fSize = height > width ? 42 : 36;

  if (cfg.style === "vox-dymo-tape") {
    return (
      <div style={{
        position: "absolute", left: cx, bottom, transform: "translateX(-50%) rotate(-1.5deg)",
        display: "flex", gap: 8, padding: "8px 18px", background: "#161616",
        boxShadow: "0 6px 14px rgba(40,30,10,0.25)", pointerEvents: "none", whiteSpace: "nowrap",
      }}>
        {active.map((wd, i) => {
          const spoken = frame >= wd.s && frame <= wd.e + 2;
          return (
            <span key={i} style={{
              fontFamily: mono, fontWeight: 700, fontSize: fSize * 0.85, letterSpacing: "0.14em",
              color: spoken ? YEL : "#FFFFFF", textTransform: "uppercase",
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
              fontFamily: archivo, fontSize: fSize * 1.25, textTransform: "uppercase",
              color: spoken ? YEL : "#FFFFFF",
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
            fontFamily: cormorant, fontWeight: 700, fontSize: fSize * 1.05, padding: "2px 8px",
            background: spoken ? "linear-gradient(135deg, #E88D67, #9E3F23)" : "transparent",
            color: spoken ? "#FFFFFF" : INK,
            boxShadow: spoken ? "0 3px 8px rgba(40,30,10,0.25)" : undefined,
          }}>{wd.w}</span>
        );
      })}
    </div>
  );
};

export const Main: React.FC<Scene> = (scene) => (
  <LayersProvider layers={scene.layers}>
    <AbsoluteFill style={{ background: BOARD }}>
      {scene.beats.map((b, i) => (
        <Sequence key={i} from={b.start} durationInFrames={Math.max(1, b.end - b.start)}><BeatView beat={b} index={i} /></Sequence>
      ))}
      {scene.voice && <Sequence from={scene.voice.start}><Audio src={staticFile(scene.voice.src)} /></Sequence>}
      {scene.sfx.map(([name, at, len, vol], i) => (
        <Sequence key={`s${i}`} from={at} durationInFrames={len}>
          <Audio src={staticFile(`audio/sfx_${name}.mp3`)} volume={(f) => vol * interpolate(f, [len - 6, len], [1, 0], clamp)} />
        </Sequence>
      ))}
      {scene.captions && <Captions cfg={scene.captions} safe={scene.safe} />}
    </AbsoluteFill>
  </LayersProvider>
);
