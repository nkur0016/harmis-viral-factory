// Studio-Grade 3D PBR Procedural Animation · Why Street Dogs Chase Scooters at Night
// Float32 HDRI Studio Softbox Reflections + Real Cast Shadows + WordBoundary-Locked 3D Mechanics
import * as THREE from "three";

const qs = new URLSearchParams(location.search);
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

const TL = await (await fetch("./build/timeline.json")).json();

// Load bold rounded sans font for crisp 1-word pop captions & in-world 3D gauges
await document.fonts.ready;

const glCanvas = document.getElementById("gl");
const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.14;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(36, W / H, 0.1, 140);

// ---- Float32 Equirectangular HDRI Studio Softbox Reflection Map (gleaming chrome, steel, paint & glass!)
function buildStudioHDRI() {
  const w = 512, h = 256, rgb = new Float32Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const u = x / w, v = y / h;
      let r = 0.10 + 0.42 * v, g = 0.12 + 0.45 * v, b = 0.16 + 0.52 * v;
      // Overhead industrial strip softboxes
      if (v > 0.76 && ((u > 0.12 && u < 0.42) || (u > 0.58 && u < 0.88))) {
        r = 3.2; g = 3.25; b = 3.4;
      }
      // Side rim softbox cards (warm key + cool cyan rim)
      if (v > 0.38 && v < 0.74 && u > 0.48 && u < 0.56) {
        r = 3.6; g = 3.1; b = 2.5;
      }
      if (v > 0.40 && v < 0.72 && u > 0.82 && u < 0.89) {
        r = 2.1; g = 2.9; b = 3.8;
      }
      // Dark horizon reflection line for crisp chrome contrast
      if (v > 0.33 && v < 0.39) {
        r *= 0.18; g *= 0.18; b *= 0.22;
      }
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

// ---- Global Cinema Lighting Rig
const hemiLight = new THREE.HemisphereLight(0xe4f0ff, 0x222938, 0.95);
scene.add(hemiLight);

const keyLight = new THREE.DirectionalLight(0xfff6e8, 2.5);
keyLight.position.set(6, 11, 8);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
Object.assign(keyLight.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 0.5, far: 35 });
keyLight.shadow.bias = -0.0005;
scene.add(keyLight);

const rimLight = new THREE.DirectionalLight(0x60c5ff, 1.35);
rimLight.position.set(-7, 6, -6);
scene.add(rimLight);

// ---- PBR Material Library
const pbr = (color, metalness = 0.1, roughness = 0.35, extra = {}) =>
  new THREE.MeshStandardMaterial({ color, metalness, roughness, ...extra });
const MAT = {
  chrome: pbr("#dce4ee", 0.96, 0.14),
  brushedSteel: pbr("#aeb8c4", 0.88, 0.26),
  darkSteel: pbr("#2d333d", 0.78, 0.34),
  rubber: pbr("#17191e", 0.08, 0.62),
  vespaMint: new THREE.MeshPhysicalMaterial({ color: "#4fd1a5", metalness: 0.25, roughness: 0.22, clearcoat: 0.85, clearcoatRoughness: 0.12 }),
  bikeRed: new THREE.MeshPhysicalMaterial({ color: "#e11d38", metalness: 0.35, roughness: 0.20, clearcoat: 0.9, clearcoatRoughness: 0.1 }),
  santaRed: pbr("#dc1e2e", 0.05, 0.65),
  santaWhite: pbr("#f5f7fa", 0.02, 0.75),
  dogBrownCoat: pbr("#8c7a4b", 0.05, 0.65), // How a dog's dichromatic eye sees red!
  velvetGreen: pbr("#146c43", 0.08, 0.58),
  gold: pbr("#f5b82e", 0.94, 0.18),
  leather: pbr("#3a261a", 0.1, 0.52),
  dogBlack: pbr("#1c2028", 0.12, 0.44),
  dogTan: pbr("#c78d52", 0.08, 0.52),
  dogCream: pbr("#eadbc8", 0.06, 0.55),
  dogBrown: pbr("#6e472b", 0.08, 0.52),
  collarRed: pbr("#ef233c", 0.2, 0.35),
  collarBlue: pbr("#2563eb", 0.2, 0.35),
  tonguePink: pbr("#f47280", 0.05, 0.35),
  eyeWhite: pbr("#f8fafc", 0.05, 0.15),
  eyePupil: pbr("#090b10", 0.1, 0.1),
  glowCyan: new THREE.MeshBasicMaterial({ color: "#00f0ff", toneMapped: false }),
  glowRed: new THREE.MeshBasicMaterial({ color: "#ff2a3c", toneMapped: false }),
  glowAmber: new THREE.MeshBasicMaterial({ color: "#ffb703", toneMapped: false }),
  glowGreen: new THREE.MeshBasicMaterial({ color: "#16f27a", toneMapped: false }),
  headlamp: new THREE.MeshBasicMaterial({ color: "#fff8d6", toneMapped: false }),
  glassFilter: new THREE.MeshPhysicalMaterial({
    color: "#93c5fd", transparent: true, opacity: 0.28, roughness: 0.06,
    metalness: 0.12, clearcoat: 1.0, clearcoatRoughness: 0.05,
  }),
};

// Helper utilities
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, f) => a + (b - a) * f;
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

function addMesh(parent, geo, mat, x = 0, y = 0, z = 0, cast = true) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  m.castShadow = cast && !mat.isMeshBasicMaterial;
  m.receiveShadow = !mat.isMeshBasicMaterial;
  parent.add(m);
  return m;
}

function makeCanvasTex(w, h, drawFn) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  drawFn(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function chamferRingGeo(rIn, rOut, z0, z1, bevel = 0.02, segs = 56) {
  const b = Math.min(bevel, (rOut - rIn) * 0.4, (z1 - z0) * 0.4);
  const pts = [
    [rOut, z0 + b], [rOut, z1 - b], [rOut - b, z1], [rIn + b, z1],
    [rIn, z1 - b], [rIn, z0 + b], [rIn + b, z0], [rOut - b, z0], [rOut, z0 + b],
  ].map(([x, y]) => new THREE.Vector2(x, y));
  const g = new THREE.LatheGeometry(pts, segs);
  g.rotateX(Math.PI / 2);
  return g;
}

// ---- Reusable Detailed 3D Wheel + Ventilated Disc Brake Assembly
function buildWheelAssembly(radius = 0.42, tireTube = 0.13, withDisc = true) {
  const root = new THREE.Group();
  const spin = new THREE.Group();
  root.add(spin);

  // Rubber tire + tread ribs
  const tire = addMesh(spin, new THREE.TorusGeometry(radius, tireTube, 24, 56), MAT.rubber);
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2;
    const rib = addMesh(spin, new THREE.BoxGeometry(0.035, 0.03, tireTube * 1.95), MAT.rubber,
      Math.cos(a) * (radius + tireTube * 0.86), Math.sin(a) * (radius + tireTube * 0.86), 0, false);
    rib.rotation.z = a;
  }
  // Chamfered Chrome Rim + 6 Alloy Spokes + Hub
  addMesh(spin, chamferRingGeo(radius * 0.62, radius * 0.77, -0.075, 0.075, 0.015), MAT.chrome);
  addMesh(spin, chamferRingGeo(0.04, radius * 0.24, -0.085, 0.085, 0.012), MAT.chrome);
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    const sp = addMesh(spin, new THREE.BoxGeometry(0.055, radius * 0.66, 0.045), MAT.brushedSteel,
      Math.cos(a) * radius * 0.40, Math.sin(a) * radius * 0.40, 0);
    sp.rotation.z = a - Math.PI / 2;
  }

  let disc = null, heatRing = null, caliper = null;
  if (withDisc) {
    disc = addMesh(spin, chamferRingGeo(radius * 0.25, radius * 0.56, 0.085, 0.11, 0.004), MAT.brushedSteel);
    // Drilled cooling holes on brake rotor
    for (let i = 0; i < 18; i++) {
      const a = (i / 18) * Math.PI * 2;
      const r = radius * (i % 2 === 0 ? 0.36 : 0.46);
      const hole = addMesh(spin, new THREE.CylinderGeometry(0.018, 0.018, 0.032, 12), MAT.darkSteel,
        Math.cos(a) * r, Math.sin(a) * r, 0.098, false);
      hole.rotation.x = Math.PI / 2;
    }
    heatRing = addMesh(spin, new THREE.RingGeometry(radius * 0.31, radius * 0.52, 48),
      new THREE.MeshBasicMaterial({ color: "#ff5500", transparent: true, opacity: 0.0, side: THREE.DoubleSide, toneMapped: false }),
      0, 0, 0.113, false);

    // Fixed crimson hydraulic brake caliper
    caliper = new THREE.Group();
    caliper.position.set(-radius * 0.38, radius * 0.22, 0.10);
    caliper.rotation.z = -0.52;
    addMesh(caliper, new THREE.BoxGeometry(0.18, 0.24, 0.13), MAT.bikeRed);
    addMesh(caliper, new THREE.CylinderGeometry(0.038, 0.038, 0.145, 16), MAT.chrome, 0.02, 0.04, 0).rotation.x = Math.PI / 2;
    addMesh(caliper, new THREE.CylinderGeometry(0.038, 0.038, 0.145, 16), MAT.chrome, 0.02, -0.05, 0).rotation.x = Math.PI / 2;
    root.add(caliper);
  }

  return { root, spin, disc, heatRing, caliper };
}

