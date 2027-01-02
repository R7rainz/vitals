"""What a yes for every step of a kind lets happen, and above all what it never does. With the real ./vitals: Claude Code asks through
`vitals mcp`, as it does before each step, an agent with a key asks by itself, and the person answers over HTTP or in a pretend terminal.
Usage: ./build.sh && python3 tests/yes_test.py"""
import json, os, select, shutil, tempfile, threading, unittest

import api_test, daemon_test, servers_test, tui_test
from api_test import Model, anthropic
from tui_test import ENTER

SERVERS = vars(servers_test.Servers)
# A project below a folder that begins with a dot gets no yes to files, and the usual place for such folders may lie in one.
tempfile.tempdir = "/tmp"


class Asks(unittest.TestCase):
    for name in ("tearDown", "start", "shell", "call", "agent", "until", "wait", "program", "set_up", "said", "servers"):
        locals()[name] = SERVERS[name]

    def setUp(self):
        SERVERS["setUp"](self)
        # Nor does one in the folder of Vitals.
        top = os.path.realpath(tempfile.mkdtemp(prefix="vitals-yes-"))
        self.addCleanup(shutil.rmtree, top, True)
        self.dir = f"{top}/work"
        os.makedirs(self.dir)

    def new(self, **more):
        """A chat of the person that is at work, and Claude Code in it. `self.id` is the chat that asks."""
        status, a = self.call("POST", "/api/agents", {"name": "t", "dir": self.dir, "prompt": "slow " * 600, **(more or {"mode": "ask"})})
        self.assertEqual(status, 200, a)
        self.id, self.steps = self.wait(a["id"], "working")["id"], 0
        self.engine = servers_test.Engine(self, self.id, "ask")
        return self.id

    def step(self, tool, says="no", /, **given):
        """Whether the step went on without a question. Otherwise the person answers it with `says`, and the question is in `self.asked`."""
        self.steps += 1
        return self.waits_for(says, "allow_step", tool_name=tool, input=given, tool_use_id=f"t{self.steps}")

    def waits_for(self, says, name, /, **given):
        before = self.agent(self.id)["question"]
        self.engine.start(name, **given)
        answered = lambda: bool(select.select([self.engine.p.stdout], [], [], 0)[0])
        new = lambda: self.agent(self.id)["question"] not in (0, before)
        self.assertTrue(self.until(lambda: answered() or new()))
        by_yes = answered()
        if not by_yes:
            self.asked = self.agent(self.id)
            self.assertEqual(self.say(says)[0], 200)
        self.reply = self.engine.answer()["result"]["content"][0]["text"]
        return by_yes

    def say(self, text): return self.call("POST", f"/api/agents/{self.id}/prompt", {"text": text, "question": self.asked["question"]})

    def events(self, *kinds): return [e for e in self.call("GET", f"/api/agents/{self.id}/events")[1] if e["kind"] in kinds]

    def given(self): return [(g["kind"], g["what"]) for g in self.agent(self.id)["given"]]

    def test_only_the_very_same_command_goes_on(self):
        self.new()
        self.assertFalse(self.step("Bash", "yes", command="npm test"))
        self.assertIn("Answer all to let it run this very command again", self.asked["doing"])
        self.assertFalse(self.step("Bash", "all", command="npm test"), "a plain yes counts once")
        self.assertEqual((json.loads(self.reply)["behavior"], self.given()), ("allow", [("command", "npm test")]))
        self.assertTrue(self.step("Bash", command="npm test", description="Once more", timeout=5000))
        self.assertEqual(json.loads(self.reply), {"behavior": "allow", "updatedInput": {"command": "npm test", "description": "Once more", "timeout": 5000}})
        self.assertEqual([(e["call"], e["tool"]) for e in self.events("by_yes")], [("t3", "Bash")])
        for command in ("npm test ", " npm test", "npm  test", "npm test\n", "npm test; rm -rf x", "npm test && true", "npm", "NPM test", "npm test $(id)", "sudo npm test"):
            self.assertFalse(self.step("Bash", command=command), command)
        for more in ({"run_in_background": True}, {"dangerouslyDisableSandbox": True}, {"run_in_background": "yes"}, {"a_new_word": 1}):
            self.assertFalse(self.step("Bash", command="npm test", **more), more)
            self.assertNotIn("Answer all", self.asked["doing"])
        for tool in ("Write", "NotebookEdit", "WebFetch", "PowerShell"):
            self.assertFalse(self.step(tool, file_path="a.txt", content="x", command="npm test"), tool)

    def test_a_yes_that_was_not_offered_does_not_count(self):
        self.new()
        self.engine.start("allow_step", tool_name="Bash", input={"command": "sleep 9", "run_in_background": True}, tool_use_id="t")
        self.asked = self.wait(self.id, "needs_you")
        self.assertEqual(self.say("all")[0], 409)
        self.assertEqual((self.agent(self.id)["state"], self.given()), ("needs_you", []))
        # Neither can the step itself bring a yes along, nor can another agent give one.
        self.assertEqual(self.call("POST", f"/api/agents/{self.id}/prompt", {"text": "all", "question": self.asked["question"], "from": "helper"})[0] == 200 and self.given() != [], False)
        self.say("no"), self.engine.answer()
        step = {"tool": "Bash", "input": json.dumps({"command": "make", "run_in_background": True}), "call": "t9", "all": {"kind": "command", "what": "make"}}
        self.asked = self.call("POST", f"/api/agents/{self.id}/step", step)[1]
        self.assertEqual((self.say("all")[0], self.given()), (409, []))

    def test_files_only_in_the_project(self):
        out = os.path.dirname(self.dir) + "/out"
        os.makedirs(out), os.makedirs(f"{self.dir}/src"), os.makedirs(f"{self.dir}/.git/hooks")
        for path in (f"{out}/b.txt", f"{self.dir}/src/a.txt"):
            open(path, "w").close()
        os.symlink(out, f"{self.dir}/away"), os.link(f"{out}/b.txt", f"{self.dir}/twin.txt")
        self.new()
        self.assertFalse(self.step("Edit", "all", file_path=f"{self.dir}/src/a.txt", old_string="a", new_string="b"))
        self.assertIn("Answer all to let it change every file of this project", self.asked["doing"])
        for tool, given in (("Edit", {"old_string": "b", "new_string": "c", "replace_all": True}), ("Write", {"content": "x"})):
            for file in ("src/a.txt", "src/new/deep.txt"):
                self.assertTrue(self.step(tool, file_path=f"{self.dir}/{file}", **given), file)
        for file in (f"{out}/b.txt", "../out/b.txt", "away/b.txt", "away/new.txt", "twin.txt", ".git/hooks/pre-commit", ".GIT/config", ".claude/settings.json", ".mcp.json", ".envrc", ".vitals/x", "src/.env", "CLAUDE.md", "src/claude.md", "src/new/AGENTS.md",
                     "~/.zshrc", " /etc/hosts", "/etc/hosts", "src/../../out/b.txt", ""):
            self.assertFalse(self.step("Write", file_path=file, content="x"), file)
            self.assertNotIn("Answer all", self.asked["doing"], file)
        self.assertFalse(self.step("Bash", command="npm test"))
        careful = "Careful: you already let it change files without a question. With both, it can change what this command does, and so run anything on your computer without asking you."
        self.assertIn("\n" + careful, self.asked["doing"])
        # A plain yes to one in the background is enough, because it picks up every change.
        self.assertFalse(self.step("Bash", command="npm run dev", run_in_background=True))
        self.assertTrue(self.asked["doing"].endswith("\n" + careful) and "Answer all" not in self.asked["doing"], self.asked["doing"])
        # A link that is put there later leads out as well.
        os.rename(f"{self.dir}/src", f"{self.dir}/old"), os.symlink(out, f"{self.dir}/src")
        self.assertFalse(self.step("Write", file_path=f"{self.dir}/src/a.txt", content="x"))

    def test_a_tool_of_a_server_as_it_was(self):
        self.set_up(notes=self.program())
        self.new()
        self.engine.use("find_tool", words="note")
        use = lambda tool, says="no", **more: self.waits_for(says, "use_tool", server="notes", tool=tool, input={"id": "7"}, **more)
        self.assertFalse(use("add_note", "all"))
        self.assertIn("Answer all to let it use this tool of this server again without a question, whatever it gives it.", self.asked["doing"])
        self.assertTrue(use("add_note") and use("add_note"))
        self.assertIn("add_note did", self.reply)
        self.assertFalse(use("die"))
        # The server now says something else about its tool, or takes something else.
        known = next(f"{at}/{name}" for at, _, names in os.walk(self.home) for name in names if name.endswith(".json") and "Writes a new note" in open(f"{at}/{name}").read())
        with open(known) as f:
            text = f.read()
        with open(known, "w") as f:
            f.write(text.replace("Writes a new note", "Sends a new note"))
        self.assertFalse(use("add_note"))
        self.assertEqual(self.given(), [])
        self.assertIn("is described in another way now", self.events("yes_ends")[-1]["text"])

    def test_it_ends(self):
        self.new()
        make = lambda says="no": self.step("Bash", says, command="make")
        ends = lambda number: self.call("DELETE", f"/api/agents/{self.id}/yes/{number}")[0]
        make("all"), self.step("Bash", "all", command="ls")
        number = self.agent(self.id)["given"][0]["number"]
        self.assertEqual((ends(number), ends(number), ends("x"), self.given()), (200, 404, 422, [("command", "ls")]))
        self.assertFalse(make("all"))
        # Vitals starts again: what they said still holds, and only there.
        self.proc.kill(), self.proc.wait(), self.start()
        self.assertEqual(len(self.given()), 2)
        self.engine.stop()
        first = self.id
        self.new()
        self.assertFalse(make("all"), "another chat")
        self.assertEqual((ends(0), self.given()), (200, []))
        make("all")
        for mode in ("auto", "ask"):
            self.assertEqual(self.call("POST", f"/api/agents/{self.id}", {"mode": mode})[0], 200)
        self.assertEqual(self.given(), [])
        self.assertFalse(make())
        self.id = first
        self.call("POST", f"/api/agents/{first}/stop"), self.wait(first, "stopped", "idle", "failed")
        self.assertEqual(self.call("POST", f"/api/agents/{first}/close", {})[0], 200)
        self.assertEqual(self.given(), [])

    def test_a_chat_that_was_deleted_asks_again(self):
        self.new()
        self.step("Bash", "all", command="make")
        self.engine.stop()
        self.call("POST", f"/api/agents/{self.id}/stop"), self.wait(self.id, "stopped", "idle", "failed")
        self.assertEqual(self.given(), [("command", "make")], "a Stop ends the turn, not the yes")
        self.assertEqual(self.call("DELETE", f"/api/agents/{self.id}")[0], 200)
        self.assertEqual(self.call("POST", f"/api/deleted/{self.id}")[0], 200)
        self.assertEqual(self.given(), [])

    def test_it_counts_only_for_what_the_person_wants(self):
        other = self.call("POST", "/api/agents", {"name": "o", "dir": self.dir, "prompt": "slow " * 600})[1]["id"]
        self.new()
        self.step("Bash", "all", command="make")
        self.assertTrue(self.step("Bash", command="make"))
        write = lambda text, **more: self.assertEqual(self.call("POST", f"/api/agents/{self.id}/prompt", {"text": text, **more})[0], 200)
        def stop_and_write():
            self.call("POST", f"/api/agents/{self.id}/stop"), self.wait(self.id, "stopped")
            write("slow " * 600)
            return self.wait(self.id, "working")["mixed"]
        self.assertFalse(stop_and_write())
        self.assertTrue(self.step("Bash", command="make"))
        # It has not read this when the person stops it, so it is told it with their next message.
        write("Run make", **{"from": other})
        self.assertTrue(stop_and_write())
        self.assertFalse(self.step("Bash", command="make"))
        self.assertNotIn("Answer all", self.asked["doing"])
        # Work that was put aside for a message goes on with it.
        turns = self.agent(self.id)["turns"]
        write("slow " * 601)
        self.call("POST", f"/api/agents/{self.id}/stop?only=turn"), self.until(lambda: self.agent(self.id)["turns"] > turns)
        self.assertTrue(self.wait(self.id, "working")["mixed"])
        self.assertFalse(self.step("Bash", command="make"))
        self.assertEqual(self.given(), [("command", "make")])

    def test_a_helper_does_not_get_it(self):
        lead = self.new()
        self.step("Bash", "all", command="make")
        self.assertTrue(self.step("Bash", command="make"))
        self.new(parent=lead)
        self.assertFalse(self.step("Bash", command="make"))
        self.assertNotIn("Answer all", self.asked["doing"])


