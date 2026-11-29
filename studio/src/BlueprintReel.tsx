import React from "react";
import {
  AbsoluteFill, Audio, Sequence, interpolate, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { loadFont as loadSans } from "@remotion/google-fonts/PlusJakartaSans";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";

const { fontFamily: SANS } = loadSans("normal", { weights: ["600", "700", "800"], subsets: ["latin"] });
const { fontFamily: MONO } = loadMono("normal", { weights: ["600", "700"], subsets: ["latin"] });

type ThemeId = "forest" | "cobalt" | "indigo" | "crimson" | "teal";
const PALETTES: Record<ThemeId, { ink: string; accent: string; glow: string; bg: string; danger: string }> = {
  forest:  { ink: "#06362F", accent: "#F5B800", glow: "rgba(245,184,0,0.22)",   bg: "#FAFBFD", danger: "#E63946" },
  cobalt:  { ink: "#0B2545", accent: "#FF9F1C", glow: "rgba(255,159,28,0.22)",  bg: "#FAFBFD", danger: "#E63946" },
  indigo:  { ink: "#1E1B4B", accent: "#10B981", glow: "rgba(16,185,129,0.20)",  bg: "#FAFBFD", danger: "#EF4444" },
  crimson: { ink: "#111827", accent: "#F5B800", glow: "rgba(239,68,68,0.16)",   bg: "#FAFBFD", danger: "#EF4444" },
  teal:    { ink: "#0D3B46", accent: "#FF6B35", glow: "rgba(255,107,53,0.20)",  bg: "#FAFBFD", danger: "#E63946" },
};

const E = {
  snap: (t: number) => 1 - Math.pow(1 - t, 5.2),
  soft: (t: number) => 1 - Math.pow(1 - t, 3.0),
  pop: (t: number) => {
    if (t <= 0) return 0;
    if (t >= 1) return 1;
    const c4 = (2 * Math.PI) / 3;
    return Math.pow(2, -9 * t) * Math.sin((t * 10 - 0.75) * c4) + 1;
  },
  exit: (t: number) => Math.pow(t, 2.5),
};
const pr = (f: number, start: number, dur: number, ease = E.snap) =>
  ease(Math.min(1, Math.max(0, (f - start) / Math.max(1, dur))));
const sec = (s: number, fps: number) => Math.round(s * fps);

export type LineSpec = {
  t: string;
  style?: "bold" | "highlight" | "outline" | "underline" | "pill" | "eyebrow";
};

export type BpBeat = {
  start: number;
  end: number;
  phase: 0 | 1 | 2; // 0=INTRO, 1=STEPS, 2=START
  pill?: string;
  watermark?: string;
  lines: LineSpec[];
  visual: {
    type:
      | "hero_badge"
      | "pain_clock"
      | "big_step_num"
      | "comment_box"
      | "download_card"
      | "terminal_code"
      | "browser_live"
      | "checklist_auto"
      | "cost_slash"
      | "dm_popup";
    [k: string]: any;
  };
  sfx?: string;
  sfxEvents?: { at: number; file: string; vol?: number }[];
};

export type BlueprintProps = {
  duration: number;
  audio: string;
  theme?: ThemeId;
  phases?: [string, string, string];
  beats: BpBeat[];
  handle?: string;
};

export const blueprintDefaults: BlueprintProps = {
  duration: 4,
  audio: "",
  theme: "forest",
  phases: ["INTRO", "STEPS", "START"],
  handle: "@neuralvortex_ai",
  beats: [{
    start: 0, end: 4, phase: 0, watermark: "AI",
    lines: [{ t: "FREE AI SE", style: "eyebrow" }, { t: "WEBSITE", style: "highlight" }, { t: "KAISE BANAYE ?", style: "underline" }],
    visual: { type: "hero_badge", icon: "spark" },
  }],
};

/* ---------------- Light Apple-Keynote Canvas + Warm Ambient Corner Glow ---------------- */
const LightCanvas: React.FC<{ pal: typeof PALETTES.forest; watermark?: string }> = ({ pal, watermark }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ backgroundColor: pal.bg, overflow: "hidden" }}>
      {/* Soft perimeter shading just like the 52K viral reference */}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(15,23,42,0.08) 100%)" }} />
      {/* Persistent warm ambient glow upper-right */}
      <div style={{
        position: "absolute", width: 880, height: 880, borderRadius: "50%", right: -260, top: -120 + Math.sin(f / 32) * 24,
        background: `radial-gradient(circle, ${pal.glow} 0%, transparent 65%)`, filter: "blur(36px)",
      }} />
      {/* Subtle lower-left balance glow */}
      <div style={{
        position: "absolute", width: 650, height: 650, borderRadius: "50%", left: -240, bottom: 120,
        background: "radial-gradient(circle, rgba(6,54,47,0.05) 0%, transparent 65%)", filter: "blur(40px)",
      }} />
      {/* Giant faint background watermark */}
      {watermark && (
        <div style={{
          position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center",
          fontFamily: SANS, fontWeight: 800, fontSize: 380, letterSpacing: -14,
          color: pal.ink, opacity: 0.045, userSelect: "none",
          transform: `translateY(${Math.sin(f / 40) * 8}px)`,
        }}>{watermark}</div>
      )}
    </AbsoluteFill>
  );
};

