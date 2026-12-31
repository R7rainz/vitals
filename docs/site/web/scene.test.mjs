/// Checks where the light and the panels of the front page stand, by arithmetic and without a browser: what the HTML says before a script runs is
/// what the scene says later, no screen on the way to the app is empty, no bead
/// runs through the words while the V opens, and only one agent at a time is warm.
import assert from "node:assert/strict"
import { test } from "node:test"
import { fileURLToPath } from "node:url"
import { runnerImport } from "vite"

const load = async (path) => (await runnerImport(fileURLToPath(new URL("src/" + path, import.meta.url)), { configFile: false, resolve: { alias: { "@": fileURLToPath(new URL("src", import.meta.url)) } } })).module
const { Space, WARM } = await load("space/space.ts"), { DRAWN, NAMES, STOP, corner } = await load("scene/stops.ts"), { OWN, TEAM, begin, change, later, share, stepOf } = await load("parts/story.ts"), { lens, plate } = await load("space/lens.ts")

/// The page as large as its drawings, with the scene in it.
function page(kind) {
  const drawn = DRAWN[kind], wide = drawn.team.wide, high = kind === "wide" ? 900 : 844, tops = kind === "wide" ? { app: 780, steps: 2230, end: 6000 } : { team: 470, app: 1700, steps: 3600, end: 9000 }
  let scroll = 0, picture
  const canvas = { style: {} }
  Object.assign(globalThis, { innerHeight: high, devicePixelRatio: 1, document: { documentElement: { clientWidth: wide } }, requestAnimationFrame: () => 1, cancelAnimationFrame() {} })
  const slot = (name) => ({ getBoundingClientRect: () => ({ left: 0, top: (tops[name] ?? 0) - scroll, width: wide, height: drawn[name].tall }) }), first = slot("team")
  const s = new Space({ getBoundingClientRect: () => ({ left: 0, top: -scroll }), offsetHeight: 12000 }, canvas, TEAM.map((h) => ({ hue: [1, 1, 1], free: h.list === false, shown: { done: share(h, h.begin), flat: h.ask ? 1 : 0, out: 1 } })), false)
  s.stops = NAMES.map((n) => ({ ...drawn[n], slot: n === "signal" || n === "team" ? first : slot(n) }))
  const [was, is] = [drawn.team.plates[0], drawn.app.plates[0]]
  const panels = NAMES.flatMap((n) => drawn[n].plates.map((p, order) => ({ n, p, el: { style: {}, offsetParent: null }, order })))
  s.hung = panels.map(({ n, p, el, order }) => ({ el, stop: STOP[n], at: corner(drawn[n], p), order, grows: n === "app" ? { from: corner(drawn.team, was), to: corner(drawn.app, is), k: was.w / is.w } : undefined }))
  s.give({ draw: (p) => (picture = p), resize() {}, free() {} })
  const middle = (i) => Math.max(0, (tops[NAMES[i]] ?? 0) + (drawn[NAMES[i]].tall - high) / 2)
  return { drawn, panels, high, wide, canvas, at(way) { const i = Math.min(Math.floor(way), NAMES.length - 2); s.way = way; scroll = way <= STOP.team ? 0 : middle(i) + (middle(i + 1) - middle(i)) * (way - i); s.show(1e6); return { picture, scroll } } }
}
const numbers = (el) => el.style.transform.match(/matrix3d\(([^)]+)\)/)[1].split(",").map(Number)

