/** GLSL for the ground, the air, the sky and the finishing passes (D-53, D-55). */

/** Like smoothstep, but also defined when the first edge is the larger one. */
const RAMP = /* glsl */ `
float ramp(float a, float b, float x){ float t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
`;

const NOISE = /* glsl */ `
float hash21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
`;

/** How much of the Sun a ball hides, seen from p. All in the world's own axes, metres. */
const SHADE = /* glsl */ `
uniform vec3 uSun;            // direction to the Sun
uniform float uSunAngle;      // angular radius of the Sun
uniform vec4 uBlock[4];       // other worlds that may cast a shadow: centre and radius
uniform int uBlocks;
uniform vec3 uBlockTint;      // light bent through Earth's air onto an eclipsed Moon
uniform sampler2D uRing;
uniform vec4 uRingSpan;       // inner, outer radius, on/off, strength

vec3 eclipse(vec3 p){
  float open = 1.0;
  for (int i = 0; i < 4; i++) {
    if (i >= uBlocks) break;
    vec3 d = uBlock[i].xyz - p;
    float l = length(d);
    if (dot(d, uSun) <= 0.0) continue;
    float moon = asin(min(1.0, uBlock[i].w / l));
    float apart = asin(min(1.0, length(cross(d / l, uSun))));
    float hidden = ramp(moon + uSunAngle, abs(moon - uSunAngle), apart);
    open *= 1.0 - hidden * min(1.0, (moon * moon) / (uSunAngle * uSunAngle));
  }
  return mix(uBlockTint, vec3(1.0), open);
}

float ringShadow(vec3 p){
  if (uRingSpan.z < 0.5 || abs(uSun.z) < 1e-4) return 1.0;
  float t = -p.z / uSun.z;
  if (t < 0.0) return 1.0;
  float r = length(p.xy + uSun.xy * t);
  if (r < uRingSpan.x || r > uRingSpan.y) return 1.0;
  float a = texture(uRing, vec2((r - uRingSpan.x) / (uRingSpan.y - uRingSpan.x), 0.5)).r;
  float slant = clamp(1.0 / max(0.12, abs(uSun.z)), 1.0, 4.0);
  return pow(max(1e-3, 1.0 - a), slant) * 0.9 + 0.1 * (1.0 - a);
}
`;

export const GROUND_VERT = /* glsl */ `
#include <common>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
uniform vec3 uCentre;         // tile centre in the world's axes
uniform vec3 uAxes;           // 1/a^2, 1/a^2, 1/b^2
attribute vec2 grid;
varying vec2 vGrid;
varying vec3 vP;
varying vec3 vUp;
varying vec3 vRel;
#ifdef FACED
varying vec3 vAt; // from the middle of the tile: small numbers survive the way to the pixel unharmed
#endif
uniform vec3 uAnchor;

void main(){
  vGrid = grid;
  vP = uCentre + position;
  #ifdef FACED
  vAt = position;
  #endif
  vUp = vP * uAxes * 1e13;
  vec4 worldPosition = modelMatrix * vec4(position, 1.0);
  vRel = worldPosition.xyz - uAnchor;
  gl_Position = projectionMatrix * viewMatrix * worldPosition;
  #include <logdepthbuf_vertex>
  gl_Position *= 1.0e-6; // same picture, but products of huge distances stay within 32 bits
  #ifdef USE_SHADOWMAP
    vec3 transformedNormal = normalize(normalMatrix * normalize(vUp));
    #include <shadowmap_vertex>
  #endif
}
`;

