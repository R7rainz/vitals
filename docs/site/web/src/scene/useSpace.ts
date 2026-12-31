/// Joins the scene to the page: which box belongs to which stop, how far the page has scrolled, where the pointer is, and when the light may load.
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from "react"
import { useStopped } from "@/lib/play"
import { LEAD, share, TEAM } from "@/parts/story"
import { clamp } from "@/space/lens"
import { BLUE, MINT, Space, WHITE, type Hung, type Stop } from "@/space/space"
import type { Lead } from "./lead"
import { DRAWN, NAMES, STOP, type StopName } from "./stops"

/// The step that runs now, by string. Tests asks, and is warm then.
const HUES = [WHITE, MINT, BLUE, WHITE, MINT]
/// The V opens only when the light is there this soon, in ms from the click that led here. Later the team is simply there.
const SOON = 4000

/// The build has no window. It writes the page for a wide one that moves, and the styles make both fit.
const useMedia = (query: string, before: boolean) => useSyncExternalStore((see) => {
  const m = matchMedia(query)
  m.addEventListener("change", see)
  return () => m.removeEventListener("change", see)
}, () => matchMedia(query).matches, () => before)

export function useSpace() {
  const box = useRef<HTMLDivElement>(null), canvas = useRef<HTMLCanvasElement>(null), slots = useRef<Partial<Record<StopName, HTMLElement>>>({}), space = useRef<Space>(undefined), lead = useRef<Lead>(undefined), hung = useRef(new Map<HTMLElement, Hung>())
  const [ready, setReady] = useState(false), [failed, setFailed] = useState(false), wide = useMedia("(min-width: 1100px)", true), still = useMedia("(prefers-reduced-motion: reduce)", false), stopped = useStopped(), drawn = wide ? DRAWN.wide : DRAWN.narrow

  useLayoutEffect(() => {
    const s = new Space(box.current!, canvas.current!, TEAM.map((h, k) => ({ hue: HUES[k], free: h.list === false, shown: { done: share(h, h.begin), flat: h.ask ? 1 : 0, out: 1 } })), still), page = document.documentElement, c = canvas.current!
    // Somebody writes in a panel already: the V does not open then, because a panel that goes takes the cursor and the next letters with it.
    if ([...box.current!.querySelectorAll<HTMLInputElement>(".field input")].some((f) => f.value || f === document.activeElement)) delete page.dataset.opens
    space.current = s; s.opens = "opens" in page.dataset && !still
    let gone = false
    const opened = () => { s.opens = false; delete page.dataset.opens; s.wake() }
    const late = setTimeout(() => { if (!lead.current) { opened(); s.show() } }, Math.max(0, SOON - performance.now()))
    // A context that cannot be had, or is lost, leaves the still picture where it is.
    const load = async () => {
      if (still) return opened()
      try {
        const [{ makeLight }, { makeLead }] = await Promise.all([import("@/space/light"), import("./lead")])
        if (gone) return
        const light = await makeLight(c, s.most)
        if (gone) return light.free()
        lead.current = makeLead(s)
        if (s.opens && scrollY < 40 && !s.still) lead.current.open(() => { opened(); dispatchEvent(new Event("scroll")) })
        else opened()
        s.give(light); setReady(true)
      } catch { opened(); s.show(); setFailed(true) }
    }
    // A busy computer may never be idle, so it does not wait for that longer than this.
    const idle = (window.requestIdleCallback ?? ((f: () => void) => setTimeout(f, 200)))(() => void load(), { timeout: 1500 })
    const lost = (e: Event) => { e.preventDefault(); s.lose(); opened(); s.show(); setReady(false); setFailed(true) }
    c.addEventListener("webglcontextlost", lost)
    return () => { gone = true; clearTimeout(late); (window.cancelIdleCallback ?? clearTimeout)(idle); c.removeEventListener("webglcontextlost", lost); lead.current?.free(); lead.current = undefined; s.free() }
  }, [still])

  useLayoutEffect(() => {
    const s = space.current!, boxes = NAMES.map((n) => slots.current[n]!)
    s.stops = NAMES.map((n, i) => ({ ...drawn[n], slot: boxes[i] }) as Stop)
    s.hung = [...hung.current.values()]
    // A stop is reached when the middle of its box is in the middle of the window. The first two share a box, and no scrolling leads from one to the other.
    const scroll = () => {
      const at = boxes.map((el) => { const r = el.getBoundingClientRect(); return Math.max(0, r.top + scrollY + r.height / 2 - innerHeight / 2) })
      let way: number = STOP.team
      for (let i = STOP.team; i < at.length - 1; i++) way += clamp((scrollY - at[i]) / Math.max(1, at[i + 1] - at[i]))
      if (lead.current) lead.current.to(way); else { s.way = way; s.wake() }
    }
    const size = () => { s.measure(); scroll() }
    const point = (e: PointerEvent) => { if (e.pointerType === "mouse") s.point((e.clientX / innerWidth) * 2 - 1, (e.clientY / innerHeight) * 2 - 1) }
    // It draws only while one of its boxes is in sight, so never beside the sections that have none.
    const near = new Set<Element>(), see = () => s.see(near.size > 0 && !document.hidden)
    const sight = new IntersectionObserver((all) => { for (const e of all) if (e.isIntersecting) near.add(e.target); else near.delete(e.target); see() }, { rootMargin: "80px 0px" })
    size(); s.show(); for (const b of new Set(boxes)) sight.observe(b)
    addEventListener("scroll", scroll, { passive: true }); addEventListener("resize", size); addEventListener("pointermove", point, { passive: true }); document.addEventListener("visibilitychange", see)
    void document.fonts?.ready.then(size)
    return () => { sight.disconnect(); removeEventListener("scroll", scroll); removeEventListener("resize", size); removeEventListener("pointermove", point); document.removeEventListener("visibilitychange", see) }
  }, [drawn, still])
  useEffect(() => { if (stopped) lead.current?.end(); space.current!.hold(still || stopped) }, [still, stopped])

  /// For a ref: hangs the element at its place in space.
  const hang = useCallback((h: Omit<Hung, "el">) => (el: HTMLElement | null) => {
    if (!el) return
    hung.current.set(el, { el, ...h })
    if (space.current) { space.current.hung = [...hung.current.values()]; space.current.rehang() }
    return () => { hung.current.delete(el); if (space.current) space.current.hung = [...hung.current.values()] }
  }, [])
  const slot = useCallback((...names: StopName[]) => (el: HTMLElement | null) => { for (const n of names) if (el) slots.current[n] = el }, [])
  const on = useMemo(() => ({
    step: (k: number, done: number, asks: boolean) => { space.current?.beat(k, done); if (asks) setTimeout(() => space.current?.set(k, { flat: 1 }), 1700) },
    answered: (k: number) => space.current?.set(k, { flat: 0 }),
    // All strings go back into the V, the new task runs along the line of the lead, and then each helper gets its line.
    again: () => { TEAM.forEach((_, k) => k !== LEAD && space.current?.set(k, { done: 0, flat: 0, out: 0 })); setTimeout(() => space.current?.beat(LEAD, 1), 350) },
    come: (k: number) => space.current?.set(k, { out: 1 }),
  }), [])
  return useMemo(() => ({ box, canvas, slot, hang, space, drawn, wide, ready, failed, still, stopped, on }), [slot, hang, drawn, wide, ready, failed, still, stopped, on])
}
export type Scene = ReturnType<typeof useSpace>
