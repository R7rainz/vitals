"use strict";
/// Turns an agent's record or answer into something pleasant to read. Answers use Markdown, so the common marks
/// become real elements. Built from elements and text only: agent text is untrusted and is never parsed as HTML.

/** After this long without any sign of life, a working agent says so. */
const SILENT_MS = 60_000;
/** Longer texts start folded. */
const LONG_TEXT = 1200;

function isBusy(a) {
  return a.state === "working" || a.state === "queued";
}

function helpersOf(id) {
  return [...agents.values()].filter((a) => a.parent === id);
}

/** What the agent is doing, in one sentence. */
function sentence(a) {
  if (a.state === "needs_you") return `Asks you: ${a.doing}`;
  if (a.state === "failed") return `Failed: ${a.doing}`;
  if (a.state === "stopped") return a.doing || "Stopped";
  if (a.state === "queued") return "Waiting for a free slot";
  if (a.state === "working") {
    const silent = Date.now() - a.updated;
    return (a.writing ? "Writing an answer" : a.doing || "Working") + (silent > SILENT_MS ? ` (no news for ${span(silent)})` : "");
  }
  const helpers = helpersOf(a.id).filter((h) => h.asked_by === a.id);
  const busy = helpers.filter(isBusy).length;
  if (busy) return `Waiting for ${busy} of ${plural(helpers.length, "helper")}`;
  return a.turns ? "Finished" : "Ready for a task";
}

/** How long the turn has taken, or how long ago the last one ended. */
function timeOf(a) {
  return isBusy(a) ? span(Date.now() - a.turn_started) : ago(a.updated || a.created);
}

function nameOf(id) {
  return agents.get(id)?.name ?? "a deleted agent";
}

/** Who sent a prompt or message. `why` is `you`, `helpers` or an agent id. */
function sender(why) {
  if (!why || why === "you") return "You";
  return why === "helpers" ? "Its helpers" : nameOf(why);
}

/** The start of `text` on one line. */
function firstWords(text, max) {
  const line = text.slice(0, max * 4).replace(/[\s#*`>|]+/g, " ").trim();
  return line.length > max ? `${line.slice(0, max - 1).trimEnd()}…` : line;
}

/** Formatted text, folded behind a button when it is long. */
function longText(text) {
  const box = el("div", { className: "text" });
  if (text.length <= LONG_TEXT) {
    box.append(formatted(text));
    return box;
  }
  const start = text.slice(0, LONG_TEXT / 2);
  const cut = Math.max(start.lastIndexOf("\n"), start.lastIndexOf(" "), 200);
  const more = el("button", { type: "button", className: "quiet" }, "Show all of it");
  more.addEventListener("click", () => box.replaceChildren(formatted(text)));
  box.append(formatted(`${start.slice(0, cut)} …`), more);
  return box;
}

const HEADING = /^#{1,6}\s+(.*)$/;
const ITEM = /^(\s*)(?:[-*+]|(\d{1,4})[.)])\s+(.*)$/;
const FENCE = /^\s*```/;
const ROW = /^\s*\|.*\|\s*$/;
const RULE = /^\s*(?:-{3,}|\*{3,})\s*$/;

/** Markdown to elements: headings, lists, tables, code blocks, quotes, bold, code and web links. */
function formatted(text) {
  const out = document.createDocumentFragment();
  const lines = text.split("\n");
  /** Takes the following lines while they match, and moves past them. */
  const run = (i, test) => {
    let end = i;
    while (end < lines.length && test(lines[end])) end++;
    return end;
  };
  for (let i = 0; i < lines.length; ) {
    const line = lines[i];
    let end = i + 1;
    if (!line.trim()) {
      i++;
      continue;
    }
    const heading = HEADING.exec(line);
    if (FENCE.test(line)) {
      end = run(i + 1, (l) => !FENCE.test(l));
      out.append(el("pre", {}, lines.slice(i + 1, end).join("\n")));
      end++;
    } else if (heading) {
      out.append(el("h3", {}, ...inline(heading[1])));
    } else if (RULE.test(line)) {
      out.append(el("hr"));
    } else if (ROW.test(line)) {
      end = run(i, (l) => ROW.test(l));
      out.append(table(lines.slice(i, end)));
    } else if (ITEM.test(line)) {
      end = run(i, (l) => ITEM.test(l) || /^\s+\S/.test(l));
      out.append(list(lines.slice(i, end)));
    } else if (line.startsWith(">")) {
      end = run(i, (l) => l.startsWith(">"));
      out.append(el("blockquote", {}, ...inline(lines.slice(i, end).map((l) => l.replace(/^>\s?/, "")).join("\n"))));
    } else {
      end = run(i + 1, (l) => l.trim() && ![HEADING, ITEM, FENCE, ROW, RULE].some((r) => r.test(l)) && !l.startsWith(">"));
      out.append(el("p", {}, ...inline(lines.slice(i, end).join("\n"))));
    }
    i = end;
  }
  return out;
}

/** One flat list. Deeper items are only indented, which is all a reader needs. */
function list(lines) {
  const first = ITEM.exec(lines[0]);
  const box = el(first[2] ? "ol" : "ul", {});
  if (first[2]) box.start = Number(first[2]);
  for (const line of lines) {
    const item = ITEM.exec(line);
    if (!item) {
      box.lastChild.append(" ", ...inline(line.trim()));
      continue;
    }
    const deep = item[1].replace(/\t/g, "  ").length > first[1].length + 1;
    box.append(el("li", { className: deep ? "deep" : "" }, ...inline(item[3])));
  }
  return box;
}

function table(lines) {
  const cells = (line) => line.trim().slice(1, -1).split("|").map((c) => c.trim());
  const rows = lines.filter((l) => !/^[\s|:-]+$/.test(l));
  const body = rows.map((line, i) => el("tr", {}, ...cells(line).map((c) => el(i ? "td" : "th", {}, ...inline(c)))));
  return el("div", { className: "wide" }, el("table", {}, ...body));
}

// The lengths are limited so that hostile text cannot make the search slow.
const MARKS = /(`[^`\n]{1,500}`|\*\*[^*\n]{1,500}\*\*|\[[^\]\n]{1,300}\]\(https?:\/\/[^\s)]{1,2000}\)|https?:\/\/[^\s<>()[\]"'`]{1,2000})/;

function inline(text) {
  return text.split(MARKS).map((part, i) => {
    if (i % 2 === 0) return part;
    if (part.startsWith("`")) return el("code", {}, part.slice(1, -1));
    if (part.startsWith("**")) return el("strong", {}, part.slice(2, -2));
    const named = /^\[(.*)\]\((.*)\)$/.exec(part);
    if (named) return link(named[1], named[2]);
    const url = part.replace(/[.,;:!?]+$/, "");
    return el("span", {}, link(url, url), part.slice(url.length));
  });
}

/** Only ever called with http and https addresses. The real address shows on hover. */
function link(text, url) {
  return el("a", { href: url, title: url, target: "_blank", rel: "noopener noreferrer" }, text);
}
