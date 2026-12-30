"""Many agents at once, each with a command that keeps several cores busy, as builds do. Measures what the person feels and whether
the work gets done. No network and no AI account needed. It loads the computer fully for minutes, so it is for GitHub's computers.
Usage: ./build.sh && python3 tests/crowd_test.py. With VITALS_CROWD=all it also compares 8 and 20 agents without and with `calm`,
which takes 10 minutes more and has no limits."""
import hashlib, hmac, os, statistics, subprocess, sys, threading, time, unittest

from budget_test import LIMITS, Measure, memory
from tui_test import PORT

CROWDS = (8, 20)
CORES = os.cpu_count()
LIMITS.update({
    "own program beside 8 agents, times as long as alone": (3, 3),  # 6 and 13 without `calm`
    "letter beside 8 agents, ms": (20, 20),
    "message of the person beside 8 agents, at most, s": (5, 5),
    "8 agents with all they started, at most, GB": (0.6, 0.6),  # 1.3 without `calm`
    "work of 8 agents, times as long as by hand": (2, 2),
})
# A fixed amount of work, so that all of it together takes longer when somebody wastes time. It holds 40 MB.
WORK = """import sys
held = b"x" * 40_000_000
for _ in range(int(sys.argv[1])):
    sum(range(1_000_000))
"""
# What each agent does after its first long command. The second one begins when the computer has been busy for a while.
STEPS = ("short", "short", "long", "short", "short")
LONG = 1 + STEPS.count("long")


class Beside(threading.Thread):
    """Does `once` again and again while the agents work."""
    def __init__(self, *about):
        super().__init__(daemon=True)
        self.about, self.over = about, threading.Event()
        self.prepare()
        self.start()

    def prepare(self):
        pass

    def run(self):
        while not self.over.wait(0.5):
            self.once()

    def stop(self):
        self.over.set()
        self.join()


class Look(Beside):
    """How many processes want a core, and the memory and priority of Vitals (its process ids) with all that it started."""
    def prepare(self):
        self.wanting, self.memory, self.nice = [], [], set()

    def once(self):
        rows = [r.split() for r in subprocess.run(["ps", "-axo", "pid=,ppid=,stat=,nice="], capture_output=True, text=True).stdout.splitlines()]
        self.wanting.append(sum(stat.startswith("R") for _, _, stat, _ in rows) / CORES)
        ours, size, total = {str(p) for p in self.about}, 0, 0
        while len(ours) != size:
            size = len(ours)
            ours |= {pid for pid, parent, _, _ in rows if parent in ours}
        self.nice |= {nice for pid, _, _, nice in rows if pid in ours}
        for pid in ours:
            try:
                total += memory(int(pid))
            except (AssertionError, OSError, TypeError):  # it ended meanwhile
                pass
        self.memory.append(total / 1024)


class Other(Beside):
    """The person's own small program, opened again and again: about 0.1 s of work. Notes how many milliseconds it took."""
    def prepare(self):
        self.took = []

    def once(self):
        began = time.perf_counter()
        # In a session of its own, as what a person opens: Linux shares the cores between sessions first.
        subprocess.run([sys.executable, *self.about], check=True, start_new_session=True)
        self.took.append((time.perf_counter() - began) * 1000)


