import React from "react";
import {
  AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { loadFont as loadSans } from "@remotion/google-fonts/PlusJakartaSans";
import { loadFont as loadSerif } from "@remotion/google-fonts/InstrumentSerif";

const { fontFamily: SANS } = loadSans("normal", { weights: ["500", "600", "700", "800"], subsets: ["latin"] });
const { fontFamily: SERIF } = loadSerif("italic", { weights: ["400"], subsets: ["latin"] });

const DARK = "#05060A";
const RED = "#F21B3F";
const AMBER = "#FFB020";
const CYAN = "#00D4FF";
const GREEN = "#18C938";

/* motionmaxxing measured easing curves */
const E = {
  snap: (t: number) => 1 - Math.pow(1 - t, 5.2),
  soft: (t: number) => 1 - Math.pow(1 - t, 3.0),
  exit: (t: number) => Math.pow(t, 2.8),
  glide: (t: number) => 1 - Math.pow(1 - t, 1.7),
};
const pr = (f: number, start: number, dur: number, ease = E.soft) =>
  ease(Math.min(1, Math.max(0, (f - start) / Math.max(1, dur))));
const sec = (s: number, fps: number) => Math.round(s * fps);

export type WordTs = { text: string; start: number; end: number };
export type TitleSeg = { t: string; style?: "serif" | "red" | "amber" | "cyan" | "green" | "redbox" | "underline" };
export type CinemaShot = {
  start: number;
  end: number;
  type:
    | "cine_push"
    | "headline_highlight"
    | "big_number"
    | "kinetic_slam"
    | "evidence_zoom"
    | "chat_alert"
    | "split_reveal"
    | "timeline_scrub"
    | "map_pulse"
    | "part_card"
    | "quote_cut"
    | "cta_loop";
  img?: string;
  img2?: string;
  zoom?: "in" | "out" | "panL" | "panR" | "panU";
  kicker?: string;
  title?: TitleSeg[];
  data?: Record<string, any>;
  sfx?: string;
  sfx2?: string;
  sfxVol?: number;
  shake?: boolean;
  flash?: boolean;
  glitch?: boolean;
  partLabel?: string;
};

export type CinemaProps = {
  duration: number;
  audio: string;
  hookSfx?: string[];
  words: WordTs[];
  shots: CinemaShot[];
  accentWords?: string[];
  handle?: string;
  showCaptions?: boolean;
};

export const cinemaDefaults: CinemaProps = {
  duration: 4,
  audio: "",
  words: [],
  shots: [{ start: 0, end: 4, type: "kinetic_slam", title: [{ t: "CINEMA " }, { t: "ENGINE", style: "redbox" }] }],
  handle: "@neuralvortex_ai",
  showCaptions: true,
};

/* ---------------- Film Texture + Optical Vignette + Light Leak ---------------- */
const FilmOverlay: React.FC<{ wide: boolean; glitch?: boolean }> = ({ wide, glitch }) => {
  const f = useCurrentFrame();
  const seed = (f * 37) % 100;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {/* Subtle moving cinema vignette */}
      <AbsoluteFill style={{
        background: wide
          ? "radial-gradient(ellipse at 50% 48%, transparent 45%, rgba(0,0,0,0.82) 100%)"
          : "radial-gradient(ellipse at 50% 45%, transparent 38%, rgba(0,0,0,0.84) 100%)",
      }} />
      {/* Top & bottom readability scrim */}
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: wide ? 170 : 380, background: "linear-gradient(180deg, rgba(5,6,10,0.88) 0%, transparent 100%)" }} />
      <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: wide ? 200 : 480, background: "linear-gradient(0deg, rgba(5,6,10,0.92) 0%, transparent 100%)" }} />
      {/* Subtle animated scanline / grain sheen */}
      <AbsoluteFill style={{
        opacity: 0.045,
        backgroundImage: `repeating-linear-gradient(0deg, rgba(255,255,255,0.4) 0px, rgba(255,255,255,0.4) 1px, transparent 1px, transparent 4px)`,
        transform: `translateY(${seed % 4}px)`,
      }} />
      {/* Optional 4-frame chromatic glitch slice on cut */}
      {glitch && f < 5 && (
        <>
          <div style={{ position: "absolute", top: "24%", left: 0, right: 0, height: 14, background: "rgba(242,27,63,0.45)", transform: `translateX(${(f % 2 ? 18 : -18)}px)` }} />
          <div style={{ position: "absolute", top: "62%", left: 0, right: 0, height: 10, background: "rgba(0,212,255,0.45)", transform: `translateX(${(f % 2 ? -22 : 22)}px)` }} />
        </>
      )}
    </AbsoluteFill>
  );
};

