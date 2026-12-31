/// The app at work: its film, the steps of one message and what proves them, and the three modes.
import { useRef, useState, type ReactNode } from "react"
import { cn } from "cn"
import { film, modes, proof } from "@/content"
import { useScenes } from "@/lib/play"
import { App, Beat, Row } from "@/parts/app"
import { Small, Text, Title } from "@/parts/text"

export const Film = () => (
  <section className="grid grid-cols-1 gap-x-14 gap-y-8 lg:grid-cols-[minmax(0,1fr)_310px]">
    <figure className="overflow-hidden rounded-lg bg-black max-lg:order-last max-md:p-3">
      {/* A phone gets a recording of the app in a narrow window, so that its words can be read there. */}
      <picture>
        <source media="(prefers-reduced-motion: reduce) and (max-width: 767px)" srcSet="demo-phone-still.png" width={724} height={938} />
        <source media="(prefers-reduced-motion: reduce)" srcSet="demo-still.png" />
        <source media="(max-width: 767px)" srcSet="demo-phone.gif" width={724} height={938} />
        <img src="demo.gif" width={1400} height={970} loading="lazy" alt={film.alt} className="block h-auto w-full" />
      </picture>
    </figure>
    <div className="flex flex-col justify-between gap-5">
      <div><Title>{film.title}</Title><Text className="mt-5">{film.text}</Text></div>
      <Small>{film.note}</Small>
    </div>
  </section>
)

/// One message and what the agent did for it. The check fails once, so the work goes back. Each kind of step has a colour.
const KINDS: Record<string, string> = { found: "text-sky", read: "text-sky", changed: "text-leaf", ran: "text-sun", failed: "text-destructive", proved: "text-mint" }
type Step = { word: string; what: string; end?: string; tall: number; more?: [string, "live" | "bad" | "soft" | "text"][] }
const STEPS: Step[] = [
  { word: "found", what: "discount   in src", end: "1s", tall: 4, more: [["src/invoice.py", "soft"], ["src/basket.py", "soft"]] },
  { word: "read", what: "invoice.py", tall: 3, more: [["48 lines", "soft"]] },
  { word: "changed", what: "invoice.py", end: "+1 -1", tall: 6, more: [["-  return total - discount - discount", "bad"], ["+  return total - discount", "live"]] },
  { word: "ran", what: "npm test invoice", end: "3s", tall: 8, more: [["12 passed", "soft"]] },
  { word: "failed", what: "npm test", end: "9s", tall: 13, more: [["basket.test: expected 90, got 80", "bad"], ["The work goes back to the agent.", "text"]] },
  { word: "read", what: "basket.py", tall: 3, more: [["31 lines", "soft"]] },
  { word: "changed", what: "basket.py", end: "+1 -2", tall: 7, more: [["-  total = total - discount", "bad"], ["+  total = invoice.total(items)", "live"]] },
  { word: "ran", what: "npm test basket", end: "2s", tall: 7, more: [["9 passed", "soft"]] },
  { word: "proved", what: "npm test passed", end: "8s", tall: 12, more: [["2 files changed", "soft"], ["The discount now counts once.", "text"]] },
]

export function Proof() {
  const ref = useRef<HTMLDivElement>(null), [scene, set] = useScenes(ref, STEPS.map((_, i) => (i === 4 ? 2600 : 1300)).slice(1))
  const [over, setOver] = useState(-1), at = over < 0 ? scene : over, s = STEPS[at]
  return (
    <section className="grid grid-cols-1 gap-x-16 gap-y-12 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <div>
        <Title>{proof.title}</Title>
        <Text className="mt-5">{proof.text}</Text>
        <dl className="mt-9 grid gap-6">
          {proof.tools.map(([name, text]) => <div key={name}><dt className="font-mono text-[18px] font-semibold text-mint">{name}</dt><dd className="mt-1 max-w-[34em] text-[16px] leading-[1.5]">{text}</dd></div>)}
        </dl>
      </div>
      <div ref={ref} className="flex flex-col">
        <div className="flex h-[236px] items-end md:h-[364px]" role="group" aria-label="The steps of one message" onPointerLeave={() => setOver(-1)}>
          {STEPS.map((x, i) => (
            <button
              key={i} type="button" aria-label={`${x.word} ${x.what}`} aria-pressed={i === at} onClick={() => set(i)} onPointerEnter={() => i <= scene && setOver(i)}
              className={cn("flex h-full flex-1 flex-col items-center justify-end gap-[3px] md:gap-[5px]", KINDS[x.word])}
            >
              {Array.from({ length: x.tall }, (_, k) => (
                <span key={k} className={cn("size-[15px] rounded-full bg-current transition-[opacity,scale] duration-300 md:size-[23px]", i > scene && "scale-[.3]")} style={{ opacity: i === at ? 1 : i > scene ? 0.14 : 0.6, transitionDelay: i === scene ? `${(x.tall - k) * 28}ms` : "0ms" }} />
              ))}
            </button>
          ))}
        </div>
        <App className="mt-6 min-h-[158px] p-6 text-[14px] md:px-9 md:py-7 md:text-[16px]">
          <Row word={s.word} end={s.end} look="strong">{s.what}</Row>
          <div className="mt-3 pl-[calc(5em+1rem)]">{s.more?.map(([text, look]) => <Row key={text} look={look} className="text-[.9em]">{text}</Row>)}</div>
        </App>
      </div>
    </section>
  )
}

