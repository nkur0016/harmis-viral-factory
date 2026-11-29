import React from "react";
import {
  AbsoluteFill, Audio, Sequence, interpolate, staticFile,
  useCurrentFrame, useVideoConfig, Easing,
} from "remotion";
import { loadFont as loadSans } from "@remotion/google-fonts/PlusJakartaSans";
import { loadFont as loadSerif } from "@remotion/google-fonts/InstrumentSerif";

const { fontFamily: SANS } = loadSans("normal", { weights: ["500", "600", "700", "800"], subsets: ["latin"] });
const { fontFamily: SERIF } = loadSerif("italic", { weights: ["400"], subsets: ["latin"] });

const RED = "#E61E2A";
const GREEN = "#18C938";
const PINK = "#FF2E93";
const CYAN = "#00C2FF";
const AMBER = "#FF8A1F";
const DARK = "#060609";
const GRID_BG = "#ECEFF3";
const INK = "#0D1017";

type ThemeKey = "emerald" | "cyan" | "amber" | "violet" | "crimson";
const THEMES: Record<ThemeKey, { pri: string; rimA: string; rimB: string; glow: string }> = {
  emerald: { pri: "#18C938", rimA: "rgba(255,120,25,.16)", rimB: "rgba(0,180,255,.14)", glow: "rgba(24,201,56,.26)" },
  cyan:    { pri: "#00C2FF", rimA: "rgba(0,194,255,.18)",  rimB: "rgba(139,92,246,.16)", glow: "rgba(0,194,255,.26)" },
  amber:   { pri: "#FF9F1C", rimA: "rgba(255,159,28,.18)", rimB: "rgba(59,130,246,.14)", glow: "rgba(255,159,28,.26)" },
  violet:  { pri: "#A855F7", rimA: "rgba(168,85,247,.18)", rimB: "rgba(16,185,129,.14)", glow: "rgba(168,85,247,.26)" },
  crimson: { pri: "#FF3B4E", rimA: "rgba(255,59,78,.20)",  rimB: "rgba(0,150,255,.14)",  glow: "rgba(255,59,78,.28)" },
};

/* motionmaxxing measured curves */
const E = {
  softLand: (t: number) => 1 - Math.pow(1 - t, 3.2),
  snap: (t: number) => 1 - Math.pow(1 - t, 5.5),
  accelExit: (t: number) => Math.pow(t, 2.6),
  glide: (t: number) => 1 - Math.pow(1 - t, 1.8),
};
const pr = (f: number, start: number, dur: number, ease = E.softLand) =>
  ease(Math.min(1, Math.max(0, (f - start) / Math.max(1, dur))));
const sec = (s: number, fps: number) => Math.round(s * fps);

export type CapWord = { text: string; start: number; end: number };
export type TitleToken = { t: string; style?: "serif" | "redbox" | "underline" | "green" | "red" };
export type EdScene = {
  start: number;
  end: number;
  canvas: "dark" | "grid";
  kicker?: string;
  title?: TitleToken[];
  subtitle?: string;
  visual: Record<string, any> & { type: string };
  sfx?: string;
};
export type EditorialProps = {
  duration: number;
  voice: string;
  words: CapWord[];
  scenes: EdScene[];
  keyword: string;
  handle: string;
  accentWords?: string[];
  theme?: ThemeKey;
};

export const editorialDefaults: EditorialProps = {
  duration: 4, voice: "", words: [], keyword: "AI", handle: "@neuralvortex_ai",
  scenes: [{ start: 0, end: 4, canvas: "dark", title: [{ t: "Editorial " }, { t: "Preview", style: "serif" }], visual: { type: "none" } }],
};

/* ---------------- Canvas: Obsidian Studio vs Light Engineering Grid ---------------- */
const Canvas: React.FC<{ mode: "dark" | "grid"; theme: ThemeKey }> = ({ mode, theme }) => {
  const f = useCurrentFrame();
  const th = THEMES[theme] ?? THEMES.emerald;
  if (mode === "grid") {
    return (
      <AbsoluteFill style={{
        backgroundColor: GRID_BG,
        backgroundImage:
          "linear-gradient(rgba(15,23,42,.08) 1.5px, transparent 1.5px), linear-gradient(90deg, rgba(15,23,42,.08) 1.5px, transparent 1.5px)",
        backgroundSize: "48px 48px",
        backgroundPosition: `0px ${Math.round(f * 0.4)}px`,
      }}>
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(15,23,42,.12) 100%)" }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ backgroundColor: DARK, overflow: "hidden" }}>
      {/* Studio rim lights driven by active theme */}
      <div style={{
        position: "absolute", width: 900, height: 1100, borderRadius: "50%", right: -380, top: 180 + Math.sin(f / 45) * 40,
        background: `radial-gradient(circle, ${th.rimA} 0%, transparent 65%)`, filter: "blur(50px)",
      }} />
      <div style={{
        position: "absolute", width: 900, height: 1100, borderRadius: "50%", left: -420, top: 680 + Math.cos(f / 50) * 40,
        background: `radial-gradient(circle, ${th.rimB} 0%, transparent 65%)`, filter: "blur(50px)",
      }} />
      <AbsoluteFill style={{
        backgroundImage: "linear-gradient(rgba(255,255,255,.028) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.028) 1px, transparent 1px)",
        backgroundSize: "64px 64px", transform: `translateY(${(f * 0.35) % 64}px)`,
      }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 42%, rgba(0,0,0,.8) 100%)" }} />
    </AbsoluteFill>
  );
};

