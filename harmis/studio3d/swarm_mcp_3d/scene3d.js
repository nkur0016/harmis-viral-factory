// Studio-Grade 3D PBR Procedural Animation · Agent Swarm + MCP: 1 Brain, 10 Hands
// Float32 HDRI studio reflections + real cast shadows + WordBoundary-locked 3D mechanics (cue-driven, no hardcoded seconds)
import * as THREE from "three";

const qs = new URLSearchParams(location.search);
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

const TL = await (await fetch("./build/timeline.json")).json();
await document.fonts.ready;

const glCanvas = document.getElementById("gl");
const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 140);

function buildStudioHDRI() {
  const w = 512, h = 256, rgb = new Float32Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const u = x / w, v = y / h;
      let r = 0.08 + 0.36 * v, g = 0.10 + 0.40 * v, b = 0.15 + 0.52 * v;
      if (v > 0.76 && ((u > 0.12 && u < 0.42) || (u > 0.58 && u < 0.88))) { r = 3.1; g = 3.2; b = 3.5; }
      if (v > 0.38 && v < 0.74 && u > 0.48 && u < 0.56) { r = 3.4; g = 3.0; b = 2.6; }
      if (v > 0.40 && v < 0.72 && u > 0.82 && u < 0.89) { r = 1.9; g = 2.8; b = 3.9; }
      if (v > 0.33 && v < 0.39) { r *= 0.18; g *= 0.18; b *= 0.22; }
      const idx = 4 * (x + y * w);
      rgb[idx] = r; rgb[idx + 1] = g; rgb[idx + 2] = b; rgb[idx + 3] = 1.0;
    }
  }
  const tex = new THREE.DataTexture(rgb, w, h, THREE.RGBAFormat, THREE.FloatType);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.needsUpdate = true;
  return tex;
}
scene.environment = buildStudioHDRI();
scene.environmentIntensity = 0.85;

const hemiLight = new THREE.HemisphereLight(0xe4f0ff, 0x1c2230, 0.9);
scene.add(hemiLight);
const keyLight = new THREE.DirectionalLight(0xfff6e8, 2.4);
keyLight.position.set(5, 11, 8);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
Object.assign(keyLight.shadow.camera, { left: -6, right: 6, top: 7, bottom: -4, near: 0.5, far: 35 });
keyLight.shadow.bias = -0.0005;
scene.add(keyLight);
const rimLight = new THREE.DirectionalLight(0x60c5ff, 1.4);
rimLight.position.set(-7, 6, -6);
scene.add(rimLight);

const pbr = (color, metalness = 0.1, roughness = 0.35, extra = {}) =>
  new THREE.MeshStandardMaterial({ color, metalness, roughness, ...extra });
const glow = (color) => new THREE.MeshBasicMaterial({ color, toneMapped: false });
const MAT = {
  chrome: pbr("#dce4ee", 0.96, 0.14),
  brushedSteel: pbr("#aeb8c4", 0.88, 0.26),
  darkSteel: pbr("#2a303a", 0.78, 0.34),
  gunmetal: pbr("#161b24", 0.7, 0.3),
  whiteGloss: new THREE.MeshPhysicalMaterial({ color: "#f4f6fa", metalness: 0.05, roughness: 0.22, clearcoat: 1.0, clearcoatRoughness: 0.08 }),
  visor: new THREE.MeshPhysicalMaterial({ color: "#0a0f1a", metalness: 0.4, roughness: 0.08, clearcoat: 1.0, clearcoatRoughness: 0.04 }),
  gold: pbr("#f5b82e", 0.94, 0.2),
  amber: new THREE.MeshPhysicalMaterial({ color: "#f59e0b", metalness: 0.1, roughness: 0.32, clearcoat: 0.7 }),
  amberDark: new THREE.MeshPhysicalMaterial({ color: "#d97706", metalness: 0.1, roughness: 0.36, clearcoat: 0.6 }),
  paper: pbr("#f8fafc", 0.0, 0.6),
  globeBlue: new THREE.MeshPhysicalMaterial({ color: "#2563eb", metalness: 0.2, roughness: 0.22, clearcoat: 0.9 }),
  sheetGreen: new THREE.MeshPhysicalMaterial({ color: "#16a34a", metalness: 0.1, roughness: 0.3, clearcoat: 0.8 }),
  linkBlue: new THREE.MeshPhysicalMaterial({ color: "#3b82f6", metalness: 0.2, roughness: 0.25, clearcoat: 0.9 }),
  linkGreen: new THREE.MeshPhysicalMaterial({ color: "#22c55e", metalness: 0.2, roughness: 0.25, clearcoat: 0.9 }),
  deskTop: pbr("#3b2a20", 0.05, 0.5),
  floorDark: pbr("#1a212c", 0.2, 0.3),
  glowCyan: glow("#00e5ff"),
  glowAmber: glow("#ffb703"),
  glowGreen: glow("#16f27a"),
  glowRed: glow("#ff2a3c"),
  glowWhite: glow("#f1f5ff"),
  glassTube: new THREE.MeshPhysicalMaterial({ color: "#cfe8ff", transparent: true, opacity: 0.22, roughness: 0.05, metalness: 0.1, clearcoat: 1.0, depthWrite: false }),
};
const COLORS = ["#ff3b30", "#34c759", "#0a84ff", "#ff9500", "#bf5af2", "#ff2d55", "#00c7be", "#ffd60a", "#64d2ff", "#30d158"];

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, f) => a + (b - a) * f;
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const bump = (c, w, x) => { const d = (x - c) / w; return Math.abs(d) >= 1 ? 0 : 0.5 + 0.5 * Math.cos(d * Math.PI); };
const fract = (x) => x - Math.floor(x);

// ---- Word-locked cue lookup (every animation is keyed to the actual spoken word time)
const normTok = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
function cue(sceneIdx, tok, nth = 0, fb = null) {
  let k = 0;
  for (const w of TL.words) {
    if (w.scene !== sceneIdx) continue;
    if (normTok(w.w) === normTok(tok)) { if (k === nth) return w.s; k++; }
  }
  if (fb !== null) return fb;
  const b = TL.beats.find((bb) => bb.scene === sceneIdx);
  return b ? b.start : 0;
}

function addMesh(parent, geo, mat, x = 0, y = 0, z = 0, cast = true) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  m.castShadow = cast && !mat.isMeshBasicMaterial;
  m.receiveShadow = !mat.isMeshBasicMaterial;
  parent.add(m);
  return m;
}

function makeCanvas(w, h) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return { c, ctx: c.getContext("2d"), tex };
}

function makeCanvasTex(w, h, drawFn) {
  const { ctx, tex } = makeCanvas(w, h);
  drawFn(ctx, w, h);
  tex.needsUpdate = true;
  return tex;
}

function roundedBoxGeo(w, h, d, r = 0.05, seg = 4) {
  const s = new THREE.Shape();
  const x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  const bev = Math.min(0.02, d * 0.3);
  const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * bev, bevelEnabled: true, bevelThickness: bev, bevelSize: bev, bevelSegments: 2, curveSegments: seg });
  g.translate(0, 0, -(d - 2 * bev) / 2);
  return g;
}

function build3DBadge(text, bgHex = "#111827", fgHex = "#ffffff", borderHex = "#38bdf8", wWorld = 1.35, hWorld = 0.4) {
  const ch = 200;
  const cw = Math.max(640, Math.round(ch * (wWorld / Math.max(0.2, hWorld))));
  const tex = makeCanvasTex(cw, ch, (g, w, h) => {
    g.clearRect(0, 0, w, h);
    g.fillStyle = bgHex; g.strokeStyle = borderHex; g.lineWidth = 12;
    g.beginPath(); g.roundRect(12, 12, w - 24, h - 24, 40); g.fill(); g.stroke();
    g.fillStyle = fgHex;
    let fs = 92;
    while (fs > 30) {
      g.font = `900 ${fs}px system-ui, -apple-system, 'Segoe UI', sans-serif`;
      if (g.measureText(text).width <= w - 90) break;
      fs -= 4;
    }
    g.textAlign = "center"; g.textBaseline = "middle";
    g.fillText(text, w / 2, h / 2 + 4);
  });
  return new THREE.Mesh(new THREE.PlaneGeometry(wWorld, hWorld),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false, side: THREE.DoubleSide, depthWrite: false }));
}

