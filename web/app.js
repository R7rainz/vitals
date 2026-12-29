"use strict";
/// The accounts screen: their order, how each one is doing, and adding, changing and removing them.
/// Every call answers with the whole list, so the page never guesses the result.

let accounts = [];
/** Fields of the account being changed, or null when a new one is added. */
let editing = null;

/** Several turns can report on accounts at once, and only the open screen needs to know. */
const loadAccounts = single(async () => {
  if (document.body.dataset.view !== "accounts") return;
  await changeAccounts("GET", "/api/accounts");
});

/** Makes one call and draws the list it answers with. */
async function changeAccounts(method, path, body) {
  try {
    accounts = await call(method, path, body);
    setText(byId("accounts-problem"), "");
    drawAccounts();
  } catch (e) {
    setText(byId("accounts-problem"), e.message);
  }
}

const KINDS = { claude: "Claude Code login", api: "API key", test: "Test account" };

function drawAccounts() {
  const focused = document.activeElement?.dataset.key;
  byId("account-list").replaceChildren(...accounts.map(accountRow));
  if (focused) byId("account-list").querySelector(`[data-key="${focused}"]`)?.focus();
}

function accountRow(a, i) {
  const title = a.label || a.id;
  const button = (key, text, label, disabled, action) => {
    const b = el("button", { type: "button", className: "quiet", disabled }, text);
    b.dataset.key = `${key} ${a.id}`;
    b.setAttribute("aria-label", `${label} ${title}`);
    if (action) b.addEventListener("click", action);
    return b;
  };
  const move = (by) => () => {
    const ids = accounts.map((x) => x.id);
    ids.splice(i + by, 0, ...ids.splice(i, 1));
    changeAccounts("POST", "/api/accounts/order", ids);
  };
  const save = (change) => changeAccounts("POST", "/api/accounts", { ...fieldsOf(a), ...change });
  const remove = button("remove", "Remove", "Remove", false);
  onConfirm(remove, "Really remove?", () => changeAccounts("DELETE", `/api/accounts/${encodeURIComponent(a.id)}`));
  const row = el("li", {},
    el("div", { className: "order" },
      button("up", "↑", "Move up", i === 0, move(-1)),
      button("down", "↓", "Move down", i === accounts.length - 1, move(1))),
    el("div", { className: "about" },
      el("p", { className: "name" }, title),
      el("p", { className: "hint" }, [KINDS[a.kind] ?? a.kind, a.model, a.config_dir].filter(Boolean).join(", ")),
      el("p", { className: "health" }, healthOf(a)),
      a.state === "login" && a.kind === "claude" && el("p", { className: "hint" }, "Open Terminal, run ", el("code", {}, loginCommand(a)), " and log in. Then press \"It is fixed\"."),
      a.used > 0 && usedBar(a.used)),
    el("div", { className: "actions" },
      ["login", "limit", "error"].includes(a.state) && button("fixed", "It is fixed", "Use again:", false, () => save({})),
      button("edit", "Change", "Change", false, () => editAccount(a)),
      button("switch", a.enabled ? "Switch off" : "Switch on", a.enabled ? "Switch off" : "Switch on", false, () => save({ enabled: !a.enabled })),
      remove));
  row.dataset.state = a.state;
  return row;
}

function healthOf(a) {
  const back = a.resets ? `, ready again ${clock(a.resets * 1000)}` : "";
  if (a.state === "off") return "Switched off";
  if (a.state === "login") return a.kind === "api" ? "The key was refused. Press Change and enter a new one." : "Needs a new login";
  if (a.state === "limit") return `Limit reached${back}`;
  if (a.state === "error") return `Did not answer${back}`;
  return a.used > 0 ? `Ready, ${Math.round(a.used * 100)}% of its limit used${a.resets ? `, starts over ${clock(a.resets * 1000)}` : ""}` : "Ready";
}

function usedBar(used) {
  const bar = el("div", { className: "bar" }, el("span"));
  bar.setAttribute("aria-hidden", "true");
  bar.firstChild.style.width = `${Math.min(100, used * 100)}%`;
  bar.classList.toggle("full", used > 0.9);
  return bar;
}