/* ---------------- Mixed Sans + Italic Serif Editorial Headline ---------------- */
const EdTitle: React.FC<{ tokens: TitleToken[]; dark: boolean; top?: number; size?: number }> = ({
  tokens, dark, top = 165, size = 82,
}) => {
  const f = useCurrentFrame();
  const baseColor = dark ? "#FFFFFF" : INK;
  return (
    <div style={{
      position: "absolute", top, left: 64, right: 64, textAlign: "center",
      lineHeight: 1.08, letterSpacing: -2.2,
    }}>
      {tokens.map((tk, i) => {
        const p = pr(f, i * 3, i === 0 ? 11 : 12, i === 0 ? E.snap : E.softLand);
        const blur = interpolate(p, [0, 1], [7, 0]);
        const scale = interpolate(p, [0, 1], [i === 0 ? 1.25 : 1.12, 1]);
        const isSerif = tk.style === "serif" || tk.style === "redbox" || tk.style === "underline";
        const uProg = pr(f, i * 3 + 6, 12, E.snap);
        return (
          <span key={i} style={{
            display: "inline-block",
            marginRight: tk.t.endsWith(" ") ? 14 : 6,
            opacity: Math.min(1, p * 4),
            transform: `translateY(${interpolate(p, [0, 1], [28, 0])}px) scale(${scale})`,
            filter: blur > 0.3 ? `blur(${blur}px)` : undefined,
            fontFamily: isSerif ? SERIF : SANS,
            fontStyle: isSerif ? "italic" : "normal",
            fontWeight: isSerif ? 400 : 800,
            fontSize: isSerif ? size * 1.16 : size,
            color: tk.style === "redbox" ? "#FFF" : tk.style === "green" ? GREEN : tk.style === "red" ? RED : baseColor,
            backgroundColor: tk.style === "redbox" ? RED : "transparent",
            padding: tk.style === "redbox" ? "2px 22px 6px" : 0,
            borderRadius: tk.style === "redbox" ? 16 : 0,
            position: "relative",
          }}>
            {tk.t.trim()}
            {tk.style === "underline" && (
              <svg viewBox="0 0 200 18" preserveAspectRatio="none"
                style={{ position: "absolute", left: -4, right: -4, bottom: -10, width: "106%", height: 16 }}>
                <path d="M 4 12 Q 100 2 196 11" fill="none" stroke={RED} strokeWidth="7" strokeLinecap="round"
                  strokeDasharray="220" strokeDashoffset={220 * (1 - uProg)} />
              </svg>
            )}
          </span>
        );
      })}
    </div>
  );
};

