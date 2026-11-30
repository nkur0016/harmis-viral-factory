import React from "react";
import {
  AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { loadFont as loadSans } from "@remotion/google-fonts/PlusJakartaSans";
import { loadFont as loadSerif } from "@remotion/google-fonts/InstrumentSerif";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";

const { fontFamily: SANS } = loadSans("normal", { weights: ["500", "600", "700", "800"], subsets: ["latin"] });
const { fontFamily: SERIF } = loadSerif("italic", { weights: ["400"], subsets: ["latin"] });
const { fontFamily: MONO } = loadMono("normal", { weights: ["500", "600", "700"], subsets: ["latin"] });

const PAPER = "#F2ECE1";
const INK = "#0D1518";
const TEAL = "#073B33";
const GOLD = "#F5B800";
const RED = "#E63946";
const DARK = "#090D12";

/* motionmaxxing measured easing curves (land decelerates, leave accelerates, zero childish bounce) */
const E = {
  softLand: (t: number) => 1 - Math.pow(1 - t, 3.4),
  snapSettle: (t: number) => 1 - Math.pow(1 - t, 5.2),
  accelExit: (t: number) => Math.pow(t, 2.7),
  glide: (t: number) => 1 - Math.pow(1 - t, 1.9),
};
const pr = (f: number, start: number, dur: number, ease = E.softLand) =>
  ease(Math.min(1, Math.max(0, (f - start) / Math.max(1, dur))));
const sec = (s: number, fps: number) => Math.round(s * fps);

export type CapW = { text: string; start: number; end: number };
export type OpusShot = {
  start: number;
  end: number;
  kind:
    | "site_flyover"
    | "price_slice"
    | "comment_macro"
    | "ios_dm_drop"
    | "prompt_darkroom"
    | "code_stream"
    | "site_reveal_3d"
    | "projects_macro"
    | "cf_drag_deploy"
    | "iphone_mobile_3d"
    | "evergreen_payoff"
    | "calm_close";
  data?: Record<string, any>;
};

export type SfxCue = { at: number; file: string; vol?: number; dur?: number };
export type OpusProps = {
  duration: number;
  audio: string;
  words: CapW[];
  shots: OpusShot[];
  sfxCues: SfxCue[];
  handle?: string;
  showCaptions?: boolean;
};

export const opusDefaults: OpusProps = {
  duration: 4,
  audio: "",
  words: [],
  shots: [{ start: 0, end: 4, kind: "site_flyover" }],
  sfxCues: [],
  handle: "@neuralvortex_ai",
  showCaptions: true,
};

/* ---------------- Cohesive Editorial World (Tactile Linen Paper OR Darkroom) ---------------- */
const StudioWorld: React.FC<{ dark?: boolean }> = ({ dark }) => {
  const f = useCurrentFrame();
  if (dark) {
    return (
      <AbsoluteFill style={{ backgroundColor: DARK, overflow: "hidden" }}>
        <div style={{
          position: "absolute", width: 1200, height: 1100, borderRadius: "50%", left: -340, top: -380,
          background: "radial-gradient(circle, rgba(245,184,0,0.12) 0%, transparent 62%)", filter: "blur(60px)",
          transform: `translateX(${f * 0.6}px)`,
        }} />
        <div style={{
          position: "absolute", width: 1100, height: 1100, borderRadius: "50%", right: -380, bottom: -260,
          background: "radial-gradient(circle, rgba(16,185,129,0.12) 0%, transparent 64%)", filter: "blur(60px)",
        }} />
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 42%, transparent 45%, rgba(0,0,0,0.72) 100%)" }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{
      background: "radial-gradient(ellipse 95% 70% at 32% 20%, #FAF7F0 0%, #EFE9DC 56%, #DFD7C6 100%)",
      overflow: "hidden",
    }}>
      <div style={{
        position: "absolute", width: 1200, height: 900, borderRadius: "50%",
        left: -280 + f * 0.5, top: -240,
        background: "radial-gradient(circle, rgba(255,250,235,0.82) 0%, transparent 65%)",
      }} />
      <svg style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity: 0.055, mixBlendMode: "multiply", pointerEvents: "none" }}
        viewBox="0 0 1080 1920" preserveAspectRatio="none">
        <filter id="opGrain"><feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="2" seed="11" /></filter>
        <rect width="100%" height="100%" filter="url(#opGrain)" />
      </svg>
    </AbsoluteFill>
  );
};

/* ---------------- Physical macOS Cursor ---------------- */
const PhysicalCursor: React.FC<{ x: number; y: number; scale?: number; pressed?: boolean; clickAt?: number }> = ({
  x, y, scale = 1, pressed = false, clickAt = -1,
}) => {
  const f = useCurrentFrame();
  const rp = clickAt >= 0 ? pr(f, clickAt, 12, E.softLand) : 0;
  return (
    <div style={{ position: "absolute", left: x, top: y, pointerEvents: "none", zIndex: 40 }}>
      {clickAt >= 0 && f >= clickAt && rp < 0.99 && (
        <div style={{
          position: "absolute", left: -45 * rp, top: -45 * rp, width: 90 * rp, height: 90 * rp,
          borderRadius: "50%", border: `4px solid ${GOLD}`, opacity: (1 - rp) * 0.9,
        }} />
      )}
      <svg width="64" height="64" viewBox="0 0 32 32" style={{
        transform: `scale(${scale * (pressed ? 0.84 : 1)})`, transformOrigin: "4px 4px",
        filter: "drop-shadow(0 12px 18px rgba(0,0,0,0.34))",
      }}>
        <path d="M5 3 L5 25 L11.5 19.2 L16.2 28.5 L19.8 26.7 L15.1 17.5 L23.5 17.5 Z"
          fill="#111827" stroke="#FFFFFF" strokeWidth="2.4" strokeLinejoin="round" />
      </svg>
    </div>
  );
};

