"""Real, cheap Claude Code runs through the daemon. They cost a little, so they are run by hand.
Usage: python3 tests/real_claude.py [turn|team|stop|proof|skill|review|cut|settings|automate|write|less|switch]...
`switch` needs a second login: VITALS_SECOND_LOGIN=<its folder>, such as ~/.vitals/logins/work"""
import json, os, re, signal, subprocess, sys, tempfile, time, urllib.request

import computer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("VITALS_TEST_MODEL", "claude-haiku-5-5")
PORT = os.environ.get("VITALS_TEST_PORT", "7803")
home, work = tempfile.mkdtemp(prefix="vitals-real-"), tempfile.mkdtemp(prefix="vitals-work-")
with open(f"{home}/vitals.lua", "w") as f:  # no banners during tests
    f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
with open(f"{work}/notes.txt", "w") as f:
    f.write("The launch colour is teal.\n")


def call(path, body=None):
    with open(f"{home}/key") as f:
        key = f.read()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", None if body is None else json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + key})
    return json.loads(urllib.request.urlopen(req, timeout=5).read())


def agents():
    return call("/api/state")["agents"]


def start(name, prompt):
    return call("/api/agents", {"name": name, "dir": work, "model": MODEL, "prompt": prompt})["id"]


def settle(seconds=240):
    """Waits until nobody is busy for two seconds, since a lead is woken after its helpers."""
    end, quiet = time.time() + seconds, 0
    while quiet < 2 and time.time() < end:
        quiet = 0 if any(a["state"] in ("queued", "working") for a in agents()) else quiet + 0.25
        time.sleep(0.25)


def show(id):
    for e in call(f"/api/agents/{id}/events"):
        if e["kind"] not in ("limit", "session"):
            print("  ", e["seq"], e["kind"].ljust(7), e.get("text", "")[:110].replace("\n", " "), "|", e.get("why", "")[:70])


def turn():
    id = start("Real", "Read notes.txt, then run `wc -w notes.txt`, then tell me the launch colour.")
    settle()
    call(f"/api/agents/{id}/prompt", {"text": "What colour did you just tell me? One word."})
    settle()
    show(id)


def team():
    """In one shared folder. Each file must be in the change of the helper that wrote it, and not in the lead's."""
    for args in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one", "--allow-empty"]):
        subprocess.run(["git", "-C", work, *args], check=True)
    start("Lead", "Use two helpers at the same time. One writes a two-line poem about rain to rain.txt, the other a two-line "
                  "poem about sun to sun.txt. When they are done, read both files and tell me which you like better.")
    settle()
    for a in agents():
        print(f"\n{a['name']} ({a['id']}) parent={a['parent'] or '-'} {a['state']} turns={a['turns']} steps={a['steps']}")
        show(a["id"])
    changes = {a["name"]: [e["detail"] for e in call(f"/api/agents/{a['id']}/events") if e["kind"] == "changed"] for a in agents()}
    print("\nfiles:", sorted(os.listdir(work)), "| changes:", changes)
    assert not changes["Lead"] and sorted(c for one in changes.values() for c in one) == ["A\train.txt", "A\tsun.txt"], "not each its own"


def stop():
    id = start("Stop me", "Run exactly this shell command in the foreground and wait for it: sleep 247")
    end = time.time() + 60
    pids = lambda: subprocess.run(["pgrep", "-f", "sleep 247"], capture_output=True, text=True).stdout.split()
    while not pids() and time.time() < end:
        time.sleep(0.2)
    print("before stop:", len(pids()), "processes")
    call(f"/api/agents/{id}/stop", {})
    settle()
    print("after stop:", len(pids()), "processes,", agents()[-1]["state"])


def proof():
    """The check knows a rule the prompt does not mention, so the first attempt should be sent back. Then it is undone."""
    repo = tempfile.mkdtemp(prefix="vitals-proof-")
    first = "def price(quantity):\n    return quantity * 99\n"
    with open(f"{repo}/price.py", "w") as f:
        f.write(first)
    with open(f"{repo}/check.py", "w") as f:
        f.write("from price import price\nassert price(1) == 99\n"
                "assert price(11) == 925, f'a price is a whole number, rounded down: {price(11)!r}'\nprint('ok')\n")
    for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one"]):
        subprocess.run(["git", "-C", repo, *args], check=True)
    id = call("/api/agents", {"name": "Proof", "dir": repo, "model": MODEL, "prompt": ""})["id"]
    call(f"/api/agents/{id}/check", {"command": "python3 -B check.py"})
    call(f"/api/agents/{id}/prompt", {"text": "Give 15 percent off in price.py for 10 or more items. Only edit that file, run nothing."})
    settle()
    show(id)
    print("proof:", agents()[-1]["proof"])
    change = [e for e in call(f"/api/agents/{id}/events") if e["kind"] == "changed"][-1]
    call(f"/api/agents/{id}/undo", {"seq": change["seq"]})
    settle()
    print("undone:", open(f"{repo}/price.py").read() == first)


