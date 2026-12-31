/// The made-up agents of the website and the little world they work in: they take steps, ask, wait for a yes and go on. Words and rules are
/// those of the app. Nothing here talks to a model.
import { useCallback, useEffect, useReducer } from "react"
import { still } from "@/lib/play"

export type Tag = "read" | "found" | "changed" | "ran" | "proved"
export type Step = { tag: Tag; what: string; more?: string; diff?: string[] }
export type Entry = { id: number } & ({ you: string } | { says: string } | Step)
export type Agent = {
  id: string; name: string; color: string; place: string; started: number
  you: string; says: string; steps: Step[]
  ask: { text: string; options: [string, string]; then: [string, string] }
}
export type Live = { state: "works" | "asks" | "done"; seconds: number; at: number; log: Entry[] }
type World = { live: Record<string, Live>; ticks: number; quiet: number; turn: number; next: number }

export const AGENTS: Agent[] = [
  {
    id: "logo", name: "Logo and colours", color: "var(--coral)", place: "shop", started: 312,
    you: "Give the shop one colour of its own.", says: "Two fit the photos. I need your eye for the last step.",
    steps: [
      { tag: "read", what: "theme.css" }, { tag: "found", what: "#1a73e8", more: "in 6 files" },
      { tag: "changed", what: "theme.css", more: "+4 -2", diff: ["-  --button: #1a73e8;", "+  --button: var(--brand);"] }, { tag: "ran", what: "npm run build", more: "6s" },
      { tag: "read", what: "header.html" }, { tag: "changed", what: "header.html", more: "+2 -2" }, { tag: "proved", what: "npm test passed" },
    ],
    ask: { text: "Which colour for the button, mint or blue?", options: ["Mint", "Blue"], then: ["Mint it is. I change the button and the links.", "Blue it is. I change the button and the links."] },
  },
  {
    id: "card", name: "Card payment", color: "var(--mint)", place: "shop", started: 252,
    you: "Build the card payment and test it.", says: "The form is there. Now the case where a card is refused.",
    steps: [
      { tag: "read", what: "checkout.py" }, { tag: "changed", what: "card_form.html", more: "+38 -0" }, { tag: "ran", what: "npm test card", more: "4s" },
      { tag: "changed", what: "card_test.py", more: "+14 -0", diff: ["+  def test_refused_card():", '+      assert pay(REFUSED).status == "refused"'] }, { tag: "found", what: "declined", more: "in 2 tests" },
      { tag: "ran", what: "npm test card", more: "5s" }, { tag: "proved", what: "npm test passed" },
    ],
    ask: { text: "Two older tests expect “declined”. Shall I change them?", options: ["Yes", "No"], then: ["Both say “refused” now. The tests run again.", "They stay. I add the new word beside the old one."] },
  },
  {
    id: "ship", name: "Free shipping", color: "var(--sky)", place: "shop", started: 74,
    you: "Free shipping from 50 on.", says: "The rule goes into one place, and the basket reads it there.",
    steps: [
      { tag: "found", what: "shipping", more: "in 9 files" }, { tag: "read", what: "basket.py" }, { tag: "changed", what: "shipping.py", more: "+9 -3", diff: ["-  return FEE", "+  return 0 if total >= 50 else FEE"] },
      { tag: "ran", what: "npm test basket", more: "3s" }, { tag: "changed", what: "basket.html", more: "+1 -0" }, { tag: "proved", what: "npm test passed" },
    ],
    ask: { text: "Does the 50 count before or after the discount?", options: ["Before", "After"], then: ["Before the discount. One line changes.", "After the discount. One line changes."] },
  },
  {
    id: "invoice", name: "Invoice export", color: "var(--sun)", place: "books", started: 38,
    you: "The export writes dates the wrong way round.", says: "The invoices use another format. I take theirs.",
    steps: [
      { tag: "read", what: "export.py" }, { tag: "found", what: "strftime", more: "in 3 files" }, { tag: "changed", what: "export.py", more: "+1 -1", diff: ['-  day.strftime("%m/%d/%Y")', '+  day.strftime("%Y-%m-%d")'] },
      { tag: "ran", what: "npm test export", more: "2s" }, { tag: "changed", what: "test_export.py", more: "+6 -0" }, { tag: "proved", what: "npm test passed" },
    ],
    ask: { text: "Old files have the wrong date too. Write them again?", options: ["Yes", "No"], then: ["I write them again, one after the other.", "The old ones stay as they are."] },
  },
  {
    id: "search", name: "Faster search", color: "var(--leaf)", place: "shop", started: 131,
    you: "The search takes too long with many products.", says: "It reads every product twice. Once is enough.",
    steps: [
      { tag: "ran", what: "npm run profile", more: "11s" }, { tag: "read", what: "search.py" }, { tag: "changed", what: "search.py", more: "+12 -20", diff: ["-  for p in products: load(p)", "+  names = index.lookup(words)"] },
      { tag: "ran", what: "npm test search", more: "4s" }, { tag: "read", what: "index.py" }, { tag: "proved", what: "npm test passed" },
    ],
    ask: { text: "Shall words with a typing mistake count too?", options: ["Yes", "No"], then: ["Yes. One wrong letter is allowed.", "No. Only what matches."] },
  },
]

