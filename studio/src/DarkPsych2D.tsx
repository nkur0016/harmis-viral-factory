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

export type DPMode =
  | "badge_wheel"
  | "word_flash_drama"
  | "trick_card"
  | "dialogue_drama"
  | "choice_trap_ui"
  | "trio_escalator"
  | "silence_timer"
  | "interactive_trap"
  | "power_flip"
  | "kinetic_noir";

export type CameraMove = "snap_zoom" | "push_in" | "pull_out" | "pan_left" | "pan_right" | "whip_shake";

export interface DPSubShot {
  offset: number;
  image: string;
  splitImage?: string;
  camera?: CameraMove;
  flash?: boolean;
  tag?: string;
}

export interface DPBeat {
  id: number;
  start: number;
  end: number;
  vo: string;
  caption?: string; // clean display caption (Devanagari/Hinglish or English)
  mode: DPMode;
  image: string; // relative to studio/public/
  camera?: CameraMove;
  glitchIn?: boolean;
  subShots?: DPSubShot[];
  // badge_wheel
  badges?: string[];
  // word_flash_drama / kinetic_noir
  kicker?: string;
  headline?: string;
  subline?: string;
  flashWords?: string[];
  // trick_card
  trickNum?: string;
  trickName?: string;
  trickTag?: string;
  // dialogue_drama
  leftBubble?: string;
  rightBubble?: string;
  rightDelay?: number;
  // choice_trap_ui
  choiceA?: string;
  choiceB?: string;
  trapFooter?: string;
  // trio_escalator
  trioWords?: string[];
  // silence_timer
  timerLabel?: string;
  // interactive_trap
  question?: string;
  options?: string[];
  correctIdx?: number;
  revealOffset?: number;
  stampText?: string;
  // power_flip
  counterPhrase?: string;
  beforeLabel?: string;
  afterLabel?: string;
}

export interface DarkPsych2DProps {
  title: string;
  lang: "hi" | "en";
  duration: number;
  audioFile: string;
  beats: DPBeat[];
}

export const darkPsych2DDefaults: DarkPsych2DProps = {
  title: "5 Dark Psychology Tricks",
  lang: "hi",
  duration: 10,
  audioFile: "",
  beats: [],
};

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const easeOutCubic = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeOutExpo = (x: number) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp01(x)));
const easeOutBack = (x: number) => {
  const c1 = 1.70158;
  const c3 = c1 + 1;
  const u = clamp01(x) - 1;
  return 1 + c3 * u * u * u + c1 * u * u;
};

const CRIMSON = "#E11D48";
const AMBER = "#F59E0B";
const EMERALD = "#22C55E";
const FONT_SANS = "'Nirmala UI', 'Segoe UI', 'Noto Sans Devanagari', Arial, sans-serif";
const FONT_IMPACT = "'Impact', 'Arial Black', 'Nirmala UI', sans-serif";

const EMBERS = Array.from({ length: 16 }, (_, i) => ({
  x: ((i * 197) % 100) / 100,
  y: ((i * 271 + 17) % 100) / 100,
  r: 2.5 + (i % 4) * 1.5,
  vx: (i % 2 === 0 ? 1 : -1) * (6 + (i % 4) * 3),
  vy: -(9 + (i % 5) * 3.5),
  red: i % 3 !== 0,
}));

