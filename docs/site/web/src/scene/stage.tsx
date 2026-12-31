/// The box of the whole page with the canvas behind it, and the boxes on the page that the stops were drawn for.
import type { ReactNode } from "react"
import type { StopName } from "./stops"
import type { Scene } from "./useSpace"

export const Stage = ({ scene, children }: { scene: Scene; children: ReactNode }) => (
  <div ref={scene.box} className="stage">
    <canvas ref={scene.canvas} className="light" data-ready={scene.ready} aria-hidden="true" />
    {children}
  </div>
)
/// The end shows the same V as the start.
const PICTURE: Partial<Record<StopName, StopName>> = { end: "signal" }
/// Holds the still picture of the same view, and what hangs there in space. A picture further down loads only for somebody who gets no light.
export const Slot = ({ scene, stops, children }: { scene: Scene; stops: StopName[]; children?: ReactNode }) => (
  <div ref={scene.slot(...stops)} className="slot" data-stop={stops[stops.length - 1]}>
    {stops.map((name) => (name === "signal" || name === "team" || scene.still || scene.failed) && (
      <picture key={name}><source media="(min-width: 1100px)" srcSet={`${PICTURE[name] ?? name}-wide.webp`} /><img src={`${PICTURE[name] ?? name}-phone.webp`} alt="" loading={name === "team" ? undefined : "lazy"} className="still" data-of={name} data-gone={scene.ready} /></picture>
    ))}
    {/* As large as the drawing, and scaled to the box by the styles. */}
    {children && <div className="hung">{children}</div>}
  </div>
)
