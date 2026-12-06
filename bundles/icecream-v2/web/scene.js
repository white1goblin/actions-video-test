// Ice Cream 2000 vs 2026 vs 2050 — v2 (60 fps, spline tracks, spring sim, IK arms, accumulation motion blur)
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const OPTS = window.OPTS || {};
const W = 1080, H = 1920, FPS = 60, DUR = 27, NSUB = OPTS.SUB || 5, SHUTTER = 0.5; // 180-degree shutter
const out = document.getElementById('c'); const octx = out.getContext('2d');
const glc = document.createElement('canvas'); glc.width = W; glc.height = H;
const renderer = new THREE.WebGLRenderer({ canvas: glc, antialias: false, preserveDrawingBuffer: true });
renderer.setSize(W, H, false); renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 0.95;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const font = new FontFace('MB', 'url(Montserrat-Black.ttf)'); await font.load(); document.fonts.add(font);

// ============================================================ math helpers
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const ss = t => (t = clamp(t), t * t * (3 - 2 * t));
const s5 = t => (t = clamp(t), t * t * t * (t * (t * 6 - 15) + 10));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const TAU = Math.PI * 2;
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
// loop-safe smooth noise: sum of sines with integer cycles per DUR
function pnoise(seed, ks = [3, 5, 8]) { const R = rng(seed); const ph = ks.map(() => R() * TAU), w = ks.map((k, i) => 1 / (1 + i * 0.7)); const sw = w.reduce((a, b) => a + b);
  return t => ks.reduce((a, k, i) => a + Math.sin(TAU * k * t / DUR + ph[i]) * w[i], 0) / sw; }
// monotone cubic (Fritsch-Carlson) keyframe track, non-uniform times, numbers or arrays. Never linear, never overshoots
// on its own: anticipation/overshoot are authored as explicit keys.
function mt(keys) {
  const n = keys.length, isArr = Array.isArray(keys[0][1]), D = isArr ? keys[0][1].length : 1;
  const T = keys.map(k => k[0]), Y = keys.map(k => isArr ? k[1] : [k[1]]);
  for (let i = 1; i < n; i++) if (!(T[i] > T[i - 1])) throw new Error('track keys not increasing at ' + T[i]);
  const M = Y.map(() => new Float64Array(D));
  for (let d = 0; d < D; d++) {
    const del = []; for (let i = 0; i < n - 1; i++) del.push((Y[i + 1][d] - Y[i][d]) / (T[i + 1] - T[i]));
    for (let i = 1; i < n - 1; i++) {
      const a = del[i - 1], b = del[i]; if (a * b <= 0) { M[i][d] = 0; continue; }
      const h0 = T[i] - T[i - 1], h1 = T[i + 1] - T[i], w1 = 2 * h1 + h0, w2 = h1 + 2 * h0; M[i][d] = (w1 + w2) / (w1 / a + w2 / b);
    }
  }
  const outv = new Array(D);
  return t => {
    let i = 0; if (t <= T[0]) i = -1; else if (t >= T[n - 1]) i = -2; else { while (i < n - 2 && t > T[i + 1]) i++; }
    if (i < 0) { const k = i === -1 ? 0 : n - 1; return isArr ? Y[k].slice() : Y[k][0]; }
    const h = T[i + 1] - T[i], u = (t - T[i]) / h, u2 = u * u, u3 = u2 * u;
    const h00 = 2 * u3 - 3 * u2 + 1, h10 = u3 - 2 * u2 + u, h01 = -2 * u3 + 3 * u2, h11 = u3 - u2;
    for (let d = 0; d < D; d++) outv[d] = h00 * Y[i][d] + h10 * h * M[i][d] + h01 * Y[i + 1][d] + h11 * h * M[i + 1][d];
    return isArr ? outv.slice() : outv[0];
  };
}
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const C = h => new THREE.Color(h);
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0, ...o });
const phys = (color, o = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: 0.55, ...o });
function mesh(geo, mat, parent, pos, scale, rot) {
  const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.receiveShadow = true;
  if (pos) m.position.set(...pos); if (scale) (typeof scale === 'number' ? m.scale.setScalar(scale) : m.scale.set(...scale));
  if (rot) m.rotation.set(...rot); if (parent) parent.add(m); return m;
}
function canvasTex(w, h, draw, srgb = true) {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const g = cv.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(cv); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.userData.cv = cv; return t;
}
const grp = (parent, pos) => { const g = new THREE.Group(); if (pos) g.position.set(...pos); if (parent) parent.add(g); return g; };
const capX = (r, l) => { const g = new THREE.CapsuleGeometry(r, l, 6, 12); g.rotateZ(-Math.PI / 2); g.translate(l / 2, 0, 0); return g; }; // along +X from origin
const capY = (r, l) => { const g = new THREE.CylinderGeometry(r, r, l, 18, 1, true); g.translate(0, l / 2, 0); return g; }; // unit open tube along +Y (joints are spheres)
const _q = new THREE.Quaternion(), _v = new THREE.Vector3(), _v2 = new THREE.Vector3(), _m = new THREE.Matrix4(), UP = V3(0, 1, 0);
function orientSeg(m, a, b, r0) { // capsule built along +Y (capY of length 1) placed from a to b
  _v.subVectors(b, a); const L = _v.length(); m.position.copy(a); m.quaternion.setFromUnitVectors(UP, _v.normalize()); m.scale.set(1, Math.max(1e-3, L), 1);
}

// ============================================================ scene, lights, room
const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.55;
const camera = new THREE.PerspectiveCamera(30, W / H, 0.1, 60);
const hemi = new THREE.HemisphereLight(0xfff1dd, 0x6b4a33, 0.7); scene.add(hemi);
const key = new THREE.DirectionalLight(0xffe2bd, 2.6); key.position.set(-3.5, 6, 4.5); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 5; key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02;
Object.assign(key.shadow.camera, { left: -3, right: 3.2, top: 3.5, bottom: -2, near: 1, far: 16 }); scene.add(key);
const rim = new THREE.DirectionalLight(0xffc98a, 1.4); rim.position.set(4, 3, -4); scene.add(rim);
const fill = new THREE.PointLight(0xffd6a8, 6, 8, 2); fill.position.set(2.2, 1.6, 2.5); scene.add(fill);
const holoLight = new THREE.PointLight(0x47e6ff, 0, 3, 2); holoLight.position.set(0.45, 0.8, 0.35); scene.add(holoLight);
const WARM = { key: C(0xffe2bd), hemi: C(0xfff1dd), rim: C(0xffc98a), fill: C(0xffd6a8) }, COOL = { key: C(0xd8e8ff), hemi: C(0xd6ecff), rim: C(0x9fd8ff), fill: C(0xbfe0ff) };

function paintRoom(g, w, h, cool) {
  const R = rng(7);
  let gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#5a3e2c'); gr.addColorStop(0.45, '#7a5639'); gr.addColorStop(1, '#3e2a1d'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
  g.fillStyle = '#f6dcb0'; g.fillRect(w * 0.78, h * 0.12, w * 0.2, h * 0.38);
  g.fillStyle = '#ffeccc'; g.fillRect(w * 0.8, h * 0.14, w * 0.07, h * 0.16); g.fillRect(w * 0.89, h * 0.14, w * 0.07, h * 0.16); g.fillRect(w * 0.8, h * 0.32, w * 0.07, h * 0.16); g.fillRect(w * 0.89, h * 0.32, w * 0.07, h * 0.16);
  const sx = w * 0.18, sw = w * 0.52; g.fillStyle = '#4a2f1e'; g.fillRect(sx, h * 0.1, sw, h * 0.55);
  for (let r = 0; r < 4; r++) { const y = h * (0.12 + r * 0.135); g.fillStyle = '#2e1d12'; g.fillRect(sx + 10, y, sw - 20, h * 0.115); let x = sx + 20;
    while (x < sx + sw - 40) { const bw = 14 + R() * 26, bh = h * (0.07 + R() * 0.04); const cols = ['#b5523b', '#d9a441', '#567d5a', '#3f6c8a', '#c98f5a', '#8e4b6b', '#e7d3a8'];
      if (R() < 0.15) { g.fillStyle = '#c97b4a'; g.beginPath(); g.ellipse(x + 30, y + h * 0.1, 28, 34, 0, 0, 7); g.fill(); x += 70; continue; }
      g.fillStyle = cols[(R() * cols.length) | 0]; g.fillRect(x, y + h * 0.115 - bh, bw, bh); x += bw + 3; }
    g.fillStyle = '#6b4429'; g.fillRect(sx, y + h * 0.115, sw, 10); }
  const leaf = (cx, cy, n, s) => { for (let i = 0; i < n; i++) { const a = -Math.PI / 2 + (R() - 0.5) * 2.6, l = s * (0.5 + R() * 0.6); g.fillStyle = ['#3f7a3a', '#5b9a48', '#2f5f30', '#76ad55'][(R() * 4) | 0];
    g.save(); g.translate(cx, cy); g.rotate(a); g.beginPath(); g.ellipse(l * 0.5, 0, l * 0.5, l * 0.18, 0, 0, 7); g.fill(); g.restore(); } };
  leaf(w * 0.06, h * 0.2, 40, 160); leaf(w * 0.9, h * 0.55, 45, 200); leaf(w * 0.5, h * 0.08, 25, 120);
  g.fillStyle = '#b8683d'; g.fillRect(w * 0.84, h * 0.55, w * 0.12, h * 0.08);
  g.fillStyle = '#3a2618'; g.fillRect(0, h * 0.5, w * 0.16, h * 0.25);
  g.fillStyle = '#ffe2a8'; g.beginPath(); g.moveTo(w * 0.02, h * 0.47); g.lineTo(w * 0.13, h * 0.47); g.lineTo(w * 0.11, h * 0.41); g.lineTo(w * 0.04, h * 0.41); g.fill();
  g.fillStyle = '#6b4127'; g.fillRect(0, h * 0.72, w, h * 0.28);
  for (let i = 0; i < 14; i++) { g.fillStyle = i % 2 ? '#74482b' : '#5f3a22'; g.fillRect(0, h * (0.72 + i * 0.02), w, h * 0.02); }
  const bok = (x, y, r, c, a) => { const gg = g.createRadialGradient(x, y, 0, x, y, r); gg.addColorStop(0, c); gg.addColorStop(0.7, c); gg.addColorStop(1, 'rgba(255,200,120,0)'); g.globalAlpha = a; g.fillStyle = gg; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.globalAlpha = 1; };
  bok(w * 0.08, h * 0.44, 120, '#ffd690', 0.85); bok(w * 0.82, h * 0.12, 70, '#ffe0a0', 0.9); bok(w * 0.62, h * 0.33, 80, '#ffc070', 0.7); bok(w * 0.3, h * 0.05, 60, '#ffd28a', 0.6);
  for (let i = 0; i < 18; i++) bok(R() * w, h * (0.05 + R() * 0.6), 18 + R() * 40, '#ffd9a0', 0.25 + R() * 0.35);
  if (cool) { g.globalCompositeOperation = 'color'; g.fillStyle = 'rgba(60,140,220,0.65)'; g.fillRect(0, 0, w, h); g.globalCompositeOperation = 'source-over';
    for (let i = 0; i < 26; i++) bok(R() * w, h * (0.05 + R() * 0.6), 20 + R() * 50, R() < 0.5 ? '#6ff' : '#c8f', 0.3 + R() * 0.4); }
}
const blurredRoom = cool => canvasTex(1024, 2048, (g, w, h) => { const tmp = document.createElement('canvas'); tmp.width = w; tmp.height = h; paintRoom(tmp.getContext('2d'), w, h, cool); g.filter = 'blur(22px)'; g.drawImage(tmp, -60, -60, w + 120, h + 120); g.filter = 'none'; });
const bgWarmMat = new THREE.MeshBasicMaterial({ map: blurredRoom(false) }); bgWarmMat.color.setScalar(1.3);
const bgCoolMat = new THREE.MeshBasicMaterial({ map: blurredRoom(true), transparent: true, opacity: 0, depthWrite: false }); bgCoolMat.color.setScalar(1.3);
const bgW = new THREE.Mesh(new THREE.PlaneGeometry(10, 20), bgWarmMat); bgW.position.set(0.3, 2.2, -7.5); scene.add(bgW);
const bgC = new THREE.Mesh(new THREE.PlaneGeometry(10, 20), bgCoolMat); bgC.position.set(0.3, 2.2, -7.45); scene.add(bgC);

// table + props
const woodTex = canvasTex(1024, 512, (g, w, h) => { const R = rng(3); g.fillStyle = '#8a5a36'; g.fillRect(0, 0, w, h);
  for (let p = 0; p < 4; p++) { const y0 = p * h / 4; g.fillStyle = ['#8f5e38', '#7f5130', '#966540', '#845633'][p]; g.fillRect(0, y0, w, h / 4);
    for (let i = 0; i < 40; i++) { g.strokeStyle = `rgba(${50 + R() * 30},${28 + R() * 20},12,${0.15 + R() * 0.25})`; g.lineWidth = 1 + R() * 3; g.beginPath(); const yy = y0 + R() * h / 4; g.moveTo(0, yy); for (let x = 0; x <= w; x += 32) g.lineTo(x, yy + Math.sin(x * 0.01 + i) * 5 + (R() - 0.5) * 3); g.stroke(); }
    g.fillStyle = 'rgba(40,20,8,0.7)'; g.fillRect(0, y0, w, 3); } });
woodTex.wrapS = woodTex.wrapT = THREE.RepeatWrapping;
const woodMat = std('#ffffff', { map: woodTex, roughness: 0.55 });
const table = grp(scene);
mesh(new RoundedBoxGeometry(3.6, 0.14, 1.45, 3, 0.04), woodMat, table, [0.25, -0.07, 0.2]);
for (const [x, z] of [[-1.4, -0.38], [1.9, -0.38], [-1.4, 0.78], [1.9, 0.78]]) mesh(new THREE.BoxGeometry(0.13, 1.4, 0.13), woodMat, table, [x, -0.84, z]);
mesh(new THREE.BoxGeometry(3.3, 0.12, 0.05), woodMat, table, [0.25, -0.2, 0.89]);
mesh(new THREE.PlaneGeometry(14, 14), std('#5d3a22', { roughness: 0.7 }), scene, [0, -1.55, 0], null, [-Math.PI / 2, 0, 0]);
// stool behind the hamster's side + bowl/spoon + napkin holder + little plant: fills the wide shots
const stool = grp(scene, [2.35, -1.55, -0.9]);
mesh(new THREE.CylinderGeometry(0.36, 0.34, 0.1, 28), woodMat, stool, [0, 1.05, 0]);
for (let i = 0; i < 3; i++) { const a = i / 3 * TAU + 0.4; mesh(new THREE.CylinderGeometry(0.035, 0.045, 1.05, 10), woodMat, stool, [Math.cos(a) * 0.24, 0.52, Math.sin(a) * 0.24], null, [Math.sin(a) * 0.12, 0, -Math.cos(a) * 0.12]); }
const bowl = grp(scene, [-1.05, 0, 0.45]);
mesh(new THREE.LatheGeometry([[0.0, 0], [0.09, 0], [0.15, 0.04], [0.17, 0.11], [0.16, 0.115], [0.14, 0.05], [0, 0.04]].map(p => new THREE.Vector2(...p)), 28), std('#c7a37f', { roughness: 0.45 }), bowl);
mesh(capX(0.012, 0.3), std('#c9ccd1', { metalness: 0.9, roughness: 0.25 }), bowl, [-0.05, 0.012, 0.25], null, [0, 0.35, 0]);
mesh(new THREE.SphereGeometry(0.045, 16, 10), std('#c9ccd1', { metalness: 0.9, roughness: 0.25 }), bowl, [0.24, 0.012, 0.15], [1, 0.25, 0.7]);
const napkin = grp(scene, [1.55, 0, -0.25]);
mesh(new RoundedBoxGeometry(0.34, 0.24, 0.14, 2, 0.02), std('#b9c3c8', { metalness: 0.7, roughness: 0.3 }), napkin, [0, 0.12, 0]);
mesh(new THREE.BoxGeometry(0.3, 0.1, 0.1), std('#f8f4ea'), napkin, [0, 0.28, 0]);
const plant = grp(scene, [-1.5, 0, -0.2]);
mesh(new THREE.CylinderGeometry(0.13, 0.1, 0.2, 20), std('#c56b3d', { roughness: 0.8 }), plant, [0, 0.1, 0]);
{ const R = rng(9); const lm = std('#4f8f3f', { roughness: 0.6, side: THREE.DoubleSide }); for (let i = 0; i < 9; i++) { const a = i / 9 * TAU; mesh(new THREE.SphereGeometry(0.09, 10, 8), lm, plant, [Math.cos(a) * 0.07, 0.25 + R() * 0.12, Math.sin(a) * 0.07], [0.5, 1.3, 0.3], [Math.sin(a) * 0.5, a, Math.cos(a) * 0.5]); } }

