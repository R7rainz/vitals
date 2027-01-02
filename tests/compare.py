"""Compares Vitals, jcode and Claude Code on this computer, the same way for all. Run it by hand, on a computer with nothing else to do.
Usage: ./build.sh && python3 tests/compare.py [rest|settle|typing|work|first|long]...
  rest    starting, and memory and processor time with nothing asked. About 4 minutes a run
  settle  one look at whether memory still falls after the minute that `rest` waits. About 7 minutes
  typing  how long a typed letter takes to show
  work    a small real task by one and by five agents: memory, time, tokens, price. Needs a Claude Code login: 54 short conversations
  first   how much an agent reads before it does anything. Needs the login too: 9 conversations
  turns   what Vitals and jcode add to the model's own time: first word, a row of commands, 5, 12 and 50 at once. A made-up model on this
          computer answers both the same way. Needs no account
  long    Vitals alone: memory with a chat of 6 MB. About 7 minutes
Without words: `rest` and `typing`, which need no account and send nothing to a model. A program that is not installed is left out.
Every single number goes to numbers-<date>-<time>.jsonl in this folder at once, with the load of the computer beside it.
Settings: VITALS_RUNS (10 for rest, 3 for the others), VITALS_TEST_MODEL, VITALS_BIN (./vitals). How it is fair: docs/PROOF.md"""
import datetime, json, os, select, shutil, socket, statistics, subprocess, sys, time, traceback, urllib.request, warnings

import budget_test, stand_in
from meter import CODES, Profile, Watch, Window, computer, rest

warnings.simplefilter("ignore", DeprecationWarning)  # the child of the fork becomes another program at once

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VITALS = os.path.abspath(os.environ.get("VITALS_BIN", f"{ROOT}/vitals"))
MODEL = os.environ.get("VITALS_TEST_MODEL", "claude-haiku-5-5")
REST = 60  # seconds. jcode gives half of its memory back after about 30, so a shorter look would be unfair to it
TASK = "Shipping should be free from 5 items on, but 5 items still cost 49. Fix it in price.py and prove that it works."
QUIET = "vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n"
AT_ONCE = [int(n) for n in os.environ.get("VITALS_AT_ONCE", "5 12 50").split()]  # windows with an agent at work, for `turns`
SAME = {"DISABLE_AUTOUPDATER": "1"}  # Claude Code must not become another version between two runs
CLEAN, INSTALLED = "Claude Code, no add-ons", "Claude Code, as installed"
RAW = f"numbers-{datetime.datetime.now():%Y%m%d-%H%M%S}.jsonl"
loads = []  # since the last table


def runs(usual):
    return int(os.environ.get("VITALS_RUNS", usual))


def project(p, name="work"):
    """A small Git project with a fault in it."""
    work = f"{p.dir}/{name}"
    os.mkdir(work)
    with open(f"{work}/price.py", "w") as f:
        f.write('def price(quantity):\n    return quantity * 99\n\n\ndef shipping(quantity):\n    """Free from 5 items on."""\n    return 0 if quantity > 5 else 49\n')
    for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one"]):
        subprocess.run(["git", "-C", work, *args], check=True)
    return work


def right(work):
    test = "from price import *; assert [shipping(n) for n in (1, 4, 5, 6)] == [49, 49, 0, 0] and price(2) == 198"
    return subprocess.run([sys.executable, "-B", "-c", test], cwd=work, capture_output=True).returncode == 0


# How each one starts in a throwaway profile, past the questions it asks a newcomer, and without a login: the command and its settings.

def start_vitals(p):
    os.mkdir(f"{p.dir}/v", 0o700)
    with open(f"{p.dir}/v/vitals.lua", "w") as f:
        f.write(QUIET)
    with socket.socket() as probe:  # a free one
        probe.bind(("127.0.0.1", 0))
        p.port = probe.getsockname()[1]
    return [VITALS, "--port", str(p.port)], {"VITALS_HOME": f"{p.dir}/v", "JCODE_HOME": f"{p.dir}/j"}  # its welcome page looks for chats of jcode too


