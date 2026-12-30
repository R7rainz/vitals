"""Many agents at once, each with a command that keeps several cores busy, as builds do. Measures what the person feels and whether
the work gets done. No network and no AI account needed. It loads the computer fully for minutes, so it is for GitHub's computers.
Usage: ./build.sh && python3 tests/crowd_test.py"""
import os, statistics, subprocess, sys, threading, time, unittest

from budget_test import Measure, memory

CROWDS = (1, 4, 8, 20)
CORES = os.cpu_count()
# A fixed amount of work, so that all of it together takes longer when somebody wastes time. About 2 s on one free core, and 40 MB.
WORK = """import sys, time
held = b"x" * 40_000_000
for _ in range(int(sys.argv[1])):
    sum(range(1_000_000))
"""
SHORT = 3  # short commands of each agent after its long one


class Look(threading.Thread):
    """Twice a second: how many processes want a core, and the memory of Vitals with all that it started."""
    def __init__(self, *pids):
        super().__init__(daemon=True)
        self.pids, self.wanting, self.memory, self.over = pids, 0, 0, threading.Event()
        self.start()

    def run(self):
        while not self.over.wait(0.5):
            rows = [r.split() for r in subprocess.run(["ps", "-axo", "pid=,ppid=,stat="], capture_output=True, text=True).stdout.splitlines()]
            self.wanting = max(self.wanting, sum(stat.startswith("R") for _, _, stat in rows))
            ours, size, total = {str(p) for p in self.pids}, 0, 0
            while len(ours) != size:
                size = len(ours)
                ours |= {p for p, parent, _ in rows if parent in ours}
            for p in ours:
                try:
                    total += memory(int(p))
                except (AssertionError, OSError, TypeError):  # it ended meanwhile
                    pass
            self.memory = max(self.memory, total)

    def stop(self):
        self.over.set()
        self.join()


class Agents(threading.Thread):
    """`count` agents that each run the long command and then the short ones, and one more that runs short ones until all are done."""
    def __init__(self, test, count, rounds):
        super().__init__(daemon=True)
        self.test, self.waits, self.failed, self.took = test, [], [], 0
        self.mark = f"{test.home}/work/{count}"
        work = f"{test.home}/work/work.py"
        with open(work, "w") as f:
            f.write(WORK)
        self.long = "sh for i in 1 2 3 4; do " + f"{sys.executable} {work} {rounds} & done; wait"
        self.count, self.asked, self.number = count, {}, 0
        self.start()

    def ask(self, id, text):
        """Starts a turn of agent `id`, or a new agent."""
        body = {"text": text} if id else {"name": f"Page {self.number} of {self.count}", "dir": f"{self.test.home}/work", "prompt": text}
        return self.test.call("POST", f"/api/agents/{id}/prompt" if id else "/api/agents", body)["id"]

    def short(self, id=""):
        """A command that only leaves a file, so the time of the file tells when it came to its turn."""
        self.number += 1
        file, began = f"{self.mark}-{self.number}", time.time()
        id = self.ask(id, f"sh touch {file}")
        self.asked[id] = (file, began)
        return id

    def answered(self, id):
        """Whether its short command is through. Then its wait is noted."""
        file, began = self.asked[id]
        if not os.path.exists(file):
            return False
        self.waits.append(os.stat(file).st_mtime - began)
        del self.asked[id]
        return True

    def run(self):
        try:
            self.work()
        except Exception as e:  # the test tells it, a thread alone would not
            self.failed.append(repr(e))

    def work(self):
        began = time.time()
        left = {self.ask("", self.long): SHORT for _ in range(self.count)}
        quick = self.short()
        while left:
            self.test.assertLess(time.time() - began, 600, f"{len(left)} of {self.count} agents are not done after 10 minutes")
            time.sleep(0.1)
            states = {a["id"]: a for a in self.test.call("GET", "/api/state")["agents"]}
            for id in [quick, *left]:
                a = states[id]
                if a["state"] in ("failed", "stopped", "needs_you"):
                    raise AssertionError(f"{a['name']} is {a['state']}: {a['doing']}")
                if a["state"] != "idle" or (id in self.asked and not self.answered(id)):
                    continue
                if id == quick:
                    self.short(id)
                elif left[id]:
                    left[id] -= 1
                    self.short(id)
                else:
                    del left[id]
        self.took = time.time() - began


class Crowd(Measure):
    def setUp(self):
        super().setUp()
        with open(f"{self.home}/data/vitals.lua", "a") as f:
            f.write("vitals.slots = 21\n")  # all of them really at once: by default 8 work and the others wait

    def rounds(self):
        """How often the work has to be done to keep one free core busy for about 2 s, on this computer."""
        began = time.perf_counter()
        for _ in range(20):
            sum(range(1_000_000))
        return max(1, round(2 / ((time.perf_counter() - began) / 20)))

    def test_many_agents_at_once(self):
        rounds = self.rounds()
        app = self.open(width=120, height=40)
        self.see(app, "What")
        alone = self.letters(app, 20, 0.1)
        print(f"\n{CORES} cores. Each agent: 4 processes with 2 s of work each, then {SHORT} short commands", flush=True)
        print("| Agents | Letter, ms | Slowest letter, ms | Want a core, for each core | Memory, MB | Short command waits, s | Longest wait, s | All done after, s | At best, s |\n|---|---|---|---|---|---|---|---|---|", flush=True)
        print(f"| 0 | {statistics.median(alone):.1f} | {max(alone):.1f} | | | | | | |", flush=True)
        for count in CROWDS:
            look, agents = Look(app.pid, self.daemon()[0]), Agents(self, count, rounds)
            self.until(lambda: agents.failed or sum(a["state"] == "working" for a in self.call("GET", "/api/state")["agents"]) >= count, 120)
            took = self.letters(app, 20, 0.08 * count)
            while agents.is_alive():  # what is drawn has to be read, as a terminal does
                app.read(0.2)
            look.stop()
            self.assertFalse(agents.failed)
            best = max(2, count * 4 * 2 / CORES)
            print(f"| {count} | {statistics.median(took):.1f} | {max(took):.1f} | {look.wanting / CORES:.1f} | {look.memory:.0f} | {statistics.median(agents.waits):.2f} | {max(agents.waits):.2f} | {agents.took:.1f} | {best:.1f} |", flush=True)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
