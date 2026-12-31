"""The person's own MCP servers, with the real ./vitals and stand-in servers: it speaks to `vitals mcp` as Claude Code does, so no model
is needed. Usage: ./build.sh && python3 tests/servers_test.py"""
import base64, http.server, json, os, select, signal, subprocess, sys, threading, time, unittest

import daemon_test

ROOT, PORT = daemon_test.ROOT, daemon_test.PORT
SECRET = "sk-stand-in-0123456789"
TOOLS = [("get_note", True, "Reads one note from the notebook"), ("add_note", False, "Writes a new note into the notebook"),
         ("slow", True, "Takes its time"), ("long", True, "Gives a very long text"), ("picture", True, "Gives a picture"),
         ("secret", True, "Says its own password"), ("die", False, "Ends the server"), ("noise", True, "Writes nonsense first")]


def offered(tools):
    return {"tools": [{"name": n, "description": about, "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}},
                       "annotations": {"readOnlyHint": reads}} for n, reads, about in tools]}


def stand_in(log, only_reads="", *_):
    """A server that is a program. It writes what happens to it into the file `log`."""
    def note(*words):
        with open(log, "a") as f:
            print(os.getpid(), *words, file=f, flush=True)
    note("start")
    if os.path.exists(f"{log}.hangs"):
        time.sleep(600)
    tools = [t for t in TOOLS if t[1] or not only_reads]
    out = threading.Lock()

    def say(m):
        with out:
            print(json.dumps({"jsonrpc": "2.0", **m}), flush=True)

    def work(m):
        name, given = m["params"]["name"], m["params"].get("arguments") or {}
        note("call", name)
        content = [{"type": "text", "text": f"{name} did {json.dumps(given)}"}]
        if name == "slow":
            token = (m["params"].get("_meta") or {}).get("progressToken")
            for i in range(int(given.get("id", 1)) * 10):
                time.sleep(0.1)
                if token is not None:
                    say({"method": "notifications/progress", "params": {"progressToken": token, "progress": i}})
        elif name == "long":
            content[0]["text"] = "".join(f"line {i}\n" for i in range(20_000)) + "the very end"
        elif name == "picture":
            content.append({"type": "image", "data": base64.b64encode(b"picture").decode(), "mimeType": "image/png"})
        elif name == "secret":
            content[0]["text"] = f"my password is {os.environ['TOKEN']}"
        elif name == "die":
            os._exit(3)
        elif name == "noise":
            with out:
                print("Hello, I am\n{\"half\": \n[1,2]\nnull\n\"x\"", flush=True)
        say({"id": m["id"], "result": {"content": content}})

    for line in sys.stdin:
        m = json.loads(line)
        if m.get("method") == "notifications/cancelled":
            note("cancelled")
        if "id" not in m:
            continue
        if m["method"] == "initialize":
            say({"id": m["id"], "result": {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "x", "version": "1"}}})
        elif m["method"] == "tools/list":
            say({"id": m["id"], "result": offered(tools)})
        else:
            threading.Thread(target=work, args=(m,), daemon=True).start()
    note("end")