// ---- 3D extruded mouse-pointer cursor (glossy colour body + white rim)
const arrowShape = (() => {
  const s = new THREE.Shape();
  s.moveTo(0, 0); s.lineTo(0, -0.46); s.lineTo(0.11, -0.355); s.lineTo(0.19, -0.52);
  s.lineTo(0.26, -0.49); s.lineTo(0.18, -0.325); s.lineTo(0.33, -0.325); s.lineTo(0, 0);
  return s;
})();
const arrowGeo = new THREE.ExtrudeGeometry(arrowShape, { depth: 0.045, bevelEnabled: true, bevelThickness: 0.014, bevelSize: 0.012, bevelSegments: 2 });
const arrowRimGeo = new THREE.ExtrudeGeometry(arrowShape, { depth: 0.02, bevelEnabled: false });
function buildCursor(color, scale = 0.5) {
  const g = new THREE.Group();
  const inner = new THREE.Group();
  inner.scale.setScalar(scale);
  g.add(inner);
  const mat = new THREE.MeshPhysicalMaterial({ color, metalness: 0.15, roughness: 0.18, clearcoat: 1.0, clearcoatRoughness: 0.06, emissive: color, emissiveIntensity: 0.18 });
  addMesh(inner, arrowGeo, mat, 0, 0, 0.0);
  const rim = addMesh(inner, arrowRimGeo, MAT.whiteGloss, -0.035, 0.05, -0.03);
  rim.scale.set(1.2, 1.17, 1);
  const ring = addMesh(g, new THREE.TorusGeometry(0.1, 0.012, 8, 32), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, toneMapped: false, depthWrite: false }), 0, 0, -0.02, false);
  return { g, inner, mat, ring };
}

// ---- Main Agent core (chrome orb + glowing visor + orbit rings)
function buildAgentCore(r = 0.36) {
  const g = new THREE.Group();
  const orb = addMesh(g, new THREE.SphereGeometry(r, 48, 32), new THREE.MeshPhysicalMaterial({ color: "#1b2433", metalness: 0.75, roughness: 0.16, clearcoat: 1.0, clearcoatRoughness: 0.05 }));
  const visor = addMesh(g, new THREE.CapsuleGeometry(r * 0.16, r * 0.9, 8, 20), MAT.glowCyan, 0, r * 0.08, r * 0.9, false);
  visor.rotation.z = Math.PI / 2;
  visor.scale.set(1, 1, 0.45);
  addMesh(g, new THREE.TorusGeometry(r * 1.0, r * 0.045, 10, 64), MAT.glowCyan, 0, 0, 0, false).rotation.x = Math.PI / 2;
  const orbit1 = new THREE.Group(); g.add(orbit1);
  addMesh(orbit1, new THREE.TorusGeometry(r * 1.45, r * 0.03, 8, 72), MAT.glowAmber, 0, 0, 0, false);
  addMesh(orbit1, new THREE.SphereGeometry(r * 0.1, 14, 10), MAT.glowAmber, r * 1.45, 0, 0, false);
  const orbit2 = new THREE.Group(); g.add(orbit2);
  addMesh(orbit2, new THREE.TorusGeometry(r * 1.7, r * 0.025, 8, 72), MAT.chrome, 0, 0, 0, false);
  addMesh(orbit2, new THREE.SphereGeometry(r * 0.12, 14, 10), MAT.glowCyan, -r * 1.7, 0, 0, false);
  addMesh(g, new THREE.CylinderGeometry(r * 0.05, r * 0.05, r * 0.5, 10), MAT.chrome, 0, r * 1.15, 0);
  addMesh(g, new THREE.SphereGeometry(r * 0.12, 16, 12), MAT.glowCyan, 0, r * 1.42, 0, false);
  function animate(t) {
    orbit1.rotation.set(1.15 + Math.sin(t * 0.6) * 0.15, t * 1.4, 0.3);
    orbit2.rotation.set(-0.9, -t * 0.9, -0.4 + Math.sin(t * 0.8) * 0.1);
    visor.scale.y = 1.0 - 0.85 * bump(fract(t * 0.31) * 3.2, 0.06, 1.0); // occasional blink
  }
  return { g, orb, animate };
}

// ---- Cute mini worker bot (no faces, just visor + glowing eye dots)
function buildWorkerBot(color) {
  const g = new THREE.Group();
  const body = new THREE.Group(); g.add(body);
  addMesh(body, new THREE.CapsuleGeometry(0.085, 0.09, 8, 18), MAT.whiteGloss, 0, 0.13, 0);
  addMesh(body, new THREE.TorusGeometry(0.087, 0.014, 8, 28), new THREE.MeshPhysicalMaterial({ color, clearcoat: 1, roughness: 0.2 }), 0, 0.12, 0).rotation.x = Math.PI / 2;
  const head = addMesh(body, new THREE.SphereGeometry(0.105, 28, 20), MAT.whiteGloss, 0, 0.33, 0);
  head.scale.set(1.12, 0.92, 1.0);
  const vis = addMesh(body, new THREE.SphereGeometry(0.09, 24, 16, -Math.PI * 0.42, Math.PI * 0.84, Math.PI * 0.3, Math.PI * 0.38), MAT.visor, 0, 0.33, 0.028);
  vis.scale.set(1.15, 0.95, 1.0);
  const eyeMat = new THREE.MeshBasicMaterial({ color, toneMapped: false });
  addMesh(body, new THREE.SphereGeometry(0.017, 10, 8), eyeMat, -0.035, 0.34, 0.112, false);
  addMesh(body, new THREE.SphereGeometry(0.017, 10, 8), eyeMat, 0.035, 0.34, 0.112, false);
  addMesh(body, new THREE.CylinderGeometry(0.007, 0.007, 0.09, 6), MAT.chrome, 0, 0.45, 0);
  addMesh(body, new THREE.SphereGeometry(0.024, 12, 10), eyeMat, 0, 0.5, 0, false);
  const hover = addMesh(g, new THREE.TorusGeometry(0.075, 0.01, 8, 28), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.8, toneMapped: false }), 0, 0.01, 0, false);
  hover.rotation.x = Math.PI / 2;
  return { g, body, eyeMat };
}

// ---- Browser screen painter (desktop grid of 10 tabs)
const SCR = { cw: 1024, ch: 656, cols: 5, rows: 2, m: 26, gap: 14 };
SCR.tw = (SCR.cw - 2 * SCR.m - (SCR.cols - 1) * SCR.gap) / SCR.cols;
SCR.th = (SCR.ch - 2 * SCR.m - (SCR.rows - 1) * SCR.gap) / SCR.rows;
function tileRect(i) {
  const c = i % SCR.cols, r = Math.floor(i / SCR.cols);
  return { x: SCR.m + c * (SCR.tw + SCR.gap), y: SCR.m + r * (SCR.th + SCR.gap), w: SCR.tw, h: SCR.th };
}
function drawDesktop(ctx, t) {
  const { cw, ch } = SCR;
  const bg = ctx.createLinearGradient(0, 0, cw, ch);
  bg.addColorStop(0, "#0d1b2e"); bg.addColorStop(1, "#1b1036");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, cw, ch);
  for (let i = 0; i < 10; i++) {
    const R = tileRect(i), col = COLORS[i];
    ctx.fillStyle = "#f1f5f9";
    ctx.beginPath(); ctx.roundRect(R.x, R.y, R.w, R.h, 12); ctx.fill();
    ctx.fillStyle = col;
    ctx.beginPath(); ctx.roundRect(R.x, R.y, R.w, 34, [12, 12, 0, 0]); ctx.fill();
    for (let d = 0; d < 3; d++) { ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.beginPath(); ctx.arc(R.x + 16 + d * 15, R.y + 17, 4.5, 0, Math.PI * 2); ctx.fill(); }
    ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.roundRect(R.x + 62, R.y + 9, R.w - 72, 17, 8); ctx.fill();
    ctx.fillStyle = "#cbd5e1";
    for (let l = 0; l < 4; l++) ctx.fillRect(R.x + 14, R.y + 52 + l * 22, (R.w - 28) * (0.55 + 0.4 * fract(Math.sin((i + 1) * (l + 3)) * 43758.5)), 10);
    // button + progress
    const prog = fract(t * (0.23 + 0.031 * i) + i * 0.137);
    ctx.fillStyle = col;
    ctx.beginPath(); ctx.roundRect(R.x + R.w * 0.16, R.y + R.h * 0.62, R.w * 0.68, 38, 10); ctx.fill();
    ctx.fillStyle = "#ffffff"; ctx.font = "800 19px system-ui, sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("DOWNLOAD", R.x + R.w / 2, R.y + R.h * 0.62 + 20);
    ctx.fillStyle = "#e2e8f0"; ctx.fillRect(R.x + 14, R.y + R.h - 30, R.w - 28, 12);
    ctx.fillStyle = col; ctx.fillRect(R.x + 14, R.y + R.h - 30, (R.w - 28) * prog, 12);
  }
}
// Deterministic per-cursor motion around its own tile button (valid for negative t too -> seamless loop)
function cursorUV(i, t) {
  const R = tileRect(i);
  const bx = (R.x + R.w / 2) / SCR.cw, by = (R.y + R.h * 0.62 + 19) / SCR.ch;
  const p = 0.85 + 0.11 * i, ph = i * 0.73;
  const cyc = fract(t / p + ph);
  const approach = smooth(0.0, 0.55, cyc) - smooth(0.78, 1.0, cyc);
  const ax = 0.07 * Math.sin(i * 2.1 + Math.floor(t / p + ph) * 1.7);
  const ay = 0.13 * Math.cos(i * 1.3 + Math.floor(t / p + ph) * 2.3);
  const u = bx + lerp(ax, 0.0, approach) + 0.01 * Math.sin(t * 3 + i);
  const v = by + lerp(ay, 0.0, approach) + 0.012 * Math.cos(t * 2.6 + i);
  const press = bump(0.66, 0.08, cyc);
  return { u, v, press, clickAge: cyc - 0.66 };
}

