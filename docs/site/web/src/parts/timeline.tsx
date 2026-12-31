/// A line of round dots that tells what happens: it grows from left to right, and every step on it is a small V. It draws itself once when it
/// comes into sight. The finished line is in the HTML.
import { useRef } from "react"
import { cn } from "cn"
import { clamp, inOut } from "@/lib/beat"
import { usePlay } from "@/lib/play"

/// `beats` are the dots where a step stands, `off` the stretches where nothing runs, `then` the colour from a dot on, `last` the one of the newest step.
export type Track = { color: string; beats: number[]; off?: [number, number][]; then?: [number, string]; last?: string }
const PITCH = 10, TOP = 6
const colorOf = (t: Track, i: number) => (t.last && Math.abs(i - t.beats[t.beats.length - 1]) <= 1 ? t.last : t.then && i >= t.then[0] ? t.then[1] : t.color)
/// How high a picture of so many lines is, and where line k of it lies, as parts of the whole.
export const placeOf = (k: number, lines: number, row: number) => (TOP + k * row) / (TOP * 2 + 17 + (lines - 1) * row)

const dark = (t: Track, i: number) => !!t.off?.some(([from, to]) => i >= from && i < to)
/// Where dot i stands and how bright it is, when the line has come as far as `head`.
const dot = (t: Track, i: number, head: number) => ({
  dip: Math.max(0, ...t.beats.map((b) => Math.max(0, 1 - Math.abs(i - b) / 2) * inOut(clamp((head - b) / 3), 2))) * 1.7 * PITCH,
  light: i <= head && !dark(t, i) ? 1 : 0.16,
})

export function Timeline({ tracks, count = 64, seconds = 3.6, row = 34, className }: { tracks: Track[]; count?: number; seconds?: number; row?: number; className?: string }) {
  const svg = useRef<SVGSVGElement>(null)
  usePlay(svg, seconds, (part) => {
    const head = part * (count + 3)
    const all = svg.current?.querySelectorAll("circle")
    tracks.forEach((t, k) => {
      for (let i = 0; i < count; i++) {
        const c = all?.[k * count + i], d = dot(t, i, head)
        c?.setAttribute("cy", String(TOP + k * row + d.dip)); c?.setAttribute("opacity", String(d.light))
      }
    })
  })
  return (
    <svg ref={svg} viewBox={`0 0 ${count * PITCH} ${TOP * 2 + 17 + (tracks.length - 1) * row}`} className={cn("block h-auto w-full", className)} aria-hidden="true">
      {tracks.map((t, k) => Array.from({ length: count }, (_, i) => {
        const d = dot(t, i, count + 3)
        return <circle key={`${k}-${i}`} cx={PITCH / 2 + i * PITCH} cy={TOP + k * row + d.dip} r={3.3} opacity={d.light} fill={colorOf(t, i)} />
      }))}
    </svg>
  )
}