def start_jcode(p):
    os.mkdir(f"{p.dir}/r", 0o700)
    # What an installation has. Without it jcode takes itself for a new version after a minute, and on a Mac the change to that could hang.
    name = version(["jcode", "--version"]).split()[1].lstrip("v")
    os.makedirs(f"{p.dir}/j/builds/versions/{name}")
    shutil.copy2(shutil.which("jcode"), f"{p.dir}/j/builds/versions/{name}/jcode")
    for which in ("current", "stable", "shared-server"):
        os.mkdir(f"{p.dir}/j/builds/{which}")
        os.symlink(f"{p.dir}/j/builds/versions/{name}/jcode", f"{p.dir}/j/builds/{which}/jcode")
        with open(f"{p.dir}/j/builds/{which}-version", "w") as f:
            f.write(name)
    own = f"{p.dir}/j/builds/current/jcode"
    version([own, "--version"])  # the first time a Mac looks a new file through, which nobody waits for with an installed one
    # A made-up key: it is never used, and without one jcode stays at its login page.
    return [own, "--no-update", "--socket", f"{p.dir}/r/s.sock"], {"JCODE_HOME": f"{p.dir}/j", "JCODE_RUNTIME_DIR": f"{p.dir}/r", "JCODE_NO_TELEMETRY": "1", "ANTHROPIC_API_KEY": "none"}


def start_claude(p):
    os.mkdir(f"{p.dir}/c")
    with open(f"{p.dir}/c/.claude.json", "w") as f:
        json.dump({"hasCompletedOnboarding": True, "theme": "dark", "projects": {f"{p.dir}/work": {"hasTrustDialogAccepted": True}}}, f)
    return ["claude", "--safe-mode"], {"CLAUDE_CONFIG_DIR": f"{p.dir}/c", **SAME}


def start_installed(p):
    return ["claude"], {**login(), "CLAUDE_CODE_SANDBOXED": "1", **SAME}  # so it does not ask whether to trust the throwaway folder


TOOLS = {"Vitals": start_vitals, "jcode": start_jcode, CLEAN: start_claude, INSTALLED: start_installed}


def used_before():
    """Whether the person has gone through the first questions of Claude Code. Without that there is no "as installed"."""
    try:
        with open(f"{os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~')}/.claude.json") as f:
            return json.load(f).get("hasCompletedOnboarding", False)
    except (OSError, ValueError):
        return False


def installed(names):
    there = {"Vitals": os.path.exists(VITALS), "jcode": shutil.which("jcode"), CLEAN: shutil.which("claude"), INSTALLED: shutil.which("claude") and used_before()}
    return [n for n in names if there[n]]


def login():
    """What says which login to use, for the parts that need the person's own."""
    return {k: os.environ[k] for k in ("CLAUDE_CONFIG_DIR", "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN") if k in os.environ}


class Tool:
    """One program in a profile of its own."""
    def __init__(self, name, *words, **more):
        self.name, self.profile = name, Profile()
        project(self.profile)
        self.cmd, env = TOOLS[name](self.profile)
        self.cmd += words
        if name == "Vitals" and not more:  # without a login, like the others
            more = {"CLAUDE_CONFIG_DIR": f"{self.profile.dir}/c"}
        self.env = self.profile.env(**env, **more)

    def window(self):
        return Window(self.profile, self.cmd, f"{self.profile.dir}/work", self.env)

    def open(self):
        """A new window, and `(first text, ready for typing)` in milliseconds."""
        w = self.window()
        try:
            return w, w.opens()
        except AssertionError as e:
            raise AssertionError(f"{self.name}: {e}")

    def call(self, path, body=None):
        with open(f"{self.profile.dir}/v/key") as f:
            head = {"Authorization": f"Bearer {f.read()}"}
        data = None if body is None else json.dumps(body).encode()
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.profile.port}{path}", data, head), timeout=10) as r:
            return json.loads(r.read())


