import React from "react";
import {
  AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig, Easing,
} from "remotion";
import { loadFont as loadAnton } from "@remotion/google-fonts/Anton";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";

const { fontFamily: HEAD } = loadAnton("normal", { weights: ["400"], subsets: ["latin"] });
const { fontFamily: UI } = loadInter("normal", { weights: ["500", "700", "800", "900"], subsets: ["latin"] });

const C: Record<string, string> = {
  red: "#E53935", orange: "#FF7A00", blue: "#0A7CFF", green: "#10B981", purple: "#6D4AFF",
  black: "#111318", gray: "#C9CCD6", white: "#FFFFFF",
};
const BG: Record<string, [string, string, string[]]> = {
  warm: ["#FFF7EE", "#FFE6D3", ["#FFB37A", "#FF8FB1", "#FFD27A"]],
  cool: ["#F3F8FF", "#DFEBFF", ["#8EC1FF", "#B9A7FF", "#9AE6FF"]],
  pink: ["#FFF2F4", "#FFDCE3", ["#FF8FA3", "#FFB199", "#FF9EDB"]],
  mint: ["#F0FFF8", "#D8F6E8", ["#7EE2B8", "#A7F3D0", "#9AE6FF"]],
};

type Line = { t: string; c?: string };
type Visual = Record<string, any> & { type: string };
export type StoryScene = {
  start: number; end: number; bg?: string; kicker?: { t: string; c?: string };
  lines: Line[]; pill?: { t: string; c?: string }; header?: { t: string; pill?: string; c?: string };
  visual?: Visual; note?: string; size?: number;
};
export type StoryProps = {
  duration: number; voice: string; scenes: StoryScene[]; keyword: string; handle: string;
  music?: string; musicVolume?: number; sfx?: Record<string, string>; split?: boolean; panel?: "physics" | "runner" | "sort";
};
export const storyDefaults: StoryProps = {
  duration: 4, voice: "", keyword: "ANYTHING", handle: "@neuralvortex_ai",
  scenes: [{ start: 0, end: 4, bg: "warm", lines: [{ t: "PREVIEW", c: "red" }] }],
};
const sec = (s: number, fps: number) => Math.round(s * fps);
const sp = (f: number, fps: number, d = 12, s = 180, m = 0.7) => spring({ frame: f, fps, config: { damping: d, stiffness: s, mass: m } });

/* ---------- pastel background with soft bokeh ---------- */
const Pastel: React.FC<{ kind?: string }> = ({ kind = "warm" }) => {
  const f = useCurrentFrame();
  const [a, b, dots] = BG[kind] ?? BG.warm;
  return (
    <AbsoluteFill style={{ background: `linear-gradient(165deg, ${a} 0%, ${b} 100%)`, overflow: "hidden" }}>
      {dots.map((c, i) => (
        <div key={i} style={{
          position: "absolute", width: 620, height: 620, borderRadius: "50%", background: c, opacity: 0.35, filter: "blur(90px)",
          left: [-180, 620, 120][i] + Math.sin(f / 40 + i) * 50, top: [120, 700, 1450][i] + Math.cos(f / 50 + i) * 60,
        }} />
      ))}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 60%, rgba(0,0,0,.05) 100%)" }} />
    </AbsoluteFill>
  );
};

/* ---------- measured eases (motionmaxxing: fitted to 4,300 pro moves) ---------- */
const EASE = {
  softLand: (t: number) => 1 - Math.pow(1 - t, 3.2),                        // 30/59/85/95 — entries
  snapSettle: (t: number) => 1 - Math.pow(1 - t, 5.5),                      // hero / CTA
  accelExit: (t: number) => Math.pow(t, 2.6),                               // leaving, peak speed at end
};
const prog = (f: number, start: number, dur: number, e: (t: number) => number) =>
  e(Math.min(1, Math.max(0, (f - start) / dur)));

