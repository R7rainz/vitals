/// A thing of dark glass that stands in space: a front that is normal HTML, with the edges that make it thick. Which edges can be seen depends on
/// where the camera stands, so all of them are there and the page hides those that look away. Its place is in the HTML already, for a wide and a
/// narrow window, so it stands right before any script runs.
import type { CSSProperties, ReactNode, Ref } from "react"
import { lens, plate, type V3 } from "@/space/lens"
import { EDGE, type Hung } from "@/space/space"
import { corner, DRAWN, STOP, type Drawn, type Plate, type StopName } from "./stops"
import type { Scene } from "./useSpace"

type Piece = { at: V3; lies?: readonly [V3, V3]; w: number; h: number }
const BACK: V3 = [0, 0, -1], DOWN: V3 = [0, -1, 0], RIGHT: V3 = [1, 0, 0], ROUND = 7
function pieces(d: Drawn, p: Plate): Record<"back" | "left" | "right" | "top" | "front", Piece> {
  const [x, y, z] = corner(d, p), { w, h } = p, thick = d.thick, r = ROUND
  return {
    back: { at: [x, y, z - thick], w, h },
    left: { at: [x, y - r, z], lies: [BACK, DOWN], w: thick, h: h - r * 2 },
    right: { at: [x + w, y - r, z], lies: [BACK, DOWN], w: thick, h: h - r * 2 },
    top: { at: [x + r, y, z], lies: [RIGHT, BACK], w: w - r * 2, h: thick },
    front: { at: [x, y, z], w, h },
  }
}
const stands = (d: Drawn, p: Piece) => plate(lens(d.view, d.place[0], d.place[1], 1), p.at, p.lies?.[0], p.lies?.[1], p.lies && EDGE)
/// Where a flat piece stands, for the styles of index.css.
export const placed = (stop: StopName, wide: Piece, narrow: Piece) => ({
  "--at-wide": stands(DRAWN.wide[stop], wide), "--at-narrow": stands(DRAWN.narrow[stop], narrow), "--w-wide": wide.w + "px", "--w-narrow": narrow.w + "px", "--h-wide": wide.h + "px", "--h-narrow": narrow.h + "px",
}) as CSSProperties

type Props = { scene: Scene; stop: StopName; k: number; order?: number; grows?: Hung["grows"]; name: string; className: string; children: ReactNode; [data: `data-${string}`]: unknown }
export function Slab({ scene, stop, k, order, grows, name, className, children, ...rest }: Props) {
  const of = (d: Drawn) => pieces(d, d.plates.find((p) => p.k === k)!), wide = of(DRAWN.wide[stop]), narrow = of(DRAWN.narrow[stop]), now = scene.wide ? wide : narrow
  const hang = (side: keyof typeof wide) => ({ ref: scene.hang({ stop: STOP[stop], at: now[side].at, lies: now[side].lies, order, grows }) as Ref<HTMLDivElement>, style: placed(stop, wide[side], narrow[side]), ...rest })
  return (
    <>
      {(["back", "left", "right", "top"] as const).map((side) => <div key={side} {...hang(side)} className={"edge " + side} aria-hidden="true" />)}
      <article {...hang("front")} className={className} aria-label={name}>{children}</article>
    </>
  )
}
