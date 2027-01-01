/// Pieces of the terminal app as docs/LOOK.md describes it: words and space, one heartbeat in two sizes. They show what it writes, and do nothing.
import { useRef, type CSSProperties, type ReactNode, type Ref } from "react"
import { cn } from "cn"
import { themes } from "@/content"
import { still, useFrames } from "@/lib/play"
import { FRAME, ROLL, wave } from "@/lib/wave"

const USUAL = themes.all.find((t) => t.name === "mint")!
/// The ground of the app in one of its themes. Whatever stands in it takes its colours from these variables. Quiet words are a little brighter than
/// in the app where they would be hard to read at this size: a page needs 4.5 to 1.
export const App = ({ theme = USUAL, className, children, ref }: { theme?: (typeof themes.all)[number]; className?: string; children: ReactNode; ref?: Ref<HTMLDivElement> }) => (
  <div
    ref={ref} className={cn("term font-mono text-[13px] leading-[1.75] md:text-[14px]", className)}
    style={{ background: theme.background, color: theme.text, "--you": theme.accent, "--asks": theme.need, "--strong": theme.strong, "--soft": theme === USUAL ? theme.soft : `color-mix(in srgb, ${theme.soft} 75%, ${theme.text})` } as CSSProperties}
  >
    {children}
  </div>
)

const LOOKS = { you: "text-(--strong)", live: "text-(--you)", need: "font-semibold text-(--asks)", bad: "text-[#F45249]", strong: "font-semibold text-(--strong)", soft: "text-(--soft)", text: "" }
/// One row: which kind of step it was, the text, and a time or a count at the right edge.
export const Row = ({ word, end, look = "text", endLook = "soft", className, children }: { word?: string; end?: string; look?: keyof typeof LOOKS; endLook?: keyof typeof LOOKS; className?: string; children?: ReactNode }) => (
  <p className={cn("flex gap-4", look === "you" && "yours", className)}>
    {word !== undefined && <span className={cn("w-[5em] shrink-0", word === "failed" ? LOOKS.bad : word === "proved" ? LOOKS.live : LOOKS.soft)}>{word}</span>}
    <span className={cn("min-w-0 whitespace-pre-wrap", LOOKS[look])}>{children}</span>
    {end && <span className={cn("ml-auto shrink-0", LOOKS[endLook])}>{end[0] === "+" ? end.split(" ").map((n) => <span key={n} className={cn("ml-2", n[0] === "+" ? LOOKS.live : LOOKS.bad)}>{n}</span>) : end}</span>}
  </p>
)

/// The small heartbeat. Runs while an agent works, and only in sight. Who waits or has answered has none.
export function Wave() {
  const ref = useRef<SVGSVGElement>(null), shown = useRef(0)
  useFrames(ref, (now) => {
    const frame = still() ? 0 : Math.floor(now / FRAME), dots = ref.current?.children
    // A last picture may be asked for when its row has just gone.
    if (!dots || frame === shown.current) return
    shown.current = frame
    wave(((frame * FRAME) % ROLL) / ROLL).forEach((light, i) => dots[i].setAttribute("opacity", String(light)))
  })
  return (
    <svg ref={ref} viewBox="0 0 48 24" className="inline-block h-auto w-[4ch] shrink-0 text-(--you)" fill="currentColor" aria-hidden="true">
      {wave(0).map((light, i) => <circle key={i} cx={3 + (i >> 2) * 6} cy={3 + (i % 4) * 6} r="1.8" opacity={light} />)}
    </svg>
  )
}
/// The last row of a chat while its agent works: what it does now.
export const Doing = ({ children }: { children: ReactNode }) => <p className="mt-5 flex items-center gap-[1ch]"><Wave />{children}</p>

/// The heartbeat under the text field, dot for dot as the app draws it: two dots up, then one down, for each step of an agent that works. The
/// newest `steps` stand 12 cells apart, up to the right edge. It is flat and warm while the agent waits for you, and flat and dark when it has answered.
export const Beat = ({ count = 80, steps = 0, asks, className }: { count?: number; steps?: number; asks?: boolean; className?: string }) => {
  const rests = !asks && !steps, beats = asks ? [] : Array.from({ length: steps }, (_, i) => count - 16 - i * 24).filter((b) => b >= 0)
  return (
  <svg viewBox={`0 0 ${count * 6} 24`} className={cn("block h-auto w-full", asks ? "text-(--asks)" : "text-(--you)", className)} fill="currentColor" aria-hidden="true">
    {Array.from({ length: count }, (_, i) => <circle key={i} cx={3 + i * 6} cy={15} r="1.7" opacity={asks ? 1 : rests ? 0.33 : 0.3 + (0.7 * i) / count} />)}
    {beats.flatMap((b) => [[0, 3], [0, 9], [1, 9], [1, 21], [2, 21]].map(([x, y]) => <circle key={`${b}-${x}-${y}`} cx={3 + (b + x) * 6} cy={y} r="1.7" opacity={0.3 + (0.7 * b) / count} />))}
  </svg>
  )
}

/// How far a helper is, by its own list of tasks.
export const Share = ({ of, done, className }: { of: number; done: number; className?: string }) => (
  <svg viewBox="0 0 96 6" className={cn("h-1.5 w-24", className)} fill="currentColor" aria-hidden="true">
    {Array.from({ length: 16 }, (_, i) => <circle key={i} cx={3 + i * 6} cy="3" r="2" opacity={i < Math.round((16 * done) / of) ? 1 : 0.28} />)}
  </svg>
)