/// The same message in each mode, scene by scene. The words are those of the app.
const Yes = () => <Row look="you" className="mt-5">yes</Row>
const SCENES: Record<string, { times: number[]; rest: number; asks: number; mode: (scene: number) => string; draw: (scene: number) => ReactNode }> = {
  auto: {
    times: [900, 1400], rest: 2, asks: -1, mode: () => "auto",
    draw: (s) => <>{s > 0 && <Row className="mt-5" word="ran">rm -r build</Row>}{s > 1 && <Row className="mt-5">The folder is gone. Nothing else used it.</Row>}</>,
  },
  plan: {
    times: [900, 4200, 900, 1500], rest: 1, asks: 1, mode: (s) => (s > 2 ? "auto" : "plan"),
    draw: (s) => s === 0 ? null : s < 3 ? (
      <><Row className="mt-5" look="need">Carry out this plan?</Row><Row className="mt-3">1. Remove the folder build</Row><Row>2. Name it in .gitignore</Row>{s > 1 ? <Yes /> : <Row className="mt-3" look="soft">Answer yes to carry it out in auto, or say what to change.</Row>}</>
    ) : <><Row className="mt-5" look="soft">You said yes: Carry out this plan?</Row><Row className="mt-5" word="ran">rm -r build</Row><Row word="changed" end="+1 -0">.gitignore</Row>{s > 3 && <Row className="mt-5">Both are done.</Row>}</>,
  },
  ask: {
    times: [900, 5200, 900, 1500], rest: 1, asks: 1, mode: () => "ask",
    draw: (s) => s === 0 ? null : s < 3 ? (
      <><Row className="mt-5" look="need">Run this command?</Row><Row className="mt-3">Command: rm -r build</Row><Row>For: Remove the old build</Row>{s > 1 ? <Yes /> : <Row className="mt-3" look="soft">Answer yes to let it, or say what to do instead.</Row>}</>
    ) : <><Row className="mt-5" look="soft">You said yes: rm -r build</Row><Row className="mt-5" word="ran">rm -r build</Row>{s > 3 && <Row className="mt-5">The folder is gone.</Row>}</>,
  },
}

const SHEETS: Record<string, string> = { auto: "bg-leaf", plan: "bg-sky", ask: "bg-coral" }
function Mode({ name, text }: { name: string; text: string }) {
  const ref = useRef<HTMLDivElement>(null), m = SCENES[name], [scene] = useScenes(ref, m.times, m.rest), asks = scene === m.asks
  return (
    <li className={cn("rounded-lg p-2.5 text-ink", SHEETS[name])}>
      <App ref={ref} className="flex h-[330px] flex-col rounded-sm p-5 md:h-[350px] md:p-6">
        <Row look="you" end="12:20">Remove the old build folder.</Row>
        {m.draw(scene)}
        <div className="mt-auto pt-4">
          <Row look="soft">{asks ? "Answer" : "Write to"} Build folder</Row>
          <Beat className="mt-0.5" asks={asks} beats={[8, 23, 33, 46].slice(0, scene + 1)} />
          <p className="mt-2 flex gap-6 text-(--soft)"><span className="text-(--you)">{m.mode(scene)}</span><span>opus 5.6</span><span>shop</span><span>main</span></p>
        </div>
      </App>
      <h3 className="mt-6 px-3.5 font-mono text-[30px] leading-none font-semibold">{name}</h3>
      <p className="mt-3 max-w-[30em] px-3.5 pb-5 text-[16px] leading-[1.5]">{text}</p>
    </li>
  )
}
export const Modes = () => (
  <section>
    <div className="grid grid-cols-1 gap-x-16 gap-y-5 lg:grid-cols-2"><Title>{modes.title}</Title><Text className="lg:self-end">{modes.text}</Text></div>
    <ul className="mt-10 grid grid-cols-1 gap-3 lg:grid-cols-3">{modes.all.map((m) => <Mode key={m.name} {...m} />)}</ul>
  </section>
)
