"""Shows the real terminal app with test agents, using tmux. For looking at it, not a pass or fail test.
Usage: python3 tests/look.py [WIDTHxHEIGHT] [--agents N] [--cut] [--check COMMAND] [keys, one argument each, as tmux names them]
  --agents N   4 by default: a lead with a helper that works, one that asks, one that failed. More are pages of a shop
  --cut        Vitals is killed while agents work, and started again
  --check X    the project's check, for example `false` for one that fails"""
import argparse, json, os, signal, socket, subprocess, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ask = argparse.ArgumentParser(usage=__doc__)
ask.add_argument("size", nargs="?", default="120x34")
ask.add_argument("--agents", type=int, default=4)
ask.add_argument("--cut", action="store_true")
ask.add_argument("--check", default="")
ask.add_argument("keys", nargs="*")
want = ask.parse_intermixed_args()
size = want.size.split("x")
with socket.socket() as probe:  # a free one, because several people look at once
    probe.bind(("127.0.0.1", 0))
    PORT = probe.getsockname()[1]
home, repo = tempfile.mkdtemp(prefix="vitals-look-"), tempfile.mkdtemp(prefix="vitals-shop-")
with open(f"{home}/accounts.json", "w") as f:
    json.dump([{"id": "one", "kind": "test", "label": "Test account"}, {"id": "last", "kind": "test"}], f)
with open(f"{home}/vitals.lua", "w") as f:
    f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
with open(f"{repo}/work.txt", "w") as f:
    f.write("mine\n")
for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "one"]):
    subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True)


def tmux(*args):
    return subprocess.run(["tmux", "-L", f"vitals-look-{PORT}", *args], capture_output=True, text=True).stdout


def post(path, body):
    with open(f"{home}/key") as f:
        head = {"Authorization": "Bearer " + f.read()}
    return json.loads(urllib.request.urlopen(
        urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), head)).read())


def agent(name, prompt, **more):
    return post("/api/agents", {"name": name, "dir": repo, "prompt": prompt, **more})["id"]


def end_daemon():
    out = subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{PORT}", "-sTCP:LISTEN"], capture_output=True, text=True).stdout
    for p in out.split():
        os.kill(int(p), signal.SIGKILL)


def show(title):
    print(f"\n----- {title}\n" + tmux("capture-pane", "-p", "-t", "v"), flush=True)


tmux("new-session", "-d", "-s", "v", "-x", size[0], "-y", size[1], f"VITALS_HOME={home} {ROOT}/vitals --port {PORT}")
try:
    time.sleep(2.5)
    if want.agents:
        lead = agent("Shop checkout", "step" if want.check else "edit step step")
        if want.check:
            post(f"/api/agents/{lead}/check", {"command": want.check})
            post(f"/api/agents/{lead}/prompt", {"text": "edit step"})
        rest = [("Rain poem", "step " + "slow " * 60, {"parent": lead}), ("Colours", "ask", {}), ("Broken one", "step fail", {})]
        rest += [(f"Page {i} of the shop", "step " * (i % 9 + 1) + "slow " * (i % 3 * 20), {}) for i in range(5, want.agents + 1)]
        for name, prompt, more in rest[: want.agents - 1]:
            agent(name, prompt, **more)
        time.sleep(2)
    if want.cut:
        end_daemon()
        time.sleep(1)
        tmux("send-keys", "-t", "v", "S")
        time.sleep(3)
    show("start")
    for key in want.keys:
        tmux("send-keys", "-t", "v", key)
        time.sleep(0.7)
        show(f"after {key}")
finally:
    tmux("kill-server")
    end_daemon()
