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

export type BeatMode =
  | "scene_clean"
  | "scene_red_x"
  | "scene_callout"
  | "white_thermometer"
  | "white_quiz"
  | "white_boot_vs"
  | "white_cold_trap"
  | "white_word_slam";

export interface Rea2DBeat {
  id: number;
  start: number;
  end: number;
  vo: string;
  mode: BeatMode;
  image?: string; // relative to studio/public/
  motion?: "snap_in" | "zoom_in" | "pan_slight" | "shake_shiver" | "pop_bounce";
  // scene_red_x
  xPos?: [number, number]; // percentage [left%, top%]
  xDelay?: number;
  // scene_callout
  calloutKind?: "question" | "check" | "arrow_left" | "upvote";
  calloutPos?: [number, number];
  calloutDelay?: number;
  // white_word_slam
  word?: string;
  subWord?: string;
  wordColor?: string;
  // white_quiz
  question?: string;
  options?: string[];
  correctIndices?: number[];
  revealOffset?: number;
}

export interface Rea2DSampleProps {
  title: string;
  duration: number;
  audioFile: string;
  beats: Rea2DBeat[];
}

export const rea2DSampleDefaults: Rea2DSampleProps = {
  title: "How Did Ancient Humans Survive -40°C Winters?",
  duration: 10,
  audioFile: "",
  beats: [],
};

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const easeOutCubic = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeOutBack = (x: number) => {
  const c1 = 1.70158;
  const c3 = c1 + 1;
  const u = clamp01(x) - 1;
  return 1 + c3 * u * u * u + c1 * u * u;
};

/** Hand-drawn bold comic Red X slamming over modern comforts (exact MackExplains Shot #2/#3 homage). */
const RedXOverlay: React.FC<{ xPct: number; yPct: number; localSec: number; delay: number }> = ({
  xPct,
  yPct,
  localSec,
  delay,
}) => {
  const u = clamp01((localSec - delay) / 0.22);
  if (u <= 0) return null;
  const s = 1.65 - 0.65 * easeOutBack(u);
  const stroke1 = clamp01((localSec - delay) / 0.14);
  const stroke2 = clamp01((localSec - delay - 0.09) / 0.14);
  return (
    <div
      style={{
        position: "absolute",
        left: `${xPct}%`,
        top: `${yPct}%`,
        transform: `translate(-50%, -50%) scale(${s.toFixed(3)})`,
        pointerEvents: "none",
      }}
    >
      <svg width="310" height="310" viewBox="0 0 310 310">
        <path
          d="M 42 46 L 268 264"
          stroke="#181414"
          strokeWidth="44"
          strokeLinecap="round"
          strokeDasharray="340"
          strokeDashoffset={340 * (1 - stroke1)}
        />
        <path
          d="M 42 46 L 268 264"
          stroke="#DC2626"
          strokeWidth="30"
          strokeLinecap="round"
          strokeDasharray="340"
          strokeDashoffset={340 * (1 - stroke1)}
        />
        <path
          d="M 264 42 L 46 268"
          stroke="#181414"
          strokeWidth="44"
          strokeLinecap="round"
          strokeDasharray="340"
          strokeDashoffset={340 * (1 - stroke2)}
        />
        <path
          d="M 264 42 L 46 268"
          stroke="#DC2626"
          strokeWidth="30"
          strokeLinecap="round"
          strokeDasharray="340"
          strokeDashoffset={340 * (1 - stroke2)}
        />
      </svg>
    </div>
  );
};