/** Quoted for the shell, because a folder may contain spaces. */
function loginCommand(a) {
  return a.config_dir ? `CLAUDE_CONFIG_DIR='${a.config_dir.replaceAll("'", "'\\''")}' claude auth login` : "claude auth login";
}

function fieldsOf(a) {
  return { id: a.id, kind: a.kind, label: a.label, enabled: a.enabled, config_dir: a.config_dir, api: a.api, base_url: a.base_url, model: a.model };
}

/** An id from the name, made unique. It becomes a file name, so only a to z, 0 to 9 and - are allowed. */
function newAccountId(label) {
  const base = label.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "account";
  let id = base;
  for (let n = 2; accounts.some((a) => a.id === id); n++) id = `${base}-${n}`;
  return id;
}

function editAccount(a) {
  editing = a ?? null;
  const form = byId("edit-account").querySelector("form");
  form.reset();
  if (a) for (const [key, value] of Object.entries(fieldsOf(a))) if (form.elements[key]) form.elements[key].value = value;
  if (a && !a.api) form.elements.api.value = "anthropic";
  byId("kinds").hidden = Boolean(a);
  setText(byId("account-title"), a ? `Change ${a.label || a.id}` : "Add account");
  setText(byId("key-note"), a ? "Leave empty to keep the saved key." : "Kept on this computer and never shown again.");
  setText(form.querySelector(".problem"), "");
  drawKind(form);
  byId("edit-account").showModal();
}

/** Shows only the fields that belong to the chosen kind. */
function drawKind(form) {
  const kind = editing?.kind ?? form.elements.kind.value;
  for (const part of form.querySelectorAll("[data-kind]")) part.hidden = part.dataset.kind !== kind;
}

function setUpAccounts() {
  const dialog = byId("edit-account");
  const form = dialog.querySelector("form");
  form.addEventListener("change", () => drawKind(form));
  byId("add-account").addEventListener("click", () => editAccount());
  onSubmit(form, async () => {
    const f = Object.fromEntries(new FormData(form));
    const kind = editing?.kind ?? f.kind;
    const common = { id: editing?.id ?? newAccountId(f.label), kind, label: f.label.trim(), enabled: editing?.enabled ?? true };
    const own = kind === "api"
      ? { api: f.api, model: f.model.trim(), base_url: f.base_url.trim(), secret: f.secret.trim() }
      : { config_dir: f.config_dir.trim() };
    accounts = await call("POST", "/api/accounts", { ...common, ...own });
    form.reset(); // the key does not stay in the page
    dialog.close();
    drawAccounts();
  });
}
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
"use strict";
/// Small helpers used by every other file: making elements, writing times and numbers in plain words, and
/// calling the daemon. Knows nothing about agents. All files in this folder are joined into one script.

const byId = (id) => document.getElementById(id);