/* ---------- headline: whole words land from oversize with blur clearing, 3 f apart (no fades) ---------- */
const Headline: React.FC<{ lines: Line[]; size?: number; top?: number }> = ({ lines, size = 150, top = 300 }) => {
  const f = useCurrentFrame();
  let wi = 0;
  return (
    <div style={{ position: "absolute", top, width: "100%", textAlign: "center" }}>
      {lines.map((l, i) => {
        const fs = l.t.length > 14 ? size * 0.78 : size;
        const words = l.t.split(" ");
        return (
          <div key={i} style={{ fontFamily: HEAD, fontSize: fs, lineHeight: 1.0, letterSpacing: -1, textTransform: "uppercase" }}>
            {words.map((w, k) => {
              const start = (wi++) * 3 + (i === 0 && k === 0 ? 0 : 2);   // uneven gaps: first word lands first
              const p = prog(f, start, i === 0 && k === 0 ? 11 : 12, i === 0 && k === 0 ? EASE.snapSettle : EASE.softLand);
              const scale = interpolate(p, [0, 1], [i === 0 && k === 0 ? 1.9 : 1.35, 1]);
              const blur = interpolate(p, [0, 1], [6, 0]);
              return (
                <span key={k} style={{
                  display: "inline-block", margin: "0 0.12em",
                  color: C[l.c ?? "black"] ?? l.c,
                  opacity: p > 0 ? Math.min(1, p * 4) : 0,
                  transform: `translateY(${interpolate(p, [0, 1], [0.05 * fs, 0])}px) scale(${scale})`,
                  filter: blur > 0.3 ? `blur(${blur}px)` : undefined,
                  textShadow: l.c === "red" ? "0 6px 0 rgba(120,0,0,.12)" : "none",
                }}>{w}</span>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};

const Pill: React.FC<{ t: string; c?: string; delay?: number; top: number }> = ({ t, c = "black", delay = 10, top }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = sp(f - delay, fps, 10, 220);
  return (
    <div style={{ position: "absolute", top, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{
        fontFamily: UI, fontWeight: 900, fontSize: 40, color: "#fff", background: C[c] ?? c, padding: "16px 34px",
        borderRadius: 999, transform: `scale(${p})`, boxShadow: "0 12px 30px rgba(0,0,0,.15)", letterSpacing: 0.5,
      }}>{t}</div>
    </div>
  );
};

const Card: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <div style={{ background: "#fff", borderRadius: 34, boxShadow: "0 24px 60px rgba(20,24,40,.14), 0 2px 0 rgba(0,0,0,.03)", padding: 34, ...style }}>{children}</div>
);

/* ---------- visuals ---------- */
const Receipts: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", top: 860, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 26 }}>
      {(v.items as any[]).map((it, i) => {
        const p = sp(f - 4 - i * 5, fps, 13, 170);
        const stamp = sp(f - 22 - i * 4, fps, 8, 240);
        return (
          <div key={i} style={{ position: "relative", transform: `translateX(${interpolate(p, [0, 1], [i % 2 ? 500 : -500, 0])}px) rotate(${[-2, 1.5, -1][i % 3]}deg)`, opacity: p }}>
            <Card style={{ width: 760, display: "flex", justifyContent: "space-between", alignItems: "center", padding: "30px 38px" }}>
              <div style={{ fontFamily: UI, fontWeight: 800, fontSize: 40, color: C.black }}>{it.title}<div style={{ fontWeight: 600, fontSize: 26, color: "#7a7f93", marginTop: 4 }}>{it.sub ?? "Monthly bill"}</div></div>
              <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 44, color: C.red }}>{it.price}</div>
            </Card>
            {v.stamp && (
              <div style={{
                position: "absolute", left: -30, top: -30, fontFamily: HEAD, fontSize: 50, color: C.red, border: `6px solid ${C.red}`,
                padding: "0 18px", borderRadius: 12, background: "rgba(255,255,255,.9)", transform: `rotate(-12deg) scale(${interpolate(stamp, [0, 1], [2.2, 1])})`, opacity: stamp,
              }}>{v.stamp}</div>
            )}
          </div>
        );
      })}
    </div>
  );
};

const Wave: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame();
  return (
    <div style={{ position: "absolute", top: 980, width: "100%", display: "flex", justifyContent: "center", gap: 18, alignItems: "center", height: 300 }}>
      {Array.from({ length: 17 }).map((_, i) => {
        const h = 40 + Math.abs(Math.sin(f / 3.2 + i * 0.7)) * 220 * (1 - Math.abs(i - 8) / 11);
        return <div key={i} style={{ width: 26, height: h, borderRadius: 13, background: C[v.color ?? "orange"] }} />;
      })}
    </div>
  );
};

const Official: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = sp(f - 4, fps, 13, 160);
  return (
    <div style={{ position: "absolute", top: 840, width: "100%", display: "flex", justifyContent: "center", transform: `translateY(${interpolate(p, [0, 1], [300, 0])}px)`, opacity: p }}>
      <Card style={{ width: 860, padding: 0, overflow: "hidden" }}>
        {v.image ? <Img src={staticFile(v.image)} style={{ width: "100%", height: 560, objectFit: "cover", objectPosition: "top" }} />
          : <div style={{ height: 300, background: "linear-gradient(135deg,#24292f,#57606a)" }} />}
        <div style={{ padding: "26px 34px", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 42, color: C.black }}>{v.title}<div style={{ fontWeight: 600, fontSize: 28, color: "#6b7085" }}>{v.sub}</div></div>
          <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 28, color: "#fff", background: C.green, padding: "10px 20px", borderRadius: 99 }}>● {v.badge ?? "OFFICIAL"}</div>
        </div>
      </Card>
    </div>
  );
};

const Toggle: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = sp(f - 3, fps, 13, 170);
  const on = sp(f - 18, fps, 12, 200);
  return (
    <div style={{ position: "absolute", top: 900, width: "100%", display: "flex", justifyContent: "center", opacity: p, transform: `scale(${interpolate(p, [0, 1], [0.8, 1])})` }}>
      <Card style={{ width: 820, padding: 44 }}>
        <div style={{ fontFamily: UI, fontWeight: 700, fontSize: 30, color: "#7a7f93" }}>{v.sub ?? "Plan"}</div>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 10 }}>
          <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 48, color: C.black }}>{v.label}</div>
          <div style={{ width: 170, height: 96, borderRadius: 60, background: interpolate(on, [0, 1], [0, 1]) > 0.5 ? C.green : "#D7DAE3", position: "relative" }}>
            <div style={{ position: "absolute", top: 8, left: interpolate(on, [0, 1], [8, 82]), width: 80, height: 80, borderRadius: "50%", background: "#fff", boxShadow: "0 4px 10px rgba(0,0,0,.2)" }} />
          </div>
        </div>
        <div style={{ marginTop: 26, display: "flex", gap: 16, alignItems: "baseline" }}>
          <span style={{ fontFamily: UI, fontWeight: 800, fontSize: 40, color: "#9aa0b4", textDecoration: on > 0.5 ? "line-through" : "none" }}>{v.old}</span>
          <span style={{ fontFamily: HEAD, fontSize: 84, color: C.green, opacity: on, transform: `scale(${on})`, display: "inline-block" }}>{v.now ?? "FREE"}</span>
        </div>
      </Card>
    </div>
  );
};