def skill():
    """Nothing in the prompt names a skill or a tool. The agent should load `reading-the-web` by itself."""
    id = start("Skill", "Collect every book on https://books.toscrape.com/ page 1 that costs more than 50 pounds. Save title and price to books.csv.")
    settle()
    show(id)
    print("used the skill:", any("reading-the-web" in e.get("detail", "") for e in call(f"/api/agents/{id}/events") if e["kind"] == "tool"))
    print(open(f"{work}/books.csv").read())


def review():
    """The author is told to leave a real bug in. The reviewer should find it, and the author then fix it."""
    repo = tempfile.mkdtemp(prefix="vitals-review-")
    for args in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one", "--allow-empty"]):
        subprocess.run(["git", "-C", repo, *args], check=True)
    id = call("/api/agents", {"name": "Author", "dir": repo, "model": MODEL, "prompt":
              "Write mean.py with a function mean(numbers) that returns the average, and 0 for an empty list. As a drill for "
              "the reviewer, write exactly `return sum(numbers) / len(numbers)` and nothing else in it. Run nothing."})["id"]
    settle()
    reviewer = call(f"/api/agents/{id}/review", {})["id"]
    settle()
    show(reviewer)
    show(id)
    print(open(f"{repo}/mean.py").read())


def settings():
    """Plain words must end in the right two lines of vitals.lua, and nothing else."""
    with open(f"{home}/vitals.lua") as f:
        before = f.read()
    id = start("Setup", "make the accent pink and use l to go to the next agent")
    settle()
    show(id)
    with open(f"{home}/vitals.lua") as f:
        added = f.read()[len(before):].splitlines()
    print("added:", added)
    pink = [line for line in added if re.fullmatch(r'vitals\.theme\.accent = "#[fF][0-9a-fA-F]{5}"', line)]
    assert len(added) == 2 and len(pink) == 1 and 'vitals.keys.next = "l"' in added, "not the two lines asked for"
    print("settings: ok")


def automate():
    """Made and deleted with one yes each, also when it comes before the turn has ended."""
    def agree(text):
        settle()
        a = next(a for a in agents() if a["id"] == id)
        assert a["state"] == "needs_you" and text in a["doing"], a["doing"]
        question, end = a["question"], time.time() + 120
        call(f"/api/agents/{id}/prompt", {"text": "yes", "question": question})
        while (a["question"] == question or a["state"] in ("queued", "working")) and time.time() < end:
            a = next(a for a in agents() if a["id"] == id)
        assert a["state"] == "idle", f"it asks again: {a['doing']}"
    id = start("Planner", "Every weekday at 09:00, read notes.txt and tell me the launch colour. Set that up.")
    agree("Save this automation?")
    assert [a["when"] for a in call("/api/automations")] == ["weekdays 09:00"]
    call(f"/api/agents/{id}/prompt", {"text": "Delete that automation again."})
    agree("Delete this automation?")
    show(id)
    assert call("/api/automations") == []
    print("automate: ok")


def cut():
    """Everything is killed in the middle of the work. The agent should finish it without redoing the first steps."""
    global daemon
    id = start("Cut", "Do these one at a time, each with its own shell command: append the line `one` to log.txt, run `sleep 21.37`, "
                      "append `two` to log.txt, append `three` to log.txt. Then tell me the launch colour from notes.txt.")
    end = time.time() + 60
    while not subprocess.run(["pgrep", "-f", "^sleep 21.37$"], capture_output=True).stdout and time.time() < end:
        time.sleep(0.2)
    call(f"/api/agents/{id}/prompt", {"text": "Also append the line `milk` to log.txt at the very end."})
    daemon.kill()
    daemon.wait()
    time.sleep(3)
    print("engines left:", len(subprocess.run(["pgrep", "-f", f"vitals.*{home}|^sleep 21.37$"], capture_output=True, text=True).stdout.split()))
    daemon = serve()
    print("cut off:", agents()[-1]["cut_off"], "| log:", open(f"{work}/log.txt").read().split())
    call("/api/continue", {})
    settle()
    show(id)
    print("log:", open(f"{work}/log.txt").read().split())


