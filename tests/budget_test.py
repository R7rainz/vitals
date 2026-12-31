"""Fails when Vitals gets larger or slower. It runs the real app and the real background part with the test engine, and compares
what they take with LIMITS. No network and no AI account needed. Usage: ./build.sh && python3 tests/budget_test.py
A limit for memory is about 1.5 times what was measured. One for time is far above it, because a computer on GitHub may be busy:
it finds what got many times slower, not what got a little slower. Raise a limit only when the reason is worth it to a person."""
import ctypes, json, os, re, select, statistics, subprocess, sys, time, unittest

import tui_test
from tui_test import squeeze

MAC = sys.platform == "darwin"
# (Mac, Linux). A Mac counts what belongs to the process alone, Linux also the parts of the program itself that are in use.
LIMITS = {
    "app at rest, MB": (4.5, 7),
    "background at rest, MB": (5, 7),
    "app with 12 idle agents, MB": (5.5, 7.5),
    "background with 12 idle agents, MB": (7.5, 8.5),
    "app with a chat of 6 MB, MB": (19, 63),
    "background with a chat of 6 MB, MB": (12.5, 12.5),
    "background at the end of a turn beside 45 MB, at most, MB": (10, 19),
    "background 15 s after it, MB": (10.5, 11),
    "first text, ms": (100, 100),
    "first text in a terminal that tells no colours, ms": (200, 200),  # the app waits 100 ms for them, ANSWER_MS in tui/run.blood
    "letter under an answer of 1 MB, ms": (20, 20),
    "app at rest, % of a processor": (1, 1),
    "background at rest, % of a processor": (1, 1),
}

if MAC:
    libc = ctypes.CDLL(None)
    ticks = (ctypes.c_uint32 * 2)()
    libc.mach_timebase_info(ticks)


def usage(pid):
    """`rusage_info_v4` of macOS as numbers, after a name of 16 bytes: see sys/resource.h."""
    info = (ctypes.c_uint64 * 64)()
    assert libc.proc_pid_rusage(pid, 4, info) == 0
    return info[2:]


def memory(pid):
    """MB that the process costs now, with what a busy Mac squeezed or moved to the disk. The same as in the comparison with others."""
    if MAC:
        return usage(pid)[7] / 1024 ** 2
    with open(f"/proc/{pid}/smaps_rollup") as f:
        return int(re.search(r"^Pss: +(\d+)", f.read(), re.M)[1]) / 1024


def highest(pid):
    """The most it had since the last call, in MB. The system keeps count, looking often would miss it."""
    if MAC:
        most = usage(pid)[33] / 1024 ** 2
        libc.proc_reset_footprint_interval(pid)
        return most
    with open(f"/proc/{pid}/status") as f:
        most = int(re.search(r"^VmHWM:\s+(\d+)", f.read(), re.M)[1]) / 1024
    with open(f"/proc/{pid}/clear_refs", "w") as f:
        f.write("5")
    return most


def spent(pid):
    """Processor seconds so far."""
    if MAC:
        return sum(usage(pid)[:2]) * ticks[0] / ticks[1] / 1e9
    with open(f"/proc/{pid}/stat") as f:
        return sum(int(n) for n in f.read().rsplit(")", 1)[1].split()[11:13]) / os.sysconf("SC_CLK_TCK")


def history(home, id, size, answer="It is right now."):
    """A conversation of about `size` bytes on the disk: requests, edits, commands and answers. `answer` is the last one."""
    events, written = [], 0

    def add(kind, **more):
        nonlocal written
        events.append(json.dumps({"seq": len(events) + 1, "ts": 1_700_000_000_000 + len(events) * 1000, "agent": id, "kind": kind, **more}) + "\n")
        written += len(events[-1])

    while written < size:
        n = len(events)
        add("user", text=f"Request {n}: make the total right and test it", why="you")
        add("tool", tool="Edit", call=f"e{n}", text="Edit", detail=json.dumps({"file_path": "/tmp/price.py", "old_string": "a line of code\n" * 20, "new_string": "another line\n" * 20}))
        add("result", tool="Edit", call=f"e{n}", detail="ok")
        for i in range(5):
            add("tool", tool="Bash", call=f"b{n}-{i}", text="Bash", detail=json.dumps({"command": "make test"}))
            add("result", tool="Bash", call=f"b{n}-{i}", detail="a line of output\n" * 200)
        add("say", text="It is **right** now, and `price.py` has a test.\n\n" + "- a point that goes on in the next line of a narrow window, as they often do\n" * 8)
        add("done", text="Finished")
    add("user", text="Is it right?", why="you")
    add("say", text=answer)
    add("done", text="Finished")
    os.makedirs(f"{home}/data/agents/{id}", mode=0o700)
    with open(f"{home}/data/agents/{id}/events.jsonl", "w") as f:
        f.writelines(events)
    with open(f"{home}/data/agents/{id}/agent.json", "w") as f:
        json.dump({"id": id, "name": f"The {id} talk", "dir": f"{home}/work", "state": "idle", "turns": 1, "last_seq": len(events), "created": 1, "updated": 1_700_000_000_000 + len(events) * 1000}, f)


