/// Draws the beads and the threads they sit on: glass beads that are lit from inside, seen through a lens with a depth of field, with the glow of
/// real light. It is given places, sizes and light for each bead and knows nothing about agents, scrolling or the page. three.js is loaded with
/// this file only, after the words of the page.
import {
  BufferAttribute, Camera, CustomBlending, DynamicDrawUsage, GLSL3, HalfFloatType, InstancedBufferAttribute, InstancedBufferGeometry, InstancedInterleavedBuffer, InterleavedBufferAttribute, LinearFilter,
  Mesh, NoBlending, OneFactor, OneMinusSrcAlphaFactor, RawShaderMaterial, Scene, Vector2, Vector4, Matrix4, WebGLRenderer, WebGLRenderTarget, type Texture,
} from "three"
import type { M4 } from "./lens"

/// For each bead: x, y, z, radius | its own light r, g, b, how much of the thread to the next is there | the light that falls on it r, g, b, how much of
/// it is there | where that light comes from.
export const PER = 16
export type Picture = {
  beads: Float32Array; count: number
  /// World to clip space. The fourth row is the distance as a part of the camera's, so 1 at the pivot.
  clip: M4
  /// Pixels of the canvas for one unit at the pivot. Where it is sharp, how fast it gets soft, and the softest it may get, in such pixels.
  px: number; focus: number; open: number; softest: number
  /// How quickly things far behind the pivot fade into the ground, and how much all of it is there (0 to 1).
  haze: number; there: number
}

const HEAD = "precision highp float;\n"
const CAMERA = `
uniform mat4 clip; uniform vec2 size; uniform float px; uniform vec4 lensing; uniform float haze;
float circle(float w) { return min(lensing.z * px, lensing.y * px * abs(w - lensing.x) / w); }
`
const beadVertex = HEAD + CAMERA + `
in vec2 corner; in vec4 a; in vec4 b; in vec4 c; in vec4 d;
out vec2 at; out float r; out float blur; out vec3 own; out vec3 falls; out vec3 from; out float fade;
void main() {
  vec4 p = clip * vec4(a.xyz, 1.); float w = p.w;
  r = a.w * px / w; blur = circle(w); own = b.rgb; falls = c.rgb; from = d.xyz;
  fade = exp(-haze * max(0., w - 1.)) * c.a;
  float whole = r + blur + 1.5;
  at = corner * whole;
  gl_Position = w < .05 || a.w <= 0. || c.a < .004 ? vec4(2., 2., 2., 1.) : vec4(p.xy + corner * whole * 2. / size * w, 0., w);
}`
const beadFragment = HEAD + `
in vec2 at; in float r; in float blur; in vec3 own; in vec3 falls; in vec3 from; in float fade;
uniform float there; out vec4 color;
// The room is a dark studio: a long soft lamp above, a narrow one at the left, and a faint one far behind. Their edges are clear, so that the
// glass has clear lights in it.
vec3 room(vec3 r) {
  vec2 up = r.xz / max(r.y, .001), side = r.yz / max(-r.x, .001);
  float above = r.y > 0. ? smoothstep(1.55, 1.25, abs(up.x)) * smoothstep(-1.05, -.85, up.y) * smoothstep(.5, .1, up.y) : 0.;
  float left = r.x < 0. ? smoothstep(1.3, 1.1, abs(side.x)) * smoothstep(-.28, -.18, side.y) * smoothstep(.34, .24, side.y) : 0.;
  float behind = smoothstep(.55, 1., -r.z) * smoothstep(-.3, .7, r.y);
  return above * vec3(2.5, 2.52, 2.6) + left * vec3(1.15, 1.2, 1.32) + behind * vec3(.30, .31, .34);
}
void main() {
  float d = length(at), whole = r + blur, inner = abs(r - blur);
  // A round thing seen through a round opening. Its light is spread over a larger place, so it gets weaker.
  float cover = (1. - smoothstep(inner - .7, whole + .7, d)) * min(1., r * r / max(blur * blur, .0001));
  if (cover < .002) discard;
  vec2 u = at / whole; float z = sqrt(max(0., 1. - dot(u, u)));
  vec3 n = vec3(u, z), back = reflect(vec3(0., 0., -1.), n);
  float edge = pow(1. - z, 3.), sharp = 1. - blur / whole;
  // Clear, smoked glass: it has no colour of its own. What makes it glass is what it shows of the room, on its skin and, upside down, inside.
  vec3 through = normalize(vec3(-u * 1.7, -.55 - z));
  vec3 body = room(back) * (.17 + .83 * edge) + room(through) * .26 * (1. - edge) + vec3(.0035, .0036, .0040);
  body += edge * vec3(.030, .032, .036);
  // Light of its neighbours goes through the glass and glints on it.
  float far = length(from) + .0001; vec3 l = from / far;
  body += falls * (pow(max(0., dot(n, l) * .5 + .5), 2.5) * .40 + pow(max(0., dot(back, l)), 60.) * 3.2 + edge * .28);
  // Its own light is a small lamp in the middle, and the glass gathers it at its foot.
  float q = length(u);
  vec3 lit = own * mix(.38, 7.4 * exp(-q * q * 34.) + .15 * exp(-q * q * 4.) + .02 + .22 * edge * smoothstep(1., .7, z)
    + 1.05 * pow(max(0., dot(n, vec3(0., -.86, .5))), 11.), sharp);
  color = vec4(mix(body * .7, body, sharp) + lit, 1.) * cover * fade * there;
}`
const threadVertex = HEAD + CAMERA + `
in vec2 corner; in vec4 a; in vec4 b; in vec4 c; in vec4 a2; in vec4 b2;
out float side; out float wide; out float soft; out vec3 light; out float fade;
void main() {
  vec4 p = clip * vec4(a.xyz, 1.), q = clip * vec4(a2.xyz, 1.);
  vec2 way = (q.xy / q.w - p.xy / p.w) * size; vec2 n = normalize(vec2(-way.y, way.x) + 1e-6);
  float t = corner.x * .5 + .5; vec4 e = mix(p, q, t); float w = e.w;
  soft = circle(w); wide = max(.55, .035 * mix(a.w, a2.w, t) * px / w);
  fade = exp(-haze * max(0., w - 1.)) * c.a * b.w;
  light = mix(b.rgb, b2.rgb, t);
  side = corner.y * (wide + soft + 1.);
  gl_Position = b.w * c.a < .004 || p.w < .05 || q.w < .05 ? vec4(2., 2., 2., 1.) : vec4(e.xy + n * side * 2. / size * w, 0., w);
}`
const threadFragment = HEAD + `
in float side; in float wide; in float soft; in vec3 light; in float fade; uniform float there; out vec4 color;
void main() {
  float cover = (1. - smoothstep(max(0., wide - soft) - .5, wide + soft + .5, abs(side))) * min(1., wide / max(soft, .0001));
  color = vec4(vec3(.028, .029, .032) + light * .14, .5) * cover * fade * there;
}`

