/// The one scene of the page. It holds the strings of beads, moves them from stop to stop as the page scrolls, and hangs HTML into the same
/// space. The page tells it what the agents do (`beat`, `asks`), it knows no words. It draws only while something moves and can be seen.
import { between, clamp, lens, mix, mix3, plate, soft, times, type M4, type V3, type View } from "./lens"
import type { Light } from "./light"
import type { Laid } from "./strings"

export type Hue = readonly [number, number, number]
/// Light, not paint: each is stronger than its colour on the page, so that it still reads as that colour when it glows. Done work is silver. A
/// colour is only for the step that runs now, and tells the helpers apart. Warm is for the one that waits.
export const SILVER: Hue = [0.6, 0.63, 0.68], MINT: Hue = [0.1, 0.8, 0.46], BLUE: Hue = [0.13, 0.44, 1], WHITE: Hue = [0.76, 0.79, 0.84], WARM: Hue = [1, 0.4, 0.11]

/// What a string looks like right now. `done` is how much of the V, or of its line, is lit. `flat` 1 waits for you, with a warm light at its end. `out` is how far its line has left the V.
export type Shown = { done: number; flat: number; out: number }
export type Strand = { hue: Hue; /** Keeps no list, so nobody can say how far it is. */ free?: boolean; shown: Shown; to: Shown; beats: { began: number; done: number }[]; flash: number }

/// A place the page scrolls to: where the camera stands, and how the strings lie there. `slot` is the box on the page that was drawn for it.
export type Stop = {
  slot: HTMLElement; wide: number; place: readonly [number, number]
  view: View; bead: number; pitch: number; focus: number; open: number; softest: number; haze: number; swing: number
  /// How much light falls from one string on another, 1 if not given. Less where they lie close, so that a warm light belongs to one of them only.
  spill?: number
  /// How much later each panel goes than the one before it, as a part of the way.
  stays?: number
  /// No way leads here from the stop before it. The strings are there when the visitor comes.
  apart?: true
  /// 1 where all strings are one inside the V, 0 where each keeps its own.
  merge: number
  /// How many beads each stroke of the V has here, and how a string lies.
  n: number; lay: (k: number, s: Shown) => Laid
  /// How strongly old steps, the newest one and a waiting one shine, and how fast the light falls off along the line into the V.
  old: number; fresh: number; head: number; warm: number; tail: number
  /// The line into the V is there for so many beads, and fades within so many more.
  shown: readonly [number, number]
  /// Where it is not for `Shown` to say: how far each string is, how much string `k` waits for you, whether its bead `i` is there, which light
  /// that bead has, and whether a thread leads from it to the next.
  done?: number; asks?: (k: number) => number; there?: (k: number, i: number) => number; lit?: (k: number, i: number) => Hue; linked?: (i: number) => number
  /// Moves what only this stop has, and says whether it still moves.
  move?: (dt: number) => boolean
}
/// Something of HTML that stands in space at one stop. Without `at` it stays on the page and only fades when the page goes on. `lies` says where
/// its own x and y lead. When the V opens, they come in this `order`. One that `grows` was a smaller thing at the stop before: its corner was at
/// `from` and comes to `to`, and it was `k` times as large.
export type Hung = { el: HTMLElement; stop: number; at?: V3; lies?: readonly [V3, V3]; order?: number; grows?: { from: V3; to: V3; k: number }; /** Its box on the page and how much that is scaled, set by `rehang`. */ off?: readonly [number, number, number] }

/// The part of the opening in which the large V becomes the small one. After that its lines grow.
const SHRINK = 0.6
const MANY = 140, PER = 16, BEAT = 1700
/// The size of the numbers for the edges of a panel, see `plate`.
export const EDGE = 1e-3
const near = (a: number, b: number) => Math.abs(a - b) < 0.0008

/// The string of the lead, which the others join.
const LEAD = 1

export class Space {
  strands: Strand[]; stops: Stop[] = []; hung: Hung[] = []
  /// How far the visitor is: 0 at the first stop, 1 at the second.
  way = 1
  /// The V has not opened yet, so the panels that hang on its lines are not there.
  opens = false
  private light?: Light; private frame = 0; private before = 0; private awake = 2; private seen = true; private size = { w: 0, h: 0, ratio: 1, slow: 0, count: 0, sum: 0, mean: 0 }
  private pointer = { x: 0, y: 0, tx: 0, ty: 0 }
  private data = new Float32Array(0); private pos: Float32Array; private own: Float32Array; private there: Float32Array
  readonly box: HTMLElement; readonly canvas: HTMLCanvasElement; still: boolean
  /// How many beads there are at most, for `makeLight`.
  get most() { return this.strands.length * MANY }

