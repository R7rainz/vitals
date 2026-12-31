/// The second section. The line you type on is the heartbeat of Vitals. A task opens it into one line for each helper, one of them asks, and they
/// come back when they are done. It plays by itself like a short film, and stops doing so while somebody has the pointer or the keys on it.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react"
import { CornerDownLeft, GitBranch } from "lucide-react"
import { cn } from "cn"
import { Badge } from "@/ui/badge"
import { Button } from "@/ui/button"
import { split as words } from "@/content"
import { clamp, depth, dots, inOut, line, mix, step, type Line } from "@/lib/beat"
import { CORAL, INK, LEAF, NEED, PAPER, SKY, SUN } from "@/lib/colors"
import { still, useFrames } from "@/lib/play"
import { Share } from "@/parts/app"
import { Text } from "@/parts/text"

/// `list: false` is a helper that keeps no list of its tasks, so nobody can say how far it is. Its line beats all the same.
type Helper = { name: string; branch?: boolean; list?: false; color: string; doing: string[]; done: string; pace: number; ask?: { after: number; text: string; short: string; then: string } }
type Task = { say: string; short?: string; end: string; helpers: Helper[] }

const TASKS: Task[] = [
  {
    say: "Build the card payment, and split the work.", short: "Build the card payment.", end: "The card payment works. All four are back.",
    helpers: [
      { name: "Page", color: SKY, pace: 3.4, doing: ["Reads checkout.html", "Writes the card form", "Changes checkout.css", "Runs npm test page"], done: "The form is ready" },
      { name: "Tests", branch: true, color: SUN, pace: 2.6, doing: ["Reads card_test.py", "Tests a refused card", "Runs npm test card"], done: "A refused card is covered", ask: { after: 1, text: "Two old tests expect “declined”. Change them?", short: "Change two older tests too?", then: "Changes both tests" } },
      { name: "Receipts", branch: true, color: CORAL, pace: 4.1, doing: ["Reads receipt.py", "Adds it to the receipt", "Runs npm test receipt"], done: "It names the card" },
      { name: "Translations", list: false, color: LEAF, pace: 3, doing: ["Finds 12 new texts", "Writes German and French"], done: "Both are in" },
    ],
  },
  {
    say: "Find out why the start page is slow. Change nothing.", end: "One list, the worst first. All three are back.",
    helpers: [
      { name: "Pictures", list: false, color: SKY, pace: 3, doing: ["Finds 31 pictures", "Reads their sizes"], done: "Four are far too large" },
      { name: "Database", color: SUN, pace: 3.6, doing: ["Reads home.py", "Counts the questions to the database", "Reads the slow one"], done: "One question runs 40 times" },
      { name: "Scripts", color: CORAL, pace: 2.8, doing: ["Reads package.json", "Finds what the page loads"], done: "Two libraries nobody uses", ask: { after: 1, text: "May I start the page once to measure it?", short: "May I start the page once?", then: "Measures the start page" } },
    ],
  },
  {
    say: "Add a dark mode. One builds it, one tests it, one looks for mistakes.", end: "Dark mode is in. All three are back.",
    helpers: [
      { name: "Build", branch: true, color: SKY, pace: 3.2, doing: ["Reads theme.css", "Writes the dark colours", "Adds the switch"], done: "The switch is in the menu" },
      { name: "Tests", color: SUN, pace: 3.8, doing: ["Opens every page", "Compares both looks"], done: "All pages can be read" },
      { name: "Reviewer", list: false, color: CORAL, pace: 3.5, doing: ["Reads the changes", "Looks for mistakes"], done: "One mistake, already fixed", ask: { after: 1, text: "The logo is black on black. Shall it turn white?", short: "Shall the logo turn white?", then: "Checks the new logo" } },
    ],
  },
]
/// A task somebody types gets helpers too, with plain names.
const own = (say: string): Task => ({
  say, end: "Done. All three are back.",
  helpers: [
    { name: "Build", branch: true, color: SKY, pace: 3.2, doing: ["Reads the project", "Changes the files it needs", "Runs the tests"], done: "It works here" },
    { name: "Tests", branch: true, color: SUN, pace: 3.6, doing: ["Reads the old tests", "Writes a new one", "Runs all of them"], done: "All tests pass", ask: { after: 1, text: "One old test says the opposite. Shall I change it?", short: "Change one old test too?", then: "Changes the old test" } },
    { name: "Reviewer", color: CORAL, pace: 4, doing: ["Reads the changes", "Looks for mistakes"], done: "Nothing found" },
  ],
})

