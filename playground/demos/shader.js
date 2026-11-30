// 🔮 SHADER-KUNST – flüssiges Metall, komplett im Grafikchip berechnet (Raymarching)
// Kein Modell, keine Textur: jedes Pixel wird von einer kleinen Funktion berechnet.
// Maus bewegen = Kamera drehen · Klick = Farbschema wechseln

document.body.style.cssText = "margin:0;overflow:hidden;background:#000;font-family:system-ui,sans-serif";
const canvas = document.createElement("canvas");
canvas.style.cssText = "width:100vw;height:100vh;display:block";
document.body.append(canvas);
const gl = canvas.getContext("webgl2");
if (!gl) throw new Error("Dein Browser unterstützt kein WebGL2.");

const vertex = `#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }`;

const fragment = `#version 300 es
precision highp float;
uniform vec2 uRes; uniform float uTime; uniform vec2 uMouse; uniform float uTheme;
out vec4 outColor;

// Glatte Vereinigung zweier Formen – macht aus Kugeln "Flüssigkeit"
float smin(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }

float blobs(vec3 p) {
  float d = 1e9;
  for (int i = 0; i < 6; i++) {
    float fi = float(i);
    vec3 c = vec3(sin(uTime * 0.7 + fi * 1.7) * 1.3, sin(uTime * 0.9 + fi * 2.3) * 0.7 + 0.2, cos(uTime * 0.6 + fi * 1.1) * 1.1);
    d = smin(d, length(p - c) - (0.45 + 0.12 * sin(fi + uTime)), 0.55);
  }
  // ein langsam rotierender Torus
  vec3 q = p - vec3(0.0, 0.2, 0.0);
  float a = uTime * 0.4; q.xy = mat2(cos(a), -sin(a), sin(a), cos(a)) * q.xy;
  vec2 t = vec2(length(q.xz) - 1.6, q.y);
  return smin(d, length(t) - 0.12, 0.4);
}

float scene(vec3 p, out int mat) {
  float b = blobs(p);
  float floorD = p.y + 1.2;
  mat = b < floorD ? 1 : 0;
  return min(b, floorD);
}

vec3 normalAt(vec3 p) {
  int m; vec2 e = vec2(0.001, 0.0);
  return normalize(vec3(scene(p + e.xyy, m) - scene(p - e.xyy, m), scene(p + e.yxy, m) - scene(p - e.yxy, m), scene(p + e.yyx, m) - scene(p - e.yyx, m)));
}

vec3 palette(float t) {
  vec3 a = vec3(0.5), b = vec3(0.5);
  vec3 c = uTheme < 0.5 ? vec3(1.0) : uTheme < 1.5 ? vec3(1.0, 1.0, 0.5) : vec3(2.0, 1.0, 0.0);
  vec3 d = uTheme < 0.5 ? vec3(0.0, 0.33, 0.67) : uTheme < 1.5 ? vec3(0.8, 0.9, 0.3) : vec3(0.5, 0.2, 0.25);
  return a + b * cos(6.28318 * (c * t + d));
}

vec3 sky(vec3 rd) {
  vec3 col = mix(vec3(0.02, 0.01, 0.06), vec3(0.15, 0.05, 0.25), smoothstep(-0.2, 0.8, rd.y));
  col += palette(rd.x * 0.3 + uTime * 0.05) * pow(max(rd.y, 0.0), 6.0) * 0.6;
  return col;
}

float march(vec3 ro, vec3 rd, out int mat) {
  float t = 0.0;
  for (int i = 0; i < 90; i++) {
    float d = scene(ro + rd * t, mat);
    if (d < 0.001 || t > 30.0) break;
    t += d * 0.9;
  }
  return t;
}

vec3 shade(vec3 ro, vec3 rd, out vec3 hitPos, out vec3 nrm, out int mat, out bool hit) {
  float t = march(ro, rd, mat);
  hit = t < 30.0;
  if (!hit) return sky(rd);
  hitPos = ro + rd * t;
  nrm = normalAt(hitPos);
  vec3 light = normalize(vec3(0.6, 0.8, 0.4));
  float diff = max(dot(nrm, light), 0.0);
  float fres = pow(1.0 - max(dot(nrm, -rd), 0.0), 3.0);
  if (mat == 1) {
    // schillerndes Metall: Farbe hängt vom Blickwinkel ab
    vec3 base = palette(dot(nrm, rd) * 0.8 + hitPos.y * 0.3 + uTime * 0.1);
    float spec = pow(max(dot(reflect(-light, nrm), -rd), 0.0), 48.0);
    return base * (0.25 + diff * 0.9) + spec * 1.5 + fres * palette(uTime * 0.1 + 0.5) * 0.8;
  }
  // Boden: dunkles, leicht glänzendes Raster
  vec2 g = abs(fract(hitPos.xz * 0.5) - 0.5);
  float line = smoothstep(0.48, 0.5, max(g.x, g.y));
  vec3 col = vec3(0.03, 0.02, 0.06) + line * palette(length(hitPos.xz) * 0.1 - uTime * 0.2) * 0.5;
  return col * (0.5 + diff * 0.5) * exp(-0.04 * t * t * 0.1);
}

void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5 * uRes) / uRes.y;
  float yaw = uMouse.x * 3.0 + uTime * 0.15, pitch = 0.25 + uMouse.y * 0.4;
  vec3 ro = vec3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * 5.2;
  vec3 fw = normalize(-ro), rt = normalize(cross(fw, vec3(0, 1, 0))), up = cross(rt, fw);
  vec3 rd = normalize(fw * 1.6 + uv.x * rt + uv.y * up);

  vec3 p, n; int mat; bool hit;
  vec3 col = shade(ro, rd, p, n, mat, hit);
  // eine Spiegelung (Boden spiegelt die Blobs, Blobs spiegeln den Himmel)
  if (hit) {
    vec3 rd2 = reflect(rd, n);
    vec3 p2, n2; int m2; bool hit2;
    vec3 refl = shade(p + n * 0.01, rd2, p2, n2, m2, hit2);
    col = mix(col, refl, mat == 1 ? 0.35 : 0.25);
  }
  col *= 1.0 - 0.35 * dot(uv, uv);                // Vignette
  col = pow(col, vec3(0.85));                     // etwas mehr Kontrast
  outColor = vec4(col, 1.0);
}`;

