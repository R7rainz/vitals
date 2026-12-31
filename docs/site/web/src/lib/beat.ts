/// The one movement of Vitals, the same as in the films: a line of round dots whose beat is a V. The V opens into one line for each agent, and
/// they fold back into it. It only works out places, it draws nothing and has no clock.
export const SLOPE = 2 // 2 down for 1 across, the slope of the letter V
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v))
export const mix = (a: number, b: number, t: number) => a + (b - a) * t
export const inOut = (t: number, p = 3) => ((t = clamp(t)) < 0.5 ? 0.5 * (2 * t) ** p : 1 - 0.5 * (2 - 2 * t) ** p)

export type Shape = { x: number; y: number; D: number; wide: number; step: number; nest: number; open: number }
export type Line = { a: number; b: number; d: number; y: number; x0: number; x1: number }
/// Which part of a line a dot is on.
export const Part = { before: 0, down: 1, work: 2, up: 3, after: 4 } as const
export type Dot = { x: number; y: number; way: number; part: number }

/// Line k of n. Line 0 is the lead and stays at the top, the last one goes deepest. Closed (open 0) all of them are one V.
export function line(k: number, n: number, o: Shape): Line {
  const d = mix(o.D, k * o.step, o.open), inset = (n - 1 - k) * o.nest * o.open
  const a = o.x + inset, b = o.x + o.D + o.wide * o.open - inset
  return { a, b, d, y: o.y, x0: a + d / SLOPE, x1: b - d / SLOPE }
}

/// The dots of a line from left to right. There is always one in the left corner, so nothing jumps while a line opens.
export function dots(l: Line, left: number, right: number, pitch: number): Dot[] {
  const out: Dot[] = [], before = l.a - left
  const p = [[l.a, l.y], [l.x0, l.y + l.d], [l.x1, l.y + l.d], [l.b, l.y], [Math.max(right, l.b), l.y]]
  let s = (before % pitch) - before
  for (; s < 0; s += pitch) out.push({ x: l.a + s, y: l.y, way: s, part: 0 })
  let run = 0, next = Math.max(0, s)
  for (let i = 0; i < p.length - 1; i++) {
    const [x, y] = p[i], [X, Y] = p[i + 1], L = Math.hypot(X - x, Y - y)
    for (; next <= run + L + 0.01; next += pitch) {
      const t = L ? (next - run) / L : 0
      out.push({ x: mix(x, X, t), y: mix(y, Y, t), way: next, part: i + 1 })
    }
    run += L
  }
  return out
}

/// How deep a V is whose strokes are `count` dots long.
export const depth = (pitch: number, count: number) => (pitch * count * 2) / Math.sqrt(5)
/// One step of an agent is the same V, small, four dots wide: how far a dot at distance dx from its middle is pushed down.
export const step = (dx: number, pitch: number) => Math.max(0, 1 - Math.abs(dx) / (2 * pitch)) * 1.7 * pitch
