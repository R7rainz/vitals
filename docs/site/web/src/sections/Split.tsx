/// How a team works, in three facts. Each has a small figure of the same beads: a line is one agent.
import { split } from "@/content"
import { Figure, type Path } from "@/parts/figure"
import { Text, Title } from "@/parts/text"

/// Two branches beside each other, which come together at the end.
const BRANCH: Path[] = [{ way: [[0, 34], [250, 34], [300, 56], [400, 56]] }, { way: [[0, 78], [250, 78], [300, 56]], soft: true }]
/// A helper at work, and the place in the middle of its line where you write to it.
const OPEN: Path[] = [{ way: [[0, 56], [400, 56]], beats: [60, 130] }, { way: [[200, 100], [200, 64]], you: true }]
/// One lead, eight helpers, and nobody behind them.
const DEEP: Path[] = [{ way: [[0, 56], [130, 56]] }, ...Array.from({ length: 8 }, (_, i): Path => ({ way: [[130, 56], [210, 7 + i * 14], [400, 7 + i * 14]], soft: true }))]

export const Split = () => (
  <section>
    <div className="heads"><Title>{split.title[0]}<br />{split.title[1]}</Title><Text>{split.text}</Text></div>
    <dl className="thirds">
      {split.facts.map(([name, text], i) => <div key={name}><dt><Figure paths={[BRANCH, OPEN, DEEP][i]} />{name}</dt><dd>{text}</dd></div>)}
    </dl>
  </section>
)
