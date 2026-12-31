/// The pieces of an agent's panel on the first screen: how far it is, what it wrote, its question, and the field to write to it.
import { useMemo, useRef, useState } from "react"
import { CornerDownLeft, GitBranch } from "lucide-react"
import type { Entry, Helper, Live } from "./story"

/// Twelve dots, as in the app: the bright ones are done, and the last of them is the newest step.
export const Dots = ({ of, at }: { of: number; at: number }) => {
  const on = Math.round((at / of) * 12)
  return <span className="dots" aria-hidden="true">{Array.from({ length: 12 }, (_, i) => <i key={i} data-on={i < on} />)}</span>
}
export const doing = (h: Helper, l: Live) => (l.state === "done" ? h.done : h.steps[Math.min(l.at, h.steps.length - 1)].does)
export const far = (h: Helper, l: Live) => (l.state === "done" ? "done" : h.list === false ? "" : `${l.at} of ${h.steps.length}`)

export function Line({ e }: { e: Entry }) {
  if ("you" in e) return <p className="you">{e.you}</p>
  if ("says" in e) return <p className="says">{e.says}</p>
  return <p className="step"><span>{e.tag}</span><b>{e.what}</b><em>{e.more}</em></p>
}

/// Where the visitor writes to an agent. While it has the focus or holds words, the page keeps still around it.
export function Answer({ h, id, asks, send, hold }: { h: Helper; id: string; asks: boolean; send: (text: string) => void; hold: (id: string, on: boolean) => void }) {
  const [text, setText] = useState("")
  return (
    <form className="field" onSubmit={(e) => { e.preventDefault(); if (!text.trim()) return; send(text.trim()); setText(""); hold(id + "text", false) }}>
      <input
        value={text} onChange={(e) => { setText(e.target.value); hold(id + "text", !!e.target.value.trim()) }} onFocus={() => hold(id, true)} onBlur={() => hold(id, false)}
        aria-label={`Write to ${h.name}`} placeholder={asks ? "or write what you want" : `Write to ${h.name}`} autoComplete="off" spellCheck={false}
      />
      <button type="submit" aria-label={`Send to ${h.name}`}><CornerDownLeft /></button>
    </form>
  )
}
export const Question = ({ h, answer }: { h: Helper; answer: (o: number) => void }) => <div className="answers">{h.ask!.options.map((o, i) => <button key={o} type="button" className="button" onClick={() => answer(i)} data-first={!i}>{o}</button>)}</div>
export const Branch = () => <span className="branch"><GitBranch />own branch</span>

/// Who keeps the page from changing right now: a field that has the focus or holds words.
export function useHold() {
  const all = useRef(new Set<string>())
  return useMemo(() => ({ hold: (id: string, on: boolean) => { if (on) all.current.add(id); else all.current.delete(id) }, held: () => all.current.size > 0 }), [])
}