const flat = HEAD + "in vec2 corner; out vec2 uv; void main() { uv = corner * .5 + .5; gl_Position = vec4(corner, 0., 1.); }"
const downFragment = HEAD + `
in vec2 uv; uniform sampler2D from; uniform vec2 step; uniform float first; out vec4 color;
vec3 at(vec2 o) { return texture(from, uv + o * step).rgb; }
vec3 calm(vec3 c) { return c / (1. + first * max(c.r, max(c.g, c.b))); }
void main() {
  vec3 m = calm(at(vec2(0.))) * .125;
  m += (calm(at(vec2(-2., -2.))) + calm(at(vec2(2., -2.))) + calm(at(vec2(-2., 2.))) + calm(at(vec2(2., 2.)))) * .03125;
  m += (calm(at(vec2(0., -2.))) + calm(at(vec2(-2., 0.))) + calm(at(vec2(2., 0.))) + calm(at(vec2(0., 2.)))) * .0625;
  m += (calm(at(vec2(-1., -1.))) + calm(at(vec2(1., -1.))) + calm(at(vec2(-1., 1.))) + calm(at(vec2(1., 1.)))) * .125;
  color = vec4(m, 1.);
}`
const upFragment = HEAD + `
in vec2 uv; uniform sampler2D from; uniform sampler2D same; uniform vec2 step; uniform float share; out vec4 color;
vec3 at(vec2 o) { return texture(from, uv + o * step).rgb; }
void main() {
  vec3 s = at(vec2(0.)) * .25 + (at(vec2(-1., 0.)) + at(vec2(1., 0.)) + at(vec2(0., -1.)) + at(vec2(0., 1.))) * .125
    + (at(vec2(-1., -1.)) + at(vec2(1., -1.)) + at(vec2(-1., 1.)) + at(vec2(1., 1.))) * .0625;
  color = vec4(mix(texture(same, uv).rgb, s, share), 1.);
}`
const lastFragment = HEAD + `
in vec2 uv; uniform sampler2D sharp; uniform sampler2D glow; uniform float strength; out vec4 color;
float grain(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
void main() {
  vec4 s = texture(sharp, uv);
  vec3 light = s.rgb + texture(glow, uv).rgb * strength;
  // As on film: more light bends towards white instead of being cut off.
  vec3 c = 1. - exp(-light * 1.25);
  c = mix(c * 12.92, 1.055 * pow(max(c, .0031308), vec3(1. / 2.4)) - .055, step(.0031308, c));
  c = max(vec3(0.), c + (grain(gl_FragCoord.xy) - .5) / 255. * step(.002, c));
  // The ground of the page lies behind it. A bead covers it, and a glow as much as it is bright.
  color = vec4(c, max(s.a, max(c.r, max(c.g, c.b))));
}`

export type Light = { draw: (p: Picture) => void; resize: (width: number, height: number, ratio: number) => void; free: () => void }