// ============================================================ character
const SKIN = '#f09a5e', TEAL = '#1f7f78';
const skinMat = phys(SKIN, { roughness: 0.5, sheen: 0.4, sheenColor: C('#ffd0b0'), clearcoat: 0.08 });
const tealMat = phys(TEAL, { roughness: 0.85, sheen: 1, sheenRoughness: 0.6, sheenColor: C('#7fd3c9') });
const char = grp(scene, [-0.38, 0, -0.95]);
const body = grp(char);
mesh(new RoundedBoxGeometry(1.02, 1.05, 0.72, 5, 0.26), tealMat, body, [0, 0.02, 0]);
mesh(new THREE.TorusGeometry(0.34, 0.13, 12, 32), tealMat, body, [0, 0.56, -0.06], [1, 1, 0.8], [Math.PI / 2, 0, 0]);
mesh(new RoundedBoxGeometry(0.55, 0.25, 0.08, 3, 0.04), phys('#257a74', { roughness: 0.9, sheen: 1 }), body, [0, -0.15, 0.37]);
const pantMat = std('#c58a5c', { roughness: 0.8 });
for (const s of [-1, 1]) {
  mesh(new THREE.CapsuleGeometry(0.17, 0.5, 6, 12), pantMat, body, [s * 0.24, -0.6, 0.3], null, [Math.PI / 2, 0, 0]);
  mesh(new THREE.CapsuleGeometry(0.15, 0.45, 6, 12), pantMat, body, [s * 0.24, -0.95, 0.6]);
  mesh(new RoundedBoxGeometry(0.3, 0.2, 0.46, 3, 0.08), std('#6b4228', { roughness: 0.6 }), body, [s * 0.24, -1.4, 0.68]);
}
// drawstrings: simulated 2-segment chains (world space)
const strMat = std('#f2efe6', { roughness: 0.7 }); const unitCap = capY(1, 1);
const strings = [-1, 1].map(s => ({ s, anchor: V3(s * 0.1, 0.44, 0.37), segs: [0, 1].map(() => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.017, 0.017, 1, 8).translate(0, 0.5, 0), strMat); m.castShadow = true; scene.add(m); return m; }),
  tip: mesh(new THREE.CapsuleGeometry(0.024, 0.04, 4, 8), std('#d8d2c4'), scene) }));
const STR_L = [0.12, 0.11];
// head
const neck = grp(body, [0, 0.58, 0]);
const headPivot = grp(neck, [0, 0.05, 0]);           // squash pivot at the jaw
const head = grp(headPivot, [0, 0.47, 0.02]);
mesh(new RoundedBoxGeometry(1.14, 1.0, 0.96, 7, 0.24), skinMat, head);
const ears = [-1, 1].map(s => { const e = grp(head, [s * 0.57, -0.06, 0]); mesh(new THREE.SphereGeometry(0.15, 20, 16), skinMat, e, [0, 0, 0], [0.55, 1, 0.8]); mesh(new THREE.SphereGeometry(0.09, 16, 12), phys('#d97048', { roughness: 0.6 }), e, [s * 0.05, 0, 0.02], [0.35, 0.8, 0.6]); return e; });
const nose = mesh(new THREE.SphereGeometry(0.075, 20, 16), phys('#ee6f45', { roughness: 0.35, clearcoat: 0.3 }), head, [0, -0.03, 0.49], [1, 0.85, 0.75]);
const FW = 1000, FH = 880;
const faceTex = canvasTex(FW, FH, () => { }); const fctx = faceTex.userData.cv.getContext('2d');
const facePlane = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.88), new THREE.MeshStandardMaterial({ map: faceTex, transparent: true, roughness: 0.45, polygonOffset: true, polygonOffsetFactor: -2 }));
facePlane.position.set(0, 0, 0.481); head.add(facePlane);
// cream splat on head + simulated drips
const pinkM = phys('#f7a1b8', { roughness: 0.35, clearcoat: 0.6 });
const splat = grp(head, [0.05, 0.5, 0.05]); splat.visible = false;
mesh(new THREE.SphereGeometry(0.33, 24, 16), pinkM, splat, [0, 0, 0], [1.25, 0.32, 1.1]);
const DRIPS = [[0.32, 0.43, 0.20], [-0.22, 0.46, 0.30], [0.05, 0.48, 0.14], [-0.44, 0.3, 0.17], [0.47, 0.1, 0.12]].map(([x, z, l]) => {
  const g = grp(splat, [x * 0.92, 0.02, z * 0.92]); const prof = []; for (let k = 0; k <= 12; k++) { const u = k / 12; prof.push(new THREE.Vector2(0.034 + 0.05 * Math.pow(1 - u, 3), -u)); }
  const m = mesh(new THREE.LatheGeometry(prof, 14), pinkM, g); const b = mesh(new THREE.SphereGeometry(0.046, 14, 12), pinkM, g, null, [1, 1.25, 1]); return { g, m, b, l }; });

// ---- arms: shoulder -> elbow -> wrist with 2-bone IK, hands with phalanges that curl around the cone
const UA = 0.4, FA = 0.38;
function makeHand(side) {
  const h = new THREE.Group(); h.matrixAutoUpdate = false; body.add(h);
  // local frame: X = wrist->knuckle (forearm dir), Y = grip axis, Z = palm normal (towards held object). origin = wrist
  mesh(new RoundedBoxGeometry(0.17, 0.2, 0.1, 3, 0.045), skinMat, h, [0.075, 0, 0]);
  const fingers = [];
  for (let i = 0; i < 4; i++) {
    const y = 0.072 - i * 0.048, root = grp(h, [0.145, y, 0.012]); const L = [0.06, 0.05, 0.045].map(l => l * (i === 3 ? 0.82 : i === 0 ? 0.95 : 1)); const ph = []; let par = root;
    for (let k = 0; k < 3; k++) { const j = grp(par, k ? [L[k - 1], 0, 0] : null); mesh(capX(0.029, L[k]), skinMat, j); ph.push(j); par = j; }
    fingers.push({ root, ph, i });
  }
  const thumbRoot = grp(h, [0.04, 0.095, 0.035]); const th = []; let par = thumbRoot;
  for (let k = 0; k < 2; k++) { const j = grp(par, k ? [0.065, 0, 0] : null); mesh(capX(0.034 - k * 0.003, 0.065 - k * 0.012), skinMat, j); th.push(j); par = j; }
  const cuff = mesh(new THREE.TorusGeometry(0.115, 0.045, 10, 24), tealMat, h, [-0.03, 0, 0], null, [0, Math.PI / 2, 0]);
  return { h, fingers, thumbRoot, th, side };
}
function makeArm(s) {
  const arm = { s, sh: V3(s * 0.45, 0.33, 0.02) };
  arm.up = mesh(new THREE.CylinderGeometry(0.85, 1, 1, 20, 1, true).translate(0, 0.5, 0), tealMat, body); arm.fo = mesh(new THREE.CylinderGeometry(0.92, 1, 1, 20, 1, true).translate(0, 0.5, 0), tealMat, body);
  arm.shs = mesh(new THREE.SphereGeometry(0.15, 18, 14), tealMat, body, [s * 0.45, 0.33, 0.02]);
  arm.elb = mesh(new THREE.SphereGeometry(0.128, 18, 14), tealMat, body);
  arm.hand = makeHand(s); arm.E = V3(); arm.Wr = V3(); arm.G = V3();
  return arm;
}
const armR = makeArm(1), armL = makeArm(-1);
const GRIP_R = 0.066; // cone radius at grip height
const GRIP_OFF = V3(0.135, 0, GRIP_R + 0.05); // grip center in hand-local frame
function solveArm(arm, G, axis, grip, pole, extra = {}) {
  // G = desired grip center (body-local), axis = grip axis (body-local unit). returns hand basis.
  const S = arm.sh, a = axis.clone().normalize(); let F = G.clone().sub(S); F.addScaledVector(a, -F.dot(a)).normalize();
  let Wr = V3(), E = V3(), Z = V3();
  for (let it = 0; it < 3; it++) {
    Z.crossVectors(F, a).multiplyScalar(arm.s).normalize();
    Wr.copy(G).addScaledVector(F, -GRIP_OFF.x).addScaledVector(Z, -GRIP_OFF.z);
    // 2-bone IK S->Wr
    const d0 = Wr.clone().sub(S); let d = d0.length(); const n = d0.normalize(); d = clamp(d, Math.abs(UA - FA) + 0.02, UA + FA - 0.002);
    const cosA = clamp((UA * UA + d * d - FA * FA) / (2 * UA * d), -1, 1), sinA = Math.sqrt(1 - cosA * cosA);
    const p = pole.clone(); p.addScaledVector(n, -p.dot(n)).normalize();
    E.copy(S).addScaledVector(n, UA * cosA).addScaledVector(p, UA * sinA);
    Wr.copy(S).addScaledVector(n, d); // reachable wrist
    const Fn = Wr.clone().sub(E); Fn.addScaledVector(a, -Fn.dot(a)); if (Fn.lengthSq() > 1e-6) F = Fn.normalize();
  }
  Z.crossVectors(F, a).multiplyScalar(arm.s).normalize();
  // optional wrist twist of the grip axis already in a. build matrix (mirrored for left hand via Z sign)
  const M = new THREE.Matrix4().makeBasis(F, a, Z).setPosition(Wr);
  arm.hand.h.matrix.copy(M); arm.hand.h.matrixWorldNeedsUpdate = true;
  arm.E.copy(E); arm.Wr.copy(Wr);
  // actual grip centre after reach clamp
  arm.G.copy(Wr).addScaledVector(F, GRIP_OFF.x).addScaledVector(Z, GRIP_OFF.z);
  // sleeve meshes
  orientSeg(arm.up, S, E); arm.up.scale.x = arm.up.scale.z = 0.15; arm.up.scale.y = S.distanceTo(E);
  const wcuff = Wr.clone().addScaledVector(F, -0.06);
  orientSeg(arm.fo, E, wcuff); arm.fo.scale.x = arm.fo.scale.z = 0.128; arm.fo.scale.y = E.distanceTo(wcuff);
  arm.elb.position.copy(E);
  // fingers
  const gI = extra.index ?? grip, curl = [0.95, 1.15, 0.85];
  for (const f of arm.hand.fingers) { const g = f.i === 0 ? gI : grip; const spread = (1 - g) * (f.i - 1.5) * 0.12;
    f.root.rotation.set(0, -0.08, spread); f.ph.forEach((j, k) => j.rotation.set(0, -(0.12 + g * curl[k]), 0)); }
  const gt = extra.thumb ?? grip;
  arm.hand.thumbRoot.rotation.set(0, -1.35 - gt * 0.25, 0.15 - gt * 0.05); arm.hand.th[1].rotation.set(0, -0.15 - gt * 0.85, 0);
}

