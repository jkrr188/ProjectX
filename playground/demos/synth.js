// 🎹 SYNTHESIZER – Klangerzeugung, Effekte und Visualizer, alles live im Browser (Web Audio API)
// Tastatur: A W S E D F T G Z H U J K O L = Klaviertasten · ← → Oktave · Leertaste = Demo-Song
// Oder einfach auf die Tasten unten klicken/tippen.

document.body.style.cssText = "margin:0;overflow:hidden;background:#07030f;font-family:system-ui,sans-serif;color:#fff;user-select:none";
const canvas = document.createElement("canvas");
canvas.style.cssText = "position:fixed;inset:0;width:100%;height:100%";
document.body.append(canvas);
const ctx2d = canvas.getContext("2d");

// ---------- Audio-Graph: Stimmen -> Filter -> Delay + Hall -> Analyser -> Lautsprecher ----------
let audio, master, filter, analyser, delay, feedback, reverb, wave = "sawtooth";
function setupAudio() {
  audio = new AudioContext();
  master = audio.createGain();
  master.gain.value = 0.5;
  filter = audio.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.value = 2400;
  filter.Q.value = 6;
  delay = audio.createDelay(1);
  delay.delayTime.value = 0.27;
  feedback = audio.createGain();
  feedback.gain.value = 0.35;
  reverb = audio.createConvolver();
  reverb.buffer = impulse(2.6);
  const wet = audio.createGain();
  wet.gain.value = 0.35;
  analyser = audio.createAnalyser();
  analyser.fftSize = 2048;
  analyser.smoothingTimeConstant = 0.8;
  filter.connect(master);
  filter.connect(delay);
  delay.connect(feedback).connect(delay);
  delay.connect(master);
  filter.connect(reverb).connect(wet).connect(master);
  master.connect(analyser).connect(audio.destination);
  // Filter "atmet" langsam (LFO)
  const lfo = audio.createOscillator(), lfoGain = audio.createGain();
  lfo.frequency.value = 0.15;
  lfoGain.gain.value = 1400;
  lfo.connect(lfoGain).connect(filter.frequency);
  lfo.start();
}

function impulse(seconds) {
  const len = audio.sampleRate * seconds, buf = audio.createBuffer(2, len, audio.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3);
  }
  return buf;
}

const freq = (midi) => 440 * Math.pow(2, (midi - 69) / 12);
const particles = [];
const active = new Map();

/** Eine Note: zwei leicht verstimmte Oszillatoren + Lautstärke-Hüllkurve. */
function playNote(midi, time = audio.currentTime, length = null, vol = 0.22, type = wave) {
  const g = audio.createGain();
  g.gain.setValueAtTime(0, time);
  g.gain.linearRampToValueAtTime(vol, time + 0.012);
  g.gain.exponentialRampToValueAtTime(vol * 0.6, time + 0.25);
  const oscs = [-7, 7].map((detune) => {
    const o = audio.createOscillator();
    o.type = type;
    o.frequency.value = freq(midi);
    o.detune.value = detune;
    o.connect(g);
    o.start(time);
    return o;
  });
  g.connect(filter);
  const voice = { g, oscs };
  const stop = (at) => {
    g.gain.cancelScheduledValues(at);
    g.gain.setValueAtTime(g.gain.value || vol * 0.6, at);
    g.gain.exponentialRampToValueAtTime(0.0001, at + 0.35);
    oscs.forEach((o) => o.stop(at + 0.4));
  };
  if (length) stop(time + length);
  const delayMs = Math.max(0, (time - audio.currentTime) * 1000);
  setTimeout(() => burst(midi), delayMs);
  voice.stop = stop;
  return voice;
}

function drum(kind, time) {
  if (kind === "kick") {
    const o = audio.createOscillator(), g = audio.createGain();
    o.frequency.setValueAtTime(150, time);
    o.frequency.exponentialRampToValueAtTime(40, time + 0.15);
    g.gain.setValueAtTime(0.9, time);
    g.gain.exponentialRampToValueAtTime(0.001, time + 0.4);
    o.connect(g).connect(master);
    o.start(time);
    o.stop(time + 0.4);
    setTimeout(() => (kick = 1), Math.max(0, (time - audio.currentTime) * 1000));
  } else {
    const src = audio.createBufferSource(), g = audio.createGain(), f = audio.createBiquadFilter();
    src.buffer = noise;
    f.type = kind === "hat" ? "highpass" : "bandpass";
    f.frequency.value = kind === "hat" ? 8000 : 1800;
    const len = kind === "hat" ? 0.05 : 0.18;
    g.gain.setValueAtTime(kind === "hat" ? 0.18 : 0.45, time);
    g.gain.exponentialRampToValueAtTime(0.001, time + len);
    src.connect(f).connect(g).connect(master);
    src.start(time);
    src.stop(time + len);
  }
}
let noise;

