/// The app at work: the steps of one message and what proves them, and the three modes.
import { useEffect, useRef, useState, type ReactNode } from "react"
import { modes, proof } from "@/content"
import { useScenes } from "@/lib/play"
import { App, Beat, Doing, Row } from "@/parts/app"
import { STEPS } from "@/parts/steps"
import { Said, Text, Title } from "@/parts/text"
import { placed, Slab } from "@/scene/slab"
import { Slot } from "@/scene/stage"
import { column, DRAWN, STOP, towers } from "@/scene/stops"
import type { Scene } from "@/scene/useSpace"
import type { V3 } from "@/space/lens"

/// The place of a column, for the button that lies over it.
const over = (wide: boolean, c: number) => { const d = wide ? DRAWN.wide.steps : DRAWN.narrow.steps, b = column(wide, c); return { at: [b.x - d.wide / 2, d.tall / 2 - b.y, 0] as V3, w: b.w, h: b.h } }

/// One column for each step, with more beads when it took longer. The one that failed stays dark, and the newest one of all ends in mint.
export function Proof({ scene }: { scene: Scene }) {
  const ref = useRef<HTMLElement>(null), [now, set] = useScenes(ref, STEPS.map((_, i) => (i === 4 ? 2600 : 1300)).slice(1))
  const [hover, setHover] = useState(-1), at = hover < 0 ? now : hover, s = STEPS[at]
  useEffect(() => { towers.at = at; towers.upto = now; scene.space.current?.wake() }, [at, now, scene])
  return (
    <section ref={ref} className="view steps-view">
      <div className="view-words">
        <h2>{proof.title}</h2><p><Said>{proof.text}</Said></p>
        <dl className="tools">{proof.tools.map(([name, text]) => <div key={name}><dt>{name}</dt><dd>{text}</dd></div>)}</dl>
      </div>
      <Slot scene={scene} stops={["steps"]}>
        {STEPS.map((x, i) => (
          <button
            key={i} type="button" aria-label={`${x.word} ${x.what}`} aria-pressed={i === at} onClick={() => set(i)} onPointerEnter={(e) => e.pointerType === "mouse" && i <= now && setHover(i)} onPointerLeave={() => setHover(-1)}
            ref={scene.hang({ stop: STOP.steps, at: over(scene.wide, i).at })} style={placed("steps", over(true, i), over(false, i))} className="column"
          />
        ))}
        <Slab scene={scene} stop="steps" k={-2} name="The step you look at" className="plate step-plate">
          <Row word={s.word} end={s.end} look="strong">{s.what}</Row>
          <div className="step-more">{s.more?.map(([text, look]) => <Row key={text} look={look}>{text}</Row>)}</div>
        </Slab>
      </Slot>
    </section>
  )
}

/// The same message in each mode, scene by scene. The words are those of the app. All three read and search freely, and what they may do after that
/// is the difference. Ask has its second question when plan has its yes, so that only one of them is warm at a time. The wave rolls while one works,
/// and is gone when it asks or has answered.
const Looked = () => <><Row className="mt-4" word="read">package.json</Row><Row word="found" end="in 2 files">build</Row></>
const Question = ({ children, asks }: { children: ReactNode; asks: string }) => <><Row className="mt-5" look="need">{asks}</Row>{children}</>
const GONE = <Row className="mt-5">The folder is gone, and Git leaves out the next one.</Row>
/// `asks`: the scenes in which it waits for the person, who types the yes in the last of them.
const SCENES: Record<string, { times: number[]; rest: number; asks: number[]; before: number; mode: (scene: number) => string; draw: (scene: number) => ReactNode }> = {
  auto: {
    times: [1600, 1300, 1700], rest: 3, asks: [], before: 2, mode: () => "auto",
    draw: (s) => <><Looked />{s > 0 && <Row word="ran">rm -r build</Row>}{s > 1 && <Row word="changed" end="+1 -0">.gitignore</Row>}{s > 2 ? GONE : <Doing>{["Writing a command", "Writing a change", "Writing"][s]}</Doing>}</>,
  },
  plan: {
    times: [1300, 4000, 900, 1100, 1200, 1500], rest: 6, asks: [1, 2], before: 2, mode: (s) => (s > 2 ? "auto" : "plan"),
    draw: (s) => <><Looked />{s === 0 ? <Doing>Thinking</Doing> : s < 3 ? (
      <Question asks="Carry out this plan?"><Row className="mt-3">1. Remove the folder build</Row><Row>2. Name it in .gitignore</Row><Row className="mt-3" look="soft">Answer yes to carry it out in auto, or say what to change.</Row></Question>
    ) : <><Row className="mt-5" look="soft">You said yes: Carry out this plan?</Row>{s > 3 && <Row word="ran">rm -r build</Row>}{s > 4 && <Row word="changed" end="+1 -0">.gitignore</Row>}{s > 5 ? <Row className="mt-5">Both are done.</Row> : <Doing>{["Starting", "Writing a change", "Writing"][s - 3]}</Doing>}</>}</>,
  },
  ask: {
    times: [6300, 4600, 900, 1300, 1500], rest: 1, asks: [1, 2], before: 2, mode: () => "ask",
    draw: (s) => <><Row className="mt-4" word="found" end="in 2 files">build</Row><Row className="mt-5" look="soft">You said yes: change .gitignore</Row><Row word="changed" end="+1 -0">.gitignore</Row>{s === 0 ? <Doing>Writing a command</Doing> : s < 3 ? (
      <Question asks="Run this command?"><Row className="mt-3">Command: rm -r build</Row><Row className="mt-3" look="soft">Answer yes to let it, or say what to do instead.</Row></Question>
    ) : <><Row className="mt-5" look="soft">You said yes: rm -r build</Row>{s > 3 && <Row word="ran">rm -r build</Row>}{s > 4 ? GONE : <Doing>{["Remove the old build", "Writing"][s - 3]}</Doing>}</>}</>,
  },
}

function Mode({ name, text }: { name: string; text: string }) {
  const ref = useRef<HTMLDivElement>(null), m = SCENES[name], [scene] = useScenes(ref, m.times, m.rest), asks = m.asks.includes(scene), typed = scene === m.asks[1], done = Math.max(0, scene - (m.asks[1] ?? -1) - 1)
  return (
    <li>
      <App ref={ref} className="flex h-[424px] flex-col p-5 md:p-6">
        <Row look="you" end="12:20">Remove the old build folder.</Row>
        {m.draw(scene)}
        <div className="mt-auto pt-4">
          <Row look={typed ? "strong" : "soft"}>{typed ? "yes" : `${asks ? "Answer" : "Write to"} Build folder`}</Row>
          <Beat className="mt-0.5" asks={asks} steps={scene === m.times.length ? 0 : m.before + done} />
          <p className="mt-2 flex gap-6 text-(--soft)"><span className="text-(--you)">{m.mode(scene)}</span><span>opus 5.6</span><span>shop</span><span>main</span></p>
        </div>
      </App>
      <h3 className="mt-7 font-mono text-[26px] leading-none font-medium">{name}</h3>
      <p className="mt-3 max-w-[30em] text-[17px] leading-[1.5] text-(--soft-text)">{text}</p>
    </li>
  )
}
export const Modes = () => (
  <section>
    <div className="heads"><Title>{modes.title}</Title><Text>{modes.text}</Text></div>
    <ul className="mt-12 grid grid-cols-1 gap-x-8 gap-y-14 lg:grid-cols-3">{modes.all.map((m) => <Mode key={m.name} {...m} />)}</ul>
  </section>
)
