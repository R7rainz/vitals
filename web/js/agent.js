"use strict";
/// The open agent: its numbers, its timeline kept complete and in order, and the buttons and reply box.
/// Only one agent is open at a time and only the newest part of its history is loaded.

/** Events loaded when an agent is opened, and added by "Show earlier steps". */
const LOAD = 300;
/** With more than this on the page, the oldest part is let go. */
const MOST = 1500;

/** `{ id, last, from, queue, count, loaded, cut, story, fromBottom }`, or null. `last` is the newest event seen,
    `cut` says that the start of the answer being written was missed. */
let view = null;

function openId() {
  return view?.id ?? "";
}

/** Shows `id` from after event `after`, by default its newest part. */
function openAgent(id, after) {
  const same = view?.id === id;
  const start = Math.max(0, after ?? agents.get(id).last_seq - LOAD);
  view = { id, last: start, from: start, queue: [], count: 0, loaded: false, cut: true, story: null, fromBottom: 0 };
  if (!same) {
    byId("timeline").replaceChildren(el("li", { className: "note" }, "Loading"));
    byId("a-more").open = false;
    byId("reply-text").value = drafts.get(id) ?? "";
    setText(byId("reply").querySelector(".problem"), "");
    for (const hidden of ["earlier", "newest"]) byId(hidden).hidden = true;
  }
  catchUp();
  touch();
}

function closeAgent() {
  view = null;
  byId("timeline").replaceChildren();
}

/** A new event from the stream. Known ones are dropped, and a gap means some were lost and must be read. */
function receive(e) {
  if (view?.id !== e.agent) return;
  if (e.kind === "delta") {
    if (e.seq > view.last) catchUp();
    if (e.seq !== view.last || !view.loaded) return;
    const text = (view.cut ? "… " : "") + e.text;
    view.cut = false;
    const before = view.queue.at(-1);
    if (before?.kind === "delta") before.text += text;
    else view.queue.push({ ...e, text });
  } else {
    if (e.seq <= view.last) return;
    if (e.seq > view.last + 1 || !view.loaded) return void catchUp();
    view.last = e.seq;
    view.cut = false;
    view.queue.push(e);
  }
  touch();
}

/** Reads everything after the last event seen. */
const catchUp = single(async () => {
  const mine = view;
  if (!mine) return;
  let events;
  try {
    events = await call("GET", `/api/agents/${mine.id}/events?after=${mine.last}`);
  } catch (e) {
    if (view === mine && !mine.loaded && e.status) byId("timeline").replaceChildren(el("li", { className: "note warn" }, e.message));
    return;
  }
  if (view !== mine) return;
  const first = events[0]?.seq ?? mine.last + 1;
  if (mine.loaded && first > mine.last + 1) return openAgent(mine.id); // too much was missed to join it up
  if (!mine.loaded) mine.from = first - 1;
  for (const e of events) {
    if (e.seq <= mine.last) continue;
    mine.last = e.seq;
    mine.cut = true;
    mine.queue.push(e);
  }
  mine.loaded = true;
  touch();
});

function drawAgent() {
  const a = agents.get(openId());
  if (!a) return;
  drawHead(a);
  if (!view.loaded || (view.story && !view.queue.length)) return;
  const scroll = byId("scroll");
  const follow = view.story ? isAtEnd(scroll) : !view.fromBottom;
  if (!view.story) {
    byId("timeline").replaceChildren();
    view.story = newStory(byId("timeline"));
    byId("earlier").hidden = view.from === 0;
  }
  for (const e of view.queue) tell(view.story, e);
  view.count += view.queue.length;
  view.queue = [];
  if (follow) scroll.scrollTop = scroll.scrollHeight;
  else if (view.fromBottom) scroll.scrollTop = scroll.scrollHeight - view.fromBottom;
  else byId("newest").hidden = isAtEnd(scroll);
  view.fromBottom = 0;
  if (follow && view.count > MOST) openAgent(view.id);
}

function isAtEnd(scroll) {
  return scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 60;
}

function showEarlier() {
  const scroll = byId("scroll");
  const fromBottom = scroll.scrollHeight - scroll.scrollTop;
  openAgent(view.id, view.from - LOAD);
  view.fromBottom = fromBottom;
}

