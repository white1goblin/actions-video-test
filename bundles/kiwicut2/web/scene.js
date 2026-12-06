import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import * as TL from './timeline.js';

const W = 1080, H = 1920, FPS = TL.FPS;
const OPTS = window.OPTS || {};
const SUB = OPTS.SUB || 4;
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(34, W / H, 0.5, 80);
const pmrem = new THREE.PMREMGenerator(renderer);
function studioEnv() {
  const es = new THREE.Scene();
  es.add(new THREE.Mesh(new THREE.SphereGeometry(20, 32, 16), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.035, 0.03, 0.026), side: THREE.BackSide })));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.22, 0.17, 0.12) })); floor.rotation.x = -Math.PI / 2; floor.position.y = -2; es.add(floor);
  const panel = (w, h, col, pos) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide })); m.position.set(...pos); m.lookAt(0, 0, 0); es.add(m); };
  panel(9, 6, new THREE.Color(5.0, 4.2, 3.3), [-8, 9, 7]);      // warm key softbox
  panel(2.5, 14, new THREE.Color(2.2, 2.4, 2.8), [9, 4, -8]);    // cool strip (rim)
  panel(10, 2, new THREE.Color(1.2, 1.1, 1.0), [0, 12, -6]);     // top strip
  panel(4, 3, new THREE.Color(0.9, 0.7, 0.5), [6, 2, 10]);       // small warm fill
  return pmrem.fromScene(es, 0.02).texture;
}
const envTex = studioEnv();
scene.environment = envTex;

// ---------------- lights ----------------
const KEY_DIR = new THREE.Vector3(-4.5, 8.5, 5.5).normalize();
const KEY_COL = new THREE.Color(1.0, 0.86, 0.70).multiplyScalar(2.4);
const RIM_DIR = new THREE.Vector3(4.5, 4.0, -6.0).normalize();
const RIM_COL = new THREE.Color(0.85, 0.9, 1.0).multiplyScalar(1.5);
const SKY = new THREE.Color(0.26, 0.28, 0.33), GROUND = new THREE.Color(0.13, 0.10, 0.07);
const key = new THREE.DirectionalLight(KEY_COL, 1); key.position.copy(KEY_DIR).multiplyScalar(14); key.target.position.set(0, 0.8, 0);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 3; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.02;
Object.assign(key.shadow.camera, { left: -6.5, right: 6.5, top: 6.5, bottom: -6.5, near: 2, far: 34 });
scene.add(key, key.target);
const rim = new THREE.DirectionalLight(RIM_COL, 1); rim.position.copy(RIM_DIR).multiplyScalar(14); scene.add(rim);
scene.add(new THREE.HemisphereLight(SKY, GROUND, 1.0));

// ---------------- helpers ----------------
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// ---------------- board, table, backdrop ----------------
function woodTexture() {
  const c = document.createElement('canvas'); c.width = 2048; c.height = 1024; const g = c.getContext('2d'); const r = rng(7);
  g.fillStyle = '#d6ad7b'; g.fillRect(0, 0, 2048, 1024);
  // broad tone bands (end-grain-free long boards)
  for (let i = 0; i < 9; i++) { const y = i * 1024 / 9; g.fillStyle = `rgba(${150 + r() * 40 | 0},${95 + r() * 30 | 0},${50 + r() * 20 | 0},${0.06 + r() * 0.1})`; g.fillRect(0, y, 2048, 1024 / 9); g.fillStyle = 'rgba(60,35,15,0.18)'; g.fillRect(0, y, 2048, 2); }
  for (let i = 0; i < 520; i++) {
    const y0 = r() * 1024, amp = 3 + r() * 14, fr = 0.002 + r() * 0.004, ph = r() * 6.28, w = 0.6 + r() * 2.2;
    g.strokeStyle = `rgba(${90 + r() * 50 | 0},${55 + r() * 30 | 0},${25 + r() * 15 | 0},${0.05 + r() * 0.16})`; g.lineWidth = w; g.beginPath();
    for (let x = 0; x <= 2048; x += 16) { const y = y0 + amp * Math.sin(x * fr + ph) + 4 * Math.sin(x * fr * 3.7 + ph * 2); x ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke();
  }
  for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(80,45,20,${r() * 0.07})`; g.fillRect(r() * 2048, r() * 1024, 1 + r() * 7, 1); }
  // knife marks
  for (let i = 0; i < 70; i++) { const x = 500 + r() * 1050, y = 200 + r() * 620, a = r() * 3.14, l = 30 + r() * 160; g.strokeStyle = `rgba(250,230,200,${0.05 + r() * 0.08})`; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const boardTex = woodTexture();
const board = new THREE.Mesh(new RoundedBoxGeometry(8.6, 0.42, 5.8, 4, 0.14), new THREE.MeshStandardMaterial({ map: boardTex, roughness: 0.62, envMapIntensity: 0.25, color: new THREE.Color(0.48,0.44,0.40) }));
board.position.set(0.2, -0.21, 0); board.receiveShadow = true; board.castShadow = true; scene.add(board);
const table = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshLambertMaterial({ color: new THREE.Color(0.02, 0.016, 0.012) }));
table.rotation.x = -Math.PI / 2; table.position.y = -0.42; table.receiveShadow = true; scene.add(table);
const backdrop = new THREE.Mesh(new THREE.SphereGeometry(40, 48, 24), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false,
  vertexShader: `varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `varying vec3 vP;
  void main(){ vec3 d = normalize(vP); float y = d.y;
    vec3 c = mix(vec3(0.016,0.012,0.009), vec3(0.004,0.004,0.006), smoothstep(-0.05, 0.6, y));
    float glow = exp(-pow(atan(d.x,-d.z)*1.4,2.)) * exp(-pow((y-0.08)*4.,2.));
    c += vec3(0.07,0.04,0.018)*glow;
    // soft bokeh lights far behind
    for(int i=0;i<9;i++){ float fi=float(i); vec2 cc = vec2(sin(fi*2.39)*1.1 - 0.2, 0.12 + 0.22*fract(fi*0.618)); float a = atan(d.x,-d.z), r = length(vec2(a,y)-cc);
      c += mix(vec3(0.55,0.32,0.12), vec3(0.4,0.42,0.5), fract(fi*0.37))*0.05*(1.-smoothstep(0.045, 0.06, r)); }
    gl_FragColor = vec4(c,1.); }`
}));
scene.add(backdrop);