// ---- Mint-Green Vintage 3D Vespa Scooter + Velvet Santa Gift Sack + Tail Brake Light
function buildVespaScooter() {
  const g = new THREE.Group(); // faces +X direction
  const wRear = buildWheelAssembly(0.34, 0.11, true);
  wRear.root.position.set(-0.78, 0.45, 0);
  const wFront = buildWheelAssembly(0.34, 0.11, true);
  wFront.root.position.set(0.84, 0.45, 0);
  g.add(wRear.root, wFront.root);

  // Curved rear engine cowls + floorboard + front leg-shield apron
  const cowlL = addMesh(g, new THREE.SphereGeometry(0.42, 32, 24), MAT.vespaMint, -0.68, 0.72, 0.18);
  cowlL.scale.set(1.38, 0.85, 0.65);
  const cowlR = addMesh(g, new THREE.SphereGeometry(0.42, 32, 24), MAT.vespaMint, -0.68, 0.72, -0.18);
  cowlR.scale.set(1.38, 0.85, 0.65);
  addMesh(g, new THREE.BoxGeometry(1.18, 0.10, 0.56), MAT.vespaMint, 0.02, 0.44, 0);
  addMesh(g, new THREE.BoxGeometry(1.05, 0.03, 0.48), MAT.rubber, 0.02, 0.50, 0);

  // Curved front apron + fender + steering column + chrome headlamp
  const apron = addMesh(g, new THREE.CylinderGeometry(0.26, 0.34, 0.96, 24, 1, false, -Math.PI * 0.45, Math.PI * 0.9), MAT.vespaMint, 0.62, 0.94, 0);
  apron.rotation.y = Math.PI / 2;
  apron.rotation.z = -0.22;
  const fender = addMesh(g, new THREE.SphereGeometry(0.36, 28, 20, 0, Math.PI * 2, 0, Math.PI * 0.52), MAT.vespaMint, 0.84, 0.55, 0);
  fender.scale.set(1.15, 0.85, 0.65);

  const headPod = addMesh(g, new THREE.SphereGeometry(0.18, 24, 20), MAT.vespaMint, 0.54, 1.46, 0);
  headPod.scale.set(1.2, 0.9, 1.0);
  addMesh(g, chamferRingGeo(0.11, 0.145, -0.02, 0.03, 0.008), MAT.chrome, 0.68, 1.46, 0).rotation.y = Math.PI / 2;
  addMesh(g, new THREE.CircleGeometry(0.115, 24), MAT.headlamp, 0.70, 1.46, 0, false).rotation.y = Math.PI / 2;

  // Chrome handlebars + grips
  const bar = addMesh(g, new THREE.CylinderGeometry(0.026, 0.026, 0.78, 16), MAT.chrome, 0.50, 1.46, 0);
  bar.rotation.x = Math.PI / 2;
  addMesh(g, new THREE.CylinderGeometry(0.036, 0.036, 0.16, 16), MAT.rubber, 0.50, 1.46, 0.36).rotation.x = Math.PI / 2;
  addMesh(g, new THREE.CylinderGeometry(0.036, 0.036, 0.16, 16), MAT.rubber, 0.50, 1.46, -0.36).rotation.x = Math.PI / 2;

  // Leather saddle + Stylized Rider Coat/Gloves (back/side silhouette — zero uncanny human face!)
  const seat = addMesh(g, new THREE.CapsuleGeometry(0.18, 0.42, 10, 20), MAT.leather, -0.44, 1.02, 0);
  seat.rotation.z = Math.PI / 2;
  seat.scale.set(0.75, 1.0, 1.15);

  // Santa crimson coat torso + white fur trim + red mittens gripping bars + Santa cap!
  const rider = new THREE.Group();
  g.add(rider);
  const torso = addMesh(rider, new THREE.CapsuleGeometry(0.26, 0.42, 12, 24), MAT.santaRed, -0.22, 1.38, 0);
  torso.rotation.z = -0.32;
  addMesh(rider, new THREE.TorusGeometry(0.27, 0.055, 12, 28), MAT.santaWhite, -0.30, 1.16, 0).rotation.x = Math.PI / 2;
  addMesh(rider, new THREE.TorusGeometry(0.265, 0.035, 10, 28), MAT.leather, -0.25, 1.30, 0).rotation.x = Math.PI / 2;
  // Santa hat + fluffy pom-pom (no face exposed — pure stylized helmet/hat silhouette!)
  const helm = addMesh(rider, new THREE.SphereGeometry(0.19, 24, 20), MAT.darkSteel, -0.05, 1.76, 0);
  addMesh(rider, new THREE.TorusGeometry(0.19, 0.05, 12, 24), MAT.santaWhite, -0.05, 1.78, 0).rotation.x = Math.PI / 2 - 0.15;
  const coneHat = addMesh(rider, new THREE.ConeGeometry(0.18, 0.38, 20), MAT.santaRed, -0.14, 1.98, 0);
  coneHat.rotation.z = 0.55;
  const pom = addMesh(rider, new THREE.SphereGeometry(0.065, 16, 14), MAT.santaWhite, -0.30, 2.08, 0);
  // Arms + white cuffs + red mittens on grips
  for (const sz of [-1, 1]) {
    const arm = addMesh(rider, new THREE.CapsuleGeometry(0.075, 0.44, 8, 16), MAT.santaRed, 0.18, 1.47, sz * 0.25);
    arm.rotation.z = 1.28;
    arm.rotation.y = -sz * 0.22;
    addMesh(rider, new THREE.SphereGeometry(0.07, 16, 12), MAT.santaRed, 0.48, 1.47, sz * 0.34);
    const leg = addMesh(rider, new THREE.CapsuleGeometry(0.095, 0.42, 8, 16), MAT.santaRed, 0.06, 0.86, sz * 0.18);
    leg.rotation.z = 0.35;
    addMesh(rider, new THREE.CapsuleGeometry(0.08, 0.16, 8, 12), MAT.leather, 0.18, 0.56, sz * 0.18).rotation.z = Math.PI / 2;
  }

  // Huge Patched Green Velvet Santa Gift Sack on rear chrome rack + Gold Jingle Bells + Gift Boxes!
  addMesh(g, new THREE.CylinderGeometry(0.022, 0.022, 0.52, 12), MAT.chrome, -1.04, 0.96, 0).rotation.x = Math.PI / 2;
  const sack = new THREE.Group();
  sack.position.set(-0.92, 1.38, 0);
  g.add(sack);
  const sackBody = addMesh(sack, new THREE.SphereGeometry(0.46, 28, 24), MAT.velvetGreen);
  sackBody.scale.set(1.05, 1.18, 0.95);
  addMesh(sack, new THREE.TorusGeometry(0.22, 0.035, 10, 24), MAT.gold, 0.05, 0.46, 0).rotation.x = Math.PI / 2;
  addMesh(sack, new THREE.BoxGeometry(0.22, 0.22, 0.22), MAT.bikeRed, -0.06, 0.58, 0.08).rotation.z = 0.25;
  addMesh(sack, new THREE.SphereGeometry(0.075, 16, 14), MAT.gold, -0.24, 0.48, -0.14);

  // Rear chrome exhaust + glowing red brake tail-light
  const exhaust = addMesh(g, new THREE.CylinderGeometry(0.048, 0.058, 0.56, 16), MAT.chrome, -0.82, 0.36, 0.26);
  exhaust.rotation.z = Math.PI / 2 - 0.08;
  const tailMat = new THREE.MeshBasicMaterial({ color: "#ff1e2d", toneMapped: false });
  const tailLight = addMesh(g, new THREE.SphereGeometry(0.065, 16, 12), tailMat, -1.10, 0.84, 0, false);

  return { group: g, wRear, wFront, sack, pom, tailLight, tailMat };
}

