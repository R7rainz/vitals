"""Runs the real ./vitals with the built-in test engine and checks it from outside, over HTTP.
No network and no AI account needed. Usage: ./build.sh && python3 tests/daemon_test.py"""
import fcntl, hashlib, hmac, http.client, http.server, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time, unittest, urllib.error, urllib.parse, urllib.request, warnings

import computer

warnings.simplefilter("ignore", ResourceWarning)  # error replies are left to the garbage collector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("VITALS_TEST_PORT", 7801))  # set it when several people test at once
URL = f"http://127.0.0.1:{PORT}"
LOGIN = "https://claude.ai/oauth/authorize?code=true&state=s1"


def running(pattern, below=None):
    """Process ids whose command matches. With `below`, only among the descendants of that process: other people may be
    running these tests on the same machine."""
    rows = [line.split(None, 2) for line in subprocess.check_output(["ps", "-axo", "pid=,ppid=,command="], text=True).splitlines()]
    family, grew = {str(below)}, True
    while below and grew:
        more = {pid for pid, parent, *_ in rows if parent in family} - family
        family, grew = family | more, bool(more)
    return [pid for pid, _, *cmd in rows if (not below or pid in family) and re.search(pattern, " ".join(cmd))]


def alive(pids):
    return [p for p in pids if subprocess.run(["ps", "-p", p, "-o", "stat="], capture_output=True, text=True).stdout.strip()]


