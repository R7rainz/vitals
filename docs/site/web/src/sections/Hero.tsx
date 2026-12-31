/// The first screen: you say it once. The task runs along the line into the V, and from there one string leads to each helper, which stands in
/// space with its own words. One of them asks, and can be answered there.
import { useCallback, useEffect, useMemo } from "react"
import { CornerDownLeft } from "lucide-react"
import { hero } from "@/content"
import { Answer, Branch, doing, Dots, far, Line, Question, useHold, useWords } from "@/parts/agent"
import { Header, Install, Stop } from "@/parts/shared"
import { OWN, share, TASK, TEAM, useStory } from "@/parts/story"
import { Slab } from "@/scene/slab"
import { Slot } from "@/scene/stage"
import { STOP } from "@/scene/stops"
import type { Scene } from "@/scene/useSpace"

export function Hero({ scene, back }: { scene: Scene; back: { current: () => void } }) {
  const { hold, held } = useHold()
  // While the V opens, and while you look at the recording, the story of the first screen waits.
  const waits = useCallback(() => held() || !!space.current?.opens || (space.current?.way ?? 0) > STOP.team + 0.5, [held]) // eslint-disable-line react-hooks/exhaustive-deps
  const { space } = scene, { team, live, answer, write, again } = useStory(!scene.still && !scene.stopped, waits, scene.on)
  const { box, text, setText } = useWords<HTMLTextAreaElement>("Your task", TASK, (_, here) => hold("task", here))
  const start = () => { box.current?.blur(); hold("task", false); again(text.trim() === TASK || !text.trim() ? TEAM : OWN); if (!text.trim()) setText(TASK) }
  // They leave before the lines come past them.
  const [form, means] = useMemo(() => [scene.hang({ stop: STOP.team }), scene.hang({ stop: STOP.team })], [scene.hang]) // eslint-disable-line react-hooks/exhaustive-deps
  back.current = () => team.forEach((h, k) => space.current?.set(k, { done: share(h, live[k].at), flat: live[k].state === "asks" ? 1 : 0, out: live[k].state === "soon" ? 0 : 1 }))
  // When it is stopped no beat tells the lines what happened, so they follow the panels.
  useEffect(() => { if (scene.stopped) back.current() })
  return (
    <section className="hero">
      <Header />
      <div className="words"><h1>{hero.title[0]}<br />{hero.title[1]}</h1><p className="lead">{hero.text}</p></div>
      <Install className="install-at" />
      <form ref={form} className="say" onSubmit={(e) => { e.preventDefault(); start() }}>
        <textarea
          ref={box} value={text} rows={2} aria-label="Your task" placeholder="Write a task" spellCheck={false} onFocus={() => hold("task", true)} onBlur={() => hold("task", false)} onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); start() } }}
        />
        <button type="submit" className="button">Start<CornerDownLeft /></button>
      </form>
      <p ref={means} className="means">{hero.means}</p>
      <Stop />
      <Slot scene={scene} stops={["signal", "team"]}>
        {scene.drawn.team.plates.map(({ k }, i) => {
          const h = team[k], l = live[k], asks = l.state === "asks"
          return (
            <Slab key={k} scene={scene} stop="team" k={k} order={i} name={h.name} className="plate" data-asks={asks} data-soon={l.state === "soon"}>
              <p className="name">{h.name}<span>{asks ? "asks you" : <>{h.list !== false && l.state !== "done" && <Dots of={h.steps.length} at={l.at} />}{far(h, l) || (l.state === "works" && "at work")}</>}</span></p>
              {asks ? <><p className="question">{h.ask!.text}</p><Question h={h} answer={(o) => answer(k, o)} /></> : <><p className="does">{doing(h, l)}{h.branch && <Branch />}</p><div className="log">{l.log.slice(h.ask ? -4 : -2).map((e) => <Line key={e.id} e={e} />)}</div></>}
              {h.ask && <Answer h={h} id={"plate" + k} asks={asks} send={(t) => (asks ? answer(k, 0, t) : write(k, t))} hold={hold} />}
            </Slab>
          )
        })}
      </Slot>
    </section>
  )
}