// contact occlusion under the fruit (keeps the board dark through the gaps)
const aoMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uF: { value: new THREE.Vector2(1.7, 1.12) } },
  vertexShader: `varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform vec2 uF; varying vec2 vP; void main(){ vec2 q = vP/uF; float d = length(q); float a = 0.72*(1.-smoothstep(0.55, 1.12, d)); gl_FragColor = vec4(0.,0.,0.,a); }` });
const aoPlane = new THREE.Mesh(new THREE.PlaneGeometry(9, 7), aoMat); aoPlane.rotation.x = -Math.PI / 2; aoPlane.position.y = 0.003; aoPlane.renderOrder = 2; scene.add(aoPlane);

// ---------------- knife ----------------
const knife = new THREE.Group(); scene.add(knife);
{
  const L = TL.BLADE.L, Hh = TL.BLADE.H;
  const s = new THREE.Shape(); s.moveTo(0, 0); s.lineTo(L * 0.62, 0); s.quadraticCurveTo(L * 0.92, 0.02, L, Hh * 0.62);
  s.quadraticCurveTo(L * 0.80, Hh * 0.98, L * 0.55, Hh); s.lineTo(0, Hh); s.lineTo(0, 0);
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.02, bevelEnabled: true, bevelThickness: 0.012, bevelSize: 0.03, bevelSegments: 3, curveSegments: 24 });
  g.translate(0, 0, -0.01); g.computeVertexNormals();
  // brushed steel roughness texture
  const c = document.createElement('canvas'); c.width = 1024; c.height = 64; const x = c.getContext('2d'); const r = rng(3);
  x.fillStyle = '#5a5a5a'; x.fillRect(0, 0, 1024, 64); for (let i = 0; i < 900; i++) { const v = 60 + r() * 70 | 0; x.fillStyle = `rgb(${v},${v},${v})`; x.fillRect(r() * 1024, r() * 64, 40 + r() * 300, 1); }
  const rt = new THREE.CanvasTexture(c); rt.wrapS = rt.wrapT = THREE.RepeatWrapping; rt.repeat.set(0.25, 1.5);
  const steel = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.78, 0.79, 0.81), metalness: 1, roughness: 0.26, roughnessMap: rt, envMapIntensity: 1.0, clearcoat: 0.3, clearcoatRoughness: 0.15 });
  const blade = new THREE.Mesh(g, steel); blade.castShadow = true; knife.add(blade);
  // polished edge bevel strip
  const eg = new THREE.Shape(); eg.moveTo(0, 0); eg.lineTo(L * 0.62, 0); eg.quadraticCurveTo(L * 0.92, 0.02, L, Hh * 0.62); eg.lineTo(L * 0.985, Hh * 0.62); eg.quadraticCurveTo(L * 0.9, 0.12, L * 0.62, 0.11); eg.lineTo(0, 0.11);
  const edge = new THREE.Mesh(new THREE.ExtrudeGeometry(eg, { depth: 0.052, bevelEnabled: false, curveSegments: 24 }), new THREE.MeshPhysicalMaterial({ color: 0xf2f4f6, metalness: 1, roughness: 0.12, envMapIntensity: 1.6 }));
  edge.position.z = -0.026; knife.add(edge);
  const wood = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.10, 0.055, 0.035), roughness: 0.38, envMapIntensity: 0.7 });
  const handle = new THREE.Mesh(new RoundedBoxGeometry(2.0, 0.46, 0.26, 4, 0.1), wood); handle.position.set(-1.12, Hh * 0.74, 0); handle.castShadow = true; knife.add(handle);
  const bol = new THREE.Mesh(new RoundedBoxGeometry(0.22, 0.52, 0.2, 3, 0.06), steel); bol.position.set(-0.08, Hh * 0.75, 0); knife.add(bol);
  for (const px of [-0.55, -1.15, -1.75]) { const rv = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.28, 16), steel); rv.rotation.x = Math.PI / 2; rv.position.set(px, Hh * 0.74, 0); knife.add(rv); }
}
knife.matrixAutoUpdate = false;
function setKnife(pose) {
  const dl = new THREE.Vector3(...pose.dl).normalize(), du0 = new THREE.Vector3(...pose.du);
  const dz = new THREE.Vector3().crossVectors(dl, du0).normalize(); const du = new THREE.Vector3().crossVectors(dz, dl);
  knife.matrix.makeBasis(dl, du, dz).setPosition(pose.p[0], pose.p[1], pose.p[2]); knife.matrixWorldNeedsUpdate = true;
}