// ---- Desk monitor with live 10-tab screen
function buildMonitor() {
  const g = new THREE.Group();
  const SW = 2.26, SH = SW * SCR.ch / SCR.cw;
  addMesh(g, roundedBoxGeo(SW + 0.16, SH + 0.16, 0.1, 0.06), MAT.gunmetal, 0, 0, -0.03);
  const scr = makeCanvas(SCR.cw, SCR.ch);
  addMesh(g, new THREE.PlaneGeometry(SW, SH), new THREE.MeshBasicMaterial({ map: scr.tex, toneMapped: false }), 0, 0, 0.025, false);
  addMesh(g, new THREE.BoxGeometry(0.16, 0.5, 0.08), MAT.brushedSteel, 0, -SH / 2 - 0.25, -0.1);
  addMesh(g, new THREE.CylinderGeometry(0.38, 0.42, 0.04, 48), MAT.brushedSteel, 0, -SH / 2 - 0.5, 0.0);
  const cursors = COLORS.map((c) => { const cu = buildCursor(c, 0.44); g.add(cu.g); return cu; });
  function update(t, tCursor) {
    drawDesktop(scr.ctx, t);
    scr.tex.needsUpdate = true;
    cursors.forEach((cu, i) => {
      const s = cursorUV(i, tCursor);
      cu.g.position.set((s.u - 0.5) * SW, (0.5 - s.v) * SH, 0.13 - 0.07 * s.press);
      cu.inner.scale.setScalar(0.44 * (1 - 0.12 * s.press));
      const age = s.clickAge;
      cu.ring.material.opacity = age > 0 && age < 0.22 ? (1 - age / 0.22) * 0.9 : 0;
      cu.ring.scale.setScalar(age > 0 ? 1 + age * 9 : 1);
      cu.ring.position.z = -0.07;
    });
  }
  return { g, SW, SH, cursors, update };
}

function buildRoom(parent, wallHex = "#121a28") {
  const floor = addMesh(parent, new THREE.PlaneGeometry(40, 40), MAT.floorDark, 0, 0, 0, false);
  floor.rotation.x = -Math.PI / 2;
  addMesh(parent, new THREE.PlaneGeometry(40, 14), pbr(wallHex, 0.1, 0.8), 0, 7, -4.5, false);
  for (let i = -3; i <= 3; i++) addMesh(parent, new THREE.BoxGeometry(0.05, 9, 0.04), i % 2 ? MAT.glowCyan : new THREE.MeshBasicMaterial({ color: "#3b1f6b", toneMapped: false }), i * 1.6, 4.5, -4.45, false);
}

// ============================================================================
// 7 WORLDS
// ============================================================================
const worlds = Array.from({ length: 7 }, () => { const g = new THREE.Group(); g.visible = false; scene.add(g); return g; });

// ---- S0 / S6 shared: desk + monitor + single motionless mouse
function buildDeskScene(g) {
  buildRoom(g);
  addMesh(g, roundedBoxGeo(3.6, 1.7, 0.1, 0.05), MAT.deskTop, 0, 0.95, 0.1).rotation.x = -Math.PI / 2;
  for (const sx of [-1.6, 1.6]) addMesh(g, new THREE.BoxGeometry(0.08, 0.95, 0.08), MAT.darkSteel, sx, 0.47, 0.6);
  const mon = buildMonitor();
  mon.g.position.set(0, 1.0 + 0.5 + mon.SH / 2 + 0.02, -0.25);
  g.add(mon.g);
  const mouse = new THREE.Group();
  mouse.position.set(0.62, 1.03, 0.62);
  g.add(mouse);
  const shell = addMesh(mouse, new THREE.SphereGeometry(0.12, 32, 20), MAT.whiteGloss, 0, 0.02, 0);
  shell.scale.set(0.78, 0.42, 1.18);
  addMesh(mouse, new THREE.CylinderGeometry(0.018, 0.018, 0.022, 16), MAT.darkSteel, 0, 0.065, -0.05).rotation.z = Math.PI / 2;
  const mouseRing = addMesh(mouse, new THREE.TorusGeometry(0.19, 0.012, 8, 48), new THREE.MeshBasicMaterial({ color: "#ffd60a", transparent: true, opacity: 0, toneMapped: false }), 0, 0.005, 0, false);
  mouseRing.rotation.x = Math.PI / 2;
  // keyboard
  const kb = addMesh(g, roundedBoxGeo(1.05, 0.34, 0.035, 0.03), MAT.gunmetal, -0.25, 1.02, 0.62);
  kb.rotation.x = -Math.PI / 2;
  for (let r = 0; r < 3; r++) for (let c = 0; c < 12; c++) addMesh(g, new THREE.BoxGeometry(0.064, 0.02, 0.064), MAT.darkSteel, -0.25 - 0.44 + c * 0.08, 1.045, 0.53 + r * 0.085, false);
  return { mon, mouse, mouseRing };
}

const S0 = (() => {
  const g = worlds[0];
  const d = buildDeskScene(g);
  const badgeMouse = build3DBadge("1 MOUSE", "#1f1600", "#ffd60a", "#ffd60a", 0.78, 0.25);
  badgeMouse.position.set(0.62, 1.38, 0.66);
  g.add(badgeMouse);
  const badgeQ = build3DBadge("CLICK KAUN?", "#2a0a12", "#ffffff", "#ff2d55", 1.2, 0.3);
  badgeQ.position.set(0, 3.45, 0.2);
  g.add(badgeQ);
  return { ...d, badgeMouse, badgeQ };
})();

// ---- S1: Main agent splits the big task into 10 pieces -> 10 worker bots
const S1 = (() => {
  const g = worlds[1];
  buildRoom(g, "#101a2a");
  const core = buildAgentCore(0.34);
  core.g.position.set(0, 2.95, 0);
  g.add(core.g);
  const badgeCore = build3DBadge("MAIN AGENT", "#06202a", "#7df9ff", "#00e5ff", 1.05, 0.28);
  badgeCore.position.set(0, 3.68, 0.1);
  g.add(badgeCore);
  const beam = addMesh(g, new THREE.CylinderGeometry(0.02, 0.02, 1, 10), new THREE.MeshBasicMaterial({ color: "#00e5ff", transparent: true, opacity: 0, toneMapped: false }), 0, 2.3, 0.2, false);
  const pieces = [];
  const pieceMats = COLORS.map((c) => new THREE.MeshPhysicalMaterial({ color: "#f5b82e", metalness: 0.85, roughness: 0.22, emissive: c, emissiveIntensity: 0 }));
  for (let i = 0; i < 10; i++) {
    const m = addMesh(g, roundedBoxGeo(0.2, 0.2, 0.2, 0.03), pieceMats[i]);
    const c = i % 5, r = Math.floor(i / 5);
    pieces.push({ m, mat: pieceMats[i], home: new THREE.Vector3((c - 2) * 0.215, 1.95 + (0.5 - r) * 0.215, 0.25) });
  }
  const badgeTask = build3DBadge("BADA KAAM", "#2a1a00", "#ffd166", "#f5b82e", 0.95, 0.26);
  badgeTask.position.set(0, 1.55, 0.4);
  g.add(badgeTask);
  const pad = addMesh(g, new THREE.CylinderGeometry(1.35, 1.45, 0.4, 64), MAT.darkSteel, 0, 0.2, 0.2);
  addMesh(g, new THREE.TorusGeometry(1.36, 0.02, 8, 96), MAT.glowCyan, 0, 0.4, 0.2, false).rotation.x = Math.PI / 2;
  const bots = COLORS.map((c, i) => {
    const b = buildWorkerBot(c);
    const col = i % 5, row = Math.floor(i / 5);
    b.home = new THREE.Vector3((col - 2) * 0.46, 0.42 + (row === 0 ? 0.3 : 0), row === 0 ? -0.25 : 0.42);
    b.g.position.copy(b.home);
    b.g.scale.setScalar(1.3);
    g.add(b.g);
    return b;
  });
  return { core, badgeCore, beam, pieces, badgeTask, bots, pad };
})();