export const GROUND_FRAG = /* glsl */ `${RAMP}
#include <common>
#include <packing>
#include <lights_pars_begin>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
#include <logdepthbuf_pars_fragment>
varying vec2 vGrid;
varying vec3 vP;
varying vec3 vUp;
varying vec3 vRel;
#ifdef FACED
varying vec3 vAt;
uniform vec3 uCentre;
#endif
${SHADE}
uniform vec3 uEye;            // camera, in the world's axes
uniform sampler2D uColor; uniform vec4 uColorAt;
uniform sampler2D uSlope; uniform vec4 uSlopeAt; uniform float uHasSlope;
uniform sampler2D uWater; uniform float uHasWater;
uniform sampler2D uNight; uniform vec4 uNightAt; uniform float uHasNight;
uniform sampler2D uClouds; uniform float uHasClouds; uniform vec4 uBox; // west, north, wide, tall
uniform sampler2D uNoise; uniform vec3 uEast; uniform vec3 uNorth; uniform float uDetail;
uniform vec3 uAloft;           // straight up at the anchor
uniform highp sampler2DArray uSoil; uniform vec4 uSoilMean[7]; uniform float uHasSoil; uniform vec4 uFace; // the drawn face of a world without measured heights: ridges, craters, unevenness, relief read from the picture
uniform vec3 uDark; uniform vec3 uPale; uniform vec3 uTinge; // colours of dark and bright ground on a world mapped in black and white; from and to which brightness; how much
uniform vec2 uGrain; // metres one screen pixel covers at one metre, radius in metres
uniform float uPix; // metres per pixel of the sharpest picture there is here
uniform float uFine; // 1: the picture is an aerial photograph sharp enough to stand on its own
uniform float uSoilSize; uniform float uThrift; // 1: as few readings as possible
uniform vec3 uYards[10]; uniform vec4 uRoads[10]; uniform vec3 uWorks; // how many yards and roads, and 1 asphalt / 2 tracks / 3 packed snow
uniform vec3 uSoilWay;        // relief, own colour, 1 where snow is to be expected
uniform float uKind;          // 0 bare, 1 with air, 2 cloud tops, 3 ice
uniform vec3 uTau;            // how strongly the air reddens low sunlight
uniform vec3 uSkyLight;
uniform float uGain;
uniform float uTime;
uniform float uFill;
uniform float uGlim;           // starlight, so that a night on the ground is not black
uniform vec4 uFire;           // a burning engine: where, from the anchor, and how bright
uniform vec4 uPart;           // refining: share of sunlight and of skylight in this pass, and 1 when the shadow is that of one patch of sky
uniform vec3 uPatch;          // towards that patch
uniform vec4 uVeil;           // colour of a closed cloud deck, and how closed it is

float bright(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
/** Which way a scan leans, its brightness and its warmth, both relative to its own mean: all in one reading. */
vec4 scan(vec3 at, vec2 dx, vec2 dy){
  // while moving one reading must do; the usual way takes up to four at a flat angle
  vec4 t = uThrift > 0.5 ? textureLod(uSoil, at, 0.25 * log2(max(dot(dx, dx) * dot(dy, dy), 1e-20)) + log2(uSoilSize)) : textureGrad(uSoil, at, dx, dy);
  return vec4(t.rg * 2.0 - 1.0, t.b * t.b * 4.0, t.a * 2.0 - 1.0);
}
/** One scan laid on the ground, broken up so that its repeat does not show. Lean in the ground's east and north. */
void lay(int k, vec2 q, vec2 qx, vec2 qy, float zoom, float mixer, inout vec3 own, inout vec2 lean, float w){
  if (w < 0.02) return;
  float s = uSoilMean[k].w * zoom;
  vec4 c = vec4(0.0);
  if (mixer < 0.98) c += (1.0 - mixer) * scan(vec3(q * s, float(k)), qx * s, qy * s);
  if (mixer > 0.02) { // turned and larger
    mat2 t = mat2(0.8, 0.6, -0.6, 0.8) * (0.71 * s);
    vec4 o = scan(vec3(t * q + 0.37, float(k)), t * qx, t * qy);
    c += mixer * vec4(0.8 * o.x - 0.6 * o.y, 0.6 * o.x + 0.8 * o.y, o.zw);
  }
  own += w * c.z * vec3(1.0 + c.w, 1.0, 1.0 - c.w);
  lean += w * c.xy * vec2(-1.0, 1.0);
}
/** The slopes of one drawn crater in each square of the ground; z is how deep in its bowl the point lies. */
vec3 pit(vec2 q, float size, float many){
  vec2 cell = floor(q / size), at = q / size - cell;
  vec3 h = fract(sin(vec3(dot(cell, vec2(127.1, 311.7)), dot(cell, vec2(269.5, 183.3)), dot(cell, vec2(419.2, 371.9)))) * 43758.5453);
  if (h.z > many) return vec3(0.0);
  float wide = 0.07 + 0.25 * pow(h.z / many, 3.0);
  vec2 o = at - (0.36 + 0.28 * h.xy); float r = length(o) / wide;
  if (r > 1.6) return vec3(0.0);
  float worn = 0.35 + 0.65 * fract(h.x * 17.0); // old ones are shallow
  float lean = r < 1.0 ? 0.62 * r * ramp(1.02, 0.86, r) : 0.0;
  lean -= 0.30 * ramp(0.92, 1.06, r) * ramp(1.6, 1.06, r);
  return vec3(o / max(length(o), 1e-4) * lean * worn, ramp(1.0, 0.4, r) * worn);
}
#ifdef FACED // only worlds without measured heights pay for what is drawn on them
float toss(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
/** One family of cracks with raised double rims, as on Europa: circles cut into the globe by parallel planes. Slope in xyz, stain in w. */
vec4 rims(vec3 d, vec3 e, float size, float seed, float many, float sway){
  // whole numbers and small remainders are kept apart: far from the globe's middle a single number is too coarse
  float far = dot(uCentre, d) / size, whole = floor(far), at = dot(uCentre + vAt, e) / size;
  float s = far - whole + dot(vAt, d) / size + 0.45 * sin(at * 0.21 + seed * 7.0) + 0.16 * sin(dot(uCentre + vAt, e.yzx) / size * 0.83 + seed * 3.0) + sway;
  float near = floor(s + 0.5), id = whole + near, h = toss(vec2(id, seed));
  if (h > many) return vec4(0.0);
  float h2 = toss(vec2(id + 17.0, seed)), along = at * (0.06 + 0.12 * h2) + h2 * 40.0;
  float part = ramp(0.30, 0.42, toss(vec2(floor(along), id))) * ramp(0.0, 0.12, fract(along)) * ramp(1.0, 0.88, fract(along)); // they begin and end
  float x = s - near - (h2 - 0.5) * 0.5, wide = 0.018 + 0.05 * h2 * h2, u = (abs(x) - wide) / (0.6 * wide);
  float rise = -2.0 * u * exp(-u * u) * sign(x) * 0.85;
  return vec4(d * rise, exp(-x * x / (5.0 * wide * wide)) * h2) * part;
}
/** Uneven ground: slope in xyz, light and dark in w. Laid on from three sides, so that it fits a ball without seams. */
vec4 hills(vec3 n, float period, float lod){
  vec3 w = pow(abs(n), vec3(6.0)); w /= w.x + w.y + w.z;
  vec3 p = fract(uCentre / period) + vAt / period, x = textureLod(uNoise, p.yz, lod).rgb - 0.5, y = textureLod(uNoise, p.zx + 0.37, lod).rgb - 0.5, z = textureLod(uNoise, p.xy + 0.71, lod).rgb - 0.5;
  return vec4(vec3(0.0, x.g, x.b) * w.x + vec3(y.b, 0.0, y.g) * w.y + vec3(z.g, z.b, 0.0) * w.z, x.r * w.x + y.r * w.y + z.r * w.z);
}
/** Craters of one size in a grid of latitude and longitude whose squares stay square, so that nothing is cut and nothing jumps. */
vec3 holes(float lat, float lon, float size, float many, float seed){
  float step = size / uGrain.y, row = floor(lat / step), around = floor(6.2831853 * cos((row + 0.5) * step) / step);
  if (around < 3.0) return vec3(0.0);
  float u = fract(lon * 0.15915494 + 1.0) * around;
  vec2 cell = vec2(floor(u), row), at = vec2(u - cell.x, lat / step - row);
  float h = toss(cell + seed);
  if (h > many) return vec3(0.0);
  float a = toss(cell + seed + 3.1), b = toss(cell + seed + 7.7), wide = 0.05 + 0.15 * pow(toss(cell + seed + 11.3), 3.0);
  vec2 o = at - (0.36 + 0.28 * vec2(a, b)); float r = length(o) / wide;
  if (r > 1.6) return vec3(0.0);
  float worn = 0.25 + 0.75 * fract(a * 17.0), lean = r < 1.0 ? 0.55 * r * ramp(1.02, 0.84, r) : 0.0;
  lean -= 0.30 * ramp(0.92, 1.06, r) * ramp(1.6, 1.06, r);
  return vec3(o / max(length(o), 1e-4) * lean * worn, ramp(1.0, 0.4, r) * worn);
}
#endif
float ggx(float nh, float rough){ float a = rough * rough; float d = nh * nh * (a * a - 1.0) + 1.0; return a * a / (3.14159 * d * d); }

void main(){
  #include <logdepthbuf_fragment>
  vec3 up = normalize(vUp);
  vec3 east = normalize(vec3(-up.y, up.x, 1e-9));
  vec3 north = cross(up, east);
  vec3 toEye = uEye - vP;
  float far = length(toEye);
  vec3 view = toEye / far;
  vec3 color = texture(uColor, uColorAt.xy + vGrid * uColorAt.zw).rgb;
  vec2 sAt = uSlopeAt.xy + vGrid * uSlopeAt.zw;
  vec2 slope = uHasSlope > 0.5 ? texture(uSlope, sAt).rg : vec2(0.0);
  color = mix(color, uVeil.rgb, uVeil.a);
  slope *= 1.0 - uVeil.a;
  float water = uHasWater > 0.5 ? texture(uWater, sAt).r : 0.0;
  if (water > 0.0 && water < 0.99) { // "perhaps": where the survey is unsure, the colour of the picture decides
    float blue = ramp(0.55, 0.8, color.b / (color.g + 4e-4)) * ramp(1.1, 1.6, color.b / (color.r + 4e-4));
    water = max((water - 0.43) / 0.57, min(1.0, water / 0.43) * blue);
  }

  vec2 firm = slope; // measured, not drawn
  #ifdef FACED
  float tone = 0.0;
  float foot = far * uGrain.x; // metres one pixel of the screen covers here
  if (uFace.w > 0.0 && foot < uPix * 6.0) { // brighter usually means higher or turned to the Sun: enough to let the low Sun find something to hold on to
    vec2 at = uColorAt.xy + vGrid * uColorAt.zw; float t = 1.0 / 256.0, m = bright(color);
    vec2 way = vec2(at.x < 0.5 ? t : -t, at.y < 0.5 ? t : -t);
    vec2 d = vec2(bright(texture(uColor, at + vec2(way.x, 0.0)).rgb), bright(texture(uColor, at + vec2(0.0, way.y)).rgb)) - m;
    slope += clamp(d * sign(way) * vec2(1.0, -1.0) / max(m, 0.02) * uFace.w, -0.5, 0.5) * ramp(uPix * 6.0, uPix * 2.0, foot);
  }
  if (uFace.x + uFace.y > 0.0 && foot < uPix * 0.9) {
    // Between the sharpest map and the ground at one's feet nothing is photographed: drawn in the manner of this world (illustrative)
    vec3 ball = normalize(uCentre + vAt); float lat = asin(clamp(ball.z, -1.0, 1.0)), lon = atan(ball.y, ball.x), size = uPix * 22.0;
    vec3 rise = vec3(0.0), sway = vec3(0.0); vec2 sunk = vec2(0.0);
    if (uFace.x > 0.0) sway = vec3(hills(ball, uPix * 60.0, max(0.0, log2(foot * 4.3 / uPix))).w, hills(ball, uPix * 9.6, max(0.0, log2(foot * 27.0 / uPix))).w, hills(ball, uPix * 1.54, max(0.0, log2(foot * 166.0 / uPix))).w);
    for (int i = 0; i < 4; i++) { // the general unevenness
      if (uFace.z <= 0.0 || (uThrift > 0.5 && i > 1)) break;
      float period = uPix * 60.0 * pow(0.16, float(i)), lod = log2(foot * 256.0 / period);
      if (lod > 5.0) break;
      vec4 h = hills(ball, period, max(lod, 0.0)) * uFace.z * ramp(5.0, 2.5, lod) * ramp(uPix * 0.9, uPix * 0.35, foot);
      rise += h.xyz * 2.4; tone += h.w * (uFace.x > 0.3 ? 0.8 : 0.5);
    }
    for (int i = 0; i < 6; i++) {
      float seen = ramp(uFace.x > 0.0 ? 22.0 : 14.0, uFace.x > 0.0 ? 60.0 : 40.0, size / foot) * ramp(uPix * 0.9, uPix * 0.35, foot); // too small to be drawn, or still in the map
      if (seen <= 0.0) break;
      float k = float(i);
      if (uFace.y > 0.0) {
        vec3 c = holes(lat, lon, size, uFace.y, k * 13.0) + holes(lat + 0.5 * size / uGrain.y, lon + 0.37 * size / uGrain.y, size * 0.61, uFace.y, k * 13.0 + 5.0);
        sunk += c.xy * seen; tone -= 0.09 * c.z * seen;
      }
      if (uFace.x > 0.0) {
        float many = i < 2 ? uFace.x : uFace.x * 0.42; // the small ones are fewer, else they stand in rows
        float bent = i < 2 ? sway.x * 1.1 : (i < 4 ? sway.y * 0.8 : sway.z * 0.8);
        vec4 r = rims(vec3(0.267, 0.535, 0.802), vec3(0.873, -0.436, 0.0), size, k + 0.1, many, bent) + rims(vec3(-0.802, 0.267, 0.535), vec3(0.0, 0.894, -0.447), size / 1.17, k + 0.3, many, bent);
        if (uThrift < 0.5 || i < 3) r += rims(vec3(0.535, -0.802, 0.267), vec3(0.447, 0.0, -0.894), size / 0.83, k + 0.5, many, bent) + rims(vec3(0.707, 0.707, 0.05), vec3(-0.707, 0.707, 0.1), size / 1.41, k + 0.7, many, bent);
        rise += r.xyz * seen; tone -= 0.45 * r.w * seen;
      }
      size *= 0.31;
    }
    slope += sunk + vec2(dot(rise, east), dot(rise, north));
    tone = clamp(tone, -0.62, 0.6);
  }
  if (uTinge.z > 0.0) { // what is darker is also browner: salts and dust on the ice
    float here = 0.45 * step(2.5, uKind) * uDetail * ramp(80.0, 4.0, length(vRel) * 0.02), m = mix(bright(color), uTinge.y, here) * (1.0 + tone); // at one's feet it is ice first of all
    vec3 c = mix(uDark, uPale, ramp(uTinge.x, uTinge.y, m));
    color = mix(color * (1.0 + tone), m * c / bright(c), uTinge.z);
  } else color *= 1.0 + tone;
  #endif

  // close to the ground no photograph is sharp enough: a drawn grain takes over (illustrative)
  float near = uDetail * (1.0 - ramp(900.0, 5200.0, length(vRel)));
  if (near > 0.0 && water < 0.5) {
    vec2 q = vec2(dot(vRel, uEast), dot(vRel, uNorth));
    vec3 a = texture(uNoise, q / 9.0).rgb - 0.5, b = texture(uNoise, q / 61.0 + 0.37).rgb - 0.5, c = texture(uNoise, q / 420.0 + 0.71).rgb - 0.5;
    float f1 = near * (1.0 - ramp(25.0, 220.0, length(vRel))), f2 = near * (1.0 - ramp(250.0, 1700.0, length(vRel)));
    // ragged instead of blurred edges between the picture's own pixels
    vec2 stray = (c.gb * 2.0 + b.gb * 1.6) * near * (1.0 - uFine) / 256.0;
    vec3 loose = texture(uColor, uColorAt.xy + vGrid * uColorAt.zw + stray).rgb;
    #ifndef FACED
    color = mix(color, loose, 0.8 * near);
    #endif
    if (uHasSoil < 0.5) {
      color *= 1.0 + a.r * 0.8 * f1 + b.r * 0.75 * f2 + c.r * 0.5 * near;
      slope += (a.gb * 0.9 * f1 + b.gb * 0.6 * f2 + c.gb * 0.3 * near) * (uKind < 0.5 || uKind > 2.5 ? 0.38 : 1.0);
    } else {
      // which ground this is, read from the picture's colour and from how steep it is
      float lum = bright(color), top = max(color.r, max(color.g, color.b)), low = min(color.r, min(color.g, color.b));
      float grey = 1.0 - (top - low) / max(top, 1e-3);
      float steep = ramp(0.42, 0.85, length(firm) + (b.r + a.r * 0.5) * 0.25);
      float w0, w1, w2, w4;
      float patches = clamp(0.5 + b.r * 1.5 + c.r * 1.1, 0.0, 1.0);
      if (uKind > 0.5 && uKind < 1.5 && uSoilWay.y > 0.3) { // a living world
        float green = ramp(0.02, 0.22, (color.g - max(color.r, color.b * 1.1)) / max(top, 1e-3) + (0.05 - lum) * 1.2);
        w4 = ramp(0.42, 0.62, lum) * ramp(0.72, 0.88, grey) * uSoilWay.z;
        w2 = ramp(0.16, 0.30, lum) * (1.0 - w4) * (1.0 - green);
        w0 = (1.0 - w4) * (1.0 - w2) * clamp(green * (0.45 + 0.9 * patches), 0.0, 1.0);
        w1 = max(0.0, 1.0 - w0 - w2 - w4);
      } else {
        w0 = 1.0 - patches * 0.75; w1 = patches * 0.75; w2 = 0.0; w4 = 0.0;
        float lone = ramp(0.62, 0.95, patches); w2 = lone * 0.6 * w0; w0 -= w2;
      }
      // only what clearly prevails is drawn: crisper edges, and fewer readings
      float most = max(max(w0, w1), max(w2, w4));
      vec4 pick = max(vec4(0.0), vec4(w0, w1, w2, w4) - 0.62 * most); pick /= pick.x + pick.y + pick.z + pick.w;
      w0 = pick.x; w1 = pick.y; w2 = pick.z; w4 = pick.w;
      vec3 own = vec3(0.0), air = vec3(0.0); vec2 lean = vec2(0.0), leanAir = vec2(0.0);
      float dist = length(vRel), mixer = ramp(0.43, 0.57, 0.5 + c.g * 0.6 + b.r * 0.4);
      if (uThrift > 0.5) mixer = step(0.5, mixer);
      vec2 qx = dFdx(q), qy = dFdy(q);
      float flat_ = 1.0 - steep, close = 1.0 - ramp(25.0, 260.0, dist);
      // close by at its true size; farther off a larger copy keeps the unevenness visible
      if (close > 0.01) {
        lay(0, q, qx, qy, 1.0, mixer, own, lean, w0 * flat_ * close); lay(1, q, qx, qy, 1.0, mixer, own, lean, w1 * flat_ * close);
        lay(2, q, qx, qy, 1.0, mixer, own, lean, w2 * flat_ * close); lay(4, q, qx, qy, 1.0, mixer, own, lean, w4 * flat_ * close);
      }
      if (steep > 0.01) {
        float h = dot(vRel, uAloft);
        vec2 side = abs(firm.x) > abs(firm.y) ? vec2(q.y, h) : vec2(q.x, h);
        lay(3, side, dFdx(side), dFdy(side), 1.0, mixer, own, lean, steep * close); lay(3, side, dFdx(side), dFdy(side), 0.13, 0.0, own, lean, steep * (1.0 - close) );
      }
      float rocky = clamp(steep + (uKind > 0.5 && uKind < 1.5 ? w1 * 0.35 : patches * 0.5), 0.0, 1.0);
      rocky = uThrift > 0.5 ? step(0.5, rocky) : ramp(0.3, 0.7, rocky);
      if (uThrift > 0.5 && close > 0.93) air = vec3(1.0);
      else { lay(5, q, qx, qy, 1.0, mixer, air, leanAir, 1.0 - rocky); lay(6, q, qx, qy, 1.0, mixer, air, leanAir, rocky); }
      air = mix(vec3(bright(air)), air, 0.25);
      own += air * (1.0 - close) * flat_; lean += leanAir * (1.0 - close) * flat_;
      own = mix(own, own * mix(vec3(1.0), air, 0.55), close * flat_);
      lean += leanAir * 0.45 * close * flat_;
      float keep = near * (1.0 - 0.45 * ramp(700.0, 3500.0, dist));
      float shade = pow(max(bright(own), 0.02), 1.0 + 0.55 * ramp(8.0, 90.0, dist));
      vec3 mean = uSoilMean[0].rgb * w0 + uSoilMean[1].rgb * w1 + uSoilMean[2].rgb * w2 + uSoilMean[4].rgb * w4;
      mean = mix(mean, uSoilMean[3].rgb, steep);
      if (uKind > 0.5 && uKind < 1.5 && uSoilWay.y > 0.3) { // bright ground in a warm land is sand, not snow: less glaring, and warmer
        float sand = ramp(0.15, 0.30, lum) * (1.0 - uSoilWay.z) * near * (1.0 - uFine);
        vec3 dry = vec3(1.18, 1.0, 0.74) * (min(lum, 0.24) + max(0.0, lum - 0.24) * 0.42);
        color = mix(color, dry, sand * 0.72); lum = bright(color);
      }
      vec3 tinted = own * mean * (lum / max(bright(mean), 1e-3));
      vec3 made = mix(color * clamp(shade, 0.12, 2.6), tinted, uSoilWay.y * ramp(900.0, 60.0, dist) * ramp(0.32, 0.12, lum));
      // a photograph from an aircraft keeps its own colours and edges; the scan only roughens it where even that turns soft
      vec3 photo = color * mix(1.0, clamp(shade, 0.35, 1.9), ramp(170.0, 12.0, dist) * 0.75);
      photo = mix(photo, made, 0.55 * ramp(45.0, 6.0, dist));
      color = mix(mix(color * (1.0 + c.r * 0.35 * near), made * (1.0 + c.r * 0.3), keep), photo, uFine);
      keep *= mix(1.0, ramp(260.0, 20.0, dist), uFine);
      if (uWorks.x > 0.5) { // ground people have worked on: yards round what is built, and ways between
        float ragged = (b.r * 9.0 + a.r * 2.0), yard = -1e3, road = 1e3;
        for (int i = 0; i < 10; i++) {
          if (float(i) < uWorks.x) yard = max(yard, uYards[i].z - length(q - uYards[i].xy));
          if (float(i) < uWorks.y) {
            vec2 o = q - uRoads[i].xy, way = uRoads[i].zw - uRoads[i].xy;
            road = min(road, length(o - way * clamp(dot(o, way) / max(dot(way, way), 1e-3), 0.0, 1.0)));
          }
        }
        float worn = ramp(-9.0, 5.0, yard + ragged), paved = ramp(4.6, 4.1, road + a.r * 0.5), bank = ramp(9.5, 4.5, road + ragged * 0.35);
        float trust = 1.0 - 0.7 * uFine; // real roads are in the photograph
        worn *= trust; paved *= trust; bank *= trust;
        if (uWorks.z < 1.5) {
          float gs = uSoilMean[1].w * 0.8, grit = scan(vec3(q * gs, 1.0), qx * gs, qy * gs).z;
          color = mix(color, vec3(0.255, 0.232, 0.198) * grit * (1.0 + b.r * 0.35 + c.r * 0.3), max(worn, bank) * 0.9 * near);
          float tar = 0.082 * (1.0 + a.r * 0.5 + b.r * 0.55) * (0.75 + 0.25 * grit);
          color = mix(color, vec3(tar), paved * near);
          slope = mix(slope, slope * 0.35, paved * near);
        } else {
          float pressed = max(worn * 0.55, bank);
          float tread = 0.5 + 0.5 * cos(road * 5.2);
          color *= 1.0 - (uWorks.z > 2.5 ? 0.12 : 0.24) * near * max(pressed * 0.75, paved * (0.55 + 0.45 * tread));
          slope *= 1.0 - 0.5 * pressed * near;
        }
      }
      if (uKind < 0.5) { // without air nothing smooths the ground, and craters come in every size
        vec3 p1 = pit(q + b.gb * 1.2, 4.7, 0.7) * f1, p2 = pit(q * mat2(0.8, 0.6, -0.6, 0.8) + 13.0 + b.gb * 1.4, 23.0, 0.75) * f2, p3 = pit(q * mat2(0.6, -0.8, 0.8, 0.6) + 71.0 + b.gb * 3.0, 118.0, 0.6) * near;
        p2.xy = mat2(0.8, -0.6, 0.6, 0.8) * p2.xy; p3.xy = mat2(0.6, 0.8, -0.8, 0.6) * p3.xy;
        slope += p1.xy + p2.xy + p3.xy + a.gb * 0.75 * f1 + b.gb * 0.32 * f2;
        color *= 1.0 - 0.10 * (p1.z + p2.z + p3.z);
      }
      slope += lean * uSoilWay.x * keep * mix(1.0, 0.55, ramp(300.0, 2500.0, dist));
    }
  }

  float level = dot(up, uSun);
  vec3 n = normalize(up - east * slope.x - north * slope.y);
  float mu0 = max(0.0, dot(n, uSun));
  float mu = max(0.02, dot(n, view));
  vec3 open = eclipse(vP) * ringShadow(vP);
  float shadow = 1.0;
  #ifdef USE_SHADOWMAP
    shadow = getShadowMask();
  #endif
  vec3 light;
  float kind = uVeil.a > 0.5 ? 2.0 : uKind;
  if (kind < 0.5 || kind > 2.5) {
    // bare rock scatters light back evenly across the disc, unlike paper
    float ls = 2.0 * mu0 / (mu0 + mu);
    light = vec3(mix(ls * 0.62, mu0 * 1.25, 0.45)) * ramp(-0.012, 0.012, level) * shadow;
    light += 0.0035 + 0.011 * uDetail * ramp(-0.05, 0.05, level) * (0.6 + 0.4 * dot(n, up)); // what sunlit ground nearby sends back
  } else if (kind < 1.5) {
    float s = max(level, 0.0);
    float air = 1.0 / (s + 0.15 * pow(max(0.02, 93.885 - degrees(acos(clamp(s, 0.0, 1.0)))), -1.253));
    vec3 direct = exp(-uTau * min(air, 38.0));
    direct = mix(direct, vec3(dot(direct, vec3(0.45, 0.4, 0.15))), 0.38); // the lit haze around a low Sun softens its red
    direct *= ramp(-0.02, 0.03, level);
    float cloud = 0.0;
    if (uHasClouds > 0.5) {
      vec2 shift = vec2(dot(uSun, east), -dot(uSun, north)) / max(0.25, level) * 7.0e3 / 6.371e6;
      vec2 at = vec2(uBox.x + vGrid.x * uBox.z, uBox.y + vGrid.y * uBox.w);
      cloud = textureLod(uClouds, at + shift * vec2(0.1592, 0.3183), 1.0).r;
    }
    vec3 soft = uSkyLight * ramp(-0.16, 0.35, level) * (1.0 - 0.35 * cloud);
    light = direct * mu0 * (uPart.z > 0.5 ? 1.0 : shadow) * (1.0 - 0.72 * cloud) * 1.12 * uPart.x
          + soft * uPart.y * (uPart.z > 0.5 ? 2.0 * max(0.0, dot(n, uPatch)) * shadow : 0.72 + 0.28 * dot(n, up));
  } else {
    light = vec3(pow(mu0, 0.86) * pow(mu, 0.16) * 1.12);
  }
  light = light * open + uFill + uGlim * vec3(0.7, 0.85, 1.2) * (0.6 + 0.4 * dot(n, up));
  if (uFire.w > 0.0) { // a burning engine lights the ground around it
    vec3 to = uFire.xyz - vP; float d2 = dot(to, to);
    light += vec3(1.0, 0.47, 0.17) * uFire.w * (0.25 + 0.75 * max(0.0, dot(n, to) / sqrt(d2))) / (d2 + 300.0);
  }
  vec3 outc = color * light * uGain;

  if (water > 0.02 && level > -0.08) {
    vec2 w = vec2(dot(vRel, uEast), dot(vRel, uNorth));
    float calm = 1.0 - ramp(300.0, 9000.0, far);
    vec3 wave = (texture(uNoise, w / 37.0 + uTime * 0.011).rgb - 0.5) + (texture(uNoise, w / 11.0 - uTime * 0.023).rgb - 0.5);
    vec3 wn = normalize(up + (east * wave.g + north * wave.b) * 0.22 * calm);
    vec3 h = normalize(view + uSun);
    float f = 0.02 + 0.98 * pow(max(0.0, 1.0 - max(0.0, dot(wn, view))), 5.0);
    float rough = mix(0.34, 0.16, calm);
    float spec = ggx(max(0.0, dot(wn, h)), rough) * f * max(0.0, level) * (uPart.z > 0.5 ? 1.0 : shadow) * uPart.x;
    outc += water * (spec * exp(-uTau * 2.0) * open * 1.7 + f * uSkyLight * 0.9 * ramp(-0.05, 0.3, level) * open);
  }
  if (uHasNight > 0.5) {
    vec3 lamp = texture(uNight, uNightAt.xy + vGrid * uNightAt.zw).rgb;
    lamp = max(lamp - vec3(0.045, 0.05, 0.10), 0.0);
    // one pixel of that map is half a kilometre: close up it would paint whole fields with light
    outc += lamp * vec3(1.35, 1.05, 0.72) * mix(0.10, 1.9, ramp(4.0e3, 1.2e5, far)) * ramp(0.06, -0.14, level);
  }
  gl_FragColor = vec4(outc, 1.0);
}
`;

