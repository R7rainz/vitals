"""Compares Vitals with plain Claude Code: the same real task, then opening and memory. The task costs a little, so it is run by hand.
Usage: ./build.sh && python3 tests/compare.py [task|open]... Settings: VITALS_TEST_MODEL, VITALS_RUNS (3)
`as installed` is Claude Code with whatever this person added to it. `no add-ons` is the same program in its safe mode."""
import json, os, re, signal, statistics, subprocess, sys, tempfile, time, urllib.request

from tui_test import PORT, ROOT, App, squeeze

MODEL = os.environ.get("VITALS_TEST_MODEL", "claude-haiku-5-5")
RUNS = int(os.environ.get("VITALS_RUNS", "3"))
PLAIN = {"Claude Code, as installed": [], "Claude Code, no add-ons": ["--safe-mode"]}
TASK = "Shipping should be free from 5 items on, but 5 items still cost 49. Fix it in price.py and prove that it works."
QUIET = "vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n"


def shop():
    work = tempfile.mkdtemp(prefix="vitals-compare-")
    with open(f"{work}/price.py", "w") as f:
        f.write('def price(quantity):\n    return quantity * 99\n\n\ndef shipping(quantity):\n    """Free from 5 items on."""\n    return 0 if quantity > 5 else 49\n')
    for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one"]):
        subprocess.run(["git", "-C", work, *args], check=True)
    return work


def right(work):
    test = "from price import *; assert [shipping(n) for n in (1, 4, 5, 6)] == [49, 49, 0, 0] and price(2) == 198"
    return subprocess.run([sys.executable, "-B", "-c", test], cwd=work, capture_output=True).returncode == 0


def new_home():
    home = tempfile.mkdtemp(prefix="vitals-compare-home-")
    os.mkdir(f"{home}/data", 0o700)
    with open(f"{home}/data/vitals.lua", "w") as f:
        f.write(QUIET)
    return home


def call(home, path, body=None):
    with open(f"{home}/data/key") as f:
        head = {"Authorization": f"Bearer {f.read()}"}
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data, head), timeout=10) as r:
        return json.loads(r.read())


def with_vitals(home, work):
    id = call(home, "/api/agents", {"name": "Compare", "dir": work, "model": MODEL, "prompt": TASK})["id"]
    while True:
        a = next(a for a in call(home, "/api/state")["agents"] if a["id"] == id)
        if a["state"] not in ("queued", "working"):
            return a["tokens_in"], a["tokens_out"], a["cost_micros"] / 1e6
        time.sleep(0.05)


def with_claude(flags, work):
    cmd = ["claude", "-p", TASK, "--model", MODEL, "--permission-mode", "auto", "--output-format", "json", *flags]
    got = json.loads(subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300).stdout)
    u = got["usage"]
    read = u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"]
    return read, u["output_tokens"], got["total_cost_usd"]


def task():
    home = new_home()
    server = subprocess.Popen([f"{ROOT}/vitals", "serve", "--port", str(PORT)], env={**os.environ, "VITALS_HOME": f"{home}/data"}, stderr=subprocess.DEVNULL)
    time.sleep(1)
    ways = {"Vitals": lambda work: with_vitals(home, work), **{n: lambda work, f=f: with_claude(f, work) for n, f in PLAIN.items()}}
    seen = {name: [] for name in ways}
    try:
        for _ in range(RUNS):  # in turns, so a slow minute at the provider hits all of them
            for name, way in ways.items():
                work, began = shop(), time.time()
                used = way(work)
                seen[name].append((time.time() - began, *used, right(work)))
    finally:
        server.terminate()
        server.wait(15)
    print(f"One bug fixed and proven, {MODEL}, {RUNS} runs each, the middle one shown\n\n| | Right | Time | Tokens read | Tokens written | Price |\n|---|---|---|---|---|---|")
    for name, runs in seen.items():
        took, read, wrote, price = (statistics.median(r[i] for r in runs) for i in range(4))
        print(f"| {name} | {sum(r[4] for r in runs)} of {RUNS} | {took:.1f} s | {read:,.0f} | {wrote:,.0f} | ${price:.4f} |")


