import React from "react";
import {
  AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig, Easing,
} from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";

const { fontFamily } = loadFont("normal", { weights: ["700", "800", "900"], subsets: ["latin"] });

export type Word = { text: string; start: number; end: number };
export type Scene = {
  start: number; end: number;
  kind: "hook" | "reveal" | "point" | "cta";
  title: string; accent?: string; kicker?: string; number?: string;
  image?: string; focus?: [number, number]; note?: string;
  counter?: { to: number; prefix?: string; suffix?: string; label?: string };
};
export type ReelProps = {
  duration: number; voice: string; music?: string; musicVolume?: number;
  words: Word[]; scenes: Scene[]; keyword: string; handle: string;
  sfx?: { whoosh?: string; pop?: string; ding?: string; riser?: string };
};

export const defaultProps: ReelProps = {
  duration: 5, voice: "", words: [], keyword: "ANYTHING", handle: "@neuralvortex_ai",
  scenes: [{ start: 0, end: 5, kind: "hook", title: "PREVIEW", accent: "PREVIEW" }],
};

const Y = "#FFD60A", CY = "#00E5FF", PK = "#FF2D78", BG1 = "#05060F", BG2 = "#160B38";
const sec = (s: number, fps: number) => Math.round(s * fps);

/* ---------------- background: moving neon orbs + grain + vignette ---------------- */
const Background: React.FC = () => {
  const f = useCurrentFrame();
  const orb = (x: number, y: number, r: number, c: string, sp: number, ph: number) => (
    <div style={{
      position: "absolute", width: r, height: r, borderRadius: "50%",
      left: x + Math.sin(f / sp + ph) * 120, top: y + Math.cos(f / (sp * 1.3) + ph) * 160,
      background: `radial-gradient(circle, ${c} 0%, transparent 65%)`, opacity: 0.55, filter: "blur(40px)",
    }} />
  );
  return (
    <AbsoluteFill style={{ background: `linear-gradient(170deg, ${BG1} 0%, ${BG2} 55%, #08061A 100%)`, overflow: "hidden" }}>
      {orb(-200, 100, 900, "#6A2BFF", 50, 0)}
      {orb(500, 900, 1000, "#0077FF", 60, 2)}
      {orb(-100, 1400, 800, "#FF1F8E", 45, 4)}
      <AbsoluteFill style={{
        backgroundImage: "linear-gradient(rgba(255,255,255,.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.035) 1px, transparent 1px)",
        backgroundSize: "72px 72px", transform: `translateY(${(f * 0.8) % 72}px)`,
      }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 45%, rgba(0,0,0,.75) 100%)" }} />
    </AbsoluteFill>
  );
};

/* ---------------- helpers ---------------- */
const AccentText: React.FC<{ text: string; accent?: string; size: number; color?: string }> = ({ text, accent, size, color = "#fff" }) => {
  const parts = text.split(" ");
  return (
    <span style={{ fontFamily, fontWeight: 900, fontSize: size, lineHeight: 1.05, color, letterSpacing: -1 }}>
      {parts.map((w, i) => {
        const hit = accent && accent.split(" ").some(a => w.toUpperCase().includes(a.toUpperCase()));
        return (
          <span key={i} style={hit ? {
            background: `linear-gradient(180deg, #FFF27A, ${Y} 55%, #FF9F0A)`, WebkitBackgroundClip: "text", color: "transparent",
            filter: "drop-shadow(0 0 18px rgba(255,214,10,.55))",
          } : {}}>{w}{i < parts.length - 1 ? " " : ""}</span>
        );
      })}
    </span>
  );
};

/* zoom-through exit for every scene */
const useSceneAnim = (lenFrames: number) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame: f, fps, config: { damping: 14, stiffness: 160, mass: 0.7 } });
  const exit = interpolate(f, [lenFrames - 6, lenFrames], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return { f, fps, enter, exitScale: 1 + exit * 0.25, exitOpacity: 1 - exit };
};

