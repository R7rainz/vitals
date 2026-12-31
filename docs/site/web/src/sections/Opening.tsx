/// The first screen. Each agent is a band of light made of its steps. The one that needs you turns pink and lies flat, and you answer it right here.
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react"
import { CornerDownLeft } from "lucide-react"
import type { Voice } from "@/react-bits/SlicedWaves"
import { Button } from "@/ui/button"
import { Input } from "@/ui/input"
import { cn } from "cn"
import { AGENTS, doing, time, useAgents, type Agent, type Live } from "@/parts/agents"
import { Header, Install, useNarrow } from "@/parts/shared"
import { LIGHT } from "@/lib/colors"

// The words come first, the light a moment after them.
const SlicedWaves = lazy(() => import("@/react-bits/SlicedWaves"))
const BAND: Record<string, string> = { logo: LIGHT.coral, card: LIGHT.mint, ship: LIGHT.sky, invoice: LIGHT.sun, search: LIGHT.leaf }

function Chat({ agent, live, answer, write }: { agent: Agent; live: Live; answer: (option: number, text?: string) => void; write: (text: string) => void }) {
  const [text, setText] = useState(""), end = useRef<HTMLDivElement>(null)
  const asks = live.state === "asks"
  useEffect(() => { end.current?.parentElement?.scrollTo({ top: 1e6 }) }, [live.log.length, asks])
  const send = () => { const t = text.trim(); if (!t) return; if (asks) answer(0, t); else write(t); setText("") }
  return (
    <div className={cn("flex h-full flex-col rounded-[6px] p-5 transition-colors duration-500 md:p-6", asks ? "bg-need text-ink" : "bg-card text-[#DDEBE5]")}>
      <div className="flex items-baseline gap-3 text-[18px] font-bold tracking-[-.01em]" style={asks ? undefined : { color: agent.color }}>{agent.name}<span className={cn("ml-auto font-mono text-[14px] font-normal", asks ? "" : "text-(--quiet)")}>{asks ? "asks you" : `${agent.place}  ${time(live.seconds)}`}</span></div>
      {asks ? (
        <div className="mt-3 flex flex-1 flex-col justify-between gap-4">
          <p className="text-[25px] leading-[1.12] font-semibold tracking-[-.025em] text-balance md:text-[31px]">{agent.ask.text}</p>
          <div className="flex gap-2">
            {agent.ask.options.map((o, i) => <Button key={o} onClick={() => answer(i)} className={cn("h-11 flex-1 rounded-[5px] text-[17px] font-bold", i ? "bg-white/65 text-ink hover:bg-white/90" : "bg-ink text-white hover:bg-ink/85")}>{o}</Button>)}
          </div>
        </div>
      ) : (
        <div className="mt-3 min-h-0 flex-1 overflow-y-auto [mask-image:linear-gradient(transparent,#000_18px)] font-mono text-[14px] leading-[1.75] [scrollbar-width:none]" tabIndex={0} aria-label={`Chat with ${agent.name}`}>
          {live.log.map((e) => "tag" in e ? (
            <div key={e.id}>
              <p className="flex gap-3 text-(--quiet)"><span className="w-[4.6em] shrink-0">{e.tag}</span><span className="truncate text-[#DDEBE5]">{e.what}</span><span className="ml-auto shrink-0">{e.more}</span></p>
              {e.diff && <pre className="font-mono">{e.diff.map((d) => <span key={d} className={cn("block truncate", d[0] === "+" ? "text-mint" : "text-coral")}>{d}</span>)}</pre>}
            </div>
          ) : "you" in e ? <p key={e.id} className="my-2 font-semibold text-white">{e.you}</p> : <p key={e.id} className="my-2">{e.says}</p>)}
          <div ref={end} />
        </div>
      )}
      <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); send() }}>
        <Input value={text} onChange={(e) => setText(e.target.value)} aria-label={`Write to ${agent.name}`} placeholder={asks ? "or write what you want" : `Write to ${agent.name}`} className={cn("h-10 rounded-[5px] border-0 px-3 font-mono text-[16px] shadow-none focus-visible:ring-2 md:text-[14px]", asks ? "bg-ink/10 placeholder:text-ink/90 focus-visible:ring-ink" : "bg-black/35 placeholder:text-(--quiet) focus-visible:ring-mint")} />
        <Button type="submit" size="icon" aria-label="Send" className={cn("size-10 shrink-0 rounded-[5px]", asks ? "bg-ink/10 text-ink hover:bg-ink/20" : "bg-black/35 text-[#DDEBE5] hover:bg-black/60")}><CornerDownLeft className="size-4" /></Button>
      </form>
    </div>
  )
}