/* ---------------- Kinetic Bold / Highlight / Outlined Typography ---------------- */
const KineticLines: React.FC<{ lines: LineSpec[]; pill?: string; pal: typeof PALETTES.forest; wide: boolean }> = ({
  lines, pill, pal, wide,
}) => {
  const f = useCurrentFrame();
  const baseSize = wide ? 76 : 86;
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: wide ? "flex-start" : "center", gap: wide ? 14 : 16 }}>
      {pill && (
        <div style={{
          padding: "10px 26px", borderRadius: 99, background: pal.ink, color: "#FFFFFF",
          fontFamily: SANS, fontWeight: 800, fontSize: wide ? 24 : 26, letterSpacing: 2.5, textTransform: "uppercase",
          boxShadow: `6px 6px 0 ${pal.accent}`,
          transform: `scale(${pr(f, 0, 8, E.pop)})`,
          marginBottom: 8,
        }}>{pill}</div>
      )}
      {lines.map((ln, i) => {
        const p = pr(f, 2 + i * 3, 9, E.snap);
        const hl = pr(f, 5 + i * 3, 11, E.snap);
        if (ln.style === "eyebrow") {
          return (
            <div key={i} style={{
              fontFamily: SANS, fontWeight: 800, fontSize: wide ? 28 : 34, letterSpacing: 4,
              color: pal.ink, opacity: p * 0.85, textTransform: "uppercase",
              transform: `translateY(${interpolate(p, [0, 1], [18, 0])}px)`,
            }}>{ln.t}</div>
          );
        }
        if (ln.style === "pill") {
          return (
            <div key={i} style={{
              marginTop: 6, padding: "12px 28px", borderRadius: 99,
              border: `3.5px solid ${pal.ink}`, background: "#FFFFFF",
              boxShadow: `6px 6px 0 ${pal.accent}`,
              fontFamily: SANS, fontWeight: 800, fontSize: wide ? 30 : 34, color: pal.ink,
              opacity: p, transform: `scale(${interpolate(p, [0, 1], [0.85, 1])})`,
            }}>{ln.t}</div>
          );
        }
        const isBig = ln.style === "highlight" || ln.style === "outline";
        const fs = isBig ? baseSize * 1.12 : baseSize * 0.88;
        return (
          <div key={i} style={{
            position: "relative", display: "inline-block", lineHeight: 1.02,
            opacity: Math.min(1, p * 4),
            transform: `translateY(${interpolate(p, [0, 1], [30, 0])}px) scale(${interpolate(p, [0, 1], [1.08, 1])})`,
          }}>
            {/* Sliding lower-half vibrant gold highlighter bar */}
            {ln.style === "highlight" && (
              <div style={{
                position: "absolute", left: -12, right: -12, bottom: 2, height: "48%",
                background: pal.accent, borderRadius: 8, zIndex: 0,
                transformOrigin: "left center", transform: `scaleX(${hl})`,
              }} />
            )}
            <span style={{
              position: "relative", zIndex: 1,
              fontFamily: SANS, fontWeight: 800, fontSize: fs, letterSpacing: -2.5,
              textTransform: "uppercase",
              color: ln.style === "outline" ? "transparent" : pal.ink,
              WebkitTextStroke: ln.style === "outline" ? `3.2px ${pal.ink}` : undefined,
              textAlign: wide ? "left" : "center",
            }}>{ln.t}</span>
            {ln.style === "underline" && (
              <div style={{
                height: 8, borderRadius: 99, background: pal.accent, marginTop: 4,
                transformOrigin: "left center", transform: `scaleX(${hl})`,
              }} />
            )}
          </div>
        );
      })}
    </div>
  );
};