// ---------------- kiwi shaders ----------------
const COMMON = /* glsl */`
#include <packing>
uniform vec3 uR; uniform vec3 uKC;
uniform vec3 uLightDir, uLightCol, uRimDir, uRimCol, uSky, uGround;
uniform sampler2D uShadowMap; uniform mat4 uShadowMatrix; uniform float uShadowOn;
uniform mat4 projectionMatrix;
float h13(vec3 p){ p = fract(p*0.1031); p += dot(p, p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float vnoise(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ return 0.5*vnoise(p)+0.25*vnoise(p*2.03+7.1)+0.125*vnoise(p*4.07+3.3); }
vec3 srgb(float r,float g,float b){ return pow(vec3(r,g,b), vec3(2.2)); }
vec2 isectBox(vec3 ro, vec3 ird, vec3 lo, vec3 hi, out int ax){ vec3 t0=(lo-ro)*ird, t1=(hi-ro)*ird; vec3 a=min(t0,t1), b=max(t0,t1);
  float tn=max(max(a.x,a.y),a.z), tf=min(min(b.x,b.y),b.z); ax = (a.x>=a.y && a.x>=a.z) ? 0 : (a.y>=a.z ? 1 : 2); return vec2(tn,tf); }
vec2 isectEll(vec3 ro, vec3 rd, vec3 r){ vec3 o=ro/r, d=rd/r; float A=dot(d,d), B=dot(o,d), C=dot(o,o)-1.; float h=B*B-A*C; if(h<0.) return vec2(1e9,-1e9); h=sqrt(h); return vec2((-B-h)/A,(-B+h)/A); }
vec3 safeInv(vec3 d){ return 1./ (abs(d)+1e-6) * sign(d + 1e-9); }
float fragDepth(vec3 wp){ vec4 c = projectionMatrix*viewMatrix*vec4(wp,1.); return clamp((c.z/c.w)*0.5+0.5, 0., 1.); }

// kiwi material at original object coords p. mat = (roughness, skin, seed)
vec3 kiwiCol(vec3 p, out vec3 mat){
  vec3 R = uR; float e = length(p/R);
  if (e > 0.972){ float fz = fbm(p*38.); float fz2 = vnoise(p*9.);
    mat = vec3(0.92, 1., 0.);
    vec3 c = mix(srgb(0.24,0.18,0.10), srgb(0.41,0.33,0.20), fz) * (0.75+0.45*fz2) * (0.8+0.4*vnoise(p*95.));
    c = mix(c, srgb(0.42,0.45,0.18), smoothstep(0.985,0.972,e)*0.6); // thin green under-skin on cut rim
    return c; }
  float u = clamp(p.x/R.x, -0.995, 0.995), rho = sqrt(1.-u*u);
  vec2 q = vec2(p.y/R.y, p.z/R.z)/rho; float r = length(q); float th = atan(q.y, q.x);
  float n1 = fbm(p*6.);
  float coreR = 0.2*(1.-0.3*u*u);
  float ray = pow(0.5+0.5*cos(6.2832*(th*(32./6.2832) + 0.55*fbm(vec3(th*2.5, r*3., p.x*4.)))), 8.);
  vec3 gIn = srgb(0.62,0.80,0.24), gOut = srgb(0.33,0.58,0.09);
  vec3 col = mix(gIn, gOut, smoothstep(0.34, 0.92, r));
  col = mix(col, srgb(0.24,0.50,0.07), smoothstep(0.86, 0.97, e));
  col *= 0.86 + 0.28*n1; col = mix(col, col*vec3(1.05,1.0,0.8), 0.5*vnoise(p*22.));
  float rz = smoothstep(coreR, coreR+0.06, r)*(1.-smoothstep(0.30, 0.62, r));
  col = mix(col, srgb(0.88,0.92,0.58), ray*rz*0.8);
  col = mix(col, srgb(0.72,0.88,0.34), 0.22*ray*smoothstep(0.4, 0.9, r));
  float cw = vnoise(vec3(th*3., p.x*3., 1.7))-0.5;
  float core = 1.-smoothstep(coreR-0.025, coreR+0.02, r*(1.+0.25*cw));
  col = mix(col, mix(srgb(0.93,0.91,0.66), srgb(0.97,0.95,0.80), fbm(p*14.))*(0.94+0.08*fbm(p*30.)), core);
  float seed = 0.;
  for (int j=0;j<3;j++){ float fj=float(j); float N = 30.+9.*fj; float r0 = 0.245+0.065*fj;
    float a = th/6.2832*N + 0.37*fj; float k = floor(a); float f = fract(a)-0.5;
    float xb = floor(p.x/0.07 + 0.33*fj); vec3 hs = vec3(k, xb, fj+1.);
    if (h13(hs*1.7+3.1) < 0.9){
      float rj = r0 + (h13(hs+5.3)-0.5)*0.05; float xc = (xb + 0.5 - 0.33*fj + (h13(hs+9.1)-0.5)*0.3)*0.07;
      float ff = f + (h13(hs+2.2)-0.5)*0.35;
      float dr = (r-rj)/0.048, dt = (ff*6.2832*r/N)/0.016, dx = (p.x-xc)/0.04;
      seed = max(seed, 1.-smoothstep(0.7, 1.0, dr*dr+dt*dt+dx*dx)); } }
  col = mix(col, srgb(0.045,0.035,0.025), seed);
  mat = vec3(mix(0.34, 0.18, seed), 0., seed);
  return col;
}
const vec2 PD[12] = vec2[12](vec2(-.326,-.406),vec2(-.840,-.074),vec2(-.696,.457),vec2(-.203,.621),vec2(.962,-.195),vec2(.473,-.480),vec2(.519,.767),vec2(.185,-.893),vec2(.507,.064),vec2(.896,.412),vec2(-.322,-.933),vec2(-.792,-.598));
float shadowF(vec3 wp, vec3 n){
  if (uShadowOn < 0.5) return 1.;
  vec4 sc = uShadowMatrix*vec4(wp + n*0.025, 1.); vec3 c = sc.xyz/sc.w;
  if (c.x<0.||c.x>1.||c.y<0.||c.y>1.||c.z>1.) return 1.;
  float s = 0.; for (int i=0;i<12;i++){ float d = unpackRGBAToDepth(texture2D(uShadowMap, c.xy + PD[i]*(2.2/2048.))); s += step(c.z - 0.0012, d); }
  return s/12.;
}
vec3 shade(vec3 wp, vec3 n, vec3 V, vec3 alb, vec3 mat, float ao){
  float rough = mat.x, skin = mat.y;
  float sh = shadowF(wp, n);
  vec3 L = uLightDir; float ndl = dot(n, L); float wrap = mix(0.5, 0.12, skin);
  float diff = max(0., (ndl+wrap)/(1.+wrap));
  vec3 col = alb*uLightCol*diff*mix(0.3, 1., sh);
  col += alb*mix(uGround, uSky, 0.5+0.5*n.y)*ao*1.1;
  col += alb*uRimCol*max(0., dot(n, uRimDir))*0.7*ao;
  // flesh translucency (light scattering through thin pieces)
  col += (1.-skin)*alb*vec3(1.,0.95,0.6)*0.10*ao;
  float nv = max(dot(n,V), 1e-3), a = rough*rough;
  for (int k=0;k<2;k++){ vec3 Ld = k==0 ? L : uRimDir; vec3 Lc = k==0 ? uLightCol*sh : uRimCol*0.8;
    vec3 Hh = normalize(Ld+V); float nh = max(dot(n,Hh),0.), nl = max(dot(n,Ld),0.);
    float D = a*a/(3.14159*pow(nh*nh*(a*a-1.)+1., 2.)); float F = 0.04+0.96*pow(1.-max(dot(Hh,V),0.),5.);
    col += Lc*D*F*nl*0.25*(1.-0.6*skin); }
  vec3 Rv = reflect(-V, n); vec3 env = mix(uGround*0.5, uSky*1.6, smoothstep(-0.2, 0.7, Rv.y));
  float Fr = 0.04+0.96*pow(1.-nv, 5.); col += env*Fr*(1.-rough)*ao*0.9;
  col += skin*srgb(0.62,0.52,0.40)*pow(1.-nv, 2.5)*0.22*(0.4+0.6*sh);   // fuzz sheen
  return col;
}
vec3 bumpN(vec3 n, vec3 p, float amt, float fr){ vec3 g = vec3(vnoise(p*fr), vnoise(p*fr+19.1), vnoise(p*fr+37.7)) - 0.5; return normalize(n + amt*(g - n*dot(g,n))); }
void rayFor(vec3 wPos, out vec3 ro, out vec3 rd){
#ifdef DEPTHPASS
  rd = -normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])); ro = wPos - rd*40.;
#else
  ro = cameraPosition; rd = normalize(wPos - cameraPosition);
#endif
}
`;

