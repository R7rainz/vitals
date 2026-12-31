/// The places the scene can be at, for a wide and a narrow window: the shared task as one large V (signal), the lead with its helpers (team), the
/// app, the steps of one message (steps), and the V again (end). Numbers are pixels of the drawing they were made for, 1440 or 390 wide, with
/// the middle of that drawing at 0, 0 in space.
import { STEPS } from "@/parts/steps"
import { LEAD } from "@/parts/story"
import { lens, mix, seen, type V3, type View } from "@/space/lens"
import { MINT, SILVER, WHITE, type Hue, type Stop } from "@/space/space"
import { cable, lead, pitchOf, rail, rightEnd, vee, type Laid, type Vee } from "@/space/strings"

export type Plate = { k: number; x: number; y: number; w: number; h: number; z: number }
export type Drawn = Omit<Stop, "slot"> & { tall: number; plates: Plate[]; thick: number }
/// The place of a panel's corner in space.
export const corner = (d: Drawn, p: Plate): V3 => [p.x - d.wide / 2, d.tall / 2 - p.y, p.z]

/// The V has as many beads here as in the team, so that it stays the same V on its way.
const BEADS = { wide: 14, narrow: 12 }
function signal(wide: boolean): Drawn {
  const gap = wide ? 74 : 38, v = (k: number): Vee => ({ x: 0, y: wide ? 262 : 134, z: -k * gap, high: wide ? 524 : 268, n: wide ? BEADS.wide : BEADS.narrow }), pitch = pitchOf(v(0))
  return {
    wide: wide ? 1440 : 390, tall: wide ? 900 : 356, place: wide ? [1012, 440] : [204, 200], plates: [], thick: 0,
    view: { pivot: [0, 0, -2 * gap], yaw: 0.52, pitch: 0.13, dist: wide ? 1500 : 860, zoom: 1.02 },
    bead: pitch * 0.35, pitch, focus: 0.95, open: wide ? 44 : 20, softest: wide ? 30 : 15, haze: 1.7, swing: 0.13,
    n: v(0).n, lay: (k) => vee(v(k)), merge: 0, spill: 0.4, done: 1, asks: () => 0, old: 0.3, fresh: 0.5, head: 3.6, warm: 7, tail: 5, shown: wide ? [0, 5] : [0, 12],
  }
}

function team(wide: boolean): Drawn {
  const W = wide ? 1440 : 390, H = wide ? 900 : 840, at = (x: number, y: number, z: number): V3 => [x - W / 2, H / 2 - y, z]
  const view: View = { pivot: [0, 0, 0], yaw: wide ? 0.2 : -0.07, pitch: wide ? 0.05 : 0.02, dist: wide ? 1500 : 1200, zoom: 1 }
  // Whoever asks stands at the top, as in the app.
  const plates: Plate[] = wide
    ? [{ k: 0, x: 982, y: 138, w: 360, h: 222, z: 60 }, { k: 2, x: 1006, y: 386, w: 336, h: 134, z: -10 }, { k: 3, x: 1006, y: 545, w: 336, h: 134, z: -30 }, { k: 4, x: 1012, y: 704, w: 336, h: 134, z: -60 }]
    : [{ k: 0, x: 20, y: 152, w: 312, h: 212, z: 12 }, { k: 2, x: 20, y: 380, w: 312, h: 138, z: 0 }, { k: 3, x: 20, y: 534, w: 312, h: 138, z: 0 }, { k: 4, x: 20, y: 688, w: 312, h: 138, z: 0 }]
  // All panels end on the line where the header ends, as the camera sees them.
  if (wide) for (const p of plates) { const m = lens(view, W / 2, H / 2, 1); for (let i = 0; i < 6; i++) p.x += 1344 - seen(m, at(p.x + p.w, p.y + p.h / 2, p.z)).x }
  const base = wide ? at(560, 634, 0) : at(164, 30, 0), v: Vee = { x: base[0], y: base[1], z: base[2], high: wide ? 224 : 92, n: wide ? BEADS.wide : BEADS.narrow }, pitch = pitchOf(v), end = rightEnd(v)
  const way = (k: number, flat: number): V3[] => {
    const i = plates.findIndex((q) => q.k === k), p = plates[i]
    if (wide) return cable(end, at(p.x - 7, p.y + 28, p.z), flat)
    // On a phone the strings run down beside the panels, each on a track of its own. The outer ones go further.
    const x = 345 + i * 9.5, y = 54 - i * 8, port = p.y + 28
    return rail([end, at(end[0] + W / 2 + 22, y, 0), at(x, y, 0), at(x, port, p.z), at(p.x + p.w + 4, port, p.z)], 13)
  }
  return {
    wide: W, tall: H, place: [W / 2, H / 2], plates, view, thick: wide ? 12 : 7,
    bead: pitch * 0.35, pitch, focus: 0.98, open: wide ? 44 : 10, softest: wide ? 20 : 8, haze: wide ? 1.1 : 0.6, swing: wide ? 0.09 : 0,
    n: v.n, merge: 1, stays: wide ? 0 : 0.1, spill: wide ? 0.5 : 0.12, old: 0.2, fresh: 0.5, head: 3.8, warm: 7, tail: 10, shown: [90, 10],
    lay: (k, s) => (plates.some((q) => q.k === k) ? lead(v, way(k, s.flat), s.out) : vee(v)),
  }
}