function drawHead(a) {
  setText(byId("a-name"), a.name);
  const now = byId("a-now");
  now.dataset.state = a.state;
  setText(now, a.state === "needs_you" ? "Waits for your answer" : sentence(a));
  const stop = byId("a-stop");
  stop.hidden = !isBusy(a);
  if (stop.hidden) stop.disabled = false;
  setText(stop, stop.disabled ? "Stopping" : "Stop");
  byId("a-delete").hidden = isBusy(a);
  drawTeam(a);
  drawNumbers(byId("a-numbers"), [
    [isBusy(a) ? "This turn" : "Last active", timeOf(a)],
    ["Worked in all", a.turns > 1 && span(a.worked_ms + (isBusy(a) ? Date.now() - a.turn_started : 0))],
    ["Turns", String(a.turns)],
    ["Steps", !a.steps ? "" : a.failed_steps ? `${a.steps}, ${a.failed_steps} failed` : String(a.steps)],
    ["Tokens read", a.tokens_in && short(a.tokens_in) + (a.tokens_cached ? `, ${Math.round((100 * a.tokens_cached) / a.tokens_in)}% reused` : "")],
    ["Tokens written", a.tokens_out && short(a.tokens_out)],
    ["At API prices", money(a.cost_micros)],
  ]);
  drawNumbers(byId("a-more").querySelector("dl"), [
    ["Account", a.account],
    ["Model", a.model],
    ["Thinking", a.effort],
    ["Folder", a.dir],
    ["Branch", a.branch],
    ["Started", clock(a.created)],
    ["Id", a.id],
  ]);
  const asks = a.state === "needs_you";
  byId("reply").classList.toggle("asks", asks);
  setText(byId("reply-label"), asks ? a.doing : isBusy(a) ? "Send a message. It is read when this turn ends." : a.turns ? "Send a follow-up" : "Give it a task");
}

function drawTeam(a) {
  const box = byId("a-team");
  const helpers = helpersOf(a.id).sort((x, y) => x.created - y.created);
  const key = [a.parent, ...helpers.map((h) => `${h.id} ${h.name}`)].join();
  if (box.dataset.key === key) return;
  box.dataset.key = key;
  const to = (id) => el("a", { href: `#${id}` }, nameOf(id));
  box.replaceChildren(
    ...(a.parent ? ["Helper of ", agents.has(a.parent) ? to(a.parent) : nameOf(a.parent), ". "] : []),
    ...(helpers.length ? ["Leads ", ...helpers.flatMap((h, i) => (i ? [", ", to(h.id)] : [to(h.id)]))] : []),
  );
}

/** Label and value pairs. Pairs without a value are left out. */
function drawNumbers(dl, pairs) {
  const wanted = pairs.filter(([, value]) => value);
  if (dl.children.length !== wanted.length) dl.replaceChildren(...wanted.map(() => el("div", {}, el("dt"), el("dd"))));
  wanted.forEach(([label, value], i) => {
    setText(dl.children[i].firstChild, label);
    setText(dl.children[i].lastChild, value);
  });
}

function setUpAgent() {
  const text = byId("reply-text");
  const problem = byId("reply").querySelector(".problem");
  sendOnEnter(text);
  text.addEventListener("input", () => drafts.set(view.id, text.value));
  onSubmit(byId("reply"), async () => {
    const { id } = view;
    await sendPrompt(id, text.value);
    if (openId() === id) text.value = "";
  });
  byId("a-stop").addEventListener("click", async () => {
    byId("a-stop").disabled = true;
    try {
      take(await call("POST", `/api/agents/${view.id}/stop`));
    } catch (e) {
      byId("a-stop").disabled = false;
      setText(problem, e.message);
    }
    touch();
  });
  onConfirm(byId("a-delete"), "Delete it and its history?", async () => {
    const { id } = view;
    try {
      await call("DELETE", `/api/agents/${id}`);
      forget(id);
    } catch (e) {
      if (openId() === id) setText(problem, e.message);
    }
  });
  byId("earlier").addEventListener("click", showEarlier);
  const scroll = byId("scroll");
  scroll.addEventListener("scroll", () => { if (!byId("newest").hidden && isAtEnd(scroll)) byId("newest").hidden = true; }, { passive: true });
  byId("newest").addEventListener("click", () => {
    scroll.scrollTop = scroll.scrollHeight;
  });
}