/* ---------------- HOOK ---------------- */
const HookScene: React.FC<{ s: Scene; len: number }> = ({ s, len }) => {
  const { f, fps, exitScale, exitOpacity } = useSceneAnim(len);
  const words = s.title.split(" ");
  const shake = f < 10 ? Math.sin(f * 2.2) * (10 - f) * 1.6 : 0;
  const c = s.counter;
  const cProg = interpolate(f, [8, 30], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const stamp = spring({ frame: f - 26, fps, config: { damping: 9, stiffness: 200 } });
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", transform: `scale(${exitScale}) translateX(${shake}px)`, opacity: exitOpacity }}>
      <div style={{ width: 960, textAlign: "center", marginTop: -160 }}>
        {s.kicker && (
          <div style={{
            display: "inline-block", fontFamily, fontWeight: 800, fontSize: 40, color: "#000", background: CY,
            padding: "10px 26px", borderRadius: 999, marginBottom: 36,
            transform: `scale(${spring({ frame: f, fps, config: { damping: 12 } })})`,
          }}>{s.kicker}</div>
        )}
        <div>
          {words.map((w, i) => {
            const sp = spring({ frame: f - i * 3, fps, config: { damping: 11, stiffness: 220, mass: 0.6 } });
            const hit = s.accent && s.accent.split(" ").some(a => w.toUpperCase().includes(a.toUpperCase()));
            return (
              <span key={i} style={{
                display: "inline-block", margin: "0 12px", opacity: sp,
                transform: `scale(${interpolate(sp, [0, 1], [2.4, 1])}) rotate(${interpolate(sp, [0, 1], [i % 2 ? 8 : -8, 0])}deg)`,
              }}>
                <AccentText text={w} accent={hit ? w : undefined} size={118} />
              </span>
            );
          })}
        </div>
        {c && (
          <div style={{ marginTop: 40 }}>
            <div style={{
              fontFamily, fontWeight: 900, fontSize: 210, letterSpacing: -6, lineHeight: 1,
              background: `linear-gradient(180deg, #fff 10%, ${Y} 60%, #FF8A00)`, WebkitBackgroundClip: "text", color: "transparent",
              filter: "drop-shadow(0 10px 40px rgba(255,170,0,.45))",
            }}>
              {c.prefix ?? ""}{Math.round(c.to * cProg).toLocaleString("en-IN")}{c.suffix ?? ""}
            </div>
            {c.label && <div style={{ fontFamily, fontWeight: 800, fontSize: 52, color: "#cfd3ff", marginTop: 6 }}>{c.label}</div>}
          </div>
        )}
        <div style={{
          display: "inline-block", marginTop: 46, fontFamily, fontWeight: 900, fontSize: 120, color: "#fff",
          padding: "6px 46px", borderRadius: 24, background: `linear-gradient(90deg, ${PK}, #FF5A1F)`,
          boxShadow: "0 0 60px rgba(255,45,120,.6)", opacity: stamp,
          transform: `scale(${interpolate(stamp, [0, 1], [3, 1])}) rotate(-6deg)`,
        }}>FREE</div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- PHONE (reveal / point) ---------------- */
const PhoneScene: React.FC<{ s: Scene; len: number; first: boolean }> = ({ s, len }) => {
  const { f, fps, enter, exitScale, exitOpacity } = useSceneAnim(len);
  const [fx, fy] = s.focus ?? [0.5, 0.4];
  const z = interpolate(f, [8, len], [1.0, 1.45], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.quad) });
  const phoneY = interpolate(enter, [0, 1], [420, 0]);
  const tilt = interpolate(enter, [0, 1], [22, 0]);
  const badge = spring({ frame: f - 4, fps, config: { damping: 8, stiffness: 220 } });
  const titleIn = spring({ frame: f - 2, fps, config: { damping: 16, stiffness: 140 } });
  const ring = (f % 30) / 30;
  const PW = 700, PH = 1245;
  return (
    <AbsoluteFill style={{ transform: `scale(${exitScale})`, opacity: exitOpacity }}>
      {/* title block */}
      <div style={{ position: "absolute", top: 120, width: "100%", display: "flex", flexDirection: "column", alignItems: "center" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 22, transform: `translateY(${interpolate(titleIn, [0, 1], [-60, 0])}px)`, opacity: titleIn }}>
          {s.number && (
            <div style={{
              width: 112, height: 112, borderRadius: 30, display: "flex", alignItems: "center", justifyContent: "center",
              background: `linear-gradient(135deg, #FFF27A, ${Y} 50%, #FF9F0A)`, color: "#111", fontFamily, fontWeight: 900, fontSize: 70,
              transform: `scale(${badge}) rotate(${interpolate(badge, [0, 1], [-30, -6])}deg)`, boxShadow: "0 0 40px rgba(255,214,10,.6)",
            }}>{s.number}</div>
          )}
          <div style={{ maxWidth: s.number ? 820 : 980, textAlign: s.number ? "left" : "center" }}>
            <AccentText text={s.title} accent={s.accent} size={s.title.length > 18 ? 74 : 92} />
          </div>
        </div>
        {s.kicker && <div style={{ marginTop: 14, fontFamily, fontWeight: 700, fontSize: 38, color: CY, opacity: titleIn }}>{s.kicker}</div>}
      </div>
      {/* phone */}
      <div style={{
        position: "absolute", left: (1080 - PW) / 2, top: 470, width: PW, height: PH, borderRadius: 70, padding: 18,
        background: "linear-gradient(145deg, #2b2f45, #0c0e18)", boxShadow: `0 40px 120px rgba(0,0,0,.7), 0 0 80px rgba(106,43,255,.45), inset 0 0 0 3px rgba(255,255,255,.12)`,
        transform: `perspective(1600px) translateY(${phoneY}px) rotateX(${tilt}deg)`,
      }}>
        <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 54, overflow: "hidden", background: "#fff" }}>
          {s.image && (
            <Img src={staticFile(s.image)} style={{
              position: "absolute", width: "100%", height: "100%", objectFit: "cover",
              transformOrigin: `${fx * 100}% ${fy * 100}%`, transform: `scale(${z})`,
            }} />
          )}
          {s.image && s.focus && (
            <div style={{
              position: "absolute", left: `${fx * 100}%`, top: `${fy * 100}%`, width: 120, height: 120, marginLeft: -60, marginTop: -60,
              borderRadius: "50%", border: `6px solid ${Y}`, opacity: 1 - ring, transform: `scale(${0.6 + ring * 1.2})`,
            }} />
          )}
          <div style={{ position: "absolute", top: 14, left: "50%", marginLeft: -70, width: 140, height: 38, borderRadius: 20, background: "#000" }} />
        </div>
      </div>
      {s.note && (
        <div style={{
          position: "absolute", top: 470 + PH - 120, right: 120, fontFamily, fontWeight: 800, fontSize: 40, color: "#000",
          background: Y, padding: "8px 22px", borderRadius: 16, transform: "rotate(-4deg)",
        }}>{s.note}</div>
      )}
    </AbsoluteFill>
  );
};