/// What the recording of the app shows at this moment. Film.tsx sets it, so that the strings tell the same as the film.
export const film = { asks: 1, team: 1 }
/// Where the lead and each helper stand in the recording, by string, from its top. Whoever asks goes to the top. Phones have one of their own.
const FILM = { wide: { w: 1400, h: 970, rows: [175, 82, 144, 206, 237], asks: [144, 82, 175, 206, 237] }, narrow: { w: 724, h: 938, rows: [82, 20, 51, 113, 144], asks: [51, 20, 82, 113, 144] } }
function app(wide: boolean): Drawn {
  const W = wide ? 1440 : 390, H = wide ? 900 : 500, at = (x: number, y: number, z: number): V3 => [x - W / 2, H / 2 - y, z], f = wide ? FILM.wide : FILM.narrow
  const w = wide ? 850 : 322, u = w / f.w, p: Plate = { k: -1, x: wide ? 560 : 44, y: wide ? 142 : 40, w, h: Math.round(f.h * u), z: 0 }, pitch = wide ? 18 : 8.5
  return {
    wide: W, tall: H, place: [W / 2, H / 2], plates: [p], thick: wide ? 22 : 10,
    view: { pivot: [0, 0, 0], yaw: wide ? -0.3 : -0.12, pitch: wide ? 0.1 : 0.05, dist: wide ? 1500 : 1000, zoom: 1 },
    bead: pitch * 0.31, pitch, focus: 1.02, open: wide ? 40 : 14, softest: wide ? 24 : 9, haze: 1.2, swing: wide ? 0.09 : 0.05,
    n: 12, merge: 0, spill: 0.08, old: 0.22, fresh: 0.4, head: 3.4, warm: 7, tail: 60, shown: [90, 10], asks: (k) => (k === 0 ? film.asks : 0), there: (k) => (k === LEAD ? 1 : film.team),
    lay: (k): Laid => { const y = p.y + mix(f.rows[k], f.asks[k], film.asks) * u; return { after: 26, into: 50, lay: (i) => at(p.x - 6 - i * pitch, y, wide ? -11 : -5) } },
  }
}