export async function makeLight(canvas: HTMLCanvasElement, most: number): Promise<Light> {
  const gl = new WebGLRenderer({ canvas, antialias: false, alpha: true, depth: false, stencil: false, powerPreference: "high-performance" })
  gl.autoClear = false; gl.setClearColor(0, 0)
  const camera = new Camera(), quad = new BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2), index = new BufferAttribute(new Uint16Array([0, 1, 2, 0, 2, 3]), 1)
  const data = new InstancedInterleavedBuffer(new Float32Array(most * PER), PER, 1).setUsage(DynamicDrawUsage)
  const shared = { clip: { value: new Matrix4() }, size: { value: new Vector2() }, px: { value: 1 }, lensing: { value: new Vector4() }, haze: { value: 0 }, there: { value: 1 } }
  const over = { glslVersion: GLSL3, depthTest: false, depthWrite: false, transparent: true, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor } as const
  const shape = (names: [string, number][]) => {
    const g = new InstancedBufferGeometry()
    g.setAttribute("corner", quad); g.setIndex(index)
    for (const [name, offset] of names) g.setAttribute(name, new InterleavedBufferAttribute(data, 4, offset))
    return g
  }
  const beads = new Mesh(shape([["a", 0], ["b", 4], ["c", 8], ["d", 12]]), new RawShaderMaterial({ ...over, vertexShader: beadVertex, fragmentShader: beadFragment, uniforms: shared }))
  const threads = new Mesh(shape([["a", 0], ["b", 4], ["c", 8], ["a2", PER], ["b2", PER + 4]]), new RawShaderMaterial({ ...over, vertexShader: threadVertex, fragmentShader: threadFragment, uniforms: shared }))
  threads.frustumCulled = beads.frustumCulled = false; beads.renderOrder = 1
  const world = new Scene(); world.add(threads, beads)

  const plain = { glslVersion: GLSL3, depthTest: false, depthWrite: false, blending: NoBlending, vertexShader: flat } as const
  const none = null as Texture | null
  const down = new RawShaderMaterial({ ...plain, fragmentShader: downFragment, uniforms: { from: { value: none }, step: { value: new Vector2() }, first: { value: 0 } } })
  const up = new RawShaderMaterial({ ...plain, fragmentShader: upFragment, uniforms: { from: { value: none }, same: { value: none }, step: { value: new Vector2() }, share: { value: 0.6 } } })
  const last = new RawShaderMaterial({ ...plain, fragmentShader: lastFragment, uniforms: { sharp: { value: none }, glow: { value: none }, strength: { value: 0.30 } } })
  const sheet = new InstancedBufferGeometry(); sheet.setAttribute("corner", quad); sheet.setIndex(index); sheet.instanceCount = 1
  const screen = new Mesh(sheet, down as RawShaderMaterial), post = new Scene(); screen.frustumCulled = false; post.add(screen)

  const target = () => new WebGLRenderTarget(1, 1, { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, generateMipmaps: false })
  const sharp = target(), small = Array.from({ length: 6 }, target), wide = Array.from({ length: 5 }, target)
  const pass = (material: RawShaderMaterial, to: WebGLRenderTarget | null) => { screen.material = material; gl.setRenderTarget(to); gl.render(post, camera) }

  await Promise.all([gl.compileAsync(world, camera), ...[down, up, last].map((m) => { screen.material = m; return gl.compileAsync(post, camera) })])

  return {
    resize(width, height, ratio) {
      gl.setPixelRatio(ratio); gl.setSize(width, height, false)
      const w = gl.domElement.width, h = gl.domElement.height
      sharp.setSize(w, h); shared.size.value.set(w, h)
      small.forEach((t, i) => t.setSize(Math.max(2, w >> (i + 1)), Math.max(2, h >> (i + 1))))
      wide.forEach((t, i) => t.setSize(small[i].width, small[i].height))
    },
    draw(p) {
      ;(data.array as Float32Array).set(p.beads.subarray(0, p.count * PER)); data.clearUpdateRanges(); data.addUpdateRange(0, p.count * PER); data.needsUpdate = true
      beads.geometry.instanceCount = p.count; threads.geometry.instanceCount = Math.max(0, p.count - 1)
      shared.clip.value.fromArray(p.clip); shared.px.value = p.px
      shared.lensing.value.set(p.focus, p.open, p.softest, 0); shared.haze.value = p.haze; shared.there.value = p.there
      gl.setRenderTarget(sharp); gl.clear(); gl.render(world, camera)
      let from = sharp
      small.forEach((to, i) => { down.uniforms.from.value = from.texture; down.uniforms.step.value.set(1 / from.width, 1 / from.height); down.uniforms.first.value = i ? 0 : 0.12; pass(down, to); from = to })
      for (let i = wide.length - 1; i >= 0; i--) {
        up.uniforms.from.value = from.texture; up.uniforms.same.value = small[i].texture; up.uniforms.step.value.set(1 / from.width, 1 / from.height)
        pass(up, wide[i]); from = wide[i]
      }
      last.uniforms.sharp.value = sharp.texture; last.uniforms.glow.value = from.texture
      pass(last, null)
    },
    free() {
      for (const t of [sharp, ...small, ...wide]) t.dispose()
      for (const m of [down, up, last, beads.material, threads.material]) m.dispose()
      beads.geometry.dispose(); threads.geometry.dispose(); sheet.dispose(); gl.dispose(); gl.forceContextLoss()
    },
  }
}
