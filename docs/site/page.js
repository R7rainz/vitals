// Copy, search, and the section you are in. Everything else works without this file.
const $ = (q, from = document) => from.querySelector(q), $$ = (q, from = document) => [...from.querySelectorAll(q)]
const text = (e) => e ? e.textContent.trim() : ""

// Copy
const copies = (into, what) => {
  const b = Object.assign(document.createElement("button"), { type: "button", className: "copy", textContent: "copy" })
  b.setAttribute("aria-label", "Copy " + what)
  b.onclick = async () => {
    try { await navigator.clipboard.writeText(what); b.textContent = "copied" } catch { b.textContent = "not copied" }
    setTimeout(() => b.textContent = "copy", 1500)
  }
  into.append(b)
}
$$(".band:not(.scene)").forEach((b) => copies(b, text($("pre, p", b))))
$$("#commands-in-the-terminal td:first-child").forEach((c) => copies(c, text($("code", c)).replace(/ ?[[<].*/, "")))

// Search
const box = $("search"), input = $("#find"), hits = $("#hits")
const things = $$("main h2, main h3, main tbody tr, main section > p, main li, main .band").map((e) => {
  const section = text($("h2", e.closest("section")))
  if (e.matches("tr")) return { id: e.id, name: text(e.cells[0].firstElementChild || e.cells[0]), all: text(e.cells[0]), about: text(e.cells[1]), section }
  if (e.matches("h2, h3")) return { id: e.id || e.parentElement.id, name: text(e), about: e.nextElementSibling.matches("p") ? text(e.nextElementSibling) : "", section: e.matches("h2") ? "" : section, head: true }
  let h = e.matches("li") ? e.parentElement : e
  const id = h.id
  while (h && !h.matches("h2, h3")) h = h.previousElementSibling
  return { id, name: text(h), about: text($("pre, p", e) || e).replace(/\s+/g, " "), section, part: true }
})
let at = 0, found = []
const rank = (t, words) => {
  const name = (t.all || t.name).toLowerCase(), all = name + " " + t.about.toLowerCase()
  if (!words.every((w) => all.includes(w))) return 0
  if (t.part) return 1
  const plain = name.replace(/^(\/|vitals )/, ""), whole = words.join(" ")
  return (name === whole || plain === whole ? 9 : name.startsWith(whole) || plain.startsWith(whole) ? 7 : words.every((w) => name.includes(w)) ? 5 : 3) + (t.head ? 0 : /^(\/|vitals )/.test(name) ? 1 : .5)
}
const lit = (to, words) => {
  const span = document.createElement("span")
  let rest = to
  while (rest) {
    const places = words.map((w) => [rest.toLowerCase().indexOf(w), w.length]).filter(([i]) => i >= 0).sort((a, b) => a[0] - b[0])
    if (!places.length) break
    const [i, n] = places[0]
    span.append(rest.slice(0, i), Object.assign(document.createElement("mark"), { textContent: rest.slice(i, i + n) }))
    rest = rest.slice(i + n)
  }
  span.append(rest)
  return span
}
const show = () => {
  const words = input.value.toLowerCase().split(/\s+/).filter(Boolean)
  const best = !words.length ? [] : things.map((t) => [rank(t, words), t]).filter(([n]) => n).sort((a, b) => b[0] - a[0])
  // One paragraph for each place is enough.
  const seen = new Set()
  found = best.map(([, t]) => t).filter((t) => !seen.has(t.id) && seen.add(t.id)).slice(0, 9)
  at = Math.min(at, Math.max(found.length - 1, 0))
  hits.replaceChildren(...found.map((t, i) => {
    const a = Object.assign(document.createElement("a"), { href: "#" + t.id, tabIndex: -1 })
    const from = Math.max(0, t.about.toLowerCase().indexOf(words[0]) - 30)
    a.append(lit(t.name, words), lit((t.part && from ? "…" : "") + t.about.slice(t.part ? from : 0), words), Object.assign(document.createElement("span"), { textContent: t.section }))
    a.onclick = () => close()
    const row = Object.assign(document.createElement("li"), { id: "hit-" + i, role: "option" })
    row.setAttribute("aria-selected", i === at)
    row.append(a)
    return row
  }))
  if (words.length && !found.length) hits.append(Object.assign(document.createElement("li"), { textContent: "Nothing fits. Try one word, such as model or undo", className: "none" }))
  input.setAttribute("aria-expanded", !!words.length)
  if (found.length) input.setAttribute("aria-activedescendant", "hit-" + at); else input.removeAttribute("aria-activedescendant")
}
const close = () => { input.value = ""; at = 0; show(); input.blur() }
input.oninput = () => { at = 0; show() }
input.onkeydown = (e) => {
  if (e.key === "Escape") { e.preventDefault(); close() }
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (found.length) { at = (at + (e.key === "ArrowDown" ? 1 : -1) + found.length) % found.length; show() } }
  if (e.key === "Enter" && found[at]) { e.preventDefault(); const to = found[at].id; close(); location.hash = ""; location.hash = to }
}
addEventListener("keydown", (e) => {
  if (e.target === input || e.metaKey || e.ctrlKey || e.altKey) return
  if (e.key === "/") { e.preventDefault(); input.focus() }
})
box.hidden = false

// Where you are, and the first example at work once it is seen
const links = new Map($$("nav a.to").map((a) => [a.hash.slice(1), a]))
const here = new IntersectionObserver((all) => all.forEach((e) => {
  if (!e.isIntersecting) return
  links.forEach((a, id) => id === e.target.id ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"))
}), { rootMargin: "-25% 0px -74% 0px" })
$$("main > section").forEach((s) => here.observe(s))
const first = $(".scene")
if (first && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  first.classList.add("waits")
  new IntersectionObserver((all, me) => { if (all[0].isIntersecting) { first.classList.replace("waits", "plays"); me.disconnect() } }, { threshold: .6 }).observe(first)
}
