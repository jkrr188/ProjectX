// 🌌 GALAXIE – 100.000 Sterne, jeder einzelne berechnet und auf der Grafikkarte animiert
// Maus ziehen = drehen · Mausrad = zoomen · Leertaste = neue Galaxie · three.js kommt automatisch von npm

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";

document.body.style.cssText = "margin:0;overflow:hidden;background:#000;font-family:system-ui,sans-serif";
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
document.body.append(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 1000);
camera.position.set(0, 9, 14);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.35;
controls.minDistance = 3;
controls.maxDistance = 60;

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 1.2, 0.6, 0.0);
composer.addPass(bloom);

// ---------- Shader: runde, weiche Sterne, innen schneller als außen ----------
const starMaterial = new THREE.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  blending: THREE.AdditiveBlending,
  uniforms: { uTime: { value: 0 }, uSize: { value: 30 * renderer.getPixelRatio() } },
  vertexShader: `
    uniform float uTime; uniform float uSize;
    attribute float aScale; attribute vec3 aRandom;
    varying vec3 vColor;
    void main() {
      vec4 p = modelMatrix * vec4(position, 1.0);
      float r = length(p.xz);
      float angle = atan(p.x, p.z) + (1.0 / (r + 0.6)) * uTime * 0.6;   // differentielle Rotation
      p.x = cos(angle) * r; p.z = sin(angle) * r;
      p.xyz += aRandom;
      vec4 mv = viewMatrix * p;
      gl_Position = projectionMatrix * mv;
      gl_PointSize = uSize * aScale * (1.0 / -mv.z);
      vColor = color;
    }`,
  fragmentShader: `
    varying vec3 vColor;
    void main() {
      float d = distance(gl_PointCoord, vec2(0.5));
      float strength = pow(1.0 - d, 8.0);
      gl_FragColor = vec4(vColor * strength, 1.0);
    }`,
  vertexColors: true,
});

let galaxy = null;
function makeGalaxy() {
  const p = {
    count: 100000,
    radius: 8 + Math.random() * 3,
    branches: 2 + Math.floor(Math.random() * 5),
    spin: 0.6 + Math.random() * 1.6,
    randomness: 0.35 + Math.random() * 0.3,
    inside: new THREE.Color().setHSL(Math.random(), 0.9, 0.6),
    outside: new THREE.Color().setHSL(Math.random(), 0.9, 0.55),
  };
  if (galaxy) { galaxy.geometry.dispose(); scene.remove(galaxy); }
  const pos = new Float32Array(p.count * 3), col = new Float32Array(p.count * 3);
  const scale = new Float32Array(p.count), rnd = new Float32Array(p.count * 3);
  const c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const r = Math.pow(Math.random(), 1.6) * p.radius;
    const branch = ((i % p.branches) / p.branches) * Math.PI * 2;
    const spin = r * p.spin;                               // Spiralarme verdrehen
    pos[i * 3] = Math.cos(branch + spin) * r;
    pos[i * 3 + 1] = 0;
    pos[i * 3 + 2] = Math.sin(branch + spin) * r;
    for (let k = 0; k < 3; k++) {
      rnd[i * 3 + k] = Math.pow(Math.random(), 3) * (Math.random() < 0.5 ? 1 : -1) * p.randomness * r * (k === 1 ? 0.35 : 1);
    }
    c.copy(p.inside).lerp(p.outside, r / p.radius);
    if (Math.random() < 0.02) c.setRGB(1, 1, 1);         // ein paar besonders helle Sterne
    col.set([c.r, c.g, c.b], i * 3);
    scale[i] = Math.random() * 1.5 + 0.2;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
  geo.setAttribute("aScale", new THREE.BufferAttribute(scale, 1));
  geo.setAttribute("aRandom", new THREE.BufferAttribute(rnd, 3));
  galaxy = new THREE.Points(geo, starMaterial);
  scene.add(galaxy);
  info.textContent = `${p.count.toLocaleString("de")} Sterne · ${p.branches} Spiralarme · Leertaste = neue Galaxie`;
  console.log("Neue Galaxie:", { arme: p.branches, drall: +p.spin.toFixed(2) });
}

// Ferne Hintergrundsterne
{
  const n = 4000, pos = new Float32Array(n * 3);
  for (let i = 0; i < n * 3; i++) pos[i] = (Math.random() - 0.5) * 400;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  scene.add(new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.4, color: 0x8899ff, transparent: true, opacity: 0.7 })));
}

// Leuchtender Kern
const core = new THREE.Mesh(new THREE.SphereGeometry(0.35, 32, 32), new THREE.MeshBasicMaterial({ color: 0xffe2b0 }));
scene.add(core);

// ---------- Text ----------
const title = document.createElement("div");
title.style.cssText = "position:fixed;left:24px;top:20px;color:#fff;pointer-events:none;text-shadow:0 0 20px #8b5cf6";
title.innerHTML = '<div style="font-size:13px;letter-spacing:6px;opacity:.7">PLAYGROUND</div><div style="font-size:34px;font-weight:800">Galaxie</div>';
const info = document.createElement("div");
info.style.cssText = "position:fixed;left:24px;bottom:18px;color:#cbd5ff;font-size:13px;opacity:.8;pointer-events:none";
document.body.append(title, info);

addEventListener("keydown", (e) => { if (e.code === "Space") { e.preventDefault(); makeGalaxy(); } });
renderer.domElement.addEventListener("dblclick", makeGalaxy);

function resize() {
  renderer.setSize(innerWidth, innerHeight);
  composer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();
makeGalaxy();

let last = performance.now(), t = 0;
renderer.setAnimationLoop((now) => {
  const dt = Math.min((now - last) / 1000, 0.05);
  last = now;
  t += dt;
  starMaterial.uniforms.uTime.value = t;
  core.scale.setScalar(1 + Math.sin(t * 2) * 0.08);
  controls.update();
  composer.render();
});
