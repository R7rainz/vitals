/// Pieces of the terminal app as it looks since 0.1.1: black, words and space, and one heartbeat. They show what it writes, and do nothing.
import type { CSSProperties, ReactNode, Ref } from "react"
import { cn } from "cn"
import { themes } from "@/content"

const USUAL = themes.all.find((t) => t.name === "mint")!
/// The ground of the app in one of its themes. Whatever stands in it takes its colours from these variables.
export const App = ({ theme = USUAL, className, children, ref }: { theme?: (typeof themes.all)[number]; className?: string; children: ReactNode; ref?: Ref<HTMLDivElement> }) => (
  <div
    ref={ref} className={cn("term font-mono text-[13px] leading-[1.75] md:text-[14px]", className)}
    style={{ background: theme.background, color: theme.text, "--you": theme.accent, "--asks": theme.need, "--strong": theme.strong, "--soft": theme.soft } as CSSProperties}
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

/// The heartbeat under the text field, dot for dot as the app draws it: two dots up, then one down. It is flat and warm while the agent waits for you.
export const Beat = ({ count = 60, beats = [], asks, className }: { count?: number; beats?: number[]; asks?: boolean; className?: string }) => (
  <svg viewBox={`0 0 ${count * 6} 24`} className={cn("block h-auto w-full", asks ? "text-(--asks)" : "text-(--you)", className)} fill="currentColor" aria-hidden="true">
    {Array.from({ length: count }, (_, i) => <circle key={i} cx={3 + i * 6} cy={15} r="1.7" opacity={asks ? 1 : 0.3 + (0.7 * i) / count} />)}
    {!asks && beats.flatMap((b) => [[0, 3], [0, 9], [1, 9], [1, 21], [2, 21]].map(([x, y]) => <circle key={`${b}-${x}-${y}`} cx={3 + (b + x) * 6} cy={y} r="1.7" opacity={0.3 + (0.7 * b) / count} />))}
  </svg>
)

/// How far a helper is, by its own list of tasks.
export const Share = ({ of, done, className }: { of: number; done: number; className?: string }) => (
  <svg viewBox="0 0 96 6" className={cn("h-1.5 w-24", className)} fill="currentColor" aria-hidden="true">
    {Array.from({ length: 16 }, (_, i) => <circle key={i} cx={3 + i * 6} cy="3" r="2" opacity={i < Math.round((16 * done) / of) ? 1 : 0.28} />)}
  </svg>
)