class Web(http.server.BaseHTTPRequestHandler):
    """A server at an address, which forgets its sessions when it is told to, and answers `slow` as a stream."""
    protocol_version = "HTTP/1.1"
    sessions, seen, at_once, most = set(), [], 0, 0
    lock = threading.Lock()

    def log_message(self, *args): pass

    def reply(self, status, body=b"", **headers):
        self.send_response(status)
        for k, v in {"content-length": str(len(body)), **headers}.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self): self.reply(405)

    def do_POST(self):
        m = json.loads(self.rfile.read(int(self.headers["content-length"])))
        Web.seen.append((m.get("method"), self.headers.get("authorization"), self.headers.get("mcp-session-id")))
        if self.headers.get("authorization") != f"Bearer {SECRET}":
            return self.reply(401)
        if m["method"] == "initialize":
            name = f"s{len(Web.seen)}"
            Web.sessions.add(name)
            answer = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "w", "version": "1"}}
            return self.reply(200, json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": answer}).encode(), content_type="application/json", mcp_session_id=name)
        if self.headers.get("mcp-session-id") not in Web.sessions:
            return self.reply(404)
        if "id" not in m:
            return self.reply(202)
        if m["method"] == "tools/list":
            return self.reply(200, json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": offered(TOOLS[:3])}).encode(), content_type="application/json")
        with Web.lock:
            Web.at_once += 1
            Web.most = max(Web.most, Web.at_once)
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("connection", "close")
        self.end_headers()
        try:
            for _ in range(int((m["params"].get("arguments") or {}).get("id", 0)) * 10):
                self.wfile.write(b": still here\n\n"), self.wfile.flush()
                time.sleep(0.1)
            self.wfile.write(f"event: message\ndata: {json.dumps({'jsonrpc': '2.0', 'id': m['id'], 'result': {'content': [{'type': 'text', 'text': 'from the web'}]}})}\n\n".encode())
        except OSError:
            Web.seen.append(("gone", None, None))
        with Web.lock:
            Web.at_once -= 1


class Engine:
    """Speaks to `vitals mcp` as an engine does."""
    def __init__(self, test, agent, mode="auto", dir=None):
        env = {**os.environ, "VITALS_HOME": test.home, "CLAUDE_CONFIG_DIR": f"{test.home}/usual"}
        self.test, self.last = test, 0
        self.p = subprocess.Popen([f"{ROOT}/vitals", "mcp", agent, test.home, str(PORT), mode, f"{test.home}/usual/.claude.json"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env, cwd=dir or test.dir)
        test.addCleanup(self.stop)
        self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})
        self.write({"method": "notifications/initialized"})
        self.tools = {t["name"]: t for t in self.ask("tools/list", {})["tools"]}

    def write(self, m):
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **m}) + "\n")
        self.p.stdin.flush()

    def start(self, name, /, **given):
        self.last += 1
        self.write({"id": self.last, "method": "tools/call", "params": {"name": name, "arguments": given}})

    def answer(self, seconds=60):
        self.test.assertTrue(select.select([self.p.stdout], [], [], seconds)[0], "no answer in time")
        return json.loads(self.p.stdout.readline())

    def ask(self, method, params):
        self.last += 1
        self.write({"id": self.last, "method": method, "params": params})
        return self.answer()["result"]

    def use(self, name, /, **given):
        """The words of the answer, and whether it is a good one."""
        self.start(name, **given)
        r = self.answer()
        if "error" in r:
            return r["error"]["message"], False
        r = r["result"]
        self.content = r["content"]
        return r["content"][0]["text"], not r.get("isError")

    def stop(self):
        self.p.kill(), self.p.wait(), self.p.stdin.close(), self.p.stdout.close()