/* ---------------- 2.5D PageCam (Real 2x/3K Retina Capture + 3s Mid-Beat Whip Zoom + Literal Proof Badge) ---------------- */
const PageCam: React.FC<{
  src: string;
  rx: number; ry: number; rz?: number;
  scale: number; tx: number; ty: number;
  sweep?: number;
  width?: number;
  proofBadge?: string;
}> = ({ src, rx, ry, rz = 0, scale, tx, ty, sweep = -1, width = 1040, proofBadge }) => {
  const f = useCurrentFrame();
  // Automatic <= 2.8s mid-shot micro-hook camera punch if shot runs > 84 frames (~2.8s)
  const midPunch = f >= 46 ? pr(f, 46, 10, E.snapSettle) : 0;
  const effScale = scale * (1 + midPunch * 0.085);
  const effTy = ty - midPunch * 28;
  return (
    <div style={{
      position: "absolute", inset: 0, display: "flex", justifyContent: "center", alignItems: "center",
      perspective: 1400,
    }}>
      <div style={{
        width, borderRadius: 28, overflow: "hidden", position: "relative",
        background: "#0B0E14",
        boxShadow: "0 55px 120px rgba(13,21,24,0.34), 0 12px 30px rgba(13,21,24,0.18), 0 0 0 1.5px rgba(13,21,24,0.08)",
        transform: `translate3d(${tx}px, ${effTy}px, 0) rotateX(${rx - midPunch * 2.5}deg) rotateY(${ry + midPunch * 3}deg) rotateZ(${rz}deg) scale(${effScale})`,
        transformStyle: "preserve-3d",
      }}>
        <Img src={staticFile(src)} style={{ width: "100%", display: "block" }} />
        {midPunch > 0.05 && (
          <div style={{
            position: "absolute", right: 24, top: 24, zIndex: 15,
            padding: "10px 22px", borderRadius: 99,
            background: GOLD, color: INK,
            boxShadow: "0 14px 32px rgba(0,0,0,0.28)",
            fontFamily: MONO, fontWeight: 700, fontSize: 22,
            opacity: midPunch, transform: `scale(${interpolate(midPunch, [0, 1], [1.22, 1])})`,
          }}>
            {proofBadge ?? "● LIVE VERIFIED"}
          </div>
        )}
        {sweep >= 0 && sweep <= 1 && (
          <div style={{
            position: "absolute", inset: 0, pointerEvents: "none",
            background: "linear-gradient(115deg, transparent 32%, rgba(255,255,255,0.42) 50%, transparent 68%)",
            transform: `translateX(${interpolate(sweep, [0, 1], [-120, 140])}%)`,
          }} />
        )}
      </div>
    </div>
  );
};

/* ---------------- Speech-Rhythmed Display Headline ---------------- */
const BeatHeadline: React.FC<{ top: number; small?: string; big: string; accentWord?: string; dark?: boolean }> = ({
  top, small, big, accentWord, dark,
}) => {
  const f = useCurrentFrame();
  const words = big.split(" ");
  return (
    <div style={{
      position: "absolute", top, left: 52, right: 52, textAlign: "center", zIndex: 25,
    }}>
      {small && (
        <div style={{
          fontFamily: SANS, fontWeight: 700, fontSize: 38, letterSpacing: -0.6,
          color: dark ? "rgba(255,255,255,0.76)" : "rgba(13,21,24,0.68)",
          opacity: pr(f, 0, 8, E.softLand), marginBottom: 8,
        }}>{small}</div>
      )}
      <div style={{ lineHeight: 1.04, letterSpacing: -2.6 }}>
        {words.map((w, i) => {
          const wp = pr(f, 2 + i * 3, 9, E.snapSettle);
          const isAcc = accentWord && w.toLowerCase().includes(accentWord.toLowerCase());
          return (
            <span key={i} style={{
              display: "inline-block", marginRight: 16,
              opacity: Math.min(1, wp * 4),
              transform: `translateY(${interpolate(wp, [0, 1], [34, 0])}px) scale(${interpolate(wp, [0, 1], [1.14, 1])})`,
              fontFamily: isAcc ? SERIF : SANS,
              fontStyle: isAcc ? "italic" : "normal",
              fontWeight: isAcc ? 400 : 800,
              fontSize: isAcc ? 102 : 84,
              color: isAcc ? (dark ? GOLD : TEAL) : (dark ? "#FFFFFF" : INK),
              background: isAcc && !dark ? `linear-gradient(180deg, transparent 58%, ${GOLD} 58%)` : "transparent",
              padding: isAcc ? "0 10px" : 0,
            }}>{w}</span>
          );
        })}
      </div>
    </div>
  );
};

