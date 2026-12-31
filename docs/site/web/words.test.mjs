/// Checks what the front page says about the looks of the app against config/themes.blood, where they are made.
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"
import { fileURLToPath } from "node:url"
import { runnerImport } from "vite"

const at = (path) => fileURLToPath(new URL(path, import.meta.url))
const { themes } = (await runnerImport(at("src/content.ts"), { configFile: false })).module
const made = new Map()
for (const [, inside] of readFileSync(at("../../../config/themes.blood"), "utf8").matchAll(/Theme \{ (name: .*?) \}/g)) {
  const own = Object.fromEntries([...inside.matchAll(/(\w+): "([^"]+)"/g)].map((m) => [m[1], m[2]]))
  made.set(own.name, { ...(inside.includes("..mint") && made.get("mint")), ...own })
}

test("the looks on the page are those of the app", () => {
  for (const shown of themes.all) for (const [part, color] of Object.entries(shown)) assert.equal(color, made.get(shown.name)?.[part], `${shown.name}: ${part}`)
  assert.equal(made.size, 14, "the title says fourteen")
  assert.match(themes.title, /^Fourteen looks/)
  for (const name of themes.text.match(/also (.*?)\. /)[1].split(/, | and /)) assert.ok(made.has(name), `there is no ${name}`)
})