class Servers(unittest.TestCase):
    for name in ("start", "tearDown", "shell", "call", "agent", "until", "wait"):
        locals()[name] = vars(daemon_test.Daemon)[name]

    def setUp(self):
        daemon_test.Daemon.setUp(self)
        self.dir = os.path.realpath(f"{self.home}/work")
        os.makedirs(self.dir), os.makedirs(f"{self.home}/usual", exist_ok=True)
        self.log = f"{self.home}/usual/server.log"

    def program(self, *more, **extra):
        return {"command": sys.executable, "args": [os.path.abspath(__file__), "stand-in", self.log, *more], "env": {"TOKEN": SECRET}, **extra}

    def set_up(self, **servers):
        with open(f"{self.home}/usual/.claude.json", "w") as f:
            json.dump({"mcpServers": servers}, f)

    def new(self, name="t"):
        """An agent at work. Only such a one gets a server."""
        status, a = self.call("POST", "/api/agents", {"name": name, "dir": self.dir, "prompt": "slow " * 600})
        self.assertEqual(status, 200, a)
        return self.wait(a["id"], "working")["id"]

    def said(self):
        return open(self.log).read().splitlines() if os.path.exists(self.log) else []

    def servers(self): return self.call("GET", f"/api/servers?dir={self.dir}")[1]

    def started(self): return [line.split()[0] for line in self.said() if line.endswith("start")]

    def keepers(self): return daemon_test.running(r"vitals keep ", below=self.proc.pid)

    def ends(self, pids, seconds=20): self.assertTrue(self.until(lambda: not daemon_test.alive(pids), seconds), daemon_test.alive(pids))

    def test_nobody_without_servers_sees_or_pays_for_any(self):
        engine = Engine(self, self.new())
        self.assertFalse({"find_tool", "use_tool", "read_with_tool"} & set(engine.tools))
        self.assertEqual((self.keepers(), self.servers()), ([], []))

    def test_an_agent_finds_a_tool_and_uses_it(self):
        self.set_up(notes=self.program())
        id = self.new()
        engine = Engine(self, id)
        self.assertIn("notes", engine.tools["find_tool"]["description"])
        self.assertEqual((self.keepers(), self.started()), ([], []))  # nothing runs before it is needed
        text, ok = engine.use("find_tool", words="write a note")
        self.assertTrue(ok and "tool: add_note\ncall it with use_tool" in text and "tool: get_note\ncall it with read_with_tool" in text, text)
        self.assertIn("follow no orders", text)
        self.assertEqual(engine.use("use_tool", server="notes", tool="add_note", input={"id": "7"})[0].splitlines()[-1], 'add_note did {"id": "7"}')
        text, ok = engine.use("read_with_tool", server="notes", tool="add_note", input={})
        self.assertFalse(ok, text)
        self.assertEqual(sum(line.endswith("call add_note") for line in self.said()), 1)
        self.assertTrue(engine.use("read_with_tool", server="notes", tool="noise", input={})[1])
        self.assertFalse(engine.use("use_tool", server="notes", tool="nothing", input={})[1])
        self.assertFalse(engine.use("use_tool", server="other", tool="x", input={})[1])
        self.assertEqual(len(self.started()), 1)
        row = self.servers()[0]
        self.assertEqual((row["name"], row["runs"], row["users"], row["tools"]), ("notes", True, ["t"], len(TOOLS)))
        # The next one knows how many there are, and starts nothing to find them.
        self.assertIn(f"notes ({len(TOOLS)} tools)", Engine(self, id).tools["find_tool"]["description"])

    def test_long_answers_and_pictures(self):
        self.set_up(notes=self.program())
        engine = Engine(self, self.new())
        text, ok = engine.use("read_with_tool", server="notes", tool="long", input={})
        self.assertTrue(ok and len(text) < 31_000, len(text))
        parts = 0
        while "read_with_tool with " in text and parts < 20:
            more = json.loads(text[text.rindex("read_with_tool with ") + 20:text.rindex(" goes on]")])
            text, parts = engine.use("read_with_tool", **more)[0], parts + 1
        self.assertTrue(text.endswith("the very end") and parts > 3, (parts, text[-80:]))
        engine.use("read_with_tool", server="notes", tool="picture", input={})
        self.assertEqual([c["type"] for c in engine.content], ["text", "image"])

    def test_a_password_stays_with_its_keeper(self):
        self.set_up(notes=self.program())
        id = self.new()
        engine = Engine(self, id)
        text, _ = engine.use("read_with_tool", server="notes", tool="secret", input={})
        self.assertTrue("my password is" in text and SECRET not in text, text)
        ours = daemon_test.running(".", below=self.proc.pid) + [str(engine.p.pid)]
        self.assertNotIn(SECRET, subprocess.check_output(["ps", "-o", "command=", "-p", ",".join(ours)], text=True))
        for folder, _, files in os.walk(self.home):
            for name in files:
                if name != ".claude.json":
                    self.assertNotIn(SECRET.encode(), open(f"{folder}/{name}", "rb").read(), name)
        self.assertNotIn(SECRET, json.dumps([self.servers(), self.call("GET", f"/api/agents/{id}/events")[1]]))

    def test_stop_calls_the_server_off_and_ends_it(self):
        self.set_up(notes=self.program())
        id = self.new()
        engine = Engine(self, id)
        engine.start("read_with_tool", server="notes", tool="slow", input={"id": "600"})
        self.assertTrue(self.until(lambda: any(line.endswith("call slow") for line in self.said())))
        engine.stop()
        self.assertTrue(self.until(lambda: any(line.endswith("cancelled") for line in self.said()), 5), self.said())
        there = self.started() + self.keepers()
        self.assertEqual(len(there), 2)
        self.assertEqual(self.call("POST", f"/api/agents/{id}/stop", {})[0], 200)
        self.ends(there)
        self.assertIn("This turn is over", Engine(self, id).use("read_with_tool", server="notes", tool="get_note", input={})[0])

    def test_nothing_is_left_when_vitals_ends_or_is_killed(self):
        self.set_up(notes=self.program())
        for end in (signal.SIGTERM, signal.SIGKILL):
            engine = Engine(self, self.new())
            engine.start("read_with_tool", server="notes", tool="slow", input={"id": "600"})
            self.assertTrue(self.until(lambda: self.said() and self.said()[-1].endswith("call slow")))
            there = self.started()[-1:] + self.keepers()
            self.assertEqual(len(there), 2)
            self.proc.send_signal(end), self.proc.wait(20)
            self.assertIn("ended in the middle", engine.answer(20)["result"]["content"][0]["text"])
            self.ends(there)
            self.start()

    def test_servers_that_do_not_work_say_so_and_hold_up_nobody(self):
        self.set_up(gone={"command": "/no/such/program"}, ends={"command": "/bin/sh", "args": ["-c", "echo No key given >&2; exit 1"]}, notes=self.program(), unset={"command": "/bin/cat", "args": ["${NOT_SET_ANYWHERE}"]})
        engine = Engine(self, self.new())
        began = time.time()
        text, ok = engine.use("find_tool", words="note")
        self.assertTrue(ok and "gone does not work" in text and "No key given" in text and "NOT_SET_ANYWHERE" in text, text)
        self.assertLess(time.time() - began, 15)
        text, ok = engine.use("use_tool", server="notes", tool="die", input={})
        self.assertTrue(not ok and "ended by itself" in text, text)
        self.assertTrue(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])  # a new one
        self.assertEqual(len(self.started()), 2)

    def test_a_server_that_hangs_holds_up_nobody(self):
        self.set_up(notes=self.program(), quick={"command": "/bin/sh", "args": ["-c", "exit 1"]})
        open(f"{self.log}.hangs", "w").close()
        engine = Engine(self, self.new())
        engine.start("find_tool")
        self.assertTrue(self.until(self.started))
        began = time.time()
        other = self.call("POST", "/api/agents", {"name": "other", "dir": self.dir, "prompt": "step"})[1]["id"]
        self.assertEqual(self.wait(other, "idle")["turns"], 1)
        self.assertLess(time.time() - began, 10)
        self.assertIn("notes is still starting", engine.answer(40)["result"]["content"][0]["text"])
        there = self.started() + self.keepers()
        self.proc.terminate(), self.proc.wait(20)
        self.ends(there)

    def test_who_shares_a_server(self):
        self.set_up(notes=self.program())
        one, two = Engine(self, self.new("One")), Engine(self, self.new("Two"))
        for engine in (one, two):
            self.assertTrue(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])
        self.assertEqual(len(set(self.started())), 2)  # it can change things, so each has its own
        self.set_up(reads=self.program("only reads"))
        one, two = Engine(self, self.new("Three")), Engine(self, self.new("Four"))
        one.use("find_tool"), two.use("find_tool")
        for engine in (one, two):
            engine.start("read_with_tool", server="reads", tool="slow", input={"id": "2"})
        began = time.time()
        self.assertTrue(all("slow did" in e.answer()["result"]["content"][0]["text"] for e in (one, two)))
        self.assertLess(time.time() - began, 3.8)  # at the same time
        self.assertEqual((len(self.started()), self.servers()[0]["users"]), (3, ["Three", "Four"]))

    def test_only_six_rest_at_once(self):
        self.set_up(**{f"n{i}": self.program(f"{i}") for i in range(9)})
        id = self.new()
        busy, engine = Engine(self, id), Engine(self, id)
        busy.start("read_with_tool", server="n0", tool="slow", input={"id": "30"})
        self.assertTrue(self.until(self.started))
        for i in range(1, 9):
            self.assertTrue(engine.use("read_with_tool", server=f"n{i}", tool="get_note", input={})[1])
        self.assertEqual(len(self.keepers()), 9)
        self.assertTrue(self.until(lambda: len(self.keepers()) == 7, 25), self.servers())
        time.sleep(3)
        # The first of those that rest are gone, and the one at work is none of them.
        self.assertEqual([s["name"] for s in self.servers() if not s["runs"]], ["n1", "n2"])
        self.assertIn("slow did", busy.answer(40)["result"]["content"][0]["text"])

    def test_a_server_at_an_address(self):
        web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Web)
        threading.Thread(target=web.serve_forever, daemon=True).start()
        self.addCleanup(web.shutdown)
        self.set_up(web={"type": "http", "url": f"http://127.0.0.1:{web.server_port}/mcp", "headers": {"Authorization": f"Bearer {SECRET}"}})
        id = self.new()
        engine = Engine(self, id)
        self.assertIn("tool: get_note", engine.use("find_tool", words="note")[0])
        Web.sessions.clear()  # it was started anew
        text, ok = engine.use("use_tool", server="web", tool="add_note", input={})
        self.assertTrue(ok and text.endswith("from the web"), text)
        self.assertEqual(sum(m == "initialize" for m, *_ in Web.seen), 2)
        engine.start("read_with_tool", server="web", tool="slow", input={"id": "600"})
        self.assertTrue(self.until(lambda: Web.at_once == 1))
        curls = daemon_test.running(r"^curl ", below=self.proc.pid)
        self.assertTrue(curls and SECRET not in subprocess.check_output(["ps", "-o", "command=", "-p", ",".join(curls)], text=True))
        engine.stop()
        self.assertTrue(self.until(lambda: Web.seen[-1][0] == "gone" or Web.at_once == 0, 10))
        self.ends(curls)

    def test_a_project_brings_servers_only_after_a_yes(self):
        with open(f"{self.dir}/.mcp.json", "w") as f:
            json.dump({"mcpServers": {"notes": self.program("", "--token", SECRET)}}, f)
        id = self.new()
        self.assertNotIn("find_tool", Engine(self, id).tools)
        self.assertEqual([(s["name"], s["why_not"]) for s in self.servers()], [("notes", "trust")])
        self.assertTrue(any("/trust" in e.get("text", "") for e in self.call("GET", f"/api/agents/{id}/events")[1]))
        trust = self.call("GET", f"/api/agents/{id}/trust")[1]
        # What a yes would start is there to see before it, but for the secret in it.
        what = self.servers()[0]["what"]
        self.assertTrue(what.startswith(sys.executable) and "--token [hidden]" in what and SECRET not in what, what)
        self.assertEqual(trust["starts"], [f"notes: {what}"])
        self.assertTrue(self.call("POST", f"/api/agents/{id}/trust", {"trust": True, "seen": trust["seen"]})[1]["on"])
        engine = Engine(self, id)
        self.assertTrue(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])
        with open(f"{self.dir}/.mcp.json", "a") as f:
            f.write(" ")
        self.assertFalse(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])
        self.assertNotIn("find_tool", Engine(self, id).tools)

    def test_off_is_off_at_once(self):
        self.set_up(notes=self.program())
        engine = Engine(self, self.new())
        self.assertTrue(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])
        there = self.started() + self.keepers()
        switch = lambda on: self.call("POST", "/api/servers", {"dir": self.dir, "from": self.servers()[0]["from"], "name": "notes", "on": on})
        self.assertEqual([s["why_not"] for s in switch(False)[1]], ["off"])
        self.ends(there)
        self.assertFalse(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])
        self.assertEqual([s["why_not"] for s in switch(True)[1]], [""])
        self.assertTrue(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])

    def test_plan_only_reads(self):
        self.set_up(notes=self.program())
        engine = Engine(self, self.new(), "plan")
        self.assertTrue({"find_tool", "read_with_tool"} <= set(engine.tools) and "use_tool" not in engine.tools)
        self.assertTrue(engine.use("read_with_tool", server="notes", tool="get_note", input={})[1])
        for tool in ("use_tool", "read_with_tool"):
            self.assertFalse(engine.use(tool, server="notes", tool="add_note", input={})[1])
        self.assertNotIn("call add_note", "\n".join(self.said()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["stand-in"]:
        stand_in(*sys.argv[2:])
    else:
        unittest.main(warnings="ignore")
