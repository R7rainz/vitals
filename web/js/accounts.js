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