// ============================================================ face (parametric, blended expressions)
const INK = '#4a2a1c';
const PRE = {
  happy: { tox: 0, bl: 12, br: 12, tl: 0, tr: 0, open: 0.86, esc: 1, archU: 0.15, archL: 0.15, lo: 0.3, scl: 0, pup: 1, spk: 0, mw: 1, mo: 0.5, smile: 1, asym: 0, teeth: 0.7, tlo: 0, tongue: 0.7, tout: 0, wavy: 0, tears: 0, blush: 0.6, sweat: 0, sq: 0 },
  joy: { bl: 22, br: 22, tl: 0, tr: 0, open: 0, esc: 1, archU: 1, archL: 1, lo: 0, scl: 0, pup: 1, spk: 0, mw: 1.05, mo: 0.85, smile: 1, asym: 0, teeth: 0.75, tlo: 0, tongue: 0.85, tout: 0, wavy: 0, tears: 0, blush: 0.75, sweat: 0, sq: 0 },
  bliss: { tox: 0.25, bl: 30, br: 30, tl: 0.3, tr: 0.3, open: 0, esc: 1, archU: -0.85, archL: -0.85, lo: 0, scl: 0, pup: 1, spk: 0, mw: 0.55, mo: 0.05, smile: 0.7, asym: 0.2, teeth: 0, tlo: 0, tongue: 0, tout: 0.9, wavy: 0, tears: 0, blush: 0.9, sweat: 0, sq: 0 },
  lick: { tox: 0.75, bl: 20, br: 20, tl: 0.15, tr: 0.15, open: 0, esc: 1, archU: -0.6, archL: -0.6, lo: 0, scl: 0, pup: 1, spk: 0, mw: 0.6, mo: 0.35, smile: 0.6, asym: 0, teeth: 0.2, tlo: 0, tongue: 0, tout: 1, wavy: 0, tears: 0, blush: 0.75, sweat: 0, sq: 0 },
  smug: { bl: -4, br: 40, tl: -0.5, tr: 0, open: 0.42, esc: 1.05, archU: -0.1, archL: 0.2, lo: 0.1, scl: 1, pup: 0.85, spk: 0, mw: 0.85, mo: 0, smile: 0.55, asym: 0.85, teeth: 0, tlo: 0, tongue: 0, tout: 0, wavy: 0, tears: 0, blush: 0.4, sweat: 0, sq: 0 },
  awe: { bl: 45, br: 45, tl: 0.3, tr: 0.3, open: 1.05, esc: 1.3, archU: 0.1, archL: 0.1, lo: 0, scl: 0, pup: 1, spk: 1, mw: 0.42, mo: 0.55, smile: 0.35, asym: 0, teeth: 0, tlo: 0, tongue: 0.6, tout: 0, wavy: 0, tears: 0, blush: 0.75, sweat: 0, sq: 0 },
  shock: { bl: 62, br: 62, tl: 0.35, tr: 0.35, open: 1.12, esc: 1.35, archU: 0.1, archL: 0.1, lo: 0, scl: 1, pup: 0.7, spk: 0, mw: 0.45, mo: 1, smile: -0.25, asym: 0, teeth: 0, tlo: 0, tongue: 0.8, tout: 0, wavy: 0, tears: 0, blush: 0.3, sweat: 0, sq: 0 },
  worry: { bl: 38, br: 38, tl: 1, tr: 1, open: 0.95, esc: 1.15, archU: 0.1, archL: 0.1, lo: 0, scl: 1, pup: 0.75, spk: 0, mw: 0.6, mo: 0.12, smile: -0.45, asym: 0, teeth: 0.4, tlo: 0, tongue: 0, tout: 0, wavy: 0.6, tears: 0, blush: 0.3, sweat: 0.7, sq: 0 },
  relief: { bl: 20, br: 20, tl: 0.5, tr: 0.5, open: 0.45, esc: 1, archU: -0.4, archL: 0.3, lo: 0.25, scl: 0, pup: 1, spk: 0, mw: 0.8, mo: 0.08, smile: 0.6, asym: 0, teeth: 0, tlo: 0, tongue: 0, tout: 0, wavy: 0, tears: 0, blush: 0.5, sweat: 0.5, sq: 0 },
  deadpan: { bl: 2, br: 2, tl: 0, tr: 0, open: 0.5, esc: 1.05, archU: -0.05, archL: 0.05, lo: 0, scl: 1, pup: 0.45, spk: 0, mw: 0.45, mo: 0, smile: -0.05, asym: 0, teeth: 0, tlo: 0, tongue: 0, tout: 0, wavy: 0, tears: 0, blush: 0.25, sweat: 0, sq: 0 },
  cry: { bl: 32, br: 32, tl: 1.15, tr: 1.15, open: 0, esc: 1, archU: 0.2, archL: 0.2, lo: 0, scl: 0, pup: 1, spk: 0, mw: 0.85, mo: 0.95, smile: -1, asym: 0, teeth: 0, tlo: 0, tongue: 0.7, tout: 0, wavy: 1, tears: 1, blush: 0.6, sweat: 0, sq: 1 },
  confused: { bl: 52, br: -2, tl: 0.2, tr: -0.6, open: 0.8, esc: 0.95, archU: 0.1, archL: 0.1, lo: 0, scl: 0, pup: 1, spk: 0, mw: 0.6, mo: 0.02, smile: -0.1, asym: -0.4, teeth: 0, tlo: 0, tongue: 0, tout: 0, wavy: 1, tears: 0, blush: 0.3, sweat: 0.4, sq: 0 },
  chomp: { bl: 30, br: 30, tl: -0.3, tr: -0.3, open: 0, esc: 1, archU: 1, archL: 1, lo: 0, scl: 0, pup: 1, spk: 0, mw: 0.75, mo: 1.25, smile: 0.1, asym: 0, teeth: 1, tlo: 1, tongue: 0.6, tout: 0, wavy: 0, tears: 0, blush: 0.5, sweat: 0, sq: 0 },
};
const PKEYS = Object.keys(PRE.happy);
function exprTrack(keys) { // [[t, name, dur]]
  return t => { let i = 0; for (let k = 0; k < keys.length; k++) if (t >= keys[k][0]) i = k;
    const cur = PRE[keys[i][1]], prev = PRE[keys[Math.max(0, i - 1)][1]]; const w = s5((t - keys[i][0]) / (keys[i][2] || 0.18));
    const o = {}; for (const k of PKEYS) o[k] = lerp(prev[k] ?? PRE.happy[k], cur[k] ?? PRE.happy[k], i === 0 ? 1 : w); return o; };
}
function drawFace(P, t) {
  const g = fctx, cx = FW / 2; g.clearRect(0, 0, FW, FH); g.lineCap = 'round'; g.lineJoin = 'round';
  const jig = P.jig || 0, ex = 175, ey = 330 + jig * 0.3, by = 210;
  // cheeks
  for (const s of [-1, 1]) { const x = cx + s * 300, y = 475 + jig; const gg = g.createRadialGradient(x, y, 0, x, y, 95); gg.addColorStop(0, `rgba(240,90,90,${P.blush})`); gg.addColorStop(1, 'rgba(240,90,90,0)'); g.fillStyle = gg; g.fillRect(x - 100, y - 100, 200, 200); }
  g.strokeStyle = INK; g.fillStyle = INK;
  const brow = (s, lift, tilt) => { const len = 120; g.lineWidth = 34; g.beginPath(); const x0 = cx + s * (ex - len / 2), x1 = cx + s * (ex + len / 2);
    g.moveTo(x0, by - lift - tilt * 22); g.quadraticCurveTo(cx + s * ex, by - lift - 26 - tilt * 6, x1, by - lift + tilt * 22); g.stroke(); };
  brow(-1, P.bl, P.tl); brow(1, P.br, P.tr);
  for (const s of [-1, 1]) {
    const x = cx + s * ex, y = ey, sc = P.esc, rx = 50 * sc, ry = 62 * sc;
    const o = Math.max(0, P.open * (1 - P.blink)), oc = Math.min(o, 1);
    const aU = lerp(P.archU, -0.35, P.blink) * ry * 0.75, aL = lerp(P.archL, -0.35, P.blink) * ry * 0.75;
    const yc = y + ry * 0.18, yT = lerp(yc, y - ry * 1.04, oc) - Math.max(0, o - 1) * ry * 0.3, yB = lerp(yc, y + ry * 1.04 - P.lo * ry * 0.95, oc), wv = rx * 1.12;
    if (o > 0.02) {
      g.save(); g.beginPath(); g.moveTo(x - wv, yT); g.quadraticCurveTo(x, yT - 2 * aU, x + wv, yT); g.lineTo(x + wv, yB); g.quadraticCurveTo(x, yB - 2 * aL, x - wv, yB); g.closePath(); g.clip();
      g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, TAU); g.clip();
      if (P.scl > 0) { g.fillStyle = `rgba(255,255,255,${P.scl})`; g.fill(); }
      const k = P.scl, prx = lerp(rx * 1.02, 33 * P.pup * sc, k), pry = lerp(ry * 1.02, 35 * P.pup * sc, k);
      const px = x + P.lookX * lerp(12, 28, k) * sc, py = y + P.lookY * lerp(10, 26, k) * sc + lerp(0, 6, k);
      g.fillStyle = INK; g.beginPath(); g.ellipse(px, py, prx, pry, 0, 0, TAU); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(px + prx * 0.34, py - pry * 0.4, Math.max(8, prx * 0.27), 0, TAU); g.fill();
      g.beginPath(); g.arc(px - prx * 0.32, py + pry * 0.38, Math.max(4, prx * 0.12), 0, TAU); g.fill();
      if (P.spk > 0.01) { g.globalAlpha = P.spk; const r = prx * 0.55 * (0.85 + 0.15 * Math.sin(t * 14 + s)); g.translate(px - prx * 0.1, py + pry * 0.1); g.beginPath();
        for (let i = 0; i < 8; i++) { const rr = i % 2 ? r * 0.25 : r; const an = i * Math.PI / 4; g.lineTo(Math.cos(an) * rr, Math.sin(an) * rr); } g.fill(); g.globalAlpha = 1; }
      if (k > 0.05) { g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = k; g.lineWidth = 11; g.strokeStyle = INK; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, TAU); g.stroke(); g.globalAlpha = 1; }
      g.restore();
    }
    // lid line: the eye itself when closed, a heavy lid when half-open
    const la = (1 - ss((o - 0.2) / 0.55)) * (1 - P.sq);
    if (la > 0.01) { g.globalAlpha = la; g.strokeStyle = INK; g.lineWidth = lerp(26, 18, oc); g.beginPath(); g.moveTo(x - wv * 0.95, yT); g.quadraticCurveTo(x, yT - 2 * aU, x + wv * 0.95, yT); g.stroke(); g.globalAlpha = 1; }
    if (P.sq > 0.01) { g.globalAlpha = P.sq; g.lineWidth = 26; g.beginPath(); g.moveTo(x - s * 60, y - 35); g.lineTo(x + s * 45, y); g.lineTo(x - s * 60, y + 35); g.stroke(); g.globalAlpha = 1; }
  }
  // tears
  if (P.tears > 0.01) { const ph = t; for (const s of [-1, 1]) { const x = cx + s * ex; g.globalAlpha = P.tears;
    g.fillStyle = 'rgba(110,200,255,0.85)'; g.beginPath(); g.moveTo(x - 30, ey + 25);
    for (let y = ey + 25; y <= FH; y += 20) g.lineTo(x - 30 - (y - ey) * 0.05 + Math.sin(y * 0.05 - ph * 9) * 7, y);
    for (let y = FH; y >= ey + 25; y -= 20) g.lineTo(x + 30 + (y - ey) * 0.05 + Math.sin(y * 0.05 - ph * 9 + 1) * 7, y); g.fill();
    g.fillStyle = 'rgba(230,248,255,0.8)'; for (let k = 0; k < 4; k++) { const yy = ey + 60 + ((ph * 300 + k * 120) % (FH - ey)); g.beginPath(); g.ellipse(x - 8, yy, 6, 18, 0, 0, 7); g.fill(); } g.globalAlpha = 1; } }
  // mouth
  const my = 560 + jig * 0.6, mw = 190 * P.mw, mo = Math.max(0, P.mo), N = 26, ph = t * 9;
  const yL = my - P.smile * 45 + P.asym * 12, yR = my - P.smile * 45 - P.asym * 45;
  const U = [], L = [];
  for (let i = 0; i <= N; i++) { const u = i / N, x = cx + (u * 2 - 1) * mw, sn = Math.sin(Math.PI * u);
    const yu = lerp(yL, yR, u) + sn * P.smile * 26 * (1 - mo * 0.3) + P.wavy * Math.sin(u * Math.PI * 6 + ph) * 12 * sn;
    const yl = yu + Math.pow(sn, 0.85) * (mo * 170 + 3) + (mo > 0 ? sn * P.smile * 25 * mo : 0); U.push([x, yu]); L.push([x, yl]); }
  const path = () => { g.beginPath(); g.moveTo(...U[0]); for (const p of U) g.lineTo(...p); for (let i = N; i >= 0; i--) g.lineTo(...L[i]); g.closePath(); };
  path(); g.fillStyle = '#5a1f1c'; g.fill(); g.save(); g.clip();
  if (P.teeth > 0.01) { g.fillStyle = '#fbf6ee'; g.beginPath(); g.moveTo(...U[0]); for (const p of U) g.lineTo(...p); for (let i = N; i >= 0; i--) g.lineTo(U[i][0], U[i][1] + (12 + mo * 32) * P.teeth); g.fill(); }
  if (P.tlo > 0.01) { g.fillStyle = '#fbf6ee'; g.beginPath(); g.moveTo(...L[0]); for (const p of L) g.lineTo(...p); for (let i = N; i >= 0; i--) g.lineTo(L[i][0], L[i][1] - (10 + mo * 26) * P.tlo); g.fill(); }
  if (P.tongue > 0.01) { const lm = L[N >> 1]; g.globalAlpha = P.tongue; g.fillStyle = '#e8706f'; g.beginPath(); g.ellipse(cx + 12, lm[1] - 6, mw * 0.55, 18 + mo * 48, 0, 0, TAU); g.fill(); g.globalAlpha = 1; }
  g.restore(); path(); g.strokeStyle = INK; g.lineWidth = mo < 0.05 ? 17 : 12; g.stroke();
  if (P.tout > 0.01) { const lm = L[Math.round(N * (0.5 + 0.38 * P.tox))]; const tl = 55 * P.tout; g.fillStyle = '#ef7a78'; g.strokeStyle = INK; g.lineWidth = 9;
    g.beginPath(); g.moveTo(lm[0] - 38, lm[1] - 4); g.bezierCurveTo(lm[0] - 40, lm[1] + tl * 1.3, lm[0] + 40, lm[1] + tl * 1.3, lm[0] + 38, lm[1] - 4); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = 'rgba(160,50,50,0.6)'; g.lineWidth = 5; g.beginPath(); g.moveTo(lm[0], lm[1] + 4); g.lineTo(lm[0], lm[1] + tl * 0.7); g.stroke(); }
  if (P.sweat > 0.02) { g.globalAlpha = P.sweat; const x = 860, y = 120 + (t * 40 % 30); g.fillStyle = '#9fdcff'; g.strokeStyle = '#3b7fb0'; g.lineWidth = 6;
    g.beginPath(); g.moveTo(x, y - 40); g.quadraticCurveTo(x + 30, y + 5, x, y + 18); g.quadraticCurveTo(x - 30, y + 5, x, y - 40); g.fill(); g.stroke(); g.globalAlpha = 1; }
  faceTex.needsUpdate = true;
}

// ============================================================ hamster
const ham = grp(scene, [0.66, 0, 0.14]);
const hamLean = grp(ham); const hamBody = grp(hamLean);
const furO = phys('#d9842f', { roughness: 0.85, sheen: 1, sheenRoughness: 0.5, sheenColor: C('#ffe2b8') });
const furC = phys('#f8e7cf', { roughness: 0.9, sheen: 1, sheenRoughness: 0.5, sheenColor: C('#ffffff') });
const hPink = phys('#f2a3a3', { roughness: 0.5 });
mesh(new THREE.SphereGeometry(0.3, 36, 26), furO, hamBody, [0, 0.28, 0], [1, 0.95, 0.88]);
const belly = mesh(new THREE.SphereGeometry(0.2, 28, 20), furC, hamBody, [0, 0.17, 0.12], [1, 0.95, 0.85]);
const muzzle = mesh(new THREE.SphereGeometry(0.1, 24, 16), furC, hamBody, [0, 0.33, 0.215], [1.3, 0.8, 0.8]);
const hamCheeks = [-1, 1].map(s => mesh(new THREE.SphereGeometry(0.078, 20, 16), furC, hamBody, [s * 0.15, 0.3, 0.18]));
const hamEars = [-1, 1].map(s => { const e = grp(hamBody, [s * 0.17, 0.53, 0.0]); e.userData.s = s; mesh(new THREE.SphereGeometry(0.07, 16, 12), furO, e, [0, 0, 0], [1, 1, 0.45], [0, 0, -s * 0.4]); mesh(new THREE.SphereGeometry(0.045, 12, 10), hPink, e, [0, 0, 0.025], [1, 1, 0.4], [0, 0, -s * 0.4]); return e; });
const eyeMat = phys('#120a08', { roughness: 0.08, clearcoat: 1 }), whiteM = new THREE.MeshBasicMaterial({ color: '#ffffff' });
const lidMat = phys('#e0913f', { roughness: 0.75, sheen: 1, sheenColor: C('#ffe2b8') }), loLidMat = furC, lashMat = std('#3a1c10', { roughness: 0.6 });
const hamEyes = [-1, 1].map(s => { const e = grp(hamBody, [s * 0.1, 0.4, 0.235]); mesh(new THREE.SphereGeometry(0.062, 20, 16), eyeMat, e);
  const hl = mesh(new THREE.SphereGeometry(0.017, 8, 8), whiteM, e, [0.02, 0.022, 0.045]); hl.castShadow = false; const hl2 = mesh(new THREE.SphereGeometry(0.007, 8, 8), whiteM, e, [-0.018, -0.02, 0.052]); hl2.castShadow = false;
  const up = mesh(new THREE.SphereGeometry(0.07, 22, 10, 0, TAU, 0, Math.PI / 2), lidMat, e); const lo = mesh(new THREE.SphereGeometry(0.069, 22, 10, 0, TAU, Math.PI / 2, Math.PI / 2), loLidMat, e);
  const lash = mesh(new THREE.TorusGeometry(0.07, 0.006, 6, 24, Math.PI), lashMat, e, null, null); lash.geometry.rotateX(Math.PI / 2); lash.castShadow = false;
  return { e, up, lo, hl, lash }; });
const hamNose = mesh(new THREE.SphereGeometry(0.022, 12, 10), hPink, hamBody, [0, 0.355, 0.3], [1.2, 0.8, 1]);
const hamMouth = mesh(new THREE.SphereGeometry(0.03, 14, 10), phys('#5a1f1c', { roughness: 0.6 }), hamBody, [0, 0.305, 0.288], [1, 0.3, 0.4]);
const hamTongue = mesh(new THREE.SphereGeometry(0.025, 12, 10), hPink, hamBody, [0, 0.3, 0.29], [1, 0.6, 1]);
const hamTeeth = mesh(new THREE.BoxGeometry(0.03, 0.022, 0.008), std('#ffffff', { roughness: 0.3 }), hamBody, [0, 0.318, 0.298]);
const whisk = new THREE.LineBasicMaterial({ color: '#7a5a40' });
for (const s of [-1, 1]) for (const k of [-1, 0, 1]) hamBody.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([V3(s * 0.06, 0.34 + k * 0.012, 0.28), V3(s * 0.2, 0.35 + k * 0.035, 0.25)]), whisk));
const tufts = grp(hamBody, [0, 0.55, 0.03]); for (const [x, r, h] of [[-0.018, 0.45, 0.05], [0.012, -0.2, 0.065]]) mesh(new THREE.ConeGeometry(0.016, h, 8).translate(0, h / 2, 0), furO, tufts, [x, 0, 0], null, [0.3, 0, r]);
mesh(new THREE.SphereGeometry(0.035, 10, 8), furO, hamBody, [0, 0.12, -0.27]);
const hamFeet = [[-0.14, 0.17], [0.14, 0.17], [-0.15, -0.1], [0.15, -0.1]].map(([x, z]) => mesh(new THREE.SphereGeometry(0.035, 12, 10), hPink, hamBody, [x, 0.025, z], [1, 0.6, 1.4]));
const hamArms = [-1, 1].map(s => ({ s, sh: V3(s * 0.13, 0.27, 0.18), arm: mesh(new THREE.CylinderGeometry(1, 0.8, 1, 12, 1, true).translate(0, 0.5, 0), furO, hamBody), paw: mesh(new THREE.SphereGeometry(0.043, 12, 10), hPink, hamBody, null, [1, 0.85, 1]) }));

