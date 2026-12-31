/// One task and the team that works on it, the same as in the recording of the app: made up, but with the words and rules of the real one. A
/// helper takes a step, asks, waits for a yes and goes on. Whoever draws it gets a call for each step.
import { useCallback, useEffect, useReducer, useRef } from "react"

export type Tag = "read" | "found" | "changed" | "ran" | "proved" | "failed"
export type Step = { does: string; tag: Tag; what: string; more?: string }
export type Entry = { id: number } & ({ you: string } | { says: string } | { tag: Tag; what: string; more?: string })
export type Helper = {
  name: string; branch?: boolean; /** Keeps no list of its tasks, so nobody can say how far it is. */ list?: false; pace: number; begin: number; done: string; steps: Step[]
  /** `then` answers a yes and a no. `other` is the step after a no, and the one after words: nobody knows what they mean, so it only reads. */
  ask?: { text: string; options: [string, string]; then: [string, string]; other: [Step, Step] }
}
export const TASK = "Build the card payment, and split the work."
export const LEAD = 1
/// In the order of their strings, the front one first. The second string is the lead.
export const TEAM: Helper[] = [
  {
    name: "Tests", branch: true, pace: 5200, begin: 2, done: "A refused card is covered",
    steps: [
      { does: "Reads card_test.py", tag: "read", what: "card_test.py" }, { does: "Tests a refused card", tag: "changed", what: "card_test.py", more: "+14 -0" },
      { does: "Changes both tests", tag: "changed", what: "pay_test.py", more: "+2 -2" }, { does: "Runs npm test card", tag: "proved", what: "npm test card", more: "5s" },
    ],
    ask: { text: "Two old tests expect “declined”. Change them?", options: ["Yes", "No"], then: ["Both will say “refused”. Then the tests run again.", "They stay. The new word gets a test of its own."],
      other: [{ does: "Adds a new test", tag: "changed", what: "card_test.py", more: "+6 -0" }, { does: "Does what you wrote", tag: "read", what: "card_test.py" }] },
  },
  { name: "Lead", pace: 0, begin: 0, done: "", steps: [] },
  {
    name: "Page", pace: 6100, begin: 2, done: "The form is ready",
    steps: [
      { does: "Reads checkout.html", tag: "read", what: "checkout.html" }, { does: "Writes the card form", tag: "changed", what: "card_form.html", more: "+38 -0" },
      { does: "Changes checkout.css", tag: "changed", what: "checkout.css", more: "+12 -3" }, { does: "Runs npm test page", tag: "ran", what: "npm test page", more: "4s" },
    ],
  },
  {
    name: "Receipts", branch: true, pace: 7300, begin: 2, done: "It names the card",
    steps: [
      { does: "Finds who prints it", tag: "found", what: "print_receipt", more: "in 3 files" }, { does: "Reads receipt.py", tag: "read", what: "receipt.py" }, { does: "Adds the card to it", tag: "changed", what: "receipt.py", more: "+9 -1" }, { does: "Runs npm test receipt", tag: "ran", what: "npm test receipt", more: "3s" },
    ],
  },
  {
    name: "Translations", list: false, pace: 4700, begin: 2, done: "Both are in",
    steps: [
      { does: "Finds 12 new texts", tag: "found", what: "12 new texts", more: "in 4 files" }, { does: "Writes French and German", tag: "changed", what: "fr.json, de.json", more: "+24 -0" },
      { does: "Checks both of them", tag: "ran", what: "npm run texts", more: "2s" }, { does: "Reads them once more", tag: "read", what: "de.json" },
    ],
  },
]