def cell(values, unit, digits=0):
    """The middle one, and the lowest and the highest."""
    low, middle, high = (f"{v:,.{digits}f}" for v in (min(values), statistics.median(values), max(values)))
    return f"{middle}{unit} ({low} to {high})"


def cells(all, units, lost, count):
    """One cell for each of the numbers. Runs that broke off are told in it, because the others alone would look too good."""
    gone = f"not finished in {lost} of {count} runs"
    return [(cell(v, *unit) + (f", {gone}" if lost else "")) if v else gone for v, unit in zip(all, units)]


def broke_off(part, name, error, **more):
    """The others are worth having, so a run that failed is only noted."""
    traceback.print_exc()
    keep(part, name, not_finished=str(error)[:300], **more)
    return 1


def keep(part, name, **seen):
    """On the disk at once, so that nothing is lost when a later part fails."""
    loads.append(os.getloadavg()[0])
    with open(RAW, "a") as f:
        f.write(json.dumps({"at": f"{datetime.datetime.now():%H:%M:%S}", "load": round(loads[-1], 2), "part": part, "program": name, **seen}) + "\n")


def table(title, heads, rows):
    print(f"\n### {title}\n\n| | {' | '.join(heads)} |\n|---{'|---:' * len(heads)}|")
    for name, cells in rows.items():
        print(f"| {name} | {' | '.join(cells)} |")
    print(f"\nLoad of the computer meanwhile: {min(loads):.1f} to {max(loads):.1f}\n", flush=True)


def said(text):
    print(f"{datetime.datetime.now():%H:%M:%S} {text}, load {os.getloadavg()[0]:.1f}", file=sys.stderr, flush=True)


def at_rest():
    count, names, lost = runs(10), installed(TOOLS), []
    seen = {n: [[] for _ in range(7)] for n in names}
    for run in range(count):
        said(f"rest, run {run + 1} of {count}")
        # Another one begins each time, because it opens beside the fewest windows.
        tools, windows = {n: Tool(n) for n in names[run % len(names):] + names[:run % len(names)]}, []
        try:
            for name, t in tools.items():  # one after the other, and each has time to finish what it does after its start
                t.first, took = t.open()
                rest([t.first], 3)
                seen[name][0].append(took[0]), seen[name][1].append(took[1])
                keep("rest", name, first_start_ms=took)
            for name, t in tools.items():  # what stays in the background is running now
                t.first.shut()
                time.sleep(1)
                w, took = t.open()
                windows.append(w)
                rest(windows, 3)
                seen[name][2].append(took[0]), seen[name][3].append(took[1])
                keep("rest", name, later_start_ms=took)
            rest(windows, REST)
            for name, t in tools.items():
                seen[name][4].append(t.profile.memory())
                keep("rest", name, memory_1_window_mb=seen[name][4][-1])
            for _ in range(4):
                for t in tools.values():
                    windows.append(t.open()[0])
                    # As a person would. In an empty home jcode starts its background part anew once, when a window opens after a minute, and one
                    # that opens in the same moment can stay blank.
                    rest(windows, 1)
            rest(windows, REST)
            for name, t in tools.items():
                seen[name][5].append(t.profile.memory())
                keep("rest", name, memory_5_windows_mb=seen[name][5][-1])
            before = {name: t.profile.seconds() for name, t in tools.items()}
            rest(windows, 60)
            for name, t in tools.items():
                seen[name][6].append((t.profile.seconds() - before[name]) * 1000)
                keep("rest", name, processor_ms_in_a_minute=seen[name][6][-1])
        except Exception as e:  # all are open together, so this run ends for all of them. What it has measured before counts
            broke_off("rest", "all", e)
            lost.append(f"Run {run + 1} broke off. {str(e).splitlines()[0]}")
        finally:
            for t in tools.values():
                t.profile.end()
    how = f"middle of {count} runs (lowest to highest)"
    table(f"Starting, {how}", ["First text, first start", "Ready for typing, first start", "First text, later", "Ready for typing, later"],
          {n: [cell(v, " ms") for v in s[:4]] for n, s in seen.items()})
    table(f"At rest, all processes, {how}", ["Memory, 1 window", "Memory, 5 windows", "Processor time in a minute, 5 windows"],
          {n: [cell(s[4], " MB", 1), cell(s[5], " MB", 1), cell(s[6], " ms")] for n, s in seen.items()})
    print("\n".join(lost), flush=True)
    assert not lost, f"{len(lost)} of {count} runs did not finish"


