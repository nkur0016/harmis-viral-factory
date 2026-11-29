import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export type CameraMove =
  | "push_in"
  | "pull_out"
  | "pan_left"
  | "pan_right"
  | "dramatic_zoom"
  | "tilt_up"
  | "breathe_close"
  | "snap_focus";

export type OverlayKind =
  | "hero_title"
  | "clean_cinema"
  | "stat_callout"
  | "split_evidence"
  | "memory_flash"
  | "interactive_trap"
  | "quote_evidence"
  | "hack_steps"
  | "finale_cta";

export interface CinemaBeat {
  id: number;
  start: number;
  end: number;
  vo: string;
  image: string; // path relative to studio/public/, e.g. "cinema_doc/brain_memory/scene_01.png"
  camera: CameraMove;
  overlay: OverlayKind;
  kicker?: string;
  headline?: string;
  subline?: string;
  align?: "left" | "right" | "center";
  // stat_callout
  statValue?: number;
  statPrefix?: string;
  statSuffix?: string;
  statLabel?: string;
  // split_evidence
  rows?: { label: string; value: number; display: string; highlight?: boolean }[];
  // memory_flash
  flashWords?: string[];
  // interactive_trap
  trapWord?: string;
  trapPrompt?: string;
  trapProofWords?: string[];
  trapStamp?: string;
  revealOffsetSec?: number;
  // quote_evidence
  quote?: string;
  author?: string;
  // hack_steps
  steps?: { num: string; title: string; detail: string }[];
}

export interface CinemaDocProps {
  title: string;
  duration: number;
  audioFile: string;
  accent?: string;
  secondary?: string;
  beats: CinemaBeat[];
}

export const cinemaDocDefaults: CinemaDocProps = {
  title: "Why Your Brain Erases 90% of Your Memories",
  duration: 10,
  audioFile: "",
  accent: "#F59E0B",
  secondary: "#38BDF8",
  beats: [],
};

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const easeOutCubic = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeOutExpo = (x: number) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp01(x)));

// Subtle deterministic floating dust motes (depth without clutter)
const MOTES = Array.from({ length: 18 }, (_, i) => ({
  x: ((i * 173) % 100) / 100,
  y: ((i * 257 + 19) % 100) / 100,
  size: 2.2 + (i % 4) * 1.4,
  speedX: (i % 2 === 0 ? 1 : -1) * (4 + (i % 5) * 2.2),
  speedY: -(5 + (i % 4) * 2.5),
  warm: i % 3 !== 0,
  opacity: 0.16 + (i % 4) * 0.08,
}));

