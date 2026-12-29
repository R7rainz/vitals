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
