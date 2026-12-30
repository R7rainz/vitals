"""Measures memory and processor use of the app and of Vitals itself, with the built-in test engine. No AI account needed.
Usage: ./build.sh && python3 tests/measure.py [--runs 3] [--seconds 20] [--start] [--flood STEPS] [--keys TURNS]
Prints one table row per situation, the median of all runs, with the load of the computer beside it (`uptime`, one minute).
`--start` measures how long the app takes until it shows a letter that was typed, with and without a running Vitals.
`--flood` has one open agent take that many steps, and prints memory as they pass.
`--keys` measures how long a letter typed into the message box takes to show, after a conversation of that many turns."""
import argparse, json, os, select, signal, statistics, subprocess, tempfile, time, urllib.request

from tui_test import PORT, ROOT, App, squeeze

ask = argparse.ArgumentParser()
ask.add_argument("--runs", type=int, default=3)
ask.add_argument("--seconds", type=float, default=20)
ask.add_argument("--start", action="store_true")
ask.add_argument("--flood", type=int, default=0)
ask.add_argument("--keys", type=int, default=0)
want = ask.parse_args()


def call(home, method, path, body=None):
    with open(f"{home}/data/key") as f:
        head = {"Authorization": f"Bearer {f.read()}"}
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data, head, method=method), timeout=10) as r:
        return json.loads(r.read())


def daemon():
    out = subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{PORT}", "-sTCP:LISTEN"], capture_output=True, text=True).stdout
    return int(out.split()[0])


def use(pid):
    """`(memory in MB, processor seconds so far)`"""
    rss, spent = subprocess.run(["ps", "-o", "rss=,time=", "-p", str(pid)], capture_output=True, text=True).stdout.split()
    parts = [float(p) for p in spent.split(":")]
    return int(rss) / 1024, sum(p * 60 ** i for i, p in enumerate(reversed(parts)))


def write_history(home, turns):
    """A conversation on the disk with answers, edits and commands, in the folder the app starts in."""
    events = []

    def add(kind, **more):
        events.append({"seq": len(events) + 1, "ts": 1_700_000_000_000 + len(events) * 1000, "agent": "long", "kind": kind, **more})

    for i in range(turns):
        add("user", text=f"Request {i}: make the total right and test it", why="you")
        add("tool", tool="Edit", call=f"e{i}", text="Edit", detail=json.dumps({"file_path": "/tmp/price.py", "old_string": "a line of code\n" * 20, "new_string": "a line of code\n" * 10 + "another line\n" * 10}))
        add("result", tool="Edit", call=f"e{i}", detail="ok")
        add("tool", tool="Bash", call=f"b{i}", text="Bash", detail=json.dumps({"command": "python3 -m unittest"}))
        add("result", tool="Bash", call=f"b{i}", detail="a line of output\n" * 60)
        add("say", text="It is **right** now, and `price.py` has a test.\n\n" + "- a point that is long enough to go on in the next line of a narrow window, as they often do\n" * 8)
        add("done", text="Finished")
    os.makedirs(f"{home}/data/agents/long", mode=0o700)
    with open(f"{home}/data/agents/long/events.jsonl", "w") as f:
        f.writelines(json.dumps(e) + "\n" for e in events)
    with open(f"{home}/data/agents/long/agent.json", "w") as f:
        json.dump({"id": "long", "name": "Long talk", "dir": os.path.realpath("/tmp"), "state": "idle", "turns": turns, "last_seq": len(events), "created": 1, "updated": events[-1]["ts"]}, f)


def start(size, turns=0):
    home = tempfile.mkdtemp(prefix="vitals-measure-")
    os.mkdir(f"{home}/data", 0o700)
    with open(f"{home}/data/accounts.json", "w") as f:
        json.dump([{"id": "one", "kind": "test"}], f)
    with open(f"{home}/data/vitals.lua", "w") as f:
        f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
    if turns:
        write_history(home, turns)
    app = App(home, width=size[0], height=size[1])
    app.read(3)
    return home, app


def new(home, name, prompt):
    return call(home, "POST", "/api/agents", {"name": name, "dir": home, "prompt": prompt})["id"]


def wait(home, app, state, count):
    until = time.time() + 60
    while sum(a["state"] == state for a in call(home, "GET", "/api/state")["agents"]) < count:
        app.read(0.2)
        assert time.time() < until, f"not {count} agents {state}"


def end(app):
    server = daemon()
    app.close()
    os.kill(server, signal.SIGKILL)
    time.sleep(0.5)


def load():
    return f"{os.getloadavg()[0]:.0f}"


def row(size, agents, working):
    runs = [use_of(size, agents, working) for _ in range(want.runs)]
    app, app_cpu, server, server_cpu, sent = (statistics.median(r[i] for r in runs) for i in range(5))
    print(f"| {size[0]}x{size[1]} | {agents} | {working} | {app:.1f} MB | {app_cpu:.2f}% | {server:.1f} MB | {server_cpu:.2f}% | {sent:.1f} KB/s | {load()} |", flush=True)


