import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont as loadSans } from "@remotion/google-fonts/PlusJakartaSans";
import { loadFont as loadSerif } from "@remotion/google-fonts/InstrumentSerif";

const { fontFamily: SANS } = loadSans("normal", {
  weights: ["500", "600", "700", "800"],
  subsets: ["latin"],
});
const { fontFamily: SERIF } = loadSerif("italic", {
  weights: ["400"],
  subsets: ["latin"],
});

/* Measured motionmaxxing easing curves (entry decelerates fast, exit accelerates cleanly) */
const E = {
  snap: (t: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 4.8),
  soft: (t: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3.0),
  exit: (t: number) => Math.pow(Math.min(1, Math.max(0, t)), 2.8),
  glide: (t: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 1.8),
};

const prog = (f: number, start: number, dur: number, ease = E.soft) =>
  ease((f - start) / Math.max(1, dur));

/* Editorial Tactile Palette (100% original — warm archival cream, midnight slate, coral red, emerald, gold) */
const C = {
  paper: "#FBF7EE",
  paperWarm: "#F2E9D8",
  slate: "#0E1624",
  slateMid: "#1B283D",
  ink: "#14181F",
  inkSoft: "#4B5563",
  red: "#E63946",
  emerald: "#16A36D",
  amber: "#F4A236",
  sky: "#6FA8C7",
  savannah: "#C7AD85",
  white: "#FFFFFF",
};

export type MotionBeat = {
  id: string;
  start: number;
  end: number;
  spoken: string;
  type:
    | "jaw_xray_hook"
    | "character_contrast"
    | "counter_reveal"
    | "interactive_quiz"
    | "world_map_pulse"
    | "microscope_bacteria"
    | "jaw_morph_xray"
    | "artifact_evidence"
    | "timeline_journey"
    | "animated_scene"
    | "kinetic_thesis"
    | "interactive_cta";
  data: Record<string, any>;
  shake?: boolean;
};

export type PaintMotionProps = {
  duration: number;
  audio: string;
  beats: MotionBeat[];
};

export const paintMotionDefaults: PaintMotionProps = {
  duration: 6,
  audio: "",
  beats: [
    {
      id: "b01",
      start: 0,
      end: 6,
      spoken: "Stop for two seconds and run your tongue across your back molars.",
      type: "jaw_xray_hook",
      data: { headline: "RUN YOUR TONGUE", sub: "ACROSS YOUR BACK MOLARS" },
    },
  ],
};

