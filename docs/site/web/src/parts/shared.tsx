/// The mark, the name, the header and the line that installs Vitals.
import { Fragment, useState, useSyncExternalStore } from "react"
import { Check, Copy } from "lucide-react"
import { cn } from "cn"
import { depth, dots, line } from "@/lib/beat"

export const INSTALL = "curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh"
const LINKS = [["Guide", "guide/"], ["Keys", "guide/#keys"], ["What is new", "guide/#what-is-new"], ["Source", "https://github.com/R7rainz/vitals"]]

const D = depth(4, 5), V = dots(line(0, 1, { x: 10, y: 2, D, wide: 0, step: 0, nest: 0, open: 0 }), 2, 0, 4).filter((d) => d.part < 4)
/// The V of round dots. The line comes in from the left and beats once.
const Mark = ({ className }: { className?: string }) => (
  <svg viewBox={`0 0 ${D + 12} ${D + 4}`} className={cn("mark h-[1em] w-auto", className)} fill="currentColor" aria-hidden="true">
    {V.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r={1.5} opacity={d.part || d.way === 0 ? 1 : d.way < -5 ? 0.35 : 0.65} style={{ "--flat": `${2 - d.y}px`, animationDelay: `${300 + i * 35}ms` } as React.CSSProperties} />)}
  </svg>
)

export const Header = () => (
  <header className="relative z-10 flex items-center gap-8 px-(--edge) pt-6 text-[16px] md:pt-9">
    {/* The V of dots is the first letter of the name. */}
    <a href="./" aria-label="Vitals" className="flex items-baseline font-[Onest] text-[27px] leading-none font-medium tracking-[-.03em]"><Mark className="mr-[.03em] h-[.83em] translate-y-[.05em]" />itals</a>
    <nav aria-label="Page" className="ml-auto flex gap-5 md:gap-8">
      {LINKS.map(([name, to], i) => <a key={name} href={to} className={cn("underline-offset-4 hover:underline", (i === 1 || i === 2) && "max-md:hidden")}>{name}</a>)}
    </nav>
  </header>
)

export function Install({ className, button }: { className?: string; button?: string }) {
  const [said, say] = useState("")
  const copy = async () => {
    try { await navigator.clipboard.writeText(INSTALL); say("Copied") } catch { say("Not copied") }
    setTimeout(() => say(""), 1600)
  }
  return (
    <div className={cn("flex items-stretch rounded-md font-mono text-[min(12px,3vw)] leading-[1.6] md:text-[13px]", className)}>
      {/* It breaks only after a slash of the address, or before the address or the pipe. */}
      <code className="min-w-0 self-center px-4 py-3 max-md:pr-2 md:py-3.5">{INSTALL.split(/(?<=\/)(?!\/)|(?<= )(?=https|\|)/).map((part) => <Fragment key={part}><span className="whitespace-nowrap">{part}</span><wbr /></Fragment>)}</code>
      <button type="button" onClick={copy} aria-label="Copy the install line" className={cn("ml-auto flex w-12 shrink-0 items-center justify-center gap-2 rounded-r-md font-sans text-[15px] font-semibold transition-[filter] hover:brightness-110 active:brightness-95 md:w-24", button)}>
        {said === "Copied" ? <Check className="size-4" /> : <Copy className="size-4" />}<span aria-live="polite" className="max-md:sr-only">{said || "Copy"}</span>
      </button>
    </div>
  )
}

const NARROW = "(max-width: 1023px)"
/// Whether the window has room for one column only. The build has no window and takes it for wide.
export const useNarrow = () => useSyncExternalStore((see) => {
  const m = matchMedia(NARROW)
  m.addEventListener("change", see)
  return () => m.removeEventListener("change", see)
}, () => matchMedia(NARROW).matches, () => false)