/* ==================== 12 DATA-DRIVEN CHOREOGRAPHED SENIOR-DIRECTOR SHOTS ==================== */

/* 1. PROOF FIRST: 2.5D Macro Flyover of Real Retina Product Capture */
const SiteFlyover: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const p = pr(f, 0, len, E.glide);
  const enter = pr(f, 0, 12, E.snapSettle);
  const exit = pr(f, len - 6, 6, E.accelExit);
  const ty0 = d.tyFrom ?? 290;
  const ty1 = d.tyTo ?? 160;
  return (
    <AbsoluteFill>
      <StudioWorld />
      <PageCam
        src={d.src ?? "opus_site/site_desktop.png"}
        width={d.width ?? 1040}
        rx={interpolate(p, [0, 1], [14, 5])}
        ry={interpolate(p, [0, 1], [-16, 5])}
        rz={interpolate(p, [0, 1], [-2.5, 0.8])}
        scale={interpolate(enter, [0, 1], [d.scaleEnter ?? 1.38, d.scaleSettle ?? 1.18]) * (1 + exit * 0.22)}
        tx={interpolate(p, [0, 1], [d.txFrom ?? 110, d.txTo ?? -70])}
        ty={interpolate(p, [0, 1], [ty0, ty1])}
        sweep={pr(f, 4, 26, E.glide)}
      />
      <div style={{
        position: "absolute", top: 0, left: 0, right: 0, height: 480,
        background: "linear-gradient(180deg, rgba(242,236,225,0.96) 35%, rgba(242,236,225,0) 100%)",
      }} />
      <BeatHeadline
        top={145}
        small={d.small ?? "Ye poori live website"}
        big={d.big ?? "5 minute mein bani"}
        accentWord={d.accent ?? "minute"}
      />
    </AbsoluteFill>
  );
};

/* 2. PRICE SLICE: Hero Cost physically sliced -> ₹0 Forever */
const PriceSlice: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snapSettle);
  const slash = pr(f, 10, 10, E.snapSettle);
  const drop = pr(f, 20, 12, E.snapSettle);
  const glide = pr(f, 0, len, E.glide);
  const exit = pr(f, len - 5, 5, E.accelExit);
  const oldP = d.oldPrice ?? "₹15,000";
  return (
    <AbsoluteFill>
      <StudioWorld />
      <AbsoluteFill style={{
        justifyContent: "center", alignItems: "center", padding: "0 52px",
        transform: `scale(${(1 + exit * 0.14) * interpolate(glide, [0, 1], [0.99, 1.03])})`,
      }}>
        <div style={{
          position: "relative", textAlign: "center",
          opacity: interpolate(drop, [0, 1], [1, 0.28]),
          transform: `translateY(${interpolate(drop, [0, 1], [0, -155])}px) scale(${interpolate(enter, [0, 1], [1.65, 1]) * interpolate(drop, [0, 1], [1, 0.66])})`,
        }}>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: oldP.length > 7 ? 132 : 172, letterSpacing: -6, color: INK, lineHeight: 1 }}>{oldP}</div>
          <svg viewBox="0 0 600 110" style={{ position: "absolute", left: -40, right: -40, top: 34, width: "114%", height: 110 }}>
            <path d="M 15 92 Q 300 45 585 18" fill="none" stroke={RED} strokeWidth="18" strokeLinecap="round"
              strokeDasharray="650" strokeDashoffset={650 * (1 - slash)} />
          </svg>
        </div>
        <div style={{
          position: "absolute", textAlign: "center",
          opacity: drop,
          transform: `translateY(${interpolate(drop, [0, 1], [160, 52])}px) scale(${interpolate(drop, [0, 1], [1.4, 1])})`,
        }}>
          <div style={{
            display: "inline-block", padding: "26px 68px", borderRadius: 34, background: TEAL, color: "#FFFFFF",
            boxShadow: "0 38px 80px rgba(7,59,51,0.34)",
            fontFamily: SANS, fontWeight: 800, fontSize: 168, letterSpacing: -6, lineHeight: 1,
          }}>{d.newPrice ?? "₹0"}</div>
          <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 68, color: INK, marginTop: 22 }}>
            {d.sub ?? "Na coding. Na hosting bill."}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* 3. MACRO COMMENT INPUT: Full-bleed magnified input + physical cursor typing Keyword */