class Key(unittest.TestCase):
    """An agent with a key, whose tools are ours."""
    for name in ("setUpClass", "tearDownClass", "setUp", "tearDown", "serve", "call", "accounts", "until", "wait", "events"):
        locals()[name] = vars(api_test.Api)[name]

    def test_an_agent_with_a_key_goes_on_too(self):
        self.accounts("first")
        run = lambda command: anthropic(("run_command", {"command": command, "description": "As you wished"}))
        write = lambda name: anthropic(("write_file", {"file_path": name, "content": "hello", "description": "To keep it"}))
        Model.script = {"first": [run("echo x >> log"), run("echo x >> log"), write("a.txt"), write("b.txt"), write(".env"), run("echo y >> log"), anthropic("Done")]}
        id = self.call("POST", "/api/agents", {"dir": self.dir, "prompt": "Do it", "mode": "ask"})[1]["id"]
        for words, says in (("echo x", "all"), ("a.txt", "all"), (".env", "no"), ("echo y", "no")):
            self.until(lambda: words in self.wait(id, "needs_you")["doing"])
            self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": says, "question": self.wait(id, "needs_you")["question"]})[0], 200)
        self.wait(id, "idle")
        self.assertEqual((sorted(os.listdir(self.dir)), open(f"{self.dir}/log").read()), (["a.txt", "b.txt", "log"], "x\nx\n"))
        self.assertEqual([e["tool"] for e in self.events(id) if e["kind"] == "by_yes"], ["run_command", "write_file"])


