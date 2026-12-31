// Copy, search, recordings, and the section you are in. Everything else works without this file.
const $ = (q, from = document) => from.querySelector(q), $$ = (q, from = document) => [...from.querySelectorAll(q)]
const text = (e) => e ? e.textContent.trim() : ""

// A link from the time when a part had another name
const arrive = () => { const to = moved[decodeURIComponent(location.hash.slice(1))]; if (to) location.replace("#" + to) }
arrive()
addEventListener("hashchange", arrive)

// Copy
const copies = (into, what) => {
  const b = Object.assign(document.createElement("button"), { type: "button", className: "copy" })
  const say = (word, more = "") => { b.textContent = word; b.setAttribute("aria-label", word + more) }
  say("Copy", " " + what)
  b.onclick = async () => {
    try { await navigator.clipboard.writeText(what); say("Copied") } catch { say("Not copied") }
    setTimeout(() => say("Copy", " " + what), 1500)
  }
  into.append(b)
}
$$(".copies").forEach((b) => copies(b, text($("pre, p, code", b))))
$$("#commands-in-the-terminal td:first-child").forEach((c) => copies(c, text($("code", c)).replace(/ ?[[<].*/, "")))

// What a link leads to may be folded away. Not every browser opens it by itself.
const reveal = () => {
  const to = document.getElementById(decodeURIComponent(location.hash.slice(1))), more = to?.closest("details")
  if (more && !more.open) { more.open = true; to.scrollIntoView() }
}
reveal()
addEventListener("hashchange", reveal)

// Search
const box = $("dialog"), input = $("#find"), hits = $("#hits")
const things = $$("#guide section :is(h2, h3, tbody tr, li, p, .copies, summary, figure)").filter((e) => !e.matches(".copies p")).map((e) => {
  const section = text($("h2", e.closest("section")))
  if (e.matches("tr")) return { id: e.id, name: text(e.cells[0].firstElementChild || e.cells[0]), all: text(e.cells[0]), about: text(e.cells[1]), section }
  if (e.matches("h2, h3")) {
    let p = e.nextElementSibling
    while (p && !p.matches("p, h2, h3")) p = p.nextElementSibling
    return { id: e.id || e.parentElement.id, name: text(e), about: p?.matches("p") ? text(p) : "", section: e.matches("h2") ? "" : section, head: true }
  }
  const at = e.matches("li, summary") ? e.parentElement : e
  let h = at.closest("section > *")
  while (h && !h.matches("h2, h3")) h = h.previousElementSibling
  return { id: at.id, name: text(h), about: (e.matches("figure") ? $("img", e).alt : text($("pre, p", e) || e)).replace(/\s+/g, " "), section, part: true }
})
let at = 0
const rank = (t, words) => {
  const name = (t.all || t.name).toLowerCase(), all = name + " " + t.about.toLowerCase()
  if (!words.every((w) => all.includes(w))) return 0
  if (t.part) return 1
  const plain = name.replace(/^(\/|vitals )/, ""), whole = words.join(" ")
  return (name === whole || plain === whole ? 9 : name.startsWith(whole) || plain.startsWith(whole) ? 7 : words.every((w) => name.includes(w)) ? 5 : 3) + (t.head ? 0 : /^(\/|vitals )/.test(name) ? 1 : .5)
}
const show = () => {
  const words = input.value.toLowerCase().split(/\s+/).filter(Boolean)
  const best = !words.length ? [] : things.map((t) => [rank(t, words), t]).filter(([n]) => n).sort((a, b) => b[0] - a[0])
  // One paragraph for each place is enough.
  const seen = new Set(), found = best.map(([, t]) => t).filter((t) => !seen.has(t.id) && seen.add(t.id)).slice(0, 9)
  at = found.length ? (at + found.length) % found.length : 0
  hits.replaceChildren(...found.map((t, i) => {
    const row = Object.assign(document.createElement("li"), { id: "hit-" + i, role: "option" }), a = Object.assign(document.createElement("a"), { href: "#" + t.id, tabIndex: -1 })
    const from = t.part ? Math.max(0, t.about.toLowerCase().indexOf(words[0]) - 30) : 0
    a.append(...[t.name, (from ? "…" : "") + t.about.slice(from), t.section].map((s) => Object.assign(document.createElement("span"), { textContent: s })))
    a.onclick = () => { box.close(); if (a.hash === location.hash) reveal() }
    row.setAttribute("aria-selected", i === at)
    row.append(a)
    return row
  }))
  $("#none").textContent = words.length && !found.length ? "Nothing fits. Try one word, such as model or undo" : ""
  input.setAttribute("aria-expanded", !!found.length)
  if (found.length) input.setAttribute("aria-activedescendant", "hit-" + at); else input.removeAttribute("aria-activedescendant")
}
const open = () => { input.value = ""; at = 0; show(); box.showModal(); input.focus() }
input.oninput = () => { at = 0; show() }
input.onkeydown = (e) => {
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); at += e.key === "ArrowDown" ? 1 : -1; show() }
  if (e.key === "Enter") { e.preventDefault(); $("[aria-selected=true] a", hits)?.click() }
}
addEventListener("keydown", (e) => {
  if (e.key !== "/" || box.open || e.metaKey || e.ctrlKey || e.altKey) return
  e.preventDefault()
  open()
})
$$(".find").forEach((b) => { b.hidden = false; b.onclick = open })

// Recordings. One plays while it can be seen. Before that, and for whoever wants less movement, its still picture stands there
const less = matchMedia("(prefers-reduced-motion: reduce)")
let calm = less.matches
const films = $$(".film").map((figure) => {
  const img = $("img", figure), source = $("source", figure), button = Object.assign(document.createElement("button"), { type: "button", className: "stop" })
  const film = { figure, plays: false, async play(on) {
    film.plays = on
    button.setAttribute("aria-label", on ? "Stop the recordings" : "Play this recording")
    button.innerHTML = `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="${on ? "M4 3h3v10H4zM9 3h3v10H9z" : "M5 3l8 5-8 5z"}"/></svg>`
    if (on) {
      const whole = new Image()
      whole.src = (matchMedia(source.media).matches ? source.srcset : img.src).replace(/png$/, "gif")
      await whole.decode().catch(() => {})
      if (!film.plays) return
    }
    for (const [e, name] of [[source, "srcset"], [img, "src"]]) e[name] = e[name].replace(/\w+$/, on ? "gif" : "png")
  } }
  button.onclick = () => {
    calm = film.plays || less.matches
    if (film.plays) films.forEach((f) => f.play(false)); else film.play(true)
  }
  film.play(false)
  figure.append(button)
  return film
})
const seen = new IntersectionObserver((all) => all.forEach((e) => {
  const film = films.find((f) => f.figure === e.target)
  if (film.plays ? !e.isIntersecting : !calm && e.intersectionRatio >= .4) film.play(!film.plays)
}), { threshold: [0, .4] })
films.forEach((f) => seen.observe(f.figure))

// Where you are
const words = $$("header nav a"), sections = $$("#sections .to")
const mark = (all, one) => all.forEach((a) => a === one ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"))
const here = new IntersectionObserver((all) => all.forEach((e) => {
  if (!e.isIntersecting) return
  const to = (a) => a.hash === "#" + e.target.id
  mark(sections, sections.find(to))
  mark(words, words.find(to) || words.find((a) => a.hash === "#guide"))
}), { rootMargin: "-25% 0px -74% 0px" })
$$("#guide section").forEach((s) => here.observe(s))