/* ---------------- Visual 1: Hero Icon Tile inside Viewfinder Brackets ---------------- */
const HeroBadge: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const pop = pr(f, 2, 12, E.pop);
  const rot = f * 1.6;
  const brk = interpolate(pr(f, 0, 10, E.snap), [0, 1], [26, 0]);
  return (
    <div style={{ position: "relative", width: 340, height: 340, display: "flex", alignItems: "center", justifyContent: "center" }}>
      {/* 4 Viewfinder Brackets */}
      {[
        { top: 0, left: 0, bt: 8, bl: 8, tx: -brk, ty: -brk },
        { top: 0, right: 0, bt: 8, br: 8, tx: brk, ty: -brk },
        { bottom: 0, left: 0, bb: 8, bl: 8, tx: -brk, ty: brk },
        { bottom: 0, right: 0, bb: 8, br: 8, tx: brk, ty: brk },
      ].map((c, i) => (
        <div key={i} style={{
          position: "absolute", width: 52, height: 52, borderRadius: 10,
          top: c.top, bottom: c.bottom, left: c.left, right: c.right,
          borderTop: c.bt ? `${c.bt}px solid ${pal.ink}` : undefined,
          borderBottom: c.bb ? `${c.bb}px solid ${pal.ink}` : undefined,
          borderLeft: c.bl ? `${c.bl}px solid ${pal.ink}` : undefined,
          borderRight: c.br ? `${c.br}px solid ${pal.ink}` : undefined,
          transform: `translate(${c.tx}px, ${c.ty}px)`,
        }} />
      ))}
      {/* Deep-teal rounded tile with hard-edge gold drop shadow */}
      <div style={{
        width: 245, height: 245, borderRadius: 52, background: pal.ink,
        boxShadow: `14px 14px 0 ${pal.accent}`,
        display: "flex", alignItems: "center", justifyContent: "center",
        transform: `scale(${pop})`,
      }}>
        {v.icon === "globe" ? (
          <svg viewBox="0 0 120 120" width="142" height="142">
            <circle cx="60" cy="60" r="44" fill="none" stroke={pal.accent} strokeWidth="7" />
            <ellipse cx="60" cy="60" rx="22" ry="44" fill="none" stroke={pal.accent} strokeWidth="6" />
            <line x1="16" y1="60" x2="104" y2="60" stroke={pal.accent} strokeWidth="6" />
            <line x1="24" y1="38" x2="96" y2="38" stroke={pal.accent} strokeWidth="5" />
            <line x1="24" y1="82" x2="96" y2="82" stroke={pal.accent} strokeWidth="5" />
          </svg>
        ) : (
          /* Starburst / AI Spark */
          <svg viewBox="0 0 120 120" width="146" height="146" style={{ transform: `rotate(${rot}deg)` }}>
            {[0, 45, 90, 135].map(deg => (
              <line key={deg} x1="60" y1="16" x2="60" y2="104" stroke={pal.accent} strokeWidth="11" strokeLinecap="round"
                transform={`rotate(${deg} 60 60)`} />
            ))}
          </svg>
        )}
      </div>
    </div>
  );
};

