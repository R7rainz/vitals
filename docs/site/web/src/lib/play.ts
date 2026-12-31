/// When things move: only in sight, once each time they come into sight, and never for somebody who asked for less movement. What the build
/// writes into the HTML is the finished picture, and it stays as it is then.
import { useEffect, useRef, useState, type RefObject } from "react"

export const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches

/// Calls `draw` for each picture while the element is in sight and the tab is open. With less movement it draws only when something changed.
export function useFrames(ref: RefObject<HTMLElement | null>, draw: (now: number, dt: number) => void) {
  const latest = useRef(draw)
  latest.current = draw
  useEffect(() => { if (still()) latest.current(performance.now(), 1e4) })
  useEffect(() => {
    let frame = 0, before = 0
    const run = (now: number) => {
      latest.current(now, before ? Math.min(now - before, 60) : 16)
      before = now
      if (!still()) frame = requestAnimationFrame(run)
    }
    const seen = new IntersectionObserver(([e]) => {
      cancelAnimationFrame(frame); before = 0
      if (e.isIntersecting) frame = requestAnimationFrame(run)
    })
    if (ref.current) seen.observe(ref.current)
    return () => { cancelAnimationFrame(frame); seen.disconnect() }
  }, [ref])
}

/// Tells when the element comes well into sight, and when it is gone again.
function useSight(ref: RefObject<Element | null>, come: () => void, go: () => void) {
  useEffect(() => {
    if (still() || !ref.current) return
    let here = false
    const seen = new IntersectionObserver((all) => {
      const e = all[all.length - 1]
      if (!e.isIntersecting) { here = false; go() } else if (!here && e.intersectionRatio >= 0.45) { here = true; come() }
    }, { threshold: [0, 0.45] })
    seen.observe(ref.current)
    return () => { seen.disconnect(); go() }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ref])
}

/// Runs `draw` from 0 to 1 in so many seconds.
export function usePlay(ref: RefObject<Element | null>, seconds: number, draw: (part: number) => void) {
  const frame = useRef(0)
  useSight(ref, () => {
    let began = 0
    const run = (now: number) => {
      began ||= now
      const part = Math.min(1, (now - began) / 1000 / seconds)
      draw(part)
      if (part < 1) frame.current = requestAnimationFrame(run)
    }
    frame.current = requestAnimationFrame(run)
  }, () => { cancelAnimationFrame(frame.current); draw(0) })
}

/// Goes through the scenes 0, 1, 2 ... each after its time in ms, and stays on the last. `rest` is the one to show where nothing moves.
export function useScenes(ref: RefObject<Element | null>, times: number[], rest = times.length) {
  const [scene, set] = useState(rest), timer = useRef(0)
  useSight(ref, () => {
    const go = (i: number) => { set(i); if (i < times.length) timer.current = window.setTimeout(go, times[i], i + 1) }
    go(0)
  }, () => { clearTimeout(timer.current); set(0) })
  return [scene, (i: number) => { clearTimeout(timer.current); set(i) }] as const
}