/** One pass over the finished picture that adds the air and clouds of the nearest world. */
export const AIR_FRAG = /* glsl */ `${RAMP}
varying vec2 vUv;
uniform sampler2D tColor; uniform sampler2D tDepth;
uniform vec3 uNearFar;        // near, far, 1 when reversed / 0 when logarithmic
uniform vec2 uTan;
uniform mat3 uView;           // camera axes to the world's axes
uniform vec3 uEyeKm;          // stretched so that the world is a ball
uniform float uStretch;
uniform float uRadius; uniform float uTop;
uniform vec3 uSun; uniform vec3 uOpen;
uniform vec3 uRay; uniform vec3 uDust; uniform vec3 uDustLoss; uniform vec3 uOzone;
uniform vec3 uScale;          // height scale of gas, of dust, forwardness of dust
uniform float uPower;
uniform sampler2D uClouds; uniform float uCloudKm; uniform float uHasClouds; uniform sampler2D uNoise;
uniform float uPixel; uniform float uSeed; uniform float uDeep; // steps through clouds that have depth, 0 for a sheet
${NOISE}

float chapman(float x, float h, float c){
  float k = sqrt(x + h);
  if (c >= 0.0) return k / (k * c + 1.0) * exp(-h);
  float x0 = max(1.0, sqrt(max(0.0, 1.0 - c * c)) * (x + h)); // straight through the middle of the world is still through the world
  return max(0.0, 2.0 * sqrt(x0) * exp(min(60.0, x - x0)) - k / (1.0 - k * c) * exp(-h));
}
vec3 toSun(vec3 p, float r){
  float c = dot(p, uSun) / r, h = r - uRadius;
  float gas = chapman(uRadius / uScale.x, h / uScale.x, c) * uScale.x;
  float dust = chapman(uRadius / uScale.y, h / uScale.y, c) * uScale.y;
  return exp(-(uRay * gas + uDustLoss * dust + uOzone * min(gas, 260.0)));
}
vec2 ball(vec3 o, vec3 d, float r){
  float a = dot(d, d), b = dot(o, d), c = dot(o, o) - r * r, q = b * b - a * c;
  if (q < 0.0) return vec2(1.0, -1.0);
  q = sqrt(q);
  return vec2(-b - q, -b + q) / a;
}
float cover(vec3 p, float lod, float t){
  vec3 n = normalize(p);
  float lon = atan(n.y, n.x);
  vec2 at = vec2(lon * 0.159155 + 0.5, 0.5 - asin(clamp(n.z, -1.0, 1.0)) * 0.31831);
  float c = textureLod(uClouds, at, lod).r;
  // the satellite map is about 10 km per pixel; finer wisps are drawn (illustrative)
  float close = 1.0 - ramp(300.0, 5000.0, t);
  if (close > 0.0) {
    vec2 q = vec2(lon * cos(asin(clamp(n.z, -1.0, 1.0))), asin(clamp(n.z, -1.0, 1.0))) * 6371.0;
    float l2 = max(0.0, lod - 1.0);
    float f = textureLod(uNoise, q / 190.0, l2).r * 0.5 + textureLod(uNoise, q / 47.0, l2).r * 0.3 + textureLod(uNoise, q / 13.0, l2).r * 0.2;
    c = mix(c, ramp(0.0, 0.62, c * 1.25 - (1.0 - f) * 0.42), close);
  }
  return c;
}

const float FLOOR = 1.3, ROOF = 4.6; // km, between which the drawn clouds stand
float billow(vec2 q, float z, float s, float lod){
  float f = floor(z), k = z - f;
  return mix(textureLod(uNoise, q / s + f * 0.37, lod).r, textureLod(uNoise, q / s + (f + 1.0) * 0.37, lod).r, k * k * (3.0 - 2.0 * k));
}
/** How thick the cloud is here: the measured map says where, the shape is drawn. */
float puff(vec2 q, float h, float c, float lod){
  float n = billow(q + h * vec2(1.9, 0.8), h * 5.0, 9.0, lod) * 0.58 + billow(q + 3.7 - h * vec2(0.7, 1.6), h * 13.0, 2.7, lod + 1.0) * 0.42;
  float body = c * 1.35 - 0.30 - 0.50 * h * h - 0.35 * ramp(0.12, 0.0, h);
  return clamp((body + (n - 0.5) * 1.5) * 2.6, 0.0, 1.0);
}
/** Light and cover of the clouds along a ray, and how far away they are. */
vec4 heap(vec3 dir, float t1, float shift, vec3 sun, vec3 soft, float mu, out float where){
  where = -1.0;
  vec2 lower = ball(uEyeKm, dir, uRadius + FLOOR), upper = ball(uEyeKm, dir, uRadius + ROOF);
  float r = length(uEyeKm), a, b;
  if (upper.y <= 0.0) return vec4(0.0);
  if (r < uRadius + FLOOR) { a = lower.y; b = upper.y; }
  else { a = max(0.0, upper.x); b = lower.x > 0.0 && lower.y > lower.x ? lower.x : upper.y; }
  b = min(min(b, t1), a + 45.0);
  if (b <= a) return vec4(0.0);
  // among the clouds and just above them the nearest ones open up, or a low flight would show nothing but white
  float near_ = ramp(0.7, 1.4, r - uRadius) * ramp(16.0, 9.0, r - uRadius);
  float go = (b - a) / uDeep, clear = 1.0, seen = 0.0, sum = 0.0; vec3 light = vec3(0.0);
  float g = 0.55, ahead = 0.55 + 0.45 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5) * 0.35;
  for (float i = 0.0; i < uDeep; i += 1.0) {
    float t = a + (i + shift) * go;
    vec3 p = uEyeKm + dir * t; float pr = length(p); vec3 n = p / pr;
    float lat = asin(clamp(n.z, -1.0, 1.0)), lon = atan(n.y, n.x), h = clamp((pr - uRadius - FLOOR) / (ROOF - FLOOR), 0.0, 1.0);
    vec2 q = vec2(lon * cos(lat), lat) * 6371.0;
    float lod = clamp(log2(t * uPixel * 28.0) , 0.0, 5.0);
    float c = textureLod(uClouds, vec2(lon * 0.159155 + 0.5, 0.5 - lat * 0.31831), 0.0).r;
    c = clamp(c * 1.2 + (textureLod(uNoise, q / 47.0, 0.0).r - 0.5) * 0.7 * ramp(0.0, 0.25, c), 0.0, 1.0);
    c *= near_ > 0.0 ? mix(1.0, ramp(2.5, 17.0, t), near_) : 1.0;
    if (c < 0.1) continue;
    float d = puff(q, h, c, lod);
    if (d < 0.01) continue;
    vec3 east = vec3(-n.y, n.x, 0.0) / max(length(n.xy), 1e-4), north = cross(n, east);
    float up = max(dot(uSun, n), 0.08);
    vec2 way = vec2(dot(uSun, east), dot(uSun, north)) / up;
    float reach = 0.55, tau = 2.2 * (d * 0.3 + puff(q + way * min(reach, 0.6) * 0.6, min(1.0, h + reach / (ROOF - FLOOR)), c, lod + 0.5) * (1.0 - h) * 1.7);
    float lit = 0.62 * exp(-tau) + 0.38 * exp(-tau * 0.22);
    float gone = 1.0 - exp(-d * 3.4 * go);
    light += clear * gone * (sun * lit * ahead * 1.25 + soft * mix(0.55, 1.15, h));
    seen += clear * gone * t; sum += clear * gone;
    clear *= 1.0 - gone;
    if (clear < 0.02) break;
  }
  if (sum < 0.003) return vec4(0.0);
  where = seen / sum;
  return vec4(light / sum, sum);
}

void main(){
  vec4 base = texture2D(tColor, vUv);
  vec3 cam = vec3((vUv * 2.0 - 1.0) * uTan, -1.0);
  float stretch = length(cam);
  vec3 dir = uView * (cam / stretch);
  dir.z *= uStretch;
  vec2 shell = ball(uEyeKm, dir, uRadius + uTop);
  if (shell.y <= 0.0) { gl_FragColor = base; return; }
  float d = texture2D(tDepth, vUv).r;
  float z = uNearFar.z > 0.5 ? uNearFar.x * uNearFar.y / (d * (uNearFar.y - uNearFar.x) + uNearFar.x) : exp2(d * log2(uNearFar.y + 1.0)) - 1.0;
  float surface = z * stretch * 1e-3;
  if (uNearFar.z > 0.5 ? d <= 0.0 : d >= 1.0) surface = 1e12;
  float t0 = max(0.0, shell.x), t1 = min(shell.y, surface);
  if (t1 <= t0) { gl_FragColor = base; return; }
  vec2 solid = ball(uEyeKm, dir, uRadius - (length(uEyeKm) > uRadius + 250.0 ? 0.4 : 12.0));
  if (solid.y > 0.0 && solid.x > 0.0) t1 = min(t1, solid.x);

  float tc = -1.0;
  if (uHasClouds > 0.5) {
    vec2 c = ball(uEyeKm, dir, uRadius + uCloudKm);
    if (c.y > 0.0) tc = c.x > 0.0 ? c.x : c.y;
    // from afar the depth picture is off by kilometres; only from close by may a mountain stand above the clouds
    if (tc > t1 + tc * 0.004) tc = -1.0;
    else tc = min(tc, t1);
  }
  float shift = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uSeed);
  // from the ground up to some tens of kilometres the clouds have depth; from farther away the measured map is enough
  float eyeUp = length(uEyeKm) - uRadius;
  float deep = uHasClouds > 0.5 && uDeep > 0.5 ? ramp(90.0, 45.0, eyeUp) : 0.0;
  vec4 stack = vec4(0.0);
  if (deep > 0.0) {
    vec3 here = normalize(uEyeKm); float level = dot(here, uSun);
    float at;
    stack = heap(dir, t1, shift, toSun(here * (uRadius + 3.0), uRadius + 3.0) * ramp(-0.06, 0.1, level), vec3(0.13, 0.19, 0.29) * 1.5 * ramp(-0.12, 0.3, level), dot(normalize(dir), uSun), at);
    stack.a *= deep;
    if (deep > 0.99) tc = at; else if (tc < 0.0) tc = at;
    if (tc > t1) tc = -1.0;
  }
  float mu = dot(normalize(dir), uSun);
  float g = uScale.z;
  float pGas = 0.0596831 * (1.0 + mu * mu);
  float pDust = 0.0795775 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5);
  vec3 depth = vec3(0.0), glow = vec3(0.0);
  float kept = 1.0;
  float last = t0;
  bool inside = shell.x < 0.0;
  for (int i = 0; i < STEPS; i++) {
    float f = (float(i) + 1.0) / float(STEPS);
    float next = t0 + (t1 - t0) * (inside ? f * f : f);
    if (tc > last && tc <= next) {
      vec3 p = uEyeKm + dir * tc;
      float r = length(p);
      vec3 pn = p / r;
      float face = abs(dot(pn, normalize(dir)));
      float lod = clamp(log2(tc * uPixel / 9.8 / sqrt(max(face, 0.03))), 0.0, 8.0);
      float c = cover(p, lod, tc);
      c = 1.0 - pow(1.0 - min(c, 0.985), 0.55 + 0.45 / max(0.25, face));
      float level = dot(pn, uSun);
      vec3 sun = toSun(p, r) * ramp(-0.06, 0.1, level);
      bool under = length(uEyeKm) < uRadius + uCloudKm;
      float lit = under ? 0.42 + 0.35 * pow(max(mu, 0.0), 8.0) * (1.0 - c) : 0.30 + 0.80 * max(0.0, level);
      vec3 cloud = (sun * lit + vec3(0.13, 0.19, 0.29) * ramp(-0.12, 0.3, level)) * uOpen * 1.05 + vec3(0.0016, 0.0019, 0.0026);
      if (deep > 0.0) {
        float sheet = c * (1.0 - deep), all = sheet + stack.a * (1.0 - sheet);
        cloud = (cloud * sheet + (stack.rgb * uOpen * 1.05 + vec3(0.0016, 0.0019, 0.0026)) * stack.a * (1.0 - sheet)) / max(all, 1e-4);
        c = all;
      }
      glow += kept * exp(-depth) * cloud * c / max(uPower, 1e-3) ;
      kept *= 1.0 - c;
    }
    float step = next - last;
    vec3 p = uEyeKm + dir * (last + step * (0.35 + 0.3 * shift));
    float r = length(p);
    float h = max(0.0, r - uRadius);
    float gas = exp(-h / uScale.x) * step, dust = exp(-h / uScale.y) * step;
    vec3 od = uRay * gas + uDustLoss * dust + uOzone * gas;
    vec3 sun = toSun(p, r);
    vec3 seen = exp(-(depth + od * 0.5)) * kept;
    float level = dot(p, uSun) / r;
    vec3 soft = 0.045 * ramp(-0.28, 0.35, level) * (vec3(0.6) + 0.4 * sun);
    glow += seen * ((sun * pGas + soft) * uRay * gas + (sun * pDust + soft) * uDust * dust);
    depth += od;
    last = next;
  }
  vec3 through = exp(-depth) * kept;
  gl_FragColor = vec4(base.rgb * through + glow * uPower * uOpen, 1.0);
}
`;

