"""Two builds of Vitals in turns on one Linux computer. An experiment, not for `main`. They are in `old/bin` and `new/bin`. Every round has
a Vitals and a home of its own. ROUNDS is how many of each."""
import os, shutil, statistics, time, unittest

import crowd_test, turns
from crowd_test import CORES, Other
from tui_test import ROOT

ROUNDS = int(os.environ.get("ROUNDS", 5))
# Reads from the disk itself for 1.5 s, past the memory in which Linux keeps files.
DISK = """import mmap, os, random, sys, time
file, held, end = os.open(sys.argv[1], os.O_RDONLY | os.O_DIRECT), mmap.mmap(-1, 1 << 20), time.time() + 1.5
while time.time() < end:
    os.preadv(file, [held], random.randrange(os.fstat(file).st_size >> 20) << 20)
"""


class Duel(crowd_test.Crowd):
    vars().update({name: None for name in dir(crowd_test.Crowd) if name.startswith("test_")})
    first, amount = "", 0

    def setUp(self):
        pass  # each round has its own

    tearDown = setUp

    def rounds(self, what, kinds, once):
        """Lets `once` measure each of `kinds` in turns, and prints every round and then the middle and range of all."""
        all = {kind: [] for kind in kinds}
        for n in range(ROUNDS):
            for kind in kinds if n % 2 == 0 else kinds[::-1]:
                build = "new" if kind == "new" else "old"
                for file in os.listdir(f"{ROOT}/{build}/bin"):
                    shutil.copy(f"{ROOT}/{build}/bin/{file}", f"{ROOT}/{file}.next")
                    os.replace(f"{ROOT}/{file}.next", f"{ROOT}/{file}")
                super().setUp()
                # The same work in all rounds, also when the computer was slow while it was measured.
                Duel.amount = self.second = Duel.amount or self.second
                try:
                    if kind == "off":
                        self.set("vitals.calm = false\n")
                    got = once()
                finally:
                    super().tearDown()
                if not any(all.values()):
                    print(f"\n{what}, {CORES} cores\n| Round | Build | {' | '.join(got)} |\n" + "|---" * (len(got) + 2) + "|", flush=True)
                all[kind].append(got)
                print(f"| {n + 1} | {kind} | {' | '.join(f'{v:.2f}' for v in got.values())} |", flush=True)
        for kind, some in all.items():
            print(f"| middle | {kind} | {' | '.join(f'{statistics.median(g[k] for g in some):.2f} ({min(g[k] for g in some):.2f} to {max(g[k] for g in some):.2f})' for k in some[0])} |", flush=True)

    def builds(self):
        app, ids, *_ = self.begin(21)
        before, work = self.quiet(app), f"{self.home}/work/"
        cores, began = turns.Cores(), time.time()
        agents, look, own, _ = self.crowd(app, "crowd", ids)
        ended = began + agents.took
        cores.stop()
        last = next((s for s in cores.all if s[0] >= ended), cores.all[-1])
        spans = [(os.stat(f"{work}{f}").st_mtime, os.stat(f"{work}{f[:-len('-began')]}").st_mtime) for f in os.listdir(work) if f.endswith("-began")]
        self.assertEqual(len(spans), 40)
        return {
            "Load before": before, "All done, s": agents.took, "Own program, ms": statistics.median(own), "Own program, most": max(own),
            "Memory most, GB": max(look.memory), "Longest message, s": max(agents.mine), "No build runs, s": turns.without(spans, began, ended),
            "Builds at most": max(sum(a <= at < b for a, b in spans) for at, _ in spans), "Idle, core s": last[4] - cores.all[0][4],
        }

    def test_builds(self):
        self.rounds("20 agents that build", ("off", "old", "new"), self.builds)

    def test_disk(self):
        def once():
            for name, text in (("disk.py", DISK), ("big", "")):
                with open(f"{self.home}/{name}", "w") as f:
                    f.write(text)
            with open(f"{self.home}/big", "wb") as f:
                for _ in range(1024):
                    f.write(os.urandom(1 << 20))
                os.fsync(f.fileno())
            self.first = f"{crowd_test.sys.executable} {self.home}/disk.py {self.home}/big; "
            try:
                return self.builds()
            finally:
                os.remove(f"{self.home}/big")
        self.rounds("20 agents that read the disk for 1.5 s, then build", ("old", "new"), once)

    def test_download(self):
        self.first = "sleep 6; "
        self.rounds("20 agents that wait 6 s, as for a download, then build", ("old", "new"), self.builds)

    def test_sleepers(self):
        def once():
            app, ids, *_ = self.begin(12)
            before, files = self.quiet(app), [f"{self.home}/work/slept-{i}" for i in range(12)]
            began, other = time.time(), Other(self.work, str(self.second // 10))
            for id, file in zip(ids, files):
                self.command(id, f"touch {file}-began; sleep 20; touch {file}", "npm install")
            self.until(lambda: all(os.path.exists(f) for f in files), 300)
            other.stop()
            starts = sorted(os.stat(f"{f}-began").st_mtime - began for f in files)
            return {"Load before": before, "All done, s": max(os.stat(f).st_mtime for f in files) - began, "Middle one starts after, s": statistics.median(starts),
                    "Last one starts after, s": starts[-1], "Own program, ms": statistics.median(other.took)}
        self.rounds("12 agents that only sleep, 20 s each", ("old", "new"), once)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
