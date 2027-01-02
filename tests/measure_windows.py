"""What one window of the app costs, each situation on its own: processor time, wakes, bytes to the terminal and memory. A small
stand-in for the background part sends made-up chats, so nothing else of Vitals is in the numbers and every run gets the same. macOS only.
Usage: ./build.sh && python3 tests/measure_windows.py [--runs 3] [--seconds 20] [--program PATH] [--only WORD] [--profile FILE]"""
import argparse, ctypes, fcntl, hmac, http.server, json, os, pty, re, select, shutil, signal, statistics, struct, subprocess, sys, tempfile, termios, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ask = argparse.ArgumentParser()
ask.add_argument("--runs", type=int, default=3)
ask.add_argument("--seconds", type=float, default=20)
ask.add_argument("--program", default=f"{ROOT}/vitals")
ask.add_argument("--only", default="")
ask.add_argument("--profile", default="", help="folder for a report of `sample` for each situation")
want = ask.parse_args()

# What a usual terminal answers when it is asked at the start.
ANSWERS = ((rb"\x1b\[0?c", b"\x1b[?62;22c"), (rb"\x1b\[>0?c", b"\x1b[>1;10;0c"), (rb"\x1b\[\?u", b"\x1b[?0u"), (rb"\x1b\]10;\?(?:\x07|\x1b\\)", b"\x1b]10;rgb:ffff/ffff/ffff\x1b\\"),
           (rb"\x1b\]11;\?(?:\x07|\x1b\\)", b"\x1b]11;rgb:0000/0000/0000\x1b\\"), (rb"\x1b\[\?2026\$p", b"\x1b[?2026;2$y"))
libc = ctypes.CDLL(None)
ticks = (ctypes.c_uint32 * 2)()
libc.mach_timebase_info(ticks)
SETTINGS = {"slots": 8, "model": "", "effort": "", "mode": "auto", "awake": True, "calm": True, "hints": True, "motion": True, "work": "closed", "widgets": "", "team": "top", "panes": "off", "panes_most": 2, "updates": "off",
            "agents": [], "notify": {"need": False, "failed": False, "done": False, "helpers": False}, "theme": {}, "keys": {}}
KEY = "made-up"


def now():
    return int(time.time() * 1000)


def usage(pid):
    """Seconds of the program itself and of the system for it, wakes, instructions and memory in MB. See `rusage_info_v4` in sys/resource.h."""
    info = (ctypes.c_uint64 * 64)()
    assert libc.proc_pid_rusage(pid, 4, info) == 0
    u, ms = info[2:], ticks[0] / ticks[1] / 1e6
    return {"own": u[0] * ms, "system": u[1] * ms, "wakes": u[2] + u[3], "instructions": u[29], "memory": u[7] / 1024 ** 2}


class Background(http.server.ThreadingHTTPServer):
    """Speaks as much of what the background part speaks as a window needs."""
    daemon_threads = True

    def __init__(self, agents, history, settings):
        super().__init__(("127.0.0.1", 0), Handler)
        self.agents, self.history, self.settings, self.windows = {a["id"]: a for a in agents}, history, {**SETTINGS, **settings}, []
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def send(self, name, data):
        frame = f"event: {name}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n".encode()
        for w in list(self.windows):
            try:
                w.write(frame)
            except OSError:
                self.windows.remove(w)

    def tell(self, id, kind, change=None, saved=True, **more):
        """One event of an agent, and its record after one that is saved, as `save_and_show` in daemon/work.blood does."""
        a = self.agents[id]
        a["last_seq"] += saved
        a.update({"heard": now(), "updated": now(), **(change or {})})
        e = {"seq": a["last_seq"], "ts": now(), "agent": id, "kind": kind, **more, "ok": True, "tokens_in": 0, "tokens_out": 0, "tokens_cached": 0, "cost_micros": 0, "size": 0, "window": 0}
        if saved:
            self.history.setdefault(id, []).append(e)
        self.send("event", e)
        if saved:
            self.send("agent", a)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    wbufsize = 0

    def log_message(self, *args): pass

    def answer(self, data):
        out = json.dumps(data, separators=(",", ":")).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.answer({})

    def do_GET(self):
        s, (path, _, query) = self.server, self.path.partition("?")
        asked = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
        if path.startswith("/hello/"):  # proves that it knows the key, see `proof_of` in core/home.blood
            out = hmac.new(KEY.encode(), f"vitals {s.server_address[1]} {path[7:]}".encode(), "sha256").hexdigest().encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
        elif path == "/api/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Connection", "close")
            self.end_headers()
            s.windows.append(self.wfile)
            while self.wfile in s.windows:
                time.sleep(0.5)
        elif path == "/api/state":
            self.answer({"agents": list(s.agents.values()), "slots": 8, "puts_off": True})
        elif path.endswith("/events"):
            all = s.history.get(path.split("/")[3], [])
            if "before" in asked:
                self.answer([e for e in all if e["seq"] < int(asked["before"])][-int(asked["limit"]):])
            else:
                self.answer([e for e in all if e["seq"] > int(asked.get("after", 0))][-2000:])
        elif path == "/api/config":
            self.answer(s.settings)
        elif path == "/api/widgets":
            spent = {"tokens_in": 10, "tokens_out": 5, "tokens_cached": 0}
            self.answer({"limits": [{"id": "one", "label": "", "kind": "test", "state": "ready", "resets": 0, "windows": []}], "spend": {"since": "2027-01-02", "today": spent, "week": spent, "days": [], "accounts": []}})
        else:
            self.answer({"/api/updates": {"now": "0.1.2", "releases": [], "source": "", "reached": False}, "/api/models": {"models": [], "efforts": []}}.get(path, []))