/* ---------------- Tactile Paper & Living Light Surface (Zero HUD Chrome!) ---------------- */
const LivingGround: React.FC<{ dark?: boolean; warm?: boolean }> = ({ dark, warm }) => {
  const f = useCurrentFrame();
  const driftX = Math.sin(f * 0.025) * 35;
  const driftY = Math.cos(f * 0.02) * 25;
  const bg = dark
    ? `radial-gradient(circle at ${50 + driftX * 0.12}% ${45 + driftY * 0.12}%, #1E2E47 0%, #0C1320 100%)`
    : warm
    ? `radial-gradient(circle at ${48 + driftX * 0.1}% ${42 + driftY * 0.1}%, #FFFDF8 0%, #EFE4CE 100%)`
    : `radial-gradient(circle at ${52 + driftX * 0.1}% ${44 + driftY * 0.1}%, #FFFFFF 0%, #F5EFE2 100%)`;

  return (
    <AbsoluteFill style={{ background: bg }}>
      {/* Subtle architectural drafting grid drifting microscopically */}
      <svg
        width="1920"
        height="1080"
        style={{
          position: "absolute",
          inset: 0,
          opacity: dark ? 0.065 : 0.055,
          transform: `translate(${driftX * 0.2}px, ${driftY * 0.2}px)`,
        }}
      >
        <defs>
          <pattern id="grid48" width="64" height="64" patternUnits="userSpaceOnUse">
            <path
              d="M 64 0 L 0 0 0 64"
              fill="none"
              stroke={dark ? "#93C5FD" : "#14181F"}
              strokeWidth="1.2"
            />
          </pattern>
        </defs>
        <rect width="1920" height="1080" fill="url(#grid48)" />
      </svg>
      {/* Subtle optical edge vignette */}
      <AbsoluteFill
        style={{
          background: dark
            ? "radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.52) 100%)"
            : "radial-gradient(ellipse at center, transparent 62%, rgba(20,24,31,0.11) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};

/* ---------------- Kinetic Word Arrival (motionmaxxing: land whole from oversize, blur clears) ---------------- */
const KineticText: React.FC<{
  text: string;
  startFrame?: number;
  stagger?: number;
  size?: number;
  color?: string;
  accentWord?: string;
  accentColor?: string;
  serif?: boolean;
  align?: "center" | "left";
}> = ({
  text,
  startFrame = 0,
  stagger = 3,
  size = 86,
  color = C.ink,
  accentWord = "",
  accentColor = C.red,
  serif = false,
  align = "center",
}) => {
  const f = useCurrentFrame();
  const words = String(text || "").split(/\s+/).filter(Boolean);
  const accLow = accentWord.toLowerCase();
  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        justifyContent: align === "center" ? "center" : "flex-start",
        gap: `0px ${Math.round(size * 0.26)}px`,
        lineHeight: 1.08,
        fontFamily: serif ? SERIF : SANS,
        fontWeight: serif ? 400 : 800,
        fontSize: size,
        letterSpacing: serif ? "0px" : "-0.025em",
      }}
    >
      {words.map((w, i) => {
        const t = prog(f, startFrame + i * stagger, 8, E.snap);
        const sc = interpolate(t, [0, 1], [1.34, 1.0]);
        const ty = interpolate(t, [0, 1], [26, 0]);
        const blur = interpolate(t, [0, 0.7, 1], [8, 1.5, 0]);
        const isAcc = accLow && w.toLowerCase().replace(/[^a-z0-9%]/g, "").includes(accLow);
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              color: isAcc ? accentColor : color,
              transform: `translateY(${ty}px) scale(${sc})`,
              filter: blur > 0.2 ? `blur(${blur.toFixed(1)}px)` : "none",
              opacity: f >= startFrame + i * stagger ? 1 : 0,
              transformOrigin: "center bottom",
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};

/* ---------------- Living Animated Character (Breathes, Blinks, Gestures at 30fps!) ---------------- */
const AnimatedHuman: React.FC<{
  x: number;
  y: number;
  scale?: number;
  kind?: "ancient" | "modern";
  mood?: "smile" | "shock" | "pain" | "think" | "brush" | "chew";
  flip?: boolean;
}> = ({ x, y, scale = 1, kind = "ancient", mood = "smile", flip = false }) => {
  const f = useCurrentFrame();
  const breath = Math.sin(f * 0.14) * 4;
  const blink = f % 78 >= 74 && f % 78 <= 76;
  const armWave = Math.sin(f * (mood === "brush" ? 0.65 : 0.18)) * (mood === "brush" ? 18 : 7);
  const chewJaw = mood === "chew" ? Math.abs(Math.sin(f * 0.35)) * 7 : 0;
  const sx = flip ? -scale : scale;
  const tunicColor = kind === "ancient" ? "#B0753D" : "#3B6B9B";

  return (
    <g transform={`translate(${x}, ${y}) scale(${sx}, ${scale})`}>
      {/* Ground shadow pulsing subtly with breath */}
      <ellipse cx="0" cy="4" rx={48 - breath * 0.4} ry="10" fill="rgba(20,24,31,0.14)" />
      {/* Legs */}
      <path
        d="M-12,-88 L-20,-2 L-36,0 M12,-88 L20,-2 L36,0"
        fill="none"
        stroke={C.ink}
        strokeWidth="6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Breathing Torso */}
      <g transform={`translate(0, ${breath * 0.5})`}>
        {kind === "ancient" ? (
          <>
            <path
              d="M-28,-188 Q0,-196 28,-188 L36,-82 L18,-92 L4,-80 L-12,-92 L-34,-82 Z"
              fill={tunicColor}
              stroke={C.ink}
              strokeWidth="5"
              strokeLinejoin="round"
            />
            <path d="M-24,-185 L26,-112" stroke="#6E441E" strokeWidth="5.5" strokeLinecap="round" />
          </>
        ) : (
          <path
            d="M-26,-186 Q0,-194 26,-186 Q34,-135 28,-84 Q0,-76 -28,-84 Q-34,-135 -26,-186 Z"
            fill={tunicColor}
            stroke={C.ink}
            strokeWidth="5"
          />
        )}

        {/* Animated Arms */}
        <path
          d={`M-26,-168 L-58,${-112 + armWave * 0.5}`}
          fill="none"
          stroke={C.ink}
          strokeWidth="5.8"
          strokeLinecap="round"
        />
        <circle cx="-60" cy={-108 + armWave * 0.5} r="10" fill="#FFFDF8" stroke={C.ink} strokeWidth="4.2" />

        {mood === "brush" ? (
          <>
            <path
              d={`M26,-168 L64,-154 L${30 + armWave * 0.45},-216`}
              fill="none"
              stroke={C.ink}
              strokeWidth="5.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {/* Animated Toothbrush */}
            <line
              x1={10 + armWave * 0.55}
              y1="-216"
              x2={74 + armWave * 0.55}
              y2="-218"
              stroke="#0EA5E9"
              strokeWidth="7"
              strokeLinecap="round"
            />
            <rect
              x={6 + armWave * 0.55}
              y="-228"
              width="20"
              height="10"
              rx="3"
              fill="#FFFFFF"
              stroke={C.ink}
              strokeWidth="2.5"
            />
          </>
        ) : mood === "think" ? (
          <>
            <path
              d="M26,-168 L64,-132 L18,-192"
              fill="none"
              stroke={C.ink}
              strokeWidth="5.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <circle cx="16" cy="-192" r="10" fill="#FFFDF8" stroke={C.ink} strokeWidth="4.2" />
          </>
        ) : (
          <>
            <path
              d={`M26,-168 L62,${-114 - armWave}`}
              fill="none"
              stroke={C.ink}
              strokeWidth="5.8"
              strokeLinecap="round"
            />
            <circle cx="64" cy={-110 - armWave} r="10" fill="#FFFDF8" stroke={C.ink} strokeWidth="4.2" />
          </>
        )}

        {/* Head with subtle bob */}
        <g transform={`translate(0, ${breath * 0.35})`}>
          {kind === "ancient" && (
            <path
              d="M-52,-228 Q-64,-274 -34,-296 L-18,-312 L0,-294 L18,-314 L38,-292 Q64,-272 52,-226 L38,-208 L-38,-208 Z"
              fill="#4A2E19"
              stroke={C.ink}
              strokeWidth="4.8"
              strokeLinejoin="round"
            />
          )}
          <ellipse cx="0" cy="-240" rx="48" ry="46" fill="#FFFDF8" stroke={C.ink} strokeWidth="5" />
          {kind === "ancient" ? (
            <path
              d="M-44,-258 L-24,-278 L-8,-264 L10,-280 L26,-264 L44,-270 Q30,-296 0,-294 Q-32,-294 -44,-258 Z"
              fill="#4A2E19"
              stroke={C.ink}
              strokeWidth="4.2"
              strokeLinejoin="round"
            />
          ) : (
            <path
              d="M-38,-266 Q-6,-302 34,-280 Q44,-266 34,-260 Q6,-276 -38,-266 Z"
              fill="#262930"
              stroke={C.ink}
              strokeWidth="4"
            />
          )}

          {/* Blinking Eyes */}
          {blink ? (
            <>
              <line x1="-22" y1="-246" x2="-6" y2="-246" stroke={C.ink} strokeWidth="4.5" strokeLinecap="round" />
              <line x1="8" y1="-246" x2="24" y2="-246" stroke={C.ink} strokeWidth="4.5" strokeLinecap="round" />
            </>
          ) : (
            <>
              <circle cx="-14" cy="-246" r={mood === "shock" ? 10 : 7.5} fill="#FFF" stroke={C.ink} strokeWidth="3.8" />
              <circle cx="-12" cy="-246" r="3.4" fill={C.ink} />
              <circle cx="15" cy="-246" r={mood === "shock" ? 10 : 7.5} fill="#FFF" stroke={C.ink} strokeWidth="3.8" />
              <circle cx="17" cy="-246" r="3.4" fill={C.ink} />
            </>
          )}

          {/* Expressive Mouth */}
          {mood === "smile" ? (
            <>
              <path
                d="M-22,-220 Q0,-198 22,-220 Z"
                fill="#FFFFFF"
                stroke={C.ink}
                strokeWidth="3.8"
                strokeLinejoin="round"
              />
              {/* Sparkling ancient teeth glint */}
              {kind === "ancient" && (
                <g transform={`translate(28, -220) scale(${0.7 + Math.abs(Math.sin(f * 0.2)) * 0.6})`}>
                  <path d="M0,-14 L3,-3 L14,0 L3,3 L0,14 L-3,3 L-14,0 L-3,-3 Z" fill="#FBBF24" />
                </g>
              )}
            </>
          ) : mood === "pain" ? (
            <>
              <path d="M-18,-214 Q0,-228 18,-214" fill="none" stroke={C.ink} strokeWidth="4.2" strokeLinecap="round" />
              <circle cx="36" cy="-222" r="14" fill="rgba(230,57,70,0.35)" />
              <path
                d="M52,-248 L66,-262 M58,-228 L76,-228 M52,-208 L66,-194"
                stroke={C.red}
                strokeWidth="4.5"
                strokeLinecap="round"
              />
            </>
          ) : mood === "shock" ? (
            <ellipse cx="1" cy="-216" rx="10" ry="13" fill={C.red} stroke={C.ink} strokeWidth="3.8" />
          ) : (
            <path
              d={`M-14,${-218 + chewJaw * 0.4} Q0,${-210 + chewJaw} 14,${-218 + chewJaw * 0.4}`}
              fill="none"
              stroke={C.ink}
              strokeWidth="4.2"
              strokeLinecap="round"
            />
          )}
        </g>
      </g>
    </g>
  );
};

/* ---------------- 1. Interactive Physical Hook: Live Dental X-Ray Jaw Scanner ---------------- */
const JawXrayHook: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const scanX = interpolate(f % 75, [0, 75], [340, 1580]);
  const pulse = 1 + Math.sin(f * 0.25) * 0.14;
  const enter = prog(f, 0, 12, E.snap);

  // 14 upper + lower teeth along a clean arch
  const teeth = Array.from({ length: 12 }, (_, i) => {
    const angle = -Math.PI * 0.85 + (i / 11) * Math.PI * 0.7;
    const tx = 960 + Math.cos(angle) * 330;
    const ty = 640 + Math.sin(angle) * 210;
    const isMolar = i <= 1 || i >= 10;
    return { tx, ty, isMolar, idx: i };
  });

  return (
    <AbsoluteFill>
      <LivingGround dark />
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0 }}>
        {/* Arch silhouette */}
        <g transform={`translate(960,590) scale(${interpolate(enter, [0, 1], [1.18, 1])}) translate(-960,-590)`}>
          <path
            d="M 590 660 Q 590 360 960 360 Q 1330 360 1330 660"
            fill="none"
            stroke="rgba(56, 189, 248, 0.35)"
            strokeWidth="76"
            strokeLinecap="round"
          />
          {teeth.map(({ tx, ty, isMolar, idx }) => (
            <g key={idx}>
              <rect
                x={tx - 24}
                y={ty - 24}
                width="48"
                height="50"
                rx="14"
                fill={isMolar ? "#FEF08A" : "#E0F2FE"}
                stroke={isMolar ? C.red : "#38BDF8"}
                strokeWidth={isMolar ? 5 : 3.5}
              />
              {isMolar && (
                <circle
                  cx={tx}
                  cy={ty}
                  r={46 * pulse}
                  fill="none"
                  stroke={C.red}
                  strokeWidth="4"
                  opacity={0.75}
                />
              )}
            </g>
          ))}
          {/* Live vertical cyan scanner beam sweeping across jaw */}
          <rect x={scanX - 3} y="290" width="6" height="460" fill="#38BDF8" opacity="0.9" />
          <rect x={scanX - 55} y="290" width="55" height="460" fill="url(#scanGrad)" opacity="0.35" />
          <defs>
            <linearGradient id="scanGrad" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#38BDF8" stopOpacity="0" />
              <stop offset="100%" stopColor="#38BDF8" stopOpacity="1" />
            </linearGradient>
          </defs>
        </g>
      </svg>
      <div
        style={{
          position: "absolute",
          top: 96,
          left: 120,
          right: 120,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 16,
        }}
      >
        <KineticText
          text={data.headline || "RUN YOUR TONGUE"}
          size={92}
          color={C.white}
          accentWord={data.accent || "TONGUE"}
          accentColor="#38BDF8"
        />
        {data.sub && (
          <KineticText text={data.sub} startFrame={8} size={46} color="#94A3B8" />
        )}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 2. Animated Character Contrast (Live Brushing / Pain vs Sparkling Ancient Grin) ---------------- */
const CharacterContrast: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const split = Boolean(data.split);
  const slashP = prog(f, 12, 10, E.snap);
  const enterL = prog(f, 0, 10, E.snap);
  const enterR = prog(f, 6, 10, E.snap);

  return (
    <AbsoluteFill>
      <LivingGround warm />
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0 }}>
        {split ? (
          <>
            <line
              x1="960"
              y1="140"
              x2="960"
              y2={140 + 820 * prog(f, 0, 14, E.snap)}
              stroke={C.ink}
              strokeWidth="5"
              strokeDasharray="16 14"
              opacity="0.35"
            />
            <g transform={`translate(${interpolate(enterL, [0, 1], [-120, 0])}, 0)`}>
              <AnimatedHuman
                x={480}
                y={880}
                scale={1.85}
                kind={data.leftKind || "modern"}
                mood={data.leftMood || "brush"}
              />
            </g>
            <g transform={`translate(${interpolate(enterR, [0, 1], [120, 0])}, 0)`}>
              <AnimatedHuman
                x={1440}
                y={880}
                scale={1.85}
                kind={data.rightKind || "ancient"}
                mood={data.rightMood || "smile"}
                flip
              />
            </g>
          </>
        ) : (
          <>
            <g transform={`translate(${interpolate(enterL, [0, 1], [-80, 0])}, 0)`}>
              <AnimatedHuman
                x={data.showCrossProp ? 630 : 960}
                y={900}
                scale={2.05}
                kind={data.kind || "ancient"}
                mood={data.mood || "smile"}
              />
            </g>
            {data.showCrossProp && (
              <g transform="translate(1320, 520)">
                {/* Hand-drawn Toothbrush + Tube */}
                <rect x="-150" y="-22" width="260" height="34" rx="14" fill="#38BDF8" stroke={C.ink} strokeWidth="5.5" />
                <rect x="65" y="-64" width="66" height="42" rx="8" fill="#FFFFFF" stroke={C.ink} strokeWidth="5" />
                <line x1="82" y1="-64" x2="82" y2="-22" stroke={C.ink} strokeWidth="3.5" />
                <line x1="100" y1="-64" x2="100" y2="-22" stroke={C.ink} strokeWidth="3.5" />
                <line x1="118" y1="-64" x2="118" y2="-22" stroke={C.ink} strokeWidth="3.5" />
                {/* Live stroke-animated red X */}
                <line
                  x1="-175"
                  y1="-145"
                  x2={-175 + 350 * Math.min(1, slashP * 2)}
                  y2={-145 + 290 * Math.min(1, slashP * 2)}
                  stroke={C.red}
                  strokeWidth="20"
                  strokeLinecap="round"
                />
                {slashP > 0.5 && (
                  <line
                    x1="175"
                    y1="-145"
                    x2={175 - 350 * ((slashP - 0.5) * 2)}
                    y2={-145 + 290 * ((slashP - 0.5) * 2)}
                    stroke={C.red}
                    strokeWidth="20"
                    strokeLinecap="round"
                  />
                )}
              </g>
            )}
          </>
        )}
      </svg>

      {split ? (
        <>
          <div style={{ position: "absolute", top: 96, left: 60, width: 840 }}>
            <KineticText text={data.leftLabel || "MODERN YOU"} size={64} color={C.ink} />
          </div>
          <div style={{ position: "absolute", top: 96, right: 60, width: 840 }}>
            <KineticText text={data.rightLabel || "30,000 BC"} size={64} color={C.emerald} />
          </div>
        </>
      ) : (
        <div style={{ position: "absolute", top: 88, left: 120, right: 120 }}>
          <KineticText
            text={data.headline || "ZERO TOOTHBRUSHES"}
            size={84}
            color={C.ink}
            accentWord={data.accent || "ZERO"}
            accentColor={C.red}
          />
        </div>
      )}
    </AbsoluteFill>
  );
};

/* ---------------- 3. Live Counting Hero Stat & Animated Bar Surge ---------------- */
const CounterReveal: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const countP = prog(f, 4, 24, E.snap);
  const valA = Math.round((Number(data.valueA ?? 2)) * countP);
  const valB = data.valueB !== undefined ? Math.round(Number(data.valueB) * countP) : null;
  const suffix = data.suffix || "%";
  const lineLen = 680;
  const drawP = prog(f, 10, 14, E.snap);

  return (
    <AbsoluteFill>
      <LivingGround dark={Boolean(data.dark)} warm={!data.dark} />
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          padding: "0 130px",
          gap: 36,
        }}
      >
        <KineticText
          text={data.label || "CAVITY RATE JUMP"}
          size={54}
          color={data.dark ? "#94A3B8" : C.inkSoft}
        />

        {valB !== null ? (
          <div style={{ display: "flex", gap: 110, alignItems: "flex-end", width: "100%", justifyContent: "center" }}>
            {/* Bar A */}
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", width: 460 }}>
              <div
                style={{
                  fontFamily: SANS,
                  fontWeight: 800,
                  fontSize: 158,
                  color: C.emerald,
                  lineHeight: 0.95,
                  letterSpacing: "-0.04em",
                }}
              >
                {valA}
                {suffix}
              </div>
              <div
                style={{
                  width: "100%",
                  height: 36,
                  background: "rgba(20,24,31,0.1)",
                  borderRadius: 18,
                  overflow: "hidden",
                  marginTop: 18,
                  border: `4px solid ${C.ink}`,
                }}
              >
                <div
                  style={{
                    width: `${Math.max(4, Math.min(100, valA))}%`,
                    height: "100%",
                    background: C.emerald,
                  }}
                />
              </div>
              <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 38, color: data.dark ? C.white : C.ink, marginTop: 18 }}>
                {data.nameA || "Paleolithic Foragers"}
              </div>
            </div>

            {/* Arrow */}
            <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 92, color: C.amber, paddingBottom: 60 }}>→</div>

            {/* Bar B */}
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", width: 460 }}>
              <div
                style={{
                  fontFamily: SANS,
                  fontWeight: 800,
                  fontSize: 158,
                  color: C.red,
                  lineHeight: 0.95,
                  letterSpacing: "-0.04em",
                }}
              >
                {valB}
                {suffix}
              </div>
              <div
                style={{
                  width: "100%",
                  height: 36,
                  background: "rgba(20,24,31,0.1)",
                  borderRadius: 18,
                  overflow: "hidden",
                  marginTop: 18,
                  border: `4px solid ${C.ink}`,
                }}
              >
                <div
                  style={{
                    width: `${Math.max(4, Math.min(100, valB))}%`,
                    height: "100%",
                    background: C.red,
                  }}
                />
              </div>
              <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 38, color: data.dark ? C.white : C.ink, marginTop: 18 }}>
                {data.nameB || "Modern Adults"}
              </div>
            </div>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div
              style={{
                fontFamily: SANS,
                fontWeight: 800,
                fontSize: 215,
                color: data.color || C.red,
                lineHeight: 0.94,
                letterSpacing: "-0.04em",
              }}
            >
              {data.prefix || ""}
              {valA.toLocaleString()}
              {suffix}
            </div>
            <svg width={lineLen} height="30" style={{ marginTop: 8 }}>
              <path
                d={`M 10 18 Q ${lineLen / 2} 2 ${lineLen - 10} 18`}
                fill="none"
                stroke={C.amber}
                strokeWidth="12"
                strokeLinecap="round"
                strokeDasharray={lineLen}
                strokeDashoffset={lineLen * (1 - drawP)}
              />
            </svg>
          </div>
        )}

        {data.caption && (
          <div style={{ maxWidth: 1280, textAlign: "center" }}>
            <KineticText text={data.caption} startFrame={12} size={46} color={data.dark ? "#E2E8F0" : C.ink} />
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 4. LIVE INTERACTIVE AUDIENCE QUIZ (3-2-1 Countdown Ring + Option Reveal!) ---------------- */
const InteractiveQuiz: React.FC<{ data: Record<string, any>; durFrames: number }> = ({ data, durFrames }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const options: { key: string; text: string }[] = data.options || [
    { key: "A", text: "Eating raw meat" },
    { key: "B", text: "Freezing Ice Age cold" },
    { key: "C", text: "Inventing farming" },
  ];
  const answer = String(data.answer || "C").toUpperCase();
  const revealFrame = Math.min(durFrames - 22, Math.max(45, Math.round(durFrames * 0.66)));
  const revealed = f >= revealFrame;
  const secsLeft = Math.max(0, Math.ceil((revealFrame - f) / fps));
  const ringP = Math.min(1, f / Math.max(1, revealFrame));
  const circ = 2 * Math.PI * 56;

  return (
    <AbsoluteFill>
      <LivingGround dark />
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          padding: "70px 150px",
          gap: 38,
        }}
      >
        {/* Top Row: Question + Live Countdown Ring */}
        <div style={{ display: "flex", alignItems: "center", gap: 48, width: "100%", justifyContent: "space-between" }}>
          <div style={{ flex: 1 }}>
            <KineticText
              text={data.question || "WHAT DESTROYED HUMAN TEETH?"}
              size={66}
              color={C.white}
              accentWord="DESTROYED"
              accentColor={C.amber}
              align="left"
            />
          </div>
          <svg width="144" height="144" viewBox="0 0 144 144">
            <circle cx="72" cy="72" r="56" fill="rgba(255,255,255,0.06)" stroke="rgba(255,255,255,0.18)" strokeWidth="10" />
            <circle
              cx="72"
              cy="72"
              r="56"
              fill="none"
              stroke={revealed ? C.emerald : C.amber}
              strokeWidth="10"
              strokeLinecap="round"
              strokeDasharray={circ}
              strokeDashoffset={circ * ringP}
              transform="rotate(-90 72 72)"
            />
            <text
              x="72"
              y="88"
              textAnchor="middle"
              fontFamily={SANS}
              fontWeight="800"
              fontSize="52"
              fill={revealed ? C.emerald : C.white}
            >
              {revealed ? "✓" : secsLeft}
            </text>
          </svg>
        </div>

        {/* 3 Interactive Option Bars */}
        <div style={{ display: "flex", flexDirection: "column", gap: 22, width: "100%" }}>
          {options.map((opt, idx) => {
            const ent = prog(f, 4 + idx * 5, 10, E.snap);
            const isWin = opt.key.toUpperCase() === answer;
            const winPop = revealed && isWin ? spring({ frame: f - revealFrame, fps, config: { damping: 14, stiffness: 220 } }) : 0;
            const bg = revealed
              ? isWin
                ? "rgba(22, 163, 109, 0.28)"
                : "rgba(255,255,255,0.04)"
              : "rgba(255,255,255,0.08)";
            const border = revealed ? (isWin ? C.emerald : "rgba(255,255,255,0.12)") : "rgba(255,255,255,0.28)";
            return (
              <div
                key={opt.key}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 28,
                  padding: "24px 36px",
                  borderRadius: 22,
                  background: bg,
                  border: `4px solid ${border}`,
                  transform: `translateX(${interpolate(ent, [0, 1], [-90, 0])}px) scale(${1 + winPop * 0.035})`,
                  opacity: revealed && !isWin ? 0.42 : ent,
                }}
              >
                <div
                  style={{
                    width: 68,
                    height: 68,
                    borderRadius: 16,
                    background: revealed && isWin ? C.emerald : C.amber,
                    color: C.ink,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontFamily: SANS,
                    fontWeight: 800,
                    fontSize: 40,
                  }}
                >
                  {opt.key}
                </div>
                <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 44, color: C.white, flex: 1 }}>
                  {opt.text}
                </div>
                {revealed && isWin && (
                  <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 40, color: C.emerald }}>
                    CORRECT ✓
                  </div>
                )}
              </div>
            );
          })}
        </div>

        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 34, color: C.amber }}>
          {revealed
            ? data.revealNote || "Drop in the comments if you nailed it!"
            : "Comment A, B, or C before the timer hits zero!"}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 5. Animated World Map with Pulsing Radar Pins & Live Route Arcs ---------------- */