// ============================================================ props: cone, tower, hologram
const wTex = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#d9934a'; g.fillRect(0, 0, w, h); g.strokeStyle = '#a8662c'; g.lineWidth = 7; for (let i = -w; i < w * 2; i += 32) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + h, h); g.stroke(); g.beginPath(); g.moveTo(i, h); g.lineTo(i + h, 0); g.stroke(); } });
wTex.wrapS = wTex.wrapT = THREE.RepeatWrapping; wTex.repeat.set(2, 1);
const coneMat = std('#ffffff', { map: wTex, roughness: 0.75 });
function lumpySphere(r, seed, amp = 0.08) {
  const geo = new THREE.SphereGeometry(r, 36, 26); const p = geo.attributes.position; const R = rng(seed); const ph = [R() * 6, R() * 6, R() * 6]; const v = V3();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const n = v.clone().normalize(); const d = 1 + amp * (Math.sin(n.x * 5 + ph[0]) * Math.sin(n.y * 4 + ph[1]) + 0.5 * Math.sin(n.z * 7 + ph[2]));
    const f = n.y < -0.35 ? 1 + 0.12 * Math.sin(Math.atan2(n.z, n.x) * 9) : d; v.multiplyScalar(f); p.setXYZ(i, v.x, v.y, v.z); }
  geo.computeVertexNormals(); return geo;
}
// cone (single object for 2000 and the hamster's return): origin at rim centre, axis +Y. rim radius .1375, tip at -.425
const cone = new THREE.Group(); cone.matrixAutoUpdate = false; scene.add(cone);
mesh(new THREE.ConeGeometry(0.1375, 0.425, 28, 1, true), coneMat, cone, [0, -0.2125, 0], null, [Math.PI, 0, 0]);
mesh(new THREE.TorusGeometry(0.135, 0.022, 8, 28), coneMat, cone, [0, 0, 0], null, [Math.PI / 2, 0, 0]);
const scoop = mesh(lumpySphere(0.155, 11, 0.06), phys('#f6e6c6', { roughness: 0.45, clearcoat: 0.25 }), cone, [0, 0.1, 0]);
const lickMark = mesh(new THREE.SphereGeometry(0.06, 14, 10), phys('#f3dcb2', { roughness: 0.35, clearcoat: 0.5 }), scoop, [0, 0.03, 0.14], [1.1, 1.4, 0.35]); lickMark.visible = false;
const CONE_GRIP_Y = -0.215; // cone-local y where radius == GRIP_R
// tower
const tower = grp(scene, [0.36, 0, 0.12]); tower.visible = false;
const towerPivot = grp(tower); const towerTilt = grp(towerPivot);
const towerScoops = [];
let sparkPts; const cookie = new THREE.Group();
const topG = new THREE.Group(); topG.matrixAutoUpdate = false; scene.add(topG); topG.visible = false;
{
  const glass = new THREE.MeshPhysicalMaterial({ color: '#dff4ff', roughness: 0.05, transparent: true, opacity: 0.35, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false });
  mesh(new THREE.CylinderGeometry(0.2, 0.15, 0.36, 32, 1, true), glass, towerTilt, [0, 0.2, 0]).castShadow = false;
  mesh(new THREE.CylinderGeometry(0.06, 0.12, 0.04, 24), glass, towerTilt, [0, 0.02, 0]);
  mesh(new THREE.CylinderGeometry(0.17, 0.14, 0.3, 24), phys('#f0d2a8', { roughness: 0.5 }), towerTilt, [0, 0.19, 0]);
  mesh(new THREE.CylinderGeometry(0.175, 0.17, 0.08, 24), phys('#8d4b2c', { roughness: 0.4 }), towerTilt, [0, 0.12, 0]);
  const cols = ['#f6a3bd', '#a8e3c4', '#7a4a2e'];
  [0.44, 0.66, 0.87].forEach((y, i) => towerScoops.push(mesh(lumpySphere(0.16, 20 + i, 0.07), phys(cols[i], { roughness: 0.4, clearcoat: 0.4 }), towerTilt, [(i - 1) * 0.02, y, 0])));
  const drz = phys('#4a2414', { roughness: 0.2, clearcoat: 1 });
  for (let k = 0; k < 3; k++) { const pts = []; for (let i = 0; i <= 40; i++) { const a = i / 40 * Math.PI * 2.2 + k * 2.1; const y = 0.97 - i / 40 * 0.5 - k * 0.03; const rr = 0.168 + 0.012 * Math.sin(i * 1.7 + k); pts.push(V3(Math.cos(a) * rr, y + Math.sin(a * 3 + k) * 0.05, Math.sin(a) * rr)); }
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 80, 0.014, 6), drz, towerTilt); }
  const sg = new THREE.CapsuleGeometry(0.008, 0.03, 2, 4); const sm = std('#ffffff', { roughness: 0.4 }); const inst = new THREE.InstancedMesh(sg, sm, 120); const R = rng(5); const M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
  const sc = ['#ff4f7b', '#ffd23f', '#3fd0ff', '#7dff6a', '#ffffff', '#b46bff'];
  for (let i = 0; i < 120; i++) { const y0 = [0.44, 0.66, 0.87][i % 3]; const th = R() * 6.28, ph = R() * 1.2; const v = V3(Math.cos(th) * Math.sin(ph + 0.3), Math.cos(ph + 0.3), Math.sin(th) * Math.sin(ph + 0.3)).multiplyScalar(0.165);
    e.set(R() * 6, R() * 6, R() * 6); q.setFromEuler(e); M.compose(v.add(V3(0, y0, 0)), q, V3(1, 1, 1)); inst.setMatrixAt(i, M); inst.setColorAt(i, C(sc[i % 6])); }
  towerTilt.add(inst);
  mesh(new RoundedBoxGeometry(0.07, 0.42, 0.025, 2, 0.01), std('#e1b06a', { roughness: 0.7 }), cookie, [0, 0.21, 0]);
  mesh(new RoundedBoxGeometry(0.075, 0.12, 0.03, 2, 0.01), std('#6b3a1f', { roughness: 0.5 }), cookie, [0, 0.36, 0]);
  cookie.matrixAutoUpdate = false; scene.add(cookie);
  for (let i = 0; i < 6; i++) { const R2 = rng(40 + i); mesh(new THREE.PlaneGeometry(0.05, 0.04), std('#ffd257', { metalness: 1, roughness: 0.25, side: THREE.DoubleSide }), towerTilt, [(R2() - 0.5) * 0.3, 0.5 + R2() * 0.45, 0.15], null, [R2() * 3, R2() * 3, 0]); }
  const cream = phys('#fffaf2', { roughness: 0.5, sheen: 0.4 });
  [[0.15, 0], [0.12, 0.07], [0.085, 0.13], [0.05, 0.18]].forEach(([r, y]) => mesh(new THREE.TorusGeometry(r, 0.045, 12, 28), cream, topG, [0, y, 0], null, [Math.PI / 2, 0, y * 8]));
  mesh(new THREE.ConeGeometry(0.04, 0.08, 12), cream, topG, [0, 0.24, 0]);
  const donut = grp(topG, [-0.02, 0.36, -0.02]); donut.rotation.set(0, 0.3, 0.25);
  mesh(new THREE.TorusGeometry(0.13, 0.065, 20, 40), std('#d9a05b', { roughness: 0.6 }), donut);
  mesh(new THREE.TorusGeometry(0.13, 0.067, 20, 40), phys('#ff7fb0', { roughness: 0.25, clearcoat: 0.8 }), donut, [0, 0, 0.012], [1, 1, 0.75]);
  mesh(new THREE.SphereGeometry(0.06, 20, 16), phys('#d0122c', { roughness: 0.15, clearcoat: 1 }), topG, [0.04, 0.55, 0]);
  mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.12), std('#4a7a2a'), topG, [0.06, 0.62, 0], null, [0, 0, -0.4]);
  mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.5), std('#888', { metalness: 0.8, roughness: 0.3 }), topG, [-0.12, 0.45, 0.05], null, [0, 0, 0.3]);
  const N = 70; const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(N * 3), 3));
  sparkPts = new THREE.Points(pg, new THREE.PointsMaterial({ color: '#ffd77a', size: 0.03, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
  sparkPts.position.set(-0.19, 0.69, 0.05); topG.add(sparkPts);
}
const COOKIE_IN_TOWER = new THREE.Matrix4().compose(V3(0.13, 0.62, 0.08), new THREE.Quaternion().setFromEuler(new THREE.Euler(0.2, 0, -0.45)), V3(1, 1, 1));
const freeScoop = mesh(lumpySphere(0.16, 22, 0.07), towerScoops[2].material, scene); freeScoop.visible = false;
const crumbs = new THREE.InstancedMesh(new THREE.CapsuleGeometry(0.008, 0.03, 2, 4), std('#ffffff', { roughness: 0.4 }), 40); scene.add(crumbs); crumbs.visible = false;
{ const sc = ['#ff4f7b', '#ffd23f', '#3fd0ff', '#7dff6a', '#ffffff', '#b46bff']; for (let i = 0; i < 40; i++) crumbs.setColorAt(i, C(sc[i % 6])); }
// hologram (2050)
const holo = grp(scene, [0.42, 0, -0.02]); holo.visible = false;
const holoCone = grp(holo); const holoPad = grp(holo);
const holoMats = [];
{
  mesh(new THREE.CylinderGeometry(0.24, 0.27, 0.07, 48), phys('#1d2430', { metalness: 0.9, roughness: 0.25, clearcoat: 1 }), holoPad, [0, 0.035, 0]);
  const ring = mesh(new THREE.TorusGeometry(0.2, 0.012, 8, 48), new THREE.MeshBasicMaterial({ color: '#5ff3ff' }), holoPad, [0, 0.072, 0], null, [Math.PI / 2, 0, 0]); ring.castShadow = false;
  const hm = (c, o, add) => { const m = new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, depthWrite: false, side: THREE.DoubleSide }); m.userData.base = o; holoMats.push(m); return m; };
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.12, 0.6, 32, 1, true), hm('#2fd8ff', 0.07, true)); beam.position.y = 0.37; holo.add(beam);
  const add = (geo, m, y, rx = 0) => { const x = new THREE.Mesh(geo, m); x.position.y = y; x.rotation.x = rx; x.castShadow = false; holoCone.add(x); return x; };
  add(new THREE.ConeGeometry(0.13, 0.4, 24, 1, true), hm('#2fc8ff', 0.28), 0, Math.PI);
  add(new THREE.ConeGeometry(0.131, 0.4, 12, 4, true), (() => { const m = hm('#9ff6ff', 0.45, true); m.wireframe = true; return m; })(), 0, Math.PI);
  add(lumpySphere(0.15, 11, 0.06), hm('#ff6bf0', 0.3), 0.26); add(new THREE.IcosahedronGeometry(0.155, 2), (() => { const m = hm('#ffc2ff', 0.4, true); m.wireframe = true; return m; })(), 0.26);
  add(lumpySphere(0.12, 13, 0.06), hm('#6bffcf', 0.3), 0.46); add(new THREE.IcosahedronGeometry(0.125, 2), (() => { const m = hm('#c2fff0', 0.4, true); m.wireframe = true; return m; })(), 0.46);
}
const HOLO_Y = 0.62;

// ============================================================ TIMELINE
const B2 = 6.5, B3 = 16.5;
const beatOf = t => t < B2 ? 0 : t < B3 ? 1 : 2;
const byBeat = (a, b, c) => t => (t < B2 ? a : t < B3 ? b : c)(t);
const T_POKE = 8.97, T_LAUNCH = 10.25, T_LAND = 10.75, T_GRAB = 12.52, T_IMPACT_MIN = 13.9, T_CHOMP = 19.22, T_TAKE = 24.86, T_OFF = 25.0;
const HOME = [0.45, -0.2];
// ---- character: hand tracks [x,y,z, ax,ay,az, grip, index]  (body-local)
const R_HOLD = [0.3, 0.22, 0.62, -0.12, 1, 0.05, 1, 1], R_REST = [0.36, 0.08, 0.6, 0, 1, 0, 0.85, 0.85];
const L_REST = [-0.36, 0.08, 0.6, 0, 1, 0, 0.85, 0.85];
const add = (a, d) => a.map((x, i) => x + (d[i] || 0));
const GR = byBeat(mt([
  [0, R_HOLD], [0.7, R_HOLD], [0.93, add(R_HOLD, [0.01, -0.05, -0.05])], [1.25, R_HOLD], [1.95, R_HOLD], [2.1, add(R_HOLD, [0, 0.03, 0.02])], [2.35, R_HOLD],
  [3.45, R_HOLD], [3.62, add(R_HOLD, [0.02, -0.04, -0.05])], [3.95, R_HOLD], [4.6, R_HOLD], [4.9, add(R_HOLD, [0, 0.05, 0.03])], [5.15, add(R_HOLD, [0, -0.015, 0])], [5.4, R_HOLD], [6.49, R_HOLD]]),
  mt([[6.5, R_REST], [6.62, R_REST], [6.82, [0.42, 0.16, 0.52, 0, 1, 0, 0.55, 0.55]], [7.2, R_REST], [7.8, R_REST], [7.98, [0.09, 0.3, 0.68, 0, 1, 0, 0.2, 0.2]], [8.55, [0.09, 0.3, 0.68, 0, 1, 0, 0.2, 0.2]],
    [8.76, [0.26, 0.2, 0.52, 0, 1, 0, 0.9, 0]], [8.86, [0.26, 0.2, 0.52, 0, 1, 0, 0.9, 0]], [9.3, [0.32, 0.18, 0.6, 0, 1, 0, 0.9, 0.2]], [9.65, R_REST], [10.7, R_REST],
    [10.86, [0.43, 0.36, 0.56, 0, 1, 0, 0.25, 0.25]], [11.25, [0.4, 0.22, 0.58, 0, 1, 0, 0.5, 0.5]], [11.8, R_REST], [13.85, R_REST], [14.0, [0.42, 0.34, 0.55, 0, 1, 0, 0.25, 0.25]],
    [14.35, [0.4, 0.3, 0.56, 0, 1, 0, 0.3, 0.3]], [14.6, R_REST], [16.49, R_REST]]),
  mt([[16.5, R_REST], [16.66, R_REST], [16.86, [0.42, 0.16, 0.52, 0, 1, 0, 0.55, 0.55]], [17.3, R_REST], [17.72, R_REST], [17.95, [0.085, 0.43, 0.56, 0, 1, 0, 0.35, 0.35]], [18.5, [0.085, 0.43, 0.56, 0, 1, 0, 0.35, 0.35]],
    [18.95, [0.34, 0.12, 0.48, 0, 1, 0, 0.8, 0.8]], [19.2, [0.36, 0.2, 0.72, 0, 1, 0, 0.6, 0.6]], [19.5, [0.36, 0.2, 0.7, 0, 1, 0, 0.6, 0.6]], [19.85, R_REST], [21.2, R_REST], [24.35, R_REST],
    [24.6, [0.3, 0.26, 0.66, 0, 1, 0, 0.05, 0.05]], [24.8, [0.3, 0.3, 0.7, 0, 1, 0, 0.05, 0.05]], [24.95, [0.3, 0.3, 0.7, 0, 1, 0, 1, 1]], [25.12, add(R_HOLD, [0, 0.06, 0.04])], [25.32, add(R_HOLD, [0, -0.02, -0.01])], [25.55, R_HOLD], [27, R_HOLD]]));
const GL = byBeat(mt([[0, L_REST], [1.0, L_REST], [1.25, add(L_REST, [0.01, 0.02, 0])], [2.0, L_REST], [4.6, L_REST], [4.85, [-0.3, 0.2, 0.62, 0, 1, 0, 0.8, 0.8]], [5.2, L_REST], [6.49, L_REST]]),
  mt([[6.5, L_REST], [6.64, L_REST], [6.84, [-0.42, 0.16, 0.52, 0, 1, 0, 0.55, 0.55]], [7.2, L_REST], [7.8, L_REST], [7.98, [-0.09, 0.3, 0.68, 0, 1, 0, 0.2, 0.2]], [8.55, [-0.09, 0.3, 0.68, 0, 1, 0, 0.2, 0.2]], [8.85, L_REST], [10.72, L_REST],
    [10.88, [-0.43, 0.36, 0.56, 0, 1, 0, 0.25, 0.25]], [11.25, [-0.4, 0.22, 0.58, 0, 1, 0, 0.5, 0.5]], [11.8, L_REST], [13.87, L_REST], [14.02, [-0.42, 0.34, 0.55, 0, 1, 0, 0.25, 0.25]], [14.35, [-0.4, 0.3, 0.56, 0, 1, 0, 0.3, 0.3]], [14.6, L_REST], [16.49, L_REST]]),
  mt([[16.5, L_REST], [16.68, L_REST], [16.88, [-0.42, 0.16, 0.52, 0, 1, 0, 0.55, 0.55]], [17.3, L_REST], [17.72, L_REST], [17.95, [-0.085, 0.43, 0.56, 0, 1, 0, 0.35, 0.35]], [18.5, [-0.085, 0.43, 0.56, 0, 1, 0, 0.35, 0.35]],
    [18.95, [-0.36, 0.12, 0.48, 0, 1, 0, 0.8, 0.8]], [19.2, [-0.3, 0.2, 0.7, 0, 1, 0, 0.6, 0.6]], [19.5, [-0.3, 0.2, 0.68, 0, 1, 0, 0.6, 0.6]], [19.85, L_REST], [24.4, L_REST], [24.7, [-0.32, 0.12, 0.6, 0, 1, 0, 0.7, 0.7]], [25.3, L_REST], [27, L_REST]]));
// dynamic-target weights
const wLick = mt([[0.95, 0], [1.25, 1], [1.72, 1], [2.02, 0]]), lickUp = mt([[1.25, 0], [1.68, 0.07], [1.8, 0.07]]);
const wOffer = mt([[3.62, 0], [3.95, 1], [4.55, 1], [4.9, 0]]);
const wPoke = mt([[8.84, 0], [8.97, 1], [9.02, 1], [9.22, 0]]);
const wTake = mt([[24.55, 0], [24.82, 1], [24.97, 1], [25.18, 0]]);
const rubAmp = mt([[7.95, 0], [8.05, 1], [8.45, 1], [8.55, 0]]), sobAmp = mt([[14.4, 0], [14.6, 1], [16.4, 1], [16.5, 0], [21.15, 0], [21.35, 1], [24.25, 1], [24.4, 0]]);
// ---- head [rx(nod down+), ry(turn to +x), rz(tilt), px, py, pz]   body [lean fwd+, twist, sway, slideX, bobY]
const Z6 = [0, 0, 0, 0, 0, 0], Z5 = [0, 0, 0, 0, 0];
const HEAD = byBeat(mt([[0, Z6], [0.7, Z6], [0.93, [0.13, 0.1, 0.04, 0, -0.01, -0.03]], [1.22, [0.04, 0.04, 0.06, 0.03, -0.02, 0.07]], [1.45, [-0.02, 0.04, 0.06, 0.03, 0, 0.07]], [1.72, [-0.13, 0.04, 0.04, 0.02, 0.02, 0.05]],
    [1.98, [0.03, 0, -0.06, 0, 0, 0]], [2.3, [0, -0.04, -0.1, 0, 0, 0]], [2.65, [0, 0.02, 0.08, 0, 0, 0]], [3.0, [0, 0, -0.04, 0, 0, 0]], [3.45, [0.02, 0.04, 0, 0, 0, 0]], [3.64, [0.08, 0.32, -0.05, 0, 0, 0]],
    [4.5, [0.09, 0.36, -0.08, 0, 0, 0]], [4.78, [-0.02, 0.1, 0.07, 0, 0.01, 0]], [5.05, [0, 0, 0.11, 0, 0, 0]], [5.5, [0, 0, -0.06, 0, 0, 0]], [6.0, [0, 0, 0.03, 0, 0, 0]], [6.49, Z6]]),
  mt([[6.5, Z6], [6.62, Z6], [6.8, [-0.16, 0, 0, 0, 0.02, -0.06]], [7.1, [-0.05, 0, 0, 0, 0, 0]], [7.4, [0.06, 0.08, 0, 0, 0, 0.04]], [7.7, [0, 0.05, 0.1, 0, 0, 0]], [8.0, [0.02, 0.0, 0.14, 0, 0, 0]], [8.5, [0.02, 0.0, 0.12, 0, 0, 0]],
    [8.75, [0.04, 0.22, 0, 0, 0, 0]], [9.05, [0.0, 0.3, 0, 0, 0, -0.02]], [9.6, [0.02, 0.28, 0, 0, 0, 0]], [9.75, [0.06, 0.22, -0.05, 0, -0.01, 0]], [10.0, [0.0, 0.3, 0, 0, 0, 0]], [10.28, [-0.04, 0.24, 0, 0, 0, 0]],
    [10.6, [-0.22, 0.1, 0, 0, 0, -0.02]], [10.76, [0.12, 0, 0, 0, -0.04, 0]], [10.95, [-0.02, 0, 0, 0, 0, 0]], [11.6, [0, 0, 0.02, 0, 0, 0]], [12.0, [0, 0.25, 0, 0, 0, 0]], [13.6, [0, 0.3, 0, 0, 0, 0]],
    [13.92, [-0.1, 0.34, 0, 0, 0.02, -0.03]], [14.2, [0.05, 0.3, 0, 0, -0.02, 0]], [14.5, [0.1, 0.05, 0, 0, 0, 0]], [16.49, [0.1, 0.05, 0, 0, 0, 0]]]),
  mt([[16.5, Z6], [16.66, Z6], [16.85, [-0.15, 0.1, 0, 0, 0.02, -0.05]], [17.2, [0.02, 0.2, 0, 0, 0, 0.03]], [17.6, [0.04, 0.12, 0.08, 0, 0, 0.04]], [18.0, [0.06, 0.08, 0.12, 0, 0, 0.04]], [18.5, [0.06, 0.12, 0.1, 0, 0, 0.04]],
    [18.95, [-0.2, 0.25, -0.04, -0.03, 0.03, -0.08]], [19.22, [0.16, 0.42, -0.06, 0.24, -0.06, 0.24]], [19.42, [0.14, 0.42, -0.06, 0.24, -0.06, 0.24]], [19.62, [0.06, 0.3, 0.04, 0.12, -0.02, 0.1]], [19.85, [0, 0.15, 0.05, 0, 0, 0]],
    [20.15, [0, 0.1, -0.06, 0, 0, 0]], [20.26, [0, 0, 0, 0, 0, 0]], [21.1, [0, 0, 0.0, 0, 0, 0]], [21.3, [0.12, 0, 0, 0, 0, 0]], [22.2, [0.12, 0.05, 0, 0, 0, 0]], [23.0, [0.12, 0.05, 0, 0, 0, 0]], [24.2, [0.12, 0.05, 0, 0, 0, 0]],
    [24.38, [-0.06, 0.18, 0, 0, 0.01, 0]], [24.6, [0.12, 0.26, -0.05, 0, 0, 0.03]], [24.9, [0.1, 0.22, -0.04, 0, 0, 0.03]], [25.15, [-0.04, 0.05, 0.1, 0, 0.01, 0]], [25.5, [0, 0, -0.04, 0, 0, 0]], [26.0, [0, 0, 0.015, 0, 0, 0]], [26.5, Z6], [27, Z6]]));
