"""How long the person's message in a ninth chat waits while 8 turns have all 8 places. An experiment, not for `main`."""
import os, statistics, subprocess, sys, time, unittest

import computer, daemon_test

CORES = os.cpu_count()


class Ninth(unittest.TestCase):
    setUp, start, call, new, agent, until, wait = (getattr(daemon_test.Daemon, name) for name in ("setUp", "start", "call", "new", "agent", "until", "wait"))

    def tearDown(self):
        for p in getattr(self, "burners", []):
            p.kill(), p.wait()
        self.proc.kill(), self.proc.wait()

    def states(self):
        all = self.call("GET", "/api/state")[1]
        self.assertEqual(all["slots"], 8)
        return [("held" if a.get("held") else a["state"]) for a in all["agents"] if a["id"] in self.eight]

    def message(self):
        """Seconds from the message in a new chat to the first step of its turn."""
        began = time.time()
        id = self.new("step")
        self.assertTrue(self.until(lambda: self.agent(id)["state"] == "idle", seconds=300))
        events = self.call("GET", f"/api/agents/{id}/events")[1]
        return next(e["ts"] for e in events if e["kind"] == "tool") / 1000 - began

    def show(self, what, took):
        print(f"\n{what}: middle {statistics.median(took):.2f} s, most {max(took):.2f} s, all {' '.join(f'{t:.2f}' for t in took)}", flush=True)

    def test_a_no_turn_runs(self):
        self.show("Nothing else runs", [self.message() for _ in range(10)])

    def test_b_held_turns_have_the_places(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        self.burners = [subprocess.Popen([sys.executable, "-c", "while True: pass"], start_new_session=True) for _ in range(2 * CORES)]
        computer.pretend(self.home, computer.BUSY)
        time.sleep(16)  # Vitals trusts its last look for 15 seconds, and that one was calm
        self.eight = [self.call("POST", "/api/agents", {"name": f"Helper {i}", "dir": "/tmp", "prompt": "slow " * 200, "parent": lead})[1]["id"] for i in range(8)]
        self.assertTrue(self.until(lambda: self.states().count("held") >= 5 and "working" in self.states(), seconds=60), self.states())
        took = []
        for _ in range(10):
            before = self.states()
            took.append(self.message())
            print("before:", " ".join(sorted(before)), "after:", " ".join(sorted(self.states())))
            time.sleep(1)
        self.show(f"8 turns, held ones among them, {2 * CORES} programs on {CORES} cores", took)

    def test_c_running_turns_have_the_places(self):
        self.eight = [self.new("slow " * 20) for _ in range(8)]
        self.assertTrue(self.until(lambda: self.states() == ["working"] * 8), self.states())
        self.show("8 turns that all run, 20 s each, on a calm computer", [self.message()])

    def test_d_the_second_message_waits_but_goes_first(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        self.eight = [self.new("slow " * (15 + 5 * i)) for i in range(8)]
        self.assertTrue(self.until(lambda: self.states() == ["working"] * 8), self.states())
        began = time.time()
        first = self.new("slow " * 60)
        time.sleep(2)
        agents = self.call("POST", "/api/agents", {"name": "Helper", "dir": "/tmp", "prompt": "step", "parent": lead})[1]["id"]
        time.sleep(0.5)
        second = self.new("step")
        time.sleep(1)
        print("\nAfter 3.5 s:", ", ".join(f"{who} {self.agent(id)['state']}" for who, id in (("first", first), ("second", second), ("of an agent", agents))))
        self.assertTrue(self.until(lambda: self.agent(second)["state"] == self.agent(agents)["state"] == "idle", seconds=120))
        def step(id):
            events = self.call("GET", f"/api/agents/{id}/events")[1]
            return next(e["ts"] for e in events if e["kind"] == "tool") / 1000 - began
        print(f"Starts after: second {step(second):.2f} s (sent after 2.5 s), of an agent {step(agents):.2f} s (sent after 2 s)", flush=True)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