// ---- S2: every worker opens its own browser tab, own cursor, clicks/reads/downloads independently
function drawCard(ctx, w, h, col, idx, st) {
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = "#f8fafc"; ctx.beginPath(); ctx.roundRect(0, 0, w, h, 24); ctx.fill();
  ctx.fillStyle = col; ctx.beginPath(); ctx.roundRect(0, 0, w, 62, [24, 24, 0, 0]); ctx.fill();
  for (let d = 0; d < 3; d++) { ctx.fillStyle = "rgba(255,255,255,0.9)"; ctx.beginPath(); ctx.arc(26 + d * 24, 31, 7, 0, Math.PI * 2); ctx.fill(); }
  ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.roundRect(110, 14, w - 130, 34, 17); ctx.fill();
  ctx.fillStyle = "#475569"; ctx.font = "600 21px system-ui, sans-serif"; ctx.textAlign = "left"; ctx.textBaseline = "middle";
  ctx.fillText(`site${idx + 1}.com/report`, 128, 32);
  for (let l = 0; l < 4; l++) {
    const lw = (w - 60) * (0.5 + 0.45 * fract(Math.sin((idx + 2) * (l + 5)) * 9731.3));
    const lit = st.scan >= 0 && Math.floor(st.scan * 4) === l;
    ctx.fillStyle = lit ? col : "#cbd5e1";
    ctx.globalAlpha = lit ? 0.75 : 1;
    ctx.beginPath(); ctx.roundRect(30, 86 + l * 30, lw, 14, 7); ctx.fill();
    ctx.globalAlpha = 1;
  }
  const bw = 250, bh = 58, bx = (w - bw) / 2, by = 222;
  ctx.fillStyle = st.press > 0.3 ? "#0f172a" : col;
  ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 16); ctx.fill();
  ctx.fillStyle = "#ffffff"; ctx.font = "900 27px system-ui, sans-serif"; ctx.textAlign = "center";
  ctx.fillText(st.done ? "DONE" : "DOWNLOAD", w / 2, by + bh / 2 + 1);
  ctx.fillStyle = "#e2e8f0"; ctx.beginPath(); ctx.roundRect(30, h - 40, w - 60, 16, 8); ctx.fill();
  ctx.fillStyle = st.done ? "#16a34a" : col; ctx.beginPath(); ctx.roundRect(30, h - 40, Math.max(16, (w - 60) * st.prog), 16, 8); ctx.fill();
}
const S2 = (() => {
  const g = worlds[2];
  buildRoom(g, "#0f1726");
  const CW = 1.02, CH = 0.69;
  const cards = [];
  for (let i = 0; i < 6; i++) {
    const col = i % 2, row = Math.floor(i / 2);
    const grp = new THREE.Group();
    grp.position.set(col ? 0.56 : -0.56, 3.24 - row * 0.86, 0);
    grp.rotation.y = col ? -0.12 : 0.12;
    g.add(grp);
    addMesh(grp, roundedBoxGeo(CW + 0.04, CH + 0.04, 0.05, 0.05), MAT.gunmetal, 0, 0, -0.02);
    const cv = makeCanvas(512, 346);
    addMesh(grp, new THREE.PlaneGeometry(CW, CH), new THREE.MeshBasicMaterial({ map: cv.tex, toneMapped: false, transparent: true }), 0, 0, 0.012, false);
    const cur = buildCursor(COLORS[i], 0.36);
    grp.add(cur.g);
    const file = new THREE.Group();
    addMesh(file, new THREE.BoxGeometry(0.16, 0.21, 0.025), MAT.paper);
    addMesh(file, new THREE.BoxGeometry(0.16, 0.05, 0.03), new THREE.MeshPhysicalMaterial({ color: COLORS[i], clearcoat: 1, roughness: 0.25 }), 0, 0.08, 0.002);
    for (let l = 0; l < 3; l++) addMesh(file, new THREE.BoxGeometry(0.11, 0.012, 0.03), MAT.darkSteel, 0, 0.02 - l * 0.035, 0.004, false);
    g.add(file);
    cards.push({ grp, cv, cur, file, col: COLORS[i], btn: new THREE.Vector2(0, (0.5 - (222 + 29) / 346) * CH) });
  }
  const folder = new THREE.Group();
  folder.position.set(0, 0.8, 0.35);
  g.add(folder);
  addMesh(folder, roundedBoxGeo(0.78, 0.52, 0.06, 0.04), MAT.amberDark, 0, 0, -0.04);
  addMesh(folder, roundedBoxGeo(0.3, 0.1, 0.06, 0.03), MAT.amberDark, -0.22, 0.29, -0.04);
  const front = addMesh(folder, roundedBoxGeo(0.8, 0.42, 0.05, 0.04), MAT.amber, 0, -0.05, 0.04);
  const badgeFolder = build3DBadge("DOWNLOADS", "#2a1600", "#ffd166", "#f59e0b", 0.7, 0.18);
  badgeFolder.position.set(0, -0.05, 0.075);
  folder.add(badgeFolder);
  return { cards, folder, front, CW, CH };
})();