/* ---------------- Ken Burns Full-Bleed Cinema Backdrop ---------------- */
const CinemaBackdrop: React.FC<{ img?: string; zoom?: string; len: number; dim?: number; blur?: number }> = ({
  img, zoom = "in", len, dim = 0.42, blur = 0,
}) => {
  const f = useCurrentFrame();
  const t = Math.min(1, f / Math.max(1, len));
  let sc = 1.05, tx = 0, ty = 0;
  if (zoom === "in") sc = interpolate(t, [0, 1], [1.03, 1.18]);
  else if (zoom === "out") sc = interpolate(t, [0, 1], [1.20, 1.04]);
  else if (zoom === "panL") { sc = 1.16; tx = interpolate(t, [0, 1], [40, -40]); }
  else if (zoom === "panR") { sc = 1.16; tx = interpolate(t, [0, 1], [-40, 40]); }
  else if (zoom === "panU") { sc = 1.16; ty = interpolate(t, [0, 1], [35, -35]); }
  if (!img) {
    return (
      <AbsoluteFill style={{ backgroundColor: DARK }}>
        <div style={{
          position: "absolute", width: 900, height: 900, borderRadius: "50%", right: -260, top: -180,
          background: "radial-gradient(circle, rgba(242,27,63,0.18), transparent 65%)", filter: "blur(60px)",
        }} />
        <div style={{
          position: "absolute", width: 900, height: 900, borderRadius: "50%", left: -260, bottom: -180,
          background: "radial-gradient(circle, rgba(0,212,255,0.16), transparent 65%)", filter: "blur(60px)",
        }} />
        <AbsoluteFill style={{
          backgroundImage: "linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px)",
          backgroundSize: "56px 56px", transform: `translateY(${(f * 0.6) % 56}px)`,
        }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ backgroundColor: DARK, overflow: "hidden" }}>
      <Img src={staticFile(img)} style={{
        width: "100%", height: "100%", objectFit: "cover",
        transform: `scale(${sc}) translate(${tx}px, ${ty}px)`,
        filter: blur > 0 ? `blur(${blur}px) contrast(1.08) saturate(1.1)` : "contrast(1.08) saturate(1.08)",
      }} />
      <AbsoluteFill style={{ backgroundColor: `rgba(5,6,10,${dim})` }} />
    </AbsoluteFill>
  );
};

/* ---------------- Rich Animated Cinema Headline ---------------- */
const CinemaTitle: React.FC<{ tokens?: TitleSeg[]; top: number; size: number; maxWidth?: number }> = ({
  tokens, top, size, maxWidth = 960,
}) => {
  const f = useCurrentFrame();
  if (!tokens?.length) return null;
  return (
    <div style={{
      position: "absolute", top, left: "50%", width: maxWidth, marginLeft: -maxWidth / 2,
      textAlign: "center", lineHeight: 1.08, letterSpacing: -2,
    }}>
      {tokens.map((tk, i) => {
        const p = pr(f, i * 2, 8, E.snap);
        const isSerif = tk.style === "serif" || tk.style === "redbox" || tk.style === "underline";
        const u = pr(f, i * 2 + 4, 9, E.snap);
        const col =
          tk.style === "redbox" ? "#FFF" :
          tk.style === "red" ? RED :
          tk.style === "amber" ? AMBER :
          tk.style === "cyan" ? CYAN :
          tk.style === "green" ? GREEN : "#FFFFFF";
        return (
          <span key={i} style={{
            display: "inline-block",
            marginRight: tk.t.endsWith(" ") ? 14 : 6,
            opacity: Math.min(1, p * 4),
            transform: `translateY(${interpolate(p, [0, 1], [34, 0])}px) scale(${interpolate(p, [0, 1], [1.24, 1])})`,
            filter: p < 0.85 ? `blur(${(1 - p) * 6}px)` : undefined,
            fontFamily: isSerif ? SERIF : SANS,
            fontStyle: isSerif ? "italic" : "normal",
            fontWeight: isSerif ? 400 : 800,
            fontSize: isSerif ? size * 1.15 : size,
            color: col,
            backgroundColor: tk.style === "redbox" ? RED : "transparent",
            padding: tk.style === "redbox" ? "2px 22px 6px" : 0,
            borderRadius: tk.style === "redbox" ? 14 : 0,
            textShadow: "0 8px 28px rgba(0,0,0,0.85)",
            position: "relative",
          }}>
            {tk.t.trim()}
            {tk.style === "underline" && (
              <svg viewBox="0 0 200 18" preserveAspectRatio="none"
                style={{ position: "absolute", left: -4, right: -4, bottom: -8, width: "105%", height: 14 }}>
                <path d="M 4 12 Q 100 2 196 11" fill="none" stroke={RED} strokeWidth="7" strokeLinecap="round"
                  strokeDasharray="220" strokeDashoffset={220 * (1 - u)} />
              </svg>
            )}
          </span>
        );
      })}
    </div>
  );
};

