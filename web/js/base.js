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