def family(pid):
    """A process and everything it started: their ids, and their memory in MB."""
    rows = [r.split() for r in subprocess.run(["ps", "-axo", "pid=,ppid=,rss="], capture_output=True, text=True).stdout.splitlines()]
    ours, size = {str(pid)}, 0
    while len(ours) != size:
        size = len(ours)
        ours |= {p for p, parent, _ in rows if parent in ours}
    if sys.platform != "darwin":
        return [int(p) for p in ours], sum(int(rss) for p, _, rss in rows if p in ours) / 1024
    # `ps` leaves out what a busy Mac has squeezed or moved to the disk, which made five chats look smaller than one.
    told = subprocess.run(["footprint", "--noCategories", *ours], capture_output=True, text=True).stdout
    sizes = re.findall(r"^\s*phys_footprint: ([\d.]+) (B|KB|MB|GB)", told, re.M)
    assert len(sizes) > 0, told
    return [int(p) for p in ours], sum(float(n) * {"B": 1 / 1024 ** 2, "KB": 1 / 1024, "MB": 1, "GB": 1024}[unit] for n, unit in sizes)


class Plain(App):
    """Claude Code in a pretend terminal, with the person's own login. Nothing is typed, so nothing is sent."""
    def __init__(self, flags, work):
        import pty
        self.size, self.out = (40, 120), ""
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(work)
            os.execvp("claude", ["claude", *flags])
        self.resize(40)

    def close(self):
        ids = family(self.pid)[0]  # its helpers would live on
        super().close()
        for p in ids:
            try:
                os.kill(p, signal.SIGKILL)
            except ProcessLookupError:
                pass


def first_text(app):
    """Seconds until there is something to read on the screen."""
    began = time.time()
    while len(squeeze(app.out)) < 20 and time.time() < began + 30:
        app.read(0.01)
    return time.time() - began


def opening():
    print("\nOpening and memory at rest\n\n| | Text on the screen after | Memory, 1 chat | Memory, 5 chats |\n|---|---|---|---|")
    home = new_home()
    with open(f"{home}/data/accounts.json", "w") as f:
        json.dump([{"id": "one", "kind": "test"}], f)
    first = App(home, width=120, height=40)  # starts the daemon, which every later start finds running
    first.read(3)
    first.close()
    server = int(subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{PORT}", "-sTCP:LISTEN"], capture_output=True, text=True).stdout.split()[0])
    sizes = []
    for chats in (1, 5):
        while len(call(home, "/api/state")["agents"]) < chats:
            call(home, "/api/agents", {"name": "Chat", "dir": home, "prompt": "step"})
        time.sleep(2)
        app = App(home, width=120, height=40)
        took = first_text(app) if chats == 1 else took
        app.read(8)
        sizes.append(family(app.pid)[1] + family(server)[1])
        app.close()
    os.kill(server, signal.SIGTERM)
    print(f"| Vitals | {took * 1000:.0f} ms | {sizes[0]:.0f} MB | {sizes[1]:.0f} MB |", flush=True)
    for name, flags in PLAIN.items():
        apps, sizes = [], []
        for chats in (1, 5):
            while len(apps) < chats:
                apps.append(Plain(flags, shop()))
                took = first_text(apps[-1]) if len(apps) == 1 else took
            for app in apps:
                app.read(8 / chats)
            sizes.append(sum(family(a.pid)[1] for a in apps))
        for app in apps:
            app.close()
        print(f"| {name} | {took * 1000:.0f} ms | {sizes[0]:.0f} MB | {sizes[1]:.0f} MB |", flush=True)


for part in sys.argv[1:] or ["task", "open"]:
    {"task": task, "open": opening}[part]()