def settling():
    """`rest` reads the memory after a minute. This tells whether that is too early for one of them."""
    names, minutes = installed(TOOLS), (1, 2, 3)
    tools, seen = {n: Tool(n) for n in names}, {n: [] for n in names}
    said("settle")
    try:
        windows = [t.open()[0] for t in tools.values()]
        for count in (1, 5):
            while len(windows) < count * len(names):
                windows += [t.open()[0] for t in tools.values()]
            for minute in minutes:
                rest(windows, 60)
                for name, t in tools.items():
                    seen[name].append(t.profile.memory())
                    keep("settle", name, windows=count, minutes=minute, memory_mb=seen[name][-1])
    finally:
        for t in tools.values():
            t.profile.end()
    table("Memory after 1, 2 and 3 minutes of rest, all processes, one run", [f"{c}, {m} min" for c in ("1 window", "5 windows") for m in minutes],
          {n: [f"{mb:.1f} MB" for mb in s] for n, s in seen.items()})
    for name, s in seen.items():
        for count, (first, *later) in ((1, s[:3]), (5, s[3:])):
            if min(later) < first * 0.95:
                print(f"{name} with {count} open still fell by {100 - min(later) / first * 100:.0f}% after the first minute.")
    print(flush=True)


def long_chat():
    count, seen = runs(3), {"The app": [[], []], "The background part": [[], []]}
    for run in range(count):
        said(f"long chat, run {run + 1} of {count}")
        t = Tool("Vitals", "continue")
        try:
            os.symlink("v", f"{t.profile.dir}/data")  # where the other test has its data
            budget_test.history(t.profile.dir, "long", 6e6, budget_test.LONG_ANSWER)
            w, end = t.window(), time.time() + 60
            while "Hereendsthelonganswer." not in w.text():
                assert time.time() < end, f"the long chat is not open:\n{w.text()[-600:]}"
                rest([w], 0.5)
            rest([w], 120)
            background, end = [], time.time() + 10
            while len(background) != 1:  # a process of a moment, such as `ps`, can be there too
                assert time.time() < end, f"more than one process stays in the background: {background}"
                background = [p for p in t.profile.processes() if p != w.pid]
            for name, pid in zip(seen, (w.pid, *background)):
                now = budget_test.memory(pid)
                seen[name][0].append(budget_test.highest(pid)), seen[name][1].append(now)
                keep("long", name, memory_highest_mb=seen[name][0][-1], memory_after_2_minutes_mb=now)
        finally:
            t.profile.end()
    table(f"Vitals alone, with a chat of 6 MB whose last answer has 1 MB: middle of {count} runs (lowest to highest)", ["Memory, highest", "Memory, after 2 minutes"],
          {n: [cell(v, " MB", 1) for v in s] for n, s in seen.items()})