/* ---------------- Visual 2: Ticking Clock Card + X Stamp (Pain Point) ---------------- */
const PainClock: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snap);
  const xPop = pr(f, 10, 9, E.pop);
  const hand = (f * 14) % 360;
  return (
    <div style={{ position: "relative", transform: `scale(${enter})` }}>
      <div style={{
        width: 340, height: 340, borderRadius: 42, background: "#FFFFFF",
        border: `5px solid ${pal.ink}`, boxShadow: `14px 14px 0 ${pal.accent}`,
        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 22,
      }}>
        <svg viewBox="0 0 140 140" width="175" height="175">
          <circle cx="70" cy="70" r="56" fill="none" stroke={pal.ink} strokeWidth="8" />
          {[0, 90, 180, 270].map(a => (
            <line key={a} x1="70" y1="22" x2="70" y2="30" stroke={pal.ink} strokeWidth="6" strokeLinecap="round" transform={`rotate(${a} 70 70)`} />
          ))}
          <line x1="70" y1="70" x2="70" y2="36" stroke={pal.ink} strokeWidth="8" strokeLinecap="round" transform={`rotate(${hand} 70 70)`} />
          <line x1="70" y1="70" x2="98" y2="70" stroke={pal.accent} strokeWidth="7" strokeLinecap="round" transform={`rotate(${hand * 0.2} 70 70)`} />
          <circle cx="70" cy="70" r="7" fill={pal.ink} />
        </svg>
        <div style={{ width: 210, height: 14, borderRadius: 99, background: "#E5E7EB", overflow: "hidden" }}>
          <div style={{ width: `${Math.min(100, (f * 4) % 105)}%`, height: "100%", background: pal.accent, borderRadius: 99 }} />
        </div>
        {v.label && <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 22, color: pal.ink, letterSpacing: 1 }}>{v.label}</div>}
      </div>
      {/* Circular X Badge popping top-right */}
      <div style={{
        position: "absolute", top: -24, right: -24, width: 92, height: 92, borderRadius: "50%",
        background: pal.ink, border: `5px solid #FFFFFF`, boxShadow: "0 12px 28px rgba(0,0,0,0.22)",
        display: "flex", alignItems: "center", justifyContent: "center",
        fontFamily: SANS, fontWeight: 800, fontSize: 52, color: pal.accent,
        transform: `scale(${xPop})`,
      }}>×</div>
    </div>
  );
};

/* ---------------- Visual 3: Giant Step Number Transition ---------------- */
const BigStepNum: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const pop = pr(f, 2, 11, E.pop);
  const bar = pr(f, 4, 10, E.snap);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 28, transform: `scale(${pop})` }}>
      <div style={{ width: 18, height: 220 * bar, borderRadius: 99, background: pal.accent }} />
      <div style={{
        fontFamily: SANS, fontWeight: 800, fontSize: 290, lineHeight: 0.85, color: pal.ink,
        textShadow: `12px 12px 0 ${pal.accent}`,
      }}>{v.num ?? "3"}</div>
    </div>
  );
};

/* ---------------- Visual 4: Interactive Instagram Comment Bar Typing Keyword ---------------- */
const CommentBox: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const kw: string = v.keyword ?? "BUILD";
  const enter = pr(f, 0, 8, E.snap);
  const chars = Math.min(kw.length, Math.max(0, Math.floor((f - 6) / 3)));
  const typed = kw.slice(0, chars);
  const clicked = f > 6 + kw.length * 3 + 4;
  return (
    <div style={{
      width: 780, padding: "22px 26px", borderRadius: 99, background: "#FFFFFF",
      border: `5px solid ${pal.ink}`, boxShadow: `12px 12px 0 ${pal.accent}`,
      display: "flex", alignItems: "center", justifyContent: "space-between", gap: 20,
      transform: `scale(${enter})`,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
        <div style={{
          width: 68, height: 68, borderRadius: "50%", background: pal.ink, color: pal.accent,
          display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 800, fontSize: 32,
        }}>@</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 44, color: pal.ink, letterSpacing: 2 }}>
          {typed}
          <span style={{ opacity: f % 10 < 5 ? 1 : 0, color: pal.accent }}>|</span>
        </div>
      </div>
      <div style={{
        padding: "18px 40px", borderRadius: 99, background: clicked ? pal.accent : pal.ink,
        color: clicked ? pal.ink : "#FFFFFF",
        fontFamily: SANS, fontWeight: 800, fontSize: 30, letterSpacing: 2,
        transform: `scale(${clicked ? 0.94 : 1})`,
      }}>{clicked ? "SENT ✓" : "POST"}</div>
    </div>
  );
};

