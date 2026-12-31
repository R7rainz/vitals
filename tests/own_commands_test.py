"""What the person does by hand in a chat: `!` runs a command, `@` names a file, `/servers` shows the MCP servers, `/compact` shortens the
conversation. With the real ./vitals, over HTTP and in a pretend terminal. Usage: ./build.sh && python3 tests/own_commands_test.py"""
import json, os, signal, subprocess, sys, time, unittest

import daemon_test, tui_test
from tui_test import ENTER

DAEMON, APP = vars(daemon_test.Daemon), vars(tui_test.Tui)


class Commands(unittest.TestCase):
    for name in ("setUp", "tearDown", "start", "shell", "call", "agent", "until", "wait", "claude_that", "read", "put", "HEARS"):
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
        self.assertTrue("(exit status 3)" in first["detail"] and "\n42\n" not in first["detail"], first)  # the name of the folder may have a 42
        self.assertTrue("$ echo $((40 + 2))\n42\n(exit status 0)" in second["detail"] and "exit status 3" not in second["detail"], second)
        self.assertNotIn("detail", self.events(id, "user")[-1])

    def test_the_next_message_still_reaches_the_turn_that_runs(self):
        runs = self.claude_that(self.HEARS + """
if prompt == "listen": hear(), hear(), hear()
if prompt == "deaf": sys.stdout.flush(), until("go")
""")
        tell = lambda text: self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": text})[0], 200)
        id = self.new(prompt="listen")
        self.wait(id, "working")
        self.run_own(id, "echo hi"), self.run_own(id, "echo ready; sleep 60")
        self.ran(id)
        time.sleep(1.5)  # until it is known what the second one printed so far
        tell("Use cents"), tell("And round up")
        time.sleep(1)
        self.call("DELETE", f"/api/agents/{id}/run")
        self.ran(id, 2)
        tell("Stop there")
        self.wait(id, "idle")
        self.assertEqual(([e["text"] for e in self.events(id, "read")], self.agent(id)["turns"]), (["Use cents", "And round up", "Stop there"], 1))
        first, second, third = runs()[0]["notes"]
        self.assertTrue(first.startswith("Use cents\n\n[Vitals: ") and first.endswith("$ echo hi\nhi\n(exit status 0)\n\n$ echo ready; sleep 60\nready\n(still running)"), first)
        # It says nothing twice, and of one that goes on only what is new.
        self.assertEqual(second, "And round up")
        self.assertTrue(third.endswith("$ echo ready; sleep 60\nready\n(stopped)") and "echo hi" not in third, third)

        # A turn that does not get to the message leaves it to the next one, also when Vitals was killed meanwhile. What ran after it was
        # written comes with the message after it.
        for killed in (False, True):
            self.put("cfg-go", "")
            id = self.new(prompt="deaf")
            self.wait(id, "working")
            self.run_own(id, "echo one"), self.ran(id)
            tell("Use cents")
            self.run_own(id, "echo two"), self.ran(id, 2)
            if killed:
                self.proc.kill(), self.proc.wait(20)
                self.claude_that(self.HEARS)
                self.assertEqual(self.call("POST", f"/api/agents/{id}/continue")[0], 200)
            self.put("cfg-go", "yes")
            self.assertTrue(self.until(lambda: self.agent(id)["turns"] == 2 and self.agent(id)["state"] == "idle"))
            tell("Thanks")
            self.assertTrue(self.until(lambda: self.agent(id)["turns"] == 3 and self.agent(id)["state"] == "idle"))
            tell("Bye")
            self.assertTrue(self.until(lambda: self.agent(id)["turns"] == 4 and self.agent(id)["state"] == "idle"))
            told = [(run["prompt"].count("$ echo one\none"), run["prompt"].count("$ echo two\ntwo")) for run in runs()[-3:]]
            self.assertEqual(told, [(1, 0), (0, 1), (0, 0)], runs()[-3:])

    def test_a_message_right_after_the_end_of_one_says_once_that_it_was_stopped(self):
        runs = self.claude_that(self.HEARS)
        id = self.new(prompt="go")
        for i, end in enumerate((lambda: self.call("DELETE", f"/api/agents/{id}/run"), lambda: self.call("POST", f"/api/agents/{id}/stop", {}))):
            self.wait(id, "idle")
            self.run_own(id, "echo ready; sleep 60")
            self.assertTrue(self.until(lambda: subprocess.run(["pgrep", "-f", "^sleep 60"], capture_output=True).stdout))
            time.sleep(0.1)
            for text in ("Now", "Bye"):
                if text == "Now": end()
                self.call("POST", f"/api/agents/{id}/prompt", {"text": text})
                self.assertTrue(self.until(lambda: len(runs()) == 2 + 2 * i + (text == "Bye")))
                self.wait(id, "idle")
            now, bye = [run["prompt"] for run in runs()[-2:]]
            self.assertTrue(now.endswith("$ echo ready; sleep 60\nready\n(stopped)") and bye == "Bye", (now, bye))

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