// ---- Articulated 3D Indian Street Dog (Gallop Cycle, Sleeping Pose, Alert Ear Pop, Confused Head-Tilt!)
function buildStreetDog(coatMat = MAT.dogBlack, collarMat = MAT.collarRed, scale = 1.0) {
  const root = new THREE.Group();
  root.scale.setScalar(scale);

  const body = new THREE.Group();
  body.position.y = 0.48;
  root.add(body);

  // Sculpted ribcage + waist + haunches
  const chest = addMesh(body, new THREE.CapsuleGeometry(0.165, 0.34, 12, 20), coatMat, 0.10, 0.02, 0);
  chest.rotation.z = Math.PI / 2;
  const hip = addMesh(body, new THREE.SphereGeometry(0.145, 20, 16), coatMat, -0.22, 0.01, 0);
  hip.scale.set(1.25, 0.95, 0.92);

  // Collar + chrome tag
  const collar = addMesh(body, new THREE.TorusGeometry(0.145, 0.026, 10, 24), collarMat, 0.28, 0.09, 0);
  collar.rotation.y = Math.PI / 2;
  collar.rotation.x = 0.35;
  addMesh(body, new THREE.SphereGeometry(0.032, 12, 10), MAT.gold, 0.32, -0.05, 0);

  // Neck + Head Pivot (supports head-tilt & barking jaw!)
  const neck = new THREE.Group();
  neck.position.set(0.32, 0.12, 0);
  body.add(neck);
  addMesh(neck, new THREE.CapsuleGeometry(0.11, 0.16, 10, 16), coatMat, 0.05, 0.08, 0).rotation.z = -0.55;

  const head = new THREE.Group();
  head.position.set(0.12, 0.18, 0);
  neck.add(head);

  const cranium = addMesh(head, new THREE.SphereGeometry(0.135, 24, 18), coatMat, 0, 0.02, 0);
  cranium.scale.set(1.12, 0.96, 0.94);
  // Upper snout + nose
  const snout = addMesh(head, new THREE.CapsuleGeometry(0.068, 0.15, 10, 16), coatMat, 0.15, -0.02, 0);
  snout.rotation.z = Math.PI / 2 + 0.08;
  addMesh(head, new THREE.SphereGeometry(0.038, 14, 12), MAT.rubber, 0.25, 0.0, 0);

  // Articulated Lower Jaw + Pink Tongue
  const jaw = new THREE.Group();
  jaw.position.set(0.07, -0.055, 0);
  head.add(jaw);
  const lowJaw = addMesh(jaw, new THREE.CapsuleGeometry(0.048, 0.13, 8, 14), coatMat, 0.08, -0.01, 0);
  lowJaw.rotation.z = Math.PI / 2;
  const tongue = addMesh(jaw, new THREE.CapsuleGeometry(0.032, 0.09, 6, 10), MAT.tonguePink, 0.11, 0.015, 0);
  tongue.rotation.z = Math.PI / 2;
  tongue.scale.y = 0.45;

  // Expressive Eyes + Pointed Indie Ears
  const ears = [];
  for (const sz of [-1, 1]) {
    addMesh(head, new THREE.SphereGeometry(0.032, 14, 12), MAT.eyeWhite, 0.09, 0.055, sz * 0.088);
    addMesh(head, new THREE.SphereGeometry(0.020, 12, 10), MAT.eyePupil, 0.112, 0.057, sz * 0.094);
    const earPiv = new THREE.Group();
    earPiv.position.set(-0.02, 0.11, sz * 0.085);
    const earCone = addMesh(earPiv, new THREE.ConeGeometry(0.052, 0.16, 12), coatMat, 0, 0.075, 0);
    earCone.scale.set(0.65, 1.0, 1.0);
    head.add(earPiv);
    ears.push(earPiv);
  }

  // Curled Indie Tail
  const tailPiv = new THREE.Group();
  tailPiv.position.set(-0.36, 0.08, 0);
  body.add(tailPiv);
  const tail = addMesh(tailPiv, new THREE.CapsuleGeometry(0.028, 0.24, 8, 12), coatMat, -0.08, 0.10, 0);
  tail.rotation.z = 0.75;

  // 4 Articulated Legs (FL, FR, BL, BR)
  const legs = [];
  const legPos = [
    [0.22, -0.06, 0.10],  // FL
    [0.22, -0.06, -0.10], // FR
    [-0.24, -0.05, 0.10], // BL
    [-0.24, -0.05, -0.10] // BR
  ];
  for (const [lx, ly, lz] of legPos) {
    const hipPiv = new THREE.Group();
    hipPiv.position.set(lx, ly, lz);
    addMesh(hipPiv, new THREE.CapsuleGeometry(0.044, 0.20, 8, 12), coatMat, 0, -0.11, 0);
    const kneePiv = new THREE.Group();
    kneePiv.position.set(0, -0.22, 0);
    hipPiv.add(kneePiv);
    addMesh(kneePiv, new THREE.CapsuleGeometry(0.036, 0.18, 8, 12), coatMat, 0, -0.09, 0);
    addMesh(kneePiv, new THREE.SphereGeometry(0.046, 12, 10), coatMat, 0.025, -0.19, 0).scale.set(1.3, 0.65, 0.9);
    body.add(hipPiv);
    legs.push({ hipPiv, kneePiv });
  }

  function setPose(t, mode = "gallop", phase = 0, extra = {}) {
    head.rotation.set(0, 0, 0);
    neck.rotation.set(0, 0, 0);
    body.rotation.set(0, 0, 0);
    if (mode === "gallop") {
      const cyc = t * 14.5 + phase;
      body.position.y = 0.49 + Math.abs(Math.sin(cyc)) * 0.11;
      body.rotation.z = Math.sin(cyc) * 0.14;
      // Rotary gallop phase offsets for front & hind pairs
      const phases = [0, 0.45, Math.PI, Math.PI + 0.45];
      legs.forEach((L, idx) => {
        const s = Math.sin(cyc + phases[idx]);
        L.hipPiv.rotation.z = s * 0.85;
        L.kneePiv.rotation.z = -Math.max(0, -s) * 0.95 - 0.15;
      });
      jaw.rotation.z = -0.18 - 0.28 * Math.max(0, Math.sin(t * 11 + phase));
      ears[0].rotation.set(-0.25, 0, -0.45);
      ears[1].rotation.set(0.25, 0, -0.45);
      tailPiv.rotation.z = -0.35 + Math.sin(cyc * 1.2) * 0.25;
      tailPiv.rotation.y = Math.sin(t * 9) * 0.2;
    } else if (mode === "sleep") {
      body.position.y = 0.17;
      body.rotation.x = 0.18;
      legs.forEach((L, idx) => {
        L.hipPiv.rotation.z = idx < 2 ? 1.35 : -1.35;
        L.kneePiv.rotation.z = 0.2;
      });
      neck.rotation.z = -0.38;
      head.rotation.y = 0.25;
      jaw.rotation.z = 0;
      ears[0].rotation.set(-0.7, 0, -0.3);
      ears[1].rotation.set(0.7, 0, -0.3);
      tailPiv.rotation.z = -0.8;
    } else if (mode === "alert") {
      const pop = extra.pop ?? 1;
      body.position.y = lerp(0.17, 0.48, pop);
      legs.forEach((L) => { L.hipPiv.rotation.z = 0; L.kneePiv.rotation.z = -0.08; });
      neck.rotation.z = 0.18 * pop;
      head.rotation.y = extra.yaw ?? 0;
      jaw.rotation.z = -0.12 * pop;
      // Ears snap straight upright!
      ears[0].rotation.set(-0.08, 0, 0.08 * pop);
      ears[1].rotation.set(0.08, 0, 0.08 * pop);
      tailPiv.rotation.z = 0.25;
      tailPiv.rotation.y = Math.sin(t * 14) * 0.3;
    } else if (mode === "confused") {
      // Sitting / standing still with hilarious head-tilt!
      body.position.y = 0.42;
      body.rotation.z = 0.22; // slight sit lean
      legs[0].hipPiv.rotation.z = -0.15; legs[0].kneePiv.rotation.z = 0;
      legs[1].hipPiv.rotation.z = -0.15; legs[1].kneePiv.rotation.z = 0;
      legs[2].hipPiv.rotation.z = 0.55; legs[2].kneePiv.rotation.z = -0.75;
      legs[3].hipPiv.rotation.z = 0.55; legs[3].kneePiv.rotation.z = -0.75;
      const tilt = Math.sin(t * 3.4) * 0.48;
      head.rotation.x = tilt; // comical sideways head tilt facing +X!
      head.rotation.y = extra.yaw ?? 0;
      jaw.rotation.z = -0.08;
      // One ear perked, one ear flopped sideways!
      ears[0].rotation.set(-0.15, 0, 0.1);
      ears[1].rotation.set(0.85, 0, -0.35);
      tailPiv.rotation.y = Math.sin(t * 5.0) * 0.35;
    }
  }

  return { root, head, setPose };
}