/** Hand-drawn comic callouts: floating ?, bold green checkmark, red pointing arrow, or green upvote! */
const ComicCallout: React.FC<{
  kind: "question" | "check" | "arrow_left" | "upvote";
  xPct: number;
  yPct: number;
  localSec: number;
  delay: number;
}> = ({ kind, xPct, yPct, localSec, delay }) => {
  const u = clamp01((localSec - delay) / 0.25);
  if (u <= 0) return null;
  const pop = easeOutBack(u);
  const bob = Math.sin(localSec * 5.2) * 8;

  return (
    <div
      style={{
        position: "absolute",
        left: `${xPct}%`,
        top: `${yPct}%`,
        transform: `translate(-50%, -50%) translateY(${bob.toFixed(1)}px) scale(${pop.toFixed(3)})`,
        pointerEvents: "none",
      }}
    >
      {kind === "question" && (
        <div
          style={{
            fontFamily: "'Comic Sans MS', 'Segoe Print', 'Impact', cursive, sans-serif",
            fontSize: 156,
            fontWeight: 900,
            color: "#18181B",
            textShadow: "4px 4px 0 #FFFFFF, -4px -4px 0 #FFFFFF, 4px -4px 0 #FFFFFF, -4px 4px 0 #FFFFFF",
          }}
        >
          ?
        </div>
      )}
      {kind === "check" && (
        <svg width="240" height="240" viewBox="0 0 240 240">
          <path
            d="M 42 126 L 98 182 L 204 54"
            fill="none"
            stroke="#141414"
            strokeWidth="38"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M 42 126 L 98 182 L 204 54"
            fill="none"
            stroke="#22C55E"
            strokeWidth="24"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      )}
      {kind === "arrow_left" && (
        <svg width="260" height="140" viewBox="0 0 260 140">
          <path
            d="M 240 70 L 42 70 M 96 24 L 32 70 L 96 116"
            fill="none"
            stroke="#141414"
            strokeWidth="30"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M 240 70 L 42 70 M 96 24 L 32 70 L 96 116"
            fill="none"
            stroke="#DC2626"
            strokeWidth="18"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      )}
      {kind === "upvote" && (
        <svg width="220" height="260" viewBox="0 0 220 260">
          <path
            d="M 110 24 L 194 114 L 146 114 L 146 234 L 74 234 L 74 114 L 26 114 Z"
            fill="#22C55E"
            stroke="#18181B"
            strokeWidth="14"
            strokeLinejoin="round"
          />
        </svg>
      )}
    </div>
  );
};

/** Pure-white MackExplains-style 2D thermometer drop diagram (Shot #22/#24 visual grammar). */
const WhiteThermometerScene: React.FC<{ localSec: number; beatDur: number }> = ({ localSec, beatDur }) => {
  const drop = easeOutCubic(clamp01((localSec - 0.15) / Math.min(1.5, beatDur * 0.58)));
  const temp = Math.round(interpolate(drop, [0, 1], [20, -40]));
  const fillH = interpolate(drop, [0, 1], [350, 72]);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#FAF9F5",
        justifyContent: "center",
        alignItems: "center",
        flexDirection: "row",
        gap: 110,
      }}
    >
      {/* Hand-drawn 2D Thermometer */}
      <svg width="260" height="620" viewBox="0 0 260 620">
        <rect x="92" y="40" width="76" height="430" rx="38" fill="#E2E8F0" stroke="#18181B" strokeWidth="14" />
        <rect
          x="108"
          y={460 - fillH}
          width="44"
          height={fillH + 20}
          rx="20"
          fill={temp < 0 ? "#2563EB" : "#EF4444"}
        />
        <circle cx="130" cy="512" r="76" fill={temp < 0 ? "#2563EB" : "#EF4444"} stroke="#18181B" strokeWidth="14" />
        {[110, 190, 270, 350, 420].map((yy, i) => (
          <line key={i} x1="176" y1={yy} x2="212" y2={yy} stroke="#18181B" strokeWidth="10" strokeLinecap="round" />
        ))}
      </svg>

      {/* Bold slamming red down-arrow + live plunging temperature */}
      <div style={{ textAlign: "left" }}>
        <div
          style={{
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 190,
            lineHeight: 0.95,
            color: temp < 0 ? "#1D4ED8" : "#DC2626",
            letterSpacing: 3,
          }}
        >
          {temp}°C
        </div>
        <div
          style={{
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 64,
            color: "#18181B",
            letterSpacing: 2,
            marginTop: 12,
          }}
        >
          ICE AGE NIGHTS
        </div>
        <svg width="380" height="90" viewBox="0 0 380 90" style={{ marginTop: 16 }}>
          <path
            d="M 10 45 L 330 45 M 280 12 L 342 45 L 280 78"
            fill="none"
            stroke="#DC2626"
            strokeWidth="18"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
    </AbsoluteFill>
  );
};

