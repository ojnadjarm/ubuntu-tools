// The renderer of the live Office, WebGL2 without a library: the creatures' shader (T2909), the building's, and the light that is worked out once per building.
// It paints only the rectangles it is told to, into a picture that stays, so a sleeping building costs nothing.
const VS = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
layout(location=0) in vec3 aP; layout(location=1) in uint aI; layout(location=2) in vec4 aN; layout(location=3) in vec4 aM;
uniform mat4 uVP, uM; uniform sampler2D uT; uniform int uRow; uniform float uSkin, uFar;
out vec3 vP, vN, vL; out vec4 vS; out vec2 vA; flat out vec4 vX; flat out float vMat;
vec3 rot(vec4 q, vec3 v){ return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void main(){
  vec3 p = aP * uFar, n = aN.xyz; float g = 1.; vX = vec4(0, 1, 0, 0); vMat = floor(aM.x * 255. + .5);
  if (uSkin > .5) { int i = int(aI) * 4; vec4 a = texelFetch(uT, ivec2(i, uRow), 0), q = texelFetch(uT, ivec2(i + 1, uRow), 0), c = texelFetch(uT, ivec2(i + 2, uRow), 0); vX = texelFetch(uT, ivec2(i + 3, uRow), 0); p = rot(q, (p - c.xyz) * a.w) + c.xyz + a.xyz; n = rot(q, n); }
  vL = p; vec4 w = uM * vec4(p, 1); vP = w.xyz; vN = mat3(uM) * n; vA = vec2(aN.w * .498 + (aN.w < 0. ? 1.0039 : 0.), 0); vS = aM; gl_Position = uVP * w;
}`;
const FS = `#version 300 es
precision highp float; precision highp int;
in vec3 vP, vN, vL; in vec4 vS; in vec2 vA; flat in vec4 vX; flat in float vMat; out vec4 o;
uniform vec3 uEye, uTint, uKey, uRim, uTop, uFill, uAsk, uAskP, uLampC, uEdge; uniform vec4 uBall[8]; uniform int uBalls; uniform vec4 uRoom; uniform float uFade, uGw;
uniform sampler2D uG; uniform float uOwn; uniform vec4 uDoor; uniform vec3 LK, LR; const vec2 uAt = vec2(0);
float door(vec3 p, vec3 L){ if (uDoor.y <= 0. || p.z > .02 || L.z <= 0.) return 1.; float t = max(-p.z, 0.) / L.z, s = .02 + t * .13; vec2 P = vec2(uDoor.x * 2. + uDoor.z, uDoor.y + uDoor.w), c = floor((p.xy + vec2(P.x * .5, uDoor.w * .5)) / P) * P; vec2 h = (p + L * t).xy - c; return mix(1., smoothstep(-uDoor.x - s, -uDoor.x + s, h.x) * smoothstep(-uDoor.x - s, -uDoor.x + s, -h.x) * smoothstep(-uDoor.y - s, -uDoor.y + s, -h.y), smoothstep(.02, -.04, p.z)); }
float wall(float d){ return 1. - .62 * exp(-max(d, 0.) * 2.6) - .30 * exp(-max(d, 0.) * 11.); }
const vec3 LT = normalize(vec3(0, .97, .25));
float ggx(vec3 n, vec3 v, vec3 l, float a){ vec3 h = normalize(v + l); float nh = max(dot(n, h), 0.), nl = max(dot(n, l), 0.), nv = max(dot(n, v), .02), vh = max(dot(v, h), 0.); a *= a; float d = nh * nh * (a * a - 1.) + 1.; d = a * a / (3.1416 * d * d); float k = (a + 1.) * .25; return d * (.04 + .96 * pow(1. - vh, 5.)) * nl / (4. * (nl * (1. - k) + k) * (nv * (1. - k) + k)); }
vec3 agx(vec3 c){
  c = mat3(.842479062253094, .0423282422610123, .0423756549057051, .0784335999999992, .878468636469772, .0784336, .0792237451477643, .0791661274605434, .879142973793104) * c;
  c = clamp((log2(max(c, 1e-6)) + 12.47393) / 16.5, 0., 1.); vec3 x2 = c * c, x4 = x2 * x2; c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + .4298 * x2 + .1191 * c - .00232;
  float l = dot(c, vec3(.2126, .7152, .0722)); c = pow(max(c, 0.), vec3(1.32)); c = l + 1.06 * (c - l);
  c = mat3(1.19687900512017, -.0528968517574562, -.0529716355144438, -.0980208811401368, 1.15190312990417, -.0980434501171241, -.0990297440797205, -.0989611768448433, 1.15107367264116) * c; return clamp(c, 0., 1.); }
void main(){
  vec3 n = normalize(vN), v = normalize(uEye - vP); bool room = uRoom.w > .5; vec3 vR = vP - vec3(uAt, 0.); float ao = vA.x; vec3 sh = vS.yzw; vec3 alb = uTint; float rough = .50; vec3 ts = vec3(1); vec3 em = vec3(0);
  vec2 gu = abs(n.y) > .7 ? vL.xz : vec2(vL.x + vL.z, vL.y); float g1 = texture(uG, gu * .23).r, g2 = texture(uG, gu * 1.9).g; float gr = .72 + .56 * g1; rough += (g1 - .5) * .22;
  if (vMat == 1.) { alb = vec3(.006, .008, .011); rough = .6; }
  else if (vMat == 3.) { alb = vec3(.075, .086, .098); rough = .38; ts = vec3(1.5); }
  else if (vMat == 4.) { alb = mix(uTint, vec3(.17, .185, .20), .82); rough = .48; }
  else if (vMat == 5.) { alb = vec3(.052, .032, .019); rough = .36; ts = vec3(1.9, 1.25, .78); }
  if (vMat == 2.) { em = mix(vec3(.004, .005, .007), uLampC, vX.x); alb = vec3(.004); }
  if (vMat == 6.) { em = vec3(.78, .90, 1.) * 1.5 * vX.y; alb = vec3(.01); }
  alb *= gr * (.92 + .16 * g2);
  float lid = 1.;
  if (uRoom.y > 0.) { float inn = smoothstep(.02, -.06, vR.z); lid = mix(1., 1.25 - .75 * clamp((uRoom.y - vR.y) / uRoom.y, 0., 1.), inn);
    if (room) { ao *= mix(1., mix(wall(uRoom.x - abs(vR.x)), 1., step(.7, abs(n.x))) * mix(wall(vR.y) * wall(uRoom.y - vR.y), 1., step(.7, abs(n.y))) * mix(wall(vR.z + uRoom.z), 1., step(.7, abs(n.z))), inn); sh.z *= inn * step(vR.y, uRoom.y + .01) * step(-.05, vR.y); if (abs(vR.x) > uRoom.x + .16) sh.z = 0.; } }
  sh.x *= mix(door(vR, LK), 1., uOwn);
  for (int i = 0; i < uBalls; i++) { vec3 q = uBall[i].xyz - vP; float d2 = dot(q, q), r = uBall[i].w; float c = max(dot(n, q) / sqrt(d2) * .5 + .5, 0.); if (room) { ao *= 1. - .82 * clamp(c * r * r / d2, 0., 1.); vec3 L = LT; float t = max(dot(q, L), 0.); float m = length(q - L * t); sh.z *= mix(1., smoothstep(r * .35, r * 1.5 + t * .3, m), step(.0, dot(q, L))); L = LK; t = max(dot(q, L), 0.); m = length(q - L * t); sh.x *= mix(1., smoothstep(r * .45, r * 1.15 + t * .16, m), step(0., dot(q, L))); } }
  vec3 df = vec3(0), sp = vec3(0); float a = rough;
  float k = max(dot(n, LK) * .95 + .05, 0.) * sh.x; df += uKey * k; sp += uKey * ggx(n, v, LK, a + .08) * sh.x;
  k = max(dot(n, LR), 0.) * sh.y; df += uRim * k; sp += uRim * ggx(n, v, LR, a) * sh.y;
  k = max(dot(n, LT) * .8 + .2, 0.) * sh.z * lid; df += uTop * k; sp += uTop * ggx(n, v, LT, a + .1) * sh.z;
  df += uFill * (.55 + .45 * n.y) * ao; vec3 r = reflect(-v, n); sp += uFill * ao * (.04 + .5 * pow(1. - max(dot(n, v), 0.), 4.)) * (.5 + .5 * r.y);
  vec3 q = uAskP - vR; float d2 = dot(q, q); df += uAsk * max(dot(n, q) / sqrt(d2) * .7 + .3, 0.) / (.10 + d2) * mix(ao, 1., .3);
  if (room && uRoom.y > 0. && vR.z < 0. && abs(vR.x) < uRoom.x + .05 && vR.y > -.05 && vR.y < uRoom.y + .05) df += uAsk * (.10 + 1.15 * exp(-max(vR.y, 0.) * .85)) * mix(1., .5, abs(n.y)) * ao;
  vec3 c = alb * df * mix(ao, 1., .25) + sp * ts * mix(ao, 1., .2) + em;
  if (!room) c += uEdge * pow(1. - clamp(dot(normalize(n.xz + 1e-4), normalize(v.xz)), 0., 1.), 2.6) * length(n.xz) * (.35 + .65 * ao);
  if (vX.z > .001) { float f = 1. - max(dot(n, v), 0.), e = smoothstep(.55, 0., abs(vL.x - vX.w) * uGw); vec3 gl = mix(vec3(.0, .15, .19), vec3(.03, .92, 1.08), .25 + .75 * e) * (.50 + .5 * f * f + .25 * max(n.y, 0.)) + sp * 1.4; c = mix(c, gl, vX.z); }
  c = agx(c * 1.0); float cy = clamp((c.b - c.r) / .28 - .35, 0., 1.), l = dot(c, vec3(.2126, .7152, .0722)); c = mix(c, clamp(l + (c - l) * 1.75, 0., 1.), cy);
  c += (texture(uG, gl_FragCoord.xy / 256.).b - .5) * .012; c *= uFade; o = vec4(c, dot(c, vec3(.2126, .7152, .0722)));
}`;
const GVS = `#version 300 es
precision highp float; uniform mat4 uVP; uniform vec4 uP; uniform vec2 uS; out vec2 u; void main(){ u = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.; gl_Position = uVP * vec4(uP.xyz, 1); gl_Position.xy += u * uP.w * uS * gl_Position.w; }`;
const GFS = `#version 300 es
precision highp float; in vec2 u; uniform vec4 uC; out vec4 o; void main(){ float d = max(1. - length(u), 0.); o = vec4(uC.rgb * d * d * d * uC.a, 0); }`;

const HVS = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in uvec2 aM;
uniform mat4 uVP, uIn; uniform sampler2D uVis; uniform vec3 uPush; uniform vec2 uLid;
out vec3 vP, vN, vR; out vec4 vV; flat out int vM;
void main(){ vec3 p = aP + uPush; if (uLid.x > 0.) p.y = min(p.y + uLid.x, uLid.y); vP = p; vN = aN; vR = (uIn * vec4(p, 1)).xyz; vM = int(aM.x); vV = texelFetch(uVis, ivec2(gl_VertexID & 1023, gl_VertexID >> 10), 0); gl_Position = uVP * vec4(p, 1); }`;
const HFS = `#version 300 es
precision highp float; precision highp int;
in vec3 vP, vN, vR; in vec4 vV; flat in int vM; out vec4 o;
uniform vec3 uEye; uniform vec4 uLp[3], uLd[3]; uniform sampler2D uG; 
uniform vec4 uRoom; uniform vec4 uState; uniform vec4 uBall[16]; uniform int uBalls, uAsks; uniform vec4 uAsk[6]; uniform vec4 uMask, uPage; uniform float uFade; uniform vec3 LK;
const float PI = 3.14159265;
const vec3 C0[14] = vec3[](vec3(.030,.035,.042), vec3(.020,.024,.029), vec3(.022,.026,.032), vec3(.045,.052,.060), vec3(.10,.115,.13), vec3(.008,.010,.013), vec3(.014,.017,.022), vec3(.018,.022,.028), vec3(0), vec3(.5,.55,.6), vec3(.008,.010,.013), vec3(.022,.026,.032), vec3(.008,.010,.013), vec3(.02));
const vec3 C1[14] = vec3[](vec3(.044,.051,.060), vec3(.030,.035,.042), vec3(.034,.040,.047), vec3(.070,.080,.090), vec3(.15,.17,.19), vec3(.008,.010,.013), vec3(.021,.025,.031), vec3(.030,.036,.044), vec3(0), vec3(.5,.55,.6), vec3(.008,.010,.013), vec3(.034,.040,.047), vec3(.008,.010,.013), vec3(.02));
const float RO[14] = float[](.50, .54, .59, .41, .52, .60, .59, .63, .5, .5, .6, .59, .6, .42);
const vec3 WHITE = vec3(.80, .90, 1.), CYAN = vec3(.05, .85, 1.);
float ggx(vec3 n, vec3 v, vec3 l, float a){ vec3 h = normalize(v + l); float nh = max(dot(n, h), 0.), nl = max(dot(n, l), 0.), nv = max(dot(n, v), .02), vh = max(dot(v, h), 0.); a *= a; float d = nh * nh * (a * a - 1.) + 1.; d = a * a / (3.1416 * d * d); float k = (a + 1.) * .25; return d * (.04 + .96 * pow(1. - vh, 5.)) * nl / (4. * (nl * (1. - k) + k) * (nv * (1. - k) + k)); }
vec3 agx(vec3 c){
  c = mat3(.842479062253094, .0423282422610123, .0423756549057051, .0784335999999992, .878468636469772, .0784336, .0792237451477643, .0791661274605434, .879142973793104) * c;
  c = clamp((log2(max(c, 1e-6)) + 12.47393) / 16.5, 0., 1.); vec3 x2 = c * c, x4 = x2 * x2; c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + .4298 * x2 + .1191 * c - .00232;
  float l = dot(c, vec3(.2126, .7152, .0722)); c = pow(max(c, 0.), vec3(1.32)); c = l + 1.06 * (c - l);
  c = mat3(1.19687900512017, -.0528968517574562, -.0529716355144438, -.0980208811401368, 1.15190312990417, -.0980434501171241, -.0990297440797205, -.0989611768448433, 1.15107367264116) * c; return clamp(c, 0., 1.); }

/** What an area light of so many watts gives at p; it shines along dir, inside half its spread. */
float area(vec3 p, vec4 at, vec4 dir){ vec3 d = at.xyz - p; float d2 = dot(d, d), c = max(dot(d, -dir.xyz) / sqrt(d2), .001), t = tan(dir.w), k = dir.w > 1.5 ? 1. : max(0., 1. - sqrt(1. - c * c) / c / t) * t / (t - dir.w); return at.w / (PI * d2) * c * k; }
/** A lamp in the room; q goes from the surface to it, in the building's own measure. */
float lampAt(vec3 q, vec3 n, float w, float soft){ float d2 = dot(q, q); return w / (PI * (d2 + soft)) * max(dot(n, q) / sqrt(d2) * .92 + .08, 0.); }
void main(){
  vec3 n = normalize(vN), v = normalize(uEye - vP); bool room = uRoom.x > 0.; float k = uRoom.w, W = uRoom.x * k, H = uRoom.y * k;
  vec2 gu = abs(n.y) > .7 ? vP.xz : vec2(vP.x + vP.z * .6, vP.y); float g1 = texture(uG, gu * (vM == 7 ? .16 : .6)).r, g2 = texture(uG, gu * 7.).g, ro = RO[vM] + (g1 - .5) * .22;
  vec3 alb = mix(C0[vM], C1[vM], smoothstep(.25, .8, g1)) * (.94 + .12 * g2), em = vec3(0); vec4 vis = vV; float w = uState.x, ask = uState.y;
  if (vM == 1 && n.y > .9) { float r = length(vP.xz) * 88., f = fwidth(r); n = normalize(n + normalize(vec3(vP.x, 0, vP.z)) * sin(r) * .035 * (1. - smoothstep(.8, 2.4, f))); }
  if (vM == 7) { float e = (.5 - abs(fract((vP.x - 3.75) / 6. + .5) - .5)) * 6., f = fwidth(e) + .002; alb *= mix(.12, 1., smoothstep(.003, .003 + f, e)); }
  if (vM == 10) { em = mix(vec3(.78, .88, 1.) * 1.3 * w, vec3(0, .56, .68) * 2.6, ask); }
  if (vM == 8) em = vec3(.78, .88, 1.) * 1.5; if (vM == 9) em = vec3(.78, .88, 1.) * .5;
  if (vM == 12) em = mix(vec3(.78, .88, 1.) * 1.2 * w, vec3(0, .56, .68) * 2.4, ask);
  // what stands in the room throws its shadow
  float drop = 1., sun = 1.;
  for (int i = 0; i < uBalls; i++) { vec3 q = uBall[i].xyz - vR; float d2 = dot(q, q), r = uBall[i].w; drop *= 1. - .80 * clamp(max(dot(n, q) / sqrt(d2) * .5 + .5, 0.) * r * r / d2, 0., 1.); vec3 L = normalize(vec3(0, .97, .10)); float t = max(dot(q, L), 0.), m = length(q - L * t); drop *= mix(1., smoothstep(r * .3, r * 1.5 + t * .35, m), step(0., dot(q, L)) * .8); t = max(dot(q, LK), 0.); m = length(q - LK * t); sun *= mix(1., smoothstep(r * .45, r * 1.15 + t * .16, m), step(0., dot(q, LK))); }
  vec3 E = vec3(0), sp = vec3(0);
  for (int i = 0; i < 3; i++) { if (i > 0 && (room || vM == 7)) break; vec3 L = normalize(uLp[i].xyz - vP), c = i == 0 ? vec3(.86, .93, 1.) : i == 1 ? vec3(.75, .87, 1.) : vec3(.70, .84, 1.); float e = area(vP, uLp[i], uLd[i]) * (i == 0 ? 1.15 : i == 1 ? 11. : .45) * (vM == 7 ? .72 : 1.) * (i == 0 ? vis.r * sun : i == 1 ? vis.g : vis.b); E += c * e * max(dot(n, L), 0.); sp += c * e * ggx(n, v, L, i == 2 ? .8 : ro + .06); }
  E += vec3(.011, .015, .022) * (room ? .5 : vis.a); if (!room) E += vec3(.75, .88, 1.) * .016 * vis.a * (.6 + .4 * n.y);
  if (room && uRoom.z > 0.) {
    vec3 q = vR * k; float corner = 1. - .45 * exp(-abs(q.y) * 26.) - .35 * exp(-(W * .5 - abs(q.x)) * 26.) * step(abs(n.x), .7) - .35 * exp(-(q.z + uRoom.z * k) * 26.) * step(abs(n.z), .7), sh = vis.a * corner * drop;
    E += vec3(.6, .78, 1.) * lampAt(vec3(0, H - .015, -.05) - q, n, uState.w, .004) * corner * (1. - w) * (1. - ask);
    vec3 at = vec3(clamp(q.x, -W * .38, W * .38), H - .008, -.20) - q; float l = lampAt(at, n, 1.7 * W / .36, .012) * .62; at = vec3(clamp(q.x, -.06, .06), H - .010, -.06) - q; l += lampAt(at, n, .62, .010) * 1.2; l *= vM == 11 || vM == 2 ? .10 + .34 * smoothstep(-.02, H, q.y) : .55; E += WHITE * l * sh * w * .85; sp += WHITE * l * sh * w * .05;
    vec3 B = vec3(0, .56, .68); if (vM == 11) { em += B * mix(1.7, .26, smoothstep(-.04, H, q.y)) * ask; }
    E += CYAN * (lampAt(vec3(0, H - .02, -.10) - q, n, 1.5, .012) + 1.6 * exp(-(q.z + uRoom.z * k) * 5.) * (.5 + .5 * step(abs(n.z), .7))) * corner * drop * ask;
  } else if (room) { E *= mix(1., drop, .85); float r = length(vR.xz - vec2(0, .1)) * k; E += mix(vec3(.86, .94, 1.) * 1.1 * (.25 + .75 * w), CYAN * 1.3, ask) * exp(-r * r * 9.) * drop * max(n.y, 0.); }
  if (vM == 13) { float f = 1. - max(dot(n, v), 0.), e = smoothstep(.55, 0., abs(vR.x) / max(uRoom.x, 5.)); em = mix(vec3(0, .15, .19), vec3(.03, .92, 1.08), .35 + .65 * e) * (.42 + .5 * f * f + .22 * max(n.y, 0.)) * mix(1., drop, .7); E *= 0.; }
  for (int i = 0; i < uAsks; i++) if (vM != 13 && (!room || ask > .01 || vR.z > -.12)) { vec3 q = uAsk[i].xyz - vP; E += CYAN * lampAt(q, n, .42, .004) * uAsk[i].w; }
  vec3 c = alb / PI * E + sp / PI + em; c = agx(c); float cy = clamp((c.b - c.r) / .28 - .35, 0., 1.), l = dot(c, vec3(.2126, .7152, .0722)); c = mix(c, clamp(l + (c - l) * 1.75, 0., 1.), cy);
  vec2 u = (vec2(gl_FragCoord.x, -gl_FragCoord.y) * uPage.z + uPage.xy); c += (texture(uG, gl_FragCoord.xy / 256.).b - .5) * .010;
  c = max(c - .006, 0.) * uFade * smoothstep(0., uMask.x, u.x) * smoothstep(0., uMask.x, 1. - u.x) * smoothstep(0., uMask.y, u.y * uPage.w) * smoothstep(0., uMask.z, 1. - u.y * uPage.w); o = vec4(c, dot(c, vec3(.2126, .7152, .0722)));
}`;
const DVS = `#version 300 es
precision highp float; layout(location=0) in vec3 aP; uniform mat4 uL; void main(){ gl_Position = uL * vec4(aP, 1); }`;
const DFS = `#version 300 es
precision mediump float; void main(){}`;
const BVS = `#version 300 es
precision highp float; precision highp int; layout(location=1) in vec3 aN; layout(location=3) in vec3 aS; uniform mat4 uL; uniform vec2 uSize; uniform vec4 uDir; out vec3 vS; out float vC;
void main(){ vec4 p = uL * vec4(aS, 1); vS = p.xyz / p.w * .5 + .5; if (p.w <= 0.) vS = vec3(2); vC = uDir.w > 0. ? max(dot(aN, uDir.xyz), 0.) * 4. : 1.; gl_PointSize = 1.; gl_Position = vec4((vec2(gl_VertexID & 1023, gl_VertexID >> 10) + .5) / uSize * 2. - 1., 0, 1); }`;
const BFS = `#version 300 es
precision highp float; precision highp sampler2DShadow; in vec3 vS; in float vC; uniform sampler2DShadow uD; uniform float uPart; out vec4 o; void main(){ float s = any(greaterThan(abs(vS.xy - .5), vec2(.499))) || vS.z > 1. ? 1. : texture(uD, vS); o = vec4(s * vC * uPart); }`;
export const M4 = {
  mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
  persp(f, as, n, z) { const t = 1 / Math.tan(f / 2); return new Float32Array([t / as, 0, 0, 0, 0, t, 0, 0, 0, 0, (z + n) / (n - z), -1, 0, 0, 2 * z * n / (n - z), 0]); },
  look(e, a) { const s = (x, y) => x.map((k, i) => k - y[i]), nz = (x) => { const l = Math.hypot(...x); return x.map((k) => k / l); }, cr = (x, y) => [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]], d = (x, y) => x[0] * y[0] + x[1] * y[1] + x[2] * y[2], z = nz(s(e, a)), x = nz(cr([0, 1, 0], z)), y = cr(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -d(x, e), -d(y, e), -d(z, e), 1]); },
  trs(p, yaw = 0, s = 1) { const c = Math.cos(yaw) * s, n = Math.sin(yaw) * s; return new Float32Array([c, 0, -n, 0, 0, s, 0, 0, n, 0, c, 0, ...p, 1]); },
};
M4.inv = (m) => { const s = 1 / (m[0] * m[0] + m[1] * m[1] + m[2] * m[2]), o = new Float32Array(16); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) o[j * 4 + i] = m[i * 4 + j] * s; for (let i = 0; i < 3; i++) o[12 + i] = -(o[i] * m[12] + o[4 + i] * m[13] + o[8 + i] * m[14]); o[15] = 1; return o; };
M4.ortho = (r, n, z) => new Float32Array([1 / r, 0, 0, 0, 0, 1 / r, 0, 0, 0, 0, -2 / (z - n), 0, 0, 0, -(z + n) / (z - n), 1]);
const TEX = 1024, ROWS = 160, TILE = 640;                    // four texels a plate; bodies on stage at most; the largest piece painted at once