class Measure(tui_test.Tui):
    """What tests that measure share. The tests of the app itself run from their own file."""
    vars().update({name: None for name in dir(tui_test.Tui) if name.startswith("test_")})
    typed = 0

    def setUp(self):
        super().setUp()
        with open(f"{self.home}/data/vitals.lua", "a") as f:
            f.write("\nvitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
        os.mkdir(f"{self.home}/work")

    def holds(self, **measured):
        """Prints all, then fails with every one that is over its limit."""
        over = []
        for name, value in measured.items():
            limit = LIMITS[name][0 if MAC else 1]
            print(f"{name}: {value:.1f}, limit {limit}", flush=True)
            if value > limit:
                over.append(f"{name}: {value:.1f} is over the limit of {limit}")
        self.assertFalse(over, "\n".join(over))

    def idle(self, *ids):
        self.until(lambda: all(a["state"] == "idle" for a in self.call("GET", "/api/state")["agents"] if not ids or a["id"] in ids), 120)

    def letters(self, app, count, pause):
        """Milliseconds until each typed letter shows, with `pause` seconds before each, so nothing drawn before is taken for it."""
        took = []
        for _ in range(count):
            app.read(pause)
            letter = chr(0x4E00 + self.typed)  # each only once, for the same reason
            self.typed += 1
            began, got = time.perf_counter(), ""
            os.write(app.fd, letter.encode())
            while letter not in squeeze(got):
                self.assertLess(time.perf_counter() - began, 60, f"{letter} never showed")
                if select.select([app.fd], [], [], 1)[0]:
                    got += os.read(app.fd, 65536).decode("utf-8", "replace")
            took.append((time.perf_counter() - began) * 1000)
        return took


class Budget(Measure):
    def sizes(self, app, what):
        """Of the app and the background part. Some versions of macOS take back freed memory only after a minute or two, so what is
        over its limit gets that long."""
        pids, end = {f"app {what}, MB": app.pid, f"background {what}, MB": self.daemon()[0]}, time.time() + 120
        while True:
            app.read(5)
            now = {name: memory(pid) for name, pid in pids.items()}
            if time.time() > end or all(mb <= LIMITS[name][0 if MAC else 1] for name, mb in now.items()):
                return now

    def test_at_rest(self):
        app = self.open(width=120, height=40)
        self.see(app, "What")
        measured = self.sizes(app, "at rest")
        pids = {"app": app.pid, "background": self.daemon()[0]}
        before, began = {who: spent(p) for who, p in pids.items()}, time.time()
        app.read(20)
        took = time.time() - began
        measured |= {f"{who} at rest, % of a processor": (spent(p) - before[who]) / took * 100 for who, p in pids.items()}
        self.holds(**measured)

    def test_twelve_idle_agents(self):
        app = self.open(width=120, height=40)
        self.see(app, "What")
        for i in range(12):
            self.new(f"Page {i} of the shop", "step " * 20)
        self.idle()
        self.holds(**self.sizes(app, "with 12 idle agents"))

    def test_first_text(self):
        self.see(self.open(width=120, height=40), "What")  # starts the background part, which later starts find running
        for what, colours in (("first text, ms", ("000000", "e3e5e7")), ("first text in a terminal that tells no colours, ms", None)):
            took = []
            for _ in range(9):
                began = time.perf_counter()
                app = self.open(width=120, height=40, colours=colours)
                while len(squeeze(app.out)) < 20:
                    self.assertLess(time.perf_counter() - began, 30)
                    if select.select([app.fd], [], [], 1)[0]:
                        piece = os.read(app.fd, 65536).decode("utf-8", "replace")
                        app.out += piece
                        app.answer(piece)
                took.append((time.perf_counter() - began) * 1000)
                self.apps.remove(app)
                app.close()
            with self.subTest(what):
                self.holds(**{what: statistics.median(took)})

    def test_a_long_chat(self):
        # Code and tables cost the most to draw, and the last answer is on the screen while the letters are typed.
        code, table = "```python\n" + "total = sum(price(n) for n in cart)  # with the discount\n" * 9000 + "```\n\n", "| Item | Price |\n|---|---|\n" + "| A part of the shop | 49 |\n" * 18000
        history(self.home, "long", 6e6, f"{code}{table}\nHere ends the long answer.")
        app = self.open(width=120, height=40)
        self.see(app, "What")
        self.chat(app, "The long talk")
        self.see(app, "Here ends the long answer.", 30)
        measured = self.sizes(app, "with a chat of 6 MB")
        self.holds(**measured, **{"letter under an answer of 1 MB, ms": statistics.median(self.letters(app, 60, 0.03))})

    def test_a_turn_beside_a_long_history(self):
        """Both work in one project, so the end of the turn has to find out whose changes are whose."""
        subprocess.run("git init -q && echo one >work.txt && git add . && git -c user.name=t -c user.email=t@t commit -qm one", shell=True, cwd=f"{self.home}/work", check=True)
        history(self.home, "long", 45e6)
        self.see(self.open(width=120, height=40), "What")
        background = self.daemon()[0]
        ask = lambda id, text: self.call("POST", f"/api/agents/{id}/prompt", {"text": text})
        other = self.call("POST", "/api/agents", {"name": "Other", "dir": f"{self.home}/work", "prompt": "step"})["id"]
        self.idle(other)
        ask("long", "slow " * 90)
        self.until(lambda: any(a["id"] == "long" and a["state"] == "working" for a in self.call("GET", "/api/state")["agents"]), 60)
        most = []
        for _ in range(3):
            highest(background)
            ask(other, "edit")
            time.sleep(0.2)
            self.idle(other)
            time.sleep(1)
            most.append(highest(background))
        time.sleep(15)
        self.holds(**{"background at the end of a turn beside 45 MB, at most, MB": statistics.median(most), "background 15 s after it, MB": memory(background)})


if __name__ == "__main__":
    unittest.main(warnings="ignore")
