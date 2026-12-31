/// The whole page, in its order.
import { Early, Foot, Start } from "./sections/End"
import { Old, On, Yours } from "./sections/Goes"
import { Opening } from "./sections/Opening"
import { Split } from "./sections/Split"
import { Film, Modes, Proof } from "./sections/Work"

export default function Page() {
  return (
    <>
      <main>
        <Opening />
        <div className="pt-20 md:pt-28"><Split /></div>
        <div className="grid grid-cols-1 gap-28 px-(--edge) pt-28 md:gap-36 md:pt-36"><Film /><Proof /><Modes /><On /><Old /><Yours /><Early /><Start /></div>
      </main>
      <Foot />
    </>
  )
}
