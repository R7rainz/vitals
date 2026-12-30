"""Measures what a long history costs Vitals, with the built-in test engine. No AI account needed. macOS only: it asks the
system for the highest memory, which looking every few milliseconds would miss.
Usage: ./build.sh && python3 tests/measure_history.py [--runs 3] [--program PATH]
Each row is the median of all runs, with the load of the computer beside it. `--program` takes another build, to compare."""
import argparse, ctypes, json, os, shutil, statistics, subprocess, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("VITALS_TEST_PORT", 7811))
ask = argparse.ArgumentParser()
ask.add_argument("--runs", type=int, default=3)
ask.add_argument("--program", default=f"{ROOT}/vitals")
want = ask.parse_args()
libc = ctypes.CDLL(None)


def memory(pid):
    """`(now, highest since the last call)` in MB."""
    info = (ctypes.c_uint64 * 64)()
    assert libc.proc_pid_rusage(pid, 4, info) == 0
    libc.proc_reset_footprint_interval(pid)
    return info[2 + 7] / 1e6, info[2 + 33] / 1e6  # after a name of 16 bytes: see rusage_info_v4 in sys/resource.h


def history(home, id, size, last):
    """About `size` bytes of requests, steps and what they brought, with `last` as the end."""
    events, written = [], 0

    def add(kind, **more):
        nonlocal written
        events.append(json.dumps({"seq": len(events) + 1, "ts": 1_700_000_000_000 + len(events) * 1000, "agent": id, "kind": kind, **more}) + "\n")
        written += len(events[-1])

    while written < size:
        add("user", text="Make the total right and test it", why="you")
        for i in range(20):
            add("tool", tool="Bash", call=f"c{len(events)}", text="Bash", detail=json.dumps({"command": "make test"}))
            add("result", tool="Bash", call=f"c{len(events) - 1}", detail="a line of output\n" * 400)
        add("say", text="It is right now. " * 20)
        add("done", text="Finished")
    if last:
        add(last, text="Which colour do you want?")
    folder = f"{home}/data/agents/{id}"
    os.makedirs(folder, mode=0o700)
    with open(f"{folder}/events.jsonl", "w") as f:
        f.writelines(events)
    with open(f"{folder}/agent.json", "w") as f:
        json.dump({"id": id, "name": id, "dir": f"{home}/work", "state": "needs_you" if last else "idle", "turns": 1, "last_seq": len(events),
                   "created": 1, "updated": 1_700_000_000_000 + len(events) * 1000}, f)


class Vitals:
    def __init__(self, chats, size, last=""):
        self.home = os.path.realpath(tempfile.mkdtemp(prefix="vitals-history-"))
        os.makedirs(f"{self.home}/data", mode=0o700)
        os.mkdir(f"{self.home}/work")
        subprocess.run("git init -q && echo one > work.txt && git add . && git -c user.name=t -c user.email=t@t commit -qm one", shell=True, cwd=f"{self.home}/work", check=True)
        with open(f"{self.home}/data/accounts.json", "w") as f:
            json.dump([{"id": "one", "kind": "test"}], f)
        with open(f"{self.home}/data/vitals.lua", "w") as f:
            f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
        for i in range(chats):
            history(self.home, f"long{i}", size, last)
        began = time.perf_counter()
        self.proc = subprocess.Popen([want.program, "serve", "--port", str(PORT)], env={**os.environ, "VITALS_HOME": f"{self.home}/data"}, stderr=subprocess.DEVNULL)
        while True:
            try:
                self.call("GET", "/api/state")
                break
            except (OSError, ValueError):
                assert self.proc.poll() is None and time.perf_counter() < began + 60, "Vitals did not start"
                time.sleep(0.002)
        self.start = (time.perf_counter() - began) * 1000

    def call(self, method, path, body=None):
        with open(f"{self.home}/data/key") as f:
            head = {"Authorization": f"Bearer {f.read()}"}
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", body and json.dumps(body).encode(), head, method=method), timeout=60) as r:
            return json.loads(r.read() or b"null")

    def until(self, id, *states):
        end = time.time() + 60
        while next(a["state"] for a in self.call("GET", "/api/state")["agents"] if a["id"] == id) not in states:
            assert time.time() < end, f"{id} is not {states}"
            time.sleep(0.002)

    def turn(self, id, prompt):
        """`(milliseconds, highest memory, memory 15 s later)`"""
        memory(self.proc.pid)
        began = time.perf_counter()
        self.call("POST", f"/api/agents/{id}/prompt", {"text": prompt})
        self.until(id, "idle", "failed")
        took = (time.perf_counter() - began) * 1000
        highest = memory(self.proc.pid)[1]
        time.sleep(15)
        return took, highest, memory(self.proc.pid)[0]

    def close(self):
        self.proc.kill()
        self.proc.wait()
        shutil.rmtree(self.home)


def beside(size):
    """Another chat ends a turn while the long one works in the same folder."""
    v = Vitals(1, size)
    id = v.call("POST", "/api/agents", {"name": "Other", "dir": f"{v.home}/work", "prompt": "step"})["id"]
    v.until(id, "idle")
    v.call("POST", "/api/agents/long0/prompt", {"text": "slow " * 40})
    v.until("long0", "working")
    out = v.turn(id, "edit")
    v.close()
    return out


def itself(size, last=""):
    v = Vitals(1, size, last)
    out = v.turn("long0", "edit")
    v.close()
    return out


def row(name, runs):
    print(f"| {name} | " + " | ".join(f"{statistics.median(r[i] for r in runs):.{d}f} {unit}" for i, (d, unit) in enumerate(((0, "ms"), (1, "MB"), (1, "MB")))) + f" | {os.getloadavg()[0]:.0f} |", flush=True)


print("| What | Time | Highest memory | 15 s later | Load |\n|---|---|---|---|---|")
for size in (1, 6, 45):
    row(f"A turn beside a chat of {size} MB", [beside(size * 1e6) for _ in range(want.runs)])
    row(f"A turn of a chat of {size} MB", [itself(size * 1e6) for _ in range(want.runs)])
    row(f"An answer in a chat of {size} MB", [itself(size * 1e6, "need") for _ in range(want.runs)])
runs = []
for _ in range(want.runs):
    v = Vitals(200, 2e5)
    highest = memory(v.proc.pid)[1]
    time.sleep(15)
    runs.append((v.start, highest, memory(v.proc.pid)[0]))
    v.close()
row("Start with 200 chats of 0.2 MB", runs)