def write_history(t, turns, answer):
    """A conversation on the disk with answers, edits and commands, in the folder the window opens in."""
    events = []

    def add(kind, **more):
        events.append({"seq": len(events) + 1, "ts": 1_700_000_000_000 + len(events) * 1000, "agent": "long", "kind": kind, **more})

    for i in range(turns):
        add("user", text=f"Request {i}: make the total right and test it", why="you")
        add("tool", tool="Edit", call=f"e{i}", text="Edit", detail=json.dumps({"file_path": "/tmp/price.py", "old_string": "a line of code\n" * 20, "new_string": "a line of code\n" * 10 + "another line\n" * 10}))
        add("result", tool="Edit", call=f"e{i}", detail="ok")
        add("tool", tool="Bash", call=f"b{i}", text="Bash", detail=json.dumps({"command": "python3 -m unittest"}))
        add("result", tool="Bash", call=f"b{i}", detail="a line of output\n" * 60)
        add("say", text="It is **right** now, and `price.py` has a test.\n\n" + "- a point that is long enough to go on in the next line of a narrow window, as they often do\n" * (8 if i < turns - 1 else answer))
        add("done", text="Finished")
    home = f"{t.profile.dir}/v/agents/long"
    os.makedirs(home, mode=0o700)
    with open(f"{home}/events.jsonl", "w") as f:
        f.writelines(json.dumps(e) + "\n" for e in events)
    with open(f"{home}/agent.json", "w") as f:
        json.dump({"id": "long", "name": "Long talk", "dir": f"{t.profile.dir}/work", "state": "idle", "turns": turns, "last_seq": len(events), "created": 1, "updated": events[-1]["ts"]}, f)


def shows_after(w, letter):
    """Milliseconds until the letter is in what the program draws."""
    began, got = time.perf_counter(), b""
    w.type(letter)
    while time.perf_counter() < began + 10:
        if select.select([w.fd], [], [], 0.5)[0]:
            got += os.read(w.fd, 65536)
            if letter in CODES.sub(b"", got).decode("utf-8", "ignore"):
                return (time.perf_counter() - began) * 1000
    raise AssertionError(f"{letter} never showed")


def typing():
    count, letters = runs(3), 100
    chats = {n: (n, 0, 0) for n in installed([n for n in TOOLS if n != INSTALLED])}
    chats["Vitals, after 250 requests"] = ("Vitals", 250, 8)
    chats["Vitals, under an answer of 1 MB"] = ("Vitals", 1, 11_000)
    seen = {name: [] for name in chats}
    for run in range(count):
        for name, (tool, turns, answer) in chats.items():
            said(f"typing, run {run + 1} of {count}, {name}")
            t = Tool(tool, *(['continue'] if turns else []))
            try:
                if turns:
                    write_history(t, turns, answer)
                # A new chat is ready when a letter shows. The long talk is, when its text is there.
                w = t.window() if turns else t.open()[0]
                rest([w], 8)
                assert not turns or "anarrowwindow" in w.text(), f"the long talk is not open:\n{w.text()[-600:]}"
                for i in range(letters):
                    rest([w], 0.03)  # so nothing drawn before can be taken for the answer
                    seen[name].append(shows_after(w, chr(0x4E00 + i)))  # each one only once, so an old one cannot be taken for it
                keep("typing", name, letters_ms=seen[name][-letters:])
            finally:
                t.profile.end()
    table(f"A typed letter, until it shows: middle of {count * letters} letters (lowest to highest)", ["In a new chat, or as named", "19 of 20 within"],
          {n: [cell(v, " ms", 1), f"{sorted(v)[len(v) * 19 // 20 - 1]:.1f} ms"] for n, v in seen.items()})