/* ---------------- Visual 5: Starter Kit Download Progress Card ---------------- */
const DownloadCard: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snap);
  const prog = pr(f, 5, 22, E.soft);
  const pct = Math.round(prog * 100);
  return (
    <div style={{
      width: 680, padding: "36px 40px", borderRadius: 36, background: "#FFFFFF",
      border: `5px solid ${pal.ink}`, boxShadow: `14px 14px 0 ${pal.accent}`,
      transform: `scale(${enter})`,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 24 }}>
        <div style={{
          width: 96, height: 96, borderRadius: 24, background: pal.ink, color: pal.accent,
          display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 800, fontSize: 44,
        }}>↓</div>
        <div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 36, color: pal.ink }}>{v.title ?? "AI WEBSITE KIT"}</div>
          <div style={{ fontFamily: MONO, fontWeight: 700, fontSize: 22, color: "#64748B", marginTop: 4 }}>{v.meta ?? "STARTER PROMPT + DEPLOY PDF"}</div>
        </div>
      </div>
      <div style={{ marginTop: 30, height: 22, borderRadius: 99, background: "#E5E7EB", overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%", background: pal.accent, borderRadius: 99 }} />
      </div>
      <div style={{ marginTop: 14, display: "flex", justifyContent: "space-between", fontFamily: MONO, fontWeight: 700, fontSize: 22, color: pal.ink }}>
        <span>{pct >= 100 ? "READY TO USE ✓" : "DOWNLOADING..."}</span>
        <span>{pct}%</span>
      </div>
    </div>
  );
};

/* ---------------- Visual 6: Dark-Teal macOS Terminal Typing Prompt/Command ---------------- */
const TerminalCode: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snap);
  const cmd1: string = v.line1 ?? "> Paste prompt in Gemini / Claude";
  const cmd2: string = v.line2 ?? "> Build my live portfolio website";
  const c1 = cmd1.slice(0, Math.min(cmd1.length, Math.max(0, Math.floor((f - 3) * 1.8))));
  const c2Start = 3 + Math.ceil(cmd1.length / 1.8) + 3;
  const c2 = cmd2.slice(0, Math.min(cmd2.length, Math.max(0, Math.floor((f - c2Start) * 1.8))));
  return (
    <div style={{
      width: 780, borderRadius: 30, overflow: "hidden", background: pal.ink,
      border: `5px solid ${pal.ink}`, boxShadow: `14px 14px 0 ${pal.accent}`,
      transform: `scale(${enter})`,
    }}>
      {/* macOS Top Bar */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "18px 26px", background: "rgba(0,0,0,0.28)" }}>
        <div style={{ display: "flex", gap: 10 }}>
          {["#FF5F57", "#FEBC2E", "#28C840"].map(c => <div key={c} style={{ width: 16, height: 16, borderRadius: "50%", background: c }} />)}
        </div>
        <span style={{ fontFamily: MONO, fontWeight: 700, fontSize: 20, color: "rgba(255,255,255,0.7)", letterSpacing: 2 }}>{v.header ?? "AI BUILDER STUDIO"}</span>
      </div>
      {/* Code Body */}
      <div style={{ padding: "32px 34px 40px", fontFamily: MONO, fontWeight: 700, fontSize: 30, lineHeight: 1.55, color: "#FFFFFF", minHeight: 170 }}>
        <div style={{ color: "rgba(255,255,255,0.75)" }}>{c1}</div>
        <div style={{ color: pal.accent, marginTop: 10 }}>
          {c2}
          <span style={{ opacity: f % 10 < 5 ? 1 : 0 }}> ▌</span>
        </div>
      </div>
    </div>
  );
};

