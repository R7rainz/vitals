/// The end of the page: what is not proven yet, how to start, beside the V in calm, and whose work this is made of.
import { credits, early, foot, start } from "@/content"
import { Install } from "@/parts/shared"
import { Said, Text, Title } from "@/parts/text"
import { Slot } from "@/scene/stage"
import type { Scene } from "@/scene/useSpace"

export const Early = () => (
  <section className="grid grid-cols-1 gap-x-16 gap-y-10 lg:grid-cols-2">
    <div>
      <Title>{early.title}</Title>
      <Text className="mt-5">{early.text}</Text>
      <p className="mt-6 grid justify-items-start gap-2 text-[16px]">{early.links.map(([name, to]) => <a key={to} href={to} className="link">{name}</a>)}</p>
    </div>
    <div>
      <h3 className="text-[18px] font-medium">{early.open}</h3>
      <ul className="early">{early.list.map((x) => <li key={x}>{x}</li>)}</ul>
    </div>
  </section>
)

export const Start = ({ scene }: { scene: Scene }) => (
  <section className="view end-view">
    <div className="view-words">
      <h2>{start.title}</h2>
      <p><Said>{start.text}</Said></p>
      <Install className="mt-7" />
      <p className="small">{start.need}</p>
      <p><a href="guide/" className="link">{start.guide}</a></p>
    </div>
    <Slot scene={scene} stops={["end"]} />
  </section>
)

/// Text with its links, which are written [name](address).
const Linked = ({ children }: { children: string }) => children.split(/(\[[^\]]+\]\([^)]+\))/).map((part, i) => {
  const link = part.match(/^\[([^\]]+)\]\(([^)]+)\)$/)
  return link ? <a key={i} href={link[2]} className="link">{link[1]}</a> : part
})
export const Foot = () => (
  <footer className="foot">
    <section aria-labelledby="credits">
      <h2 id="credits">{credits.title}</h2>
      <dl>{credits.all.map(([what, who]) => <div key={what}><dt>{what}</dt><dd><Linked>{who}</Linked></dd></div>)}</dl>
    </section>
    <p>
      <span>Vitals {__VERSION__}, MIT licence</span>
      {foot.map(([name, to]) => <a key={to} href={to}>{name}</a>)}
    </p>
  </footer>
)