/* ---------------- 1. Blueprint Document + Floating iPhone Retention Cliff ---------------- */
const BlueprintCliff: React.FC<{ v: Record<string, any> }> = ({ v }) => {
  const f = useCurrentFrame();
  const docP = pr(f, 2, 14, E.snap);
  const phP = pr(f, 10, 14, E.softLand);
  const curveP = pr(f, 16, 26, E.glide);
  const sections: { label: string; active?: boolean }[] = v.sections ?? [
    { label: "PROMPT", active: true }, { label: "CONTEXT" }, { label: "OUTPUT" },
  ];
  return (
    <div style={{ position: "absolute", top: 440, left: 0, right: 0, height: 860, display: "flex", justifyContent: "center", alignItems: "center", gap: 36 }}>
      {/* Dark Frosted Glass Document */}
      <div style={{
        width: 450, padding: 34, borderRadius: 34,
        background: "linear-gradient(155deg, rgba(255,255,255,.09), rgba(255,255,255,.03))",
        border: "1.5px solid rgba(255,255,255,.16)", boxShadow: "0 40px 80px rgba(0,0,0,.65)",
        transform: `translateY(${interpolate(docP, [0, 1], [120, 0])}px) rotate(-2.5deg)`, opacity: docP,
      }}>
        <div style={{ display: "flex", gap: 10, marginBottom: 24 }}>
          {["#FF5F57", "#FEBC2E", "#28C840"].map(c => <div key={c} style={{ width: 14, height: 14, borderRadius: "50%", background: c, opacity: 0.85 }} />)}
        </div>
        {sections.map((s, idx) => {
          const barW = pr(f, 8 + idx * 8, 14, E.snap);
          return (
            <div key={idx} style={{ marginBottom: 26 }}>
              <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 24, letterSpacing: 2, color: s.active ? GREEN : "rgba(255,255,255,.45)", marginBottom: 12 }}>
                {s.label}
              </div>
              {[0.92, 0.76, 0.58].map((w, k) => (
                <div key={k} style={{
                  height: 14, borderRadius: 8, marginBottom: 10,
                  width: `${w * 100 * (s.active ? barW : 1)}%`,
                  background: s.active && k < 2 ? `linear-gradient(90deg, ${GREEN}, #66FF85)` : "rgba(255,255,255,.14)",
                  boxShadow: s.active && k < 2 ? "0 0 18px rgba(24,201,56,.45)" : "none",
                }} />
              ))}
            </div>
          );
        })}
      </div>
      {/* Floating iPhone with Glowing Retention Cliff */}
      <div style={{
        width: 410, height: 740, borderRadius: 56, padding: 14,
        background: "linear-gradient(145deg, #2D3244, #0E1018)",
        boxShadow: "0 40px 90px rgba(0,0,0,.75), inset 0 0 0 2px rgba(255,255,255,.14)",
        transform: `translateY(${interpolate(phP, [0, 1], [160, 12])}px) rotate(3deg)`, opacity: phP,
      }}>
        <div style={{ width: "100%", height: "100%", borderRadius: 44, background: GRID_BG, padding: "58px 26px 26px", boxSizing: "border-box", position: "relative", overflow: "hidden" }}>
          <div style={{ position: "absolute", top: 14, left: "50%", marginLeft: -48, width: 96, height: 26, borderRadius: 14, background: "#000" }} />
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 30, color: INK, lineHeight: 1.15 }}>
            {v.phoneTitle ?? "Why 95% Prompts Fail"}
          </div>
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 20, color: RED, marginTop: 8 }}>
            {v.phoneSub ?? "Generic Output Drop-Off"}
          </div>
          <svg viewBox="0 0 320 280" style={{ width: "100%", height: 320, marginTop: 28 }}>
            <defs>
              <linearGradient id="cliffFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={PINK} stopOpacity="0.45" />
                <stop offset="100%" stopColor={PINK} stopOpacity="0" />
              </linearGradient>
              <filter id="pinkGlow"><feGaussianBlur stdDeviation="5" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
            </defs>
            {[60, 120, 180, 240].map(y => <line key={y} x1="0" y1={y} x2="320" y2={y} stroke="rgba(15,23,42,.12)" strokeDasharray="6 6" />)}
            <path d="M 10 35 C 55 38, 70 190, 125 225 C 180 250, 250 255, 310 260"
              fill="none" stroke={PINK} strokeWidth="9" strokeLinecap="round" filter="url(#pinkGlow)"
              strokeDasharray="480" strokeDashoffset={480 * (1 - curveP)} />
            <circle cx={10 + 115 * curveP} cy={35 + 190 * Math.pow(curveP, 0.7)} r="10" fill={RED} />
          </svg>
          <div style={{
            marginTop: 12, padding: "12px 18px", borderRadius: 16, background: "#0D1017", color: "#FFF",
            fontFamily: SANS, fontWeight: 800, fontSize: 22, textAlign: "center",
          }}>{v.badge ?? "90% Generic Noise"}</div>
        </div>
      </div>
    </div>
  );
};

