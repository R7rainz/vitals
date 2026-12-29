"use strict";
/// Builds one agent's timeline from its events: what was asked, the steps, the answers, how each turn ended.
/// Steps in a row share one block that shows the latest few, so a long turn stays readable and light.

const STEPS_SHOWN = 6;

/** A timeline being built inside `box`. Feed it events in order with `tell`. */
function newStory(box) {
  return { box, group: null, waiting: [], asked: 0, tokens: 0, cost: 0, asks: false, live: null };
}

function tell(story, e) {
  if (e.kind === "delta") return tellPiece(story, e);
  if (["limit", "session"].includes(e.kind)) return;
  if (e.kind === "tool" || e.kind === "think") return addStep(story, e);
  if (e.kind === "result") return endStep(story, e);
  if (e.kind === "usage") {
    story.tokens += e.tokens_in + e.tokens_out;
    story.cost += e.cost_micros;
    return;
  }
  story.live?.remove();
  story.live = null;
  if (e.kind === "say" && !e.text?.trim()) return;
  story.group = null;
  story.box.append(block(story, e));
}

function block(story, e) {
  const text = e.text ?? "";
  const made = (className, ...inside) => el("li", { className }, ...inside);
  const head = (title) => el("p", { className: "who" }, title, el("time", {}, clock(e.ts)));
  switch (e.kind) {
    case "user":
      Object.assign(story, { asked: e.ts, tokens: 0, cost: 0, asks: false });
      return made("said asked", head(e.why === "helpers" ? "Its helpers reported back" : `${sender(e.why)} asked`), longText(text));
    case "message":
      return made("said asked", head(`${sender(e.why)} wrote`), longText(text));
    case "say":
      return made("said answer", longText(text));
    case "need":
      story.asks = true;
      return made("said question", head("It asks you"), longText(text));
    case "copy":
      return made("note", `Works in its own copy of the project, on branch ${text}`);
    case "done":
      return ending(story, e, "ended", story.asks ? "Waits for your answer" : "Finished");
    case "stopped":
      return ending(story, e, "ended", text || "Stopped");
    case "error":
      return ending(story, e, "ended failed", `Failed: ${text}`);
    default:
      return made(e.ok ? "note" : "note warn", text);
  }
}

/** The line under a turn: how it ended, how long it took and what it used. */
function ending(story, e, className, text) {
  for (const step of story.waiting) if (step.row) step.row.dataset.state = "unknown";
  story.waiting = [];
  const facts = [
    clock(e.ts),
    story.asked && `took ${span(e.ts - story.asked)}`,
    story.tokens && `${short(story.tokens)} tokens`,
    money(story.cost) && `about ${money(story.cost)}`,
  ].filter(Boolean).join(", ");
  Object.assign(story, { asked: 0, tokens: 0, cost: 0 });
  return el("li", { className }, el("span", {}, text), " ", el("span", { className: "facts" }, facts));
}

/** Adds to the answer being written. It is plain text until the full answer replaces it. */
function tellPiece(story, e) {
  if (!story.live) {
    story.live = el("li", { className: "said answer live" }, document.createTextNode(""));
    story.box.append(story.live);
  }
  story.live.firstChild.appendData(e.text ?? "");
}

function addStep(story, e) {
  if (!story.group) {
    const group = { steps: [], all: false, list: el("ol"), more: el("button", { type: "button", className: "quiet" }) };
    group.more.addEventListener("click", () => {
      group.all = !group.all;
      drawSteps(group);
    });
    story.group = group;
    story.box.append(el("li", { className: "steps" }, group.more, group.list));
  }
  const step = { e, result: null, row: null };
  story.group.steps.push(step);
  if (e.kind === "tool") story.waiting.push(step);
  drawSteps(story.group);
  // The answer being written stays last.
  if (story.live) story.box.append(story.live);
}

/** A result only carries the name of its tool, so it goes to the oldest open step with that tool. */
function endStep(story, e) {
  const at = story.waiting.findIndex((s) => s.e.tool === e.tool);
  if (at < 0) return;
  const [step] = story.waiting.splice(at, 1);
  step.result = e;
  if (step.row) drawResult(step);
}

function drawSteps(group) {
  const recent = group.steps.length - STEPS_SHOWN;
  // A step someone is reading stays, however old it is.
  const shown = group.steps.filter((s, i) => group.all || i >= recent || s.row?.firstChild.open);
  arrange(group.list, shown.map((s) => (s.row ??= stepRow(s))));
  if (!group.all) for (const s of group.steps) if (s.row && !s.row.isConnected && !shown.includes(s)) s.row = null;
  const older = group.steps.slice(0, Math.max(0, recent));
  const failed = older.filter((s) => s.result && !s.result.ok).length;
  group.more.hidden = older.length === 0;
  setText(group.more, group.all ? "Show only the latest steps" : `Show ${plural(older.length, "earlier step")}${failed ? `, ${failed} failed` : ""}`);
}

function stepRow(step) {
  const { e } = step;
  const thought = e.kind === "think";
  const mark = el("span", { className: "mark" });
  mark.setAttribute("aria-hidden", "true");
  const summary = el("summary", {}, mark,
    el("span", { className: "what" }, thought ? "Thinking" : e.text || e.tool),
    el("span", { className: "why" }, thought ? firstWords(e.text ?? "", 200) : e.why ?? ""),
    el("span", { className: "took" }));
  const details = el("details", {}, summary);
  details.addEventListener("toggle", () => {
    if (details.open && details.children.length === 1) fillStep(details, step);
  });
  step.row = el("li", {}, details);
  step.row.dataset.state = thought ? "thought" : "running";
  drawResult(step);
  return step.row;
}

function drawResult(step) {
  if (!step.result) return;
  const { ok, ts } = step.result;
  step.row.dataset.state = ok ? "ok" : "failed";
  const took = ts - step.e.ts;
  setText(step.row.querySelector(".took"), `${ok ? "" : "failed "}${took >= 1000 ? span(took) : ""}`.trim());
  const details = step.row.firstChild;
  if (details.open) fillStep(details, step);
}

/** Input and output are only put on the page while someone looks at them. */
function fillStep(details, step) {
  while (details.children.length > 1) details.lastChild.remove();
  const box = el("div", { className: "inside" });
  if (step.e.kind === "think") box.append(formatted(step.e.text ?? ""));
  else {
    box.append(...given(step.e.detail ?? ""));
    const answer = step.result ? step.result.detail || "(nothing)" : "No result yet";
    box.append(el("p", { className: "part" }, step.result?.ok === false ? "What went wrong" : "Result"), el("pre", {}, answer));
  }
  details.append(box);
}

/** A tool's input as labelled values. Cut-off input is no longer valid JSON and is shown as it is. */
function given(detail) {
  let input = null;
  try {
    input = JSON.parse(detail);
  } catch {}
  if (!input || typeof input !== "object") return detail ? [el("pre", {}, detail)] : [];
  return Object.entries(input).flatMap(([key, value]) => [
    el("p", { className: "part" }, key.replaceAll("_", " ")),
    el("pre", {}, typeof value === "string" ? value : JSON.stringify(value, null, 2)),
  ]);
}
