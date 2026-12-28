// The site's four other forms of the land, and the turn from one to the next.
uniform vec4 uTurn[2];
uniform int uFirst;
float steps(vec2 p) {            // blocks of a board
  p = mat2(0.985, 0.174, -0.174, 0.985) * p / vec2(330.0, 180.0);
  p.x += step(1.0, mod(floor(p.y), 2.0)) * 0.37;
  vec2 i = floor(p), f = fract(p);
  float cut = 0.3 + 0.4 * hash(i + 9.0), side = step(cut, f.x), up = hash(i + 0.5 + 7.0 * side);
  vec2 from = vec2(mix(0.0, cut, side), 0.0), to = vec2(mix(cut, 1.0, side), 1.0);
  vec2 e = min(f - from, to - f);
  return (0.14 + 0.46 * up) * smoothstep(0.02, 0.3, min(e.x, e.y));
}
float rings(vec2 p) {            // rings around a few middles
  p /= 760.0;
  vec2 i = floor(p);
  float d = 9.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 c = i + vec2(x, y);
    d = min(d, length(p - c - 0.2 - 0.6 * vec2(hash(c + 1.3), hash(c + 5.9))));
  }
  return (0.5 + 0.5 * cos(d * 21.0)) * mix(1.0, 0.55, smoothstep(0.1, 0.7, d));
}
float dunes(vec2 p) {            // long ridges, one side steep
  vec2 b = p / 420.0;
  float s = fract((p.y + 0.42 * p.x + 190.0 * noise(b) + 60.0 * noise(b * 2.7 + 4.0)) / 250.0);
  return smoothstep(0.0, 0.78, s) * smoothstep(1.0, 0.8, s) * (0.62 + 0.38 * noise(b * 1.7 + 9.0));
}
float cells(vec2 p) {            // plates with cracks between them
  p /= 210.0;
  vec2 i = floor(p);
  float a = 9.0, b = 9.0, up = 0.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 c = i + vec2(x, y);
    float d = length(p - c - 0.15 - 0.7 * vec2(hash(c + 2.1), hash(c + 8.4)));
    if (d < a) { b = a; a = d; up = hash(c + 4.7); } else b = min(b, d);
  }
  return (0.22 + 0.42 * up) * smoothstep(0.02, 0.5, b - a);
}
float form(int k, vec2 p, vec2 q) {
  if (k == 1) return steps(q);
  if (k == 2) return rings(q);
  if (k == 3) return dunes(q);
  if (k == 4) return cells(q);
  return contours(p);
}
float land(vec2 p) {
  vec2 q = p + DRIFT * uTime * 900.0 / SCALE;
  float h = form(uFirst, p, q), wave = 150.0 * noise(p / 170.0 + 3.0) + 60.0 * noise(p / 60.0);
  for (int i = 0; i < 2; i++) {
    if (uTurn[i].w < 0.5) break;
    float w = smoothstep(0.0, 1.0, min(uTurn[i].y - p.y - wave, p.y - uTurn[i].x + wave) / 240.0);
    if (w > 0.0) h = mix(h, form(int(uTurn[i].z), p, q), w);
  }
  return h;
}