/* ---------------- 1. Newspaper / Intelligence Headline Highlight ---------------- */
const HeadlineHighlight: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 10, E.snap);
  const hl = pr(f, 7, 14, E.soft);
  const w = wide ? 1120 : 900;
  return (
    <div style={{
      position: "absolute", top: wide ? 240 : 520, left: "50%", width: w, marginLeft: -w / 2,
      transform: `perspective(1200px) rotateX(${interpolate(enter, [0, 1], [14, 2])}deg) rotate(-1.4deg) scale(${interpolate(enter, [0, 1], [0.84, 1])})`,
      opacity: enter,
    }}>
      <div style={{
        borderRadius: 24, padding: wide ? "48px 58px" : "44px 44px",
        background: "linear-gradient(160deg, #F5F2EB, #E6E0D4)",
        boxShadow: "0 40px 90px rgba(0,0,0,0.85), 0 0 0 2px rgba(255,255,255,0.2)",
        color: "#0D1017",
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "3px solid #0D1017", paddingBottom: 16, marginBottom: 24 }}>
          <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 24 : 22, letterSpacing: 2.5, color: RED }}>{d.source ?? "INVESTIGATION REPORT"}</span>
          <span style={{ fontFamily: SANS, fontWeight: 700, fontSize: wide ? 22 : 20, color: "#555" }}>{d.date ?? "JAN 2024"}</span>
        </div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 54 : 50, lineHeight: 1.18, letterSpacing: -1.5 }}>
          {d.pre ?? ""}{" "}
          <span style={{ position: "relative", display: "inline-block", padding: "0 10px" }}>
            <span style={{
              position: "absolute", left: 0, top: 6, bottom: 4, width: `${hl * 100}%`,
              background: d.color === "red" ? "rgba(242,27,63,0.32)" : "rgba(255,214,10,0.82)",
              borderRadius: 6, zIndex: 0,
            }} />
            <span style={{ position: "relative", zIndex: 1 }}>{d.highlight ?? "$25.6 MILLION STOLEN"}</span>
          </span>{" "}
          {d.post ?? ""}
        </div>
        {d.sub && <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: wide ? 28 : 26, color: "#434A59", marginTop: 20 }}>{d.sub}</div>}
      </div>
    </div>
  );
};

/* ---------------- 2. Explosive Kinetic Big Number ---------------- */
const BigNumber: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 8, E.snap);
  const roll = pr(f, 2, 18, E.glide);
  const ring = pr(f, 0, 22, E.soft);
  const target = Number(d.to ?? 210);
  const cur = Math.round(target * roll);
  const accent = d.accent === "cyan" ? CYAN : d.accent === "green" ? GREEN : d.accent === "amber" ? AMBER : RED;
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      {/* Shockwave ring */}
      <div style={{
        position: "absolute", width: 220 + ring * (wide ? 900 : 720), height: 220 + ring * (wide ? 900 : 720),
        borderRadius: "50%", border: `4px solid ${accent}`, opacity: (1 - ring) * 0.65,
      }} />
      <div style={{ textAlign: "center", transform: `scale(${interpolate(enter, [0, 1], [1.45, 1])})`, opacity: enter, padding: "0 50px" }}>
        {d.label && (
          <div style={{
            display: "inline-block", padding: "10px 26px", borderRadius: 99,
            background: "rgba(255,255,255,0.08)", border: `2px solid ${accent}`,
            fontFamily: SANS, fontWeight: 800, fontSize: wide ? 26 : 26, letterSpacing: 3, color: accent, marginBottom: 24,
          }}>{d.label}</div>
        )}
        <div style={{
          fontFamily: SANS, fontWeight: 800, fontSize: wide ? 175 : 152, lineHeight: 0.96, letterSpacing: -6,
          color: "#FFFFFF", textShadow: `0 0 65px ${accent}90, 0 18px 40px rgba(0,0,0,0.9)`,
        }}>
          {d.prefix ?? ""}{cur.toLocaleString("en-IN")}{d.suffix ?? ""}
        </div>
        {d.sub && (
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: wide ? 38 : 36, color: "rgba(255,255,255,0.84)", marginTop: 22 }}>
            {d.sub}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 3. Investigative Evidence Board + Rubber Stamp Slam ---------------- */
const EvidenceZoom: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snap);
  const lineP = pr(f, 6, 14, E.soft);
  const stampP = pr(f, 14, 7, E.snap);
  const w = wide ? 1180 : 920;
  return (
    <div style={{ position: "absolute", top: wide ? 220 : 470, left: "50%", width: w, marginLeft: -w / 2, opacity: enter }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 28, position: "relative" }}>
        {/* Left Node */}
        <div style={{
          flex: 1, padding: 32, borderRadius: 26, background: "rgba(14,17,26,0.92)",
          border: "2px solid rgba(255,255,255,0.18)", boxShadow: "0 30px 70px rgba(0,0,0,0.7)",
          transform: `rotate(-2deg) translateY(${interpolate(enter, [0, 1], [60, 0])}px)`,
        }}>
          <div style={{ width: 20, height: 20, borderRadius: "50%", background: RED, margin: "0 auto 16px", boxShadow: `0 0 18px ${RED}` }} />
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 22 : 20, color: CYAN, letterSpacing: 2 }}>{d.leftTag ?? "EVIDENCE A"}</div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 38 : 34, color: "#FFF", marginTop: 10, lineHeight: 1.15 }}>{d.leftTitle ?? "Fake CFO"}</div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: wide ? 24 : 22, color: "rgba(255,255,255,0.7)", marginTop: 10 }}>{d.leftSub ?? ""}</div>
        </div>
        {/* Right Node */}
        <div style={{
          flex: 1, padding: 32, borderRadius: 26, background: "rgba(14,17,26,0.92)",
          border: `2px solid ${RED}`, boxShadow: "0 30px 70px rgba(242,27,63,0.28)",
          transform: `rotate(2deg) translateY(${interpolate(enter, [0, 1], [80, 0])}px)`,
        }}>
          <div style={{ width: 20, height: 20, borderRadius: "50%", background: RED, margin: "0 auto 16px", boxShadow: `0 0 18px ${RED}` }} />
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 22 : 20, color: AMBER, letterSpacing: 2 }}>{d.rightTag ?? "EVIDENCE B"}</div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 38 : 34, color: "#FFF", marginTop: 10, lineHeight: 1.15 }}>{d.rightTitle ?? "5 Accounts"}</div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: wide ? 24 : 22, color: "rgba(255,255,255,0.7)", marginTop: 10 }}>{d.rightSub ?? ""}</div>
        </div>
        {/* Animated Red Investigation String */}
        <svg viewBox="0 0 900 120" style={{ position: "absolute", top: 18, left: 0, width: "100%", height: 120, pointerEvents: "none" }}>
          <path d="M 220 26 Q 450 96, 680 26" fill="none" stroke={RED} strokeWidth="7" strokeLinecap="round"
            strokeDasharray="560" strokeDashoffset={560 * (1 - lineP)} />
        </svg>
      </div>
      {/* Rubber Stamp Slam */}
      {d.stamp && (
        <div style={{
          marginTop: wide ? 44 : 56, textAlign: "center",
          opacity: stampP,
          transform: `scale(${interpolate(stampP, [0, 1], [2.4, 1])}) rotate(-5deg)`,
        }}>
          <span style={{
            display: "inline-block", padding: "14px 44px", borderRadius: 16,
            border: `7px solid ${d.stampColor === "green" ? GREEN : RED}`,
            color: d.stampColor === "green" ? GREEN : RED,
            background: "rgba(5,6,10,0.85)",
            fontFamily: SANS, fontWeight: 800, fontSize: wide ? 64 : 58, letterSpacing: 6,
            boxShadow: "0 20px 50px rgba(0,0,0,0.7)",
          }}>{d.stamp}</span>
        </div>
      )}
    </div>
  );
};