const CommentMacro: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const kw = d.keyword ?? "BUILD";
  const enter = pr(f, 0, 10, E.snapSettle);
  const chars = Math.min(kw.length, Math.max(0, Math.floor((f - 10) / 4)));
  const typed = kw.slice(0, chars);
  const clickF = 34;
  const sent = f >= clickF + 1;
  const cx = interpolate(pr(f, 0, 10, E.softLand), [0, 1], [940, 420])
    + interpolate(pr(f, 26, 8, E.softLand), [0, 1], [0, 430]);
  const cy = interpolate(pr(f, 0, 10, E.softLand), [0, 1], [1360, 960])
    + interpolate(pr(f, 26, 8, E.softLand), [0, 1], [0, -6]);
  const glide = pr(f, 0, len, E.glide);
  return (
    <AbsoluteFill>
      <StudioWorld />
      <BeatHeadline
        top={220}
        small={d.small ?? "Step 1 — bas ek word"}
        big={d.big ?? `Comment karo ${kw}`}
        accentWord={d.accent ?? kw}
      />
      <div style={{
        position: "absolute", top: 840, left: 54, right: 54, height: 220, borderRadius: 110,
        background: "#FFFFFF", border: "3px solid rgba(13,21,24,0.12)",
        boxShadow: "0 45px 100px rgba(13,21,24,0.18)",
        display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 30px 0 46px",
        transform: `perspective(1200px) rotateX(${interpolate(glide, [0, 1], [6, -2])}deg) translateY(${interpolate(glide, [0, 1], [14, -18])}px) scale(${interpolate(enter, [0, 1], [1.22, 1]) * interpolate(glide, [0, 1], [1, 1.035])})`,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 28 }}>
          <div style={{
            width: 116, height: 116, borderRadius: "50%", background: TEAL, color: GOLD,
            display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 800, fontSize: 48,
          }}>NV</div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 72, color: INK, letterSpacing: 2 }}>
            {typed}
            <span style={{ color: GOLD, opacity: f % 10 < 5 ? 1 : 0 }}>|</span>
          </div>
        </div>
        <div style={{
          padding: "32px 54px", borderRadius: 99,
          background: sent ? GOLD : TEAL, color: sent ? INK : "#FFFFFF",
          fontFamily: SANS, fontWeight: 800, fontSize: 38, letterSpacing: 1,
          transform: `scale(${f >= clickF && f <= clickF + 2 ? 0.92 : 1})`,
        }}>{sent ? "Sent ✓" : "Post"}</div>
      </div>
      <PhysicalCursor x={cx} y={cy} scale={interpolate(enter, [0, 1], [2.4, 1.35])} pressed={f >= clickF && f <= clickF + 2} clickAt={clickF} />
    </AbsoluteFill>
  );
};

/* 4. CONSEQUENCE: iOS DM Notification dropping in -> expanding into real 4-Page PDF Card */
const IosDmDrop: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const notif = pr(f, 0, 10, E.snapSettle);
  const doc = pr(f, 14, 13, E.snapSettle);
  const hl = pr(f, 24, 14, E.softLand);
  return (
    <AbsoluteFill>
      <StudioWorld />
      <div style={{
        position: "absolute", top: 150, left: 60, right: 60, padding: "28px 32px", borderRadius: 36,
        background: "rgba(255,255,255,0.92)", border: "1.5px solid rgba(13,21,24,0.08)",
        boxShadow: "0 30px 70px rgba(13,21,24,0.16)",
        display: "flex", alignItems: "center", gap: 24,
        transform: `translateY(${interpolate(notif, [0, 1], [-180, 0])}px)`,
      }}>
        <div style={{
          width: 82, height: 82, borderRadius: 22, background: TEAL, color: GOLD, flexShrink: 0,
          display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 800, fontSize: 34,
        }}>NV</div>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontFamily: SANS, fontWeight: 800, fontSize: 28, color: INK }}>
            <span>@neuralvortex_ai</span>
            <span style={{ color: "#64748B", fontWeight: 600 }}>now</span>
          </div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 28, color: "#334155", marginTop: 4 }}>
            {d.notifText ?? "Sent Free AI Website Master Prompt Kit.pdf"}
          </div>
        </div>
      </div>

      <div style={{
        position: "absolute", top: 410, left: 68, right: 68, borderRadius: 34,
        background: "#FFFFFF", padding: "48px 50px",
        border: "1.5px solid rgba(13,21,24,0.10)",
        boxShadow: "0 50px 110px rgba(13,21,24,0.22)",
        opacity: doc,
        transform: `perspective(1200px) rotateY(${interpolate(pr(f, 0, len, E.glide), [0, 1], [-5, 4])}deg) translateY(${interpolate(doc, [0, 1], [180, 0]) + interpolate(pr(f, 0, len, E.glide), [0, 1], [0, -24])}px) rotate(${interpolate(doc, [0, 1], [3, -1])}deg) scale(${interpolate(pr(f, 0, len, E.glide), [0, 1], [0.99, 1.035])})`,
      }}>
        <div style={{ fontFamily: MONO, fontWeight: 700, fontSize: 24, color: TEAL, letterSpacing: 1.5 }}>
          {d.kicker ?? "PAGE 01 · MASTER WEBSITE PROMPT"}
        </div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 50, color: INK, marginTop: 14, lineHeight: 1.12 }}>
          {d.title ?? "Copy-Paste Into Free Gemini or Claude"}
        </div>
        <div style={{
          marginTop: 28, padding: "28px 30px", borderRadius: 22, background: "#F6F3EC",
          fontFamily: MONO, fontSize: 27, lineHeight: 1.55, color: "#1E293B", position: "relative",
        }}>
          {d.quotePre ?? "“Build a single "}
          <span style={{
            background: `linear-gradient(90deg, ${GOLD} ${hl * 100}%, transparent ${hl * 100}%)`,
            padding: "2px 8px", borderRadius: 6, fontWeight: 700,
          }}>{d.quoteHi ?? "index.html"}</span>
          {d.quotePost ?? " portfolio website for [YOUR NAME]. Apple editorial light theme, responsive mobile grid, zero external tools.”"}
        </div>
        <div style={{ marginTop: 28, display: "flex", gap: 16 }}>
          <span style={{ padding: "12px 24px", borderRadius: 99, background: TEAL, color: "#FFF", fontFamily: SANS, fontWeight: 800, fontSize: 24 }}>
            {d.badge1 ?? "✓ 4-Page PDF Kit"}
          </span>
          <span style={{ padding: "12px 24px", borderRadius: 99, background: "#FEF3C7", color: "#92400E", fontFamily: SANS, fontWeight: 800, fontSize: 24 }}>
            {d.badge2 ?? "₹0 Free Forever"}
          </span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* 5. DARKROOM PROMPT / INSTALL WINDOW */