def agent(id, name, state="idle", age=60, **more):
    at = now() - age * 1000
    busy = {"phase": "thinks", "phase_from": at, "doing": "Thinking", "beats": "r0e2x3", "beat_from": at} if state == "working" else {"phase": "", "phase_from": at, "doing": "Finished", "beats": "r0x3", "beat_from": at}
    return {"id": id, "name": name, "dir": os.path.realpath("/tmp"), "parent": "", "state": state, **busy, "phase_of": "", "heard": now(), "mode": "auto", "asked_by": "you", "created": at, "updated": now(), "turn_started": at,
            "worked_ms": 1000, "last_seq": 0, "turns": 1, "steps": 2, "tokens_in": 1000, "tokens_out": 500, "account": "one", "size": 30000, "window": 200000, "ran_on": "claude-opus-5-6", **more}


def talk(id, size, ends=True):
    """A conversation of about `size` bytes: requests, changes, commands and answers. Without `ends` its last turn goes on."""
    out, written = [], 0

    def add(kind, **more):
        nonlocal written
        out.append({"seq": len(out) + 1, "ts": now() - 60_000, "agent": id, "kind": kind, **more, "ok": True})
        written += len(json.dumps(out[-1]))

    while True:
        n = len(out)
        add("user", text=f"Request {n}: make the total right and test it", why="you")
        add("tool", tool="Edit", call=f"e{n}", text="Edit", detail=json.dumps({"file_path": "/tmp/price.py", "old_string": "a line of code\n" * 20, "new_string": "another line\n" * 20}))
        add("result", tool="Edit", call=f"e{n}", detail="ok")
        for i in range(5):
            add("tool", tool="Bash", call=f"b{n}-{i}", text="Bash", detail=json.dumps({"command": "make test"}))
            add("result", tool="Bash", call=f"b{n}-{i}", detail="a line of output\n" * 200)
        if written >= size and not ends:
            return out
        add("say", text="It is **right** now, and `price.py` has a test.\n\n" + "- a point that goes on in the next line of a narrow window, as they often do\n" * 8)
        add("done", text="Finished")
        if written >= size:
            return out