function build3DBadge(text, bgHex = "#111827", fgHex = "#ffffff", borderHex = "#38bdf8", wWorld = 1.35, hWorld = 0.46) {
  const cw = Math.max(640, Math.round(200 * (wWorld / Math.max(0.2, hWorld))));
  const ch = 200;
  const tex = makeCanvasTex(cw, ch, (g, w, h) => {
    g.clearRect(0, 0, w, h);
    g.fillStyle = bgHex;
    g.strokeStyle = borderHex;
    g.lineWidth = 12;
    g.beginPath();
    g.roundRect(12, 12, w - 24, h - 24, 36);
    g.fill();
    g.stroke();
    g.fillStyle = fgHex;
    let fs = 86;
    while (fs > 32) {
      g.font = `900 ${fs}px system-ui, -apple-system, 'Segoe UI', sans-serif`;
      if (g.measureText(text).width <= w - 88) break;
      fs -= 4;
    }
    g.textAlign = "center";
    g.textBaseline = "middle";
    g.fillText(text, w / 2, h / 2 + 4);
  });
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(wWorld, hWorld),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false, side: THREE.DoubleSide })
  );
  return m;
}

// ============================================================================
// BUILD ALL 7 DISTINCT 3D WORLDS (100% Real Moving 3D Objects in Every Scene!)
// ============================================================================
const worlds = Array.from({ length: 7 }, () => {
  const g = new THREE.Group();
  g.visible = false;
  scene.add(g);
  return g;
});

// ---- WORLD 0 & 4 & 6 SHARED ALLEYWAY BUILDER (Wet Asphalt + Colourful Shuttered Indian Shops)
function populateIndianAlley(parent, length = 36) {
  const roadTex = makeCanvasTex(512, 512, (g, w, h) => {
    g.fillStyle = "#1c222d";
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 1600; i++) {
      const v = 22 + ((i * 73) % 28);
      g.fillStyle = `rgb(${v},${v + 4},${v + 10})`;
      g.fillRect((i * 97) % w, (i * 53) % h, 5, 3);
    }
    // Wet center sheen & dashed lane stripe
    g.fillStyle = "rgba(255,215,130,0.55)";
    g.fillRect(0, h / 2 - 8, w * 0.55, 16);
  });
  roadTex.wrapS = roadTex.wrapT = THREE.RepeatWrapping;
  roadTex.repeat.set(8, 2);
  const road = addMesh(parent, new THREE.PlaneGeometry(length, 9),
    new THREE.MeshStandardMaterial({ map: roadTex, roughness: 0.24, metalness: 0.15 }), 0, 0, 0, false);
  road.rotation.x = -Math.PI / 2;

  const wallColors = ["#2b5876", "#6b3fa0", "#1f6f78", "#8f3b5b", "#2a4d69", "#b5651d"];
  const shutterMat = pbr("#4a5568", 0.72, 0.38);
  const buildings = new THREE.Group();
  parent.add(buildings);
  for (let i = -5; i <= 5; i++) {
    const bx = i * 3.4;
    const wMat = pbr(wallColors[Math.abs(i) % wallColors.length], 0.08, 0.72);
    addMesh(buildings, new THREE.BoxGeometry(3.25, 4.2, 0.6), wMat, bx, 2.1, -2.5);
    // Corrugated shop shutter + awning + warm streetlamp pool
    addMesh(buildings, new THREE.BoxGeometry(2.1, 2.3, 0.08), shutterMat, bx, 1.15, -2.18);
    addMesh(buildings, new THREE.BoxGeometry(2.4, 0.16, 0.55), MAT.chrome, bx, 2.38, -2.0);
    if (i % 2 === 0) {
      addMesh(buildings, new THREE.CylinderGeometry(0.04, 0.05, 3.3, 10), MAT.darkSteel, bx + 1.4, 1.65, -1.8);
      addMesh(buildings, new THREE.SphereGeometry(0.13, 14, 12), MAT.headlamp, bx + 1.4, 3.32, -1.55, false);
    }
  }
  return { road, roadTex, buildings };
}

// ---- SCENE 0: Midnight Indian Gali Santa Scooter Chase (0.00s – 7.28s)
const S0 = (() => {
  const g = worlds[0];
  const alley = populateIndianAlley(g);
  const vespa = buildVespaScooter();
  g.add(vespa.group);
  const leadDog = buildStreetDog(MAT.dogBlack, MAT.collarRed, 1.05);
  const dog2 = buildStreetDog(MAT.dogTan, MAT.collarBlue, 0.96);
  const dog3 = buildStreetDog(MAT.dogCream, MAT.collarRed, 0.90);
  g.add(leadDog.root, dog2.root, dog3.root);

  // Tumbled 3D gift box bouncing behind scooter
  const gift = new THREE.Group();
  addMesh(gift, new THREE.BoxGeometry(0.28, 0.28, 0.28), MAT.bikeRed);
  addMesh(gift, new THREE.BoxGeometry(0.30, 0.06, 0.30), MAT.gold);
  addMesh(gift, new THREE.BoxGeometry(0.06, 0.30, 0.30), MAT.gold);
  g.add(gift);

  return { alley, vespa, leadDog, dog2, dog3, gift };
})();