const uniforms = {
  uR: { value: new THREE.Vector3(...TL.R) }, uKC: { value: new THREE.Vector3(0, TL.R[1], 0) },
  uLightDir: { value: KEY_DIR }, uLightCol: { value: new THREE.Vector3(KEY_COL.r, KEY_COL.g, KEY_COL.b) },
  uRimDir: { value: RIM_DIR }, uRimCol: { value: new THREE.Vector3(RIM_COL.r, RIM_COL.g, RIM_COL.b) },
  uSky: { value: new THREE.Vector3(SKY.r, SKY.g, SKY.b) }, uGround: { value: new THREE.Vector3(GROUND.r, GROUND.g, GROUND.b) },
  uShadowMap: { value: null }, uShadowMatrix: { value: key.shadow.matrix }, uShadowOn: { value: 0 },
  // stage B
  uN: { value: new THREE.Vector3(1, 1, 1) }, uS: { value: new THREE.Vector3() }, uRs: { value: new THREE.Vector3(...TL.R) },
  uOrigin: { value: new THREE.Vector3() }, uVox: { value: 0 }, uMush: { value: 0 }, uMorph: { value: 0 },
};

// ---- stage A: instanced cell impostors ----
const MAXI = 4000;
const geoA = new THREE.InstancedBufferGeometry(); { const b = new THREE.BoxGeometry(1, 1, 1); geoA.index = b.index; geoA.setAttribute('position', b.getAttribute('position')); }
const attr = {}; for (const n of ['aMin', 'aMax', 'aOff', 'aGLo', 'aGHi']) { attr[n] = new THREE.InstancedBufferAttribute(new Float32Array(MAXI * 3), 3); attr[n].setUsage(THREE.DynamicDrawUsage); geoA.setAttribute(n, attr[n]); }
geoA.instanceCount = 1;
const vsA = `attribute vec3 aMin, aMax, aOff, aGLo, aGHi; flat varying vec3 vMin, vMax, vOff, vGLo, vGHi; varying vec3 vW; uniform vec3 uR; uniform vec3 uKC;
void main(){ vec3 lo = max(aMin, -uR*1.002), hi = min(aMax, uR*1.002); vec3 pl = mix(lo, hi, position+0.5);
  vMin=aMin; vMax=aMax; vOff=aOff; vGLo=aGLo; vGHi=aGHi; vec3 w = pl + aOff + uKC; vW = w; gl_Position = projectionMatrix*viewMatrix*vec4(w,1.); }`;