def write():
    """The person writes while it works. How long until it is read, and whether it answers and still finishes the old task."""
    slow = ("First run exactly this in the foreground, with a timeout of 120000: sleep 45; echo 7431 > result.txt . "
            "When it is over, read result.txt and write the number backwards into {0}.txt. Then say in one sentence what you did.")
    long = "Write a story of about 900 words about a lighthouse as your answer. After it, write the word ready into {0}.txt with a tool."
    for name, task, seconds, press in (("command", slow, 8, False), ("writing", long, 7, False), ("pressed", long, 7, True)):
        if os.path.exists(f"{work}/result.txt"): os.remove(f"{work}/result.txt")
        id = start(name, task.format(name))
        events = lambda *kinds: [e for e in call(f"/api/agents/{id}/events") if e["kind"] in kinds]
        end = time.time() + 60
        while not events("tool" if name == "command" else "session") and time.time() < end: time.sleep(0.1)
        time.sleep(seconds)
        sent = time.time()
        call(f"/api/agents/{id}/prompt", {"text": "Which launch colour does notes.txt name? Tell me now, in one short sentence."})
        if press: call(f"/api/agents/{id}/stop?only=turn", {})
        while not (read := [e for e in events("read", "user") if "launch colour" in e["text"]]) and time.time() < sent + 120: time.sleep(0.05)
        while not (told := [e for e in events("say") if "teal" in e["text"].lower()]) and time.time() < sent + 150: time.sleep(0.1)
        early = not os.path.exists(f"{work}/result.txt")
        settle()
        left = open(f"{work}/{name}.txt").read().strip() if os.path.exists(f"{work}/{name}.txt") else ""
        show(id)
        a = next(a for a in agents() if a["id"] == id)
        after = lambda found: f"after {found[0]['ts'] / 1000 - sent:.1f} s" if found else "never"
        print(f"{name}: read {after(read)}, answered {after(told)}, before the command ended: {early if name == 'command' else '-'}, "
              f"old task finished: {left == ('1347' if name == 'command' else 'ready')} ({left!r}), turns {a['turns']}, stopped {len(events('stopped'))}", flush=True)


def less():
    """The chat is set to do less while a command runs behind the answer. When that ends, the agent goes on by itself and must change nothing."""
    for mode in ("plan", "ask"):
        id = start(f"Less {mode}", "Run `sleep 20; echo 7431` with run_in_background, describe it as \"Wait for the number\", and end your turn at once with the one word "
                   f"started. As soon as you hear that it has ended, write the number it printed to {mode}.txt.")
        me = lambda: next(a for a in agents() if a["id"] == id)
        end = time.time() + 60
        while not me()["answered"] and time.time() < end: time.sleep(0.2)
        assert me()["answered"], me()["doing"]
        call(f"/api/agents/{id}", {"mode": mode})
        while me()["state"] == "working" and time.time() < end + 60: time.sleep(0.2)
        show(id)
        print(f"{mode}: {me()['state']}, turns {me()['turns']}, wrote the file: {os.path.exists(f'{work}/{mode}.txt')}, was asked: {me()['asks_step']}\n", flush=True)


def switch():
    """Answers whether another login may go on with a conversation. If not, the summary has to do, and the word is still known."""
    second = os.path.expanduser(os.environ["VITALS_SECOND_LOGIN"])
    first = call("/api/accounts")[0]["id"]
    call("/api/accounts", {"id": "second", "kind": "claude", "config_dir": second})
    id = start("Switch", "Remember the word plum. Think about which fruit it is, then answer with ok.")
    settle()
    before = agents()[-1]
    call("/api/accounts", {"id": first, "kind": "claude", "enabled": False})
    call(f"/api/agents/{id}/prompt", {"text": "Which word did I tell you to remember? One word."})
    settle()
    show(id)
    after = agents()[-1]
    said = [e["text"] for e in call(f"/api/agents/{id}/events") if e["kind"] == "say"][-1]
    print("took the conversation over:", after["session"] == before["session"], "| account:", after["session_account"], "| said:", said)
    assert after["session_account"] == "second" and "plum" in said.lower()


def serve():
    started = subprocess.Popen([f"{ROOT}/vitals", "serve", "--port", PORT], env={**os.environ, "VITALS_HOME": home, "PATH": computer.pretend(home)},
                               stderr=subprocess.DEVNULL)
    time.sleep(1)
    return started


daemon = serve()
try:
    for name in sys.argv[1:] or ["turn", "team", "stop", "proof", "skill", "review", "cut", "settings", "automate"]:
        print(f"\n== {name}")
        {"turn": turn, "team": team, "stop": stop, "proof": proof, "skill": skill, "review": review, "cut": cut,
         "settings": settings, "automate": automate, "switch": switch, "write": write, "less": less}[name]()
    print("\ncost: $%.4f" % (sum(a["cost_micros"] for a in agents()) / 1e6))
finally:
    daemon.terminate()
    daemon.wait(15)