/* ---------------- Visual 7: Live Assembling Website Browser Window ---------------- */
const BrowserLive: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 9, E.snap);
  const b1 = pr(f, 5, 9, E.pop);
  const b2 = pr(f, 11, 9, E.pop);
  const b3 = pr(f, 16, 9, E.pop);
  return (
    <div style={{
      width: 780, borderRadius: 32, overflow: "hidden", background: "#FFFFFF",
      border: `5px solid ${pal.ink}`, boxShadow: `14px 14px 0 ${pal.accent}`,
      transform: `scale(${enter})`,
    }}>
      {/* Browser Address Bar */}
      <div style={{ display: "flex", alignItems: "center", gap: 16, padding: "18px 26px", background: pal.ink }}>
        <div style={{ padding: "6px 14px", borderRadius: 99, background: "#22C55E", color: "#052E16", fontFamily: SANS, fontWeight: 800, fontSize: 18 }}>LIVE ●</div>
        <div style={{ flex: 1, padding: "10px 20px", borderRadius: 99, background: "rgba(255,255,255,0.12)", color: "#FFF", fontFamily: MONO, fontSize: 22 }}>
          {v.url ?? "https://yourname.pages.dev"}
        </div>
      </div>
      {/* Assembling Website Skeleton */}
      <div style={{ padding: 30, display: "flex", flexDirection: "column", gap: 18 }}>
        <div style={{
          height: 120, borderRadius: 20, background: pal.ink, padding: 24, display: "flex", alignItems: "center", justifyContent: "space-between",
          transform: `scale(${b1})`,
        }}>
          <div>
            <div style={{ width: 280, height: 22, borderRadius: 8, background: "#FFFFFF" }} />
            <div style={{ width: 190, height: 14, borderRadius: 8, background: pal.accent, marginTop: 14 }} />
          </div>
          <div style={{ padding: "12px 24px", borderRadius: 12, background: pal.accent, color: pal.ink, fontFamily: SANS, fontWeight: 800, fontSize: 22 }}>HIRE ME →</div>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18 }}>
          <div style={{ height: 110, borderRadius: 18, background: "#F1F5F9", border: `3px solid ${pal.ink}`, transform: `scale(${b2})` }} />
          <div style={{ height: 110, borderRadius: 18, background: "#F1F5F9", border: `3px solid ${pal.ink}`, transform: `scale(${b3})` }} />
        </div>
      </div>
    </div>
  );
};

/* ---------------- Visual 8: Sequential 4-Item Auto-Checking Checklist ---------------- */
const ChecklistAuto: React.FC<{ v: Record<string, any>; len: number; pal: typeof PALETTES.forest }> = ({ v, len, pal }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 8, E.snap);
  const items: string[] = v.items ?? ["DESIGN BANAYEGA", "CODE LIKHEGA", "MOBILE READY", "LIVE LINK TAIYAAR"];
  const step = Math.max(8, Math.floor((len - 10) / Math.max(1, items.length)));
  return (
    <div style={{
      width: 760, padding: "28px 34px", borderRadius: 36, background: "#FFFFFF",
      border: `5px solid ${pal.ink}`, boxShadow: `14px 14px 0 ${pal.accent}`,
      display: "flex", flexDirection: "column", gap: 20,
      transform: `scale(${enter})`,
    }}>
      {items.map((txt, i) => {
        const hit = pr(f, 4 + i * step, 9, E.pop);
        const done = f >= 4 + i * step;
        return (
          <div key={i} style={{
            display: "flex", alignItems: "center", gap: 22, padding: "18px 22px", borderRadius: 22,
            background: done ? "#F8FAFC" : "transparent",
            border: done ? `3px solid ${pal.ink}` : "3px solid transparent",
            opacity: done ? 1 : 0.42,
          }}>
            <div style={{
              width: 56, height: 56, borderRadius: "50%", flexShrink: 0,
              background: done ? pal.ink : "#E2E8F0", color: pal.accent,
              display: "flex", alignItems: "center", justifyContent: "center",
              fontFamily: SANS, fontWeight: 800, fontSize: 32,
              transform: `scale(${done ? hit : 0.85})`,
            }}>{done ? "✓" : ""}</div>
            <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 34, color: pal.ink, letterSpacing: -0.5 }}>{txt}</div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------------- Visual 9: Cost Slash Comparison (₹15,000 -> ₹0 FREE) ---------------- */
const CostSlash: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest }> = ({ v, pal }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 8, E.snap);
  const slash = pr(f, 7, 9, E.snap);
  const win = pr(f, 13, 10, E.pop);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 28, transform: `scale(${enter})` }}>
      <div style={{
        padding: "32px 42px", borderRadius: 30, background: "#FFFFFF", border: `4px solid ${pal.ink}`,
        position: "relative", opacity: 0.72,
      }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 22, color: "#64748B" }}>{v.oldLabel ?? "PAID BUILDERS"}</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 58, color: pal.ink, marginTop: 6 }}>{v.oldVal ?? "₹15,000"}</div>
        <div style={{
          position: "absolute", left: 18, right: 18, top: "55%", height: 10, borderRadius: 99,
          background: pal.danger, transform: `rotate(-12deg) scaleX(${slash})`, transformOrigin: "left center",
        }} />
      </div>
      <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 54, color: pal.ink }}>→</div>
      <div style={{
        padding: "34px 48px", borderRadius: 32, background: pal.ink, boxShadow: `12px 12px 0 ${pal.accent}`,
        transform: `scale(${win})`,
      }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 22, color: pal.accent, letterSpacing: 2 }}>{v.newLabel ?? "THIS METHOD"}</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 70, color: "#FFFFFF", marginTop: 4 }}>{v.newVal ?? "₹0 FREE"}</div>
      </div>
    </div>
  );
};

