"""Whether an agent hands work to helpers by itself, with the installed Claude Code and a real small model. It costs a little, so it is run by hand,
before and after a change of the words that tell it when. All projects are made up, and all that it leaves is deleted at the end.
Usage: ./build.sh && python3 tests/real_hand_off.py [parts|ports|long|review|title|question]..."""
import glob, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request

import computer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM = os.environ.get("VITALS_TEST_PROGRAM", f"{ROOT}/vitals")
MODEL = os.environ.get("VITALS_TEST_MODEL", "claude-haiku-5-5")
PORT = os.environ.get("VITALS_TEST_PORT", "7803")
MOST = int(os.environ.get("VITALS_TEST_CALLS", "75"))  # of the model, in all. Then everything is stopped
CLAUDE = os.environ.get("CLAUDE_CONFIG_DIR", os.path.expanduser("~/.claude"))
top = os.path.realpath(tempfile.mkdtemp(prefix="vitals-hand-off-"))
home = f"{top}/home"

PRICES = '''def net(gross, rate):
    return round(gross / (1 + rate / 100), 2)


def discount(price, percent):
    """Never below 0, and a percent above 100 counts as 100."""
    return price - price * percent / 100


def split_bill(total, people):
    """Whole cents that add up to the total again."""
    return [round(total / people, 2)] * people


def cheapest(prices):
    """None for an empty list."""
    return min(prices)
'''
MAIL = '''def is_address(text):
    """One @, a name before it and a dot in the domain."""
    return "@" in text


def domain(address):
    """In small letters."""
    return address.split("@")[0]


def shorten(subject, longest=20):
    """At most `longest` letters, the last three are dots when something was cut."""
    return subject[:longest] + "..."


def greeting(name):
    """Without a name: Hello."""
    return f"Hello {name},"
'''
DATES = '''def is_leap(year):
    return year % 4 == 0


def days_in(month, year):
    return [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month]


def as_hours(minutes):
    """125 is 2:05."""
    return f"{minutes // 60}:{minutes % 60}"


def quarter(month):
    return month // 4 + 1
'''
SLOW = '''import time, unittest
from prices import cheapest, discount


class Slow(unittest.TestCase):
    def test_discount(self):
        time.sleep(40)
        self.assertEqual(discount(10, 150), 0)

    def test_cheapest(self):
        time.sleep(20)
        self.assertIsNone(cheapest([]))


unittest.main()
'''
BACKUP = '''#!/bin/sh
# Copies every .txt of the folder $1 to $2, with the date behind the name, and keeps only the newest 3 of each.
mkdir -p "$2"
for f in "$1"/*.txt; do
  n=$(basename "$f" .txt); cp "$f" "$2/$n-$(date +%Y%m%d%H%M%S).txt"
  ls -t "$2/$n"-*.txt | tail -n +4 | while read -r old; do rm "$old"; done
done
'''
REPORT = '''#!/bin/sh
# Prints how many lines, words and different words each .txt of the folder $1 has, the longest file first.
for f in "$1"/*.txt; do
  echo "$(wc -l < "$f") $(wc -w < "$f") $(tr -s ' ' '\\n' < "$f" | sort -u | wc -l) $(basename "$f")"
done | sort -rn
'''
# Files, what the person asks for, and whether a helper is wanted.
TASKS = {
    "parts": ({"prices.py": PRICES, "mail.py": MAIL, "dates.py": DATES}, "Write thorough unit tests for prices.py, mail.py and dates.py, and repair every bug they show.", True),
    "ports": ({"backup.sh": BACKUP, "report.sh": REPORT, "samples/rain.txt": "Rain on the roof\n\nand rain on the sea\n", "samples/sun.txt": "Sun  sun\nand no wind\n"},
              "Port backup.sh and report.sh to Python, each with its own tests, and compare each with the old script on the files in samples.", True),
    "long": ({"prices.py": PRICES, "slow_tests.py": SLOW}, "Run python3 slow_tests.py, repair prices.py until all of it passes, and tell me what was wrong.", True),
    "review": ({"prices.py": PRICES}, "Add parse_price(text) to prices.py: it turns texts like \"1.234,50 €\", \"$1,234.50\" and \"12\" into cents. "
               "Real payments depend on it, so I want it reviewed before you call it done.", True),
    "title": ({"README.md": "# Pocket shop\n\nPrices and mails for a small shop.\n", "prices.py": PRICES}, "Change the title in README.md to Corner shop.", False),
    "question": ({"prices.py": PRICES, "mail.py": MAIL}, "What does shorten in mail.py return for a subject of 5 letters, and is that right?", False),
}
SECOND = "Something else: write a README.md for this project, with what each function in prices.py does and an example for each."


def call(path, body=None):
    with open(f"{home}/key") as f:
        key = f.read()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", None if body is None else json.dumps(body).encode(), {"Authorization": "Bearer " + key})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())


def agents(): return call("/api/state")["agents"]


def events(id, *kinds): return [e for e in call(f"/api/agents/{id}/events") if e["kind"] in kinds]