  constructor(box: HTMLElement, canvas: HTMLCanvasElement, hues: { hue: Hue; free?: boolean; shown: Shown }[], still: boolean) {
    this.box = box; this.canvas = canvas
    this.strands = hues.map((h) => ({ ...h, shown: { ...h.shown }, to: { ...h.shown }, beats: [], flash: 0 }))
    this.pos = new Float32Array(hues.length * MANY * 3); this.own = new Float32Array(hues.length * MANY * 3); this.there = new Float32Array(hues.length * MANY); this.still = still; this.data = new Float32Array(this.most * PER)
  }

  /// A step happened: a beat runs along the string, and when it arrives the string is lit up to `done`.
  beat(k: number, done: number) {
    const s = this.strands[k]
    if (this.still) s.shown.done = s.to.done = done
    else s.beats.push({ began: performance.now(), done })
    this.wake()
  }
  set(k: number, to: Partial<Shown>) { Object.assign(this.strands[k].to, to); if (this.still) Object.assign(this.strands[k].shown, to); this.wake() }
  /// Holds everything where it was going. What the visitor does still shows, at once and without a beat.
  hold(on: boolean) {
    this.still = on
    // The view follows the mouse softly, and that ends here too.
    if (on) { this.pointer.tx = this.pointer.x; this.pointer.ty = this.pointer.y }
    if (on) for (const s of this.strands) { for (const b of s.beats) s.to.done = b.done; s.beats = []; s.flash = 0; Object.assign(s.shown, s.to) }
    this.wake()
  }
  point(x: number, y: number) { if (this.still) return; this.pointer.tx = x; this.pointer.ty = y; this.wake() }
  wake() { this.awake = 3; if (!this.frame && this.seen) this.frame = requestAnimationFrame(this.tick) }
  see(yes: boolean) { this.seen = yes; if (yes) this.wake(); else { cancelAnimationFrame(this.frame); this.frame = 0; this.before = 0 } }

  give(light: Light) { this.light = light; this.size.w = 0; this.measure() }
  /// Finds out in which box each hung thing is, so that it can stand anywhere on the page.
  rehang() {
    const box = this.box.getBoundingClientRect()
    for (const h of this.hung) { const p = h.el.offsetParent as HTMLElement | null, r = p?.getBoundingClientRect(); h.off = p && r ? [box.left - r.left, box.top - r.top, r.width / p.offsetWidth || 1] : [0, 0, 1] }
    this.wake()
  }
  measure() {
    this.rehang()
    const w = document.documentElement.clientWidth, small = w < 1100
    // On a phone the window grows and shrinks with its address bar. The light keeps the larger size, so that nothing stutters.
    const h = small && w === this.size.w ? Math.max(this.size.h, innerHeight + 240) : innerHeight + 240
    const best = Math.min(devicePixelRatio || 1, small ? 1.6 : 1.5), ratio = Math.max(0.75, best - Math.max(0, this.size.slow) * 0.25)
    if (w !== this.size.w || h !== this.size.h || ratio !== this.size.ratio) {
      Object.assign(this.size, { w, h, ratio })
      this.canvas.style.width = w + "px"; this.canvas.style.height = h + "px"
      this.light?.resize(w, h, ratio)
    }
    this.wake()
  }

  private tick = (now: number) => {
    this.frame = 0
    const dt = this.before ? Math.min(now - this.before, 250) : 16
    if (this.before) this.pace(now - this.before)
    this.before = now
    const moving = this.step(now, dt)
    this.show(now)
    if (moving) this.awake = 3; else this.awake--
    if (this.awake > 0 && this.seen) this.frame = requestAnimationFrame(this.tick); else this.before = 0
  }
  /// A computer that cannot keep up gets fewer pixels, never a slower story. When fewer pixels do not help, something else sets the pace, such as
  /// a screen of 30 pictures a second, and the picture gets sharp again for good.
  private pace(ms: number) {
    const z = this.size
    if (ms > 200 || z.slow < 0) return
    z.sum += ms
    if (++z.count < 45) return
    const mean = z.sum / z.count, before = z.mean
    z.count = z.sum = 0
    if (z.slow && before && mean > before * 0.88) { z.slow = -1; this.measure() }
    else if (mean > 22 && z.slow < 3) { z.mean = mean; z.slow++; this.measure() }
    else z.mean = 0
  }