export const SCREEN_VERT = /* glsl */ `
varying vec2 vUv;
void main(){ vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

/** Creases and corners catch less light: worked out from the depth picture. */
export const CREASE_FRAG = /* glsl */ `
varying vec2 vUv; uniform sampler2D tDepth; uniform vec3 uNearFar; uniform vec2 uTan; uniform vec2 uTexel; uniform float uFocal; uniform float uSeed;
vec2 snap(vec2 at){ return (floor(at / uTexel) + 0.5) * uTexel; } // always the middle of a depth pixel, or rows of them flicker between two neighbours
float deep(vec2 at){ float d = texture2D(tDepth, at).r; return uNearFar.z > 0.5 ? (d <= 0.0 ? 1e9 : uNearFar.x * uNearFar.y / (d * (uNearFar.y - uNearFar.x) + uNearFar.x)) : (d >= 1.0 ? 1e9 : exp2(d * log2(uNearFar.y + 1.0)) - 1.0); }
vec3 spot(vec2 at, float z){ return vec3((at * 2.0 - 1.0) * uTan * z, -z); }
void main(){
  vec2 here = snap(vUv);
  float z = deep(here);
  if (z > 2500.0) { gl_FragColor = vec4(1.0, 0.0, 0.0, 1.0); return; }
  vec3 p = spot(here, z);
  vec2 ex = vec2(uTexel.x, 0.0), ey = vec2(0.0, uTexel.y);
  float l = deep(here - ex), r = deep(here + ex), b = deep(here - ey), t = deep(here + ey);
  vec3 dx = abs(l - z) < abs(r - z) ? p - spot(here - ex, l) : spot(here + ex, r) - p;
  vec3 dy = abs(b - z) < abs(t - z) ? p - spot(here - ey, b) : spot(here + ey, t) - p;
  vec3 n = normalize(cross(dx, dy));
  float reach = clamp(z * 0.035, 0.35, 9.0), wide = min(reach * uFocal / z, 90.0);
  float turn = 6.2831853 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uSeed), sum = 0.0;
  for (int i = 0; i < 11; i++) {
    float k = (float(i) + 0.5) / 11.0, a = turn + float(i) * 2.3999632;
    vec2 at = snap(here + vec2(cos(a), sin(a)) * uTexel * wide * k);
    vec3 v = spot(at, deep(at)) - p;
    float vv = dot(v, v), vn = dot(v, n) - 0.16 * sqrt(vv) - 0.0015 * z;
    float f = max(0.0, reach * reach - vv);
    sum += f * f * f * max(0.0, vn) / (vv + 0.01 * reach * reach);
  }
  float s6 = reach * reach * reach; s6 *= s6;
  float open = max(0.0, 1.0 - sum * 5.0 * reach / (s6 * 11.0) * 1.25);
  gl_FragColor = vec4(mix(open, 1.0, smoothstep(1200.0, 2500.0, z)), z, 0.0, 1.0);
}
`;
export const CREASE_MIX_FRAG = /* glsl */ `
varying vec2 vUv; uniform sampler2D tColor; uniform sampler2D tCrease; uniform vec2 uTexel;
void main(){
  vec4 c = texture2D(tColor, vUv); vec2 m = texture2D(tCrease, vUv).rg; float sum = m.r, w = 1.0;
  for (int y = -2; y <= 1; y++) for (int x = -2; x <= 1; x++) {
    vec2 s = texture2D(tCrease, vUv + (vec2(float(x), float(y)) + 0.5) * uTexel).rg;
    float k = 1.0 / (0.02 + abs(s.g - m.g) / max(m.g, 0.1) * 8.0); sum += s.r * k; w += k;
  }
  float o = sum / w;
  gl_FragColor = vec4(c.rgb * mix(vec3(o), vec3(1.0), 0.25), c.a);
}
`;
/** Average of all passes so far. */
export const GATHER_FRAG = /* glsl */ `
varying vec2 vUv; uniform sampler2D tColor; uniform sampler2D tMore; uniform float uShare;
void main(){ vec3 n = texture2D(tColor, vUv).rgb; if (!(n.r + n.g + n.b >= 0.0)) n = vec3(0.0); n = min(n, vec3(60.0)); gl_FragColor = vec4(uShare >= 1.0 ? n : mix(texture2D(tMore, vUv).rgb, n, uShare), 1.0); }
`;

export const DOWN_FRAG = /* glsl */ `${RAMP}
varying vec2 vUv; uniform sampler2D tColor; uniform vec2 uTexel; uniform float uFirst;
void main(){
  vec3 c = texture2D(tColor, vUv).rgb * 4.0;
  c += texture2D(tColor, vUv + uTexel * vec2(-1.0, -1.0)).rgb + texture2D(tColor, vUv + uTexel * vec2(1.0, -1.0)).rgb;
  c += texture2D(tColor, vUv + uTexel * vec2(-1.0, 1.0)).rgb + texture2D(tColor, vUv + uTexel * vec2(1.0, 1.0)).rgb;
  c /= 8.0;
  if (!(c.r + c.g + c.b >= 0.0)) c = vec3(0.0); // one bad pixel must not spread into a glare
  if (uFirst > 0.0) { float m = max(c.r, max(c.g, c.b)); c *= ramp(uFirst, uFirst * 2.4, m); c = min(c, vec3(24.0)); }
  gl_FragColor = vec4(c, 1.0);
}
`;

export const UP_FRAG = /* glsl */ `
varying vec2 vUv; uniform sampler2D tColor; uniform sampler2D tMore; uniform vec2 uTexel; uniform float uSpread;
void main(){
  vec3 c = vec3(0.0);
  c += texture2D(tMore, vUv + uTexel * vec2(-1.0, 0.0)).rgb * 2.0 + texture2D(tMore, vUv + uTexel * vec2(1.0, 0.0)).rgb * 2.0;
  c += texture2D(tMore, vUv + uTexel * vec2(0.0, -1.0)).rgb * 2.0 + texture2D(tMore, vUv + uTexel * vec2(0.0, 1.0)).rgb * 2.0;
  c += texture2D(tMore, vUv + uTexel * vec2(-1.0, -1.0)).rgb + texture2D(tMore, vUv + uTexel * vec2(1.0, -1.0)).rgb;
  c += texture2D(tMore, vUv + uTexel * vec2(-1.0, 1.0)).rgb + texture2D(tMore, vUv + uTexel * vec2(1.0, 1.0)).rgb;
  c += texture2D(tMore, vUv).rgb * 4.0;
  gl_FragColor = vec4(texture2D(tColor, vUv).rgb + c / 16.0 * uSpread, 1.0);
}
`;

export const FINISH_FRAG = /* glsl */ `
varying vec2 vUv; uniform sampler2D tColor; uniform sampler2D tGlow; uniform float uGlow; uniform float uExposure; uniform float uFade; uniform vec2 uTexel; uniform float uCrisp;
vec3 aces(vec3 v){
  v = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777) * v;
  vec3 a = v * (v + 0.0245786) - 0.000090537, b = v * (0.983729 * v + 0.4329510) + 0.238081;
  return clamp(mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602) * (a / b), 0.0, 1.0);
}
void main(){
  vec3 c = texture2D(tColor, vUv).rgb;
  if (uCrisp > 0.0) { // drawn smaller while moving: win back some sharpness, without halos
    vec3 l = texture2D(tColor, vUv - vec2(uTexel.x, 0.0)).rgb, r = texture2D(tColor, vUv + vec2(uTexel.x, 0.0)).rgb, d = texture2D(tColor, vUv - vec2(0.0, uTexel.y)).rgb, u = texture2D(tColor, vUv + vec2(0.0, uTexel.y)).rgb;
    vec3 low = min(c, min(min(l, r), min(d, u))), high = max(c, max(max(l, r), max(d, u)));
    c = clamp(c + (c - (l + r + d + u) * 0.25) * uCrisp, low, high);
  }
  if (uGlow > 0.0) c += texture2D(tGlow, vUv).rgb * uGlow;
  c = aces(c * uExposure * 1.55);
  c = mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  gl_FragColor = vec4((c + (n - 0.5) / 255.0) * uFade, 1.0);
}
`;

export const STAR_VERT = /* glsl */ `${RAMP}
attribute vec2 light;         // magnitude, colour index
uniform float uSize; uniform float uShow;
varying vec3 vColor;
vec3 tint(float bv){
  float t = clamp((bv + 0.4) / 2.4, 0.0, 1.0);
  return mix(mix(vec3(0.62, 0.74, 1.0), vec3(1.0, 0.98, 0.94), ramp(0.0, 0.35, t)), vec3(1.0, 0.70, 0.42), ramp(0.35, 0.9, t));
}
void main(){
  gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position * 1.0e3, 1.0);
  float f = pow(10.0, -0.4 * light.x);
  float size = clamp(1.25 + 2.1 * pow(f, 0.34), 1.3, 5.5) * uSize;
  gl_PointSize = size;
  vColor = tint(light.y) * min(9.0, 5.2 * pow(f, 0.62) + 0.035) * uShow * 2.6 / max(1.0, size * 0.62);
}
`;
export const STAR_FRAG = /* glsl */ `
varying vec3 vColor;
void main(){ vec2 p = gl_PointCoord * 2.0 - 1.0; float r = dot(p, p); if (r > 1.0) discard; gl_FragColor = vec4(vColor * exp(-r * 3.2), 1.0); }
`;

export const SPHERE_VERT = /* glsl */ `
varying vec3 vDir;
void main(){ vDir = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position * 1.0e3, 1.0); }
`;
export const MILKY_FRAG = /* glsl */ `
varying vec3 vDir; uniform sampler2D uMap; uniform float uShow;
void main(){
  vec3 d = normalize(vDir);
  float u = 0.5 - atan(d.y, d.x) * 0.159155;
  vec2 at = vec2(u, 0.5 - asin(clamp(d.z, -1.0, 1.0)) * 0.31831);
  vec3 c = textureLod(uMap, at, 0.0).rgb;
  gl_FragColor = vec4(c * (0.045 + 0.20 * c) * uShow, 1.0);
}
`;

export const SUN_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec2 vAt;
void main(){ vAt = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  #include <logdepthbuf_vertex>
  gl_Position *= 1.0e-6; // same picture, but products of huge distances stay within 32 bits
}
`;
export const SUN_FRAG = /* glsl */ `${RAMP}
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec2 vAt; uniform vec3 uTint; uniform float uTime; uniform float uNearby; uniform sampler2D uNoise; uniform mat3 uTurn;
void main(){
  #include <logdepthbuf_fragment>
  float r = length(vAt);
  float edge = fwidth(r);
  if (r > 1.0 + edge) discard;
  float mu = sqrt(max(0.0, 1.0 - r * r));
  vec3 limb = vec3(0.30, 0.22, 0.16) + vec3(0.70, 0.78, 0.84) * pow(max(mu, 1e-3), 0.55);
  vec3 c = vec3(1.0, 0.86, 0.66) * limb;
  if (uNearby > 0.0) {
    vec3 n = uTurn * vec3(vAt, mu);
    vec2 q = vec2(atan(n.y, n.x) * 0.95493, asin(clamp(n.z, -1.0, 1.0)) * 0.95493);
    float a = texture(uNoise, q * 3.0 + uTime * 0.0011).r, b = texture(uNoise, q * 11.0 - uTime * 0.0023).r, d = texture(uNoise, q * 1.1 + 0.3).r;
    float cell = 0.6 * a + 0.4 * b;
    c = mix(c, c * (0.62 + 0.8 * cell) * mix(vec3(1.0, 0.72, 0.42), vec3(1.0), ramp(0.35, 0.6, cell)) * (1.0 - 0.7 * ramp(0.70, 0.78, d)), uNearby);
  }
  float strong = mix(38.0, 2.3, uNearby);
  gl_FragColor = vec4(c * uTint * strong, ramp(1.0 + edge, 1.0 - edge, r));
}
`;
export const GLOW_FRAG = /* glsl */ `
varying vec2 vAt; uniform vec3 uTint; uniform float uShow; uniform float uCore; uniform float uRays;
void main(){
  float r = length(vAt);
  if (r > 1.0) discard;
  float fall = pow(1.0 - r, 3.0);
  float halo = 0.09 * fall / (0.02 + r * 1.9) + 0.35 * exp(-r * r * 220.0);
  float ray = 0.0;
  float a = atan(vAt.y, vAt.x);
  ray += pow(abs(cos(a * 3.0)), 160.0) * 0.05 * fall / (0.05 + r);
  gl_FragColor = vec4(uTint * vec3(1.0, 0.90, 0.76) * (halo + ray * uRays) * uShow * uCore, 1.0);
}
`;
export const PLAIN_VERT = /* glsl */ `
varying vec2 vAt;
void main(){ vAt = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0) * 1.0e-6; }
`;