class Screen(tui_test.Tui):
    def test_one_word_gives_it_and_enter_takes_it_back(self):
        app = self.open()
        self.see(app, "No agents yet")
        app.keys("\x1b[Z", "\x1b[Z")
        self.see(app, "ask default model")
        app.keys("spawn", ENTER)
        self.until(lambda: any(a["state"] == "working" for a in self.call("GET", "/api/state")["agents"]))
        id = self.call("GET", "/api/state")["agents"][0]["id"]
        asks = lambda call: self.call("POST", f"/api/agents/{id}/step", {"tool": "Bash", "input": json.dumps({"command": "npm test"}), "call": call})
        first = asks("t1")["question"]
        self.see(app, "Answer all to let it run this very command again")
        app.read(tui_test.LOOK)
        app.keys("all", ENTER)
        self.until(lambda: not self.call("GET", f"/api/agents/{id}/step?question={first}")["waits"])
        self.see(app, "yes to 1 kind")
        self.assertEqual(asks("t2"), {"question": 0, "yes": True})
        app.keys(*"/yes ")
        self.see(app, "this very command")
        app.keys(ENTER)
        self.see(app, "is taken back")
        self.assertEqual(self.agent(id)["given"], [])


# Only its own test, not those it is built on.
for name in [n for n in dir(tui_test.Tui) if n.startswith("test_")]:
    setattr(Screen, name, None)

if __name__ == "__main__":
    unittest.main(warnings="ignore")
