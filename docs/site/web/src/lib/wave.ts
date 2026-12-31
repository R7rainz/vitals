/// The form of the wave that rolls while an agent works, dot for dot as tui/sign.blood works it out: a sine two dots thick, 9 dots from crest to
/// crest. How it gets onto the page is in parts/app.tsx.
export const ROLL = 1150, FRAME = 70

/// How bright each dot is, `at` being the part of the time for one round. Two columns are one cell of the terminal, with 4 rows from the top.
export function wave(at: number, cells = 4): number[] {
  const columns = Array.from({ length: cells * 2 }, (_, x) => {
    const y = 1.5 - 1.5 * Math.sin(2 * Math.PI * (x / 9 - at)), next = y < 1.5 ? y + 0.8 : y - 0.8
    return { rows: [Math.round(y), Math.round(next)], high: 1 - y / 3 }
  })
  // A cell has one colour: the whole accent at the crest, and half of it in the trough.
  return columns.flatMap(({ rows }, x) => [0, 1, 2, 3].map((row) => (rows.includes(row) ? +(0.5 + 0.5 * Math.max(columns[x].high, columns[x ^ 1].high)).toFixed(2) : 0)))
}
