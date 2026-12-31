"""Shows the real terminal app with test agents, using tmux. For looking at it, not a pass or fail test.
Usage: python3 tests/look.py [WIDTHxHEIGHT] [--agents N] [--cut] [--busy] [--check COMMAND] [keys, one argument each, as tmux names them]
  --agents N   4 by default: a lead with a helper that works, one that asks, one that failed. More are pages of a shop
  --helpers N  instead of these: one chat with N helpers that have worked for 3 minutes. The 2nd asks, the 4th waits for the first, the 5th failed, the 6th is done
  --colour     print the colours too, for a program that makes a picture of it
  --cut        Vitals is killed while agents work, and started again
  --busy       the computer is busy, hot and short of memory. Otherwise it is calm, whatever this one does
  --chat       begin with a made-up conversation that has an edit and commands, as Claude Code reports them
  --check X    the project's check, for example `false` for one that fails"""
import argparse, json, os, random, shlex, signal, socket, subprocess, tempfile, time, urllib.request

import computer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ask = argparse.ArgumentParser(usage=__doc__)
ask.add_argument("size", nargs="?", default="120x34")
ask.add_argument("--agents", type=int, default=4)
ask.add_argument("--helpers", type=int, default=0)
ask.add_argument("--colour", action="store_true")
ask.add_argument("--cut", action="store_true")
ask.add_argument("--busy", action="store_true")
ask.add_argument("--check", default="")
ask.add_argument("--chat", action="store_true")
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
    f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\nvitals.updates = \"off\"\n")
with open(f"{repo}/work.txt", "w") as f:
    f.write("mine\n")
for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "one"]):
    subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True)


def write_chat():
    """A finished turn on the disk, with what tools were really given and gave back."""
    now, seq, events = int(time.time() * 1000) - 60_000, 0, []

    def add(kind, **more):
        nonlocal seq
        seq += 1
        events.append({"seq": seq, "ts": now + seq * 1500, "agent": "chat", "kind": kind, **more})

    def call(tool, given, result, ok=True):
        add("tool", tool=tool, call=f"c{seq}", text=tool, detail=json.dumps(given))
        add("result", tool=tool, call=f"c{seq - 1}", detail=result, ok=ok)

    add("user", text="The total is wrong when a discount is above 100. Fix it and add a test.", why="you")
    add("say", text="I'll look at how the total is made first.")
    call("Read", {"file_path": f"{repo}/price.py"}, "def total(...)")
    call("Read", {"file_path": f"{repo}/test_price.py"}, "import unittest")
    add("say", text="`total` never caps the discount, so it goes **below zero**. I'll cap it and test the edge.")
    call("Edit", {"file_path": f"{repo}/price.py", "old_string": "def total(price, discount):\n    return price - price * discount / 100", "new_string": "def total(price, discount):\n    discount = min(max(discount, 0), 100)\n    return price - price * discount / 100"}, "ok")
    call("Bash", {"command": "python3 -m unittest -q", "description": "Runs the tests"}, "Exit code 1\nFAIL: test_above (test_price.Total)\nAssertionError: 0.0 != 0\nFAILED (failures=1)", ok=False)
    call("Bash", {"command": "python3 -m unittest -q test_price"}, "----------------------------------------------------------------------\nRan 4 tests in 0.001s\n\nOK")
    add("say", text="Fixed. A discount now stays between **0 and 100**:\n\n- `price.py` caps it\n- `test_price.py` covers 0, 100 and 150\n\nAll 4 tests pass.")
    add("changed", text="2 files changed", detail="M\tprice.py\nM\ttest_price.py", call="a..b")
    add("usage", tokens_in=41_200, tokens_out=1_900)
    add("done", text="Finished")
    os.makedirs(f"{home}/agents/chat", mode=0o700)
    with open(f"{home}/agents/chat/events.jsonl", "w") as f:
        f.writelines(json.dumps(e) + "\n" for e in events)
    with open(f"{home}/agents/chat/agent.json", "w") as f:
        json.dump({"id": "chat", "name": "Discount above 100", "dir": os.path.realpath(repo), "state": "idle", "doing": "Finished", "ran_on": "claude-opus-5-6",
                   "effort": "high", "account": "one", "created": now, "updated": events[-1]["ts"], "last_seq": seq, "turns": 1, "steps": 5, "tokens_in": 41_200, "tokens_out": 1_900}, f)