/** Pure-white 2D comic sunken cold-trap cave physics diagram (MackExplains Shot #24 style!). */
const WhiteColdTrapDiagram: React.FC<{ localSec: number; beatDur: number }> = ({ localSec }) => {
  const u = easeOutCubic(clamp01((localSec - 0.15) / 1.1));
  const pulse = Math.sin(localSec * 6) * 8;
  return (
    <AbsoluteFill style={{ backgroundColor: "#FAF9F5", justifyContent: "center", alignItems: "center" }}>
      <div
        style={{
          position: "absolute",
          top: 66,
          fontFamily: "'Impact', 'Arial Black', sans-serif",
          fontSize: 82,
          color: "#18181B",
          letterSpacing: 3,
        }}
      >
        THE SUNKEN COLD-TRAP GENIUS
      </div>
      <svg width="1520" height="720" viewBox="0 0 1520 720" style={{ marginTop: 70 }}>
        {/* Ground & sunken tunnel profile */}
        <path
          d="M 60 390 L 340 390 L 340 590 L 760 590 L 760 340 L 1440 340 L 1440 670 L 60 670 Z"
          fill="#D6C7B2"
          stroke="#18181B"
          strokeWidth="12"
          strokeLinejoin="round"
        />
        {/* Mammoth-bone dome roof */}
        <path
          d="M 620 420 C 660 80, 1410 80, 1440 340"
          fill="#F5E6C8"
          stroke="#18181B"
          strokeWidth="14"
        />
        {/* Warm raised sleeping loft */}
        <rect x="840" y="300" width="520" height="42" rx="14" fill="#92400E" stroke="#18181B" strokeWidth="10" />
        {/* Warm orange air rising */}
        <g opacity={u} transform={`translate(0, ${pulse * -0.5})`}>
          <circle cx="1110" cy="215" r="88" fill="rgba(249, 115, 22, 0.25)" />
          <path d="M 1050 280 L 1050 155 M 1020 190 L 1050 148 L 1080 190" fill="none" stroke="#EA580C" strokeWidth="16" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M 1180 280 L 1180 155 M 1150 190 L 1180 148 L 1210 190" fill="none" stroke="#EA580C" strokeWidth="16" strokeLinecap="round" strokeLinejoin="round" />
          <text x="1115" y="132" textAnchor="middle" fontFamily="Impact,Arial,sans-serif" fontSize="48" fill="#EA580C">WARM AIR TRAPPED UP (+18°C)</text>
        </g>
        {/* Blue cold air trapped down in the sunken entry */}
        <g opacity={u} transform={`translate(${pulse * 0.6}, 0)`}>
          <path d="M 120 330 Q 260 330 390 480 L 660 480" fill="none" stroke="#2563EB" strokeWidth="20" strokeLinecap="round" strokeDasharray="900" strokeDashoffset={900 * (1 - u)} />
          <path d="M 615 446 L 675 480 L 615 514" fill="none" stroke="#2563EB" strokeWidth="20" strokeLinecap="round" strokeLinejoin="round" />
          <text x="480" y="560" textAnchor="middle" fontFamily="Impact,Arial,sans-serif" fontSize="46" fill="#1D4ED8">HEAVY COLD AIR STUCK LOW (-40°C)</text>
        </g>
      </svg>
    </AbsoluteFill>
  );
};

