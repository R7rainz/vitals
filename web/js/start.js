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
