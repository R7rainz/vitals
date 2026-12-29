/// Checks the page the way a person uses it: the real program, a real browser, real keys and clicks.
/// Free: agents are played by fake_claude.py. Usage: ./build.sh && node web/check/check.mjs [part of a test name]
import assert from "node:assert/strict";
import { Daemon, Page, sleep, until } from "./browser.mjs";

const PORT = 7811;
const daemon = new Daemon(PORT);
let page;

const shows = (selector, words, seconds) => until(`"${words}" in ${selector}`, async () => (await page.text(selector)).includes(words), seconds);
const state = async (id) => (await daemon.call("GET", "/api/state")).agents.find((a) => a.id === id)?.state;
const reaches = (id, wanted, seconds = 20) => until(`${id} to be ${wanted}`, async () => (await state(id)) === wanted, seconds);
const show = (id) => page.eval(`location.hash = ${JSON.stringify(id)}`);
/** The whole timeline as text, with every step unfolded. */
const story = () => page.eval(`(() => { for (const b of document.querySelectorAll("#timeline .steps > button")) if (b.textContent.startsWith("Show ") && !b.textContent.includes("only")) b.click(); return document.querySelector("#timeline").innerText; })()`);
/** What a page that was just opened shows for the same agent: the reference for "nothing lost, nothing doubled". */
async function freshStory(id) {
  const other = await Page.open(`http://127.0.0.1:${PORT}/?key=${daemon.key}`);
  await other.go(`http://127.0.0.1:${PORT}/#${id}`);
  const mine = page;
  page = other;
  try {
    await until("the timeline", async () => (await page.eval("view?.story !== null && view?.queue.length === 0")));
    return await story();
  } finally {
    page = mine;
    await other.close();
  }
}

