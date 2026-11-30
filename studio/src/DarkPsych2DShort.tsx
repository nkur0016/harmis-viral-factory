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
import type { DPBeat, DarkPsych2DProps } from "./DarkPsych2D";

export const darkPsych2DShortDefaults: DarkPsych2DProps = {
  title: "Dark Psychology Short",
  lang: "hi",
  duration: 38,
  audioFile: "",
  beats: [],
};

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const easeOutCubic = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeOutExpo = (x: number) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp01(x)));

const CRIMSON = "#E11D48";
const AMBER = "#F59E0B";
const EMERALD = "#22C55E";
const FONT_SANS = "'Nirmala UI', 'Segoe UI', 'Noto Sans Devanagari', Arial, sans-serif";
const FONT_IMPACT = "'Impact', 'Arial Black', 'Nirmala UI', sans-serif";

const EMBERS = Array.from({ length: 14 }, (_, i) => ({
  x: ((i * 173 + 23) % 100) / 100,
  y: ((i * 251 + 41) % 100) / 100,
  r: 3 + (i % 3) * 1.6,
  vx: (i % 2 === 0 ? 1 : -1) * (5 + (i % 3) * 3),
  vy: -(11 + (i % 4) * 4),
  red: i % 3 !== 0,
}));

const VerticalBackdrop: React.FC<{
  beat: DPBeat;
  localSec: number;
  beatDur: number;
  globalSec: number;
}> = ({ beat, localSec, beatDur, globalSec }) => {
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

  let scale = 1.12;
  let tx = 0;
  let ty = 0;
  const cam = activeSub.camera || beat.camera || "push_in";
  if (cam === "snap_zoom") {
    scale = interpolate(easeOutExpo(clamp01(subLocalSec / 0.28)), [0, 1], [1.30, 1.09]);
  } else if (cam === "push_in") {
    scale = interpolate(prog, [0, 1], [1.06, 1.24]);
  } else if (cam === "pull_out") {
    scale = interpolate(prog, [0, 1], [1.24, 1.06]);
  } else if (cam === "pan_left") {
    scale = 1.2;
    tx = interpolate(prog, [0, 1], [38, -38]);
  } else if (cam === "pan_right") {
    scale = 1.2;
    tx = interpolate(prog, [0, 1], [-38, 38]);
  } else if (cam === "whip_shake") {
    const decay = Math.exp(-subLocalSec * 10);
    scale = 1.17;
    tx = Math.sin(subLocalSec * 70) * 20 * decay;
    ty = Math.cos(subLocalSec * 55) * 12 * decay;
  }

  const glitch = (activeSub.flash || activeIdx > 0) && subLocalSec < 0.14 ? 1 - subLocalSec / 0.14 : 0;

  return (
    <AbsoluteFill style={{ backgroundColor: "#06070B", overflow: "hidden" }}>
      {activeSub.splitImage ? (
        /* Vertical 2-Panel Top/Bottom Manga Cut for 9:16 Shorts! */
        <AbsoluteFill style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ width: "100%", height: "50%", overflow: "hidden", position: "relative", borderBottom: `4px solid ${CRIMSON}` }}>
            <Img
              src={staticFile(activeSub.image)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `translate(${(tx * 0.6).toFixed(1)}px, 0px) scale(${scale.toFixed(4)})`,
                filter: "contrast(1.14) saturate(1.1) brightness(0.8)",
              }}
            />
          </div>
          <div style={{ width: "100%", height: "50%", overflow: "hidden", position: "relative" }}>
            <Img
              src={staticFile(activeSub.splitImage)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `translate(${(-tx * 0.6).toFixed(1)}px, 0px) scale(${scale.toFixed(4)})`,
                filter: "contrast(1.14) saturate(1.1) brightness(0.8)",
              }}
            />
          </div>
        </AbsoluteFill>
      ) : (
        <Img
          src={staticFile(activeSub.image)}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) scale(${scale.toFixed(4)})`,
            filter: "contrast(1.14) saturate(1.1) brightness(0.78)",
          }}
        />
      )}
      {glitch > 0.05 && (
        <AbsoluteFill
          style={{
            background: "linear-gradient(135deg, rgba(225,29,72,0.38), rgba(255,255,255,0.18), rgba(245,158,11,0.22))",
            mixBlendMode: "screen",
            opacity: glitch,
          }}
        />
      )}
      {/* Top & bottom cinema scrims so Shorts UI + overlays pop cleanly */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(5,6,11,0.92) 0%, rgba(5,6,11,0.36) 24%, rgba(5,6,11,0.34) 62%, rgba(5,6,11,0.95) 86%, rgba(5,6,11,0.98) 100%)",
        }}
      />
      {/* Drifting crimson & amber embers */}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
        {EMBERS.map((e, idx) => {
          const cx = (((e.x * 1080 + e.vx * globalSec) % 1080) + 1080) % 1080;
          const cy = (((e.y * 1920 + e.vy * globalSec) % 1920) + 1920) % 1920;
          const op = 0.25 + 0.35 * Math.sin(globalSec * 2.5 + idx);
          return (
            <circle
              key={idx}
              cx={cx}
              cy={cy}
              r={e.r}
              fill={e.red ? CRIMSON : AMBER}
              opacity={op}
            />
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};

const VerticalCaption: React.FC<{ text: string; localSec: number; beatDur: number }> = ({
  text,
  localSec,
  beatDur,
}) => {
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (!words.length) return null;
  const prog = clamp01(localSec / Math.max(0.3, beatDur));
  const activeIdx = Math.min(words.length - 1, Math.floor(prog * words.length));
  const chunkSize = 4;
  const chunkStart = Math.floor(activeIdx / chunkSize) * chunkSize;
  const visible = words.slice(chunkStart, chunkStart + chunkSize);

  return (
    <div
      style={{
        position: "absolute",
        left: 56,
        right: 112,
        bottom: 350,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          background: "rgba(6,8,14,0.88)",
          border: "2px solid rgba(255,255,255,0.16)",
          borderRadius: 18,
          padding: "16px 28px",
          boxShadow: "0 14px 40px rgba(0,0,0,0.75)",
          textAlign: "center",
          fontFamily: FONT_SANS,
          fontSize: 44,
          fontWeight: 900,
          lineHeight: 1.25,
          letterSpacing: 0.4,
        }}
      >
        {visible.map((w, i) => {
          const isAct = chunkStart + i === activeIdx;
          return (
            <span
              key={i}
              style={{
                color: isAct ? AMBER : "#F8FAFC",
                textShadow: isAct ? "0 0 24px rgba(245,158,11,0.65)" : "0 2px 8px rgba(0,0,0,0.9)",
                marginRight: i < visible.length - 1 ? 12 : 0,
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export const DarkPsych2DShort: React.FC<DarkPsych2DProps> = ({
  title,
  duration,
  audioFile,
  beats,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const globalSec = frame / fps;
  const beat = beats.find((b) => globalSec >= b.start && globalSec < b.end) || beats[beats.length - 1];
  if (!beat) return <AbsoluteFill style={{ backgroundColor: "#06070B" }} />;

  const localSec = Math.max(0, globalSec - beat.start);
  const beatDur = Math.max(0.25, beat.end - beat.start);
  const enter = spring({ frame: Math.round(localSec * fps), fps, config: { damping: 14, stiffness: 180 } });
  const totalProg = clamp01(globalSec / Math.max(1, duration));

  return (
    <AbsoluteFill style={{ backgroundColor: "#06070B", fontFamily: FONT_SANS }}>
      {audioFile && <Audio src={staticFile(audioFile)} />}
      <VerticalBackdrop beat={beat} localSec={localSec} beatDur={beatDur} globalSec={globalSec} />

      {/* Top thin crimson timeline bar */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 8,
          background: "rgba(255,255,255,0.12)",
        }}
      >
        <div
          style={{
            width: `${(totalProg * 100).toFixed(2)}%`,
            height: "100%",
            background: `linear-gradient(90deg, ${CRIMSON}, ${AMBER})`,
            boxShadow: `0 0 18px ${CRIMSON}`,
          }}
        />
      </div>

      {/* Top persistent series badge (safely inside Shorts top safe-zone) */}
      <div
        style={{
          position: "absolute",
          top: 120,
          left: 56,
          right: 112,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <div
          style={{
            background: "rgba(225,29,72,0.92)",
            color: "#FFFFFF",
            fontWeight: 900,
            fontSize: 24,
            letterSpacing: 2.5,
            padding: "9px 20px",
            borderRadius: 10,
            boxShadow: "0 0 28px rgba(225,29,72,0.55)",
          }}
        >
          {beat.kicker || "DARK PSYCHOLOGY 2D"}
        </div>
        <div
          style={{
            color: "#94A3B8",
            fontSize: 22,
            fontWeight: 800,
            letterSpacing: 1.5,
          }}
        >
          {title.slice(0, 22).toUpperCase()}
        </div>
      </div>

      {/* Center Stage Overlay (y: 260..1300, right padding 112px to clear Shorts icons) */}
      <div
        style={{
          position: "absolute",
          top: 260,
          left: 56,
          right: 112,
          bottom: 520,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
        }}
      >
        {beat.mode === "word_flash_drama" && (
          <div style={{ textAlign: "center", transform: `scale(${0.86 + enter * 0.14})` }}>
            <div
              style={{
                fontFamily: FONT_IMPACT,
                fontSize: 94,
                lineHeight: 1.06,
                color: "#FFFFFF",
                textShadow: "0 12px 34px rgba(0,0,0,0.95)",
                marginBottom: 22,
              }}
            >
              {beat.headline}
            </div>
            {beat.subline && (
              <div
                style={{
                  fontSize: 38,
                  fontWeight: 900,
                  color: AMBER,
                  textShadow: "0 0 26px rgba(245,158,11,0.55)",
                }}
              >
                {beat.subline}
              </div>
            )}
            {beat.flashWords && beat.flashWords.length > 0 && (
              <div
                style={{
                  marginTop: 34,
                  display: "inline-block",
                  background: "rgba(10,12,20,0.88)",
                  border: `3px solid ${CRIMSON}`,
                  borderRadius: 16,
                  padding: "16px 36px",
                  fontFamily: FONT_IMPACT,
                  fontSize: 58,
                  letterSpacing: 3,
                  color: "#FFFFFF",
                  boxShadow: "0 0 36px rgba(225,29,72,0.45)",
                }}
              >
                {beat.flashWords[Math.min(beat.flashWords.length - 1, Math.floor((localSec / beatDur) * beat.flashWords.length))]}
              </div>
            )}
          </div>
        )}

        {beat.mode === "trick_card" && (
          <div
            style={{
              width: "100%",
              textAlign: "center",
              background: "rgba(8,10,16,0.86)",
              border: `2px solid rgba(225,29,72,0.55)`,
              borderRadius: 24,
              padding: "46px 34px",
              boxShadow: "0 20px 60px rgba(0,0,0,0.85)",
              transform: `translateY(${(1 - enter) * 40}px) scale(${0.92 + enter * 0.08})`,
            }}
          >
            <div
              style={{
                display: "inline-block",
                background: CRIMSON,
                color: "#FFF",
                fontWeight: 900,
                fontSize: 30,
                letterSpacing: 3,
                padding: "10px 26px",
                borderRadius: 10,
                marginBottom: 24,
              }}
            >
              {beat.trickNum || "TRICK #01"}
            </div>
            <div
              style={{
                fontFamily: FONT_IMPACT,
                fontSize: 82,
                lineHeight: 1.06,
                color: "#FFFFFF",
                marginBottom: 20,
              }}
            >
              {beat.trickName}
            </div>
            <div
              style={{
                width: 240,
                height: 4,
                margin: "0 auto 22px",
                background: `linear-gradient(90deg, transparent, ${AMBER}, transparent)`,
              }}
            />
            <div style={{ fontSize: 36, fontWeight: 800, color: AMBER }}>{beat.trickTag}</div>
          </div>
        )}

        {beat.mode === "dialogue_drama" && (
          <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 36 }}>
            <div
              style={{
                alignSelf: "flex-start",
                maxWidth: "90%",
                background: "rgba(10,12,20,0.92)",
                border: `3px solid ${CRIMSON}`,
                borderRadius: "24px 24px 24px 6px",
                padding: "24px 30px",
                boxShadow: "0 14px 40px rgba(225,29,72,0.28)",
                transform: `translateX(${(1 - enter) * -60}px)`,
                opacity: enter,
              }}
            >
              <div style={{ color: CRIMSON, fontSize: 22, fontWeight: 900, letterSpacing: 2.5, marginBottom: 10 }}>
                MANIPULATOR
              </div>
              <div style={{ color: "#FFFFFF", fontSize: 36, fontWeight: 800, lineHeight: 1.3 }}>
                {beat.leftBubble}
              </div>
            </div>

            {beat.rightBubble && localSec >= (beat.rightDelay ?? 1.4) && (
              <div
                style={{
                  alignSelf: "flex-end",
                  maxWidth: "88%",
                  background: "rgba(248,250,252,0.96)",
                  borderRadius: "24px 24px 6px 24px",
                  padding: "24px 30px",
                  boxShadow: "0 14px 40px rgba(0,0,0,0.65)",
                  transform: `scale(${0.86 + easeOutCubic((localSec - (beat.rightDelay ?? 1.4)) / 0.25) * 0.14})`,
                }}
              >
                <div style={{ color: "#475569", fontSize: 22, fontWeight: 900, letterSpacing: 2.5, marginBottom: 10 }}>
                  TARGET MIND
                </div>
                <div style={{ color: "#0F172A", fontSize: 36, fontWeight: 900, lineHeight: 1.3 }}>
                  {beat.rightBubble}
                </div>
              </div>
            )}
          </div>
        )}

        {beat.mode === "choice_trap_ui" && (
          <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 22, alignItems: "center" }}>
            <div
              style={{
                width: "100%",
                background: "rgba(10,13,22,0.92)",
                border: `3px solid ${CRIMSON}`,
                borderRadius: 20,
                padding: "26px 30px",
                textAlign: "center",
                transform: `translateY(${(1 - enter) * -30}px)`,
              }}
            >
              <div style={{ fontFamily: FONT_IMPACT, fontSize: 40, color: CRIMSON, letterSpacing: 2 }}>
                OPTION A
              </div>
              <div style={{ fontSize: 34, fontWeight: 900, color: "#FFFFFF", marginTop: 8 }}>
                {beat.choiceA}
              </div>
            </div>

            <div style={{ fontFamily: FONT_IMPACT, fontSize: 34, color: "#94A3B8", letterSpacing: 4 }}>VS</div>

            <div
              style={{
                width: "100%",
                background: "rgba(10,13,22,0.92)",
                border: `3px solid ${AMBER}`,
                borderRadius: 20,
                padding: "26px 30px",
                textAlign: "center",
                transform: `translateY(${(1 - enter) * 30}px)`,
              }}
            >
              <div style={{ fontFamily: FONT_IMPACT, fontSize: 40, color: AMBER, letterSpacing: 2 }}>
                OPTION B
              </div>
              <div style={{ fontSize: 34, fontWeight: 900, color: "#FFFFFF", marginTop: 8 }}>
                {beat.choiceB}
              </div>
            </div>

            {beat.trapFooter && (
              <div
                style={{
                  marginTop: 14,
                  width: "100%",
                  background: CRIMSON,
                  color: "#FFFFFF",
                  fontSize: 30,
                  fontWeight: 900,
                  letterSpacing: 1.6,
                  padding: "18px 24px",
                  borderRadius: 14,
                  textAlign: "center",
                  boxShadow: "0 0 36px rgba(225,29,72,0.65)",
                  opacity: easeOutCubic((localSec - 0.8) / 0.3),
                }}
              >
                {beat.trapFooter}
              </div>
            )}
          </div>
        )}

        {beat.mode === "silence_timer" && (
          <div
            style={{
              width: "100%",
              background: "rgba(8,10,16,0.88)",
              border: `3px solid ${CRIMSON}`,
              borderRadius: 22,
              padding: "28px 34px",
              boxShadow: "0 16px 48px rgba(0,0,0,0.8)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 18 }}>
              <span style={{ color: AMBER, fontSize: 28, fontWeight: 900, letterSpacing: 2 }}>
                {beat.timerLabel || "SILENCE PRESSURE"}
              </span>
              <span style={{ fontFamily: FONT_IMPACT, color: "#FFFFFF", fontSize: 64 }}>
                {(clamp01(localSec / beatDur) * 3.0).toFixed(1)}s
              </span>
            </div>
            <div style={{ width: "100%", height: 22, background: "rgba(255,255,255,0.14)", borderRadius: 12, overflow: "hidden" }}>
              <div
                style={{
                  width: `${(clamp01(localSec / beatDur) * 100).toFixed(1)}%`,
                  height: "100%",
                  background: `linear-gradient(90deg, ${AMBER}, ${CRIMSON})`,
                }}
              />
            </div>
          </div>
        )}

        {beat.mode === "trio_escalator" && beat.trioWords && (
          <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 22, alignItems: "center" }}>
            {beat.trioWords.map((w, idx) => {
              const stepOp = easeOutCubic((localSec - idx * 0.7) / 0.35);
              const isLast = idx === beat.trioWords!.length - 1;
              return (
                <React.Fragment key={idx}>
                  <div
                    style={{
                      width: "92%",
                      padding: "26px 28px",
                      borderRadius: 18,
                      textAlign: "center",
                      background: isLast ? CRIMSON : "rgba(10,14,24,0.92)",
                      border: `3px solid ${isLast ? "#FFFFFF" : AMBER}`,
                      fontFamily: FONT_IMPACT,
                      fontSize: 52,
                      letterSpacing: 2,
                      color: "#FFFFFF",
                      opacity: stepOp,
                      transform: `scale(${0.86 + stepOp * 0.14})`,
                      boxShadow: isLast ? "0 0 38px rgba(225,29,72,0.65)" : "0 12px 32px rgba(0,0,0,0.7)",
                    }}
                  >
                    {w}
                  </div>
                  {idx < beat.trioWords!.length - 1 && (
                    <div style={{ fontSize: 38, fontWeight: 900, color: AMBER, opacity: stepOp }}>↓</div>
                  )}
                </React.Fragment>
              );
            })}
          </div>
        )}

        {(beat.mode === "power_flip" || beat.mode === "kinetic_noir") && (
          <div
            style={{
              width: "100%",
              background: "rgba(8,11,18,0.92)",
              borderLeft: `8px solid ${beat.mode === "power_flip" ? EMERALD : CRIMSON}`,
              borderRadius: 20,
              padding: "32px 34px",
              boxShadow: "0 20px 56px rgba(0,0,0,0.85)",
              transform: `scale(${0.92 + enter * 0.08})`,
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: 18,
              }}
            >
              <span
                style={{
                  color: beat.mode === "power_flip" ? EMERALD : CRIMSON,
                  fontSize: 26,
                  fontWeight: 900,
                  letterSpacing: 2.5,
                }}
              >
                {beat.beforeLabel || beat.kicker || "COUNTER-MOVE"}
              </span>
              {beat.afterLabel && (
                <span style={{ fontFamily: FONT_IMPACT, color: AMBER, fontSize: 32 }}>
                  {beat.afterLabel}
                </span>
              )}
            </div>
            {beat.mode === "power_flip" && (
              <div style={{ width: "100%", height: 16, background: "rgba(255,255,255,0.12)", borderRadius: 10, overflow: "hidden", marginBottom: 24 }}>
                <div
                  style={{
                    width: `${(easeOutCubic(localSec / Math.max(0.4, beatDur * 0.7)) * 100).toFixed(1)}%`,
                    height: "100%",
                    background: `linear-gradient(90deg, ${AMBER}, ${EMERALD})`,
                  }}
                />
              </div>
            )}
            <div style={{ color: "#FFFFFF", fontSize: 40, fontWeight: 900, lineHeight: 1.32 }}>
              {beat.counterPhrase || beat.headline}
            </div>
            {beat.subline && (
              <div style={{ marginTop: 22, color: AMBER, fontSize: 30, fontWeight: 800 }}>
                {beat.subline}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Crisp viral vertical caption above bottom Shorts UI */}
      <VerticalCaption text={beat.caption || beat.vo} localSec={localSec} beatDur={beatDur} />
    </AbsoluteFill>
  );
};