# A stand-in for Claude Code that keeps its conversations as that does, and shortens one as the file `how` says. HOME is the test's folder.
CLAUDE = """#!PYTHON
import json, os, sys, time, uuid
args, words = sys.argv[1:], json.loads(sys.stdin.readline())["message"]["content"]
say = lambda **line: print(json.dumps(line), flush=True)
old = args[args.index("--resume") + 1] if "--resume" in args else ""
new = old if old and "--fork-session" not in args else str(uuid.uuid4())
folder = os.environ["CLAUDE_CONFIG_DIR"] + "/projects/-p"
os.makedirs(folder, exist_ok=True)
MARKS = " The first line of the summary is [begin of summary] and the last one is [end of summary]."
if words.startswith("/compact"): words = "/compact" + words.split(MARKS)[1]
with open("HOME/runs", "a") as f: f.write(json.dumps({"args": args, "words": words, "old": old, "new": new}) + "\\n")
if words.startswith("/compact"):
    how = open("HOME/how").read()
    say(type="system", subtype="status", status="compacting", session_id=new)
    say(type="stream_event", event={"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "The summary"}})
    with open(f"{folder}/{new}.jsonl", "w") as f: f.write("half")
    say(type="system", subtype="init", session_id=new, model="m")
    if how == "hangs": time.sleep(60)
    if how == "slow": time.sleep(3)
    if how in ("works", "slow", "says little"):
        say(type="system", subtype="compact_boundary", session_id=new, compact_metadata={"trigger": "manual", "pre_tokens": 155000, "post_tokens": 4570})
        summary = "Done." if how == "says little" else "[begin of summary]\\nThe number, and that they want to keep it.\\n[end of summary]"
        say(type="user", message={"role": "user", "content": "This session is being continued from a previous conversation.\\nSummary:\\n" + summary + "\\n\\nIf you need more"})
    say(type="result", is_error=False, result="" if how in ("works", "slow", "says little") else "Error: No messages to compact", total_cost_usd=0.02, usage={"input_tokens": 0, "output_tokens": 0},
        modelUsage={"m": {"inputTokens": 155000, "outputTokens": 800}})
else:
    if words.startswith("BIG"): time.sleep(60)
    say(type="system", subtype="init", session_id=new, model="m")
    with open(f"{folder}/{new}.jsonl", "a") as f: f.write(words + "\\n")
    if words == "long": time.sleep(2)
    say(type="assistant", message={"content": [{"type": "text", "text": "ok"}]})
    say(type="result", is_error=False, result="ok", usage={"input_tokens": 5, "output_tokens": 1})
"""