/** Makes an element. Strings are added as text, never as HTML, so nothing an agent writes can run. */
function el(tag, props, ...children) {
  const node = document.createElement(tag);
  Object.assign(node, props);
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

/** Writes only what changed, because each write makes the browser lay out the page again. */
function setText(node, text) {
  if (node.textContent !== text) node.textContent = text;
}

/** Makes `parent` hold exactly `nodes`, moving as few as possible. A move would drop the keyboard focus. */
function arrange(parent, nodes) {
  const focused = document.activeElement;
  const keep = new Set(nodes);
  for (const child of [...parent.children]) if (!keep.has(child)) child.remove();
  nodes.forEach((node, i) => {
    if (parent.children[i] !== node) parent.insertBefore(node, parent.children[i] ?? null);
  });
  if (focused !== document.activeElement && focused.isConnected) focused.focus({ preventScroll: true });
}

function plural(n, word) {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

/** 950, 12.4k, 1.2M */
function short(n) {
  if (n < 1000) return String(n);
  if (n < 999_500) return `${(n / 1000).toFixed(n < 99_950 ? 1 : 0)}k`;
  return `${(n / 1_000_000).toFixed(n < 99_950_000 ? 1 : 0)}M`;
}

/** Empty when nothing was reported: API-key accounts always report 0, and "$0" would be untrue. */
function money(micros) {
  if (!micros) return "";
  return micros < 10_000 ? "under $0.01" : `$${(micros / 1_000_000).toFixed(2)}`;
}

/** 8s, 4m 12s, 2h 5m, 3d 4h */
function span(ms) {
  const s = Math.max(0, Math.floor(ms / 1000));
  if (s < 60) return `${s}s`;
  if (s < 3600) return `${Math.floor(s / 60)}m ${s % 60}s`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
  return `${Math.floor(s / 86400)}d ${Math.floor((s % 86400) / 3600)}h`;
}

function ago(ts) {
  const m = Math.floor((Date.now() - ts) / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m}m ago`;
  if (m < 1440) return `${Math.floor(m / 60)}h ago`;
  return `${Math.floor(m / 1440)}d ago`;
}

const TIME = new Intl.DateTimeFormat([], { hour: "2-digit", minute: "2-digit" });
const DAY = new Intl.DateTimeFormat([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

/** The time, with the date when it was not today. */
function clock(ts) {
  return (new Date(ts).toDateString() === new Date().toDateString() ? TIME : DAY).format(ts);
}

/** Calls the daemon. Throws an Error whose message is a sentence for the person, and `status`, 0 when unreachable. */
async function call(method, path, body) {
  let reply;
  try {
    reply = await fetch(path, {
      method,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(30_000),
    });
  } catch {
    throw Object.assign(new Error("Vitals is not answering. It may have been closed."), { status: 0 });
  }
  const data = await reply.json().catch(() => null);
  if (reply.ok) return data;
  throw Object.assign(new Error(data?.error ?? `Vitals answered with error ${reply.status}`), { status: reply.status });
}

/** Wraps an async job so runs never overlap. Asking during a run gives exactly one more run after it. */
function single(job) {
  let running = null;
  let again = false;
  return function run() {
    again = true;
    running ??= (async () => {
      try {
        let result;
        while (again) {
          again = false;
          result = await job();
        }
        return result;
      } finally {
        running = null;
      }
    })();
    return running;
  };
}

/** A button that acts on the second press, for things that cannot be undone. */
function onConfirm(button, question, action) {
  const label = button.textContent;
  let armed = 0;
  const reset = () => {
    clearTimeout(armed);
    armed = 0;
    button.textContent = label;
    button.classList.remove("armed");
  };
  button.addEventListener("click", () => {
    if (armed) {
      reset();
      action();
      return;
    }
    button.textContent = question;
    button.classList.add("armed");
    armed = setTimeout(reset, 5000);
  });
  button.addEventListener("blur", reset);
}

/** Runs `action` for a submitted form, once at a time, and shows a failure as a sentence inside the form. */
function onSubmit(form, action) {
  const problem = form.querySelector(".problem");
  const button = form.querySelector("button.primary");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    button.disabled = true;
    setText(problem, "");
    try {
      await action(form);
    } catch (e) {
      setText(problem, e.message);
    } finally {
      button.disabled = false;
    }
  });
}

/** Enter sends, Shift and Enter makes a new line. Enter that confirms a Japanese or Chinese word is left alone. */
function sendOnEnter(textarea) {
  textarea.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    textarea.form.requestSubmit();
  });
}
"use strict";
/// The tree of agents: leads with their helpers under them, running teams on top. Also the counts that filter it.
/// Each agent keeps its row for as long as it exists, and only changed text is written.

/** Per agent id: `{ item, row, name, doing, time, steps, tokens, helpers }`. */
const rows = new Map();
/** The state to show, or empty for all. */
let filter = "";

const COUNTS = [
  ["needs_you", "need you"],
  ["working", "working"],
  ["queued", "waiting"],
  ["failed", "failed"],
  ["stopped", "stopped"],
  ["idle", "finished"],
];

function makeRow(a) {
  const cell = (className, unit) => {
    const value = el("span");
    return [value, el("span", { className: `num ${className}` }, value, unit && el("span", { className: "vh" }, unit))];
  };
  const name = el("span", { className: "name" });
  const doing = el("span", { className: "doing" });
  const [time, timeCell] = cell("time");
  const [steps, stepsCell] = cell("steps", " steps");
  const [tokens, tokensCell] = cell("tokens", " tokens");
  const mark = el("span", { className: "mark" });
  mark.setAttribute("aria-hidden", "true");
  const row = el("a", { className: "row", href: `#${a.id}` }, mark, el("span", { className: "what" }, name, " ", doing), timeCell, stepsCell, tokensCell);
  const helpers = el("ul");
  return { item: el("li", {}, row, helpers), row, name, doing, time, steps, tokens, helpers };
}

/** Draws the changed agents. Places them again only when one came, went or changed state. */
function drawList(ids) {
  let moved = false;
  for (const id of ids) {
    const a = agents.get(id);
    let r = rows.get(id);
    if (!a) {
      rows.delete(id);
      r?.item.remove();
      moved = true;
      continue;
    }
    if (!r) rows.set(id, (r = makeRow(a)));
    if (r.row.dataset.state !== a.state) {
      r.row.dataset.state = a.state;
      moved = true;
    }
    setText(r.name, a.name);
    setText(r.steps, a.steps ? String(a.steps) : "");
    setText(r.tokens, a.tokens_in + a.tokens_out ? short(a.tokens_in + a.tokens_out) : "");
    drawTimes(a, r);
    // A lead's sentence counts its helpers.
    if (a.parent && agents.has(a.parent) && rows.has(a.parent)) drawTimes(agents.get(a.parent), rows.get(a.parent));
  }
  if (moved) placeTeams();
}

function drawTimes(a, r) {
  setText(r.doing, sentence(a));
  setText(r.time, timeOf(a));
}

function placeTeams() {
  const helpers = new Map();
  const leads = [];
  for (const a of agents.values()) {
    if (!a.parent || !agents.has(a.parent)) leads.push(a);
    else if (helpers.has(a.parent)) helpers.get(a.parent).push(a);
    else helpers.set(a.parent, [a]);
  }
  /** Places the helpers of `a` and returns what matters about its whole team. */
  const team = (a) => {
    const all = { a, live: isBusy(a) || a.state === "needs_you", updated: a.updated };
    const under = (helpers.get(a.id) ?? []).sort((x, y) => x.created - y.created);
    for (const h of under.map(team)) {
      all.live ||= h.live;
      all.updated = Math.max(all.updated, h.updated);
    }
    const r = rows.get(a.id);
    arrange(r.helpers, under.map((h) => rows.get(h.id).item));
    r.row.hidden = filter !== "" && a.state !== filter;
    return all;
  };
  const teams = leads.map(team);
  const place = (id, list) => {
    const box = byId(id);
    arrange(box.querySelector("ul"), list.map((t) => rows.get(t.a.id).item));
    box.hidden = !box.querySelector(".row:not([hidden])");
  };
  place("running", teams.filter((t) => t.live).sort((x, y) => y.a.created - x.a.created));
  place("resting", teams.filter((t) => !t.live).sort((x, y) => y.updated - x.updated));
  drawCounts();
}

function drawCounts() {
  const totals = {};
  let tokens = 0;
  let cost = 0;
  for (const a of agents.values()) {
    totals[a.state] = (totals[a.state] ?? 0) + 1;
    tokens += a.tokens_in + a.tokens_out;
    cost += a.cost_micros;
  }
  // The last agent with this state may just have left it.
  if (filter && !totals[filter]) {
    filter = "";
    return placeTeams();
  }
  const box = byId("counts");
  for (const [state, word] of COUNTS) {
    let button = box.querySelector(`[data-state="${state}"]`);
    if (!button) {
      button = el("button", { type: "button" });
      button.dataset.state = state;
      button.addEventListener("click", () => {
        filter = filter === state ? "" : state;
        placeTeams();
      });
      box.append(button);
    }
    button.hidden = !totals[state];
    button.setAttribute("aria-pressed", String(filter === state));
    const n = totals[state] ?? 0;
    setText(button, state === "working" ? `${n} of ${slots} working` : `${n} ${n === 1 && state === "needs_you" ? "needs you" : word}`);
  }
  byId("none").hidden = agents.size > 0;
  document.body.classList.toggle("blank", agents.size === 0);
  setText(byId("totals"), agents.size ? [plural(agents.size, "agent"), `${short(tokens)} tokens`, money(cost) && `about ${money(cost)} at API prices`].filter(Boolean).join(", ") : "");
}

/** Times move on by themselves. Called every second. */
function tickList() {
  for (const [id, r] of rows) {
    const a = agents.get(id);
    if (a) drawTimes(a, r);
  }
}

/** Marks the open agent's row. */
function markOpen(id) {
  for (const [other, r] of rows) {
    if (other === id) r.row.setAttribute("aria-current", "true");
    else r.row.removeAttribute("aria-current");
  }
}

/** Up and down move between agents, so nobody has to press Tab fifty times. */
function onListKeys(event) {
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  if (!step || !event.target.classList.contains("row")) return;
  event.preventDefault();
  const all = [...byId("list").querySelectorAll(".row:not([hidden])")];
  all[all.indexOf(event.target) + step]?.focus();
}
"use strict";
/// The page's copy of every agent record, and how it stays true: the live stream first, then a full read,
/// then only what changed. Decides what is newer. Drawing belongs to the other files.

/** Agent records by id, as the daemon last described them. */
const agents = new Map();
/** Deleted agents, so that an answer already on its way cannot bring one back. */
const gone = new Set();
let slots = 0;

const RETRY_MS = 2000;
/** The daemon drops updates for a page that falls behind, so the page also checks now and then. */
const CHECK_MS = 30_000;
/** Changes are collected this long and drawn together. */
const DRAW_MS = 120;

const changed = new Set();
let drawTimer = 0;
let lastDraw = 0;

/** Asks for `id` to be drawn again soon. A timer, not a frame: frames stop in a hidden tab and work would pile up. */
function touch(id) {
  if (id) changed.add(id);
  drawTimer ||= setTimeout(draw, Math.max(0, lastDraw + DRAW_MS - performance.now()));
}

function draw() {
  drawTimer = 0;
  const ids = [...changed];
  changed.clear();
  drawList(ids);
  drawNeeds();
  drawFeed();
  drawAgent();
  lastDraw = performance.now();
}

function connect() {
  const stream = new EventSource("/api/stream");
  // Reading after the stream is open leaves no gap between the two.
  stream.onopen = () => sync();
  stream.addEventListener("agent", (m) => take(JSON.parse(m.data)));
  stream.addEventListener("event", (m) => takeEvent(JSON.parse(m.data)));
  stream.addEventListener("gone", (m) => forget(m.data));
  stream.onerror = () => {
    stream.close();
    sync();
    recover();
  };
}

/** Each try reads everything first, so the page stays current even when only the stream is refused. */
function recover() {
  setTimeout(async () => ((await sync()) ? connect() : recover()), RETRY_MS);
}

/** Reads the whole truth and catches up the open agent. `false` when the daemon cannot be reached. */
const sync = single(async () => {
  const before = new Map(agents);
  let state;
  try {
    state = await call("GET", "/api/state");
  } catch (e) {
    showTrouble(e);
    return false;
  }
  showTrouble(null);
  slots = state.slots;
  const listed = new Set(state.agents.map((a) => a.id));
  for (const id of before.keys()) if (!listed.has(id)) forget(id);
  for (const a of state.agents) {
    if (gone.has(a.id)) continue;
    // Unchanged since the request began: the answer is right even if it looks older, as after a crash.
    const old = agents.get(a.id);
    if (old === before.get(a.id)) keep(a, old);
    else take(a);
    seedFeed(agents.get(a.id));
  }
  catchUp();
  draw();
  placeTeams();
  route();
  return true;
});

/** Two threads of the daemon may send the same agent in the wrong order, so an older record is ignored. */
function take(a) {
  if (gone.has(a.id)) return;
  const old = agents.get(a.id);
  if (old && (a.last_seq < old.last_seq || (a.last_seq === old.last_seq && a.updated < old.updated))) return;
  keep(a, old);
}

function keep(a, old) {
  agents.set(a.id, a);
  touch(a.id);
  if (old && old.state !== a.state) announce(a);
  if (!old || old.state !== a.state) drawTitle();
}

function takeEvent(e) {
  const a = agents.get(e.agent);
  // Pieces of an answer are signs of life too, but come without a new record.
  if (a && e.ts > a.updated) a.updated = e.ts;
  if (a && e.kind === "delta" && !a.writing) {
    a.writing = true; // until the next record replaces this one
    touch(a.id);
  }
  if (e.kind === "limit" || e.kind === "account") loadAccounts();
  addToFeed(e);
  receive(e);
}

function forget(id) {
  gone.add(id);
  if (!agents.delete(id)) return;
  touch(id);
  drawTitle();
  if (location.hash === `#${id}`) location.hash = "";
}

function showTrouble(e) {
  const bar = byId("trouble");
  bar.hidden = !e;
  if (!e) return;
  setText(bar, e.status === 0 ? "Vitals is not answering. What you see may be out of date. Trying again every 2 seconds." : e.message);
}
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
"use strict";
/// Starts the page: which screen is open, the "New agent" form, keyboard shortcuts and the clock.
/// The address after # is the screen: nothing, `accounts`, `latest` (small screens) or an agent id.

/** The agent that was open, so that going back puts the keyboard where it was. */
let cameFrom = "";

function route() {
  const hash = location.hash.slice(1);
  const open = agents.has(hash) ? hash : "";
  const name = open ? "agent" : hash === "accounts" || hash === "latest" ? hash : "home";
  if (open !== openId()) {
    if (open) openAgent(open);
    else closeAgent();
  }
  const moved = document.body.dataset.view !== name;
  document.body.dataset.view = name;
  byId("agent").hidden = name !== "agent";
  byId("accounts").hidden = name !== "accounts";
  byId("latest").hidden = name === "agent" || name === "accounts";
  markOpen(open);
  drawTitle();
  if (name === "accounts") loadAccounts();
  if (moved && name === "home") rows.get(cameFrom)?.row.focus();
  // On a small screen the pressed row is hidden now, so the keyboard moves along.
  else if (moved && !document.activeElement?.offsetParent) document.querySelector(".pane:not([hidden]) h1").focus({ preventScroll: true });
  cameFrom = open;
  touch();
}

function askForAgent() {
  const dialog = byId("new-agent");
  const form = dialog.querySelector("form");
  // Agents with their own copy work in a folder that is not the project itself.
  const known = [...agents.values()].filter((a) => !a.branch).sort((x, y) => y.created - x.created);
  const folders = [...new Set(known.map((a) => a.dir))];
  byId("folders").replaceChildren(...folders.map((value) => el("option", { value })));
  form.elements.dir.value ||= folders[0] ?? "";
  dialog.showModal();
  form.elements.prompt.focus();
}

function setUpNewAgent() {
  const dialog = byId("new-agent");
  onSubmit(dialog.querySelector("form"), async (form) => {
    const f = Object.fromEntries(new FormData(form));
    const a = await call("POST", "/api/agents", {
      name: f.name.trim() || firstWords(f.prompt, 40),
      dir: f.dir.trim(),
      prompt: f.prompt,
      model: f.model.trim(),
      effort: f.effort,
      own_copy: form.elements.own_copy.checked,
    });
    form.reset();
    form.elements.dir.value = f.dir;
    dialog.close();
    take(a);
    location.hash = a.id;
  });
  for (const button of [byId("start"), document.querySelector("[data-start]")]) button.addEventListener("click", askForAgent);
}

function onKeys(event) {
  if (document.querySelector("dialog[open]") || event.metaKey || event.ctrlKey || event.altKey) return;
  if (event.target.closest("input, textarea, select")) {
    if (event.key === "Escape") event.target.blur();
    return;
  }
  if (event.key === "n") {
    event.preventDefault();
    askForAgent();
  }
  if (event.key === "r" && openId()) {
    event.preventDefault();
    byId("reply-text").focus();
  }
  if (event.key === "Escape" && location.hash) location.hash = "";
}

document.addEventListener("DOMContentLoaded", async () => {
  setUpAlerts();
  setUpNewAgent();
  setUpAgent();
  setUpAccounts();
  for (const button of document.querySelectorAll("[data-close]")) button.addEventListener("click", () => button.closest("dialog").close());
  document.addEventListener("keydown", onKeys);
  byId("list").addEventListener("keydown", onListKeys);
  // Command or Control and Enter sends any form with a long text.
  document.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && (event.metaKey || event.ctrlKey) && !event.defaultPrevented) event.target.form?.requestSubmit();
  });
  if (!(await sync())) route();
  window.addEventListener("hashchange", route);
  connect();
  setInterval(sync, CHECK_MS);
  setInterval(() => {
    if (document.hidden) return;
    tickList();
    touch();
  }, 1000);
});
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