const PromptDarkroom: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snapSettle);
  const full = d.promptText ?? "Build a crisp editorial portfolio for Aarav Mehta — Product Engineer, Bengaluru. Single index.html, mobile-first.";
  const typed = full.slice(0, Math.min(full.length, Math.max(0, Math.floor((f - 4) * 3.1))));
  const enterF = Math.max(24, len - 12);
  const pressed = f >= enterF && f <= enterF + 2;
  return (
    <AbsoluteFill>
      <StudioWorld dark />
      <BeatHeadline
        top={180}
        small={d.small ?? "Step 2 — free Gemini ya Claude"}
        big={d.big ?? "Bas prompt paste karo"}
        accentWord={d.accent ?? "prompt"}
        dark
      />
      <div style={{
        position: "absolute", top: 610, left: 48, right: 48, borderRadius: 34,
        background: "linear-gradient(160deg, #161C26, #0E121A)",
        border: "1.5px solid rgba(255,255,255,0.14)",
        boxShadow: "0 55px 120px rgba(0,0,0,0.75)",
        padding: "38px 42px",
        transform: `perspective(1200px) rotateX(${interpolate(enter, [0, 1], [14, 3])}deg) scale(${interpolate(enter, [0, 1], [1.14, 1])})`,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 28 }}>
          <div style={{ width: 16, height: 16, borderRadius: "50%", background: "#FF5F57" }} />
          <div style={{ width: 16, height: 16, borderRadius: "50%", background: "#FEBC2E" }} />
          <div style={{ width: 16, height: 16, borderRadius: "50%", background: "#28C840" }} />
          <span style={{ marginLeft: 12, fontFamily: MONO, fontSize: 24, color: "rgba(255,255,255,0.55)" }}>
            {d.urlBar ?? "gemini.google.com / claude.ai"}
          </span>
        </div>
        <div style={{ fontFamily: MONO, fontSize: 34, lineHeight: 1.5, color: "#FFFFFF", minHeight: 280 }}>
          {typed}
          <span style={{ color: GOLD, opacity: f % 8 < 4 ? 1 : 0 }}> ▌</span>
        </div>
        <div style={{ marginTop: 28, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontFamily: SANS, fontWeight: 600, fontSize: 26, color: "rgba(255,255,255,0.55)" }}>
            {d.footerLeft ?? "Free Tier · Zero API Cost"}
          </span>
          <div style={{
            padding: "18px 42px", borderRadius: 99,
            background: f >= enterF ? "#22C55E" : GOLD, color: DARK,
            fontFamily: SANS, fontWeight: 800, fontSize: 30,
            transform: `scale(${pressed ? 0.91 : 1})`,
          }}>{f >= enterF ? (d.btnDone ?? "Generating...") : (d.btnIdle ?? "Run Prompt ↵")}</div>
        </div>
      </div>
      <PhysicalCursor x={825} y={1085} scale={1.3} pressed={pressed} clickAt={enterF} />
    </AbsoluteFill>
  );
};

/* 6. LIVE CODE / LOCAL API STREAMING -> OPTICAL LIGHT WIPE */
const CodeStream: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const scrollY = interpolate(f, [0, len], [0, -280]);
  const exit = pr(f, len - 8, 8, E.accelExit);
  const lines: string[] = d.lines ?? [
    '<section class="hero">',
    '  <div class="avail">Available · Bengaluru</div>',
    '  <h1>Building <em>fast</em> AI products.</h1>',
    '  <p class="lead">Full-stack engineer & UI designer</p>',
    '  <div class="stat-card" style="background:#083B33">',
    '    <span class="k">SHIPPED IN 2026</span>',
    '    <div class="v">14 Apps · ₹0/mo Hosting</div>',
    '  </div>',
    '  <div class="projects-grid">',
    '    <card title="PulsePay Tracker" tag="FINTECH" />',
    '    <card title="KalaNote AI" tag="AI STUDIO" />',
    '    <card title="ChaiUI Kit" tag="DESIGN SYSTEM" />',
    '  </div>',
    '</section>',
  ];
  return (
    <AbsoluteFill>
      <StudioWorld dark />
      <div style={{
        position: "absolute", inset: "140px 44px 300px", borderRadius: 34, overflow: "hidden",
        background: "#0D131D", border: "1.5px solid rgba(255,255,255,0.12)",
        padding: "46px 42px",
        transform: `perspective(1200px) rotateX(6deg) rotateY(-5deg) scale(${1 + exit * 0.2})`,
      }}>
        <div style={{ transform: `translateY(${scrollY}px)` }}>
          {lines.map((ln, i) => {
            const p = pr(f, i * 2, 6, E.snapSettle);
            const isGold = ln.includes("<h1>") || ln.includes("₹0") || ln.includes("3900") || ln.includes("646") || ln.includes("OK");
            const isCyan = ln.includes("class=") || ln.includes("POST") || ln.includes("model") || ln.includes("voice");
            return (
              <div key={i} style={{
                fontFamily: MONO, fontSize: 30, lineHeight: 1.85, whiteSpace: "nowrap",
                opacity: p, transform: `translateX(${interpolate(p, [0, 1], [32, 0])}px)`,
                color: isGold ? GOLD : isCyan ? "#67E8F9" : "#E2E8F0",
              }}>{ln}</div>
            );
          })}
        </div>
      </div>
      {exit > 0.1 && (
        <AbsoluteFill style={{ backgroundColor: `rgba(250,247,240,${exit * 0.92})` }} />
      )}
    </AbsoluteFill>
  );
};

