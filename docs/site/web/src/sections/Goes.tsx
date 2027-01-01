/// What goes on without you: after the app is closed, at a limit, from an old chat, and beside your own programs. And the looks.
import { useRef, useState } from "react"
import { cn } from "cn"
import { computer, old, on, themes } from "@/content"
import { BLUE, MINT, SILVER, WHITE } from "@/lib/colors"
import { useScenes } from "@/lib/play"
import { App, Beat, Row, Share, Wave } from "@/parts/app"
import { Said, Small, Text, Title } from "@/parts/text"
import { placeOf, Timeline, type Track } from "@/parts/timeline"

/// What each line shows, and the words under it: at which dot of the 64 they begin. The newest step is mint, and a second login is blue.
const every = (from: number, to: number, by: number) => Array.from({ length: Math.ceil((to - from) / by) }, (_, i) => from + i * by)
const LINES: { track: Track; marks: [number, string][] }[] = [
  { track: { color: SILVER, beats: every(4, 62, 9), last: MINT }, marks: [[0, "app open"], [27, "app closed"]] },
  { track: { color: SILVER, beats: every(4, 62, 9), then: [31, BLUE] }, marks: [[0, "login main"], [31, "login work"]] },
  { track: { color: SILVER, beats: [4, 12, 20, 42, 50, 58], off: [[25, 38]], last: MINT }, marks: [[0, "at work"], [25, "off"], [38, "goes on"]] },
  { track: { color: SILVER, beats: [54], last: MINT }, marks: [[0, "now"], [51, "20 min"]] },
  { track: { color: SILVER, beats: [5, 18, 31, 44, 57], last: MINT }, marks: [[3, "Mon"], [16, "Tue"], [29, "Wed"], [42, "Thu"], [55, "Fri"]] },
]
export const On = () => (
  <section>
    <Title>{on.title}</Title>
    <dl className="mt-10 grid gap-y-11 md:mt-12 md:gap-y-12">
      {on.all.map(([when, what], i) => (
        <div key={when} className="grid grid-cols-1 items-start gap-x-12 gap-y-4 lg:grid-cols-[250px_minmax(0,1fr)_340px]">
          <dt className="text-[22px] leading-[1.15] font-medium tracking-[-.025em] text-balance md:text-[25px]">{when}</dt>
          <dd className="relative pb-6 lg:mt-2" aria-hidden="true">
            <Timeline tracks={[LINES[i].track]} />
            {LINES[i].marks.map(([at, word]) => <span key={word} className="absolute bottom-0 font-mono text-[13px] text-(--quiet)" style={{ left: `${(at / 64) * 100}%` }}>{word}</span>)}
          </dd>
          <dd className="max-w-[36em] text-[17px] leading-[1.5] text-(--soft-text)"><Said>{what}</Said></dd>
        </div>
      ))}
    </dl>
    <Small className="mt-8 lg:ml-[calc(100%-340px)]">{on.note}</Small>
  </section>
)

/// The list that `/resume` opens. Title, where it comes from, branch, messages, last used, and what was said last.
const CHATS = [
  ["Card payment", "Vitals", "main", "38", "4m", "Build the card payment, and split the work.", "Page has the card form ready."],
  ["Faster search", "jcode", "main", "64", "2h", "Shall words with a typing mistake count too?", "Yes. One wrong letter is allowed."],
  ["Move the login", "Claude", "login", "240", "1d", "Keep the old address, and lead it to the new page.", "The old address leads to the new page now."],
  ["Free shipping", "Vitals", "main", "21", "3d", "", ""],
  ["Readme check", "jcode", "docs", "17", "6d", "", ""],
]
const COLUMNS = "grid grid-cols-[minmax(0,1fr)_4.4em_2.6em] gap-3 sm:grid-cols-[minmax(0,1fr)_4.4em_4em_5em_2.6em]"
export function Old() {
  const ref = useRef<HTMLDivElement>(null), [scene] = useScenes(ref, [700, 700, 900]), at = Math.min(scene, 2)
  return (
    <section className="grid grid-cols-1 items-center gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <div ref={ref} className="max-lg:order-last md:pr-10">
        <App className="p-5 pb-28 md:p-8 md:pb-32">
          <div className={cn(COLUMNS, "mb-1 text-(--soft)")}><span className="truncate">Chats in this folder</span><span>from</span><span className="max-sm:hidden">branch</span><span className="text-right max-sm:hidden">messages</span><span className="text-right">used</span></div>
          {CHATS.map(([name, from, branch, count, when, asked, answer], i) => (
            <div key={name} className="relative">
              {i === at && <span className="absolute -left-4 text-(--you)">›</span>}
              <p className={cn(COLUMNS, "text-(--soft)")}><span className={cn("truncate", i === at ? "font-semibold text-(--strong)" : "text-[#E3E5E7]")}>{name}</span><span>{from}</span><span className="truncate max-sm:hidden">{branch}</span><span className="text-right max-sm:hidden">{count}</span><span className="text-right">{when}</span></p>
              {i === at && <div className="my-1.5"><p className="truncate text-(--strong)">{asked}</p><p className="truncate">{answer}</p></div>}
            </div>
          ))}
        </App>
        <App className={cn("relative -mt-24 ml-6 p-5 transition-[opacity,translate] duration-500 ease-(--ease) md:-mt-26 md:-mr-10 md:ml-28 md:p-7", scene < 3 && "translate-y-8 opacity-0")}>
          <Row look="strong" end={"~/shop\u00a0\u00a0\u00a0login"}>Move the login</Row>
          <Row className="mt-3" look="soft">This chat goes on here. The original in Claude Code stays as it is.</Row>
          <Row className="mt-4" look="soft">Write to Move the login</Row>
          <Beat count={84} className="mt-0.5" />
          <p className="mt-2 flex gap-6 text-(--soft)"><span className="text-(--you)">ask</span><span>opus 5.6</span></p>
        </App>
      </div>
      <div>
        <Title>{old.title}</Title>
        <Text className="mt-5">{old.text}</Text>
        <Small className="mt-5">{old.note}</Small>
      </div>
    </section>
  )
}