def with_stand_in(name, model):
    """The program with its own engine and the made-up model, past everything it does after its start."""
    if name == "Vitals":
        t = Tool(name, "new")  # without it a window opens the last chat of the folder, and two would share one
        os.mkdir(f"{t.profile.dir}/v/secrets", 0o700)
        with open(f"{t.profile.dir}/v/secrets/own", "w") as f:
            f.write("none")
        with open(f"{t.profile.dir}/v/accounts.json", "w") as f:
            json.dump([{"id": "own", "kind": "api", "label": "own", "enabled": True, "base_url": model.url, "model": MODEL}], f)
    else:
        t = Tool(name, "--provider-profile", "own")
        os.makedirs(f"{t.profile.dir}/j", exist_ok=True)
        with open(f"{t.profile.dir}/j/config.toml", "w") as f:  # not by its environment: that only counts for the first window
            f.write(f'[provider]\ndefault_provider = "own"\ndefault_model = "{MODEL}"\n[providers.own]\ntype = "anthropic-compatible"\nbase_url = "{model.url}/v1"\n'
                    f'api_key = "none"\ndefault_model = "{MODEL}"\n')
    t.env["HTTPS_PROXY"] = "http://127.0.0.1:9"  # nobody listens there, so nothing can leave this computer
    return t


def ask(windows, model, numbers, steps):
    """The same request in each window at once. For each one: seconds from Enter to the first and to the last sign of the answer."""
    for w, n in zip(windows, numbers):
        w.type(f" ask {n} {steps}.")
    rest(windows, 0.5)
    began = {}
    for w, n in zip(windows, numbers):
        w.mark, began[n] = len(w.out), time.perf_counter()
        w.type("\r")
    shown, end = {n: [None, None] for n in numbers}, time.time() + 600
    while any(None in s for s in shown.values()):
        assert time.time() < end, f"no whole answer within 10 minutes: {shown}\n{windows[0].text()[-900:]}"
        ready = select.select([w.fd for w in windows], [], [], 0.05)[0]
        for w, n in zip(windows, numbers):
            if w.fd in ready:
                new = max(len(w.out) - 2, w.mark)  # a sign has 3 bytes, and the last read may have ended within it
                assert w.take(), f"it ended:\n{w.text()[-600:]}"
                now = time.perf_counter()
                # Only what is new, and as it came: this loop shares its processor with the made-up model, and who draws most would pay for it.
                for i, sign in enumerate(stand_in.letters(n)):
                    if shown[n][i] is None and w.out.find(sign.encode(), new) >= 0:
                        shown[n][i] = now
    return began, shown


def one_agent(name):
    """Milliseconds: first word in a new chat, first words later, last words, and answers after ten commands."""
    asks, steps, new, later, last, row = 10, 10, [], [], [], []
    model = stand_in.Model()
    t = with_stand_in(name, model)
    try:
        w = t.open()[0]
        rest([w], 8)
        for n in range(asks + 1):  # the first one of a new chat does more, so it is told on its own
            began, shown = ask([w], model, [n], 0)
            came = next(s["came"] for s in model.seen if s["ask"] == n)
            first, late = (shown[n][0] - began[n]) * 1000, (shown[n][1] - model.ended[n]) * 1000
            keep("turns", name, request_ms=(came - began[n]) * 1000, first_word_ms=first, last_word_late_ms=late, new_chat=n == 0)
            (later if n else new).append(first)
            if n:
                last.append(late)
            rest([w], 1.5)
        for n in range(50, 53):
            began, shown = ask([w], model, [n], steps)
            row.append((shown[n][0] - began[n]) * 1000)
            keep("turns", name, commands=steps, until_answer_ms=row[-1])
            rest([w], 1.5)
        return new, later, last, row
    finally:
        t.profile.end()
        model.end()


def many_agents(name, size):
    """Seconds until all have answered, memory at its highest and in the middle, processor time."""
    model = stand_in.Model()
    t = with_stand_in(name, model)
    try:
        windows = []
        for _ in range(size):
            windows.append(t.open()[0])
            rest(windows, 0.1)  # those that are open already go on drawing
        rest(windows, 8)
        before, watch = t.profile.seconds(), Watch(t.profile)
        try:
            began, shown = ask(windows, model, list(range(size * 100, size * 101)), 20)
            spent = t.profile.seconds() - before
        finally:
            memory = watch.stop()
        got = [[max(s[1] for s in shown.values()) - min(began.values())], [max(memory)], [statistics.median(memory)], [spent]]
        # Should be 21 for each. More means that the program asked again, and a long gap tells which one waited.
        came = [sorted(s["came"] for s in model.seen if s["ask"] == n) for n in shown]
        gap = max(b - a for times in came for a, b in zip(times, times[1:]))
        keep("turns", name, at_once=size, requests=sum(map(len, came)), longest_gap_s=gap, commands_each=20, seconds=got[0][0], memory_highest_mb=got[1][0], memory_middle_mb=got[2][0], processor_seconds=spent, other_requests=model.others)
        return got
    finally:
        t.profile.end()
        model.end()