const MAP_COORDS: Record<string, [number, number]> = {
  spain: [805, 365],
  denmark: [875, 255],
  "fertile crescent": [1055, 420],
  tanzania: [995, 625],
  europe: [875, 305],
  africa: [930, 560],
  usa: [350, 355],
};

const WorldMapPulse: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const pins: { region: string; label: string; year?: string }[] = data.pins || [
    { region: "fertile crescent", label: "Fertile Crescent", year: "10,000 BCE" },
  ];
  const enter = prog(f, 0, 12, E.snap);
  const pulse = (f % 36) / 36;

  return (
    <AbsoluteFill>
      <LivingGround warm />
      <svg
        width="1920"
        height="1080"
        style={{
          position: "absolute",
          inset: 0,
          transform: `scale(${interpolate(enter, [0, 1], [1.08, 1])})`,
        }}
      >
        <g opacity="0.92">
          <path d="M180,250 L315,215 L455,240 L505,325 L445,410 L395,465 L350,498 L285,425 L235,390 L195,325 Z" fill="#8EA67B" stroke={C.ink} strokeWidth="4" strokeLinejoin="round" />
          <path d="M515,175 L630,160 L655,240 L560,270 Z" fill="#8EA67B" stroke={C.ink} strokeWidth="4" strokeLinejoin="round" />
          <path d="M410,525 L515,555 L575,645 L535,785 L475,895 L430,870 L425,725 L380,615 Z" fill="#8EA67B" stroke={C.ink} strokeWidth="4" strokeLinejoin="round" />
          <path d="M780,235 L920,210 L995,265 L965,355 L870,385 L785,370 L750,315 Z" fill="#8EA67B" stroke={C.ink} strokeWidth="4" strokeLinejoin="round" />
          <path d="M775,408 L935,398 L1055,485 L1040,605 L975,765 L905,805 L855,705 L840,585 L750,525 Z" fill="#8EA67B" stroke={C.ink} strokeWidth="4" strokeLinejoin="round" />
          <path d="M985,215 L1305,195 L1550,245 L1575,365 L1465,475 L1375,545 L1295,505 L1230,560 L1155,475 L1065,465 L975,385 Z" fill="#8EA67B" stroke={C.ink} strokeWidth="4" strokeLinejoin="round" />
          <path d="M1405,655 L1575,645 L1625,745 L1555,825 L1425,805 L1385,735 Z" fill="#8EA67B" stroke={C.ink} strokeWidth="4" strokeLinejoin="round" />
        </g>

        {/* Animated dashed connecting line between pins if >=2 */}
        {pins.length >= 2 &&
          pins.slice(0, -1).map((p, idx) => {
            const [x1, y1] = MAP_COORDS[p.region.toLowerCase()] || [930, 560];
            const [x2, y2] = MAP_COORDS[pins[idx + 1].region.toLowerCase()] || [875, 305];
            const arcP = prog(f, 8 + idx * 8, 16, E.snap);
            return (
              <line
                key={idx}
                x1={x1}
                y1={y1}
                x2={x1 + (x2 - x1) * arcP}
                y2={y1 + (y2 - y1) * arcP}
                stroke={C.red}
                strokeWidth="6"
                strokeDasharray="14 10"
              />
            );
          })}

        {pins.map((p, idx) => {
          const [px, py] = MAP_COORDS[p.region.toLowerCase()] || [930, 560];
          const pop = prog(f, 4 + idx * 7, 10, E.snap);
          return (
            <g key={idx} transform={`translate(${px},${py}) scale(${pop})`}>
              <circle r={18 + pulse * 48} fill="none" stroke={C.red} strokeWidth="4.5" opacity={1 - pulse} />
              <circle r="18" fill={C.red} stroke={C.ink} strokeWidth="4.5" />
              <rect x="-155" y="-92" width="310" height="60" rx="14" fill={C.ink} />
              <text x="0" y="-53" textAnchor="middle" fontFamily={SANS} fontWeight="800" fontSize="30" fill={C.white}>
                {p.label}
              </text>
              {p.year && (
                <text x="0" y="54" textAnchor="middle" fontFamily={SANS} fontWeight="800" fontSize="30" fill={C.red}>
                  {p.year}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      <div style={{ position: "absolute", top: 68, left: 100, right: 100 }}>
        <KineticText text={data.title || "ARCHAEOLOGICAL EVIDENCE"} size={72} color={C.ink} />
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 6. Live Microscope Bacteria + Acid Attack Animation ---------------- */
const MicroscopeBacteria: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const zoomP = prog(f, 0, 12, E.snap);
  const bugs = [
    { bx: 840, by: 460, ph: 0 },
    { bx: 1050, by: 430, ph: 1.4 },
    { bx: 940, by: 540, ph: 2.8 },
    { bx: 780, by: 570, ph: 4.1 },
    { bx: 1110, by: 560, ph: 5.2 },
  ];
  return (
    <AbsoluteFill>
      <LivingGround dark />
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0 }}>
        <defs>
          <clipPath id="scopeClip">
            <circle cx="960" cy="575" r="340" />
          </clipPath>
        </defs>
        <g transform={`translate(960,575) scale(${interpolate(zoomP, [0, 1], [1.28, 1])}) translate(-960,-575)`}>
          <circle cx="960" cy="575" r="345" fill="#0B2229" stroke="#38BDF8" strokeWidth="10" />
          <g clipPath="url(#scopeClip)">
            {/* Enamel floor being dissolved */}
            <path
              d="M 600 710 Q 780 680 960 715 Q 1140 745 1320 700 L 1320 960 L 600 960 Z"
              fill="#FEF9C3"
              stroke={C.ink}
              strokeWidth="6"
            />
            {/* Expanding dark cavity pit */}
            <ellipse
              cx="960"
              cy="730"
              rx={35 + prog(f, 8, 45, E.glide) * 78}
              ry={18 + prog(f, 8, 45, E.glide) * 38}
              fill="#3F2E21"
            />
            {/* Wiggling Streptococcus mutans bacteria + falling acid drops */}
            {bugs.map((b, i) => {
              const wx = b.bx + Math.sin(f * 0.2 + b.ph) * 24;
              const wy = b.by + Math.cos(f * 0.25 + b.ph) * 18;
              const dropY = (f * 6 + i * 35) % 190;
              return (
                <g key={i}>
                  <circle cx={wx} cy={wy + 35 + dropY} r="7" fill="#A3E635" opacity={1 - dropY / 190} />
                  <g transform={`translate(${wx},${wy}) rotate(${Math.sin(f * 0.3 + b.ph) * 20})`}>
                    <ellipse cx="-18" cy="0" rx="22" ry="18" fill="#84CC16" stroke={C.ink} strokeWidth="4" />
                    <ellipse cx="18" cy="0" rx="22" ry="18" fill="#84CC16" stroke={C.ink} strokeWidth="4" />
                    <circle cx="-18" cy="-4" r="4" fill={C.ink} />
                    <circle cx="18" cy="-4" r="4" fill={C.ink} />
                  </g>
                </g>
              );
            })}
          </g>
          {/* Microscope reticle ticks */}
          <line x1="615" y1="575" x2="665" y2="575" stroke="#38BDF8" strokeWidth="4" />
          <line x1="1255" y1="575" x2="1305" y2="575" stroke="#38BDF8" strokeWidth="4" />
        </g>
      </svg>
      <div style={{ position: "absolute", top: 72, left: 120, right: 120 }}>
        <KineticText
          text={data.headline || "STARCH → SUGAR → ACID"}
          size={78}
          color={C.white}
          accentWord="ACID"
          accentColor="#A3E635"
        />
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 7. Animated Jaw Shrinkage Evolutionary Morph (Wide U -> Narrow Crowded!) ---------------- */
const JawMorphXray: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const morphP = prog(f, 12, 34, E.snap);
  const archRx = interpolate(morphP, [0, 1], [360, 235]);
  const teeth = Array.from({ length: 10 }, (_, i) => {
    const a = -Math.PI * 0.88 + (i / 9) * Math.PI * 0.76;
    const tx = 960 + Math.cos(a) * archRx;
    const ty = 665 + Math.sin(a) * 245;
    const isWisdom = i === 0 || i === 9;
    const tilt = isWisdom ? morphP * (i === 0 ? 48 : -48) : (i % 2 === 0 ? 1 : -1) * morphP * 14;
    return { tx, ty, isWisdom, tilt, i };
  });

  return (
    <AbsoluteFill>
      <LivingGround dark />
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0 }}>
        {/* Animated shrinking jaw arch */}
        <path
          d={`M ${960 - archRx} 710 Q ${960 - archRx} 360 960 360 Q ${960 + archRx} 360 ${960 + archRx} 710`}
          fill="none"
          stroke={morphP > 0.5 ? "rgba(230,57,70,0.4)" : "rgba(22,163,109,0.4)"}
          strokeWidth="84"
          strokeLinecap="round"
        />
        {/* Inward squeeze arrows */}
        {morphP > 0.15 && (
          <>
            <path d="M 420 580 L 535 580" stroke={C.red} strokeWidth="12" strokeLinecap="round" />
            <polygon points="525,555 570,580 525,605" fill={C.red} />
            <path d="M 1500 580 L 1385 580" stroke={C.red} strokeWidth="12" strokeLinecap="round" />
            <polygon points="1395,555 1350,580 1395,605" fill={C.red} />
          </>
        )}
        {teeth.map(({ tx, ty, isWisdom, tilt, i }) => (
          <g key={i} transform={`translate(${tx},${ty}) rotate(${tilt})`}>
            <rect
              x="-28"
              y="-28"
              width="56"
              height="56"
              rx="14"
              fill={isWisdom && morphP > 0.45 ? "#FCA5A5" : "#F8FAFC"}
              stroke={isWisdom && morphP > 0.45 ? C.red : C.ink}
              strokeWidth="5"
            />
          </g>
        ))}
      </svg>
      <div style={{ position: "absolute", top: 76, left: 100, right: 100 }}>
        <KineticText
          text={data.headline || "32 TEETH. 28-TOOTH JAW."}
          size={84}
          color={C.white}
          accentWord="28-TOOTH"
          accentColor={C.red}
        />
      </div>
      <div style={{ position: "absolute", bottom: 72, left: 120, right: 120, textAlign: "center" }}>
        <KineticText
          text={data.sub || "Soft food shrank our jaws — but not our teeth."}
          startFrame={14}
          size={44}
          color="#CBD5E1"
        />
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 8. Artifact Spotlight (Birch Tar DNA Gum / Bone Toothpick / Miswak Chew Twig) ---------------- */
const ArtifactEvidence: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const ent = prog(f, 0, 12, E.snap);
  const floatY = Math.sin(f * 0.1) * 12;
  const kind = String(data.artifact || "birch_gum").toLowerCase();

  return (
    <AbsoluteFill>
      <LivingGround warm />
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0 }}>
        <g transform={`translate(960, ${535 + floatY}) scale(${interpolate(ent, [0, 1], [1.22, 1])})`}>
          <circle r="245" fill="rgba(244,162,54,0.16)" stroke={C.amber} strokeWidth="5" strokeDasharray="16 12" />
          {kind === "toothpick" ? (
            <>
              {/* Grooved Neanderthal Molar + Wooden Pick */}
              <path
                d="M-95,-90 Q-30,-125 35,-90 Q115,-120 115,-20 Q115,65 85,140 L30,75 L-25,140 L-85,70 Q-115,-10 -95,-90 Z"
                fill="#FFFDF5"
                stroke={C.ink}
                strokeWidth="7"
                strokeLinejoin="round"
              />
              {/* Animated toothpick sliding */}
              <line
                x1={-210 + Math.sin(f * 0.25) * 18}
                y1="-30"
                x2={175 + Math.sin(f * 0.25) * 18}
                y2="-68"
                stroke="#8B5A2B"
                strokeWidth="16"
                strokeLinecap="round"
              />
              <line x1="-80" y1="-44" x2="10" y2="-52" stroke={C.red} strokeWidth="6" strokeDasharray="8 6" />
            </>
          ) : kind === "miswak" ? (
            <>
              {/* Frayed Miswak Chew Twig + Natural Antibacterial Sparkles */}
              <rect x="-210" y="-22" width="320" height="44" rx="16" fill="#9C6B3B" stroke={C.ink} strokeWidth="6" />
              {[-28, -14, 0, 14, 28].map((dy, idx) => (
                <line
                  key={idx}
                  x1="108"
                  y1={dy * 0.6}
                  x2="215"
                  y2={dy * 1.4}
                  stroke="#E8D29B"
                  strokeWidth="8"
                  strokeLinecap="round"
                />
              ))}
              {[0, 1, 2, 3].map((i) => {
                const sc = 0.6 + Math.abs(Math.sin(f * 0.2 + i)) * 0.7;
                return (
                  <g key={i} transform={`translate(${140 + (i % 2) * 85}, ${-95 + i * 55}) scale(${sc})`}>
                    <path d="M0,-16 L4,-4 L16,0 L4,4 L0,16 L-4,4 L-16,0 L-4,-4 Z" fill={C.emerald} />
                  </g>
                );
              })}
            </>
          ) : (
            <>
              {/* 5,700-Year-Old Birch Bark Pitch Gum + Animated Spinning DNA Helix */}
              <path
                d="M-145,-25 Q-155,-115 -45,-125 Q75,-135 145,-55 Q175,35 95,105 Q-25,135 -115,85 Q-165,45 -145,-25 Z"
                fill="#2D2621"
                stroke={C.ink}
                strokeWidth="7"
              />
              {/* Animated DNA strands rising from the birch tar */}
              {Array.from({ length: 12 }, (_, i) => {
                const y = -180 + i * 32;
                const x1 = Math.sin(f * 0.14 + i * 0.65) * 68;
                const x2 = -x1;
                return (
                  <g key={i}>
                    <line x1={x1} y1={y} x2={x2} y2={y} stroke="#38BDF8" strokeWidth="4" opacity="0.7" />
                    <circle cx={x1} cy={y} r="8" fill="#38BDF8" />
                    <circle cx={x2} cy={y} r="8" fill={C.amber} />
                  </g>
                );
              })}
            </>
          )}
        </g>
      </svg>

      <div style={{ position: "absolute", top: 72, left: 120, right: 120 }}>
        <KineticText
          text={data.title || "5,700-YEAR-OLD GUM"}
          size={80}
          color={C.ink}
          accentWord={data.accent || "5,700"}
          accentColor={C.red}
        />
      </div>
      <div style={{ position: "absolute", bottom: 72, left: 120, right: 120 }}>
        <KineticText text={data.sub || "Syltholm, Denmark — Natural Antiseptic Birch Pitch"} startFrame={10} size={42} color={C.inkSoft} />
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 9. Animated Drawing Timeline ---------------- */
const TimelineJourney: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const stops: { date: string; label: string; highlight?: boolean }[] = data.stops || [
    { date: "300,000 BC", label: "Wide Jaws" },
    { date: "49,000 BC", label: "Toothpicks" },
    { date: "10,000 BCE", label: "Farming Shift", highlight: true },
    { date: "TODAY", label: "90% Cavities", highlight: true },
  ];
  const lineP = prog(f, 0, 18, E.snap);
  const xs = stops.map((_, i) => 240 + (i * 1440) / Math.max(1, stops.length - 1));

  return (
    <AbsoluteFill>
      <LivingGround warm />
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0 }}>
        <line x1="160" y1="560" x2={160 + 1600 * lineP} y2="560" stroke={C.ink} strokeWidth="9" strokeLinecap="round" />
        {stops.map((st, i) => {
          const x = xs[i];
          const pop = prog(f, 5 + i * 5, 10, E.snap);
          const col = st.highlight ? C.red : C.emerald;
          return (
            <g key={i} transform={`translate(${x}, 560) scale(${pop})`}>
              <circle r="24" fill={col} stroke={C.ink} strokeWidth="5" />
              <text x="0" y="-58" textAnchor="middle" fontFamily={SANS} fontWeight="800" fontSize="42" fill={col}>
                {st.date}
              </text>
              <text x="0" y="92" textAnchor="middle" fontFamily={SANS} fontWeight="700" fontSize="38" fill={C.ink}>
                {st.label}
              </text>
            </g>
          );
        })}
      </svg>
      <div style={{ position: "absolute", top: 96, left: 100, right: 100 }}>
        <KineticText text={data.title || "THE 10,000-YEAR COLLAPSE"} size={84} color={C.ink} accentWord="COLLAPSE" accentColor={C.red} />
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 10. Living Multi-Layer Parallax Scene ---------------- */
const AnimatedScene: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const world = String(data.world || "savannah").toLowerCase();
  const cloudX = (f * 1.4) % 240;
  const flameH = Math.sin(f * 0.55) * 14;
  const sky = world === "farm" ? "#E8C58E" : world === "night" ? "#121E33" : "#7CB5D2";
  const ground = world === "farm" ? "#C99F4C" : world === "night" ? "#5A4A3A" : "#C4AC86";

  return (
    <AbsoluteFill>
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0 }}>
        <rect width="1920" height="630" fill={sky} />
        {/* Parallax drifting clouds */}
        {world !== "night" && (
          <g transform={`translate(${cloudX * 0.4}, 0)`}>
            <ellipse cx="260" cy="170" rx="115" ry="44" fill="#FFF" stroke={C.ink} strokeWidth="4.5" />
            <ellipse cx="1520" cy="210" rx="135" ry="48" fill="#FFF" stroke={C.ink} strokeWidth="4.5" />
          </g>
        )}
        <path d="M-20,630 Q480,530 960,605 Q1440,540 1940,615 L1940,1095 L-20,1095 Z" fill={ground} stroke={C.ink} strokeWidth="5" />

        {/* Swaying Wheat Stalks for Farming Scene OR Animated Flickering Campfire + Embers */}
        {world === "farm" ? (
          Array.from({ length: 14 }, (_, i) => {
            const wx = 120 + i * 135;
            const sway = Math.sin(f * 0.12 + i) * 14;
            return (
              <g key={i} transform={`translate(${wx}, 940)`}>
                <path d={`M0,0 Q${sway},-110 ${sway * 1.4},-210`} fill="none" stroke="#9A6B1E" strokeWidth="7" strokeLinecap="round" />
                <ellipse cx={sway * 1.4} cy="-215" rx="16" ry="34" fill="#F4C44E" stroke={C.ink} strokeWidth="3.5" />
              </g>
            );
          })
        ) : (
          <g transform="translate(1280, 915)">
            {/* Flickering campfire + rising embers */}
            <path
              d={`M-48,0 Q-58,-64 -18,-92 Q0,${-152 - flameH} 20,-90 Q58,-58 46,0 Z`}
              fill="#F26419"
              stroke={C.ink}
              strokeWidth="4.5"
            />
            <path d={`M-24,0 Q-26,-42 0,${-95 - flameH * 0.6} Q26,-42 24,0 Z`} fill="#FDE047" />
            {[0, 1, 2, 3].map((i) => {
              const ey = -120 - ((f * 4 + i * 55) % 240);
              const ex = Math.sin(f * 0.15 + i * 2) * 32;
              return <circle key={i} cx={ex} cy={ey} r="5" fill="#FDE047" opacity={Math.max(0, 1 + ey / 380)} />;
            })}
          </g>
        )}

        <AnimatedHuman
          x={world === "farm" ? 680 : 780}
          y={940}
          scale={1.82}
          kind={data.kind || "ancient"}
          mood={data.mood || "chew"}
        />
      </svg>

      {data.headline && (
        <div style={{ position: "absolute", top: 76, left: 100, right: 100 }}>
          <KineticText
            text={data.headline}
            size={78}
            color={world === "night" ? C.white : C.ink}
            accentWord={data.accent || ""}
            accentColor={C.red}
          />
        </div>
      )}
    </AbsoluteFill>
  );
};