const NoirBackdrop: React.FC<{
  beat: DPBeat;
  localSec: number;
  beatDur: number;
  globalSec: number;
  shakeAmp: number;
}> = ({ beat, localSec, beatDur, globalSec, shakeAmp }) => {
  // Enforce <=1.8s visual frame-change law via beat.subShots
  const subs = beat.subShots && beat.subShots.length > 0
    ? beat.subShots
    : [{ offset: 0, image: beat.image, camera: beat.camera, flash: beat.glitchIn }];
  let activeIdx = 0;
  for (let i = 0; i < subs.length; i++) {
    if (localSec >= subs[i].offset) activeIdx = i;
  }
  const activeSub = subs[activeIdx];
  const nextOffset = activeIdx + 1 < subs.length ? subs[activeIdx + 1].offset : beatDur;
  const subLocalSec = Math.max(0, localSec - activeSub.offset);
  const subDur = Math.max(0.25, nextOffset - activeSub.offset);
  const prog = clamp01(subLocalSec / subDur);

  let scale = 1.06;
  let tx = 0;
  let ty = 0;
  const rot = 0;
  const cam = activeSub.camera || beat.camera || "push_in";

  switch (cam) {
    case "snap_zoom":
      scale = interpolate(easeOutExpo(clamp01(subLocalSec / 0.28)), [0, 1], [1.26, 1.06]) + prog * 0.05;
      break;
    case "push_in":
      scale = interpolate(prog, [0, 1], [1.04, 1.17]);
      break;
    case "pull_out":
      scale = interpolate(prog, [0, 1], [1.18, 1.04]);
      break;
    case "pan_left":
      scale = 1.14;
      tx = interpolate(prog, [0, 1], [38, -38]);
      break;
    case "pan_right":
      scale = 1.14;
      tx = interpolate(prog, [0, 1], [-38, 38]);
      break;
    case "whip_shake":
      scale = 1.12;
      if (subLocalSec < 0.24) {
        const u = 1 - subLocalSec / 0.24;
        tx = Math.sin(globalSec * 92) * 24 * u;
        ty = Math.cos(globalSec * 71) * 15 * u;
      }
      break;
  }

  // Organic subtle dark-thriller breathing + impact shake
  const hx = Math.sin(globalSec * 1.1) * 4.2 + (shakeAmp > 0 ? Math.sin(globalSec * 78) * shakeAmp : 0);
  const hy = Math.cos(globalSec * 0.87) * 3.4 + (shakeAmp > 0 ? Math.cos(globalSec * 61) * shakeAmp : 0);
  const cutFlashOn = Boolean((activeSub.flash || (activeIdx > 0)) && subLocalSec < 0.14);

  return (
    <AbsoluteFill style={{ backgroundColor: "#06070B", overflow: "hidden" }}>
      {activeSub.splitImage ? (
        /* 2-Panel Graphic-Novel Split-Screen Cut (Manipulator vs Target Reaction) */
        <AbsoluteFill style={{ display: "flex", flexDirection: "row" }}>
          <div style={{ width: "50%", height: "100%", overflow: "hidden", position: "relative", borderRight: `4px solid ${CRIMSON}` }}>
            <Img
              src={staticFile(activeSub.image)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                filter: "contrast(1.14) saturate(1.12)",
                transform: `translate3d(${(tx * 0.6 + hx).toFixed(1)}px, ${hy.toFixed(1)}px, 0) scale(${scale.toFixed(4)})`,
              }}
            />
          </div>
          <div style={{ width: "50%", height: "100%", overflow: "hidden", position: "relative", borderLeft: "2px solid rgba(255,255,255,0.2)" }}>
            <Img
              src={staticFile(activeSub.splitImage)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                filter: "contrast(1.14) saturate(1.12)",
                transform: `translate3d(${(-tx * 0.6 + hx).toFixed(1)}px, ${hy.toFixed(1)}px, 0) scale(${(scale * 1.02).toFixed(4)})`,
              }}
            />
          </div>
        </AbsoluteFill>
      ) : (
        <Img
          src={staticFile(activeSub.image)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            filter: cutFlashOn
              ? "contrast(1.30) saturate(1.35) brightness(1.08)"
              : "contrast(1.10) saturate(1.12)",
            transform: `translate3d(${(tx + hx).toFixed(1)}px, ${(ty + hy).toFixed(1)}px, 0) scale(${scale.toFixed(4)}) rotate(${rot}deg)`,
          }}
        />
      )}

      {/* Optical shutter / crimson flash on every sub-shot cut */}
      {cutFlashOn && (
        <AbsoluteFill
          style={{
            background: "linear-gradient(135deg, rgba(225,29,72,0.34), rgba(255,255,255,0.16) 45%, rgba(245,158,11,0.22))",
            mixBlendMode: "screen",
            opacity: 1 - subLocalSec / 0.14,
          }}
        />
      )}

      {/* Subtle top-right forensic shot-change indicator */}
      {activeSub.tag && (
        <div
          style={{
            position: "absolute",
            top: 32,
            right: 44,
            zIndex: 4,
            backgroundColor: "rgba(6, 8, 14, 0.82)",
            border: "1.5px solid rgba(225,29,72,0.65)",
            borderRadius: 8,
            padding: "6px 16px",
            fontFamily: FONT_SANS,
            fontSize: 18,
            fontWeight: 900,
            letterSpacing: 2.4,
            color: "#E2E8F0",
            boxShadow: "0 6px 20px rgba(0,0,0,0.7)",
          }}
        >
          <span style={{ color: CRIMSON, marginRight: 8 }}>●</span>
          {activeSub.tag}
        </div>
      )}

      {/* Dark noir radial vignette & bottom caption scrim */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0.06) 28%, rgba(5,6,10,0.62) 80%, rgba(3,4,7,0.92) 100%)",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(to top, rgba(4,5,9,0.92) 0%, rgba(4,5,9,0.45) 20%, rgba(4,5,9,0) 42%)",
        }}
      />

      {/* Subtle comic halftone scanline vibe */}
      <AbsoluteFill
        style={{
          backgroundImage: "repeating-linear-gradient(0deg, rgba(255,255,255,0.018) 0px, rgba(255,255,255,0.018) 1px, transparent 1px, transparent 4px)",
          pointerEvents: "none",
        }}
      />

      {/* Drifting crimson & amber ember motes */}
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        {EMBERS.map((e, i) => {
          const px = ((e.x * 1920 + globalSec * e.vx) % 1920 + 1920) % 1920;
          const py = ((e.y * 1080 + globalSec * e.vy) % 1080 + 1080) % 1080;
          return (
            <div
              key={i}
              style={{
                position: "absolute",
                left: px,
                top: py,
                width: e.r,
                height: e.r,
                borderRadius: "50%",
                backgroundColor: e.red ? CRIMSON : AMBER,
                opacity: 0.34,
                boxShadow: `0 0 ${e.r * 3}px ${e.red ? CRIMSON : AMBER}`,
              }}
            />
          );
        })}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** Tight 3–5 word punchy kinetic caption bar (supports both Hindi Devanagari & English crisply). */