/** Pure-white MackExplains Shot #15 comic punchline word slam (e.g. "FREEZING", "ACTUALLY WARMER", "HUMBLED"). */
const WhiteWordSlamScene: React.FC<{
  word: string;
  subWord?: string;
  wordColor?: string;
  localSec: number;
  isBootVs?: boolean;
}> = ({ word, subWord, wordColor = "#18181B", localSec, isBootVs }) => {
  const pop = easeOutBack(clamp01(localSec / 0.24));
  const checkPop = easeOutBack(clamp01((localSec - 0.55) / 0.24));
  return (
    <AbsoluteFill style={{ backgroundColor: "#FAF9F5", justifyContent: "center", alignItems: "center" }}>
      <div style={{ textAlign: "center", transform: `scale(${pop.toFixed(3)})` }}>
        <div
          style={{
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 158,
            lineHeight: 0.96,
            color: wordColor,
            letterSpacing: 4,
            textTransform: "uppercase",
          }}
        >
          {word}
        </div>
        {subWord && (
          <div
            style={{
              marginTop: 22,
              fontFamily: "'Comic Sans MS', 'Segoe UI', Arial, sans-serif",
              fontSize: 54,
              fontWeight: 900,
              color: "#52525B",
            }}
          >
            {subWord}
          </div>
        )}
        {isBootVs && (
          <div style={{ display: "flex", justifyContent: "center", alignItems: "center", gap: 96, marginTop: 48 }}>
            <div style={{ textAlign: "center", opacity: 0.55 }}>
              <div style={{ fontSize: 48, fontWeight: 900, fontFamily: "Impact,sans-serif", color: "#DC2626" }}>$400 FOAM BOOT</div>
              <div style={{ fontSize: 36, fontWeight: 700, fontFamily: "Segoe UI,sans-serif", color: "#52525B", marginTop: 8 }}>Traps Sweat → Cold Feet</div>
            </div>
            <div style={{ fontSize: 64, fontWeight: 900, fontFamily: "Impact,sans-serif", color: "#18181B" }}>VS</div>
            <div style={{ textAlign: "center", transform: `scale(${(0.85 + 0.15 * checkPop).toFixed(3)})` }}>
              <div style={{ fontSize: 52, fontWeight: 900, fontFamily: "Impact,sans-serif", color: "#16A34A" }}>✓ GRASS + REINDEER HIDE</div>
              <div style={{ fontSize: 36, fontWeight: 700, fontFamily: "Segoe UI,sans-serif", color: "#18181B", marginTop: 8 }}>Hollow Air Fibers = Instant Furnace</div>
            </div>
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

/** Snappy 2D Comic Interactive 3-2-1 Quiz Board (clean paper comic aesthetic, zero heavy dark boxes). */
const WhiteComicQuiz: React.FC<{ beat: Rea2DBeat; localSec: number; beatDur: number }> = ({
  beat,
  localSec,
  beatDur,
}) => {
  const revAt = beat.revealOffset ?? beatDur * 0.58;
  const revealed = localSec >= revAt;
  const cdFrac = clamp01((revAt - localSec) / Math.max(0.4, revAt - 0.25));
  const cdNum = Math.max(1, Math.min(3, Math.ceil(cdFrac * 3)));
  const opts = beat.options || ["Bonfire all night", "Buried hot river stones", "Sunken cold-trap tunnels"];
  const correct = new Set(beat.correctIndices || [1]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#FAF9F5", justifyContent: "center", alignItems: "center", padding: "70px 140px" }}>
      <div
        style={{
          width: "100%",
          border: "10px solid #18181B",
          borderRadius: 34,
          backgroundColor: "#FFFFFF",
          padding: "52px 66px",
          boxShadow: "18px 18px 0px #18181B",
          position: "relative",
        }}
      >
        {/* Top-right 3-2-1 comic timer */}
        <div
          style={{
            position: "absolute",
            top: 38,
            right: 48,
            width: 112,
            height: 112,
            borderRadius: "50%",
            border: `9px solid ${revealed ? "#16A34A" : "#DC2626"}`,
            backgroundColor: revealed ? "#DCFCE7" : "#FEF2F2",
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 64,
            color: revealed ? "#16A34A" : "#DC2626",
          }}
        >
          {revealed ? "✓" : cdNum}
        </div>

        <div
          style={{
            display: "inline-block",
            backgroundColor: "#FACC15",
            border: "5px solid #18181B",
            borderRadius: 12,
            padding: "8px 24px",
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 32,
            letterSpacing: 2,
            color: "#18181B",
            marginBottom: 22,
          }}
        >
          QUICK 3-SECOND GUESS!
        </div>

        <div
          style={{
            fontFamily: "'Impact', 'Arial Black', sans-serif",
            fontSize: 66,
            lineHeight: 1.08,
            color: "#18181B",
            maxWidth: "85%",
            marginBottom: 38,
          }}
        >
          {beat.question || "HOW DID CAVEMEN HEAT CAVES ALL NIGHT?"}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          {opts.map((opt, i) => {
            const isRight = correct.has(i);
            const bg = revealed ? (isRight ? "#DCFCE7" : "#F4F4F5") : "#FAF9F5";
            const borderCol = revealed ? (isRight ? "#16A34A" : "#A1A1AA") : "#18181B";
            return (
              <div
                key={i}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 26,
                  padding: "22px 30px",
                  borderRadius: 20,
                  border: `6px solid ${borderCol}`,
                  backgroundColor: bg,
                  opacity: revealed && !isRight ? 0.45 : 1,
                }}
              >
                <div
                  style={{
                    width: 62,
                    height: 62,
                    borderRadius: "50%",
                    backgroundColor: revealed && isRight ? "#16A34A" : "#18181B",
                    color: "#FFFFFF",
                    display: "flex",
                    justifyContent: "center",
                    alignItems: "center",
                    fontFamily: "'Impact', sans-serif",
                    fontSize: 38,
                    flexShrink: 0,
                  }}
                >
                  {["A", "B", "C"][i]}
                </div>
                <div
                  style={{
                    fontFamily: "'Segoe UI', Arial, sans-serif",
                    fontSize: 40,
                    fontWeight: 800,
                    color: "#18181B",
                    textDecoration: revealed && !isRight ? "line-through" : "none",
                  }}
                >
                  {opt}
                </div>
                {revealed && isRight && (
                  <div
                    style={{
                      marginLeft: "auto",
                      backgroundColor: "#16A34A",
                      color: "#FFFFFF",
                      padding: "8px 24px",
                      borderRadius: 12,
                      fontFamily: "'Impact', sans-serif",
                      fontSize: 34,
                      letterSpacing: 2,
                    }}
                  >
                    GENIUS! ✓
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Rea2DSample: React.FC<Rea2DSampleProps> = ({ audioFile, beats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  if (!beats || beats.length === 0) {
    return <AbsoluteFill style={{ backgroundColor: "#FAF9F5" }} />;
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

  // Subtle 2D comic cut pop & micro motion (authentic 2D animator rhythm, ZERO sluggish Ken Burns!)
  const popSpring = spring({ frame: localFrame, fps, config: { damping: 14, stiffness: 190 } });
  const prog = clamp01(localSec / beatDur);
  let scale = 1.0 + prog * 0.035;
  let tx = 0;
  let ty = 0;

  if (beat.motion === "snap_in") {
    scale = interpolate(popSpring, [0, 1], [1.08, 1.01]) + prog * 0.025;
  } else if (beat.motion === "zoom_in") {
    scale = interpolate(prog, [0, 1], [1.0, 1.09]);
  } else if (beat.motion === "pan_slight") {
    scale = 1.06;
    tx = interpolate(prog, [0, 1], [-18, 18]);
  } else if (beat.motion === "shake_shiver") {
    scale = 1.03;
    tx = Math.sin(sec * 42) * 5.5;
    ty = Math.cos(sec * 37) * 3.0;
  } else if (beat.motion === "pop_bounce") {
    scale = 0.96 + 0.05 * popSpring + prog * 0.02;
  }

  // Impact micro-shake when Red X slams!
  if (beat.mode === "scene_red_x") {
    const d = beat.xDelay ?? 0.35;
    if (localSec >= d && localSec < d + 0.25) {
      const u = 1 - (localSec - d) / 0.25;
      tx += Math.sin(sec * 75) * 14 * u;
      ty += Math.cos(sec * 62) * 10 * u;
    }
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#FAF9F5", overflow: "hidden" }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}

      {beat.mode === "white_thermometer" ? (
        <WhiteThermometerScene localSec={localSec} beatDur={beatDur} />
      ) : beat.mode === "white_cold_trap" ? (
        <WhiteColdTrapDiagram localSec={localSec} beatDur={beatDur} />
      ) : beat.mode === "white_quiz" ? (
        <WhiteComicQuiz beat={beat} localSec={localSec} beatDur={beatDur} />
      ) : beat.mode === "white_word_slam" || beat.mode === "white_boot_vs" ? (
        <WhiteWordSlamScene
          word={beat.word || "FREEZING"}
          subWord={beat.subWord}
          wordColor={beat.wordColor}
          localSec={localSec}
          isBootVs={beat.mode === "white_boot_vs"}
        />
      ) : (
        <AbsoluteFill>
          {beat.image && (
            <Img
              src={staticFile(beat.image)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `translate3d(${tx.toFixed(1)}px, ${ty.toFixed(1)}px, 0) scale(${scale.toFixed(4)})`,
                transformOrigin: "center center",
              }}
            />
          )}
          {beat.mode === "scene_red_x" && (
            <RedXOverlay
              xPct={(beat.xPos || [68, 52])[0]}
              yPct={(beat.xPos || [68, 52])[1]}
              localSec={localSec}
              delay={beat.xDelay ?? 0.35}
            />
          )}
          {beat.mode === "scene_callout" && beat.calloutKind && (
            <ComicCallout
              kind={beat.calloutKind}
              xPct={(beat.calloutPos || [62, 34])[0]}
              yPct={(beat.calloutPos || [62, 34])[1]}
              localSec={localSec}
              delay={beat.calloutDelay ?? 0.25}
            />
          )}
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