const Price: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = sp(f - 3, fps, 13, 170);
  const strike = interpolate(f, [16, 26], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const z = sp(f - 26, fps, 9, 230);
  return (
    <div style={{ position: "absolute", top: 880, width: "100%", display: "flex", justifyContent: "center", opacity: p, transform: `translateY(${interpolate(p, [0, 1], [200, 0])}px)` }}>
      <Card style={{ width: 840, padding: 46, textAlign: "center" }}>
        <div style={{ display: "flex", justifyContent: "center", gap: 18, marginBottom: 20 }}>
          {(v.tags as string[] ?? []).map((t, i) => (
            <div key={i} style={{ fontFamily: UI, fontWeight: 800, fontSize: 30, padding: "10px 22px", borderRadius: 16, background: ["#EAF2FF", "#F1EDFF", "#E8FFF5"][i % 3], color: [C.blue, C.purple, C.green][i % 3] }}>{t}</div>
          ))}
        </div>
        <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 46, color: C.black }}>{v.name}</div>
        <div style={{ position: "relative", display: "inline-block", marginTop: 20 }}>
          <span style={{ fontFamily: HEAD, fontSize: 96, color: "#9aa0b4" }}>{v.old}</span>
          <div style={{ position: "absolute", left: 0, top: "52%", height: 10, width: `${strike}%`, background: C.red, borderRadius: 5 }} />
        </div>
        <div style={{ fontFamily: HEAD, fontSize: 170, color: C.green, lineHeight: 1, transform: `scale(${z})` }}>{v.now}</div>
      </Card>
    </div>
  );
};

const Browser: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = sp(f - 3, fps, 13, 170);
  const typed = (v.domain as string).slice(0, Math.max(0, Math.floor((f - 10) / 2)));
  const done = typed.length === v.domain.length;
  const ok = sp(f - 12 - v.domain.length * 2, fps, 10, 220);
  return (
    <div style={{ position: "absolute", top: 900, width: "100%", display: "flex", justifyContent: "center", opacity: p, transform: `scale(${interpolate(p, [0, 1], [0.85, 1])})` }}>
      <Card style={{ width: 880, padding: 0, overflow: "hidden" }}>
        <div style={{ background: "#F1F3F8", padding: "22px 28px", display: "flex", gap: 12, alignItems: "center" }}>
          {["#FF5F57", "#FEBC2E", "#28C840"].map(c => <div key={c} style={{ width: 22, height: 22, borderRadius: "50%", background: c }} />)}
          <div style={{ flex: 1, marginLeft: 16, background: "#fff", borderRadius: 18, padding: "16px 24px", fontFamily: UI, fontWeight: 800, fontSize: 40, color: C.black }}>
            <span style={{ color: done ? C.green : "#9aa0b4" }}>{done ? "🔒 " : ""}https://</span>{typed}<span style={{ opacity: f % 16 < 8 ? 1 : 0 }}>|</span>
          </div>
        </div>
        <div style={{ padding: 46, textAlign: "center" }}>
          <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 52, color: C.black }}>{v.domain}</div>
          <div style={{ display: "inline-block", marginTop: 22, fontFamily: UI, fontWeight: 900, fontSize: 40, color: "#fff", background: C.green, padding: "14px 30px", borderRadius: 99, transform: `scale(${ok})` }}>{v.badge ?? "FREE · 1 YEAR"}</div>
        </div>
      </Card>
    </div>
  );
};

const Credit: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = sp(f - 3, fps, 11, 160);
  const st = sp(f - 22, fps, 8, 240);
  return (
    <div style={{ position: "absolute", top: 900, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{
        position: "relative", width: 820, height: 500, borderRadius: 44, padding: 50, boxSizing: "border-box",
        background: "linear-gradient(135deg, #0A7CFF 0%, #6D4AFF 100%)", boxShadow: "0 30px 70px rgba(10,124,255,.35)",
        transform: `perspective(1400px) rotateY(${interpolate(p, [0, 1], [-50, -8])}deg) rotateX(6deg) scale(${interpolate(p, [0, 1], [0.7, 1])})`, opacity: p,
      }}>
        <div style={{ fontFamily: UI, fontWeight: 800, fontSize: 34, color: "rgba(255,255,255,.85)" }}>{v.brand}</div>
        <div style={{ fontFamily: HEAD, fontSize: 170, color: "#fff", marginTop: 30, lineHeight: 1 }}>{v.amount}</div>
        <div style={{ fontFamily: UI, fontWeight: 800, fontSize: 34, color: "rgba(255,255,255,.85)", marginTop: 16 }}>{v.sub}</div>
        <div style={{ position: "absolute", width: 110, height: 80, borderRadius: 14, background: "linear-gradient(135deg,#FFE082,#FFB300)", right: 50, top: 50 }} />
      </div>
      {v.stamp && (
        <div style={{
          position: "absolute", top: 380, right: 110, fontFamily: HEAD, fontSize: 60, color: C.green, border: `7px solid ${C.green}`,
          padding: "2px 22px", borderRadius: 14, background: "rgba(255,255,255,.95)", transform: `rotate(-10deg) scale(${interpolate(st, [0, 1], [2.4, 1])})`, opacity: st,
        }}>{v.stamp}</div>
      )}
    </div>
  );
};