/* ---------------- 2. Frosted Glass Progressive 3-Step Framework ---------------- */
const FrostedPillars: React.FC<{ v: Record<string, any>; dark: boolean }> = ({ v, dark }) => {
  const f = useCurrentFrame();
  const activeIdx: number = v.active ?? -1; // -1 = overview (all unblur sequentially)
  const items: { num: string; title: string; sub?: string }[] = v.items ?? [];
  return (
    <div style={{ position: "absolute", top: 470, left: 85, right: 85, display: "flex", flexDirection: "column", gap: 30 }}>
      {items.map((it, i) => {
        const enter = pr(f, 3 + i * 5, 12, E.snap);
        const isFocus = activeIdx === -1 ? (f > 10 + i * 10) : activeIdx === i;
        const blurAmt = activeIdx === -1 ? (isFocus ? 0 : 7) : (isFocus ? 0 : 10);
        const sc = isFocus && activeIdx !== -1 ? 1.05 : 0.96;
        return (
          <div key={i} style={{
            display: "flex", alignItems: "center", gap: 28, padding: "36px 40px", borderRadius: 30,
            background: dark
              ? (isFocus ? "linear-gradient(135deg, rgba(255,255,255,.14), rgba(255,255,255,.05))" : "rgba(255,255,255,.04)")
              : (isFocus ? "#FFFFFF" : "rgba(255,255,255,.55)"),
            border: isFocus
              ? `2.5px solid ${v.accent === "red" ? RED : GREEN}`
              : `1.5px solid ${dark ? "rgba(255,255,255,.12)" : "rgba(15,23,42,.1)"}`,
            boxShadow: isFocus
              ? (dark ? `0 24px 60px rgba(0,0,0,.6), 0 0 36px ${v.accent === "red" ? "rgba(230,30,42,.28)" : "rgba(24,201,56,.25)"}` : "0 24px 55px rgba(15,23,42,.15)")
              : "none",
            opacity: enter * (isFocus ? 1 : 0.48),
            filter: blurAmt > 0.2 ? `blur(${blurAmt}px)` : undefined,
            transform: `translateY(${interpolate(enter, [0, 1], [65, 0])}px) scale(${sc})`,
          }}>
            <div style={{
              width: 88, height: 88, borderRadius: 22, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "center",
              background: isFocus ? (v.accent === "red" ? RED : GREEN) : (dark ? "rgba(255,255,255,.1)" : "#E2E6EE"),
              fontFamily: SANS, fontWeight: 800, fontSize: 38, color: isFocus ? "#FFF" : (dark ? "#AAA" : "#555"),
            }}>{it.num}</div>
            <div>
              <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 44, color: dark ? "#FFF" : INK, letterSpacing: -1 }}>{it.title}</div>
              {it.sub && <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 28, color: dark ? "rgba(255,255,255,.68)" : "#566074", marginTop: 6 }}>{it.sub}</div>}
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------------- 3. Concentric Targeting Radar ---------------- */
const Radar: React.FC<{ v: Record<string, any> }> = ({ v }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 0, 14, E.snap);
  const sweep = (f * 3.5) % 360;
  const good: { x: number; y: number; label: string }[] = v.good ?? [
    { x: -130, y: -90, label: "Audience" }, { x: 145, y: -50, label: "Goal" }, { x: -20, y: 140, label: "Tone" },
  ];
  const bad: { x: number; y: number; label: string }[] = v.bad ?? [
    { x: -320, y: -230, label: "Vague" }, { x: 310, y: -210, label: "Guessing" }, { x: 295, y: 240, label: "Generic" },
  ];
  return (
    <div style={{ position: "absolute", top: 430, left: 0, right: 0, height: 860, display: "flex", justifyContent: "center", alignItems: "center", opacity: enter, transform: `scale(${interpolate(enter, [0, 1], [0.85, 1])})` }}>
      <svg viewBox="-450 -420 900 840" style={{ width: 920, height: 840 }}>
        <defs>
          <filter id="dotGlow"><feGaussianBlur stdDeviation="8" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>
        {[140, 250, 360].map((r, i) => (
          <circle key={r} cx={0} cy={0} r={r} fill={i === 1 ? "rgba(24,201,56,.05)" : "none"}
            stroke={i === 1 ? "rgba(24,201,56,.45)" : "rgba(255,255,255,.16)"} strokeWidth={i === 1 ? 3 : 2} strokeDasharray="10 10" />
        ))}
        {/* Rotating radar line */}
        <line x1={0} y1={0} x2={Math.cos(sweep * Math.PI / 180) * 360} y2={Math.sin(sweep * Math.PI / 180) * 360}
          stroke="rgba(24,201,56,.35)" strokeWidth="4" />
        {/* Center Core */}
        <circle cx={0} cy={0} r={46} fill="#141824" stroke="#FFF" strokeWidth="4" />
        <text x={0} y={12} textAnchor="middle" fill="#FFF" fontFamily={SANS} fontWeight={800} fontSize={30}>{v.center ?? "AI"}</text>
        {/* Good Dots (Green) */}
        {good.map((g, i) => {
          const p = pr(f, 10 + i * 7, 10, E.snap);
          return (
            <g key={`g${i}`} opacity={p} transform={`translate(${g.x}, ${g.y}) scale(${p})`}>
              <circle r={18} fill={GREEN} filter="url(#dotGlow)" />
              <rect x={26} y={-24} width={175} height={46} rx={12} fill="rgba(24,201,56,.18)" stroke={GREEN} strokeWidth={2} />
              <text x={42} y={7} fill="#FFF" fontFamily={SANS} fontWeight={800} fontSize={26}>{g.label}</text>
            </g>
          );
        })}
        {/* Bad Dots (Red outside ring) */}
        {bad.map((b, i) => {
          const p = pr(f, 22 + i * 5, 10, E.snap);
          return (
            <g key={`b${i}`} opacity={p * 0.9} transform={`translate(${b.x}, ${b.y}) scale(${p})`}>
              <circle r={14} fill={RED} filter="url(#dotGlow)" />
              <text x={0} y={40} textAnchor="middle" fill="#FF7A85" fontFamily={SANS} fontWeight={700} fontSize={24}>{b.label}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
};

/* ---------------- 4. 2x2 Phone/Output Grid Spotlight ---------------- */
const PhoneGrid: React.FC<{ v: Record<string, any>; dark: boolean }> = ({ v, dark }) => {
  const f = useCurrentFrame();
  const cards: { title: string; line: string; win?: boolean }[] = v.cards ?? [];
  const spotlight = pr(f, 18, 12, E.snap);
  return (
    <div style={{ position: "absolute", top: 450, left: 76, right: 76, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28 }}>
      {cards.map((c, i) => {
        const enter = pr(f, 2 + i * 4, 11, E.snap);
        const dim = !c.win ? spotlight : 0;
        const boost = c.win ? spotlight : 0;
        return (
          <div key={i} style={{
            height: 360, borderRadius: 34, padding: 30, boxSizing: "border-box", display: "flex", flexDirection: "column", justifyContent: "space-between",
            background: dark
              ? (c.win ? "linear-gradient(150deg, #102A1A, #0A1412)" : "#12151E")
              : (c.win ? "#0D1017" : "#FFFFFF"),
            border: c.win ? `3px solid ${GREEN}` : `2px solid ${dark ? "rgba(255,255,255,.1)" : "rgba(15,23,42,.1)"}`,
            boxShadow: c.win ? "0 30px 70px rgba(24,201,56,.25)" : "0 14px 36px rgba(0,0,0,.12)",
            opacity: enter * interpolate(dim, [0, 1], [1, 0.36]),
            filter: dim > 0.1 ? `blur(${dim * 6}px)` : undefined,
            transform: `translateY(${interpolate(enter, [0, 1], [60, 0])}px) scale(${1 + boost * 0.06 - dim * 0.04})`,
          }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{
                padding: "8px 18px", borderRadius: 99, fontFamily: SANS, fontWeight: 800, fontSize: 22,
                background: c.win ? GREEN : RED, color: "#FFF",
              }}>{c.win ? (v.winBadge ?? "✓ SMART") : (v.loseBadge ?? "✗ TRAP")}</span>
              <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 24, color: "rgba(255,255,255,.35)" }}>0{i + 1}</span>
            </div>
            <div>
              <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 34, color: (dark || c.win) ? "#FFF" : INK, lineHeight: 1.15 }}>{c.title}</div>
              <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 24, color: (dark || c.win) ? "rgba(255,255,255,.7)" : "#5E6778", marginTop: 10 }}>{c.line}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------------- 5. Contrarian Snapback Arc Vector ---------------- */
const SnapbackArc: React.FC<{ v: Record<string, any> }> = ({ v }) => {
  const f = useCurrentFrame();
  const arcP = pr(f, 4, 20, E.glide);
  const snapP = pr(f, 22, 16, E.snap);
  const pulse = (f % 24) / 24;
  return (
    <div style={{ position: "absolute", top: 470, left: 60, right: 60, height: 800 }}>
      <div style={{
        width: "100%", height: "100%", borderRadius: 38, padding: 36, boxSizing: "border-box",
        background: "linear-gradient(160deg, rgba(255,255,255,.06), rgba(255,255,255,.02))",
        border: "1.5px solid rgba(255,255,255,.12)",
      }}>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 26, color: "rgba(255,255,255,.55)", letterSpacing: 1 }}>
          {v.context ?? "AI OUTPUT TRAJECTORY"}
        </div>
        <svg viewBox="0 0 860 620" style={{ width: "100%", height: 640 }}>
          <defs>
            <filter id="gGlow"><feGaussianBlur stdDeviation="8" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
          </defs>
          {/* Baseline */}
          <line x1="60" y1="520" x2="800" y2="520" stroke="rgba(255,255,255,.15)" strokeWidth="2" />
          {/* Expected Average Arc */}
          <path d="M 80 480 Q 320 200, 620 260" fill="none" stroke="rgba(255,255,255,.45)" strokeWidth="7" strokeDasharray="16 14"
            strokeDashoffset={700 * (1 - arcP)} />
          <text x="150" y="310" fill="rgba(255,255,255,.6)" fontFamily={SANS} fontWeight={700} fontSize={28} opacity={arcP}>
            {v.arcLabel ?? "1st Draft (Average)"}
          </text>
          {/* Pivot Node */}
          <g opacity={snapP > 0 ? 1 : 0}>
            <circle cx="560" cy="245" r={16 + pulse * 34} fill="none" stroke={GREEN} strokeWidth="3" opacity={1 - pulse} />
            <circle cx="560" cy="245" r="14" fill={RED} />
          </g>
          {/* Bright Green Contrarian Snapback Vector */}
          <path d="M 560 245 Q 430 160, 210 95" fill="none" stroke={GREEN} strokeWidth="11" strokeLinecap="round"
            filter="url(#gGlow)" strokeDasharray="500" strokeDashoffset={500 * (1 - snapP)} />
          {snapP > 0.7 && (
            <polygon points="195,90 238,82 225,120" fill={GREEN} filter="url(#gGlow)" />
          )}
          <g opacity={pr(f, 28, 10, E.snap)}>
            <rect x="170" y="34" width="580" height="58" rx={14} fill="rgba(24,201,56,.2)" stroke={GREEN} strokeWidth={2.5} />
            <text x="460" y="72" textAnchor="middle" fill="#FFF" fontFamily={SANS} fontWeight={800} fontSize={28}>
              {v.snapLabel ?? "CONTRARIAN FLIP → GOLD"}
            </text>
          </g>
        </svg>
      </div>
    </div>
  );
};

/* ---------------- 6. Tactic Focus (Light Grid Sequential Pills) ---------------- */
const TacticFocus: React.FC<{ v: Record<string, any>; len: number; dark: boolean }> = ({ v, len, dark }) => {
  const f = useCurrentFrame();
  const items: { icon: string; title: string; desc: string }[] = v.items ?? [];
  const stepDur = Math.max(12, Math.floor(len / Math.max(1, items.length)));
  const active = Math.min(items.length - 1, Math.floor(f / stepDur));
  return (
    <div style={{ position: "absolute", top: 470, left: 82, right: 82, display: "flex", flexDirection: "column", gap: 26 }}>
      {items.map((it, i) => {
        const isOn = i === active;
        const enter = pr(f, i * 4, 10, E.snap);
        return (
          <div key={i} style={{
            display: "flex", alignItems: "center", gap: 28, padding: "34px 38px", borderRadius: 30,
            background: isOn ? (dark ? "#161B29" : "#0D1017") : (dark ? "rgba(255,255,255,.04)" : "#FFFFFF"),
            border: isOn ? `3px solid ${GREEN}` : `2px solid ${dark ? "rgba(255,255,255,.1)" : "rgba(15,23,42,.1)"}`,
            boxShadow: isOn ? "0 24px 60px rgba(0,0,0,.28)" : "0 8px 24px rgba(0,0,0,.06)",
            opacity: enter * (isOn ? 1 : 0.55),
            transform: `scale(${isOn ? 1.04 : 0.97})`,
          }}>
            <div style={{ fontSize: 54 }}>{it.icon}</div>
            <div>
              <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 42, color: (isOn || dark) ? "#FFF" : INK }}>{it.title}</div>
              <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 28, color: (isOn || dark) ? "rgba(255,255,255,.75)" : "#566074", marginTop: 4 }}>{it.desc}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------------- 7. Proof + Odometer CTA Card (Light Grid) ---------------- */
const ProofCta: React.FC<{ v: Record<string, any>; keyword: string; handle: string }> = ({ v, keyword, handle }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 2, 12, E.snap);
  const countP = pr(f, 8, 28, E.glide);
  const target: number = v.countTo ?? 25;
  const val = Math.round(target * countP);
  const btnP = pr(f, 22, 10, E.snap);
  return (
    <div style={{ position: "absolute", top: 450, left: 76, right: 76, display: "flex", flexDirection: "column", alignItems: "center", gap: 34, opacity: enter, transform: `translateY(${interpolate(enter, [0, 1], [90, 0])}px)` }}>
      <div style={{
        width: "100%", borderRadius: 36, background: "#0D1017", padding: 42, boxSizing: "border-box",
        boxShadow: "0 36px 80px rgba(15,23,42,.28)", border: "2px solid rgba(255,255,255,.1)",
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 28, color: "#FFF" }}>{handle}</div>
          <div style={{ padding: "8px 20px", borderRadius: 99, background: GREEN, color: "#FFF", fontFamily: SANS, fontWeight: 800, fontSize: 22 }}>FREE PDF</div>
        </div>
        <div style={{ marginTop: 34, fontFamily: SANS, fontWeight: 800, fontSize: 54, color: "#FFF", lineHeight: 1.1 }}>
          {v.cardTitle ?? "25 Mirror Prompts Playbook"}
        </div>
        <div style={{ marginTop: 14, fontFamily: SANS, fontWeight: 600, fontSize: 30, color: "rgba(255,255,255,.7)" }}>
          {v.cardSub ?? "Study · Coding · Content Creation"}
        </div>
        <div style={{ marginTop: 38, display: "flex", alignItems: "baseline", gap: 18 }}>
          <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 120, color: GREEN, lineHeight: 1, letterSpacing: -4 }}>
            {v.prefix ?? ""}{val}{v.suffix ?? "+"}
          </span>
          <span style={{ fontFamily: SANS, fontWeight: 700, fontSize: 32, color: "rgba(255,255,255,.75)" }}>
            {v.metric ?? "Ready-to-paste prompts"}
          </span>
        </div>
      </div>
      {/* Comment Keyword Pill */}
      <div style={{
        padding: "26px 46px", borderRadius: 999, background: RED, color: "#FFF",
        fontFamily: SANS, fontWeight: 800, fontSize: 44, boxShadow: "0 20px 50px rgba(230,30,42,.38)",
        transform: `scale(${btnP})`,
      }}>
        💬 Comment <span style={{ fontFamily: SERIF, fontStyle: "italic", fontWeight: 400, fontSize: 54 }}>"{keyword}"</span> → DM
      </div>
    </div>
  );
};

/* ---------------- 7b. Hero Stat + Before/After Split Comparison ---------------- */
const StatSplit: React.FC<{ v: Record<string, any>; dark: boolean }> = ({ v, dark }) => {
  const f = useCurrentFrame();
  const enter = pr(f, 2, 12, E.snap);
  const countP = pr(f, 6, 26, E.glide);
  const target: number = Number(v.countTo ?? 100);
  const val = Math.round(target * countP);
  const rightP = pr(f, 16, 12, E.snap);
  return (
    <div style={{ position: "absolute", top: 440, left: 72, right: 72, display: "flex", flexDirection: "column", gap: 30, opacity: enter }}>
      {/* Hero Odometer Banner */}
      <div style={{
        borderRadius: 34, padding: "36px 40px", textAlign: "center",
        background: dark ? "linear-gradient(155deg, rgba(255,255,255,.1), rgba(255,255,255,.03))" : "#0D1017",
        border: `2px solid ${v.danger ? RED : GREEN}`,
        boxShadow: v.danger ? "0 28px 70px rgba(230,30,42,.28)" : "0 28px 70px rgba(24,201,56,.22)",
        transform: `translateY(${interpolate(enter, [0, 1], [65, 0])}px)`,
      }}>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 26, letterSpacing: 2.5, color: v.danger ? "#FF7A85" : GREEN, textTransform: "uppercase" }}>
          {v.label ?? "VERIFIED METRIC"}
        </div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 122, color: "#FFF", lineHeight: 1.05, letterSpacing: -4, marginTop: 10 }}>
          {v.prefix ?? ""}{val.toLocaleString("en-IN")}{v.suffix ?? ""}
        </div>
        {v.sub && <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 28, color: "rgba(255,255,255,.72)", marginTop: 10 }}>{v.sub}</div>}
      </div>
      {/* Side-by-Side Comparison Cards */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 26 }}>
        <div style={{
          borderRadius: 30, padding: 30,
          background: dark ? "rgba(230,30,42,.12)" : "#FFF",
          border: `2.5px solid ${RED}`,
          transform: `translateY(${interpolate(enter, [0, 1], [70, 0])}px)`,
        }}>
          <div style={{ display: "inline-block", padding: "6px 16px", borderRadius: 99, background: RED, color: "#FFF", fontFamily: SANS, fontWeight: 800, fontSize: 20 }}>
            {v.leftBadge ?? "✗ TRAP"}
          </div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 40, color: dark ? "#FFF" : INK, marginTop: 18, lineHeight: 1.1 }}>{v.leftVal ?? "Fake"}</div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 25, color: dark ? "rgba(255,255,255,.72)" : "#566074", marginTop: 10 }}>{v.leftSub ?? "Looks identical"}</div>
        </div>
        <div style={{
          borderRadius: 30, padding: 30, opacity: rightP,
          background: dark ? "rgba(24,201,56,.12)" : "#0D1017",
          border: `2.5px solid ${GREEN}`,
          boxShadow: "0 20px 55px rgba(24,201,56,.22)",
          transform: `translateY(${interpolate(rightP, [0, 1], [70, 0])}px) scale(${interpolate(rightP, [0, 1], [0.92, 1.02])})`,
        }}>
          <div style={{ display: "inline-block", padding: "6px 16px", borderRadius: 99, background: GREEN, color: "#FFF", fontFamily: SANS, fontWeight: 800, fontSize: 20 }}>
            {v.rightBadge ?? "✓ VERIFIED"}
          </div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 40, color: "#FFF", marginTop: 18, lineHeight: 1.1 }}>{v.rightVal ?? "Real"}</div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 25, color: "rgba(255,255,255,.75)", marginTop: 10 }}>{v.rightSub ?? "3-second check"}</div>
        </div>
      </div>
    </div>
  );
};