/* ---------------- 11. Kinetic Thesis Slam (motionmaxxing speech-paced typography) ---------------- */
const KineticThesis: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const dark = Boolean(data.dark);
  const lineW = 460 * prog(f, 8, 12, E.snap);
  return (
    <AbsoluteFill>
      <LivingGround dark={dark} warm={!dark} />
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          padding: "0 160px",
          gap: 30,
        }}
      >
        <KineticText
          text={data.headline || "YOUR BODY NEVER FORGOT"}
          size={112}
          color={dark ? C.white : C.ink}
          accentWord={data.accent || ""}
          accentColor={dark ? C.amber : C.red}
        />
        <div style={{ width: lineW, height: 10, borderRadius: 5, background: dark ? C.amber : C.red }} />
        {data.sub && (
          <KineticText
            text={data.sub}
            startFrame={10}
            size={48}
            color={dark ? "#CBD5E1" : C.inkSoft}
            serif={Boolean(data.serifSub)}
          />
        )}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- 12. High-Engagement Interactive CTA / End-Card Bridge ---------------- */
const InteractiveCta: React.FC<{ data: Record<string, any> }> = ({ data }) => {
  const f = useCurrentFrame();
  const bounce = Math.sin(f * 0.22) * 8;
  return (
    <AbsoluteFill>
      <LivingGround dark />
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          padding: "0 150px",
          gap: 34,
        }}
      >
        <KineticText
          text={data.headline || "DID YOU GUESS C?"}
          size={104}
          color={C.white}
          accentWord={data.accent || "C?"}
          accentColor={C.emerald}
        />
        <KineticText
          text={data.sub || "Tell me below: do you still have your wisdom teeth?"}
          startFrame={8}
          size={48}
          color="#CBD5E1"
        />
        <div
          style={{
            marginTop: 22,
            padding: "20px 54px",
            borderRadius: 999,
            background: C.amber,
            color: C.ink,
            fontFamily: SANS,
            fontWeight: 800,
            fontSize: 40,
            transform: `translateY(${bounce}px)`,
          }}
        >
          {data.cta || "Comment Below + Subscribe for More ↓"}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Beat Wrapper with Motion Entry + 5-Frame Accelerating Exit ---------------- */
