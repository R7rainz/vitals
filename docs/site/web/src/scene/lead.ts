/// What moves the camera: once by itself, when the V opens into the team, and after that only the visitor, who scrolls. Loaded with the light.
import { gsap } from "gsap"
import { LEAD } from "@/parts/story"
import type { Space } from "@/space/space"
import { STOP } from "./stops"

export function makeLead(s: Space) {
  const wake = () => s.wake()
  let opening: gsap.core.Timeline | undefined, follow: ((way: number) => void) | undefined
  return {
    /// The camera comes after the page softly. Whoever scrolls while the V opens gets the rest of it quickly.
    to(way: number) {
      if (opening) { if (way > STOP.team + 0.02) opening.timeScale(6) } else (follow ??= gsap.quickTo(s, "way", { duration: 0.45, ease: "power3", onUpdate: wake }))(way)
    },
    /// The task runs into the V, and from there each helper gets its line.
    open(done: () => void) {
      s.way = STOP.signal; s.beat(LEAD, 1)
      opening = gsap.timeline({ onUpdate: wake, onComplete: () => { opening = undefined; done() } }).to(s, { way: STOP.team, duration: 2, ease: "none" }, 1)
    },
    /// The V is open at once.
    end() { opening?.progress(1) },
    free() { opening?.kill(); gsap.killTweensOf(s) },
  }
}
export type Lead = ReturnType<typeof makeLead>