/* ---------------- 8. Adaptive 1-2 Word Micro-Captions ---------------- */
const MicroCaptions: React.FC<{ words: CapWord[]; scenes: EdScene[]; accentWords: string[] }> = ({
  words, scenes, accentWords,
}) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const sc = scenes.find(s => t >= s.start && t < s.end);
  const dark = (sc?.canvas ?? "dark") === "dark";

  // Build 1-2 word chunks (max 14 chars)
  const chunks: CapWord[][] = [];
  let cur: CapWord[] = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    cur.push(w);
    const next = words[i + 1];
    const len = cur.reduce((a, x) => a + x.text.length, 0);
    if (cur.length >= 2 || len >= 12 || /[.,!?…—]$/.test(w.text) || !next || (next.start - w.end) > 0.25) {
      chunks.push(cur);
      cur = [];
    }
  }
  const ch = chunks.find(c => t >= c[0].start - 0.04 && t <= c[c.length - 1].end + 0.14);
  if (!ch) return null;
  const p = pr(f, sec(ch[0].start, fps), 5, E.snap);
  return (
    <div style={{ position: "absolute", top: 1470, left: 60, right: 60, display: "flex", justifyContent: "center" }}>
      <div style={{
        display: "inline-flex", gap: 18, alignItems: "baseline",
        padding: "16px 34px", borderRadius: 24,
        background: dark ? "rgba(6,6,10,.78)" : "rgba(255,255,255,.88)",
        boxShadow: dark ? "0 12px 40px rgba(0,0,0,.6)" : "0 12px 32px rgba(15,23,42,.12)",
        transform: `scale(${interpolate(p, [0, 1], [0.86, 1])}) translateY(${interpolate(p, [0, 1], [12, 0])}px)`,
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
              fontSize: isAcc ? 84 : 70,
              letterSpacing: -1.5,
              color: isAcc ? (active ? RED : GREEN) : (dark ? (active ? "#FFFFFF" : "rgba(255,255,255,.65)") : (active ? INK : "rgba(13,16,23,.55)")),
            }}>{clean}</span>
          );
        })}
      </div>
    </div>
  );
};

