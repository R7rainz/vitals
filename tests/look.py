"""Shows the real terminal app with a few test agents, using tmux. For looking at it, not a pass or fail test.
Usage: python3 tests/look.py [WIDTHxHEIGHT] [keys, one argument each, as tmux names them]"""
import json, os, subprocess, sys, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT, size, keys = 7843, (sys.argv[1] if len(sys.argv) > 1 else "120x34").split("x"), sys.argv[2:]
home, repo = tempfile.mkdtemp(prefix="vitals-look-"), tempfile.mkdtemp(prefix="vitals-shop-")
with open(f"{home}/accounts.json", "w") as f:
    json.dump([{"id": "one", "kind": "test", "label": "Test account"}, {"id": "last", "kind": "test"}], f)
with open(f"{home}/vitals.lua", "w") as f:
    f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
subprocess.run(["git", "-C", repo, "init", "-q"], check=True)


def tmux(*args):
    return subprocess.run(["tmux", "-L", "vitals-look", *args], capture_output=True, text=True).stdout


def post(path, body):
    with open(f"{home}/key") as f:
        head = {"Authorization": "Bearer " + f.read()}
    return json.loads(urllib.request.urlopen(
        urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), head)).read())


def show(title):
    print(f"\n----- {title}\n" + tmux("capture-pane", "-p", "-t", "v"))


tmux("new-session", "-d", "-s", "v", "-x", size[0], "-y", size[1], f"VITALS_HOME={home} {ROOT}/vitals --port {PORT}")
try:
    time.sleep(2.5)
    show("empty")
    agent = lambda name, prompt, **more: post("/api/agents", {"name": name, "dir": repo, "prompt": prompt, **more})["id"]
    lead = agent("Shop checkout", "edit step step")
    agent("Rain poem", "step " + "slow " * 40, parent=lead)
    agent("Colours", "ask")
    agent("Broken one", "step fail")
    time.sleep(2)
    show("agents")
    for key in keys:
        tmux("send-keys", "-t", "v", key)
        time.sleep(0.7)
        show(f"after {key}")
finally:
    tmux("kill-server")
    subprocess.run(["pkill", "-f", f"vitals serve --port {PORT}"])