export const RING_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec3 vP;
void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  #include <logdepthbuf_vertex>
  gl_Position *= 1.0e-6; // same picture, but products of huge distances stay within 32 bits
}
`;
export const RING_FRAG = /* glsl */ `${RAMP}
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec3 vP; uniform sampler2D uRing; uniform vec4 uRingSpan; uniform vec3 uSun; uniform vec3 uEye; uniform float uA; uniform float uFlat;
void main(){
  #include <logdepthbuf_fragment>
  float r = length(vP.xy);
  float u = (r - uRingSpan.x) / (uRingSpan.y - uRingSpan.x);
  if (u < 0.0 || u > 1.0) discard;
  float a = texture(uRing, vec2(u, 0.5)).r;
  // the planet's own shadow
  vec3 s = vec3(uSun.xy, uSun.z * uFlat), p = vec3(vP.xy, vP.z * uFlat);
  float b = dot(p, s) / dot(s, s);
  float miss = length(p - s * b);
  float shade = b < 0.0 ? ramp(uA * 0.985, uA * 1.012, miss) : 1.0;
  vec3 v = normalize(uEye - vP);
  bool same = v.z * uSun.z > 0.0;
  float seen = 1.0 - pow(max(1e-3, 1.0 - a), clamp(0.6 / max(0.06, abs(v.z)), 0.7, 5.0));
  vec3 tan_ = mix(vec3(0.70, 0.62, 0.50), vec3(1.0, 0.90, 0.74), ramp(0.1, 0.8, a));
  float light = same ? 1.05 : 0.34 * (1.0 - a) + 0.05;
  float fine = fwidth(u);
  seen *= clamp(u / fine, 0.0, 1.0) * clamp((1.0 - u) / fine, 0.0, 1.0);
  gl_FragColor = vec4(tan_ * light * shade + tan_ * 0.012, seen);
}
`;

export const DOT_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
attribute vec3 tint; attribute float size; varying vec3 vTint; varying float vSize;
void main(){ vTint = tint; vSize = size; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_PointSize = size;
  #include <logdepthbuf_vertex>
  gl_Position *= 1.0e-6; // same picture, but products of huge distances stay within 32 bits
}
`;
export const DOT_FRAG = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec3 vTint; varying float vSize;
void main(){
  #include <logdepthbuf_fragment>
  vec2 p = gl_PointCoord * 2.0 - 1.0; float r = dot(p, p); if (r > 1.0 || vSize <= 0.0) discard;
  gl_FragColor = vec4(vTint * exp(-r * 2.4) * 1.6, 1.0); }
