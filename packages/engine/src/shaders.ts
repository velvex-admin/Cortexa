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
uniform vec3 uAnchor;

void main(){
  vGrid = grid;
  vP = uCentre + position;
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
${SHADE}
uniform vec3 uEye;            // camera, in the world's axes
uniform sampler2D uColor; uniform vec4 uColorAt;
uniform sampler2D uSlope; uniform vec4 uSlopeAt; uniform float uHasSlope;
uniform sampler2D uWater; uniform float uHasWater;
uniform sampler2D uNight; uniform vec4 uNightAt; uniform float uHasNight;
uniform sampler2D uClouds; uniform float uHasClouds; uniform vec4 uBox; // west, north, wide, tall
uniform sampler2D uNoise; uniform vec3 uEast; uniform vec3 uNorth; uniform float uDetail;
uniform float uKind;          // 0 bare, 1 with air, 2 cloud tops, 3 ice
uniform vec3 uTau;            // how strongly the air reddens low sunlight
uniform vec3 uSkyLight;
uniform float uGain;
uniform float uTime;
uniform float uFill;
uniform float uGlim;           // starlight, so that a night on the ground is not black
uniform vec4 uVeil;           // colour of a closed cloud deck, and how closed it is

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

  // close to the ground no photograph is sharp enough: a drawn grain takes over (illustrative)
  float near = uDetail * (1.0 - ramp(900.0, 5200.0, length(vRel)));
  if (near > 0.0 && water < 0.5) {
    vec2 q = vec2(dot(vRel, uEast), dot(vRel, uNorth));
    vec3 a = texture(uNoise, q / 9.0).rgb - 0.5, b = texture(uNoise, q / 61.0 + 0.37).rgb - 0.5, c = texture(uNoise, q / 420.0 + 0.71).rgb - 0.5;
    float f1 = near * (1.0 - ramp(25.0, 220.0, length(vRel))), f2 = near * (1.0 - ramp(250.0, 1700.0, length(vRel)));
    // ragged instead of blurred edges between the picture's own pixels
    vec2 stray = (c.gb * 2.0 + b.gb * 1.6) * near / 256.0;
    vec3 loose = texture(uColor, uColorAt.xy + vGrid * uColorAt.zw + stray).rgb;
    color = mix(color, loose, 0.8 * near);
    color *= 1.0 + a.r * 0.8 * f1 + b.r * 0.75 * f2 + c.r * 0.5 * near;
    slope += (a.gb * 0.9 * f1 + b.gb * 0.6 * f2 + c.gb * 0.3 * near) * (uKind < 0.5 || uKind > 2.5 ? 0.38 : 1.0);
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
    light += 0.0035;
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
    light = direct * mu0 * shadow * (1.0 - 0.72 * cloud) * 1.12
          + uSkyLight * ramp(-0.16, 0.35, level) * (0.72 + 0.28 * dot(n, up)) * (1.0 - 0.35 * cloud);
  } else {
    light = vec3(pow(mu0, 0.86) * pow(mu, 0.16) * 1.12);
  }
  light = light * open + uFill + uGlim * vec3(0.7, 0.85, 1.2) * (0.6 + 0.4 * dot(n, up));
  vec3 outc = color * light * uGain;

  if (water > 0.02 && level > -0.08) {
    vec2 w = vec2(dot(vRel, uEast), dot(vRel, uNorth));
    float calm = 1.0 - ramp(300.0, 9000.0, far);
    vec3 wave = (texture(uNoise, w / 37.0 + uTime * 0.011).rgb - 0.5) + (texture(uNoise, w / 11.0 - uTime * 0.023).rgb - 0.5);
    vec3 wn = normalize(up + (east * wave.g + north * wave.b) * 0.22 * calm);
    vec3 h = normalize(view + uSun);
    float f = 0.02 + 0.98 * pow(max(0.0, 1.0 - max(0.0, dot(wn, view))), 5.0);
    float rough = mix(0.34, 0.16, calm);
    float spec = ggx(max(0.0, dot(wn, h)), rough) * f * max(0.0, level) * shadow;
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
uniform float uPixel;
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
  float mu = dot(normalize(dir), uSun);
  float g = uScale.z;
  float pGas = 0.0596831 * (1.0 + mu * mu);
  float pDust = 0.0795775 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5);
  vec3 depth = vec3(0.0), glow = vec3(0.0);
  float kept = 1.0;
  float shift = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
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
varying vec2 vUv; uniform sampler2D tColor; uniform sampler2D tGlow; uniform float uGlow; uniform float uExposure; uniform float uFade;
vec3 aces(vec3 v){
  v = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777) * v;
  vec3 a = v * (v + 0.0245786) - 0.000090537, b = v * (0.983729 * v + 0.4329510) + 0.238081;
  return clamp(mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602) * (a / b), 0.0, 1.0);
}
void main(){
  vec3 c = texture2D(tColor, vUv).rgb;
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

export const PLUME_FRAG = /* glsl */ `${RAMP}
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec2 vAt; uniform float uTime; uniform float uShow; uniform float uThin; uniform sampler2D uNoise;
void main(){
  #include <logdepthbuf_fragment>
  float along = vAt.y, side = abs(vAt.x);
  float n = texture(uNoise, vec2(vAt.x * 0.4, along * 0.7 - uTime * 2.7)).r;
  float core = ramp(1.0, 0.0, side) * pow(max(0.0, 1.0 - along), 1.6);
  float diamonds = 1.0 + 0.5 * (1.0 - uThin) * cos(along * 46.0) * (1.0 - along);
  vec3 hot = mix(vec3(1.0, 0.55, 0.20), vec3(0.55, 0.66, 1.0), uThin * 0.75);
  vec3 c = mix(hot, vec3(1.0, 0.95, 0.85), core * core) * core * (0.55 + 0.9 * n) * diamonds;
  gl_FragColor = vec4(c * uShow * mix(7.0, 1.7, uThin), 1.0);
}
`;
export const PLUME_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
attribute vec2 at; varying vec2 vAt;
void main(){ vAt = at; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  #include <logdepthbuf_vertex>
}
`;

export const PUFF_VERT = /* glsl */ `
#include <common>
#include <logdepthbuf_pars_vertex>
attribute vec4 place; attribute vec2 look; varying vec2 vAt; varying vec2 vLook;
void main(){
  vAt = position.xy; vLook = look;
  vec4 mv = modelViewMatrix * vec4(place.xyz, 1.0);
  mv.xy += position.xy * place.w;
  gl_Position = projectionMatrix * mv;
  #include <logdepthbuf_vertex>
}
`;
export const PUFF_FRAG = /* glsl */ `${RAMP}
#include <common>
#include <logdepthbuf_pars_fragment>
varying vec2 vAt; varying vec2 vLook; uniform vec3 uTint; uniform sampler2D uNoise;
void main(){
  #include <logdepthbuf_fragment>
  float r = length(vAt);
  float n = texture(uNoise, vAt * 0.33 + vLook.y).r;
  float a = ramp(1.0, 0.15, r + (n - 0.5) * 0.7) * vLook.x;
  if (a < 0.004) discard;
  gl_FragColor = vec4(uTint * (0.72 + 0.4 * n + 0.15 * vAt.y), a);
}
`;