/// Your build in white. While it runs, the agents go on beside it. One of them is done before the end, and nothing of it runs any more.
const TURNS: Track[] = [
  { color: WHITE, beats: [18, 21, 24, 27, 30, 33, 36, 39, 42], off: [[0, 16], [45, 64]] },
  { color: SILVER, beats: [3, 11, 19, 27, 35, 43, 51, 59] },
  { color: SILVER, beats: [5, 14, 23, 32, 41, 50, 60], last: MINT },
  { color: SILVER, beats: [2, 9, 16, 24, 31, 38, 46], off: [[49, 64]] },
  { color: SILVER, beats: [6, 16, 25, 35, 45, 55] },
]
const NAMES = ["Your build", "Page", "Tests", "Receipts", "Search"]

function Computer() {
  return (
    <div>
      <Title>{computer.title}</Title>
      <Text className="mt-5">{computer.text}</Text>
      <div className="mt-10 grid grid-cols-[5.6em_minmax(0,1fr)] gap-x-4 text-[15px] md:text-[17px]" aria-hidden="true">
        <span />
        <p className="ml-[25%] w-[45.3%] rounded-t-md bg-(--raised) pt-3 text-center font-mono text-[13px] text-(--quiet)">busy</p>
        <div className="relative my-3">{NAMES.map((name, i) => <span key={name} className={cn("absolute -translate-y-1/2 leading-none whitespace-nowrap", i === 0 && "font-bold")} style={{ top: `${placeOf(i, NAMES.length, 88) * 100}%` }}>{name}</span>)}</div>
        <div className="relative py-3"><div className="absolute inset-y-0 left-1/4 w-[45.3%] rounded-b-md bg-(--raised)" /><Timeline tracks={TURNS} row={88} seconds={6} className="relative" /></div>
      </div>
    </div>
  )
}

function Themes() {
  const [at, choose] = useState(0), t = themes.all[at]
  return (
    <div>
      <Title>{themes.title}</Title>
      <Text className="mt-5">{themes.text}</Text>
      <div className="mt-10">
        <App theme={t} className="p-5 md:p-7">
          <p className="flex items-center gap-[1.5ch] whitespace-nowrap"><b className="font-semibold text-(--strong)">Card payment</b><Wave /><span className="text-(--soft) max-sm:hidden lg:max-xl:hidden">Waiting for 2 of 3 helpers</span><b className="ml-auto font-semibold text-(--asks)">1 asks you</b></p>
          <div className="mt-4 grid grid-cols-[7.4em_minmax(0,1fr)_auto] items-center gap-x-3">
            <span className="font-semibold text-(--asks)">Tests</span><span className="truncate font-semibold text-(--asks)">May I change two old tests?</span><span className="text-right text-(--asks)">asks you</span>
            <span className="font-semibold text-(--strong)">Page</span><span className="flex items-center gap-3 text-(--soft)"><Wave /><Share of={4} done={3} className="text-(--you) max-sm:hidden lg:max-xl:hidden" />3 of 4</span><span className="text-right text-(--soft)">3m</span>
            <span className="text-(--soft)">Translations</span><span className="text-(--soft)">Both are in</span><span className="text-right text-(--soft)">done</span>
          </div>
          <Row className="mt-6" look="you" end="12:03">Build the card payment, and split the work.</Row>
          <Row className="mt-4">Three parts can go at the same time.</Row>
          <Row className="mt-2" look="soft" end="38s">Read 12 files, started 3 helpers</Row>
          <Beat count={120} steps={5} className="mt-6" />
        </App>
        <div role="group" aria-label="Themes" className="mt-7 flex flex-wrap justify-between gap-1 sm:justify-start sm:gap-2">
          {themes.all.map((x, i) => (
            <button key={x.name} type="button" aria-pressed={i === at} onClick={() => choose(i)} className="button h-10 px-[min(12px,1.8vw)] font-mono text-[min(15px,3.5vw)]">
              <i className="size-2.5 rounded-full max-sm:hidden" style={{ background: x.background === "#FFFFFF" ? "#FFFFFF" : x.accent }} />{x.name}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
export const Yours = () => <section className="grid grid-cols-1 gap-x-16 gap-y-24 lg:grid-cols-2"><Computer /><Themes /></section>