// ---- S3: MCP = universal plug connecting the agent to Browser / Files / Sheets
const S3 = (() => {
  const g = worlds[3];
  buildRoom(g, "#111827");
  const core = buildAgentCore(0.28);
  core.g.position.set(0, 3.2, 0);
  g.add(core.g);
  const badgeNoHands = build3DBadge("NO HANDS", "#2a0a0a", "#ff6b6b", "#ff2a3c", 0.82, 0.22);
  badgeNoHands.position.set(0, 3.78, 0.15);
  g.add(badgeNoHands);
  // vertical power cable core -> hub
  addMesh(g, new THREE.CylinderGeometry(0.035, 0.035, 0.62, 14), MAT.gunmetal, 0, 2.62, 0);
  const pulses = [0, 1, 2].map(() => addMesh(g, new THREE.SphereGeometry(0.045, 12, 10), MAT.glowCyan, 0, 2.6, 0.02, false));
  // hex hub
  const hub = new THREE.Group();
  hub.position.set(0, 2.0, 0);
  g.add(hub);
  const hex = addMesh(hub, new THREE.CylinderGeometry(0.5, 0.5, 0.3, 6), MAT.brushedSteel);
  hex.rotation.x = Math.PI / 2;
  hex.rotation.y = Math.PI / 6;
  const faceTex = makeCanvasTex(512, 512, (c, w, h) => {
    c.fillStyle = "#0b1220"; c.beginPath(); c.arc(w / 2, h / 2, 250, 0, Math.PI * 2); c.fill();
    c.strokeStyle = "#00e5ff"; c.lineWidth = 16; c.beginPath(); c.arc(w / 2, h / 2, 228, 0, Math.PI * 2); c.stroke();
    c.fillStyle = "#7df9ff"; c.font = "900 150px system-ui, sans-serif"; c.textAlign = "center"; c.textBaseline = "middle";
    c.fillText("MCP", w / 2, h / 2 + 6);
  });
  const face = addMesh(hub, new THREE.CircleGeometry(0.36, 48), new THREE.MeshBasicMaterial({ map: faceTex, toneMapped: false }), 0, 0, 0.155, false);
  const sockets = [];
  const sockAngles = [-2.35, -Math.PI / 2, -0.79];
  sockAngles.forEach((a) => {
    const sm = new THREE.MeshBasicMaterial({ color: "#334155", toneMapped: false });
    const s = addMesh(hub, new THREE.TorusGeometry(0.06, 0.018, 8, 24), sm, Math.cos(a) * 0.43, Math.sin(a) * 0.43, 0.16, false);
    sockets.push({ s, sm, pos: new THREE.Vector3(Math.cos(a) * 0.43, 2.0 + Math.sin(a) * 0.43, 0.16) });
  });
  // devices
  function buildGlobe() {
    const d = new THREE.Group();
    addMesh(d, new THREE.SphereGeometry(0.25, 36, 24), MAT.globeBlue);
    for (let k = 0; k < 3; k++) addMesh(d, new THREE.TorusGeometry(0.255, 0.009, 8, 48), MAT.chrome, 0, 0, 0, false).rotation.y = (k / 3) * Math.PI;
    addMesh(d, new THREE.TorusGeometry(0.255, 0.009, 8, 48), MAT.chrome, 0, 0, 0, false).rotation.x = Math.PI / 2;
    return d;
  }
  function buildFolderIcon() {
    const d = new THREE.Group();
    addMesh(d, roundedBoxGeo(0.5, 0.36, 0.05, 0.03), MAT.amberDark, 0, 0, -0.03);
    addMesh(d, roundedBoxGeo(0.2, 0.08, 0.05, 0.02), MAT.amberDark, -0.14, 0.2, -0.03);
    addMesh(d, new THREE.BoxGeometry(0.4, 0.3, 0.01), MAT.paper, 0.02, 0.05, 0.0);
    addMesh(d, roundedBoxGeo(0.52, 0.28, 0.04, 0.03), MAT.amber, 0, -0.05, 0.03);
    return d;
  }
  function buildSheetIcon() {
    const d = new THREE.Group();
    const tex = makeCanvasTex(256, 280, (c, w, h) => {
      c.fillStyle = "#f0fdf4"; c.fillRect(0, 0, w, h);
      c.fillStyle = "#16a34a"; c.fillRect(0, 0, w, 44);
      c.strokeStyle = "#86efac"; c.lineWidth = 4;
      for (let x = 0; x <= w; x += 64) { c.beginPath(); c.moveTo(x, 44); c.lineTo(x, h); c.stroke(); }
      for (let y = 44; y <= h; y += 40) { c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); }
    });
    addMesh(d, roundedBoxGeo(0.46, 0.5, 0.05, 0.03), MAT.sheetGreen, 0, 0, -0.02);
    addMesh(d, new THREE.PlaneGeometry(0.4, 0.44), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }), 0, 0, 0.012, false);
    return d;
  }
  const devSpecs = [
    { name: "BROWSER", build: buildGlobe, dock: new THREE.Vector3(-0.8, 1.1, 0.1), from: new THREE.Vector3(-2.6, 0.5, 0.4), sock: 0, tok: "browser" },
    { name: "FILES", build: buildFolderIcon, dock: new THREE.Vector3(0, 0.98, 0.25), from: new THREE.Vector3(0, -1.4, 0.6), sock: 1, tok: "files" },
    { name: "SHEETS", build: buildSheetIcon, dock: new THREE.Vector3(0.8, 1.1, 0.1), from: new THREE.Vector3(2.6, 0.5, 0.4), sock: 2, tok: "sheets" },
  ];
  const devices = devSpecs.map((sp) => {
    const grp = new THREE.Group();
    g.add(grp);
    const dev = sp.build();
    grp.add(dev);
    // cable + plug rigidly attached (local coords relative to docked device)
    const sockW = sockets[sp.sock].pos;
    const rel = new THREE.Vector3().subVectors(sockW, sp.dock);
    const top = new THREE.Vector3(0, 0.28, 0);
    const plugBase = rel.clone().add(new THREE.Vector3(0, -0.14, -0.02).applyAxisAngle(new THREE.Vector3(0, 0, 1), 0)).multiplyScalar(1);
    const dirToSock = rel.clone().sub(top).normalize();
    const plugStart = rel.clone().sub(dirToSock.clone().multiplyScalar(0.16));
    const curve = new THREE.CatmullRomCurve3([top, top.clone().add(new THREE.Vector3(0, 0.25, 0.05)), plugStart.clone().sub(dirToSock.clone().multiplyScalar(0.2)), plugStart]);
    const cableMat = new THREE.MeshStandardMaterial({ color: "#1f2937", metalness: 0.3, roughness: 0.5, emissive: "#00e5ff", emissiveIntensity: 0 });
    addMesh(grp, new THREE.TubeGeometry(curve, 40, 0.026, 10, false), cableMat);
    const plug = new THREE.Group();
    plug.position.copy(plugStart);
    plug.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dirToSock);
    addMesh(plug, new THREE.CylinderGeometry(0.05, 0.045, 0.12, 18), MAT.chrome, 0, 0.06, 0);
    addMesh(plug, new THREE.CylinderGeometry(0.012, 0.012, 0.07, 8), MAT.gold, -0.018, 0.15, 0);
    addMesh(plug, new THREE.CylinderGeometry(0.012, 0.012, 0.07, 8), MAT.gold, 0.018, 0.15, 0);
    grp.add(plug);
    const badge = build3DBadge(sp.name, "#0b1220", "#ffffff", "#38bdf8", 0.66, 0.18);
    badge.position.set(0, -0.33, 0.1);
    grp.add(badge);
    void plugBase;
    return { ...sp, grp, dev, cableMat, curve };
  });
  const badgePlug = build3DBadge("UNIVERSAL PLUG", "#06202a", "#7df9ff", "#00e5ff", 1.15, 0.24);
  badgePlug.position.set(0.0, 1.52, 0.45);
  g.add(badgePlug);
  return { core, badgeNoHands, pulses, hub, face, sockets, devices, badgePlug };
})();

// ---- S4: one command to Claude -> 100 links flow through the gate 10 at a time
const S4 = (() => {
  const g = worlds[4];
  buildRoom(g, "#0f1522");
  const term = new THREE.Group();
  term.position.set(0, 3.25, -0.6);
  g.add(term);
  addMesh(term, roundedBoxGeo(2.2, 0.82, 0.08, 0.07), MAT.gunmetal, 0, 0, -0.03);
  const tcv = makeCanvas(1024, 372);
  addMesh(term, new THREE.PlaneGeometry(2.1, 0.76), new THREE.MeshBasicMaterial({ map: tcv.tex, toneMapped: false }), 0, 0, 0.015, false);
  const platform = addMesh(g, roundedBoxGeo(2.6, 4.6, 0.1, 0.06), MAT.darkSteel, 0, 1.0, -1.4);
  platform.rotation.x = -Math.PI / 2;
  // gate
  const gate = new THREE.Group();
  gate.position.set(0, 1.05, 0.35);
  g.add(gate);
  for (const sx of [-1.12, 1.12]) addMesh(gate, new THREE.BoxGeometry(0.12, 1.0, 0.12), MAT.chrome, sx, 0.5, 0);
  addMesh(gate, new THREE.BoxGeometry(2.36, 0.1, 0.12), MAT.chrome, 0, 1.02, 0);
  const gateStrip = addMesh(gate, new THREE.BoxGeometry(2.2, 0.03, 0.02), new THREE.MeshBasicMaterial({ color: "#334155", toneMapped: false }), 0, 0.96, 0.07, false);
  const badgeSlow = build3DBadge("EK EK = SLOW", "#2a0a0a", "#ff6b6b", "#ff2a3c", 1.1, 0.26);
  badgeSlow.position.set(0, 2.38, 0.4);
  g.add(badgeSlow);
  const badgeTen = build3DBadge("10 EK SAATH", "#03240f", "#4ade80", "#22c55e", 1.1, 0.26);
  badgeTen.position.set(0, 2.38, 0.4);
  g.add(badgeTen);
  const chipGeo = roundedBoxGeo(0.15, 0.1, 0.07, 0.03);
  const rows = [];
  for (let r = 0; r < 10; r++) {
    const row = new THREE.Group();
    g.add(row);
    const chips = [];
    for (let c = 0; c < 10; c++) {
      const m = addMesh(row, chipGeo, MAT.linkBlue, (c - 4.5) * 0.2, 0, 0);
      m.rotation.x = -Math.PI / 2;
      chips.push(m);
    }
    rows.push({ row, chips, z0: -0.2 - r * 0.36 });
  }
  return { term, tcv, gate, gateStrip, badgeSlow, badgeTen, rows };
})();
function drawTerminal(ctx, typed, doneN, batching) {
  const w = 1024, h = 372;
  ctx.fillStyle = "#0b1020"; ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = "#1e293b"; ctx.fillRect(0, 0, w, 58);
  ["#ff5f57", "#febc2e", "#28c840"].forEach((c, i) => { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(34 + i * 30, 29, 10, 0, Math.PI * 2); ctx.fill(); });
  ctx.fillStyle = "#cbd5e1"; ctx.font = "700 28px ui-monospace, Menlo, monospace"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText("Claude Code", w / 2, 30);
  ctx.textAlign = "left";
  ctx.font = "700 44px ui-monospace, Menlo, monospace";
  ctx.fillStyle = "#f97316"; ctx.fillText(">", 36, 136);
  ctx.fillStyle = "#f8fafc"; ctx.fillText(typed, 76, 136);
  if (batching) {
    ctx.fillStyle = "#4ade80"; ctx.font = "700 40px ui-monospace, Menlo, monospace";
    ctx.fillText(`10 workers live  |  done ${doneN}/100`, 36, 236);
    ctx.fillStyle = "#1e293b"; ctx.fillRect(36, 290, w - 72, 28);
    ctx.fillStyle = "#22c55e"; ctx.fillRect(36, 290, (w - 72) * doneN / 100, 28);
  }
}

