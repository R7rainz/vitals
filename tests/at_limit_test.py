"""What the real ./vitals does when a limit is nearly reached or the connection is gone, checked from outside with stand-ins for the engines.
No network and no AI account needed. Usage: ./build.sh && python3 tests/at_limit_test.py"""
import http.server, json, os, signal, sys, threading, time, unittest

import daemon_test


DAEMON = vars(daemon_test.Daemon)


class AtTheLimit(unittest.TestCase):
    for name in ("setUp", "tearDown", "start", "shell", "call", "new", "agent", "until", "wait", "events", "read", "put", "again"):
        locals()[name] = DAEMON[name]

    def nearly_out(self, seconds, used=0.96, ids=("one", "last")):
        """The week of every account is nearly used up, and over in so many seconds."""
        self.over = int(time.time()) + seconds
        window = {"name": "seven_day", "used": used, "resets": self.over}
        self.put("health.json", json.dumps([{"id": id, "windows": [window]} for id in ids]))

    def put_off(self, id, text):
        status, agent = self.call("POST", f"/api/agents/{id}/later", {"text": text, "mode": "auto"})
        self.assertEqual(status, 200, agent)
        return agent

    def sent(self, id, text):
        return [e for e in self.events(id, "user") if e["text"] == text]

    def goes_once(self, id, text, seconds=30):
        self.assertTrue(self.until(lambda: self.sent(id, text), seconds), self.agent(id))
        self.assertGreaterEqual(self.sent(id, text)[0]["ts"], self.over * 1000)
        self.wait(id, "idle")
        time.sleep(1.5)
        self.assertEqual((len(self.sent(id, text)), self.agent(id)["later_seq"], self.agent(id)["later"]), (1, 0, ""))

    def test_it_goes_once_when_the_limit_starts_over(self):
        self.nearly_out(12)
        id = self.new("step")
        self.wait(id, "idle")
        agent = self.put_off(id, "step step\nslow")
        self.assertEqual((agent["later"], agent["state"]), ("step step", "idle"))
        # What is sent goes at once, as ever, and another one that is put off comes along with the first.
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step say"})
        self.put_off(id, "say")
        self.assertTrue(self.until(lambda: self.agent(id)["turns"] == 2 and self.agent(id)["state"] == "idle"))
        self.assertLess(self.sent(id, "step say")[0]["ts"], self.over * 1000)
        self.goes_once(id, "step step\nslow\n\nsay")
        # Now there is room.
        status, why = self.call("POST", f"/api/agents/{id}/later", {"text": "step"})
        self.assertEqual((status, "There is room again" in json.dumps(why)), (409, True), why)

    def test_it_goes_once_when_vitals_was_closed_meanwhile(self):
        self.nearly_out(10)
        id = self.new("step")
        self.wait(id, "idle")
        self.put_off(id, "step step")
        self.proc.kill(), self.proc.wait(20)
        time.sleep(max(self.over - time.time(), 0) + 1)
        self.start()
        self.goes_once(id, "step step")
        self.proc.terminate(), self.proc.wait(20)
        self.start()
        time.sleep(2)
        self.assertEqual(len(self.sent(id, "step step")), 1)

    def test_it_goes_once_after_a_sleep(self):
        self.nearly_out(8)
        id = self.new("step")
        self.wait(id, "idle")
        self.put_off(id, "step step")
        # As good as asleep: nothing of it runs while the time passes.
        self.proc.send_signal(signal.SIGSTOP)
        time.sleep(max(self.over - time.time(), 0) + 3)
        self.proc.send_signal(signal.SIGCONT)
        self.goes_once(id, "step step", 70)

    def test_the_newest_word_about_the_limit_counts(self):
        self.nearly_out(8)
        later, sooner = self.new("step"), self.new("step")
        self.wait(later, "idle"), self.wait(sooner, "idle")
        self.put_off(later, "step step")
        # It is over later than was said.
        first = self.over
        self.nearly_out(16)
        time.sleep(max(first - time.time(), 0) + 1.5)
        self.assertEqual((self.sent(later, "step step"), self.agent(later)["later"]), ([], "step step"))
        self.goes_once(later, "step step")
        # And earlier, which the turn of any chat can find out.
        self.nearly_out(3600)
        self.put_off(sooner, "say step")
        self.nearly_out(1)
        time.sleep(1.5)
        self.wait(self.new("step"), "idle")
        self.goes_once(sooner, "say step", 10)

    def test_what_is_taken_back_is_not_sent(self):
        self.nearly_out(10)
        id = self.new("step")
        self.wait(id, "idle")
        self.put_off(id, "one\ntwo"), self.put_off(id, "three")
        # Stop is about the work that runs.
        self.call("POST", f"/api/agents/{id}/stop", {})
        self.assertEqual(self.call("DELETE", f"/api/agents/{id}/later"), (200, {"text": "one\ntwo\n\nthree"}))
        self.assertEqual((self.call("DELETE", f"/api/agents/{id}/later")[0], self.agent(id)["later_seq"]), (409, 0))
        time.sleep(max(self.over - time.time(), 0) + 1.5)
        self.assertEqual((self.agent(id)["turns"], self.agent(id)["state"] in ("idle", "stopped")), (1, True))

    def test_the_first_message_of_a_chat_and_one_behind_a_question(self):
        self.nearly_out(10)
        status, new = self.call("POST", "/api/agents", {"name": "t", "dir": "/tmp", "prompt": "step say", "later": True})
        self.assertEqual((status, self.agent(new["id"])["turns"], self.agent(new["id"])["later"]), (200, 0, "step say"))
        asks = self.new("ask")
        self.wait(asks, "needs_you")
        self.put_off(asks, "step step")
        self.goes_once(new["id"], "step say")
        # It is no answer.
        self.assertEqual((self.agent(asks)["state"], self.agent(asks)["later"]), ("needs_you", "step step"))
        self.call("POST", f"/api/agents/{asks}/prompt", {"text": "blue"})
        self.goes_once(asks, "step step")
        self.assertEqual([e["text"] for e in self.events(asks, "user")], ["ask", "blue", "step step"])

    def claude_with_mail(self):
        """A Claude Code that works until there is a file `go`, and then reads what it has got and not given back. As 2.1.358 does it."""
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write(f"""#!{sys.executable}
import json, os, sys, threading, time
say = lambda **v: print(json.dumps(v), flush=True)
first = json.loads(sys.stdin.readline())["message"]["content"]
say(type="system", subtype="init", session_id="11111111-2222-4333-8444-555555555555")
mail = []
def listen():
    for line in sys.stdin:
        v = json.loads(line)
        if v["type"] == "user": mail.append(v)
        elif v["request"]["subtype"] == "cancel_async_message":
            mine = [m for m in mail if m["uuid"] == v["request"]["message_uuid"]]
            for m in mine: mail.remove(m)
            if not os.path.exists({self.home!r} + "/hangs"): say(type="control_response", response=dict(subtype="success", request_id=v["request_id"], response=dict(cancelled=bool(mine))))
threading.Thread(target=listen, daemon=True).start()
while "WORK" in first and not os.path.exists({self.home!r} + "/go"): time.sleep(0.02)
for m in list(mail): say(type="user", message=m["message"], uuid=m["uuid"], isReplay=True)
with open({self.home!r} + "/read", "a") as f: f.write(json.dumps([first] + [m["message"]["content"] for m in mail]) + "\\n")
say(type="result", is_error=False, result="ok")
""")
        os.chmod(fake, 0o755)
        self.put("accounts.json", json.dumps([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}]))
        self.again(fake)
        return lambda: [json.loads(line) for line in self.read(f"{self.home}/read").splitlines()]

    def test_what_claude_code_has_and_has_not_read_can_still_be_put_off(self):
        seen = self.claude_with_mail()
        self.nearly_out(15, ids=("fake",))
        id = self.new("WORK")
        self.wait(id, "working")
        for text in ("Paint it", "And dry it"):
            self.call("POST", f"/api/agents/{id}/prompt", {"text": text, "mode": "auto"})
        time.sleep(1)  # Claude Code has both by now
        status, agent = self.call("POST", f"/api/agents/{id}/later", {"waiting": True})
        self.assertEqual((status, agent["later"], agent["unread"]), (200, "Paint it", 0), agent)
        self.put("go", "1")
        self.wait(id, "idle")
        self.assertEqual(len(seen()), 1)
        self.assertNotIn("Paint it", json.dumps(seen()))
        self.goes_once(id, "Paint it\n\nAnd dry it")
        self.assertEqual(sum("Paint it" in json.dumps(run) for run in seen()), 1)

    def test_a_claude_code_that_does_not_give_it_back_keeps_it(self):
        seen = self.claude_with_mail()
        self.nearly_out(600, ids=("fake",))
        self.put("hangs", "1")
        id = self.new("WORK")
        self.wait(id, "working")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Paint it", "mode": "auto"})
        time.sleep(1)
        status, why = self.call("POST", f"/api/agents/{id}/later", {"waiting": True})
        self.assertEqual((status, self.agent(id)["later_seq"], self.agent(id)["unread"]), (409, 0, 1), why)
        self.put("go", "1")
        # It said nothing about it and did not read it, so it gets a turn of its own.
        self.assertTrue(self.until(lambda: self.agent(id)["turns"] == 2 and self.agent(id)["state"] == "idle"), self.agent(id))
        self.assertEqual(sum("Paint it" in json.dumps(run) for run in seen()), 1)

    def service(self, port=0):
        """Something that answers, as the service of a model does to anybody: with a refusal. Returns its port."""
        class Refuses(http.server.BaseHTTPRequestHandler):
            def do_HEAD(self): self.send_response(404), self.end_headers()
            def log_message(self, *_): pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Refuses)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close), self.addCleanup(server.shutdown)
        return server.server_address[1]

    def claude_without_connection(self):
        """A Claude Code that ends as 2.1.358 does when nothing answers, until there is a file `up`. Returns a port where nobody listens."""
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write(f"""#!{sys.executable}
import json, os, sys
say = lambda **v: print(json.dumps(v), flush=True)
first = json.loads(sys.stdin.readline())["message"]["content"]
with open({self.home!r} + "/asked", "a") as f: f.write(json.dumps(first) + "\\n")
say(type="system", subtype="init", session_id="11111111-2222-4333-8444-555555555555")
if os.path.exists({self.home!r} + "/refuses"): say(type="result", is_error=True, api_error_status=529, result="API Error: 529 Overloaded")
elif os.path.exists({self.home!r} + "/up"): say(type="assistant", message=dict(content=[dict(type="text", text="Painted")])), say(type="result", is_error=False, result="Painted")
else: say(type="result", is_error=True, api_error_status=None, api_error="connection_failed", result="API Error: Can't reach the API server")
""")
        os.chmod(fake, 0o755)
        self.put("accounts.json", json.dumps([{"id": id, "kind": "claude", "config_dir": f"{self.home}/{id}"} for id in ("one", "two")]))
        free = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
        port = free.server_address[1]
        free.server_close()
        os.environ["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{port}"
        self.addCleanup(os.environ.pop, "ANTHROPIC_BASE_URL", None)
        self.again(fake)
        return port, lambda: [json.loads(line) for line in self.read(f"{self.home}/asked").splitlines()]

    def test_work_waits_for_the_connection_also_through_a_restart(self):
        port, asked = self.claude_without_connection()
        id = self.new("Paint it")
        a = self.wait(id, "queued", "failed") if self.until(lambda: self.agent(id)["paused"]) else self.agent(id)
        self.assertEqual((a["state"], a["paused"], a["resumes"], a["doing"]), ("queued", True, 0, "Waits for the connection, and goes on by itself when it is back"))
        # The other login is no help, and nothing is started to find out.
        time.sleep(4)
        self.assertEqual(len(asked()), 1)
        self.proc.kill(), self.proc.wait(20)
        os.environ["VITALS_CLAUDE"] = f"{self.home}/fake-claude"
        self.addCleanup(os.environ.pop, "VITALS_CLAUDE", None)
        self.start()
        self.assertEqual((self.agent(id)["paused"], self.agent(id)["state"]), (True, "queued"))
        # What is written meanwhile is read with it.
        self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": "Use blue", "mode": "auto"})[0], 200)
        self.assertEqual(len(asked()), 1)
        self.service(port), self.put("up", "1")
        a = self.wait(id, "idle", seconds=90)
        self.assertEqual((a["paused"], len(asked())), (False, 2), asked())
        self.assertTrue("Paint it" in asked()[1] and "Use blue" in asked()[1] and "there was no connection" in asked()[1], asked()[1])
        self.assertEqual([e["text"] for e in self.events(id, "user")], ["Paint it", "Goes on, the connection is back"])
        self.assertEqual(len(self.events(id, "paused")), 1)

    def test_writing_looks_at_once_and_stop_ends_the_wait(self):
        port, asked = self.claude_without_connection()
        id, other = self.new("Paint it"), self.new("Dry it")
        self.assertTrue(self.until(lambda: self.agent(id)["paused"] and self.agent(other)["paused"]))
        self.call("POST", f"/api/agents/{other}/stop", {})
        self.assertEqual((self.agent(other)["paused"], self.agent(other)["state"]), (False, "stopped"))
        time.sleep(30)  # by now it looks only every 20 to 40 seconds
        self.service(port), self.put("up", "1")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Use blue", "mode": "auto"})
        self.wait(id, "idle", "failed", seconds=8)
        self.assertEqual((self.agent(id)["state"], self.agent(other)["state"]), ("idle", "stopped"))
        self.assertEqual(sum("Dry it" in a for a in asked()), 1)

    def test_a_service_that_answers_with_a_refusal_is_a_failure_as_before(self):
        port, asked = self.claude_without_connection()
        self.service(port), self.put("refuses", "1")
        id = self.new("Paint it")
        a = self.wait(id, "failed", "queued") if self.until(lambda: self.agent(id)["state"] == "failed") else self.agent(id)
        self.assertEqual((a["state"], a["paused"], len(asked())), ("failed", False, 1), a)


if __name__ == "__main__":
    unittest.main()