const PunchCaption: React.FC<{ text: string; localSec: number; beatDur: number }> = ({
  text,
  localSec,
  beatDur,
}) => {
  const words = (text || "").trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return null;
  const chunkSize = 5;
  const chunks: string[][] = [];
  for (let i = 0; i < words.length; i += chunkSize) {
    chunks.push(words.slice(i, i + chunkSize));
  }
  const prog = clamp01(localSec / Math.max(0.35, beatDur));
  const wIdx = Math.min(words.length - 1, Math.floor(prog * words.length));
  const cIdx = Math.min(chunks.length - 1, Math.floor(wIdx / chunkSize));
  const active = wIdx - cIdx * chunkSize;
  const line = chunks[cIdx];

  return (
    <div
      style={{
        position: "absolute",
        left: 120,
        right: 120,
        bottom: 42,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          backgroundColor: "rgba(7, 8, 13, 0.78)",
          border: "1.5px solid rgba(255,255,255,0.12)",
          borderRadius: 14,
          padding: "12px 30px",
          fontFamily: FONT_SANS,
          fontSize: 40,
          fontWeight: 800,
          lineHeight: 1.25,
          color: "#FFFFFF",
          textAlign: "center",
          textShadow: "0 3px 14px rgba(0,0,0,0.95)",
        }}
      >
        {line.map((w, i) => (
          <span
            key={i}
            style={{
              color: i === active ? AMBER : i < active ? "#FFFFFF" : "rgba(241,245,249,0.75)",
              marginRight: i < line.length - 1 ? 12 : 0,
            }}
          >
            {w}
          </span>
        ))}
      </div>
    </div>
  );
};