const CinemaBackdrop: React.FC<{
  beat: CinemaBeat;
  localSec: number;
  beatDur: number;
  globalSec: number;
  shakeAmp?: number;
}> = ({ beat, localSec, beatDur, globalSec, shakeAmp = 0 }) => {
  const prog = clamp01(localSec / Math.max(0.2, beatDur));

  // Smooth continuous 2.5D camera choreography (never dead static!)
  let scale = 1.06;
  let tx = 0;
  let ty = 0;
  let rot = 0;

  switch (beat.camera) {
    case "push_in":
      scale = interpolate(prog, [0, 1], [1.03, 1.15]);
      ty = interpolate(prog, [0, 1], [8, -10]);
      break;
    case "pull_out":
      scale = interpolate(prog, [0, 1], [1.16, 1.04]);
      ty = interpolate(prog, [0, 1], [-8, 8]);
      break;
    case "pan_left":
      scale = 1.11;
      tx = interpolate(prog, [0, 1], [38, -38]);
      break;
    case "pan_right":
      scale = 1.11;
      tx = interpolate(prog, [0, 1], [-38, 38]);
      break;
    case "dramatic_zoom":
      scale = interpolate(easeOutCubic(prog), [0, 1], [1.04, 1.22]);
      rot = interpolate(prog, [0, 1], [-0.4, 0.5]);
      break;
    case "tilt_up":
      scale = 1.12;
      ty = interpolate(prog, [0, 1], [28, -28]);
      break;
    case "breathe_close":
      scale = 1.09 + Math.sin(prog * Math.PI) * 0.05;
      tx = Math.sin(prog * Math.PI) * 14;
      break;
    case "snap_focus":
      scale = interpolate(easeOutExpo(clamp01(localSec / 0.55)), [0, 1], [1.22, 1.07]) + prog * 0.05;
      break;
  }

  // Organic subtle handheld cinema breathing
  const hx = Math.sin(globalSec * 0.77 + 1.1) * 4.5 + Math.cos(globalSec * 1.43) * 2.2;
  const hy = Math.cos(globalSec * 0.63 + 2.0) * 3.8 + Math.sin(globalSec * 1.19) * 1.8;
  const sx = shakeAmp > 0 ? Math.sin(globalSec * 68) * shakeAmp : 0;
  const sy = shakeAmp > 0 ? Math.cos(globalSec * 53) * shakeAmp : 0;

  // Smooth cut-in fade + brief optical de-blur
  const fadeIn = clamp01(localSec / 0.28);
  const blurPx = beat.camera === "snap_focus" ? (1 - clamp01(localSec / 0.32)) * 8 : 0;

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#05070B" }}>
      <Img
        src={staticFile(beat.image)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          opacity: fadeIn,
          filter: `contrast(1.06) saturate(1.08) ${blurPx > 0.2 ? `blur(${blurPx.toFixed(1)}px)` : ""}`,
          transform: `translate3d(${(tx + hx + sx).toFixed(1)}px, ${(ty + hy + sy).toFixed(1)}px, 0) scale(${scale.toFixed(4)}) rotate(${rot.toFixed(2)}deg)`,
          transformOrigin: "center center",
        }}
      />

      {/* Prestige radial cinema vignette + bottom legibility scrim */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at 50% 44%, rgba(0,0,0,0) 36%, rgba(4,6,11,0.58) 82%, rgba(2,4,8,0.88) 100%)",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(to top, rgba(4,6,11,0.92) 0%, rgba(4,6,11,0.52) 22%, rgba(4,6,11,0.0) 48%)",
        }}
      />

      {/* Brief subtle warm light-leak pulse on scene arrival */}
      {localSec < 0.42 && (
        <AbsoluteFill
          style={{
            background:
              "radial-gradient(circle at 18% 20%, rgba(245,158,11,0.28), rgba(56,189,248,0.12) 45%, transparent 72%)",
            opacity: (1 - localSec / 0.42) * 0.75,
            mixBlendMode: "screen",
          }}
        />
      )}

      {/* Floating depth light motes */}
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        {MOTES.map((m, idx) => {
          const px = ((m.x * 1920 + globalSec * m.speedX) % 1920 + 1920) % 1920;
          const py = ((m.y * 1080 + globalSec * m.speedY) % 1080 + 1080) % 1080;
          return (
            <div
              key={idx}
              style={{
                position: "absolute",
                left: px,
                top: py,
                width: m.size,
                height: m.size,
                borderRadius: "50%",
                backgroundColor: m.warm ? "#FBBF24" : "#38BDF8",
                opacity: m.opacity,
                boxShadow: `0 0 ${m.size * 3}px ${m.warm ? "#F59E0B" : "#38BDF8"}`,
              }}
            />
          );
        })}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// Active phrase broadcast caption (clean bottom safe zone, zero clutter)
const BroadcastCaption: React.FC<{ vo: string; localSec: number; beatDur: number; accent: string }> = ({
  vo,
  localSec,
  beatDur,
  accent,
}) => {
  const words = vo.trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return null;

  // Group into crisp 8-word subtitle lines synced smoothly to speech progress
  const chunkSize = 8;
  const chunks: string[][] = [];
  for (let i = 0; i < words.length; i += chunkSize) {
    chunks.push(words.slice(i, i + chunkSize));
  }
  const prog = clamp01(localSec / Math.max(0.4, beatDur));
  const globalWordIdx = Math.min(words.length - 1, Math.floor(prog * words.length));
  const chunkIdx = Math.min(chunks.length - 1, Math.floor(globalWordIdx / chunkSize));
  const activeInChunk = globalWordIdx - chunkIdx * chunkSize;
  const line = chunks[chunkIdx];

  return (
    <div
      style={{
        position: "absolute",
        left: 140,
        right: 140,
        bottom: 44,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          backgroundColor: "rgba(6, 9, 15, 0.72)",
          backdropFilter: "blur(8px)",
          border: "1px solid rgba(255,255,255,0.10)",
          borderRadius: 14,
          padding: "12px 28px",
          fontFamily: "'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
          fontSize: 34,
          fontWeight: 600,
          lineHeight: 1.25,
          letterSpacing: 0.2,
          color: "#F8FAFC",
          textAlign: "center",
          textShadow: "0 2px 12px rgba(0,0,0,0.8)",
          maxWidth: 1480,
        }}
      >
        {line.map((w, i) => (
          <span
            key={i}
            style={{
              color: i === activeInChunk ? accent : i < activeInChunk ? "#FFFFFF" : "rgba(241,245,249,0.78)",
              fontWeight: i === activeInChunk ? 800 : 600,
              marginRight: i < line.length - 1 ? 10 : 0,
              transition: "color 80ms linear",
            }}
          >
            {w}
          </span>
        ))}
      </div>
    </div>
  );
};

