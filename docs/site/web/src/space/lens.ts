/// The one camera of the page: it says where a place in space lands on the page, in CSS pixels. The beads (light.ts) and the HTML that hangs in
/// space (panels, the app) both take it from here, so they can never stand apart. Plain arithmetic, it draws nothing.
export type V3 = readonly [number, number, number]
/// 16 numbers, column by column, as CSS `matrix3d` and WebGL want them.
export type M4 = number[]

/// `pivot` is the place the camera turns around, and `dist` how far away it stands. At the pivot 1 unit is `zoom` units of the drawing.
export type View = { pivot: V3; yaw: number; pitch: number; dist: number; zoom: number }

export const mix = (a: number, b: number, t: number) => a + (b - a) * t
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v))
/// Starts and ends softly.
export const soft = (t: number) => ((t = clamp(t)), t * t * t * (t * (t * 6 - 15) + 10))
export const mix3 = (a: V3, b: V3, t: number): V3 => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]
export const between = (a: View, b: View, t: number): View => ({ pivot: mix3(a.pivot, b.pivot, t), yaw: mix(a.yaw, b.yaw, t), pitch: mix(a.pitch, b.pitch, t), dist: mix(a.dist, b.dist, t), zoom: mix(a.zoom, b.zoom, t) })

export const times = (a: M4, b: M4): M4 => Array.from({ length: 16 }, (_, i) => {
  const c = i >> 2, r = i & 3
  return a[r] * b[c * 4] + a[r + 4] * b[c * 4 + 1] + a[r + 8] * b[c * 4 + 2] + a[r + 12] * b[c * 4 + 3]
})

/// World to page: the pivot lands at `x`, `y`, and `s` is how many pixels one unit of the drawing has. The third row is how near a place is to
/// the camera, the fourth its distance as a part of `dist`, so 1 at the pivot. World y goes up, page y down.
export function lens(v: View, x: number, y: number, s: number): M4 {
  const cy = Math.cos(v.yaw), sy = Math.sin(v.yaw), cp = Math.cos(v.pitch), sp = Math.sin(v.pitch), [px, py, pz] = v.pivot
  const rows = [[cy, 0, -sy], [-sp * sy, cp, -sp * cy], [cp * sy, sp, cp * cy]]
  const [qx, qy, qz] = rows.map((r) => [...r, -(r[0] * px + r[1] * py + r[2] * pz)])
  const w = qz.map((n, i) => (i === 3 ? 1 : 0) - n / v.dist), k = s * v.zoom
  const X = qx.map((n, i) => n * k + w[i] * x), Y = qy.map((n, i) => -n * k + w[i] * y)
  return [0, 1, 2, 3].flatMap((i) => [X[i], Y[i], qz[i], w[i]])
}

/// Where a place in space stands on the page, and how large things are there.
export function seen(m: M4, [x, y, z]: V3) {
  const at = (r: number) => m[r] * x + m[r + 4] * y + m[r + 8] * z + m[r + 12], w = at(3)
  return { x: at(0) / w, y: at(1) / w, near: 1 / w }
}

/// The `matrix3d` of a flat thing whose top left corner is at `at`, with its own x along `right` and its own y along `down`, one unit for a pixel.
export function plate(m: M4, at: V3, right: V3 = [1, 0, 0], down: V3 = [0, -1, 0], by = 1): string {
  const t = times(m, [...right, 0, ...down, 0, 0, 0, 1, 0, ...at, 1])
  // Its depth is left out: HTML is put in order by the page, not by the camera.
  for (const i of [2, 6, 14]) t[i] = 0
  t[8] = t[9] = t[11] = 0; t[10] = 1
  // All numbers times the same one are the same place. Only what paints without depth, as a print or the still picture of a WebKit test browser,
  // takes that as the size: it needs a last number of 1 for a front, and with a tiny one it leaves out the edges, which it would put beside it.
  return `matrix3d(${t.map((n) => +((n / t[15]) * by).toPrecision(7)).join()})`
}