/* ---------------- 4. Dark Glass Video Call / Bank Transfer / Email Alert ---------------- */
const ChatAlert: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snap);
  const scanY = (f * 14) % 100;
  const w = wide ? 1040 : 880;
  const mode = d.mode ?? "call"; // "call" | "email" | "wire"
  if (mode === "call") {
    const tiles: { name: string; role: string; fake?: boolean }[] = d.tiles ?? [
      { name: "UK CFO", role: "Chief Financial Officer", fake: true },
      { name: "London VP", role: "Treasury Lead", fake: true },
      { name: "Legal Dir.", role: "M&A Counsel", fake: true },
      { name: "YOU (HK)", role: "Finance Analyst", fake: false },
    ];
    return (
      <div style={{
        position: "absolute", top: wide ? 210 : 480, left: "50%", width: w, marginLeft: -w / 2,
        opacity: enter, transform: `perspective(1200px) rotateX(${interpolate(enter, [0, 1], [12, 0])}deg) scale(${interpolate(enter, [0, 1], [0.88, 1])})`,
      }}>
        <div style={{ borderRadius: 30, padding: 26, background: "rgba(12,15,24,0.92)", border: "2px solid rgba(255,255,255,0.16)", boxShadow: "0 36px 90px rgba(0,0,0,0.8)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <div style={{ width: 14, height: 14, borderRadius: "50%", background: RED, opacity: f % 16 < 10 ? 1 : 0.25 }} />
              <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 22, color: "#FFF", letterSpacing: 1.5 }}>{d.header ?? "CONFIDENTIAL VIDEO CALL · LIVE"}</span>
            </div>
            <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 20, color: RED }}>{d.badge ?? "DEEPFAKE SCAN"}</span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, position: "relative" }}>
            {tiles.map((t, i) => (
              <div key={i} style={{
                height: wide ? 200 : 250, borderRadius: 20, padding: 24, boxSizing: "border-box",
                position: "relative", overflow: "hidden", display: "flex", flexDirection: "column", justifyContent: "space-between",
                background: t.fake ? "linear-gradient(145deg, #25101A, #0E1019)" : "linear-gradient(145deg, #0D2219, #0B1218)",
                border: `2.5px solid ${t.fake ? RED : GREEN}`,
              }}>
                {/* Red AI scan laser over fake participants */}
                {t.fake && (
                  <div style={{
                    position: "absolute", left: 0, right: 0, top: `${scanY}%`, height: 4,
                    background: `linear-gradient(90deg, transparent, ${RED}, transparent)`, boxShadow: `0 0 14px ${RED}`,
                  }} />
                )}
                <span style={{
                  alignSelf: "flex-start", padding: "6px 16px", borderRadius: 99, fontFamily: SANS, fontWeight: 800, fontSize: 18,
                  background: t.fake ? RED : GREEN, color: "#FFF",
                }}>{t.fake ? "⚠ AI DEEPFAKE" : "✓ ONLY REAL HUMAN"}</span>
                <div>
                  <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 32, color: "#FFF" }}>{t.name}</div>
                  <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 20, color: "rgba(255,255,255,0.68)" }}>{t.role}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }
  // Email / Wire Transfer Alert Card
  return (
    <div style={{
      position: "absolute", top: wide ? 260 : 540, left: "50%", width: w, marginLeft: -w / 2,
      opacity: enter, transform: `translateY(${interpolate(enter, [0, 1], [70, 0])}px) scale(${interpolate(enter, [0, 1], [0.9, 1])})`,
    }}>
      <div style={{
        borderRadius: 30, padding: 40, background: "rgba(14,17,26,0.94)",
        border: `2.5px solid ${mode === "wire" ? RED : AMBER}`,
        boxShadow: "0 36px 90px rgba(0,0,0,0.85)",
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 22 }}>
          <span style={{
            padding: "8px 20px", borderRadius: 99, background: mode === "wire" ? RED : AMBER,
            color: mode === "wire" ? "#FFF" : "#000", fontFamily: SANS, fontWeight: 800, fontSize: 22,
          }}>{d.badge ?? (mode === "wire" ? "WIRE TRANSFER SENT" : "URGENT EMAIL")}</span>
          <span style={{ fontFamily: SANS, fontWeight: 700, fontSize: 22, color: "rgba(255,255,255,0.6)" }}>{d.time ?? "JUST NOW"}</span>
        </div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 44 : 42, color: "#FFF", lineHeight: 1.2 }}>{d.subject ?? "Confidential Acquisition Transfer"}</div>
        <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: wide ? 28 : 28, color: "rgba(255,255,255,0.76)", marginTop: 18, lineHeight: 1.4 }}>{d.body ?? ""}</div>
        {d.footer && (
          <div style={{ marginTop: 26, paddingTop: 18, borderTop: "1px solid rgba(255,255,255,0.14)", fontFamily: SANS, fontWeight: 800, fontSize: 26, color: mode === "wire" ? RED : CYAN }}>
            {d.footer}
          </div>
        )}
      </div>
    </div>
  );
};

