"""What the person does by hand in a chat: `!` runs a command, `@` names a file, `/servers` shows the MCP servers. With the real ./vitals, over
HTTP and in a pretend terminal. Usage: ./build.sh && python3 tests/own_commands_test.py"""
import json, os, signal, subprocess, unittest

import daemon_test, tui_test
from tui_test import ENTER

DAEMON, APP = vars(daemon_test.Daemon), vars(tui_test.Tui)


class Commands(unittest.TestCase):
    for name in ("setUp", "tearDown", "start", "shell", "call", "agent", "until", "wait"):
        locals()[name] = DAEMON[name]

    def new(self, **more):
        self.dir = os.path.realpath(self.home)
        status, a = self.call("POST", "/api/agents", {"name": "t", "dir": self.dir, **more})
        self.assertEqual(status, 200, a)
        return a["id"]

    def events(self, id, *kinds): return [e for e in self.call("GET", f"/api/agents/{id}/events")[1] if e["kind"] in kinds]

    def run_own(self, id, command): return self.call("POST", f"/api/agents/{id}/run", {"command": command})

    def ran(self, id, count=1):
        self.assertTrue(self.until(lambda: len(self.events(id, "ran")) == count), self.events(id, "ran"))
        return self.events(id, "ran")[-1]

    def test_it_runs_beside_the_agent_and_the_agent_reads_it_once(self):
        id = self.new(run="pwd; echo to the side >&2; exit 3")
        e = self.ran(id)
        self.assertEqual((e["text"][:3], e["detail"], e["ok"], e["why"]), ("pwd", f"{self.dir}\nto the side\n", False, "exit status 3"))
        self.assertEqual((self.agent(id)["state"], self.agent(id)["turns"]), ("idle", 0))
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "slow slow slow step"})
        self.wait(id, "working")
        self.assertEqual(self.run_own(id, "echo $((40 + 2))")[0], 200)
        self.assertEqual(self.ran(id, 2)["detail"], "42\n")
        self.assertEqual(self.agent(id)["state"], "working")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})  # while it works
        self.wait(id, "idle")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.wait(id, "idle")
        first, second = self.events(id, "user")[0], self.events(id, "message")[0]
        self.assertTrue("(exit status 3)" in first["detail"] and "42" not in first["detail"], first)
        self.assertTrue("$ echo $((40 + 2))\n42\n(exit status 0)" in second["detail"] and "exit status 3" not in second["detail"], second)
        self.assertNotIn("detail", self.events(id, "user")[-1])

    def test_it_ends_with_ctrl_c_a_stop_and_vitals(self):
        id = self.new(prompt="slow " * 100)
        self.wait(id, "working")
        there = lambda word: subprocess.run(["pgrep", "-f", word], capture_output=True, text=True).stdout.split()
        ends = [lambda: self.call("DELETE", f"/api/agents/{id}/run"), lambda: self.call("POST", f"/api/agents/{id}/stop", {}), lambda: self.proc.terminate(), lambda: self.proc.send_signal(signal.SIGKILL)]
        for i, end in enumerate(ends):
            word = f"sleep 9{i}7{os.getpid()}"
            self.assertEqual(self.run_own(id, f"echo begun; {word} & {word}")[0], 200)
            self.assertTrue(self.until(lambda: len(there(word)) >= 2), word)
            end()
            self.assertTrue(self.until(lambda: not there(word), 10), there(word))
            if i == 0:
                e = self.ran(id)
                self.assertEqual((e["detail"], e["why"], self.agent(id)["state"]), ("begun\n", "stopped", "working"))
            if i > 1:
                self.proc.wait(20)
                self.start()
        # What it had printed by then is there each time, however soon after it the end came.
        self.assertEqual([(e["why"], e.get("detail")) for e in self.events(id, "ran")], [(why, "begun\n") for why in ("stopped", "stopped", "ended because Vitals closed")])

    def test_much_output_and_many_commands(self):
        id = self.new()
        self.run_own(id, "yes 0123456789 | head -c 50000000; echo the end")
        e = self.ran(id)
        self.assertTrue(len(e["detail"]) < 31_000 and e["detail"].endswith("the end\n") and "bytes left out" in e["detail"], len(e["detail"]))
        self.assertEqual(self.run_own(id, " ")[0], 422)
        self.assertEqual([self.run_own(id, "sleep 50")[0] for _ in range(9)], [200] * 8 + [409])
        self.call("DELETE", f"/api/agents/{id}/run")
        self.ran(id, 9)


class Hands(unittest.TestCase):
    for name in ("setUp", "tearDown", "open", "daemon", "kill_daemon", "see", "gone", "call", "until"):
        locals()[name] = APP[name]

    def project(self):
        dir = f"{self.home}/shop"
        for name in ("src/basket.py", "src/till.py", "junk/basket.log"):
            os.makedirs(os.path.dirname(f"{dir}/{name}"), exist_ok=True)
            open(f"{dir}/{name}", "w").close()
        with open(f"{dir}/.gitignore", "w") as f:
            f.write("junk\n")
        subprocess.run(["git", "init", "-q", dir], check=True)
        return dir

    def test_run_a_command_and_name_a_file(self):
        app, dir = self.open(), self.project()
        self.see(app, "auto")
        id = self.call("POST", "/api/agents", {"name": "Shop", "dir": dir, "prompt": "step"})["id"]
        app.keys("\x06", "Shop", ENTER)
        self.see(app, "Shop")
        app.keys(*"!ls src", ENTER)
        self.see(app, "! ls src")
        self.see(app, "till.py")
        app.keys(*"!echo so far; sleep 60", ENTER)
        self.see(app, "running")
        app.keys("\x03")
        self.see(app, "sleep 60  stopped")
        app.keys(*"step @bask")
        shown = self.see(app, "basket.py")
        self.assertNotIn("basket.log", shown)
        app.keys(ENTER)
        self.see(app, "step @src/basket.py")
        app.keys(ENTER)
        asked = lambda: [e for e in self.call("GET", f"/api/agents/{id}/events") if e["kind"] == "user" and "@" in e["text"]]
        self.until(asked)
        self.assertEqual(asked()[0]["text"], "step @src/basket.py")
        self.assertIn("till.py", asked()[0]["detail"])

    def test_the_servers_are_listed_and_switched(self):
        with open(f"{self.home}/.claude.json", "w") as f:
            json.dump({"mcpServers": {"notes": {"command": "/bin/cat"}, "old": {"type": "sse", "url": "http://127.0.0.1:1/x"}}}, f)
        app = self.open()
        self.see(app, "auto")
        app.keys(*"/mcp ")
        shown = self.see(app, "ready, starts when an agent needs it")
        self.assertIn(tui_test.squeeze("Its kind of address (sse)"), shown)
        app.keys(ENTER)
        self.see(app, "Enter switches it on")
        app.keys(ENTER)
        self.see(app, "Enter switches it off")


if __name__ == "__main__":
    unittest.main(warnings="ignore")