const BeatOverlay: React.FC<{
  beat: CinemaBeat;
  localFrame: number;
  localSec: number;
  beatDur: number;
  fps: number;
  accent: string;
  secondary: string;
}> = ({ beat, localFrame, localSec, beatDur, fps, accent, secondary }) => {
  const enter = spring({ frame: localFrame, fps, config: { damping: 16, stiffness: 130 } });

  if (beat.overlay === "clean_cinema") {
    return null;
  }

  if (beat.overlay === "hero_title" || beat.overlay === "finale_cta") {
    const lineW = easeOutCubic(clamp01((localSec - 0.12) / 0.55));
    const letterTrack = interpolate(easeOutCubic(clamp01(localSec / 0.9)), [0, 1], [10, 2.5]);
    return (
      <AbsoluteFill
        style={{
          justifyContent: "center",
          alignItems: beat.align === "left" ? "flex-start" : "center",
          padding: "0 130px 90px 130px",
          pointerEvents: "none",
        }}
      >
        <div
          style={{
            opacity: enter,
            transform: `translateY(${(1 - enter) * 28}px)`,
            textAlign: beat.align === "left" ? "left" : "center",
            maxWidth: 1360,
          }}
        >
          {beat.kicker && (
            <div
              style={{
                display: "inline-block",
                padding: "8px 22px",
                borderRadius: 6,
                backgroundColor: accent,
                color: "#090B10",
                fontFamily: "'Segoe UI', Arial, sans-serif",
                fontWeight: 900,
                fontSize: 22,
                letterSpacing: 4,
                textTransform: "uppercase",
                marginBottom: 22,
                boxShadow: "0 10px 30px rgba(245,158,11,0.35)",
              }}
            >
              {beat.kicker}
            </div>
          )}
          <div
            style={{
              fontFamily: "'Impact', 'Arial Black', 'Segoe UI', sans-serif",
              fontSize: 102,
              lineHeight: 1.0,
              color: "#FFFFFF",
              letterSpacing: letterTrack,
              textTransform: "uppercase",
              textShadow: "0 12px 44px rgba(0,0,0,0.85)",
            }}
          >
            {beat.headline}
          </div>
          <div
            style={{
              height: 6,
              width: `${Math.round(lineW * 420)}px`,
              background: `linear-gradient(90deg, ${accent}, ${secondary})`,
              borderRadius: 4,
              margin: beat.align === "left" ? "24px 0" : "24px auto",
              boxShadow: `0 0 22px ${accent}`,
            }}
          />
          {beat.subline && (
            <div
              style={{
                fontFamily: "'Segoe UI', Arial, sans-serif",
                fontSize: 34,
                fontWeight: 600,
                color: "#E2E8F0",
                letterSpacing: 1.2,
                textShadow: "0 4px 20px rgba(0,0,0,0.9)",
              }}
            >
              {beat.subline}
            </div>
          )}
        </div>
      </AbsoluteFill>
    );
  }

  if (beat.overlay === "stat_callout") {
    const roll = easeOutCubic(clamp01((localSec - 0.15) / Math.min(1.6, beatDur * 0.45)));
    const val = Math.round((beat.statValue ?? 90) * roll);
    const isRight = beat.align === "right";
    return (
      <div
        style={{
          position: "absolute",
          top: 150,
          [isRight ? "right" : "left"]: 110,
          width: 680,
          padding: "36px 42px",
          borderRadius: 22,
          backgroundColor: "rgba(8, 12, 20, 0.74)",
          backdropFilter: "blur(14px)",
          borderLeft: `8px solid ${accent}`,
          boxShadow: "0 24px 60px rgba(0,0,0,0.65)",
          opacity: enter,
          transform: `translateY(${(1 - enter) * 32}px)`,
        }}
      >
        {beat.kicker && (
          <div
            style={{
              fontFamily: "'Courier New', monospace",
              fontSize: 22,
              fontWeight: 700,
              letterSpacing: 3.5,
              color: secondary,
              textTransform: "uppercase",
              marginBottom: 12,
            }}
          >
            {beat.kicker}
          </div>
        )}
        <div
          style={{
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 146,
            lineHeight: 0.94,
            color: accent,
            textShadow: "0 10px 34px rgba(245,158,11,0.32)",
          }}
        >
          {beat.statPrefix || ""}
          {val.toLocaleString()}
          {beat.statSuffix || ""}
        </div>
        <div
          style={{
            marginTop: 18,
            fontFamily: "'Segoe UI', Arial, sans-serif",
            fontSize: 32,
            fontWeight: 700,
            color: "#F8FAFC",
            lineHeight: 1.25,
          }}
        >
          {beat.statLabel}
        </div>
      </div>
    );
  }

  if (beat.overlay === "split_evidence") {
    const rows = beat.rows || [];
    const maxV = Math.max(...rows.map((r) => r.value), 1);
    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 135,
          width: 820,
          padding: "36px 44px",
          borderRadius: 22,
          backgroundColor: "rgba(8, 12, 20, 0.78)",
          backdropFilter: "blur(14px)",
          border: "1px solid rgba(255,255,255,0.14)",
          boxShadow: "0 28px 70px rgba(0,0,0,0.7)",
          opacity: enter,
          transform: `translateY(${(1 - enter) * 28}px)`,
        }}
      >
        <div
          style={{
            fontFamily: "'Courier New', monospace",
            fontSize: 21,
            fontWeight: 700,
            letterSpacing: 3,
            color: accent,
            textTransform: "uppercase",
            marginBottom: 10,
          }}
        >
          {beat.kicker || "EXPERIMENTAL DATA"}
        </div>
        <div
          style={{
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 52,
            color: "#FFFFFF",
            letterSpacing: 1.5,
            marginBottom: 28,
          }}
        >
          {beat.headline}
        </div>
        {rows.map((row, idx) => {
          const barU = easeOutCubic(clamp01((localSec - 0.25 - idx * 0.25) / 0.85));
          const pct = clamp01(row.value / maxV) * barU * 100;
          return (
            <div key={idx} style={{ marginBottom: 22 }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  fontFamily: "'Segoe UI', Arial, sans-serif",
                  fontSize: 26,
                  fontWeight: 700,
                  color: row.highlight ? accent : "#E2E8F0",
                  marginBottom: 8,
                }}
              >
                <span>{row.label}</span>
                <span>{row.display}</span>
              </div>
              <div
                style={{
                  width: "100%",
                  height: 22,
                  borderRadius: 11,
                  backgroundColor: "rgba(255,255,255,0.10)",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${pct.toFixed(1)}%`,
                    height: "100%",
                    borderRadius: 11,
                    background: row.highlight
                      ? `linear-gradient(90deg, ${accent}, #EF4444)`
                      : `linear-gradient(90deg, ${secondary}, #60A5FA)`,
                    boxShadow: row.highlight ? `0 0 18px ${accent}` : "none",
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    );
  }

  if (beat.overlay === "memory_flash") {
    const words = beat.flashWords || ["BED", "REST", "AWAKE", "TIRED", "DREAM", "BLANKET"];
    // Reserve first 28% for setup line, then flash each word cleanly across remaining span
    const startFlash = Math.min(2.2, beatDur * 0.28);
    const activePhase = localSec >= startFlash;
    const flashSpan = Math.max(1.2, beatDur - startFlash - 0.35);
    const perWord = flashSpan / words.length;
    const wIdx = Math.min(words.length - 1, Math.max(0, Math.floor((localSec - startFlash) / perWord)));
    const wLocal = localSec - (startFlash + wIdx * perWord);
    const popScale = 0.88 + 0.12 * easeOutExpo(clamp01(wLocal / 0.18));

    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 110 }}>
        <div
          style={{
            padding: "46px 76px",
            borderRadius: 28,
            backgroundColor: "rgba(6, 10, 18, 0.82)",
            backdropFilter: "blur(16px)",
            border: `2px solid ${secondary}`,
            boxShadow: "0 30px 90px rgba(0,0,0,0.8)",
            textAlign: "center",
            minWidth: 920,
            opacity: enter,
          }}
        >
          <div
            style={{
              fontFamily: "'Courier New', monospace",
              fontSize: 24,
              fontWeight: 700,
              letterSpacing: 4,
              color: accent,
              marginBottom: 24,
            }}
          >
            {beat.kicker || "LIVE EXPERIMENT • REMEMBER THESE 6 WORDS"}
          </div>

          {!activePhase ? (
            <div
              style={{
                fontFamily: "'Impact', 'Arial Black', sans-serif",
                fontSize: 72,
                color: "#FFFFFF",
                letterSpacing: 3,
              }}
            >
              WATCH CLOSELY...
            </div>
          ) : (
            <div
              style={{
                fontFamily: "'Impact', 'Arial Black', sans-serif",
                fontSize: 148,
                lineHeight: 1.0,
                color: "#FFFFFF",
                letterSpacing: 8,
                transform: `scale(${popScale.toFixed(3)})`,
                textShadow: `0 0 42px rgba(56,189,248,0.55)`,
              }}
            >
              {words[wIdx]}
            </div>
          )}

          {/* 6 progress indicator dots */}
          <div style={{ display: "flex", justifyContent: "center", gap: 18, marginTop: 34 }}>
            {words.map((_, i) => (
              <div
                key={i}
                style={{
                  width: 18,
                  height: 18,
                  borderRadius: "50%",
                  backgroundColor:
                    activePhase && i === wIdx
                      ? accent
                      : activePhase && i < wIdx
                        ? secondary
                        : "rgba(255,255,255,0.22)",
                  transform: activePhase && i === wIdx ? "scale(1.35)" : "scale(1)",
                  boxShadow: activePhase && i === wIdx ? `0 0 18px ${accent}` : "none",
                }}
              />
            ))}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  if (beat.overlay === "interactive_trap") {
    const revAt = beat.revealOffsetSec ?? beatDur * 0.48;
    const revealed = localSec >= revAt;
    const revProg = clamp01((localSec - revAt) / 0.25);
    const cdFrac = clamp01((revAt - localSec) / Math.max(0.5, revAt - 0.3));
    const cdNum = Math.max(1, Math.min(3, Math.ceil(cdFrac * 3)));
    const proofWords = beat.trapProofWords || ["BED", "REST", "AWAKE", "TIRED", "DREAM", "BLANKET"];
    const stampScale = 1.65 - 0.65 * easeOutCubic(revProg);

    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 105 }}>
        <div
          style={{
            position: "relative",
            width: 1180,
            padding: "46px 60px",
            borderRadius: 28,
            backgroundColor: "rgba(7, 10, 18, 0.86)",
            backdropFilter: "blur(18px)",
            border: `2px solid ${revealed ? "#EF4444" : accent}`,
            boxShadow: "0 34px 96px rgba(0,0,0,0.85)",
            textAlign: "center",
            opacity: enter,
          }}
        >
          {/* Top-right 3-2-1 circular countdown SVG */}
          <div style={{ position: "absolute", top: 32, right: 38 }}>
            <svg width="96" height="96" viewBox="0 0 96 96">
              <circle cx="48" cy="48" r="40" fill="rgba(255,255,255,0.06)" stroke="rgba(255,255,255,0.2)" strokeWidth="7" />
              {!revealed ? (
                <>
                  <circle
                    cx="48"
                    cy="48"
                    r="40"
                    fill="none"
                    stroke={accent}
                    strokeWidth="7"
                    strokeLinecap="round"
                    strokeDasharray={`${2 * Math.PI * 40}`}
                    strokeDashoffset={`${2 * Math.PI * 40 * (1 - cdFrac)}`}
                    transform="rotate(-90 48 48)"
                  />
                  <text x="48" y="61" textAnchor="middle" fill="#FFFFFF" fontSize="40" fontWeight="900" fontFamily="Impact,Arial,sans-serif">
                    {cdNum}
                  </text>
                </>
              ) : (
                <>
                  <circle cx="48" cy="48" r="40" fill="none" stroke="#EF4444" strokeWidth="7" />
                  <text x="48" y="60" textAnchor="middle" fill="#EF4444" fontSize="34" fontWeight="900" fontFamily="Impact,Arial,sans-serif">
                    0
                  </text>
                </>
              )}
            </svg>
          </div>

          <div
            style={{
              display: "inline-block",
              padding: "8px 22px",
              borderRadius: 8,
              backgroundColor: accent,
              color: "#090B10",
              fontFamily: "'Segoe UI', Arial, sans-serif",
              fontWeight: 900,
              fontSize: 22,
              letterSpacing: 3.5,
              marginBottom: 18,
            }}
          >
            {beat.kicker || "INTERACTIVE BRAIN TEST • ANSWER OUT LOUD"}
          </div>

          <div
            style={{
              fontFamily: "'Segoe UI', Arial, sans-serif",
              fontSize: 38,
              fontWeight: 700,
              color: "#E2E8F0",
              marginBottom: 14,
            }}
          >
            {beat.trapPrompt || "Was this word on the list 30 seconds ago?"}
          </div>

          <div style={{ position: "relative", display: "inline-block", margin: "6px 0 22px 0" }}>
            <div
              style={{
                fontFamily: "'Impact', 'Arial Black', sans-serif",
                fontSize: 152,
                lineHeight: 0.96,
                color: revealed ? "rgba(255,255,255,0.28)" : "#FFFFFF",
                letterSpacing: 10,
                textShadow: revealed ? "none" : `0 0 46px rgba(245,158,11,0.45)`,
              }}
            >
              {beat.trapWord || "SLEEP"}
            </div>

            {revealed && (
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "flex",
                  justifyContent: "center",
                  alignItems: "center",
                }}
              >
                <div
                  style={{
                    border: "8px solid #EF4444",
                    color: "#EF4444",
                    backgroundColor: "rgba(15, 6, 8, 0.92)",
                    padding: "10px 34px",
                    borderRadius: 12,
                    fontFamily: "'Impact', 'Arial Black', sans-serif",
                    fontSize: 52,
                    whiteSpace: "nowrap",
                    letterSpacing: 5,
                    transform: `rotate(-6deg) scale(${stampScale.toFixed(3)})`,
                    boxShadow: "0 14px 44px rgba(239,68,68,0.5)",
                  }}
                >
                  {beat.trapStamp || "NEVER SHOWN"}
                </div>
              </div>
            )}
          </div>

          {revealed && (
            <div
              style={{
                marginTop: 14,
                opacity: revProg,
                display: "flex",
                justifyContent: "center",
                flexWrap: "wrap",
                gap: 14,
              }}
            >
              {proofWords.map((pw, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: "10px 22px",
                    borderRadius: 10,
                    backgroundColor: "rgba(56,189,248,0.14)",
                    border: `1.5px solid ${secondary}`,
                    color: "#F8FAFC",
                    fontFamily: "'Courier New', monospace",
                    fontSize: 26,
                    fontWeight: 800,
                    letterSpacing: 2,
                  }}
                >
                  {pw}
                </div>
              ))}
            </div>
          )}
        </div>
      </AbsoluteFill>
    );
  }

  if (beat.overlay === "quote_evidence") {
    const lineW = easeOutCubic(clamp01((localSec - 0.15) / 0.6));
    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          bottom: 165,
          maxWidth: 1020,
          padding: "32px 42px",
          borderRadius: 20,
          backgroundColor: "rgba(7, 10, 18, 0.78)",
          backdropFilter: "blur(14px)",
          borderLeft: `7px solid ${secondary}`,
          boxShadow: "0 24px 64px rgba(0,0,0,0.72)",
          opacity: enter,
          transform: `translateY(${(1 - enter) * 24}px)`,
        }}
      >
        <div
          style={{
            fontFamily: "Georgia, 'Times New Roman', serif",
            fontSize: 40,
            fontStyle: "italic",
            lineHeight: 1.32,
            color: "#F8FAFC",
          }}
        >
          “{beat.quote}”
        </div>
        <div
          style={{
            height: 3,
            width: `${Math.round(lineW * 220)}px`,
            backgroundColor: accent,
            margin: "18px 0 12px 0",
          }}
        />
        <div
          style={{
            fontFamily: "'Courier New', monospace",
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: 2.5,
            color: accent,
            textTransform: "uppercase",
          }}
        >
          {beat.author}
        </div>
      </div>
    );
  }

  if (beat.overlay === "hack_steps") {
    const steps = beat.steps || [];
    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          right: 110,
          top: 145,
          display: "flex",
          flexDirection: "column",
          gap: 22,
        }}
      >
        <div
          style={{
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 56,
            color: "#FFFFFF",
            letterSpacing: 2,
            textShadow: "0 8px 28px rgba(0,0,0,0.85)",
          }}
        >
          {beat.headline || "HOW TO LOCK IN REAL MEMORIES"}
        </div>
        <div style={{ display: "flex", gap: 26, marginTop: 10 }}>
          {steps.map((st, idx) => {
            const stEnter = easeOutCubic(clamp01((localSec - 0.15 - idx * 0.45) / 0.45));
            return (
              <div
                key={idx}
                style={{
                  flex: 1,
                  padding: "30px 32px",
                  borderRadius: 20,
                  backgroundColor: "rgba(8, 12, 22, 0.80)",
                  backdropFilter: "blur(14px)",
                  borderTop: `6px solid ${idx === 1 ? secondary : accent}`,
                  boxShadow: "0 24px 60px rgba(0,0,0,0.68)",
                  opacity: stEnter,
                  transform: `translateY(${(1 - stEnter) * 34}px)`,
                }}
              >
                <div
                  style={{
                    fontFamily: "'Impact', 'Arial Black', sans-serif",
                    fontSize: 54,
                    color: idx === 1 ? secondary : accent,
                    marginBottom: 10,
                  }}
                >
                  {st.num}
                </div>
                <div
                  style={{
                    fontFamily: "'Segoe UI', Arial, sans-serif",
                    fontSize: 30,
                    fontWeight: 800,
                    color: "#FFFFFF",
                    marginBottom: 10,
                  }}
                >
                  {st.title}
                </div>
                <div
                  style={{
                    fontFamily: "'Segoe UI', Arial, sans-serif",
                    fontSize: 23,
                    color: "#CBD5E1",
                    lineHeight: 1.38,
                  }}
                >
                  {st.detail}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  return null;
};

export const CinemaDoc: React.FC<CinemaDocProps> = ({
  audioFile,
  accent = "#F59E0B",
  secondary = "#38BDF8",
  beats,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  if (!beats || beats.length === 0) {
    return <AbsoluteFill style={{ backgroundColor: "#05070B" }} />;
  }

  let beat = beats[beats.length - 1];
  for (let i = 0; i < beats.length; i++) {
    if (sec >= beats[i].start && sec < beats[i].end) {
      beat = beats[i];
      break;
    }
  }
  const localSec = Math.max(0, sec - beat.start);
  const beatDur = Math.max(0.5, beat.end - beat.start);
  const localFrame = Math.round(localSec * fps);

  // Subtle camera impact shake on the exact interactive_trap reveal slam!
  let shakeAmp = 0;
  if (beat.overlay === "interactive_trap") {
    const revAt = beat.revealOffsetSec ?? beatDur * 0.48;
    if (localSec >= revAt && localSec < revAt + 0.34) {
      const u = (localSec - revAt) / 0.34;
      shakeAmp = 16 * (1 - u) * (1 - u);
    }
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#05070B" }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}

      <CinemaBackdrop
        beat={beat}
        localSec={localSec}
        beatDur={beatDur}
        globalSec={sec}
        shakeAmp={shakeAmp}
      />

      <BeatOverlay
        beat={beat}
        localFrame={localFrame}
        localSec={localSec}
        beatDur={beatDur}
        fps={fps}
        accent={accent}
        secondary={secondary}
      />

      <BroadcastCaption vo={beat.vo} localSec={localSec} beatDur={beatDur} accent={accent} />
    </AbsoluteFill>
  );
};