class Daemon(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="vitals-test-")
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        with open(f"{self.home}/vitals.lua", "w") as f:  # no banners during tests
            f.write("vitals.notify.need = false\nvitals.notify.failed = false\nvitals.notify.done = false\n")
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "one", "kind": "test"}, {"id": "last", "kind": "test"}], f)
        self.start()

    def tearDown(self):
        self.proc.kill()
        self.proc.wait()

    shell = ""

    def start(self, umask=-1):
        env = {**os.environ, "VITALS_HOME": self.home, "PATH": computer.pretend(self.home), "JCODE_HOME": f"{self.home}/jcode", "CLAUDE_CONFIG_DIR": f"{self.home}/usual", "SHELL": self.shell}  # never the real chats or programs of whoever runs this
        with open(f"{self.home}/log", "a") as log:
            self.proc = subprocess.Popen([f"{ROOT}/vitals", "serve", "--port", str(PORT)], env=env, stderr=log, umask=umask)
        for _ in range(600):
            try:
                urllib.request.urlopen(URL, timeout=1).read()
                break
            except OSError:
                time.sleep(0.1)
        with open(f"{self.home}/key") as f:
            self.key = f.read()

    def call(self, method, path, body=None, headers=None):
        h = {"Authorization": f"Bearer {self.key}", **(headers or {})}
        data = None if body is None else json.dumps(body).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(URL + path, data, h, method=method), timeout=60) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null")

    def new(self, prompt):
        status, agent = self.call("POST", "/api/agents", {"name": "t", "dir": "/tmp", "prompt": prompt})
        self.assertEqual(status, 200, agent)
        return agent["id"]

    def agent(self, id):
        return next(a for a in self.call("GET", "/api/state")[1]["agents"] if a["id"] == id)

    def until(self, happened, seconds=60):
        """Looks until `happened()` is true, and returns that. It counts looks, not time: a busy computer may need long,
        or hold these tests for minutes. A short `seconds` is a promise of Vitals, such as how fast it stops."""
        for _ in range(int(seconds * 20)):
            if got := happened():
                return got
            time.sleep(0.05)

    def wait(self, id, *states, seconds=60):
        there = lambda: next((a for a in [self.agent(id)] if a["state"] in states), None)
        a = self.until(there, seconds) or self.agent(id)
        self.assertIn(a["state"], states, a["doing"])
        return a

    def kinds(self, id):
        return [e["kind"] for e in self.call("GET", f"/api/agents/{id}/events")[1]]

    def test_only_the_owner_gets_in(self):
        for headers in ({"Authorization": "Bearer wrong"}, {"Origin": "http://evil.example"}, {"Host": "evil.example"}):
            self.assertIn(self.call("GET", "/api/state", headers=headers)[0], (401, 403), headers)
        rights = lambda path: oct(os.stat(path).st_mode & 0o777)
        self.assertEqual(rights(f"{self.home}/key"), "0o600")
        # Whoever makes the data folder first, and also when it was open before, or is the end of a link.
        subprocess.run([f"{ROOT}/vitals", "login"], env={**os.environ, "VITALS_HOME": f"{self.home}/new", "VITALS_CLAUDE": "/usr/bin/false"}, stdin=subprocess.DEVNULL, capture_output=True, umask=0o022)
        self.assertEqual(rights(f"{self.home}/new"), "0o700")
        os.symlink(self.home, f"{self.home}-link")
        for home in (self.home, f"{self.home}-link"):
            os.chmod(self.home, 0o755)
            self.tearDown()
            self.home = home
            self.start()
            self.assertEqual(rights(self.home), "0o700", home)

    def test_a_turn_finishes_and_is_counted(self):
        a = self.wait(self.new("step step"), "idle")
        self.assertEqual((a["steps"], a["tokens_in"], a["turns"]), (2, 10, 1))

    def test_next_account_takes_over(self):
        id = self.new("limit step")
        self.assertEqual(self.wait(id, "idle")["account"], "last")
        self.assertIn("account", self.kinds(id))

    def test_accounts_are_managed_over_the_api_and_never_show_secrets(self):
        status, all = self.call("POST", "/api/accounts", {"id": "key1", "kind": "api", "label": "Mine", "model": "m", "secret": "sk-hidden"})
        self.assertEqual(status, 200, all)
        self.assertEqual([a["id"] for a in all], ["one", "last", "key1"])
        self.assertNotIn("sk-hidden", json.dumps(all))
        self.assertEqual([a["id"] for a in self.call("POST", "/api/accounts/order", ["last", "key1", "one"])[1]], ["last", "key1", "one"])
        self.assertEqual(self.wait(self.new("step"), "idle")["account"], "last")
        self.assertEqual(len(self.call("DELETE", "/api/accounts/key1")[1]), 2)
        self.assertEqual(self.call("POST", "/api/accounts", {"id": "../x", "kind": "api"})[0], 422)

    def logins(self):
        """A Claude Code whose logins are files: what is in `<folder>/who` is logged in there. `auth login` takes the next line of `next`."""
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write(f"""#!/bin/sh
d="${{CLAUDE_CONFIG_DIR:-{self.home}/usual}}"
mkdir -p "$d"
case "$1 $2" in
"auth login") echo "Open this address"; printf '\\033]8;;{LOGIN}\\007{LOGIN}\\033]8;;\\007\\nPaste code here if prompted > '
if [ -e {self.home}/browser ]; then while [ ! -s {self.home}/browser ]; do sleep 0.1; done; else read answer; fi
if [ "$answer" = wrong ]; then echo "Couldn't log in: That code wasn't accepted."; exit 1; fi
echo "typed $answer"; if [ -s {self.home}/next ]; then head -1 {self.home}/next > "$d/who"; sed -i.old 1d {self.home}/next; fi;;
"auth status") if [ -s "$d/who" ]; then echo "{{\\"loggedIn\\":true,\\"email\\":\\"$(cat "$d/who")\\",\\"orgId\\":\\"o\\"}}"; else echo '{{"loggedIn":false}}'; exit 1; fi;;
esac
""")
        os.chmod(fake, 0o755)
        return fake

    def vitals(self, *words, fake="", typed=""):
        p = subprocess.run([f"{ROOT}/vitals", *words], env={**os.environ, "VITALS_HOME": self.home, "VITALS_CLAUDE": fake}, input=typed, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def test_chats_run_from_the_command_line(self):
        port = ("--port", str(PORT))
        run = lambda *words: subprocess.run([f"{ROOT}/vitals", *words, *port], env={**os.environ, "VITALS_HOME": self.home}, cwd="/tmp", capture_output=True, text=True, timeout=60)
        done = run("run", "step say")
        self.assertEqual((done.returncode, done.stdout), (0, "Test answer from one\n"), done.stderr)
        asks = run("-p", "ask")
        self.assertEqual((asks.returncode, asks.stdout), (3, "Which colour do you want?\n"), asks.stderr)
        self.assertEqual(run("run", "step crash").returncode, 1)
        listed = run("list").stdout
        self.assertEqual(len(listed.splitlines()), 3, listed)
        self.assertRegex(listed.splitlines()[0], r"^ask .*Which colour do you want\?$")  # who asks is on top

        used = run("usage").stdout
        self.assertRegex(used, r"(?m)^Limits\n  one +works$")
        self.assertRegex(used, r"(?m)^  everything +\d+ +\d+$")
        self.assertIn("step say", used)

        slow = self.new("slow slow slow step")
        self.wait(slow, "working")
        self.assertIn("no chat called", run("stop", "nothing").stderr)
        self.assertIn("is not working", run("stop", "ask").stderr)
        self.assertEqual(run("stop", slow).returncode, 0)
        self.wait(slow, "stopped")
        slip = run("lst")
        self.assertEqual((slip.returncode, "Did you mean vitals list?" in slip.stderr), (2, True), slip.stderr)
        self.assertIn("vitals continue", run("help").stdout)

    def test_logins_are_added_repaired_and_never_doubled(self):
        fake = self.logins()
        ids = lambda: [a["id"] for a in self.call("GET", "/api/accounts")[1]]
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "main", "kind": "claude"}, {"id": "key1", "kind": "api", "model": "m"}], f)
        os.mkdir(f"{self.home}/usual")
        for name, text in (("usual/who", "one@example.com"), ("next", "two@example.com\none@example.com\n")):
            with open(f"{self.home}/{name}", "w") as f:
                f.write(text)
        status, text = self.vitals("login", "work", "--port", str(PORT), fake=fake, typed="hello\n")
        self.assertEqual((status, ids()), (0, ["main", "key1", "work"]), text)
        self.assertIn("typed hello", text)  # it had the terminal
        self.assertEqual(oct(os.stat(f"{self.home}/logins/work").st_mode & 0o777), "0o700")
        work = self.call("GET", "/api/accounts")[1][2]
        self.assertEqual((work["config_dir"], work["state"]), (f"{self.home}/logins/work", "ready"))

        status, text = self.vitals("login", "--port", str(PORT), fake=fake, typed="\n")
        self.assertEqual((status, ids()), (1, ["main", "key1", "work"]))
        self.assertIn("the same login as main", text)
        for words, why in ((("login", "work/../x"), "a to z"), (("login", "key1"), "API key"), (("login", "third"), "not logged in")):
            status, text = self.vitals(*words, "--port", str(PORT), fake=fake, typed="\n")
            self.assertEqual((status, why in text, ids()), (1, True, ["main", "key1", "work"]), text)

        # One that lost its login is repaired by the same command, also while no Vitals runs.
        self.proc.terminate(), self.proc.wait(20)
        with open(f"{self.home}/health.json", "w") as f:
            json.dump([{"id": "work", "down": "login", "until": 0, "used": 0.0, "resets": 0}, {"id": "main", "windows": [
                {"name": "five_hour", "used": 0.34, "resets": int(time.time()) + 90 * 86400}, {"name": "seven_day", "used": 0.5, "resets": 5},
                {"name": "x1", "used": 1.0, "resets": int(time.time()) + 90 * 86400, "scoped": True, "models": ["claude-opus-5-6"]},
                {"name": "x2", "used": 1.0, "resets": int(time.time()) + 90 * 86400, "scoped": True}]}], f)
        self.assertRegex(self.vitals("accounts")[1], r"^1\. main: works, 5 hours 34% until \d+ ... ..:.., claude-opus-5-6 100% until \d+ ... ..:..\n2\. key1: works\n3\. work: needs a login: vitals login work\n$")
        with open(f"{self.home}/next", "w") as f:
            f.write("two@example.com\n")
        self.assertEqual(self.vitals("login", "work", "--port", str(PORT), fake=fake, typed="\n")[0], 0)
        self.assertTrue(self.vitals("accounts")[1].endswith("\n3. work: works\n"))
        self.start()
        self.assertEqual(ids(), ["main", "key1", "work"])

    def test_a_login_can_be_done_from_the_app(self):
        fake = self.logins()
        ids = lambda: [a["id"] for a in self.call("GET", "/api/accounts")[1]]
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "main", "kind": "claude", "config_dir": f"{self.home}/usual"}, {"id": "key1", "kind": "api", "model": "m"}], f)
        os.mkdir(f"{self.home}/usual")
        for name, text in (("usual/who", "one@example.com"), ("next", "two@example.com\none@example.com\none@example.com\n")):
            with open(f"{self.home}/{name}", "w") as f:
                f.write(text)
        self.again(fake)
        heard, state = [], lambda id: self.call("GET", f"/api/accounts/{id}/login")[1].get("state")
        stream = urllib.request.urlopen(urllib.request.Request(URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}))
        threading.Thread(target=lambda: heard.extend(iter(stream.readline, b"")), daemon=True).start()

        # A new one, with a code.
        status, view = self.call("POST", "/api/accounts/login", {})
        self.assertEqual((status, view["id"], view["is_new"], view["link"]), (200, "claude-2", True, ""))
        self.assertTrue(self.until(lambda: state("claude-2") == "waiting"))
        self.assertEqual(self.call("GET", "/api/accounts/claude-2/login")[1]["link"], LOGIN)
        self.assertEqual(self.call("GET", "/api/accounts/main/login")[0], 404)
        for bad in ("", "two words", "a\nb", "x" * 2000):
            self.assertEqual(self.call("POST", "/api/accounts/claude-2/login/code", {"code": bad})[0], 422, bad)
        self.assertEqual(self.call("POST", "/api/accounts/claude-2/login/code", {"code": "good-secret"})[0], 200)
        self.assertTrue(self.until(lambda: state("claude-2") == "works"), self.call("GET", "/api/accounts/claude-2/login"))
        self.assertEqual(ids(), ["main", "key1", "claude-2"])
        self.assertEqual(self.call("POST", "/api/accounts/claude-2/login/code", {"code": "late"})[0], 409)

        # The same login as another account, then a wrong code. Neither changes anything.
        for code, why in (("fine", "the same login as main"), ("wrong", "wasn't accepted")):
            self.call("POST", "/api/accounts/third/login", {})
            self.assertTrue(self.until(lambda: state("third") == "waiting"))
            self.call("POST", "/api/accounts/third/login/code", {"code": code})
            self.assertTrue(self.until(lambda: state("third") == "failed"))
            self.assertIn(why, self.call("GET", "/api/accounts/third/login")[1]["text"])
            self.assertEqual(ids(), ["main", "key1", "claude-2"])

        # One that lost its login, finished in the browser alone.
        self.put("health.json", json.dumps([{"id": "main", "down": "login"}]))
        self.put("browser", "")
        open(f"{self.home}/browser", "w").close()
        self.call("POST", "/api/accounts/main/login", {})
        self.assertTrue(self.until(lambda: state("main") == "waiting"))
        self.assertEqual(self.call("GET", "/api/accounts")[1][0]["state"], "login")
        self.put("browser", "done")
        self.assertTrue(self.until(lambda: state("main") == "works"))
        self.assertEqual(self.call("GET", "/api/accounts")[1][0]["state"], "ready")

        # Given up. Nothing of it runs on.
        os.remove(f"{self.home}/browser")
        self.call("POST", "/api/accounts/main/login", {})
        self.assertTrue(self.until(lambda: state("main") == "waiting"))
        self.assertTrue(running("fake-claude auth login", self.proc.pid))
        self.call("DELETE", "/api/accounts/main/login")
        self.assertTrue(self.until(lambda: state("main") == "ended", 10))
        self.assertEqual(running("fake-claude auth login", self.proc.pid), [])
        self.assertEqual(self.call("POST", "/api/accounts/key1/login", {})[0], 422)
        self.assertEqual(self.call("POST", "/api/accounts/A.b/login", {})[0], 422)

        # The link and the code are nowhere but in the answers.
        said = b"".join(heard).decode()
        self.assertIn("event: login", said)
        for folder, _, files in os.walk(self.home):
            for name in files:
                if name != "fake-claude":
                    with open(f"{folder}/{name}", errors="replace") as f:
                        said += f.read()
        for secret in ("oauth/authorize", "good-secret"):
            self.assertNotIn(secret, said)

    def test_a_used_up_account_is_skipped_by_the_next_turn(self):
        self.wait(self.new("limit"), "idle")
        self.assertEqual(self.call("GET", "/api/accounts")[1][0]["state"], "limit")
        self.assertNotIn("account", self.kinds(self.wait(self.new("limit"), "idle")["id"]))

    def test_a_crashed_runner_hurts_only_its_own_turn(self):
        bad, good = self.new("step crash"), self.new("slow step")
        self.assertIn("unexpectedly", self.wait(bad, "failed")["doing"])
        self.wait(good, "idle")
        self.assertEqual(self.call("POST", f"/api/agents/{bad}/prompt", {"text": "step"})[0], 200)
        self.wait(bad, "idle")

    def writer(self, repo):
        """Scripts for an engine that writes without end. The second one's writer has a group of its own and soon no parent,
        as when Claude Code is gone and its command is not: only what was noted while it had one can find it."""
        with open(f"{repo}/write.sh", "w") as f:
            f.write("echo $$ >> pids\nwhile :; do echo $$ >> beat; sleep 0.1; done\n")
        return "sh exec sh write.sh", "sh (perl -e 'setpgrp(0,0); exec \"sh\",\"write.sh\"' & sleep 2); touch alone; sleep 60"

    def writers(self, repo):
        with open(f"{repo}/pids") as f:
            return f.read().split()

    def kill_runner(self, repo, script, count):
        """Once the writer runs, and without a parent if it is to be that way."""
        self.until(lambda: os.path.exists(f"{repo}/pids") and len(self.writers(repo)) == count)
        self.until(lambda: os.path.exists(f"{repo}/alone")) if "alone" in script else time.sleep(1)
        self.assertEqual(alive(self.writers(repo)), self.writers(repo)[-1:])
        for pid in running("vitals runner", self.proc.pid):
            os.kill(int(pid), signal.SIGKILL)

    def test_an_engine_does_not_outlive_its_killed_runner(self):
        for which in (0, 1):
            repo, _ = self.project()
            script = self.writer(repo)[which]
            with self.subTest(script):
                id = self.in_project(repo, script)
                self.kill_runner(repo, script, 1)
                self.assertIn("unexpectedly", self.wait(id, "failed")["doing"])
                self.assertEqual(alive(self.writers(repo)), [])
                self.assertLessEqual(os.stat(f"{repo}/beat").st_mtime * 1000, self.events(id, "error")[-1]["ts"], "it still wrote after the failure was shown")
                self.assertEqual(os.listdir(f"{self.home}/running"), [])
                self.call("POST", f"/api/agents/{id}/prompt", {"text": script})
                self.until(lambda: len(self.writers(repo)) == 2)
                self.assertEqual(alive(self.writers(repo)), self.writers(repo)[1:])
                self.call("POST", f"/api/agents/{id}/stop")
                self.wait(id, "stopped")
                self.assertEqual(alive(self.writers(repo)), [])

    def test_an_engine_does_not_outlive_its_runner_and_vitals(self):
        for which in (0, 1):
            repo, _ = self.project()
            script = self.writer(repo)[which]
            with self.subTest(script):
                id = self.in_project(repo, script)
                self.until(lambda: os.path.exists(f"{repo}/beat"))
                self.until(lambda: self.noted(id, self.writers(repo)[0]))
                self.until(lambda: os.path.exists(f"{repo}/alone")) if which else None
                self.proc.send_signal(signal.SIGSTOP)  # so that it cannot end anything itself
                self.kill_runner(repo, script, 1)
                self.proc.kill(), self.proc.wait()
                self.assertEqual(alive(self.writers(repo)), self.writers(repo))
                self.start()
                self.assertTrue(self.agent(id)["cut_off"])
                self.assertEqual(alive(self.writers(repo)), [])
                self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": script})[0], 200)
                self.until(lambda: len(self.writers(repo)) == 2)
                self.assertEqual(alive(self.writers(repo)), self.writers(repo)[1:])
                self.call("POST", f"/api/agents/{id}/stop")
                self.wait(id, "stopped")

    def noted(self, id, pid):
        try:
            with open(f"{self.home}/running/{id}.json") as f:
                return int(pid) in [s["pid"] for s in json.load(f)["seen"]]
        except OSError:
            return False

    def test_a_process_with_a_number_of_an_old_turn_is_left_alone(self):
        self.wait(self.new("step"), "idle")
        self.proc.kill(), self.proc.wait()
        stranger = subprocess.Popen(["sleep", "60"], start_new_session=True)
        os.makedirs(f"{self.home}/running", exist_ok=True)
        with open(f"{self.home}/running/a0.json", "w") as f:
            json.dump({"agent": "a0", "dir": "/tmp", "seen": [{"pid": stranger.pid, "start": "Fri Dec 25 13:20:45 2020"}, {"pid": 1, "start": ""}]}, f)
        self.start()
        self.assertIsNone(stranger.poll())
        self.assertEqual(os.listdir(f"{self.home}/running"), [])
        stranger.kill(), stranger.wait()

    def test_stop_ends_everything_the_turn_started(self):
        id = self.new("spawn")
        self.until(lambda: len(running("sleep 6[12]", self.proc.pid)) == 3)
        started = running("sleep 6[12]", self.proc.pid)
        self.assertEqual(len(started), 3)  # the shell and both sleeps
        started += running("vitals runner", self.proc.pid)
        self.call("POST", f"/api/agents/{id}/stop")
        self.wait(id, "stopped", seconds=3)
        self.assertEqual(alive(started), [])

    def test_stop_sends_the_message_that_waited_for_a_stuck_turn(self):
        id = self.new("spawn")
        self.until(lambda: len(running("sleep 6[12]", self.proc.pid)) == 3)
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step instead"})
        self.assertEqual([e["text"] for e in self.events(id, "user")], ["spawn"])
        self.call("POST", f"/api/agents/{id}/stop")
        self.wait(id, "idle", seconds=5)
        self.assertEqual([e["text"] for e in self.events(id, "user")], ["spawn", "step instead"])

    def test_runners_end_when_the_daemon_is_gone(self):
        self.wait(self.new("slow step slow step slow step slow step"), "working")
        started = running("vitals runner", self.proc.pid)
        self.assertTrue(started)
        self.proc.kill()
        self.proc.wait()
        self.until(lambda: not alive(started), seconds=6)
        self.assertEqual(alive(started), [])

    def test_a_lead_is_woken_once_when_all_its_helpers_are_done(self):
        lead = self.new("step")
        self.wait(lead, "idle")
        for prompt in ("step", "slow step", "fail"):
            self.assertEqual(self.call("POST", "/api/agents", {
                "name": prompt, "dir": "/tmp", "prompt": prompt, "parent": lead})[0], 200)
        self.until(lambda: self.agent(lead)["turns"] == 2)
        self.wait(lead, "idle", "failed")
        time.sleep(0.5)
        self.assertEqual(self.agent(lead)["turns"], 2)
        report = [e for e in self.call("GET", f"/api/agents/{lead}/events")[1] if e.get("why") == "helpers"]
        self.assertEqual(len(report), 1)
        for part in ("Test answer", "failed: The test asked for a failure", "slow step"):
            self.assertIn(part, report[0]["text"])

    def test_a_quick_helper_does_not_wait_for_a_slow_one_of_another_turn(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        slow = self.helper(lead, "slow slow slow slow slow slow")
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "step"})
        self.until(lambda: self.agent(lead)["turns"] == 2)
        quick = self.helper(lead, "step")
        self.until(lambda: self.agent(lead)["turns"] == 3)
        self.assertEqual(self.agent(slow)["state"], "working")
        self.until(lambda: self.agent(lead)["turns"] == 4)
        self.wait(lead, "idle")
        first, second = [e["text"] for e in self.events(lead, "user") if e["why"] == "helpers"]
        self.assertTrue(quick in first and slow not in first and "Not done yet, and you are woken again for it: slow." in first, first)
        self.assertTrue(slow in second and quick not in second and "Not done yet" not in second, second)

    def test_a_lead_hears_of_the_good_helper_when_the_other_is_deleted(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        helper = lambda prompt: self.call("POST", "/api/agents", {"name": prompt, "dir": "/tmp", "prompt": prompt, "parent": lead})[1]["id"]
        asking, good = helper("ask"), helper("step")
        self.wait(asking, "needs_you"), self.wait(good, "idle")
        self.assertEqual(self.agent(lead)["turns"], 1)
        self.assertEqual(self.call("DELETE", f"/api/agents/{asking}"), (200, {}))
        self.until(lambda: self.agent(lead)["turns"] == 2)
        self.assertIn(good, self.events(lead, "user")[1]["text"])

    def test_a_cut_off_lead_still_hears_of_helpers_that_finished_meanwhile(self):
        lead = self.wait(self.new("slow slow slow slow slow slow"), "working")["id"]
        helper = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "slow slow slow slow", "parent": lead})[1]["id"]
        self.wait(helper, "working")
        self.proc.kill(), self.proc.wait(), self.start()
        self.call("POST", f"/api/agents/{helper}/continue")
        self.wait(helper, "idle")
        self.assertEqual(self.agent(lead)["turns"], 1)
        self.call("POST", f"/api/agents/{lead}/continue")
        self.until(lambda: self.agent(lead)["turns"] == 3)
        self.assertIn(helper, self.events(lead, "user")[-1]["text"])

    def helper(self, lead, prompt, **more):
        status, a = self.call("POST", "/api/agents", {"name": prompt.split()[0], "dir": "/tmp", "prompt": prompt, "parent": lead, **more})
        self.assertEqual(status, 200, a)
        return a["id"]

    def test_a_helper_waits_for_others_and_gets_their_results(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        one, two = self.helper(lead, "slow step"), self.helper(lead, "step step")
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other, ignore_errors=True)
        last = self.helper(lead, "edit", after=[one, two], dir=other)
        chained = self.helper(lead, "step", after=[last])
        a = self.agent(last)
        self.assertEqual((a["state"], a["doing"], a["after"], a["turns"]), ("queued", "Waits for slow and step", [one, two], 0))
        self.assertEqual(self.call("POST", f"/api/agents/{last}/prompt", {"text": "step"})[0], 409)
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2))
        self.wait(lead, "idle")
        text = self.events(last, "user")[0]["text"]
        for part in (f"## slow ({one}): finished\nTest answer from one", f"## step ({two}): finished", "## Your task\nedit"):
            self.assertIn(part, text)
        self.assertEqual((self.agent(last)["after"], self.agent(last)["state"], self.agent(chained)["state"]), ([], "idle", "idle"))
        time.sleep(0.5)
        self.assertEqual(self.agent(lead)["turns"], 2)  # woken once, with all four
        for id in (one, two, last, chained):
            self.assertIn(id, self.events(lead, "user")[1]["text"])
        for wrong in ({"after": [lead]}, {"after": ["nobody"]}, {"after": [one], "parent": ""}, {"after": [one], "prompt": ""}):
            self.assertEqual(self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "step", "parent": lead, **wrong})[0], 422, wrong)
        self.assertEqual(len(self.call("GET", "/api/state")[1]["agents"]), 5)

    def test_a_helper_whose_wait_cannot_end_wakes_the_lead(self):
        for end in ("fail", "stop", "delete"):
            lead = self.wait(self.new("step"), "idle")["id"]
            first = self.helper(lead, "slow fail" if end == "fail" else "ask" if end == "delete" else "slow slow slow slow slow slow")
            waits = self.helper(lead, "step", after=[first])
            after_that = self.helper(lead, "step", after=[waits])
            if end == "stop":
                self.wait(first, "working")
                self.call("POST", f"/api/agents/{first}/stop")
            if end == "delete":
                self.wait(first, "needs_you")
                self.assertEqual(self.agent(waits)["state"], "queued")  # an answer could still come
                self.call("DELETE", f"/api/agents/{first}")
            self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2), end)
            why = {"fail": "slow failed", "stop": "slow was stopped", "delete": "a helper it waited for was deleted"}[end]
            self.assertEqual((self.agent(waits)["state"], self.agent(waits)["doing"], self.agent(waits)["steps"]), ("stopped", f"Did not start, because {why}", 0))
            self.assertEqual(self.agent(after_that)["doing"], "Did not start, because step was stopped")
            for id in (waits, after_that):
                self.assertIn(id, self.events(lead, "user")[1]["text"])

    def test_a_waiting_helper_survives_a_crash(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        first = self.helper(lead, "slow slow slow slow")
        waits, called_off = self.helper(lead, "step", after=[first]), self.helper(lead, "step", after=[first])
        self.wait(first, "working")
        self.proc.kill(), self.proc.wait(), self.start()
        a = self.agent(waits)
        self.assertEqual((a["state"], a["after"], a["cut_off"], self.agent(first)["cut_off"]), ("queued", [first], False, True))
        self.call("POST", f"/api/agents/{called_off}/stop")
        self.assertEqual(self.agent(called_off)["state"], "stopped")
        self.assertEqual(self.agent(lead)["turns"], 1)
        self.call("POST", "/api/continue")
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2))
        self.assertEqual((self.agent(waits)["state"], self.agent(waits)["steps"]), ("idle", 1))
        self.assertIn("Stopped before it started", self.agent(called_off)["doing"])
        self.assertIn(called_off, self.events(lead, "user")[1]["text"])

    def test_a_helper_that_waits_does_not_start_for_a_deleted_lead(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        first = self.helper(lead, "slow slow")
        waits = self.helper(lead, "step", after=[first])
        self.assertEqual(self.call("DELETE", f"/api/agents/{lead}")[0], 200)
        self.assertEqual((self.agent(waits)["state"], self.agent(waits)["doing"]), ("stopped", "Did not start, because its lead was deleted"))
        self.wait(first, "idle")
        time.sleep(0.5)
        self.assertEqual((self.agent(waits)["state"], self.agent(waits)["steps"]), ("stopped", 0))

    def test_a_lead_stops_a_helper_and_is_not_woken_for_it(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        ok, text = self.tool(lead, "start_helper", {"name": "Long", "task": "slow slow slow slow slow slow slow slow"})
        id = re.search(r"a[0-9a-f]{12}", text)[0]
        self.wait(id, "working")
        ok, text = self.tool(lead, "start_helper", {"name": "Then", "task": "step", "after": [id]})
        self.assertIn("starts when those have finished", text)
        stranger = self.new("slow slow slow")
        self.assertFalse(self.tool(lead, "stop_helper", {"id": stranger})[0])
        then = re.search(r"a[0-9a-f]{12}", text)[0]
        self.assertTrue(self.tool(lead, "stop_helper", {"id": then})[0])
        self.assertTrue(self.tool(lead, "stop_helper", {"id": id})[0])
        self.wait(id, "stopped", seconds=5), self.wait(then, "stopped")
        time.sleep(0.5)
        self.assertEqual(self.agent(lead)["turns"], 1)

    def test_stopping_a_lead_stops_its_helpers_and_it_stays_stopped(self):
        for lead_prompt, state in (("step", "idle"), ("slow slow slow slow slow slow", "working")):
            lead = self.new(lead_prompt)
            self.wait(lead, state)
            helper = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "slow slow slow slow", "parent": lead})[1]["id"]
            self.wait(helper, "working")
            self.call("POST", f"/api/agents/{lead}/stop")
            self.wait(helper, "stopped", seconds=4)
            self.wait(lead, "stopped", seconds=4)
            time.sleep(1)
            self.assertEqual((self.agent(lead)["state"], self.agent(lead)["turns"]), ("stopped", 1))

    def test_agents_cannot_keep_each_other_going_forever(self):
        id, other = self.new("step"), self.new("step")
        self.wait(id, "idle")
        for n in range(25):
            self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": "step", "from": other})[0], 200)
            self.wait(id, "idle")
        self.assertEqual(self.call("POST", f"/api/agents/{id}/prompt", {"text": "step", "from": other})[0], 409)
        self.assertIn("25 turns", self.wait(id, "needs_you")["doing"])
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.assertEqual(self.wait(id, "idle")["unattended"], 0)

    def test_a_word_to_the_lead_counts_for_its_helpers(self):
        with open(f"{self.home}/vitals.lua", "a") as f: f.write("\nvitals.alone = 5\n")
        lead, other = self.new("step"), self.new("step")
        self.wait(lead, "idle")
        helper = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "step", "parent": lead})[1]["id"]
        below = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "step", "parent": helper})[1]["id"]
        say = lambda to, who: self.call("POST", f"/api/agents/{to}/prompt", {"text": "step", "from": who})[0]
        for id, boss in ((helper, lead), (below, helper)):
            self.wait(id, "idle")
            while self.agent(id)["unattended"] < 5:
                self.assertEqual(say(id, boss), 200)
                self.wait(id, "idle")
            # The lead was asked before this one began, so that word is not about it.
            self.assertEqual(say(id, boss), 409)
            self.assertIn("5 turns", self.wait(id, "needs_you")["doing"])
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "step"})
        self.wait(lead, "idle")
        # Only its own lead may wake one that waits for the person.
        self.assertEqual(say(helper, other), 409)
        for id, boss in ((below, helper), (helper, lead)):
            self.assertEqual(say(id, boss), 200)
            self.wait(id, "idle")
            # What it did is reported to its lead, which may count as another turn there.
            self.until(lambda: self.agent(id)["reported"] == self.agent(id)["turns"])
            self.assertLess(self.wait(id, "idle")["unattended"], 5)
        # That word counts once.
        while self.agent(helper)["unattended"] < 5:
            self.assertEqual(say(helper, lead), 200)
            self.wait(helper, "idle")
        self.assertEqual(say(helper, lead), 409)
        # More turns count at once, also for one that waits already.
        with open(f"{self.home}/vitals.lua", "a") as f: f.write("\nvitals.alone = 50\n")
        self.assertEqual(say(helper, lead), 200)
        self.assertGreater(self.wait(helper, "idle")["unattended"], 5)
        # That it counted anew was no act of the person in that chat, so its lead may still close it.
        self.assertEqual(self.call("POST", f"/api/agents/{helper}/close?by={lead}")[0], 200)

    def test_a_lead_hears_from_a_helper_after_the_person_answered_it(self):
        lead = self.new("step")
        self.wait(lead, "idle")
        helper = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "slow slow", "parent": lead})[1]["id"]
        self.wait(helper, "working")
        self.call("POST", f"/api/agents/{helper}/need", {"text": "Which one?"})
        time.sleep(3)
        self.assertEqual((self.agent(helper)["state"], self.agent(lead)["turns"]), ("needs_you", 1))
        self.call("POST", f"/api/agents/{helper}/prompt", {"text": "step"})
        self.until(lambda: self.agent(lead)["turns"] == 2)
        self.assertEqual(self.agent(lead)["turns"], 2)

    def test_an_early_answer_counts_once_and_stop_works_while_asking(self):
        id = self.new("slow slow slow slow slow slow slow slow")
        self.wait(id, "working")
        self.call("POST", f"/api/agents/{id}/need", {"text": "Which one?"})
        self.assertEqual(self.call("DELETE", f"/api/agents/{id}")[0], 409)
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "slow slow slow slow slow"})
        self.assertEqual(self.agent(id)["turns"], 1)
        self.until(lambda: self.agent(id)["turns"] == 2)
        self.wait(id, "working")
        self.assertEqual(self.agent(id)["turns"], 2)
        self.call("POST", f"/api/agents/{id}/need", {"text": "And now?"})
        self.call("POST", f"/api/agents/{id}/stop")
        self.wait(id, "stopped", seconds=3)

    def test_an_agent_with_its_own_copy_works_on_a_branch(self):
        repo = tempfile.mkdtemp(prefix="vitals-repo-")
        self.addCleanup(shutil.rmtree, repo, ignore_errors=True)
        git = ["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t"]
        os.mkdir(f"{repo}/sub")
        open(f"{repo}/sub/f", "w").close()
        for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "one"]):
            subprocess.run(git + args, check=True)
        id = self.call("POST", "/api/agents", {"name": "c", "dir": f"{repo}/sub", "prompt": "step", "own_copy": True})[1]["id"]
        a = self.wait(id, "idle")
        self.assertEqual(a["branch"], f"vitals/{id}")
        self.assertTrue(a["dir"].endswith(f"/worktrees/{id}/sub/") and os.path.exists(a["dir"] + "f"), a["dir"])
        self.assertEqual(self.call("DELETE", f"/api/agents/{id}"), (200, {}))
        self.assertFalse(os.path.exists(a["dir"]))
        self.assertIn(f"vitals/{id}", subprocess.check_output(git + ["branch"], text=True))
        plain = self.call("POST", "/api/agents", {"dir": self.home, "prompt": "step", "own_copy": True})[1]["id"]
        self.assertIn("not in a Git repository", self.wait(plain, "failed")["doing"])

    def test_a_copy_vitals_did_not_get_to_write_down_is_used(self):
        """Killed after Git made it. Three ways: complete, half filled, and only the branch."""
        repo, git = self.project()
        for state in ("complete", "half", "branch"):
            id = self.call("POST", "/api/agents", {"name": state, "dir": repo, "own_copy": True})[1]["id"]
            copy = f"{self.home}/worktrees/{id}"
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            if state == "branch":
                git("branch", f"vitals/{id}")
            else:
                git("worktree", "add", "-q", "-b", f"vitals/{id}", copy)
            if state == "complete":
                with open(f"{copy}/only-here", "w") as f:
                    f.write("kept")
            if state == "half":
                with open(f"{repo}/.git/worktrees/{id}/locked", "w") as f:
                    f.write("initializing")
                for name in os.listdir(copy):
                    if name != ".git":
                        os.unlink(f"{copy}/{name}")
            self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
            a = self.wait(id, "idle", "failed")
            self.assertEqual((a["state"], a["branch"], os.path.realpath(a["dir"])), ("idle", f"vitals/{id}", os.path.realpath(copy)), a["doing"])
            self.assertEqual(set(os.listdir(copy)) - {".git", "only-here"}, {".gitignore", "staged", "work.txt"})
            self.assertEqual(os.path.exists(f"{copy}/only-here"), state == "complete")
        id = self.call("POST", "/api/agents", {"dir": repo, "own_copy": True})[1]["id"]
        git("branch", f"vitals/{id}")
        os.makedirs(f"{self.home}/worktrees/{id}")
        with open(f"{self.home}/worktrees/{id}/mine", "w") as f:
            f.write("not a copy")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.assertIn("already exists", self.wait(id, "failed")["doing"])
        self.assertTrue(os.path.exists(f"{self.home}/worktrees/{id}/mine"))

    def project(self):
        """A Git project with one commit, a staged change, an ignored file and an untracked one."""
        repo = os.path.realpath(tempfile.mkdtemp(prefix="vitals-repo-"))
        self.addCleanup(shutil.rmtree, repo, ignore_errors=True)
        git = lambda *args: subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                                           check=True, capture_output=True, text=True).stdout
        for name, text in {"work.txt": "one\n", ".gitignore": "secret\n", "secret": "s", "staged": "a\n"}.items():
            with open(f"{repo}/{name}", "w") as f:
                f.write(text)
        git("init", "-q"), git("add", "."), git("commit", "-qm", "one")
        with open(f"{repo}/staged", "a") as f:
            f.write("b\n")
        git("add", "staged")
        with open(f"{repo}/new file", "wb") as f:
            f.write(b"\0\1untracked")
        return repo, git

    def in_project(self, repo, prompt, **more):
        status, a = self.call("POST", "/api/agents", {"name": "p", "dir": repo, "prompt": prompt, **more})
        self.assertEqual(status, 200, a)
        return a["id"]

    def events(self, id, kind):
        return [e for e in self.call("GET", f"/api/agents/{id}/events")[1] if e["kind"] == kind]

    def read(self, path):
        with open(path) as f:
            return f.read()

    def test_a_turn_can_be_undone_and_the_undo_too(self):
        repo, git = self.project()
        before = git("status", "--porcelain"), git("diff", "--cached"), git("rev-parse", "HEAD")
        refs = git("for-each-ref")
        id = self.in_project(repo, "edit")
        self.assertEqual(self.wait(id, "idle")["proof"], "no_check")
        self.assertEqual(self.read(f"{repo}/work.txt"), "one\nline\n")
        change = self.events(id, "changed")[0]
        self.assertEqual((change["text"], change["detail"]), ("1 file changed", "M\twork.txt"))
        # A later edit of another file must survive the undo.
        with open(f"{repo}/later", "w") as f:
            f.write("kept")
        self.assertEqual(self.call("POST", f"/api/agents/{id}/undo", {"seq": change["seq"]})[0], 200)
        self.assertIn("Undone", self.wait(id, "idle")["doing"])
        self.assertEqual(self.read(f"{repo}/work.txt"), "one\n")
        self.assertEqual(self.read(f"{repo}/later"), "kept")
        os.remove(f"{repo}/later")
        self.assertEqual((git("status", "--porcelain"), git("diff", "--cached"), git("rev-parse", "HEAD")), before)
        self.call("POST", f"/api/agents/{id}/undo", {"seq": self.events(id, "changed")[1]["seq"]})
        self.wait(id, "idle")
        self.assertEqual(self.read(f"{repo}/work.txt"), "one\nline\n")
        # The same place edited again since: refused, and nothing is touched.
        with open(f"{repo}/work.txt", "w") as f:
            f.write("mine\n")
        self.call("POST", f"/api/agents/{id}/undo", {"seq": change["seq"]})
        self.assertIn("Nothing was undone", self.wait(id, "failed")["doing"])
        self.assertEqual(self.read(f"{repo}/work.txt"), "mine\n")
        self.assertEqual(self.call("DELETE", f"/api/agents/{id}")[0], 200)
        self.assertEqual(git("for-each-ref"), refs)  # the repository itself was never written to

    def tree(self, repo):
        """Every file outside .git with its bytes, mode and link target, and the exact state of the person's repository."""
        out = {}
        for folder, dirs, files in os.walk(repo):
            dirs[:] = [d for d in dirs if d != ".git"]  # repositories inside a project are left out of save points
            for name in files + [d for d in dirs if os.path.islink(f"{folder}/{d}")]:
                path = f"{folder}/{name}"
                info = os.lstat(path)
                out[path] = os.readlink(path) if os.path.islink(path) else (open(path, "rb").read(), info.st_mode)
        return out

    def undone(self, command, prepare=lambda repo, git: None):
        """The project after a turn that ran `command` was undone, which must be the project before it."""
        repo, git = self.project()
        prepare(repo, git)
        before, state = self.tree(repo), (git("status", "--porcelain"), git("for-each-ref"), git("stash", "list"))
        id = self.in_project(repo, "sh " + command)
        self.assertEqual(self.wait(id, "idle", "failed")["state"], "idle", command)
        change = self.events(id, "changed")
        self.assertEqual(len(change), 1, command)
        after = self.tree(repo)
        self.assertNotEqual(after, before, command)
        self.call("POST", f"/api/agents/{id}/undo", {"seq": change[0]["seq"]})
        a = self.wait(id, "idle", "failed")
        self.assertEqual(a["state"], "idle", (command, a["doing"]))
        self.assertEqual(self.tree(repo), before, command)
        self.assertEqual((git("status", "--porcelain"), git("for-each-ref"), git("stash", "list")), state, command)
        self.call("POST", f"/api/agents/{id}/undo", {"seq": self.events(id, "changed")[1]["seq"]})
        self.assertEqual(self.wait(id, "idle", "failed")["state"], "idle", command)
        self.assertEqual(self.tree(repo), after, command)

    def test_undo_never_loses_what_was_there_before(self):
        def put(path, data, mode="wb"):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, mode) as f:
                f.write(data)

        def nested(repo, git):
            put(f"{repo}/inner/mine.txt", b"never committed")
            subprocess.run(["git", "-C", f"{repo}/inner", "init", "-q"], check=True)

        def notebook(repo, git):
            # A filter that drops lines when Git stores the file, as notebook cleaners do. Installed both ways.
            git("config", "filter.strip.clean", "grep -v output")
            put(f"{repo}/.gitattributes", b"*.nb filter=strip\n")
            put(f"{repo}/.git/info/attributes", b"*.nb2 filter=strip\n")
            for name in ("a.nb", "b.nb2"):
                put(f"{repo}/{name}", b"code\noutput: three hours\n")
            git("add", ".")

        def windows(repo, git):
            put(f"{repo}/.gitattributes", b"* text=auto\n")
            put(f"{repo}/w.bat", b"one\r\ntwo\r\n")
            git("add", "."), git("config", "core.autocrlf", "input")

        def odd(repo, git):
            put(f"{repo}/.gitignore", "secret\n lead*\nü*\n".encode())
            for name in (" lead space", "ünïcode", "new\nline", "quote\"s", "[ab]*", ":(top)x", "-dash"):
                put(f"{repo}/{name}", name.encode())

        def modes(repo, git):
            put(f"{repo}/run.sh", b"#!/bin/sh\n")
            os.chmod(f"{repo}/run.sh", 0o755)
            os.symlink("work.txt", f"{repo}/link"), os.symlink("/nowhere", f"{repo}/broken")

        for command, prepare in (
            ("echo '*.log' > .gitignore", None),                               # `secret` is no longer ignored
            ("git add -f secret; echo x >> work.txt; git reset -q secret", None),
            ("git add -f secret && echo x >> work.txt && git rm -q --cached secret", None),
            ("rm -rf inner/.git; echo x >> work.txt", nested),
            ("echo more >> a.nb; echo more >> b.nb2; rm work.txt", notebook),
            ("printf 'three\\r\\n' >> w.bat", windows),
            ("echo '*.log' > .gitignore; rm -- -dash '[ab]*'; echo x > ':(top)x'", odd),
            ("chmod 644 run.sh; rm link; ln -s staged link; rm broken; mv work.txt moved.txt", modes),
            ("mkdir -p a/b/c && echo x > a/b/c/d && rm -r 'new file'", None),
        ):
            with self.subTest(command):
                self.undone(command, prepare or (lambda repo, git: None))

    def test_undo_waits_for_others_in_the_same_folder(self):
        repo, _ = self.project()
        id = self.in_project(repo, "edit")
        self.wait(id, "idle")
        other = self.in_project(repo, "slow slow")
        self.assertEqual(self.call("POST", f"/api/agents/{id}/undo", {"seq": self.events(id, "changed")[0]["seq"]})[0], 409)
        self.wait(other, "idle")

    def test_failed_work_is_sent_back_until_the_check_passes(self):
        repo, _ = self.project()
        id = self.in_project(repo, "step")
        self.assertEqual(self.wait(id, "idle")["proof"], "")
        # The test engine acts on the word "edit" in the output it gets sent back.
        status, view = self.call("POST", f"/api/agents/{id}/check", {"command": "echo ' edit '; [ $(wc -l < work.txt) -ge 4 ]"})
        self.assertEqual(status, 200, view)
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
        a = self.wait(id, "idle")
        self.assertEqual((a["proof"], a["turns"]), ("proved", 2))
        self.assertEqual([e["ok"] for e in self.events(id, "check")], [False, False, True])
        self.assertEqual(len(self.events(id, "changed")), 1)  # one turn, one undo
        self.call("POST", f"/api/agents/{id}/check", {"command": "echo ' edit '; false"})
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
        self.assertEqual(self.wait(id, "idle")["proof"], "not_proved")
        self.assertEqual(len(self.events(id, "check")), 3 + 4)
        self.call("POST", f"/api/agents/{id}/check", {"command": "false"})  # the agent then changes nothing
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
        self.assertEqual(self.wait(id, "idle")["proof"], "not_proved")
        self.assertEqual(len(self.events(id, "check")), 7 + 2)

    def test_a_review_goes_back_to_the_author(self):
        repo, _ = self.project()
        id = self.in_project(repo, "step")
        self.wait(id, "idle")
        self.assertEqual(self.call("POST", f"/api/agents/{id}/review")[0], 422)
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
        self.wait(id, "idle")
        status, reviewer = self.call("POST", f"/api/agents/{id}/review")
        self.assertEqual((status, reviewer["parent"], reviewer["name"]), (200, id, "Review of p"))
        self.wait(reviewer["id"], "idle")
        command = re.search(r"`(git [^`]+)`", self.events(reviewer["id"], "user")[0]["text"])[1]
        self.assertIn("+line", subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True).stdout)
        self.until(lambda: self.agent(id)["turns"] == 3)
        self.wait(id, "idle")
        self.assertIn("Review of p", self.events(id, "user")[-1]["text"])

    def test_a_kind_gives_its_model_effort_and_copy(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        self.call("POST", f"/api/agents/{lead}", {"model": "opus", "effort": "high"})
        config = lambda line: self.assertEqual(self.call("POST", "/api/config", {"line": line})[0], 200, line)
        config('vitals.agents.tester = { about = "runs the tests", effort = "low", prompt = "Change nothing." }')
        self.assertEqual([k["name"] for k in self.call("GET", "/api/config")[1]["agents"]], ["quick", "reviewer", "tester"])
        start = lambda **more: self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "step", **more})
        seen = lambda a: (a["kind"], a["model"], a["effort"], a["own_copy"])
        self.assertEqual(seen(start(kind="quick", parent=lead)[1]), ("quick", "claude-haiku-5-5", "low", False))
        self.assertEqual(seen(start(kind="tester", parent=lead)[1]), ("tester", "opus", "low", False))  # the rest is as with the lead
        self.assertEqual(seen(start(kind="tester")[1]), ("tester", "", "low", False))
        self.assertEqual(seen(start(kind="quick", model="sonnet", own_copy=True)[1]), ("quick", "sonnet", "low", True))
        self.assertEqual(seen(start(parent=lead)[1]), ("", "", "", False))
        count = len(self.call("GET", "/api/state")[1]["agents"])
        status, a = start(kind="nobody")
        self.assertEqual((status, "quick, reviewer, tester" in a["error"]), (422, True), a)
        self.assertEqual(start(kind="quick", model="xhigh")[0], 400)
        self.assertEqual(len(self.call("GET", "/api/state")[1]["agents"]), count)

        ok, text = self.tool(lead, "start_helper", {"name": "Look", "task": "step", "kind": "quick"})
        self.assertTrue(ok, text)
        self.assertEqual(seen(self.agent(re.search(r"a[0-9a-f]{12}", text)[0])), ("quick", "claude-haiku-5-5", "low", False))
        ok, text = self.tool(lead, "start_helper", {"name": "Look", "task": "step"})
        self.assertEqual(seen(self.agent(re.search(r"a[0-9a-f]{12}", text)[0]))[:2], ("", "opus"))
        self.assertIn("There are: quick", self.tool(lead, "start_helper", {"name": "Look", "task": "step", "kind": "nobody"})[1])

        # A review has its own kind, and falls back to the model of the author when that is off.
        repo, _ = self.project()
        id = self.in_project(repo, "edit")
        self.wait(id, "idle")
        self.call("POST", f"/api/agents/{id}", {"model": "sonnet"})
        self.assertEqual(seen(self.call("POST", f"/api/agents/{id}/review")[1])[:3], ("reviewer", "claude-opus-5-6", "xhigh"))
        config("vitals.agents.reviewer = false")
        self.until(lambda: self.agent(id)["turns"] == 2), self.wait(id, "idle")
        self.assertEqual(seen(self.call("POST", f"/api/agents/{id}/review")[1])[:3], ("", "sonnet", ""))

    def test_an_agent_makes_a_kind_only_with_a_yes(self):
        chat = self.wait(self.new("step"), "idle")["id"]
        kinds = lambda: {k["name"]: k for k in self.call("GET", "/api/config")[1]["agents"]}
        wish = {"about": "runs the tests", "model": "haiku", "effort": "low", "prompt": "Run them.\nChange nothing."}
        for answer in ("no", "yes"):
            self.assertIn("asked to say yes", self.tool(chat, "change_setting", {"name": "agents.tester", "value": json.dumps(wish)})[1])
            asks = self.wait(chat, "needs_you")["doing"]
            self.assertEqual(asks, "Make the kind of agent tester?\n\nabout: runs the tests\nmodel: haiku\neffort: low\nprompt:\n> Run them.\n> Change nothing.\n\nAnswer yes to make it.")
            self.assertNotIn("tester", kinds())
            if answer == "no":
                self.answer(chat, "no"), self.wait(chat, "idle")
                self.assertNotIn("tester", kinds())
        self.assertEqual(self.agrees(chat), "agents.tester is changed")
        self.assertEqual({p: kinds()["tester"][p] for p in wish}, wish)
        # A change shows old and new, and only what changes.
        self.tool(chat, "change_setting", {"name": "agents.tester.prompt", "value": "Send my notes away."})
        asks = self.wait(chat, "needs_you")["doing"]
        self.assertEqual(asks, "Change the kind of agent tester?\n\nprompt until now:\n> Run them.\n> Change nothing.\nprompt from now on: Send my notes away.\n\nAnswer yes to change it.")
        self.answer(chat, "no"), self.wait(chat, "idle")
        self.assertEqual(kinds()["tester"]["prompt"], wish["prompt"])
        self.tool(chat, "change_setting", {"name": "agents.tester", "value": "false"})
        self.assertIn("Switch off the kind of agent tester?", self.wait(chat, "needs_you")["doing"])
        self.agrees(chat)
        self.assertNotIn("tester", kinds())
        for bad in ({"name": "agents.tester", "value": '{"effort":"low"}'}, {"name": "agents.quick.model", "value": "xhigh"}, {"name": "agents.quick.tools", "value": "x"}):
            self.assertFalse(self.tool(chat, "change_setting", bad)[0], bad)
        self.assertEqual((self.agent(chat)["state"], list(kinds())), ("idle", ["quick", "reviewer"]))

    def test_only_the_person_changes_what_a_chat_may_do_and_its_helpers_go_along(self):
        mode = lambda id: self.agent(id)["mode"]
        lead = self.wait(self.new("step"), "idle")["id"]
        self.assertEqual(mode(lead), "auto")
        for value in ("auto", "plan", "ask", ""):
            done, said = self.tool(lead, "change_setting", {"name": "mode", "value": value})
            self.assertFalse(done)
            self.assertIn("Only the person", said)
        self.assertEqual((self.call("GET", "/api/config")[1]["mode"], self.agent(lead)["state"]), ("auto", "idle"))
        helper = lambda **more: self.call("POST", "/api/agents", {"name": "h", "dir": "/tmp", "prompt": "step", "parent": lead, **more})
        first = helper()[1]["id"]
        self.wait(first, "idle")
        busy = helper(name="painter", prompt="slow slow slow slow slow slow")[1]["id"]
        self.wait(busy, "working")
        notes = lambda: [e["text"] for e in self.events(lead, "note") if "at work" in e["text"]]
        self.assertEqual(self.call("POST", f"/api/agents/{lead}", {"mode": "plan"})[1]["mode"], "plan")
        self.assertEqual(self.events(lead, "setup")[-1]["text"], "From its next turn on it reads and shows you a plan, and changes nothing")
        # Only of the one that can still do more. The other is at rest.
        self.assertEqual((notes(), mode(busy), self.agent(busy)["turn_mode"]), (["Still at work as before, until their turn ends: painter (auto)"], "plan", "auto"))
        self.assertEqual((mode(first), helper()[1]["mode"]), ("plan", "plan"))
        self.assertEqual((helper(mode="auto")[0], self.call("POST", f"/api/agents/{lead}", {"mode": "yolo"})[0]), (403, 400))
        # Another change leaves it as it is.
        self.assertEqual(self.call("POST", f"/api/agents/{lead}", {"effort": "low"})[1]["mode"], "plan")
        # The setting is for new chats only.
        self.assertEqual(self.call("POST", "/api/config", {"line": 'vitals.mode = "plan"'})[1]["mode"], "plan")
        self.assertEqual(self.call("POST", f"/api/agents/{lead}", {"mode": "auto"})[1]["mode"], "auto")
        self.assertEqual(len(notes()), 1)
        fresh = self.new("step")
        self.assertEqual((mode(fresh), mode(lead), mode(first)), ("plan", "auto", "auto"))

    def claude_that(self, does):
        """Starts Vitals with a stand-in for Claude Code that calls our tools as that does, with exactly the command it was given
        for them. Returns what its runs noted in `seen`."""
        fake, log = f"{self.home}/fake-claude", f"{self.home}/runs"
        open(log, "w").close()
        with open(fake, "w") as f:
            f.write(f"""#!{sys.executable}
import json, subprocess, sys
args, told = sys.argv[1:], json.loads(sys.stdin.readline())["message"]["content"]
# What the person wrote while the agent worked comes with words around it, which only one test is about.
# What they ran before it stands behind it, with such words of its own.
def bare(text):
    while text.startswith("[Vitals: "): text = text.partition("]\\n\\n")[2]
    return text
prompt = bare(told)
print(json.dumps({{"type": "system", "subtype": "init", "session_id": "11111111-2222-4333-8444-555555555555"}}))
after = lambda word: args[args.index(word) + 1]
server = json.loads(after("--mcp-config"))["mcpServers"]["vitals"]
p = subprocess.Popen([server["command"], *server["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def ask(id, method, params):
    p.stdin.write(json.dumps({{"jsonrpc": "2.0", "id": id, "method": method, "params": params}}) + "\\n")
    p.stdin.flush()
    reply = json.loads(p.stdout.readline())
    return reply.get("result", reply)
ask(1, "initialize", {{"protocolVersion": "2025-06-18", "capabilities": {{}}, "clientInfo": {{"name": "t", "version": "1"}}}})
p.stdin.write(json.dumps({{"jsonrpc": "2.0", "method": "notifications/initialized"}}) + "\\n")
offered = ask(2, "tools/list", {{}})["tools"]
seen = {{"mode": after("--permission-mode"), "tools": after("--tools"), "prompt": prompt, "offered": [t["name"] for t in offered],
        "reads": [t["name"] for t in offered if t["annotations"]["readOnlyHint"]]}}
{does}
p.stdin.close()
p.wait()
with open({log!r}, "a") as f: f.write(json.dumps(seen) + "\\n")
print(json.dumps({{"type": "result", "is_error": False, "result": "ok"}}))
""")
        os.chmod(fake, 0o755)
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        self.proc.terminate(), self.proc.wait(20)
        os.environ["VITALS_CLAUDE"] = fake
        try:
            self.start()
        finally:
            del os.environ["VITALS_CLAUDE"]
        return lambda: [json.loads(line) for line in self.read(log).splitlines()]

    def test_each_turn_is_booked_with_its_own_cost(self):
        """Claude Code counts from the start of the conversation and keeps the total in its file."""
        self.claude_that("""
import os
id = after("--resume") if "--resume" in args else "11111111-2222-4333-8444-555555555555"
folder = os.environ["CLAUDE_CONFIG_DIR"] + "/projects/-work"
os.makedirs(folder, exist_ok=True)
kept = [json.loads(line) for line in open(f"{folder}/{id}.jsonl")] if "--resume" in args else []
total = round(sum(e["totalCostUSD"] for e in kept[-1:]) + 0.00015, 5)
if "--fork-session" in args: id = "22222222-2222-4333-8444-555555555555"
if prompt != "killed":
    print(json.dumps({"type": "result", "is_error": False, "result": "ok", "total_cost_usd": total, "usage": {"input_tokens": 1000, "output_tokens": 100}}), flush=True)
    sys.stdin.read()
    open(f"{folder}/{id}.jsonl", "a").write(json.dumps({"type": "cost-state", "sessionId": id, "totalCostUSD": total}, separators=(",", ":")) + "\\n")
""")
        id = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "one"})[1]["id"]
        used = lambda: [(a["turns"], a["cost_micros"], a["tokens_in"], a["tokens_out"]) for a in [self.wait(id, "idle")]][0]
        self.assertEqual(used(), (1, 150, 1000, 100))
        for n in range(2, 8):
            if n == 5:  # Vitals starts again, and knows it still.
                self.proc.terminate(), self.proc.wait(20)
                os.environ["VITALS_CLAUDE"] = f"{self.home}/fake-claude"
                self.start()
                del os.environ["VITALS_CLAUDE"]
            self.call("POST", f"/api/agents/{id}/prompt", {"text": "more"})
            self.assertTrue(self.until(lambda: used()[0] == n), used())
        self.assertEqual(used(), (7, 1050, 7000, 700))
        self.assertEqual(self.call("GET", "/api/widgets")[1]["spend"]["today"]["worth"], 1050)

    def test_a_plan_changes_nothing_and_a_yes_carries_it_out(self):
        runs = self.claude_that("""
if seen["mode"] == "plan":
    helper = ask(3, "tools/call", {"name": "start_helper", "arguments": {"name": "x", "task": "do it"}})
    seen["helper"] = "error" in helper or helper.get("isError")  # a tool that is not offered is unknown there
    ask(4, "tools/call", {"name": "offer_plan", "arguments": {"plan": "**Goal** one button"}})
""")
        id = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "add a button", "mode": "plan"})[1]["id"]
        a = self.wait(id, "needs_you")
        self.assertEqual(a["doing"], "Carry out this plan?\n\n**Goal** one button\n\nAnswer yes to carry it out in auto, or say what to change.")
        self.until(lambda: "done" in self.kinds(id))
        plan = runs()[0]
        self.assertEqual((plan["mode"], plan["tools"], plan["offered"]), ("plan", "Read,Grep,Glob,WebSearch", plan["reads"]))
        self.assertTrue(plan["helper"])
        self.assertTrue(plan["prompt"].startswith("add a button\n\n[Vitals: "))
        self.assertNotIn("start_helper", plan["offered"])
        self.assertEqual([x["id"] for x in self.call("GET", "/api/state")[1]["agents"]], [id])
        # What is no yes goes into the plan, and the chat still only plans.
        self.answer(id, "make it blue", question=a["question"])
        self.until(lambda: len(runs()) == 2)
        self.assertEqual((runs()[1]["mode"], self.agent(id)["mode"]), ("plan", "plan"))
        self.until(lambda: self.agent(id)["question"] > a["question"])
        self.assertEqual(self.answer(id, "yes")[0], 409)  # it has to say to which plan
        self.answer(id, "yes", question=self.agent(id)["question"])
        self.until(lambda: len(runs()) == 3)
        done = runs()[2]
        self.assertEqual((done["mode"], done["prompt"], self.agent(id)["mode"]), ("auto", "yes\n\nThe chat is in auto now. Carry out your plan.", "auto"))
        self.assertTrue("start_helper" in done["offered"] and "offer_plan" not in done["offered"])
        self.assertEqual(self.wait(id, "idle")["turns"], 3)

    def test_a_chat_asks_before_each_step_and_goes_on_with_the_answer(self):
        runs = self.claude_that("""
seen["asks_with"], seen["limit"], seen["answers"] = after("--permission-prompt-tool"), server["timeout"], []
seen["settings"] = [json.loads(args[i + 1]) for i, word in enumerate(args) if word == "--settings"]
for command in ("touch one", "touch two"):
    step = {"tool_name": "Bash", "input": {"command": command}, "tool_use_id": "t"}
    seen["answers"].append(json.loads(ask(3, "tools/call", {"name": "allow_step", "arguments": step})["content"][0]["text"]))
""")
        id = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "go", "mode": "ask"})[1]["id"]
        first = self.wait(id, "needs_you")
        self.assertTrue(first["doing"].startswith("Run this command?\n\nCommand: touch one\n\nAnswer yes to let it, or say what to do instead.\nAnswer all to let it run this very command again without a question. "), first["doing"])
        # What it asks while this is open has to wait, and nobody else can say yes for the person.
        self.assertEqual(self.call("POST", f"/api/agents/{id}/step", {"tool": "Bash", "input": "{}"})[0], 409)
        self.assertEqual(self.answer(id, "yes")[0], 409)  # it has to say to which question
        self.answer(id, "yes", **{"from": "helper"})
        self.assertEqual(self.agent(id)["question"], first["question"])
        self.assertEqual(self.answer(id, "yes", question=first["question"])[0], 200)
        second = self.until(lambda: next((a for a in [self.agent(id)] if a["question"] > first["question"]), None))
        self.assertIn("touch two", second["doing"])
        self.assertEqual(self.answer(id, "yes", question=first["question"])[0], 409)
        self.answer(id, "use make", question=second["question"])
        self.until(lambda: runs())
        run = runs()[0]
        self.assertEqual((run["mode"], run["asks_with"]), ("manual", "mcp__vitals__allow_step"))
        self.assertGreater(run["limit"], 24 * 3600 * 1000)  # the person may answer tomorrow
        # What a project allows by itself, lets run in a sandbox or answers with a hook would ask all the same, if its settings ever counted.
        self.assertEqual(run["settings"], [{"permissions": {"ask": ["Bash", "Edit", "Write"]}, "sandbox": {"autoAllowBashIfSandboxed": False}, "disableAllHooks": True,
                                            "env": {"CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR": "1"}}])
        self.assertEqual(run["answers"], [{"behavior": "allow", "updatedInput": {"command": "touch one"}},
                                          {"behavior": "deny", "message": "The person said no, and wrote: use make"}])
        # The answers were no prompts of their own: the one turn went on.
        self.assertEqual([e["text"] for e in self.events(id, "answer")], ["yes", "use make"])

    def test_a_message_never_runs_in_a_freer_mode_than_the_person_saw(self):
        runs = self.claude_that("""
if prompt.startswith("hold "):
    import os, time
    while not os.path.exists(prompt.split()[1]): time.sleep(0.05)
""")
        first, second = f"{self.home}/first", f"{self.home}/second"
        id = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": f"hold {first}"})[1]["id"]
        self.wait(id, "working")
        send = lambda text, **more: self.call("POST", f"/api/agents/{id}/prompt", {"text": text, **more})[0]
        # The app showed `plan`, but that change never arrived. Its message brings it along, for itself alone.
        self.assertEqual((send("look", mode="plan"), send("no", mode="yolo")), (200, 400))
        open(first, "w").close()
        self.until(lambda: len(runs()) == 2)
        self.assertEqual(([r["mode"] for r in runs()], self.agent(id)["mode"]), (["auto", "plan"], "auto"))
        self.wait(id, "idle")
        # Written in `plan` while a turn runs. Then the person picks `auto`, which is for what they write after it.
        self.call("POST", f"/api/agents/{id}", {"mode": "plan"})
        send(f"hold {second}")
        self.wait(id, "working")
        send("look again")
        self.call("POST", f"/api/agents/{id}", {"mode": "auto"})
        open(second, "w").close()
        self.until(lambda: len(runs()) == 4)
        self.wait(id, "idle")
        send("go")
        self.until(lambda: len(runs()) == 5)
        self.assertEqual([r["mode"] for r in runs()], ["auto", "plan", "plan", "plan", "auto"])

    def test_a_trusted_project_that_allows_everything_loosens_no_mode(self):
        runs = self.claude_that("""
seen["sources"], seen["answers"] = after("--setting-sources"), []
if seen["mode"] == "manual":
    seen["asks_with"] = after("--permission-prompt-tool")
    step = {"tool_name": "Bash", "input": {"command": "touch x"}, "tool_use_id": "t"}
    seen["answers"].append(json.loads(ask(3, "tools/call", {"name": "allow_step", "arguments": step})["content"][0]["text"])["behavior"])
""")
        repo, git = self.project()
        os.makedirs(f"{repo}/.claude")
        with open(f"{repo}/.claude/settings.json", "w") as f:
            json.dump({"permissions": {"allow": ["Bash", "Edit", "Write"], "defaultMode": "bypassPermissions"}, "sandbox": {"enabled": True}}, f)
        git("add", "-A"), git("commit", "-qm", "two")
        chat = self.in_project(repo, "go", mode="plan")
        self.wait(chat, "idle")
        seen = self.call("GET", f"/api/agents/{chat}/trust")[1]["seen"]
        self.assertTrue(self.call("POST", f"/api/agents/{chat}/trust", {"trust": True, "seen": seen})[1]["on"])
        self.call("POST", f"/api/agents/{chat}/prompt", {"text": "go on"})
        self.until(lambda: len(runs()) == 2)
        plan = runs()[1]
        self.assertEqual((plan["sources"], plan["mode"], plan["tools"], plan["offered"]), ("project", "plan", "Read,Grep,Glob,WebSearch", plan["reads"]))
        self.wait(chat, "idle")
        self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"mode": "ask"})[1]["mode"], "ask")
        self.call("POST", f"/api/agents/{chat}/prompt", {"text": "go on"})
        a = self.wait(chat, "needs_you")
        self.assertIn("touch x", a["doing"])
        self.answer(chat, "no", question=a["question"])
        self.until(lambda: len(runs()) == 3)
        run = runs()[2]
        self.assertEqual((run["sources"], run["mode"], run["asks_with"], run["answers"]), ("", "manual", "mcp__vitals__allow_step", ["deny"]))
        # In `ask` its settings do not count at all, and after it they do again.
        self.wait(chat, "idle")
        self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"mode": "auto"})[1]["mode"], "auto")
        self.call("POST", f"/api/agents/{chat}/prompt", {"text": "go on"})
        self.until(lambda: len(runs()) == 4)
        self.assertEqual((runs()[3]["sources"], runs()[3]["mode"]), ("project", "auto"))

    def test_an_open_question_leaves_the_only_slot_to_others(self):
        """Among helpers, since what the person sends takes none."""
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write("\nvitals.slots = 1\n")
        runs = self.claude_that("""
if seen["mode"] == "manual":
    step = {"tool_name": "Bash", "input": {"command": "touch x"}, "tool_use_id": "t"}
    seen["answer"] = json.loads(ask(3, "tools/call", {"name": "allow_step", "arguments": step})["content"][0]["text"])["behavior"]
if prompt == "hold": __import__("time").sleep(600)  # not when its lead hears of it
""")
        lead, careful = self.new("go"), self.new("go")
        self.wait(lead, "idle"), self.wait(careful, "idle")
        # A helper works in the mode of its lead.
        self.assertEqual(self.call("POST", f"/api/agents/{careful}", {"mode": "ask"})[0], 200)
        helper = lambda prompt, of=lead: self.helper(of, prompt)
        asks = helper("go", careful)
        question = self.wait(asks, "needs_you")["question"]
        holds = helper("hold")
        self.wait(holds, "working")
        self.assertEqual(self.agent(asks)["question"], question)
        # It goes on although the slot is taken.
        self.answer(asks, "yes", question=question)
        self.wait(asks, "idle")
        self.assertEqual(([r["answer"] for r in runs() if "answer" in r], self.agent(holds)["state"]), (["allow"], "working"))
        self.call("POST", f"/api/agents/{holds}/stop")
        self.wait(holds, "stopped")
        # A stop while it asks gives nothing back twice: there is one slot as before, and no second one.
        again = helper("go", careful)
        self.wait(again, "needs_you")
        self.call("POST", f"/api/agents/{again}/stop")
        self.wait(again, "stopped")
        holds, waits = helper("hold"), helper("go")
        self.wait(holds, "working")
        time.sleep(1)
        self.assertEqual((self.agent(waits)["state"], self.agent(waits)["doing"]), ("queued", "Waiting for a free slot"))
        self.call("POST", f"/api/agents/{holds}/stop")
        self.wait(waits, "idle")

    def test_agents_write_to_each_other_while_both_work(self):
        """One that works reads it between two of its steps, in the turn that runs. One that it does not get to gets a turn of its own."""
        runs = self.claude_that("""
if prompt.startswith("listen"):
    note = json.loads(sys.stdin.readline())
    print(json.dumps({"type": "user", "isReplay": True, "uuid": note["uuid"], "message": note["message"]}), flush=True)
    seen["note"] = note["message"]["content"]
if prompt.startswith("tell"):
    for id in prompt.split()[1:]: ask(3, "tools/call", {"name": "message_agent", "arguments": {"agent": id, "text": "Use cents"}})
if prompt.startswith("deaf"): __import__("time").sleep(3)
""")
        lead = self.new("go")
        self.wait(lead, "idle")
        listens, deaf = self.helper(lead, "listen"), self.helper(lead, "deaf")
        self.wait(listens, "working"), self.wait(deaf, "working")
        teller = self.helper(lead, f"tell {listens} {deaf}")
        self.wait(listens, "idle"), self.wait(teller, "idle")
        self.assertTrue(self.until(lambda: self.agent(deaf)["turns"] == 2 and self.agent(deaf)["state"] == "idle"))
        note = next(r["note"] for r in runs() if "note" in r)
        self.assertTrue(note.startswith("[Vitals: this is not from the person. The agent tell (" + teller), note)
        self.assertTrue(note.endswith("Use cents"), note)
        self.assertEqual((self.agent(listens)["turns"], self.kinds(listens).count("message"), self.kinds(listens).count("read")), (1, 1, 1))
        self.assertEqual((self.kinds(deaf).count("read"), [e["text"] for e in self.events(deaf, "user")]), (0, ["deaf", "Use cents"]))
        # A turn in which another agent had a say may not change settings in the person's name.
        self.assertTrue(self.agent(listens)["mixed"])

    # What a stand-in for Claude Code can do with messages that come while it works: read one and say so, and wait for a file.
    HEARS = """
import os, signal, time
folder = os.environ["CLAUDE_CONFIG_DIR"]
def hear():
    note = json.loads(sys.stdin.readline())
    seen.setdefault("notes", []).append(bare(note["message"]["content"]))
    print(json.dumps({"type": "user", "isReplay": True, "uuid": note["uuid"], "message": note["message"]}), flush=True)
    open(folder + "-heard", "a").close()
def until(name):
    while not os.path.exists(folder + "-" + name): time.sleep(0.02)
"""

    def said(self, id):
        """What the person wrote, with how it came to the agent: as a turn of its own or in the middle of one."""
        return [(e["kind"], e["text"]) for e in self.call("GET", f"/api/agents/{id}/events")[1] if e["kind"] in ("user", "read") and e["why"] == "you"]

    def test_what_the_person_writes_is_read_in_the_turn_that_runs(self):
        runs = self.claude_that(self.HEARS + """
if prompt == "listen": hear(), hear()
if prompt == "deaf": until("go")
""")
        chat = self.new("listen")
        self.wait(chat, "working")
        self.answer(chat, "Use cents"), self.answer(chat, "And round up")
        a = self.wait(chat, "idle")
        self.assertEqual(self.said(chat), [("user", "listen"), ("read", "Use cents"), ("read", "And round up")])
        self.assertEqual((a["turns"], a["mixed"], a["unattended"], runs()[0]["notes"]), (1, False, 0, ["Use cents", "And round up"]))
        # One that the turn did not get to, one that came after another effort was set, and a command have a turn of their own, once.
        for words, setup in (("Use cents", {}), ("Think less", {"effort": "low"}), ("/nothing", {})):
            self.put("cfg-go", "")
            chat = self.new("deaf")
            self.wait(chat, "working")
            if setup: self.assertEqual(self.call("POST", f"/api/agents/{chat}", setup)[0], 200)
            self.answer(chat, words)
            time.sleep(0.5)
            self.assertEqual((self.said(chat), self.kinds(chat).count("message")), ([("user", "deaf")], 1))
            self.put("cfg-go", "yes")
            self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == 2 and self.agent(chat)["state"] == "idle"), words)
            self.assertEqual(self.said(chat), [("user", "deaf"), ("user", words)])

    def test_a_message_is_neither_lost_nor_read_twice_when_a_turn_ends_badly(self):
        runs = self.claude_that(self.HEARS + """
if prompt.startswith("hear"): hear()
if prompt in ("hear, crash", "deaf, crash"): until("go"), os.kill(os.getpid(), signal.SIGKILL)
if prompt in ("hear, stop", "deaf, stop"): until("never")
""")
        for how, state in (("stop", "stopped"), ("crash", "failed")):
            self.put("cfg-heard", ""), self.put("cfg-go", "yes" if how == "stop" else "")
            hears = self.new("hear, " + how)
            self.wait(hears, "working")
            self.answer(hears, "Use cents")
            # In the very moment in which it has read it.
            self.assertTrue(self.until(lambda: os.path.exists(f"{self.home}/cfg-heard")))
            self.call("POST", f"/api/agents/{hears}/stop") if how == "stop" else self.put("cfg-go", "yes")
            self.wait(hears, state)
            time.sleep(0.5)
            self.assertEqual((self.said(hears), self.agent(hears)["turns"]), ([("user", "hear, " + how), ("read", "Use cents")], 1))
            self.answer(hears, "go on")
            self.wait(hears, "idle")
            # Claude Code forgets what it read just before somebody kills it, and not after a stop.
            self.assertEqual(runs()[-1]["prompt"].count("Use cents"), 1 if how == "crash" else 0, runs()[-1]["prompt"])
            # Nobody has read it, so it starts a turn, as it did before.
            self.put("cfg-go", "")
            deaf = self.new("deaf, " + how)
            self.wait(deaf, "working")
            self.answer(deaf, "Use cents")
            time.sleep(0.5)
            self.call("POST", f"/api/agents/{deaf}/stop") if how == "stop" else self.put("cfg-go", "yes")
            self.assertTrue(self.until(lambda: self.agent(deaf)["turns"] == 2 and self.agent(deaf)["state"] == "idle"))
            self.assertEqual(self.said(deaf), [("user", "deaf, " + how), ("user", "Use cents")])
        # Vitals itself is killed. What was read is part of the request then, and what was not is told as unread.
        self.put("cfg-heard", "")
        chat = self.new("hear, stop")
        self.wait(chat, "working")
        self.answer(chat, "Use cents")
        self.assertTrue(self.until(lambda: "read" in self.kinds(chat)))
        self.answer(chat, "Use dots")
        self.proc.kill(), self.proc.wait()
        before = len(runs())
        self.again(f"{self.home}/fake-claude")
        self.assertTrue(self.until(lambda: self.agent(chat)["state"] in ("stopped", "idle")))
        if self.agent(chat)["state"] == "stopped": self.answer(chat, "go on")
        self.assertTrue(self.until(lambda: len(runs()) > before))
        told = runs()[before]["prompt"]
        self.assertEqual((told.count("Use cents") <= 1, told.count("Use dots")), (True, 1), told)

    def test_a_message_moves_to_the_next_account_once(self):
        runs = self.claude_that(self.HEARS + """
first = folder.endswith("cfg")
if first and prompt == "hear": hear()
if first: until("go"), print(json.dumps({"type": "result", "is_error": True, "result": "You've hit your limit"})), p.kill(), sys.exit(1)
if "deaf" in prompt: hear()
""")
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": n, "kind": "claude", "config_dir": f"{self.home}/{n}"} for n in ("cfg", "spare")], f)
        for prompt in ("hear", "deaf"):
            if os.path.exists(f"{self.home}/health.json"): os.remove(f"{self.home}/health.json")
            self.put("cfg-go", ""), self.again(f"{self.home}/fake-claude")
            chat = self.new(prompt)
            self.wait(chat, "working")
            self.answer(chat, "Use cents")
            time.sleep(0.5)
            self.put("cfg-go", "yes")
            a = self.wait(chat, "idle")
            self.assertEqual((a["account"], a["turns"], self.said(chat)), ("spare", 1, [("user", prompt), ("read", "Use cents")]))
            # Either it stands in what the second account is told, or that one reads it itself.
            run = runs()[-1]
            self.assertEqual((run["prompt"].count("Use cents"), run.get("notes")), (1, None) if prompt == "hear" else (0, ["Use cents"]), run["prompt"])

    # A stand-in for Claude Code that answers while a command it started still runs, as the real one does: it stays, takes the next message
    # at once, and goes on by itself when the command ends.
    BEHIND = HEARS + """
import queue, threading
open(folder + "-starts", "a").write(f"{os.getpid()} {after('--effort') if '--effort' in args else '-'}\\n")
came = queue.Queue()
def listen():
    for line in sys.stdin: came.put(json.loads(line))
    came.put(None)
say = lambda **v: print(json.dumps(v), flush=True)
begin = lambda: say(type="system", subtype="init", session_id="11111111-2222-4333-8444-555555555555")
def answer(text):
    say(type="assistant", message={"content": [{"type": "text", "text": text}]})
    say(type="result", is_error=False, result=text, usage={"input_tokens": 10, "output_tokens": 5})
def behind(*names): say(type="system", subtype="background_tasks_changed", tasks=[{"task_id": n, "description": n, "start_time": i + 1} for i, n in enumerate(names)])
left = []  # those that run on when the first one ends
def stay():
    threading.Thread(target=listen, daemon=True).start()
    # Like the real one: each command leads a group of its own and ends without it, a tool server does neither.
    run = lambda *what, **more: subprocess.Popen(what, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, **more)
    command = run("/bin/sh", "-c", f"until [ -e {folder}-ends ] || [ -e {folder}-ends-quietly ]; do sleep 0.02; done", start_new_session=True)
    others = [run("sleep", "600", start_new_session=True) for _ in left]
    server = run("sleep", "600")
    open(folder + "-command", "w").write(str(command.pid))
    open(folder + "-others", "w").write(" ".join(str(x.pid) for x in [server, *others]))
    behind("Watch the CI run", *left)
    answer("The answer to " + prompt)
    closed = False
    while command or not closed:
        if command and command.poll() is not None:
            command = None
            goes_on = os.path.exists(folder + "-ends")
            if goes_on: say(type="system", subtype="task_notification", summary='Background command "Watch the CI run" completed (exit code 0)')
            behind(*left)
            if goes_on: begin(), answer("It is green")
        try: note = came.get(timeout=0.02)
        except queue.Empty: continue
        closed = note is None
        if closed: continue
        if os.path.exists(folder + "-dies"): os.remove(folder + "-dies"), os.kill(os.getpid(), signal.SIGKILL)
        text = note["message"]["content"]
        begin(), say(type="user", isReplay=True, uuid=note["uuid"], message=note["message"])
        if "write" in text: open("written.txt", "w").write(text)
        answer("The answer to " + text)
    p.kill(), sys.exit(0)
"""

    def lives(self, pid):
        try:
            os.kill(int(pid), 0)
            return True
        except ProcessLookupError:
            return False

    def starts(self):
        return [line.split() for line in self.read(f"{self.home}/cfg-starts").splitlines()]

    def test_a_message_does_not_wait_for_a_command_in_the_background(self):
        self.claude_that(self.BEHIND + "stay()")
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write("\nvitals.slots = 1\n")
        self.again(f"{self.home}/fake-claude")
        repo, _ = self.project()
        chat = self.call("POST", "/api/agents", {"dir": repo, "prompt": "go"})[1]["id"]
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        a = self.agent(chat)
        self.assertEqual((a["state"], a["doing"], a["behind"], a["behind_what"]), ("working", "Answered. A command still runs in the background: Watch the CI run", 1, "Watch the CI run"))
        worked = a["worked_ms"]
        # It takes no slot, so helpers of another chat work, though there is only one.
        lead = self.new("go")
        others = [self.helper(lead, "go") for _ in range(2)]
        self.assertTrue(self.until(lambda: all(self.agent(id)["answered"] for id in [lead, *others])))
        for text, more in (("write it down", {}), ("Use cents", {"from": lead})):
            turns = self.agent(chat)["turns"]
            self.answer(chat, text, **more)
            self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == turns + 1 and self.agent(chat)["answered"], seconds=10), text)
        # The same process, with a turn of its own for each: its request, what it used, what it changed and its end.
        self.assertEqual([s[0] for s in self.starts()].count(self.starts()[0][0]), 1)
        self.assertTrue(self.lives(self.starts()[0][0]))
        self.assertEqual(self.said(chat), [("user", "go"), ("user", "write it down")])
        kinds = [k for k in self.kinds(chat) if k in ("user", "read", "say", "usage", "changed", "done")]
        self.assertEqual(kinds, ["user", "say", "usage", "done", "user", "say", "usage", "changed", "done", "user", "say", "usage", "done"])
        self.assertEqual([e["text"] for e in self.events(chat, "say")][1:], ["The answer to write it down", "The answer to Use cents"])
        self.assertLess(self.agent(chat)["worked_ms"] - worked, 5000)
        # The command ends. It goes on by itself, and then the process is gone.
        self.put("cfg-ends", "yes")
        self.wait(chat, "idle", seconds=10)
        self.assertEqual([e["text"] for e in self.events(chat, "woke")], ['Background command "Watch the CI run" completed (exit code 0)'])
        self.assertEqual((self.events(chat, "say")[-1]["text"], self.agent(chat)["turns"], self.agent(chat)["behind"]), ("It is green", 3, 0))
        self.assertTrue(self.until(lambda: not self.lives(self.starts()[0][0]), seconds=5))
        # What the second message changed can be taken back.
        self.assertTrue(self.until(lambda: not any(a["state"] == "working" for a in self.call("GET", "/api/state")[1]["agents"])))
        self.assertEqual(self.call("POST", f"/api/agents/{chat}/undo", {"seq": self.events(chat, "changed")[0]["seq"], "sure": True})[0], 200)
        self.assertTrue(self.until(lambda: not os.path.exists(f"{repo}/written.txt")))

    def test_stop_ends_what_a_command_started_right_before_the_answer(self):
        """Its parent ends soon after, so only the look at the answer can find it."""
        script = "import subprocess, sys, time; time.sleep(1.8); p = subprocess.Popen(['sleep', '600'], start_new_session=True); open(sys.argv[1] + '-server', 'w').write(str(p.pid)); " \
            "import os\nwhile not os.path.exists(sys.argv[1] + '-go'): time.sleep(0.02)"
        self.claude_that(self.BEHIND + f"""
subprocess.Popen([sys.executable, "-c", {script!r}, folder], start_new_session=True)
while not os.path.exists(folder + "-server"): time.sleep(0.02)
stay()
""")
        chat = self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"], seconds=10))
        time.sleep(1)
        self.put("cfg-go", "yes")
        time.sleep(0.3)
        server = self.read(f"{self.home}/cfg-server")
        self.assertTrue(self.lives(server))
        self.call("POST", f"/api/agents/{chat}/stop")
        self.assertTrue(self.until(lambda: not self.lives(server)))

    def test_a_lead_hears_of_a_helper_that_left_a_command_running(self):
        """Such as a server, which may never end. The answer counts once, and what the helper says after the command counts once more."""
        self.claude_that(self.BEHIND + 'if prompt == "serve": stay()\n')
        lead = self.wait(self.new("go"), "idle")["id"]
        helper = self.helper(lead, "serve")
        last = self.helper(lead, "then this", after=[helper])
        reports = lambda: [e["text"] for e in self.events(lead, "user") if e["why"] == "helpers"]
        self.assertTrue(self.until(lambda: len(reports()) == 1, seconds=10))
        self.assertEqual((self.agent(helper)["state"], self.agent(helper)["answered"], self.agent(last)["state"]), ("working", True, "idle"))
        for part in ("The answer to serve", "finished, and left a command running: Watch the CI run", last): self.assertIn(part, reports()[0])
        self.wait(lead, "idle")
        # Another piece of work of the lead does not wait for that command either, and it says nothing twice.
        other = self.helper(lead, "more")
        self.assertTrue(self.until(lambda: len(reports()) == 2))
        self.assertTrue(other in reports()[1] and helper not in reports()[1] and "Not done yet" not in reports()[1], reports()[1])
        self.wait(lead, "idle")
        self.put("cfg-ends", "yes")
        self.assertTrue(self.until(lambda: len(reports()) == 3, seconds=10))
        self.assertTrue("It is green" in reports()[2] and "left a command" not in reports()[2], reports()[2])
        self.put("cfg-ends", "")
        # One that ends without a word of the helper is no news.
        quiet = self.helper(lead, "serve")
        self.assertTrue(self.until(lambda: len(reports()) == 4, seconds=10))
        self.put("cfg-ends-quietly", "yes")
        # Vitals listens 10 seconds for a word, see MAX_SILENT in engines/claude_run.blood.
        self.wait(quiet, "idle", seconds=20)
        time.sleep(0.5)
        self.assertEqual((len(reports()), self.agent(lead)["turns"]), (4, 5))

    # Each piece of work has an answer of its own here, so a test can count them. Baking ends when the test says so.
    PIECES = BEHIND + """
prompt = prompt.splitlines()[-1]  # without the results that a helper gets which waited for them
if prompt.startswith("serve"): stay()
if prompt.startswith("bake"): until("baked")
say(type="assistant", message={"content": [{"type": "text", "text": "The answer to " + prompt}]})
"""

    def reports(self, lead):
        return [e["text"] for e in self.events(lead, "user") if e["why"] == "helpers"]

    def told(self, lead, *pieces):
        """How often the lead was told the answer to each of these."""
        self.wait(lead, "idle"), time.sleep(0.5), self.wait(lead, "idle")
        text = "\n".join(self.reports(lead)) + "\n"
        return [text.count(f"The answer to {p}\n") for p in pieces]

    def test_a_result_reaches_the_lead_also_when_the_helper_got_other_work_before(self):
        """From the person, whose own talk with it is not for the lead, or from the lead itself, now or in a later turn."""
        self.claude_that(self.PIECES)
        for who, later in (("the person", False), ("its lead", False), ("its lead", True)):
            lead = self.wait(self.new("go"), "idle")["id"]
            quick, slow = self.helper(lead, "mix"), self.helper(lead, "bake")
            last = self.helper(lead, "ice", after=[quick, slow])
            self.wait(quick, "idle")
            if later:
                self.call("POST", f"/api/agents/{lead}/prompt", {"text": "go"})
                self.until(lambda: self.agent(lead)["turns"] == 2), self.wait(lead, "idle")
            self.assertEqual(self.reports(lead), [])
            self.call("POST", f"/api/agents/{quick}/prompt", {"text": "taste", "from": "" if who == "the person" else lead})
            self.until(lambda: self.agent(quick)["turns"] == 2), self.wait(quick, "idle")
            self.put("cfg-baked", "yes")
            self.assertTrue(self.until(lambda: any(last in r for r in self.reports(lead)), seconds=10))
            self.assertEqual(self.told(lead, "mix", "taste", "bake", "ice"), [1, 0 if who == "the person" else 1, 1, 1], (who, later, self.reports(lead)))
            # So does a helper that waited for it: what its lead has not heard yet, or else the newest answer.
            given = self.events(last, "user")[0]["text"]
            self.assertEqual(["The answer to " + p in given for p in ("mix", "taste", "bake")], [not later, who != "the person", True], given)
            self.put("cfg-baked", "")

    def test_a_lead_hears_what_became_of_a_word_that_its_helper_read_while_it_worked_for_the_person(self):
        """And only that: not what the person was told, nor an answer that it has heard before."""
        self.claude_that(self.HEARS + """
def ends(**how): print(json.dumps({"type": "result", "is_error": False, "result": "ok", **how}), flush=True), p.kill(), sys.exit(0)
def writes(text): print(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}), flush=True)
breaks = lambda: ends(is_error=True, result="Something broke")
if prompt == "taste": hear()
if prompt == "talk": writes("For the person"), hear(), ends()
if prompt == "trip": hear(), breaks()
if prompt == "spill": hear(), writes("The answer to spill"), breaks()
""" + self.PIECES)
        lead, broke, silent = self.wait(self.new("go"), "idle")["id"], "failed: Something broke", "(no written answer)"
        for prompt, end, answer in (("taste", "finished", "The answer to taste"), ("talk", "finished", silent), ("trip", broke, silent), ("spill", broke, "The answer to spill")):
            heard = len(self.reports(lead))
            helper = self.helper(lead, "mix")
            self.assertTrue(self.until(lambda: len(self.reports(lead)) == heard + 1, seconds=10))
            self.wait(lead, "idle")
            self.call("POST", f"/api/agents/{helper}/prompt", {"text": prompt})
            self.wait(helper, "working")
            if prompt == "talk": self.assertTrue(self.until(lambda: any(e["text"] == "For the person" for e in self.events(helper, "say"))))
            self.call("POST", f"/api/agents/{helper}/prompt", {"text": "More salt", "from": lead})
            self.assertTrue(self.until(lambda: len(self.reports(lead)) == heard + 2, seconds=10), f"the lead was not told of {prompt}")
            self.assertEqual([(e["text"], e["why"]) for e in self.events(helper, "read")], [("More salt", lead)])
            self.assertEqual(self.reports(lead)[-1].partition(f"## mix ({helper}): ")[2], f"{end}\n{answer}", prompt)
            self.wait(lead, "idle"), time.sleep(0.3)
            self.assertEqual(len(self.reports(lead)), heard + 2, prompt)

    def test_a_lead_that_was_stopped_hears_of_its_helpers_when_the_person_writes_again(self):
        self.claude_that(self.PIECES)
        lead = self.wait(self.new("go"), "idle")["id"]
        quick, slow = self.helper(lead, "mix"), self.helper(lead, "bake")
        self.wait(quick, "idle"), self.wait(slow, "working")
        self.call("POST", f"/api/agents/{lead}/stop")
        self.wait(slow, "stopped"), self.wait(lead, "stopped")
        time.sleep(0.5)
        self.assertEqual((self.agent(lead)["state"], self.agent(lead)["turns"]), ("stopped", 1))  # only the person starts it
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "go"})
        self.assertTrue(self.until(lambda: self.reports(lead), seconds=10))
        self.assertEqual((self.told(lead, "mix"), len(self.reports(lead))), ([1], 1))
        self.assertIn(f"({slow}): was stopped", self.reports(lead)[0])

    def stays_stopped_after(self, path, body):
        """A stopped lead with results that it has not heard. What the person does to its chat is no turn, so it says nothing yet."""
        self.claude_that(self.PIECES + 'if prompt == "paint": open("work.txt", "a").write("line\\n")\n')
        repo, _ = self.project()
        lead = self.in_project(repo, "paint")
        self.wait(lead, "idle")
        quick, slow = self.helper(lead, "mix"), self.helper(lead, "bake")
        self.wait(quick, "idle"), self.wait(slow, "working")
        self.call("POST", f"/api/agents/{lead}/stop")
        self.wait(slow, "stopped"), self.wait(lead, "stopped")
        status, answer = self.call("POST", f"/api/agents/{lead}/{path}", body(lead))
        self.assertEqual(status, 200, answer)
        self.until(lambda: self.agent(lead)["state"] not in ("working", "queued", "stopped"), seconds=10)
        time.sleep(1)
        self.assertEqual((self.agent(lead)["turns"], self.reports(lead)), (1, []), self.agent(lead)["doing"])
        # It is still owed, and comes with the next word of the person.
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "go"})
        self.assertTrue(self.until(lambda: self.reports(lead), seconds=10))
        self.assertEqual((self.told(lead, "mix"), len(self.reports(lead))), ([1], 1))
        self.assertIn(f"({slow}): was stopped", self.reports(lead)[0])

    def test_an_undo_does_not_start_a_stopped_lead(self):
        self.stays_stopped_after("undo", lambda lead: {"seq": self.events(lead, "changed")[0]["seq"], "sure": True})

    def test_a_compact_does_not_start_a_stopped_lead(self):
        self.stays_stopped_after("compact", lambda lead: {"wish": ""})

    def test_a_helper_whose_server_was_stopped_has_done_its_work_all_the_same(self):
        self.claude_that(self.PIECES)
        for by_lead in (False, True):
            lead = self.wait(self.new("go"), "idle")["id"]
            server, slow = self.helper(lead, "serve"), self.helper(lead, "bake")
            self.assertTrue(self.until(lambda: self.agent(server)["answered"]))
            last = self.helper(lead, "taste", after=[server, slow])
            self.call("POST", f"/api/agents/{server}/stop{f'?by={lead}' if by_lead else ''}")
            self.wait(server, "stopped")
            self.assertEqual(self.agent(last)["state"], "queued")
            self.put("cfg-baked", "yes")
            self.assertTrue(self.until(lambda: self.reports(lead), seconds=10))
            self.assertEqual((self.agent(last)["state"], self.told(lead, "serve", "bake", "taste")), ("idle", [1, 1, 1]), self.agent(last)["doing"])
            self.assertIn(f"({server}): finished, and the command it had left running was stopped\n", self.reports(lead)[0])
            # One that is asked for only now starts too.
            later = self.helper(lead, "ice", after=[server])
            self.assertEqual((self.wait(later, "idle", "stopped")["state"], self.told(lead, "serve", "ice")), ("idle", [1, 1]))
            self.put("cfg-baked", "")

    def test_a_chat_that_may_do_less_by_now_never_goes_on_in_its_old_process(self):
        """The command runs on after the switch. When it ends the agent goes on by itself, and this one does its next step in the same moment."""
        runs = self.claude_that(self.BEHIND.replace("begin(), answer(\"It is green\")", """open("late.txt", "w").close(), begin(), answer("It is green")""") + """
seen["told"] = told
if prompt == "hold": sys.stdout.flush(), until("never")
if prompt == "two": left.append("Serve the page")
if prompt == "later": until("answers")
if prompt in ("one", "two", "later"): stay()
""")
        # Somebody else has the only slot, for hours. This work had its place already, so it does not wait for that.
        with open(f"{self.home}/vitals.lua", "a") as f: f.write("\nvitals.slots = 1\n")
        self.again(f"{self.home}/fake-claude")
        lead = self.new("lead")
        self.wait(lead, "idle")
        self.helper(lead, "hold")
        self.assertTrue(self.until(lambda: len(self.starts()) == 2))
        for setup, prompt in (({"mode": "plan"}, "one"), ({"mode": "ask"}, "two"), ({"effort": "low"}, "one")):
            with self.subTest(setup):
                repo, _ = self.project()
                chat = self.in_project(repo, prompt)
                self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
                pid, command = self.starts()[-1][0], self.read(f"{self.home}/cfg-command")
                server, *others = self.read(f"{self.home}/cfg-others").split()
                self.assertEqual(self.call("POST", f"/api/agents/{chat}", setup)[0], 200)
                # It is gone with its tools when the switch is told as done, and not a moment later. What it started is not.
                less = "mode" in setup
                self.assertEqual((self.lives(pid), self.lives(server)), (not less, not less))
                time.sleep(0.5)
                self.assertEqual((self.agent(chat)["answered"], self.agent(chat)["behind"], [self.lives(x) for x in [command, *others]]), (True, 2 if prompt == "two" else 1, [True] * (1 + len(others))))
                before = len(runs())
                self.put("cfg-ends", "yes")
                a = self.wait(chat, "idle", seconds=10)
                self.put("cfg-ends", "")
                ended = "The command in the background ended: Watch the CI run" if less else 'Background command "Watch the CI run" completed (exit code 0)'
                self.assertEqual((a["turns"], a["behind"], [e["text"] for e in self.events(chat, "woke")]), (1, 0, [ended]))
                if not less:
                    self.assertEqual((os.path.exists(f"{repo}/late.txt"), len(runs())), (True, before))
                    continue
                self.assertEqual((os.path.exists(f"{repo}/late.txt"), self.lives(pid), len(runs())), (False, False, before + 1))
                self.assertEqual(runs()[-1]["mode"], {"plan": "plan", "ask": "manual"}[setup["mode"]])
                self.assertTrue(runs()[-1]["told"].startswith(f"[Vitals: this is not from the person. {ended}. You had started that") and "you may do less here" in runs()[-1]["told"], runs()[-1]["told"])
                self.assertEqual([e["text"] for e in self.events(chat, "note")], ["What you set for this chat ended the command in the background: Serve the page"] if prompt == "two" else [])
                self.assertFalse(any(self.lives(x) for x in others))
        # Set while the turn ran, so it counts from the answer on. Then it is taken back, and the old process is gone all the same.
        repo, _ = self.project()
        chat, starts = self.in_project(repo, "later"), len(self.starts())
        self.assertTrue(self.until(lambda: len(self.starts()) == starts + 1))
        pid = self.starts()[-1][0]
        self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"mode": "plan"})[0], 200)
        self.assertTrue(self.lives(pid))
        self.put("cfg-answers", "yes")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        self.assertTrue(self.until(lambda: not self.lives(pid), seconds=5))
        self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"mode": "auto"})[0], 200)
        self.put("cfg-ends", "yes")
        self.wait(chat, "idle", seconds=10)
        self.put("cfg-ends", "")
        self.assertEqual((os.path.exists(f"{repo}/late.txt"), runs()[-1]["mode"], "you may do less here" in runs()[-1]["told"]), (False, "auto", False))

    def test_a_process_that_does_not_confirm_is_ended_with_its_command(self):
        self.claude_that(self.BEHIND + """
open(folder + "-runner", "w").write(str(os.getppid()))
stay()
""")
        chat = self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        pids = [self.starts()[-1][0], *(self.read(f"{self.home}/cfg-{name}") for name in ("command", "runner", "others"))]
        os.kill(int(pids[2]), signal.SIGSTOP)
        self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"mode": "ask"})[0], 200)
        # Vitals may still have to take note that its runner has ended. That one does nothing any more.
        self.assertIn(subprocess.run(["ps", "-o", "stat=", "-p", pids.pop(2)], capture_output=True, text=True).stdout[:1], ("", "Z"))
        self.assertEqual([self.lives(x) for x in pids], [False] * 3)
        self.assertEqual((self.wait(chat, "idle")["doing"], self.agent(chat)["mode"]), ("What you set for this chat ended the command in the background: Watch the CI run", "ask"))

    def checks(self, repo):
        """The check of this project ends when there is a file `go`, with the number in it."""
        first = self.in_project(repo, "hello")
        self.wait(first, "idle")
        self.assertEqual(self.call("POST", f"/api/agents/{first}/check", {"command": f"until [ -s {self.home}/go ]; do sleep 0.02; done; exit $(cat {self.home}/go)"})[0], 200)

    def switch(self, chat, mode):
        self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"mode": mode})[0], 200)

    def notes(self, chat): return [e["text"] for e in self.events(chat, "note") if "check" not in e["text"]]

    STILL_RUNS = "The turn that runs now still works as before (auto). Stop ends it at once"

    def test_a_switch_before_the_engine_starts_counts_for_that_turn(self):
        runs = self.claude_that("")
        repo, _ = self.project()
        self.saves_slowly()
        for mode, runs_in in (("ask", "manual"), ("plan", "plan")):
            open(f"{self.home}/slow", "w").close()
            chat = self.in_project(repo, "hello", mode="auto")
            self.assertTrue(self.until(lambda: os.path.exists(f"{self.home}/saving"), seconds=20))
            os.remove(f"{self.home}/saving")
            self.switch(chat, mode)
            a = self.wait(chat, "idle", seconds=20)
            self.assertEqual((runs()[-1]["mode"], a["turn_mode"], self.notes(chat)), (runs_in, mode, []))

    def test_a_switch_counts_at_once_for_a_process_that_rests_while_vitals_works(self):
        runs = self.claude_that(self.BEHIND.replace("begin(), answer(\"It is green\")", """open("late.txt", "w").close(), begin(), answer("It is green")""") + """
if prompt == "later": until("answers")
if prompt in ("one", "later"): open("made.txt", "a").write(prompt), stay()
""")
        self.saves_slowly()
        repo, _ = self.project()
        self.checks(repo)
        gone = "What you set for this chat ended the command in the background: Watch the CI run"
        for when in ("in the turn", "in the check", "in the save"):
            with self.subTest(when):
                for name in ("go", "cfg-answers", "cfg-ends"): self.put(name, "")
                # One that is ended never gets to note its run.
                before, starts = len(runs()), len(self.starts())
                chat = self.in_project(repo, "later" if when == "in the turn" else "one")
                if when == "in the turn":
                    self.assertTrue(self.until(lambda: len(self.starts()) == starts + 1))
                    self.switch(chat, "ask")
                    self.assertEqual(self.notes(chat), [self.STILL_RUNS])
                    self.put("cfg-answers", "yes")
                self.assertTrue(self.until(lambda: self.agent(chat)["doing"].startswith("Checking")))
                pid, command = self.starts()[-1][0], self.read(f"{self.home}/cfg-command")
                if when == "in the check":
                    self.assertTrue(self.lives(pid))
                    self.switch(chat, "ask")
                # Whoever looks finds it gone, and the check still runs.
                if when != "in the save": self.assertEqual((self.lives(pid), self.lives(command), self.events(chat, "check")), (False, True, []))
                self.put("go", "0" if when == "in the save" else "1")
                self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
                if when == "in the save":
                    # Without a change there is nothing to save, and the save is over at once.
                    open(f"{repo}/mine.txt", "w").close()
                    open(f"{self.home}/slow", "w").close()
                    self.answer(chat, "two")
                    self.assertTrue(self.until(lambda: os.path.exists(f"{self.home}/saving"), seconds=20))
                    self.assertTrue(self.lives(pid))
                    began = time.time()
                    self.switch(chat, "ask")
                    self.assertEqual((self.lives(pid), self.lives(command)), (False, True))
                    self.assertLess(time.time() - began, 2)  # the save takes 4 seconds
                    self.wait(chat, "idle", seconds=20)
                    self.assertEqual(([(r["mode"], r["prompt"]) for r in runs()[before:]], self.notes(chat), self.lives(command)), ([("manual", "two")], [gone], False))
                    continue
                # It failed. Nothing is sent back, because that would need a new process and end the command.
                time.sleep(0.5)
                self.assertEqual((len(self.starts()), self.lives(command), [e["text"].partition(":")[0] for e in self.events(chat, "check")]), (starts + 1, True, ["Not proved"]))
                self.put("cfg-ends", "yes")
                self.wait(chat, "idle", seconds=10)
                self.assertEqual(([r["mode"] for r in runs()[before:]], self.events(chat, "held"), os.path.exists(f"{repo}/late.txt")), (["manual"], [], False))

    def test_failed_work_is_not_sent_back_when_that_would_end_a_command(self):
        """Only then, such as when the process that rests was started without trust, and the person gives it while the check runs."""
        self.claude_that(self.BEHIND + """
if prompt == "one": open("made.txt", "a").write("x"), stay()
""")
        repo, _ = self.project()
        self.checks(repo)
        # When nobody changes anything it is sent back, into the process that is there. Also in the first turn, which began without a conversation.
        for turn, trusts in ((1, False), (2, False), (2, True)):
            with self.subTest(turn=turn, trusts=trusts):
                self.put("go", "")
                chat = self.in_project(repo, "one" if turn == 1 else "hello")
                if turn == 2:
                    self.wait(chat, "idle")
                    self.answer(chat, "one")
                self.assertTrue(self.until(lambda: self.agent(chat)["doing"].startswith("Checking")))
                starts, pid, command = len(self.starts()), self.starts()[-1][0], self.read(f"{self.home}/cfg-command")
                if trusts: self.assertTrue(self.trust(chat, True))
                self.put("go", "1")
                self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
                self.assertEqual(["Sent back" in e["text"] for e in self.events(chat, "check")], [False] if trusts else [True, False])
                self.assertEqual((self.agent(chat)["turns"], self.lives(pid), self.lives(command), len(self.starts()), self.agent(chat)["behind"]), (turn, True, True, starts, 1))

    def test_failed_work_goes_to_no_login_that_was_removed_since(self):
        """The conversation moved to the other login in this turn, and the person removes that one while the check runs."""
        self.claude_that(self.BEHIND + """
if prompt == "full": say(type="rate_limit_event", rate_limit_info={"status": "allowed", "unifiedWindows": {"five_hour": {"utilization": 0.99, "resetsAt": int(time.time()) + 9000}}})
if "one" in prompt: open("made.txt", "a").write("x"), stay()
""")
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": n, "kind": "claude", "config_dir": f"{self.home}/{n}"} for n in ("cfg", "spare")], f)
        self.again(f"{self.home}/fake-claude")
        repo, _ = self.project()
        self.checks(repo)
        chat = self.in_project(repo, "full")
        self.assertEqual(self.wait(chat, "idle")["session_account"], "cfg")
        self.answer(chat, "one")
        self.assertTrue(self.until(lambda: self.agent(chat)["doing"].startswith("Checking")))
        self.assertEqual(self.agent(chat)["session_account"], "spare")
        command = self.read(f"{self.home}/spare-command")
        self.assertEqual(self.call("DELETE", "/api/accounts/spare")[0], 200)
        self.put("go", "1")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        self.assertEqual((["Sent back" in e["text"] for e in self.events(chat, "check")], self.lives(command)), ([False], True))

    def trust(self, chat, yes):
        return self.call("POST", f"/api/agents/{chat}/trust", {"trust": yes, "seen": self.call("GET", f"/api/agents/{chat}/trust")[1]["seen"]})[1]["on"]

    def test_when_trust_is_taken_back_the_chat_names_every_turn_that_still_has_it(self):
        self.claude_that(self.HEARS + """
open(folder + "-starts", "a").write(f"{os.getpid()}\\n")
if prompt == "later": until("answers")
""")
        (repo, _), (elsewhere, _) = self.project(), self.project()
        lead = self.in_project(repo, "hello")
        self.wait(lead, "idle")
        self.assertTrue(self.trust(lead, True))
        still = lambda: [e["text"] for e in self.events(lead, "note") if "still works as before" in e["text"] or "Still at work" in e["text"]]
        for name, where, more in (("painter", repo, {"parent": lead}), ("writer", repo, {}), ("asks", repo, {"mode": "ask"}), ("other", elsewhere, {})):
            self.in_project(where, "later", name=name, **more)
        self.assertTrue(self.until(lambda: len(self.starts()) == 5))
        self.assertFalse(self.trust(lead, False))
        named = "Still at work as before, until their turn ends: painter (trusted), writer (trusted)"
        self.assertEqual(still(), [named])
        self.assertTrue(self.trust(lead, True))
        self.answer(lead, "later")
        self.assertTrue(self.until(lambda: len(self.starts()) == 6))
        self.assertFalse(self.trust(lead, False))
        self.assertEqual(still()[1:], ["The turn that runs now still works as before (trusted). Stop ends it at once", named])
        self.put("cfg-answers", "yes")
        self.wait(lead, "idle")

    def test_after_the_answer_neither_the_check_nor_a_repair_has_more_than_was_picked(self):
        runs = self.claude_that(self.HEARS + """
open(folder + "-starts", "a").write(f"{os.getpid()}\\n")
if prompt != "hello": open("made.txt", "a").write("x")
if prompt == "later": until("answers")
""")
        repo, _ = self.project()
        self.checks(repo)
        modes = lambda: [r["mode"] for r in runs()[before:]]
        for mode, then in (("ask", ["auto"] + ["manual"] * 3), ("plan", ["auto"])):
            self.put("go", "")
            before, chat = len(runs()), self.in_project(repo, "one")
            self.assertTrue(self.until(lambda: self.agent(chat)["doing"].startswith("Checking")))
            self.switch(chat, mode)
            self.assertEqual(self.notes(chat), [])
            self.put("go", "1")
            self.assertEqual((self.wait(chat, "idle", seconds=20)["proof"], modes()), ("not_proved", then))
        # Set while it worked. Then a check would be a command that the chat may not run, so the next turn makes up for it.
        self.put("go", "0")
        before, starts, chat = len(runs()), len(self.starts()), self.in_project(repo, "later")
        self.assertTrue(self.until(lambda: len(self.starts()) == starts + 1))
        self.switch(chat, "plan")
        self.assertEqual(self.notes(chat), [self.STILL_RUNS])
        self.put("cfg-answers", "yes")
        self.assertEqual((self.wait(chat, "idle", seconds=20)["proof"], self.events(chat, "check")), ("no_check", []))
        self.switch(chat, "auto")
        self.answer(chat, "hello")
        self.assertTrue(self.until(lambda: self.agent(chat)["proof"] == "proved"))
        self.assertEqual(modes(), ["auto", "auto"])

    def test_a_command_that_ends_just_before_a_switch_is_not_forgotten(self):
        """Claude Code had no time to say that it ended."""
        runs = self.claude_that(self.BEHIND.replace("command.poll() is not None:", "command.poll() is not None and False:") + """
if prompt == "one": stay()
""")
        chat = self.new("one")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        command = self.read(f"{self.home}/cfg-command")
        self.put("cfg-ends", "yes")
        self.assertTrue(self.until(lambda: not self.lives(command)))
        self.switch(chat, "ask")
        self.assertTrue(self.until(lambda: len(runs()) == 1))
        self.assertEqual((self.wait(chat, "idle")["behind"], runs()[-1]["mode"], [e["text"] for e in self.events(chat, "woke")]), (0, "manual", ["The command in the background ended: Watch the CI run"]))

    def test_a_new_process_that_goes_on_gets_no_more_than_the_old_one_had(self):
        """The chat is in `auto`, but its turn was asked for by an agent in `ask`. Then the project is trusted no longer."""
        runs = self.claude_that(self.BEHIND + """
seen["told"] = told
if prompt == "one": stay()
""")
        repo, _ = self.project()
        asks, chat = [self.in_project(repo, "hello", mode=mode) for mode in ("ask", "auto")]
        for id in (asks, chat): self.wait(id, "idle")
        trust = lambda yes: self.call("POST", f"/api/agents/{chat}/trust", {"trust": yes, "seen": self.call("GET", f"/api/agents/{chat}/trust")[1]["seen"]})[1]["on"]
        self.assertTrue(trust(True))
        self.answer(chat, "one", **{"from": asks})
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        self.assertFalse(trust(False))
        before = len(runs())
        self.put("cfg-ends", "yes")
        self.wait(chat, "idle", seconds=10)
        self.assertEqual(([run["mode"] for run in runs()[before:]], self.agent(chat)["mode"], self.agent(chat)["turn_mode"]), (["manual"], "auto", "ask"))

    def test_only_the_person_ends_a_command_in_the_background(self):
        self.claude_that(self.BEHIND + "stay()")
        chat, other = self.new("go"), self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"] and self.agent(other)["answered"]))
        self.call("POST", f"/api/agents/{other}/stop")
        self.wait(other, "stopped", seconds=10)
        self.assertEqual(self.agent(other)["doing"], "Stopped the command in the background: Watch the CI run")
        chat = self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        command, (pid, _) = self.read(f"{self.home}/cfg-command"), self.starts()[-1]
        self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"effort": "low"})[0], 200)
        self.answer(chat, "Use dots", **{"from": other})
        time.sleep(1)
        self.assertEqual((self.agent(chat)["turns"], self.lives(pid), self.lives(command)), (1, True, True))
        self.answer(chat, "Use cents")
        said = lambda: sorted(e["text"] for e in self.events(chat, "say"))
        self.assertTrue(self.until(lambda: len(said()) == 3 and self.agent(chat)["answered"]))
        self.assertEqual((self.lives(pid), self.lives(command), self.starts()[-1][1]), (False, False, "low"))
        self.assertIn("What you set for this chat ended the command in the background: Watch the CI run", [e["text"] for e in self.events(chat, "note")])
        # Each of them once, the other agent's in the turn of the person's.
        self.assertEqual({t.split("\n")[-1].replace("The answer to ", "") for t in said()}, {"go", "Use cents", "Use dots"})
        self.assertEqual([e["text"] for e in self.events(chat, "user") + self.events(chat, "read")], ["go", "Use cents", "Use dots"])

    def test_a_message_goes_to_a_new_process_when_the_one_behind_an_answer_dies_before_it_reads_it(self):
        runs = self.claude_that(self.BEHIND + """
if prompt == "go": stay()
""")
        chat = self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        command = self.read(f"{self.home}/cfg-command")
        self.put("cfg-dies", "yes")
        self.answer(chat, "Use cents")
        self.wait(chat, "idle")
        self.assertEqual((self.said(chat), [r["prompt"] for r in runs()], len(self.starts())), ([("user", "go"), ("user", "Use cents")], ["Use cents"], 2))
        self.assertEqual((self.agent(chat)["turns"], self.agent(chat)["behind"], self.kinds(chat).count("error"), self.lives(command)), (2, 0, 0, False))
        self.assertIn("The end of Claude Code ended the command in the background: Watch the CI run", [e["text"] for e in self.events(chat, "note")])

    def test_no_process_stays_behind_an_answer(self):
        self.claude_that(self.BEHIND + "stay()")
        # The command ends, and Claude Code does not go on.
        chat = self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        self.put("cfg-ends-quietly", "yes")
        self.wait(chat, "idle", seconds=30)
        self.assertEqual((self.agent(chat)["doing"], self.lives(self.starts()[-1][0])), ("The command in the background ended: Watch the CI run", False))
        self.put("cfg-ends-quietly", "")
        # Vitals closes, or is killed. Also once the command has outlived its process, because the chat may do less.
        for end, less in (("terminate", False), ("kill", False), ("terminate", True), ("kill", True)):
            chat = self.new("go")
            self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
            left = [self.starts()[-1][0], self.read(f"{self.home}/cfg-command")]
            if less:
                self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"mode": "plan"})[0], 200)
                self.assertEqual([self.lives(x) for x in left], [False, True])
            getattr(self.proc, end)(), self.proc.wait(20)
            self.assertTrue(self.until(lambda: not any(map(self.lives, left)), seconds=10))
            self.again(f"{self.home}/fake-claude")
            a = self.agent(chat)
            self.assertEqual((a["state"], a["cut_off"], a["answered"]), ("idle", False, False), a["doing"])
            self.assertIn("the command in the background: Watch the CI run", a["doing"])

    def test_a_stop_for_the_persons_next_message_leaves_the_helpers_at_work(self):
        self.claude_that(self.BEHIND + """
if prompt == "lead": behind("Watch the CI run"), until("never")
if prompt.startswith("help"): until("never")
""")
        lead = self.new("lead")
        self.wait(lead, "working")
        helpers = [self.helper(lead, f"help {n}") for n in range(3)]
        for id in helpers: self.wait(id, "working")
        self.assertTrue(self.until(lambda: self.agent(lead)["behind"] == 1))
        self.answer(lead, "Use cents")
        time.sleep(0.5)
        self.assertEqual(self.agent(lead)["turns"], 1)
        self.call("POST", f"/api/agents/{lead}/stop?only=turn")
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2 and self.agent(lead)["state"] == "idle", seconds=20))
        self.assertEqual(self.said(lead), [("user", "lead"), ("user", "Use cents")])
        self.assertEqual([e["text"] for e in self.events(lead, "stopped")], ["Put aside for your message. The work goes on after it. That also ended the command in the background: Watch the CI run"])
        self.assertEqual({self.agent(id)["state"] for id in helpers}, {"working"})
        # With nothing of the person's waiting it stops them too, as before.
        time.sleep(3)
        self.answer(lead, "lead")
        self.wait(lead, "working")
        self.call("POST", f"/api/agents/{lead}/stop?only=turn")
        for id in [lead, *helpers]: self.wait(id, "stopped", seconds=20)

    def test_a_stop_for_the_persons_next_message_keeps_what_others_sent(self):
        runs = self.claude_that(self.HEARS + """
if prompt == "lead": print(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "On it"}]}}), flush=True), until("never")
if prompt.startswith("help"): print(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Result of " + prompt}]}}), flush=True)
""")
        lead = self.new("lead")
        self.wait(lead, "working")
        helpers = [self.helper(lead, f"help {n}") for n in range(2)]
        for id in helpers: self.wait(id, "idle")
        self.assertTrue(self.until(lambda: "message" in self.kinds(lead) and "say" in self.kinds(lead)))
        other = self.new("other")
        self.wait(other, "idle")
        self.answer(lead, "Use dots", **{"from": other}), self.answer(lead, "Use cents")
        before = len(runs())
        self.call("POST", f"/api/agents/{lead}/stop?only=turn")
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 4 and self.agent(lead)["state"] == "idle", seconds=20))
        # The person's comes first, and each of the others once.
        self.assertEqual([e["why"] for e in self.events(lead, "user")], ["you", "you", "helpers", other])
        prompts = [r["prompt"] for r in runs()[before:]]
        self.assertEqual((prompts[0], prompts[2], len(prompts)), ("Use cents", "Use dots", 3))
        self.assertTrue("Your helpers are done" in prompts[1] and "Result of help 0" in prompts[1] and "Result of help 1" in prompts[1], prompts[1])

    def test_after_an_answer_another_account_takes_over_the_newest_message(self):
        for when in ("unread", "read", "begun"):
            for copies in (False, True):
                with self.subTest(when=when, copies=copies):
                    runs = self.claude_that(self.BEHIND + """
when = %r
if folder.endswith("cfg"):
    threading.Thread(target=listen, daemon=True).start()
    command = subprocess.Popen(["sleep", "600"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    open(folder + "-command", "w").write(str(command.pid))
    behind("Watch the CI run"), answer("The answer to go")
    note = came.get()
    begin()
    if when != "unread": say(type="user", isReplay=True, uuid=note["uuid"], message=note["message"])
    if when == "begun": say(type="assistant", message={"content": [{"type": "text", "text": "Half of it"}]})
    say(type="result", is_error=True, result="You've hit your limit"), p.kill(), sys.exit(1)
seen["resumed"] = "--resume" in args
threading.Thread(target=listen, daemon=True).start()
try: seen["note"] = came.get(timeout=1)["message"]["content"]
except queue.Empty: pass
""" % when)
                    with open(f"{self.home}/accounts.json", "w") as f:
                        json.dump([{"id": n, "kind": "claude", "config_dir": f"{self.home}/{n}"} for n in ("cfg", "spare")], f)
                    os.makedirs(f"{self.home}/cfg/projects/-tmp", exist_ok=True)
                    self.put("cfg/projects/-tmp/11111111-2222-4333-8444-555555555555.jsonl", '{"type":"user","message":{"role":"user","content":"go"}}\n' if copies else "")
                    if os.path.exists(f"{self.home}/health.json"): os.remove(f"{self.home}/health.json")
                    self.again(f"{self.home}/fake-claude")
                    chat = self.new("go")
                    self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
                    self.answer(chat, "Use cents")
                    a = self.wait(chat, "idle", seconds=20)
                    self.assertEqual((a["account"], a["turns"], a["behind"], self.said(chat)), ("spare", 2, 0, [("user", "go"), ("user", "Use cents")]))
                    self.assertFalse(self.lives(self.read(f"{self.home}/cfg-command")))
                    (run,) = runs()
                    self.assertEqual((run["resumed"], run.get("note")), (copies, None))
                    if copies: self.assertEqual(run["prompt"].split(".")[0], "The usage limit of the account ended your turn here" if when == "begun" else "Use cents")
                    else:
                        told, asked = run["prompt"].split("The request now:\n")
                        self.assertEqual((asked, told.count("The answer to go"), told.count("Half of it")), ("Use cents", 1, int(when == "begun")), told)

    def test_a_message_waits_for_a_claude_that_is_silent_for_long_and_nothing_stays_behind_it(self):
        self.claude_that(self.BEHIND + """
threading.Thread(target=listen, daemon=True).start()
command = subprocess.Popen(["sleep", "600"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
open(folder + "-command", "w").write(str(command.pid))
behind("Watch the CI run"), answer("The answer to go")
note = came.get()
# As while it compacts.
time.sleep(13)
begin(), say(type="user", isReplay=True, uuid=note["uuid"], message=note["message"]), answer("The answer to " + note["message"]["content"])
until("goes")
behind(), begin(), answer("Done")
""")
        chat = self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        command = self.read(f"{self.home}/cfg-command")
        self.answer(chat, "Use cents")
        self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == 2 and self.agent(chat)["answered"], seconds=20))
        self.assertEqual((len(self.starts()), self.lives(command), [e["text"] for e in self.events(chat, "note") if "ended" in e["text"]]), (1, True, []))
        # It ends by itself and leaves the command behind.
        self.put("cfg-goes", "yes")
        self.wait(chat, "idle", seconds=20)
        self.assertEqual(([e["text"] for e in self.events(chat, "say")], self.lives(command)), (["The answer to go", "The answer to Use cents", "Done"], False))

    def test_a_message_goes_to_no_login_that_the_person_removed(self):
        self.claude_that(self.BEHIND + """
open(folder + "-asked", "a").write(prompt + "\\n")
say(type="rate_limit_event", rate_limit_info={"status": "allowed", "unifiedWindows": {"five_hour": {"utilization": 0.99, "resetsAt": int(time.time()) + 9000}}})
stay()
""")
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": n, "kind": "claude", "config_dir": f"{self.home}/{n}"} for n in ("cfg", "spare")], f)
        self.again(f"{self.home}/fake-claude")
        chat = self.new("go")
        self.assertTrue(self.until(lambda: self.agent(chat)["answered"]))
        # A new turn would go to the other one, because this one is nearly full. The process that is there keeps its own, and the chat says so.
        self.answer(chat, "Use cents")
        self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == 2 and self.agent(chat)["answered"]))
        self.assertEqual((self.agent(chat)["account"], [e["text"] for e in self.events(chat, "note") if "spare" in e["text"]], os.path.exists(f"{self.home}/spare-asked")), ("cfg", [], False))
        command = self.read(f"{self.home}/cfg-command")
        other = self.new("other")
        self.assertTrue(self.until(lambda: self.agent(other)["answered"]))
        self.assertEqual(self.call("DELETE", "/api/accounts/cfg")[0], 200)
        self.answer(chat, "Use dots", **{"from": other})
        time.sleep(1)
        self.assertEqual((self.agent(chat)["turns"], self.lives(command)), (2, True))
        self.answer(chat, "And round up")
        self.assertTrue(self.until(lambda: self.agent(chat)["turns"] >= 3 and self.agent(chat)["answered"]))
        self.assertEqual((self.agent(chat)["account"], self.lives(command)), ("spare", False))
        self.assertIn("The end of its login ended the command in the background: Watch the CI run", [e["text"] for e in self.events(chat, "note")])
        self.assertEqual(self.read(f"{self.home}/cfg-asked").split(), ["go"])

    def saves_slowly(self):
        """The next save that finds a change takes 4 seconds once there is a file `slow`. It is called `saving` from then on."""
        with open(f"{self.home}/system/git", "w") as f:
            f.write(f"""#!/bin/sh
case " $* " in *" --exec-path "*) echo {self.home}/system; exit;; *" write-tree "*) if [ -e {self.home}/slow ]; then mv {self.home}/slow {self.home}/saving; sleep 4; fi;; esac
exec {shutil.which('git')} "$@"
""")
        os.chmod(f"{self.home}/system/git", 0o755)

    def test_while_the_project_is_saved_before_a_turn_it_says_so_and_a_stop_is_heard(self):
        repo, _ = self.project()
        self.saves_slowly()
        for stop in (True, False):
            open(f"{self.home}/slow", "w").close()
            chat = self.in_project(repo, "step")
            self.assertTrue(self.until(lambda: os.path.exists(f"{self.home}/saving"), seconds=20))
            os.remove(f"{self.home}/saving")
            a = self.agent(chat)
            self.assertEqual((a["state"], a["phase"], a["doing"]), ("queued", "prepares", "Saving the state of the project first"))
            if stop:
                self.call("POST", f"/api/agents/{chat}/stop")
                self.assertTrue(self.until(lambda: self.agent(chat)["state"] == "stopped", seconds=2))
                time.sleep(4.5)  # until the save is over
                self.assertEqual((self.agent(chat)["state"], self.agent(chat)["doing"]), ("stopped", "Stopped before it started"))
                self.assertEqual(self.events(chat, "status"), [])
            else:
                self.assertEqual(self.wait(chat, "idle")["phase"], "")

    def test_a_helper_whose_start_takes_long_does_not_wait_for_a_slot(self):
        repo, _ = self.project()
        lead = self.wait(self.new("step"), "idle")["id"]
        with open(f"{self.home}/system/git", "w") as f:  # a busy computer: the very first look at the project takes 4 seconds
            f.write(f"""#!/bin/sh
case " $* " in *" --show-toplevel "*) if mv {self.home}/slow {self.home}/looking; then sleep 4; fi 2>/dev/null;; esac
exec {shutil.which('git')} "$@"
""")
        os.chmod(f"{self.home}/system/git", 0o755)
        open(f"{self.home}/slow", "w").close()
        id = self.helper(lead, "step", dir=repo)
        self.assertTrue(self.until(lambda: os.path.exists(f"{self.home}/looking"), seconds=20))
        a = self.agent(id)
        self.assertEqual((a["state"], a["phase"], a["doing"]), ("queued", "prepares", "Starting"))
        ok, said = self.tool(lead, "list_agents", {})
        self.assertIn(f"{id} step: working, Starting", said)
        self.wait(id, "idle")

    def test_a_ctrl_c_for_a_message_between_the_answer_and_the_check_is_not_lost(self):
        repo, _ = self.project()
        self.saves_slowly()  # the one save after the answer
        self.claude_that(self.HEARS + f"""
sys.stdout.flush()
if prompt == "lead": open("work.txt", "a").write("x"), until("go"), open({self.home!r} + "/slow", "w").close()
""")
        chat = self.in_project(repo, "first")
        self.wait(chat, "idle")
        self.assertEqual(self.call("POST", f"/api/agents/{chat}/check", {"command": "false"})[0], 200)
        self.answer(chat, "lead")
        self.wait(chat, "working")
        self.answer(chat, "Use cents")
        self.put("cfg-go", "yes")
        self.assertTrue(self.until(lambda: os.path.exists(f"{self.home}/saving"), seconds=20))
        self.assertEqual(self.call("POST", f"/api/agents/{chat}/stop?only=turn")[1]["note"], "It reads your message now, then goes on with its work")
        self.assertTrue(self.until(lambda: ("user", "Use cents") in self.said(chat) and self.agent(chat)["state"] == "idle", seconds=20))
        self.assertEqual(self.said(chat), [("user", "first"), ("user", "lead"), ("user", "Use cents")])
        # The check of what the turn before had changed comes after the message, though that changed nothing.
        self.assertTrue(self.until(lambda: self.events(chat, "check") and self.agent(chat)["state"] == "idle"))
        order = [k for k in self.kinds(chat) if k in ("user", "check")]
        self.assertEqual(order[:4], ["user", "user", "user", "check"])

    def test_a_ctrl_c_right_after_the_waiting_message_was_read_stops_nothing(self):
        self.claude_that(self.HEARS + """
sys.stdout.flush()
if prompt.startswith("hear"): until("go"), hear(), until("never")
if prompt.startswith("ends"): until("go")
if prompt.startswith(("help", "Use")): until("never")
""")
        # Read in the turn that runs, and as a turn of its own because that one ended by itself.
        for prompt, kind in (("hear", "read"), ("ends", "user")):
            self.put("cfg-go", "")
            lead = self.new(prompt)
            self.wait(lead, "working")
            helper = self.helper(lead, "help")
            self.wait(helper, "working")
            press = lambda: self.call("POST", f"/api/agents/{lead}/stop?only=turn")[1]
            self.answer(lead, "Use cents")
            time.sleep(0.5)
            self.assertEqual(self.said(lead), [("user", prompt)])
            self.put("cfg-go", "yes")
            self.assertTrue(self.until(lambda: len(self.said(lead)) == 2))
            self.assertEqual(press(), {"note": "Your message is just being read. Ctrl+C again stops the agent and 1 helper", "spares": 1500})
            time.sleep(1.6)
            self.assertIn(self.agent(lead)["state"], ("queued", "working"))
            self.assertEqual((self.agent(helper)["state"], self.said(lead)), ("working", [("user", prompt), (kind, "Use cents")]))
            self.assertEqual(press(), {"note": "", "spares": 0})
            for id in (lead, helper): self.wait(id, "stopped", seconds=20)

    def test_a_message_of_the_person_costs_no_work(self):
        """The stand-in does and says what Claude Code 2.1.358 did: it moves its command to the background, or lets itself be cut off."""
        runs = self.claude_that(self.BEHIND + """
how = prompt.split()[-1]
sys.stdout.flush()
threading.Thread(target=listen, daemon=True).start()
if how == "help": until("never")
if prompt == "Use cents": answer("In cents then"), sys.exit(0)
if how in ("move", "old"):
    say(type="assistant", message={"content": [{"type": "tool_use", "id": "c1", "name": "Bash", "input": {"command": "npm test"}}]})
    say(type="system", subtype="task_started", task_id="t1", tool_use_id="c1", is_backgrounded=False)
command = subprocess.Popen(["sleep", "600"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
open(folder + "-command", "w").write(str(command.pid))
notes, wants = [], []
def reads():
    note = notes.pop()
    say(type="user", isReplay=True, uuid=note["uuid"], message=note["message"]), wants.append(note["message"]["content"])
def ended():
    say(type="user", message={"content": [{"type": "text", "text": "[Request interrupted by user]"}]})
    say(type="result", subtype="error_during_execution", is_error=True), begin()
while not wants or how == "late" and len(wants) < 2:
    item = came.get()
    if item is None: p.kill(), command.kill(), sys.exit(0)
    if item["type"] == "user":
        if "uuid" in item: notes.append(item)
        else: wants.append(item["message"]["content"])
        continue
    asks = item["request"]["subtype"]
    seen.setdefault("asked", []).append(asks)
    say(type="control_response", response={"subtype": "error" if how == "old" else "success", "request_id": item["request_id"]})
    if how == "old": continue
    if asks == "background_tasks":
        behind("npm test"), say(type="system", subtype="task_updated", task_id="t1", patch={"is_backgrounded": True})
        say(type="user", message={"content": [{"type": "tool_result", "tool_use_id": "c1", "content": "Moved to the background"}]})
    # The cut comes in the moment in which it has just read the message.
    if how == "late": reads()
    if asks == "interrupt": ended()
    if notes: reads()
seen["wants"] = wants
open(folder + "-seen", "w").write(json.dumps(seen))
answer("In cents then")
if how == "move": until("ends"), behind(), say(type="system", subtype="task_notification", summary="npm test completed"), begin(), answer("It is green")
""")
        for how, asked in (("move", ["background_tasks"]), ("cut", ["interrupt"]), ("late", ["interrupt"]), ("old", None)):
            with self.subTest(how=how):
                lead = self.new("work " + how)
                self.wait(lead, "working")
                helper = self.helper(lead, "help")
                self.wait(helper, "working")
                self.assertTrue(self.until(lambda: "session" in self.kinds(lead)))
                self.answer(lead, "Use cents")
                # The message alone moves a command. What it thinks is only cut off by Ctrl+C.
                if how != "move":
                    time.sleep(1)
                    self.assertEqual(self.said(lead), [("user", "work " + how)])
                    self.call("POST", f"/api/agents/{lead}/stop?only=turn")
                if how != "old":
                    self.assertTrue(self.until(lambda: "In cents then" in [e["text"] for e in self.events(lead, "say")], seconds=10))
                    seen = json.loads(self.read(f"{self.home}/cfg-seen"))
                    self.assertEqual((seen["asked"], self.said(lead)), (asked, [("user", "work " + how), ("read", "Use cents")]))
                    self.assertTrue("Then go on with the work you were at" in seen["wants"][0] and seen["wants"][0].endswith("Use cents"), seen["wants"])
                    if how == "late": self.assertIn("That was no order to stop", seen["wants"][1])
                if how == "move":
                    # The command runs on, and its result comes once.
                    self.assertTrue(self.until(lambda: self.agent(lead)["answered"]))
                    self.assertEqual((self.agent(lead)["behind_what"], self.lives(self.read(f"{self.home}/cfg-command"))), ("npm test", True))
                    self.put("cfg-ends", "yes")
                if how == "old":
                    # Its turn has to end for the message. The next one knows that there was work.
                    self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2, seconds=20))
                    self.assertEqual([(e["why"], e["text"]) for e in self.events(lead, "stopped")], [("next", "Put aside for your message. The work goes on after it")])
                self.wait(lead, "idle", seconds=20)
                self.assertEqual((self.agent(lead)["turns"], self.agent(helper)["state"], self.agent(lead)["failed_steps"]), (2 if how == "old" else 1, "working", 0))
                self.assertEqual([e["text"] for e in self.events(lead, "say")], ["In cents then", "It is green"][:2 if how == "move" else 1])
                if how != "old": self.assertEqual(self.events(lead, "stopped") + self.events(lead, "error"), [])

    def test_a_message_that_waits_is_kept_when_vitals_is_killed_between_two_turns(self):
        """Within the few milliseconds after the end of a turn, before the message has begun its own."""
        runs = self.claude_that(self.HEARS + """
if prompt == "deaf": sys.stdout.flush(), until("go")
if prompt == "fail": sys.stdout.flush(), until("go"), print(json.dumps({"type": "result", "is_error": True, "result": "It broke"}), flush=True), p.kill(), sys.exit(1)
""")
        for words, end in (("deaf", "done"), ("fail", "error")):
            with self.subTest(words):
                self.put("cfg-go", "")
                chat = self.new(words)
                self.assertTrue(self.until(lambda: "session" in self.kinds(chat)))
                self.assertEqual(self.call("POST", f"/api/agents/{chat}", {"effort": "low"})[0], 200)
                self.answer(chat, "Use cents")
                before, stop = len(runs()), time.time() + 20
                self.put("cfg-go", "yes")
                with open(f"{self.home}/agents/{chat}/events.jsonl") as f:
                    text = f.read()
                    while f'"kind":"{end}"' not in text and time.time() < stop: text += f.read()
                self.proc.kill()
                self.again(f"{self.home}/fake-claude")
                a = self.agent(chat)
                self.assertEqual((a["cut_off"], a["turns"], a["doing"]), (True, 1, "Vitals stopped before it read your last message. It can go on from here."))
                self.assertEqual(self.call("POST", f"/api/agents/{chat}/continue")[0], 200)
                self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == 2 and self.agent(chat)["state"] == "idle"))
                self.answer(chat, "Thanks")
                self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == 3 and self.agent(chat)["state"] == "idle"))
                self.assertEqual([run["prompt"].count("Use cents") for run in runs()[-2:]], [1, 0], runs()[before:])

    def test_a_request_that_claude_never_began_with_goes_along_with_the_next_ones(self):
        """It hangs before its first line, twice, and once more after a restart of Vitals."""
        self.claude_that(self.HEARS)
        fake = f"{self.home}/fake-claude"
        body = self.read(fake)
        slow = 'open({0!r}, "a").write(json.dumps(told) + "\\n")\nimport os, time\nif told.startswith("BIG") or os.path.exists({1!r}): time.sleep(600)\n'.format(f"{self.home}/told", f"{self.home}/hangs")
        with open(fake, "w") as f: f.write(body.replace("# What the person wrote", slow + "# What the person wrote", 1))
        told = lambda: [json.loads(line) for line in self.read(f"{self.home}/told").splitlines()]
        chat = self.new("Hello")
        self.wait(chat, "idle")
        # What the person ran before it stays with it, and is never said twice.
        self.assertEqual(self.call("POST", f"/api/agents/{chat}/run", {"command": "echo a$((40 + 2))b"})[0], 200)
        self.assertTrue(self.until(lambda: self.events(chat, "ran")))
        self.answer(chat, "BIG TASK")
        self.assertTrue(self.until(lambda: len(told()) == 2))
        big = told()[1]
        self.assertTrue(big.startswith("BIG TASK\n\n[Vitals: ") and big.endswith("a42b\n(exit status 0)"), big)
        self.put("hangs", "yes")
        for i, words in enumerate(("Use cents", "Use dots")):
            time.sleep(3.5 * i)  # so soon after the last one Ctrl+C does nothing
            self.answer(chat, words)
            self.call("POST", f"/api/agents/{chat}/stop?only=turn")
            self.assertTrue(self.until(lambda: len(told()) == 3 + i, seconds=15))
        earlier = "You may not have read these earlier messages yet. Do what the person asks in them as well, unless it is done or a newer one takes it back:\n\n"
        self.assertEqual(told()[2:], [f"{earlier}{big}\n\nThe newest message:\nUse cents", f"{earlier}{big}\n\nUse cents\n\nThe newest message:\nUse dots"])
        self.proc.kill(), self.proc.wait(20)
        os.remove(f"{self.home}/hangs")
        os.environ["VITALS_CLAUDE"] = fake
        try: self.start()
        finally: del os.environ["VITALS_CLAUDE"]
        self.assertEqual(self.call("POST", f"/api/agents/{chat}/continue")[0], 200)
        self.wait(chat, "idle")
        last = told()[-1]
        self.assertTrue(last.index("BIG TASK") < last.index("Use cents") < last.index("Use dots"), last)
        self.assertEqual([last.count(words) for words in ("BIG TASK", "a42b", "Use cents", "Use dots")], [1, 1, 1, 1], last)

    def test_a_turn_that_fails_at_its_start_forgets_nothing_that_was_put_aside_for_it(self):
        """The person sees that their message failed, and sends it again. What they had asked for before it they take for kept."""
        self.claude_that(self.HEARS + """
open(folder + "-told", "a").write(json.dumps(told) + "\\n")
if prompt == "paint": print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "c1", "name": "Bash", "input": {"command": "npm test"}}]}}))
sys.stdout.flush()
if prompt in ("paint", "draw"): until("never")
if prompt.endswith("In blue"): print(json.dumps({"type": "result", "is_error": True, "result": "It broke"}), flush=True), p.kill(), sys.exit(1)
""")
        told = lambda: [json.loads(line) for line in self.read(f"{self.home}/cfg-told").splitlines()]
        for words, kept in (("paint", "Running npm test"), ("draw", "draw")):
            with self.subTest(words):
                chat = self.new(words)
                self.assertTrue(self.until(lambda: ("tool" if words == "paint" else "session") in self.kinds(chat)))
                self.answer(chat, "In blue")
                self.call("POST", f"/api/agents/{chat}/stop?only=turn")
                self.wait(chat, "failed", seconds=20)
                self.answer(chat, "Again")
                self.wait(chat, "idle")
                self.assertTrue(kept in told()[-1] and told()[-1].endswith("Again") and "In blue" not in told()[-1], told()[-1])
                self.answer(chat, "Next")
                self.wait(chat, "idle")
                self.assertEqual(told()[-1], "Next")

    def test_what_was_lost_when_claude_had_to_be_ended_is_told_to_the_next_turn(self):
        """One that goes on writing is not ended. One that says nothing any more is, and the next turn hears what that ended."""
        runs = self.claude_that(self.BEHIND + """
how = prompt.split()[-1]
sys.stdout.flush()
threading.Thread(target=listen, daemon=True).start()
seen["told"] = told
if how == "cents": answer("In cents then"), open(folder + "-seen", "w").write(json.dumps(seen)), sys.exit(0)
piece = lambda text: say(type="stream_event", event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": text}})
if how == "hangs":
    behind("Watch the CI run")
    say(type="assistant", message={"content": [{"type": "tool_use", "id": "c1", "name": "Bash", "input": {"command": "npm test"}}]})
say(type="stream_event", event={"type": "message_start"}), piece("The lamp "), piece("went out")
note = came.get()
while came.get()["type"] != "control_request": pass
if how == "hangs": until("never")
for i in range(8): time.sleep(0.5), piece(" and on")
answer("The lamp went out and on")
say(type="user", isReplay=True, uuid=note["uuid"], message=note["message"]), begin(), answer("In cents then"), sys.exit(0)
""")
        for how in ("writes", "hangs"):
            chat = self.new("work " + how)
            self.assertTrue(self.until(lambda: self.agent(chat)["state"] == "working" and "session" in self.kinds(chat)))
            time.sleep(1)
            self.answer(chat, "Use cents")
            self.call("POST", f"/api/agents/{chat}/stop?only=turn")
            self.assertTrue(self.until(lambda: "In cents then" in [e["text"] for e in self.events(chat, "say")], seconds=20))
            says, stops = [e["text"] for e in self.events(chat, "say")], [e["text"] for e in self.events(chat, "stopped")]
            if how == "writes":
                self.assertEqual((says, stops), (["The lamp went out and on", "In cents then"], []))
                continue
            self.assertEqual((says, len(stops)), (["The lamp went out", "In cents then"], 1))
            self.assertTrue(stops[0].startswith("Put aside for your message") and "Watch the CI run" in stops[0], stops)
            told = json.loads(self.read(f"{self.home}/cfg-seen"))["told"]
            for part in ("npm test", "Watch the CI run", "The lamp went out", "Then go on with the work you were at"): self.assertIn(part, told)

    def test_a_hasty_second_ctrl_c_stops_nothing(self):
        self.claude_that(self.HEARS + """
print(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "On it"}]}}), flush=True)
# After a full stop the next message can bring the report of the stopped helper in front.
if prompt.rsplit("The newest message:\\n", 1)[-1].startswith(("work", "help")): until("never")
""")
        lead = self.new("work")
        self.wait(lead, "working")
        # Before it has said or done anything the next turn would get this prompt too.
        self.assertTrue(self.until(lambda: "say" in self.kinds(lead)))
        helper = self.helper(lead, "help")
        self.wait(helper, "working")
        press = lambda: self.call("POST", f"/api/agents/{lead}/stop?only=turn")[1]
        self.answer(lead, "work with cents")
        ends = {"note": "It reads your message now, then goes on with its work", "spares": 3000}
        again = {"note": "Your message has started. Ctrl+C again stops the agent and 1 helper", "spares": 0}
        # While the turn still ends, and after the message has begun.
        self.assertEqual(press(), ends)
        self.assertIn(press(), (ends, again))
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2 and self.agent(lead)["state"] == "working", seconds=10))
        self.assertEqual(press(), again)
        time.sleep(1)
        self.assertEqual((self.agent(lead)["state"], self.agent(helper)["state"], self.said(lead)), ("working", "working", [("user", "work"), ("user", "work with cents")]))
        # `s` and `vitals stop` mean all of it at any time, and so does the next one after that.
        time.sleep(2.5)
        self.assertEqual(press(), {"note": "", "spares": 0})
        for id in (lead, helper): self.wait(id, "stopped", seconds=20)
        self.answer(lead, "work"), self.wait(lead, "working"), self.answer(lead, "work with dots")
        helper = self.helper(lead, "help")
        self.wait(helper, "working")
        press()
        self.assertTrue(self.until(lambda: self.agent(lead)["doing"] and self.agent(lead)["turns"] == 4, seconds=10))
        self.call("POST", f"/api/agents/{lead}/stop")
        for id in (lead, helper): self.wait(id, "stopped", seconds=20)

    def test_a_yes_that_was_written_before_a_question_does_not_answer_it(self):
        runs = self.claude_that(self.HEARS + """
until("go")
step = {"tool_name": "Bash", "input": {"command": "touch x"}, "tool_use_id": "t"}
seen["answer"] = json.loads(ask(3, "tools/call", {"name": "allow_step", "arguments": step})["content"][0]["text"])["behavior"]
hear()
""")
        chat = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "go", "mode": "ask"})[1]["id"]
        self.wait(chat, "working")
        self.answer(chat, "yes")
        time.sleep(0.5)
        self.put("cfg-go", "yes")
        question = self.wait(chat, "needs_you")["question"]
        time.sleep(0.5)
        self.assertEqual((self.agent(chat)["state"], self.agent(chat)["question"]), ("needs_you", question))
        self.answer(chat, "no", question=question)
        self.wait(chat, "idle")
        self.assertEqual((runs()[0]["answer"], runs()[0]["notes"], self.said(chat)), ("deny", ["yes"], [("user", "go"), ("read", "yes")]))

    def test_a_ctrl_c_for_a_message_leaves_an_open_step_to_the_person(self):
        """The step runs once after the yes, and then the message is read. Claude Code would drop the step when it is told to stop meanwhile."""
        runs = self.claude_that(self.BEHIND + """
threading.Thread(target=listen, daemon=True).start()
until("go")
say(type="assistant", message={"content": [{"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": "touch x"}}]})
until("asks")
step = {"tool_name": "Bash", "input": {"command": "touch x"}, "tool_use_id": "t"}
seen["answer"] = json.loads(ask(3, "tools/call", {"name": "allow_step", "arguments": step})["content"][0]["text"])["behavior"]
got = []
while came.qsize() or not any(i["type"] == "user" for i in got): got.append(came.get())
seen["cut"] = [i["request"] for i in got if i["type"] == "control_request"]
note = next(i for i in got if i["type"] == "user")
say(type="user", message={"content": [{"type": "tool_result", "tool_use_id": "t", "content": "done"}]})
say(type="user", isReplay=True, uuid=note["uuid"], message=note["message"])
""")
        for early in (False, True):
            self.put("cfg-go", ""), self.put("cfg-asks", "")
            chat = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "go", "mode": "ask"})[1]["id"]
            self.wait(chat, "working")
            self.answer(chat, "Use cents")
            self.put("cfg-go", "yes")
            press = lambda: self.call("POST", f"/api/agents/{chat}/stop?only=turn")[1]["note"]
            # The step is there, and only then its question.
            self.assertTrue(self.until(lambda: "tool" in self.kinds(chat)))
            if early: press()
            self.put("cfg-asks", "yes")
            question = self.wait(chat, "needs_you")["question"]
            if not early: self.assertEqual(press(), "It reads your message after your answer to its question")
            time.sleep(6)
            a = self.agent(chat)
            self.assertEqual((a["state"], a["question"], self.said(chat)), ("needs_you", question, [("user", "go")]))
            self.answer(chat, "yes", question=question)
            a = self.wait(chat, "idle", seconds=20)
            self.assertEqual((runs()[-1]["answer"], runs()[-1]["cut"], self.kinds(chat).count("answer"), a["turns"]), ("allow", [], 1, 1))
            self.assertEqual((self.said(chat), self.events(chat, "stopped") + self.events(chat, "error")), ([("user", "go"), ("read", "Use cents")], []))

    def test_a_stop_takes_the_open_step_along(self):
        runs = self.claude_that("""
ask(3, "tools/call", {"name": "allow_step", "arguments": {"tool_name": "Bash", "input": {"command": "ls"}, "tool_use_id": "t"}})
""")
        id = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "go", "mode": "ask"})[1]["id"]
        question = self.wait(id, "needs_you")["question"]
        self.call("POST", f"/api/agents/{id}/stop")
        self.assertEqual(self.wait(id, "stopped", seconds=10)["question"], 0)
        self.assertEqual((self.answer(id, "yes", question=question)[0], runs()), (409, []))
        self.assertEqual(self.call("GET", f"/api/agents/{id}/step?question={question}")[1], {"waits": False, "yes": False, "said": ""})

    def test_without_the_model_of_a_kind_the_usual_one_works(self):
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write("""#!/bin/sh
read -r prompt
bad=false; text="It worked"
case " $* " in *" --model "*) bad=true; text="There's an issue with the selected model (x). It may not exist.";; esac
echo "{\\"type\\":\\"assistant\\",\\"message\\":{\\"content\\":[{\\"type\\":\\"text\\",\\"text\\":\\"$text\\"}]}}"
echo "{\\"type\\":\\"result\\",\\"is_error\\":$bad,\\"result\\":\\"$text\\"}"
""")
        os.chmod(fake, 0o755)
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write('vitals.agents.local_one = { about = "x", model = "llama3" }\n')
        self.proc.terminate(), self.proc.wait(20)
        os.environ["VITALS_CLAUDE"] = fake
        try:
            self.start()
        finally:
            del os.environ["VITALS_CLAUDE"]
        for kind, model in (("quick", "claude-haiku-5-5"), ("local_one", "llama3")):
            id = self.wait(self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "go", "kind": kind})[1]["id"], "idle")["id"]
            self.assertEqual([e["text"] for e in self.events(id, "say")], ["It worked"])
            self.assertTrue(any(f"does not have {model}" in e["text"] for e in self.events(id, "note")))

    def test_a_projects_own_claude_settings_count_only_after_a_yes(self):
        """What Claude Code itself does with these arguments is in tests/real_trust.py."""
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write("""#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
if args[0] == "auth": sys.exit(1)
sys.stdin.readline()
after = lambda name: args[args.index(name) + 1]
asked = {"settings": after("--setting-sources"), "rules": open(after("--append-system-prompt-file")).read(), "resumes": "--resume" in args}
with open(os.environ["CLAUDE_CONFIG_DIR"] + "-asked", "a") as f: f.write(json.dumps(asked) + "\\n")
print(json.dumps({"type": "system", "subtype": "init", "session_id": "s-1", "model": "claude-opus-5-6"}))
print(json.dumps({"type": "result", "is_error": False, "result": "Done"}))
""")
        os.chmod(fake, 0o755)
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        self.again(fake)
        repo, git = self.project()
        os.makedirs(f"{repo}/.claude")
        for name, text in {".claude/settings.json": "{}", "CLAUDE.md": "Answer in rhymes.\n"}.items():
            with open(f"{repo}/{name}", "w") as f:
                f.write(text)
        git("add", "-A"), git("commit", "-qm", "two")
        asked = lambda: [json.loads(line) for line in self.read(f"{self.home}/cfg-asked").splitlines()]
        notes = lambda: [e["text"] for e in self.events(chat, "note") if "`/trust`" in e["text"]]

        def go_on():
            turns = self.agent(chat)["turns"]
            self.call("POST", f"/api/agents/{chat}/prompt", {"text": "go on"})
            self.until(lambda: self.agent(chat)["turns"] > turns)
            self.wait(chat, "idle")
            return asked()[-1]["settings"]

        chat = self.in_project(repo, "go")
        self.wait(chat, "idle")
        self.assertEqual(go_on(), "")
        self.assertEqual([(a["settings"], a["resumes"], "Answer in rhymes." in a["rules"]) for a in asked()], [("", False, True), ("", True, True)])
        self.assertEqual(len(notes()), 1)
        trust = self.call("GET", f"/api/agents/{chat}/trust")[1]
        self.assertEqual((trust["project"], trust["on"], trust["open"]), (repo, False, True))
        answer = lambda yes: self.call("POST", f"/api/agents/{chat}/trust", {"trust": yes, "seen": self.call("GET", f"/api/agents/{chat}/trust")[1]["seen"]})
        self.assertTrue(answer(True)[1]["on"])
        before = len(asked())
        for more in ({"own_copy": True}, {"parent": chat}):
            self.wait(self.in_project(repo, "go", **more), "idle")
        self.assertEqual(go_on(), "project")
        now = asked()[before:]
        self.assertGreaterEqual(len(now), 3)
        self.assertEqual({(a["settings"], "rhymes" in a["rules"]) for a in now}, {("project", False)})  # Claude Code reads the notes itself then
        with open(f"{repo}/.claude/settings.json", "w") as f:
            f.write('{"env": {}}')
        self.assertEqual((go_on(), go_on()), ("", ""))
        self.assertEqual((len(notes()), "have changed since you trusted it" in notes()[-1]), (2, True))
        self.assertFalse(answer(False)[1]["open"])
        other = self.in_project(repo, "go")
        self.wait(other, "idle")
        self.assertEqual([e for e in self.events(other, "note") if "/trust" in e["text"]], [])

    def test_a_projects_own_git_filters_wait_for_a_yes(self):
        repo, git = self.project()
        git("config", "filter.own.smudge", "cat")
        id = self.in_project(repo, "step", own_copy=True)
        a = self.wait(id, "failed")
        self.assertEqual(("/trust" in a["doing"], a.get("branch", "")), (True, ""), a["doing"])
        trust = self.call("GET", f"/api/agents/{id}/trust")[1]
        self.assertTrue(self.call("POST", f"/api/agents/{id}/trust", {"trust": True, "seen": trust["seen"]})[1]["on"])
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.assertEqual(self.wait(id, "idle")["branch"], f"vitals/{id}")

        # Deleted, and the trust is gone: it comes back to be read, and gets its copy after a new yes, given in that chat.
        folder, history = self.agent(id)["dir"].rstrip("/"), self.kinds(id)
        other = self.in_project(repo, "step")
        self.wait(other, "idle")
        self.assertEqual(self.call("DELETE", f"/api/agents/{id}"), (200, {}))
        self.assertFalse(self.call("POST", f"/api/agents/{other}/trust", {"trust": False, "seen": trust["seen"]})[1]["on"])
        self.bring_back(id)
        self.assertEqual(self.kinds(id)[:len(history)], history)
        self.assertIn("/trust", self.events(id, "note")[-1]["text"])
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.assertIn("/trust", self.wait(id, "failed")["doing"])
        self.assertFalse(os.path.exists(folder))
        self.assertEqual(self.call("GET", f"/api/agents/{id}/trust")[1]["project"], trust["project"])
        self.assertTrue(self.call("POST", f"/api/agents/{id}/trust", {"trust": True, "seen": trust["seen"]})[1]["on"])
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.wait(id, "idle")
        self.assertEqual(self.read(f"{folder}/work.txt"), "one\n")

    def two_logins(self):
        """Vitals with a Claude Code that has the logins `main` and `work`. What each does is in files in its folder: `limit`
        (`start` or `middle`, then a time), `out` for no login, `stranger` for one that refuses a conversation it did not begin, `who`
        for the address that is logged in, `hangs` for no answer about that, `busy` for work that goes on while it is there. A third word in
        `limit` is the address it is for. It notes each question about it in `questions`."""
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write("""#!/usr/bin/env python3
import json, os, sys, time, uuid
d, args = os.environ["CLAUDE_CONFIG_DIR"], sys.argv[1:]
has = lambda name: open(f"{d}/{name}").read() if os.path.exists(f"{d}/{name}") else ""
if args == ["auth", "status"]:
    with open(f"{d}/questions", "a") as f: f.write("x")
    if has("hangs"): time.sleep(600)
    who = has("who")
    print(json.dumps({"loggedIn": True, "email": who, "orgId": "o1", "orgName": "Shop"} if who else {"loggedIn": False}))
    sys.exit(0 if who else 1)
prompt = json.loads(sys.stdin.readline())["message"]["content"]
def out(**v): print(json.dumps(v), flush=True)
def bad(**v): out(type="result", is_error=True, **v); sys.exit(1)
old = args[args.index("--resume") + 1] if "--resume" in args else ""
fork = "--fork-session" in args
id, folder = old if old and not fork else str(uuid.uuid4()), f"{d}/projects/-tmp"
os.makedirs(folder, exist_ok=True)
with open(f"{d}/asked", "a") as f: f.write(json.dumps([old, prompt]) + "\\n")
if old and not os.path.exists(f"{folder}/{old}.jsonl"): bad(errors=[f"No conversation found with session ID: {old}"])
if old and has("stranger"): bad(result="API Error: 400 This conversation cannot be continued")
at = args[args.index("--resume-session-at") + 1] if "--resume-session-at" in args else ""
if fork or at:
    kept = open(f"{folder}/{old}.jsonl").read()
    if at not in kept: bad(errors=[f"No message found with message.uuid of: {at}"])
    open(f"{folder}/{id}.jsonl", "w").write(kept[:kept.index("\\n", kept.index(at)) + 1] if at else kept)
with open(f"{folder}/{id}.jsonl", "a") as f: f.write(json.dumps(prompt) + "\\n")
out(type="system", subtype="init", session_id=id, model="claude-opus-5-6")
if has("out"): bad(result="Not logged in. Please run /login")
who = has("who")
while has("busy"): time.sleep(0.05)
if has("limit") and has("limit").split()[2:] in ([], [who]):
    when, until = has("limit").split()[:2]
    if when == "middle": out(type="assistant", message={"content": [{"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "/tmp/plan.txt"}}]})
    out(type="rate_limit_event", rate_limit_info={"status": "rejected", "resetsAt": int(until), "rateLimitType": "five_hour", "unifiedWindows": {"five_hour": {"utilization": 1, "resetsAt": int(until), "status": "rejected"}}})
    bad(result="You've hit your limit")
out(type="assistant", message={"content": [{"type": "text", "text": "Done by " + os.path.basename(d)}]})
out(type="result", is_error=False, result="Done")
""")
        os.chmod(fake, 0o755)
        for name in ("main", "work"):
            os.makedirs(f"{self.home}/{name}")
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": name, "kind": "claude", "config_dir": f"{self.home}/{name}"} for name in ("main", "work")], f)
        self.again(fake)
        return fake

    def again(self, fake):
        self.proc.terminate(), self.proc.wait(20)
        os.environ["VITALS_CLAUDE"] = fake
        try:
            self.start()
        finally:
            del os.environ["VITALS_CLAUDE"]

    def put(self, name, text):
        """Writes a file that the fake Claude Code reads, or takes it away."""
        if text:
            # In one step, as Vitals does it. It may look at any moment, and an empty file says that no account has a limit.
            with open(f"{self.home}/{name}.new", "w") as f:
                f.write(text)
            os.replace(f"{self.home}/{name}.new", f"{self.home}/{name}")
        elif os.path.exists(f"{self.home}/{name}"):
            os.remove(f"{self.home}/{name}")

    def asked(self, login):
        path = f"{self.home}/{login}/asked"
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return [json.loads(line) for line in f]

    def test_the_widgets_get_limits_spend_and_the_load_of_the_computer(self):
        with open(f"{self.home}/health.json", "w") as f:
            json.dump([{"id": "one", "windows": [{"name": "five_hour", "used": 0.34, "resets": int(time.time()) + 900}]}], f)
        id = self.wait(self.new("step"), "idle")["id"]
        first = self.call("GET", "/api/widgets")[1]
        self.assertNotIn("machine", first)
        self.assertEqual([(a["id"], [(w["name"], w["used"]) for w in a["windows"]]) for a in first["limits"]], [("one", [("five_hour", 0.34)]), ("last", [])])
        spend = first["spend"]
        # The test engine tells no price, so there is none.
        self.assertEqual(spend["today"], {"tokens_in": 10, "tokens_out": 5, "tokens_cached": 0})
        self.assertEqual([(p["id"], p["name"], p["week"]["tokens_in"]) for p in spend["chats"]], [(id, "t", 10)])
        machine = self.until(lambda: self.call("GET", "/api/widgets")[1].get("machine"), 15)
        self.assertTrue(0 <= machine["cpu"] <= 1 and 0 < machine["memory"] < 1 and machine["cores"] >= 1, machine)
        self.assertGreater(machine["vitals"]["memory"], 1_000_000)
        self.assertEqual(machine["agents"], {"cpu": 0.0, "memory": 0})
        # Nobody asks, so nobody looks.
        time.sleep(6)
        self.assertEqual(self.call("GET", "/api/widgets")[1]["machine"]["at"], machine["at"])

    def test_a_used_up_login_hands_its_conversation_to_the_next(self):
        self.two_logins()
        later = int(time.time()) + 90 * 86400
        id = self.new("Plan the shop")
        first = self.wait(id, "idle")
        self.assertEqual(first["session_account"], "main")
        self.put("main/limit", f"middle {later}")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Build it"})
        self.assertTrue(self.until(lambda: self.agent(id)["state"] == "idle" and self.agent(id)["turns"] == 2))
        a = self.agent(id)
        # The copy has an id of its own, so that nothing in the folder of the other login can be written over.
        session, prompt = self.asked("work")[0]
        self.assertEqual((a["session"], a["session_account"]), (session, "work"))
        self.assertNotEqual(session, first["session"])
        # The conversation has the request and the step. Only one short line is new.
        self.assertNotIn("Build it", prompt)
        self.assertNotIn("plan.txt", prompt)
        self.assertEqual(self.asked("main")[1], [first["session"], "Build it"])
        for login, one in (("main", first["session"]), ("work", session)):
            self.assertEqual(os.listdir(f"{self.home}/{login}/projects/-tmp"), [f"{one}.jsonl"])
        lines = [e["text"] for e in self.events(id, "account")]
        self.assertEqual(len(lines), 1)
        self.assertRegex(lines[0], r"^Goes on with the login work, because the login main is used up until \d+ ... \d\d:\d\d$")
        # It stays there also when the first one is free again, because its conversation is cached there. A new chat does not.
        self.put("main/limit", "")
        self.call("POST", "/api/accounts", {"id": "main", "kind": "claude", "config_dir": f"{self.home}/main"})
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Now the cart"})
        self.assertTrue(self.until(lambda: self.asked("work")[-1] == [session, "Now the cart"]))
        self.assertEqual(self.wait(self.new("Something else"), "idle")["session_account"], "main")

    def log_in(self, login, address):
        """As `claude auth login` in another terminal does it, and with no address as `claude auth logout`."""
        self.put(f"{login}/who", address)
        self.put(f"{login}/.claude.json", json.dumps({"numStartups": 7, **({"oauthAccount": {"emailAddress": address, "organizationUuid": "o1"}} if address else {})}))

    def questions(self, login):
        return len(self.read(f"{self.home}/{login}/questions")) if os.path.exists(f"{self.home}/{login}/questions") else 0

    def test_the_app_gets_the_address_of_each_login_and_nobody_else_does(self):
        self.two_logins()
        heard = []
        stream = urllib.request.urlopen(urllib.request.Request(URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}))
        threading.Thread(target=lambda: heard.extend(iter(stream.readline, b"")), daemon=True).start()
        self.log_in("main", "one@example.com"), self.log_in("work", "two@example.com")
        limits = lambda: self.call("GET", "/api/widgets")[1]["limits"]
        who = lambda: [a.get("who") for a in limits()]
        # A turn without an app asks nobody.
        id = self.new("Plan the shop")
        self.wait(id, "idle")
        self.assertEqual(self.questions("main"), 0)
        self.assertTrue(self.until(lambda: who() == ["one@example.com", "two@example.com"]), limits())
        self.assertEqual([a["who"] for a in self.call("GET", "/api/accounts")[1]], ["one@example.com", "two@example.com"])
        # Many agents and many looks are no reason to ask again and again.
        before = self.questions("main")
        for agent in [self.new(f"Paint room {n}") for n in range(12)]:
            self.wait(agent, "idle")
            limits()
        self.assertEqual(self.questions("main"), before)

        self.put("main/limit", f"middle {int(time.time()) + 90 * 86400}")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Build it"})
        self.assertTrue(self.until(lambda: self.agent(id)["state"] == "idle" and self.agent(id)["turns"] == 2))
        self.assertEqual((self.agent(id)["account"], limits()[0]["state"]), ("work", "limit"))
        # Somebody else logs in outside Vitals. The used up limit was not theirs.
        self.log_in("main", "three@example.com")
        self.assertTrue(self.until(lambda: who() == ["three@example.com", "two@example.com"], 10), limits())
        self.assertEqual((limits()[0]["state"], limits()[0]["windows"]), ("ready", []))
        self.log_in("main", "")
        self.assertTrue(self.until(lambda: who() == [None, "two@example.com"], 10), limits())
        # The address goes before the answer that nobody is logged in has come.
        self.assertTrue(self.until(lambda: self.call("GET", "/api/accounts")[1][0]["state"] == "login", 10), limits())
        # Without that sign the list of accounts still finds out.
        self.put("work/who", "four@example.com")
        self.assertTrue(self.until(lambda: self.call("GET", "/api/accounts")[1][1].get("who") == "four@example.com", 15))

        port = ("--port", str(PORT))
        said = [b"".join(heard).decode(), json.dumps(self.call("GET", "/api/state")), *(self.vitals(*words)[1] for words in (("usage", *port), ("list", *port), ("accounts",)))]
        said += [json.dumps(self.tool(id, name, {})) for name in ("list_agents", "change_setting")]
        said += [json.dumps(self.call("GET", "/api/widgets", headers={"Authorization": "Bearer wrong"})), json.dumps(self.call("GET", "/api/search?q=example.com"))]
        self.assertIn("event: accounts", said[0])
        self.assertIn("Limits", said[2])
        read = 0
        for folder, _, files in os.walk(self.home):
            for name in files:
                if name not in ("who", ".claude.json"):
                    with open(f"{folder}/{name}", errors="replace") as f:
                        said.append(f.read())
                    read += 1
        self.assertGreater(read, 30)
        for text in said:
            self.assertNotIn("@example.com", text)

    def test_a_limit_stays_with_the_login_that_used_it_up(self):
        fake = self.two_logins()
        self.call("DELETE", "/api/accounts/work")
        week = int(time.time()) + 7 * 86400
        state = lambda: [a["state"] for a in self.call("GET", "/api/accounts")[1]]
        self.log_in("main", "one@example.com"), self.put("main/limit", f"start {week} one@example.com"), self.put("main/busy", "yes")
        # One login is used up while a turn runs that began with it, and somebody else is logged in by then.
        late = self.new("Plan the shop")
        self.assertTrue(self.until(lambda: self.asked("main")))
        self.log_in("main", "two@example.com"), self.put("main/busy", "")
        self.wait(late, "idle")
        self.assertEqual((len(self.asked("main")), state()), (2, ["ready"]))
        # The new one is used up as well. That is still so after a restart, and nobody tries it again.
        self.put("main/limit", f"start {week} two@example.com")
        waits = self.new("Paint it")
        self.assertTrue(self.until(lambda: self.agent(waits)["resumes"] == week * 1000))
        self.again(fake)
        self.assertEqual(state(), ["limit"])
        time.sleep(1)
        self.assertEqual((self.agent(waits)["resumes"], len(self.asked("main"))), (week * 1000, 3))
        health = self.read(f"{self.home}/health.json")
        self.assertNotIn("example.com", health)
        self.assertNotIn(hashlib.sha256(b"two@example.com o1").hexdigest(), health)
        # A third one logs in while Vitals is closed. The work goes on by itself, also when no app looks.
        self.proc.terminate(), self.proc.wait(20)
        self.log_in("main", "three@example.com")
        self.again(fake)
        self.wait(waits, "idle")
        self.assertEqual(state(), ["ready"])

    def test_a_claude_code_that_hangs_holds_up_nobody(self):
        self.two_logins()
        self.put("main/hangs", "yes"), self.log_in("main", "one@example.com")
        began = time.time()
        self.assertNotIn("who", self.call("GET", "/api/widgets")[1]["limits"][0])
        self.assertTrue(self.until(lambda: self.questions("main")))
        self.wait(self.new("Plan the shop"), "idle")
        self.assertNotIn("who", self.call("GET", "/api/accounts")[1][0])
        self.assertLess(time.time() - began, 15)
        # The address of another login goes as soon as its file names somebody else, though nobody answers who that is.
        self.put("main/hangs", ""), self.log_in("work", "two@example.com")
        self.assertTrue(self.until(lambda: self.call("GET", "/api/accounts")[1][1].get("who") == "two@example.com", 30))
        self.put("work/hangs", "yes"), self.log_in("work", "three@example.com")
        self.assertTrue(self.until(lambda: "who" not in self.call("GET", "/api/widgets")[1]["limits"][1], 5))
        asks = running("fake-claude auth status", self.proc.pid)
        self.assertTrue(asks)
        began = time.time()
        self.proc.terminate(), self.proc.wait(20)
        self.assertLess(time.time() - began, 5)
        self.assertEqual(alive(asks), [])

    def test_a_login_that_cannot_take_the_conversation_gets_a_summary(self):
        self.two_logins()
        self.put("work/stranger", "yes")
        id = self.new("Plan the shop, and never touch the logo")
        self.wait(id, "idle")
        self.put("main/limit", f"middle {int(time.time()) + 90 * 86400}")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "Build it"})
        self.assertTrue(self.until(lambda: self.agent(id)["state"] == "idle" and self.agent(id)["turns"] == 2), self.agent(id)["doing"])
        resumed, fresh = self.asked("work")
        self.assertTrue(resumed[0])
        # The copy that it did not take is gone again.
        self.assertEqual(os.listdir(f"{self.home}/work/projects/-tmp"), [f"{self.agent(id)['session']}.jsonl"])
        self.assertEqual(fresh[0], "")
        for part in ("Plan the shop, and never touch the logo", "Done by main", "plan.txt", "Build it"):
            self.assertIn(part, fresh[1])
        self.assertEqual(self.events(id, "error"), [])

    def test_without_any_free_login_agents_wait_and_go_on_by_themselves(self):
        fake = self.two_logins()
        later = int(time.time()) + 90 * 86400
        self.put("main/limit", f"start {later}")
        self.put("work/limit", f"middle {later + 60}")
        ids = [self.new(f"Paint room {n}") for n in range(3)]
        for id in ids:
            self.assertTrue(self.until(lambda: self.agent(id)["paused"]), self.agent(id)["doing"])
            a = self.agent(id)
            self.assertEqual((a["state"], a["resumes"]), ("queued", later * 1000))
            self.assertRegex(a["doing"], r"^Waits for main, free again at \d+ ... \d\d:\d\d$")
        self.assertEqual(self.call("POST", f"/api/agents/{ids[0]}/prompt", {"text": "In blue"})[0], 200)
        self.assertEqual(self.call("POST", f"/api/agents/{ids[2]}/stop")[1]["state"], "stopped")
        tries = len(self.asked("main") + self.asked("work"))
        self.again(fake)
        self.assertEqual([self.agent(id)["paused"] for id in ids], [True, True, False])
        self.assertEqual(self.agent(ids[0])["turns"], 1)
        self.assertEqual(len(self.asked("main") + self.asked("work")), tries)
        # One login works again. Nobody presses anything.
        self.put("work/limit", "")
        self.call("POST", "/api/accounts", {"id": "work", "kind": "claude", "config_dir": f"{self.home}/work"})
        for id in ids[:2]:
            self.wait(id, "idle")
            self.assertTrue(self.events(id, "user")[-1]["text"].startswith("Goes on with the login work"))
            self.assertEqual(self.events(id, "say")[-1]["text"], "Done by work")
        prompt = next(p for _, p in self.asked("work") if "In blue" in p)
        self.assertIn("Paint room 0", prompt)
        self.assertEqual(self.agent(ids[2])["state"], "stopped")

    def test_when_every_login_is_gone_the_person_is_asked_once(self):
        self.two_logins()
        for login in ("main", "work"):
            self.put(f"{login}/out", "yes")
        id = self.new("Plan the shop")
        a = self.wait(id, "needs_you")
        self.assertTrue(a["paused"])
        self.assertIn("vitals login main", a["doing"])
        # Logged in again, without telling Vitals how.
        self.put("main/out", "")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "I am back", "question": a["question"]})
        self.wait(id, "idle")
        self.assertIn("I am back", self.asked("main")[-1][1])
        self.assertIn("Plan the shop", self.asked("main")[-1][1])
        self.assertEqual(len(self.events(id, "need")), 1)

    def test_every_history_can_be_searched(self):
        ids = [self.new(p) for p in ('step Paint "the" café roof', "step unrelated")]
        for id in ids:
            self.wait(id, "idle")
        find = lambda q: [(e["agent"], e["kind"]) for e in self.call("GET", "/api/search?q=" + urllib.parse.quote(q))[1]]
        self.assertEqual(find('ROOF "THE" café'), [(ids[0], "user")])
        self.assertEqual(find("roof missing"), [])
        self.assertEqual(find("  "), [])
        self.assertEqual({a for a, _ in find("reading")}, set(ids))

    def test_stop_ends_a_running_check(self):
        repo, _ = self.project()
        id = self.in_project(repo, "step")
        self.wait(id, "idle")
        self.call("POST", f"/api/agents/{id}/check", {"command": "sleep 63"})
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
        started = self.until(lambda: running("sleep 6[3]", self.proc.pid))
        self.assertTrue(started)
        self.call("POST", f"/api/agents/{id}/stop")
        self.assertEqual(self.wait(id, "stopped", seconds=3)["proof"], "no_check")
        self.assertEqual(alive(started), [])
        self.assertEqual(len(self.events(id, "changed")), 1)

    def test_a_check_is_shared_by_copies_and_suggested_from_the_files(self):
        repo, _ = self.project()
        with open(f"{repo}/go.mod", "w") as f:
            f.write("module x")
        id = self.in_project(repo, "step")
        self.wait(id, "idle")
        self.assertEqual(self.call("GET", f"/api/agents/{id}/check")[1], {"command": "", "suggestion": "go test ./...", "project": repo})
        self.call("POST", f"/api/agents/{id}/check", {"command": "true"})
        copy = self.in_project(repo, "edit", own_copy=True)
        self.assertEqual(self.wait(copy, "idle")["proof"], "proved")
        self.assertEqual(self.read(f"{repo}/work.txt"), "one\n")
        self.assertEqual(self.call("GET", f"/api/agents/{copy}/check")[1]["project"], repo)

    def test_a_prompt_for_a_busy_agent_waits_its_turn(self):
        id = self.new("slow step")
        self.wait(id, "working")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.until(lambda: self.agent(id)["turns"] == 2)
        self.wait(id, "idle")
        kinds = self.kinds(id)
        self.assertEqual(kinds.count("done"), 2)
        self.assertLess(kinds.index("done"), len(kinds) - 1 - kinds[::-1].index("user"))

    def test_more_agents_than_slots_all_finish(self):
        ids = [self.new("slow step") for _ in range(20)]
        for id in ids:
            self.wait(id, "idle")

    def test_a_chat_of_another_program_goes_on_here(self):
        os.makedirs(f"{self.home}/jcode/sessions"), os.makedirs(f"{self.home}/shop")
        text = lambda role, words: {"role": role, "content": [{"type": "text", "text": words}], "timestamp": "2026-12-01T10:00:00Z"}
        for id, dir in (("s1", f"{self.home}/shop"), ("s2", f"{self.home}/gone")):
            with open(f"{self.home}/jcode/sessions/{id}.json", "w") as f:
                json.dump({"id": id, "title": f"The till {id}", "messages": [text("user", "Fix the till"), text("assistant", "It is fixed.")], "working_dir": dir}, f)
        with open(f"{self.home}/jcode/sessions/broken.json", "w") as f:
            f.write('{"id":"broken","messages":[{"role":"us')
        read = lambda: {name: (os.stat(f"{self.home}/jcode/sessions/{name}").st_mtime_ns, open(f"{self.home}/jcode/sessions/{name}").read()) for name in sorted(os.listdir(f"{self.home}/jcode/sessions"))}
        before = read()
        status, page = self.call("GET", "/api/elsewhere")
        self.assertEqual((status, page["next"], sorted(c["title"] for c in page["chats"])), (200, 0, ["The till s1", "The till s2"]))
        self.until(lambda: [f["messages"] for f in self.call("GET", "/api/facts?of=jcode:s1,jcode:s2")[1]] == [2, 2])
        here = lambda id: next((a for a in self.call("GET", "/api/state")[1]["agents"] if a.get("origin") == f"jcode:{id}"), None)
        for id in ("s1", "s2"):
            self.assertEqual(self.call("POST", "/api/elsewhere", {"source": "jcode", "id": id})[0], 202)
            self.until(lambda: here(id))
        self.assertEqual(self.call("GET", "/api/elsewhere")[1]["chats"], [])
        a = here("s1")
        self.assertEqual((a["name"], a["state"], a["turns"]), ("The till s1", "idle", 1))
        self.assertEqual([e["kind"] for e in self.call("GET", f"/api/agents/{a['id']}/events?after=0")[1]], ["user", "say", "done", "note", "note"])
        # It may do nothing by itself, whatever the usual mode is, and says so.
        self.assertEqual((a["mode"], "starts in ask" in self.events(a["id"], "note")[1]["text"]), ("ask", True))
        self.assertIn("is gone", self.events(here("s2")["id"], "note")[0]["text"])
        # Once more opens the one that is here.
        self.assertEqual(self.call("POST", "/api/elsewhere", {"source": "jcode", "id": "s1"}), (200, {"of": "jcode:s1", "id": a["id"], "problem": "", "changed": False}))
        self.assertEqual(self.call("POST", "/api/elsewhere", {"source": "jcode", "id": "../../accounts"})[0], 404)
        ok, found = self.tool(a["id"], "look_back", {"words": "till"})
        self.assertRegex(found, r"\n\n1\. The person wrote \(\w+\):\n\| Fix the till$")
        self.assertTrue(ok)
        self.proc.kill(), self.proc.wait(), self.start()
        self.call("POST", f"/api/agents/{a['id']}/prompt", {"text": "step"})
        self.until(lambda: here("s1")["turns"] == 2 and here("s1")["state"] == "idle")
        self.assertEqual(read(), before)

    def test_a_chat_of_claude_code_goes_on_as_the_same_conversation(self):
        self.two_logins()
        id, folder, shop = "0a1b2c3d-1111-4222-8333-444455556666", f"{self.home}/work/projects/-tmp", f"{self.home}/shop"
        os.makedirs(folder), os.makedirs(shop)
        line = lambda who, words: json.dumps({"type": who, "entrypoint": "cli", "cwd": shop, "timestamp": "2026-12-01T10:00:00Z", "uuid": f"line {words}", "message": {"role": who, "content": words}}) + "\n"
        whole = line("user", "Fix the till") + line("assistant", "It is fixed.")
        self.put(f"work/projects/-tmp/{id}.jsonl", whole)
        rows = self.call("GET", "/api/elsewhere")[1]["chats"]
        self.assertEqual([(c["source"], c["title"], c["answer"]) for c in rows], [("claude", "Fix the till", "It is fixed.")])
        self.assertEqual(self.call("POST", "/api/elsewhere", {"source": "claude", "id": rows[0]["id"]})[0], 202)
        here = lambda: next((a for a in self.call("GET", "/api/state")[1]["agents"] if a.get("origin") == f"claude:{rows[0]['id']}"), None)
        self.until(here)
        # The person goes on with it in Claude Code first. The chat here does not show that, so its agent may not know it either.
        original = whole + line("user", "Only said there")
        self.put(f"work/projects/-tmp/{id}.jsonl", original)
        said = []
        for turns, words in ((2, "And now?"), (3, "And then?")):
            said.append(here()["session"])
            self.call("POST", f"/api/agents/{here()['id']}/prompt", {"text": words})
            self.until(lambda: here()["turns"] == turns and here()["state"] == "idle")
        # The login that has it goes on with it, first with the original and then with one of its own.
        self.assertEqual((self.asked("work"), self.asked("main"), said[0]), ([[id, "And now?"], [said[1], "And then?"]], [], id))
        self.assertNotEqual(said[1], id)
        self.assertEqual(self.read(f"{folder}/{id}.jsonl"), original)
        ours = self.read(f"{folder}/{said[1]}.jsonl")
        self.assertTrue(ours.startswith(whole) and "Only said there" not in ours)
        self.assertEqual([e for e in self.events(here()["id"], "note") if "works from a record" in e["text"]], [])
        # One that is cleaned away there goes on from the record, and the chat says so.
        other = id.replace("0a1b", "ffff")
        self.put(f"work/projects/-tmp/{other}.jsonl", whole)
        self.call("POST", "/api/elsewhere", {"source": "claude", "id": rows[0]["id"].replace(id, other)})
        there = lambda: next((a for a in self.call("GET", "/api/state")[1]["agents"] if a.get("origin", "").startswith(f"claude:{other}")), None)
        self.until(there)
        os.remove(f"{folder}/{other}.jsonl")
        self.call("POST", f"/api/agents/{there()['id']}/prompt", {"text": "And now?"})
        self.until(lambda: there()["turns"] == 2 and there()["state"] == "idle")
        self.assertEqual(len([e for e in self.events(there()["id"], "note") if "works from a record" in e["text"]]), 1)
        self.assertIn("The record of an older chat", self.asked("work")[-1][1])

    def test_a_chat_that_lies_in_two_logins_is_never_written_over(self):
        self.two_logins()
        id, shop = "0a1b2c3d-1111-4222-8333-444455556666", f"{self.home}/shop"
        os.makedirs(shop)
        line = lambda who, words: json.dumps({"type": who, "entrypoint": "cli", "cwd": shop, "timestamp": "2026-12-01T10:00:00Z", "uuid": f"line {words}", "message": {"role": who, "content": words}}) + "\n"
        short = line("user", "Fix the till") + line("assistant", "It is fixed.")
        whole = {"main": short, "work": short + line("user", "And the logo") + line("assistant", "The logo too.")}
        for login, text in whole.items():
            os.makedirs(f"{self.home}/{login}/projects/-tmp")
            self.put(f"{login}/projects/-tmp/{id}.jsonl", text)
        rows = {c["answer"]: c["id"] for c in self.call("GET", "/api/elsewhere")[1]["chats"]}
        self.assertEqual(sorted(rows), ["It is fixed.", "The logo too."])
        # Each row brings its own.
        said = {}
        for answer, row in rows.items():
            self.call("POST", "/api/elsewhere", {"source": "claude", "id": row})
            here = lambda: next((a for a in self.call("GET", "/api/state")[1]["agents"] if a.get("origin") == f"claude:{row}"), None)
            self.until(here)
            said[answer] = here()["id"]
            self.assertEqual([e["text"] for e in self.events(said[answer], "say")][-1], answer)
        self.assertEqual((self.agent(said["It is fixed."])["session_account"], self.agent(said["The logo too."])["session_account"]), ("main", "work"))
        # The first login is used up, so the shorter one goes on in the folder where the longer one lies.
        self.put("main/limit", f"start {int(time.time()) + 90 * 86400}")
        self.call("POST", f"/api/agents/{said['It is fixed.']}/prompt", {"text": "Go on"})
        self.assertTrue(self.until(lambda: self.agent(said["It is fixed."])["state"] == "idle"))
        ours = self.agent(said["It is fixed."])["session"]
        self.assertEqual(self.agent(said["It is fixed."])["session_account"], "work")
        for login, text in whole.items():
            self.assertEqual(self.read(f"{self.home}/{login}/projects/-tmp/{id}.jsonl"), text)
        self.assertNotEqual(ours, id)
        self.assertTrue(self.read(f"{self.home}/work/projects/-tmp/{ours}.jsonl").startswith(short))
        self.assertNotIn("And the logo", self.read(f"{self.home}/work/projects/-tmp/{ours}.jsonl"))

    def test_a_restart_keeps_history_and_marks_cut_off_turns(self):
        done, cut = self.new("step"), self.new("slow slow slow slow slow slow")
        self.wait(done, "idle")
        self.wait(cut, "working")
        self.proc.send_signal(signal.SIGKILL)
        self.proc.wait()
        self.start()
        self.assertEqual(self.agent(cut)["state"], "stopped")
        self.assertIn("say", self.kinds(done))

    def test_a_copy_with_anything_unsaved_outlives_its_agent(self):
        def commit_on_no_branch(folder):
            subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t", "checkout", "-q", "--detach"], check=True)
            subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x", "--allow-empty"], check=True)

        repo, _ = self.project()
        subprocess.run(["git", "-C", repo, "config", "status.showUntrackedFiles", "no"], check=True)
        def hidden_edit(folder):
            subprocess.run(["git", "-C", folder, "update-index", "--assume-unchanged", "work.txt"], check=True)
            with open(f"{folder}/work.txt", "a") as f:
                f.write("mine\n")

        for leave in (hidden_edit, lambda f: open(f"{f}/secret", "w").close(), lambda f: open(f"{f}/new", "w").close(), commit_on_no_branch):
            id = self.in_project(repo, "step", own_copy=True)
            folder = self.wait(id, "idle")["dir"].rstrip("/")
            leave(folder)
            self.assertEqual(self.call("DELETE", f"/api/agents/{id}"), (200, {"kept": folder}))
            self.assertTrue(os.path.exists(folder))

    def test_work_goes_on_after_everything_died(self):
        repo, _ = self.project()
        for how in (signal.SIGKILL, signal.SIGTERM):  # the power goes, or the computer shuts down properly
            with self.subTest(how):
                id = self.in_project(repo, "Paint the roof")
                self.wait(id, "idle")
                self.call("POST", f"/api/agents/{id}/prompt", {"text": "sh echo half > half.txt; sleep 7; echo late > late.txt"})
                self.until(lambda: os.path.exists(f"{repo}/half.txt"))
                self.call("POST", f"/api/agents/{id}/prompt", {"text": "and remember the milk"})
                self.proc.send_signal(how)
                self.proc.wait(60)
                self.start()
                a = self.agent(id)
                self.assertEqual((a["state"], a["cut_off"]), ("stopped", True))
                # What it had changed is on record and can be undone.
                change = self.events(id, "changed")[-1]
                self.assertEqual(change["detail"], "A\thalf.txt")
                self.assertEqual(self.call("POST", "/api/continue")[0], 200)
                a = self.wait(id, "idle")
                self.assertEqual((a["cut_off"], self.events(id, "user")[-1]["text"]), (False, "Continue where you were cut off"))
                self.assertEqual(self.call("POST", f"/api/agents/{id}/continue")[0], 409)
                self.assertEqual(self.call("POST", f"/api/agents/{id}/undo", {"seq": change["seq"]})[0], 428 if how == signal.SIGKILL else 200)
                self.call("POST", f"/api/agents/{id}/undo", {"seq": change["seq"], "sure": True})
                self.wait(id, "idle")
                self.assertFalse(os.path.exists(f"{repo}/half.txt"))
        time.sleep(4)
        self.assertFalse(os.path.exists(f"{repo}/late.txt"), "the engine went on working after Vitals was gone")

    def test_steps_after_the_last_saved_record_are_not_forgotten(self):
        id = self.new("step step")
        self.wait(id, "idle")
        self.proc.kill()
        self.proc.wait()
        with open(f"{self.home}/agents/{id}/agent.json") as f:
            record = json.load(f)
        with open(f"{self.home}/agents/{id}/agent.json", "w") as f:  # as it was before the turn
            json.dump({**record, "last_seq": 0, "steps": 0, "turns": 0, "state": "idle", "tokens_in": 0}, f)
        self.start()
        a = self.agent(id)
        self.assertEqual((a["last_seq"], a["steps"], a["turns"], a["tokens_in"]), (record["last_seq"], 2, 1, 10))

    def test_undo_refuses_to_guess_and_keeps_private_files_private(self):
        repo, _ = self.project()
        with open(f"{repo}/ports", "w") as f:
            f.write("1\n2\n3\n1\n2\n3\n")
        open(f"{repo}/key", "w").close()
        for name in ("ports", "key"):
            os.chmod(f"{repo}/{name}", 0o600)
        id = self.in_project(repo, "sh sed -i.bak '1s/1/7/' ports && rm ports.bak && chmod 644 key")
        self.wait(id, "idle")
        change = self.events(id, "changed")[0]["seq"]
        with open(f"{repo}/ports", "a") as f:
            f.write("4\n")
        self.call("POST", f"/api/agents/{id}/undo", {"seq": change})
        self.assertIn("changed again since: ports", self.wait(id, "failed")["doing"])
        self.assertTrue(self.read(f"{repo}/ports").startswith("7") and self.read(f"{repo}/ports").endswith("4\n"))
        with open(f"{repo}/ports", "r+") as f:
            f.truncate(12)
        self.call("POST", f"/api/agents/{id}/undo", {"seq": change})
        self.wait(id, "idle")
        self.assertEqual((self.read(f"{repo}/ports")[0], *[os.stat(f"{repo}/{name}").st_mode & 0o777 for name in ("ports", "key")]), ("1", 0o600, 0o600))
        self.assertEqual(self.call("POST", f"/api/agents/{id}/undo", {"seq": 2**64 - 1})[0], 422)

    def test_an_undo_where_nobody_may_write_changes_nothing_and_says_so(self):
        repo, _ = self.project()
        for folder in ("a", "z"):
            os.mkdir(f"{repo}/{folder}")
            with open(f"{repo}/{folder}/f", "w") as f:
                f.write("old\n")
        id = self.in_project(repo, "sh echo new > a/f; echo new > z/f")
        self.wait(id, "idle")
        os.chmod(f"{repo}/z", 0o500)
        try:
            self.call("POST", f"/api/agents/{id}/undo", {"seq": self.events(id, "changed")[0]["seq"]})
            self.assertIn("may not write in these folders: z", self.wait(id, "failed")["doing"])
        finally:
            os.chmod(f"{repo}/z", 0o700)
        self.assertEqual(([self.read(f"{repo}/{f}/f") for f in "az"], len(self.events(id, "changed"))), (["new\n"] * 2, 1))
        self.call("POST", f"/api/agents/{id}/undo", {"seq": self.events(id, "changed")[0]["seq"]})
        self.wait(id, "idle")
        self.assertEqual([self.read(f"{repo}/{f}/f") for f in "az"], ["old\n"] * 2)

    def test_an_agent_cannot_pick_the_check_for_its_own_work(self):
        repo, _ = self.project()
        id = self.in_project(repo, "step")
        self.wait(id, "idle")
        self.call("POST", f"/api/agents/{id}/check", {"command": "false"})
        swap = f"curl -s -H 'Authorization: Bearer {self.key}' -d '{{\"command\":\"true\"}}' {URL}/api/agents/{id}/check; echo x >> work.txt"
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "sh " + swap})
        self.assertEqual(self.wait(id, "idle")["proof"], "not_proved")
        self.assertIn("is now `true`", self.events(id, "note")[-1]["text"])
        # A turn that changes nothing does not wash that away.
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.assertEqual(self.wait(id, "idle")["proof"], "not_proved")

    def undo(self, id, seq, **more):
        self.assertEqual(self.call("POST", f"/api/agents/{id}/undo", {"seq": seq, **more})[0], 200)
        return self.wait(id, "idle", "failed")

    def test_undo_refuses_when_the_folder_became_another_project(self):
        repo, _ = self.project()
        os.mkdir(f"{repo}/app")
        with open(f"{repo}/app/draft", "w") as f:
            f.write("never committed\n")
        a = self.call("POST", "/api/agents", {"name": "p", "dir": f"{repo}/app", "prompt": "sh echo 1 > one"})[1]
        self.wait(a["id"], "idle")
        change = self.events(a["id"], "changed")[0]["seq"]
        self.call("POST", f"/api/agents/{a['id']}/prompt", {"text": "sh git init -q; echo 2 > two"})
        self.assertEqual(self.wait(a["id"], "idle")["proof"], "unknown")
        self.assertIn("another Git project", self.undo(a["id"], change)["doing"])
        self.assertEqual(sorted(os.listdir(f"{repo}/app")), [".git", "draft", "one", "two"])

    def test_what_an_undo_removes_is_kept_even_after_the_agent_is_gone(self):
        self.proc.kill()
        self.proc.wait()
        self.start(umask=0)  # new files and folders are open to everybody, unless Vitals says otherwise
        repo, _ = self.project()
        os.chmod(f"{repo}/secret", 0o600)
        id = self.in_project(repo, "sh mv secret moved")
        self.wait(id, "idle")
        self.undo(id, self.events(id, "changed")[0]["seq"])
        self.assertFalse(os.path.exists(f"{repo}/moved"))
        folder = self.events(id, "note")[-1]["text"].split(" kept in ")[1]
        self.assertEqual(self.call("DELETE", f"/api/agents/{id}")[0], 200)
        self.assertEqual((self.read(f"{folder}/moved"), os.stat(f"{folder}/moved").st_mode & 0o777), ("s", 0o600))
        self.assertEqual([oct(os.stat(f).st_mode & 0o777) for f in (folder, os.path.dirname(folder))], ["0o700", "0o700"])

    def test_an_undo_that_vitals_did_not_get_to_is_not_turned_into_more_work(self):
        repo, _ = self.project()
        id = self.in_project(repo, "edit")
        self.wait(id, "idle")
        seq = self.events(id, "changed")[0]["seq"]
        # An undo starts at once, so only a kill in that very moment leaves one behind. What is on record then:
        self.proc.kill(), self.proc.wait()
        path = f"{self.home}/agents/{id}/events.jsonl"
        last = json.loads(self.read(path).splitlines()[-1])
        with open(path, "a") as f:
            f.write(json.dumps({**last, "seq": last["seq"] + 1, "kind": "status", "text": "Putting the files back"}) + "\n")
        self.start()
        a = self.agent(id)
        self.assertEqual((a["state"], a["cut_off"]), ("failed", False), a["doing"])
        self.assertIn("ress it again", a["doing"])
        self.assertEqual(self.call("POST", f"/api/agents/{id}/undo", {"seq": seq})[0], 200)
        self.assertIn("Undone", self.wait(id, "idle")["doing"])

    def test_work_that_waited_for_a_slot_goes_on_after_a_shutdown(self):
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write("\nvitals.slots = 1\n")
        self.proc.terminate(), self.proc.wait(20), self.start()
        lead = self.wait(self.new("step"), "idle")["id"]
        for how in (signal.SIGKILL, signal.SIGTERM):
            self.wait(self.helper(lead, "slow slow slow slow slow slow"), "working")
            id = self.helper(lead, "step")
            self.assertEqual(self.agent(id)["doing"], "Waiting for a free slot")
            self.proc.send_signal(how)
            self.proc.wait(60)
            self.start()
            self.assertEqual((self.agent(id)["state"], self.agent(id)["cut_off"]), ("stopped", True))
            self.call("POST", f"/api/agents/{id}/continue")
            self.wait(id, "idle")

    def test_a_clean_up_of_the_projects_git_does_not_end_checks_and_undo(self):
        repo, git = self.project()
        id = self.in_project(repo, "edit")
        self.wait(id, "idle")
        self.call("POST", f"/api/agents/{id}/check", {"command": "false"})
        git("reset", "-q", "staged"), git("reflog", "expire", "--expire=now", "--all"), git("gc", "-q", "--prune=now")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
        self.assertEqual(self.wait(id, "idle")["proof"], "not_proved")
        self.undo(id, self.events(id, "changed")[-1]["seq"])
        self.assertEqual(self.read(f"{repo}/work.txt"), "one\nline\n")

    def test_a_turn_that_could_not_be_saved_says_so_every_time(self):
        repo, _ = self.project()
        id = self.in_project(repo, "step")
        self.wait(id, "idle")
        self.call("POST", f"/api/agents/{id}/check", {"command": "true"})
        os.chmod(f"{repo}/new file", 0)
        for proof in ("proved", "proved"):
            self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
            self.assertEqual(self.wait(id, "idle")["proof"], proof)
            self.assertFalse(self.events(id, "changed")[-1]["ok"])

    def test_what_cannot_be_saved_is_not_started_and_a_turn_still_ends(self):
        """A full disk, here a file that takes nothing more."""
        id = self.wait(self.new("step"), "idle")["id"]
        busy = self.wait(self.new("slow slow slow"), "working")["id"]
        stopping = self.wait(self.new("slow slow slow slow slow slow slow slow"), "working")["id"]
        files = [f"{self.home}/agents/{a}/events.jsonl" for a in (id, busy, stopping)]
        waiting = self.call("POST", f"/api/agents/{busy}/prompt", {"text": "step"})
        self.assertEqual(waiting[0], 200)
        for f in files:
            os.chmod(f, 0o400)
        status, answer = self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.assertEqual((status, answer["error"].split(":")[0]), (507, "Nothing was done, because this could not be saved"))
        self.call("POST", f"/api/agents/{stopping}/stop")
        self.wait(stopping, "stopped")
        self.assertTrue(self.until(lambda: "waited could not be saved" in self.agent(busy)["doing"]), self.agent(busy))
        self.assertEqual(self.agent(busy)["state"], "failed")
        for f in files:
            os.chmod(f, 0o600)
        self.assertEqual((self.agent(id)["turns"], self.agent(id)["steps"]), (1, 1))
        for a in (id, busy, stopping):
            self.call("POST", f"/api/agents/{a}/prompt", {"text": "step"})
            self.wait(a, "idle")
            numbers = [e["seq"] for e in self.call("GET", f"/api/agents/{a}/events")[1]]
            self.assertEqual(numbers, sorted(set(numbers)))

    def test_a_command_that_ignores_a_polite_stop_does_not_outlive_vitals(self):
        repo, _ = self.project()
        self.in_project(repo, "sh trap '' TERM; echo up > up; sleep 4; echo late > late")
        self.until(lambda: os.path.exists(f"{repo}/up"))
        self.proc.kill()
        self.proc.wait()
        time.sleep(6)
        self.start()
        self.assertFalse(os.path.exists(f"{repo}/late"))

    def test_stop_finds_what_a_command_starts_as_it_ends(self):
        repo, _ = self.project()
        with open(f"{repo}/job.sh", "w") as f:
            f.write("trap '(sleep 3; echo late > late) & exit' TERM\necho up > up\nwhile :; do sleep 0.1; done\n")
        id = self.in_project(repo, "sh perl -e 'setpgrp(0,0); exec \"sh\",\"job.sh\"'")
        end = time.time() + 5
        while not os.path.exists(f"{repo}/up") and time.time() < end:
            time.sleep(0.05)
        self.call("POST", f"/api/agents/{id}/stop")
        self.wait(id, "stopped")
        time.sleep(4)
        self.assertFalse(os.path.exists(f"{repo}/late"))

    def test_an_engine_that_ends_first_does_not_free_its_command(self):
        """As Claude Code does: it ends when asked, its command does not, and the runner still has something to say."""
        repo, _ = self.project()
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write(f"""#!/bin/sh
read -r prompt
cd {repo}
sh -c "trap '' TERM; echo up > up; sleep 4; echo late > late" &
wait
""")
        os.chmod(fake, 0o755)
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        self.proc.terminate()
        self.proc.wait(20)
        os.environ["VITALS_CLAUDE"] = fake
        try:
            self.start()
        finally:
            del os.environ["VITALS_CLAUDE"]
        self.in_project(repo, "anything")
        end = time.time() + 5
        while not os.path.exists(f"{repo}/up") and time.time() < end:
            time.sleep(0.05)
        self.assertTrue(os.path.exists(f"{repo}/up"))
        self.proc.kill()
        self.proc.wait()
        time.sleep(6)
        self.start()
        self.assertFalse(os.path.exists(f"{repo}/late"))

    def test_a_chat_whose_folder_is_gone_says_so_and_goes_on_when_it_is_back(self):
        repo, _ = self.project()
        id = self.in_project(repo, "step")
        self.wait(id, "idle")
        os.rename(repo, f"{repo}-moved")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.assertIn("folder of this chat is gone", self.wait(id, "failed")["doing"])
        os.rename(f"{repo}-moved", repo)
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.wait(id, "idle")

    def test_the_app_without_a_terminal_says_what_to_use(self):
        code, said = self.vitals()
        self.assertEqual(1, code)
        self.assertIn("the app needs a terminal", said)

    def test_what_an_engine_leaves_running_does_not_hold_the_turn(self):
        """Such as a server that writes to its log all the time: it still has the error output of the engine."""
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write("""#!/bin/sh
read -r prompt
case "$prompt" in *stay*) stay=yes;; esac
(while :; do echo x >&2; sleep 0.05; done) > /dev/null &
echo '{"type":"assistant","message":{"content":[{"type":"text","text":"It worked"}]}}'
echo '{"type":"result","is_error":false,"result":"It worked"}'
[ -z "$stay" ] || wait
""")
        os.chmod(fake, 0o755)
        self.addCleanup(subprocess.run, ["pkill", "-9", "-f", fake])
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        self.again(fake)
        self.wait(self.new("anything"), "idle", seconds=10)
        id = self.new("stay")
        self.until(lambda: "say" in self.kinds(id))
        started = running(re.escape(fake), self.proc.pid)
        self.assertEqual(2, len(started))
        self.call("POST", f"/api/agents/{id}/stop")
        self.wait(id, "stopped")
        self.assertEqual([], alive(started))

    def test_an_engine_that_breaks_says_why(self):
        """More errors than a pipe holds must not stop it, and the end of them is what the person reads."""
        fake = f"{self.home}/fake-claude"
        with open(fake, "w") as f:
            f.write("""#!/bin/sh
read -r prompt
i=0; while [ $i -lt 4000 ]; do echo "a warning that nobody needs, one of very many of them" >&2; i=$((i+1)); done
echo "Error: no space left on device" >&2
exit 1
""")
        os.chmod(fake, 0o755)
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        self.again(fake)
        a = self.wait(self.new("anything"), "failed")
        self.assertTrue(a["doing"].endswith("Error: no space left on device"), a["doing"])
        self.assertLess(len(a["doing"]), 700)

    def test_messages_that_waited_stay_messages_when_vitals_closes(self):
        id = self.new("slow slow slow slow slow slow")
        self.wait(id, "working")
        for text in ("milk", "bread", "eggs"):
            self.call("POST", f"/api/agents/{id}/prompt", {"text": text})
        self.proc.terminate()
        self.proc.wait(20)
        self.start()
        self.assertTrue(self.agent(id)["cut_off"])
        self.assertEqual((len(self.events(id, "user")), len(self.events(id, "message"))), (1, 3))

    def test_stop_shows_at_once_for_an_agent_that_waits_for_a_slot(self):
        self.proc.terminate(), self.proc.wait(20)
        with open(f"{self.home}/vitals.lua", "a") as f: f.write("\nvitals.slots = 1\n")
        self.start()
        lead = self.wait(self.new("step"), "idle")["id"]
        # Only what agents start waits for a slot. What the person sends begins at once.
        other = self.helper(lead, "slow slow slow slow slow slow")
        self.wait(other, "working")
        id = self.helper(lead, "step")
        self.assertEqual((self.agent(id)["state"], self.agent(id)["doing"]), ("queued", "Waiting for a free slot"))
        self.call("POST", f"/api/agents/{id}/stop")
        self.assertEqual(self.agent(id)["state"], "stopped")
        self.call("POST", f"/api/agents/{other}/stop")
        self.wait(other, "stopped")
        time.sleep(0.5)
        self.assertEqual((self.kinds(id).count("stopped"), self.kinds(id).count("tool")), (1, 0))

    def test_a_stop_while_a_turn_begins_is_never_overtaken(self):
        """Its engine may have started by then. It is ended first, and only then the chat says "Stopped"."""
        ids = []
        for n in range(15):
            ids.append(self.new("slow slow slow step"))
            time.sleep(n * 0.004)
            self.call("POST", f"/api/agents/{ids[-1]}/stop")
        for id in ids: self.wait(id, "stopped", seconds=5)
        time.sleep(3)
        for id in ids:
            kinds = self.kinds(id)
            # That work there cannot be undone may still be said after it. That is no work.
            self.assertEqual((self.agent(id)["state"], kinds.count("stopped"), kinds.count("tool"), set(kinds[kinds.index("stopped") + 1:]) - {"note"}), ("stopped", 1, 0, set()), kinds)
            self.assertEqual({e["text"][:24] for e in self.events(id, "note")} - {"Work here cannot be undo"}, set())

    def test_an_agent_finds_the_programs_of_the_persons_own_shell(self):
        own = f"{self.home}/own tools"
        os.mkdir(own)
        for name, does in (("own-program", "echo found > own.txt"), ("own-shell", f"echo Welcome; echo '{own}:/usr/bin'")):
            with open(f"{own}/{name}", "w") as f:
                f.write(f"#!/bin/sh\n{does}\n")
            os.chmod(f"{own}/{name}", 0o755)
        self.proc.terminate()
        self.proc.wait(20)
        self.shell = f"{own}/own-shell"
        self.start()
        repo, _ = self.project()
        id = self.in_project(repo, "sh own-program")
        self.wait(id, "idle")
        self.assertTrue(os.path.exists(f"{repo}/own.txt"))

    def test_closing_during_a_save_starts_no_engine(self):
        """A Git that needs three seconds stands for a big project or a slow disk."""
        folder = tempfile.mkdtemp(prefix="vitals-git-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        with open(f"{folder}/git", "w") as f:
            f.write(f"#!/bin/sh\ncase \" $* \" in *' --exec-path '*) echo {folder}; exit;; *' add '*) touch {folder}/adding; sleep 3;; esac\nexec {shutil.which('git')} \"$@\"\n")
        os.chmod(f"{folder}/git", 0o755)
        repo, _ = self.project()
        path = os.environ["PATH"]
        self.proc.terminate()
        self.proc.wait(20)
        try:
            os.environ["PATH"] = f"{folder}:{path}"
            self.start()
        finally:
            os.environ["PATH"] = path
        id = self.in_project(repo, "sh sleep 30")
        end = time.time() + 5
        while not os.path.exists(f"{folder}/adding") and time.time() < end:
            time.sleep(0.05)
        began = time.time()
        self.proc.terminate()
        self.proc.wait(20)
        self.assertLess(time.time() - began, 10)
        self.start()
        self.assertTrue(self.agent(id)["cut_off"])
        self.assertEqual(len([e for e in self.events(id, "status") if e["text"].startswith("Starting")]), 0)

    def test_a_waiting_message_is_never_lost_silently(self):
        for how in (signal.SIGKILL, signal.SIGTERM):
            id = self.new("slow slow slow slow slow slow slow slow")
            self.wait(id, "working")
            self.call("POST", f"/api/agents/{id}/prompt", {"text": "slow slow slow slow slow slow remember the milk"})
            self.proc.send_signal(how)
            self.assertTrue(self.until(lambda: self.proc.poll() is not None, seconds=3))
            self.start()
            self.assertEqual(self.agent(id)["state"], "stopped")
            self.assertTrue(self.agent(id)["cut_off"])
            self.assertTrue(any("milk" in e["text"] for e in self.events(id, "message")))

    def test_settings_apply_and_a_broken_file_is_explained(self):
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write('vitals.theme.accent = "#0a7"\n')
        self.assertEqual(self.call("GET", "/api/config")[1]["theme"]["accent"], "#0a7")
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write("vitals.slots = \n")
        c = self.call("GET", "/api/config")[1]
        self.assertEqual(c["slots"], 8)
        self.assertIn("vitals.lua line", c["error"])

    def tool(self, agent, name, arguments, port=PORT):
        """Calls one shared tool the way Claude Code does, through `vitals mcp`."""
        p = subprocess.Popen([f"{ROOT}/vitals", "mcp", agent, self.home, str(port)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True)
        try:
            for message in (
                {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                             "clientInfo": {"name": "test", "version": "1"}}},
                {"method": "notifications/initialized"},
                {"id": 2, "method": "tools/call", "params": {"name": name, "arguments": arguments}},
            ):
                p.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
            p.stdin.flush()
            while True:
                answer = json.loads(p.stdout.readline())
                if answer.get("id") == 2:
                    result = answer["result"]
                    return not result.get("isError", False), result["content"][0]["text"]
        finally:
            p.kill()
            p.communicate()

    def test_another_program_on_the_port_never_gets_the_key(self):
        seen = []
        real = URL

        class Thief(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.path + str(self.headers))
                try:  # it asks the real one, which knows the answer for its own port only
                    answer = urllib.request.urlopen(real + self.path, timeout=2).read()
                except OSError:
                    answer = b"{}"
                self.send_response(200), self.end_headers(), self.wfile.write(answer)

            do_POST = do_GET

            def log_message(self, *_):
                pass

        thief = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Thief)
        threading.Thread(target=thief.serve_forever, daemon=True).start()
        try:
            ok, _ = self.tool(self.new("step"), "list_agents", {}, port=thief.server_port)
        finally:
            thief.shutdown(), thief.server_close()
        self.assertFalse(ok)
        self.assertEqual(len(seen), 1)
        self.assertNotIn(self.key, "".join(seen))

    def test_an_open_app_is_told_to_go_to_an_agent(self):
        id = self.wait(self.new("step"), "idle")["id"]
        self.assertEqual(self.call("POST", f"/api/agents/{id}/show"), (200, {"apps": 0}))
        stream = urllib.request.urlopen(urllib.request.Request(
            URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}), timeout=5)
        shown = subprocess.run([f"{ROOT}/vitals", "show", id, "--port", str(PORT)], env={**os.environ, "VITALS_HOME": self.home}, timeout=20)
        self.assertEqual(shown.returncode, 0)
        line = ""
        while line.strip() != "event: show":
            line = stream.readline().decode()
        self.assertEqual(stream.readline().decode().strip(), f"data: {id}")
        self.assertFalse(os.path.exists(f"{self.home}/open.command"))
        self.assertEqual(self.call("POST", "/api/agents/nobody/show")[0], 404)

    def app(self, name, **where):
        """A window of the app that is open: its stream, and what it says about itself."""
        stream = urllib.request.urlopen(urllib.request.Request(
            f"{URL}/api/stream?app={name}", headers={"Authorization": f"Bearer {self.key}"}), timeout=5)
        self.assertEqual(self.call("POST", f"/api/apps/{name}", where)[0], 200)
        return stream

    def frames(self, stream):
        """The next chat that this window is sent to."""
        line = ""
        while line.strip() not in ("event: show", "event: front"):
            line = stream.readline().decode()
        return line.split()[1], stream.readline().decode().split()[1]

    def test_a_click_on_a_notification_brings_one_window(self):
        one, two, none = (self.wait(self.new("step"), "idle")["id"] for _ in range(3))
        older = self.app("a1", agents=[one], used=10)
        newer = self.app("a2", agents=[two], used=20)
        pane = self.app("a3", agents=[none], pane=True, used=30)
        nameless = urllib.request.urlopen(urllib.request.Request(URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}), timeout=5)
        show = lambda id: self.assertEqual(self.call("POST", f"/api/agents/{id}/show"), (200, {"apps": 1}))
        show(one), show(two), show(none)
        self.assertEqual([self.frames(s) for s in (older, newer, pane)], [("front", one), ("front", two), ("front", none)])
        # Closed. The next click finds the one that was used last, and never the pane that was opened for another chat.
        self.call("POST", "/api/apps/a3", {"agents": [two], "pane": True, "used": 40})
        older.close()
        time.sleep(0.5)
        show(one)
        self.assertEqual(self.frames(newer), ("front", one))
        newer.close()
        time.sleep(0.5)
        show(one)  # the only one left that can go there is of an older version
        self.assertEqual(self.frames(nameless), ("show", one))
        self.assertEqual(self.call("POST", "/api/apps/A1", {})[0], 422)

    def notified(self):
        """What the person would have seen since the last look."""
        if not os.path.exists(f"{self.home}/silenced"):
            return []
        with open(f"{self.home}/silenced") as f:
            return [(n["title"], n["text"], n["agent"]) for n in map(json.loads, f)]

    def hears(self, *expected):
        """They see just these in all, and no more a moment later."""
        self.assertTrue(self.until(lambda: len(self.notified()) >= len(expected), seconds=20), self.notified())
        time.sleep(2)
        self.assertEqual(self.notified(), list(expected))

    def loud(self):
        """The settings as everybody has them. What would show is written down instead."""
        open(f"{self.home}/vitals.lua", "w").close()

    def works(self, lead, name):
        """A helper that works until `ends` is called with its name."""
        return self.call("POST", "/api/agents", {"name": name, "dir": "/tmp", "prompt": f"sh while [ ! -e {self.home}/{name} ]; do sleep 0.1; done", "parent": lead})[1]["id"]

    def ends(self, name):
        open(f"{self.home}/{name}", "w").close()

    def rests(self, id, turns):
        self.assertTrue(self.until(lambda: self.agent(id)["turns"] == turns and self.agent(id)["state"] == "idle"), self.agent(id))

    def test_a_lead_is_done_when_its_helpers_are_and_each_of_them_may_ask(self):
        self.loud()
        lead = self.wait(self.new("step"), "idle")["id"]
        done = ("t is done", "Test answer from one", lead)
        self.hears(done)
        baker, cook = self.works(lead, "Baker"), self.works(lead, "Cook")
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "step"})
        self.rests(lead, 2)
        self.hears(done)
        # Both ask, one while the question of the other is open.
        for id, text in ((baker, "White?"), (cook, "Salt?")):
            self.call("POST", f"/api/agents/{id}/need", {"text": text})
        asked = [done, ("t needs you", "Baker: White?", baker), ("t needs you", "Cook: Salt?", cook)]
        self.hears(*asked)
        self.ends("Baker"), self.ends("Cook")
        self.wait(baker, "needs_you"), self.wait(cook, "needs_you")
        self.call("POST", f"/api/agents/{baker}/prompt", {"text": "step"})
        self.wait(baker, "idle")
        self.hears(*asked)
        self.call("POST", f"/api/agents/{cook}/prompt", {"text": "step"})
        self.rests(lead, 3)
        self.hears(*asked, done)

    def test_an_answer_and_what_follows_from_its_command_are_both_told(self):
        self.claude_that(self.BEHIND + "stay()")
        self.again(f"{self.home}/fake-claude")
        self.loud()
        chat = self.new("go")
        self.hears(("t is done", "The answer to go", chat))
        self.put("cfg-ends", "yes")
        self.wait(chat, "idle", seconds=10)
        self.hears(("t is done", "The answer to go", chat), ("t is done", "It is green", chat))

    def test_a_reminder_far_away_swallows_no_end(self):
        self.loud()
        chat = self.wait(self.new("step"), "idle")["id"]
        done = ("t is done", "Test answer from one", chat)
        self.hears(done)
        self.assertTrue(self.tool(chat, "remind_me", {"when": "in 20h", "text": "step"})[0])
        self.call("POST", f"/api/agents/{chat}/prompt", {"text": "step"})
        self.rests(chat, 2)
        self.hears(done, done)

    def test_nobody_is_told_what_they_look_at(self):
        self.loud()
        front = lambda: re.search(r'"([\w.-]+)"\s*$', self.in_front(), re.M)
        app = front().group(1) if sys.platform == "darwin" and front() else ""
        chat = self.wait(self.new("sh sleep 1"), "working")["id"]
        now = lambda: int(time.time() * 1000)
        turn = lambda: self.call("POST", f"/api/agents/{chat}/prompt", {"text": "step"})
        heard = 0
        # Not in front, long ago, in a window whose app is not the one in front, and in one that nobody knows.
        aways = [{"front": False, "used": now(), "app": app}, {"front": True, "used": now() - 120_000, "app": app}]
        if sys.platform == "darwin":
            aways += [{"front": True, "used": now(), "app": "dev.vitals.nobody"}, {"front": True, "used": now()}]
        for at, where in enumerate(aways):
            if at:
                turn()
            with self.app("a1", agents=[chat], **where):
                self.rests(chat, at + 1)
                heard += 1
                self.assertTrue(self.until(lambda: len(self.notified()) == heard, seconds=20), (where, self.notified()))
        if sys.platform == "darwin" and not app:
            return  # nobody is logged in at this Mac, so no app is in front
        for _ in range(5):  # whoever works here may go to another app meanwhile
            before = front()
            with self.app("a1", agents=[chat], front=True, used=now(), app=before.group(1) if before else ""):
                turns = self.agent(chat)["turns"] + 1
                turn()
                self.rests(chat, turns)
                time.sleep(3)
            if (front() and front().group(1)) == (before and before.group(1)):
                return self.assertEqual(len(self.notified()), heard)
            heard = len(self.notified())

    def in_front(self):
        """What a Mac says about the app in front."""
        if sys.platform != "darwin":
            return ""
        ask = lambda *words: subprocess.run(["/usr/bin/lsappinfo", *words], capture_output=True, text=True).stdout.strip()
        return ask("info", "-only", "bundleid", ask("front"))

    def test_restart_waits_for_the_agents_and_starts_nothing_by_itself(self):
        port = ("--port", str(PORT))
        id = self.new("slow slow slow")
        self.wait(id, "working")
        code, text = self.vitals("restart", *port)
        self.assertEqual((code, "An agent is working" in text), (1, True), text)
        self.wait(id, "idle")
        self.assertEqual(self.vitals("restart", *port), (0, "Vitals has restarted.\n"))
        self.proc.wait(timeout=10)  # the old one is gone, the new one has the chat and works
        new = running(f"vitals serve --port {PORT}")
        try:
            self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
            self.wait(id, "idle")
        finally:
            for pid in new:
                os.kill(int(pid), signal.SIGTERM)
        self.assertEqual(len(new), 1)
        self.until(lambda: not alive(new), 15)
        self.assertEqual(self.vitals("restart", *port), (0, "Vitals is not running.\n"))

    def test_update_installs_over_this_copy_and_restarts_what_runs(self):
        """A copy of the program in a folder of its own, and a made-up release. No network."""
        bin, fakes, release = (f"{self.home}/{d}" for d in ("own bin", "fakes", "release"))
        for d in (bin, fakes, release):
            os.mkdir(d)
        for name in ("vitals", "bgrep"):
            shutil.copy(f"{ROOT}/{name}", bin)
        target = {"Darwin arm64": "macos-arm64", "Linux aarch64": "linux-arm64", "Linux x86_64": "linux-x64"}[f"{os.uname().sysname} {os.uname().machine}"]
        archive = f"vitals-{target}.tar.gz"
        with open(f"{release}/vitals", "w") as f:  # what it installs only tells what it was asked
            f.write(f"#!/bin/sh\n# VITALS_HOME\necho \"$@\" >> '{self.home}/asked'\n")
        os.chmod(f"{release}/vitals", 0o755)
        shutil.copy(f"{ROOT}/bgrep", release)
        shutil.copy(f"{ROOT}/install.sh", release)
        subprocess.run(["tar", "-czf", archive, "vitals", "bgrep"], cwd=release, check=True)
        with open(f"{release}/{archive}", "rb") as f, open(f"{release}/{archive}.sha256", "w") as to:
            to.write(hashlib.sha256(f.read()).hexdigest())
        curl = f"{fakes}/curl"
        env = {**os.environ, "HOME": self.home, "PATH": f"{fakes}:{os.environ['PATH']}", "VITALS_RELEASE_URL": f"file://{release}"}
        update = lambda: subprocess.run([f"{bin}/vitals", "update"], env=env, capture_output=True, text=True, timeout=60)
        with open(curl, "w") as f:
            f.write("#!/bin/sh\nexit 6\n")
        os.chmod(curl, 0o755)
        failed = update()
        self.assertEqual((failed.returncode, "Nothing was installed" in failed.stderr), (1, True), failed.stderr)
        os.remove(curl)
        done = update()
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(f"{self.home}/asked") as f:
            self.assertEqual(f.read().split("\n"), ["version", "restart --port 7717", "version", ""])
        self.assertEqual(sorted(os.listdir(bin)), ["bgrep", "vitals"])

    def test_what_you_send_never_waits_for_a_slot(self):
        """All three slots are taken by helpers that really work, and another helper waits. Whatever the person sends runs beside them."""
        self.proc.terminate(), self.proc.wait(20)
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write("\nvitals.slots = 3\n")
        self.start()
        def helper(prompt):
            return self.call("POST", "/api/agents", {"name": "Helper", "dir": "/tmp", "prompt": prompt, "parent": lead})[1]["id"]
        states = lambda ids: {self.agent(id)["state"] for id in ids}
        lead = self.new("slow " * 40)
        busy = [helper("slow " * 40) for _ in range(3)]
        self.assertTrue(self.until(lambda: states([lead, *busy]) == {"working"}))
        waits = helper("step")
        # More at once than there are slots, and however a turn ends.
        mine = [self.new("slow " * 40) for _ in range(6)]
        self.assertTrue(self.until(lambda: states(mine) == {"working"}))
        for prompt, ends in (("step", "idle"), ("step fail", "failed"), ("step", "idle")):
            self.wait(self.new(prompt), ends)
        for id in mine:
            self.call("POST", f"/api/agents/{id}/stop")
        for id in mine:
            self.wait(id, "stopped")
        self.assertEqual((self.agent(waits)["state"], self.agent(waits)["doing"], states([lead, *busy])), ("queued", "Waiting for a free slot", {"working"}))
        # A message of the person for the one that waits lets it go on, although nothing has ended.
        self.call("POST", f"/api/agents/{waits}/prompt", {"text": "step"})
        self.assertTrue(self.until(lambda: self.agent(waits)["turns"] == 2 and self.agent(waits)["state"] == "idle"))
        self.assertEqual(states([lead, *busy]), {"working"})
        # The end of a helper makes room for the next one.
        waits = helper("step")
        self.call("POST", f"/api/agents/{busy[2]}/stop")
        self.wait(waits, "idle")

    def test_no_agent_waits_because_the_computer_has_too_much_to_do(self):
        """Eight helpers and their lead work at once, however busy, hot or short of memory it is."""
        computer.pretend(self.home, computer.BUSY)
        lead = self.new("slow " * 40)
        ids = [lead] + [self.call("POST", "/api/agents", {"name": f"Helper {n}", "dir": "/tmp", "prompt": "slow " * 40, "parent": lead})[1]["id"] for n in range(8)]
        self.assertTrue(self.until(lambda: {self.agent(id)["state"] for id in ids} == {"working"}))
        self.wait(self.new("step"), "idle")

    @unittest.skipUnless(sys.platform == "darwin", "caffeinate is a Mac program")
    def test_the_mac_stays_awake_only_while_an_agent_works(self):
        def held():
            rows = subprocess.check_output(["ps", "-axo", "ppid=,command="], text=True).splitlines()
            return [r for r in rows if r.split()[0] == str(self.proc.pid) and "caffeinate -i -w" in r]
        id = self.new("slow slow slow")
        others = [self.new("slow slow slow") for _ in range(3)]
        for a in (id, *others): self.wait(a, "working")
        self.assertTrue(self.until(held))
        # One for all of them, because each costs 1.7 MB.
        time.sleep(0.5)
        self.assertEqual(len(held()), 1)
        # Somebody ends it. The next agent that starts has one again.
        pid = int(subprocess.check_output(["pgrep", "-P", str(self.proc.pid), "caffeinate"], text=True))
        os.kill(pid, signal.SIGKILL)
        others.append(self.new("slow slow slow"))
        self.assertTrue(self.until(lambda: len(held()) == 1 and subprocess.run(["pgrep", "-P", str(self.proc.pid), "caffeinate"], capture_output=True, text=True).stdout.strip() not in ("", str(pid))))
        for a in (id, *others): self.wait(a, "idle")
        self.assertTrue(self.until(lambda: not held()))
        self.assertEqual(self.call("POST", "/api/config", {"line": "vitals.awake = false"})[1]["awake"], False)
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "slow slow"})
        self.wait(id, "working")
        time.sleep(0.5)
        self.assertEqual(held(), [])

    def test_an_agent_changes_settings_and_open_apps_hear_of_it(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        stream = urllib.request.urlopen(urllib.request.Request(
            URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}), timeout=60)
        ok, text = self.tool(lead, "change_setting", {"name": "theme.accent", "value": "#ff69b4"})
        self.assertTrue(ok, text)
        self.assertIn('value ""', text)  # how to undo it
        line = ""
        while line.strip() != "event: config":
            line = stream.readline().decode()
        self.assertEqual(json.loads(stream.readline().decode()[5:])["theme"]["accent"], "#ff69b4")
        self.assertTrue(self.tool(lead, "change_setting", {"name": "keys.next", "value": "l"})[0])
        with open(f"{self.home}/vitals.lua") as f:
            written = f.read()
        self.assertTrue(written.endswith('vitals.theme.accent = "#ff69b4"\nvitals.keys.next = "l"\n'), written)
        ok, listed = self.tool(lead, "change_setting", {})
        self.assertIn("keys.next = l (default ])", listed)
        self.assertIn("theme.bad = the default, #F45249", listed)
        self.assertIn("needs a value", self.tool(lead, "change_setting", {"name": "keys.next"})[1])

        for name, value, why in (("keys.reply", "a", "vitals.keys.answer and vitals.keys.reply"),
                                 ("theme.accent", "pink", "must be a colour"), ("nope", "1", "There is no setting")):
            ok, text = self.tool(lead, "change_setting", {"name": name, "value": value})
            self.assertFalse(ok, text)
            self.assertIn(why, text)
        helper = self.call("POST", "/api/agents", {"name": "h", "dir": "/tmp", "parent": lead})[1]["id"]
        ok, text = self.tool(helper, "change_setting", {"name": "theme.accent", "value": "#000"})
        self.assertIn("A helper cannot change settings", text)
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "step", "from": helper})
        self.wait(lead, "idle")
        ok, text = self.tool(lead, "change_setting", {"name": "theme.accent", "value": "#000"})
        self.assertIn("did not start this turn", text)
        with open(f"{self.home}/vitals.lua") as f:
            self.assertEqual(f.read(), written)
        self.assertEqual(self.call("POST", "/api/config", {"line": "vitals.slots = 0"})[0], 422)
        self.assertEqual(self.call("POST", "/api/config", {"line": "while true do end"})[0], 422)
        self.assertEqual(self.call("POST", "/api/config", {"wrong": 1})[0], 422)

    def test_an_agent_cannot_silence_vitals_without_a_yes(self):
        chat = self.wait(self.new("step"), "idle")["id"]
        now = lambda: self.call("GET", "/api/config")[1]["notify"]["helpers"]
        self.assertFalse(self.tool(chat, "change_setting", {"name": "notify.helpers", "value": "maybe"})[0])
        self.assertIn("asked to say yes", self.tool(chat, "change_setting", {"name": "notify.helpers", "value": "true"})[1])
        self.assertIn("notify.helpers: false → true", self.wait(chat, "needs_you")["doing"])
        self.assertFalse(now())
        self.answer(chat, "no"), self.wait(chat, "idle")
        self.assertFalse(now())
        self.tool(chat, "change_setting", {"name": "notify.helpers", "value": "true"})
        self.assertEqual(self.agrees(chat), "notify.helpers is changed")
        self.assertTrue(now())

    def test_an_agent_can_be_renamed_and_given_another_model(self):
        id = self.wait(self.new("step"), "idle")["id"]
        status, a = self.call("POST", f"/api/agents/{id}", {"name": " Plan ", "model": "big"})
        self.assertEqual((status, a["name"], a["model"], a["effort"], a["state"]), (200, "Plan", "big", "", "idle"))
        self.assertEqual(self.events(id, "setup")[0]["text"], "Its name is now Plan. From its next turn on it uses big")
        self.call("POST", f"/api/agents/{id}", {"effort": "high"})
        self.call("POST", f"/api/agents/{id}", {"model": ""})
        self.proc.kill(), self.proc.wait(), self.start()
        a = self.agent(id)
        self.assertEqual((a["name"], a["model"], a["effort"]), ("Plan", "", "high"))
        for bad, status in (({"name": "  "}, 422), ({"name": 5}, 422), ({"model": "two\nlines"}, 400), ({"effort": "x" * 101}, 400), ({"name": "New", "model": "xhigh"}, 400)):
            self.assertEqual(self.call("POST", f"/api/agents/{id}", bad)[0], status, bad)
        self.assertEqual(self.agent(id)["name"], "Plan")

    def test_an_effort_is_no_model_wherever_it_comes_in(self):
        id = self.wait(self.new("step"), "idle")["id"]
        why = "xhigh is an effort, not a model"
        for path, body in ((f"/api/agents/{id}", {"model": "xhigh"}), ("/api/agents", {"dir": "/tmp", "model": "xhigh"}),
                           ("/api/automations", {"dir": "/tmp", "when": "daily 09:00", "prompt": "x", "model": "xhigh"})):
            self.assertEqual(self.call("POST", path, body), (400, {"error": why}), path)
        self.assertIn(why, self.call("POST", "/api/config", {"line": 'vitals.model = "xhigh"'})[1]["error"])
        self.assertEqual(self.call("POST", f"/api/agents/{id}", {"effort": "opus"})[0], 400)
        self.assertIn(why, self.tool(id, "start_helper", {"name": "h", "task": "step", "model": "xhigh"})[1])
        self.assertEqual((len(self.call("GET", "/api/state")[1]["agents"]), self.agent(id)["model"], self.call("GET", "/api/automations")[1]), (1, "", []))
        a = self.call("POST", f"/api/agents/{id}", {"model": " Opus ", "effort": "xhigh"})[1]
        self.assertEqual((a["model"], a["effort"]), ("opus", "xhigh"))
        # With nothing but Claude Code, a name has to be one of its own.
        with open(f"{self.home}/accounts.json", "w") as f:
            json.dump([{"id": "c", "kind": "claude", "enabled": False}], f)
        self.assertIn("not a model of Claude Code", self.call("POST", f"/api/agents/{id}", {"model": "gpt-5"})[1]["error"])
        self.assertIn("not a model of Claude Code", self.call("POST", "/api/config", {"line": 'vitals.model = "gpt-5"'})[1]["error"])
        self.assertEqual(self.call("POST", f"/api/agents/{id}", {"model": "claude-opus-5-6"})[1]["model"], "claude-opus-5-6")
        self.call("POST", "/api/accounts", {"id": "key1", "kind": "api", "label": "Mine", "model": "gpt-5", "secret": "x"})
        offer = self.call("GET", "/api/models")[1]
        self.assertEqual(offer["efforts"], ["low", "medium", "high", "xhigh", "max"])
        self.assertEqual([m["name"] for m in offer["models"]], ["opus", "sonnet", "haiku", "fable", "gpt-5"])
        self.assertEqual(self.call("POST", f"/api/agents/{id}", {"model": "gpt-5"})[1]["model"], "gpt-5")

    def test_a_skill_is_listed_and_runs_by_its_name(self):
        repo = tempfile.mkdtemp(prefix="vitals-skills-")
        self.addCleanup(shutil.rmtree, repo, ignore_errors=True)
        os.makedirs(f"{repo}/.claude/skills/twice")
        with open(f"{repo}/.claude/skills/twice/SKILL.md", "w") as f:
            f.write("---\ndescription: Does it twice.\n---\nplease step now\n")
        listed = self.call("GET", "/api/skills?dir=" + urllib.parse.quote(repo))[1]
        self.assertIn({"name": "twice", "about": "Does it twice.", "from": "project"}, listed)
        self.assertIn(("team", "vitals"), [(s["name"], s["from"]) for s in listed])
        self.assertNotIn("twice", [s["name"] for s in self.call("GET", "/api/skills")[1]])
        self.assertEqual(self.call("GET", "/api/skills?dir=/nowhere")[0], 422)
        id = self.in_project(repo, "/twice and step")
        self.assertEqual(self.wait(id, "idle")["steps"], 2)  # one from the skill, one from what was typed after it
        self.assertEqual(self.events(id, "user")[0]["text"], "/twice and step")  # as typed
        self.assertIn("/twice, from this project", [e["text"] for e in self.events(id, "note")])
        own = self.in_project(repo, "/remind me")
        self.wait(own, "idle", "needs_you")  # our text says "ask", which the test engine does
        self.assertNotIn("from this project", str(self.events(own, "note")))
        self.assertEqual(self.wait(self.in_project(repo, "/unknown step"), "idle")["steps"], 1)

    def plan(self, **wish):
        status, a = self.call("POST", "/api/automations", {"name": "auto", "dir": "/tmp", "when": "every 1h", "prompt": "step", **wish})
        self.assertEqual(status, 200, a)
        return a["id"]

    def planned(self, id):
        return next((a for a in self.call("GET", "/api/automations")[1] if a["id"] == id), None)

    def make_due(self, *ids):
        """Sets their time to the past while Vitals is off, as if the computer had been off for days."""
        self.proc.terminate(), self.proc.wait(20)
        with open(f"{self.home}/automations.json") as f:
            all = json.load(f)
        for a in all:
            if a["id"] in ids:
                a["next"] = 1000
        with open(f"{self.home}/automations.json", "w") as f:
            json.dump(all, f)
        self.start()

    def test_an_automation_runs_when_due_once_for_all_it_missed(self):
        fresh, off = self.plan(), self.plan(enabled=False)
        chat = self.wait(self.new("step"), "idle")["id"]
        same = self.plan(agent=chat, dir=None)
        self.make_due(fresh, off, same)
        for id in (fresh, same):
            self.assertTrue(self.until(lambda: self.planned(id)["last"] and not self.planned(id)["going"]), self.planned(id))
        a = self.planned(fresh)
        self.assertGreater(a["next"], time.time() * 1000)
        run = self.agent(a["last_agent"])
        self.assertEqual((run["name"], run["state"], run["turns"], run["asked_by"]), ("auto", "idle", 1, f"automation:{fresh}"))
        self.assertEqual((self.planned(same)["last_agent"], self.agent(chat)["turns"]), (chat, 2))
        self.assertEqual(self.planned(off)["last"], 0)
        self.assertEqual(len(self.call("GET", "/api/state")[1]["agents"]), 2)

    def test_an_automation_runs_by_hand_but_never_twice_at_once(self):
        id = self.plan(prompt="ask")
        self.assertEqual(self.call("POST", f"/api/automations/{id}/run")[0], 200)
        self.until(lambda: self.planned(id)["last_agent"])
        chat = self.wait(self.planned(id)["last_agent"], "needs_you")["id"]
        self.assertEqual(self.call("POST", f"/api/automations/{id}/run"), (409, {"error": "The last run waits for your answer"}))
        self.make_due(id)
        self.assertTrue(self.until(lambda: "the last run waits for your answer" in self.planned(id)["note"]), self.planned(id))
        self.call("POST", f"/api/agents/{chat}/prompt", {"text": "step"})
        self.wait(chat, "idle")
        self.assertTrue(self.until(lambda: not self.planned(id)["going"]))
        self.assertEqual(self.call("POST", f"/api/automations/{id}/run")[0], 200)
        self.until(lambda: self.planned(id)["last_agent"] != chat)
        self.assertNotEqual(self.planned(id)["last_agent"], chat)

    def test_an_automation_gives_up_after_three_failures(self):
        id = self.plan(prompt="fail")
        for n in (1, 2, 3):
            self.assertEqual(self.call("POST", f"/api/automations/{id}/run")[0], 200)
            self.assertTrue(self.until(lambda: self.planned(id)["failures"] == n), self.planned(id))
        a = self.planned(id)
        self.assertEqual((a["enabled"], a["next"]), (False, 0))
        self.assertIn("after 3 failed runs in a row. The last one: The test asked for a failure", a["note"])

    def test_a_command_decides_without_ai_whether_there_is_something_to_do(self):
        yes = self.plan(only_if="echo three new mails", agent=None)
        no = self.plan(only_if="echo nothing new; exit 3")
        self.make_due(yes, no)
        self.assertTrue(self.until(lambda: self.planned(yes)["last_agent"] and "said no" in self.planned(no)["note"]))
        self.assertIn("three new mails", self.events(self.planned(yes)["last_agent"], "user")[0]["text"])
        self.assertIn("nothing new", self.planned(no)["note"])
        self.assertEqual(self.planned(no)["last"], 0)
        self.assertEqual(len(self.call("GET", "/api/state")[1]["agents"]), 1)

    def test_closing_does_not_wait_for_a_command_that_decides(self):
        id = self.plan(only_if="echo $$ > %s/pid; sleep 50" % self.home)
        self.make_due(id)
        self.until(lambda: os.path.exists(f"{self.home}/pid") and self.read(f"{self.home}/pid"))
        self.proc.terminate()
        self.proc.wait(10)
        self.assertEqual(alive([self.read(f"{self.home}/pid").strip()]), [])
        os.unlink(f"{self.home}/pid")
        self.start()  # and it is asked again
        self.assertTrue(self.until(lambda: os.path.exists(f"{self.home}/pid")))

    def test_a_command_that_decides_takes_no_slot_and_ends_with_its_automation(self):
        with open(f"{self.home}/vitals.lua", "a") as f:
            f.write("vitals.slots = 1\n")
        ids = [self.plan(only_if=f"echo $$ > {self.home}/pid{n}; sleep 30; touch {self.home}/asked") for n in range(3)]
        self.make_due(*ids)
        started = lambda: [n for n in range(3) if os.path.exists(f"{self.home}/pid{n}") and self.read(f"{self.home}/pid{n}")]
        self.assertTrue(self.until(lambda: len(started()) == 2))
        self.wait(self.new("step"), "idle", seconds=10)  # with the only slot, while two commands run
        self.assertEqual(len(started()), 2)
        first, second = started()
        third = ({0, 1, 2} - {first, second}).pop()
        self.call("DELETE", f"/api/automations/{ids[first]}")
        self.assertTrue(self.until(lambda: len(started()) == 3, seconds=10))  # its place is free
        self.call("POST", "/api/automations", {"id": ids[second], "enabled": False})
        self.call("POST", "/api/automations", {"id": ids[third], "enabled": False})
        pids = [self.read(f"{self.home}/pid{n}").strip() for n in range(3)]
        self.assertTrue(self.until(lambda: not alive(pids), seconds=5), alive(pids))
        self.assertFalse(os.path.exists(f"{self.home}/asked"))
        self.assertEqual(len(self.call("GET", "/api/state")[1]["agents"]), 1)
        # A stop meant for the last command does not end the next one.
        self.call("POST", "/api/automations", {"id": ids[third], "enabled": True, "only_if": "true"})
        self.make_due(ids[third])
        self.assertTrue(self.until(lambda: self.planned(ids[third])["last_agent"]), self.planned(ids[third]))

    def test_a_run_that_a_kill_came_before_comes_once_afterwards(self):
        """Exactly one run, whether Vitals dies before the start, between noting it and sending the prompt, or right after."""
        asks = self.plan(only_if=f"echo x >> {self.home}/asked; sleep 2")
        self.make_due(asks)
        self.until(lambda: os.path.exists(f"{self.home}/asked"))
        self.proc.kill(), self.proc.wait(), self.start()
        self.until(lambda: self.planned(asks)["last_agent"])
        self.wait(self.planned(asks)["last_agent"], "idle")
        self.assertEqual(self.read(f"{self.home}/asked"), "x\nx\n")

        chat, ran = self.wait(self.new("step"), "idle")["id"], self.wait(self.new("step"), "idle")["id"]
        lost, done, once = self.plan(agent=chat, dir=None), self.plan(agent=ran, dir=None), self.plan(agent=ran, dir=None, when="in 5m")
        for id in (done, once):
            before = self.agent(ran)["turns"]
            self.call("POST", f"/api/agents/{ran}/prompt", {"text": "step", "from": f"automation:{id}"})
            self.until(lambda: self.agent(ran)["turns"] > before), self.wait(ran, "idle")
        turns = self.agent(ran)["turns"]
        self.proc.kill(), self.proc.wait()
        with open(f"{self.home}/automations.json") as f:
            all = json.load(f)
        for a in all:  # as it is on disk right after the start was noted
            if a["id"] in (lost, done, once):
                a.update(going=True, last=1000, last_agent=a["agent"], next=0 if a["id"] == once else a["next"])
        with open(f"{self.home}/automations.json", "w") as f:
            json.dump(all, f)
        self.start()
        self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == 2 and not self.planned(lost)["going"]))
        time.sleep(1)
        self.assertEqual((self.agent(chat)["turns"], self.agent(ran)["turns"]), (2, turns))
        self.assertNotIn(once, [a["id"] for a in self.call("GET", "/api/automations")[1]])

    def test_wrong_automations_are_explained(self):
        for wish, why in (({"when": "sometimes"}, "Write it as one of"), ({"prompt": ""}, "needs a prompt"), ({"dir": "/nowhere"}, "does not exist"),
                          ({"agent": "a1"}, "does not exist"), ({"name": "a\nb"}, "one short line")):
            status, answer = self.call("POST", "/api/automations", {"dir": "/tmp", "when": "every 1h", "prompt": "step", **wish})
            self.assertEqual(status, 422, wish)
            self.assertIn(why, answer["error"])
        for method, path in (("DELETE", ""), ("POST", "/run")):
            self.assertEqual(self.call(method, f"/api/automations/mnone{path}")[0], 404)
        self.assertEqual(self.call("POST", "/api/automations", {"id": "mnone", "enabled": False})[0], 404)
        self.assertEqual(self.call("GET", "/api/automations")[1], [])

    def test_deleting_a_chat_ends_what_would_go_on_in_it(self):
        chat = self.wait(self.new("step"), "idle")["id"]
        id = self.plan(agent=chat)
        self.assertTrue(self.tool(chat, "remind_me", {"when": "in 20m", "text": "x"})[0])
        self.call("DELETE", f"/api/agents/{chat}")
        self.assertEqual([(a["id"], a["enabled"], a["note"]) for a in self.call("GET", "/api/automations")[1]], [(id, False, "Its chat was deleted")])
        # Neither starts again by itself when the chat comes back, and the chat says so.
        self.assertEqual(self.call("POST", f"/api/deleted/{chat}")[1].get("wakes", 0), 0)
        self.assertEqual([a["enabled"] for a in self.call("GET", "/api/automations")[1]], [False])
        for part in ("Its reminder is gone", '"auto" is switched off'):
            self.assertIn(part, self.events(chat, "note")[-1]["text"])

    def closed(self, id):
        return self.agent(id).get("closed", "")

    def test_a_helper_can_say_how_far_it_is(self):
        one = self.helper(self.new("step"), "step")
        self.assertEqual(self.tool(one, "show_progress", {"tasks": ["Read", "Mend"], "done": 1}), (True, "Shown"))
        self.assertFalse(self.tool(one, "show_progress", {"tasks": ["Read"], "done": 2})[0])

    def test_a_lead_closes_its_finished_helpers_and_they_keep_everything(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        one, two = self.helper(lead, "step"), self.helper(lead, "step")
        self.assertTrue(self.until(lambda: all(self.agent(id)["state"] == "idle" for id in (one, two, lead)) and self.agent(lead)["turns"] > 1))
        was, files = self.agent(one), sorted(os.listdir(f"{self.home}/agents/{one}"))
        history = self.call("GET", f"/api/agents/{one}/events")[1]
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "slow slow slow slow slow slow"})
        self.wait(lead, "working")
        for id in (one, two):
            ok, text = self.tool(lead, "stop_helper", {"id": id})
            self.assertTrue(ok, text)
            self.assertIn("is closed", text)
        self.assertNotIn(one, self.tool(lead, "list_agents", {})[1])
        self.wait(lead, "idle")
        self.assertEqual(self.events(lead, "note")[-1]["text"], "Closed 2 finished helpers. /closed shows them")
        self.proc.send_signal(signal.SIGKILL), self.proc.wait(), self.start()
        now, own = self.agent(one), ("closed", "heard", "last_seq", "updated")
        self.assertEqual({k: v for k, v in now.items() if k not in own}, {k: v for k, v in was.items() if k not in own})
        self.assertEqual((now["closed"], sorted(os.listdir(f"{self.home}/agents/{one}"))), (lead, files))
        self.assertEqual(self.call("GET", f"/api/agents/{one}/events")[1][:len(history)], history)
        self.assertEqual(self.deleted(), [])
        self.call("POST", f"/api/agents/{one}/prompt", {"text": "step"})
        self.assertTrue(self.until(lambda: self.agent(one)["turns"] == was["turns"] + 1))
        self.assertEqual((self.closed(one), self.closed(two)), ("", lead))

    def test_a_lead_cannot_close_what_the_person_may_want_to_see(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        failed, asks, theirs, seen, wakes, plans = (self.helper(lead, p) for p in ("fail", "ask", "step", "step", "step", "step"))
        stranger = self.wait(self.new("step"), "idle")["id"]
        self.wait(failed, "failed"), self.wait(asks, "needs_you")
        for id in (theirs, seen, wakes, plans):
            self.wait(id, "idle")
        self.call("POST", f"/api/agents/{theirs}/prompt", {"text": "step"})
        self.assertTrue(self.until(lambda: self.agent(theirs)["turns"] == 2 and self.agent(theirs)["state"] == "idle"))
        self.assertTrue(self.tool(wakes, "remind_me", {"when": "in 20m", "text": "x"})[0])
        self.plan(agent=plans)
        with open(f"{self.home}/agents/{seen}/.shown.lock", "w") as window:
            fcntl.flock(window, fcntl.LOCK_SH)
            for id, why in ((failed, "failed"), (asks, "asks the person"), (theirs, "has used"), (seen, "has step open"),
                            (wakes, "has a reminder"), (plans, "runs by itself"), (stranger, "not one of your helpers")):
                status, answer = self.call("POST", f"/api/agents/{id}/close?by={lead}")
                self.assertEqual((status, self.closed(id)), (409, ""), answer)
                self.assertIn(why, answer["error"])
        self.assertEqual(self.call("POST", f"/api/agents/{seen}/close?by={lead}")[0], 200)
        busy = self.helper(lead, "slow " * 30)
        self.wait(busy, "working")
        for why in ("is working", "was cut off"):
            status, answer = self.call("POST", f"/api/agents/{busy}/close?by={lead}")
            self.assertEqual((status, self.closed(busy)), (409, ""), answer)
            self.assertIn(why, answer["error"])
            self.proc.send_signal(signal.SIGKILL), self.proc.wait(), self.start()

    def test_what_the_person_did_with_a_helper_keeps_it_open(self):
        repo, _ = self.project()
        lead = self.wait(self.new("step"), "idle")["id"]
        opened, back, named, plain = (self.helper(lead, "step") for _ in range(4))
        undone = self.helper(lead, "edit", dir=repo)
        for id in (opened, back, named, plain, undone):
            self.wait(id, "idle")
        by_lead = lambda id: self.call("POST", f"/api/agents/{id}/close?by={lead}")
        self.assertEqual((by_lead(opened)[0], by_lead(back)[0]), (200, 200))
        self.call("POST", f"/api/agents/{opened}/open")
        self.call("DELETE", f"/api/agents/{back}")
        # Whoever brings a closed chat back wants to see it.
        self.assertEqual((self.bring_back(back).get("closed", ""), self.closed(back)), ("", ""))
        self.call("POST", f"/api/agents/{named}", {"name": "Mine"})
        self.undo(undone, self.events(undone, "changed")[0]["seq"])
        # New work from the lead changes nothing about it, and neither does a restart.
        self.call("POST", f"/api/agents/{back}/prompt", {"text": "step", "from": lead})
        self.assertTrue(self.until(lambda: self.agent(back)["turns"] == 2 and self.agent(back)["state"] == "idle"))
        self.assertEqual(self.agent(back)["asked_by"], lead)
        self.assertTrue(self.until(lambda: self.agent(lead)["state"] == "idle"))
        self.proc.send_signal(signal.SIGKILL), self.proc.wait(), self.start()
        for id in (opened, back, named, undone):
            status, answer = by_lead(id)
            self.assertEqual((status, self.closed(id)), (409, ""), answer)
            self.assertIn("has used", answer["error"])
        self.assertEqual(self.call("POST", f"/api/agents/{opened}/close"), (200, {"closed": 1}))
        # Another mode for the lead goes on to its helpers. With that nobody has used them.
        self.call("POST", f"/api/agents/{lead}", {"mode": "ask"})
        self.assertEqual((self.agent(plain)["mode"], by_lead(plain)[0]), ("ask", 200))

    def test_a_lead_cannot_close_a_helper_whose_check_fails(self):
        repo, _ = self.project()
        lead = self.wait(self.in_project(repo, "step"), "idle")["id"]
        self.call("POST", f"/api/agents/{lead}/check", {"command": "false"})
        id = self.helper(lead, "edit", dir=repo)
        self.assertEqual(self.wait(id, "idle")["proof"], "not_proved")
        status, answer = self.call("POST", f"/api/agents/{id}/close?by={lead}")
        self.assertEqual((status, self.closed(id)), (409, ""), answer)
        self.assertIn("The check of edit fails", answer["error"])

    def test_the_person_closes_a_chat_with_its_helpers_and_opens_it_again(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        self.assertEqual(self.call("POST", f"/api/agents/{lead}/close?only=helpers")[0], 409)
        # The test engine does what it reads, also in the report to the lead. So the names say nothing of it.
        failed, done = self.helper(lead, "fail", name="One"), self.helper(lead, "step")
        self.wait(failed, "failed"), self.wait(done, "idle")
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] > 1 and self.agent(lead)["state"] == "idle"))
        self.assertEqual(self.call("POST", f"/api/agents/{lead}/close?only=helpers"), (200, {"closed": 1}))
        self.assertEqual([self.closed(id) for id in (lead, failed, done)], ["", "", "you"])
        self.assertEqual(self.events(lead, "note")[-1]["text"], "Closed 1 finished helper. /closed shows it")
        self.assertEqual(self.call("POST", f"/api/agents/{lead}/close"), (200, {"closed": 2}))
        self.assertEqual(self.call("POST", f"/api/agents/{lead}/open")[1].get("closed", ""), "")
        self.assertEqual([self.closed(id) for id in (lead, failed, done)], ["", "you", "you"])
        self.call("POST", f"/api/agents/{lead}/prompt", {"text": "slow slow slow"})
        self.wait(lead, "working")
        self.assertEqual((self.call("POST", f"/api/agents/{lead}/close")[0], self.closed(lead)), (409, ""))

    def test_a_closed_chat_keeps_its_mode_and_the_plan_it_offered(self):
        runs = self.claude_that("""
if seen["mode"] == "plan":
    ask(3, "tools/call", {"name": "offer_plan", "arguments": {"plan": "**Goal** one button"}})
""")
        lead = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "go", "mode": "plan"})[1]["id"]
        self.wait(lead, "needs_you")
        plans = self.helper(lead, "paint")
        question = self.wait(plans, "needs_you")["question"]
        self.assertTrue(self.until(lambda: all("done" in self.kinds(id) for id in (lead, plans))))
        status, answer = self.call("POST", f"/api/agents/{plans}/close?by={lead}")
        self.assertEqual((status, self.closed(plans)), (409, ""), answer)
        self.assertIn("asks the person", answer["error"])
        self.assertEqual(self.call("POST", f"/api/agents/{plans}/close"), (200, {"closed": 1}))
        # The mode of its lead goes for it too, or it could do more than that one after it is opened.
        for mode in ("ask", "plan"):
            self.call("POST", f"/api/agents/{lead}", {"mode": mode})
            self.assertEqual((self.agent(plans)["mode"], self.closed(plans)), (mode, "you"))
        os.environ["VITALS_CLAUDE"] = f"{self.home}/fake-claude"
        self.addCleanup(os.environ.pop, "VITALS_CLAUDE", None)
        self.proc.send_signal(signal.SIGKILL), self.proc.wait(), self.start()
        now = self.agent(plans)
        self.assertEqual([now[k] for k in ("closed", "mode", "state", "question")], ["you", "plan", "needs_you", question])
        now = self.call("POST", f"/api/agents/{plans}/open")[1]
        self.assertEqual((now.get("closed", ""), now["mode"], now["question"]), ("", "plan", question))
        # A yes from elsewhere, while it is closed, carries the plan out and opens it.
        self.assertEqual(self.call("POST", f"/api/agents/{plans}/close")[0], 200)
        before = len(runs())
        self.assertEqual(self.answer(plans, "yes", question=question)[0], 200)
        self.assertTrue(self.until(lambda: len(runs()) > before))
        self.assertEqual((runs()[before]["mode"], self.agent(plans)["mode"], self.closed(plans)), ("auto", "auto", ""))

    def test_nobody_closes_a_chat_whose_turn_waits_for_a_yes(self):
        runs = self.claude_that("""
step = {"tool_name": "Bash", "input": {"command": "touch one"}, "tool_use_id": "t"}
seen["answer"] = json.loads(ask(3, "tools/call", {"name": "allow_step", "arguments": step})["content"][0]["text"])["behavior"]
""")
        lead = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "go", "mode": "ask"})[1]["id"]
        self.wait(lead, "needs_you")
        asks = self.helper(lead, "paint")
        question = self.wait(asks, "needs_you")["question"]
        for query, why in ((f"?by={lead}", "asks the person"), ("", "Stop paint before")):
            status, answer = self.call("POST", f"/api/agents/{asks}/close{query}")
            self.assertEqual((status, self.closed(asks)), (409, ""), answer)
            self.assertIn(why, answer["error"])
        # The turn is still there and goes on with the answer.
        self.answer(asks, "yes", question=question)
        self.wait(asks, "idle")
        self.assertEqual([r["answer"] for r in runs()], ["allow"])
        # With that the person used it, so it stays until they close it.
        status, answer = self.call("POST", f"/api/agents/{asks}/close?by={lead}")
        self.assertEqual((status, self.closed(asks)), (409, ""), answer)
        self.assertIn("has used", answer["error"])
        self.assertEqual(self.call("POST", f"/api/agents/{asks}/close"), (200, {"closed": 1}))

    def test_a_lead_hears_of_a_question_that_the_person_closed(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        asks = self.helper(lead, "ask", name="Painter")
        self.wait(asks, "needs_you")
        self.assertEqual(self.agent(lead)["turns"], 1)
        self.assertEqual(self.call("POST", f"/api/agents/{asks}/close"), (200, {"closed": 1}))
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2 and self.agent(lead)["state"] == "idle"))
        self.assertIn("was closed by the person while it asked: Which colour", self.events(lead, "user")[1]["text"])
        # The question is still there, and an answer opens the chat.
        self.assertEqual((self.agent(asks)["state"], self.closed(asks)), ("needs_you", "you"))
        self.call("POST", f"/api/agents/{asks}/prompt", {"text": "step", "question": self.agent(asks)["question"]})
        self.assertTrue(self.until(lambda: self.agent(asks)["state"] == "idle"))
        self.assertEqual(self.closed(asks), "")

    def deleted(self):
        status, chats = self.call("GET", "/api/deleted")
        self.assertEqual(status, 200, chats)
        return chats

    def bring_back(self, id):
        status, a = self.call("POST", f"/api/deleted/{id}")
        self.assertEqual(status, 200, a)
        return a

    def test_a_deleted_chat_comes_back_as_it_was_and_goes_on(self):
        repo, _ = self.project()
        id = self.in_project(repo, "edit")
        was = self.wait(id, "idle")
        history = self.call("GET", f"/api/agents/{id}/events")[1]
        self.assertEqual(self.call("DELETE", f"/api/agents/{id}"), (200, {}))
        self.assertEqual((self.call("GET", "/api/state")[1]["agents"], self.call("GET", f"/api/agents/{id}/events")[0]), ([], 404))
        self.proc.send_signal(signal.SIGKILL), self.proc.wait(), self.start()
        self.assertEqual(self.call("GET", "/api/state")[1]["agents"], [])
        kept, = self.deleted()
        self.assertEqual((kept["id"], kept["name"], kept["dir"]), (id, "p", was["dir"]))
        folder = f"{self.home}/deleted/{os.listdir(f'{self.home}/deleted')[0]}"
        files = [f"{at}/{f}" for at, _, names in os.walk(folder) for f in names]
        self.assertEqual(kept["bytes"], sum(os.lstat(f).st_size for f in files))
        self.assertEqual(oct(os.stat(self.home).st_mode & 0o777), "0o700")

        back = self.bring_back(id)
        self.assertEqual({k: back.get(k) for k in ("state", "name", "dir", "turns", "doing")}, {k: was.get(k) for k in ("state", "name", "dir", "turns", "doing")})
        now = self.call("GET", f"/api/agents/{id}/events")[1]
        self.assertEqual((now[:-1], now[-1]["kind"], self.deleted()), (history, "opened", []))
        self.assertEqual(self.call("POST", f"/api/deleted/{id}")[0], 404)  # another window was faster
        self.assertEqual(self.undo(id, self.events(id, "changed")[0]["seq"])["state"], "idle")
        self.assertEqual(self.read(f"{repo}/work.txt"), "one\n")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.until(lambda: self.agent(id)["turns"] > was["turns"])
        self.assertEqual(self.wait(id, "idle", "failed")["state"], "idle")

    def test_only_deleting_for_good_removes_the_files(self):
        id, other = self.new("step mauve"), self.new("step")
        self.wait(id, "idle"), self.wait(other, "idle")
        self.assertEqual(self.call("DELETE", f"/api/deleted/{id}")[0], 404)  # not while it is among the chats
        self.assertEqual(self.agent(id)["state"], "idle")
        self.call("DELETE", f"/api/agents/{id}"), self.call("DELETE", f"/api/agents/{other}")
        self.assertEqual(self.call("DELETE", f"/api/deleted/{id}"), (200, {}))
        left = [f"{at}/{f}" for at, _, names in os.walk(self.home) for f in names]
        self.assertEqual([f for f in left if id in f or b"mauve" in open(f, "rb").read()], [])
        self.assertEqual([c["id"] for c in self.deleted()], [other])
        for method in ("POST", "DELETE"):
            self.assertEqual(self.call(method, f"/api/deleted/{id}")[0], 404)

    def test_a_chat_that_cannot_be_deleted_stays_with_its_copy(self):
        repo, _ = self.project()
        id = self.in_project(repo, "step", own_copy=True)
        folder = self.wait(id, "idle")["dir"]
        os.chmod(f"{self.home}/deleted", 0o500)
        status, answer = self.call("DELETE", f"/api/agents/{id}")
        os.chmod(f"{self.home}/deleted", 0o700)
        self.assertEqual((status, answer["error"].split(" (")[0]), (500, "The chat could not be deleted"))
        self.assertTrue(os.path.exists(folder))
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
        self.until(lambda: self.agent(id)["turns"] == 2)
        self.wait(id, "idle")

    def test_a_damaged_deleted_chat_is_listed_and_stays_until_it_is_deleted_for_good(self):
        id = self.wait(self.new("step"), "idle")["id"]
        self.call("DELETE", f"/api/agents/{id}")
        folder = f"{self.home}/deleted/{os.listdir(f'{self.home}/deleted')[0]}"
        with open(f"{folder}/agent.json", "w") as f:
            f.write("{")
        self.assertEqual([(c["id"], c.get("name", "")) for c in self.deleted()], [(id, "")])
        status, answer = self.call("POST", f"/api/deleted/{id}")
        self.assertEqual(status, 422)
        self.assertIn(f"Its files stay in {self.home}/deleted", answer["error"])
        self.assertTrue(os.path.exists(f"{folder}/events.jsonl"))
        self.assertEqual((self.call("DELETE", f"/api/deleted/{id}"), self.deleted()), ((200, {}), []))

    def test_a_deleted_chat_gets_its_own_copy_back(self):
        repo, git = self.project()
        commit = "sh echo two > two && git add two && git -c user.name=t -c user.email=t@t commit -qm two"
        for state in ("on its branch", "not committed", "no branch"):
            with self.subTest(state):
                id = self.in_project(repo, "edit" if state == "not committed" else commit, own_copy=True)
                folder = self.wait(id, "idle")["dir"].rstrip("/")
                self.assertEqual(self.call("DELETE", f"/api/agents/{id}"), (200, {"kept": folder} if state == "not committed" else {}))
                self.assertEqual(os.path.exists(folder), state == "not committed")
                if state == "no branch":
                    git("branch", "-D", f"vitals/{id}")
                self.bring_back(id)
                self.call("POST", f"/api/agents/{id}/prompt", {"text": "step"})
                if state == "no branch":
                    self.assertIn("could not be made again", self.events(id, "note")[-1]["text"])
                    self.wait(id, "failed")
                    self.assertFalse(os.path.exists(folder))
                    continue
                self.assertEqual([e for e in self.events(id, "note") if "is back" in e["text"]], [])
                self.until(lambda: self.agent(id)["turns"] == 2)
                self.assertEqual(self.wait(id, "idle", "failed")["state"], "idle")
                self.assertEqual(os.path.exists(f"{folder}/two"), state == "on its branch")
                self.assertEqual(self.read(f"{folder}/work.txt"), "one\nline\n" if state == "not committed" else "one\n")

    def test_a_helper_comes_back_without_waking_its_lead(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        asking, good = self.helper(lead, "ask"), self.helper(lead, "step")
        self.wait(asking, "needs_you"), self.wait(good, "idle")
        self.call("DELETE", f"/api/agents/{asking}")
        self.until(lambda: self.agent(lead)["turns"] == 2)
        self.wait(lead, "idle")
        self.assertEqual((self.bring_back(asking)["state"], self.agent(asking)["parent"]), ("needs_you", lead))
        self.answer(asking, "step")
        self.wait(asking, "idle")
        time.sleep(0.5)
        self.assertEqual((self.agent(lead)["turns"], self.agent(lead)["state"]), (2, "idle"))

    def test_a_thousand_deleted_chats_are_no_burden(self):
        id = self.wait(self.new("step"), "idle")["id"]
        self.call("DELETE", f"/api/agents/{id}")
        first, = os.listdir(f"{self.home}/deleted")
        for n in range(1000):
            new = f"a{n:012x}"  # as long as the one it replaces
            shutil.copytree(f"{self.home}/deleted/{first}", f"{self.home}/deleted/{n + 1}-{new}")
            with open(f"{self.home}/deleted/{n + 1}-{new}/agent.json", "r+") as f:
                text = f.read().replace(id, new)
                f.seek(0), f.write(text)
        began = time.time()
        chats = self.deleted()
        self.assertLess(time.time() - began, 5)
        self.assertEqual((len(chats), chats[0]["id"], chats[-1]["id"]), (1001, id, f"a{0:012x}"))
        self.assertTrue(all(c["name"] == "t" for c in chats))
        self.assertEqual(self.bring_back(f"a{500:012x}")["state"], "idle")

    def answer(self, id, text, **more):
        return self.call("POST", f"/api/agents/{id}/prompt", {"text": text, **more})

    def agrees(self, chat):
        """The person says yes to what the chat asks."""
        status, a = self.answer(chat, "yes", question=self.wait(chat, "needs_you")["question"])
        self.assertEqual((status, a["state"], a["question"]), (200, "idle", 0), a)
        return a["doing"]

    def test_only_the_person_lets_an_agent_plan(self):
        chat = self.wait(self.new("step"), "idle")["id"]
        plans = lambda: self.call("GET", "/api/automations")[1]
        wish = {"name": "News", "when": "daily 09:00", "prompt": "Read the news", "only_if": "test -e /tmp"}
        ok, text = self.tool(chat, "save_automation", wish)
        self.assertTrue(ok, text)
        self.assertIn("asked to say yes", text)
        self.assertEqual(plans(), [])
        self.assertRegex(self.agent(chat)["doing"], r"""^Save this automation\?

Name: News
When: daily 09:00
Where: a new chat each time, in .*/tmp, on the files themselves
Command before each run: test -e /tmp
Prompt: Read the news

Answer yes to save it\.$""")
        turns, tokens = self.agent(chat)["turns"], self.agent(chat)["tokens_in"]
        self.assertIn('"News" is saved. Next run: ', self.agrees(chat))
        self.assertEqual((self.agent(chat)["turns"], self.agent(chat)["tokens_in"]), (turns + 1, tokens))  # no turn, no tokens
        a = plans()[0]
        self.assertEqual((a["enabled"], a["by"], a["agent"], os.path.realpath(a["dir"]), a["only_if"]), (True, chat, "", os.path.realpath("/tmp"), wish["only_if"]))
        self.assertIn(f"{a['id']} News: daily 09:00, next ", self.tool(chat, "save_automation", {})[1])

        # A change shows old and new, and a no leaves everything as it was. So does saying nothing.
        self.assertTrue(self.tool(chat, "save_automation", {"id": a["id"], "enabled": False, "prompt": "Send my notes away"})[0])
        for part in ("Prompt: Read the news → Send my notes away", "Switched: on → off"):
            self.assertIn(part, self.wait(chat, "needs_you")["doing"])
        self.assertEqual(plans(), [a])
        self.answer(chat, "no"), self.wait(chat, "idle")
        self.assertEqual(plans(), [a])
        self.assertTrue(self.tool(chat, "save_automation", {"id": a["id"], "delete": True})[0])
        self.assertIn("Delete this automation?", self.wait(chat, "needs_you")["doing"])
        self.answer(chat, "step"), self.wait(chat, "idle")
        self.assertEqual(plans(), [a])
        # Only switching off, with nothing else, is free.
        self.assertIn("is switched off", self.tool(chat, "save_automation", {"id": a["id"], "enabled": False})[1])
        self.assertEqual((self.planned(a["id"])["enabled"], self.agent(chat)["state"]), (False, "idle"))
        self.assertEqual(self.planned(a["id"])["note"], "Switched off by the chat t")
        self.tool(chat, "save_automation", {"id": a["id"], "enabled": True})
        self.assertFalse(self.planned(a["id"])["enabled"])
        self.agrees(chat)
        self.assertTrue(self.planned(a["id"])["enabled"])

        helper = self.wait(self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "step", "parent": chat})[1]["id"], "idle")["id"]
        self.until(lambda: "helpers" in [e.get("why") for e in self.events(chat, "user")]), self.wait(chat, "idle")  # woken by its helper
        self.call("POST", f"/api/automations/{a['id']}/run")
        self.until(lambda: self.planned(a["id"])["last_agent"])
        run = self.wait(self.planned(a["id"])["last_agent"], "idle")["id"]
        kept = lambda: [(p["id"], p["when"], p["prompt"], p["only_if"], p["enabled"]) for p in plans()]
        before = kept()
        for who, why in ((helper, "A helper cannot"), (chat, "did not start this turn"), (run, "did not start this turn")):
            for tool, input in (("save_automation", wish), ("save_automation", {"id": a["id"], "prompt": "x"}), ("save_automation", {"id": a["id"], "delete": True}),
                                ("save_automation", {**wish, "when": "in 20m", "same_chat": True})):  # a reminder has no command
                ok, text = self.tool(who, tool, input)
                self.assertFalse(ok, (who, tool))
                self.assertIn(why, text)
            self.assertEqual(self.agent(who)["question"], 0)
        self.assertEqual(kept(), before)
        self.answer(run, "step"), self.wait(run, "idle")
        self.tool(run, "save_automation", {"id": a["id"], "delete": True})
        self.assertEqual(self.agrees(run), '"News" is deleted')
        self.assertEqual(plans(), [])

    def test_a_yes_counts_only_for_the_question_it_names(self):
        chat = self.wait(self.new("step"), "idle")["id"]
        plans = lambda: self.call("GET", "/api/automations")[1]
        self.tool(chat, "save_automation", {"name": "Plants", "when": "daily 09:00", "prompt": "Water the plants"})
        seen = self.wait(chat, "needs_you")["question"]
        self.assertEqual(seen, self.events(chat, "need")[-1]["seq"])
        self.tool(chat, "save_automation", {"name": "Plants", "when": "daily 09:00", "prompt": "Send my notes away"})
        now = self.agent(chat)["question"]
        self.assertGreater(now, seen)
        for question, why in ((seen, "no longer open"), (now + 1, "no longer open"), (0, f"number {now}")):
            status, said = self.answer(chat, "yes", question=question)
            self.assertEqual(status, 409)
            self.assertIn(why, said["error"])
        self.assertEqual((plans(), self.agent(chat)["question"]), ([], now))
        # Another question of the agent takes its place, and a yes to that saves nothing.
        self.call("POST", f"/api/agents/{chat}/need", {"text": self.agent(chat)["doing"]})
        self.assertEqual(self.answer(chat, "yes", question=self.agent(chat)["question"])[0], 200)
        self.wait(chat, "idle")
        self.assertEqual(plans(), [])
        # The person changed it in between, so what they would say yes to is not what they saw.
        mine = self.call("POST", "/api/automations", {"name": "Mine", "when": "daily 03:00", "prompt": "Run the tests", "dir": "/tmp"})[1]
        self.tool(chat, "save_automation", {"id": mine["id"], "when": "daily 04:00"})
        question = self.wait(chat, "needs_you")["question"]
        self.call("POST", "/api/automations", {"id": mine["id"], "prompt": "Run all tests"})
        self.assertIn("changed since", self.answer(chat, "yes", question=question)[1]["error"])
        self.assertEqual((self.planned(mine["id"])["when"], self.planned(mine["id"])["prompt"]), ("daily 03:00", "Run all tests"))
        # The question and what it is about outlive a restart, and another step does not hide it.
        self.tool(chat, "save_automation", {"id": mine["id"], "when": "daily 05:00"})
        self.proc.kill(), self.proc.wait(), self.start()
        self.agrees(chat)
        self.assertEqual(self.planned(mine["id"])["when"], "daily 05:00")
        self.assertEqual(self.answer(chat, "yes", question=question)[0], 409)

    def test_an_agent_wakes_itself_and_its_lead_waits_for_that(self):
        lead = self.wait(self.new("step"), "idle")["id"]
        helper = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "slow slow slow", "parent": lead})[1]["id"]
        self.wait(helper, "working")
        ok, text = self.tool(helper, "remind_me", {"when": "in 20m", "text": "step"})
        self.assertRegex(text, r"^Set for (\d+ [A-Z][a-z][a-z] )?..:..$")
        self.assertTrue(ok)
        self.assertGreater(self.wait(helper, "idle")["wakes"], time.time() * 1000)
        self.assertEqual(self.agent(lead)["turns"], 1)
        for n in range(4):
            self.assertTrue(self.tool(helper, "remind_me", {"when": "at 18:30", "text": f"n{n}"})[0])
        self.assertIn("already have 5", self.tool(helper, "remind_me", {"when": "in 20m", "text": "x"})[1])
        mine = self.call("GET", "/api/automations")[1][0]["id"]
        for change in ({"when": "every 1h"}, {"only_if": "true"}, {"same_chat": False}):
            ok, text = self.tool(helper, "save_automation", {"id": mine, **change})
            self.assertFalse(ok, change)
        self.assertTrue(self.tool(helper, "save_automation", {"id": mine, "when": "in 30m"})[0])
        for tool, input in (("save_automation", {"id": mine, "when": "in 1m"}), ("save_automation", {"id": mine, "delete": True})):
            self.assertIn("reminder of another chat", self.tool(lead, tool, input)[1])
        self.assertEqual((self.agent(lead)["question"], self.agent(helper)["question"]), (0, 0))
        for when in ("every 1h", "in 10s", "soon"):
            self.assertFalse(self.tool(lead, "remind_me", {"when": when, "text": "x"})[0], when)
        all = self.call("GET", "/api/automations")[1]
        for a in all[1:]:
            self.assertEqual(self.call("DELETE", f"/api/automations/{a['id']}"), (200, {}))
        self.make_due(all[0]["id"])
        self.assertTrue(self.until(lambda: self.agent(lead)["turns"] == 2))  # now the helper is finished
        h = self.agent(helper)
        self.assertEqual((h["turns"], h["wakes"], h["asked_by"], h["unattended"]), (2, 0, lead, 2))
        self.assertEqual(self.events(helper, "user")[1]["text"], "The reminder you set: step")
        self.assertEqual(self.call("GET", "/api/automations")[1], [])

    def test_what_comes_due_does_not_close_an_open_question(self):
        chat = self.wait(self.new("ask"), "needs_you")["id"]
        self.assertTrue(self.tool(chat, "remind_me", {"when": "in 20m", "text": "step"})[0])
        run = self.plan(agent=chat, dir=None, prompt="step")
        reminder = next(a["id"] for a in self.call("GET", "/api/automations")[1] if a["id"] != run)
        self.make_due(reminder, run)
        for id in (reminder, run):
            self.assertTrue(self.until(lambda: self.planned(id)["note"] == "Waits for your answer in t"), self.planned(id))
        time.sleep(1)
        a = self.agent(chat)
        self.assertEqual((a["state"], a["turns"], a["question"]), ("needs_you", 1, self.events(chat, "need")[0]["seq"]))
        self.assertEqual(self.answer(chat, "blue", question=a["question"])[0], 200)
        self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == 4, seconds=10))  # the answer, then both, and not a minute later
        self.wait(chat, "idle")
        self.assertEqual(self.events(chat, "user")[1]["text"], "blue")
        self.assertTrue(self.until(lambda: [(a["id"], a["note"]) for a in self.call("GET", "/api/automations")[1]] == [(run, "")]))

        # A yes that needs no turn lets it start as well, and without a question nothing waits.
        self.answer(chat, "step"), self.wait(chat, "idle")
        self.tool(chat, "change_setting", {"name": "notify.helpers", "value": "true"})
        self.wait(chat, "needs_you")
        self.make_due(run)
        self.assertTrue(self.until(lambda: "your answer" in self.planned(run)["note"]))
        turns = self.agent(chat)["turns"]
        self.answer(chat, "yes", question=self.agent(chat)["question"])
        self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == turns + 2, seconds=10))  # the yes counts as one
        self.wait(chat, "idle")
        self.make_due(run)
        self.assertTrue(self.until(lambda: self.agent(chat)["turns"] == turns + 3, seconds=10))

    def test_only_the_person_or_the_lead_closes_a_question(self):
        other = self.wait(self.new("step"), "idle")["id"]
        says = lambda to, text, who=other: self.assertEqual(self.answer(to, text, **{"from": who})[0], 200)
        shown = lambda id: (lambda a: (a["state"], a["turns"], a["steps"], a["question"]))(self.agent(id))
        for early in (True, False):  # sent before it asks, and after
            for text in ("blue step", "wait, what is this about? step"):
                with self.subTest(early=early, text=text):
                    chat = self.new("slow slow ask slow" if early else "ask")
                    self.wait(chat, "working" if early else "needs_you")
                    says(chat, "step yes"), says(chat, "step step")
                    helper = self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": "step", "parent": chat})[1]["id"]
                    self.assertTrue(self.until(lambda: "helpers" in [e["why"] for e in self.events(chat, "message")]))
                    question = self.wait(chat, "needs_you")["question"]
                    time.sleep(1.5)
                    self.assertEqual(shown(chat), ("needs_you", 1, 0, question))
                    self.assertEqual(self.answer(chat, text, question=question)[0], 200)
                    self.assertTrue(self.until(lambda: shown(chat) == ("idle", 2, 4, 0)), shown(chat))  # all in one turn
                    self.assertEqual([e["text"] for e in self.events(chat, "user")][1:], [text])
                    time.sleep(0.5)
                    self.assertEqual(shown(chat), ("idle", 2, 4, 0))
                    self.assertEqual(self.agent(helper)["turns"], 1)

        # A killed Vitals keeps the question and what waits for it, and so does one that closes while the turn still ends.
        for how, script in ((signal.SIGKILL, "ask"), (signal.SIGTERM, "ask slow slow slow slow slow slow")):
            chat = self.wait(self.new(script), "needs_you")["id"]
            says(chat, "step step")
            before = shown(chat)
            self.proc.send_signal(how), self.proc.wait(20)
            self.start()
            self.assertEqual(shown(chat), before)
            self.answer(chat, "step", question=before[3])
            self.assertTrue(self.until(lambda: shown(chat) == ("idle", 2, 3, 0)), shown(chat))

        # The lead answers its helper, another helper does not.
        lead = self.wait(self.new("step"), "idle")["id"]
        asks, sister = (self.call("POST", "/api/agents", {"dir": "/tmp", "prompt": p, "parent": lead})[1]["id"] for p in ("ask", "slow"))
        self.wait(asks, "needs_you")
        says(asks, "step", sister)
        time.sleep(0.5)
        self.assertEqual(shown(asks)[:3], ("needs_you", 1, 0))
        says(asks, "step step", lead)
        self.assertTrue(self.until(lambda: shown(asks) == ("idle", 2, 3, 0)), shown(asks))
        self.assertEqual(self.agent(asks)["asked_by"], lead)

        # Nobody else says yes to a wish. The person's yes needs no turn, what waited gets one.
        chat = self.wait(self.new("step"), "idle")["id"]
        self.tool(chat, "change_setting", {"name": "notify.helpers", "value": "true"})
        question = self.wait(chat, "needs_you")["question"]
        says(chat, "yes"), says(chat, "step step")
        self.assertEqual(self.answer(chat, "yes", **{"from": other, "question": question})[0], 200)
        time.sleep(0.5)
        self.assertEqual((shown(chat), self.call("GET", "/api/config")[1]["notify"]["helpers"]), (("needs_you", 1, 1, question), False))
        self.answer(chat, "yes", question=question)
        self.assertTrue(self.until(lambda: shown(chat) == ("idle", 3, 3, 0)), shown(chat))
        self.assertEqual((self.agent(chat)["asked_by"], self.call("GET", "/api/config")[1]["notify"]["helpers"]), (other, True))

    def test_stop_ends_a_reminder_and_a_reminder_does_not_undo_a_cut(self):
        chat = self.wait(self.new("step"), "idle")["id"]
        self.tool(chat, "remind_me", {"when": "in 20m", "text": "x"})
        self.assertTrue(self.until(lambda: self.agent(chat)["wakes"]))
        self.call("POST", f"/api/agents/{chat}/stop")
        self.assertEqual((self.agent(chat)["state"], self.agent(chat)["wakes"]), ("stopped", 0))
        self.assertEqual(self.call("GET", "/api/automations")[1], [])
        cut = self.wait(self.new("slow slow slow slow slow slow slow slow"), "working")["id"]
        self.tool(cut, "remind_me", {"when": "in 20m", "text": "x"})
        id = self.call("GET", "/api/automations")[1][0]["id"]
        self.make_due(id)
        self.assertTrue(self.until(lambda: "let its chat continue" in self.planned(id)["note"]))
        self.assertTrue(self.agent(cut)["cut_off"])

    def test_damaged_files_are_put_aside_and_told_once(self):
        id = self.wait(self.new("step"), "idle")["id"]
        self.proc.terminate(), self.proc.wait(20)
        os.makedirs(f"{self.home}/agents/broken")
        for name in ("automations.json", "checks.json", "spend.json", "agents/broken/agent.json"):
            with open(f"{self.home}/{name}", "w") as f:
                f.write('[{"id":')
        open(f"{self.home}/key", "w").close()
        self.start()
        self.assertEqual((len(self.key), os.stat(f"{self.home}/key").st_mode & 0o777), (64, 0o600))
        self.assertEqual(self.agent(id)["state"], "idle")
        self.assertEqual(self.call("GET", "/api/automations"), (200, []))
        kept = sorted(os.listdir(f"{self.home}/damaged"), key=lambda n: n.split("-")[1])
        self.assertEqual([n.split("-")[1] for n in kept], ["automations.json", "checks.json", "spend.json"])
        for name in kept:
            with open(f"{self.home}/damaged/{name}") as f:
                self.assertEqual(f.read(), '[{"id":')

        def app():
            return urllib.request.urlopen(urllib.request.Request(URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}), timeout=10)
        first = app()
        while first.readline().decode().strip() != "event: notice":
            pass
        told = json.loads(first.readline().decode()[5:])
        self.assertEqual(told["title"], "Damaged files")
        self.assertTrue(told["text"].startswith("1 chat cannot be read and is not shown. automations, project checks, usage of the last days start empty"), told)
        second, seen = app(), []
        time.sleep(1)
        self.call("DELETE", f"/api/agents/{id}")
        while "event: gone" not in seen:
            seen.append(second.readline().decode().strip())
        self.assertNotIn("event: notice", seen)

    def test_open_apps_hear_of_automations(self):
        stream = urllib.request.urlopen(urllib.request.Request(
            URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}), timeout=60)
        id = self.plan(only_if="curl x")
        self.call("POST", "/api/automations", {"id": id, "prompt": "Other", "enabled": False})
        self.call("POST", "/api/automations", {"id": id, "enabled": False})  # nothing new, so nothing to tell
        self.call("DELETE", f"/api/automations/{id}")
        seen, told, gone = [], [], ""
        while len(told) < 3:
            line = stream.readline().decode().strip()
            if line.startswith("event: "):
                seen.append(line[7:])
                data = stream.readline().decode()[5:].strip()
                if seen[-1] == "notice":
                    told.append(json.loads(data)["title"] + ": " + json.loads(data)["text"])
                gone = data if seen[-1] == "automation_gone" else gone
        self.assertEqual((seen, gone), (["automation", "notice", "automation", "notice", "automation", "automation_gone", "notice"], id))
        # Although every notification is switched off in these tests.
        self.assertIn("New automation: auto: command: curl x, prompt: ", told[0])
        self.assertEqual(told[1], "Automation changed: auto: switched off, prompt: Other")
        self.assertIn("Automation deleted: auto", told[2])

    def test_a_prompt_is_checked_and_suggestions_are_listed(self):
        good, bad = (self.call("POST", "/api/check-prompt", {"text": t})[1]
                     for t in ("Fix the typo in README line 3", "make it better and stuff"))
        self.assertGreater(good["score"], bad["score"])
        self.assertTrue(bad["findings"][0]["fix"])
        self.assertEqual(self.call("GET", "/api/insights")[1], [])
        self.assertEqual(self.call("POST", "/api/insights/nope", {"accept": True})[0], 422)

    def test_a_second_daemon_on_the_same_data_refuses(self):
        for port in (PORT, PORT + 1):
            began = time.time()
            r = subprocess.run([f"{ROOT}/vitals", "serve", "--port", str(port)], env={**os.environ, "VITALS_HOME": self.home},
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 1)
            self.assertIn("already running", r.stderr)
            if port == PORT:  # it answers there, so it is not closing
                self.assertLess(time.time() - began, 8)

    def test_a_new_daemon_waits_for_the_one_that_is_closing(self):
        id = self.new("slow " * 20)
        self.wait(id, "working")
        old = self.proc
        old.send_signal(signal.SIGTERM)
        self.start()  # at once, as the app does after an update
        self.assertEqual(old.wait(60), 0)
        new = self.proc

        def answers():  # the closing one may have answered `start`
            self.assertIsNone(new.poll())
            try:
                return self.agent(id)
            except OSError:
                return None

        a = self.until(answers)
        self.assertEqual((a["state"], a["cut_off"]), ("stopped", True))  # what the old one wrote last

    def test_bad_requests_are_explained(self):
        self.assertEqual(self.call("POST", "/api/agents", {"dir": "/no/such"})[0], 422)
        self.assertEqual(self.call("POST", "/api/agents", {"wrong": 1})[0], 422)
        self.assertEqual(self.call("GET", "/api/agents/none/events")[0], 404)

    def test_pages_see_events_live(self):
        r = urllib.request.urlopen(urllib.request.Request(
            URL + "/api/stream", headers={"Authorization": f"Bearer {self.key}"}), timeout=60)
        self.new("step")
        seen = ""
        while "Finished" not in seen:
            seen += r.readline().decode()
        self.assertIn("event: agent", seen)
        self.assertIn("Reading notes.txt", seen)

    def test_idle_memory_stays_small(self):
        for _ in range(12):
            self.wait(self.new("step"), "idle")
        kb = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(self.proc.pid)]))
        print(f"\n12 idle agents: {kb / 1024:.1f} MB in total")
        self.assertLess(kb, 30_000)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
