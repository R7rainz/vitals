/// Where the beads are. A string of beads is one agent, its light moves on with each step of its work, and the V is the task all of them share.
/// Beads are counted from the end of a string, so 0 is the one that is furthest on. Only places: no light, no clock.
import { clamp, mix, type V3 } from "./lens"

/// The place of bead `i`. `i` need not be whole, so a beat can run between two beads.
export type Lay = (i: number) => V3
/// `after`: how many beads have left the V at its right end. `into`: the bead that stands where the line from the left meets the V.
export type Laid = { lay: Lay; after: number; into: number }

/// The V of the logo: 2 down for 1 across, `n` beads for each of its two strokes. Its middle is at `x`, its upper ends are at `y`.
export type Vee = { x: number; y: number; z: number; high: number; n: number }
export const pitchOf = (v: Vee) => Math.hypot(v.high / 2, v.high) / v.n
export const rightEnd = (v: Vee): V3 => [v.x + v.high / 2, v.y, v.z]

/// The V with the line that leads into it from the left.
export function vee(v: Vee): Laid {
  const half = v.high / 2, pitch = pitchOf(v)
  return {
    after: 0, into: v.n * 2,
    lay: (i) => {
      if (i <= v.n) return [v.x + half * (1 - i / v.n), v.y - v.high * (i / v.n), v.z]
      if (i <= v.n * 2) return [v.x - half * (i / v.n - 1), v.y - v.high * (2 - i / v.n), v.z]
      return [v.x - half - (i - v.n * 2) * pitch, v.y, v.z]
    },
  }
}

/// A soft cable between two places, which leaves and arrives level. `tight` 1 is straight.
export function cable(a: V3, b: V3, tight = 0): V3[] {
  const reach = (b[0] - a[0]) * 0.55, p = [a, [a[0] + reach, a[1], a[2]], [b[0] - reach, b[1], b[2]], b]
  return Array.from({ length: 49 }, (_, j) => {
    const t = j / 48, u = 1 - t
    return [0, 1, 2].map((c) => mix(u * u * u * p[0][c] + 3 * u * u * t * p[1][c] + 3 * u * t * t * p[2][c] + t * t * t * p[3][c], mix(a[c], b[c], t), tight)) as unknown as V3
  })
}
/// A way along corners, each of them rounded.
export function rail(corners: V3[], round: number): V3[] {
  const out: V3[] = [corners[0]]
  for (let i = 1; i < corners.length - 1; i++) {
    const p = corners[i], [a, b] = [corners[i - 1], corners[i + 1]].map((q) => {
      const d = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]), r = Math.min(round, d / 2) / d
      return [0, 1, 2].map((c) => mix(p[c], q[c], r))
    })
    for (let j = 0; j <= 8; j++) { const t = j / 8, u = 1 - t; out.push([0, 1, 2].map((c) => u * u * a[c] + 2 * u * t * p[c] + t * t * b[c]) as unknown as V3) }
  }
  return [...out, corners[corners.length - 1]]
}

/// The string of a helper: through the V of the lead, and then along `way` to its own place. `out` is how far it has come on that way.
export function lead(v: Vee, way: V3[], out = 1): Laid {
  const s = [0]
  for (let j = 1; j < way.length; j++) s.push(s[j - 1] + Math.hypot(way[j][0] - way[j - 1][0], way[j][1] - way[j - 1][1], way[j][2] - way[j - 1][2]))
  const long = s[s.length - 1], after = Math.max(1, Math.round(long / pitchOf(v))), gone = after * out, inside = vee(v)
  return {
    after: gone, into: gone + v.n * 2,
    lay: (i) => {
      // What has not left the V yet lies in it, bead on bead as before.
      if (i >= gone) return inside.lay(i - gone)
      const at = (long * (gone - i)) / after
      let j = 1
      while (j < s.length - 1 && s[j] < at) j++
      const t = clamp((at - s[j - 1]) / (s[j] - s[j - 1] || 1))
      return [0, 1, 2].map((c) => mix(way[j - 1][c], way[j][c], t)) as unknown as V3
    },
  }
}
