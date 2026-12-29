"use strict";
/// What the person should know without looking for it: open questions, the count in the tab title, browser
/// alerts, and "Latest", the milestones of all agents. Single steps are left out here: rows already show them.

/** Unsent answers by agent id, shared by the question and the open agent, so reading up first loses nothing. */
const drafts = new Map();
/** Shown questions by agent id. */
const questions = new Map();

function drawNeeds() {
  const box = byId("needs");
  const asking = [...agents.values()].filter((a) => a.state === "needs_you" && a.id !== openId());
  for (const id of questions.keys()) if (!asking.some((a) => a.id === id)) questions.delete(id);
  const forms = asking.sort((x, y) => x.updated - y.updated).map((a) => {
    let form = questions.get(a.id);
    if (!form) questions.set(a.id, (form = makeQuestion(a.id)));
    setText(form.querySelector("a"), a.name);
    setText(form.querySelector("p"), a.doing);
    return form;
  });
  arrange(box, forms);
  box.hidden = forms.length === 0;
}

function makeQuestion(id) {
  const input = el("textarea", { rows: 1, required: true, placeholder: "Your answer", value: drafts.get(id) ?? "" });
  const name = el("a", { href: `#${id}`, title: "Open this agent" });
  input.setAttribute("aria-label", "Your answer");
  input.addEventListener("input", () => drafts.set(id, input.value));
  sendOnEnter(input);
  const form = el("form", { className: "question" },
    el("div", { className: "ask" }, name, el("p")),
    input, el("button", { className: "primary" }, "Answer"), el("span", { className: "problem" }));
  onSubmit(form, () => sendPrompt(id, input.value));
  return form;
}

/** Sends text to an agent and shows its new state at once. */
async function sendPrompt(id, text) {
  const a = await call("POST", `/api/agents/${id}/prompt`, { text });
  drafts.delete(id);
  take(a);
}

function drawTitle() {
  const n = [...agents.values()].filter((a) => a.state === "needs_you").length;
  const open = agents.get(openId());
  document.title = `${n ? `(${n}) ` : ""}${open ? `${open.name} - ` : ""}Vitals`;
}

/** Called when an agent changed state while the page was watching. */
function announce(a) {
  if (a.state !== "needs_you" && a.state !== "failed") return;
  if (!document.hidden || !("Notification" in window) || Notification.permission !== "granted") return;
  const note = new Notification(a.state === "failed" ? `${a.name} failed` : `${a.name} asks you`, { body: a.doing, tag: a.id });
  note.onclick = () => {
    window.focus();
    location.hash = a.id;
    note.close();
  };
}

/** The browser only allows this question after a click, so there is a button for it. */
function setUpAlerts() {
  const button = byId("alerts");
  button.hidden = !("Notification" in window) || Notification.permission !== "default";
  button.addEventListener("click", async () => {
    await Notification.requestPermission();
    button.hidden = true;
  });
}

const FEED_MAX = 150;
/** Milestones by `agent:seq`, so the same one is never listed twice. */
const feed = new Map();
/** The last answer of each running turn, shown once the turn ends. */
const answers = new Map();
let feedChanged = false;

function addToFeed(e) {
  if (e.kind === "say") answers.set(e.agent, firstWords(e.text, 280));
  if (!["user", "need", "error", "stopped", "done", "account"].includes(e.kind)) return;
  // After a question the turn still ends, but nothing is finished.
  if (e.kind === "done" && agents.get(e.agent)?.state === "needs_you") return;
  const text = e.kind === "done" ? answers.get(e.agent) : firstWords(e.text ?? "", 280);
  if (e.kind !== "account") answers.delete(e.agent);
  putInFeed({ id: e.agent, seq: e.seq, ts: e.ts, kind: e.kind, why: e.why, text: text ?? "" });
}

/** Fills in how an agent's last turn ended when the page was not there to see it. */
function seedFeed(a) {
  const kind = { idle: "done", failed: "error", stopped: "stopped", needs_you: "need" }[a.state];
  if (!kind || !a.turns) return;
  for (const item of feed.values()) if (item.id === a.id && item.ts >= a.updated - 1000) return;
  putInFeed({ id: a.id, seq: a.last_seq, ts: a.updated, kind, text: kind === "done" ? "" : a.doing });
}

function putInFeed(item) {
  const key = `${item.id}:${item.seq}`;
  if (feed.has(key)) return;
  feed.set(key, item);
  if (feed.size > FEED_MAX) feed.delete(oldestKey());
  feedChanged = true;
  touch();
}

function oldestKey() {
  let oldest = null;
  for (const [key, item] of feed) if (!oldest || item.ts < oldest[1].ts) oldest = [key, item];
  return oldest[0];
}

const FEED_VERBS = { need: "asks you", error: "failed", stopped: "stopped", done: "finished", account: "moved to another account" };

function drawFeed() {
  if (!feedChanged || byId("latest").offsetParent === null) return;
  feedChanged = false;
  const items = [...feed.values()].filter((i) => agents.has(i.id)).sort((x, y) => y.ts - x.ts);
  arrange(byId("feed"), items.map((i) => (i.node ??= feedRow(i))));
}

function feedRow(i) {
  const name = el("a", { href: `#${i.id}` }, nameOf(i.id));
  const line = i.kind === "user"
    ? el("p", {}, i.why === "helpers" ? "Helpers reported back to " : `${sender(i.why)} asked `, name)
    : el("p", {}, name, ` ${FEED_VERBS[i.kind]}`);
  const row = el("li", {}, el("time", {}, clock(i.ts)), el("div", {}, line, i.text && el("p", { className: "words" }, i.text)));
  row.dataset.kind = i.kind;
  return row;
}