`;

export const LINE_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
attribute float along; varying float vAlong; varying float vDepth;
void main(){ vAlong = along; vec4 mv = modelViewMatrix * vec4(position, 1.0); vDepth = -mv.z; gl_Position = projectionMatrix * mv;
  #include <logdepthbuf_vertex>
  gl_Position *= 1.0e-6; // same picture, but products of huge distances stay within 32 bits
}
`;
export const LINE_FRAG = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_fragment>
varying float vAlong; varying float vDepth; uniform vec3 uTint; uniform float uShow; uniform float uHead; uniform float uTrail;
void main(){
  #include <logdepthbuf_fragment>
  float behind = fract(uHead - vAlong + 1.0);
  float a = uTrail > 0.5 ? mix(1.0, 0.16, behind) : 1.0;
  if (uTrail < -0.5) a = vAlong <= uHead ? 1.0 : 0.28;
  gl_FragColor = vec4(uTint * a * uShow, 1.0);
}
`;

/** A flame with a body: the eye's ray is followed through it. Units: radius 1 at its widest, length 1. */
export const PLUME_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec3 vAt;
void main(){ vAt = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  #include <logdepthbuf_vertex>
}
`;
export const PLUME_FRAG = /* glsl */ `${RAMP}
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec3 vAt; uniform vec3 uEyeAt; uniform float uTime; uniform float uShow; uniform float uThin; uniform float uGround; uniform vec2 uSize; uniform sampler2D uNoise; uniform float uSeed;
void main(){
  #include <logdepthbuf_fragment>
  vec3 dir = normalize(vAt - uEyeAt);
  // until it leaves the box again, or meets the ground
  float go = min(min((sign(dir.x) - vAt.x) / (dir.x + 1e-6 * sign(dir.x)), (sign(dir.z) - vAt.z) / (dir.z + 1e-6 * sign(dir.z))), ((dir.y > 0.0 ? 0.0 : -1.0) - vAt.y) / (dir.y + 1e-6 * sign(dir.y)));
  if (dir.y < 0.0) go = min(go, (-uGround - vAt.y) / dir.y);
  if (go <= 0.0) discard;
  float shift = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uSeed), step = go / 18.0;
  float thick = length(dir * vec3(uSize.x, uSize.y, uSize.x)) / uSize.x * step; // in widths of the flame
  vec3 sum = vec3(0.0);
  vec3 outer = mix(vec3(1.0, 0.36, 0.09), vec3(0.42, 0.52, 1.0), uThin * 0.8), inner = mix(vec3(1.0, 0.80, 0.52), vec3(0.80, 0.86, 1.0), uThin * 0.7);
  for (int i = 0; i < 18; i++) {
    vec3 p = vAt + dir * step * (float(i) + shift);
    float y = -p.y, r = length(p.xz);
    if (y < 0.0) continue;
    float splash = uGround < 1.0 ? ramp(0.16, 0.0, uGround - y) : 0.0; // against the ground it spreads
    float wide = mix(mix(0.34, 0.60, pow(y, 0.6)), mix(0.22, 0.98, sqrt(y)), uThin) + splash * 0.42;
    float turn = atan(p.z, p.x) * 0.31831;
    float n = texture(uNoise, vec2(turn + r * 0.3, y * uSize.y / uSize.x * 0.055 - uTime * 1.9)).r * 0.65 + texture(uNoise, vec2(turn * 3.0 - r, y * uSize.y / uSize.x * 0.16 - uTime * 3.7)).r * 0.35;
    float edge = r / wide + (n - 0.5) * mix(0.35, 1.25, y) * (1.0 - uThin * 0.7);
    float body = ramp(1.0, 0.25, edge), core = ramp(0.55, 0.0, edge);
    float fade = pow(max(0.0, 1.0 - y), mix(1.1, 1.9, uThin));
    float beads = 1.0 + 1.3 * (1.0 - uThin) * pow(0.5 + 0.5 * cos(y * uSize.y / uSize.x * 2.6), 4.0) * ramp(0.4, 0.05, y) * core;
    sum += (outer * body * 0.9 + inner * core * 3.2 * beads * ramp(1.0, 0.15, y)) * fade * thick;
  }
  gl_FragColor = vec4(sum * uShow * mix(6.0, 0.9, uThin), 1.0);
}
`;