class Agents(threading.Thread):
    """All but the last of the agents `ids` do their steps, sent by the last one as by their lead. In that one the person writes: short
    commands, one after the other, until all are done."""
    def __init__(self, test, name, ids):
        super().__init__(daemon=True)
        self.test, self.name_, self.ids = test, name, ids
        self.waits, self.mine, self.failed, self.took, self.held = [], [], [], 0, 0
        self.asked, self.number = {}, 0
        self.start()

    def give(self, id, step):
        """Starts a command as a turn of agent `id`. It leaves a file, whose time tells when it was through."""
        self.number += 1
        file = f"{self.test.home}/work/{self.name_}-{self.number}"
        work = f"for i in 1 2 3 4; do {sys.executable} {self.test.work} {self.test.second} & done; wait; " if step == "long" else ""
        self.asked[id] = (step, file, time.time())
        self.test.command(id, f"{work}touch {file}", "make test" if step == "long" else "git status", "" if id == self.ids[-1] else self.ids[-1])

    def is_through(self, id):
        step, file, began = self.asked[id]
        if not os.path.exists(file):
            return False
        if step == "short":
            (self.mine if id == self.ids[-1] else self.waits).append(os.stat(file).st_mtime - began)
        return True

    def run(self):
        try:
            self.work()
        except Exception as e:  # the test tells it, a thread alone would not
            self.failed.append(repr(e))

    def work(self):
        began = time.time()
        *ids, quick = self.ids
        left = {id: list(STEPS) for id in ids}
        for id in ids:
            self.give(id, "long")
        self.give(quick, "short")
        while left:
            self.test.assertLess(time.time() - began, 400, f"{len(left)} of {len(ids)} agents are not done")
            time.sleep(0.1)
            states = {a["id"]: a for a in self.test.call("GET", "/api/state")["agents"]}
            self.held = max(self.held, sum(a.get("held", False) for a in states.values()))
            for id in [quick, *left]:
                a = states[id]
                if a["state"] in ("failed", "stopped", "needs_you"):
                    raise AssertionError(f"{a['name']} is {a['state']}: {a['doing']}")
                if a["state"] != "idle" or not self.is_through(id):
                    continue
                if id == quick:
                    self.give(id, "short")
                elif left[id]:
                    self.give(id, left[id].pop(0))
                else:
                    del left[id]
        self.took = time.time() - began
        if not self.is_through(quick):  # what still waits has waited at least so long
            self.mine.append(time.time() - self.asked[quick][2])