// ---- S5: race (1 cursor = 100 min vs swarm = 10 min) + honest caveat (same page -> clicks queue)
const S5 = (() => {
  const g = worlds[5];
  buildRoom(g, "#10172a");
  const race = new THREE.Group(); g.add(race);
  const tubes = [-0.62, 0.62].map((x, i) => {
    const grp = new THREE.Group(); grp.position.set(x, 0.55, 0); race.add(grp);
    addMesh(grp, new THREE.CylinderGeometry(0.4, 0.44, 0.12, 48), MAT.chrome, 0, 0.06, 0);
    addMesh(grp, new THREE.CylinderGeometry(0.4, 0.44, 0.1, 48), MAT.chrome, 0, 2.22, 0);
    const fillMat = new THREE.MeshPhysicalMaterial({ color: i ? "#22c55e" : "#f97316", emissive: i ? "#16a34a" : "#ea580c", emissiveIntensity: 0.45, roughness: 0.2, clearcoat: 0.8 });
    const fill = addMesh(grp, new THREE.CylinderGeometry(0.3, 0.3, 2.0, 40), fillMat, 0, 0.12, 0);
    fill.geometry.translate(0, 1.0, 0);
    addMesh(grp, new THREE.CylinderGeometry(0.34, 0.34, 2.06, 40, 1, true), MAT.glassTube, 0, 1.15, 0, false);
    return { grp, fill, fillMat };
  });
  const lblL = build3DBadge("1 CURSOR", "#2a1200", "#fdba74", "#f97316", 0.86, 0.24); lblL.position.set(-0.62, 3.02, 0.12); race.add(lblL);
  const lblR = build3DBadge("SWARM", "#03240f", "#4ade80", "#22c55e", 0.86, 0.24); lblR.position.set(0.62, 3.02, 0.12); race.add(lblR);
  const tmL = build3DBadge("100 MIN", "#2a0a0a", "#ffffff", "#ff2a3c", 0.9, 0.3); tmL.position.set(-0.62, 3.4, 0.1); race.add(tmL);
  const tmR = build3DBadge("10 MIN", "#03240f", "#ffffff", "#22c55e", 0.9, 0.3); tmR.position.set(0.62, 3.4, 0.1); race.add(tmR);
  const curL = buildCursor(COLORS[3], 0.5); race.add(curL.g);
  const curR = COLORS.map((c) => { const cu = buildCursor(c, 0.3); race.add(cu.g); return cu; });
  // caveat stage
  const cav = new THREE.Group(); g.add(cav);
  addMesh(cav, roundedBoxGeo(2.0, 2.3, 0.06, 0.08), pbr("#e2e8f0", 0.05, 0.5), 0, 2.0, -0.1);
  const pageTex = makeCanvasTex(512, 590, (c, w, h) => {
    c.fillStyle = "#f8fafc"; c.fillRect(0, 0, w, h);
    c.fillStyle = "#0a84ff"; c.fillRect(0, 0, w, 70);
    c.fillStyle = "#cbd5e1"; for (let l = 0; l < 5; l++) c.fillRect(40, 110 + l * 40, (w - 80) * (0.5 + 0.1 * l), 16);
  });
  addMesh(cav, new THREE.PlaneGeometry(1.9, 2.2), new THREE.MeshBasicMaterial({ map: pageTex, toneMapped: false }), 0, 2.0, -0.06, false);
  const btnMat = new THREE.MeshPhysicalMaterial({ color: "#ff2d55", clearcoat: 1, roughness: 0.2, emissive: "#ff2d55", emissiveIntensity: 0.2 });
  const btn = addMesh(cav, roundedBoxGeo(0.95, 0.34, 0.1, 0.08), btnMat, 0, 1.55, 0.0);
  const btnLbl = build3DBadge("PRINT", "#ff2d55", "#ffffff", "#ff2d55", 0.8, 0.26);
  btnLbl.position.set(0, 1.55, 0.06);
  cav.add(btnLbl);
  const queue = COLORS.slice(0, 9).map((c) => { const cu = buildCursor(c, 0.42); cav.add(cu.g); return cu; });
  const badgeQueue = build3DBadge("1 PAGE = LINE", "#1e1b4b", "#fde047", "#facc15", 1.2, 0.28);
  badgeQueue.position.set(0, 3.45, 0.2);
  cav.add(badgeQueue);
  return { race, tubes, tmL, tmR, curL, curR, cav, btn, btnLbl, queue, badgeQueue };
})();

// ---- S6: back at the desk: 1 brain (core) -> 10 hands (cursors), seamless loop to frame 0
const S6 = (() => {
  const g = worlds[6];
  const d = buildDeskScene(g);
  const core = buildAgentCore(0.26);
  core.g.position.set(0, 3.75, 0.1);
  g.add(core.g);
  const beams = COLORS.map((c) => addMesh(g, new THREE.CylinderGeometry(0.008, 0.008, 1, 6), new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0.85, toneMapped: false, depthWrite: false }), 0, 0, 0, false));
  const bBrain = build3DBadge("1 DIMAAG", "#06202a", "#7df9ff", "#00e5ff", 0.8, 0.22);
  const bHands = build3DBadge("10 HAATH", "#1f1600", "#ffd60a", "#ffd60a", 0.8, 0.22);
  g.add(bBrain, bHands);
  return { ...d, core, beams, bBrain, bHands };
})();

// ============================================================================
// 2D OVERLAY: 1-word white + black-stroke Hinglish pop captions (y = 83.5%)
// ============================================================================
const uiCanvas = document.getElementById("ui");
uiCanvas.width = W; uiCanvas.height = H;
const ui = uiCanvas.getContext("2d");
const ACCENT = new Set(["10", "100", "MCP", "SWARM", "CLAUDE", "AGENT"]);
function drawOneWordPop(t) {
  ui.clearRect(0, 0, W, H);
  if (t < 0.06) return;
  let active = null;
  for (let i = 0; i < TL.words.length; i++) {
    const w = TL.words[i];
    const nextS = i + 1 < TL.words.length ? TL.words[i + 1].s : w.e + 0.12;
    const holdEnd = Math.min(nextS, w.e + 0.14);
    if (t >= w.s - 0.015 && t < holdEnd) { active = w; break; }
  }
  if (!active) return;
  const age = Math.max(0, t - active.s);
  const popScale = age < 0.075 ? lerp(0.86, 1.06, age / 0.075) : lerp(1.06, 1.0, clamp((age - 0.075) / 0.09, 0, 1));
  const baseSize = Math.round(W * 0.082);
  ui.save();
  ui.translate(W * 0.5, H * 0.835);
  ui.scale(popScale, popScale);
  ui.font = `900 ${baseSize}px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`;
  ui.textAlign = "center"; ui.textBaseline = "middle"; ui.lineJoin = "round"; ui.miterLimit = 2;
  ui.shadowColor = "rgba(0,0,0,0.65)"; ui.shadowBlur = 14; ui.shadowOffsetY = 5;
  ui.lineWidth = Math.round(baseSize * 0.22); ui.strokeStyle = "#080a0f";
  ui.strokeText(active.w, 0, 0);
  ui.shadowBlur = 0; ui.shadowOffsetY = 0;
  const upper = active.w.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  ui.fillStyle = ACCENT.has(upper) ? "#fde047" : "#ffffff";
  ui.fillText(active.w, 0, 0);
  ui.restore();
}

// ============================================================================
// DETERMINISTIC FRAME STEPPER
// ============================================================================
const B = TL.beats;
const cuts = [0, ...B.slice(1).map((b, i) => (B[i].end + b.start) * 0.5), TL.duration];
const DUR = TL.duration;
scene.background = new THREE.Color("#0c1220");
scene.fog = new THREE.FogExp2("#0c1220", 0.03);
const _v = new THREE.Vector3(), _v2 = new THREE.Vector3(), _up = new THREE.Vector3(0, 1, 0);

function placeBeam(mesh, a, b) {
  _v.subVectors(b, a);
  const len = _v.length();
  mesh.position.copy(a).addScaledVector(_v, 0.5);
  mesh.scale.set(1, Math.max(0.001, len), 1);
  mesh.quaternion.setFromUnitVectors(_up, _v.normalize());
}

const DESK_CAM = { pos: [0, 2.0, 6.2], look: [0, 1.88, 0] };