const BODY_K = byBeat(mt([[0, Z5], [0.9, [-0.03, 0.03, 0, 0, 0]], [1.25, [0.06, 0.05, 0, 0, 0]], [1.95, [0.02, 0, 0, 0, 0]], [2.35, [0, 0, -0.03, 0, 0]], [2.8, [0, 0, 0.025, 0, 0]], [3.5, Z5], [3.98, [0.08, 0.12, -0.03, 0.02, 0]], [4.55, [0.08, 0.12, -0.03, 0.02, 0]], [4.95, [0, 0, 0.025, 0, 0]], [5.5, [0, 0, -0.02, 0, 0]], [6.49, Z5]]),
  mt([[6.5, Z5], [6.66, Z5], [6.85, [-0.08, 0, 0, 0, 0.02]], [7.3, [0.05, 0.03, 0, 0, 0]], [7.8, [0, 0.02, 0.03, 0, 0]], [8.6, [0, 0.02, 0.03, 0, 0]], [8.8, [-0.02, 0.1, 0, 0, 0]], [8.97, [0.06, 0.12, 0, 0.02, 0]], [9.3, [0, 0.06, 0, 0, 0]],
    [10.6, [-0.05, 0.02, 0, 0, 0.01]], [10.8, [0.03, 0, 0, 0, -0.03]], [11.1, Z5], [13.9, Z5], [14.1, [-0.07, 0, 0, 0, 0.02]], [14.5, [0.05, 0, 0, 0, -0.01]], [16.49, [0.05, 0, 0, 0, -0.01]]]),
  mt([[16.5, Z5], [16.7, Z5], [16.9, [-0.08, 0, 0, 0, 0.02]], [17.3, [0.04, 0.05, 0, 0, 0]], [18.5, [0.04, 0.05, 0.02, 0, 0]], [18.98, [-0.12, 0.08, 0, 0, 0.02]], [19.22, [0.3, 0.12, -0.03, 0.2, -0.03]], [19.45, [0.28, 0.12, -0.03, 0.2, -0.03]],
    [19.85, [0.02, 0.02, 0, 0, 0]], [20.2, Z5], [21.2, Z5], [21.45, [0.06, 0, 0, 0, -0.01]], [24.25, [0.06, 0, 0, 0, -0.01]], [24.62, [0.07, 0.1, 0, 0.02, 0]], [24.95, [0.06, 0.1, 0, 0.02, 0]], [25.3, [-0.02, 0, 0.02, 0, 0]], [25.8, [0, 0, -0.01, 0, 0]], [26.4, Z5], [27, Z5]]));
const BODY = t => BODY_K(Math.max(beatOf(t) === 0 ? 0 : beatOf(t) === 1 ? B2 : B3, t - 0.07)); // body follows head with a lag
// ---- expressions
const EXPR = exprTrack([[0, 'happy'], [1.12, 'lick', 0.14], [1.82, 'bliss', 0.2], [2.75, 'happy', 0.3], [4.6, 'joy', 0.2], [5.7, 'happy', 0.35],
  [6.5, 'happy', 0.01], [6.63, 'awe', 0.1], [7.62, 'smug', 0.25], [9.03, 'worry', 0.12], [9.62, 'relief', 0.2], [9.97, 'worry', 0.12], [10.32, 'shock', 0.1], [10.85, 'deadpan', 0.35], [11.8, 'worry', 0.3], [13.84, 'shock', 0.1], [14.45, 'cry', 0.2],
  [16.5, 'happy', 0.01], [16.66, 'awe', 0.15], [18.74, 'chomp', 0.14], [19.85, 'confused', 0.2], [20.24, 'deadpan', 0.1], [21.22, 'cry', 0.15], [24.33, 'awe', 0.12], [25.12, 'joy', 0.2], [25.95, 'happy', 0.4]]);
const LOOK = byBeat(mt([[0, [0.2, 0.3]], [0.8, [0.2, 0.3]], [0.92, [0.5, 0.9]], [1.1, [0.3, 0.6]], [2.6, [0, 0]], [3.45, [0, 0]], [3.62, [0.8, 0.4]], [4.6, [0.8, 0.4]], [5.0, [0, 0]], [6.49, [0.2, 0.3]]]),
  mt([[6.5, [0.4, -0.5]], [7.1, [0.5, 0.2]], [7.6, [0.4, 0]], [8.6, [0.6, 0.1]], [9.0, [0.8, 0.2]], [10.25, [0.6, -0.3]], [10.5, [0, -1]], [10.8, [0, 0]], [11.8, [0.5, 0.2]], [13.8, [0.8, 0.4]], [14.4, [0.5, 0.4]], [16.49, [0, 0]]]),
  mt([[16.5, [0.6, 0.3]], [17.4, [0.6, 0]], [18.6, [0.5, 0]], [19.0, [0.7, 0.1]], [19.85, [0.6, 0.2]], [20.0, [-0.4, 0.2]], [20.12, [0.6, 0.2]], [20.24, [0, 0]], [21.1, [0, 0]], [24.33, [0.7, 0.5]], [24.9, [0.6, 0.4]], [25.4, [0.1, 0.1]], [26.2, [0.2, 0.3]], [27, [0.2, 0.3]]]));
const MOUTH_OV = mt([[18.9, 0], [19.18, 0], [19.27, 1], [19.75, 1], [19.86, 0]]); // chomp close -> chew nothing
const DEADPAN_T = [20.24, 21.15];
// blinks: natural every 2-5 s plus comic double-blinks
const BLINKS = (() => { const R = rng(21), b = []; let t = 1.6; while (t < 25.8) { b.push(t); t += 2 + R() * 3; }
  const skip = ([a, c]) => b.filter(x => x < a || x > c);
  let out = skip([0.9, 2.7]); out = out.filter(x => !(x > 6.4 && x < 7.5) && !(x > 16.4 && x < 17.4) && !(x > 24.25 && x < 25.0) && !(x > 4.5 && x < 5.6) && !(x > 14.3 && x < 16.6) && !(x > 21.1 && x < 24.4) && !(x > 18.7 && x < 20.2));
  return out.concat([11.05, 11.42, 20.62, 20.86]).sort((a, c) => a - c); })();
function blinkAt(t) { let v = 0; for (const b of BLINKS) { const u = t - b; if (u > -0.06 && u < 0.16) v = Math.max(v, u < 0 ? ss((u + 0.06) / 0.06) : u < 0.03 ? 1 : 1 - ss((u - 0.03) / 0.13)); } return v; }
// ---- idle life layer (loop-periodic)
const nHeadX = pnoise(11, [4, 7, 13]), nHeadZ = pnoise(12, [3, 6, 11]), nHeadY = pnoise(13, [2, 5, 9]), nSway = pnoise(14, [2, 3, 5]), nTwist = pnoise(15, [2, 4, 7]), nBob = pnoise(16, [5, 9, 14]);
const nCamA = pnoise(31, [7, 13, 23]), nCamB = pnoise(32, [8, 15, 26]), nCamC = pnoise(33, [6, 11, 19]), nCamD = pnoise(34, [9, 17, 29]);
const nHam = pnoise(41, [5, 8, 13]), nHam2 = pnoise(42, [4, 9, 15]);
// ---- hamster: per-beat tracks. P=[x,z], ROT=rotY, ST=[stand, crouch, lean, lids, loLid, cheeks, earsBack, tongue]
const HP = byBeat(mt([[0, HOME], [27, HOME].map((x, i) => i ? x : 6.49)]),
  mt([[6.5, [0.95, 0.15]], [11.75, [0.95, 0.15]], [12.35, [0.8, 0.3]], [13.38, [0.8, 0.3]], [13.6, [1.0, 0.05]], [13.64, [1.0, 0.05]], [13.86, [1.18, -0.12]], [16.49, [1.18, -0.12]]]),
  mt([[16.5, [0.78, 0.3]], [22.75, [0.78, 0.3]], [23.0, [1.5, 0.22]], [23.03, [1.55, 0.2]], [23.28, [2.35, 0.15]], [23.55, [2.35, 0.15]], [23.82, [1.6, 0.0]], [23.88, [1.6, 0.0]], [24.15, [0.85, -0.18]], [24.2, [0.85, -0.18]], [24.45, [0.1, -0.3]], [25.05, [0.1, -0.3]], [25.35, HOME], [27, HOME]]));
const HROT = byBeat(mt([[0, -0.5], [2.7, -0.5], [2.82, -0.75], [4.9, -0.7], [5.4, -0.45], [6.49, -0.5]]),
  mt([[6.5, -0.35], [6.9, -0.6], [9.0, -0.75], [10.7, -0.8], [11.75, -0.8], [11.88, -1.45], [11.98, -0.7], [12.1, -1.6], [12.35, -1.25], [13.3, -1.1], [13.55, 0.25], [13.9, -0.4], [14.3, -0.9], [16.49, -0.6]]),
  mt([[16.5, -0.4], [17.0, -0.8], [19.0, -0.9], [22.2, -0.6], [22.35, -1.05], [22.5, -0.05], [22.66, -0.05], [22.74, 1.3], [23.3, 1.4], [23.5, -1.45], [24.2, -1.3], [24.5, -0.75], [25.0, -0.75], [25.35, -0.6], [25.7, -0.5], [27, -0.5]]));
const ZST = [0, 0, 0, 0, 0, 0, 0, 0];
const st = (o) => { const a = ZST.slice(); const k = ['stand', 'crouch', 'lean', 'lids', 'lo', 'cheek', 'earB', 'tongue']; for (const [n, v] of Object.entries(o)) a[k.indexOf(n)] = v; return a; };
const HST = byBeat(mt([[0, st({})], [2.65, st({})], [2.78, st({ lean: -0.12, earB: -0.3 })], [3.4, st({ lean: -0.08 })], [3.55, st({})], [3.9, st({ stand: 1 })], [4.0, st({ stand: 1, lean: 0.25, tongue: 1, lids: 0.45, lo: 0.4 })],
    [4.1, st({ stand: 1, lean: 0.05, tongue: 0.3, lids: 0.5, lo: 0.45 })], [4.2, st({ stand: 1, lean: 0.28, tongue: 1, lids: 0.5, lo: 0.45, cheek: 0.15 })], [4.3, st({ stand: 1, lean: 0.05, tongue: 0.3, lids: 0.5, lo: 0.45, cheek: 0.2 })],
    [4.4, st({ stand: 1, lean: 0.28, tongue: 1, lids: 0.5, lo: 0.45, cheek: 0.25 })], [4.55, st({ stand: 1, lean: 0, tongue: 0, lids: 0.55, lo: 0.5, cheek: 0.3 })], [4.7, st({ lids: 0.6, lo: 0.55, cheek: 0.3 })], [5.6, st({ lids: 0.5, lo: 0.4, cheek: 0.2 })], [6.2, st({})], [6.49, st({})]]),
  mt([[6.5, st({})], [6.7, st({ lean: -0.15, earB: -0.4 })], [7.2, st({ lean: 0.05 })], [10.7, st({})], [10.8, st({ earB: 1, lids: 0.3 })], [11.3, st({ earB: 0.3 })], [11.7, st({})], [11.82, st({ crouch: 1, lids: 0.55, earB: 0.6 })], [12.33, st({ crouch: 1, lids: 0.55, earB: 0.6 })],
    [12.48, st({ stand: 0.9, lids: 0.3 })], [12.62, st({ stand: 0.55, lids: 0.3, lean: -0.1 })], [12.8, st({ stand: 0.15, lids: 0.5, lo: 0.3 })], [13.0, st({ lids: 0.5, lo: 0.35, cheek: 0.5 })], [13.2, st({ lids: 0.5, lo: 0.35, cheek: 0.8 })], [13.35, st({ lids: 0.45, lo: 0.35, cheek: 1 })],
    [14.1, st({ lids: 0.2, lo: 0.2, cheek: 1, earB: 0.8 })], [14.6, st({ lids: 0.55, lo: 0.45, cheek: 1 })], [16.49, st({ lids: 0.55, lo: 0.45, cheek: 1 })]]),
  mt([[16.5, st({})], [16.7, st({ lean: -0.12, earB: -0.3 })], [17.3, st({})], [19.2, st({})], [19.3, st({ earB: 1, lids: 0.25 })], [19.8, st({})], [22.35, st({ lids: 0.2 })], [22.5, st({ lids: 0.45 })], [22.6, st({ lean: 0.25, lids: 0.45 })], [22.7, st({ lean: 0, lids: 0.3 })],
    [23.4, st({})], [24.45, st({})], [24.55, st({ stand: 0.8 })], [24.95, st({ stand: 0.8 })], [25.05, st({})], [25.4, st({ lids: 0.55, lo: 0.45 })], [26.0, st({ lids: 0.5, lo: 0.4 })], [26.4, st({})], [27, st({})]]));
// hops [t0, t1, height]
const HOPS = [[3.0, 3.22, 0.12], [4.66, 4.88, 0.1], [10.8, 10.96, 0.06], [13.38, 13.6, 0.14], [13.64, 13.86, 0.12], [19.28, 19.44, 0.06], [22.75, 23.0, 0.16], [23.03, 23.28, 0.16], [23.55, 23.82, 0.14], [23.88, 24.15, 0.13], [24.2, 24.45, 0.11], [25.05, 25.35, 0.12]];
const bump = (t, a, b) => (t > a && t < b) ? Math.sin(Math.PI * (t - a) / (b - a)) : 0;
function hopAt(t) { let y = 0, sq = 0; for (const [a, b, h] of HOPS) { if (t > a && t < b) { const u = (t - a) / (b - a); y = h * 4 * u * (1 - u); }
    sq += -0.14 * bump(t, a - 0.1, a + 0.01) + 0.13 * bump(t, a, a + 0.14) - 0.17 * bump(t, b - 0.01, b + 0.11); } return { y, sq }; }
const NOSE = [[2.62, 0.4], [6.1, 0.3], [11.6, 0.3], [17.4, 0.4], [21.8, 0.3], [26.2, 0.3]];
const noseAt = t => { let v = 0; for (const [a, d] of NOSE) v += bump(t, a, a + d) * Math.sin((t - a) * 2 * Math.PI * 9); return v; };
const CHEW = [[12.88, 16.5], [4.55, 5.2]];
const chewAt = t => { for (const [a, b] of CHEW) if (t > a && t < b) return (0.5 - 0.5 * Math.cos((t - a) * TAU * 3.2)) * ss((t - a) / 0.1) * ss((b - t) / 0.2); return 0; };
// paws: mode weights.  reach to wafer / hold wafer / carry cone
const wPawWafer = mt([[12.36, 0], [12.5, 1], [12.86, 1], [12.98, 0]]), wCarry = mt([[23.3, 0], [23.4, 1], [24.92, 1], [25.06, 0]]);
const coneOffer = mt([[24.45, 0], [24.62, 1]]);
// ---- tower
const DIR = V3(0.8, 0, 0.6).normalize(), AXIS = V3().crossVectors(UP, DIR).normalize();
const towerDrop = t => { const u = t - (B2 + 0.05); const y0 = 2.3; return u < 0 ? y0 : Math.max(0, y0 - 0.5 * 16 * u * u); };
const T_TLAND = B2 + 0.05 + Math.sqrt(2 * 2.3 / 16);
// ---- hologram + tags
const holoTarget = t => t < B3 + 0.08 ? 0 : t < T_OFF ? 1 : 0;
const TAGS = [{ txt: '25¢', col: '#38d27a', t0: 4.98, t1: B2, anchor: () => V3(0.32, 0.82, 0.05) },
  { txt: '$24.99', col: '#ff4f6d', t0: 7.3, t1: 10.15, anchor: () => V3(0.82, 0.12, 0.62) },
  { txt: '$999/mo', col: '#3fd8ff', t0: 17.2, t1: 18.6, anchor: () => V3(0.66, 0.3, 0.3) }];