/* ---------------- 5. Split-Screen Reality Wipe ---------------- */
const SplitReveal: React.FC<{ d: Record<string, any>; img?: string; img2?: string; wide: boolean }> = ({ d, img, img2, wide }) => {
  const f = useCurrentFrame();
  const wipe = pr(f, 6, 14, E.snap);
  const splitPct = interpolate(wipe, [0, 1], [15, 50]);
  return (
    <AbsoluteFill>
      {/* Left / Top */}
      <AbsoluteFill style={{ clipPath: wide ? `inset(0 ${100 - splitPct}% 0 0)` : `inset(0 0 ${100 - splitPct}% 0)` }}>
        <CinemaBackdrop img={img} zoom="in" len={60} dim={0.35} />
        <div style={{
          position: "absolute", top: wide ? 150 : 340, left: wide ? 70 : 64,
          padding: "12px 26px", borderRadius: 99, background: "rgba(0,0,0,0.78)", border: `2px solid ${CYAN}`,
          fontFamily: SANS, fontWeight: 800, fontSize: 28, color: CYAN,
        }}>{d.leftLabel ?? "WHAT HE SAW"}</div>
      </AbsoluteFill>
      {/* Right / Bottom */}
      <AbsoluteFill style={{ clipPath: wide ? `inset(0 0 0 ${splitPct}%)` : `inset(${splitPct}% 0 0 0)` }}>
        <CinemaBackdrop img={img2} zoom="out" len={60} dim={0.32} />
        <div style={{
          position: "absolute", bottom: wide ? 180 : 520, right: wide ? 70 : 64,
          padding: "12px 26px", borderRadius: 99, background: RED,
          fontFamily: SANS, fontWeight: 800, fontSize: 28, color: "#FFF", boxShadow: `0 0 30px ${RED}`,
        }}>{d.rightLabel ?? "THE REALITY"}</div>
      </AbsoluteFill>
      {/* Glowing Divider Blade */}
      <div style={{
        position: "absolute",
        ...(wide
          ? { left: `${splitPct}%`, top: 0, bottom: 0, width: 6, marginLeft: -3 }
          : { top: `${splitPct}%`, left: 0, right: 0, height: 6, marginTop: -3 }),
        background: "#FFF", boxShadow: `0 0 28px ${RED}, 0 0 12px #FFF`,
      }} />
    </AbsoluteFill>
  );
};

/* ---------------- 6. Cinematic Horizontal Timeline Scrub ---------------- */
const TimelineScrub: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const nodes: { time: string; label: string; active?: boolean }[] = d.nodes ?? [];
  const prog = pr(f, 3, 20, E.soft);
  const w = wide ? 1480 : 940;
  return (
    <div style={{ position: "absolute", top: wide ? 420 : 680, left: "50%", width: w, marginLeft: -w / 2 }}>
      <div style={{ position: "relative", height: 10, borderRadius: 99, background: "rgba(255,255,255,0.16)" }}>
        <div style={{ width: `${prog * 100}%`, height: "100%", borderRadius: 99, background: `linear-gradient(90deg, ${CYAN}, ${RED})`, boxShadow: `0 0 24px ${RED}` }} />
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 32, gap: 18 }}>
        {nodes.map((n, i) => {
          const hit = pr(f, 4 + i * 5, 8, E.snap);
          return (
            <div key={i} style={{
              flex: 1, padding: "22px 20px", borderRadius: 20, opacity: hit,
              background: n.active ? "rgba(242,27,63,0.2)" : "rgba(14,17,26,0.88)",
              border: `2px solid ${n.active ? RED : "rgba(255,255,255,0.16)"}`,
              transform: `translateY(${interpolate(hit, [0, 1], [35, 0])}px)`,
            }}>
              <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 22, color: n.active ? RED : CYAN }}>{n.time}</div>
              <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 28 : 24, color: "#FFF", marginTop: 8, lineHeight: 1.2 }}>{n.label}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/* ---------------- 7. Cyber Map Arc Pulse (London -> Hong Kong -> India) ---------------- */
