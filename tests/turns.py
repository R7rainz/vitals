"""20 agents without and with `calm`, in turns, and where the time goes. An experiment on Linux, not for `main`.
ROUNDS is how many of each, PACE the seconds between two messages of the person at least."""
import os, statistics, threading, time, unittest

import crowd_test
from crowd_test import CORES

ROUNDS, PACE = int(os.environ.get("ROUNDS", 5)), float(os.environ.get("PACE", 0))
TICK = os.sysconf("SC_CLK_TCK")


class Agents(crowd_test.Agents):
    """Notes when each long command began, and lets the person rest between two messages."""
    def is_through(self, id):
        # Nobody else waits for that. `took` is set once all are done.
        if id == self.ids[-1] and not self.took and time.time() - self.asked[id][2] < PACE:
            return False
        return super().is_through(id)

    def give(self, id, step):
        self.number += 1
        file = f"{self.test.home}/work/{self.name_}-{self.number}"
        work = f"{self.test.first}touch {file}-began; for i in 1 2 3 4; do {crowd_test.sys.executable} {self.test.work} {self.test.second} & done; wait; " if step == "long" else ""
        self.asked[id] = (step, file, time.time())
        self.test.command(id, f"{work}touch {file}", "make test" if step == "long" else "git status", "" if id == self.ids[-1] else self.ids[-1])


crowd_test.Agents = Agents


class Cores(crowd_test.Beside):
    """What all cores did: seconds of low priority, of normal priority, of the system, and idle."""
    def prepare(self):
        self.began, self.all = time.time(), [self.look()]

    def look(self):
        with open("/proc/stat") as f:
            user, nice, system, idle, wait, irq, soft, steal, *_ = (int(n) / TICK for n in f.readline().split()[1:])
        return time.time(), nice, user, system + irq + soft, idle + wait, steal

    def once(self):
        self.all.append(self.look())


def without(spans, began, ended):
    """Seconds between `began` and `ended` that none of `spans` covers."""
    none, at = 0.0, began
    for a, b in sorted(spans):
        none, at = none + max(0.0, a - at), max(at, b)
    return none + max(0.0, ended - at)


class Turns(crowd_test.Crowd):
    first = ""  # what each long command does before its work

    def test_off_and_on_in_turns(self):
        app, ids, *_ = self.begin(21)
        by_hand = self.by_hand() * 20
        print(f"\n{CORES} cores, {ROUNDS} rounds each, the person rests {PACE} s between two messages. By hand {by_hand:.0f} s", flush=True)
        print("| Calm | Load before | All done, s | No build runs, s | Builds at once | Low priority, core s | Normal, core s | System, core s | Idle, core s | Stolen, core s | Messages | Longest message, s | Own program, ms |\n" + "|---" * 13 + "|", flush=True)
        took = {"false": [], "true": []}
        for n in range(ROUNDS):
            for calm in took:
                self.set(f"vitals.calm = {calm}\n")
                before = self.quiet(app)
                cores, began = Cores(), time.time()
                agents, _, own, _ = self.crowd(app, f"r{n}-{calm}", ids)
                ended = began + agents.took
                cores.stop()
                last = next((s for s in cores.all if s[0] >= ended), cores.all[-1])
                spent = [b - a for a, b in zip(cores.all[0][1:], last[1:])]
                work = f"{self.home}/work/"
                spans = [(os.stat(work + f).st_mtime, os.stat(work + f[:-len("-began")]).st_mtime) for f in os.listdir(work) if f.startswith(f"r{n}-{calm}-") and f.endswith("-began")]
                self.assertEqual(len(spans), 40)
                took[calm].append(agents.took)
                print(f"| {calm} | {before:.1f} | {agents.took:.1f} | {without(spans, began, ended):.1f} | {sum(b - a for a, b in spans) / agents.took:.1f} | {' | '.join(f'{s:.0f}' for s in spent)} | {len(agents.mine)} | {max(agents.mine):.2f} | {statistics.median(own):.0f} |", flush=True)
        for calm, all in took.items():
            print(f"calm {calm}: middle {statistics.median(all):.1f} s, from {min(all):.1f} s up to {max(all):.1f} s", flush=True)
        print(f"loss of the middle: {(statistics.median(took['true']) / statistics.median(took['false']) - 1) * 100:.0f} %", flush=True)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
