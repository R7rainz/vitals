"""One real, cheap Claude Code turn through the daemon. Costs a little, so it is run by hand.
Usage: python3 tests/real_claude.py"""
import json, os, subprocess, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
home, work = tempfile.mkdtemp(prefix="vitals-real-"), tempfile.mkdtemp(prefix="vitals-work-")
with open(f"{work}/notes.txt", "w") as f:
    f.write("The launch colour is teal.\n")
daemon = subprocess.Popen([f"{ROOT}/vitals", "serve", "--port", "7803"], env={**os.environ, "VITALS_HOME": home})
try:
    time.sleep(1)
    with open(f"{home}/key") as f:
        key = f.read()

    def call(path, body=None):
        req = urllib.request.Request("http://127.0.0.1:7803" + path, body and json.dumps(body).encode(),
                                     {"Authorization": "Bearer " + key})
        return json.loads(urllib.request.urlopen(req, timeout=5).read())

    def finish(id):
        while True:
            a = next(a for a in call("/api/state")["agents"] if a["id"] == id)
            if a["state"] not in ("queued", "working"):
                return a
            time.sleep(0.3)

    id = call("/api/agents", {"name": "Real", "dir": work, "model": "claude-haiku-5-5",
                              "prompt": "Read notes.txt, then run `wc -w notes.txt`, then tell me the launch colour."})["id"]
    finish(id)
    call(f"/api/agents/{id}/prompt", {"text": "What colour did you just tell me? One word."})
    last = finish(id)
    for e in call(f"/api/agents/{id}/events"):
        print(e["seq"], e["kind"].ljust(8), e.get("text", "")[:90], "|", e.get("why", "")[:50], "|", e.get("detail", "")[:60].replace("\n", " "))
    print({k: last[k] for k in ("state", "turns", "steps", "failed_steps", "tokens_in", "tokens_out", "cost_micros", "worked_ms")})
finally:
    daemon.terminate()
    print("daemon exit", daemon.wait(15))