// ---- SCENE 1: Studio 3D Dichromatic Dog Vision Optical Lab (7.28s – 13.94s)
const S1 = (() => {
  const g = worlds[1];
  // Gleaming industrial studio floor (exact @mindtrail69 cool steel concrete!)
  const floor = addMesh(g, new THREE.PlaneGeometry(30, 30), pbr("#242c38", 0.18, 0.22), 0, 0, 0, false);
  floor.rotation.x = -Math.PI / 2;

  // Brushed Stainless-Steel Rotating Pedestal
  const ped = new THREE.Group();
  g.add(ped);
  addMesh(ped, new THREE.CylinderGeometry(1.15, 1.28, 0.18, 64), MAT.chrome, 0, 0.09, 0);
  addMesh(ped, new THREE.CylinderGeometry(0.96, 1.05, 0.14, 64), MAT.brushedSteel, 0, 0.24, 0);

  // Subject on pedestal: Left half / Right half split or transforming Red Santa Coat & Gift Torus!
  const coatGroup = new THREE.Group();
  coatGroup.position.set(0, 1.15, 0);
  g.add(coatGroup);
  const dynRedMat = new THREE.MeshPhysicalMaterial({ color: "#e11d2e", roughness: 0.32, metalness: 0.08, clearcoat: 0.6 });
  const coatTorso = addMesh(coatGroup, new THREE.CapsuleGeometry(0.46, 0.66, 16, 32), dynRedMat, 0, 0, 0);
  addMesh(coatGroup, new THREE.TorusGeometry(0.47, 0.085, 14, 36), MAT.santaWhite, 0, -0.36, 0).rotation.x = Math.PI / 2;
  addMesh(coatGroup, new THREE.TorusGeometry(0.26, 0.065, 12, 28), MAT.santaWhite, 0, 0.44, 0).rotation.x = Math.PI / 2;
  addMesh(coatGroup, new THREE.TorusGeometry(0.465, 0.055, 10, 32), MAT.leather, 0, -0.04, 0).rotation.x = Math.PI / 2;
  addMesh(coatGroup, new THREE.BoxGeometry(0.16, 0.14, 0.06), MAT.gold, 0, -0.04, 0.47);

  // 3 Photoreceptor Cone Pillars behind/above: RED (X OFF!), BLUE, YELLOW
  const cones = [];
  const coneSpecs = [
    { x: -0.76, col: "#ef233c", lbl: "RED: 0%" },
    { x: 0.0,   col: "#3b82f6", lbl: "BLUE: ON" },
    { x: 0.76,  col: "#eab308", lbl: "YELLOW: ON" },
  ];
  coneSpecs.forEach((cs) => {
    const cg = new THREE.Group();
    cg.position.set(cs.x, 2.52, -0.4);
    const mat = new THREE.MeshPhysicalMaterial({ color: cs.col, emissive: cs.col, emissiveIntensity: 0.35, roughness: 0.18, metalness: 0.1, clearcoat: 0.8 });
    const bar = addMesh(cg, new THREE.CylinderGeometry(0.18, 0.22, 0.74, 32), mat, 0, 0, 0);
    addMesh(cg, chamferRingGeo(0.18, 0.25, -0.04, 0.04, 0.01), MAT.chrome, 0, -0.39, 0).rotation.x = Math.PI / 2;
    const badge = build3DBadge(cs.lbl, "#0f172a", "#ffffff", cs.col, 0.70, 0.26);
    badge.position.set(0, -0.64, 0.1);
    cg.add(badge);
    g.add(cg);
    cones.push({ cg, mat, bar, badge });
  });

  // Sliding 3D Brushed-Aluminum & Glass Optical Scanner Frame ("DOG EYE FILTER")
  const scanner = new THREE.Group();
  g.add(scanner);
  addMesh(scanner, new THREE.BoxGeometry(1.92, 0.08, 0.10), MAT.chrome, 0, 1.98, 0.72);
  addMesh(scanner, new THREE.BoxGeometry(1.92, 0.08, 0.10), MAT.chrome, 0, 0.34, 0.72);
  addMesh(scanner, new THREE.BoxGeometry(0.08, 1.72, 0.10), MAT.chrome, -0.92, 1.16, 0.72);
  addMesh(scanner, new THREE.BoxGeometry(0.08, 1.72, 0.10), MAT.chrome, 0.92, 1.16, 0.72);
  addMesh(scanner, new THREE.PlaneGeometry(1.78, 1.58), MAT.glassFilter, 0, 1.16, 0.72, false);
  const lensTag = build3DBadge("DOG EYE FILTER", "#0f172a", "#fde047", "#38bdf8", 1.38, 0.32);
  lensTag.position.set(0, 2.22, 0.74);
  scanner.add(lensTag);

  return { ped, coatGroup, dynRedMat, cones, scanner };
})();

// ---- SCENE 2: Parked Commuter Motorcycle (Day -> Night) + 3D Tire Scent Radar Waves (13.94s – 21.45s)
const S2 = (() => {
  const g = worlds[2];
  const floor = addMesh(g, new THREE.PlaneGeometry(30, 20), pbr("#28303d", 0.12, 0.45), 0, 0, 0, false);
  floor.rotation.x = -Math.PI / 2;
  const wallMat = pbr("#1d6fa5", 0.05, 0.72);
  addMesh(g, new THREE.BoxGeometry(16, 6, 0.4), wallMat, 0, 3.0, -2.1);

  // Detailed 3D Red-and-Chrome Indian Commuter Motorcycle
  const bike = new THREE.Group();
  bike.position.set(-0.22, 0, -0.35);
  g.add(bike);
  const bwRear = buildWheelAssembly(0.46, 0.12, false);
  bwRear.root.position.set(-0.95, 0.58, 0);
  const bwFront = buildWheelAssembly(0.46, 0.12, true);
  bwFront.root.position.set(0.98, 0.58, 0);
  bike.add(bwRear.root, bwFront.root);

  // Chrome engine block + cooling fins + exhaust pipe + red teardrop fuel tank
  addMesh(bike, new THREE.BoxGeometry(0.52, 0.44, 0.34), MAT.brushedSteel, -0.05, 0.68, 0);
  for (let k = 0; k < 5; k++) {
    addMesh(bike, new THREE.BoxGeometry(0.36, 0.025, 0.38), MAT.chrome, 0.02, 0.78 + k * 0.045, 0);
  }
  const tank = addMesh(bike, new THREE.SphereGeometry(0.34, 28, 20), MAT.bikeRed, 0.22, 1.24, 0);
  tank.scale.set(1.55, 0.78, 0.85);
  const bSeat = addMesh(bike, new THREE.CapsuleGeometry(0.16, 0.62, 10, 18), MAT.leather, -0.56, 1.14, 0);
  bSeat.rotation.z = Math.PI / 2 - 0.06;
  addMesh(bike, new THREE.CylinderGeometry(0.05, 0.065, 1.35, 16), MAT.chrome, -0.45, 0.44, 0.24).rotation.z = Math.PI / 2 + 0.06;
  // Front chrome forks + round headlamp
  for (const sz of [-1, 1]) {
    const fk = addMesh(bike, new THREE.CylinderGeometry(0.032, 0.032, 1.05, 14), MAT.chrome, 0.78, 1.04, sz * 0.13);
    fk.rotation.z = 0.38;
  }
  addMesh(bike, new THREE.CylinderGeometry(0.14, 0.14, 0.16, 20), MAT.chrome, 0.72, 1.44, 0).rotation.z = Math.PI / 2;
  addMesh(bike, new THREE.CircleGeometry(0.13, 20), MAT.headlamp, 0.81, 1.44, 0, false).rotation.y = Math.PI / 2;

  // 3D Scent Molecule Radar Rings pulsing out of front tire
  const scentRings = [];
  for (let i = 0; i < 4; i++) {
    const rm = new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? "#22c55e" : "#facc15", transparent: true, opacity: 0, toneMapped: false });
    const ring = addMesh(g, new THREE.TorusGeometry(0.55, 0.022, 12, 48), rm, 0.76, 0.58, -0.1, false);
    scentRings.push({ ring, rm });
  }

  // Sleeping -> Alert Black Dog in foreground + 3D "!" Alert Badge
  const dog = buildStreetDog(MAT.dogBlack, MAT.collarRed, 1.12);
  dog.root.position.set(-0.22, 0, 0.92);
  dog.root.rotation.y = 0.35;
  g.add(dog.root);

  const alertBadge = build3DBadge("RIVAL SCENT!", "#450a0a", "#fde047", "#ef4444", 1.28, 0.34);
  alertBadge.position.set(-0.08, 1.48, 0.95);
  alertBadge.visible = false;
  g.add(alertBadge);

  return { wallMat, bike, bwRear, bwFront, scentRings, dog, alertBadge };
})();