const MapPulse: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const arc = pr(f, 3, 20, E.soft);
  const pulse = (f % 20) / 20;
  const from = d.from ?? "LONDON HQ";
  const mid = d.mid ?? "HONG KONG";
  const to = d.to ?? "INDIA 2026";
  return (
    <div style={{ position: "absolute", top: wide ? 270 : 530, left: "50%", width: wide ? 1300 : 940, marginLeft: wide ? -650 : -470 }}>
      <svg viewBox="0 0 1000 460" style={{ width: "100%", height: wide ? 500 : 540 }}>
        {/* Stylized latitude/longitude radar grid */}
        {[80, 160, 240, 320, 400].map(y => <line key={y} x1="20" y1={y} x2="980" y2={y} stroke="rgba(255,255,255,0.08)" strokeDasharray="8 8" />)}
        {[120, 300, 500, 700, 880].map(x => <line key={x} x1={x} y1="20" x2={x} y2="440" stroke="rgba(255,255,255,0.08)" strokeDasharray="8 8" />)}
        {/* Arc 1: London -> Hong Kong */}
        <path d="M 160 220 Q 480 40, 820 260" fill="none" stroke={CYAN} strokeWidth="6" strokeLinecap="round"
          strokeDasharray="780" strokeDashoffset={780 * (1 - Math.min(1, arc * 1.4))} />
        {/* Arc 2: Hong Kong -> India */}
        <path d="M 820 260 Q 670 390, 520 290" fill="none" stroke={RED} strokeWidth="7" strokeLinecap="round"
          strokeDasharray="420" strokeDashoffset={420 * (1 - Math.max(0, (arc - 0.35) / 0.65))} />
        {/* Nodes */}
        {[
          { x: 160, y: 220, label: from, col: CYAN },
          { x: 820, y: 260, label: mid, col: AMBER },
          { x: 520, y: 290, label: to, col: RED },
        ].map((n, i) => (
          <g key={i}>
            <circle cx={n.x} cy={n.y} r={14 + pulse * 36} fill="none" stroke={n.col} strokeWidth="3" opacity={1 - pulse} />
            <circle cx={n.x} cy={n.y} r="13" fill={n.col} />
            <rect x={n.x - 105} y={n.y + 24} width="210" height="44" rx="10" fill="rgba(5,6,10,0.88)" stroke={n.col} strokeWidth="2" />
            <text x={n.x} y={n.y + 53} textAnchor="middle" fill="#FFF" fontFamily={SANS} fontWeight={800} fontSize="22">{n.label}</text>
          </g>
        ))}
      </svg>
    </div>
  );
};

/* ---------------- 8. Chapter / Part Card (Part-Wise Storytelling!) ---------------- */
const PartCard: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snap);
  const bar = pr(f, 3, 12, E.snap);
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      {/* Huge Ghost Number */}
      <div style={{
        position: "absolute", fontFamily: SANS, fontWeight: 800,
        fontSize: wide ? 460 : 420, color: "rgba(255,255,255,0.06)", letterSpacing: -18,
        transform: `scale(${interpolate(enter, [0, 1], [1.3, 1])})`,
      }}>{d.num ?? "01"}</div>
      <div style={{ textAlign: "center", padding: "0 70px", transform: `scale(${interpolate(enter, [0, 1], [1.18, 1])})`, opacity: enter }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 30 : 32, letterSpacing: 6, color: RED }}>
          {d.kicker ?? "PART 01"}
        </div>
        <div style={{
          fontFamily: SERIF, fontStyle: "italic", fontWeight: 400,
          fontSize: wide ? 116 : 104, color: "#FFF", lineHeight: 1.05, marginTop: 14,
          textShadow: "0 12px 45px rgba(0,0,0,0.9)",
        }}>{d.heading ?? "The Secret Email"}</div>
        <div style={{ width: `${bar * (wide ? 420 : 340)}px`, height: 5, borderRadius: 99, background: RED, margin: "28px auto 0", boxShadow: `0 0 22px ${RED}` }} />
        {d.sub && <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: wide ? 30 : 28, color: "rgba(255,255,255,0.75)", marginTop: 22 }}>{d.sub}</div>}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 9. Documentary Pull-Quote ---------------- */
const QuoteCut: React.FC<{ d: Record<string, any>; wide: boolean }> = ({ d, wide }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 10, E.snap);
  const w = wide ? 1180 : 880;
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      <div style={{
        width: w, padding: "48px 52px", borderLeft: `8px solid ${RED}`,
        background: "rgba(5,6,10,0.78)", borderRadius: "0 26px 26px 0",
        opacity: enter, transform: `translateX(${interpolate(enter, [0, 1], [-55, 0])}px)`,
      }}>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: wide ? 78 : 70, color: "#FFF", lineHeight: 1.15 }}>
          “{d.quote ?? ""}”
        </div>
        {d.by && <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 28, color: AMBER, letterSpacing: 2, marginTop: 26 }}>— {d.by}</div>}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 10. CTA Loop Ending ---------------- */
