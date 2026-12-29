/// Drives a headless Chrome over its own debugging protocol, so the page checks need nothing installed but
/// Node and Chrome. Also starts a daemon with a throwaway data folder. No check logic here.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, writeFileSync, openSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";

export const ROOT = join(import.meta.dirname, "../..");
export const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

/** Repeats `test` until it gives something true. */
export async function until(what, test, seconds = 10) {
  const end = Date.now() + seconds * 1000;
  for (;;) {
    const got = await test();
    if (got) return got;
    if (Date.now() > end) throw new Error(`waited ${seconds}s for: ${what}`);
    await sleep(50);
  }
}

export class Daemon {
  constructor(port) {
    this.port = port;
    this.home = mkdtempSync(join(tmpdir(), "vitals-page-"));
    this.accounts([{ id: "claude", kind: "claude", label: "Claude Code" }]);
  }
  accounts(all) {
    writeFileSync(join(this.home, "accounts.json"), JSON.stringify(all));
  }
  async start() {
    const env = { ...process.env, VITALS_HOME: this.home, VITALS_CLAUDE: join(import.meta.dirname, "fake_claude.py") };
    this.child = spawn(join(ROOT, "vitals"), ["serve", "--port", String(this.port)], { env, stdio: ["ignore", "ignore", openSync(join(this.home, "log"), "a")] });
    await until("the daemon", () => fetch(`http://127.0.0.1:${this.port}/`).then((r) => r.ok, () => false));
    this.key = readFileSync(join(this.home, "key"), "utf8").trim();
  }
  async kill() {
    const ended = new Promise((done) => this.child.once("exit", done));
    this.child.kill("SIGKILL");
    await ended;
  }
  async call(method, path, body) {
    const reply = await fetch(`http://127.0.0.1:${this.port}${path}`, { method, headers: { Authorization: `Bearer ${this.key}` }, body: body && JSON.stringify(body) });
    return reply.json();
  }
  agent(name, prompt, more) {
    return this.call("POST", "/api/agents", { name, dir: "/tmp", prompt, ...more });
  }
  async end() {
    await this.kill();
    rmSync(this.home, { recursive: true, force: true });
  }
}

const CHROMES = [
  process.env.CHROME,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  join(homedir(), "Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell"),
  "/usr/bin/google-chrome", "/usr/bin/chromium",
];

export class Page {
  static async open(url, { width = 1440, height = 900, dark = false } = {}) {
    const page = new Page();
    page.dir = mkdtempSync(join(tmpdir(), "vitals-chrome-"));
    page.child = spawn(CHROMES.find((c) => c && existsSync(c)), ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${page.dir}`, "--no-first-run", "--disable-extensions", "about:blank"], { stdio: "ignore" });
    const portFile = join(page.dir, "DevToolsActivePort");
    await until("Chrome", () => existsSync(portFile) && readFileSync(portFile, "utf8").includes("\n"), 20);
    const port = readFileSync(portFile, "utf8").split("\n")[0];
    const tab = await until("a tab", async () => (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"));
    page.socket = new WebSocket(tab.webSocketDebuggerUrl);
    await new Promise((done) => (page.socket.onopen = done));
    page.waiting = new Map();
    page.errors = [];
    page.next = 1;
    page.socket.onmessage = (m) => page.#heard(JSON.parse(m.data));
    for (const part of ["Page", "Runtime", "Log", "Network", "Performance"]) await page.send(`${part}.enable`);
    await page.size(width, height);
    await page.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: dark ? "dark" : "light" }] });
    await page.go(url);
    return page;
  }
  #heard(m) {
    if (m.id) {
      const { done, fail } = this.waiting.get(m.id);
      this.waiting.delete(m.id);
      return m.error ? fail(new Error(m.error.message)) : done(m.result);
    }
    if (m.method === "Runtime.exceptionThrown") this.errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
    if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && m.params.entry.source !== "network") this.errors.push(m.params.entry.text);
  }
  send(method, params = {}) {
    const id = this.next++;
    this.socket.send(JSON.stringify({ id, method, params }));
    return new Promise((done, fail) => this.waiting.set(id, { done, fail }));
  }
  async go(url) {
    await this.send("Page.navigate", { url });
    await until("the page", () => this.eval("document.readyState === 'complete'"));
  }
  size(width, height) {
    return this.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
  }
  async eval(code) {
    const { result, exceptionDetails } = await this.send("Runtime.evaluate", { expression: code, awaitPromise: true, returnByValue: true });
    if (exceptionDetails) throw new Error(`${code}: ${exceptionDetails.exception?.description ?? exceptionDetails.text}`);
    return result.value;
  }
  text(selector) {
    return this.eval(`document.querySelector(${JSON.stringify(selector)})?.innerText ?? ""`);
  }
  /** A real mouse click in the middle of the element. */
  async click(selector) {
    const at = await this.eval(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); if (!e) return null; e.scrollIntoView({ block: "nearest" }); const r = e.getBoundingClientRect(); return r.width ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null; })()`);
    if (!at) throw new Error(`nothing to click at ${selector}`);
    for (const type of ["mousePressed", "mouseReleased"]) await this.send("Input.dispatchMouseEvent", { type, ...at, button: "left", clickCount: 1 });
  }
  /** Real key presses: `press("Tab")`, `press("n")`, `press("Tab", 8)` with Shift. */
  async press(key, modifiers = 0) {
    const code = { Enter: 13, Tab: 9, Escape: 27, ArrowUp: 38, ArrowDown: 40, " ": 32 }[key] ?? key.toUpperCase().charCodeAt(0);
    const text = key === "Enter" ? "\r" : key.length === 1 ? key : undefined;
    await this.send("Input.dispatchKeyEvent", { type: "keyDown", key, modifiers, windowsVirtualKeyCode: code, text });
    await this.send("Input.dispatchKeyEvent", { type: "keyUp", key, modifiers, windowsVirtualKeyCode: code });
  }
  type(text) {
    return this.send("Input.insertText", { text });
  }
  async shot(file) {
    const { data } = await this.send("Page.captureScreenshot", { format: "png" });
    writeFileSync(file, Buffer.from(data, "base64"));
  }
  /** Script memory, elements and time spent so far. */
  async cost() {
    await this.send("HeapProfiler.collectGarbage");
    const all = Object.fromEntries((await this.send("Performance.getMetrics")).metrics.map((m) => [m.name, m.value]));
    return { heapMB: +(all.JSHeapUsedSize / 1e6).toFixed(1), elements: await this.eval("document.querySelectorAll('*').length"), taskSeconds: all.TaskDuration };
  }
  async close() {
    const ended = new Promise((done) => this.child.once("exit", done));
    this.child.kill();
    await ended;
    rmSync(this.dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
  }
}
