import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export type DocTitleProps = {
  archetype?: "investigation_thread" | "typographic_echo" | "archival_portrait" | "wiretap_waveform" | "courtroom_lasso" | "biographical_arch";
  topTag?: string;
  heroWord?: string;
  highlightWord?: string;
  badgeText?: string;
};

export const DocTitle: React.FC<DocTitleProps> = ({
  archetype = "investigation_thread",
  topTag = "THE",
  heroWord = "UNTOLD",
  highlightWord = "STORY",
  badgeText = "A DOCUMENTARY SERIES",
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();

  const paperEntrance = spring({ frame, fps, config: { damping: 14, stiffness: 180 } });
  const charCount = Math.floor(interpolate(frame, [8, 24], [0, heroWord.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const strokeOffset = interpolate(frame, [18, 32], [100, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const camScale = interpolate(frame, [0, 90], [1.0, 1.035], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#F4EFE6",
        backgroundImage: "radial-gradient(#2B2825 0.8px, transparent 0.8px)",
        backgroundSize: "16px 16px",
        alignItems: "center",
        justifyContent: "center",
        transform: `scale(${camScale})`,
        fontFamily: '"Courier Prime", "SpecialElite", monospace',
      }}
    >
      {/* Subtle archival cursive watermark */}
      <div style={{
        position: "absolute", top: height * 0.14, right: width * 0.16,
        fontFamily: "Georgia, serif", fontStyle: "italic", fontSize: 28,
        color: "rgba(60, 45, 35, 0.18)", transform: "rotate(-2deg)", maxWidth: 460,
      }}>
        PRIVATE CLIENT BRIEF · BENGALURU 2026
      </div>

      {/* Clean gallery-grade canvas (no repeating template watermark) */}

      {/* Main Collage Cluster (centered in 9:16 safe strip) */}
      <div style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", transform: `scale(${paperEntrance}) rotate(-0.5deg)` }}>
        {/* Graph Paper Top Tag */}
        <div style={{
          position: "relative", alignSelf: "flex-start", marginLeft: -24, marginBottom: -10, zIndex: 3,
          backgroundColor: "#F9F9F8",
          backgroundImage: "linear-gradient(rgba(164,194,209,0.35) 1px, transparent 1px), linear-gradient(90deg, rgba(164,194,209,0.35) 1px, transparent 1px)",
          backgroundSize: "12px 12px", padding: "10px 30px", boxShadow: "0 8px 18px rgba(0,0,0,0.14)", transform: "rotate(-3deg)",
        }}>
          <span style={{
            fontSize: 42, fontWeight: 900, fontFamily: '"Cormorant Garamond", Georgia, serif', color: "#2B2D31",
            textShadow: "2px 0 0 rgba(0,229,255,0.6), -2px 0 0 rgba(255,0,85,0.6)",
          }}>{topTag}</span>
        </div>

        {/* Kraft Hero Card */}
        <div style={{
          backgroundColor: "#C29B6B", padding: "20px 56px", boxShadow: "0 12px 28px rgba(0,0,0,0.18)",
          transform: "rotate(0.8deg)", position: "relative", zIndex: 2, borderTop: "1px dashed rgba(255,255,255,0.25)",
        }}>
          <span style={{ fontSize: 88, fontWeight: 900, fontFamily: '"Cormorant Garamond", Georgia, serif', color: "#2B2D31", letterSpacing: 2 }}>
            {heroWord.slice(0, charCount)}
          </span>
        </div>

        {/* Terracotta CTA-Gradient Highlighter Strip + Optional Red Lasso */}
        <div style={{ position: "relative", background: "linear-gradient(135deg, #E88D67, #9E3F23)", padding: "8px 42px", marginTop: -12, transform: "rotate(-1.2deg)", zIndex: 3, boxShadow: "0 6px 16px rgba(0,0,0,0.12)" }}>
          <span style={{ fontSize: 76, fontWeight: 900, fontFamily: '"Cormorant Garamond", Georgia, serif', color: "#FFFFFF", letterSpacing: 3 }}>
            {highlightWord}
          </span>
          {archetype === "courtroom_lasso" && (
            <svg viewBox="0 0 320 80" style={{ position: "absolute", inset: "-18% -12%", width: "124%", height: "136%", pointerEvents: "none" }}>
              <path d="M 25,40 C 20,15 120,8 240,12 C 300,15 315,35 295,58 C 270,75 140,78 40,72 C 10,70 12,35 70,22"
                fill="none" stroke="#D92323" strokeWidth="4" strokeLinecap="round" strokeDasharray="850" strokeDashoffset={strokeOffset * 8.5} />
            </svg>
          )}
        </div>

        {/* Muted Slate Double Underline */}
        <svg width="380" height="22" style={{ marginTop: 8, zIndex: 4 }}>
          <path d="M 10 8 Q 190 4 370 10" stroke="#55555A" strokeWidth="4" fill="none" strokeLinecap="round" strokeDasharray="380" strokeDashoffset={strokeOffset * 3.8} />
          <path d="M 28 17 Q 190 13 350 19" stroke="#55555A" strokeWidth="3" fill="none" strokeLinecap="round" strokeDasharray="380" strokeDashoffset={strokeOffset * 3.8} />
        </svg>

        {/* Obsidian Black Embossed Label Tape Badge */}
        <div style={{
          backgroundColor: "#2B2D31", color: "#FAFAFA", padding: "9px 24px", borderRadius: 6, marginTop: 14,
          fontSize: 20, fontWeight: 700, letterSpacing: 3, boxShadow: "0 6px 16px rgba(0,0,0,0.3)", zIndex: 3,
        }}>
          {badgeText}
        </div>
      </div>
    </AbsoluteFill>
  );
};