// ---- SCENE 3: Macro High-RPM Wheel + Cyan Streamlines + 3D Wolf Chase Switch ON (21.45s – 28.11s)
const S3 = (() => {
  const g = worlds[3];
  const floor = addMesh(g, new THREE.PlaneGeometry(30, 30), pbr("#141923", 0.25, 0.24), 0, 0, 0, false);
  floor.rotation.x = -Math.PI / 2;

  // Lower Hero: Giant Macro Wheel on Brushed-Steel Test Stand + Cyan Motion Streamlines!
  const wheel = buildWheelAssembly(0.72, 0.20, true);
  wheel.root.position.set(0, 1.05, 0);
  g.add(wheel.root);
  addMesh(g, new THREE.BoxGeometry(0.16, 1.15, 0.16), MAT.brushedSteel, 0, 0.55, -0.28);
  addMesh(g, new THREE.CylinderGeometry(1.1, 1.2, 0.12, 48), MAT.darkSteel, 0, 0.06, -0.1);

  // 3D Cyan Airflow / Motion Streamlines around spinning tire (just like @mindtrail69 S24!)
  const streamGroup = new THREE.Group();
  streamGroup.position.set(0, 1.05, 0.24);
  g.add(streamGroup);
  const arcs = [];
  for (let i = 0; i < 8; i++) {
    const r = 0.98 + (i % 3) * 0.11;
    const arcGeo = new THREE.TorusGeometry(r, 0.016, 8, 36, Math.PI * 0.55);
    const arc = addMesh(streamGroup, arcGeo, i % 2 === 0 ? MAT.glowCyan : MAT.glowAmber, 0, 0, 0, false);
    arc.rotation.z = (i / 8) * Math.PI * 2;
    arcs.push(arc);
  }

  // Upper Hero: Giant 3D Mechanical Brushed-Steel Toggle Switch ("WOLF CHASE SWITCH: OFF -> ON")
  const sw = new THREE.Group();
  sw.position.set(0, 2.58, -0.15);
  g.add(sw);
  addMesh(sw, new THREE.BoxGeometry(1.58, 0.88, 0.22), MAT.darkSteel);
  addMesh(sw, chamferRingGeo(0.24, 0.34, 0.11, 0.16, 0.01), MAT.chrome);
  const ledMat = new THREE.MeshBasicMaterial({ color: "#475569", toneMapped: false });
  const ledRing = addMesh(sw, new THREE.TorusGeometry(0.37, 0.028, 10, 36), ledMat, 0, 0, 0.13, false);

  const leverPiv = new THREE.Group();
  leverPiv.position.set(0, 0, 0.14);
  sw.add(leverPiv);
  const rod = addMesh(leverPiv, new THREE.CylinderGeometry(0.055, 0.07, 0.56, 20), MAT.chrome, 0, 0.25, 0);
  const knobMat = new THREE.MeshPhysicalMaterial({ color: "#64748b", roughness: 0.2, metalness: 0.3, clearcoat: 0.9 });
  addMesh(leverPiv, new THREE.SphereGeometry(0.13, 24, 20), knobMat, 0, 0.54, 0);

  const swBadgeOff = build3DBadge("PREY DRIVE: OFF", "#1e293b", "#94a3b8", "#475569", 1.48, 0.32);
  swBadgeOff.position.set(0, 0.64, 0.14);
  const swBadgeOn = build3DBadge("WOLF CHASE: ON!", "#450a0a", "#ffffff", "#ff2a3c", 1.48, 0.32);
  swBadgeOn.position.set(0, 0.64, 0.15);
  swBadgeOn.visible = false;
  sw.add(swBadgeOff, swBadgeOn);

  // Glowing Red Predator Target Reticle around spinning wheel hub
  const reticle = new THREE.Group();
  reticle.position.set(0, 1.05, 0.32);
  addMesh(reticle, new THREE.TorusGeometry(0.56, 0.022, 10, 48), MAT.glowRed, 0, 0, 0, false);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2;
    const tick = addMesh(reticle, new THREE.BoxGeometry(0.16, 0.035, 0.02), MAT.glowRed, Math.cos(a) * 0.56, Math.sin(a) * 0.56, 0, false);
    tick.rotation.z = a;
  }
  g.add(reticle);

  return { wheel, streamGroup, leverPiv, ledMat, knobMat, swBadgeOff, swBadgeOn, reticle };
})();

// ---- SCENE 4: 4-Dog Pack Contagion Wave + Floating 3D "?" Question Marks (28.11s – 35.47s)
const S4 = (() => {
  const g = worlds[4];
  const alley = populateIndianAlley(g, 42);
  // 1 Focused Leader in front + 3 Clueless Follower Dogs behind with 3D "?" badges!
  const leader = buildStreetDog(MAT.dogBlack, MAT.collarRed, 1.15);
  const fol1 = buildStreetDog(MAT.dogTan, MAT.collarBlue, 1.0);
  const fol2 = buildStreetDog(MAT.dogCream, MAT.collarRed, 1.04);
  const fol3 = buildStreetDog(MAT.dogBrown, MAT.collarBlue, 0.88);
  g.add(leader.root, fol1.root, fol2.root, fol3.root);

  const leadTag = build3DBadge("LEADER", "#450a0a", "#fca5a5", "#ef4444", 0.88, 0.28);
  g.add(leadTag);

  const qMarks = [fol1, fol2, fol3].map(() => {
    const q = build3DBadge("? KYON ?", "#1e1b4b", "#fde047", "#facc15", 0.86, 0.28);
    g.add(q);
    return q;
  });

  return { alley, leader, followers: [fol1, fol2, fol3], leadTag, qMarks };
})();

// ---- SCENE 5: Macro Ventilated Disc Brake Clamp + 48 -> 0 KM/H Speedometer + Shattering Reflex Ring (35.47s – 42.75s)
const S5 = (() => {
  const g = worlds[5];
  const floor = addMesh(g, new THREE.PlaneGeometry(30, 30), pbr("#1a202c", 0.2, 0.25), 0, 0, 0, false);
  floor.rotation.x = -Math.PI / 2;

  const wheel = buildWheelAssembly(0.78, 0.20, true);
  wheel.root.position.set(0, 1.05, 0);
  g.add(wheel.root);

  // 3D Brushed-Chrome Speedometer Dial above wheel (48 -> 0 KM/H!)
  const gauge = new THREE.Group();
  gauge.position.set(0, 2.68, -0.1);
  g.add(gauge);
  addMesh(gauge, chamferRingGeo(0.58, 0.68, -0.06, 0.06, 0.015), MAT.chrome);
  const dialCnv = document.createElement("canvas");
  dialCnv.width = 512; dialCnv.height = 512;
  const dialCtx = dialCnv.getContext("2d");
  const dialTex = new THREE.CanvasTexture(dialCnv);
  dialTex.colorSpace = THREE.SRGBColorSpace;
  addMesh(gauge, new THREE.CircleGeometry(0.59, 48), new THREE.MeshBasicMaterial({ map: dialTex, toneMapped: false }), 0, 0, 0.04, false);

  function drawSpeedo(kmh) {
    const c = dialCtx, w = 512, h = 512;
    c.fillStyle = "#0b1120";
    c.beginPath(); c.arc(256, 256, 250, 0, Math.PI * 2); c.fill();
    // Arc track
    c.lineWidth = 26;
    c.strokeStyle = "#1e293b";
    c.beginPath(); c.arc(256, 256, 195, Math.PI * 0.78, Math.PI * 2.22); c.stroke();
    const frac = clamp(kmh / 60, 0, 1);
    c.strokeStyle = kmh <= 2 ? "#22c55e" : "#ef4444";
    c.beginPath(); c.arc(256, 256, 195, Math.PI * 0.78, Math.PI * (0.78 + 1.44 * frac)); c.stroke();
    c.fillStyle = kmh <= 2 ? "#4ade80" : "#ffffff";
    c.font = "900 132px system-ui, sans-serif";
    c.textAlign = "center"; c.textBaseline = "middle";
    c.fillText(String(Math.round(kmh)), 256, 240);
    c.fillStyle = "#94a3b8";
    c.font = "800 44px system-ui, sans-serif";
    c.fillText("KM/H", 256, 338);
    dialTex.needsUpdate = true;
  }
  drawSpeedo(48);

  // Shattering Crimson Reflex Ring Shards (16 3D arc blocks that fly outward when wheel hits 0 KM/H!)
  const shards = [];
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    const sh = addMesh(g, new THREE.BoxGeometry(0.18, 0.06, 0.06), MAT.glowRed, 0, 1.05, 0.25, false);
    shards.push({ mesh: sh, angle: a });
  }

  return { wheel, drawSpeedo, shards };
})();

// ---- SCENE 6: Stopped Scooter + Confused Head-Tilting Dog + Throttle Twist Seamless Loop (42.75s – 50.75s)
const S6 = (() => {
  const g = worlds[6];
  const alley = populateIndianAlley(g);
  const vespa = buildVespaScooter();
  g.add(vespa.group);
  const dog = buildStreetDog(MAT.dogBlack, MAT.collarRed, 1.15);
  g.add(dog.root);
  const qBadge = build3DBadge("AB KYA KAROON?", "#1e1b4b", "#fde047", "#38bdf8", 1.48, 0.34);
  g.add(qBadge);
  return { alley, vespa, dog, qBadge };
})();

// ============================================================================
// 2D UI OVERLAY: @mindtrail69-STYLE 1-WORD CLEAN WHITE + BLACK-STROKE HINGLISH POP (y = 83%)
// ============================================================================
const uiCanvas = document.getElementById("ui");
uiCanvas.width = W;
uiCanvas.height = H;
const ui = uiCanvas.getContext("2d");