const CtaLoop: React.FC<{ d: Record<string, any>; handle: string; wide: boolean }> = ({ d, handle, wide }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 10, E.snap);
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      <div style={{
        width: wide ? 1020 : 880, padding: "46px 48px", borderRadius: 34, textAlign: "center",
        background: "rgba(10,12,18,0.9)", border: `2.5px solid ${RED}`,
        boxShadow: `0 30px 90px rgba(0,0,0,0.85), 0 0 45px rgba(242,27,63,0.28)`,
        opacity: enter, transform: `scale(${interpolate(enter, [0, 1], [0.88, 1])})`,
      }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 26, color: GREEN, letterSpacing: 3 }}>{d.badge ?? "FREE SAFETY PLAYBOOK"}</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 60 : 54, color: "#FFF", marginTop: 14, lineHeight: 1.12 }}>{d.heading ?? "Don't Get Fooled Next"}</div>
        <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 28, color: "rgba(255,255,255,0.75)", marginTop: 14 }}>{d.sub ?? handle}</div>
        <div style={{
          display: "inline-block", marginTop: 32, padding: "20px 44px", borderRadius: 999,
          background: RED, color: "#FFF", fontFamily: SANS, fontWeight: 800, fontSize: wide ? 36 : 38,
          boxShadow: `0 16px 40px rgba(242,27,63,0.45)`,
        }}>{d.cta ?? `Follow ${handle}`}</div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Pro Cinema Captions (2-3 words Reel / 5 words Documentary) ---------------- */
const CinemaCaptions: React.FC<{ words: WordTs[]; accentWords: string[]; wide: boolean }> = ({ words, accentWords, wide }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const maxW = wide ? 5 : 2;
  const maxChars = wide ? 34 : 14;

  const chunks: WordTs[][] = [];
  let cur: WordTs[] = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    cur.push(w);
    const next = words[i + 1];
    const len = cur.reduce((a, x) => a + x.text.length, 0);
    if (cur.length >= maxW || len >= maxChars || /[.,!?…—]$/.test(w.text) || !next || (next.start - w.end) > 0.25) {
      chunks.push(cur);
      cur = [];
    }
  }
  const ch = chunks.find(c => t >= c[0].start - 0.04 && t <= c[c.length - 1].end + 0.14);
  if (!ch) return null;
  const p = pr(f, sec(ch[0].start, fps), 4, E.snap);
  return (
    <div style={{
      position: "absolute",
      bottom: wide ? 64 : 310,
      left: 54, right: 54, display: "flex", justifyContent: "center",
    }}>
      <div style={{
        display: "inline-flex", flexWrap: "wrap", justifyContent: "center", gap: wide ? 14 : 16, alignItems: "baseline",
        padding: wide ? "14px 32px" : "16px 34px", borderRadius: 20,
        background: "rgba(5,6,10,0.82)", border: "1px solid rgba(255,255,255,0.12)",
        boxShadow: "0 14px 40px rgba(0,0,0,0.7)",
        transform: `scale(${interpolate(p, [0, 1], [0.9, 1])}) translateY(${interpolate(p, [0, 1], [10, 0])}px)`,
      }}>
        {ch.map((w, i) => {
          const clean = w.text.replace(/[.,!?…—]+$/, "");
          const active = t >= w.start && t <= (ch[i + 1]?.start ?? w.end + 0.2);
          const isAcc = accentWords.some(a => clean.toLowerCase() === a.toLowerCase());
          return (
            <span key={i} style={{
              fontFamily: isAcc ? SERIF : SANS,
              fontStyle: isAcc ? "italic" : "normal",
              fontWeight: isAcc ? 400 : 800,
              fontSize: wide ? (isAcc ? 54 : 44) : (isAcc ? 80 : 66),
              letterSpacing: -1,
              color: isAcc ? (active ? RED : AMBER) : (active ? "#FFFFFF" : "rgba(255,255,255,0.68)"),
            }}>{clean}</span>
          );
        })}
      </div>
    </div>
  );
};