/// A task that a visitor writes gets a team too, with plain names and steps that fit any task.
export const OWN: Helper[] = [
  {
    name: "Tests", branch: true, pace: 4200, begin: 2, done: "All of them pass",
    steps: [{ does: "Reads the old tests", tag: "read", what: "tests/" }, { does: "Writes a new one", tag: "changed", what: "new_test.py", more: "+21 -0" }, { does: "Changes the old test", tag: "changed", what: "old_test.py", more: "+1 -1" }, { does: "Runs all of them", tag: "proved", what: "npm test", more: "9s" }],
    ask: { text: "One old test says the opposite. Change it?", options: ["Yes", "No"], then: ["I change it. Then all tests run again.", "It stays. I write another one beside it."],
      other: [{ does: "Adds another test", tag: "changed", what: "new_test.py", more: "+6 -0" }, { does: "Does what you wrote", tag: "read", what: "new_test.py" }] },
  },
  { name: "Lead", pace: 0, begin: 0, done: "", steps: [] },
  { name: "Build", pace: 5100, begin: 2, done: "It works here", steps: [{ does: "Reads the project", tag: "read", what: "README.md" }, { does: "Finds the right place", tag: "found", what: "main", more: "in 2 files" }, { does: "Changes the files", tag: "changed", what: "main.py", more: "+32 -6" }, { does: "Runs it once", tag: "ran", what: "npm start", more: "3s" }] },
  { name: "Guide", branch: true, pace: 6300, begin: 2, done: "It is in the README", steps: [{ does: "Reads the README", tag: "read", what: "README.md" }, { does: "Finds the right part", tag: "found", what: "## Use" }, { does: "Writes it down", tag: "changed", what: "README.md", more: "+7 -0" }, { does: "Checks the links", tag: "ran", what: "npm run links", more: "2s" }] },
  { name: "Reviewer", list: false, pace: 5600, begin: 2, done: "Nothing found", steps: [{ does: "Reads the changes", tag: "read", what: "main.py" }, { does: "Looks for mistakes", tag: "read", what: "new_test.py" }, { does: "Tries it", tag: "ran", what: "npm start", more: "3s" }, { does: "Reads them once more", tag: "read", what: "main.py" }] },
]

/// `soon` is a helper that the lead has not started yet. `other` is the step it takes after a no or your words, in place of the one after a yes.
export type Live = { at: number; state: "soon" | "works" | "asks" | "done"; log: Entry[]; other?: Step }
type World = { team: Helper[]; live: Live[]; next: number }
type Act = { do: "step"; k: number } | { do: "come"; k: number } | { do: "answer"; k: number; option: number; text?: string } | { do: "write"; k: number; text: string } | { do: "again"; team: Helper[] } | { do: "show"; team: Helper[] } | { do: "finish"; k: number }
/// How much of a helper's work is done, for its string.
export const share = (h: Helper, at: number) => (h.steps.length ? at / h.steps.length : 1)

/// The step it is at.
export const stepOf = (h: Helper, l: Live) => (l.at === h.begin && l.other) || h.steps[Math.min(l.at, h.steps.length - 1)]

const entry = (s: Step) => ({ tag: s.tag, what: s.what, more: s.more })
export function begin(team: Helper[]): World {
  let next = 0
  return { team, next: 1000, live: team.map((h) => ({ at: h.begin, state: h.ask ? "asks" : "works", log: h.steps.slice(0, h.begin).map((s) => ({ id: next++, ...entry(s) })) })) }
}
export function change(w: World, a: Act): World {
  if (a.do === "again") return { team: a.team, next: w.next, live: a.team.map((_, k) => ({ at: 0, state: k === LEAD ? "works" : "soon", log: [] })) }
  if (a.do === "show") return begin(a.team)
  if (a.do === "finish") return w.live[a.k].state === "done" ? w : change(change(w, { do: "step", k: a.k }), a)
  const live = [...w.live], l = live[a.k], h = w.team[a.k]
  let next = w.next
  const log = (...more: ({ you: string } | { says: string } | ReturnType<typeof entry>)[]) => [...l.log, ...more.map((m) => ({ id: next++, ...m }) as Entry)].slice(-12)
  if (a.do === "come") live[a.k] = { ...l, state: "works" }
  else if (a.do === "step") {
    const at = Math.min(l.at + 1, h.steps.length)
    live[a.k] = { ...l, at, state: at === h.steps.length ? "done" : h.ask && at === h.begin ? "asks" : "works", log: log(entry(stepOf(h, l))) }
  } else if (a.do === "write") live[a.k] = { ...l, log: log({ you: a.text }, { says: l.state === "done" ? "I look at it now." : "I do that after this step." }) }
  else live[a.k] = { ...l, state: "works", other: a.text ? h.ask!.other[1] : a.option ? h.ask!.other[0] : undefined, log: log({ you: a.text ?? h.ask!.options[a.option] }, { says: a.text ? "Good. I do it that way." : h.ask!.then[a.option] }) }
  return { ...w, live, next }
}

