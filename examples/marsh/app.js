/* Offline WebGL2 heightfield viewer. No third-party packages or remote assets.
 */
'use strict';
const S = window.HABITAT_SCENE, canvas = document.querySelector('#view'),
      gl = canvas.getContext('webgl2', {antialias : true});
document.querySelector('#title').textContent =
    S.preset === 'marsh' ? 'Marsh Basin' : 'Highland Reach';
document.querySelector('#summary').textContent = `Seed ${S.seed} · ${
    S.grid} × ${S.grid} samples · ${(S.grid - 1) * S.spacing} m across`;
document.querySelector('#metrics').innerHTML = [
  [
    'Elevation', `${S.metrics.min_m.toFixed(1)}–${S.metrics.max_m.toFixed(1)} m`
  ],
  [ 'Water coverage', `${(S.metrics.water_fraction * 100).toFixed(1)}%` ],
  [ 'Mean slope', `${(S.metrics.mean_slope * 100).toFixed(1)}%` ],
  [ 'Candidates', S.points.length ], [ 'Triangles', 2 * (S.grid - 1) ** 2 ]
].map(([ k, v ]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
const water = document.querySelector('#water'),
      height = document.querySelector('#height');
water.value = S.water;
function fail(message) {
  document.querySelector('#error').textContent = message;
  throw Error(message);
}
if (!gl)
  fail(
      'WebGL2 is unavailable. The heightmap, OBJ, placements and build report are still available in this folder.');
function shader(type, source) {
  const s = gl.createShader(type);
  gl.shaderSource(s, source);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS))
    fail(gl.getShaderInfoLog(s));
  return s;
}
const vertex = `#version 300 es
precision highp float;
layout(location=0) in vec3 position;layout(location=1) in vec3 normal;
uniform mat4 viewProjection;uniform float exaggeration;uniform bool pointMode;
out vec3 world;out vec3 surfaceNormal;
void main(){world=vec3(position.xy,position.z*exaggeration);surfaceNormal=normalize(vec3(normal.xy*exaggeration,normal.z));gl_Position=viewProjection*vec4(world,1.);gl_PointSize=pointMode?6.:1.;}`;
const fragment = `#version 300 es
precision highp float;
in vec3 world;in vec3 surfaceNormal;out vec4 color;
uniform float waterHeight;uniform float time;uniform int mode;uniform vec3 eye;
float grain(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
void main(){
 if(mode==2){if(length(gl_PointCoord-.5)>.48)discard;color=vec4(.94,.73,.32,1.);return;}
 vec3 n=normalize(surfaceNormal),sun=normalize(vec3(-.4,-.5,.85));
 vec3 grass=vec3(.19,.29,.17),rock=vec3(.35,.35,.29),sand=vec3(.49,.39,.24);
 vec3 base=mix(grass,rock,smoothstep(.10,.36,1.-n.z));base=mix(sand,base,smoothstep(waterHeight+.4,waterHeight+3.,world.z));
 base*=.91+.16*grain(floor(world.xy*2.));float light=.35+.7*max(0.,dot(n,sun));
 if(mode==1){n=normalize(vec3(sin(world.x*.24+time*.7)*.035,cos(world.y*.2+time*.6)*.035,1.));float shine=pow(max(0.,dot(reflect(-sun,n),normalize(eye-world))),52.);color=vec4(vec3(.075,.24,.27)+shine*.35,.82);return;}
 if(mode==3){color=vec4(.66,.72,.48,1.);return;}
 float haze=clamp(length(eye-world)/1100.,0.,.38);color=vec4(mix(base*light,vec3(.20,.27,.23),haze),1.);
}`;
const program = gl.createProgram();
gl.attachShader(program, shader(gl.VERTEX_SHADER, vertex));
gl.attachShader(program, shader(gl.FRAGMENT_SHADER, fragment));
gl.linkProgram(program);
if (!gl.getProgramParameter(program, gl.LINK_STATUS))
  fail(gl.getProgramInfoLog(program));
gl.useProgram(program);
const U = {};
for (const key of ['viewProjection', 'exaggeration', 'pointMode', 'mode',
                   'waterHeight', 'time', 'eye'])
  U[key] = gl.getUniformLocation(program, key);
function mesh(vertices, indices) {
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
  if (indices) {
    const e = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, e);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(indices),
                  gl.STATIC_DRAW);
  }
  return {
    vao,
    buffer,
    count : indices ? indices.length : vertices.length / 6,
    indexed : !!indices
  };
}
const n = S.grid, half = (n - 1) * S.spacing / 2, verts = [], indices = [],
      lines = [];
function at(x, y) {
  return S.heights[Math.max(0, Math.min(n - 1, y)) * n +
                   Math.max(0, Math.min(n - 1, x))];
}
for (let y = 0; y < n; y++)
  for (let x = 0; x < n; x++) {
    const dx = (at(x + 1, y) - at(x - 1, y)) /
               (S.spacing * (x > 0 && x < n - 1 ? 2 : 1)),
          dy = (at(x, y + 1) - at(x, y - 1)) /
               (S.spacing * (y > 0 && y < n - 1 ? 2 : 1));
    verts.push(x * S.spacing - half, y * S.spacing - half, at(x, y), -dx, -dy,
               1);
  }
