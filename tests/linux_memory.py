"""An experiment, not for `main`: why the app keeps so much memory on Linux with a chat of 6 MB."""
import collections, os, re, subprocess, unittest

from budget_test import Measure, history, memory
from tui_test import ROOT

WAYS = {
    "as it is": {},
    "one arena": {"MALLOC_ARENA_MAX": "1"},
    "two arenas": {"MALLOC_ARENA_MAX": "2"},
    "fixed thresholds of 128 KB": {"MALLOC_TRIM_THRESHOLD_": "131072", "MALLOC_MMAP_THRESHOLD_": "131072"},
    "one arena and fixed thresholds": {"MALLOC_ARENA_MAX": "1", "MALLOC_TRIM_THRESHOLD_": "131072", "MALLOC_MMAP_THRESHOLD_": "131072"},
}


def parts(pid):
    """Pss in MB by what it is for, and how many mappings."""
    found, name = collections.defaultdict(lambda: [0, 0]), ""
    with open(f"/proc/{pid}/smaps") as f:
        for line in f:
            if head := re.match(r"[0-9a-f]+-[0-9a-f]+ \S+ \S+ \S+ \S+ *(.*)", line):
                name = os.path.basename(head[1]) or "without a name"
                found[name][1] += 1
            elif line.startswith("Pss:"):
                found[name][0] += int(line.split()[1]) / 1024
    return ", ".join(f"{k} {mb:.1f} ({n})" for k, (mb, n) in sorted(found.items(), key=lambda x: -x[1][0]) if mb >= 0.3)


class Linux(Measure):
    def test_what_stays(self):
        print(subprocess.run(f"nm -D {ROOT}/vitals | grep -iE 'alloc|free|mmap|munmap|madvise|trim'; ldd {ROOT}/vitals", shell=True, capture_output=True, text=True).stdout, flush=True)
        code, table = "```python\n" + "total = sum(price(n) for n in cart)  # with the discount\n" * 9000 + "```\n\n", "| Item | Price |\n|---|---|\n" + "| A part of the shop | 49 |\n" * 18000
        history(self.home, "long", 6e6, f"{code}{table}\nHere ends the long answer.")
        history(self.home, "plain", 6e6)
        for name, env in WAYS.items():
            for chat, end in (("The long talk", "Here ends the long answer."), ("The plain talk", "It is right now.")):
                app = self.open(width=120, height=40, env=env)
                self.see(app, "What")
                app.read(3)
                before = memory(app.pid)
                self.chat(app, chat)
                self.see(app, end, 30)
                app.read(6)
                with open(f"/proc/{app.pid}/status") as f:
                    most, threads = (re.search(rf"^{key}:\s+(\d+)", (f.seek(0), f.read())[1], re.M)[1] for key in ("VmHWM", "Threads"))
                print(f"{name}, {chat}: {before:.1f} -> {memory(app.pid):.1f} MB, at most {int(most) / 1024:.1f}, {threads} threads. {parts(app.pid)}", flush=True)
                self.apps.remove(app)
                app.close()


if __name__ == "__main__":
    unittest.main(warnings="ignore")