const LayerStage: React.FC<{
  beat: DPBeat;
  localFrame: number;
  localSec: number;
  beatDur: number;
  fps: number;
}> = ({ beat, localFrame, localSec, beatDur, fps }) => {
  const enter = spring({ frame: localFrame, fps, config: { damping: 14, stiffness: 170 } });

  // 1. EverythingProfessor Shot #1 inspired 5-Tricks Viral Badge Wheel!
  if (beat.mode === "badge_wheel") {
    const badges = beat.badges || ["CHOICE TRAP", "GASLIGHTING", "SILENT STARE", "GUILT HOOK", "BREAK FREE"];
    const colors = ["#E11D48", "#F59E0B", "#8B5CF6", "#06B6D4", "#22C55E"];
    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 95 }}>
        <div
          style={{
            backgroundColor: "rgba(6, 7, 12, 0.72)",
            backdropFilter: "blur(8px)",
            border: `2px solid ${CRIMSON}`,
            borderRadius: 28,
            padding: "42px 54px",
            textAlign: "center",
            boxShadow: "0 30px 90px rgba(0,0,0,0.85)",
          }}
        >
          <div
            style={{
              fontFamily: FONT_SANS,
              fontSize: 30,
              fontWeight: 900,
              letterSpacing: 4,
              color: AMBER,
              textTransform: "uppercase",
              marginBottom: 14,
            }}
          >
            {beat.kicker || "DARK PSYCHOLOGY EXPOSED"}
          </div>
          <div
            style={{
              fontFamily: FONT_IMPACT,
              fontSize: 78,
              color: "#FFFFFF",
              letterSpacing: 2,
              marginBottom: 34,
              textShadow: "0 8px 28px rgba(0,0,0,0.9)",
            }}
          >
            {beat.headline}
          </div>
          <div style={{ display: "flex", gap: 26, justifyContent: "center" }}>
            {badges.map((b, idx) => {
              const u = easeOutBack(clamp01((localSec - 0.12 - idx * 0.32) / 0.30));
              return (
                <div
                  key={idx}
                  style={{
                    width: 210,
                    height: 210,
                    borderRadius: "50%",
                    backgroundColor: "rgba(12, 14, 22, 0.94)",
                    border: `7px solid ${colors[idx % colors.length]}`,
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "center",
                    alignItems: "center",
                    padding: 16,
                    transform: `scale(${u.toFixed(3)})`,
                    boxShadow: `0 0 28px ${colors[idx % colors.length]}66`,
                  }}
                >
                  <div style={{ fontFamily: FONT_IMPACT, fontSize: 54, color: colors[idx % colors.length], lineHeight: 1 }}>
                    #{idx + 1}
                  </div>
                  <div
                    style={{
                      fontFamily: FONT_SANS,
                      fontSize: 22,
                      fontWeight: 900,
                      color: "#FFFFFF",
                      marginTop: 8,
                      lineHeight: 1.15,
                      textAlign: "center",
                    }}
                  >
                    {b}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // 2. Rapid-Fire Popping Trigger Words (0.7s bursts!)
  if (beat.mode === "word_flash_drama") {
    const words = beat.flashWords || ["CONTROL?", "REALITY?", "MANIPULATION!"];
    const per = Math.max(0.55, beatDur / words.length);
    const idx = Math.min(words.length - 1, Math.floor(localSec / per));
    const sub = localSec - idx * per;
    const pop = easeOutBack(clamp01(sub / 0.18));
    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 90 }}>
        <div
          style={{
            padding: "22px 58px",
            backgroundColor: "rgba(7, 8, 12, 0.72)",
            borderLeft: `10px solid ${idx === words.length - 1 ? CRIMSON : AMBER}`,
            borderRight: `10px solid ${idx === words.length - 1 ? CRIMSON : AMBER}`,
            borderRadius: 14,
            transform: `scale(${pop.toFixed(3)})`,
            boxShadow: "0 20px 60px rgba(0,0,0,0.85)",
          }}
        >
          <div
            style={{
              fontFamily: FONT_IMPACT,
              fontSize: 122,
              letterSpacing: 5,
              color: idx === words.length - 1 ? CRIMSON : "#FFFFFF",
              textShadow: "0 8px 34px rgba(0,0,0,0.95)",
              textAlign: "center",
            }}
          >
            {words[idx]}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // 3. Core Mind Shot #18 Dark-Game Chapter Slam Card!
  if (beat.mode === "trick_card") {
    const barU = easeOutCubic(clamp01((localSec - 0.1) / 0.45));
    const pop = easeOutBack(clamp01(localSec / 0.28));
    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", backgroundColor: "rgba(5, 6, 10, 0.74)", paddingBottom: 80 }}>
        <div style={{ textAlign: "center", transform: `scale(${pop.toFixed(3)})`, maxWidth: 1420 }}>
          <div
            style={{
              display: "inline-block",
              backgroundColor: CRIMSON,
              color: "#FFFFFF",
              fontFamily: FONT_IMPACT,
              fontSize: 44,
              letterSpacing: 6,
              padding: "10px 36px",
              borderRadius: 8,
              marginBottom: 24,
              boxShadow: "0 0 36px rgba(225,29,72,0.65)",
            }}
          >
            {beat.trickNum || "TRICK #01"}
          </div>
          <div
            style={{
              fontFamily: FONT_IMPACT,
              fontSize: 108,
              lineHeight: 1.04,
              color: "#FFFFFF",
              letterSpacing: 3,
              textShadow: "0 12px 44px rgba(0,0,0,0.95)",
            }}
          >
            {beat.trickName}
          </div>
          <div
            style={{
              height: 6,
              width: `${Math.round(barU * 520)}px`,
              background: `linear-gradient(90deg, transparent, ${CRIMSON}, ${AMBER}, transparent)`,
              margin: "26px auto",
            }}
          />
          {beat.trickTag && (
            <div style={{ fontFamily: FONT_SANS, fontSize: 38, fontWeight: 700, color: AMBER }}>
              {beat.trickTag}
            </div>
          )}
        </div>
      </AbsoluteFill>
    );
  }

  // 4. EverythingProfessor Shot #11-12 Two-Character Mini-Drama with Live Speech Bubbles!
  if (beat.mode === "dialogue_drama") {
    const leftU = easeOutBack(clamp01((localSec - 0.12) / 0.24));
    const rDelay = beat.rightDelay ?? beatDur * 0.46;
    const rightU = easeOutBack(clamp01((localSec - rDelay) / 0.24));
    return (
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        {beat.leftBubble && (
          <div
            style={{
              position: "absolute",
              left: 90,
              top: 74,
              maxWidth: 740,
              padding: "24px 34px",
              borderRadius: "24px 24px 24px 4px",
              backgroundColor: "rgba(18, 9, 14, 0.90)",
              border: `5px solid ${CRIMSON}`,
              boxShadow: "0 18px 46px rgba(225,29,72,0.35)",
              transform: `scale(${leftU.toFixed(3)})`,
              transformOrigin: "bottom left",
            }}
          >
            <div style={{ fontFamily: FONT_SANS, fontSize: 20, fontWeight: 900, color: CRIMSON, letterSpacing: 2, marginBottom: 6 }}>
              MANIPULATOR
            </div>
            <div style={{ fontFamily: FONT_SANS, fontSize: 34, fontWeight: 800, color: "#FFFFFF", lineHeight: 1.25 }}>
              “{beat.leftBubble}”
            </div>
          </div>
        )}

        {beat.rightBubble && localSec >= rDelay && (
          <div
            style={{
              position: "absolute",
              right: 90,
              top: 185,
              maxWidth: 720,
              padding: "24px 34px",
              borderRadius: "24px 24px 4px 24px",
              backgroundColor: "rgba(248, 250, 252, 0.95)",
              border: "5px solid #18181B",
              boxShadow: "0 18px 46px rgba(0,0,0,0.65)",
              transform: `scale(${rightU.toFixed(3)})`,
              transformOrigin: "bottom right",
            }}
          >
            <div style={{ fontFamily: FONT_SANS, fontSize: 20, fontWeight: 900, color: "#52525B", letterSpacing: 2, marginBottom: 6 }}>
              TARGET MIND
            </div>
            <div style={{ fontFamily: FONT_SANS, fontSize: 34, fontWeight: 800, color: "#18181B", lineHeight: 1.25 }}>
              “{beat.rightBubble}”
            </div>
          </div>
        )}
      </AbsoluteFill>
    );
  }

  // 5. Core Mind Shot #18 Dark-Game Choice (A) vs (B) -> Both Wired to Manipulator!
  if (beat.mode === "choice_trap_ui") {
    const aU = easeOutBack(clamp01((localSec - 0.15) / 0.25));
    const bU = easeOutBack(clamp01((localSec - 0.45) / 0.25));
    const wireU = easeOutCubic(clamp01((localSec - 1.15) / 0.55));
    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 110 }}>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", width: 1320 }}>
          <div style={{ display: "flex", gap: 60, width: "100%", justifyContent: "center" }}>
            <div
              style={{
                flex: 1,
                padding: "30px 36px",
                borderRadius: 20,
                backgroundColor: "rgba(10, 12, 20, 0.88)",
                border: `4px solid ${CRIMSON}`,
                textAlign: "center",
                transform: `scale(${aU.toFixed(3)})`,
                boxShadow: "0 20px 54px rgba(0,0,0,0.75)",
              }}
            >
              <div style={{ fontFamily: FONT_IMPACT, fontSize: 54, color: CRIMSON }}>OPTION A</div>
              <div style={{ fontFamily: FONT_SANS, fontSize: 34, fontWeight: 800, color: "#FFF", marginTop: 10 }}>
                {beat.choiceA}
              </div>
            </div>
            <div
              style={{
                flex: 1,
                padding: "30px 36px",
                borderRadius: 20,
                backgroundColor: "rgba(10, 12, 20, 0.88)",
                border: `4px solid ${AMBER}`,
                textAlign: "center",
                transform: `scale(${bU.toFixed(3)})`,
                boxShadow: "0 20px 54px rgba(0,0,0,0.75)",
              }}
            >
              <div style={{ fontFamily: FONT_IMPACT, fontSize: 54, color: AMBER }}>OPTION B</div>
              <div style={{ fontFamily: FONT_SANS, fontSize: 34, fontWeight: 800, color: "#FFF", marginTop: 10 }}>
                {beat.choiceB}
              </div>
            </div>
          </div>

          {/* Red strings pulling both options into the manipulator's outcome */}
          <svg width="820" height="110" viewBox="0 0 820 110">
            <path
              d="M 140 0 L 410 95"
              stroke={CRIMSON}
              strokeWidth="8"
              strokeDasharray="320"
              strokeDashoffset={320 * (1 - wireU)}
            />
            <path
              d="M 680 0 L 410 95"
              stroke={CRIMSON}
              strokeWidth="8"
              strokeDasharray="320"
              strokeDashoffset={320 * (1 - wireU)}
            />
          </svg>

          <div
            style={{
              opacity: wireU,
              transform: `scale(${(0.85 + 0.15 * wireU).toFixed(3)})`,
              backgroundColor: CRIMSON,
              color: "#FFFFFF",
              padding: "14px 44px",
              borderRadius: 12,
              fontFamily: FONT_SANS,
              fontSize: 34,
              fontWeight: 900,
              letterSpacing: 2,
              boxShadow: "0 0 38px rgba(225,29,72,0.65)",
            }}
          >
            {beat.trapFooter || "DONO OPTION = UNKI JEET!"}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // 6. EverythingProfessor Shot #22 Sequential 3-Card Emotional Escalator!
  if (beat.mode === "trio_escalator") {
    const words = beat.trioWords || ["CONFUSION", "SELF-DOUBT", "TOTAL CONTROL"];
    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 100 }}>
        <div style={{ display: "flex", gap: 36, alignItems: "center" }}>
          {words.map((w, idx) => {
            const u = easeOutBack(clamp01((localSec - idx * 0.65) / 0.26));
            const isLast = idx === words.length - 1;
            return (
              <React.Fragment key={idx}>
                <div
                  style={{
                    padding: "36px 46px",
                    borderRadius: 18,
                    backgroundColor: isLast ? "rgba(225,29,72,0.92)" : "rgba(10,12,20,0.88)",
                    border: `5px solid ${isLast ? "#FFFFFF" : AMBER}`,
                    fontFamily: FONT_IMPACT,
                    fontSize: 58,
                    letterSpacing: 2,
                    color: "#FFFFFF",
                    transform: `scale(${u.toFixed(3)})`,
                    boxShadow: "0 20px 60px rgba(0,0,0,0.85)",
                  }}
                >
                  {w}
                </div>
                {idx < words.length - 1 && (
                  <div style={{ fontSize: 64, fontWeight: 900, color: AMBER, opacity: u }}>→</div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </AbsoluteFill>
    );
  }

  // 7. Live 3-Second Silent Stare Optical Reticle & Timer!
  if (beat.mode === "silence_timer") {
    const pct = clamp01((localSec - 0.2) / Math.max(1.2, beatDur - 0.5));
    const secCount = (pct * 3.0).toFixed(1);
    return (
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        <div
          style={{
            position: "absolute",
            top: 84,
            left: "50%",
            transform: "translateX(-50%)",
            padding: "18px 46px",
            borderRadius: 16,
            backgroundColor: "rgba(6, 7, 12, 0.86)",
            border: `3px solid ${CRIMSON}`,
            display: "flex",
            alignItems: "center",
            gap: 28,
            boxShadow: "0 20px 60px rgba(0,0,0,0.8)",
          }}
        >
          <div style={{ fontFamily: FONT_SANS, fontSize: 30, fontWeight: 900, color: AMBER, letterSpacing: 2 }}>
            {beat.timerLabel || "SILENT STARE TIMER"}
          </div>
          <div style={{ fontFamily: FONT_IMPACT, fontSize: 64, color: "#FFFFFF", minWidth: 120 }}>
            {secCount}s
          </div>
          <div style={{ width: 260, height: 18, borderRadius: 9, backgroundColor: "rgba(255,255,255,0.16)", overflow: "hidden" }}>
            <div style={{ width: `${(pct * 100).toFixed(1)}%`, height: "100%", backgroundColor: CRIMSON }} />
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // 8. Live 3-2-1 Interactive "SPOT THE TRAP" Challenge!
  if (beat.mode === "interactive_trap") {
    const revAt = beat.revealOffset ?? beatDur * 0.56;
    const revealed = localSec >= revAt;
    const cdFrac = clamp01((revAt - localSec) / Math.max(0.4, revAt - 0.2));
    const cdNum = Math.max(1, Math.min(3, Math.ceil(cdFrac * 3)));
    const opts = beat.options || ["Option A", "Option B", "Option C"];
    const right = beat.correctIdx ?? 1;
    const stampS = revealed ? 1.5 - 0.5 * easeOutCubic(clamp01((localSec - revAt) / 0.22)) : 0;

    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: "0 170px 100px 170px" }}>
        <div
          style={{
            position: "relative",
            width: "100%",
            padding: "42px 54px",
            borderRadius: 24,
            backgroundColor: "rgba(8, 9, 15, 0.90)",
            backdropFilter: "blur(14px)",
            border: `3px solid ${revealed ? EMERALD : CRIMSON}`,
            boxShadow: "0 30px 90px rgba(0,0,0,0.88)",
            opacity: enter,
          }}
        >
          <div style={{ position: "absolute", top: 30, right: 36 }}>
            <svg width="94" height="94" viewBox="0 0 94 94">
              <circle cx="47" cy="47" r="39" fill="rgba(255,255,255,0.06)" stroke="rgba(255,255,255,0.2)" strokeWidth="7" />
              {!revealed ? (
                <>
                  <circle
                    cx="47" cy="47" r="39" fill="none" stroke={AMBER} strokeWidth="7"
                    strokeDasharray={`${2 * Math.PI * 39}`}
                    strokeDashoffset={`${2 * Math.PI * 39 * (1 - cdFrac)}`}
                    transform="rotate(-90 47 47)"
                  />
                  <text x="47" y="60" textAnchor="middle" fill="#FFF" fontSize="40" fontWeight="900" fontFamily="Impact,Arial">{cdNum}</text>
                </>
              ) : (
                <>
                  <circle cx="47" cy="47" r="39" fill="none" stroke={EMERALD} strokeWidth="7" />
                  <text x="47" y="59" textAnchor="middle" fill={EMERALD} fontSize="38" fontWeight="900" fontFamily="Impact,Arial">✓</text>
                </>
              )}
            </svg>
          </div>

          <div
            style={{
              display: "inline-block",
              backgroundColor: AMBER,
              color: "#090A0F",
              fontFamily: FONT_SANS,
              fontSize: 22,
              fontWeight: 900,
              letterSpacing: 3,
              padding: "8px 22px",
              borderRadius: 8,
              marginBottom: 16,
            }}
          >
            {beat.kicker || "3-SECOND LIVE TEST • COMMENT BELOW"}
          </div>

          <div
            style={{
              fontFamily: FONT_SANS,
              fontSize: 44,
              fontWeight: 900,
              color: "#FFFFFF",
              maxWidth: "86%",
              lineHeight: 1.2,
              marginBottom: 28,
            }}
          >
            {beat.question}
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {opts.map((o, i) => {
              const isR = i === right;
              return (
                <div
                  key={i}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 22,
                    padding: "18px 26px",
                    borderRadius: 16,
                    backgroundColor: revealed && isR ? "rgba(22, 101, 52, 0.85)" : "rgba(255,255,255,0.06)",
                    border: `3px solid ${revealed && isR ? EMERALD : "rgba(255,255,255,0.18)"}`,
                    opacity: revealed && !isR ? 0.42 : 1,
                  }}
                >
                  <div
                    style={{
                      width: 52, height: 52, borderRadius: "50%",
                      backgroundColor: revealed && isR ? EMERALD : CRIMSON,
                      color: "#FFF", display: "flex", justifyContent: "center", alignItems: "center",
                      fontFamily: FONT_IMPACT, fontSize: 32, flexShrink: 0,
                    }}
                  >
                    {["A", "B", "C"][i]}
                  </div>
                  <div
                    style={{
                      fontFamily: FONT_SANS, fontSize: 32, fontWeight: 800, color: "#FFFFFF",
                      textDecoration: revealed && !isR ? "line-through" : "none",
                    }}
                  >
                    {o}
                  </div>
                  {revealed && isR && (
                    <div
                      style={{
                        marginLeft: "auto", backgroundColor: EMERALD, color: "#05140A",
                        padding: "8px 22px", borderRadius: 10, fontFamily: FONT_IMPACT, fontSize: 30,
                        transform: `scale(${stampS.toFixed(3)})`,
                      }}
                    >
                      {beat.stampText || "EXPOSED!"}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // 9. Animated Power-Flip Dominance Bar + Counter-Move Shield!
  if (beat.mode === "power_flip") {
    const flip = easeOutCubic(clamp01((localSec - 0.35) / 1.1));
    const youPct = Math.round(15 + flip * 85);
    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          right: 110,
          top: 90,
          padding: "32px 44px",
          borderRadius: 22,
          backgroundColor: "rgba(8, 10, 18, 0.84)",
          backdropFilter: "blur(12px)",
          borderLeft: `8px solid ${EMERALD}`,
          boxShadow: "0 24px 70px rgba(0,0,0,0.8)",
          opacity: enter,
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
          <div style={{ fontFamily: FONT_SANS, fontSize: 24, fontWeight: 900, color: EMERALD, letterSpacing: 3 }}>
            {beat.kicker || "COUNTER-MOVE • FLIP THE CONTROL"}
          </div>
          <div style={{ fontFamily: FONT_IMPACT, fontSize: 40, color: AMBER }}>
            {beat.afterLabel || "CONTROL"}: {youPct}%
          </div>
        </div>
        <div style={{ width: "100%", height: 22, borderRadius: 11, backgroundColor: CRIMSON, overflow: "hidden", marginBottom: 22 }}>
          <div style={{ width: `${youPct}%`, height: "100%", background: `linear-gradient(90deg, ${AMBER}, ${EMERALD})` }} />
        </div>
        <div style={{ fontFamily: FONT_SANS, fontSize: 38, fontWeight: 900, color: "#FFFFFF", lineHeight: 1.25 }}>
          {beat.counterPhrase}
        </div>
      </div>
    );
  }

  // 10. Kinetic Noir Clean Callout (Core Mind aesthetic!)
  if (beat.headline) {
    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 92,
          maxWidth: 1120,
          opacity: enter,
          transform: `translateY(${(1 - enter) * 26}px)`,
        }}
      >
        {beat.kicker && (
          <div
            style={{
              display: "inline-block",
              backgroundColor: CRIMSON,
              color: "#FFF",
              fontFamily: FONT_SANS,
              fontSize: 22,
              fontWeight: 900,
              letterSpacing: 3,
              padding: "7px 18px",
              borderRadius: 6,
              marginBottom: 14,
            }}
          >
            {beat.kicker}
          </div>
        )}
        <div
          style={{
            fontFamily: FONT_IMPACT,
            fontSize: 82,
            lineHeight: 1.02,
            color: "#FFFFFF",
            letterSpacing: 2,
            textShadow: "0 10px 36px rgba(0,0,0,0.95)",
          }}
        >
          {beat.headline}
        </div>
        {beat.subline && (
          <div
            style={{
              marginTop: 14,
              fontFamily: FONT_SANS,
              fontSize: 32,
              fontWeight: 700,
              color: AMBER,
              textShadow: "0 4px 18px rgba(0,0,0,0.95)",
            }}
          >
            {beat.subline}
          </div>
        )}
      </div>
    );
  }

  return null;
};

export const DarkPsych2D: React.FC<DarkPsych2DProps> = ({ audioFile, beats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  if (!beats || beats.length === 0) {
    return <AbsoluteFill style={{ backgroundColor: "#06070B" }} />;
  }

  let beat = beats[beats.length - 1];
  for (let i = 0; i < beats.length; i++) {
    if (sec >= beats[i].start && sec < beats[i].end) {
      beat = beats[i];
      break;
    }
  }
  const localSec = Math.max(0, sec - beat.start);
  const beatDur = Math.max(0.4, beat.end - beat.start);
  const localFrame = Math.round(localSec * fps);

  let shakeAmp = 0;
  if (beat.mode === "interactive_trap") {
    const rev = beat.revealOffset ?? beatDur * 0.56;
    if (localSec >= rev && localSec < rev + 0.30) {
      const u = 1 - (localSec - rev) / 0.30;
      shakeAmp = 16 * u * u;
    }
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#06070B" }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}
      <NoirBackdrop beat={beat} localSec={localSec} beatDur={beatDur} globalSec={sec} shakeAmp={shakeAmp} />
      <LayerStage beat={beat} localFrame={localFrame} localSec={localSec} beatDur={beatDur} fps={fps} />
      <PunchCaption text={beat.caption || beat.vo} localSec={localSec} beatDur={beatDur} />
    </AbsoluteFill>
  );
};