const fsA = COMMON + `flat varying vec3 vMin, vMax, vOff, vGLo, vGHi; varying vec3 vW;
void main(){
  vec3 roW, rd; rayFor(vW, roW, rd); vec3 ro = roW - vOff - uKC; vec3 ird = safeInv(rd);
  int ax; vec2 tb = isectBox(ro, ird, vMin, vMax, ax); vec2 te = isectEll(ro, rd, uR);
  float t0 = max(tb.x, te.x), t1 = min(tb.y, te.y); if (t0 > t1 || t1 < 0.) discard;
  vec3 p = ro + rd*t0; vec3 wp = p + vOff + uKC; float fd = fragDepth(wp); gl_FragDepth = fd;
#ifdef DEPTHPASS
  gl_FragColor = packDepthToRGBA(fd);
#else
  bool skin = te.x >= tb.x; vec3 n = vec3(0.); float ao = 1.;
  vec3 mat; vec3 alb = kiwiCol(p, mat);
  if (skin){ n = normalize(p/(uR*uR)); n = bumpN(n, p, 0.35, 34.); mat.y = 1.; }
  else { n[ax] = -sign(rd[ax]); float side = n[ax]; float g = side > 0. ? vGHi[ax] : vGLo[ax];
    float dep = (1.-length(p/uR))*1.15; ao = mix(0.22, 1., clamp(g/(g + 0.55*dep + 1e-4), 0., 1.));
    n = bumpN(n, p, 0.06 + 0.25*mat.z, 60.); }
  gl_FragColor = vec4(shade(wp, n, -rd, alb, mat, ao), 1.);
#endif
}`;
const matA = new THREE.ShaderMaterial({ uniforms, vertexShader: vsA, fragmentShader: fsA });
const depA = new THREE.ShaderMaterial({ uniforms, vertexShader: vsA, fragmentShader: fsA, defines: { DEPTHPASS: 1 } });
const meshA = new THREE.Mesh(geoA, matA); meshA.customDepthMaterial = depA; meshA.frustumCulled = false; meshA.castShadow = true; scene.add(meshA);

// ---- stage B: one box, DDA through the uniform grid of separated cells ----
const vsB = `varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }`;
const fsB = COMMON + `uniform vec3 uN, uS, uRs, uOrigin; uniform float uVox, uMush; varying vec3 vW;
uniform float uMorph;
bool solidVox(vec3 ci, vec3 c){
  vec3 cs = -uRs + (ci+0.5)*c; float yy = (cs.y+uRs.y)/(2.*uRs.y);
  float rad2 = dot((cs.xz/uRs.xz),(cs.xz/uRs.xz));
  float lump = 1. + 0.22*(vnoise(cs*vec3(2.2,1.,2.2))-0.5) + 0.10*(vnoise(cs*7.)-0.5);
  float fe = dot(cs/uRs, cs/uRs) - 1.;
  float fd = rad2 - (1. - pow(max(yy,0.), 1.5))*lump;
  return mix(fe, fd, uMorph) < 0.;
}
void main(){
  vec3 roW, rd; rayFor(vW, roW, rd); vec3 ird = safeInv(rd);
  vec3 c = 2.*uRs/uN; vec3 g = vec3(uN.x>1.5 ? uS.x/(uN.x-1.) : 0., uN.y>1.5 ? uS.y/(uN.y-1.) : 0., uN.z>1.5 ? uS.z/(uN.z-1.) : 0.);
  vec3 P = c + g; vec3 ext = uN*P - g; vec3 ro = roW - uOrigin;
  int ax; vec2 tb = isectBox(ro, ird, vec3(0.), ext, ax);
  float tS = max(tb.x, 0.), tE = tb.y;
  if (uVox < 0.5){ vec2 tl = isectEll(ro - ext*0.5, rd, ext*0.5 + 1.5*P); tS = max(tS, tl.x); tE = min(tE, tl.y); }
  if (tS > tE) discard;
  vec3 pos = ro + rd*(tS + 1e-4); vec3 ci = clamp(floor(pos/P), vec3(0.), uN-1.); vec3 st = sign(rd);
  bool hit = false; float tH = 0.; vec3 n = vec3(0.); bool skin = false; vec3 hci = ci; vec3 hlo, hhi;
  for (int k=0; k<420; k++){
    vec3 lo = ci*P, hi = lo + c;
    if (uVox > 0.5){
      if (solidVox(ci, c)){ vec3 hh = vec3(h13(ci+1.3), h13(ci+7.7), h13(ci+3.1));
        lo += c*0.10*hh; hi = lo + c*(0.82 + 0.08*hh.zxy);
        int a2; vec2 tc = isectBox(ro, ird, lo, hi, a2);
        if (tc.x <= tc.y && tc.y > 0.){ hit = true; tH = tc.x; n[a2] = -st[a2]; hci = ci; hlo = lo; hhi = hi; break; } }
    } else {
      vec3 sh = -ci*g - uRs; int a2; vec2 tc = isectBox(ro, ird, lo, hi, a2); vec2 te = isectEll(ro + sh, rd, uRs);
      float a = max(tc.x, te.x), b = min(tc.y, te.y);
      if (a <= b && b > 0.){ hit = true; tH = a; hci = ci; hlo = lo; hhi = hi;
        if (te.x >= tc.x){ skin = true; vec3 q = ro + sh + rd*a; n = normalize(q/(uRs*uRs)); } else { n[a2] = -st[a2]; }
        break; }
    }
    vec3 nb = (ci + max(st, 0.))*P; vec3 tm = (nb - ro)*ird; float tn;
    if (tm.x < tm.y && tm.x < tm.z){ ci.x += st.x; tn = tm.x; } else if (tm.y < tm.z){ ci.y += st.y; tn = tm.y; } else { ci.z += st.z; tn = tm.z; }
    if (tn > tE || ci.x < 0. || ci.y < 0. || ci.z < 0. || ci.x >= uN.x || ci.y >= uN.y || ci.z >= uN.z) break;
  }
  if (!hit) discard;
  vec3 hp = ro + rd*tH; vec3 wp = hp + uOrigin; float fd = fragDepth(wp); gl_FragDepth = fd;
#ifdef DEPTHPASS
  gl_FragColor = packDepthToRGBA(fd);
#else
  vec3 q = hp - hci*g - uRs;            // shape coords
  vec3 pO = q*uR/uRs;                   // back to original kiwi coords
  vec3 hh = vec3(h13(hci*1.1+0.3), h13(hci*1.3+5.1), h13(hci*0.7+9.9));
  if (uMush > 0.){ pO = mix(pO, pO + (hh-0.5)*vec3(1.3,0.9,1.0), uMush); pO *= min(1., 0.95/length(pO/uR)); }
  vec3 mat; vec3 alb = kiwiCol(pO, mat); float ao = 1.;
  if (skin){ n = bumpN(n, pO, 0.35, 34.); mat.y = 1.; }
  else {
    int a3 = abs(n.x) > 0.5 ? 0 : (abs(n.y) > 0.5 ? 1 : 2);
    float edge = 1.;
    if (uVox < 0.5){ float side = n[a3]; bool nb = side > 0. ? hci[a3] < uN[a3]-1. : hci[a3] > 0.; float gg = nb ? g[a3] : 9.;
      float dep = (1.-length(pO/uR))*1.15; ao = mix(0.22, 1., clamp(gg/(gg + 0.55*dep + 1e-4), 0., 1.)); }
    else { float yy = (q.y+uRs.y)/(2.*uRs.y); ao = mix(0.45, 1., smoothstep(0.0, 0.6, yy)) * (n.y < -0.5 ? 0.4 : 1.);
      vec3 lq = (hp - hlo)/(hhi - hlo); vec3 dd = min(lq, 1.-lq); dd[a3] = 1.; edge = mix(0.72, 1., smoothstep(0.0, 0.16, min(dd.x, min(dd.y, dd.z))));
      vec3 pS = (hlo + hhi)*0.5 - hci*g - uRs; float eS = length(pS/uRs);
      if (!solidVox(hci + n, c) && hh.z > uMush*1.15){ alb = kiwiCol(normalize(pO/uR)*uR*0.995, mat); mat.y = 1.; }
      if (hh.x < 0.05*uMush){ alb = srgb(0.40,0.27,0.13); mat = vec3(0.9, 1., 0.); }
      alb = mix(alb, alb*vec3(0.50,0.46,0.32)*(0.75+0.5*vnoise(hci*0.35)), uMush);
      alb *= mix(1., 0.85 + 0.3*hh.y, uMush); mat.x = mix(mat.x, 0.16, uMush*(1.-mat.y)); }
    alb *= edge;
    n = bumpN(n, pO, 0.06 + 0.25*mat.z, 60.);
  }
  gl_FragColor = vec4(shade(wp, n, -rd, alb, mat, ao), 1.);
#endif
}`;
const matB = new THREE.ShaderMaterial({ uniforms, vertexShader: vsB, fragmentShader: fsB });
const depB = new THREE.ShaderMaterial({ uniforms, vertexShader: vsB, fragmentShader: fsB, defines: { DEPTHPASS: 1 } });
const meshB = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1).translate(0.5, 0.5, 0.5), matB); meshB.customDepthMaterial = depB; meshB.castShadow = true; meshB.frustumCulled = false; scene.add(meshB);