  private step(now: number, dt: number) {
    let moving = false
    const ease = (a: number, b: number, ms: number) => { if (near(a, b)) return b; moving = true; return mix(a, b, 1 - Math.exp(-dt / ms)) }
    for (const s of this.strands) {
      for (const b of [...s.beats]) if (now - b.began >= BEAT) { s.beats.splice(s.beats.indexOf(b), 1); s.to.done = b.done; s.flash = 1 }
      if (s.beats.length) moving = true
      s.shown.done = ease(s.shown.done, s.to.done, 260); s.shown.flat = ease(s.shown.flat, s.to.flat, 420); s.shown.out = ease(s.shown.out, s.to.out, 700)
      s.flash = ease(s.flash, 0, 700)
    }
    for (const s of this.stops) if (s.move?.(dt)) moving = true
    const p = this.pointer
    p.x = ease(p.x, p.tx, 380); p.y = ease(p.y, p.ty, 380)
    return moving
  }

  /// Where the camera stands now, as numbers for HTML and beads alike.
  private stand(way = this.way) {
    const top = this.box.getBoundingClientRect(), i = clamp(Math.floor(way), 0, Math.max(0, this.stops.length - 2)), a = this.stops[i], b = this.stops[Math.min(i + 1, this.stops.length - 1)], part = clamp(way - i)
    const t = b.apart ? Number(part > 0.5) : a.slot === b.slot ? part : clamp((part - 0.22) / 0.66)
    const at = (s: Stop) => { const r = s.slot.getBoundingClientRect(), u = r.width / s.wide; return { x: r.left - top.left + s.place[0] * u, y: r.top - top.top + s.place[1] * u, u } }
    // When the V opens, the camera is there as soon as the V is. It goes to the left last, so that the V passes below the words.
    const A = at(a), B = at(b), go = soft(a.slot === b.slot ? t / SHRINK : t), v = between(a.view, b.view, go), swing = mix(a.swing, b.swing, go)
    const view = { ...v, yaw: v.yaw + this.pointer.x * swing, pitch: v.pitch + this.pointer.y * swing * 0.6 }
    return { i, a, b, t, go, u: mix(A.u, B.u, go), m: lens(view, mix(A.x, B.x, a.slot === b.slot ? soft((t / SHRINK - 0.35) / 0.65) : go), mix(A.y, B.y, go), mix(A.u, B.u, go)), top: -top.top, there: b.apart ? clamp(Math.abs(part - 0.5) * 9) : 1 }
  }