/// Which step of the message is looked at, and how far the agent has come. Work.tsx sets it. `light` and `up` follow softly.
export const towers = { at: STEPS.length - 1, upto: STEPS.length - 1, light: STEPS.map(() => 0), up: STEPS.map(() => 1) }
/// The column and the height in it of each bead of the string, from its end, so from the top of the last column.
const STACK = STEPS.flatMap((s, c) => Array.from({ length: s.tall }, (_, h) => ({ c, h, top: h === s.tall - 1 }))).reverse()
/// Where column `c` stands in the drawing, and how wide and high it is.
export function column(wide: boolean, c: number) {
  const gap = wide ? 71 : 38.6, w = gap, h = STEPS[c].tall * (wide ? 31 : 17.6)
  return { x: (wide ? 702 : 22) + c * gap, y: (wide ? 548 : 250) - h, w, h }
}
function steps(wide: boolean): Drawn {
  const W = wide ? 1440 : 390, H = wide ? 900 : 480, pitch = wide ? 31 : 17.6, at = (x: number, y: number, z: number): V3 => [x - W / 2, H / 2 - y, z]
  const lit = (_: number, i: number): Hue => {
    const s = STACK[i]
    if (!s) return [0, 0, 0]
    // Failed work stays dark. Only the newest step of all is mint, the one that proves the work.
    const word = STEPS[s.c].word, hue = word === "proved" && s.top ? MINT : s.c === towers.at ? WHITE : SILVER, v = towers.light[s.c] * (word === "failed" ? 0.05 : s.top ? 1 : 0.42)
    return [hue[0] * v, hue[1] * v, hue[2] * v]
  }
  return {
    wide: W, tall: H, place: [W / 2, H / 2], thick: wide ? 14 : 8, apart: true, plates: [wide ? { k: -2, x: 702, y: 586, w: 640, h: 176, z: 30 } : { k: -2, x: 20, y: 276, w: 350, h: 178, z: 10 }],
    view: { pivot: [0, 0, 0], yaw: wide ? -0.16 : -0.05, pitch: 0.06, dist: wide ? 1500 : 1000, zoom: 1 },
    bead: pitch * 0.42, pitch, focus: 1, open: wide ? 30 : 10, softest: wide ? 10 : 5, haze: 0.8, swing: wide ? 0.1 : 0.04,
    n: 12, merge: 0, spill: 0.5, old: 0, fresh: 0, head: 0, warm: 0, tail: 60, shown: [200, 1], asks: () => 0, there: (k, i) => (k === LEAD && STACK[i] ? 0.22 + 0.78 * towers.up[STACK[i].c] : 0), lit,
    linked: (i) => (STACK[i]?.c === STACK[i - 1]?.c ? 1 : 0),
    lay: () => ({ after: 0, into: 0, lay: (i) => { const s = STACK[i] ?? STACK[0], c = column(wide, s.c); return at(c.x + c.w / 2, c.y + c.h - (s.h + 0.5) * pitch, 0) } }),
    move(dt) {
      let moving = false
      const ease = (all: number[], c: number, to: number) => { if (Math.abs(all[c] - to) < 0.004) all[c] = to; else { all[c] = mix(all[c], to, 1 - Math.exp(-dt / 170)); moving = true } }
      STEPS.forEach((_, c) => { ease(towers.light, c, c > towers.upto ? 0 : c === towers.at ? 2.6 : 0.5); ease(towers.up, c, c > towers.upto ? 0 : 1) })
      return moving
    },
  }
}
/// The same V at the end, in calm: everything is done, and nobody waits.
const end = (wide: boolean): Drawn => ({ ...signal(wide), apart: true })

const ALL = { signal, team, app, steps, end }
export type StopName = keyof typeof ALL
export const NAMES = Object.keys(ALL) as StopName[]
export const STOP = Object.fromEntries(NAMES.map((n, i) => [n, i])) as Record<StopName, number>
const all = (wide: boolean) => Object.fromEntries(NAMES.map((n) => [n, ALL[n](wide)])) as Record<StopName, Drawn>
export const DRAWN = { wide: all(true), narrow: all(false) }