function drawOneWordPop(t) {
  ui.clearRect(0, 0, W, H);
  // Skip frame 0..1 (t < 0.06s) so YouTube Shorts cover thumbnail stays text-free & clean
  if (t < 0.06) return;

  let active = null;
  for (let i = 0; i < TL.words.length; i++) {
    const w = TL.words[i];
    const nextS = i + 1 < TL.words.length ? TL.words[i + 1].s : w.e + 0.12;
    const holdEnd = Math.min(nextS, w.e + 0.14);
    if (t >= w.s - 0.015 && t < holdEnd) {
      active = w;
      break;
    }
  }
  if (!active) return;

  const age = Math.max(0, t - active.s);
  const popScale = age < 0.075 ? lerp(0.86, 1.06, age / 0.075) : lerp(1.06, 1.0, clamp((age - 0.075) / 0.09, 0, 1));
  const baseSize = Math.round(W * 0.082); // Bold, punchy mobile legibility

  ui.save();
  ui.translate(W * 0.5, H * 0.835);
  ui.scale(popScale, popScale);
  ui.font = `900 ${baseSize}px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`;
  ui.textAlign = "center";
  ui.textBaseline = "middle";
  ui.lineJoin = "round";
  ui.miterLimit = 2;

  // Soft outer drop shadow + thick crisp black stroke + solid white fill (accent yellow ONLY on ZERO / ON!)
  ui.shadowColor = "rgba(0,0,0,0.65)";
  ui.shadowBlur = 14;
  ui.shadowOffsetY = 5;
  ui.lineWidth = Math.round(baseSize * 0.22);
  ui.strokeStyle = "#080a0f";
  ui.strokeText(active.w, 0, 0);

  ui.shadowBlur = 0;
  ui.shadowOffsetY = 0;
  const upper = active.w.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  const isAccent = upper === "ZERO" || upper === "ON" || upper === "12" || upper === "SANTA";
  ui.fillStyle = isAccent ? "#fde047" : "#ffffff";
  ui.fillText(active.w, 0, 0);
  ui.restore();
}

// ============================================================================
// DETERMINISTIC FRAME STEPPER: window.seekTo(t)
// ============================================================================
const B = TL.beats;
const cuts = [0, ...B.slice(1).map((b, i) => (B[i].end + b.start) * 0.5), TL.duration];

scene.background = new THREE.Color("#101724");
scene.fog = new THREE.FogExp2("#101724", 0.028);