/* 7. HERO MOMENT: REAL Retina Product Emerging in 3D */
const SiteReveal3d: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 13, E.snapSettle);
  const glide = pr(f, 0, len, E.glide);
  return (
    <AbsoluteFill>
      <StudioWorld />
      <PageCam
        src={d.src ?? "opus_site/site_desktop.png"}
        width={d.width ?? 1040}
        rx={interpolate(enter, [0, 1], [18, 4])}
        ry={interpolate(glide, [0, 1], [-8, 6])}
        scale={interpolate(enter, [0, 1], [0.84, d.scale ?? 1.06])}
        tx={interpolate(glide, [0, 1], [24, -24])}
        ty={interpolate(glide, [0, 1], [d.tyFrom ?? 200, d.tyTo ?? 60])}
        sweep={pr(f, 2, 24, E.glide)}
      />
      <div style={{
        position: "absolute", top: 0, left: 0, right: 0, height: 390,
        background: "linear-gradient(180deg, rgba(242,236,225,0.95) 28%, rgba(242,236,225,0) 100%)",
      }} />
      <BeatHeadline
        top={130}
        small={d.small}
        big={d.big ?? "Agency-level site ready"}
        accentWord={d.accent ?? "Agency-level"}
      />
    </AbsoluteFill>
  );
};

/* 8. MACRO PUSH: Zoom Tightly Onto Key Feature / Cards */
const ProjectsMacro: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const glide = pr(f, 0, len, E.glide);
  return (
    <AbsoluteFill>
      <StudioWorld />
      <PageCam
        src={d.src ?? "opus_site/site_desktop.png"}
        width={d.width ?? 1040}
        rx={interpolate(glide, [0, 1], [5, 11])}
        ry={interpolate(glide, [0, 1], [10, -10])}
        scale={interpolate(glide, [0, 1], [d.scaleFrom ?? 1.28, d.scaleTo ?? 1.44])}
        tx={interpolate(glide, [0, 1], [d.txFrom ?? -90, d.txTo ?? 90])}
        ty={interpolate(glide, [0, 1], [d.tyFrom ?? -220, d.tyTo ?? -340])}
        sweep={pr(f, 6, 22, E.glide)}
      />
      {d.big && (
        <>
          <div style={{
            position: "absolute", top: 0, left: 0, right: 0, height: 380,
            background: "linear-gradient(180deg, rgba(242,236,225,0.96) 30%, rgba(242,236,225,0) 100%)",
          }} />
          <BeatHeadline top={120} small={d.small} big={d.big} accentWord={d.accent} />
        </>
      )}
    </AbsoluteFill>
  );
};

/* 9. PHYSICAL FILE DRAG & DROP ON REAL UI */
const CfDragDeploy: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 10, E.snapSettle);
  const drag = pr(f, 8, 18, E.softLand);
  const dropped = f >= 27;
  const fx = interpolate(drag, [0, 1], [140, 610]);
  const fy = interpolate(drag, [0, 1], [1320, 940]);
  return (
    <AbsoluteFill>
      <StudioWorld />
      <BeatHeadline
        top={145}
        small={d.small ?? "Step 3 — Cloudflare Pages"}
        big={d.big ?? "Drag & drop. LIVE!"}
        accentWord={d.accent ?? "LIVE!"}
      />
      <PageCam
        src={d.src ?? "opus_site/cf_deploy.png"}
        width={d.width ?? 1040}
        rx={interpolate(enter, [0, 1], [14, 4])}
        ry={interpolate(enter, [0, 1], [-10, -2])}
        scale={interpolate(enter, [0, 1], [1.14, 1.02])}
        tx={0}
        ty={120}
        sweep={dropped ? pr(f, 27, 16, E.glide) : -1}
      />
      {!dropped && (
        <div style={{
          position: "absolute", left: fx, top: fy, zIndex: 35,
          padding: "22px 34px", borderRadius: 20, background: TEAL, color: "#FFFFFF",
          border: `3px solid ${GOLD}`, boxShadow: "0 26px 55px rgba(0,0,0,0.34)",
          fontFamily: MONO, fontWeight: 700, fontSize: 30, transform: "rotate(-4deg)",
        }}>{d.fileLabel ?? "📄 index.html"}</div>
      )}
      <PhysicalCursor x={fx + 140} y={fy + 45} scale={1.3} pressed={!dropped && f >= 8} clickAt={27} />
    </AbsoluteFill>
  );
};

