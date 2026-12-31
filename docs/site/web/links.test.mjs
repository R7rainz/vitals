/// Checks the finished pages in ../public, after `npm run build`: no link, picture or font leads nowhere, nothing comes from another server, and
/// every link into the guide from the time when it was the front page still arrives. It runs the real scripts of both pages.
import assert from "node:assert/strict"
import { existsSync, readFileSync } from "node:fs"
import { test } from "node:test"
import { runInNewContext } from "node:vm"

const at = (path) => new URL(path, new URL("../public/", import.meta.url))
const pages = Object.fromEntries(["index.html", "guide/index.html"].map((p) => [p, readFileSync(at(p), "utf8")]))
const ids = (html) => new Set([...html.matchAll(/\bid="([^"]+)"/g)].map((m) => m[1]))

/// Where a page sends a visitor who comes with this hash.
function sent(script, hash) {
  let to = ""
  runInNewContext(script, { location: { hash, replace: (url) => (to = url) }, addEventListener() {} })
  return to
}

test("every old link arrives in the guide", () => {
  const front = pages["index.html"].match(/<script>([^]*?)<\/script>/)[1]
  // The part of the guide's script that handles old links stands before the rest, which needs a browser.
  const guide = pages["guide/index.html"].match(/<script>(const moved[^]*?)\/\/ Copy\n/)[1].replace(/^const \$ .*$/m, "")
  const there = ids(pages["guide/index.html"]), old = readFileSync(new URL("../old-links.txt", import.meta.url), "utf8").trim().split("\n").map((line) => line.split(" ")[0])
  assert.ok(old.length > 400)
  for (const name of old) {
    assert.equal(sent(front, "#" + name), "guide/#" + name)
    const place = (sent(guide, "#" + name) || "#" + name).slice(1)
    assert.ok(there.has(place), `#${name} leads to #${place}, which is not in the guide`)
  }
  assert.equal(sent(front, ""), "")
})

test("every link and file is there", () => {
  for (const [page, html] of Object.entries(pages)) {
    const css = [...html.matchAll(/<link rel="stylesheet"[^>]*href="([^"]+)"/g)].map((m) => m[1])
    const sources = [...html.matchAll(/<(?!a\b)[^>]*?\s(?:src|srcset|href)="([^"]+)"/gi)].map((m) => m[1])
    const inside = css.flatMap((file) => [...readFileSync(at(file), "utf8").matchAll(/url\(["']?([^"')]+)/g)].map((m) => new URL(m[1], at(file)).href))
    // The styles of both pages stand in the page itself.
    inside.push(...[...html.matchAll(/<style>([^]*?)<\/style>/g)].flatMap((s) => [...s[1].matchAll(/url\(["']?([^"')]+)/g)].map((m) => m[1])))
    for (const url of [...sources, ...inside]) assert.match(url, /^(data:|file:|\.|[\w-]+[\w/.-]*$)/, `${page} loads ${url} from elsewhere`)
    const links = [...html.matchAll(/<a\b[^>]*\shref="([^"]+)"/g)].map((m) => m[1])
    for (const url of [...sources, ...inside, ...links]) {
      if (/^(https:|data:)/.test(url) || url === "#") continue
      const to = new URL(url, at(page)), hash = decodeURIComponent(to.hash.slice(1))
      to.hash = ""
      const file = to.pathname.endsWith("/") ? new URL("index.html", to) : to
      assert.ok(existsSync(file), `${page} leads to ${url}, which is not there`)
      if (hash) assert.ok(ids(readFileSync(file, "utf8")).has(hash), `${page} leads to ${url}, but there is no such part`)
    }
  }
})

test("a posted link has words and a picture", () => {
  const tag = (name) => pages["index.html"].match(new RegExp(`<meta (?:property|name)="${name}" content="([^"]+)"`))?.[1]
  for (const name of ["og:title", "og:description", "og:image:alt", "twitter:card"]) assert.ok(tag(name), name)
  const png = readFileSync(at(tag("og:image").replace(tag("og:url"), "")))
  assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [+tag("og:image:width"), +tag("og:image:height")])
})

test("the words are in the front page without JavaScript", () => {
  const text = pages["index.html"].replace(/<script[^]*?<\/script>/g, "").replace(/<[^>]+>/g, "")
  for (const words of ["Keep a pulse", "Two old tests expect", "Vitals is early", "Whose work this is", "made with the help of AI agents", "Your old chats come along", "curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh"]) assert.ok(text.includes(words), words)
})