for (const kind of ["wide", "narrow"]) {
  test(`${kind}: the panels stand where the HTML puts them`, () => {
    const p = page(kind)
    for (const name of ["team", "app", "steps"]) {
      p.at(STOP[name])
      for (const { n, p: q, el } of p.panels.filter((x) => x.n === name)) {
        const d = p.drawn[n], html = numbers({ style: { transform: plate(lens(d.view, d.place[0], d.place[1], 1), corner(d, q)) } }), now = numbers(el), top = n === "team" ? (kind === "wide" ? 0 : 470) : kind === "wide" ? { app: 780, steps: 2230 }[n] : { app: 1700, steps: 3600 }[n]
        assert.ok(Math.abs(html[12] - now[12]) < 0.1 && Math.abs(html[13] + top - now[13]) < 0.1, `${n} ${q.k}: ${html[12]}, ${html[13] + top} in the HTML, ${now[12]}, ${now[13]} in the scene`)
        assert.equal(el.style.opacity, "1")
      }
    }
  })
  test(`${kind}: a panel is in sight all the way from the first screen to the app`, () => {
    const p = page(kind)
    for (let way = STOP.team; way <= STOP.app; way += 0.02) {
      const { scroll } = p.at(way)
      const seen = p.panels.some(({ p: q, el }) => { const m = numbers(el), top = m[13] - scroll, foot = (m[5] * q.h + m[13]) / (m[7] * q.h + 1) - scroll; return +el.style.opacity > 0.6 && Math.min(p.high, foot) - Math.max(0, top) > p.high * 0.13 })
      assert.ok(seen, `nothing to see at ${way.toFixed(2)}`)
    }
  })
  test(`${kind}: what has gone stays away, and what has not come yet is not there`, () => {
    const p = page(kind), there = (way) => { p.at(way); return [...new Set(p.panels.filter((x) => +x.el.style.opacity > 0 && ["team", "app"].includes(x.n)).map((x) => x.n))] }
    assert.deepEqual(there(STOP.signal), [])
    assert.deepEqual(there(STOP.team), ["team"])
    assert.deepEqual(there(STOP.app), ["app"])
    assert.deepEqual(there(STOP.app + 0.2), ["app"])
  })
  test(`${kind}: no bead runs through the words while the V opens`, () => {
    // The headline, the sentence and the install line, as the page sets them.
    const p = page(kind), words = kind === "wide" ? [[96, 546, 150, 296], [96, 610, 316, 370], [96, 636, 396, 462]] : [[20, 370, 60, 466]]
    for (let way = STOP.signal; way <= STOP.team; way += 0.02) {
      const { picture: { beads, count, clip: m }, scroll } = p.at(way), y0 = Number(p.canvas.style.transform.match(/translateY\((-?[\d.]+)/)[1])
      for (let i = 0; i < count; i++) {
        const [x, y, z] = beads.subarray(i * 16), to = (r) => m[r] * x + m[r + 4] * y + m[r + 8] * z + m[r + 12], X = (to(0) / to(3) / 2 + 0.5) * p.wide, Y = (0.5 - to(1) / to(3) / 2) * (p.high + 240) + y0 - scroll
        assert.ok(beads[i * 16 + 11] < 0.12 || words.every(([left, right, top, foot]) => X < left || X > right || Y < top || Y > foot), `a bead at ${X.toFixed()}, ${Y.toFixed()} when the way is ${way.toFixed(2)}`)
      }
    }
  })
  test(`${kind}: at most one light is warm, and every bead has a place`, () => {
    const p = page(kind)
    for (let way = 0; way <= STOP.end; way += 0.05) {
      const { picture: { beads, count } } = p.at(way)
      let warm = 0
      for (let i = 0; i < count; i++) {
        const b = beads.subarray(i * 16, i * 16 + 16)
        assert.ok(b.every(Number.isFinite), `a bead without a place at ${way.toFixed(2)}`)
        if (b[11] > 0.05 && b[4] > 0.8 && Math.abs(b[5] / b[4] - WARM[1]) < 0.1 && b[6] / b[4] < 0.2) warm++
      }
      assert.ok(warm <= 1, `${warm} warm lights at ${way.toFixed(2)}`)
    }
  })
}

test("a helper that was called comes while somebody writes, and all else waits", () => {
  const due = [{ at: 100, act: { do: "come", k: 0 } }, { at: 100, act: { do: "step", k: 2 } }]
  assert.deepEqual(later(due, 125, false).map((d) => d.at), [100, 225])
  assert.deepEqual(later(due, 125, true).map((d) => d.at), [225, 225])
})

test("a No counts, and words are taken for neither a yes nor a no", () => {
  for (const team of [TEAM, OWN]) {
    const k = team.findIndex((h) => h.ask), h = team[k], yes = h.steps[h.begin]
    const next = (a) => { const w = change(begin(team), { do: "answer", k, ...a }), did = change(w, { do: "step", k }); return [stepOf(h, w.live[k]), did.live[k].log.at(-1), stepOf(h, did.live[k])] }
    for (const [a, step] of [[{ option: 0 }, yes], [{ option: 1 }, h.ask.other[0]], [{ option: 0, text: "No, leave them" }, h.ask.other[1]]]) {
      const [does, did, then] = next(a)
      assert.equal(does, step); assert.equal(did.what, step.what); assert.equal(then, h.steps[h.begin + 1])
    }
    for (const s of h.ask.other) assert.notEqual(s.what, yes.what, "the old test stays as it is")
    assert.equal(h.ask.other[1].tag, "read")
  }
})

test("without movement a new team is there at once, and an answer leads to the end", () => {
  const w = change(change(begin(TEAM), { do: "again", team: OWN }), { do: "show", team: OWN }), k = OWN.findIndex((h) => h.ask)
  assert.equal(w.team, OWN); assert.ok(w.live.every((l) => l.state === "works" || l.state === "asks"))
  const { at, state, log } = change(change(w, { do: "answer", k, option: 1 }), { do: "finish", k }).live[k]
  assert.deepEqual([at, state], [OWN[k].steps.length, "done"]); assert.equal(log.at(-1).what, OWN[k].steps.at(-1).what)
})

test("stopped, the scene is where it was going, and what the visitor does shows at once", () => {
  const s = new Space({ getBoundingClientRect: () => ({ left: 0, top: 0 }) }, { style: {} }, TEAM.map(() => ({ hue: [1, 1, 1], shown: { done: 0, flat: 0, out: 0 } })), false)
  s.beat(0, 0.75); s.set(2, { out: 1 }); s.point(0.5, 0.5); s.hold(true)
  assert.deepEqual([s.strands[0].shown.done, s.strands[0].beats.length, s.strands[2].shown.out], [0.75, 0, 1])
  s.beat(0, 1); s.point(1, 1)
  assert.equal(s.strands[0].shown.done, 1); assert.equal(s.pointer.tx, 0)
  s.hold(false); s.beat(0, 0.5)
  assert.equal(s.strands[0].beats.length, 1)
})