/* ---------------- CTA ---------------- */
const CtaScene: React.FC<{ s: Scene; len: number; keyword: string; handle: string }> = ({ s, len, keyword, handle }) => {
  const { f, fps, enter } = useSceneAnim(len + 999);
  const typed = keyword.slice(0, Math.max(0, Math.floor((f - 14) / 3)));
  const sent = f > 14 + keyword.length * 3 + 8;
  const dm = spring({ frame: f - (14 + keyword.length * 3 + 16), fps, config: { damping: 12 } });
  const arrow = Math.sin(f / 4) * 18;
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div style={{ marginTop: 200, textAlign: "center", transform: `scale(${enter})` }}>
        <AccentText text={s.title} accent={s.accent} size={96} />
      </div>
      <div style={{ marginTop: 40, fontSize: 110, transform: `translateY(${arrow}px)` }}>👇</div>
      <div style={{
        marginTop: 30, width: 900, borderRadius: 40, padding: 34, background: "rgba(255,255,255,.08)",
        border: "2px solid rgba(255,255,255,.18)", backdropFilter: "blur(10px)", transform: `translateY(${interpolate(enter, [0, 1], [200, 0])}px)`,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
          <div style={{ width: 90, height: 90, borderRadius: "50%", background: `linear-gradient(135deg, ${PK}, ${Y})` }} />
          <div style={{
            flex: 1, height: 96, borderRadius: 48, background: "rgba(0,0,0,.45)", display: "flex", alignItems: "center", padding: "0 34px",
            fontFamily, fontWeight: 900, fontSize: 52, color: typed ? Y : "#8a8fb8",
          }}>{typed || "Add a comment…"}<span style={{ opacity: f % 20 < 10 ? 1 : 0, color: "#fff" }}>|</span></div>
          <div style={{
            fontFamily, fontWeight: 900, fontSize: 40, color: sent ? "#000" : "#fff", background: sent ? CY : "rgba(255,255,255,.15)",
            padding: "22px 30px", borderRadius: 30, transform: `scale(${sent ? 1 + Math.max(0, 0.15 - (f % 30) / 100) : 1})`,
          }}>Post</div>
        </div>
        <div style={{
          marginTop: 30, marginLeft: 110, display: "inline-block", fontFamily, fontWeight: 800, fontSize: 44, color: "#fff",
          background: "linear-gradient(90deg, #7B2BFF, #2B7BFF)", padding: "20px 30px", borderRadius: "30px 30px 30px 6px",
          opacity: dm, transform: `translateX(${interpolate(dm, [0, 1], [-80, 0])}px)`,
        }}>📩 {handle}: Link bhej diya! ✅</div>
      </div>
      {s.kicker && <div style={{ marginTop: 50, fontFamily, fontWeight: 800, fontSize: 48, color: "#cfd3ff" }}>{s.kicker}</div>}
    </AbsoluteFill>
  );
};

/* ---------------- captions (karaoke, 1-3 words) ---------------- */
const Captions: React.FC<{ words: Word[]; scenes: Scene[] }> = ({ words, scenes }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const scene = scenes.find(s => t >= s.start && t < s.end);
  if (!scene || scene.kind === "hook" || scene.kind === "cta") return null;
  const groups: number[][] = [];
  let cur: number[] = [];
  words.forEach((w, i) => {
    cur.push(i);
    const next = words[i + 1];
    const chars = cur.reduce((a, k) => a + words[k].text.length, 0) + (next ? next.text.length : 0);
    const brk = /[.,!?…]$/.test(w.text) || cur.length >= 3 || chars > 15 || !next || scenes.some(s => next && next.start >= s.start && w.start < s.start);
    if (brk) { groups.push(cur); cur = []; }
  });
  const g = groups.find(gr => t >= words[gr[0]].start - 0.05 && t < words[gr[gr.length - 1]].end + 0.12);
  if (!g) return null;
  const totalChars = g.reduce((a, k) => a + words[k].text.length, 0) + (g.length - 1);
  const fs = Math.min(80, Math.floor(880 / (totalChars * 0.72)));
  const gStart = sec(words[g[0]].start, fps);
  const pop = spring({ frame: f - gStart, fps, config: { damping: 10, stiffness: 260, mass: 0.5 } });
  return (
    <div style={{ position: "absolute", top: 1440, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{
        display: "flex", gap: 22, padding: "18px 34px", borderRadius: 28, background: "rgba(5,6,15,.72)",
        boxShadow: "0 10px 40px rgba(0,0,0,.5)", transform: `scale(${interpolate(pop, [0, 1], [0.7, 1])})`,
      }}>
        {g.map(i => {
          const w = words[i];
          const active = t >= w.start && t < (words[i + 1]?.start ?? w.end + 0.3);
          return (
            <span key={i} style={{
              fontFamily, fontWeight: 900, fontSize: fs, textTransform: "uppercase", letterSpacing: -1,
              color: active ? Y : "#fff", transform: `scale(${active ? 1.12 : 1})`, display: "inline-block",
              textShadow: active ? "0 0 24px rgba(255,214,10,.7)" : "0 4px 0 rgba(0,0,0,.4)",
            }}>{w.text.replace(/[.,!?…]+$/, "")}</span>
          );
        })}
      </div>
    </div>
  );
};

/* ---------------- main ---------------- */
export const Reel: React.FC<ReelProps> = (p) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = f / fps;
  const showChip = t > (p.scenes[1]?.start ?? 2) && !p.scenes.some(s => s.kind === "cta" && t >= s.start);
  return (
    <AbsoluteFill style={{ backgroundColor: BG1 }}>
      <Background />
      {p.scenes.map((s, i) => {
        const from = sec(s.start, fps);
        const len = Math.max(1, sec(s.end, fps) - from);
        return (
          <Sequence key={i} from={from} durationInFrames={len}>
            {s.kind === "hook" && <HookScene s={s} len={len} />}
            {(s.kind === "reveal" || s.kind === "point") && <PhoneScene s={s} len={len} first={i === 1} />}
            {s.kind === "cta" && <CtaScene s={s} len={len} keyword={p.keyword} handle={p.handle} />}
            {i > 0 && (
              <AbsoluteFill style={{ backgroundColor: "#fff", opacity: interpolate(f - from, [0, 4], [0.35, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }} />
            )}
          </Sequence>
        );
      })}
      <Captions words={p.words} scenes={p.scenes} />
      {showChip && (
        <div style={{ position: "absolute", bottom: 46, width: "100%", display: "flex", justifyContent: "center" }}>
          <div style={{
            fontFamily, fontWeight: 800, fontSize: 34, color: "#fff", padding: "14px 30px", borderRadius: 999,
            background: "rgba(10,8,30,.85)", border: `3px solid ${Y}`,
          }}>💬 Comment <span style={{ color: Y }}>"{p.keyword}"</span> → link in DM</div>
        </div>
      )}
      <div style={{ position: "absolute", top: 0, left: 0, height: 10, width: `${(f / durationInFrames) * 100}%`, background: `linear-gradient(90deg, ${CY}, ${Y})` }} />
      <div style={{ position: "absolute", top: 40, right: 44, fontFamily, fontWeight: 700, fontSize: 30, color: "rgba(255,255,255,.55)" }}>{p.handle}</div>

      {/* audio */}
      {p.voice && <Audio src={staticFile(p.voice)} />}
      {p.music && (
        <Audio src={staticFile(p.music)} loop volume={(fr) =>
          interpolate(fr, [0, 10, durationInFrames - 30, durationInFrames], [0, p.musicVolume ?? 0.12, p.musicVolume ?? 0.12, 0], { extrapolateRight: "clamp" })} />
      )}
      {p.sfx?.riser && <Audio src={staticFile(p.sfx.riser)} volume={0.5} />}
      {p.sfx?.whoosh && p.scenes.slice(1).map((s, i) => (
        <Sequence key={`w${i}`} from={Math.max(0, sec(s.start, fps) - 5)} durationInFrames={20}><Audio src={staticFile(p.sfx!.whoosh!)} volume={0.55} /></Sequence>
      ))}
      {p.sfx?.pop && p.scenes.filter(s => s.number).map((s, i) => (
        <Sequence key={`p${i}`} from={sec(s.start, fps) + 4} durationInFrames={15}><Audio src={staticFile(p.sfx!.pop!)} volume={0.6} /></Sequence>
      ))}
      {p.sfx?.ding && p.scenes.filter(s => s.kind === "cta").map((s, i) => (
        <Sequence key={`d${i}`} from={sec(s.start, fps) + 40} durationInFrames={40}><Audio src={staticFile(p.sfx!.ding!)} volume={0.5} /></Sequence>
      ))}
    </AbsoluteFill>
  );
};