// ---------------- state ----------------
const evA = TL.EV.filter(e => e.kind === 'A');
function applyStageA(t) {
  const planes = [[], [], []];
  for (let i = 0; i < TL.EV.length; i++) { const e = TL.EV[i]; if (e.kind !== 'A') continue; const tc = e.t - 0.3 * TL.descDur(i); if (t >= tc) planes[e.axis].push({ pos: e.pos, g: TL.gapA(e.axis, e.k, tc, t) }); }
  const bounds = [], offs = [], gl = [], gh = [];
  for (let a = 0; a < 3; a++) {
    const ps = planes[a].sort((x, y) => x.pos - y.pos); const b = [-TL.R[a] * 1.01, ...ps.map(p => p.pos), TL.R[a] * 1.01];
    let acc = 0; const o = [0]; for (const p of ps) { acc += p.g; o.push(acc); } const tot = acc;
    bounds.push(b); offs.push(o.map(v => a === 1 ? v : v - tot / 2));
    gl.push([9, ...ps.map(p => p.g)]); gh.push([...ps.map(p => p.g), 9]);
  }
  const rv = TL.revealAt(t); let n = 0; const R = TL.R;
  for (let i = 0; i < bounds[0].length - 1; i++) for (let j = 0; j < bounds[1].length - 1; j++) for (let k = 0; k < bounds[2].length - 1; k++) {
    const lo = [bounds[0][i], bounds[1][j], bounds[2][k]], hi = [bounds[0][i + 1], bounds[1][j + 1], bounds[2][k + 1]];
    const cp = [0, 1, 2].map(a => Math.min(Math.max(0, lo[a]), hi[a]) / R[a]); if (Math.hypot(...cp) > 1) continue;
    if (n >= MAXI) break;
    attr.aMin.setXYZ(n, ...lo); attr.aMax.setXYZ(n, ...hi); const side = (lo[0] + hi[0]) > 0 ? 1 : -1; attr.aOff.setXYZ(n, offs[0][i] + rv * (side > 0 ? 0.15 : -0.35), offs[1][j], offs[2][k] + rv * (side > 0 ? 0.55 : -0.75));
    attr.aGLo.setXYZ(n, gl[0][i], gl[1][j], gl[2][k]); attr.aGHi.setXYZ(n, gh[0][i], gh[1][j], gh[2][k]); n++;
  }
  for (const a of Object.values(attr)) { a.needsUpdate = true; a.clearUpdateRanges?.(); }
  geoA.instanceCount = n; meshA.visible = true; meshB.visible = false;
  aoMat.uniforms.uF.value.set(TL.R[0] + (offs[0][offs[0].length - 1] - offs[0][0]) / 2 + rv * 0.5, TL.R[2] + (offs[2][offs[2].length - 1] - offs[2][0]) / 2 + rv * 0.6);
  return { gx: planes[0].find(p => Math.abs(p.pos) < 1e-6)?.g || 0 };
}
function applyStageB(t) {
  const s = TL.stageB(t); const n = s.n;
  const c = s.Rs.map((r, a) => 2 * r / n[a]); const g = s.S.map((v, a) => n[a] > 1 ? v / (n[a] - 1) : 0);
  const ext = [0, 1, 2].map(a => n[a] * (c[a] + g[a]) - g[a]);
  uniforms.uN.value.set(...n); uniforms.uS.value.set(...s.S); uniforms.uRs.value.set(...s.Rs);
  uniforms.uOrigin.value.set(-ext[0] / 2, 0, -ext[2] / 2); uniforms.uVox.value = s.vox; uniforms.uMush.value = s.mush; uniforms.uMorph.value = s.morph;
  meshB.scale.set(ext[0] + 0.02, ext[1] + 0.02, ext[2] + 0.02); meshB.position.set(-ext[0] / 2 - 0.01, -0.01, -ext[2] / 2 - 0.01);
  meshA.visible = false; meshB.visible = true;
  aoMat.uniforms.uF.value.set(ext[0] / 2 * (s.vox ? 1.05 : 1), ext[2] / 2 * (s.vox ? 1.05 : 1));
}
function applyTime(t, opt = {}) {
  t = ((t % TL.T) + TL.T) % TL.T;
  const st = t < TL.T_STAGE_B ? applyStageA(t) : (applyStageB(t), {});
  setKnife(opt.knife || TL.knifeAt(t));
  const cam = opt.cam || TL.camAt(t); const [az, el, dist, tx, ty, tz] = cam;
  const A = az * Math.PI / 180, E = el * Math.PI / 180;
  const sh = TL.shakeAt(t); const sx = sh * Math.sin(t * 91.7) , sy = sh * Math.sin(t * 77.3 + 1.3);
  camera.position.set(tx + dist * Math.cos(E) * Math.sin(A), ty + dist * Math.sin(E), tz + dist * Math.cos(E) * Math.cos(A));
  camera.lookAt(tx + sx, ty + sy, tz); camera.updateMatrixWorld();
  return { t, ...st, dist };
}

