#version 300 es
precision highp float;
// The land under this page, drawn again
// every frame. Change a number.
const float LEVELS = 12.0;  // terraces
const float SCALE = 2.4;    // size of the land
const float DRIFT = 0.012;  // how fast it moves
const float DEPTH = 9.0;    // px per terrace
const float SUN = 3.9;      // light, in radians
const float SINK = 0.92;    // text presses in
const vec3 LOW = vec3(0.07, 0.07, 0.07);
const vec3 HIGH = vec3(0.26, 0.26, 0.26);
const vec3 RIM = vec3(0.639, 0.902, 0.208);

uniform vec2 uSize;    // canvas, device px
uniform float uPx;     // device px per px
uniform float uTime;   // seconds
uniform vec2 uAt;      // where on the page
uniform vec4 uBox[8];  // boxes of the page
uniform float uDeep[8];// how far each is in
uniform int uHot;      // the box pointed at
uniform vec2 uTilt;    // turn of the sheet
uniform vec3 uPoint;   // pointer
out vec4 color;

float hash(vec2 p) {
  p = fract(p * vec2(0.1031, 0.1030));
  p += dot(p, p.yx + 33.33);
  return fract((p.x + p.y) * p.y);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float a = hash(i), b = hash(i + vec2(1, 0));
  float c = hash(i + vec2(0, 1)), d = hash(i + vec2(1, 1));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float box(vec2 p, vec4 b) {
  vec2 d = abs(p - b.xy - 0.5 * b.zw) - 0.5 * b.zw;
  return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
}
float land(vec2 p) {
  p = p * SCALE / 900.0 + DRIFT * uTime;
  vec2 w = vec2(noise(p + 3.1), noise(p - 7.7));
  float h = 0.6 * noise(0.8 * p + 1.6 * w);
  h += 0.28 * noise(1.9 * p - w);
  h += 0.12 * noise(4.3 * p + w);
  return smoothstep(0.14, 0.86, h);
}
float height(vec2 p) {
  float sink = 0.0;
  for (int i = 0; i < 8; i++) {
    float d = box(p, uBox[i]);
    float near = 1.0 - smoothstep(-20.0, 120.0, d);
    sink = max(sink, uDeep[i] * near);
  }
  float reach = length(p - uPoint.xy);
  sink = max(sink, uPoint.z * (1.0 - smoothstep(20.0, 170.0, reach)));
  return LEVELS * land(p) * (1.0 - SINK * sink);
}
void main() {
  vec2 p = vec2(gl_FragCoord.x, uSize.y - gl_FragCoord.y) / uPx;
  p += uAt;
  vec2 q = p;
  for (int i = 0; i < 3; i++) {
    q = p - uTilt * DEPTH * floor(height(q));
  }
  float h = height(q), level = floor(h);
  float soft = smoothstep(0.0, 1.5 * fwidth(h), fract(h));
  float tone = max(level - 1.0 + soft, 0.0) / LEVELS;
  vec3 c = mix(LOW, HIGH, pow(tone, 1.2));
  vec2 sun = vec2(cos(SUN), sin(SUN));
  float jitter = hash(gl_FragCoord.xy);
  float shade = 0.0;
  for (int i = 1; i <= 7; i++) {
    float along = (float(i) - 0.7 * jitter) * 0.45 * DEPTH;
    float up = height(q + sun * along) - level - 1.0;
    float dark = clamp(1.0 + 3.0 * up, 0.0, 1.0);
    shade = max(shade, dark * (1.0 - float(i) / 8.0));
  }
  c *= 1.0 - 0.62 * shade;
  float edge = level - height(q + sun * 3.0);
  float lit = smoothstep(0.0, 0.3, edge) * step(1.0, level);
  c += RIM * lit * (0.4 + 0.6 * level / LEVELS);
  if (uHot >= 0) {
    float d = box(p, uBox[uHot]);
    float ring = 1.0 - smoothstep(0.6, 2.2, abs(d - 12.0));
    c += RIM * (0.9 * ring + 0.1 * exp(-max(d, 0.0) / 50.0));
  }
  c += (hash(gl_FragCoord.xy + fract(uTime)) - 0.5) * 0.014;
  color = vec4(c, 1.0);
}