/* ---------------- Visual 10: DM Notification + Comment CTA ---------------- */
const DmPopup: React.FC<{ v: Record<string, any>; pal: typeof PALETTES.forest; handle: string }> = ({ v, pal, handle }) => {
  const f = useCurrentFrame();
  const pop = pr(f, 2, 11, E.pop);
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 28, transform: `scale(${pop})` }}>
      <div style={{
        width: 780, padding: "28px 34px", borderRadius: 32, background: pal.ink,
        boxShadow: `12px 12px 0 ${pal.accent}`, display: "flex", alignItems: "center", gap: 24,
      }}>
        <div style={{
          width: 76, height: 76, borderRadius: 22, background: pal.accent, color: pal.ink, flexShrink: 0,
          display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 800, fontSize: 40,
        }}>📩</div>
        <div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 24, color: pal.accent }}>{handle} · INSTANT DM</div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 34, color: "#FFFFFF", marginTop: 4 }}>{v.title ?? "Free AI Website Kit Sent!"}</div>
        </div>
      </div>
      <CommentBox v={{ keyword: v.keyword ?? "BUILD" }} pal={pal} />
    </div>
  );
};

/* ---------------- Persistent 3-Segment Bottom Progress Bar (INTRO · STEPS · START) ---------------- */
const ChapterProgress: React.FC<{ phases: [string, string, string]; beats: BpBeat[]; pal: typeof PALETTES.forest; wide: boolean }> = ({
  phases, beats, pal, wide,
}) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;

  // Compute time range of each phase (0, 1, 2)
  const fills = [0, 1, 2].map(ph => {
    const grp = beats.filter(b => b.phase === ph);
    if (!grp.length) return 0;
    const s0 = grp[0].start;
    const s1 = grp[grp.length - 1].end;
    if (t <= s0) return 0;
    if (t >= s1) return 1;
    return (t - s0) / Math.max(0.1, s1 - s0);
  });

  return (
    <div style={{
      position: "absolute", bottom: wide ? 46 : 165, left: wide ? 90 : 72, right: wide ? 90 : 72,
      display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 24,
    }}>
      {phases.map((lbl, i) => (
        <div key={i}>
          <div style={{
            fontFamily: SANS, fontWeight: 800, fontSize: wide ? 20 : 22, letterSpacing: 2.5,
            color: fills[i] > 0 ? pal.ink : "rgba(6,54,47,0.35)", marginBottom: 10,
          }}>{lbl}</div>
          <div style={{ height: 10, borderRadius: 99, background: "rgba(6,54,47,0.14)", overflow: "hidden" }}>
            <div style={{ width: `${fills[i] * 100}%`, height: "100%", borderRadius: 99, background: pal.accent }} />
          </div>
        </div>
      ))}
    </div>
  );
};