// ---------------- post: accumulate + DOF + grade ----------------
const rtScene = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthTexture: new THREE.DepthTexture(W, H, THREE.FloatType) });
const rtAcc = new THREE.WebGLRenderTarget(W, H, { type: THREE.FloatType });
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); const quadScene = new THREE.Scene();
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); quadScene.add(quad);
const accMat = new THREE.ShaderMaterial({ uniforms: { tC: { value: null }, uW: { value: 1 } }, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation,
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`,
  fragmentShader: `uniform sampler2D tC; uniform float uW; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tC, vUv).rgb*uW, uW); }` });
const finMat = new THREE.ShaderMaterial({ uniforms: { tC: { value: rtAcc.texture }, tD: { value: rtScene.depthTexture }, uNear: { value: 0.5 }, uFar: { value: 80 }, uFocus: { value: 12 }, uAp: { value: 26 }, uRes: { value: new THREE.Vector2(W, H) }, uSeed: { value: 0 }, uFlash: { value: 0 }, uExp: { value: 1 } },
  depthTest: false, depthWrite: false,
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`,
  fragmentShader: `uniform sampler2D tC, tD; uniform float uNear, uFar, uFocus, uAp, uSeed, uFlash, uExp; uniform vec2 uRes; varying vec2 vUv;
  float lin(float d){ float z = d*2.-1.; return 2.*uNear*uFar/(uFar+uNear - z*(uFar-uNear)); }
  float coc(vec2 uv){ float z = lin(texture2D(tD, uv).r); return min(uAp*abs(1. - uFocus/z), 16.); }
  vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0., 1.); }
  float hsh(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uSeed)*43758.5453); }
  void main(){
    float c0 = coc(vUv); vec3 acc = texture2D(tC, vUv).rgb; float wsum = 1.;
    if (c0 > 0.6){
      for (int i=1;i<36;i++){ float fi = float(i); float r = sqrt(fi/36.)*c0; float a = fi*2.39996;
        vec2 o = vec2(cos(a), sin(a))*r; vec2 uv = vUv + o/uRes; float cs = coc(uv);
        float w = smoothstep(r-1.5, r+0.5, cs); acc += texture2D(tC, uv).rgb*w; wsum += w; }
    }
    vec3 col = acc/wsum*uExp;
    col = aces(col*1.05);
    col = pow(col, vec3(1./2.2));
    vec2 q = vUv - 0.5; col *= 1. - 0.55*dot(q*vec2(1.2,0.85), q*vec2(1.2,0.85));
    col += (hsh(vUv*uRes) - 0.5)*0.018;
    col = mix(col, vec3(1.), uFlash);
    gl_FragColor = vec4(col, 1.); }` });

