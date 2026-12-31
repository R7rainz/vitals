/// The end of the page: what is not proven yet, how to start, and all agents coming back into the V of the name.
import { useRef } from "react"
import { cn } from "cn"
import { early, foot, start } from "@/content"
import { CORAL, LEAF, MINT, SKY, SUN } from "@/lib/colors"
import { clamp, inOut } from "@/lib/beat"
import { usePlay } from "@/lib/play"
import { Install } from "@/parts/shared"
import { Text, Title } from "@/parts/text"

export const Early = () => (
  <section className="grid grid-cols-1 gap-x-16 gap-y-8 lg:grid-cols-2">
    <div>
      <Title>{early.title}</Title>
      <Text className="mt-5">{early.text}</Text>
      <p className="mt-6 grid justify-items-start gap-2 text-[16px]">{early.links.map(([name, to]) => <a key={to} href={to} className="font-semibold underline decoration-mint underline-offset-4 hover:text-mint">{name}</a>)}</p>
    </div>
    <div>
      <h3 className="text-[18px] font-bold tracking-[-.01em]">{early.open}</h3>
      <ul className="mt-4 grid gap-3 text-[17px] leading-[1.45]">{early.list.map((x) => <li key={x} className="flex max-w-[36em] gap-4"><i className="mt-[.45em] size-2 shrink-0 rounded-full bg-sun" />{x}</li>)}</ul>
    </div>
  </section>
)

export const Start = () => (
  <section className="grid grid-cols-1 gap-x-16 gap-y-8 rounded-lg bg-mint px-6 py-10 text-ink md:p-14 lg:grid-cols-2">
    <div>
      <Title>{start.title}</Title>
      <Text className="mt-5">{start.need}</Text>
    </div>
    <div className="flex flex-col items-start justify-end gap-6">
      <Text className="[&_code]:text-ink">{start.text}</Text>
      <Install className="w-full bg-ink text-[#D6F5E8]" button="bg-white text-ink" />
      <a href="guide/" className="text-[17px] font-semibold underline underline-offset-4">{start.guide}</a>
    </div>
  </section>
)

type Dot = { x: number; y: number; way: number; color: string }
/// Five lines from the left become one, the lowest first, so that none crosses another, and that one is the V. `x` is where the V begins, `D` how deep it goes, `gap` how far apart the lines are.
function dotsOf(x: number, D: number, gap: number, pitch: number): Dot[] {
  const out: Dot[] = [], main = 4 * gap + pitch
  for (const [k, color] of [SKY, SUN, CORAL, LEAF].entries()) {
    const rise = (4 - k) * gap, bend = x - 40 - k * gap * 2.4 - rise / 2, flat = bend + pitch * 2, all = flat + Math.hypot(rise, rise / 2)
    for (let s = 0; s < all - pitch / 2; s += pitch) {
      const up = Math.max(0, s - flat), t = up / Math.hypot(rise, rise / 2)
      out.push({ x: -pitch * 2 + Math.min(s, flat) + (rise / 2) * t, y: main - rise + rise * t, way: s, color })
    }
  }
  const side = Math.hypot(D, D / 2), n = Math.round(side / pitch)
  for (let s = x; s > -pitch * 2; s -= pitch) out.push({ x: s, y: main, way: s + pitch * 2, color: MINT })
  for (let i = 1; i <= n * 2; i++) {
    const down = i <= n ? i / n : 2 - i / n
    out.push({ x: x + (i / n) * (D / 2), y: main + D * down, way: x + i * pitch, color: MINT })
  }
  return out
}

function Together({ wide, x, D, gap, pitch, className }: { wide: number; x: number; D: number; gap: number; pitch: number; className?: string }) {
  const svg = useRef<SVGSVGElement>(null), all = dotsOf(x, D, gap, pitch), long = Math.max(...all.map((d) => d.way)), top = 4 * gap + pitch, letters = D * 1.475
  usePlay(svg, 2.8, (part) => {
    const head = inOut(clamp(part / 0.85), 1.6) * (long + 60)
    svg.current?.querySelectorAll("circle").forEach((c, i) => c.setAttribute("opacity", all[i].way <= head ? "1" : "0"))
    svg.current?.querySelector("text")?.setAttribute("opacity", String(clamp((part - 0.75) / 0.25)))
  })
  return (
    <svg ref={svg} viewBox={`0 0 ${wide} ${top + D + pitch}`} className={cn("block h-auto w-full", className)} role="img" aria-label="Vitals">
      {all.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r={pitch * 0.36} fill={d.color} />)}
      <text x={x + D + pitch * 0.9} y={top + D + pitch * 0.3} fontSize={letters} className="fill-foreground font-[Onest] font-medium" letterSpacing="-.03em">itals</text>
    </svg>
  )
}

export const Foot = () => (
  <footer className="overflow-x-clip pt-20 md:pt-28">
    <Together className="max-md:hidden" wide={1440} x={890} D={118} gap={30} pitch={13} />
    <Together className="md:hidden" wide={390} x={196} D={50} gap={15} pitch={7} />
    <p className="flex flex-wrap items-baseline gap-x-8 gap-y-3 px-(--edge) pt-12 pb-10 text-[15px]">
      <span className="mr-auto text-(--quiet) max-md:w-full">Vitals {__VERSION__}, MIT licence</span>
      {foot.map(([name, to]) => <a key={to} href={to} className="underline-offset-4 hover:underline">{name}</a>)}
    </p>
  </footer>
)
