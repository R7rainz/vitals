/// The real app as a thing that stands in space. The panel that asks on the first screen grows into it, because it is the same question. The five
/// strings end at the five rows it shows: the lead, and its four helpers. They beat when a step is done in the recording, and one of them is
/// flat and warm while somebody asks there.
import { useEffect, useRef, useState } from "react"
import { film as words } from "@/content"
import { LEAD } from "@/parts/story"
import { Said } from "@/parts/text"
import { Slab } from "@/scene/slab"
import { Slot } from "@/scene/stage"
import { corner, DRAWN, film, STOP } from "@/scene/stops"
import type { Scene } from "@/scene/useSpace"
import { clamp } from "@/space/lens"

/// When something happens in each recording, in seconds. `steps`: a step is done, by the string of that helper, and how much of its list that is.
/// A phone gets a recording of the app in a narrow window, so that its words can be read there.
type Told = { src: string; team: number; asks: [number, number]; steps: [number, number, number][] }
const TOLD: Record<"wide" | "narrow", Told> = {
  wide: { src: "film", team: 6.8, asks: [11.4, 16], steps: [[9.4, 3, 0.2], [9.7, 2, 0.25], [10.7, 0, 0.33], [10.9, 4, 0.5], [12.3, 3, 0.4], [13, 2, 0.5], [14.6, 4, 1], [16.8, 3, 0.6], [17.1, 2, 0.75], [19.5, 0, 0.67], [21.2, 3, 0.8]] },
  narrow: { src: "film-phone", team: 7.5, asks: [13.6, 18.3], steps: [[11.6, 2, 0.25], [11.6, 3, 0.2], [12.7, 4, 0.5], [12.9, 0, 0.33], [14.5, 3, 0.4], [15, 2, 0.5], [16.8, 4, 1], [19.1, 2, 0.75], [19.3, 3, 0.6], [21.8, 0, 0.67], [23.7, 3, 0.8]] },
}
const RUN = 1.7
const GROWS = Object.fromEntries((["wide", "narrow"] as const).map((w) => {
  const { team, app } = DRAWN[w], was = team.plates[0], is = app.plates[0]
  return [w, { from: corner(team, was), to: corner(app, is), k: was.w / is.w }]
}))

export function Film({ scene, back }: { scene: Scene; back: { current: () => void } }) {
  const video = useRef<HTMLVideoElement>(null), [near, come] = useState(false), kind = scene.wide ? "wide" : "narrow", told = TOLD[kind]
  // Its first picture comes as soon as somebody scrolls, because the panel grows into it from there.
  useEffect(() => {
    const f = () => { if (scrollY > 0) { come(true); removeEventListener("scroll", f) } }
    f(); addEventListener("scroll", f, { passive: true })
    return () => removeEventListener("scroll", f)
  }, [])
  useEffect(() => {
    const v = video.current!, s = scene.space.current!
    if (scene.still || scene.stopped) return v.pause()
    let frame = 0, before = -1, mine = false
    const run = () => {
      frame = requestAnimationFrame(run)
      const near = s.way > STOP.app - 0.45 && s.way < STOP.app + 0.5, t = v.currentTime
      if (near !== mine) {
        mine = near; before = -1
        if (!near) { film.asks = film.team = 1; return back.current() }
      }
      if (!near) return
      if (t < before || before < 0) for (let k = 0; k < 5; k++) if (k !== LEAD) s.set(k, { done: Math.max(0, ...told.steps.filter((x) => x[1] === k && x[0] <= t).map((x) => x[2])), out: 1 })
      for (const [when, k, done] of told.steps) if (before >= 0 && when - RUN > before && when - RUN <= t) s.beat(k, done)
      const team = clamp((t - told.team) / 0.5), asks = clamp((t - told.asks[0]) / 0.4) * clamp((told.asks[1] + 0.4 - t) / 0.4)
      if (team !== film.team || asks !== film.asks) { film.team = team; film.asks = asks; s.wake() }
      before = t
    }
    // It loads when it is nearly in sight, and rests when it is not. Its box on the page counts, because the film itself hangs in space.
    // The top of that box is empty and reaches into the first screen, so the lowest part of the window does not count.
    const o = new IntersectionObserver(([e]) => { cancelAnimationFrame(frame); if (e.isIntersecting) { void v.play().catch(() => {}); run() } else v.pause() }, { rootMargin: "-8% 0px -20%" })
    o.observe(s.stops[STOP.app].slot)
    return () => { o.disconnect(); cancelAnimationFrame(frame); film.asks = film.team = 1 }
  }, [scene, told, back])
  return (
    <section className="view app-view">
      <div className="view-words"><h2>{words.title}</h2><p><Said>{words.text}</Said></p><p className="small">{words.note}</p></div>
      <Slot scene={scene} stops={["app"]}>
        <Slab scene={scene} stop="app" k={-1} grows={GROWS[kind]} name="The app" className="app">
          {/* It begins where the helpers are there, and the one that asks does so soon. */}
          <video key={told.src} ref={video} src={told.src + ".mp4"} onLoadedMetadata={(e) => { e.currentTarget.currentTime = told.team }} poster={near || scene.still || scene.failed ? `${told.src}.webp` : undefined} muted loop playsInline preload="none" aria-label={words.alt} />
          <noscript><picture><source media="(min-width: 1100px)" srcSet="film.webp" /><img src="film-phone.webp" alt={words.alt} loading="lazy" /></picture></noscript>
        </Slab>
      </Slot>
    </section>
  )
}