class Window:
    def __init__(self, program, port, home, view):
        self.out, self.bytes, self.writes, self.stop = b"", 0, 0, False
        os.makedirs(f"{home}/data", mode=0o700)
        for name, text in (("key", KEY), ("accounts.json", '[{"id": "one", "kind": "test"}]'), ("view.json", json.dumps({"told": ["welcome", "steps", "agents", "pane"], "version": "0.1.2", **view}))):
            with open(f"{home}/data/{name}", "w") as f:
                f.write(text)
            os.chmod(f"{home}/data/{name}", 0o600)
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
            os.chdir("/tmp")
            os.execve(program, ["vitals", "--port", str(port)], {"PATH": "/usr/bin:/bin", "HOME": home, "TERM": "xterm-256color", "COLORTERM": "truecolor", "VITALS_HOME": f"{home}/data", "VITALS_NOTIFY": "off"})
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()

    def read(self):
        asked = 0
        while not self.stop:
            if not select.select([self.fd], [], [], 0.2)[0]:
                continue
            try:
                piece = os.read(self.fd, 65536)
            except OSError:
                return
            self.bytes += len(piece)
            self.writes += 1
            self.out = (self.out + piece)[-400_000:]
            if asked < 20_000:
                asked += len(piece)
                for q, a in ANSWERS:
                    for _ in re.findall(q, piece):
                        os.write(self.fd, a)

    def shows(self, text):
        until = time.time() + 20
        plain = re.compile(rb"\x1b\][^\x07\x1b]*(\x07|\x1b\\)|\x1b\[[0-9;:?<>=]*[ -/]*[@-~]|\x1b.|\s")
        while text.replace(" ", "").encode() not in plain.sub(b"", self.out):
            assert time.time() < until, f"{text} never showed: {plain.sub(b'', self.out)[-600:].decode(errors='replace')}"
            time.sleep(0.1)

    def close(self):
        self.stop = True
        self.reader.join()
        os.kill(self.pid, signal.SIGKILL)
        os.close(self.fd)
        os.waitpid(self.pid, 0)


def nothing(b, i): pass


def alive(id):
    """The sign of life of an engine that thinks, every 5 seconds. The step is 100 ms."""
    return lambda b, i: i % 50 or b.tell(id, "phase", saved=False, why="alive")


def steps(id, every=5):
    """A command each second: it starts, prints 3.4 KB, and the model is asked again."""
    def go(b, i):
        n = i // (2 * every)
        if i % (2 * every) == 0:
            b.tell(id, "tool", {"phase": "runs", "phase_from": now(), "doing": "Running make test", "steps": n}, tool="Bash", text="Bash", call=f"s{n}", detail=json.dumps({"command": "make test"}))
        elif i % (2 * every) == every:
            b.tell(id, "result", {"phase": "asks", "phase_from": now()}, tool="Bash", call=f"s{n}", detail="a line of output\n" * 200)
            b.tell(id, "phase", {"phase": "thinks", "phase_from": now()}, saved=False, why="thinks")
    return go


def words(id, size=2_000):
    """An answer that comes in, 30 pieces a second. At `size` letters it is done, and the next one begins."""
    so_far = [""]

    def go(b, i):
        for _ in range(3):
            piece = "one more word of it " if len(so_far[0]) % 7 else "and the line ends.\n\n"
            so_far[0] += piece
            b.tell(id, "delta", {"phase": "writes"}, saved=False, text=piece)
            time.sleep(0.03)
        if len(so_far[0]) > size:
            b.tell(id, "say", text=so_far[0])
            so_far[0] = ""
    return go


def long_day(id):
    """All that a window hears in hours: 900 commands within 4 seconds, and then nothing but signs of life."""
    def go(b, i):
        for n in range(i * 25, i * 25 + 25 if i < 36 else 0):
            b.tell(id, "tool", {"phase": "runs", "steps": n}, tool="Bash", text="Bash", call=f"d{n}", detail=json.dumps({"command": "make test"}))
            b.tell(id, "result", {"phase": "thinks", "phase_from": now()}, tool="Bash", call=f"d{n}", detail="a line of output\n" * 200)
        alive(id)(b, i)
    return go


def both(*all):
    return lambda b, i: [one(b, i) for one in all] and None


