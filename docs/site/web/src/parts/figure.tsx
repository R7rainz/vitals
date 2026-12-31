/// A small drawing of round beads along lines. It stands still.
const PITCH = 10
export type Path = { way: [number, number][]; /** A helper, not the one the figure is about. */ soft?: boolean; /** What you do. */ you?: boolean; /** Where a step dips, along the line. */ beats?: number[] }

function beads({ way, beats = [] }: Path) {
  const out: [number, number][] = []
  let run = 0, next = PITCH / 2
  for (let j = 1; j < way.length; j++) {
    const [[x, y], [X, Y]] = [way[j - 1], way[j]], long = Math.hypot(X - x, Y - y)
    for (; next <= run + long; next += PITCH) { const t = (next - run) / long, dip = Math.max(0, ...beats.map((b) => 1 - Math.abs(next - b) / 20)) * 17; out.push([x + (X - x) * t, y + (Y - y) * t + dip]) }
    run += long
  }
  return out
}
export const Figure = ({ paths, wide = 400, tall = 112 }: { paths: Path[]; wide?: number; tall?: number }) => (
  <svg viewBox={`0 0 ${wide} ${tall}`} className="figure" aria-hidden="true">
    {paths.map((p, i) => beads(p).map(([x, y], k) => <circle key={`${i}-${k}`} cx={x.toFixed(1)} cy={y.toFixed(1)} r="3.3" className={p.you ? "is-you" : p.soft ? "is-soft" : undefined} />))}
  </svg>
)