class Crowd(Measure):
    def setUp(self):
        super().setUp()
        self.work = f"{self.home}/work/work.py"
        with open(self.work, "w") as f:
            f.write(WORK)
        # All of them really at once: by default 8 work and the others wait.
        self.set("vitals.slots = 21\n")
        began = time.perf_counter()
        for _ in range(20):
            sum(range(1_000_000))
        self.second = max(10, round(20 / (time.perf_counter() - began)))  # so much work is one second on a free core

    def set(self, line):
        with open(f"{self.home}/data/vitals.lua", "a") as f:
            f.write(line)

    def command(self, id, command, called, sender=""):
        """Has agent `id` run it, sent by the person or by the agent `sender`. Before, it asks for room as Claude Code does before each
        command, and calls it `called`."""
        with open(f"{self.home}/data/key") as f:
            key = f.read().strip()
        self.asks = getattr(self, "asks", 0) + 1
        room = f"http://127.0.0.1:{PORT}/room/{id}/{hmac.new(key.encode(), f'vitals room {id}'.encode(), 'sha256').hexdigest()}"
        ask = f"""curl -fsS -m 300 -H 'Content-Type: application/json' -d '{{"tool_use_id":"c{self.asks}","tool_input":{{"command":"{called}"}}}}' {room} || exit 1"""
        self.call("POST", f"/api/agents/{id}/prompt", {"text": f"sh {ask}; {command}", "from": sender})

    def by_hand(self):
        """Seconds that the long commands of one agent add on a full computer, when no Vitals starts them."""
        began = time.time()
        for p in [subprocess.Popen([sys.executable, self.work, str(self.second)]) for _ in range(4 * CORES)]:
            p.wait()
        return (time.time() - began) / CORES * LONG

    def quiet(self, app):
        """Waits for the last crowd to be forgotten: the load is an average over a minute, and Vitals looks at it."""
        end = time.time() + 200
        while os.getloadavg()[0] / CORES > 0.5 and time.time() < end:
            app.read(1)
        return os.getloadavg()[0] / CORES

    def asleep(self, agents):
        """Seconds until 6 agents are through that only sleep for 3 s, right after the crowd. None has a reason to wait."""
        began = time.time()
        files = [f"{self.home}/work/{agents.name_}-slept-{i}" for i in range(6)]
        for id, file in zip(agents.ids, files):
            self.command(id, f"sleep 3; touch {file}", "npm install")
        self.until(lambda: all(os.path.exists(f) for f in files), 120)
        return time.time() - began

    def crowd(self, app, name, ids):
        """Lets them work, and returns what they did, what the computer showed, how many milliseconds the person's own program took,
        and each typed letter."""
        agents = Agents(self, name, ids)
        look, other, letters = Look(app.pid, self.daemon()[0]), Other(self.work, str(self.second // 10)), []
        while agents.is_alive():
            letters += self.letters(app, 5, 0.3)
        look.stop()
        other.stop()
        self.assertFalse(agents.failed)
        return agents, look, other.took, letters

    def begin(self, count):
        """An app and `count` agents that are done with their first turn, and the person's own program and letters without a crowd."""
        # The real load decides here. Other tests put a calm computer in front of the PATH.
        app = self.open(width=120, height=40, env={"PATH": os.environ["PATH"]})
        self.see(app, "What")
        ids = [self.call("POST", "/api/agents", {"name": f"Page {i} of the shop", "dir": f"{self.home}/work", "prompt": "step"})["id"] for i in range(count)]
        self.idle()
        alone = Other(self.work, str(self.second // 10))
        letters = self.letters(app, 30, 0.2)
        alone.stop()
        return app, ids, alone.took, letters

    def test_eight_agents_leave_room_for_the_person(self):
        app, ids, alone, _ = self.begin(9)
        agents, look, took, letters = self.crowd(app, "limits", ids)
        self.holds(**{
            "own program beside 8 agents, times as long as alone": statistics.median(took) / statistics.median(alone),
            "letter beside 8 agents, ms": statistics.median(letters),
            "message of the person beside 8 agents, at most, s": max(agents.mine),
            "8 agents with all they started, at most, GB": max(look.memory),
            "work of 8 agents, times as long as by hand": agents.took / (self.by_hand() * 8),
        })

    @unittest.skipUnless(os.environ.get("VITALS_CROWD") == "all", "takes 10 minutes: set VITALS_CROWD=all")
    def test_compare_without_and_with_calm(self):
        app, ids, alone, letters = self.begin(max(CROWDS) + 1)
        by_hand = self.by_hand()
        two = lambda values, digits=0: f"{statistics.median(values):.{digits}f} / {max(values):.{digits}f}"
        print(f"\n{CORES} cores. Each agent: {LONG} times 4 processes with 1 s of work, each followed by 2 short commands. Middle / most", flush=True)
        print("| Agents | calm | Load before | Own program, ms | Letter, ms | Want a core, per core | Memory, GB | Short command, s | Message of the person, s | All done, s | By hand, s | 6 that sleep 3 s, s | Held | Priorities |\n" + "|---" * 14 + "|", flush=True)
        print(f"| 0 | | | {two(alone)} | {two(letters, 1)} | | | | | | | | | |", flush=True)
        for count in CROWDS:
            for calm in ("false", "true"):
                self.set(f"vitals.calm = {calm}\n")
                before = self.quiet(app)
                agents, look, took, letters = self.crowd(app, f"{count}-{calm}", [*ids[:count], ids[-1]])
                slept = self.asleep(agents)
                print(f"| {count} | {calm} | {before:.1f} | {two(took)} | {two(letters, 1)}, {sum(ms > 100 for ms in letters)} of {len(letters)} over 100 | {two(look.wanting, 1)} | {two(look.memory, 1)} | {two(agents.waits, 2)} | {two(agents.mine, 2)}, {len(agents.mine)} sent | {agents.took:.0f} | {by_hand * count:.0f} | {slept:.1f} | {agents.held} | {' '.join(sorted(look.nice))} |", flush=True)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
