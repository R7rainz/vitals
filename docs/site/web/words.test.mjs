/// Checks the looks of the app on the front page against config/themes.blood, where they are made, and its small heartbeat against the one in tui/sign_tests.blood.
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"
import { fileURLToPath } from "node:url"
import { runnerImport } from "vite"

const at = (path) => fileURLToPath(new URL(path, import.meta.url))
const { themes } = (await runnerImport(at("src/content.ts"), { configFile: false })).module
const { wave } = (await runnerImport(at("src/lib/wave.ts"), { configFile: false })).module
const made = new Map()
for (const [, inside] of readFileSync(at("../../../config/themes.blood"), "utf8").matchAll(/Theme \{ (name: .*?) \}/g)) {
  const own = Object.fromEntries([...inside.matchAll(/(\w+): "([^"]+)"/g)].map((m) => [m[1], m[2]]))
  made.set(own.name, { ...(inside.includes("..mint") && made.get("mint")), ...own })
}

test("the looks on the page are those of the app", () => {
  for (const shown of themes.all) for (const [part, color] of Object.entries(shown)) assert.equal(color, made.get(shown.name)?.[part], `${shown.name}: ${part}`)
  assert.equal(made.size, 15, "the title says fifteen")
  assert.match(themes.title, /^Fifteen looks/)
  for (const name of themes.text.match(/also (.*?)\. /)[1].split(/, | and /)) assert.ok(made.has(name), `there is no ${name}`)
})

test("the small heartbeat is that of the app", () => {
  const BITS = [[0x01, 0x02, 0x04, 0x40], [0x08, 0x10, 0x20, 0x80]]
  const text = (dots) => Array.from({ length: dots.length / 8 }, (_, c) => String.fromCharCode(dots.slice(c * 8, c * 8 + 8).reduce((cell, light, i) => (light ? cell | BITS[i >> 2][i % 4] : cell), 0x2800))).join("")
  assert.equal(text(wave(0, 8)), "⠀⠒⠤⡸⣦⠤⠒⠤")
  assert.equal(text(wave(0.5, 8)), "⠤⠒⠤⡸⠀⠤⠒⠤")
})