function compile(type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}
const prog = gl.createProgram();
gl.attachShader(prog, compile(gl.VERTEX_SHADER, vertex));
gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fragment));
gl.linkProgram(prog);
gl.useProgram(prog);

// Ein Dreieck, das den ganzen Bildschirm bedeckt
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
const loc = gl.getAttribLocation(prog, "p");
gl.enableVertexAttribArray(loc);
gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
const u = (name) => gl.getUniformLocation(prog, name);

const mouse = { x: 0, y: 0, tx: 0, ty: 0 };
addEventListener("pointermove", (e) => { mouse.tx = e.clientX / innerWidth - 0.5; mouse.ty = 0.5 - e.clientY / innerHeight; });
let theme = 0;
addEventListener("pointerdown", () => { theme = (theme + 1) % 3; console.log("Farbschema", theme + 1); });

// Auflösung an die Leistung anpassen, damit es flüssig bleibt
let scale = Math.min(devicePixelRatio, 1.5), frames = 0, fpsTime = performance.now();
function resize() {
  canvas.width = Math.floor(innerWidth * scale);
  canvas.height = Math.floor(innerHeight * scale);
  gl.viewport(0, 0, canvas.width, canvas.height);
}
addEventListener("resize", resize);
resize();

const label = document.createElement("div");
label.style.cssText = "position:fixed;left:24px;top:20px;color:#fff;pointer-events:none;text-shadow:0 2px 20px #000";
label.innerHTML = '<div style="font-size:13px;letter-spacing:6px;opacity:.7">SHADER</div><div style="font-size:34px;font-weight:800">Flüssiges Metall</div><div style="font-size:13px;opacity:.75;margin-top:4px">Maus bewegen · Klicken für neue Farben</div>';
document.body.append(label);

function frame(now) {
  mouse.x += (mouse.tx - mouse.x) * 0.05;
  mouse.y += (mouse.ty - mouse.y) * 0.05;
  gl.uniform2f(u("uRes"), canvas.width, canvas.height);
  gl.uniform1f(u("uTime"), now / 1000);
  gl.uniform2f(u("uMouse"), mouse.x, mouse.y);
  gl.uniform1f(u("uTheme"), theme);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  frames++;
  if (now - fpsTime > 1500) {
    const fps = (frames * 1000) / (now - fpsTime);
    if (fps < 30 && scale > 0.4) { scale *= 0.8; resize(); }
    else if (fps > 55 && scale < Math.min(devicePixelRatio, 1.5)) { scale = Math.min(scale * 1.15, Math.min(devicePixelRatio, 1.5)); resize(); }
    frames = 0; fpsTime = now;
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