export function Opening() {
  const { live, answer, write } = useAgents(AGENTS)
  const [open, setOpen] = useState(AGENTS[0].id), [over, setOver] = useState(""), held = useRef(0), [awake, wake] = useState(false)
  useEffect(() => wake(true), [])
  const asks = AGENTS.find((a) => live[a.id].state === "asks")?.id, small = useNarrow()
  // Whoever asks comes up by itself, unless you just chose somebody else.
  useEffect(() => { if (asks && Date.now() - held.current > 12000) setOpen(asks) }, [asks])
  const pick = (id: string) => { held.current = Date.now(); setOpen(id) }
  const lit = over || open
  const voices = useMemo<Voice[]>(() => AGENTS.map((a) => (live[a.id].state === "asks" ? { color: LIGHT.need, level: 0, light: 1.5 } : { color: BAND[a.id], level: 1, light: a.id === lit ? 1.25 : 0.85 })), [asks, lit]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="relative overflow-x-clip [--open:clamp(400px,37.5vw,560px)] lg:h-[clamp(800px,100svh,900px)]">
      <div className="absolute inset-0 -scale-x-100 max-lg:top-[210px] max-lg:h-[420px] lg:top-[70px] lg:[mask-image:linear-gradient(90deg,#000_38%,transparent_57%),linear-gradient(transparent,#000_110px)] lg:mask-intersect" aria-hidden="true">
        {awake && <Suspense><SlicedWaves voices={voices} intro={false} ribbons={5} spacing={small ? 7 : 13} barWidth={0.74} ribbonHeight={small ? 0.12 : 0.135} spread={small ? 0.105 : 0.118} amplitude={0.018} frequency={0.9} speed={0.55} perspective={0.5} curve={0.4} blur={0.12} glow={0.25} brightness={1.6} position={small ? 0.47 : 0.42} grain={0.02} mouseInteraction={false} /></Suspense>}
      </div>
      <noscript><style>{"@media (max-width: 1023px) { .bands { margin-top: 24px } }"}</style></noscript>
      <Header />
      <div className="relative px-(--edge) pt-8 lg:pt-[clamp(56px,10svh,92px)]">
        <h1 className="text-[44px] leading-[1] font-[640] tracking-[-.04em] lg:text-[clamp(50px,4.87vw,72px)]">Keep a pulse<br />on every agent.</h1>
        <p className="mt-4 max-w-[27em] text-[17px] leading-[1.45] lg:mt-6 lg:max-w-(--open) lg:text-[clamp(17px,1.4vw,20px)]">Vitals runs many coding agents in one terminal app, and shows who works, who is done and who needs you.</p>
        <Install className="mt-6 bg-card bands max-lg:mt-[258px] lg:mt-8 lg:w-(--open)" button="bg-mint text-ink" />
      </div>
      <div
        className="relative mt-6 grid gap-2 max-lg:px-(--edge) lg:grid-cols-(--cols) transition-[grid-template-columns] duration-500 ease-[cubic-bezier(.32,.72,0,1)] lg:absolute lg:inset-x-(--edge) lg:bottom-7 lg:mt-0 lg:h-[284px] lg:gap-6 lg:px-0"
        style={{ "--cols": AGENTS.map((a) => (a.id === open ? "var(--open)" : "minmax(0,1fr)")).join(" ") } as React.CSSProperties}
      >
        {AGENTS.map((a) => {
          const l = live[a.id], needs = l.state === "asks"
          return a.id === open ? (
            <div key={a.id} className="h-[300px] min-w-0 overflow-hidden lg:h-full"><div className="h-full lg:w-(--open)"><Chat agent={a} live={l} answer={(o, t) => answer(a.id, o, t)} write={(t) => { held.current = Date.now(); write(a.id, t) }} /></div></div>
          ) : (
            <button key={a.id} type="button" onClick={() => pick(a.id)} onPointerEnter={() => setOver(a.id)} onPointerLeave={() => setOver("")} className="group flex min-w-0 flex-col justify-end rounded-[6px] text-left max-lg:py-2 lg:h-full">
              <span className="w-full truncate text-[18px] font-bold tracking-[-.01em] lg:text-[clamp(14px,1.25vw,18px)]" style={{ color: needs ? "var(--need)" : a.color }}>{a.name}</span>
              <span className="mt-1.5 w-full font-mono text-[14px] leading-[1.5] wrap-anywhere text-[#C4D6CE] lg:text-[clamp(12.5px,.98vw,14px)] group-hover:text-white max-lg:truncate lg:min-h-[4.5em]">{needs ? "Asks you" : doing(l)}</span>
              <span className="font-mono text-[14px] text-(--quiet) max-lg:hidden">{a.place} {time(l.seconds)}</span>
            </button>
          )
        })}
      </div>
    </div>
  )
}