const Checklist: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", top: 860, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 24 }}>
      {(v.items as any[]).map((it, i) => {
        const p = sp(f - 6 - i * 9, fps, 12, 200);
        const good = it.ok;
        return (
          <div key={i} style={{ opacity: p, transform: `translateX(${interpolate(p, [0, 1], [-260, 0])}px)` }}>
            <Card style={{ width: 820, display: "flex", alignItems: "center", gap: 28, padding: "28px 36px" }}>
              <div style={{ width: 76, height: 76, borderRadius: 22, display: "flex", alignItems: "center", justifyContent: "center", background: good ? C.green : C.red, color: "#fff", fontFamily: UI, fontWeight: 900, fontSize: 48 }}>{good ? "✓" : "✗"}</div>
              <div style={{ fontFamily: UI, fontWeight: 800, fontSize: 42, color: C.black }}>{it.t}</div>
            </Card>
          </div>
        );
      })}
    </div>
  );
};

/* phone notification / alert banner stack */
const Warning: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", top: 860, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 22 }}>
      {(v.items as any[]).map((it, i) => {
        const p = sp(f - 4 - i * 8, fps, 12, 210);
        const shake = f - 4 - i * 8 < 10 && f - 4 - i * 8 > 0 ? Math.sin(f * 3) * 6 : 0;
        return (
          <div key={i} style={{ opacity: p, transform: `translateY(${interpolate(p, [0, 1], [-120, 0])}px) translateX(${shake}px)` }}>
            <Card style={{ width: 860, display: "flex", gap: 24, alignItems: "center", padding: "26px 30px", borderLeft: `12px solid ${C[it.c ?? "red"]}` }}>
              <div style={{ width: 80, height: 80, borderRadius: 22, background: C[it.c ?? "red"], color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 46 }}>{it.icon ?? "⚠️"}</div>
              <div style={{ flex: 1 }}>
                <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 36, color: C.black }}>{it.title}</div>
                <div style={{ fontFamily: UI, fontWeight: 600, fontSize: 28, color: "#6b7085", marginTop: 4 }}>{it.sub}</div>
              </div>
              <div style={{ fontFamily: UI, fontWeight: 700, fontSize: 24, color: "#9aa0b4" }}>{it.time ?? "now"}</div>
            </Card>
          </div>
        );
      })}
    </div>
  );
};