  /// Puts everything in its place at once, also before the light is there.
  show(now = performance.now()) {
    if (!this.stops.length) return
    const { i, a, b, t: part, go: t, u, m, top, there: all } = this.stand(), own: M4[] = [], opening = a.slot === b.slot
    for (const h of this.hung) {
      const leaves = h.stop === i && !b.apart, comes = h.stop === i + 1 && !b.apart
      let there = 1, at = h.at, lies = h.lies
      // Without the light each section has its own still picture, and what hangs in it stands where that picture shows it.
      if (!this.light) there = this.opens && h.stop === 1 && h.at ? 0 : 1
      // On a way that the panels go along, those of the stops before and after it are not there.
      else if ((h.stop < i && !this.stops[h.stop + 1].apart) || (h.stop > i + 1 && !this.stops[h.stop].apart)) there = 0
      // Where they stand one below the other, the lower ones are still being read when the first one goes.
      else if (leaves) there = soft(1.2 - (part - (h.order ?? 0) * (a.stays ?? 0)) * 4)
      else if (comes && opening && at) {
        // It comes out of the dark behind its place when its line gets there.
        const late = (h.order ?? 0) * 0.05, far = 1 - soft((part - 0.46 - late) / 0.36)
        there = soft((part - 0.52 - late) / 0.24); at = [at[0] + 40 * far, at[1], at[2] - 220 * far]
      } else if (comes && !opening) {
        there = soft(part * 7)
        if (h.grows && at) {
          const { from, to, k } = h.grows, e = soft(part), s = mix(k, 1, e), corner = mix3(from, to, e), q = at
          at = corner.map((c, n) => c + (q[n] - to[n]) * s) as unknown as V3
          lies = (lies ?? [[1, 0, 0], [0, -1, 0]]).map((w) => w.map((c) => c * s)) as unknown as [V3, V3]
        }
      }
      h.el.style.opacity = String(there); h.el.style.visibility = there > 0 ? "" : "hidden"
      if (!at) continue
      const [x, y, k] = h.off ?? [0, 0, 1], c = this.light && (leaves || comes) ? m : (own[h.stop] ??= this.stand(h.stop).m)
      h.el.style.transform = `scale(${1 / k}) translate(${x}px, ${y}px) ${plate(c, at, lies?.[0], lies?.[1], h.lies && EDGE)}`
    }
    if (!this.light) return
    const { w, h, ratio } = this.size, y0 = clamp(top - 120, -120, Math.max(0, this.box.offsetHeight - h + 120))
    this.canvas.style.transform = `translateY(${y0}px)`
    const clip: M4 = times([2 / w, 0, 0, 0, 0, -2 / h, 0, 0, 0, 0, 0, 0, -1, 1 + (2 * y0) / h, 0, 1], m)
    const count = this.fill(a, b, part, now)
    this.light.draw({
      beads: this.data, count, clip, px: u * ratio * mix(a.view.zoom, b.view.zoom, t), focus: mix(a.focus, b.focus, t), open: mix(a.open, b.open, t), softest: mix(a.softest, b.softest, t), haze: mix(a.haze, b.haze, t), there: all,
    })
  }