for (let y = 0; y < n - 1; y++)
  for (let x = 0; x < n - 1; x++) {
    const a = y * n + x, b = a + 1, c = a + n, d = c + 1;
    indices.push(a, b, d, a, d, c);
    lines.push(a, b, a, c, a, d);
  }
const ground = mesh(verts, indices), wire = mesh(verts, lines),
      points = mesh(S.points.flatMap(p => [p.x, p.y, p.z + .8, 0, 0, 1]));
let sea = mesh(
    [
      -half, -half, 0, 0, 0, 1, half,  -half, 0, 0, 0, 1,
      half,  half,  0, 0, 0, 1, -half, half,  0, 0, 0, 1
    ],
    [ 0, 1, 2, 0, 2, 3 ]);
function multiply(a, b) {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++)
    for (let r = 0; r < 4; r++)
      for (let k = 0; k < 4; k++)
        o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k];
  return o;
}
const dot = (a, b) => a.reduce((v, x, i) => v + x * b[i], 0),
      cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
                         a[0] * b[1] - a[1] * b[0]],
      unit = a => {
        const l = Math.hypot(...a);
        return a.map(v => v / l);
      };
let az = -1.15, el = .60, radius = half * 3.0, drag = null;
canvas.addEventListener('pointerdown', e => {
  drag = [ e.clientX, e.clientY ];
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointerup', () => drag = null);
canvas.addEventListener('pointermove', e => {
  if (drag) {
    az -= (e.clientX - drag[0]) * .006;
    el = Math.max(.12, Math.min(1.45, el + (e.clientY - drag[1]) * .005));
    drag = [ e.clientX, e.clientY ];
  }
});
canvas.addEventListener('wheel', e => {
  e.preventDefault();
  radius = Math.max(half * .65,
                    Math.min(half * 7, radius * Math.exp(e.deltaY * .001)));
}, {passive : false});
document.querySelector('#reset').onclick = () => {
  az = -1.15;
  el = .60;
  radius = half * 3;
};
gl.enable(gl.DEPTH_TEST);
gl.enable(gl.BLEND);
gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
function draw(m, mode, primitive = gl.TRIANGLES) {
  gl.bindVertexArray(m.vao);
  gl.uniform1i(U.mode, mode);
  gl.uniform1i(U.pointMode, mode === 2);
  if (m.indexed)
    gl.drawElements(primitive, m.count, gl.UNSIGNED_INT, 0);
  else
    gl.drawArrays(primitive, 0, m.count);
}
function frame(t) {
  const dpr = Math.min(devicePixelRatio, 2),
        w = Math.round(canvas.clientWidth * dpr),
        h = Math.round(canvas.clientHeight * dpr);
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  gl.viewport(0, 0, w, h);
  gl.clearColor(.12, .18, .15, 1);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  const ex = Number(height.value), wh = Number(water.value);
  document.querySelector('#heightValue').textContent = ex.toFixed(2) + '×';
  document.querySelector('#waterValue').textContent = wh.toFixed(2) + ' m';
  const target = [ 0, 0, 15 * ex ],
        eye =
            [
              Math.cos(az) * Math.cos(el) * radius,
              Math.sin(az) * Math.cos(el) * radius,
              Math.sin(el) * radius + target[2]
            ],
        f = unit(target.map((v, i) => v - eye[i])),
        r = unit(cross(f, [ 0, 0, 1 ])), u = cross(r, f);
  const view = new Float32Array([
    r[0], u[0], -f[0], 0, r[1], u[1], -f[1], 0, r[2], u[2], -f[2], 0,
    -dot(r, eye), -dot(u, eye), dot(f, eye), 1
  ]);
  const q = 1 / Math.tan(Math.PI / 8), near = .5, far = 3000,
        p = new Float32Array([
          q / (w / h), 0, 0, 0, 0, q, 0, 0, 0, 0, (far + near) / (near - far),
          -1, 0, 0, 2 * far * near / (near - far), 0
        ]);
  gl.uniformMatrix4fv(U.viewProjection, false, multiply(p, view));
  gl.uniform1f(U.exaggeration, ex);
  gl.uniform1f(U.waterHeight, wh * ex);
  gl.uniform1f(U.time, t / 1000);
  gl.uniform3fv(U.eye, eye);
  draw(ground, 0);
  // Water has a separate VAO; replace only its four heights when the view
  // slider changes.
  if (sea.level !== wh) {
    gl.bindBuffer(gl.ARRAY_BUFFER, sea.buffer);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, new Float32Array([
                       -half, -half, wh, 0, 0, 1, half,  -half, wh, 0, 0, 1,
                       half,  half,  wh, 0, 0, 1, -half, half,  wh, 0, 0, 1
                     ]));
    sea.level = wh;
  }
  draw(sea, 1);
  if (document.querySelector('#points').checked)
    draw(points, 2, gl.POINTS);
  if (document.querySelector('#wire').checked) {
    gl.depthFunc(gl.LEQUAL);
    draw(wire, 3, gl.LINES);
    gl.depthFunc(gl.LESS);
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