// ---- camera shots: [t0, posA, tgA, posB, tgB, fov, easeKind, aperture]
const SH = [];
const shot = (t0, pa, ta, pb, tb, fov = 30, ek = 's', ap = 0.012) => SH.push({ t0, pa: V3(...pa), ta: V3(...ta), pb: V3(...pb), tb: V3(...tb), fov, ek, ap });
const OPEN_P = [-0.02, 1.55, 6.7], OPEN_T = [-0.05, 0.7, -0.3];
shot(0, OPEN_P, OPEN_T, [-0.05, 1.5, 6.1], [-0.08, 0.74, -0.35], 30);
shot(1.0, [-0.3, 1.4, 4.8], [-0.33, 1.16, -0.9], [-0.3, 1.38, 4.4], [-0.32, 1.17, -0.9], 26, 's', 0.018);
shot(2.6, [0.36, 0.72, 2.95], [0.36, 0.38, -0.2], [0.36, 0.7, 2.7], [0.36, 0.39, -0.2], 26, 's', 0.02);
shot(3.4, [0.16, 1.2, 4.3], [0.06, 0.74, -0.45], [0.14, 1.17, 4.0], [0.06, 0.74, -0.45], 28, 's', 0.014);
shot(4.95, [0.02, 1.5, 5.4], [-0.02, 0.76, -0.3], [0.02, 1.55, 5.9], [-0.02, 0.76, -0.3], 30);
shot(B2, [0.1, 1.74, 6.6], [0.08, 0.95, -0.2], [0.09, 1.7, 6.2], [0.08, 0.95, -0.2], 30);
shot(7.6, [-0.3, 1.4, 4.8], [-0.33, 1.17, -0.9], [-0.3, 1.38, 4.4], [-0.32, 1.18, -0.9], 26, 's', 0.018);
shot(8.7, [-0.02, 1.5, 4.9], [-0.05, 0.98, -0.3], [-0.02, 1.48, 4.6], [-0.05, 0.98, -0.3], 28, 's', 0.014);
shot(10.15, [-0.05, 1.56, 5.3], [-0.08, 1.24, -0.4], [-0.08, 1.52, 4.8], [-0.12, 1.26, -0.5], 28, 's', 0.014);
shot(11.7, [0.78, 0.86, 3.7], [0.72, 0.5, 0.2], [0.76, 0.84, 3.4], [0.7, 0.5, 0.2], 26, 's', 0.02);
shot(13.7, [0.42, 1.75, 6.7], [0.42, 0.95, -0.05], [0.4, 1.72, 6.3], [0.4, 0.97, -0.05], 30);
shot(14.75, [0.12, 1.55, 5.4], [0.1, 1.12, -0.3], [0.1, 1.52, 4.95], [0.08, 1.14, -0.32], 28, 's', 0.014);
shot(B3, [0.04, 1.55, 6.5], [0.02, 0.76, -0.3], [0.04, 1.52, 6.1], [0.02, 0.78, -0.3], 30);
shot(17.6, [-0.3, 1.4, 4.8], [-0.33, 1.17, -0.9], [-0.28, 1.38, 4.4], [-0.31, 1.18, -0.9], 26, 's', 0.018);
shot(18.6, [0.06, 1.32, 4.7], [0.0, 0.86, -0.35], [0.06, 1.3, 4.4], [0.02, 0.86, -0.35], 28, 's', 0.014);
shot(20.22, [-0.33, 1.3, 5.6], [-0.37, 1.16, -0.9], [-0.36, 1.26, 4.1], [-0.375, 1.17, -0.9], 26, 'snap', 0.018);
shot(21.15, [0.06, 1.32, 4.6], [0.0, 0.86, -0.35], [0.06, 1.3, 4.3], [0.0, 0.86, -0.35], 28, 's', 0.014);
shot(22.2, [0.8, 0.8, 3.4], [0.78, 0.46, 0.3], [0.79, 0.78, 3.15], [0.78, 0.46, 0.3], 26, 's', 0.02);
shot(23.0, [0.4, 1.38, 5.5], [0.38, 0.74, -0.2], [0.3, 1.35, 5.1], [0.25, 0.74, -0.25], 30);
shot(24.2, [-0.03, 1.25, 4.3], [-0.04, 0.8, -0.45], [-0.03, 1.24, 4.05], [-0.04, 0.8, -0.45], 28, 's', 0.014);
shot(25.4, [-0.03, 1.24, 4.05], [-0.04, 0.8, -0.45], OPEN_P, OPEN_T, 30, 'move');
const shotIndex = t => { let i = 0; for (let k = 0; k < SH.length; k++) if (t >= SH[k].t0) i = k; return i; };
const shotEnd = i => i + 1 < SH.length ? SH[i + 1].t0 : DUR;
const SHAKES = [[T_TLAND, 0.028, 0.35], [T_LAND, 0.05, 0.45], [14.15, 0.045, 0.5], [B3, 0.02, 0.3], [T_CHOMP, 0.03, 0.35]];
function camAt(t, si) {
  const s = SH[si], t1 = shotEnd(si); let u = seg(t, s.t0, t1);
  if (s.ek === 'snap') u = 1 - Math.pow(1 - ss(seg(t, s.t0, s.t0 + 0.32)), 2) * 0.96 - 0.04 * (1 - seg(t, s.t0, t1)); // fast eased push then slow drift
  else if (s.ek === 'move') u = s5(seg(t, s.t0, s.t0 + 1.05)); else u = ss(u);
  const p = s.pa.clone().lerp(s.pb, u), tg = s.ta.clone().lerp(s.tb, u);
  const hh = 0.0055; p.x += nCamA(t) * hh; p.y += nCamB(t) * hh; tg.x += nCamC(t) * hh * 0.6; tg.y += nCamD(t) * hh * 0.6;
  let sh = 0; for (const [ts, amp, d] of SHAKES) if (t >= ts && t < ts + d) sh = Math.max(sh, amp * Math.pow(1 - (t - ts) / d, 2));
  p.x += Math.sin(t * 71) * sh; p.y += Math.cos(t * 59) * sh; tg.x += Math.sin(t * 53 + 1) * sh * 0.5;
  return { p, tg, fov: s.fov, ap: s.ap };
}

// ============================================================ POSE (primary) — pure function of t and sim state S
const tmpM = new THREE.Matrix4(), tmpQ = new THREE.Quaternion(), tmpS = V3(1, 1, 1), tmpP = V3();
const HAT_LOCAL = new THREE.Matrix4().compose(V3(0, 0.55, 0), new THREE.Quaternion().setFromAxisAngle(V3(0, 0, 1), 0.3), V3(1, 1, 1));
const MOUTH_H = V3(0.02, -0.16, 0.5);
const CONE_HAM = (t) => { const off = coneOffer(t); return new THREE.Matrix4().compose(V3(0, 0.67 + off * 0.12, 0.08 + off * 0.03), new THREE.Quaternion(), V3(1, 1, 1)); };
function blendMat(A, Bm, w, outM) { const pa = V3(), pb = V3(), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), sa = V3(), sb = V3();
  A.decompose(pa, qa, sa); Bm.decompose(pb, qb, sb); return outM.compose(pa.lerp(pb, w), qa.slerp(qb, w), sa.lerp(sb, w)); }
const coneW = new THREE.Matrix4();
let FLIGHT = null; // {p0, v0, q0, q1}
let IMPACT = null; // {t, p}
function coneInHand(outM) { // cone world matrix when held in right hand
  armR.hand.h.updateMatrixWorld(true);
  tmpM.makeTranslation(GRIP_OFF.x, -CONE_GRIP_Y, GRIP_OFF.z); return outM.multiplyMatrices(armR.hand.h.matrixWorld, tmpM);
}
function pose(t, S, full) {
  const b = beatOf(t);
  // --- body & head
  const [lean, twist, sway, slx, boby] = BODY(t);
  const sob = sobAmp(t) * (0.5 + 0.5 * Math.sin(t * TAU * 3.3));
  body.position.set(slx, boby + nBob(t) * 0.006 - sob * 0.02, 0);
  body.rotation.set(lean + nSway(t) * 0.01, twist + nTwist(t) * 0.03, sway + nSway(t) * 0.02);
  const [rx, ry, rz, px, py, pz] = HEAD(t);
  neck.position.set(px, 0.58 + py + sob * 0.01, pz);
  neck.rotation.set(rx + nHeadX(t) * 0.025, ry + nHeadY(t) * 0.04, rz + nHeadZ(t) * 0.03, 'YXZ');
  const hs = 1 + (S ? S.hsq : 0); headPivot.scale.set(1 / Math.sqrt(hs), hs, 1 / Math.sqrt(hs));
  body.updateMatrixWorld(true);
  // --- hamster
  const [hx, hz] = HP(t), hry = HROT(t) + nHam(t) * 0.05; const [stand, crouch, hlean, lids, lo, cheek, earB, tongue] = HST(t); const hop = hopAt(t);
  ham.position.set(hx, hop.y, hz); ham.rotation.y = hry; ham.visible = !(hx > 2.2);
  const walk = crouch * Math.sin(t * TAU * 5);
  hamLean.rotation.set(hlean - stand * 0.12 + crouch * 0.25 + nHam2(t) * 0.02, 0, walk * 0.05 + nHam(t) * 0.02);
  const hsq = hop.sq + (S ? S.hamSq : 0) + stand * 0.2 - crouch * 0.18 + nHam2(t) * 0.006;
  hamBody.scale.set(1 / Math.sqrt(1 + hsq), 1 + hsq, 1 / Math.sqrt(1 + hsq));
  hamBody.position.y = crouch * Math.abs(Math.sin(t * TAU * 5)) * 0.015;
  ham.updateMatrixWorld(true);
  // --- tower
  tower.visible = b === 1;
  if (b === 1) {
    const th = S ? S.th : 0; const sg = th >= 0 ? 1 : -1;
    tower.position.set(0.36, towerDrop(t), 0.12); const tsq = S ? S.tsq : 0; tower.scale.set(1 / Math.sqrt(1 + tsq), 1 + tsq, 1 / Math.sqrt(1 + tsq));
    towerPivot.position.copy(DIR).multiplyScalar(sg * 0.16); towerPivot.quaternion.setFromAxisAngle(AXIS, th); towerTilt.position.copy(DIR).multiplyScalar(-sg * 0.16);
    tower.updateMatrixWorld(true);
  }
  // --- cone world transform (in hand / with hamster / blended)
  let coneVis = b === 0 || t >= wCarryStart;
  if (full !== 'lite') {
    // right hand target
    const k = GR(t); let G = V3(k[0], k[1], k[2]), A = V3(k[3], k[4], k[5]).normalize(); let grip = k[6], idx = k[7];
    const rub = rubAmp(t) * Math.sin(t * TAU * 4.2);
    G.x += rub * 0.025; G.y += rub * 0.03;
    const sobR = sobAmp(t) * Math.sin(t * TAU * 6.6) * 0.012; G.y += sobR;
    if (b === 0) {
      const wl = wLick(t), wo = wOffer(t);
      if (wl > 0) { head.updateMatrixWorld(true); const mw = head.localToWorld(MOUTH_H.clone()); const mb = body.worldToLocal(mw);
        const a2 = V3(-0.3, 1, -0.3).normalize(); const sc = mb.clone().add(V3(0.17, -0.16 + lickUp(t), 0.1)); const g2 = sc.addScaledVector(a2, -(0.1 - CONE_GRIP_Y));
        G.lerp(g2, wl); A.lerp(a2, wl).normalize(); }
      if (wo > 0) { const hm = hamBody.localToWorld(V3(0, 0.33, 0.29)); const hb = body.worldToLocal(hm); const toH = hb.clone().sub(V3(0.3, 0.3, 0.5)); toH.y = 0; toH.normalize();
        const a2 = V3(toH.x * 0.75, 0.8, toH.z * 0.75).normalize(); const sc = hb.clone().addScaledVector(toH, -0.17).add(V3(0, 0.02, 0)); const g2 = sc.addScaledVector(a2, -(0.1 - CONE_GRIP_Y));
        G.lerp(g2, wo); A.lerp(a2, wo).normalize(); }
    }
    if (b === 1) { const wp = wPoke(t); if (wp > 0) { const pt = towerTilt.localToWorld(V3(-0.14, 0.5, -0.05)); const pb = body.worldToLocal(pt); const g2 = pb.add(V3(-0.02, -0.03, -0.2)); G.lerp(g2, wp); } }
    if (b === 2) { const wt = wTake(t); if (wt > 0) { const cm = new THREE.Matrix4().multiplyMatrices(hamBody.matrixWorld, CONE_HAM(t)); if (S) cm.premultiply(tmpM.makeTranslation(S.clx, S.cly, S.clz));
        const gp = V3(0, CONE_GRIP_Y, 0).applyMatrix4(cm); const gb = body.worldToLocal(gp); G.lerp(gb, wt); } }
    solveArm(armR, G, A, grip, V3(0.9, -1, -0.5), { index: idx, thumb: grip });
    const kl = GL(t); let GLp = V3(kl[0], kl[1], kl[2]); GLp.x -= rub * 0.025; GLp.y -= rub * 0.03; GLp.y += sobAmp(t) * Math.sin(t * TAU * 6.6 + 1.3) * 0.012;
    solveArm(armL, GLp, V3(kl[3], kl[4], kl[5]), kl[6], V3(-0.9, -1, -0.5), { index: kl[7] });
    // cone
    if (coneVis) {
      const inHand = coneInHand(new THREE.Matrix4());
      if (b === 2) { const ch = new THREE.Matrix4().multiplyMatrices(hamBody.matrixWorld, CONE_HAM(t)); if (S) ch.premultiply(tmpM.makeTranslation(S.clx, S.cly, S.clz));
        const w = s5(seg(t, T_TAKE - 0.02, T_TAKE + 0.09)); blendMat(ch, inHand, w, coneW); } else coneW.copy(inHand);
      cone.matrix.copy(coneW); cone.matrixWorldNeedsUpdate = true;
    }
    cone.visible = coneVis;
    // hamster paws
    for (const a of hamArms) { let P = V3(a.s * 0.09, 0.2, 0.27);
      const reach = s5(seg(t, 3.85, 3.95)) * (1 - s5(seg(t, 4.5, 4.6))); P.lerp(V3(a.s * 0.11, 0.3, 0.26), reach);
      const ww = wPawWafer(t); if (ww > 0 && b === 1) { const ck = V3(a.s * 0.03, 0.25, 0.0).applyMatrix4(cookie.matrix); P.lerp(hamBody.worldToLocal(ck), ww); }
      const wc = wCarry(t); if (wc > 0 && b === 2) { P.lerp(V3(a.s * 0.12, CONE_HAM(t).elements[13] - 0.11, 0.07), wc); }
      a.paw.position.copy(P); const sh = a.sh; orientSeg(a.arm, sh, P); a.arm.scale.x = a.arm.scale.z = 0.04; a.arm.scale.y = sh.distanceTo(P); }
    // hamster face parts
    for (const [i, e] of hamEyes.entries()) { const bl = blinkAt(t + 0.7 + i * 0.01); const c = Math.max(lids, bl);
      e.e.scale.set(1, 1 - 0.42 * Math.min(c, 0.8) - 0.2 * lo, 1); e.up.rotation.x = lerp(-1.75, 0.5, c * 0.85); e.lo.rotation.x = lerp(1.65, -0.35, lo); e.hl.visible = c < 0.9; e.hl.position.set(0.02, 0.022 - Math.max(0, c - 0.3) * 0.05 + lo * 0.02, 0.045); e.lash.rotation.x = e.up.rotation.x; e.lash.visible = c > 0.2; }
    const ch = 1 + cheek * 0.95 + (S ? S.hamCheekJ : 0);
    hamCheeks.forEach((c, i) => { c.scale.set(ch, ch * 0.95, ch); c.position.set((i ? 1 : -1) * (0.15 + cheek * 0.07), 0.3 - cheek * 0.02, 0.18 - cheek * 0.03); });
    const nz = noseAt(t); hamNose.position.y = 0.355 + nz * 0.008; hamNose.scale.set(1.2 + nz * 0.15, 0.8 - nz * 0.08, 1);
    const chew = chewAt(t); muzzle.scale.set(1.3, 0.8 + chew * 0.08, 0.8); muzzle.position.y = 0.33 - chew * 0.008;
    hamMouth.scale.set(1, 0.3 + chew * 0.5 + tongue * 0.6, 0.4); hamTongue.visible = tongue > 0.05; hamTongue.position.set(0, 0.29 + tongue * 0.02, 0.29 + tongue * 0.04); hamTongue.scale.set(1, 0.6, 0.5 + tongue);
    hamTeeth.visible = chew > 0.2 || tongue > 0.2;
    hamEars.forEach((e, i) => { const j = S ? S.hamEar[i] : [0, 0]; e.rotation.set(-earB * 0.6 + j[1], 0, e.userData.s * (-earB * 0.25) + j[0]); });
    tufts.rotation.set(S ? S.tuft[1] : 0, 0, S ? S.tuft[0] : 0);
    for (const [i, f] of hamFeet.entries()) { f.position.z = (i < 2 ? 0.17 : -0.1) + walk * (i % 2 ? 0.02 : -0.02) * (i < 2 ? 1 : -1); f.position.y = 0.025 + (hop.y > 0.01 ? 0.01 : 0); }
    belly.scale.set(1 + (S ? S.belly : 0), 0.95 - (S ? S.belly : 0) * 0.5, 0.85 + (S ? S.belly : 0));
  }
  // --- tower top / hat
  if (b === 1) {
    topG.visible = true;
    if (t < T_LAUNCH || !FLIGHT) { tmpM.makeTranslation(0, 1.0, 0); topG.matrix.multiplyMatrices(towerTilt.matrixWorld, tmpM); }
    else if (t < T_LAND) { const u = (t - T_LAUNCH); const p = FLIGHT.p0.clone().addScaledVector(FLIGHT.v0, u).add(V3(0, -8 * u * u, 0)); const w = u / (T_LAND - T_LAUNCH);
      const q = FLIGHT.q0.clone().slerp(FLIGHT.q1, s5(w)).multiply(tmpQ.setFromAxisAngle(V3(0, 0, 1), TAU * s5(w))); topG.matrix.compose(p, q, V3(1, 1, 1)); }
    else { head.updateMatrixWorld(true); const wob = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(S ? S.hat[1] : 0, 0, S ? S.hat[0] : 0)); topG.matrix.multiplyMatrices(head.matrixWorld, HAT_LOCAL).multiply(wob); }
    topG.matrixWorldNeedsUpdate = true; sparkPts.visible = t < T_LAND + 0.05;
    splat.visible = t >= T_LAND;
    // cookie
    const inT = new THREE.Matrix4().multiplyMatrices(towerTilt.matrixWorld, COOKIE_IN_TOWER);
    const paw = new THREE.Matrix4().multiplyMatrices(hamBody.matrixWorld, new THREE.Matrix4().compose(V3(0, 0.42, 0.3), new THREE.Quaternion().setFromEuler(new THREE.Euler(0.25, 0, 0.35)), V3(1, 1, 1)));
    const mth = new THREE.Matrix4().multiplyMatrices(hamBody.matrixWorld, new THREE.Matrix4().compose(V3(0.0, 0.31, 0.3), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2 - 0.15)), V3(1, 1, 1)));
    const w1 = s5(seg(t, T_GRAB - 0.01, T_GRAB + 0.1)), w2 = s5(seg(t, 12.7, 12.85));
    const m1 = blendMat(inT, paw, w1, new THREE.Matrix4()); blendMat(m1, mth, w2, cookie.matrix);
    const bites = [[12.88, 0.72], [13.06, 0.46], [13.24, 0.2], [13.36, 0]]; let sc = 1; for (const [bt, v] of bites) sc = lerp(sc, v, ss((t - bt) / 0.06));
    // bites shorten the stick from its far end: scale along local y, translate so mouth end stays
    cookie.matrix.multiply(tmpM.makeScale(1, Math.max(0.001, sc), 1)); cookie.visible = sc > 0.01; cookie.matrixWorldNeedsUpdate = true;
  } else { topG.visible = false; splat.visible = false; cookie.visible = false; }
  // --- hologram
  holo.visible = b === 2;
  if (b === 2) { const sc = S ? S.holo : holoTarget(t); const off = seg(t, T_OFF, T_OFF + 0.3);
    holoCone.scale.set(Math.max(0.001, sc) * (1 + off * 0.6), Math.max(0.001, sc) * (1 - off * 0.98), Math.max(0.001, sc) * (1 + off * 0.6));
    holoCone.position.set(0, HOLO_Y + Math.sin(t * 2.4) * 0.035 - off * 0.45, 0); holoCone.rotation.y = t * 1.5;
    const sink = s5(seg(t, 25.3, 25.65)); holoPad.position.y = -sink * 0.09; holoPad.scale.setScalar(Math.max(0.001, s5(seg(t, B3 + 0.05, B3 + 0.3)) * (1 - sink)));
    holo.visible = sink < 0.999; }
  scene.updateMatrixWorld(true);
}
const wCarryStart = 23.38;