// ---------------- overlay (counter + label) ----------------
const oc = document.getElementById('o'); const og = oc.getContext('2d');
const font = new FontFace('MB', 'url(./Montserrat-Black.ttf)'); await font.load(); document.fonts.add(font);
const fmt = n => n.toLocaleString('en-US');
function outlined(txt, x, y, size, fill, opts = {}) {
  og.save(); og.font = `${size}px MB`; og.textAlign = opts.align || 'center'; og.textBaseline = 'alphabetic'; og.lineJoin = 'round'; og.miterLimit = 2;
  if (opts.ls) og.letterSpacing = opts.ls + 'px';
  og.shadowColor = opts.glow || 'rgba(0,0,0,0.75)'; og.shadowBlur = size * 0.35; og.strokeStyle = 'rgba(0,0,0,0.92)'; og.lineWidth = size * 0.16; og.strokeText(txt, x, y);
  og.shadowBlur = 0; og.strokeText(txt, x, y); og.fillStyle = fill; og.fillText(txt, x, y); og.restore();
}
function drawOverlay(t, st) {
  og.clearRect(0, 0, W, H);
  if (OPTS.NOLABEL) return;
  const cnt = TL.counterAt(t); const mega = t >= TL.T_MEGA && t < TL.T_REW0;
  const pop = 1 + 0.10 * Math.exp(-cnt.since * 10) + (mega ? 0.18 * Math.exp(-(t - TL.T_MEGA) * 4) : 0);
  og.save(); og.translate(W / 2, 330); og.scale(pop, pop);
  const ps = fmt(cnt.pieces); const size = ps.length > 7 ? 150 : 170;
  outlined(ps, 0, 0, size, '#ffffff', { glow: mega ? 'rgba(160,255,80,0.95)' : 'rgba(0,0,0,0.8)' });
  outlined(cnt.pieces === 1 ? 'PIECE' : 'PIECES', 0, 96, 84, '#FFD21F', { ls: 6, glow: 'rgba(255,190,0,0.55)' });
  og.restore();
  outlined(`${fmt(cnt.cuts)} ${cnt.cuts === 1 ? 'CUT' : 'CUTS'}`, W / 2, 152, 58, '#FFD21F', { ls: 4, glow: 'rgba(0,0,0,0.8)' });
  // seed label during the reveal
  const a = Math.min(1, Math.max(0, (t - 1.35) / 0.18)) * (1 - Math.min(1, Math.max(0, (t - 3.15) / 0.25)));
  if (a > 0 && st.gx !== undefined) {
    const p = new THREE.Vector3(st.gx / 2 + 0.002, TL.R[1] + 0.30 * TL.R[1], 0.12).project(camera);
    const sx = (p.x * 0.5 + 0.5) * W, sy = (-p.y * 0.5 + 0.5) * H;
    const lx = sx - 30, ly = sy - 250; const sc = 0.7 + 0.3 * Math.min(1, (t - 1.35) / 0.18) + 0.06 * Math.exp(-(t - 1.5) * 8) * (t > 1.5);
    og.save(); og.globalAlpha = a;
    og.strokeStyle = 'rgba(0,0,0,0.85)'; og.lineWidth = 9; og.lineCap = 'round'; og.beginPath(); og.moveTo(lx, ly + 18); og.lineTo(sx, sy - 10); og.stroke();
    og.strokeStyle = '#ffffff'; og.lineWidth = 4; og.shadowColor = 'rgba(255,255,255,0.8)'; og.shadowBlur = 10; og.stroke(); og.shadowBlur = 0;
    og.fillStyle = '#fff'; og.beginPath(); og.arc(sx, sy - 6, 9, 0, 6.283); og.fill(); og.strokeStyle = 'rgba(0,0,0,0.85)'; og.lineWidth = 3; og.stroke();
    og.translate(lx, ly); og.scale(sc, sc); outlined('SEEDS: ~1,500', 0, 0, 74, '#ffffff', { glow: 'rgba(130,255,60,0.9)' });
    og.restore();
  }
}

// ---------------- render ----------------
renderer.setRenderTarget(rtScene); renderer.render(scene, camera); // warm-up (creates shadow map)
uniforms.uShadowMap.value = key.shadow.map.texture; uniforms.uShadowOn.value = 1;
let lastSt = {};
window.renderAt = (f, opt = {}) => {
  opt = Object.assign({}, OPTS.CAM ? { cam: OPTS.CAM } : {}, opt);
  const t = f / FPS; const n = opt.sub || ((t > 11.6 && t < TL.T_MEGA + 0.35) ? Math.max(SUB, 6) : SUB); const shutter = 0.5 / FPS;
  renderer.setRenderTarget(rtAcc); renderer.setClearColor(0x000000, 0); renderer.clear();
  const order = []; for (let j = 0; j < n; j++) order.push(j); if (n > 1) { const mid = Math.floor(n / 2); order.splice(order.indexOf(mid), 1); order.push(mid); }
  const jr = rng(f * 13 + 5);
  for (const j of order) {
    const tj = t + (n > 1 ? (j / (n - 1) - 0.5) * shutter : 0);
    const st = applyTime(tj, opt);
    // sub-pixel AA jitter
    const jx = (jr() - 0.5) * 0.9, jy = (jr() - 0.5) * 0.9; camera.setViewOffset(W, H, jx, jy, W, H); camera.updateProjectionMatrix();
    uniforms.uShadowMap.value = key.shadow.map.texture;
    renderer.setRenderTarget(rtScene); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(scene, camera);
    accMat.uniforms.tC.value = rtScene.texture; accMat.uniforms.uW.value = 1 / n; quad.material = accMat;
    renderer.setRenderTarget(rtAcc); renderer.autoClear = false; renderer.render(quadScene, quadCam); renderer.autoClear = true;
    if (j === order[order.length - 1]) lastSt = st;
  }
  camera.clearViewOffset();
  const st = applyTime(t, opt);
  finMat.uniforms.uFocus.value = camera.position.distanceTo(new THREE.Vector3(0, 1.0, 0)) - 0.3;
  finMat.uniforms.uSeed.value = f * 0.731;
  const dm = t - TL.T_MEGA; finMat.uniforms.uFlash.value = dm >= 0 && dm < 0.25 ? 0.35 * Math.exp(-dm * 18) : 0;
  quad.material = finMat; renderer.setRenderTarget(null); renderer.render(quadScene, quadCam);
  drawOverlay(t, st);
};
window.TL = TL;
window.ready = true;