def turns():
    count, names = runs(3), installed(["Vitals", "jcode"])
    seen = {size: {n: [[] for _ in range(4)] for n in names} for size in (1, *AT_ONCE)}
    lost = {size: dict.fromkeys(names, 0) for size in seen}
    for run in range(count):
        for size in seen:
            for name in names:
                said(f"turns, run {run + 1} of {count}, {size} at once, {name}")
                try:
                    got = one_agent(name) if size == 1 else many_agents(name, size)
                except Exception as e:
                    lost[size][name] += broke_off("turns", name, e, at_once=size)
                    continue
                for all, values in zip(seen[size][name], got):
                    all += values

    table(f"One agent and a made-up model that answers at once: middle of {count} runs (lowest to highest)",
          ["Enter to first word, new chat", "Enter to first word, later", "Last word shown after it was sent", "10 commands in a row, until the answer"],
          {n: cells(seen[1][n], [(" ms",)] * 4, lost[1][n], count) for n in names})
    for size in AT_ONCE:
        table(f"{size} agents at once, 20 commands each: middle of {count} runs (lowest to highest)", ["Time", "Memory, highest", "Memory, middle", "Processor time"],
              {n: cells(seen[size][n], [(" s", 1), (" MB",), (" MB",), (" s", 1)], lost[size][n], count) for n in names})
    assert not any(n for size in lost.values() for n in size.values()), f"not every run finished: {lost}"


def with_vitals(t, works, prompt):
    ids = [t.call("/api/agents", {"name": f"Agent {i}", "dir": work, "model": MODEL, "prompt": prompt})["id"] for i, work in enumerate(works)]
    end = time.time() + 600  # as long as Claude Code gets. An agent whose login is used up would wait for hours
    while time.time() < end:
        agents = [a for a in t.call("/api/state")["agents"] if a["id"] in ids]
        if not any(a["state"] in ("queued", "working") for a in agents):
            assert all(a["state"] == "idle" for a in agents), f"no answer: {[(a['state'], a.get('doing')) for a in agents]}"
            return [sum(a[k] for a in agents) for k in ("tokens_in", "tokens_out")] + [sum(a["cost_micros"] for a in agents) / 1e6]
        time.sleep(0.05)
    raise AssertionError(f"not done within 10 minutes: {[(a['state'], a.get('doing')) for a in agents]}")