type Due = { at: number; act: Act }
/// What is planned after `gap` ms in which the page kept still. A helper that was called comes all the same: that changes nothing under
/// anybody's hands, and otherwise words left in a field would keep it away for good. Only when nobody could look, `away`, it waits too.
export const later = (due: Due[], gap: number, away: boolean) => due.map((d) => (away || d.act.do !== "come" ? { ...d, at: d.at + gap } : d))

type Told = { step: (k: number, done: number, asks: boolean) => void; answered: (k: number) => void; again: () => void; come: (k: number) => void }
/// `held` says whether the visitor is busy in a field. Then nobody takes a step, and no word on the page changes.
export function useStory(moves: boolean, held: () => boolean, on: Told) {
  const [world, act] = useReducer(change, TEAM, begin), calls = useRef(on), now = useRef(world), last = useRef<number[]>([]), due = useRef<Due[]>([]), over = useRef(0)
  calls.current = on; now.current = world
  const again = useCallback((team: Helper[]) => {
    // Without movement nothing comes later, so the team is there at once, in the middle of its work.
    if (!moves) return act({ do: "show", team })
    const at = performance.now()
    over.current = 0; due.current = []
    act({ do: "again", team }); calls.current.again()
    // The task runs into the V first. Then the lead starts one helper after the other.
    last.current = team.map((h, k) => at + 2600 + k * 450 - h.pace)
    team.forEach((_, k) => k !== LEAD && due.current.push({ at: at + 1900 + k * 420, act: { do: "come", k } }))
  }, [moves])
  useEffect(() => {
    // What is on its way arrives before everything stands still, or a helper would be missing.
    if (!moves) { for (const { act: a } of due.current) { act(a); if (a.do === "come") calls.current.come(a.k) } due.current = []; return }
    const start = performance.now()
    over.current = 0
    // The first steps come one after the other, soon after the page is there.
    last.current = TEAM.map((h, k) => start - h.pace + 1500 + [0, 0, 0, 2600, 1300][k])
    let asked = start, before = start
    const t = setInterval(() => {
      const at = performance.now(), gap = at - before, away = document.hidden || gap > 1000, still = away || held()
      before = at
      // The time in which nobody could look does not count, also when the computer slept or the browser held the page back. Otherwise all of
      // them would catch up at once, and take a step twice.
      if (still) { last.current = last.current.map((x) => x + gap); due.current = later(due.current, gap, away); asked += gap; over.current += over.current ? gap : 0 }
      // The words change when the beat arrives, and never while somebody types.
      for (const d of due.current.filter((x) => at >= x.at)) { act(d.act); if (d.act.do === "come") calls.current.come(d.act.k) }
      due.current = due.current.filter((x) => at < x.at)
      if (still) return
      const { live, team } = now.current, waits = live.findIndex((l) => l.state === "asks")
      live.forEach((l, k) => {
        if (k === LEAD || l.state !== "works" || at - last.current[k] < team[k].pace) return
        last.current[k] = at
        const next = l.at + 1
        calls.current.step(k, share(team[k], next), !!team[k].ask && next === team[k].begin)
        due.current.push({ at: at + 1500, act: { do: "step", k } })
      })
      if (waits < 0) asked = at
      // Nobody has to press anything: long after the others are done, the yes comes by itself.
      else if (at - asked > 26000 && !document.querySelector(".answers:hover, .answers:focus-within")) { asked = at; last.current[waits] = at; calls.current.answered(waits); act({ do: "answer", k: waits, option: 0 }) }
      if (live.every((l, k) => k === LEAD || l.state === "done")) { over.current ||= at; if (at - over.current > 7000) again(team) } else over.current = 0
    }, 125)
    return () => clearInterval(t)
  }, [moves, held, again])
  const answer = useCallback((k: number, option: number, text?: string) => { last.current[k] = performance.now() - now.current.team[k].pace + 2200; calls.current.answered(k); act({ do: "answer", k, option, text }); if (!moves) act({ do: "finish", k }) }, [moves])
  const write = useCallback((k: number, text: string) => act({ do: "write", k, text }), [])
  return { ...world, answer, write, again }
}