// ============================================================ SIMULATION (secondary motion), precomputed at 240 Hz
const SDT = 1 / 240, NST = Math.ceil(DUR / SDT) + 2;
function spring1(x, v, target, k, c, f, dt) { v += (-(x - target) * k - v * c + f) * dt; x += v * dt; return [x, v]; }
const SIM = { rec: [], keys: null }; const SIMDBG = {};
function makeState() { return { hsq: 0, hsqV: 0, ear: [[0, 0, 0, 0], [0, 0, 0, 0]], hat: [0, 0], hatV: [0, 0], drip: DRIPS.map(() => 0), dripV: DRIPS.map(() => 0), dripSw: [0, 0], dripSwV: [0, 0],
  str: null, strP: null, hamSq: 0, hamSqV: 0, belly: 0, bellyV: 0, hamEar: [[0, 0], [0, 0]], hamEarV: [[0, 0], [0, 0]], hamCheekJ: 0, hamCheekJV: 0, tuft: [0, 0], tuftV: [0, 0],
  clx: 0, cly: 0, clz: 0, clvx: 0, clvy: 0, clvz: 0, th: 0, thV: 0, tsq: 0, tsqV: 0, holo: 0, holoV: 0, scoopJ: [0, 0], scoopJV: [0, 0],
  fs: null, tags: [0, 0, 0], tagsV: [0, 0, 0], impacted: false, fallen: false }; }
function flatten(S) { const a = [S.hsq, S.ear[0][0], S.ear[0][1], S.ear[1][0], S.ear[1][1], S.hat[0], S.hat[1], ...S.drip, S.dripSw[0], S.dripSw[1], S.hamSq, S.belly, S.hamEar[0][0], S.hamEar[0][1], S.hamEar[1][0], S.hamEar[1][1], S.hamCheekJ, S.tuft[0], S.tuft[1],
  S.clx, S.cly, S.clz, S.th, S.tsq, S.holo, S.scoopJ[0], S.scoopJ[1], ...S.tags]; for (const p of S.str) a.push(p.x, p.y, p.z); a.push(...(S.fs ? [S.fs.p.x, S.fs.p.y, S.fs.p.z, S.fs.rot] : [0, 0, 0, 0])); return Float32Array.from(a); }
function unflatten(a) { let i = 0; const S = { hsq: a[i++], ear: [[a[i++], a[i++]], [a[i++], a[i++]]], hat: [a[i++], a[i++]], drip: DRIPS.map(() => a[i++]), dripSw: [a[i++], a[i++]], hamSq: a[i++], belly: a[i++], hamEar: [[a[i++], a[i++]], [a[i++], a[i++]]], hamCheekJ: a[i++], tuft: [a[i++], a[i++]],
  clx: a[i++], cly: a[i++], clz: a[i++], th: a[i++], tsq: a[i++], holo: a[i++], scoopJ: [a[i++], a[i++]], tags: [a[i++], a[i++], a[i++]] }; S.str = []; for (let k = 0; k < 4; k++) S.str.push(V3(a[i++], a[i++], a[i++])); S.fs = { p: V3(a[i++], a[i++], a[i++]), rot: a[i++] }; return S; }
function stringAnchorWorld(s) { return body.localToWorld(strings[s].anchor.clone()); }
function runSim() {
  const S = makeState(); const hist = { head: [], hamRoot: [], cone: [], body: [] };
  const step = (t, record) => {
    pose(t, S, record ? 'full' : 'full');
    head.updateMatrixWorld(true); const hp = V3().setFromMatrixPosition(head.matrixWorld); const hq = head.getWorldQuaternion(new THREE.Quaternion());
    const hr = V3().setFromMatrixPosition(ham.matrixWorld); hr.y = ham.position.y; const cp = V3().setFromMatrixPosition(cone.matrix);
    const acc = (arr, p) => { arr.push(p.clone()); if (arr.length > 3) arr.shift(); if (arr.length < 3) return V3(); return arr[2].clone().sub(arr[1].clone().multiplyScalar(2)).add(arr[0]).divideScalar(SDT * SDT); };
    const aH = acc(hist.head, hp), aR = acc(hist.hamRoot, hr); let aC = acc(hist.cone, cp); if (aC.length() > 400) aC.setScalar(0);
    if (aH.length() > 300) aH.multiplyScalar(300 / aH.length());
    const aHl = aH.clone().applyQuaternion(hq.clone().invert());
    // head squash (impacts + vertical accel)
    let f = -aHl.y * 0.0009; if (Math.abs(t - T_LAND) < SDT / 2) S.hsqV += -2.4; if (Math.abs(t - T_CHOMP) < SDT / 2) S.hsqV += -1.2;
    [S.hsq, S.hsqV] = spring1(S.hsq, S.hsqV, 0, 520, 14, f, SDT);
    // ears (head-local x/y offsets)
    for (let e = 0; e < 2; e++) { for (let d = 0; d < 2; d++) { const a = d ? aHl.y : aHl.x; [S.ear[e][d], S.ear[e][d + 2]] = spring1(S.ear[e][d], S.ear[e][d + 2], 0, 380, 9, -a * 0.0012, SDT); } }
    // hat wobble
    if (t > T_LAND - 0.01) { if (Math.abs(t - T_LAND) < SDT / 2) { S.hatV[0] += 2.5; S.hatV[1] += -1.2; } for (let d = 0; d < 2; d++) [S.hat[d], S.hatV[d]] = spring1(S.hat[d], S.hatV[d], 0, 160, 3.2, (d ? aHl.z : -aHl.x) * 0.004, SDT); }
    // drips grow + sway
    if (t > T_LAND) { const grow = ss(seg(t, T_LAND, T_LAND + 0.9)); DRIPS.forEach((d, i) => { const tgt = d.l * grow * (1 + 0.15 * Math.sin(i * 2.1)); [S.drip[i], S.dripV[i]] = spring1(S.drip[i], S.dripV[i], tgt, 60 + i * 9, 4, aHl.y * -0.0006, SDT); });
      for (let d = 0; d < 2; d++) [S.dripSw[d], S.dripSwV[d]] = spring1(S.dripSw[d], S.dripSwV[d], 0, 90, 3, (d ? -aHl.z : -aHl.x) * 0.006, SDT); }
    else { S.drip.fill(0); S.dripV.fill(0); }
    // drawstrings: verlet chains in world space, collide with torso front
    if (!S.str) { S.str = []; S.strP = []; for (let s = 0; s < 2; s++) { const a = stringAnchorWorld(s); for (let k = 1; k <= 2; k++) { const p = a.clone().add(V3(0, -STR_L[0] * k, 0.01)); S.str.push(p.clone()); S.strP.push(p.clone()); } } }
    for (let s = 0; s < 2; s++) { const A = stringAnchorWorld(s);
      for (let k = 0; k < 2; k++) { const i = s * 2 + k, p = S.str[i], pp = S.strP[i]; const v = p.clone().sub(pp).multiplyScalar(0.985); pp.copy(p); p.add(v).add(V3(0, -16 * SDT * SDT, 0)); }
      for (let it = 0; it < 3; it++) { let prev = A; for (let k = 0; k < 2; k++) { const p = S.str[s * 2 + k]; const d = p.clone().sub(prev); const L = d.length() || 1e-6; p.copy(prev).addScaledVector(d, STR_L[k] / L);
          const lp = body.worldToLocal(p.clone()); if (lp.z < 0.385) { lp.z = 0.385; p.copy(body.localToWorld(lp)); } prev = p; } } }
    // hamster squash / belly / ears / cheeks / tuft driven by root acceleration
    const ay = aR.y; [S.hamSq, S.hamSqV] = spring1(S.hamSq, S.hamSqV, 0, 700, 13, -ay * 0.0011 * (ham.position.y < 0.005 ? 1 : 0.2), SDT);
    [S.belly, S.bellyV] = spring1(S.belly, S.bellyV, 0, 300, 5, (-ay * 0.0006) + (-aR.x - aR.z) * 0.0002, SDT);
    const hq2 = ham.getWorldQuaternion(new THREE.Quaternion()).invert(); const aRl = aR.clone().applyQuaternion(hq2);
    for (let e = 0; e < 2; e++) for (let d = 0; d < 2; d++) [S.hamEar[e][d], S.hamEarV[e][d]] = spring1(S.hamEar[e][d], S.hamEarV[e][d], 0, 260, 6, (d ? aRl.z * 0.004 + aRl.y * 0.002 * (e ? 1 : -1) : -aRl.x * 0.004), SDT);
    [S.hamCheekJ, S.hamCheekJV] = spring1(S.hamCheekJ, S.hamCheekJV, 0, 420, 7, -ay * 0.0005 + chewAt(t) * 0.0, SDT);
    for (let d = 0; d < 2; d++) [S.tuft[d], S.tuftV[d]] = spring1(S.tuft[d], S.tuftV[d], 0, 200, 4, (d ? aRl.z : -aRl.x) * 0.006 - (d ? 0 : 0), SDT);
    // carried cone lag (world offset)
    if (wCarry(t) > 0) { const k = 500, c = 18; S.clvx += (-k * S.clx - c * S.clvx - aR.x * 0.6) * SDT; S.clvy += (-k * S.cly - c * S.clvy - aR.y * 0.25) * SDT; S.clvz += (-k * S.clz - c * S.clvz - aR.z * 0.6) * SDT;
      S.clx += S.clvx * SDT; S.cly += S.clvy * SDT; S.clz += S.clvz * SDT; } else { S.clx = S.cly = S.clz = S.clvx = S.clvy = S.clvz = 0; }
    // scoop jiggle on the cone
    for (let d = 0; d < 2; d++) [S.scoopJ[d], S.scoopJV[d]] = spring1(S.scoopJ[d], S.scoopJV[d], 0, 300, 7, (d ? aC.z : -aC.x) * 0.0012, SDT);
    // tower dynamics
    if (beatOf(t) === 1) {
      if (Math.abs(t - T_TLAND) < SDT / 2) S.tsqV += -2.6;
      [S.tsq, S.tsqV] = spring1(S.tsq, S.tsqV, 0, 900, 10, 0, SDT);
      if (!S.fallen) {
        let K = 267, Cd = 3.4, tau = 0;
        if (t > T_TLAND && t < T_TLAND + SDT) S.thV += -0.9;
        if (Math.abs(t - T_POKE) < SDT / 2) S.thV += 1.8;
        if (t > 9.86 && t < T_LAUNCH) tau = 22 * Math.sin(TAU * 2.6 * (t - 9.86)) * Math.min(1, (t - 9.86) / 0.1);
        if (t >= T_LAUNCH && t < T_LAUNCH + SDT) { S.thV += 0.6; SIMDBG.thLaunch = S.th; SIMDBG.thVLaunch = S.thV; }
        if (Math.abs(t - T_GRAB - 0.05) < SDT / 2) S.thV += 0.75;
        if (t > 13.45) { K = -16; Cd = 0.6; tau = 14 * Math.sin(S.th) + 2.0; } // wafer gone: unstable, gravity tips it
        S.thV += (-K * S.th - Cd * S.thV + tau) * SDT; S.th += S.thV * SDT;
        if (S.th > 1.42) { S.th = 1.42; if (!S.impacted) { S.impacted = true; IMPACT = { t, p: towerTilt.localToWorld(V3(0, 0.87, 0)), v: S.thV }; S.fs = { p: IMPACT.p.clone(), v: DIR.clone().multiplyScalar(0.55).add(V3(0, 1.6, 0.05)), rot: 0 }; }
          S.thV = -S.thV * 0.28; if (Math.abs(S.thV) < 0.15) { S.thV = 0; S.fallen = true; } }
      }
      if (S.fs) { const F = S.fs; F.v.y -= 16 * SDT; F.p.addScaledVector(F.v, SDT); if (F.p.y < 0.155) { F.p.y = 0.155; F.v.y = Math.abs(F.v.y) > 0.6 ? -F.v.y * 0.35 : 0; F.v.x *= 0.93; F.v.z *= 0.93; }
        if (F.p.y <= 0.156) { F.v.x *= 0.985; F.v.z *= 0.985; } F.p.z = Math.min(F.p.z, 0.72); F.p.x = Math.min(F.p.x, 1.3); F.rot += Math.hypot(F.v.x, F.v.z) * SDT / 0.16; }
      if (t >= T_LAUNCH && !FLIGHT) { // launch: ballistic arc solved to land on the head at T_LAND
        const p0 = V3().setFromMatrixPosition(topG.matrix), q0 = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(topG.matrix));
        const keep = { ...S }; pose(T_LAND, null, 'lite'); head.updateMatrixWorld(true); const hm = new THREE.Matrix4().multiplyMatrices(head.matrixWorld, HAT_LOCAL);
        const p1 = V3().setFromMatrixPosition(hm), q1 = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(hm)); const T = T_LAND - T_LAUNCH;
        FLIGHT = { p0, q0, q1, v0: p1.clone().sub(p0).add(V3(0, 8 * T * T, 0)).divideScalar(T) }; pose(t, S, 'full'); }
    } else { S.th = 0; S.thV = 0; S.tsq = 0; S.tsqV = 0; S.fs = null; S.impacted = false; S.fallen = false; }
    // hologram rise/shutdown spring
    [S.holo, S.holoV] = spring1(S.holo, S.holoV, holoTarget(t), 170, 9, 0, SDT); if (beatOf(t) !== 2) { S.holo = 0; S.holoV = 0; }
    // tags pop springs
    TAGS.forEach((g, i) => { const on = t >= g.t0 && t < g.t1 ? 1 : 0; [S.tags[i], S.tagsV[i]] = spring1(S.tags[i], S.tagsV[i], on, 260, 11, 0, SDT); if (!on && t >= g.t1) { S.tags[i] = 0; S.tagsV[i] = 0; } });
    if (record) SIM.rec.push(flatten(S));
  };
  for (let t = 25.5; t < DUR; t += SDT) step(t, false); // warm-up on the loop tail so t=0 continues t=27
  hist.head.length = hist.hamRoot.length = hist.cone.length = 0;
  for (let i = 0; i < NST; i++) step(i * SDT, true);
}
function simAt(t) { const x = clamp(t / SDT, 0, SIM.rec.length - 1.001); const i = Math.floor(x), u = x - i; const a = SIM.rec[i], b = SIM.rec[i + 1]; const o = new Float32Array(a.length); for (let k = 0; k < a.length; k++) o[k] = a[k] + (b[k] - a[k]) * u; return unflatten(o); }
const tSim0 = performance.now(); runSim(); console.log('sim', ((performance.now() - tSim0) / 1000).toFixed(1), 's', SIM.rec.length, 'steps', 'impact', IMPACT && IMPACT.t.toFixed(3), JSON.stringify(SIMDBG));