class Compact(unittest.TestCase):
    for name in ("tearDown", "start", "shell", "call", "agent", "until", "wait"):
        locals()[name] = DAEMON[name]
    new, events = Commands.new, Commands.events

    def setUp(self):
        DAEMON["setUp"](self)
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write(CLAUDE.replace("PYTHON", sys.executable).replace("HOME", self.home))
        os.chmod(fake, 0o755)
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        os.environ["VITALS_CLAUDE"] = fake
        self.addCleanup(os.environ.pop, "VITALS_CLAUDE", None)
        self.proc.terminate(), self.proc.wait(20)
        self.start()

    def runs(self): return [json.loads(line) for line in open(f"{self.home}/runs")]

    def compact(self, id, how, wish=""):
        with open(f"{self.home}/how", "w") as f:
            f.write(how)
        return self.call("POST", f"/api/agents/{id}/compact", {"wish": wish})

    def talk(self, words):
        id = self.new(prompt=words)
        self.wait(id, "idle")
        return id, self.agent(id)["session"]

    def test_the_agent_goes_on_from_the_summary(self):
        id, old = self.talk("The number is 4711")
        whole = open(f"{self.home}/cfg/projects/-p/{old}.jsonl").read()
        self.assertEqual(self.compact(id, "works", "keep\nthe number")[0], 200)
        self.assertTrue(self.until(lambda: self.agent(id)["shortened"]))
        a, end, run = self.wait(id, "idle"), self.events(id, "done")[-1], self.runs()[-1]
        self.assertEqual((run["words"], run["old"], a["session"]), ("/compact keep the number", old, run["new"]))
        self.assertNotEqual(a["session"], old)
        self.assertEqual(open(f"{self.home}/cfg/projects/-p/{old}.jsonl").read(), whole)
        self.assertEqual((end["why"], a["turns"]), ("shortened", 1))
        self.assertIn("about 4,570 tokens in place of 155,000", end["text"])
        self.assertEqual((self.events(id, "usage")[-1]["tokens_in"], self.events(id, "usage")[-1]["cost_micros"]), (155000, 20000))
        self.assertEqual([e["text"] for e in self.events(id, "say")], ["ok"])  # the summary is no answer
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Which number?"})
        self.assertTrue(self.until(lambda: len(self.runs()) == 3))
        self.wait(id, "idle")
        run = self.runs()[-1]
        self.assertEqual((run["old"], run["new"], "--disable-slash-commands" in run["args"]), (a["session"], a["session"], True))
        # Now it can look up what is not in the summary.
        server = json.loads(run["args"][run["args"].index("--mcp-config") + 1])["mcpServers"]["vitals"]
        lines = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
                 {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list", "params": {}}]
        said = subprocess.run([server["command"], *server["args"]], input="".join(json.dumps({"jsonrpc": "2.0", **x}) + "\n" for x in lines), capture_output=True, text=True, timeout=20)
        self.assertIn('"look_back"', said.stdout)
        # From now on it no longer knows the whole one, whatever happens to another try.
        self.compact(id, "does nothing")
        self.assertTrue(self.wait(id, "failed")["doing"].endswith("The agent goes on from its last summary, as before"))

    def test_whatever_goes_wrong_the_agent_keeps_the_whole_conversation(self):
        self.assertEqual(self.compact(self.new(), "works")[0], 409)  # nothing was said yet
        id, old = self.talk("The number is 4711")
        self.assertEqual(self.compact(id, "does nothing")[0], 200)
        a = self.wait(id, "failed")
        self.assertIn("No messages to compact", a["doing"])
        # Claude Code takes any words for a summary.
        self.compact(id, "says little")
        self.assertTrue(self.until(lambda: "Claude Code gave no whole summary. The agent still knows the whole conversation" in self.wait(id, "failed")["doing"]))
        self.assertEqual((self.agent(id)["session"], os.listdir(f"{self.home}/cfg/projects/-p")), (old, [f"{old}.jsonl"]))
        ends = [(lambda: self.call("POST", f"/api/agents/{id}/stop", {}), "stopped", "Stopped"), (lambda: self.proc.terminate(), "failed", "Vitals closed"),
                (lambda: self.proc.send_signal(signal.SIGKILL), "failed", "Vitals stopped")]
        for i, (end, state, why) in enumerate(ends):
            before = len(self.runs())
            self.assertEqual(self.compact(id, "hangs")[0], 200)
            self.assertTrue(self.until(lambda: len(self.runs()) > before and os.path.exists(f"{self.home}/cfg/projects/-p/{self.runs()[-1]['new']}.jsonl")))
            self.assertEqual(self.compact(id, "hangs")[0], 409)  # it is at it already
            end()
            if i > 0:
                self.proc.wait(20)
                self.start()
            a = self.wait(id, state)
            self.assertTrue(why in a["doing"] and a["doing"].endswith("The agent still knows the whole conversation"), a["doing"])
            self.assertEqual((a["session"], a["shortened"]), (old, False))
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Which number?"})
        self.wait(id, "idle")
        self.assertEqual(self.runs()[-1]["old"], old)

    def test_one_that_still_waits_when_vitals_ends_is_not_forgotten_in_silence(self):
        id, _ = self.talk("hello")
        said = lambda: [e["text"] for e in self.events(id, "note") if "Nothing was shortened" in e["text"]]
        for end in (self.proc.kill, self.proc.terminate):
            before = len(said())
            self.call("POST", f"/api/agents/{id}/prompt", {"text": "BIG TASK"})
            self.wait(id, "working")
            self.assertEqual(self.compact(id, "works")[0], 200)
            getattr(self.proc, end.__name__)()
            self.proc.wait(20)
            self.start()
            self.assertEqual(said()[before:], ["Nothing was shortened. Vitals ended before it came to that. Send /compact again. The agent still knows the whole conversation"])
            self.proc.kill(), self.proc.wait(20), self.start()
            self.assertEqual(len(said()), before + 1)

    def idle_after(self, id, runs):
        self.assertTrue(self.until(lambda: len(self.runs()) == runs, seconds=15), [r["words"] for r in self.runs()])
        self.wait(id, "idle")
        return self.runs()[-1]

    def test_a_message_comes_after_the_summary_and_with_ctrl_c_before_it(self):
        id, old = self.talk("hello")
        write = lambda text: self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": text})[0], 200)
        press = lambda: self.call("POST", f"/api/agents/{id}/stop?only=turn", {})[1]["note"]
        self.compact(id, "slow")
        self.assertTrue(self.until(lambda: len(self.runs()) == 2))
        write("Which number?")
        run = self.idle_after(id, 3)
        self.assertEqual([r["words"] for r in self.runs()], ["hello", "/compact", "Which number?"])
        self.assertTrue(run["old"] == self.runs()[1]["new"] != old, self.runs())
        self.compact(id, "hangs")
        self.assertTrue(self.until(lambda: len(self.runs()) == 4))
        time.sleep(1.5)  # so soon after a message that waited, Ctrl+C may still be meant for that one
        write("And now?")
        self.assertEqual(press(), "Your message goes first. The conversation stays as long as it is")
        # It is told nothing of work that was put aside, because there was none.
        again = self.idle_after(id, 5)
        self.assertEqual((again["words"], again["old"]), ("And now?", run["new"]))
        self.assertIn("The agent goes on from its last summary, as before", self.events(id, "stopped")[-1]["text"])
        self.assertEqual([e["text"] for e in self.events(id, "user")], ["hello", "Which number?", "And now?"])

    def test_ctrl_c_is_for_messages_and_what_was_put_aside_comes_once(self):
        id, _ = self.talk("hello")
        write = lambda text: self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": text})[0], 200)
        press = lambda: self.call("POST", f"/api/agents/{id}/stop?only=turn", {})[1]["note"]
        # With only that waiting it stops the turn as always.
        write("long")
        self.assertTrue(self.until(lambda: len(self.runs()) == 2))
        self.compact(id, "works")
        self.assertEqual(press(), "")
        self.idle_after(id, 3)
        self.assertEqual(([r["words"] for r in self.runs()], [e["text"] for e in self.events(id, "stopped")]), (["hello", "long", "/compact"], ["Stopped"]))
        # A request that no engine began with goes along with the message it made room for, with what the person ran before it.
        self.call("POST", f"/api/agents/{id}/run", {"command": "echo a$((40 + 2))b"})
        self.assertTrue(self.until(lambda: self.events(id, "ran")))
        write("BIG TASK")
        self.assertTrue(self.until(lambda: len(self.runs()) == 4))
        self.compact(id, "works", "keep the names")
        write("Use cents")
        self.assertEqual(press(), "It reads your message now, then goes on with its work")
        self.idle_after(id, 6)
        write("Thanks")
        self.idle_after(id, 7)
        told = [r["words"] for r in self.runs()[3:]]
        self.assertEqual([[t.count(w) for w in ("BIG TASK", "a42b", "Use cents")] for t in told], [[1, 1, 0], [1, 1, 1], [0, 0, 0], [0, 0, 0]], told)
        self.assertEqual(told[2:], ["/compact keep the names", "Thanks"])

    def test_it_waits_for_the_turn_and_is_never_read_as_a_message(self):
        id, _ = self.talk("hello")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "long"})
        self.wait(id, "working")
        self.assertEqual([self.compact(id, "works")[0] for _ in range(2)], [200, 200])
        self.assertTrue(self.until(lambda: self.agent(id)["shortened"]))
        self.wait(id, "idle")
        self.assertEqual([r["words"] for r in self.runs()], ["hello", "long", "/compact"])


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