/* ---------------- Single 2-Second Cinema Shot Renderer ---------------- */
const ShotView: React.FC<{ s: CinemaShot; len: number; wide: boolean; handle: string }> = ({ s, len, wide, handle }) => {
  const f = useCurrentFrame();
  const enterSc = interpolate(pr(f, 0, 5, E.snap), [0, 1], [1.055, 1]);
  const exit = pr(f, len - 4, 4, E.exit);
  // Impact camera shake (first 8 frames)
  const shakeAmt = s.shake && f < 9 ? (1 - f / 9) * 11 : 0;
  const sx = shakeAmt * Math.sin(f * 3.7);
  const sy = shakeAmt * Math.cos(f * 4.3);
  const d = s.data ?? {};
  const isSplit = s.type === "split_reveal";
  const bgDim = s.type === "cine_push" ? 0.30 : s.type === "part_card" ? 0.65 : 0.62;
  const bgBlur = s.type === "cine_push" ? 0 : (s.img ? 4 : 0);

  return (
    <AbsoluteFill style={{
      transform: `translate(${sx}px, ${sy}px) scale(${enterSc * (1 + exit * 0.05)})`,
      filter: exit > 0.2 ? `blur(${exit * 5}px)` : undefined,
    }}>
      {!isSplit && <CinemaBackdrop img={s.img} zoom={s.zoom ?? "in"} len={len} dim={bgDim} blur={bgBlur} />}
      {isSplit && <SplitReveal d={d} img={s.img} img2={s.img2} wide={wide} />}

      <FilmOverlay wide={wide} glitch={s.glitch} />

      {/* Top-Left Documentary Chapter Watermark (on 16:9 or when partLabel set) */}
      {s.partLabel && s.type !== "part_card" && (
        <div style={{
          position: "absolute", top: wide ? 44 : 84, left: wide ? 56 : 54,
          display: "flex", alignItems: "center", gap: 12,
          padding: "8px 20px", borderRadius: 99, background: "rgba(5,6,10,0.72)", border: "1px solid rgba(255,255,255,0.16)",
        }}>
          <div style={{ width: 10, height: 10, borderRadius: "50%", background: RED }} />
          <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: wide ? 20 : 22, color: "rgba(255,255,255,0.9)", letterSpacing: 2 }}>{s.partLabel}</span>
        </div>
      )}

      {/* Kicker & Title */}
      {s.kicker && s.type !== "part_card" && (
        <div style={{
          position: "absolute", top: wide ? 58 : 155, left: 0, right: 0, textAlign: "center",
          fontFamily: SANS, fontWeight: 800, fontSize: wide ? 24 : 26, letterSpacing: 3.5, color: AMBER,
          textShadow: "0 4px 16px rgba(0,0,0,0.9)",
        }}>{s.kicker}</div>
      )}
      {s.title && s.type !== "kinetic_slam" && (
        <CinemaTitle tokens={s.title} top={wide ? (s.kicker ? 102 : 70) : (s.kicker ? 205 : 175)} size={wide ? 66 : 74} maxWidth={wide ? 1480 : 940} />
      )}

      {/* Shot-Specific Centerpiece */}
      {s.type === "kinetic_slam" && (
        <CinemaTitle tokens={s.title} top={wide ? 390 : 760} size={wide ? 104 : 98} maxWidth={wide ? 1500 : 940} />
      )}
      {s.type === "headline_highlight" && <HeadlineHighlight d={d} wide={wide} />}
      {s.type === "big_number" && <BigNumber d={d} wide={wide} />}
      {s.type === "evidence_zoom" && <EvidenceZoom d={d} wide={wide} />}
      {s.type === "chat_alert" && <ChatAlert d={d} wide={wide} />}
      {s.type === "timeline_scrub" && <TimelineScrub d={d} wide={wide} />}
      {s.type === "map_pulse" && <MapPulse d={d} wide={wide} />}
      {s.type === "part_card" && <PartCard d={d} wide={wide} />}
      {s.type === "quote_cut" && <QuoteCut d={d} wide={wide} />}
      {s.type === "cta_loop" && <CtaLoop d={d} handle={handle} wide={wide} />}

      {/* Optical cut flash (2-frame crisp light hit) */}
      {s.flash && f < 4 && (
        <AbsoluteFill style={{ backgroundColor: `rgba(255,255,255,${interpolate(f, [0, 3], [0.42, 0])})` }} />
      )}
    </AbsoluteFill>
  );
};

/* ---------------- Main Cinema Composition ---------------- */
export const CinemaEngine: React.FC<CinemaProps> = (p) => {
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const wide = width > height;
  const loopTail = wide ? 0 : 6;

  return (
    <AbsoluteFill style={{ backgroundColor: DARK }}>
      {p.shots.map((s, i) => {
        const from = sec(s.start, fps);
        const rawLen = sec(s.end, fps) - from;
        const len = Math.max(1, rawLen - (!wide && i === p.shots.length - 1 ? loopTail : 0));
        return (
          <Sequence key={i} from={from} durationInFrames={len}>
            <ShotView s={s} len={len} wide={wide} handle={p.handle ?? "@neuralvortex_ai"} />
          </Sequence>
        );
      })}

      {/* Seamless loop back to frame 0 for 9:16 Reels */}
      {!wide && loopTail > 0 && p.shots[0] && (
        <Sequence from={durationInFrames - loopTail} durationInFrames={loopTail}>
          <ShotView s={p.shots[0]} len={loopTail} wide={false} handle={p.handle ?? "@neuralvortex_ai"} />
        </Sequence>
      )}

      {p.showCaptions !== false && (
        <CinemaCaptions words={p.words} accentWords={p.accentWords ?? ["210", "Crore", "Deepfake", "AI", "Fake", "Zero", "LIVE"]} wide={wide} />
      )}

      {/* Mastered Voice + Sub-Bass Tension Drone + Dynamic Thriller Score (with twist silence drop!) */}
      {p.audio && <Audio src={staticFile(p.audio)} />}

      {/* Frame-0 Instant Hook Sound Stack */}
      {(p.hookSfx ?? ["audio/impact_deep.mp3", "audio/glitch.mp3"]).map((f, idx) => (
        <Sequence key={`hk${idx}`} from={0} durationInFrames={55}>
          <Audio src={staticFile(f)} volume={idx === 0 ? 0.58 : 0.36} />
        </Sequence>
      ))}

      {/* Layered Micro-SFX on EVERY 2-second visual cut */}
      {p.shots.map((s, i) => {
        if (i === 0 && !s.sfx) return null;
        const from = Math.max(0, sec(s.start, fps) - 2);
        const sfx1 = s.sfx ?? (s.type === "big_number" ? "audio/bass_hit.mp3" : s.type === "part_card" ? "audio/impact_epic.mp3" : s.type === "headline_highlight" ? "audio/paper.mp3" : "audio/whoosh_fast.mp3");
        return (
          <React.Fragment key={`sfx${i}`}>
            <Sequence from={from} durationInFrames={45}>
              <Audio src={staticFile(sfx1)} volume={s.sfxVol ?? 0.36} />
            </Sequence>
            {s.sfx2 && (
              <Sequence from={from + 6} durationInFrames={45}>
                <Audio src={staticFile(s.sfx2)} volume={0.30} />
              </Sequence>
            )}
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};