if want.chat:
    write_chat()

HELPERS = ["Price rules", "Checkout page", "Tests", "Whole shop review", "Invoices", "Search", "Emails", "Stock"]


def write_helpers():
    """A lead and its helpers on the disk, with steps of the last 3 minutes. What they do now, the test engine does."""
    now, chance = int(time.time() * 1000), random.Random(4)
    steps = [("Read", {"file_path": f"{repo}/price.py"}, 2), ("Grep", {"pattern": "discount", "path": repo}, 3),
             ("Edit", {"file_path": f"{repo}/price.py", "old_string": "a", "new_string": "b"}, 4), ("Bash", {"command": "npm test", "description": "Runs the tests"}, 25)]
    for n in range(want.helpers + 1):
        if n == 4:  # it has no history, the daemon starts it
            continue
        id, name = (f"h{n}", HELPERS[(n - 1) % 8]) if n else ("lead", "Shop checkout")
        at = began = now - 180_000 + (15_000 + n * 1000 if n else 0)
        events = [{"kind": "user", "ts": at, "text": f"Build this part: {name}" if n else "Build the checkout with a team", "why": "lead" if n else "you"}]
        end = now - 5000 - n * 2000 if n else began + 14_000
        while at < end:
            tool, given, usual = steps[chance.choice([0, 0, 1, 2, 2, 3])]
            took = int(usual * 1000 * chance.uniform(0.4, 1.6))
            at += chance.randint(1000, 9000)
            if at + took > end:
                break
            events.append({"kind": "tool", "ts": at, "tool": tool, "call": f"c{at}", "text": tool, "detail": json.dumps(given)})
            at += took
            events.append({"kind": "result", "ts": at, "tool": tool, "call": events[-1]["call"], "detail": "ok", "ok": True})
        events.append({"kind": "say", "ts": end, "text": f"{name} works, and its tests pass." if n else "I split the work. Each part has a helper of its own, and I check the result once they are done."})
        events.append({"kind": "done", "ts": end, "text": "Finished"})
        os.makedirs(f"{home}/agents/{id}", mode=0o700)
        with open(f"{home}/agents/{id}/events.jsonl", "w") as f:
            f.writelines(json.dumps({"seq": i + 1, "agent": id, **e}) + "\n" for i, e in enumerate(events))
        with open(f"{home}/agents/{id}/agent.json", "w") as f:
            json.dump({"id": id, "name": name, "dir": os.path.realpath(repo), "parent": "lead" if n else "", "state": "idle", "doing": "Finished", "account": "one", "created": began,
                       "updated": end, "turn_started": began, "last_seq": len(events), "turns": 1, "steps": len(events) // 2}, f)


if want.helpers:
    write_helpers()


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
    print(f"\n----- {title}\n" + tmux("capture-pane", "-p", *(["-e", "-N"] if want.colour else []), "-t", "v"), flush=True)


tmux("new-session", "-d", "-s", "v", "-x", size[0], "-y", size[1], "-c", repo, f"PATH={shlex.quote(computer.pretend(home, computer.BUSY if want.busy else computer.CALM))} VITALS_HOME={home} JCODE_HOME={home}/none CLAUDE_CONFIG_DIR={home}/none {ROOT}/vitals --port {PORT}")
try:
    time.sleep(2.5)
    if want.helpers:
        for n in range(1, want.helpers + 1):
            if n == 4:
                agent(HELPERS[3], "step", parent="lead", after=["h1"])
            elif n != 6:
                post(f"/api/agents/h{n}/prompt", {"text": {2: "step ask", 5: "step fail"}.get(n, "step " + "slow step " * 60)})
        tmux("send-keys", "-t", "v", "C-f")
        time.sleep(0.5)
        tmux("send-keys", "-t", "v", "Shop checkout", "Enter")
        time.sleep(6)
    elif want.agents:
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