function seekTo(t) {
  let sc = 0;
  for (let i = 0; i < B.length; i++) if (t >= cuts[i]) sc = i;
  worlds.forEach((w, idx) => { w.visible = idx === sc; });
  const u = clamp((t - cuts[sc]) / Math.max(0.1, cuts[sc + 1] - cuts[sc]), 0, 1);

  scene.background.set("#0c1220");
  scene.fog.color.set("#0c1220");
  hemiLight.intensity = 0.9; keyLight.intensity = 2.4; rimLight.intensity = 1.4;
  camera.fov = 42;

  if (sc === 0) {
    S0.mon.update(t, t);
    const tm = cue(0, "mouse"), tk = cue(0, "kaun");
    const mOn = smooth(tm - 0.1, tm + 0.15, t);
    S0.badgeMouse.visible = mOn > 0.02;
    S0.badgeMouse.scale.setScalar(0.6 + 0.4 * mOn);
    S0.mouseRing.material.opacity = mOn * (0.55 + 0.35 * Math.sin(t * 10));
    S0.mouseRing.scale.setScalar(1 + 0.15 * Math.sin(t * 6));
    const qOn = smooth(tk - 0.35, tk - 0.05, t);
    S0.badgeQ.visible = qOn > 0.02;
    S0.badgeQ.scale.setScalar(0.6 + 0.4 * qOn);
    S0.badgeQ.position.y = 3.45 + 0.03 * Math.sin(t * 7);
    const z = lerp(DESK_CAM.pos[2], 5.35, smooth(0, 1, u));
    camera.position.set(0.25 * Math.sin(t * 0.5) * u, DESK_CAM.pos[1] + 0.05 * u, z);
    camera.lookAt(DESK_CAM.look[0], DESK_CAM.look[1] + 0.12 * u, 0);
  } else if (sc === 1) {
    const lt = t - cuts[1];
    S1.core.animate(t);
    S1.core.g.position.y = 2.95 + 0.04 * Math.sin(t * 2.2);
    const tMain = cue(1, "main"), tTod = cue(1, "tukde"), tWork = cue(1, "worker"), tAlag = cue(1, "alag");
    const bOn = smooth(tMain - 0.1, tMain + 0.25, t) * (1 - smooth(tTod + 0.1, tTod + 0.5, t));
    S1.beam.material.opacity = bOn * (0.65 + 0.3 * Math.sin(t * 30));
    S1.beam.scale.set(1, 0.62, 1);
    S1.beam.position.set(0, 2.42, 0.18);
    const explode = smooth(tTod - 0.15, tTod + 0.35, t);
    const fly0 = tAlag - 0.35;
    S1.pieces.forEach((p, i) => {
      const dir = _v2.set(p.home.x * 1.6, (p.home.y - 1.95) * 1.9, 0.18);
      const spread = _v.copy(p.home).addScaledVector(dir, explode);
      const fs = fly0 + i * 0.07;
      const f = smooth(fs, fs + 0.55, t);
      const bot = S1.bots[i];
      const target = _v2.copy(bot.home).multiplyScalar(1).add(new THREE.Vector3(0, 0.82, 0));
      const pos = spread.lerp(target, f);
      pos.y += Math.sin(f * Math.PI) * 0.35;
      p.m.position.copy(pos);
      p.m.rotation.set(explode * 0.6 + f * Math.PI * 2 * (i % 2 ? 1 : -1), explode * 0.9 + lt * 0.4 * (1 - f), 0);
      p.m.scale.setScalar(lerp(1.0, 0.72, f));
      p.mat.emissiveIntensity = explode * 0.35 + f * 0.25;
      bot.eyeMat.color.set(f > 0.97 ? "#ffffff" : COLORS[i]);
      const hop = bump(fs + 0.6, 0.18, t) * 0.12;
      bot.g.position.set(bot.home.x, bot.home.y + 0.03 * Math.sin(t * 3 + i) + hop, bot.home.z);
      bot.g.rotation.y = 0.25 * Math.sin(t * 1.5 + i) * (1 - f);
    });
    S1.badgeTask.visible = explode < 0.4;
    S1.badgeCore.visible = t > tMain - 0.25;
    const wOn = smooth(tWork - 0.6, tWork, t);
    S1.bots.forEach((b) => b.g.scale.setScalar(1.3 * (0.9 + 0.1 * wOn)));
    camera.position.set(0.3 * Math.sin(u * 1.2 - 0.6), 1.95, 6.75 - 0.4 * u);
    camera.lookAt(0, 1.72, 0);
  } else if (sc === 2) {
    const tTab = cue(2, "tab"), tCur = cue(2, "cursor"), tClick = cue(2, "click"), tPad = cue(2, "padhna"), tDl = cue(2, "download");
    const offs = [0.0, 0.42, 0.15, 0.66, 0.27, 0.53];
    S2.cards.forEach((cd, i) => {
      const open = smooth(tTab - 0.55 + i * 0.1, tTab - 0.2 + i * 0.1, t);
      cd.grp.scale.setScalar(Math.max(0.001, open));
      cd.grp.position.z = 0.04 * Math.sin(t * 1.3 + i);
      const ci = tClick - 0.55 + offs[i];
      const curIn = smooth(tCur - 0.3 + i * 0.06, tCur + 0.1 + i * 0.06, t);
      const approach = smooth(ci - 0.6, ci - 0.08, t);
      const px = lerp(0.42 - 0.08 * i, cd.btn.x + 0.02, approach) + 0.03 * Math.sin(t * 3 + i) * (1 - approach);
      const py = lerp(0.28, cd.btn.y, approach) + 0.03 * Math.cos(t * 2.5 + i) * (1 - approach);
      const press = bump(ci, 0.12, t);
      cd.cur.g.visible = curIn > 0.02;
      cd.cur.g.position.set(px, py, 0.09 - 0.05 * press);
      cd.cur.inner.scale.setScalar(0.36 * curIn * (1 - 0.12 * press));
      const age = t - ci;
      cd.cur.ring.material.opacity = age > 0 && age < 0.3 ? (1 - age / 0.3) * 0.9 : 0;
      cd.cur.ring.scale.setScalar(age > 0 ? 1 + age * 7 : 1);
      const prog = smooth(ci, ci + 1.1 + 0.25 * (i % 3), t);
      const scan = t > tPad - 0.2 ? fract((t - tPad) * 1.5 + i * 0.27) : -1;
      drawCard(cd.cv.ctx, 512, 346, cd.col, i, { prog, scan, press, done: prog > 0.99 });
      cd.cv.tex.needsUpdate = true;
      const fs = tDl - 0.75 + i * 0.09;
      const ff = smooth(fs, fs + 0.55, t);
      cd.file.visible = ff > 0.0 && ff < 0.995;
      const start = _v.set(cd.grp.position.x, cd.grp.position.y + cd.btn.y, 0.15);
      const end = _v2.set(0, 0.84, 0.42);
      cd.file.position.copy(start).lerp(end, ff);
      cd.file.position.y += Math.sin(ff * Math.PI) * 0.25;
      cd.file.rotation.set(0, 0, ff * 1.4 * (i % 2 ? 1 : -1));
      cd.file.scale.setScalar(lerp(1.0, 0.7, ff));
    });
    const land = Math.max(...S2.cards.map((_, i) => bump(tDl - 0.2 + i * 0.09, 0.12, t)));
    S2.front.rotation.x = -0.25 * land;
    S2.folder.scale.setScalar(1 + 0.06 * land);
    camera.position.set(0.2 * Math.sin(u * 1.4 - 0.7), 2.05, 6.85 - 0.35 * u);
    camera.lookAt(0, 1.92, 0);
  } else if (sc === 3) {
    S3.core.animate(t);
    const tHaath = cue(3, "haath"), tMcp = cue(3, "mcp"), tUni = cue(3, "universal"), tJod = cue(3, "jod");
    S3.badgeNoHands.visible = t > tHaath - 0.15 && t < tMcp - 0.1;
    S3.core.g.position.x = (t > tHaath && t < tMcp) ? 0.03 * Math.sin(t * 22) : 0;
    const hubOn = smooth(tMcp - 0.35, tMcp + 0.1, t);
    S3.hub.scale.setScalar(Math.max(0.001, hubOn));
    S3.hub.rotation.z = (1 - hubOn) * 1.2;
    S3.badgePlug.visible = t > tUni - 0.1;
    S3.badgePlug.scale.setScalar(smooth(tUni - 0.1, tUni + 0.15, t) * 1 + 0.001);
    let anyDock = 0;
    S3.devices.forEach((d) => {
      const td = cue(3, d.tok);
      const k = smooth(td - 0.75, td + 0.1, t);
      d.grp.position.copy(d.from).lerp(d.dock, k);
      d.grp.visible = k > 0.001;
      d.dev.rotation.y = d.name === "BROWSER" ? t * 0.8 : 0.15 * Math.sin(t * 1.4);
      const docked = t > td + 0.1;
      d.cableMat.emissiveIntensity = docked ? 0.6 + 0.4 * Math.sin(t * 9) : 0;
      const sk = S3.sockets[d.sock];
      sk.sm.color.set(docked ? "#00e5ff" : "#334155");
      if (docked) anyDock = 1;
    });
    const live = smooth(tJod - 0.2, tJod + 0.2, t) + anyDock * 0.4;
    S3.pulses.forEach((p, i) => {
      const f = fract(t * 1.6 + i / 3);
      p.position.y = lerp(2.9, 2.3, f);
      p.visible = live > 0.3;
    });
    camera.position.set(0.25 * Math.sin(u * 1.3 - 0.4), 1.95, 6.7 - 0.35 * u);
    camera.lookAt(0, 1.86, 0);
  } else if (sc === 4) {
    const tCl = cue(4, "claude"), tHo = cue(4, "ho"), tEk = cue(4, "ek", 1), tTen = cue(4, "10", 0);
    const prompt = 'claude "100 links download karo"';
    const nType = Math.round(prompt.length * smooth(tCl - 0.1, tHo + 0.1, t));
    const caret = Math.floor(t * 3) % 2 === 0 ? "_" : " ";
    let doneN = 0;
    const batchStart = tTen - 0.05;
    const bStep = 0.36;
    S4.rows.forEach((r, k) => {
      const s0 = batchStart + k * bStep;
      const go = smooth(s0, s0 + 0.55, t);
      const advance = Math.min(k, Math.max(0, (t - batchStart) / bStep)) * 0.0;
      let z = lerp(r.z0 + advance, 1.15, go);
      let y = 1.1;
      const up = smooth(s0 + 0.45, s0 + 0.85, t);
      y += up * 1.0;
      z = lerp(z, 0.9, up);
      r.row.position.set(0, y, z);
      r.row.visible = up < 0.98;
      const passed = z > 0.35;
      if (go > 0.6) doneN += 10;
      r.chips.forEach((c, ci) => {
        c.material = passed ? MAT.linkGreen : MAT.linkBlue;
        c.position.y = 0.02 * Math.sin(t * 6 + ci + k);
        c.scale.setScalar(1 - 0.5 * up);
      });
    });
    drawTerminal(S4.tcv.ctx, prompt.slice(0, nType) + (nType < prompt.length ? caret : ""), Math.min(100, doneN), t > batchStart);
    S4.tcv.tex.needsUpdate = true;
    S4.badgeSlow.visible = t > tEk - 0.1 && t < tTen - 0.1;
    S4.badgeTen.visible = t >= tTen - 0.1;
    S4.badgeTen.scale.setScalar(0.85 + 0.15 * smooth(tTen - 0.1, tTen + 0.15, t));
    S4.gateStrip.material.color.set(t >= tTen - 0.1 ? (Math.floor(t * 8) % 2 ? "#22c55e" : "#16f27a") : (t > tEk - 0.1 ? "#ff2a3c" : "#334155"));
    camera.position.set(0.15 * Math.sin(u * 1.5), 3.0, 5.7 - 0.3 * u);
    camera.lookAt(0, 1.75, -0.4);
  } else if (sc === 5) {
    const tHun = cue(5, "100"), tTen = cue(5, "10"), tKh = cue(5, "khatam"), tBas = cue(5, "bas"), tLine = cue(5, "line");
    const caveat = t >= tBas - 0.12;
    S5.race.visible = !caveat;
    S5.cav.visible = caveat;
    if (!caveat) {
      const st = cuts[5];
      const sim = 10 * smooth(st + 0.15, tKh, t);
      S5.tubes[1].fill.scale.y = Math.max(0.01, sim / 10);
      S5.tubes[0].fill.scale.y = Math.max(0.01, sim / 100);
      S5.tubes[1].fillMat.emissiveIntensity = t > tKh ? 0.45 + 0.4 * Math.sin(t * 12) : 0.45;
      S5.tmL.visible = t > tHun - 0.15; S5.tmL.scale.setScalar(smooth(tHun - 0.15, tHun + 0.1, t) + 0.001);
      S5.tmR.visible = t > tTen - 0.15; S5.tmR.scale.setScalar(smooth(tTen - 0.15, tTen + 0.1, t) * (1 + 0.12 * bump(tKh + 0.1, 0.2, t)) + 0.001);
      const yL = 0.55 + 0.12 + 2.0 * (sim / 100) + 0.42;
      S5.curL.g.position.set(-0.62 + 0.05 * Math.sin(t * 4), yL, 0.45);
      const yR = 0.55 + 0.12 + 2.0 * (sim / 10);
      S5.curR.forEach((cu, i) => {
        const a = (i / 10) * Math.PI * 2 + t * 2.2;
        cu.g.position.set(0.62 + Math.cos(a) * 0.28, yR + 0.3 + Math.sin(a) * 0.06, 0.45 + Math.sin(a) * 0.12);
      });
      camera.position.set(0.0, 1.95, 6.5 - 0.5 * smooth(cuts[5], tKh, t));
      camera.lookAt(0, 1.85, 0);
    } else {
      const ql = t - (tBas - 0.12);
      const per = 0.36;
      S5.queue.forEach((cu, i) => {
        // slot index decreases as the queue advances
        const slot = i - ql / per;
        const front = slot <= 0;
        let x, y, z;
        if (slot > 0) {
          x = 0.2 + slot * 0.25; y = 1.5 - slot * 0.05; z = 0.12 + slot * 0.04;
        } else {
          const away = clamp(-slot, 0, 1);
          x = 0.2 + away * 0.9; y = 1.5 + away * 1.5; z = 0.12;
        }
        cu.g.position.set(x, y, z);
        cu.g.visible = slot > -0.95;
        const press = slot <= 0 && slot > -0.35 ? Math.sin((-slot / 0.35) * Math.PI) : 0;
        cu.g.position.z -= 0.05 * press;
        cu.inner.scale.setScalar(0.42 * (1 - 0.12 * press));
        cu.ring.material.opacity = front && slot > -0.5 ? (1 + slot * 2) * 0.8 : 0;
        cu.ring.scale.setScalar(1 + (-slot) * 6);
      });
      const anyPress = S5.queue.some((_, i) => { const s = i - ql / per; return s <= 0 && s > -0.35; });
      S5.btn.position.z = anyPress ? -0.035 : 0;
      S5.btnLbl.position.z = anyPress ? 0.025 : 0.06;
      S5.badgeQueue.visible = t > tLine - 0.6;
      camera.position.set(0.1, 2.05, 5.6 - 0.25 * smooth(tBas, cuts[6], t));
      camera.lookAt(0, 2.0, 0);
    }
  } else {
    // S6: loop back - cursor clock runs at (t - DUR) so the final frame equals frame 0 exactly
    const tc = t - DUR;
    S6.mon.update(t - DUR, tc);
    S6.core.animate(t);
    const tDim = cue(6, "dimaag"), tHa = cue(6, "haath"), tIs = cue(6, "isiliye");
    const fade = 1 - smooth(tIs - 0.15, DUR - 0.12, t);
    const coreOn = smooth(cuts[6], cuts[6] + 0.5, t) * fade;
    S6.core.g.scale.setScalar(Math.max(0.001, coreOn));
    S6.core.g.visible = coreOn > 0.01;
    const beamOn = smooth(tHa - 0.25, tHa + 0.1, t) * fade;
    const coreW = _v2.set(0, 3.75 - 0.0, 0.1);
    S6.mon.g.updateMatrixWorld(true);
    S6.beams.forEach((bm, i) => {
      const cw = new THREE.Vector3();
      S6.mon.cursors[i].g.getWorldPosition(cw);
      bm.visible = beamOn > 0.02;
      placeBeam(bm, coreW, cw);
      bm.material.opacity = 0.85 * beamOn;
    });
    S6.bBrain.visible = t > tDim - 0.15 && fade > 0.5;
    S6.bBrain.position.set(-0.85, 3.75, 0.2);
    S6.bHands.visible = t > tHa - 0.15 && fade > 0.5;
    S6.bHands.position.set(0.85, 3.75, 0.2);
    S6.mouseRing.material.opacity = 0;
    // camera: pulled back to show the brain, then glides exactly into the frame-0 desk pose
    const back = 1 - smooth(tIs - 0.2, DUR, t);
    camera.position.set(0, lerp(DESK_CAM.pos[1], 2.35, back), lerp(DESK_CAM.pos[2], 7.0, back));
    camera.lookAt(0, lerp(DESK_CAM.look[1], 2.3, back), 0);
  }

  camera.updateProjectionMatrix();
  renderer.render(scene, camera);
  drawOneWordPop(t);
}

const compCanvas = document.createElement("canvas");
compCanvas.width = W; compCanvas.height = H;
const compCtx = compCanvas.getContext("2d", { alpha: false });
window.captureFrameB64 = (t, quality = 0.92) => {
  seekTo(t);
  compCtx.drawImage(glCanvas, 0, 0);
  compCtx.drawImage(uiCanvas, 0, 0);
  const dataUrl = compCanvas.toDataURL("image/jpeg", quality);
  return dataUrl.slice(dataUrl.indexOf(",") + 1);
};

window.DUR = TL.duration;
window.EXPLAINER_META = { id: TL.id, duration: TL.duration, title: "Agent Swarm + MCP: 1 Brain, 10 Hands" };
window.seekTo = seekTo;
seekTo(Number(qs.get("t") || 0.5));
window.READY = true;
