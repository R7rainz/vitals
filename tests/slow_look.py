"""An experiment, not for `main`: how the brake behaves when its look at the computer is slow, and whether a test depends on that.
Usage: python3 tests/slow_look.py SECONDS TIMES FILE, FILE being the module that holds the test."""
import importlib, os, sys, time, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import computer

SECONDS, TIMES, FILE = sys.argv[1], int(sys.argv[2]), sys.argv[3]
fast = computer.pretend


def slow(folder, load=computer.CALM):
    """The same stand-in, but it takes its time and notes when it was asked and when it answered."""
    path = fast(folder, load)
    at = f"{folder}/system/{'sysctl' if sys.platform == 'darwin' else 'cat'}"
    asked = "*vm.loadavg*)\n" if sys.platform == "darwin" else "/proc/loadavg*)\n"
    text = open(at).read()
    assert text.count(asked) == 1
    now = "python3 -c 'import time; print(int(time.time() * 1000))'"
    with open(f"{at}.slow", "w") as f:
        f.write(text.replace(asked, f"{asked}echo asked $({now}) >> {folder}/looks\n/bin/sleep {SECONDS}\necho told {load} $({now}) >> {folder}/looks\n"))
    os.chmod(f"{at}.slow", 0o755)
    os.replace(f"{at}.slow", at)
    return path


computer.pretend = slow
api = importlib.import_module(FILE)


class Slow(api.Api):
    def until(self, happened, seconds=10):
        try:
            super().until(happened, seconds)
        finally:
            began = [f for f in os.listdir(self.dir) if f.startswith("began")]
            agents = self.call("GET", "/api/state")[1]["agents"]
            looks = open(f"{self.home}/looks").read().split("\n") if os.path.exists(f"{self.home}/looks") else []
            steps = sorted((e["ts"], e["kind"], e.get("ok", "-")) for a in agents for e in self.events(a["id"]) if e["kind"] in ("tool", "busy"))
            zero = steps[0][0] if steps else 0
            print("  commands ran", {f: open(f"{self.dir}/{f}").read().count("x") for f in began}, "held", sum(a["held"] for a in agents),
                  "| steps, ms", [(ts - zero, kind, ok) for ts, kind, ok in steps],
                  "| looks, ms", [" ".join(l.split()[:-1] + [str(int(l.split()[-1]) - zero)]) for l in looks if l], flush=True)


good = 0
for n in range(TIMES):
    suite = unittest.TestSuite([Slow("test_no_waiting_command_starts_because_vitals_closes")])
    result = unittest.TextTestRunner(stream=open(os.devnull, "w")).run(suite)
    good += result.wasSuccessful()
    print(f"{FILE}, look takes {SECONDS} s, try {n + 1}: {'passed' if result.wasSuccessful() else 'FAILED'}",
          *[t.strip().splitlines()[-1] for _, t in result.failures + result.errors], flush=True)
print(f"SUM {FILE}, look takes {SECONDS} s: {good} passed, {TIMES - good} failed", flush=True)