// ---------- Demo-Song: Synthwave-Arpeggio mit Bass und Drums ----------
const CHORDS = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 52, 55, 60], [55, 59, 62, 67]]; // Am F C G
const BPM = 112;
let playing = false, step = 0, nextTime = 0, kick = 0;
function scheduler() {
  if (!playing) return;
  const sixteenth = 60 / BPM / 4;
  while (nextTime < audio.currentTime + 0.12) {
    const chord = CHORDS[Math.floor(step / 32) % 4];
    const arp = [0, 1, 2, 3, 2, 1, 3, 2][step % 8];
    playNote(chord[arp] + 12, nextTime, sixteenth * 0.9, 0.12, "sawtooth");
    if (step % 8 === 0) playNote(chord[0] - 12, nextTime, sixteenth * 7, 0.25, "square");
    if (step % 4 === 0) drum("kick", nextTime);
    if (step % 8 === 4) drum("snare", nextTime);
    if (step % 2 === 1) drum("hat", nextTime);
    nextTime += sixteenth;
    step++;
  }
  setTimeout(scheduler, 25);
}
function toggleSong() {
  playing = !playing;
  if (playing) { step = 0; nextTime = audio.currentTime + 0.05; scheduler(); }
  songBtn.textContent = playing ? "■ Stopp" : "▶ Demo-Song";
  console.log(playing ? "Demo-Song läuft (Am – F – C – G, 112 BPM)" : "Demo-Song gestoppt");
}

// ---------- Bedienung ----------
const KEYS = "awsedftgzhujkol";            // z und y gehen beide (deutsche/englische Tastatur)
let octave = 0;
const ui = document.createElement("div");
ui.style.cssText = "position:fixed;left:0;right:0;bottom:0;display:flex;flex-direction:column;align-items:center;gap:12px;padding:14px";
ui.innerHTML = `
  <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center" id="controls"></div>
  <div id="piano" style="position:relative;height:120px;width:min(720px,96vw)"></div>`;
document.body.append(ui);
const controls = ui.querySelector("#controls"), piano = ui.querySelector("#piano");
const btn = (label, onClick) => {
  const b = document.createElement("button");
  b.textContent = label;
  b.style.cssText = "background:#ffffff14;color:#fff;border:1px solid #ffffff30;border-radius:999px;padding:7px 14px;font:600 13px system-ui;cursor:pointer;backdrop-filter:blur(6px)";
  b.onclick = (e) => { e.stopPropagation(); onClick(b); };
  controls.append(b);
  return b;
};
const songBtn = btn("▶ Demo-Song", () => toggleSong());
const waveBtns = ["sawtooth", "square", "triangle", "sine"].map((w) => btn({ sawtooth: "⩘ Sägezahn", square: "⊓ Rechteck", triangle: "△ Dreieck", sine: "∿ Sinus" }[w], (b) => {
  wave = w;
  waveBtns.forEach((x) => (x.style.background = "#ffffff14"));
  b.style.background = "#ff2bd666";
}));
waveBtns[0].style.background = "#ff2bd666";

const keyEls = [];
const WHITE = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19, 21, 23, 24];
for (let n = 0; n < 25; n++) {
  const black = [1, 3, 6, 8, 10].includes(n % 12);
  const el = document.createElement("div");
  const wi = WHITE.filter((w) => w < n).length;
  el.style.cssText = black
    ? `position:absolute;top:0;height:62%;width:${100 / 15 * 0.6}%;left:${(wi - 0.3) * 100 / 15}%;background:linear-gradient(#2a1840,#0c0614);border-radius:0 0 6px 6px;z-index:2;border:1px solid #ff2bd655;transition:background .08s`
    : `position:absolute;top:0;height:100%;width:${100 / 15 - 0.4}%;left:${wi * 100 / 15}%;background:linear-gradient(#ffffffee,#d9d4f0);border-radius:0 0 8px 8px;transition:background .08s`;
  el.dataset.base = el.style.background;
  const down = (e) => { e.preventDefault(); start(); noteOn(60 + n + octave * 12, n); };
  el.addEventListener("pointerdown", down);
  el.addEventListener("pointerenter", (e) => { if (e.buttons) down(e); });
  el.addEventListener("pointerup", () => noteOff(n));
  el.addEventListener("pointerleave", () => noteOff(n));
  piano.append(el);
  keyEls[n] = el;
}

function noteOn(midi, keyIndex) {
  if (!audio || active.has(keyIndex)) return;
  active.set(keyIndex, playNote(midi));
  if (keyEls[keyIndex]) keyEls[keyIndex].style.background = "linear-gradient(#ff2bd6,#22d3ee)";
}
function noteOff(keyIndex) {
  const v = active.get(keyIndex);
  if (!v) return;
  v.stop(audio.currentTime);
  active.delete(keyIndex);
  if (keyEls[keyIndex]) keyEls[keyIndex].style.background = keyEls[keyIndex].dataset.base;
}

addEventListener("keydown", (e) => {
  if (e.repeat) return;
  const k = e.key.toLowerCase() === "y" ? "z" : e.key.toLowerCase();
  if (e.code === "Space") { e.preventDefault(); start(); toggleSong(); return; }
  if (e.key === "ArrowLeft") octave = Math.max(-2, octave - 1);
  if (e.key === "ArrowRight") octave = Math.min(2, octave + 1);
  const i = KEYS.indexOf(k);
  if (i >= 0) { start(); noteOn(60 + i + octave * 12, i); }
});
addEventListener("keyup", (e) => {
  const k = e.key.toLowerCase() === "y" ? "z" : e.key.toLowerCase();
  const i = KEYS.indexOf(k);
  if (i >= 0) noteOff(i);
});

