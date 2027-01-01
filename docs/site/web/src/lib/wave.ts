/// The small heartbeat that runs while an agent works, dot for dot as tui/sign.blood works it out: a point draws it from left to right, what it drew
/// fades behind it, and right before it a gap is empty. How it gets onto the page is in parts/app.tsx.
export const ROLL = 1150, FRAME = 70
/// The dots of each column, as rows from the top. The flat line is row 2. Few cells have the spike and what is beside it.
const BEAT = [[2], [2], [1], [1], [2], [2], [3], [0, 1, 2], [1, 2, 3], [2, 3], [2], [2], [1], [1], [2], [2]]

/// How bright each dot is, `at` being the part of the time for one round. Two columns are one cell of the terminal, with 4 rows from the top.
export function wave(at: number, cells = 4): number[] {
  const n = cells * 2, point = n - 1 + Math.floor(at * n), first = (BEAT.length - n) / 2
  const columns = Array.from({ length: n }, (_, x) => {
    const age = (point - x) % n
    return age >= n - cells / 4 ? { rows: [] as number[], light: 0 } : { rows: BEAT[first + x], light: (255 - Math.floor((160 * age) / n)) / 255 }
  })
  // A cell has one colour, that of its newer column.
  return columns.flatMap(({ rows }, x) => [0, 1, 2, 3].map((row) => (rows.includes(row) ? +Math.max(columns[x].light, columns[x ^ 1].light).toFixed(2) : 0)))
}