/* ---------------- Scene Wrapper (Cut on motion!) ---------------- */
const EdSceneView: React.FC<{ s: EdScene; len: number; keyword: string; handle: string; theme: ThemeKey }> = ({ s, len, keyword, handle, theme }) => {
  const f = useCurrentFrame();
  const dark = s.canvas === "dark";
  const th = THEMES[theme] ?? THEMES.emerald;
  const enterPunch = interpolate(pr(f, 0, 7, E.snap), [0, 1], [1.045, 1]);
  const exit = pr(f, len - 5, 5, E.accelExit);
  const drift = interpolate(f, [0, len], [0, -10]);
  const v = s.visual;
  return (
    <AbsoluteFill>
      <Canvas mode={s.canvas} theme={theme} />
      <AbsoluteFill style={{
        transform: `scale(${enterPunch * (1 + exit * 0.08)}) translateY(${drift}px)`,
        filter: exit > 0.08 ? `blur(${exit * 7}px)` : undefined,
      }}>
        {s.kicker && (
          <div style={{
            position: "absolute", top: 96, left: 0, right: 0, textAlign: "center",
            fontFamily: SANS, fontWeight: 800, fontSize: 28, letterSpacing: 3, textTransform: "uppercase",
            color: dark ? th.pri : RED,
          }}>{s.kicker}</div>
        )}
        {s.title && <EdTitle tokens={s.title} dark={dark} top={s.kicker ? 155 : 140} />}
        {v.type === "blueprint_cliff" && <BlueprintCliff v={v} />}
        {v.type === "frosted_pillars" && <FrostedPillars v={v} dark={dark} />}
        {v.type === "radar" && <Radar v={v} />}
        {v.type === "phone_grid" && <PhoneGrid v={v} dark={dark} />}
        {v.type === "snapback_arc" && <SnapbackArc v={v} />}
        {v.type === "tactic_cycle" && <TacticFocus v={v} len={len} dark={dark} />}
        {v.type === "stat_split" && <StatSplit v={v} dark={dark} />}
        {v.type === "proof_cta" && <ProofCta v={v} keyword={keyword} handle={handle} />}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const Editorial: React.FC<EditorialProps> = (p) => {
  const { fps, durationInFrames } = useVideoConfig();
  const loopTail = 8;
  const theme: ThemeKey = p.theme ?? "emerald";
  return (
    <AbsoluteFill style={{ backgroundColor: DARK }}>
      {p.scenes.map((s, i) => {
        const from = sec(s.start, fps);
        const len = Math.max(1, sec(s.end, fps) - from - (i === p.scenes.length - 1 ? loopTail : 0));
        return (
          <Sequence key={i} from={from} durationInFrames={len}>
            <EdSceneView s={s} len={len} keyword={p.keyword} handle={p.handle} theme={theme} />
          </Sequence>
        );
      })}
      {/* Seamless loop back to frame 0 */}
      <Sequence from={durationInFrames - loopTail} durationInFrames={loopTail}>
        <EdSceneView s={p.scenes[0]} len={loopTail} keyword={p.keyword} handle={p.handle} theme={theme} />
      </Sequence>

      <MicroCaptions words={p.words} scenes={p.scenes} accentWords={p.accentWords ?? ["Mirror", "Context", "Flip", "Gold", "AI", "Free"]} />

      {/* Mastered Voice + Ducking BGM (already mixed at -15 LUFS by editorial.py) */}
      {p.voice && <Audio src={staticFile(p.voice)} />}

      {/* Real Studio Mixkit SFX on scene transitions & hero moments */}
      {p.scenes.map((s, i) => {
        const from = Math.max(0, sec(s.start, fps) - 3);
        const sfxFile = s.sfx ?? (i === 0 ? "audio/impact_deep.mp3" : (s.canvas === "grid" ? "audio/snap.mp3" : "audio/whoosh_fast.mp3"));
        return (
          <Sequence key={`sfx${i}`} from={from} durationInFrames={40}>
            <Audio src={staticFile(sfxFile)} volume={i === 0 ? 0.42 : 0.34} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