function seekTo(t) {
  let sc = 0;
  for (let i = 0; i < B.length; i++) {
    if (t >= cuts[i]) sc = i;
  }
  worlds.forEach((w, idx) => { w.visible = idx === sc; });

  const u = clamp((t - cuts[sc]) / Math.max(0.1, cuts[sc + 1] - cuts[sc]), 0, 1);

  // Default studio lighting reset (mutate existing Color/Fog — zero shader recompile!)
  scene.background.set("#101724");
  scene.fog.color.set("#101724");
  hemiLight.intensity = 0.95;
  keyLight.intensity = 2.5;
  keyLight.color.set("#fff6e8");
  rimLight.intensity = 1.35;

  if (sc === 0) {
    // SCENE 0: Midnight Indian Gali Scooter Chase!
    scene.background.set("#0b1120");
    scene.fog.color.set("#0b1120");
    const scroll = t * 7.8;
    S0.alley.roadTex.offset.x = scroll * 0.35;
    S0.alley.buildings.position.x = -((scroll % 6.8) - 3.4);

    S0.vespa.group.position.set(0.78, 0.015 * Math.sin(t * 28), 0.15);
    S0.vespa.wRear.spin.rotation.z = -t * 22;
    S0.vespa.wFront.spin.rotation.z = -t * 22;
    S0.vespa.sack.rotation.z = Math.sin(t * 15) * 0.07;
    S0.vespa.pom.position.y = 2.08 + Math.sin(t * 18) * 0.04;

    // Lead black dog sprinting right behind rear fender + pack joining on "dog gang" (5.2s)!
    S0.leadDog.root.position.set(-1.36 + Math.sin(t * 4.5) * 0.10, 0, 0.22);
    S0.leadDog.setPose(t, "gallop", 0);

    const gangIn = smooth(3.6, 5.5, t);
    S0.dog2.root.position.set(lerp(-3.6, -1.78, gangIn), 0, 0.82);
    S0.dog2.setPose(t, "gallop", 1.7);
    S0.dog3.root.position.set(lerp(-3.9, -1.92, gangIn), 0, -0.48);
    S0.dog3.setPose(t, "gallop", 3.1);

    // Tumbled red-gold gift box bouncing backward along asphalt
    const gt = (t * 1.4) % 2.2;
    S0.gift.position.set(-0.35 - gt * 1.35, 0.16 + Math.abs(Math.sin(gt * 6.5)) * 0.28, 0.58);
    S0.gift.rotation.set(gt * 5, gt * 3, -gt * 6);

    // Dynamic side-to-three-quarter chase tracking camera (sized for 9:16 portrait!)
    const camAngle = lerp(0.12, 0.42, u);
    camera.position.set(-0.18 - Math.sin(camAngle) * 0.95, 1.54 + 0.12 * Math.sin(t * 1.7), 8.25 - 0.60 * u);
    camera.lookAt(-0.12, 0.96, 0.15);
    camera.fov = 44;
  } else if (sc === 1) {
    // SCENE 1: Studio 3D Dichromatic Dog Vision Optical Lab!
    scene.background.set("#18212e");
    scene.fog.color.set("#18212e");
    keyLight.intensity = 2.9;

    S1.ped.rotation.y = t * 0.7;
    S1.coatGroup.rotation.y = Math.sin(t * 1.4) * 0.38;

    // Right at "kutton ki aankh... laal rang ka sensor" (10.5s -> 12.4s), slide the 3D glass Dog-Eye filter across!
    const filt = smooth(10.3, 12.0, t);
    S1.scanner.position.x = lerp(2.45, 0.0, filt);

    // Smoothly shift the crimson Santa coat into Dichromatic Dog Olive-Brown (#8c7a4b) as the glass crosses!
    const cHuman = new THREE.Color("#e11d2e");
    const cDog = new THREE.Color("#8c7a4b");
    S1.dynRedMat.color.copy(cHuman).lerp(cDog, filt);

    // Drop & switch OFF the RED photoreceptor cone pillar at "sensor hota hi nahi!" (12.0s)!
    const offP = smooth(11.5, 12.6, t);
    S1.cones[0].bar.scale.y = lerp(1.0, 0.18, offP);
    S1.cones[0].bar.position.y = -0.30 * offP;
    S1.cones[0].mat.color.set(offP > 0.5 ? "#475569" : "#ef233c");
    S1.cones[0].mat.emissiveIntensity = lerp(0.4, 0.0, offP);

    camera.position.set(Math.sin(u * 0.5 - 0.25) * 0.45, 1.76, 6.75 - 0.45 * u);
    camera.lookAt(0, 1.50, 0);
    camera.fov = 42;
  } else if (sc === 2) {
    // SCENE 2: Daytime Parked Bike & Sleeping Dog -> Night Tire Scent Radar & Ear Alert Pop!
    const nightF = smooth(17.1, 18.4, t);
    const dayBg = new THREE.Color("#29587a"), nightBg = new THREE.Color("#090f1d");
    scene.background.copy(dayBg).lerp(nightBg, nightF);
    scene.fog.color.copy(scene.background);
    keyLight.intensity = lerp(3.0, 1.25, nightF);
    keyLight.color.set(nightF > 0.5 ? "#8ab4f8" : "#fff4d6");

    // Scent rings pulse outward from front tire starting at "tire par... gandh" (18.2s)!
    const scentOn = smooth(18.0, 18.8, t);
    S2.bwFront.spin.rotation.z = -Math.max(0, t - 17.6) * 6.5;
    S2.scentRings.forEach(({ ring, rm }, idx) => {
      const cyc = ((t * 0.95 + idx * 0.25) % 1.0);
      const s = 0.65 + cyc * 1.35;
      ring.scale.setScalar(s);
      ring.rotation.y = 0.35 * Math.sin(t * 2 + idx);
      rm.opacity = scentOn * (1.0 - cyc) * 0.85;
    });

    // At "alert" (19.8s), sleeping dog snaps upright with ears 90°!
    const alertP = smooth(19.6, 20.25, t);
    if (alertP < 0.05) {
      S2.dog.setPose(t, "sleep");
    } else {
      S2.dog.setPose(t, "alert", 0, { pop: alertP, yaw: 0.35 });
    }
    S2.alertBadge.visible = alertP > 0.55;
    S2.alertBadge.position.y = 1.44 + Math.sin(t * 10) * 0.04;

    camera.position.set(0.25 - 0.4 * u, 1.46 - 0.12 * u, 6.95 - 0.65 * u);
    camera.lookAt(-0.08, 0.86, 0.12);
    camera.fov = 43;
  } else if (sc === 3) {
    // SCENE 3: Macro High-RPM Spinning Wheel + Cyan Streamlines + 3D Wolf Chase Switch ON!
    scene.background.set("#0d1420");
    scene.fog.color.set("#0d1420");

    // Continuous fast wheel rotation + streamlines
    const localT = t - cuts[3];
    S3.wheel.spin.rotation.z = -localT * 26.0;
    S3.streamGroup.rotation.z = -localT * 9.5;

    // Heavy chrome toggle lever slams from OFF (-0.65 rad) to ON (+0.65 rad) right at "chase switch ON" (26.3s)!
    const swOn = smooth(25.9, 26.6, t);
    S3.leverPiv.rotation.z = lerp(0.62, -0.62, swOn);
    S3.ledMat.color.set(swOn > 0.5 ? "#ff2a3c" : "#475569");
    S3.knobMat.color.set(swOn > 0.5 ? "#ef233c" : "#64748b");
    S3.swBadgeOff.visible = swOn <= 0.5;
    S3.swBadgeOn.visible = swOn > 0.5;

    S3.reticle.visible = swOn > 0.25;
    S3.reticle.rotation.z = t * 2.2;
    S3.reticle.scale.setScalar(lerp(1.45, 1.0, swOn));

    camera.position.set(Math.sin(localT * 0.5) * 0.42, 1.84, 6.45 - 0.40 * u);
    camera.lookAt(0, 1.76, 0);
    camera.fov = 42;
  } else if (sc === 4) {
    // SCENE 4: 4-Dog Pack Contagion Wave + Floating "? KYON ?" over Clueless Back Dogs!
    scene.background.set("#0c1220");
    scene.fog.color.set("#0c1220");
    const scroll = t * 8.2;
    S4.alley.roadTex.offset.x = scroll * 0.35;
    S4.alley.buildings.position.x = -((scroll % 6.8) - 3.4);

    // Leader dog charging forward (+X)
    S4.leader.root.position.set(0.76, 0, 0.15);
    S4.leader.setPose(t, "gallop", 0.2);
    S4.leadTag.position.set(0.78, 1.32 + Math.sin(t * 9) * 0.04, 0.15);
    S4.leadTag.lookAt(camera.position);

    const fCoords = [
      [-0.32, 0.78, 1.4],
      [-0.68, -0.56, 2.7],
      [-1.12, 0.22, 4.1],
    ];
    const showQ = t >= 31.1; // "jabki peeche wale aadhon ko pata bhi nahi..."
    S4.followers.forEach((fd, idx) => {
      const [fx, fz, ph] = fCoords[idx];
      const enter = smooth(28.8 + idx * 0.35, 30.2 + idx * 0.35, t);
      const px = lerp(-3.2, fx, enter);
      fd.root.position.set(px, 0, fz);
      fd.setPose(t, "gallop", ph);
      const q = S4.qMarks[idx];
      q.visible = showQ;
      q.position.set(px + 0.05, 1.24 + Math.sin(t * 7 + idx) * 0.07, fz);
      q.lookAt(camera.position);
    });

    camera.position.set(1.95 - 0.45 * u, 1.78, 6.45);
    camera.lookAt(-0.18, 0.80, 0.15);
    camera.fov = 44;
  } else if (sc === 5) {
    // SCENE 5: Macro Disc Brake Clamp + 48 -> 0 KM/H Speedometer + Shattering Reflex Ring!
    scene.background.set("#141b26");
    scene.fog.color.set("#141b26");
    keyLight.intensity = 2.8;

    // Decelerate from 48 KM/H down to 0 KM/H right across "brake maarkar speed ZERO" (36.8s -> 38.3s)!
    const brakeP = smooth(36.7, 38.3, t);
    const kmh = 48 * (1.0 - brakeP);
    S5.drawSpeedo(kmh);

    // Deterministic wheel angle integral of decelerating speed
    let ang = 0;
    if (t <= 36.7) ang = (t - cuts[5]) * 24.0;
    else if (t <= 38.3) {
      const dt = t - 36.7;
      ang = (36.7 - cuts[5]) * 24.0 + 24.0 * (dt - (dt * dt) / (2 * 1.6));
    } else {
      ang = (36.7 - cuts[5]) * 24.0 + 24.0 * 0.8; // Completely locked at 0 KM/H!
    }
    S5.wheel.spin.rotation.z = -ang;

    // Hydraulic caliper squeezes inward + orange rotor friction heat glows during braking!
    if (S5.wheel.caliper) {
      S5.wheel.caliper.scale.setScalar(1.0 + 0.06 * Math.sin(brakeP * Math.PI));
    }
    if (S5.wheel.heatRing) {
      S5.wheel.heatRing.material.opacity = Math.sin(clamp((t - 36.6) / 2.1, 0, 1) * Math.PI) * 0.72;
    }

    // At "shikari reflex toot jaata hai" (39.9s), the red reflex ring shatters outward!
    const shat = smooth(39.7, 41.3, t);
    S5.shards.forEach(({ mesh, angle }, idx) => {
      const r = 0.62 + shat * (1.25 + (idx % 3) * 0.30);
      const drop = shat * shat * 1.15;
      mesh.position.set(Math.cos(angle) * r, 1.05 + Math.sin(angle) * r - drop, 0.26 + shat * 0.3);
      mesh.rotation.z = angle + Math.PI / 2 + shat * (idx % 2 ? 4.5 : -4.5);
      mesh.rotation.x = shat * 3.2;
      mesh.visible = shat < 0.96;
    });

    camera.position.set(0.28 * Math.cos(u * 1.4), 1.84, 5.95 - 0.45 * u);
    camera.lookAt(0, 1.80, 0);
    camera.fov = 40;
  } else {
    // SCENE 6: Stopped Scooter + Confused Head-Tilting Dog + Seamless Throttle Loop Back to 0:00!
    scene.background.set("#0b1120");
    scene.fog.color.set("#0b1120");

    // In final 1.3s ("race mat dena, kyonki"), scooter accelerates back into exact Scene 0 loop!
    const loopGo = smooth(49.2, 50.7, t);
    const scroll = loopGo * loopGo * 5.0;
    S6.alley.roadTex.offset.x = scroll * 0.35;

    S6.vespa.group.position.set(lerp(0.74, 0.78, loopGo), 0, 0.15);
    S6.vespa.wRear.spin.rotation.z = -loopGo * loopGo * 16.0;
    S6.vespa.wFront.spin.rotation.z = -loopGo * loopGo * 16.0;
    S6.vespa.tailMat.color.set(loopGo > 0.3 ? "#991b1b" : "#ff1e2d");

    S6.dog.root.position.set(lerp(-1.24, -1.36, loopGo), 0, 0.24);
    if (loopGo < 0.35) {
      S6.dog.setPose(t, "confused", 0, { yaw: 0.22 });
      S6.qBadge.visible = true;
      S6.qBadge.position.set(-0.78, 1.88 + Math.sin(t * 5) * 0.04, 0.68);
      S6.qBadge.lookAt(camera.position);
    } else {
      S6.qBadge.visible = false;
      S6.dog.setPose(t, "gallop", 0);
    }

    camera.position.set(lerp(-0.62, -0.29, loopGo), lerp(1.50, 1.54, loopGo), lerp(7.45, 8.25, loopGo));
    camera.lookAt(lerp(-0.08, -0.12, loopGo), lerp(0.94, 0.96, loopGo), 0.16);
    camera.fov = 44;
  }

  camera.updateProjectionMatrix();
  renderer.render(scene, camera);
  drawOneWordPop(t);
}

const compCanvas = document.createElement("canvas");
compCanvas.width = W;
compCanvas.height = H;
const compCtx = compCanvas.getContext("2d", { alpha: false });

window.captureFrameB64 = (t, quality = 0.92) => {
  seekTo(t);
  compCtx.drawImage(glCanvas, 0, 0);
  compCtx.drawImage(uiCanvas, 0, 0);
  const dataUrl = compCanvas.toDataURL("image/jpeg", quality);
  return dataUrl.slice(dataUrl.indexOf(",") + 1);
};

window.DUR = TL.duration;
window.EXPLAINER_META = { id: TL.id, duration: TL.duration, title: "Why Street Dogs Chase Scooters at Night" };
window.seekTo = seekTo;
seekTo(Number(qs.get("t") || 0.5));
window.READY = true;