export const PUFF_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
attribute vec4 place; attribute vec2 look; varying vec2 vAt; varying vec2 vLook; varying vec3 vSun; varying vec3 vFire;
uniform vec3 uSunWay; uniform vec4 uFlame; uniform vec3 uTop;
void main(){
  vAt = position.xy; vLook = look;
  vec4 mv = modelViewMatrix * vec4(place.xyz, 1.0);
  vSun = mat3(viewMatrix) * uSunWay;
  vec3 to = (modelViewMatrix * vec4(uFlame.xyz, 1.0)).xyz - mv.xyz; float d = max(length(to), place.w * 0.6);
  vFire = to / d * uFlame.w * min(1.0, 900.0 / (d * d + 60.0));
  mv.xy += position.xy * place.w;
  gl_Position = projectionMatrix * mv;
  #include <logdepthbuf_vertex>
}
`;
export const PUFF_FRAG = /* glsl */ `${RAMP}
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec2 vAt; varying vec2 vLook; varying vec3 vSun; varying vec3 vFire; uniform vec3 uTint; uniform vec3 uSunTint; uniform vec3 uSoft; uniform sampler2D uNoise;
void main(){
  #include <logdepthbuf_fragment>
  vec3 a = texture(uNoise, vAt * 0.21 + vLook.y).rgb - 0.5, b = texture(uNoise, vAt * 0.66 + vLook.y * 3.1).rgb - 0.5;
  float r = length(vAt) + a.r * 0.75 + b.r * 0.42;
  float show = ramp(0.98, 0.42, r) * vLook.x;
  if (show < 0.004 || length(vAt) > 0.995) discard;
  vec3 n = normalize(vec3(vAt * 1.15 - (a.gb * 2.2 + b.gb * 1.5), sqrt(max(0.05, 1.0 - dot(vAt, vAt)))));
  float s = dot(n, vSun);
  float lit = (0.22 + 0.78 * ramp(-0.35, 0.95, s)) * (0.86 + 0.5 * b.r + 0.4 * a.r) + 0.35 * ramp(0.75, 1.0, -vSun.z) * ramp(0.5, 0.95, r); // bright rims against the Sun
  vec3 fire = vec3(1.0, 0.42, 0.13) * max(0.0, dot(n, normalize(vFire + 1e-6)) * 0.6 + 0.4) * length(vFire);
  gl_FragColor = vec4(uTint * (uSunTint * lit + uSoft * (0.75 + 0.25 * n.y) + fire), show);
}
`;