def situations():
    """Name: agents, their histories, what happens every 100 ms, settings, and what the window had open."""
    short, long = lambda id, **k: talk(id, 1, **k), lambda id, **k: talk(id, 6e6, **k)
    me, busy = agent("me", "My chat"), agent("me", "My chat", "working")
    yield "at rest, short chat", [me], {"me": short("me")}, nothing, {}, {}
    yield "at rest, chat of 6 MB", [me], {"me": long("me")}, nothing, {}, {}
    yield "another chat works, short chat", [me, agent("x", "Another", "working")], {"me": short("me"), "x": short("x", ends=False)}, both(steps("x"), words("x")), {}, {}
    yield "another chat works, chat of 6 MB", [me, agent("x", "Another", "working")], {"me": long("me"), "x": short("x", ends=False)}, both(steps("x"), words("x")), {}, {}
    yield "its agent thinks", [busy], {"me": short("me", ends=False)}, alive("me"), {}, {}
    yield "its agent thinks, chat of 6 MB", [busy], {"me": long("me", ends=False)}, alive("me"), {}, {}
    yield "its agent thinks, no motion", [busy], {"me": short("me", ends=False)}, alive("me"), {"motion": False}, {}
    yield "its agent runs commands", [busy], {"me": short("me", ends=False)}, steps("me"), {}, {}
    yield "its answer comes in", [busy], {"me": short("me", ends=False)}, words("me"), {}, {}
    yield "its agent thinks, after 900 commands in this window", [busy], {"me": short("me", ends=False)}, long_day("me"), {}, {}
    helpers = [agent(f"h{i}", f"Helper {i}", "working", parent="me") for i in range(4)]
    yield "4 helpers work", [me, *helpers], {"me": short("me"), **{h["id"]: short(h["id"], ends=False) for h in helpers}}, both(*[steps(h["id"], 10) for h in helpers]), {}, {}
    yield "50 agents in the list", [me, *[agent(f"a{i}", f"Page {i} of the shop") for i in range(49)]], {"me": short("me")}, nothing, {}, {"list": True}
    at_work = [agent(f"w{i}", f"Worker {i}", "working") for i in range(8)]
    yield "50 agents in the list, 8 work", [me, *at_work, *[agent(f"a{i}", f"Page {i} of the shop") for i in range(41)]], {"me": short("me")}, both(*[steps(w["id"], 10) for w in at_work]), {}, {"list": True}


def run(agents, history, happens, settings, view, report=""):
    agents, history = json.loads(json.dumps(agents)), {k: list(v) for k, v in history.items()}
    for a in agents:
        a["last_seq"] = len(history.setdefault(a["id"], []))
    home, b = tempfile.mkdtemp(prefix="vitals-window-"), Background(agents, history, settings)
    w = Window(want.program, b.server_address[1], home, {"agent": "me", **view})
    try:
        w.shows("My chat")
        begun, i, before = time.time(), 0, None
        while True:
            # Some seconds to settle, then the time that counts.
            passed = time.time() - begun
            if before is None and passed > 5:
                before = {**usage(w.pid), "bytes": w.bytes, "writes": w.writes, "at": time.time()}
                if report:
                    subprocess.Popen(["sample", str(w.pid), str(int(want.seconds) - 2), "1", "-file", report], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if passed > 5 + want.seconds:
                break
            happens(b, i)
            i += 1
            time.sleep(max(0, begun + i / 10 - time.time()))
        after = {**usage(w.pid), "bytes": w.bytes, "writes": w.writes, "at": time.time()}
        per = 60 / (after["at"] - before["at"])
        return {k: (after[k] - before[k]) * per for k in ("own", "system", "wakes", "instructions", "bytes", "writes")} | {"memory": after["memory"]}
    finally:
        w.close()
        b.windows.clear()
        b.shutdown()
        b.server_close()
        shutil.rmtree(home, ignore_errors=True)


print("| A window, 120 x 40 | Processor time a minute | own + system | Instructions a minute | Wakes a second | Pictures a second | KB to the terminal a second | Memory |\n|---|---|---|---|---|---|---|---|")
for n, (name, *what) in enumerate(situations()):
    if want.only not in name:
        continue
    runs = [run(*what, report=f"{want.profile}/{n}.txt" if want.profile and i == 0 else "") for i in range(want.runs)]
    m = {k: statistics.median(r[k] for r in runs) for k in runs[0]}
    each = " ".join(f"{r['own'] + r['system']:.0f}" for r in runs)
    print(f"| {name} | {statistics.median(r['own'] + r['system'] for r in runs):.0f} ms ({each}) | {m['own']:.0f} + {m['system']:.0f} ms | {m['instructions'] / 1e6:.0f} M | {m['wakes'] / 60:.0f} | {m['writes'] / 60:.1f} | {m['bytes'] / 60 / 1024:.1f} | {m['memory']:.1f} MB |", flush=True)