/* 10. 3D-TILTED IPHONE OR WIDE DESKTOP PROOF SHOWCASE */
const IphoneMobile3d: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 12, E.snapSettle);
  const glide = pr(f, 0, len, E.glide);
  if (d.wideSrc) {
    return (
      <AbsoluteFill>
        <StudioWorld />
        <PageCam
          src={d.wideSrc}
          width={d.width ?? 1260}
          rx={interpolate(enter, [0, 1], [14, 5])}
          ry={interpolate(glide, [0, 1], [-10, 8])}
          scale={interpolate(glide, [0, 1], [1.06, 1.24])}
          tx={interpolate(glide, [0, 1], [-40, 40])}
          ty={interpolate(glide, [0, 1], [120, 30])}
          sweep={pr(f, 4, 24, E.glide)}
        />
        <div style={{
          position: "absolute", top: 0, left: 0, right: 0, height: 420,
          background: "linear-gradient(180deg, rgba(242,236,225,0.96) 35%, rgba(242,236,225,0) 100%)",
        }} />
        <BeatHeadline
          top={130}
          small={d.small ?? "18 Local Engines"}
          big={d.big ?? "Commercial OK badges"}
          accentWord={d.accent ?? "Commercial"}
        />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill>
      <StudioWorld />
      <BeatHeadline
        top={130}
        small={d.small ?? "Har screen par makkhan"}
        big={d.big ?? "₹0 hosting forever"}
        accentWord={d.accent ?? "forever"}
      />
      <div style={{
        position: "absolute", top: 430, left: 0, right: 0, bottom: 210,
        display: "flex", justifyContent: "center", alignItems: "center", perspective: 1400,
      }}>
        <div style={{
          width: 560, height: 1120, borderRadius: 74, padding: 18,
          background: "linear-gradient(145deg, #2B303A, #0E1117)",
          boxShadow: "0 55px 120px rgba(13,21,24,0.36), inset 0 0 0 2.5px rgba(255,255,255,0.22)",
          transform: `rotateX(${interpolate(enter, [0, 1], [16, 4])}deg) rotateY(${interpolate(glide, [0, 1], [-14, 10])}deg) scale(${interpolate(enter, [0, 1], [1.18, 1])})`,
        }}>
          <div style={{ width: "100%", height: "100%", borderRadius: 58, overflow: "hidden", position: "relative", background: "#F6F3EC" }}>
            <Img src={staticFile(d.mobileSrc ?? "opus_site/site_mobile.png")} style={{
              width: "100%", display: "block",
              transform: `translateY(${interpolate(glide, [0, 1], [0, -140])}px)`,
            }} />
            <div style={{ position: "absolute", top: 16, left: "50%", marginLeft: -68, width: 136, height: 34, borderRadius: 20, background: "#000" }} />
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* 11. EVERGREEN PAYOFF: 3 Real Use Cases Snapping at Speech Rhythm */
const EvergreenPayoff: React.FC<{ len: number; d: Record<string, any> }> = ({ len, d }) => {
  const f = useCurrentFrame();
  const glide = pr(f, 0, len, E.glide);
  const rows: Array<{ label: string; tag: string }> = d.rows ?? [
    { label: "College Placement Portfolio", tag: "STAND OUT" },
    { label: "Freelance Client Landing Page", tag: "EARN ₹5K–₹15K" },
    { label: "Live Startup / Resume Link", tag: "NEVER EXPIRES" },
  ];
  return (
    <AbsoluteFill>
      <StudioWorld />
      <BeatHeadline
        top={230}
        small={d.small ?? "Ye skill kabhi expire nahi hogi"}
        big={d.big ?? "Apna live link banao"}
        accentWord={d.accent ?? "live"}
      />
      <div style={{
        position: "absolute", top: 680, left: 68, right: 68, display: "flex", flexDirection: "column", gap: 30,
        transform: `perspective(1200px) rotateX(${interpolate(glide, [0, 1], [6, -2])}deg) translateY(${interpolate(glide, [0, 1], [16, -24])}px) scale(${interpolate(glide, [0, 1], [0.99, 1.035])})`,
      }}>
        {rows.map((r, i) => {
          const p = pr(f, 3 + i * 7, 10, E.snapSettle);
          return (
            <div key={i} style={{
              padding: "38px 42px", borderRadius: 30, background: i === 2 ? TEAL : "#FFFFFF",
              border: "1.5px solid rgba(13,21,24,0.08)",
              boxShadow: "0 26px 65px rgba(13,21,24,0.12)",
              display: "flex", justifyContent: "space-between", alignItems: "center",
              opacity: p, transform: `translateY(${interpolate(p, [0, 1], [55, 0])}px)`,
            }}>
              <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 38, color: i === 2 ? "#FFFFFF" : INK }}>{r.label}</span>
              <span style={{
                padding: "10px 20px", borderRadius: 99, background: GOLD, color: INK,
                fontFamily: SANS, fontWeight: 800, fontSize: 22, flexShrink: 0,
              }}>{r.tag}</span>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* 12. CALM CONFIDENT CLOSE (motionmaxxing Gate G3: short, smaller, clean!) */
const CalmClose: React.FC<{ len: number; handle: string; d: Record<string, any> }> = ({ len, handle, d }) => {
  const f = useCurrentFrame();
  const p = pr(f, 0, 10, E.snapSettle);
  const glide = pr(f, 0, len, E.glide);
  const kw = d.keyword ?? "BUILD";
  return (
    <AbsoluteFill>
      <StudioWorld />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: "0 72px" }}>
        <div style={{
          width: "100%", padding: "56px 52px", borderRadius: 40, background: TEAL, color: "#FFFFFF",
          boxShadow: "0 45px 100px rgba(7,59,51,0.34)", textAlign: "center",
          opacity: p, transform: `perspective(1200px) rotateX(${interpolate(glide, [0, 1], [6, -1])}deg) scale(${interpolate(p, [0, 1], [1.08, 1]) * interpolate(glide, [0, 1], [0.99, 1.03])})`,
        }}>
          <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 82, color: GOLD, lineHeight: 1.05 }}>
            Comment “{kw}”
          </div>
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 35, color: "rgba(255,255,255,0.88)", marginTop: 18 }}>
            {d.sub ?? "Master Prompt + 1-Click Deploy PDF seedha DM mein"}
          </div>
          <div style={{
            display: "inline-block", marginTop: 34, padding: "16px 36px", borderRadius: 99,
            background: "rgba(255,255,255,0.12)", border: "1.5px solid rgba(255,255,255,0.22)",
            fontFamily: SANS, fontWeight: 800, fontSize: 30, color: "#FFFFFF",
          }}>Follow {handle}</div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* ---------------- Clean Speech-Synced Micro Captions ---------------- */
const OpusCaptions: React.FC<{ words: CapW[]; shots: OpusShot[] }> = ({ words, shots }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const curShot = shots.find(s => t >= s.start && t < s.end);
  const dark = curShot?.kind === "prompt_darkroom" || curShot?.kind === "code_stream";

  const chunks: CapW[][] = [];
  let cur: CapW[] = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    cur.push(w);
    const next = words[i + 1];
    const len = cur.reduce((a, x) => a + x.text.length, 0);
    if (cur.length >= 2 || len >= 14 || /[.,!?—]$/.test(w.text) || !next || (next.start - w.end) > 0.25) {
      chunks.push(cur); cur = [];
    }
  }
  const ch = chunks.find(c => t >= c[0].start - 0.04 && t <= c[c.length - 1].end + 0.14);
  if (!ch) return null;
  const p = pr(f, sec(ch[0].start, fps), 4, E.snapSettle);
  return (
    <div style={{ position: "absolute", bottom: 215, left: 60, right: 60, display: "flex", justifyContent: "center", zIndex: 50 }}>
      <div style={{
        display: "inline-flex", gap: 14, alignItems: "baseline", padding: "14px 30px", borderRadius: 22,
        background: dark ? "rgba(13,19,29,0.86)" : "rgba(13,21,24,0.88)",
        boxShadow: "0 14px 36px rgba(0,0,0,0.28)",
        transform: `scale(${interpolate(p, [0, 1], [0.92, 1])})`,
      }}>
        {ch.map((w, i) => {
          const clean = w.text.replace(/[.,!?—]+$/, "");
          const active = t >= w.start && t <= (ch[i + 1]?.start ?? w.end + 0.2);
          return (
            <span key={i} style={{
              fontFamily: SANS, fontWeight: 800, fontSize: 56, letterSpacing: -1,
              color: active ? GOLD : "#FFFFFF",
            }}>{clean}</span>
          );
        })}
      </div>
    </div>
  );
};

/* ---------------- Main OpusDirector Film ---------------- */
export const OpusDirector: React.FC<OpusProps> = (p) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: PAPER }}>
      {p.shots.map((s, i) => {
        const from = sec(s.start, fps);
        const len = Math.max(1, sec(s.end, fps) - from);
        const d = s.data ?? {};
        return (
          <Sequence key={i} from={from} durationInFrames={len}>
            {s.kind === "site_flyover" && <SiteFlyover len={len} d={d} />}
            {s.kind === "price_slice" && <PriceSlice len={len} d={d} />}
            {s.kind === "comment_macro" && <CommentMacro len={len} d={d} />}
            {s.kind === "ios_dm_drop" && <IosDmDrop len={len} d={d} />}
            {s.kind === "prompt_darkroom" && <PromptDarkroom len={len} d={d} />}
            {s.kind === "code_stream" && <CodeStream len={len} d={d} />}
            {s.kind === "site_reveal_3d" && <SiteReveal3d len={len} d={d} />}
            {s.kind === "projects_macro" && <ProjectsMacro len={len} d={d} />}
            {s.kind === "cf_drag_deploy" && <CfDragDeploy len={len} d={d} />}
            {s.kind === "iphone_mobile_3d" && <IphoneMobile3d len={len} d={d} />}
            {s.kind === "evergreen_payoff" && <EvergreenPayoff len={len} d={d} />}
            {s.kind === "calm_close" && <CalmClose len={len} handle={p.handle ?? "@neuralvortex_ai"} d={d} />}
          </Sequence>
        );
      })}

      {p.showCaptions !== false && <OpusCaptions words={p.words} shots={p.shots} />}

      {p.audio && <Audio src={staticFile(p.audio)} />}

      {p.sfxCues.map((c, i) => (
        <Sequence key={`fx${i}`} from={Math.max(0, sec(c.at, fps))} durationInFrames={sec(c.dur ?? 1.4, fps)}>
          <Audio src={staticFile(c.file)} volume={c.vol ?? 0.36} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
