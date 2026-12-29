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