const BeatStage: React.FC<{ beat: MotionBeat; durFrames: number }> = ({ beat, durFrames }) => {
  const f = useCurrentFrame();
  const enterP = prog(f, 0, 7, E.snap);
  const exitStart = Math.max(12, durFrames - 5);
  const exitP = f >= exitStart ? E.exit((f - exitStart) / 5) : 0;

  // Cut-on-motion subtle entrance & exit scale/shake
  const sc = interpolate(enterP, [0, 1], [1.035, 1.0]) * interpolate(exitP, [0, 1], [1.0, 0.975]);
  const shakeX = beat.shake && f < 9 ? Math.sin(f * 2.4) * (9 - f) * 1.8 : 0;
  const shakeY = beat.shake && f < 9 ? Math.cos(f * 2.8) * (9 - f) * 1.4 : 0;

  const content = (() => {
    switch (beat.type) {
      case "jaw_xray_hook":
        return <JawXrayHook data={beat.data} />;
      case "character_contrast":
        return <CharacterContrast data={beat.data} />;
      case "counter_reveal":
        return <CounterReveal data={beat.data} />;
      case "interactive_quiz":
        return <InteractiveQuiz data={beat.data} durFrames={durFrames} />;
      case "world_map_pulse":
        return <WorldMapPulse data={beat.data} />;
      case "microscope_bacteria":
        return <MicroscopeBacteria data={beat.data} />;
      case "jaw_morph_xray":
        return <JawMorphXray data={beat.data} />;
      case "artifact_evidence":
        return <ArtifactEvidence data={beat.data} />;
      case "timeline_journey":
        return <TimelineJourney data={beat.data} />;
      case "animated_scene":
        return <AnimatedScene data={beat.data} />;
      case "interactive_cta":
        return <InteractiveCta data={beat.data} />;
      default:
        return <KineticThesis data={beat.data} />;
    }
  })();

  return (
    <AbsoluteFill style={{ transform: `translate(${shakeX}px, ${shakeY}px) scale(${sc})` }}>
      {content}
    </AbsoluteFill>
  );
};

export const PaintMotion: React.FC<PaintMotionProps> = ({ audio, beats }) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: C.slate }}>
      {audio ? <Audio src={staticFile(audio)} /> : null}
      {beats.map((b, i) => {
        const from = Math.max(0, Math.round(b.start * fps));
        const nextFrom = i + 1 < beats.length ? Math.round(beats[i + 1].start * fps) : Math.round(b.end * fps);
        const dur = Math.max(12, nextFrom - from);
        return (
          <Sequence key={b.id} from={from} durationInFrames={dur}>
            <BeatStage beat={b} durFrames={dur} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