/* WhatsApp-style chat */
const Chat: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", top: 840, left: 90, width: 900, display: "flex", flexDirection: "column", gap: 18 }}>
      <div style={{ fontFamily: UI, fontWeight: 800, fontSize: 30, color: "#5b6075", marginBottom: 6 }}>💬 {v.name ?? "Unknown number"}</div>
      {(v.messages as any[]).map((m, i) => {
        const p = sp(f - 4 - i * 9, fps, 12, 220);
        const me = m.me;
        return (
          <div key={i} style={{ alignSelf: me ? "flex-end" : "flex-start", opacity: p, transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})`, transformOrigin: me ? "right bottom" : "left bottom" }}>
            <div style={{ maxWidth: 680, fontFamily: UI, fontWeight: 700, fontSize: 36, lineHeight: 1.25, color: C.black, background: me ? "#DCF8C6" : "#fff", padding: "20px 26px", borderRadius: me ? "26px 26px 6px 26px" : "26px 26px 26px 6px", boxShadow: "0 10px 24px rgba(0,0,0,.08)" }}>
              {m.t}{m.danger && <span style={{ color: C.red }}> {m.danger}</span>}
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* big number counter */
const Stat: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const prog = interpolate(f, [4, 26], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const p = sp(f - 2, fps, 12, 180);
  return (
    <div style={{ position: "absolute", top: 900, width: "100%", display: "flex", justifyContent: "center", opacity: p }}>
      <Card style={{ width: 860, textAlign: "center", padding: "40px 30px" }}>
        <div style={{ fontFamily: UI, fontWeight: 800, fontSize: 32, color: "#6b7085" }}>{v.label}</div>
        <div style={{ fontFamily: HEAD, fontSize: 190, lineHeight: 1.05, color: C[v.c ?? "red"] }}>{v.prefix ?? ""}{Math.round((v.to ?? 0) * prog).toLocaleString("en-IN")}{v.suffix ?? ""}</div>
        {v.sub && <div style={{ fontFamily: UI, fontWeight: 700, fontSize: 28, color: "#9aa0b4" }}>{v.sub}</div>}
      </Card>
    </div>
  );
};

/* ---------- procedural endless-runner (pseudo-3D lanes, coins, obstacles) — 100% original, no game footage ---------- */
const Runner: React.FC = () => {
  const f = useCurrentFrame();
  const W = 1080, H = 665, horizon = 120, vx = 540;
  const speed = 0.045;                     // world units per frame
  const z0 = f * speed;
  // deterministic track: every 1.6 units an item in a lane
  const items: { z: number; lane: number; kind: "coin" | "block" | "train" }[] = [];
  for (let k = Math.floor(z0 / 1.6); k < Math.floor(z0 / 1.6) + 14; k++) {
    const r = Math.abs(Math.sin(k * 12.9898) * 43758.5453) % 1;
    const lane = Math.floor(r * 3) - 1;
    const kind = r < 0.55 ? "coin" : r < 0.8 ? "block" : "train";
    items.push({ z: k * 1.6 + 3, lane, kind });
  }
  // the runner dodges into the lane free of the next obstacle
  const next = items.find((it) => it.z - z0 > 0.6 && it.kind !== "coin");
  const target = next ? (next.lane === 0 ? (Math.floor(next.z) % 2 ? 1 : -1) : 0) : 0;
  const laneX = interpolate(Math.sin(f / 9), [-1, 1], [-0.04, 0.04]) + target * 0.5;
  const proj = (lane: number, z: number) => {
    const d = z - z0;                       // distance ahead
    const s = 1 / (1 + d * 0.55);          // perspective scale
    return { x: vx + lane * 330 * s, y: horizon + (H - horizon - 40) * s, s };
  };
  const coins = Math.floor(z0 / 1.6 * 0.55);
  const jump = Math.max(0, Math.sin((f % 34) / 34 * Math.PI)) * 60;
  return (
    <div style={{ position: "absolute", top: 1255, left: 0, width: W, height: H, overflow: "hidden",
      background: "linear-gradient(180deg, #1b1f4a 0%, #3a2a7a 35%, #ff8a5b 36%, #2b2f45 37%, #1a1d2e 100%)", borderTop: "4px solid rgba(255,255,255,.15)" }}>
      <svg width={W} height={H}>
        {/* city skyline */}
        {Array.from({ length: 14 }).map((_, i) => {
          const bh = 40 + ((i * 53) % 70);
          const x = ((i * 90 - f * 0.6) % (W + 90) + W + 90) % (W + 90) - 90;
          return <rect key={i} x={x} y={horizon - bh} width={70} height={bh} fill="#141733" />;
        })}
        {/* track rails with moving sleepers */}
        {[-1.5, -0.5, 0.5, 1.5].map((l) => {
          const a = proj(l, z0 + 0.01), b = proj(l, z0 + 40);
          return <line key={l} x1={a.x} y1={H} x2={b.x} y2={b.y} stroke="#8b90b8" strokeWidth={4} opacity={0.6} />;
        })}
        {Array.from({ length: 18 }).map((_, i) => {
          const z = Math.floor(z0) + i * 0.5 - ((z0 * 2) % 1) * 0.5 + 0.5;
          const a = proj(-1.5, z), b = proj(1.5, z);
          return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#4b4f72" strokeWidth={3 * a.s + 1} />;
        })}
        {/* items, far to near */}
        {[...items].reverse().map((it, i) => {
          const p = proj(it.lane, it.z);
          if (it.z - z0 < -0.2) return null;
          if (it.kind === "coin") return <circle key={i} cx={p.x} cy={p.y - 70 * p.s} r={28 * p.s} fill="#FFD60A" stroke="#ff9f0a" strokeWidth={5 * p.s} />;
          if (it.kind === "block") return <rect key={i} x={p.x - 90 * p.s} y={p.y - 120 * p.s} width={180 * p.s} height={120 * p.s} rx={10 * p.s} fill="#FF3B6B" stroke="#fff" strokeWidth={4 * p.s} />;
          return <g key={i}><rect x={p.x - 120 * p.s} y={p.y - 260 * p.s} width={240 * p.s} height={260 * p.s} rx={18 * p.s} fill="#00B2FF" /><rect x={p.x - 90 * p.s} y={p.y - 230 * p.s} width={180 * p.s} height={70 * p.s} rx={10 * p.s} fill="#BDF3FF" /></g>;
        })}
        {/* runner */}
        <g transform={`translate(${vx + laneX * 330}, ${H - 70 - jump})`}>
          <ellipse cx={0} cy={70 + jump} rx={40} ry={10} fill="rgba(0,0,0,.35)" />
          <rect x={-26} y={-60} width={52} height={70} rx={20} fill="#7CFF4F" />
          <circle cx={0} cy={-84} r={26} fill="#FFD9B3" />
          <rect x={-30} y={-112} width={60} height={20} rx={10} fill="#FF3B6B" />
          <rect x={-22} y={8} width={16} height={42 + Math.sin(f / 2) * 10} rx={8} fill="#2b2f45" />
          <rect x={6} y={8} width={16} height={42 - Math.sin(f / 2) * 10} rx={8} fill="#2b2f45" />
        </g>
      </svg>
      <div style={{ position: "absolute", top: 16, left: 26, fontFamily: UI, fontWeight: 900, fontSize: 30, color: "#FFD60A" }}>🪙 {coins}</div>
      <div style={{ position: "absolute", top: 16, right: 26, fontFamily: UI, fontWeight: 900, fontSize: 30, color: "#fff" }}>{Math.floor(z0 * 10)} m</div>
    </div>
  );
};

/* ---------- procedural colour-sort (satisfying tubes) ---------- */
const ColorSort: React.FC = () => {
  const f = useCurrentFrame();
  const W = 1080, H = 665;
  const cols = ["#FF3B6B", "#FFD60A", "#00D1FF", "#7CFF4F", "#B66BFF"];
  const tubes = 6, cap = 4;
  // deterministic sequence of pours that gradually sorts the tubes
  const state: number[][] = [[0, 1, 2, 3], [1, 2, 3, 0], [2, 3, 0, 1], [3, 0, 1, 2], [], []];
  const moves: [number, number][] = [];
  const sim = state.map((t) => [...t]);
  for (let k = 0; k < 40; k++) {
    let done = false;
    for (let a = 0; a < tubes && !done; a++) for (let b = 0; b < tubes && !done; b++) {
      if (a === b || !sim[a].length || sim[b].length >= cap) continue;
      const top = sim[a][sim[a].length - 1];
      const ok = !sim[b].length ? !sim[a].every((c) => c === top) : sim[b][sim[b].length - 1] === top;
      if (ok) { sim[b].push(sim[a].pop()!); moves.push([a, b]); done = true; }
    }
    if (!done) break;
  }
  const per = 28;                                   // frames per pour
  const n = Math.min(moves.length, Math.floor(f / per));
  const cur = state.map((t) => [...t]);
  for (let k = 0; k < n; k++) { const [a, b] = moves[k]; cur[b].push(cur[a].pop()!); }
  const mv = moves[n];
  const t = (f % per) / per;
  return (
    <div style={{ position: "absolute", top: 1255, left: 0, width: W, height: H, background: "radial-gradient(circle at 50% 40%, #232a5a, #0b0d1f 75%)", borderTop: "4px solid rgba(255,255,255,.15)" }}>
      <svg width={W} height={H}>
        {cur.map((tube, i) => {
          const x = 110 + i * 172, y = 160;
          const lift = mv && mv[0] === i ? Math.sin(Math.min(1, t * 1.4) * Math.PI) * 70 : 0;
          return (
            <g key={i} transform={`translate(${x}, ${y - lift})`}>
              <rect x={-48} y={0} width={96} height={360} rx={40} fill="rgba(255,255,255,.08)" stroke="rgba(255,255,255,.6)" strokeWidth={5} />
              {tube.map((c, k) => <rect key={k} x={-40} y={352 - (k + 1) * 84} width={80} height={80} rx={k === 0 ? 34 : 8} fill={cols[c]} />)}
            </g>
          );
        })}
      </svg>
      <div style={{ position: "absolute", top: 18, left: 0, width: "100%", textAlign: "center", fontFamily: UI, fontWeight: 900, fontSize: 30, color: "rgba(255,255,255,.8)" }}>MOVES: {n}</div>
    </div>
  );
};

const Orb: React.FC<{ v: Visual }> = ({ v }) => {
  const f = useCurrentFrame();
  const s = 1 + Math.sin(f / 5) * 0.06;
  return (
    <div style={{ position: "absolute", top: 1020, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{ width: 240, height: 240, borderRadius: "50%", background: `radial-gradient(circle at 35% 30%, #A7F3D0, ${C[v.color ?? "green"]})`, transform: `scale(${s})`, boxShadow: `0 0 0 ${30 + (f % 30)}px rgba(16,185,129,${0.25 - (f % 30) / 130})` }} />
    </div>
  );
};

const Phone: React.FC<{ v: Visual; len: number }> = ({ v, len }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = sp(f - 3, fps, 13, 150);
  const scroll = interpolate(f, [12, len - 4], [0, v.scroll ?? 0.7], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const PW = 640, PH = 1080;
  return (
    <div style={{ position: "absolute", top: 760, width: "100%", display: "flex", justifyContent: "center", transform: `translateY(${interpolate(p, [0, 1], [400, 0])}px)`, opacity: p }}>
      <div style={{ width: PW, height: PH, borderRadius: 64, padding: 16, background: "#111318", boxShadow: "0 40px 90px rgba(20,24,40,.35)" }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 50, overflow: "hidden", background: "#fff" }}>
          <div style={{ position: "absolute", top: 0, left: 0, right: 0, zIndex: 2, background: "#fff", padding: "54px 26px 18px", fontFamily: UI, fontWeight: 800, fontSize: 28, color: C.black, borderBottom: "2px solid #eee" }}>
            ‹ {v.file}<div style={{ fontWeight: 600, fontSize: 20, color: "#7a7f93" }}>{v.meta}</div>
          </div>
          <Img src={staticFile(v.image)} style={{ position: "absolute", top: 130, width: "100%", transform: `translateY(-${scroll * 100}%)` }} />
          <div style={{ position: "absolute", top: 14, left: "50%", marginLeft: -60, width: 120, height: 34, borderRadius: 20, background: "#000", zIndex: 3 }} />
        </div>
      </div>
    </div>
  );
};

const Comment: React.FC<{ v: Visual; keyword: string; handle: string }> = ({ keyword, handle }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const p = sp(f - 3, fps, 13, 170);
  const typed = keyword.slice(0, Math.max(0, Math.floor((f - 12) / 3)));
  const sentAt = 12 + keyword.length * 3 + 6;
  const dm = sp(f - sentAt - 10, fps, 11, 200);
  return (
    <div style={{ position: "absolute", top: 880, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 30, opacity: p }}>
      <Card style={{ width: 880, display: "flex", alignItems: "center", gap: 22, padding: 28 }}>
        <div style={{ width: 84, height: 84, borderRadius: "50%", background: `linear-gradient(135deg, ${C.orange}, ${C.red})` }} />
        <div style={{ flex: 1, height: 92, borderRadius: 46, background: "#F1F3F8", display: "flex", alignItems: "center", padding: "0 30px", fontFamily: UI, fontWeight: 900, fontSize: 46, color: typed ? C.orange : "#9aa0b4" }}>
          {typed || "Add a comment…"}<span style={{ color: C.black, opacity: f % 16 < 8 ? 1 : 0 }}>|</span>
        </div>
        <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 36, color: f > sentAt ? "#fff" : C.blue, background: f > sentAt ? C.blue : "transparent", padding: "18px 26px", borderRadius: 26 }}>Post</div>
      </Card>
      <div style={{ alignSelf: "center", width: 880, display: "flex", justifyContent: "flex-start" }}>
        <div style={{
          fontFamily: UI, fontWeight: 800, fontSize: 40, color: "#fff", background: `linear-gradient(90deg, ${C.purple}, ${C.blue})`,
          padding: "24px 32px", borderRadius: "34px 34px 34px 8px", opacity: dm, transform: `translateY(${interpolate(dm, [0, 1], [60, 0])}px)`, boxShadow: "0 18px 40px rgba(109,74,255,.35)",
        }}>📩 {handle}: Guide bhej di! ✅</div>
      </div>
    </div>
  );
};

/* ---------- one scene ---------- */
const SceneView: React.FC<{ s: StoryScene; len: number; keyword: string; handle: string; split?: boolean }> = ({ s, len, keyword, handle, split }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const punch = interpolate(f, [0, 6], [1.06, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const drift = interpolate(f, [0, len], [0, -14]);
  // cut on motion: the last 5 frames accelerate away (scale + blur), so every cut lands mid-move
  const ex = prog(f, len - 5, 5, EASE.accelExit);
  const exitScale = 1 + ex * 0.09;
  const exitBlur = ex * 7;
  const v = s.visual;
  const hasHeader = !!s.header;
  const headTop = hasHeader ? 300 : (v ? 250 : 640);
  return (
    <AbsoluteFill>
      <Pastel kind={s.bg} />
      <AbsoluteFill style={{ transformOrigin: "50% 0%", transform: `${split ? "translateY(-30px) scale(0.72)" : ""} scale(${punch * exitScale}) translateY(${drift}px)`, filter: exitBlur > 0.3 ? `blur(${exitBlur}px)` : undefined }}>
      {s.kicker && <Pill t={s.kicker.t} c={s.kicker.c ?? "red"} delay={0} top={150} />}
      {hasHeader ? (
        <div style={{ position: "absolute", top: 250, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 22 }}>
          <div style={{ fontFamily: HEAD, fontSize: 96, color: C[s.header!.c ?? "black"], background: "#fff", border: `6px solid ${C[s.header!.c ?? "black"]}`, padding: "10px 40px", borderRadius: 24, transform: `scale(${sp(f, fps, 12, 200)})` }}>{s.header!.t}</div>
          {s.header!.pill && <div style={{ fontFamily: UI, fontWeight: 900, fontSize: 40, color: "#fff", background: C[s.header!.c ?? "black"], padding: "14px 32px", borderRadius: 999, transform: `scale(${sp(f - 8, fps, 10, 220)})` }}>{s.header!.pill}</div>}
        </div>
      ) : (
        <Headline lines={s.lines} size={s.size ?? (v ? 150 : 200)} top={headTop} />
      )}
      {s.pill && <Pill t={s.pill.t} c={s.pill.c} delay={12} top={headTop + s.lines.length * (s.size ?? 150) + 40} />}
      {v?.type === "receipts" && <Receipts v={v} />}
      {v?.type === "wave" && <Wave v={v} />}
      {v?.type === "official" && <Official v={v} />}
      {v?.type === "toggle" && <Toggle v={v} />}
      {v?.type === "price" && <Price v={v} />}
      {v?.type === "browser" && <Browser v={v} />}
      {v?.type === "credit" && <Credit v={v} />}
      {v?.type === "checklist" && <Checklist v={v} />}
      {v?.type === "orb" && <Orb v={v} />}
      {v?.type === "warning" && <Warning v={v} />}
      {v?.type === "chat" && <Chat v={v} />}
      {v?.type === "stat" && <Stat v={v} />}
      {v?.type === "phone" && <Phone v={v} len={len} />}
      {v?.type === "comment" && <Comment v={v} keyword={keyword} handle={handle} />}
      {s.note && (
        <div style={{ position: "absolute", top: 1560, width: "100%", textAlign: "center", fontFamily: UI, fontWeight: 800, fontSize: 32, color: "#6b7085" }}>{s.note}</div>
      )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* ---------- copyright-free "satisfying" physics panel (procedural, for split-screen retention) ---------- */
type Ball = { x: number; y: number; vx: number; vy: number; c: string; trail: [number, number][] };
const COLORS = ["#FF3B6B", "#FFB800", "#00D1FF", "#7CFF4F", "#B66BFF"];
function simulate(frames: number) {
  let seed = 42;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const R = 250, r = 22, g = 0.55, gapW = 0.5;
  const spawn = (i: number): Ball => ({ x: (rnd() - 0.5) * 60, y: (rnd() - 0.5) * 60, vx: (rnd() - 0.5) * 14, vy: -rnd() * 10, c: COLORS[i % COLORS.length], trail: [] });
  let balls: Ball[] = [spawn(0), spawn(1)];
  let escaped = 0, spawned = 2;
  const out: { balls: { x: number; y: number; c: string; trail: [number, number][] }[]; rot: number; escaped: number; hit: number }[] = [];
  let hit = -99;
  for (let fr = 0; fr < frames; fr++) {
    const rot = fr * 0.035;
    for (let sub = 0; sub < 2; sub++) {
      const next: Ball[] = [];
      for (const b of balls) {
        b.vy += g / 2; b.x += b.vx / 2; b.y += b.vy / 2;
        const d = Math.hypot(b.x, b.y);
        if (d > R - r) {
          let ang = Math.atan2(b.y, b.x) - rot;
          ang = ((ang % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
          if (ang < gapW) {
            if (d > R + 60) { escaped++; next.push(spawn(spawned++)); next.push(spawn(spawned++)); continue; }
          } else {
            const nx = b.x / d, ny = b.y / d, dot = b.vx * nx + b.vy * ny;
            if (dot > 0) { b.vx -= 2 * dot * nx * 1.02; b.vy -= 2 * dot * ny * 1.02; hit = fr; }
            b.x = nx * (R - r); b.y = ny * (R - r);
          }
        }
        next.push(b);
      }
      balls = next.slice(-12);
    }
    for (const b of balls) { b.trail.push([b.x, b.y]); if (b.trail.length > 16) b.trail.shift(); }
    out.push({ balls: balls.map(b => ({ x: b.x, y: b.y, c: b.c, trail: [...b.trail] })), rot, escaped, hit });
  }
  return out;
}
const Satisfying: React.FC = () => {
  const f = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const sim = React.useMemo(() => simulate(durationInFrames + 2), [durationInFrames]);
  const st = sim[Math.min(f, sim.length - 1)];
  const R = 250, cx = 540, cy = 330;
  const flash = f - st.hit < 4 ? 1 : 0;
  const gapDeg = (0.5 * 180) / Math.PI;
  const rotDeg = (st.rot * 180) / Math.PI;
  return (
    <div style={{ position: "absolute", top: 1255, left: 0, width: 1080, height: 665, background: "radial-gradient(circle at 50% 45%, #1a1440, #07060f 75%)", overflow: "hidden", borderTop: "4px solid rgba(255,255,255,.15)" }}>
      <svg width={1080} height={665}>
        <defs><filter id="glow"><feGaussianBlur stdDeviation="6" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter></defs>
        <g transform={`translate(${cx},${cy}) rotate(${rotDeg})`} filter="url(#glow)">
          <path d={`M ${R * Math.cos(0.5)} ${R * Math.sin(0.5)} A ${R} ${R} 0 1 1 ${R} 0`} fill="none" stroke={flash ? "#ffffff" : "#8B5CFF"} strokeWidth={10} strokeLinecap="round" />
        </g>
        {st.balls.map((b, i) => (
          <g key={i} filter="url(#glow)">
            {b.trail.map(([x, y], k) => <circle key={k} cx={cx + x} cy={cy + y} r={22 * (k / b.trail.length)} fill={b.c} opacity={(k / b.trail.length) * 0.35} />)}
            <circle cx={cx + b.x} cy={cy + b.y} r={22} fill={b.c} />
          </g>
        ))}
      </svg>
      <div style={{ position: "absolute", top: 18, left: 30, fontFamily: UI, fontWeight: 900, fontSize: 30, color: "rgba(255,255,255,.75)" }}>ESCAPED: {st.escaped}</div>
      <div style={{ position: "absolute", top: 18, right: 30, fontFamily: UI, fontWeight: 900, fontSize: 30, color: "rgba(255,255,255,.75)" }}>BALLS: {st.balls.length}</div>
      <div style={{ display: "none" }}>{gapDeg}</div>
    </div>
  );
};

export const Story: React.FC<StoryProps> = (p) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const loopTail = 10; // replay the hook frame at the very end -> seamless loop
  return (
    <AbsoluteFill style={{ backgroundColor: "#fff" }}>
      {p.scenes.map((s, i) => {
        const from = sec(s.start, fps);
        const len = Math.max(1, sec(s.end, fps) - from - (i === p.scenes.length - 1 ? loopTail : 0));
        return (
          <Sequence key={i} from={from} durationInFrames={len}>
            <SceneView s={s} len={len} keyword={p.keyword} handle={p.handle} split={p.split} />
          </Sequence>
        );
      })}
      <Sequence from={durationInFrames - loopTail} durationInFrames={loopTail}>
        <SceneView s={p.scenes[0]} len={loopTail} keyword={p.keyword} handle={p.handle} split={p.split} />
      </Sequence>
      {p.split && (p.panel ?? "physics") === "physics" && <Satisfying />}
      {p.split && p.panel === "runner" && <Runner />}
      {p.split && p.panel === "sort" && <ColorSort />}
      <div style={{ position: "absolute", bottom: p.split ? 690 : 60, width: "100%", textAlign: "center", fontFamily: UI, fontWeight: 800, fontSize: 28, color: "rgba(17,19,24,.35)" }}>{p.handle}</div>

      {p.voice && <Audio src={staticFile(p.voice)} />}
      {p.music && <Audio src={staticFile(p.music)} loop volume={(fr) => interpolate(fr, [0, 10, durationInFrames - 20, durationInFrames], [0, p.musicVolume ?? 0.1, p.musicVolume ?? 0.1, 0], { extrapolateRight: "clamp" })} />}
      {p.sfx?.riser && <Audio src={staticFile(p.sfx.riser)} volume={0.35} />}
      {p.sfx?.whoosh && p.scenes.slice(1).map((s, i) => (
        <Sequence key={`w${i}`} from={Math.max(0, sec(s.start, fps) - 4)} durationInFrames={18}><Audio src={staticFile(p.sfx!.whoosh)} volume={0.45} /></Sequence>
      ))}
      {p.sfx?.pop && p.scenes.map((s, i) => (s.pill || s.kicker || s.header) ? (
        <Sequence key={`p${i}`} from={sec(s.start, fps) + 10} durationInFrames={12}><Audio src={staticFile(p.sfx!.pop)} volume={0.5} /></Sequence>
      ) : null)}
      {p.sfx?.ding && p.scenes.filter(s => s.visual?.type === "comment").map((s, i) => (
        <Sequence key={`d${i}`} from={sec(s.start, fps) + 34} durationInFrames={40}><Audio src={staticFile(p.sfx!.ding)} volume={0.45} /></Sequence>
      ))}
    </AbsoluteFill>
  );
};
