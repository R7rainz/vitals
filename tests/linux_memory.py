"""An experiment, not for `main`: why the app keeps so much memory on Linux with a chat of 6 MB."""
import collections, os, re, subprocess, unittest

from budget_test import Measure, history, memory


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
        """Answers of several sizes, before and after the C library is asked to give back what is free."""
        sizes = (10, 30, 100, 300, 1000)
        for kb in sizes:
            code, table = "```python\n" + "total = sum(price(n) for n in cart)  # with the discount\n" * (9 * kb) + "```\n\n", "| Item | Price |\n|---|---|\n" + "| A part of the shop | 49 |\n" * (18 * kb)
            history(self.home, f"kb{kb}", 1e5, f"{code}{table}\nHere ends the long answer.")
        for kb in sizes:
            app = self.open(width=120, height=40)
            self.see(app, "What")
            app.read(3)
            before = memory(app.pid)
            self.chat(app, f"The kb{kb} talk")
            self.see(app, "Here ends the long answer.", 30)
            app.read(6)
            shown = memory(app.pid)
            done = subprocess.run(["sudo", "gdb", "-p", str(app.pid), "-batch", "-ex", "call (int)malloc_trim(0)"], capture_output=True, text=True)
            print(f"an answer of {kb} KB: {before:.1f} -> {shown:.1f} MB, after giving back {memory(app.pid):.1f} MB, at most asked: {done.stdout.strip().splitlines()[-1:]} {done.stderr[-200:]!r}. {parts(app.pid)}", flush=True)
            self.apps.remove(app)
            app.close()


if __name__ == "__main__":
    unittest.main(warnings="ignore")