type Run = { at: number; waits?: boolean; answered?: boolean; done?: boolean }
type Phase = "typing" | "open" | "back"
/// What stands there where nothing moves: all at work, and one of them asks.
const PICTURE: Run[] = [{ at: 2 }, { at: 1, waits: true }, { at: 1 }, { at: 1, done: true }]

export function Split() {
  const [task, setTask] = useState(TASKS[0]), [text, setText] = useState(TASKS[0].say), [phase, setPhase] = useState<Phase>("open")
  const [runs, setRuns] = useState(PICTURE), [seen, see] = useState(false)
  const stage = useRef<HTMLDivElement>(null), canvas = useRef<HTMLCanvasElement>(null), box = useRef<HTMLInputElement>(null), typing = useRef(0)
  const [size, setSize] = useState({ w: 1440, small: false })
  const world = useRef({ changed: -1e9, from: 1, to: 1, need: [0, 0, 1, 0, 0], yes: [-1e9, -1e9, -1e9, -1e9, -1e9], keys: [] as number[], calm: [0, 0, 1, 0, 1], busy: false })

  useLayoutEffect(() => {
    const look = () => setSize({ w: stage.current!.clientWidth, small: stage.current!.clientWidth < 760 })
    look()
    const o = new ResizeObserver(look)
    o.observe(stage.current!)
    return () => o.disconnect()
  }, [])

  const { w, small } = size, n = task.helpers.length + 1
  // On a phone the lines leave the screen at the right, so that there is room for words.
  const pitch = small ? 8 : 13, edge = small ? 20 : Math.max(w * 0.0667, (w - 1440) / 2), top = small ? 66 : 80, gap = small ? 74 : 90, nest = pitch * (small ? 1 : 2)
  const D = depth(pitch, small ? 4 : 5), reach = small ? w + 180 : Math.floor((w - edge * 2) / pitch) * pitch
  const shape = { x: edge, y: top, D, wide: reach - D, step: gap, nest }
  const height = top + gap * 4 + pitch * 2

  const move = useCallback((to: Phase) => {
    const v = world.current
    v.changed = performance.now(); v.from = v.to; v.to = to === "open" ? 1 : 0
    setPhase(to)
  }, [])
  const start = useCallback((next: Task) => {
    clearTimeout(typing.current)
    setTask(next); setText(next.say); setRuns(next.helpers.map(() => ({ at: 0 })))
    world.current.need.fill(0); world.current.calm.fill(0); world.current.yes.fill(-1e9)
    move("open")
  }, [move])
  /// Types a task letter by letter, each one a beat on the line, and sends it.
  const type = useCallback((next: Task, short: boolean) => {
    const say = (short && next.short) || next.say
    move("typing"); setText("")
    const began = performance.now()
    let beats = 0
    const more = () => {
      // By the clock and not by the letter, so that it takes as long on a slow computer.
      const past = performance.now() - began, i = Math.floor(past / 26)
      if (i > say.length + 10) { start(next); setText(say); return }
      setText(say.slice(0, i))
      if (i > beats * 6) { beats++; world.current.keys.push(performance.now()) }
      typing.current = window.setTimeout(more, 26)
    }
    clearTimeout(typing.current)
    more()
  }, [move, start])

  // The film begins when the section comes into sight.
  useEffect(() => {
    if (still()) { if (stage.current!.clientWidth < 760) setText(TASKS[0].short!); return }
    const v = world.current
    v.from = v.to = 0; v.need.fill(0); setRuns([]); setPhase("typing"); setText("")
    const o = new IntersectionObserver(([e]) => { if (e.isIntersecting) { see(true); o.disconnect() } }, { threshold: 0.3 })
    o.observe(stage.current!)
    return () => o.disconnect()
  }, [])
  useEffect(() => { if (seen) type(TASKS[0], stage.current!.clientWidth < 760) }, [seen, type])

  // Each helper takes its steps at its own pace. One that asks stays where it is until it gets an answer.
  useEffect(() => {
    if (phase !== "open" || still()) return
    const last = task.helpers.map(() => performance.now() + 700)
    const t = setInterval(() => {
      const now = performance.now()
      if (document.hidden) return
      setRuns((all) => {
        const next = all.map((r, i) => {
          const h = task.helpers[i]
          if (r.done || r.waits) { last[i] = now; return r }
          if (now - last[i] < h.pace * 1000) return r
          last[i] = now
          if (h.ask && !r.answered && r.at === h.ask.after) return { ...r, waits: true }
          return r.at + 1 >= h.doing.length ? { ...r, done: true } : { ...r, at: r.at + 1 }
        })
        return next.some((r, i) => r !== all[i]) ? next : all
      })
    }, 200)
    return () => clearInterval(t)
  }, [phase, task])
  useEffect(() => {
    if (phase !== "open" || !runs.every((r) => r.done)) return
    const t = setTimeout(() => move("back"), 1600)
    return () => clearTimeout(t)
  }, [phase, runs, move])

  const answer = useCallback((i: number, yes: boolean) => {
    world.current.yes[i + 1] = performance.now()
    // Where nothing moves the rest is done at once.
    setRuns((all) => all.map((r, k) => (still() ? { ...r, waits: false, answered: true, done: true } : k === i ? { ...r, waits: false, answered: true, at: yes ? r.at : r.at + (r.at + 1 < task.helpers[i].doing.length ? 1 : 0) } : r)))
  }, [task])

  // Nobody has to press anything: after a while the yes comes by itself, and later the next task.
  const asks = runs.findIndex((r) => r.waits)
  useEffect(() => {
    if (still() || !seen) return
    const later = (ms: number, then: () => void) => {
      const t = setInterval(() => { if (!world.current.busy && !document.hidden) { clearInterval(t); then() } }, ms)
      return () => clearInterval(t)
    }
    if (phase === "open" && asks >= 0) return later(6000, () => answer(asks, true))
    if (phase === "back") return later(7000, () => type(TASKS[(TASKS.indexOf(task) + 1) % TASKS.length], small))
  }, [seen, phase, asks, task, small, answer, type])

  useFrames(stage, (now, dt) => {
    const c = canvas.current!, g = c.getContext("2d")!, r = Math.min(devicePixelRatio || 1, 2), v = world.current
    if (c.width !== Math.round(w * r) || c.height !== Math.round(height * r)) { c.width = Math.round(w * r); c.height = Math.round(height * r) }
    g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, height)
    v.keys = v.keys.filter((k) => now - k < 2600)
    const lines = Array.from({ length: n }, (_, k) => {
      const open = still() ? v.to : mix(v.from, v.to, inOut((now - v.changed) / (v.to ? 900 : 800))), run = runs[k - 1]
      v.need[k] = clamp(v.need[k] + ((run?.waits ? 1 : -1) * dt) / 260); v.calm[k] = clamp(v.calm[k] + ((run?.done || run?.waits ? 1 : -1) * dt) / 400)
      // The strokes come apart first, so that their dots never run into each other.
      return { l: line(k, n, { ...shape, open, nest: nest * Math.min(4, 1 / Math.max(open, 0.01)) }), open }
    })
    // The deepest first: each helper is a sheet of its colour that hangs on its line, and the next one lies on it.
    for (let k = n - 1; k > 0; k--) {
      const { l, open } = lines[k], from = v.yes[k] > 0 ? l.x0 - 60 + ((now - v.yes[k]) / 700) * (l.x1 - l.x0 + 120) : 0
      g.globalAlpha = clamp(open * 14)
      g.fillStyle = task.helpers[k - 1].color; sheet(g, l); g.fill()
      if (v.need[k] > 0 || from < l.x1 + 60) {
        // Pink waits for you. After your answer its own colour runs in from the left, along the slope of the V.
        g.save(); sheet(g, l); g.clip()
        g.globalAlpha = runs[k - 1]?.waits ? v.need[k] : from && from < l.x1 + 60 ? 1 : 0
        g.fillStyle = NEED; g.beginPath()
        const x = runs[k - 1]?.waits ? -100 : from
        g.moveTo(x, l.y); g.lineTo(x + l.d / 2, l.y + l.d); g.lineTo(w + 400, l.y + l.d); g.lineTo(w + 400, l.y); g.fill(); g.restore()
      }
    }
    for (let k = n - 1; k >= 0; k--) {
      const { l, open } = lines[k], at = l.x1 - l.x0, stroke = Math.hypot(l.x0 - l.a, l.d), all = stroke * 2 + at
      const span = pitch * (small ? 15 : 19), travel = ((now / 1000) * (small ? 40 : 78) + k * 97) % span, works = (1 - v.calm[k]) * open
      // The outermost line is seen against the dark ground, so it is light like the one it comes from.
      g.fillStyle = k && k < n - 1 ? INK : PAPER
      g.globalAlpha = k ? clamp(open * 14) : 1
      // The dots of a helper are spread so that one lies exactly in its right corner.
      for (const d of dots(l, k ? l.a : -pitch, w + pitch, k ? all / Math.round(all / pitch) : pitch)) {
        if (k && d.part === 4) break
        let y = d.y
        if (k && d.part === 2 && works > 0.02) {
          const m = d.x - l.x0
          y += step(((m - travel + span * 40) % span) - span / 2, pitch) * works * clamp(m / 50) * clamp((at - m) / 50)
        }
        if (!k) for (const key of v.keys) y += step(d.x - edge - ((now - key) / 1000) * 620, pitch)
        g.beginPath(); g.arc(d.x, y, pitch * 0.34, 0, 7); g.fill()
      }
    }
    g.globalAlpha = 1
  })

  const hold = (busy: boolean) => () => { world.current.busy = busy }
  return (
    <section>
      <div className="grid grid-cols-1 gap-x-16 gap-y-5 px-(--edge) lg:grid-cols-2">
        <h2 className="title">{words.title[0]}<br />{words.title[1]}</h2>
        <Text className="lg:self-end">{words.text}</Text>
      </div>
      <div ref={stage} className="stage relative mt-4 md:mt-8" style={{ height }} onPointerEnter={hold(true)} onPointerLeave={hold(false)} onFocus={hold(true)} onBlur={hold(false)}>
        <canvas ref={canvas} className="absolute inset-0 size-full" style={{ height }} aria-hidden="true" />
        <form
          className="absolute flex items-end gap-3" style={{ left: edge, right: edge, bottom: height - top + (small ? 9 : 14) }}
          onSubmit={(e) => { e.preventDefault(); const say = text.trim(); if (say) { box.current?.blur(); start(TASKS.find((t) => t.say === say || t.short === say) ?? own(say)) } }}
        >
          <input
            ref={box} value={text} aria-label="Your task" placeholder="Write a task" spellCheck={false} autoComplete="off"
            onFocus={(e) => e.target.select()} onChange={(e) => { clearTimeout(typing.current); setText(e.target.value); world.current.keys.push(performance.now()) }}
            className="min-w-0 flex-1 bg-transparent font-mono text-[16px] leading-[1.3] font-medium tracking-[-.02em] outline-none placeholder:text-(--quiet) md:text-[28px]"
          />
          <Button type="submit" className="h-9 px-3 text-[15px] font-semibold md:h-11 md:px-5 md:text-[16px]">Start<CornerDownLeft className="size-4" /></Button>
        </form>

        {task.helpers.map((h, i) => {
          const r = runs[i] ?? { at: 0 }, l = line(i + 1, n, { ...shape, open: 1 }), shown = phase === "open"
          return (
            <div
              key={task.say + h.name} aria-hidden={!shown}
              className="sheet absolute flex items-end text-ink transition-opacity duration-300" inert={!shown}
              style={{ "--c": r.waits ? NEED : h.color, left: l.x0 + (small ? 4 : 16), width: Math.min(l.x1, w - 12) - l.x0 - (small ? 4 : 32), bottom: height - (top + (i + 1) * gap) + (small ? 10 : 18), opacity: shown ? 1 : 0, transitionDelay: shown ? `${620 + i * 60}ms` : "0ms" } as React.CSSProperties}
            >
              {r.waits && h.ask ? (
                <div role="group" aria-label={h.name + " asks you"} className="flex w-full items-center gap-x-5">
                  <p className="min-w-0 flex-1 leading-[1.2] font-[650] tracking-[-.01em] max-md:text-[15px] md:text-[22px]"><span className="max-md:hidden">{h.name} asks you: </span>{small ? h.ask.short : h.ask.text}</p>
                  <div className="flex shrink-0 gap-1.5">
                    <Button onClick={() => answer(i, true)} className="h-10 bg-ink px-3.5 text-[16px] font-semibold text-white hover:bg-ink/85 focus-visible:ring-ink md:h-12 md:px-7 md:text-[18px]">Yes</Button>
                    <Button onClick={() => answer(i, false)} className="h-10 bg-white/75 px-3.5 text-[16px] font-semibold text-ink hover:bg-white focus-visible:ring-ink md:h-12 md:px-7 md:text-[18px]">No</Button>
                  </div>
                </div>
              ) : (
                <>
                  <div className="flex min-w-0 flex-1 flex-wrap items-baseline gap-x-5 gap-y-0 max-md:pr-3">
                    <b className="text-[17px] leading-[1.25] font-[650] tracking-[-.01em] md:text-[23px]">{h.name}</b>
                    {h.branch && <Badge className="rounded-sm bg-ink px-2 font-mono text-[13px] font-normal text-white max-md:hidden"><GitBranch />own branch</Badge>}
                    <span className="min-w-0 truncate font-mono text-[13px] max-md:w-full md:text-[15px]">{r.done ? h.done : r.answered && h.ask ? h.ask.then : h.doing[r.at]}</span>
                  </div>
                  <span className="flex shrink-0 items-center gap-3 font-mono text-[13px] tabular-nums md:text-[15px]">
                    {r.done ? "done" : h.list !== false && <><Share of={h.doing.length} done={r.at + 1} className="max-md:hidden" />{r.at + 1} of {h.doing.length}</>}
                  </span>
                </>
              )}
            </div>
          )
        })}

        <div className={cn("absolute transition-opacity duration-500", phase === "back" ? "delay-500" : "pointer-events-none opacity-0")} style={{ left: edge + D + (small ? 14 : 34), right: edge, top: top + (small ? 22 : 34) }} inert={phase !== "back"}>
          <p className="text-[20px] leading-[1.2] font-[620] tracking-[-.02em] text-balance md:text-[28px]">{task.end}</p>
          <div className="mt-3 grid grid-cols-1 gap-x-12 gap-y-4 md:mt-6 md:grid-cols-[minmax(0,1fr)_440px]">
            <ul className="grid content-start gap-1 text-ink md:gap-1.5">
              {task.helpers.map((h) => (
                <li key={h.name} className="flex items-baseline gap-4 rounded-md px-3 py-1.5 md:px-5 md:py-2.5" style={{ background: h.color }}>
                  <b className="text-[15px] font-[650] md:w-[7em] md:text-[18px]">{h.name}</b><span className="min-w-0 truncate font-mono text-[12.5px] md:text-[15px]">{h.done}</span>
                </li>
              ))}
            </ul>
            <div className="max-md:hidden">
              <p className="text-[18px] leading-[1.4]">{words.again}</p>
              <div className="mt-4 grid gap-2">
                {TASKS.filter((t) => t !== task).slice(0, 2).map((t) => <Button key={t.say} variant="secondary" onClick={() => start(t)} className="h-auto justify-start px-4 py-2.5 text-left font-mono text-[14px] leading-[1.45] font-normal whitespace-normal">{t.say}</Button>)}
              </div>
            </div>
          </div>
        </div>
        <noscript><style>{".stage { height: auto !important } .stage canvas { display: none } .stage form { position: static; margin: 0 var(--edge) 16px } .sheet { position: static !important; width: auto !important; margin: 0 var(--edge) 6px; padding: 14px 20px; border-radius: 5px; background: var(--c) }"}</style></noscript>
      </div>

      <dl className="mt-6 grid grid-cols-1 gap-x-12 gap-y-7 px-(--edge) md:mt-10 md:grid-cols-3">
        {words.facts.map(([name, text]) => <div key={name}><dt className="text-[18px] font-bold tracking-[-.01em]">{name}</dt><dd className="mt-1.5 max-w-[30em] text-[16px] leading-[1.5]">{text}</dd></div>)}
      </dl>
    </section>
  )
}

function sheet(g: CanvasRenderingContext2D, l: Line) {
  g.beginPath(); g.moveTo(l.a, l.y); g.lineTo(l.x0, l.y + l.d); g.lineTo(l.x1, l.y + l.d); g.lineTo(l.b, l.y); g.closePath()
}
