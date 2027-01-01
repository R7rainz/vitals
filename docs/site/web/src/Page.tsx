/// The whole page, in its order. One scene of light lies behind it.
import { useRef } from "react"
import { Early, Foot, Start } from "./sections/End"
import { Film } from "./sections/Film"
import { Old, On, Yours } from "./sections/Goes"
import { Hero } from "./sections/Hero"
import { Split } from "./sections/Split"
import { Modes, Proof } from "./sections/Work"
import { Stage } from "./scene/stage"
import { useSpace } from "./scene/useSpace"

export default function Page() {
  // The recording moves the same strings as the first screen, and gives them back when the visitor returns.
  const scene = useSpace(), back = useRef(() => {})
  return (
    <Stage scene={scene}>
      <main>
        <Hero scene={scene} back={back} />
        <Film scene={scene} back={back} />
        <div className="sections"><Split /></div>
        <Proof scene={scene} />
        <div className="sections"><Modes /><On /><Old /><Yours /><Early /></div>
        <Start scene={scene} />
      </main>
      <Foot />
    </Stage>
  )
}