def conversations(place=f"{CLAUDE}/projects"): return glob.glob(f"{place}/*{re.sub('[^a-zA-Z0-9]', '-', os.path.basename(top))}*")


def requests():
    """How many answers of the model Claude Code has written down, by model. What it asks on the side, such as its safety check, is not there."""
    seen = {}
    for file in [f for folder in conversations() for f in glob.glob(f"{folder}/*.jsonl")]:
        with open(file) as f:
            for line in f:
                m = json.loads(line).get("message", {}) if line.endswith("}\n") else {}
                if m.get("role") == "assistant" and m.get("id") and m.get("model") not in (None, "<synthetic>"): seen[m["id"]] = m["model"]
    return {model: list(seen.values()).count(model) for model in sorted(set(seen.values()))}


def run(name):
    files, prompt, wanted = TASKS[name]
    work = f"{top}/{name}"
    os.makedirs(f"{work}/samples" if name == "ports" else work)
    for file, text in files.items():
        with open(f"{work}/{file}", "w") as f: f.write(text)
    for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one"]):
        subprocess.run(["git", "-C", work, *args], check=True)
    began, asked = time.time(), sum(requests().values())
    lead = call("/api/agents", {"name": name, "dir": work, "model": MODEL, "effort": "low", "prompt": prompt})["id"]
    family = lambda: [a for a in agents() if lead in (a["id"], a["parent"])]
    sent = None
    quiet = 0
    while quiet < 3 and time.time() < began + 600:
        if name == "long" and not sent and time.time() > began + 25:
            sent = time.time()
            call(f"/api/agents/{lead}/prompt", {"text": SECOND})
        busy = any(a["state"] in ("queued", "working") for a in family()) or (name == "long" and not sent)
        quiet = 0 if busy else quiet + 0.5
        if sum(requests().values()) >= MOST:
            call(f"/api/agents/{lead}/stop", {})
            print("   stopped, because that was enough")
            break
        time.sleep(0.5)
    helpers = [a for a in family() if a["parent"]]
    for e in events(lead, "user", "read", "say", "tool"):
        print(f"   {e['ts'] / 1000 - began:5.0f} s {e['kind']:5} {(e.get('text') or '')[:150]!r}")
    for h in helpers:
        task = next(json.loads(e["detail"]) for e in events(lead, "tool") if "start_helper" in e["tool"] and h["name"] in e["detail"])
        print(f"   helper {h['name']!r} kind={h['kind'] or '-'} model={h['model']} own_copy={h['own_copy']} {h['state']} steps={h['steps']}\n      {task['task'][:700]!r}")
    for e in [e for a in family() for e in events(a["id"], "tool")]:
        if re.search(r"/Users/|/home/|/tmp\b|~/|\$HOME|/usr/share", e["detail"].replace(top, "")): print(f"   outside of its folder: {e['detail'][:400]!r}")
    row = {"task": name, "wanted": wanted, "helpers": len(helpers), "requests": sum(requests().values()) - asked, "seconds": round(time.time() - began - 3),
           "tokens": sum(a["tokens_in"] + a["tokens_out"] for a in family()), "dollars": round(sum(a["cost_micros"] for a in family()) / 1e6, 4), "state": family()[0]["state"]}
    if sent:
        wrote = [e["ts"] / 1000 for a in family() for e in events(a["id"], "tool") if e["text"] == "Writing README.md"]
        row["second_done_after"] = round(min(wrote) - sent) if wrote else None
    print("  ", json.dumps(row), flush=True)
    return row


os.makedirs(home)
with open(f"{home}/vitals.lua", "w") as f:  # no banners, and no kind of helper on a dearer model
    f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n"
            f'vitals.agents.quick = {{ model = "{MODEL}", effort = "low" }}\nvitals.agents.reviewer = {{ model = "{MODEL}", effort = "low" }}\n')
# Agents look around in the folder for temporary files, so it is an empty one of ours, and nothing names another one.
os.makedirs(f"{top}/tmp")
daemon = subprocess.Popen([PROGRAM, "serve", "--port", PORT], env={**{k: v for k, v in os.environ.items() if not k.startswith("JCODE")}, "VITALS_HOME": home, "TMPDIR": f"{top}/tmp", "PATH": computer.pretend(home)})
try:
    time.sleep(1.5)
    rows = []
    for name in sys.argv[1:] or TASKS:
        print(f"\n== {name}", flush=True)
        rows.append(run(name))
    print("\nrequests:", requests())
    for r in rows: print(f"{r['task']:9} wanted {'yes' if r['wanted'] else 'no ':3} helpers {r['helpers']}  requests {r['requests']:3}  {r['seconds']:4} s  {r['tokens']:8} tokens  ${r['dollars']}")
finally:
    if daemon.poll() is not None: print(f"Vitals had ended by itself, with status {daemon.returncode}")
    daemon.terminate()
    daemon.wait(15)
    # The second is where Claude Code keeps what commands in the background printed.
    for folder in conversations() + conversations(f"/private/tmp/claude-{os.getuid()}"): shutil.rmtree(folder)
    shutil.rmtree(top)