type Action = { do: "tick" } | { do: "answer"; id: string; option: number; text?: string } | { do: "write"; id: string; text: string }

function begin(list: Agent[]): World {
  let next = 0
  const live = Object.fromEntries(list.map((a, i) => {
    const at = i === 0 ? 4 : 3 + (i % 2)
    const log: Entry[] = [{ id: next++, you: a.you }, ...a.steps.slice(0, at).map((s) => ({ id: next++, ...s })), { id: next++, says: a.says }]
    return [a.id, { state: i === 0 ? "asks" : "works", seconds: a.started, at, log } as Live]
  }))
  return { live, ticks: 0, quiet: 0, turn: 0, next }
}

const act = (list: Agent[]) => (w: World, a: Action): World => {
  const live = { ...w.live }
  let next = w.next
  const add = (id: string, ...more: ({ you: string } | { says: string } | Step)[]) => {
    const l = live[id]
    live[id] = { ...l, log: [...l.log, ...more.map((m) => ({ id: next++, ...m }) as Entry)].slice(-24) }
  }
  if (a.do === "tick") {
    const waits = list.some((x) => live[x.id].state === "asks")
    list.forEach((x, i) => {
      const l = live[x.id]
      if (l.state !== "works") return
      live[x.id] = { ...l, seconds: l.seconds + 1 }
      if ((w.ticks + i * 2) % (4 + i) === 0) { add(x.id, x.steps[l.at % x.steps.length]); live[x.id].at = l.at + 1 }
    })
    const quiet = waits ? 0 : w.quiet + 1
    if (quiet > 7) {
      const turn = (w.turn + 1) % list.length
      live[list[turn].id] = { ...live[list[turn].id], state: "asks" }
      return { live, ticks: w.ticks + 1, quiet: 0, turn, next }
    }
    return { live, ticks: w.ticks + 1, quiet, turn: w.turn, next }
  }
  const agent = list.find((x) => x.id === a.id)!
  if (a.do === "answer") {
    add(a.id, { says: agent.ask.text }, { you: a.text ?? agent.ask.options[a.option] }, { says: a.text ? "Good. I do it that way." : agent.ask.then[a.option] })
  } else add(a.id, { you: a.text }, { says: "On it. You see each step here." })
  live[a.id] = { ...live[a.id], state: "works" }
  return { ...w, live, next, quiet: 0 }
}

/// A while after an answer the next agent asks something.
export function useAgents(list: Agent[]) {
  const [world, send] = useReducer(act(list), list, begin)
  useEffect(() => {
    if (still()) return
    const t = setInterval(() => document.hidden || send({ do: "tick" }), 1000)
    return () => clearInterval(t)
  }, [])
  return {
    live: world.live,
    answer: useCallback((id: string, option: number, text?: string) => send({ do: "answer", id, option, text }), []),
    write: useCallback((id: string, text: string) => send({ do: "write", id, text }), []),
  }
}

export const time = (s: number) => (s < 60 ? `${s}s` : `${Math.floor(s / 60)}m`)
export const doing = (l: Live) => {
  const s = [...l.log].reverse().find((e): e is { id: number } & Step => "tag" in e)
  if (!s) return "Starts"
  return s.tag === "proved" ? "The tests pass" : `${{ read: "Reads", found: "Looks for", changed: "Changes", ran: "Runs" }[s.tag]} ${s.what}`
}