  /// Lays out all beads and works out their light. A bead is lit by itself, by the beads around it, and by the few bright ones wherever they are.
  private fill(a: Stop, b: Stop, part: number, now: number) {
    // Lines grow out of the V when it has arrived. Nobody asks before that.
    const grows = b.merge > a.merge, t = grows ? soft(part / SHRINK) : soft(part), out = grows ? soft((part - 0.36) / 0.58) : 1, line = grows ? soft((part - 0.56) / 0.36) : t, gone = grows ? soft(part / 0.16) * (1 - soft((part - 0.5) / 0.14)) : 0, here = t < 0.5 ? a : b
    const { pos, own, there, data, strands } = this, K = strands.length, lamps: number[] = [], left: number[] = []
    const old = mix(a.old, b.old, t), fresh = mix(a.fresh, b.fresh, t), headLight = mix(a.head, b.head, t), warm = mix(a.warm, b.warm, t), tail = mix(a.tail, b.tail, t), pitch = mix(a.pitch, b.pitch, t)
    for (let k = 0; k < K; k++) {
      const s = strands[k], A = a.lay(k, s.shown), B = t ? b.lay(k, { ...s.shown, out: s.shown.out * out }) : A
      const lane = (st: Stop, L: Laid) => { const long = L.after > 0.5 ? L.after : st.n * 2; return { front: s.free && st.done === undefined ? -9 : long * (1 - (st.done ?? s.shown.done)), into: L.into } }
      const la = lane(a, A), lb = lane(b, B), front = mix(la.front, lb.front, t), into = mix(la.into, lb.into, t), flat = mix(a.asks?.(k) ?? s.shown.flat, b.asks?.(k) ?? s.shown.flat, t) * (grows ? out : 1), quick = 1 - flat, done = mix(a.done ?? s.shown.done, b.done ?? s.shown.done, t)
      left[k] = mix(A.after, B.after, t)
      for (let i = 0; i < MANY; i++) {
        const o = (k * MANY + i) * 3, be = mix(a.there?.(k, i) ?? 1, b.there?.(k, i) ?? 1, t)
        const p = t <= 0 ? A.lay(i) : t >= 1 ? B.lay(i) : mix3(A.lay(i), B.lay(i), t)
        pos[o] = p[0]; pos[o + 1] = p[1]; pos[o + 2] = p[2]
        there[k * MANY + i] = be * (1 - soft((i - into - mix(a.shown[0], b.shown[0], line)) / mix(a.shown[1], b.shown[1], line))) * (i > into ? 1 - gone : 1)
        const trail = Math.exp(-Math.max(0, i - into) / tail), behind = i - front, on = clamp(behind + 1)
        const silver = trail * on * (old + (s.free ? 0 : fresh * Math.exp(-Math.max(0, behind) / 6))) * quick
        let hue = s.free ? 0 : trail * headLight * (0.75 + s.flash) * Math.exp(-(behind * behind) / 0.5) * on * quick * (done < 0.995 ? 1 : s.flash)
        for (const beat of s.beats) {
          const q = (now - beat.began) / BEAT, run = q * q * (3 - 2 * q), head = mix(into + 22, s.free ? -6 : front, run), d = i - head, up = Math.min(1, q * 5)
          const shine = d < 0 ? Math.exp(-d * d * 1.2) : Math.exp(-d / 2.6)
          hue += headLight * 0.85 * shine * up * trailOf(i, into, tail * 2.4)
          // The beat itself: the line gives way for a moment, as it does in the app.
          pos[o + 1] -= Math.max(0, 1 - Math.abs(d) / 2) * pitch * 0.7 * up * (1 - run * 0.6)
        }
        const w = warm * flat * Math.max(0, 1 - i * 2), H = s.hue, lit = here.lit?.(k, i)
        for (let c = 0; c < 3; c++) own[o + c] = (lit ? lit[c] : SILVER[c] * silver + H[c] * hue + WARM[c] * w) * be
        if (hue > headLight * 0.4 || w > warm * 0.4) lamps.push(o)
      }
    }
    // Where the strings are one, the lead's beads carry the light of all, and the others are not drawn a second time.
    const one = mix(a.merge, b.merge, t)
    if (one > 0) for (let k = 0; k < K; k++) if (k !== LEAD) for (let i = Math.max(0, Math.ceil(left[k])); i < MANY; i++) {
      const o = (k * MANY + i) * 3, q = (LEAD * MANY + Math.round(i - left[k])) * 3
      for (let c = 0; c < 3; c++) own[q + c] = Math.max(own[q + c], own[o + c] * one)
      there[k * MANY + i] *= 1 - one
    }
    // Back to front: the last string is the furthest one, and the beads far down a string are behind its end.
    let n = 0
    const size = mix(a.bead, b.bead, t), reach = pitch * pitch, spill = mix(a.spill ?? 1, b.spill ?? 1, t)
    for (let k = K - 1; k >= 0; k--) for (let i = MANY - 1; i >= 0; i--) {
      const o = (k * MANY + i) * 3, x = pos[o], y = pos[o + 1], z = pos[o + 2]
      let fr = 0, fg = 0, fb = 0, dx = 0, dy = 0, dz = 0
      const from = (q: number, gain: number) => {
        const X = pos[q] - x, Y = pos[q + 1] - y, Z = pos[q + 2] - z, g = (gain * reach) / (X * X + Y * Y + Z * Z + reach * 0.3), r = own[q], gg = own[q + 1], bb = own[q + 2], sum = g * (r + gg + bb)
        fr += r * g; fg += gg * g; fb += bb * g; dx += X * sum; dy += Y * sum; dz += Z * sum
      }
      for (let kk = Math.max(0, k - 1); kk <= Math.min(K - 1, k + 1); kk++) for (let j = Math.max(0, i - 2); j <= Math.min(MANY - 1, i + 2); j++) if (kk !== k || j !== i) from((kk * MANY + j) * 3, kk === k ? 0.3 : 0.3 * spill)
      for (const q of lamps) if (q !== o) from(q, Math.floor(q / 3 / MANY) === k ? 0.75 : 0.75 * spill)
      const d = n++ * PER
      data[d] = x; data[d + 1] = y; data[d + 2] = z; data[d + 3] = size
      data[d + 4] = own[o]; data[d + 5] = own[o + 1]; data[d + 6] = own[o + 2]; data[d + 7] = i ? (here.linked?.(i) ?? 1) : 0
      data[d + 8] = fr; data[d + 9] = fg; data[d + 10] = fb; data[d + 11] = there[k * MANY + i]; data[d + 12] = dx; data[d + 13] = dy; data[d + 14] = dz
    }
    return n
  }

  /// The light went out. What hangs in space goes back to where the still pictures show it.
  lose() { this.light = undefined }
  free() { this.see(false); this.light?.free(); this.light = undefined }
}
const trailOf = (i: number, into: number, tail: number) => Math.exp(-Math.max(0, i - into) / tail)