def with_claude(t, works, prompt):
    flags = [] if t.cmd == ["claude"] else ["--safe-mode"]
    cmd = ["claude", "-p", prompt, "--model", MODEL, "--permission-mode", "auto", "--output-format", "json", *flags]
    all = [subprocess.Popen(cmd, cwd=work, env=t.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True) for work in works]
    total = [0, 0, 0]
    for one in all:
        got = json.loads(one.communicate(timeout=600)[0])
        assert not got["is_error"], f"no answer: {got.get('result')}"
        u = got["usage"]
        for i, more in enumerate((u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"], u["output_tokens"], got["total_cost_usd"])):
            total[i] += more
    return total


def asked(name, prompt, agents):
    """One question to that many agents at once, each in a project of its own: seconds, memory at its highest and in the middle, tokens
    read and written, dollars, and how many got it right."""
    t = Tool("Vitals" if name == "Vitals" else INSTALLED, **login(), VCMP_LOGIN="own")
    try:
        if name == "Vitals":
            rest([t.open()[0]], 3)  # a person has a window open too
        elif name == CLEAN:
            t.cmd = ["claude", "--safe-mode"]
        works = [project(t.profile, f"work{i}") for i in range(agents)]
        watch, began = Watch(t.profile), time.time()
        used = (with_vitals if name == "Vitals" else with_claude)(t, works, prompt)
        took, memory = time.time() - began, watch.stop()
        return took, max(memory), statistics.median(memory), *used, sum(right(w) for w in works)
    finally:
        t.profile.end()


def at_work():
    count, names, failed = runs(3), installed(["Vitals", CLEAN, INSTALLED]), 0
    units = [(" s", 1), (" MB",), (" MB",), ("",), ("",), (" $", 4)]
    for agents in (1, 5):
        loads.clear()
        seen, lost = {n: [] for n in names}, dict.fromkeys(names, 0)
        for run in range(count):  # in turns, so a slow minute at the provider hits all of them
            for name in names:
                said(f"work, {agents} at once, run {run + 1} of {count}, {name}")
                try:
                    seen[name].append(asked(name, TASK, agents))
                except Exception as e:
                    lost[name] += broke_off("work", name, e, agents=agents)
                    continue
                keep("work", name, agents=agents, **dict(zip(("seconds", "memory_highest_mb", "memory_middle_mb", "tokens_read", "tokens_written", "dollars", "right"), seen[name][-1])))
        table(f"One fault repaired and proven by each of {agents}, {MODEL}, middle of {count} runs (lowest to highest)",
              ["Right", "Time", "Memory, highest", "Memory, middle", "Tokens read", "Tokens written", "Price"],
              {n: [f"{sum(s[6] for s in got)} of {agents * count}", *cells([[s[i] for s in got] for i in range(6)], units, lost[n], count)] for n, got in seen.items()})
        failed += sum(lost.values())
    assert not failed, f"{failed} runs did not finish"


def first_request():
    count, names = runs(3), installed(["Vitals", CLEAN, INSTALLED])
    seen, lost = {n: [] for n in names}, dict.fromkeys(names, 0)
    for run in range(count):
        for name in names:
            said(f"first request, run {run + 1} of {count}, {name}")
            try:
                seen[name].append(asked(name, "Say only: ok", 1)[3])
            except Exception as e:
                lost[name] += broke_off("first", name, e)
                continue
            keep("first", name, tokens_read=seen[name][-1])
    table(f"What is read for the first answer, {MODEL}, middle of {count} runs (lowest to highest)", ["Tokens"], {n: cells([v], [("",)], lost[n], count) for n, v in seen.items()})
    assert not any(lost.values()), f"not every run finished: {lost}"


def version(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()[0]


if __name__ == "__main__":
    parts = {"rest": at_rest, "settle": settling, "long": long_chat, "typing": typing, "turns": turns, "work": at_work, "first": first_request}
    programs = {"Vitals": VITALS, "jcode": "jcode", CLEAN: "claude"}
    began, failed = time.time(), False
    assert os.path.exists(VITALS), f"{VITALS} is not there. Build it first: ./build.sh"
    print(f"{datetime.date.today()}, {computer()}")
    for name in installed(programs):
        print(f"- {version([programs[name], '--version'])}")
    print(f"- load {os.getloadavg()[0]:.1f} at the start" + (", so this computer is busy and the numbers are worse than they could be" if os.getloadavg()[0] > 3 else ""), flush=True)
    for part in sys.argv[1:] or ["rest", "typing"]:
        loads.clear()
        try:
            parts[part]()
        except Exception:  # the other parts are worth having
            failed = True
            traceback.print_exc()
            print(f"\n`{part}` did not get through whole. All it had measured is in {RAW}", flush=True)
    print(f"Load {os.getloadavg()[0]:.1f} at the end, after {(time.time() - began) / 60:.0f} minutes")
    sys.exit(failed)