// Start-Hinweis (Browser erlauben Ton erst nach einem Klick)
const intro = document.createElement("div");
intro.style.cssText = "position:fixed;inset:0;display:grid;place-content:center;text-align:center;background:#07030fcc;z-index:5;cursor:pointer";
intro.innerHTML = `<div style="font-size:clamp(36px,7vw,72px);font-weight:900;background:linear-gradient(90deg,#22d3ee,#ff2bd6,#fde047);-webkit-background-clip:text;color:transparent">SYNTHESIZER</div>
  <div style="margin-top:10px;font-size:16px;opacity:.85">Klick zum Starten 🔊 – dann spielt der Demo-Song</div>`;
document.body.append(intro);
function start() {
  if (audio) return;
  setupAudio();
  noise = audio.createBuffer(1, audio.sampleRate, audio.sampleRate);
  noise.getChannelData(0).forEach((_, i, d) => (d[i] = Math.random() * 2 - 1));
  intro.remove();
}
intro.addEventListener("pointerdown", () => { start(); if (!playing) toggleSong(); });

// ---------- Visualizer ----------
function burst(midi) {
  const hue = (midi * 29) % 360;
  for (let i = 0; i < 14; i++) {
    const a = Math.random() * Math.PI * 2, s = 2 + Math.random() * 5;
    particles.push({ x: canvas.width / 2, y: canvas.height * 0.4, vx: Math.cos(a) * s, vy: Math.sin(a) * s, life: 1, hue });
  }
  if (particles.length > 600) particles.splice(0, particles.length - 600);
}

const freqData = new Uint8Array(1024), timeData = new Uint8Array(2048);
let rot = 0;
function draw() {
  const dpr = Math.min(devicePixelRatio, 2);
  if (canvas.width !== innerWidth * dpr) { canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr; }
  const W = canvas.width, H = canvas.height, cx = W / 2, cy = H * 0.4;
  ctx2d.globalCompositeOperation = "source-over";
  ctx2d.fillStyle = "rgba(7,3,15,0.28)";
  ctx2d.fillRect(0, 0, W, H);
  if (analyser) { analyser.getByteFrequencyData(freqData); analyser.getByteTimeDomainData(timeData); }
  kick *= 0.9;
  rot += 0.003 + kick * 0.02;
  const R = Math.min(W, H) * (0.16 + kick * 0.02);
  ctx2d.globalCompositeOperation = "lighter";

  // Kreis aus Frequenzbalken
  const bars = 128;
  for (let i = 0; i < bars; i++) {
    const v = freqData[Math.floor(i * 1.5) + 2] / 255;
    const a = rot + (i / bars) * Math.PI * 2;
    const len = R * 0.15 + v * v * R * 1.4;
    const hue = 280 + (i / bars) * 160 + v * 40;
    ctx2d.strokeStyle = `hsla(${hue},100%,${45 + v * 25}%,${0.35 + v * 0.65})`;
    ctx2d.lineWidth = Math.max(2, (W / 700) * 3);
    ctx2d.beginPath();
    ctx2d.moveTo(cx + Math.cos(a) * R, cy + Math.sin(a) * R);
    ctx2d.lineTo(cx + Math.cos(a) * (R + len), cy + Math.sin(a) * (R + len));
    ctx2d.stroke();
  }
  // Wellenform als Ring in der Mitte
  ctx2d.beginPath();
  for (let i = 0; i <= 256; i++) {
    const v = (timeData[i * 8] || 128) / 128 - 1;
    const a = (i / 256) * Math.PI * 2 - rot;
    const r = R * 0.75 + v * R * 0.5;
    const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
    i ? ctx2d.lineTo(x, y) : ctx2d.moveTo(x, y);
  }
  ctx2d.strokeStyle = "rgba(34,211,238,0.9)";
  ctx2d.lineWidth = 2 * dpr;
  ctx2d.shadowColor = "#22d3ee";
  ctx2d.shadowBlur = 20;
  ctx2d.stroke();
  ctx2d.shadowBlur = 0;
  // Partikel bei jeder Note
  for (const p of particles) {
    p.x += p.vx * dpr; p.y += p.vy * dpr; p.vx *= 0.985; p.vy *= 0.985; p.life -= 0.012;
    if (p.life <= 0) continue;
    ctx2d.fillStyle = `hsla(${p.hue},100%,65%,${p.life})`;
    ctx2d.beginPath();
    ctx2d.arc(p.x, p.y, 3 * dpr * p.life, 0, Math.PI * 2);
    ctx2d.fill();
  }
  for (let i = particles.length - 1; i >= 0; i--) if (particles[i].life <= 0) particles.splice(i, 1);
  requestAnimationFrame(draw);
}
draw();
console.log("🎹 Synthesizer bereit – Klick zum Starten, dann Tasten A–L spielen.");