def use_of(size, agents, working):
    """Memory in MB and processor in percent of one core for the app, the same for Vitals, and KB sent to the terminal each second."""
    home, app = start(size)
    for i in range(agents - working):
        new(home, f"Page {i} of the shop", "step " * 20)
    wait(home, app, "idle", agents - working)
    for i in range(working):
        new(home, f"Worker {i}", "step slow " * 600)
    wait(home, app, "working", working)
    app.read(3)
    server = daemon()
    before, sent = (use(app.pid), use(server)), len(app.out)
    began = time.time()
    app.read(want.seconds)
    after, took = (use(app.pid), use(server)), time.time() - began
    if took > want.seconds + 5:  # the computer slept or held this up, so the numbers mean nothing
        end(app)
        return use_of(size, agents, working)
    cells = []
    for (_, was), (memory, now) in zip(before, after):
        cells += [memory, (now - was) / took * 100]
    cells.append((len(app.out) - sent) / took / 1024)
    end(app)
    return cells


def starts():
    """From the start of the program until it shows a letter typed into the message box."""
    print(f"Size of the program: {os.path.getsize(f'{ROOT}/vitals') / 1e6:.1f} MB\n")
    print("| Start of the app | Usual | Slowest | Load |\n|---|---|---|---|")
    home, app = start((80, 24), 50)
    for name, fresh in (("Vitals runs already", False), ("Vitals has to start too", True)):
        took = []
        for i in range(max(want.runs, 10)):
            app.close()
            if fresh:
                os.kill(daemon(), signal.SIGKILL)
                time.sleep(0.3)
            began = time.perf_counter()
            app = App(home, width=80, height=24, words=["-c"])
            while "astheyoftendo" not in squeeze(app.out):  # the end of its newest answer, so the conversation is there
                app.read(0.005)
                assert time.perf_counter() < began + 30, app.screen()
            shows_after(app, chr(0x4E00 + i))
            took.append((time.perf_counter() - began) * 1000)
        print(f"| {name} | {statistics.median(took):.0f} ms | {max(took):.0f} ms | {load()} |", flush=True)
    end(app)


def flood(steps):
    home, app = start((200, 60))
    id = new(home, "Flood", "step " * steps)
    seen = 0
    while seen < steps:
        app.read(1)
        app.out = ""
        seen = next(a for a in call(home, "GET", "/api/state")["agents"] if a["id"] == id)["steps"]
        print(f"{seen} steps: app {use(app.pid)[0]:.0f} MB, Vitals {use(daemon())[0]:.0f} MB", flush=True)
    app.read(3)
    print(f"at rest: app {use(app.pid)[0]:.0f} MB and {use(app.pid)[1]:.1f} s, Vitals {use(daemon())[0]:.0f} MB and {use(daemon())[1]:.1f} s")
    end(app)


def shows_after(app, letter):
    """Milliseconds until the letter is in what the app draws."""
    began = time.perf_counter()
    os.write(app.fd, letter.encode())
    got = ""
    while time.perf_counter() < began + 5:
        if select.select([app.fd], [], [], 0.5)[0]:
            got += os.read(app.fd, 65536).decode("utf-8", "replace")
            if letter in squeeze(got):  # without control codes, which have letters of their own
                return (time.perf_counter() - began) * 1000
    raise AssertionError(f"{letter} never showed")


def keys(turns):
    print("| Window | Agents | Working | Turns | Usual | 19 of 20 within | Slowest | Load |\n|---|---|---|---|---|---|---|---|")
    for size in ((80, 24), (200, 60)):
        for agents, working in ((0, 0), (50, 8)):
            home, app = start(size, turns)
            for i in range(agents - working):
                new(home, f"Page {i} of the shop", "step")
            wait(home, app, "idle", agents - working + 1)
            for i in range(working):
                new(home, f"Worker {i}", "step slow " * 600)
            wait(home, app, "working", working)
            app.read(2)
            assert "anarrowwindow" in squeeze(app.out), "the long talk is not on the screen"  # typing in an empty chat is quick
            took = []
            for i in range(200):
                app.read(0.03)  # so nothing drawn before can be taken for the answer
                took.append(shows_after(app, chr(0x4E00 + i)))  # each one only once, so an old one cannot be taken for it
            took.sort()
            print(f"| {size[0]}x{size[1]} | {agents + 1} | {working} | {turns} | {statistics.median(took):.1f} ms | {took[189]:.1f} ms | {took[-1]:.1f} ms | {load()} |", flush=True)
            end(app)


if want.start:
    starts()
elif want.keys:
    keys(want.keys)
elif want.flood:
    flood(want.flood)
else:
    print("| Window | Agents | Working | App memory | App processor | Vitals memory | Vitals processor | Sent to the terminal | Load |\n|---|---|---|---|---|---|---|---|---|")
    for size in ((80, 24), (200, 60)):
        for agents, working in ((0, 0), (12, 0), (12, 8), (50, 0), (50, 8)):
            row(size, agents, working)