const tests = {
  async "with no agents it explains itself and offers to start one"() {
    await shows("#none", "No agents yet");
    assert.equal(await page.eval("document.querySelector('#side').offsetParent"), null);
  },

  async "an agent is started and followed with the keyboard only"() {
    await page.press("n");
    await page.type("Tidy the notes [steps 9] [pace 30]");
    await page.press("Tab");
    await page.type("/no/such/folder");
    await page.press("Enter", 4);
    await shows("#new-agent .problem", "This folder does not exist: /no/such/folder");
    await page.eval("document.querySelector('[name=dir]').select()");
    await page.type("/tmp");
    await page.press("Enter");
    await shows("#a-name", "Tidy the notes");
    await shows("#timeline", "Finished");
    assert.equal(await page.eval("document.querySelector('dialog[open]')"), null);
    const id = await page.eval("openId()");
    const events = await daemon.call("GET", `/api/agents/${id}/events`);
    await story();
    assert.equal(await page.eval("document.querySelectorAll('.steps ol > li').length"), events.filter((e) => ["tool", "think"].includes(e.kind)).length);
    assert.equal(await page.eval("document.querySelectorAll('.answer').length"), 1);
    await page.press("r");
    await page.type("Once more [steps 2] [pace 30]");
    await page.press("Enter");
    await until("a second turn", async () => (await page.eval("document.querySelectorAll('.ended').length")) === 2);
    assert.equal(await page.eval("document.querySelector('#reply-text').value"), "");
    await page.press("Escape");
    await page.press("Escape");
    await until("the start screen", async () => (await page.eval("document.body.dataset.view")) === "home");
  },

  async "arrow keys and Enter move between agents, Escape comes back to the same row"() {
    for (const name of ["First", "Second", "Third"]) await reaches((await daemon.agent(name, "[steps 1] [pace 1]")).id, "idle");
    await until("the rows", async () => (await page.eval("document.querySelectorAll('#resting .row').length")) >= 4);
    await page.eval("document.querySelector('.row').focus()");
    await page.press("ArrowDown");
    const name = await page.eval("document.activeElement.querySelector('.name').textContent");
    await page.press("Enter");
    await shows("#a-name", name);
    await page.press("Escape");
    await until("the list", async () => (await page.eval("openId()")) === "");
    assert.equal(await page.eval("document.activeElement.querySelector('.name')?.textContent"), name);
  },

  async "a question is hard to miss and can be answered on the spot"() {
    const { id } = await daemon.agent("Asker", "Choose for me [ask] [steps 2] [pace 30]");
    await reaches(id, "needs_you");
    await shows("#needs", "How long may a login last");
    assert.match(await page.eval("document.title"), /^\(1\)/);
    await sleep(1500); // the asking turn ends
    await page.eval("document.querySelector('.question textarea').focus()");
    await page.type("Half an ans");
    await show(id); // reading up first keeps what was typed
    await until("the draft", async () => (await page.eval("document.querySelector('#reply-text').value")) === "Half an ans");
    assert.equal(await page.eval("document.querySelector('#needs').hidden"), true);
    await page.press("r");
    await page.type("wer [steps 1] [pace 1]");
    await page.press("Enter");
    await reaches(id, "idle");
    await until("the title", async () => !(await page.eval("document.title")).startsWith("("));
    const asked = (await daemon.call("GET", `/api/agents/${id}/events`)).filter((e) => e.kind === "user").map((e) => e.text);
    assert.deepEqual(asked, ["Choose for me [ask] [steps 2] [pace 30]", "Half an answer [steps 1] [pace 1]"]);
    await show("");
  },

  async "helpers sit under their lead, and the lead says it waits for them"() {
    const { id } = await daemon.agent("Lead", "Split this [helpers 3] [pace 200]");
    await until("three helpers", async () => (await page.eval(`rows.get("${id}")?.helpers.children.length`)) === 3);
    await until("the lead waiting", async () => /Waiting for \d of 3 helpers/.test(await page.eval(`rows.get("${id}").doing.textContent`)), 20);
    await until("the report", async () => (await daemon.call("GET", `/api/agents/${id}/events`)).filter((e) => e.kind === "done").length === 2, 60);
    await show(id);
    await shows("#timeline", "Its helpers reported back");
    await shows("#a-team", "Leads Test writer, Doc reader, Reviewer");
    await show("");
  },

  async "after the daemon dies and returns, nothing is lost or doubled"() {
    const { id } = await daemon.agent("Survivor", "Long work [steps 400] [pace 60]");
    await show(id);
    await until("some steps", async () => (await page.eval(`agents.get("${id}").steps`)) > 12);
    await daemon.kill();
    await shows("#trouble", "Vitals is not answering");
    await daemon.start();
    await until("the page to recover", () => page.eval("document.querySelector('#trouble').hidden"));
    await shows("#timeline", "Cut off when Vitals restarted");
    await daemon.call("POST", `/api/agents/${id}/prompt`, { text: "Go on [steps 8] [pace 30]" });
    await shows("#timeline", "Finished", 15);
    assert.equal(await story(), await freshStory(id));
    await show("");
  },

  async "events that never arrive are noticed and read again"() {
    const { id } = await daemon.agent("Gappy", "Work on [steps 60] [pace 60]");
    await show(id);
    await until("some steps", async () => (await page.eval(`agents.get("${id}").steps`)) > 5);
    await page.eval("window.real = receive; receive = () => {}; 1");
    await sleep(700);
    await page.eval("receive = window.real; 1");
    await shows("#timeline", "Finished", 15);
    assert.equal(await story(), await freshStory(id));
    await show("");
  },

  async "what an agent writes can never run or pose as the page"() {
    const { id } = await daemon.agent("<img src=x onerror=document.title='HACKED'>", "Be nasty [hostile] [steps 6] [pace 1] <script>document.title='HACKED'</script>");
    await show(id);
    await shows("#timeline", "Finished");
    await story();
    await page.eval("for (const d of document.querySelectorAll('.steps details')) d.open = true");
    await sleep(300);
    assert.doesNotMatch(await page.eval("document.title.replace(/<.*>/, '')"), /HACKED/);
    assert.equal(await page.eval("document.querySelectorAll('main :is(img, script, iframe, [onerror])').length"), 0);
    assert.equal(await page.eval("[...document.querySelectorAll('#timeline a')].filter((a) => !/^https?:/.test(a.href)).length"), 0);
    await show("");
  },

  async "stop and delete work, and delete asks twice"() {
    const { id } = await daemon.agent("Stop me", "[steps 100] [pace 200]");
    await reaches(id, "working");
    await show(id);
    await until("the button", () => page.eval("!document.querySelector('#a-stop').hidden"));
    await page.click("#a-stop");
    await reaches(id, "stopped");
    await until("the button", () => page.eval("!document.querySelector('#a-delete').hidden"));
    await page.click("#a-delete");
    await shows("#a-delete", "Delete it and its history?");
    assert.equal(await state(id), "stopped");
    await page.click("#a-delete");
    await until("it to be gone", async () => (await state(id)) === undefined);
    await until("the row to go", async () => !(await page.eval(`rows.has("${id}") || openId() !== ""`)));
  },

  async "accounts can be added, ordered, switched off and removed, and a key never comes back"() {
    await show("accounts");
    await shows("#account-list", "Claude Code");
    await page.click("#add-account");
    await page.click("[value=api]");
    await page.eval("document.querySelector('#edit-account [name=label]').focus()");
    await page.type("My Key!");
    await page.click("#edit-account .primary");
    await shows("#edit-account .problem", "Name the model");
    await page.eval("document.querySelector('#edit-account [name=model]').focus()");
    await page.type("some-model");
    await page.eval("document.querySelector('#edit-account [name=secret]').focus()");
    await page.type("sk-very-secret");
    await page.click("#edit-account .primary");
    await shows("#account-list", "My Key!");
    assert.doesNotMatch(await page.eval("document.documentElement.outerHTML + JSON.stringify(accounts) + [...document.querySelectorAll('input')].map((i) => i.value)"), /sk-very-secret/);
    await page.click('[data-key="up my-key"]');
    await until("the new order", async () => (await daemon.call("GET", "/api/accounts"))[0].id === "my-key");
    await until("the new order on the page", async () => (await page.text("#account-list li")).includes("My Key!"));
    await page.click('[data-key="switch my-key"]');
    await shows("#account-list li", "Switched off");
    await page.click('[data-key="remove my-key"]');
    await page.click('[data-key="remove my-key"]');
    await until("it to be gone", async () => (await daemon.call("GET", "/api/accounts")).length === 1);
    await show("");
  },

  async "an account that reports no cost shows tokens and no price"() {
    daemon.accounts([{ id: "one", kind: "test" }]);
    const { id } = await daemon.agent("Free", "step");
    await show(id);
    await shows("#timeline", "15 tokens");
    assert.doesNotMatch(await page.text("#agent"), /\$|price/);
    daemon.accounts([{ id: "claude", kind: "claude", label: "Claude Code" }]);
    await show("");
  },

  async "a browser that is not logged in is told what to do"() {
    const stranger = await Page.open(`http://127.0.0.1:${PORT}/`);
    await until("the message", async () => (await stranger.text("#trouble")).includes("Open Vitals with the `vitals` command"));
    await stranger.close();
  },

  async "nothing sticks out sideways on a phone, and every screen can be reached"() {
    await page.size(390, 844);
    const wide = () => page.eval("[...document.querySelectorAll('body *')].filter((e) => e.offsetParent && e.getBoundingClientRect().right > innerWidth + 1 && !e.closest('.wide, .vh')).map((e) => e.id || e.className || e.tagName).join()");
    const id = await page.eval("[...agents.values()].find((a) => a.name === 'Lead').id");
    for (const screen of ["", "latest", "accounts", id]) {
      await show(screen);
      await sleep(400);
      assert.equal(await wide(), "", `screen "${screen}"`);
    }
    await page.click("#agent .back");
    await until("the list", () => page.eval("document.querySelector('#list').offsetParent !== null"));
    await page.size(1440, 900);
  },
};

const wanted = process.argv[2] ?? "";
let failed = 0;
await daemon.start();
page = await Page.open(`http://127.0.0.1:${PORT}/?key=${daemon.key}`);
try {
  for (const [name, test] of Object.entries(tests)) {
    if (!name.includes(wanted)) continue;
    try {
      await test();
      assert.deepEqual(page.errors, []);
      console.log(`ok    ${name}`);
    } catch (e) {
      failed++;
      console.log(`FAIL  ${name}\n      ${e.message.slice(0, 1500)}`);
      if (process.env.SHOTS) await page.shot(`${process.env.SHOTS}/fail-${failed}.png`);
      page.errors.length = 0;
      await page.press("Escape");
      await page.eval("document.querySelector('dialog[open]')?.close(); location.hash = ''");
    }
  }
} finally {
  await page.close();
  await daemon.end();
}
console.log(failed ? `${failed} failed` : "all good");
process.exitCode = failed ? 1 : 0;