/* ---------------- Single Beat Renderer ---------------- */
const BeatView: React.FC<{ b: BpBeat; len: number; pal: typeof PALETTES.forest; wide: boolean; handle: string }> = ({
  b, len, pal, wide, handle,
}) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 7, E.snap);
  const exit = pr(f, len - 4, 4, E.exit);
  const v = b.visual;

  const visualEl = (
    <>
      {v.type === "hero_badge" && <HeroBadge v={v} pal={pal} />}
      {v.type === "pain_clock" && <PainClock v={v} pal={pal} />}
      {v.type === "big_step_num" && <BigStepNum v={v} pal={pal} />}
      {v.type === "comment_box" && <CommentBox v={v} pal={pal} />}
      {v.type === "download_card" && <DownloadCard v={v} pal={pal} />}
      {v.type === "terminal_code" && <TerminalCode v={v} pal={pal} />}
      {v.type === "browser_live" && <BrowserLive v={v} pal={pal} />}
      {v.type === "checklist_auto" && <ChecklistAuto v={v} len={len} pal={pal} />}
      {v.type === "cost_slash" && <CostSlash v={v} pal={pal} />}
      {v.type === "dm_popup" && <DmPopup v={v} pal={pal} handle={handle} />}
    </>
  );

  return (
    <AbsoluteFill>
      <LightCanvas pal={pal} watermark={b.watermark} />
      <AbsoluteFill style={{
        opacity: Math.min(1, enter * 3) * (1 - exit * 0.35),
        transform: `scale(${interpolate(enter, [0, 1], [1.03, 1]) * (1 - exit * 0.03)})`,
        display: "flex",
        flexDirection: wide ? "row" : "column",
        alignItems: "center",
        justifyContent: "center",
        gap: wide ? 70 : 68,
        padding: wide ? "70px 100px 130px" : "170px 72px 260px",
        boxSizing: "border-box",
      }}>
        <div style={{ flex: wide ? 1.05 : undefined, width: wide ? undefined : "100%", display: "flex", justifyContent: wide ? "flex-start" : "center" }}>
          <KineticLines lines={b.lines} pill={b.pill} pal={pal} wide={wide} />
        </div>
        <div style={{ flex: wide ? 0.95 : undefined, display: "flex", justifyContent: "center", alignItems: "center" }}>
          {visualEl}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const BlueprintReel: React.FC<BlueprintProps> = (p) => {
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const wide = width > height;
  const pal = PALETTES[p.theme ?? "forest"] ?? PALETTES.forest;
  const loopTail = 6;

  return (
    <AbsoluteFill style={{ backgroundColor: pal.bg }}>
      {p.beats.map((b, i) => {
        const from = sec(b.start, fps);
        const rawLen = sec(b.end, fps) - from;
        const len = Math.max(1, rawLen - (i === p.beats.length - 1 ? loopTail : 0));
        return (
          <Sequence key={i} from={from} durationInFrames={len}>
            <BeatView b={b} len={len} pal={pal} wide={wide} handle={p.handle ?? "@neuralvortex_ai"} />
          </Sequence>
        );
      })}
      {/* Seamless Loop back to Beat 0 */}
      {p.beats[0] && (
        <Sequence from={durationInFrames - loopTail} durationInFrames={loopTail}>
          <BeatView b={p.beats[0]} len={loopTail} pal={pal} wide={wide} handle={p.handle ?? "@neuralvortex_ai"} />
        </Sequence>
      )}

      {/* Persistent 3-Segment Chapter Bar (INTRO · STEPS · START) */}
      <ChapterProgress phases={p.phases ?? ["INTRO", "STEPS", "START"]} beats={p.beats} pal={pal} wide={wide} />

      {/* Mastered Bright Conversational Voice + Upbeat 108-118 BPM Feel-Good Groove */}
      {p.audio && <Audio src={staticFile(p.audio)} />}

      {/* Literal Action-Synced Micro-SFX per beat */}
      {p.beats.map((b, i) => {
        const baseFrom = Math.max(0, sec(b.start, fps) - 1);
        return (
          <React.Fragment key={`bsfx${i}`}>
            {b.sfx && (
              <Sequence from={baseFrom} durationInFrames={40}>
                <Audio src={staticFile(b.sfx)} volume={i === 0 ? 0.48 : 0.34} />
              </Sequence>
            )}
            {(b.sfxEvents ?? []).map((ev, j) => (
              <Sequence key={`ev${i}_${j}`} from={Math.max(0, sec(b.start + ev.at, fps))} durationInFrames={35}>
                <Audio src={staticFile(ev.file)} volume={ev.vol ?? 0.30} />
              </Sequence>
            ))}
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};