export class Stage {
  constructor(canvas) {
    const gl = this.gl = canvas.getContext("webgl2", { antialias: false, alpha: true, depth: false, powerPreference: "low-power" }); this.canvas = canvas; if (!gl || !(gl.getExtension("EXT_color_buffer_float") || gl.getExtension("EXT_color_buffer_half_float"))) throw new Error("no webgl2");
    const prog = (a, b) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, a], [gl.FRAGMENT_SHADER, b]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); p.log = () => [...gl.getAttachedShaders(p)].map((x) => gl.getShaderInfoLog(x)).join("") + gl.getProgramInfoLog(p); } gl.linkProgram(p); return p; };
    const ready = (p) => { if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(p.log()); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n.replace("[0]", "")] = gl.getUniformLocation(p, n); } return { p, u }; };
    [this.main, this.glow, this.house, this.depth, this.gather] = [prog(VS, FS), prog(GVS, GFS), prog(HVS, HFS), prog(DVS, DFS), prog(BVS, BFS)].map(ready);
    this.data = new Float32Array(TEX * ROWS * 4); this.used = new Set(); this.fresh = new Set();
    const tex = this.tex_ = (f) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, f); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, f === gl.NEAREST ? gl.CLAMP_TO_EDGE : gl.REPEAT); return t; };
    this.tex = tex(gl.NEAREST); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, TEX, ROWS);
    const N = 256, g = new Uint8Array(N * N * 4), R = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })(), lat = Array.from({ length: 5 }, () => Float32Array.from({ length: 4096 }, R));
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let v = 0, a = .5; for (let o = 0; o < 5; o++) { const c = 4 << o, fx = x / N * c, fy = y / N * c, i = fx | 0, j = fy | 0, s = (k) => k * k * (3 - 2 * k), at = (p, q) => lat[o][((q % c) * 64 + (p % c)) & 4095], u = s(fx - i), w = s(fy - j); v += a * ((at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - w) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * w); a *= .5; } const k = (y * N + x) * 4; g[k] = v * 255; g[k + 1] = R() * 255; g[k + 2] = R() * 255; g[k + 3] = 255; }
    this.grain = tex(gl.LINEAR); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, g); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    this.none = gl.createVertexArray(); this.box = [0, 0, 0];
    this.ms = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.ms); const many = min(4, gl.getParameter(gl.MAX_SAMPLES));
    for (const [at, f] of [[gl.COLOR_ATTACHMENT0, gl.RGBA8], [gl.DEPTH_ATTACHMENT, gl.DEPTH_COMPONENT24]]) { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, many, f, TILE, TILE); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, r); }
    this.flat = this.target(TILE, TILE); this.keep = null;
  }
  target(w, h, f = this.gl.RGBA8) { const gl = this.gl, t = this.tex_(gl.NEAREST), b = gl.createFramebuffer(); gl.texStorage2D(gl.TEXTURE_2D, 1, f, w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, b); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { b, t, w, h }; }
  drop(t) { if (t) { this.gl.deleteFramebuffer(t.b); this.gl.deleteTexture(t.t); } }
  mesh(buf, info) {
    const gl = this.gl, vao = gl.createVertexArray(); gl.bindVertexArray(vao); const n = info.verts * 16;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(buf, 0, n), gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(buf, n), gl.STATIC_DRAW);
    for (let i = 0; i < 4; i++) gl.enableVertexAttribArray(i); gl.vertexAttribPointer(0, 3, gl.SHORT, true, 16, 0); gl.vertexAttribIPointer(1, 1, gl.UNSIGNED_SHORT, 16, 6); gl.vertexAttribPointer(2, 4, gl.BYTE, true, 16, 8); gl.vertexAttribPointer(3, 4, gl.UNSIGNED_BYTE, true, 16, 12);
    gl.bindVertexArray(null); return { ...info, vao, type: info.wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT };
  }
  row() { for (let i = 0; i < ROWS; i++) if (!this.used.has(i)) { this.used.add(i); return i; } throw new Error("too many bodies"); }
  free(i) { this.used.delete(i); }
  /** Write one plate: moved by d, turned by quaternion q round its own centre c; x = lamp, white, glass, glass centre. */
  plate(row, i, d, q, c, x, s = 1) { const o = (row * TEX + i * 4) * 4, D = this.data; this.fresh.add(row); D[o] = d[0]; D[o + 1] = d[1]; D[o + 2] = d[2]; D[o + 3] = s; D[o + 4] = q[0]; D[o + 5] = q[1]; D[o + 6] = q[2]; D[o + 7] = q[3]; D[o + 8] = c[0]; D[o + 9] = c[1]; D[o + 10] = c[2]; D[o + 12] = x[0]; D[o + 13] = x[1]; D[o + 14] = x[2]; D[o + 15] = x[3]; }

  // the building

  /** Puts a building on the card; returns it with a way to work out its light a few steps at a time. */
  building(b) {
    const gl = this.gl, m = b.mesh, vao = gl.createVertexArray(), buf = (d, t = gl.ARRAY_BUFFER) => { const x = gl.createBuffer(); gl.bindBuffer(t, x); gl.bufferData(t, d, gl.STATIC_DRAW); return x; }; gl.bindVertexArray(vao);
    const bufs = [buf(new Float32Array(m.P))]; gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); bufs.push(buf(Int8Array.from({ length: m.n * 4 }, (_, i) => (i % 4 < 3 ? m.N[(i >> 2) * 3 + i % 4] * 127 : 0)))); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 4, 0);
    bufs.push(buf(new Uint8Array(m.M))); gl.vertexAttribIPointer(2, 2, gl.UNSIGNED_BYTE, 2, 0); bufs.push(buf(new Float32Array(m.S))); gl.vertexAttribPointer(3, 3, gl.FLOAT, false, 0, 0); bufs.push(buf(new Uint32Array(m.I), gl.ELEMENT_ARRAY_BUFFER)); for (let i = 0; i < 4; i++) gl.enableVertexAttribArray(i); gl.bindVertexArray(null);
    const vis = this.target(1024, Math.ceil(m.n / 1024), gl.RGBA16F); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    const h = { ...b, vao, bufs, vis, parts: m.parts, n: m.n, mesh: null }; h.steps = this.steps(h); return h;
  }
  gone(h) { if (h) { this.gl.deleteVertexArray(h.vao); h.bufs.forEach((x) => this.gl.deleteBuffer(x)); this.drop(h.vis); } }
  /** Every ray of light there is, as [matrix, channel, share, direction, only this part]. */
  steps(h) {
    const out = [], [key, rim, fill] = h.lights, halton = (i, b) => { let f = 1, r = 0; while (i) { f /= b; r += f * (i % b); i = i / b | 0; } return r; }, sub = (a, b) => a.map((x, i) => x - b[i]), nz = (a) => { const l = Math.hypot(...a); return a.map((x) => x / l); };
    const from = (l, n, ch, half) => { for (let i = 1; i <= n; i++) { const d = nz(sub(l.aim, l.p)), x = nz([d[2], 0, -d[0]]), y = [d[1] * x[2] - d[2] * x[1], d[2] * x[0] - d[0] * x[2], d[0] * x[1] - d[1] * x[0]], a = (halton(i, 2) - .5) * l.size[0], b = (halton(i, 3) - .5) * l.size[1], p = l.p.map((q, j) => q + x[j] * a + y[j] * b), far = Math.hypot(...sub(l.aim, l.p)); out.push([M4.mul(M4.persp(2 * half, 1, far * .3, far * 2.6), M4.look(p, l.aim)), ch, 1 / n, null, null]); } };
    from(key, 20, 0, key.half); from(rim, 10, 1, rim.half); from(fill, 12, 2, Math.atan(h.radius * 1.15 / 6)); const N = 40;
    for (let i = 0; i < N; i++) { const y = 1 - 1.5 * (i + .5) / N, r = Math.sqrt(1 - y * y), a = i * 2.39996, d = [r * Math.cos(a), y, r * Math.sin(a)], R = h.radius * 1.3; out.push([M4.mul(M4.ortho(R, 0, R * 4), M4.look(h.mid.map((m, j) => m + d[j] * R * 2), h.mid)), 3, 1 / N * .75, d, "open"]); }
    for (const p of h.parts) if (p.room != null && !p.only) { const r = h.rooms[p.room], W = r.wide * r.k; for (const x of [-.3, 0, .3]) { const at = (q) => [0, 1, 2].map((j) => r.R[12 + j] + (r.R[j] * q[0] + r.R[4 + j] * q[1] + r.R[8 + j] * q[2]) / r.k), e = at([x * W, h.open - .012, -.19]), a = at([x * W * .8, 0, -.17]); out.push([M4.mul(M4.persp(2.6, 1, .02, .8), M4.look(e, a)), 3, 1 / 3, null, p]); } }
    return out;
  }
  /** Works out n more rays; true while there are more. */
  light_(h, n) {
    const gl = this.gl, S = 1536; if (!this.shade) { const t = this.tex_(gl.NEAREST), b = gl.createFramebuffer(); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, S, S); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR); gl.bindFramebuffer(gl.FRAMEBUFFER, b); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); this.shade = { b, t }; }
    gl.bindVertexArray(h.vao); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.CULL_FACE);
    for (const [L, ch, share, dir, part] of h.steps.splice(0, n)) {
      const room = part && part !== "open" ? part : null, s = room ? 512 : S; gl.bindFramebuffer(gl.FRAMEBUFFER, this.shade.b); gl.viewport(0, 0, s, s); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 3); gl.useProgram(this.depth.p); gl.uniformMatrix4fv(this.depth.u.uL, false, L);
      if (room) { gl.enable(gl.SCISSOR_TEST); gl.scissor(0, 0, s, s); } for (const p of room ? [room] : h.solid ||= h.parts.filter((q) => !q.only && !q.ground)) gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, p.from * 4); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.POLYGON_OFFSET_FILL);
      const { p, u } = this.gather; gl.bindFramebuffer(gl.FRAMEBUFFER, h.vis.b); gl.viewport(0, 0, h.vis.w, h.vis.h); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.colorMask(ch === 0, ch === 1, ch === 2, ch === 3); gl.useProgram(p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.shade.t);
      gl.uniform1i(u.uD, 0); let M = L; if (room) { M = L.slice(); const q = s / S; for (let c = 0; c < 4; c++) for (const r of [0, 1]) M[c * 4 + r] = L[c * 4 + r] * q + L[c * 4 + 3] * (q - 1); } gl.uniformMatrix4fv(u.uL, false, M); gl.uniform2f(u.uSize, h.vis.w, h.vis.h); gl.uniform1f(u.uPart, share); gl.uniform4f(u.uDir, ...(dir || [0, 0, 0]), dir ? 1 : 0);
      for (const q of room ? [room] : part === "open" ? h.parts.filter((x) => x.room == null || x.roof) : h.parts) gl.drawArrays(gl.POINTS, q.v0, q.v1 - q.v0); gl.colorMask(true, true, true, true);
    }
    gl.bindVertexArray(null); return h.steps.length > 0;
  }

  // the picture

  size(w, h) { if (this.keep?.w === w && this.keep.h === h) return false; this.canvas.width = w; this.canvas.height = h; this.drop(this.keep); this.keep = this.target(w, h); return true; }
  upload() { const gl = this.gl; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex); for (const r of this.fresh) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, r, TEX, 1, gl.RGBA, gl.FLOAT, this.data, r * TEX * 4); this.fresh.clear(); }
  /** Paints [x, y, w, h] of the picture (from its top left) with what draw(rectangle) draws. */
  paint([X, Y, W, H], draw) {
    const gl = this.gl, { w, h } = this.keep;
    for (let y = Y; y < Y + H; y += TILE) for (let x = X; x < X + W; x += TILE) {
      const a = min(TILE, X + W - x), b = min(TILE, Y + H - y), low = h - y - b; gl.bindFramebuffer(gl.FRAMEBUFFER, this.ms); gl.viewport(-x, -low, w, h); gl.enable(gl.SCISSOR_TEST); gl.scissor(0, 0, a, b); this.at = [x, low]; gl.depthMask(true); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); draw([x, y, a, b]); this.now = null; gl.disable(gl.SCISSOR_TEST);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.ms); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.flat.b); gl.blitFramebuffer(0, 0, a, b, 0, 0, a, b, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.flat.b); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.keep.b); gl.blitFramebuffer(0, 0, a, b, x, low, x + a, low + b, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    }
  }
  show() { const gl = this.gl, { w, h, b } = this.keep; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, b); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST); }
  /** One piece of the building. s: {at: room frame, room: [wide, high, deep, k], state: [work, ask, 0, night], balls, push, lid, asks} */
  piece(h, p, view, s) {
    const gl = this.gl, { p: prog, u } = this.house;
    if (this.now !== prog) { this.now = prog; gl.useProgram(prog); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.bindVertexArray(h.vao); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.grain); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, h.vis.t); gl.uniform1i(u.uVis, 0); gl.uniform1i(u.uG, 1); gl.uniformMatrix4fv(u.uVP, false, view.VP); gl.uniform3fv(u.uEye, view.eye); gl.uniform4fv(u.uLp, h.lights.flatMap((l) => [...l.p, l.watt])); gl.uniform4fv(u.uLd, h.lights.flatMap((l) => { const d = l.aim.map((x, i) => x - l.p[i]), n = Math.hypot(...d); return [...d.map((x) => x / n), l.half]; })); gl.uniform4f(u.uMask, ...view.mask, 0); gl.uniform1i(u.uAsks, view.asks.length / 4); if (view.asks.length) gl.uniform4fv(u.uAsk, view.asks); }
    gl.uniform4f(u.uPage, view.page[0] + this.at[0] * view.page[2], view.page[1] + (this.keep.h - this.at[1]) * view.page[2], view.page[2], view.page[3]);
    gl.uniformMatrix4fv(u.uIn, false, s.inv || ONE); gl.uniform4f(u.uRoom, ...(s.room || [0, 0, 0, 1])); gl.uniform4f(u.uState, ...(s.state || [0, 0, 0, 0])); gl.uniform1f(u.uFade, s.fade ?? 1); gl.uniform3fv(u.uPush, s.push || [0, 0, 0]); gl.uniform2f(u.uLid, ...(s.lid || [0, 0])); gl.uniform3fv(u.LK, s.sun || [0, 1, 0]);
    const b = s.balls || []; gl.uniform1i(u.uBalls, min(16, b.length / 4)); if (b.length) gl.uniform4fv(u.uBall, b.slice(0, 64)); gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, p.from * 4);
  }

  // the creatures

  /** The room the next bodies stand in: its view, its light, its opening. */
  stand({ VP, eye, sun, rim, box, light: l }) {
    const gl = this.gl, { p, u } = this.main; this.now = p; this.vp = VP; this.box = box; gl.useProgram(p); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.depthMask(true); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.grain); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.uniform1i(u.uT, 0); gl.uniform1i(u.uG, 1); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uEye, eye); gl.uniform3fv(u.LK, sun); gl.uniform3fv(u.LR, rim); gl.uniform4f(u.uDoor, box[0] / 2, box[1], .13, .46); gl.uniform1i(u.uBalls, 0); gl.uniform1f(u.uOwn, l.own || 0);
    for (const [k, n] of [["key", "uKey"], ["rim", "uRim"], ["top", "uTop"], ["fill", "uFill"], ["ask", "uAsk"], ["askAt", "uAskP"], ["lamp", "uLampC"], ["edge", "uEdge"]]) gl.uniform3fv(u[n], l[k] || [0, 0, 0]); gl.uniform1f(u.uFade, l.fade ?? 1);
  }
  draw(m, model, { row = -1, tint = m.tint, wide = 1, from = 0, count = m.idx } = {}) { const gl = this.gl, { p, u } = this.main; if (this.now !== p) { this.now = p; gl.useProgram(p); gl.disable(gl.BLEND); gl.depthMask(true); gl.enable(gl.CULL_FACE); } gl.uniformMatrix4fv(u.uM, false, model); gl.uniform1f(u.uSkin, row < 0 ? 0 : 1); gl.uniform1f(u.uFar, m.far || 4); gl.uniform1i(u.uRow, Math.max(row, 0)); gl.uniform3fv(u.uTint, tint); gl.uniform4f(u.uRoom, this.box[0] / 2, this.box[1], this.box[2], 0); gl.uniform1f(u.uGw, wide); gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, count, m.type, from * (m.wide ? 4 : 2)); }
  halo(at, size, col, a) { const gl = this.gl, { p, u } = this.glow; if (this.now !== p) { this.now = p; gl.useProgram(p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.none); gl.uniformMatrix4fv(u.uVP, false, this.vp); } gl.uniform4f(u.uP, ...at, size); gl.uniform2f(u.uS, this.keep.h / this.keep.w, 1); gl.uniform4f(u.uC, ...col, a); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
}
const { min } = Math, ONE = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
export const FREE = [0, 0, 0, 1];