// ============================================================ apply secondary + render
function applySecondary(t, S) {
  ears.forEach((e, i) => { e.position.set((i ? 1 : -1) * 0.57 + S.ear[i][0], -0.06 + S.ear[i][1], 0); });
  DRIPS.forEach((d, i) => { const L = Math.max(0.001, S.drip[i]); d.m.scale.set(1, L, 1); d.b.position.y = -L - 0.01; const bs = 0.75 + L * 1.1; d.b.scale.set(bs, bs * 1.25, bs); d.g.rotation.set(S.dripSw[1], 0, S.dripSw[0]); });
  splat.scale.set(1 + Math.max(0, -S.hsq) * 0.8, 1, 1 + Math.max(0, -S.hsq) * 0.8);
  for (let s = 0; s < 2; s++) { let prev = stringAnchorWorld(s); for (let k = 0; k < 2; k++) { const p = S.str[s * 2 + k]; const m = strings[s].segs[k]; orientSeg(m, prev, p); m.scale.x = m.scale.z = 1; prev = p; }
    const tip = strings[s].tip; tip.position.copy(prev); tip.quaternion.copy(strings[s].segs[1].quaternion); }
  scoop.rotation.set(S.scoopJ[1], 0, S.scoopJ[0]);
  if (beatOf(t) === 1) { const fsOn = IMPACT && t >= IMPACT.t; towerScoops[2].visible = !fsOn; freeScoop.visible = !!fsOn;
    if (fsOn) { freeScoop.position.copy(S.fs.p); freeScoop.quaternion.setFromAxisAngle(AXIS, S.fs.rot); }
    crumbs.visible = !!fsOn; if (fsOn) { const R = rng(77); const u = t - IMPACT.t; for (let i = 0; i < 40; i++) { const v = V3((R() - 0.3) * 1.6, 1.5 + R() * 2.2, (R() - 0.4) * 1.4); let tt = u, y = IMPACT.p.y + v.y * tt - 8 * tt * tt;
        const tland = (v.y + Math.sqrt(v.y * v.y + 32 * (IMPACT.p.y - 0.01))) / 16; if (tt > tland) { tt = tland; y = 0.01; }
        tmpP.set(IMPACT.p.x + v.x * tt, Math.max(0.01, y), Math.min(0.8, IMPACT.p.z + v.z * tt)); tmpQ.setFromEuler(new THREE.Euler(i, i * 2.1 + tt * 9, 0)); tmpM.compose(tmpP, tmpQ, V3(1, 1, 1)); crumbs.setMatrixAt(i, tmpM); } crumbs.instanceMatrix.needsUpdate = true; } }
  else { freeScoop.visible = false; crumbs.visible = false; }
  scene.updateMatrixWorld(true);
}
// room/light state
function setRoom(t) {
  const cool = t >= B3 && t < T_OFF ? 1 : t >= T_OFF ? 1 - s5(seg(t, T_OFF, T_OFF + 0.6)) : 0;
  bgCoolMat.opacity = cool; bgC.visible = cool > 0.001;
  key.color.copy(WARM.key).lerp(COOL.key, cool); hemi.color.copy(WARM.hemi).lerp(COOL.hemi, cool); rim.color.copy(WARM.rim).lerp(COOL.rim, cool); fill.color.copy(WARM.fill).lerp(COOL.fill, cool);
  holoLight.intensity = beatOf(t) === 2 ? 1.1 * clamp(1 - seg(t, T_OFF, T_OFF + 0.3)) : 0;
  // glow near the face is limited: the closer the head is to the hologram, the dimmer the additive layers
  if (beatOf(t) === 2) { head.updateMatrixWorld(true); const hp = V3().setFromMatrixPosition(head.matrixWorld); const hc = V3(0.3, HOLO_Y + 0.3, 0.05); const d = hp.distanceTo(hc);
    const near = clamp(1 - (d - 0.5) / 0.6); let gl = 0; if ((t > T_CHOMP && t < T_CHOMP + 0.38) || (t > T_OFF - 0.1 && t < T_OFF + 0.3)) gl = 1; else if (Math.sin(t * 13.7) > 0.985) gl = 0.4;
    const R = rng(Math.floor(t * 60) + 3);
    holoMats.forEach(m => m.opacity = m.userData.base * (1 - near * (m.wireframe ? 0.5 : 0.92)) * (1 - gl * 0.55 * R()));
    holoCone.position.x = gl * (R() - 0.5) * 0.07; holo.userData.gl = gl; holoLight.intensity *= 1 - near * 0.85; }
}
// sparkler particles
function setSparks(t) { if (!sparkPts.visible) return; const arr = sparkPts.geometry.attributes.position.array; const R = rng(Math.floor(t * 60) + 1);
  for (let i = 0; i < arr.length / 3; i++) { const a = R() * 6.28, b = R() * 3, r = R() * 0.13; arr[i * 3] = Math.cos(a) * Math.sin(b) * r; arr[i * 3 + 1] = Math.cos(b) * r; arr[i * 3 + 2] = Math.sin(a) * Math.sin(b) * r; }
  sparkPts.geometry.attributes.position.needsUpdate = true; }

// accumulation buffers (motion blur + jittered AA + thin-lens DOF)
const rtOpt = { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true };
const sceneRT = new THREE.WebGLRenderTarget(W, H, rtOpt), accRT = new THREE.WebGLRenderTarget(W, H, { ...rtOpt, depthBuffer: false });
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quadGeo = new THREE.PlaneGeometry(2, 2);
const vs = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const accMat = new THREE.ShaderMaterial({ uniforms: { tex: { value: null }, w: { value: 1 } }, vertexShader: vs, fragmentShader: 'uniform sampler2D tex; uniform float w; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tex, vUv).rgb * w, 1.0); }',
  blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false, toneMapped: false });
const outMat = new THREE.ShaderMaterial({ uniforms: { tex: { value: accRT.texture } }, vertexShader: vs, fragmentShader: 'uniform sampler2D tex; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tex, vUv).rgb, 1.0);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}', depthTest: false, depthWrite: false, toneMapped: true });
const accScene = new THREE.Scene(), outScene = new THREE.Scene(); accScene.add(new THREE.Mesh(quadGeo, accMat)); outScene.add(new THREE.Mesh(quadGeo, outMat));
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

let lastFaceT = -1;
function frameState(t, si, withFace) {
  const S = simAt(t); pose(t, S, 'full'); applySecondary(t, S); setRoom(t); setSparks(t);
  if (withFace) { const tf = tcFace; const P = OPTS.EXPR ? { ...PRE.happy, ...PRE[OPTS.EXPR] } : EXPR(tf); const lk = OPTS.LOOK || LOOK(tf); P.lookX = lk[0]; P.lookY = lk[1]; P.blink = OPTS.EXPR ? 0 : blinkAt(tf);
    const mov = MOUTH_OV(tf); if (mov > 0) { const chew = tf > 19.5 ? 0.12 + 0.12 * Math.sin((tf - 19.5) * TAU * 3.2) : 0; P.mo = lerp(P.mo, chew, mov); P.teeth = lerp(P.teeth, 0, mov); P.tlo = lerp(P.tlo, 0, mov); P.mw = lerp(P.mw, 0.55, mov); }
    P.jig = (S.hsq) * 220 + S.ear[0][1] * 300; drawFace(P, tf); }
  const c = camAt(t, si); if (OPTS.CAM) { const k = OPTS.CAM; c.p.set(k[0], k[1], k[2]); c.tg.set(k[3], k[4], k[5]); c.fov = k[6]; } camera.position.copy(c.p); camera.fov = c.fov; camera.updateProjectionMatrix(); camera.lookAt(c.tg); camera.userData.focus = c.tg.clone(); camera.userData.ap = c.ap;
  return S;
}
let tcFace = 0;
window.renderAt = function (f) {
  const tc = f / FPS; tcFace = tc; const si = shotIndex(tc), s0 = SH[si].t0 + 1e-4, s1 = shotEnd(si) - 1e-4;
  renderer.setRenderTarget(accRT); renderer.setClearColor(0x000000, 1); renderer.clear();
  for (let k = 0; k < NSUB; k++) {
    let t = tc + ((k + 0.5) / NSUB - 0.5) * SHUTTER / FPS; t = clamp(t, s0, s1); if (t < 0) t += DUR;
    frameState(t, si, k === 0); camera.updateMatrixWorld();
    // thin-lens DOF: offset the eye on a small aperture disc, keep the focus point fixed; jitter sub-pixel for AA
    const ang = k * 2.39996, rad = Math.sqrt((k + 0.5) / NSUB) * camera.userData.ap;
    const right = V3().setFromMatrixColumn(camera.matrixWorld, 0), upv = V3().setFromMatrixColumn(camera.matrixWorld, 1);
    camera.position.addScaledVector(right, Math.cos(ang) * rad).addScaledVector(upv, Math.sin(ang) * rad); camera.lookAt(camera.userData.focus);
    camera.setViewOffset(W, H, halton(k + 1, 2) - 0.5, halton(k + 1, 3) - 0.5, W, H); camera.updateProjectionMatrix();
    renderer.setRenderTarget(sceneRT); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(scene, camera);
    accMat.uniforms.tex.value = sceneRT.texture; accMat.uniforms.w.value = 1 / NSUB; renderer.setRenderTarget(accRT); renderer.autoClear = false; renderer.render(accScene, quadCam); renderer.autoClear = true;
    camera.clearViewOffset();
  }
  renderer.setRenderTarget(null); renderer.render(outScene, quadCam);
  octx.drawImage(glc, 0, 0);
  // overlays at frame centre time
  const S = simAt(tc); frameState(tc, si, false); camera.updateMatrixWorld(); overlayFX(tc, S, si); if (!OPTS.NOLABEL) label(tc);
};

// ============================================================ 2D overlays
function project(v) { const p = v.clone().project(camera); return [(p.x + 1) / 2 * W, (1 - p.y) / 2 * H, p.z]; }
function heart(g, x, y, s, a) { g.save(); g.globalAlpha = a; g.translate(x, y); g.scale(s, s); g.fillStyle = '#ff4f7b'; g.strokeStyle = '#fff'; g.lineWidth = 4;
  g.beginPath(); g.moveTo(0, 12); g.bezierCurveTo(-26, -6, -14, -26, 0, -12); g.bezierCurveTo(14, -26, 26, -6, 0, 12); g.fill(); g.stroke(); g.restore(); }
function star4(g, x, y, r, a, col) { g.save(); g.globalAlpha = a; g.translate(x, y); g.fillStyle = col; g.beginPath(); for (let i = 0; i < 8; i++) { const rr = i % 2 ? r * 0.22 : r; const an = i * Math.PI / 4; g.lineTo(Math.cos(an) * rr, Math.sin(an) * rr); } g.fill(); g.restore(); }
function glowText(g, txt, x, y, size, glow, fillC = '#fff', rot = 0, sc = 1) {
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(sc, sc); g.font = `${size}px MB`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  g.shadowColor = glow; g.shadowBlur = size * 0.22; g.lineWidth = size * 0.16; g.strokeStyle = '#111'; g.strokeText(txt, 0, 0);
  g.shadowBlur = 0; g.shadowColor = 'rgba(0,0,0,0.55)'; g.shadowOffsetY = size * 0.05; g.strokeText(txt, 0, 0);
  g.shadowColor = 'transparent'; g.shadowOffsetY = 0; g.fillStyle = fillC; g.fillText(txt, 0, 0); g.restore();
}
function overlayFX(t, S, si) {
  const g = octx; const hp = V3().setFromMatrixPosition(head.matrixWorld); const [hx, hy] = project(hp.clone().add(V3(0, 0.6, 0))); const [hx2] = project(hp.clone().add(V3(0.6, 0, 0))); const sc = Math.abs(hx2 - hx) / 300;
  const P = EXPR(t);
  const bl = P.archU < -0.5 && P.open < 0.1 ? 1 : 0; // bliss hearts
  if (bl) for (let i = 0; i < 4; i++) { const ph = (t * 0.8 + i * 0.25) % 1; heart(g, hx + (i - 1.5) * 150 * sc + Math.sin(t * 5 + i) * 20 * sc, hy - ph * 220 * sc, 1.6 * sc, Math.sin(ph * Math.PI) * 0.95); }
  if (P.esc > 1.25 && ((t > B2 && t < B3) || t > 24)) for (let i = 0; i < 3; i++) { g.save(); g.strokeStyle = '#111'; g.lineWidth = 12 * sc; g.lineCap = 'round'; g.translate(hx + (i - 1) * 110 * sc, hy - 20 * sc); g.rotate((i - 1) * 0.35); g.beginPath(); g.moveTo(0, -20 * sc); g.lineTo(0, -80 * sc); g.stroke(); g.restore(); }
  if (holo.visible && holoCone.scale.y > 0.2) { const [x, y] = project(V3(0.3, HOLO_Y + 0.25, 0.05)); for (let i = 0; i < 5; i++) { const a = t * 2 + i; star4(g, x + Math.cos(a * 1.3) * 130 * sc, y + Math.sin(a * 1.7) * 170 * sc, (14 + 8 * Math.sin(t * 9 + i)) * sc, 0.75, '#bff8ff'); } }
  if (t > T_TLAND && t < T_TLAND + 1.0) { const [x, y] = project(V3(0.36, 0.9, 0.12)); const k = 1 - seg(t, T_TLAND, T_TLAND + 1.0); for (let i = 0; i < 7; i++) star4(g, x + Math.cos(i * 0.9) * (120 + i * 20) * sc, y + Math.sin(i * 1.7) * 220 * sc, 30 * sc * k, 0.9, '#fff6c8'); }
  if (t > T_LAND && t < T_LAND + 0.25) { const u = seg(t, T_LAND, T_LAND + 0.25); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; const r0 = 120 * sc + u * 200 * sc; g.save(); g.strokeStyle = `rgba(255,255,255,${1 - u})`; g.lineWidth = 10 * sc; g.beginPath(); g.moveTo(hx + Math.cos(a) * r0, hy + 40 * sc + Math.sin(a) * r0); g.lineTo(hx + Math.cos(a) * (r0 + 80 * sc), hy + 40 * sc + Math.sin(a) * (r0 + 80 * sc)); g.stroke(); g.restore(); } }
  if (t > T_CHOMP && t < T_CHOMP + 0.35) { const u = seg(t, T_CHOMP, T_CHOMP + 0.35); g.save(); g.globalCompositeOperation = 'lighter'; const R = rng(Math.floor(t * 60)); for (let i = 0; i < 7; i++) { g.fillStyle = `rgba(${R() < 0.5 ? '0,255,255' : '255,0,200'},${0.35 * (1 - u)})`; g.fillRect(0, R() * H * 0.7 + H * 0.15, W, 8 + R() * 40); } g.restore(); }
  // price tags (2D, anchored to the 3D scene; no plate behind the text; always fully inside the frame)
  TAGS.forEach((tg, i) => { const s = S.tags[i]; if (s < 0.01 || SH[si].fov < 27) return; const [x, y, z] = project(tg.anchor()); if (z > 1 || x < -40 || x > W + 40 || y < 330 || y > H - 300) return;
    g.font = '120px MB'; const size = 118, w = g.measureText(tg.txt).width * 1.0 + size * 0.2; const m = 40, w2 = w * 1.18; const sx = clamp(x, m + w2 / 2, W - m - w2 / 2), sy = clamp(y, 430, H - 330 - size * 0.6);
    const wob = Math.sin(t * 3.1 + i) * 0.04; glowText(g, tg.txt, sx, sy + Math.sin(t * 2.2 + i) * 6, size, tg.col, tg.col === '#38d27a' ? '#eafff1' : '#ffffff', wob - 0.06, Math.max(0.01, s)); });
  for (const tb of [B2, B3]) if (t >= tb && t < tb + 0.1) { g.fillStyle = `rgba(255,255,255,${0.65 * (1 - (t - tb) / 0.1)})`; g.fillRect(0, 0, W, H); }
  const vg = g.createRadialGradient(W / 2, H * 0.48, H * 0.32, W / 2, H * 0.5, H * 0.72); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(20,8,0,0.42)'); g.fillStyle = vg; g.fillRect(0, 0, W, H);
}
function label(t) {
  const beats = [[0, '2000', '#ff8a3d'], [B2, '2026', '#ff4f8b'], [B3, '2050', '#3fd8ff'], [T_OFF, '2000', '#ff8a3d']];
  let i = 0; for (let k = 0; k < beats.length; k++) if (t >= beats[k][0]) i = k; const [t0, txt, glow] = beats[i]; const u = t - t0;
  let sc = 1; if (i === 1 || i === 2) { sc = u < 0.5 ? 1 + 0.35 * Math.exp(-u * 9) * Math.cos(u * 26) * (u < 0.04 ? u / 0.04 : 1) : 1; if (u < 0.04) sc = lerp(0.6, 1.35, u / 0.04); }
  let jx = 0, txtD = txt; const g = octx;
  if (i === 2 && u < 0.4) jx = Math.sin(u * 90) * 18;
  if (i === 3 && u < 0.45) { jx = Math.sin(u * 80) * 20; if (((u * 22) | 0) % 2) txtD = '2050'; }
  glowText(g, txtD, W / 2 + jx, 250, 210, glow, '#fff', 0, sc);
  if ((i === 2 && u < 0.4) || (i === 3 && u < 0.45)) { g.save(); g.globalCompositeOperation = 'lighter'; g.font = '210px MB'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = 'rgba(255,0,180,0.45)'; g.fillText(txtD, W / 2 + jx - 10, 250); g.fillStyle = 'rgba(0,255,255,0.45)'; g.fillText(txtD, W / 2 + jx + 10, 250); g.restore(); }
}
window.DUR = DUR; window.FPS = FPS; window.SIMINFO = { impact: IMPACT && IMPACT.t, flight: !!FLIGHT, ...SIMDBG };
window.ready = true;
