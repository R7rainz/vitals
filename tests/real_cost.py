"""Whether each turn is booked with its own cost, with the installed Claude Code and a made-up model. Run it again whenever Claude Code has a new
version: from where it counts is its choice, and Vitals relies on it (see "Claude Code as an engine" in docs/LESSONS.md). It costs nothing:
the key and the model are made up, and nothing leaves this computer. Usage: ./build.sh && python3 tests/real_cost.py"""
import http.server, json, os, subprocess, tempfile, threading, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = os.environ.get("VITALS_TEST_PORT", "7803")
EACH = 150  # millionths of a dollar for the 1000 tokens in and 100 out that each request uses
slow, asked = [], []


class Model(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args): pass

    def do_POST(self):
        asks = self.rfile.read(int(self.headers.get("content-length") or 0)).decode()
        says = "[begin of summary]\nThey said more, and I said yes to all of it.\n[end of summary]" if "CRITICAL: Respond with TEXT ONLY" in asks else "Done."
        asked.append(self.path)
        events = [{"type": "message_start", "message": {"id": f"m{time.time_ns()}", "type": "message", "role": "assistant", "content": [], "model": "claude-haiku-5-5",
                                                        "stop_reason": None, "usage": {"input_tokens": 1000, "output_tokens": 1}}},
                  {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
                  {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": says}}, {"type": "content_block_stop", "index": 0},
                  {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 100}}, {"type": "message_stop"}]
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("connection", "close")
        self.end_headers()
        for e in events:
            if e["type"] == "message_delta" and slow:
                time.sleep(slow.pop())
            self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())


model = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
model.daemon_threads = True
threading.Thread(target=model.serve_forever, daemon=True).start()
home = os.path.realpath(tempfile.mkdtemp(prefix="vitals-cost-"))
os.makedirs(f"{home}/work")
with open(f"{home}/vitals.lua", "w") as f:  # no banners during tests
    f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
with open(f"{home}/accounts.json", "w") as f:
    json.dump([{"id": "one", "kind": "claude"}], f)
env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "VITALS"))}
env.update({"VITALS_HOME": home, "HOME": home, "JCODE_HOME": f"{home}/jcode", "CLAUDE_CONFIG_DIR": f"{home}/claude", "ANTHROPIC_API_KEY": "made-up", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{model.server_address[1]}", "PATH": f"{os.path.expanduser('~/.local/bin')}:{os.environ['PATH']}"})


def start():
    d = subprocess.Popen([f"{ROOT}/vitals", "serve", "--port", PORT], env=env, stderr=subprocess.DEVNULL)
    for _ in range(200):
        try:
            call("/api/state")
            return d
        except OSError:
            time.sleep(0.05)
    raise SystemExit("Vitals did not start")


def call(path, body=None):
    with open(f"{home}/key") as f:
        head = {"authorization": f"Bearer {f.read().strip()}", "content-type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", None if body is None else json.dumps(body).encode(), head), timeout=30) as r:
        return json.load(r)


def agent(id): return next(a for a in call("/api/state")["agents"] if a["id"] == id)


def turn(id, state="idle"):
    turns = agent(id)["turns"]
    call(f"/api/agents/{id}/prompt", {"text": "more"})
    return until(id, lambda a: a["turns"] > turns and a["state"] == state)


def until(id, happened):
    for _ in range(600):
        if happened(agent(id)):
            return agent(id)
        time.sleep(0.05)
    raise SystemExit(f"still {agent(id)['state']}: {agent(id)['doing']}")


def check(what, a, requests):
    booked, used = (a["cost_micros"], a["tokens_in"], a["tokens_out"]), (requests * EACH, requests * 1000, requests * 100)
    print(f"{'ok ' if booked == used else 'BAD'} {what}: booked {booked}, used {used}")
    return booked == used


daemon, fine = start(), []
try:
    id = call("/api/agents", {"name": "Seven", "dir": f"{home}/work", "model": "haiku", "prompt": "one"})["id"]
    fine.append(check("the first turn", until(id, lambda a: a["state"] == "idle"), 1))
    for _ in range(3):
        a = turn(id)
    fine.append(check("four turns", a, 4))
    daemon.terminate(), daemon.wait(20)
    daemon = start()
    for _ in range(3):
        a = turn(id)
    fine.append(check("seven turns, and Vitals started again between them", a, 7))
    slow.append(30)
    turn(id, "working"), time.sleep(2)
    call(f"/api/agents/{id}/stop", {})
    until(id, lambda a: a["state"] == "stopped")
    fine.append(check("one more after a turn that was stopped, which counts nowhere", turn(id), 8))
    asked.pop()  # that of the stopped turn
    for what in ("a summary in place of the conversation", "another summary after one more turn"):
        before = agent(id)["cost_micros"]
        call(f"/api/agents/{id}/compact", {})
        a = until(id, lambda a: a["state"] == "idle" and a["cost_micros"] > before)
        # Claude Code asks a second time for a summary as short as this one.
        fine.append(check(what, a, len(asked)))
        turn(id)
    # A conversation that the person had without Vitals.
    talk = ["claude", "-p", "--model", "claude-haiku-5-5", "--output-format", "json"]
    session = json.loads(subprocess.run([*talk, "one"], cwd=f"{home}/work", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout)["session_id"]
    subprocess.run([*talk, "--resume", session, "two"], cwd=f"{home}/work", env=env, stdin=subprocess.DEVNULL, capture_output=True)
    # Such a one is not offered. In the terminal it would say `cli`.
    talked = next(f"{at}/{name}" for at, _, names in os.walk(f"{home}/claude/projects") for name in names if name == f"{session}.jsonl")
    with open(talked) as f:
        text = f.read().replace('"entrypoint":"sdk-cli"', '"entrypoint":"cli"').replace('"promptSource":"sdk"', '"promptSource":"typed"')
    with open(talked, "w") as f:
        f.write(text)
    call("/api/elsewhere", {"source": "claude", "id": call("/api/elsewhere")["chats"][0]["id"]})
    for _ in range(200):
        taken = next((a["id"] for a in call("/api/state")["agents"] if a["id"] != id), "")
        if taken:
            break
        time.sleep(0.05)
    turn(taken)
    fine.append(check("two turns in a chat that was taken over", turn(taken), 2))
finally:
    daemon.terminate()
raise SystemExit(0 if all(fine) else 1)
