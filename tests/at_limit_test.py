"""What the real ./vitals does when a limit is nearly reached, checked from outside with stand-ins for the engines.
No network and no AI account needed. Usage: ./build.sh && python3 tests/at_limit_test.py"""
import json, os, sys, time, unittest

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


if __name__ == "__main__":
    unittest.main()
