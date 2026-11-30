// Standard-Code beim ersten Öffnen: ein kleines 3D-Rennspiel mit three.js.
export const RACER_CODE = `// 🏎️  NEON RACER – ein 3D-Rennspiel in ~250 Zeilen JavaScript
// Steuerung: ← → (oder A/D) lenken · ↑ / Shift = Boost · Leertaste = Neustart
// Auf dem Handy: links/rechts tippen. three.js wird automatisch von npm geladen.

import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";

// ---------- Grundgerüst ----------
document.body.style.cssText = "margin:0;overflow:hidden;background:#05010f;font-family:system-ui,sans-serif";
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.9;
document.body.append(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0x1a0533, 40, 260);
scene.background = new THREE.Color(0x0b0220);
const camera = new THREE.PerspectiveCamera(65, 1, 0.1, 600);

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.7, 0.35, 0.62);
composer.addPass(bloom);

// ---------- Himmel: Synthwave-Sonne mit Streifen ----------
const sun = new THREE.Mesh(
  new THREE.CircleGeometry(58, 64),
  new THREE.ShaderMaterial({
    fog: false,
    transparent: true,
    uniforms: { time: { value: 0 } },
    vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }",
    fragmentShader: \`
      varying vec2 vUv; uniform float time;
      void main(){
        vec3 col = mix(vec3(1.0,0.1,0.55), vec3(1.0,0.85,0.2), vUv.y);
        float band = step(0.5, fract(vUv.y * 14.0 - time * 0.4));
        float cut = vUv.y < 0.55 ? band : 1.0;
        gl_FragColor = vec4(col * 1.05, cut);
      }\`,
  })
);
sun.position.set(0, 46, -330);
scene.add(sun);

// Berge am Horizont als leuchtendes Drahtgitter
for (const side of [-1, 1]) {
  const geo = new THREE.PlaneGeometry(260, 60, 26, 6);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i);
    pos.setZ(i, y > -25 ? Math.abs(Math.sin(x * 0.07) * 18 + Math.sin(x * 0.19) * 9) * ((y + 30) / 60) : 0);
  }
  const hills = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x7c3aed, wireframe: true }));
  hills.rotation.x = -Math.PI / 2;
  hills.position.set(side * 170, 0, -300);
  scene.add(hills);
}

// ---------- Boden: Neon-Gitter + Straße ----------
const grid = new THREE.GridHelper(800, 160, 0xff2bd6, 0x6d28d9);
grid.position.y = -0.02;
scene.add(grid);

const road = new THREE.Mesh(new THREE.PlaneGeometry(14, 800), new THREE.MeshStandardMaterial({ color: 0x0a0618, roughness: 0.4, metalness: 0.6 }));
road.rotation.x = -Math.PI / 2;
scene.add(road);

const neon = (color, intensity = 1.4) => new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: intensity });
for (const x of [-7, 7]) {
  const edge = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.15, 800), neon(0x22d3ee, 1.6));
  edge.position.set(x, 0.08, 0);
  scene.add(edge);
}

// Mittelstreifen und Laternen werden wiederverwendet (wandern nach hinten, dann wieder nach vorn)
const SPAN = 300;
const stripes = [], posts = [];
for (let i = 0; i < 30; i++) {
  for (const x of [-2.33, 2.33]) {
    const s = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.05, 3), neon(0xffffff, 0.9));
    s.position.set(x, 0.04, -i * 10);
    scene.add(s); stripes.push(s);
  }
}
for (let i = 0; i < 16; i++) {
  for (const side of [-1, 1]) {
    const p = new THREE.Group();
    const pole = new THREE.Mesh(new THREE.BoxGeometry(0.3, 7, 0.3), new THREE.MeshStandardMaterial({ color: 0x111122 }));
    pole.position.y = 3.5;
    const lamp = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.25, 0.4), neon(i % 2 ? 0xff2bd6 : 0x22d3ee, 2.2));
    lamp.position.set(-side * 0.8, 7, 0);
    p.add(pole, lamp);
    p.position.set(side * 10, 0, -i * 20);
    scene.add(p); posts.push(p);
  }
}

scene.add(new THREE.HemisphereLight(0x8b5cf6, 0x0b0220, 1.2));
const sunLight = new THREE.DirectionalLight(0xff77cc, 1.5);
sunLight.position.set(0, 20, -40);
scene.add(sunLight);

// ---------- Autos ----------
function makeCar(bodyColor, glowColor) {
  const car = new THREE.Group();
  const paint = new THREE.MeshStandardMaterial({ color: bodyColor, metalness: 0.6, roughness: 0.35, emissive: bodyColor, emissiveIntensity: 0.12 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(2, 0.6, 4.2), paint);
  body.position.y = 0.55;
  const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.55, 2), new THREE.MeshStandardMaterial({ color: 0x0b1020, metalness: 1, roughness: 0.1 }));
  cabin.position.set(0, 1.1, 0.2);
  const tail = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.15, 0.05), neon(0xff1744, 2.5));
  tail.position.set(0, 0.7, 2.11);
  const head = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.12, 0.05), neon(0xffffff, 1.5));
  head.position.set(0, 0.65, -2.11);
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 4.6), new THREE.MeshBasicMaterial({ color: glowColor, transparent: true, opacity: 0.22, depthWrite: false }));
  glow.rotation.x = -Math.PI / 2;
  glow.position.y = 0.06;
  car.add(body, cabin, tail, head, glow);
  for (const [x, z] of [[-1, -1.4], [1, -1.4], [-1, 1.4], [1, 1.4]]) {
    const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.38, 0.3, 16), new THREE.MeshStandardMaterial({ color: 0x050505 }));
    wheel.rotation.z = Math.PI / 2;
    wheel.position.set(x, 0.38, z);
    car.add(wheel);
  }
  scene.add(car);
  return car;
}

const player = makeCar(0xff2bd6, 0xff2bd6);
const LANES = [-4.66, 0, 4.66];
const TRAFFIC_COLORS = [0x22d3ee, 0xfacc15, 0x4ade80, 0xf97316, 0xa78bfa];
const traffic = Array.from({ length: 6 }, (_, i) => {
  const car = makeCar(TRAFFIC_COLORS[i % TRAFFIC_COLORS.length], TRAFFIC_COLORS[i % TRAFFIC_COLORS.length]);
  car.rotation.y = 0;
  return car;
});

// ---------- HUD ----------
const hud = document.createElement("div");
hud.style.cssText = "position:fixed;inset:0;pointer-events:none;color:#fff;text-shadow:0 0 12px #ff2bd6";
hud.innerHTML = \`
  <div style="position:absolute;left:20px;top:16px;font-size:13px;letter-spacing:3px;opacity:.8">NEON RACER</div>
  <div style="position:absolute;left:20px;top:36px;font-size:30px;font-weight:800" id="score">0 m</div>
  <div style="position:absolute;right:24px;bottom:18px;text-align:right">
    <div style="font-size:54px;font-weight:900;font-style:italic;line-height:1" id="speed">0</div>
    <div style="font-size:12px;letter-spacing:4px;opacity:.8">KM/H</div>
    <div style="margin-top:8px;width:160px;height:6px;background:#ffffff22;border-radius:9px;overflow:hidden">
      <div id="boost" style="height:100%;width:100%;background:linear-gradient(90deg,#22d3ee,#ff2bd6)"></div></div>
  </div>
  <div style="position:absolute;right:24px;top:16px;font-size:13px;opacity:.8" id="best"></div>
  <div id="msg" style="position:absolute;inset:0;display:grid;place-content:center;text-align:center;transition:opacity .5s">
    <div style="font-size:clamp(34px,8vw,76px);font-weight:900;font-style:italic;background:linear-gradient(#fde047,#ff2bd6);-webkit-background-clip:text;color:transparent;filter:drop-shadow(0 0 18px #ff2bd6)">NEON RACER</div>
    <div style="font-size:15px;margin-top:8px;opacity:.9">← → lenken · ↑ Boost · Autos ausweichen</div>
  </div>\`;
document.body.append(hud);
const $ = (id) => hud.querySelector("#" + id);
let best = 0;
try { best = +localStorage.getItem("neon-best") || 0; } catch {}

// ---------- Spiel-Logik ----------
const keys = {};
addEventListener("keydown", (e) => { keys[e.key.toLowerCase()] = true; if (e.key.startsWith("Arrow") || e.key === " ") e.preventDefault(); if (e.key === " " && crashed) reset(); });
addEventListener("keyup", (e) => { keys[e.key.toLowerCase()] = false; });
let touchDir = 0;
addEventListener("pointerdown", (e) => { if (crashed) return reset(); touchDir = e.clientX < innerWidth / 2 ? -1 : 1; });
addEventListener("pointerup", () => { touchDir = 0; });

let speed, distance, boost, crashed, shake, introTime;
function reset() {
  speed = 40; distance = 0; boost = 1; crashed = false; shake = 0; introTime = 2.5;
  player.position.set(0, 0, 0);
  player.rotation.set(0, 0, 0);
  traffic.forEach((car, i) => placeCar(car, -60 - i * 35));
  $("msg").style.opacity = 1;
  $("msg").children[1].textContent = "← → lenken · ↑ Boost · Autos ausweichen";
}

function placeCar(car, z) {
  car.position.set(LANES[Math.floor(Math.random() * 3)], 0, z);
  car.userData.speed = 22 + Math.random() * 18;
}

function crash() {
  crashed = true;
  shake = 1;
  const score = Math.floor(distance);
  if (score > best) { best = score; try { localStorage.setItem("neon-best", best); } catch {} }
  $("msg").style.opacity = 1;
  $("msg").children[1].innerHTML = \`💥 Crash nach <b>\${score} m</b> · Leertaste oder tippen für Neustart\`;
  console.log("Crash! Strecke:", score, "m · Rekord:", best, "m");
}

let last = performance.now(), t = 0;
function tick(now = performance.now()) {
  const dt = Math.min((now - last) / 1000, 0.05);
  last = now;
  t += dt;
  sun.material.uniforms.time.value = t;

  if (!crashed) {
    const steer = (keys["arrowleft"] || keys["a"] ? -1 : 0) + (keys["arrowright"] || keys["d"] ? 1 : 0) + touchDir;
    const boosting = (keys["arrowup"] || keys["w"] || keys["shift"]) && boost > 0.05;
    boost = Math.max(0, Math.min(1, boost + (boosting ? -0.5 : 0.12) * dt));
    const target = 60 + distance * 0.03 + (boosting ? 60 : 0);
    speed += (Math.min(target, 220) - speed) * dt * 1.5;
    distance += speed * dt * 0.28;

    player.position.x = THREE.MathUtils.clamp(player.position.x + steer * dt * 14, -5.2, 5.2);
    player.rotation.y += (-steer * 0.25 - player.rotation.y) * dt * 8;
    player.rotation.z += (steer * 0.06 - player.rotation.z) * dt * 8;

    const move = speed * dt * 0.28;
    for (const s of stripes) if ((s.position.z += move) > 10) s.position.z -= SPAN;
    for (const p of posts) if ((p.position.z += move) > 20) p.position.z -= 320;
    grid.position.z = (grid.position.z + move) % 5;

    for (const car of traffic) {
      car.position.z += move - car.userData.speed * dt * 0.28;
      if (car.position.z > 15) placeCar(car, -220 - Math.random() * 80);
      // Kollision (einfache Box-Prüfung)
      if (Math.abs(car.position.x - player.position.x) < 1.9 && Math.abs(car.position.z - player.position.z) < 4) crash();
    }
    if (introTime > 0 && (introTime -= dt) <= 0) $("msg").style.opacity = 0;
  } else {
    speed *= 0.95;
    player.rotation.y += dt * 6 * (speed / 60);
  }

  // Kamera folgt dem Auto, wackelt bei hoher Geschwindigkeit und beim Crash
  shake *= 0.92;
  const wobble = (speed / 220) * 0.06 + shake * 0.6;
  camera.position.set(player.position.x * 0.6 + (Math.random() - 0.5) * wobble, 3.2 + (Math.random() - 0.5) * wobble, 9);
  camera.lookAt(player.position.x * 0.8, 1.2, -12);
  camera.fov = 62 + (speed - 60) * 0.08;
  camera.updateProjectionMatrix();
  bloom.strength = 0.6 + (speed / 220) * 0.35;

  $("speed").textContent = Math.round(speed);
  $("score").textContent = Math.floor(distance) + " m";
  $("boost").style.width = boost * 100 + "%";
  $("best").textContent = best ? "Rekord: " + best + " m" : "";

  composer.render();
  requestAnimationFrame(tick);
}

function resize() {
  renderer.setSize(innerWidth, innerHeight);
  composer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();
reset();
tick();
console.log("🏎️ Neon Racer gestartet – viel Spaß! Ändere Farben, Tempo oder Autos und drück Strg+Enter.");
`;
