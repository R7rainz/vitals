"""Runs the real ./vitals app in a pretend terminal, with the built-in test engine. No network and no AI account needed.
Usage: ./build.sh && python3 tests/tui_test.py"""
import base64, ctypes, fcntl, itertools, json, os, pty, random, re, select, shutil, signal, socket, struct, subprocess, sys, tempfile, termios, time, unittest, urllib.request, warnings, zlib

import computer

warnings.simplefilter("ignore", DeprecationWarning)  # the child of the fork becomes another program at once

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def free_port():
    """Free, because several people test at once. Below the ones the system gives to any program, which could take it while
    Vitals starts anew."""
    while True:
        port = random.randrange(20000, 30000)
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)):
                return port


PORT = int(os.environ.get("VITALS_TEST_PORT") or free_port())
ESC, ENTER, DOWN = "\x1b", "\r", "\x1b[B"
LOOK = 0.8  # what comes up takes no yes in its first moment, see PAUSE_MS in tui/keys.blood
# What must be undone when the app ends: other screen, mouse, focus, paste, hidden cursor.
MODES = {"1049": "l", "1003": "l", "1006": "l", "1004": "l", "2004": "l", "25": "h"}


def squeeze(text):
    """Without control sequences and blanks, because the app jumps over blanks instead of printing them. Without upright
    lines too, so a text that goes on in the next line of a box is still one text."""
    text = re.sub(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)|\x1b[P_^][^\x1b]*\x1b\\|\x1b\[[0-9;:?<>=]*[ -/]*[@-~]|\x1b.", "", text)
    return re.sub(r"[\s│]", "", text)


class Sigaction(ctypes.Structure):  # as on a Mac
    _fields_ = [("handler", ctypes.c_void_p), ("mask", ctypes.c_uint32), ("flags", ctypes.c_int)]


def as_if_caught(caught):
    """Leaves the signals the way a parent leaves them that caught them, or that never did. The next program keeps the flag."""
    if sys.platform == "darwin":
        libc = ctypes.CDLL(None)
        handler = ctypes.cast(libc.abs, ctypes.c_void_p).value  # never called: exec puts the default back
        for s in (signal.SIGHUP, signal.SIGINT, signal.SIGQUIT, signal.SIGTERM, signal.SIGTSTP, signal.SIGCONT, signal.SIGWINCH):
            libc.sigaction(s, ctypes.byref(Sigaction(handler if caught else None, 0, 0x42 if caught else 0)), None)


def fresh_terminal():
    """How a terminal is set before any program changed it. The app's own may be changed before one can look."""
    ends = pty.openpty()
    try:
        return termios.tcgetattr(ends[1])
    finally:
        for end in ends:
            os.close(end)


class App:
    def __init__(self, home, width=80, height=24, env=None, caught=False, words=(), colours=None):
        """`colours` are those of the ground and the text that the terminal tells when it is asked, such as ("1e1e2e", "cdd6f4")."""
        self.size, self.out, self.colours = (height, width), "", colours
        self.before = fresh_terminal()
        path = computer.pretend(home)  # not in the child, which should do nothing but become the app
        self.began = time.perf_counter()  # getting the terminal ready above can take longer than the app does
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir("/tmp")
            as_if_caught(caught)
            os.execve(f"{ROOT}/vitals", ["vitals", *words, "--port", str(PORT)],
                      {"PATH": path, "HOME": home, "TERM": "xterm-256color", "VITALS_HOME": f"{home}/data", "VITALS_NOTIFY": "off", **(env or {})})
        self.resize(height)

    def resize(self, height):
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", height, self.size[1], 0, 0))

    def read(self, seconds):
        end, got = time.time() + seconds, ""
        while time.time() < end:
            if select.select([self.fd], [], [], 0.05)[0]:
                try:
                    piece = os.read(self.fd, 65536).decode("utf-8", "replace")
                except OSError:  # Linux says this once the app has let go of the terminal, a moment before it has ended
                    time.sleep(max(0, end - time.time()))
                    break
                got += piece
                self.answer(piece)
        self.out += got
        return got

    def answer(self, asked):
        if self.colours:
            ground, text = ("rgb:{}/{}/{}".format(*re.findall("..", c)) for c in self.colours)
            for q in re.findall(r"\x1b\]1[01];\?|\x1b\[c", asked):
                os.write(self.fd, {"\x1b]11;?": f"\x1b]11;{ground}\x1b\\", "\x1b]10;?": f"\x1b]10;{text}\x1b\\", "\x1b[c": "\x1b[?62c"}[q].encode())

    def keys(self, *keys):
        for k in keys:
            os.write(self.fd, k.encode())
            self.read(0.15)  # Esc right before another key would mean Alt

    def screen(self):
        """Everything on the screen now. A new size makes the app print all of it, not just what changed."""
        self.resize(self.size[0] + 1)
        self.read(0.15)
        self.resize(self.size[0])
        return squeeze(self.read(0.25))

    def end(self):
        """Exit status, waiting at most 5 seconds. Negative is a signal."""
        for _ in range(100):
            self.read(0.05)
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                self.pid = 0
                return os.waitstatus_to_exitcode(status)
        raise AssertionError(f"the app did not end\n{self.screen()}")

    def close(self):
        if self.pid:
            os.kill(self.pid, signal.SIGKILL)
        os.close(self.fd)  # first: on a Mac a program does not end while what it wrote to its terminal waits for a reader
        if self.pid:
            os.waitpid(self.pid, 0)


class Tui(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="vitals-tui-test-")
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        os.mkdir(f"{self.home}/data", 0o700)
        with open(f"{self.home}/data/accounts.json", "w") as f:
            json.dump([{"id": "one", "kind": "test"}], f)
        with open(f"{self.home}/data/vitals.lua", "w") as f:
            f.write('vitals.updates = "off"\nvitals.widgets = "asks working failed agents"')  # "1 agent" tells that the app knows of it
        with open(f"{self.home}/data/view.json", "w") as f:
            json.dump({"told": ["welcome", "steps", "agents"]}, f)  # a tip would hide the keys in the last row until the next key
        self.apps = []

    def tearDown(self):
        for a in self.apps:
            a.close()
        self.kill_daemon()

    def open(self, **options):
        a = App(self.home, **options)
        self.apps.append(a)
        return a

    def daemon(self):
        """Process ids of the daemon this test uses, never of another one."""
        out = subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{PORT}", "-sTCP:LISTEN"], capture_output=True, text=True).stdout
        return [int(p) for p in out.split()]

    def kill_daemon(self):
        """Also one that does not listen yet. It would meet the next test with the key of this one."""
        end = time.time() + 5
        while pids := subprocess.run(["pgrep", "-f", f"serve --port {PORT}$"], capture_output=True, text=True).stdout.split():
            self.assertLess(time.time(), end, "a Vitals of this test does not end")
            for p in pids:
                try:
                    os.kill(int(p), signal.SIGKILL)
                except ProcessLookupError:
                    pass
            time.sleep(0.05)

    def see(self, app, text, seconds=8):
        end = time.time() + seconds
        while time.time() < end:
            shown = app.screen()
            if squeeze(text) in shown:
                return shown
        self.fail(f"not on the screen: {text}\n{shown}")

    def gone(self, app, text, seconds=8):
        end = time.time() + seconds
        while squeeze(text) in app.screen():
            self.assertLess(time.time(), end, f"still on the screen: {text}")

    def call(self, method, path, body=None):
        with open(f"{self.home}/data/key") as f:
            h = {"Authorization": f"Bearer {f.read()}"}
        data = None if body is None else json.dumps(body).encode()
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data, h, method=method), timeout=60) as r:
            return json.loads(r.read())

    def new(self, name, prompt):
        return self.call("POST", "/api/agents", {"name": name, "dir": "/tmp", "prompt": prompt})["id"]

    def chat(self, app, name):
        """Goes to the chat of an agent, with letters going into its message box."""
        app.keys("\x06", name, ENTER)  # Ctrl+F
        self.see(app, f"{name}")
        self.see(app, "/ commands")  # only while letters go into the box

    def until(self, what, seconds=8):
        end = time.time() + seconds
        while not what():
            self.assertLess(time.time(), end, "it did not happen in time")
            time.sleep(0.05)

    def said(self, id):
        """What the person said, in turns that started."""
        return [e["text"] for e in self.call("GET", f"/api/agents/{id}/events") if e["kind"] == "user"]

    def agent(self, id):
        return next(a for a in self.call("GET", "/api/state")["agents"] if a["id"] == id)

    def test_talk_to_a_new_agent_and_delete_it(self):
        app = self.open()
        app.keys("step say", ENTER)  # at once, maybe before Vitals runs
        self.see(app, "Test answer from one", 15)
        a = self.call("GET", "/api/state")["agents"][0]
        self.assertEqual((a["name"], a["dir"]), ("step say", os.path.realpath("/tmp")))
        app.keys("step again", ENTER)
        self.until(lambda: self.said(a["id"]) == ["step say", "step again"])
        self.see(app, "step again")
        app.keys(ESC, "x", "y")
        self.see(app, "No agents yet")
        self.see(app, "New chat")

    def test_a_deleted_chat_comes_back_in_every_window(self):
        app = self.open()
        app.keys("step mauve", ENTER)
        self.see(app, "Test answer from one", 15)
        other = self.open()
        self.see(other, "Test answer from one")
        app.keys(ESC, "x")
        self.see(app, 'Delete "step mauve"? /deleted brings it back')
        app.keys("y")
        self.see(app, "step mauve is deleted. /deleted brings it back")
        self.gone(other, "Test answer from one")
        app.keys("/deleted", ENTER)  # letters go into the box of the new chat already
        self.see(app, "Deleted chats,")
        app.keys("\x18")  # Ctrl+X, and then no
        self.see(app, 'Delete "step mauve" for good?')
        app.keys("n", ENTER)
        self.see(app, "Test answer from one")
        self.see(other, "1 agent")
        app.keys("step again", ENTER)
        self.until(lambda: self.said(self.call("GET", "/api/state")["agents"][0]["id"]) == ["step mauve", "step again"])

    def test_a_closed_chat_leaves_every_window_and_opens_again(self):
        app = self.open()
        app.keys("step mauve", ENTER)
        self.see(app, "Test answer from one", 15)
        other = self.open()
        self.see(other, "Test answer from one")
        app.keys("/close", ENTER)
        self.see(app, "step mauve is closed. /closed shows it")
        self.gone(other, "Test answer from one")
        app.keys("/closed", ENTER)
        self.see(app, "Closed chats")
        app.keys(ENTER)
        self.see(app, "Test answer from one")
        self.see(other, "1 agent")
        # The window holds the lock of the chat it shows, so no lead closes that. It lets go when a list covers the chat.
        id = self.call("GET", "/api/state")["agents"][0]["id"]

        def held():
            with open(f"{self.home}/data/agents/{id}/.shown.lock") as f:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return False
                except BlockingIOError:
                    return True
        self.until(held)
        app.keys("\x07")  # Ctrl+G
        self.until(lambda: not held())

    def test_find_an_agent_and_search_every_history(self):
        app = self.open()
        self.see(app, "No agents yet")
        self.new("Painter", "step mauve")
        self.new("Baker", "step bread")
        self.until(lambda: len(self.call("GET", "/api/state")["agents"]) == 2)
        app.keys("\x06", "bak")  # Ctrl+F
        self.see(app, "1 of 2")
        app.keys(ENTER)
        self.see(app, "step bread")
        app.keys(ESC, "g", "mauve")
        self.see(app, "1 hit")
        app.keys(ENTER)
        self.see(app, "searching: mauve")
        self.see(app, "step mauve")

    def test_work_from_the_overview(self):
        app = self.open(width=110)
        self.see(app, "No agents yet")
        ids = {}
        for name in ("Painter", "Baker"):
            ids[name] = self.new(name, "step")
            self.until(lambda: self.agent(ids[name])["state"] == "idle")
        app.keys("\x07", "@painter step red", ENTER)  # Ctrl+G
        self.until(lambda: self.said(ids["Painter"]) == ["step", "step red"])
        self.see(app, "Your agents")  # no chat was opened for it
        picture = f"{self.home}/My shop.png"
        open(picture, "w").close()
        self.chat(app, "Baker")
        app.keys("\x1b[200~" + picture.replace(" ", "\\ ") + " \x1b[201~")  # as a terminal pastes a dropped file
        self.see(app, "[picture My shop.png]")
        app.keys("step this", ENTER)
        self.until(lambda: self.said(ids["Baker"])[-1] == f'"{picture}" step this')
        app.keys("\x1b9")  # Alt+9
        self.see(app, "There is no agent 9")

    def test_answer_a_question(self):
        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Asker", "step")
        self.until(lambda: self.agent(id)["state"] == "idle")
        self.call("POST", f"/api/agents/{id}/need", {"text": "Which **colour**?"})
        self.see(app, "1 asks you")
        app.keys(ESC)
        self.see(app, "a answer")
        app.keys("a")
        self.assertIn(squeeze("Which colour?"), self.see(app, "Answer Asker"))  # its chat shows the question
        app.keys("Blue", ENTER)
        self.gone(app, "asks you")
        self.see(app, "Blue")
        self.until(lambda: self.said(id)[-1] == "Blue")

    def test_the_daemon_dies_and_comes_back(self):
        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Survivor", "step")
        self.see(app, "1 agent")
        self.chat(app, "Survivor")
        self.see(app, "Test answer")
        self.kill_daemon()
        self.see(app, "Vitals is not running", 12)
        self.see(app, "Test answer")  # what was known stays
        app.keys("step typed meanwhile", ENTER)
        self.see(app, "waits for Vitals: step typed meanwhile")
        app.keys(ESC, "S")
        self.gone(app, "waits for Vitals", 12)
        self.see(app, "step typed meanwhile")
        self.until(lambda: self.said(id) == ["step", "step typed meanwhile"])

    def test_a_mode_picked_without_a_connection_counts_for_the_message_that_waits(self):
        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Survivor", "step")
        self.see(app, "1 agent")
        self.chat(app, "Survivor")
        self.see(app, "Test answer")
        self.kill_daemon()
        self.see(app, "Vitals is not running", 12)
        app.keys("\x1b[Z")
        self.see(app, "plan default model")
        app.keys("step typed meanwhile", ENTER)
        self.see(app, "waits for Vitals: step typed meanwhile")
        app.read(1)  # longer than the app waits before it sends a picked mode
        app.keys(ESC, "S")
        self.until(lambda: self.said(id) == ["step", "step typed meanwhile"])
        a = self.agent(id)
        self.assertEqual((a["mode"], a["turn_mode"]), ("plan", "plan"))

    def project(self):
        # Longer than one line of the window, as on some build machines.
        repo = os.path.realpath(tempfile.mkdtemp(prefix="vitals-tui-shop-")) + "/a-folder-with-quite-a-long-name-as-people-have-them"
        self.addCleanup(shutil.rmtree, os.path.dirname(repo), ignore_errors=True)
        os.mkdir(repo)
        with open(f"{repo}/work.txt", "w") as f:
            f.write("mine\n")
        for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "one"]):
            subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True)
        return repo

    def test_undo_after_a_crash_warns_first(self):
        repo = self.project()
        app = self.open()
        self.see(app, "No agents yet")
        self.call("POST", "/api/agents", {"name": "Painter", "dir": repo, "prompt": "sh echo half > half.txt; sleep 5"})
        end = time.time() + 5
        while not os.path.exists(f"{repo}/half.txt") and time.time() < end:
            app.read(0.05)
        self.kill_daemon()
        self.see(app, "Vitals is not running", 12)
        app.keys(ESC, "S")
        self.see(app, "1 agent was cut off", 12)
        self.chat(app, "Painter")
        self.see(app, "new half.txt")
        app.keys(ESC, "u", "y")
        shown = self.see(app, "undo anyway")
        self.assertIn(squeeze("edits you made yourself"), shown)
        self.assertIn(squeeze("new half.txt"), shown)
        self.assertTrue(os.path.exists(f"{repo}/half.txt"))
        app.read(LOOK)
        app.keys("y")
        self.see(app, "Undone")
        self.see(app, f"{self.home}/data/undone")
        self.assertFalse(os.path.exists(f"{repo}/half.txt"))

    def test_set_a_check_and_have_changes_reviewed(self):
        repo = self.project()
        app = self.open()
        self.see(app, "No agents yet")
        id = self.call("POST", "/api/agents", {"name": "Painter", "dir": repo, "prompt": "edit"})["id"]
        self.see(app, "1 agent")
        self.chat(app, "Painter")
        self.see(app, "work.txt")
        app.keys(ESC, "p")
        self.see(app, "Command that proves the work")
        app.keys("grep -q line work.txt", ENTER)
        shown = self.see(app, "Save this command?")
        self.assertIn(squeeze(repo), shown)
        self.assertEqual(self.call("GET", f"/api/agents/{id}/check")["command"], "")
        app.keys("y")
        self.see(app, "is checked from now on")
        self.assertEqual(self.call("GET", f"/api/agents/{id}/check")["command"], "grep -q line work.txt")
        self.call("POST", f"/api/agents/{id}/prompt", {"text": "edit"})
        self.see(app, "proved")
        app.keys("R", "y")
        self.see(app, "Review of")

    def test_shift_tab_lets_a_chat_only_plan_and_a_yes_lets_it_work(self):
        app = self.open()
        self.see(app, "No agents yet")
        self.see(app, "auto default model")
        app.keys("\x1b[Z")
        self.see(app, "plan default model")
        app.keys("step", ENTER)
        self.see(app, "Test answer")
        id = self.call("GET", "/api/state")["agents"][0]["id"]
        self.assertEqual(self.agent(id)["mode"], "plan")
        self.call("POST", f"/api/agents/{id}/plan", {"text": "**Goal** one button"})
        self.see(app, "Carry out this plan?")
        self.see(app, "Goal one button")
        app.read(LOOK)
        app.keys("yes", ENTER)
        self.until(lambda: self.said(id) == ["step", "yes"])
        self.assertEqual(self.agent(id)["mode"], "auto")
        self.see(app, "auto default model")
        app.keys("\x1b[Z")
        self.until(lambda: self.agent(id)["mode"] == "plan")

    def test_a_step_is_asked_about_in_the_chat_and_one_word_lets_it_go_on(self):
        app = self.open()
        self.see(app, "No agents yet")
        app.keys("\x1b[Z", "\x1b[Z")
        self.see(app, "ask default model")
        app.keys("spawn", ENTER)
        self.until(lambda: any(a["state"] == "working" for a in self.call("GET", "/api/state")["agents"]))
        id = self.call("GET", "/api/state")["agents"][0]["id"]
        asks = lambda command: self.call("POST", f"/api/agents/{id}/step", {"tool": "Bash", "input": json.dumps({"command": command})})["question"]
        answer = lambda question: self.call("GET", f"/api/agents/{id}/step?question={question}")
        first = asks("npm test")
        self.see(app, "Run this command?")
        self.see(app, "npm test")
        self.assertTrue(answer(first)["waits"])
        app.read(LOOK)
        app.keys("yes", ENTER)
        self.until(lambda: answer(first) == {"waits": False, "yes": True, "said": "yes"})
        second = asks("rm notes")
        self.see(app, "rm notes")
        app.keys("keep them", ENTER)
        self.until(lambda: answer(second) == {"waits": False, "yes": False, "said": "keep them"})
        self.see(app, "You said: keep them")
        self.assertEqual(self.said(id), ["spawn"])
        # It still works, so one key stops it, also while it asks.
        asks("ls")
        self.see(app, "Command: ls")
        app.keys("\x03")
        self.until(lambda: self.agent(id)["state"] == "stopped")

    def test_a_question_without_a_yes_says_that_nothing_was_changed(self):
        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Baker", "step")
        self.see(app, "1 agent")
        self.chat(app, "Baker")
        self.see(app, "Test answer")
        self.call("POST", "/api/config", {"by": id, "name": "notify.helpers", "value": "true"})
        self.see(app, "Change this setting?")
        app.keys("step", ENTER)
        self.see(app, "Nothing was changed")

    def test_an_answer_before_the_turn_has_ended_stays_as_written_and_the_agent_hears_what_it_did(self):
        fake, read, busy = (f"{self.home}/{name}" for name in ("fake-claude", "read", "busy"))
        with open(fake, "w") as f:  # Claude Code that keeps what it was sent, and works as long as the file `busy` is there
            f.write(f"""#!{sys.executable}
import json, os, sys, time
if sys.argv[1] == "auth": sys.exit(1)
with open({read!r}, "w") as f: f.write(json.loads(sys.stdin.readline())["message"]["content"])
while os.path.exists({busy!r}): time.sleep(0.1)
print(json.dumps({{"type": "assistant", "message": {{"content": [{{"type": "text", "text": "Understood"}}]}}}}))
print(json.dumps({{"type": "result", "is_error": False, "result": "Understood"}}))
""")
        os.chmod(fake, 0o755)
        with open(f"{self.home}/data/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        app = self.open(height=40, env={"VITALS_CLAUDE": fake})
        self.see(app, "No agents yet")
        for name, answer, reads in (("Cook", "no", "no"), ("Baker", "yes", "yes\n\nVitals has already done it: notify.helpers is changed")):
            with self.subTest(answer=answer):
                open(busy, "w").close()
                id = self.new(name, "bake")
                self.chat(app, name)
                self.until(lambda: os.path.exists(read) and open(read).read().endswith("bake"))
                self.call("POST", "/api/config", {"by": id, "name": "notify.helpers", "value": "true"})
                self.see(app, "Change this setting?")
                app.read(LOOK)
                app.keys(answer, ENTER)
                self.until(lambda: any(e["kind"] == "message" for e in self.call("GET", f"/api/agents/{id}/events")))
                self.assertEqual(self.agent(id)["turns"], 1)
                os.remove(busy)
                self.until(lambda: self.agent(id)["turns"] == 2 and self.agent(id)["state"] == "idle")
                with open(read) as f:
                    self.assertTrue(f.read().endswith(reads))
                self.assertEqual(self.said(id), ["bake", answer])
                with open(f"{self.home}/data/vitals.lua") as f:
                    self.assertEqual(f.read().count("notify.helpers"), int(answer == "yes"))
                shown = self.see(app, "Understood")
                self.assertIn(squeeze("Change this setting?"), shown)
                self.assertEqual("Nothingwaschanged" in shown, answer == "no", shown)
                self.assertNotIn(squeeze("already done it"), shown)

    def test_the_chat_says_where_its_agent_really_works(self):
        repo, link, fake = self.project(), f"{self.home}/shop-link", f"{self.home}/fake-claude"
        subprocess.run(["git", "-C", repo, "worktree", "add", "-qb", "fix/login", link], check=True)
        steps = {"there": ("Bash", {"command": f"cd {link} && make"}), "look": ("Read", {"file_path": f"{repo}/work.txt"}), "back": ("Edit", {"file_path": f"{repo}/work.txt"})}
        with open(fake, "w") as f:  # Claude Code that takes the step that it is asked for
            f.write(f"""#!{sys.executable}
import json, sys
if sys.argv[1] == "auth": sys.exit(1)
word = json.loads(sys.stdin.readline())["message"]["content"].split()[-1]
name, given = {steps!r}[word]
print(json.dumps({{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "id": "t1", "name": name, "input": given}}]}}}}))
print(json.dumps({{"type": "user", "message": {{"content": [{{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}}]}}}}))
print(json.dumps({{"type": "assistant", "message": {{"content": [{{"type": "text", "text": "Did " + word}}]}}}}))
print(json.dumps({{"type": "result", "is_error": False, "result": "Did " + word}}))
""")
        os.chmod(fake, 0o755)
        with open(f"{self.home}/data/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": f"{self.home}/cfg"}], f)
        app = self.open(env={"VITALS_CLAUDE": fake})
        self.see(app, "No agents yet")
        branch = subprocess.run(["git", "-C", repo, "branch", "--show-current"], capture_output=True, text=True, check=True).stdout.strip()
        id = self.call("POST", "/api/agents", {"name": "Cook", "dir": repo, "prompt": "there"})["id"]
        self.chat(app, "Cook")
        self.see(app, "shop-link branch fix/login worktree")
        self.assertEqual(self.agent(id)["at"], os.path.realpath(link))
        for word, place in (("look", "shop-link branch fix/login worktree"), ("back", f"{os.path.basename(repo)} {branch}")):
            app.keys(word, ENTER)
            self.see(app, f"Did {word}")
            self.see(app, place)
        self.assertEqual(self.agent(id)["at"], "")
        self.assertNotIn(squeeze("shop-link"), app.screen())

    def test_undo_takes_back_changed_files(self):
        repo = self.project()
        app = self.open()
        self.see(app, "No agents yet")
        self.call("POST", "/api/agents", {"name": "Painter", "dir": repo, "prompt": "edit"})
        self.see(app, "1 agent")
        self.chat(app, "Painter")
        self.see(app, "work.txt")
        app.keys(ESC, "u", "n")
        with open(f"{repo}/work.txt") as f:
            self.assertNotEqual(f.read(), "mine\n")
        app.keys("u")
        self.see(app, 'Undo "1 file changed" of Painter?')
        app.keys("y")
        self.see(app, "Undone")
        with open(f"{repo}/work.txt") as f:
            self.assertEqual(f.read(), "mine\n")

    def test_an_unsent_message_survives_a_crash_of_the_app(self):
        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Baker", "step")
        self.see(app, "1 agent")
        self.chat(app, "Baker")
        app.keys("half a thought")
        time.sleep(1.5)
        app.read(0.1)
        os.kill(app.pid, signal.SIGKILL)
        self.assertEqual(os.stat(f"{self.home}/data/drafts.json").st_mode & 0o777, 0o600)
        again = self.open()
        self.see(again, "Baker")
        self.chat(again, "Baker")
        self.see(again, "half a thought")
        again.keys(" more", ENTER)
        self.until(lambda: self.said(id)[-1] == "half a thought more")
        again.keys(ESC, "q")
        self.assertEqual(again.end(), 0)
        with open(f"{self.home}/data/drafts.json") as f:
            self.assertEqual(json.load(f), {})

    def test_unsent_text_stays_in_its_window_until_that_is_gone(self):
        first = self.open()
        first.keys("step mauve", ENTER)
        self.see(first, "Test answer from one", 15)
        first.keys("for this chat")
        new = self.open(words=("new",))
        self.see(new, "What should be done in")
        new.keys("for a new one")
        time.sleep(1.5)  # both lie on the disk
        for app in (first, new):
            app.read(0.1)
        with open(f"{self.home}/data/drafts.json") as f:
            self.assertEqual(sorted(json.load(f).values()), ["for a new one", "for this chat"])
        second = self.open()
        shown = self.see(second, "Write to step mauve")
        for text in ("for this chat", "for a new one"):
            self.assertNotIn(squeeze(text), shown)
        # One that sends its own text for the same chat takes none of the others away, and neither does its end.
        second.keys("step two", ENTER)
        self.until(lambda: "step two" in self.said(self.call("GET", "/api/state")["agents"][0]["id"]))
        self.see(second, "Write to step mauve")
        # It is closed with a text of its own, and the next one has that, though the first one still has another for this chat.
        second.keys("of the second one")
        self.see(second, "of the second one")
        second.keys(ESC, "q")
        self.assertEqual(second.end(), 0)
        third = self.open()
        self.assertNotIn(squeeze("for this chat"), self.see(third, "of the second one"))
        third.keys("\x15")
        self.see(third, "Write to step mauve")
        third.keys(ESC, "q")
        self.assertEqual(third.end(), 0)
        os.kill(first.pid, signal.SIGKILL)
        again = self.open()
        self.see(again, "for this chat")
        self.see(new, "for a new one")

    def test_work_cut_off_by_a_crash_goes_on(self):
        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Long", "slow " * 40)
        self.see(app, "1 working")
        self.kill_daemon()
        self.see(app, "Vitals is not running", 12)
        app.keys(ESC, "S")
        self.see(app, "1 agent was cut off. Press C to continue it", 12)
        self.assertTrue(self.agent(id)["cut_off"])
        app.keys("C")
        self.see(app, "1 working")
        self.assertFalse(self.agent(id)["cut_off"])
        self.assertNotIn(squeeze("cut off. Press"), app.screen())

    def test_agents_keep_running_when_the_app_closes(self):
        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Long", "slow " * 20)
        self.see(app, "1 working")
        app.keys(ESC, "q")
        self.assertEqual(app.end(), 0)
        self.assertEqual(self.agent(id)["state"], "working")
        self.call("POST", f"/api/agents/{id}/stop")

    def test_every_way_out_restores_the_terminal(self):
        ways = {
            "q": lambda a: a.keys(ESC, "q"), "Ctrl-C twice": lambda a: a.keys("\x03", "\x03"),
            "kill": lambda a: os.kill(a.pid, signal.SIGTERM), "closed window": lambda a: os.kill(a.pid, signal.SIGHUP),
            "crash": lambda a: os.kill(a.pid, signal.SIGSEGV), "trap": lambda a: os.kill(a.pid, signal.SIGABRT),
        }
        for (name, leave), caught in itertools.product(ways.items(), (False, True)):
            with self.subTest(name, parent_caught_signals=caught):
                app = self.open(caught=caught)
                self.see(app, "No agents yet")
                leave(app)
                app.end()
                self.assertEqual(termios.tcgetattr(app.fd)[3], app.before[3], "typing stays broken")
                for mode, off in MODES.items():
                    found = re.findall(rf"\x1b\[\?(?:\d+;)*{mode}(?:;\d+)*([hl])", app.out)
                    self.assertEqual(found[-1:], [off], f"mode {mode}")

    def test_side_by_side(self):
        app = self.open(width=120)
        self.see(app, "No agents yet")
        slow = "slow " * 30
        ids = {n: self.new(n, f"step {n.lower()} {slow}") for n in ("Painter", "Baker")}
        self.see(app, "2 working")
        app.keys(ESC, "v")
        self.see(app, "step painter")
        self.assertIn(squeeze("step baker"), app.screen())
        self.call("POST", f"/api/agents/{ids['Painter']}/need", {"text": "Which mauve?"})
        self.call("POST", f"/api/agents/{ids['Baker']}/need", {"text": "Which bread?"})
        shown = self.see(app, "Which bread?")
        self.assertIn(squeeze("Which mauve?"), shown)
        app.keys("[" if "›BakerAsksyou" in shown else "]")  # whichever was in focus, now the other one
        first = "Baker" if "›BakerAsksyou" in shown else "Painter"
        other = "Painter" if first == "Baker" else "Baker"
        self.see(app, f"› {other} Asks you")
        app.keys("\x1b[D")
        self.see(app, f"› {first} Asks you")
        app.keys("s", "y")
        end = time.time() + 5
        while self.agent(ids[first])["state"] != "stopped" and time.time() < end:
            app.read(0.05)
        self.assertEqual(self.agent(ids[first])["state"], "stopped")
        self.assertNotEqual(self.agent(ids[other])["state"], "stopped")
        app.size = (24, 80)
        shown = self.see(app, first)
        self.assertNotIn(other.lower(), shown)
        app.size = (24, 120)
        self.see(app, f"step {other.lower()}")

    def test_the_command_line_says_what_the_app_opens_with(self):
        app = self.open(words=["step from outside"])
        self.see(app, "Test answer from one", 15)
        self.new("Painter", "step mauve")
        self.until(lambda: all(a["state"] == "idle" for a in self.call("GET", "/api/state")["agents"]))
        id = self.new("Paint shop", "step teal")
        self.until(lambda: self.agent(id)["state"] == "idle")
        self.see(self.open(words=["-c"]), "step teal")
        self.see(self.open(words=["resume", "painter"]), "step mauve")
        app = self.open(words=["resume", "paint"])
        self.see(app, "2 of 3")
        app.keys(ESC)
        app = self.open(words=["resume"])
        self.see(app, "Chats in this folder")
        app.keys(ENTER, "/resume painter", ENTER)  # the name it has in other apps
        self.see(app, "step mauve")
        app.keys("/exit", ENTER)
        self.assertEqual(app.end(), 0)

    def test_commands_and_settings(self):
        app = self.open()
        self.see(app, "No agents yet")
        app.keys("/")
        self.see(app, "/model")
        app.keys("sett", ENTER, "notify.need", ENTER)  # the command, the setting, then its value
        self.see(app, "true")
        app.keys("fal", ENTER)
        self.until(lambda: not self.call("GET", "/api/config")["notify"]["need"])
        app.keys("/settings slots 99", ENTER)
        self.see(app, "/settings slots 99")  # refused, so what was typed comes back
        self.assertEqual(self.call("GET", "/api/config")["slots"], 8)
        app.keys("\x7f", "\x7f", "3", ENTER)
        self.until(lambda: self.call("GET", "/api/config")["slots"] == 3)
        app.keys("/settings slots default", ENTER)
        self.until(lambda: self.call("GET", "/api/config")["slots"] == 8)
        app.keys("/new step from a command", ENTER)
        self.until(lambda: self.call("GET", "/api/state")["agents"])
        id = self.call("GET", "/api/state")["agents"][0]["id"]
        self.until(lambda: self.said(id) == ["step from a command"])

    def test_log_in_from_the_app_with_a_code(self):
        fake, link = f"{self.home}/fake-claude", "https://claude.com/cai/oauth/authorize?code=true&state=abc"
        with open(fake, "w") as f:
            f.write(f"""#!/bin/sh
case "$1 $2" in
"auth login") printf 'Open {link}\nPaste code here if prompted > '; read answer; echo "$answer" > "$CLAUDE_CONFIG_DIR/who";;
"auth status") [ -s "$CLAUDE_CONFIG_DIR/who" ] && echo '{{"loggedIn":true,"email":"two@example.com","orgId":"o"}}' || exit 1;;
esac
""")
        os.chmod(fake, 0o755)
        app = self.open(env={"VITALS_CLAUDE": fake})
        self.see(app, "No agents yet")
        app.keys("/login work", ENTER)
        self.see(app, link)
        app.keys("\x1b[200~good-\nsecret\x1b[201~")  # pasted, and broken on its way
        self.see(app, "good-secret")
        app.keys(ENTER)
        self.gone(app, "good-secret")
        self.until(lambda: any(a["id"] == "work" and a["state"] == "ready" for a in self.call("GET", "/api/accounts")))
        self.gone(app, link)
        with open(f"{self.home}/data/logins/work/who") as f:
            self.assertEqual(f.read(), "good-secret\n")

    def test_the_address_of_the_login_shows_follows_and_can_be_hidden(self):
        fake, cfg = f"{self.home}/fake-claude", f"{self.home}/cfg"
        with open(fake, "w") as f:
            f.write("""#!/bin/sh
[ "$1 $2" = "auth status" ] || exit 1
echo "{\\"loggedIn\\":true,\\"email\\":\\"$(cat "$CLAUDE_CONFIG_DIR/who")\\",\\"orgId\\":\\"o\\"}"
""")
        os.chmod(fake, 0o755)
        os.mkdir(cfg)

        def log_in(address):
            for name, text in (("who", address), (".claude.json", json.dumps({"oauthAccount": {"emailAddress": address, "organizationUuid": "o"}}))):
                with open(f"{cfg}/{name}", "w") as f:
                    f.write(text)

        log_in("one@example.com")
        with open(f"{self.home}/data/accounts.json", "w") as f:
            json.dump([{"id": "fake", "kind": "claude", "config_dir": cfg}], f)
        with open(f"{self.home}/data/vitals.lua", "w") as f:
            f.write('vitals.updates = "off"')
        with open(f"{self.home}/data/view.json", "w") as f:  # who has found the commands sees the numbers in the last row instead of keys
            json.dump({"told": ["welcome", "steps", "agents"], "used": [{"name": "help", "n": 1}]}, f)
        app = self.open(height=40, env={"VITALS_CLAUDE": fake})
        self.see(app, "one@example.com")
        # In another terminal. By itself the app looks after up to a minute, and at once when the list opens.
        log_in("two@example.com")
        app.keys("/account ")
        self.see(app, "two@example.com  Ready")
        self.gone(app, "one@example.com")
        app.keys(*["\x7f"] * 9, "/widgets account", ENTER)
        self.until(lambda: self.call("GET", "/api/config")["widgets"])  # empty until somebody chooses
        self.assertNotIn("account", self.call("GET", "/api/config")["widgets"])
        app.keys(*["\x7f"] * 16)
        self.gone(app, "@example.com")
        app.keys("/usage", ENTER)
        self.see(app, "two@example.com")
        for folder, _, files in os.walk(f"{self.home}/data"):
            for name in files:
                with open(f"{folder}/{name}", errors="replace") as f:
                    self.assertNotIn("@example.com", f.read(), name)

    def test_the_work_of_a_turn_opens_and_closes(self):
        app = self.open()
        self.see(app, "No agents yet")
        app.keys("step step", ENTER)
        self.see(app, "Read 1 file")
        self.gone(app, "notes.txt")  # the moving sign names it for as long as it is being read
        app.keys("\x0f")
        self.see(app, "notes.txt")
        app.keys("\x0f")
        self.gone(app, "notes.txt")

    def test_new_lines_as_each_terminal_sends_them(self):
        app = self.open()
        self.see(app, "No agents yet")
        # Shift+Enter and Ctrl+J as terminals report them that tell keys apart, Alt+Enter, and a backslash for all others.
        app.keys("one", "\x1b[13;2u", "two", "\x1b[106;5u", "three", "\x1b\r", "four\\", ENTER, "five", ENTER)
        self.until(lambda: self.call("GET", "/api/state")["agents"])
        id = self.call("GET", "/api/state")["agents"][0]["id"]
        self.until(lambda: self.said(id) == ["one\ntwo\nthree\nfour\nfive"])

    def test_stop_a_turn_and_the_waiting_message_runs_once(self):
        app = self.open()
        self.see(app, "No agents yet")
        app.keys("step " + "slow " * 30, ENTER)
        self.see(app, "Ctrl+C stop")
        id = self.call("GET", "/api/state")["agents"][0]["id"]
        app.keys("step later", ENTER)
        self.see(app, "next: step later")
        app.keys("typed", "\x03")
        self.until(lambda: self.said(id)[1:] == ["step later"])
        self.gone(app, "next:")
        self.see(app, "step later")
        self.see(app, "Test answer")
        self.assertIn("typed", app.screen())
        self.assertEqual(self.said(id)[1:], ["step later"])
        app.keys("\x03")  # does nothing so soon after one that made room
        self.assertIn("typed", app.screen())
        time.sleep(3)
        app.keys("\x03")  # empties the box, and does not close the app
        self.assertNotIn("typed", app.screen())

    def test_agent_text_cannot_steer_the_terminal(self):
        app = self.open()
        self.see(app, "No agents yet")
        self.new("Evil\x1b]0;hacked\x07", "step \x1b[2J\x1b]0;hacked\x07 \x1b[31mred")
        self.see(app, "1 agent")
        self.chat(app, "Evil")
        self.see(app, "Test answer")
        self.assertNotIn("\x1b]0;hacked", app.out)

    def test_a_console_without_dots_gets_a_line(self):
        app = self.open(env={"TERM": "linux"})
        self.see(app, "No agents yet")
        self.see(app, "Ready to work")  # the settings are there by then
        self.assertIn("\u2581" * 20, app.screen())
        self.assertNotIn("\u2824", app.screen())

    def test_the_small_heartbeat_runs_only_while_an_agent_works_and_also_without_the_keys(self):
        def pictures(seconds=3):
            """How many tenths of a second brought something new to the screen."""
            return sum(bool(app.read(0.1)) for _ in range(seconds * 10))

        app = self.open()
        self.see(app, "No agents yet")
        id = self.new("Long one", "slow " * 60)
        self.chat(app, "Long one")
        self.see(app, "\u2878")  # the spike. The line under the text field has no such form
        app.read(0.5)
        moving = pictures()
        app.keys("\x1b[O")  # another window has the focus now
        away = pictures()
        app.keys("\x1b[I", "/settings motion false", ENTER)
        self.see(app, "motion")
        app.read(1)
        began = time.time()
        still = pictures()
        took = time.time() - began  # on a busy computer each tenth is longer
        self.assertGreater(moving, 12)
        self.assertGreater(away, 8)  # a pane beside the active one is still in sight
        self.assertLessEqual(still, took + 2)  # the clock beside it goes on, once a second
        self.call("POST", f"/api/agents/{id}/stop")
        self.until(lambda: self.agent(id)["state"] == "stopped")
        app.keys("/settings motion true", ENTER)
        app.read(12)  # what the app says in its last row goes away by itself
        self.assertEqual(app.read(3), "", "something is drawn while everything rests")

    def test_the_caret_stays_in_the_text_field_while_commands_are_offered(self):
        app = self.open()
        self.see(app, "No agents yet")
        app.keys("/")
        self.see(app, "/plan")
        self.until(lambda: app.screen() and re.findall(r"\x1b\[\?25([hl])", app.out)[-1:] == ["h"])

    def test_the_caret_has_the_colour_of_the_theme_until_the_app_ends(self):
        with open(f"{self.home}/data/vitals.lua", "w") as f:
            f.write('vitals.theme.name = "light"')
        app = self.open(env={"COLORTERM": "truecolor"})
        self.see(app, "No agents yet")
        self.until(lambda: app.screen() and re.findall(r"\x1b\]12;([^\x07\x1b]*)", app.out)[-1:] == ["#000000"])
        os.kill(app.pid, signal.SIGSEGV)
        app.end()
        self.assertGreater(app.out.rfind("\x1b]112"), app.out.rfind("\x1b]12;"))

    def test_the_ground_is_the_terminals_own_and_settings_win(self):
        app = self.open(env={"COLORTERM": "truecolor"}, colours=("000000", "e3e5e7"))
        self.see(app, "No agents yet")
        app.keys("/")
        self.see(app, "/plan")
        # Only a list over the chat has a ground of its own, made from the terminal's: on black nearly the same.
        self.assertEqual(set(re.findall(r"48;2;(\d+;\d+;\d+)", app.out)), {"1;1;1"})
        self.assertNotIn("\x1b]12;", app.out)
        named = re.sub(r"[34]8;2;\d+;\d+;\d+", "", app.out)  # 93 in there is a part of another colour
        self.assertIsNone(re.search(r"\x1b\[(?:\d+;)*(?:33|43|93|103)[;m]", named), "yellow was used")
        with open(f"{self.home}/data/vitals.lua", "w") as f:
            f.write('vitals.theme.background = "#010203"')
        second = self.open(env={"COLORTERM": "truecolor"})
        self.see(second, "No agents yet")
        self.assertIn("48;2;1;2;3", second.out)
        os.remove(f"{self.home}/data/vitals.lua")
        silent = self.open(env={"COLORTERM": "truecolor"})  # it could be white
        self.see(silent, "No agents yet")
        self.assertIn("48;2;0;0;0", silent.out)

    def test_the_colours_suit_what_the_terminal_says_it_has(self):
        for ground, text, accent, words in (("fdf6e3", "657b83", "38;2;0;108;77", "38;2;36;39;43"), ("1e1e2e", "cdd6f4", "38;2;131;232;195", "38;2;205;214;244")):
            app = self.open(env={"COLORTERM": "truecolor"}, colours=(ground, text))
            self.see(app, "No agents yet")
            self.see(app, "auto")
            self.assertIn(accent, app.out)
            self.assertIn(words, app.out)
            letters = re.sub(r"38;2;\d+;\d+;\d+", "", app.out)  # 48 in there is a part of another colour
            self.assertNotRegex(letters, r"\x1b\[(?:\d+;)*48[;:]", "a ground was painted")
            # The first picture has them already.
            self.assertNotIn("38;2;131;232;195" if ground == "fdf6e3" else "38;2;0;108;77", app.out)
            app.keys("\x04")
            app.close()
            self.apps.remove(app)

    def test_no_colour_and_narrow(self):
        app = self.open(width=60, env={"NO_COLOR": "1"})
        self.see(app, "No agents yet")
        app.keys("step", ENTER)
        self.see(app, "Test answer")
        self.assertIsNone(re.search(r"\x1b\[(?:\d+;)*(?:3[0-8]|4[0-8]|9[0-7])[;m]", app.out), "colour was used")

    def test_a_picture_is_drawn_and_a_click_opens_it(self):
        self.fake("xdg-open")
        picture = f"{self.home}/shop.png"
        with open(picture, "wb") as f:  # 64 x 64, all black
            part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
            f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 0, 0, 0, 0)) + part(b"IDAT", zlib.compress(b"\0" * 65 * 64)) + part(b"IEND", b""))
        app = self.open(env={"COLORTERM": "truecolor", "PATH": f"{self.home}/bin:{os.environ['PATH']}"})
        self.see(app, "No agents yet", 15)
        question = re.search(r"\x1b_G[^;\x1b]*a=q[^;\x1b]*i=(\d+)", app.out)
        self.assertIsNotNone(question, "the app did not ask whether the terminal draws pictures")
        os.write(app.fd, f"\x1b_Gi={question[1]};OK\x1b\\".encode())
        app.keys("\x1b[200~" + picture + " \x1b[201~", "step say", ENTER)
        self.see(app, "Test answer from one")
        drawn = r"\x1b_G[^;\x1b]*a=T[^;\x1b]*;" + re.escape(base64.b64encode(picture.encode()).decode())
        self.until(lambda: app.read(0.1) is not None and re.search(drawn, app.out))
        self.assertIn("\U0010eeee", app.out)
        if sys.platform == "darwin":
            return  # there it opens with a program of the system that no test can stand in for
        for row in range(4, 20):
            app.keys(f"\x1b[<0;15;{row}M", f"\x1b[<0;15;{row}m")
        self.until(lambda: os.path.exists(f"{self.home}/ran"))
        with open(f"{self.home}/ran") as f:
            self.assertEqual(json.loads(f.readline()), ["xdg-open", os.path.realpath(picture)])

    def fake(self, name, then=""):
        """A program of that name that only writes down its words, and then does `then`. Nothing real is opened or installed."""
        os.makedirs(f"{self.home}/bin", exist_ok=True)
        with open(f"{self.home}/bin/{name}", "w") as f:
            f.write(f"#!{sys.executable}\nimport json, os, pty, sys\nHOME = {self.home!r}\n"
                    f"with open(f'{{HOME}}/ran', 'a') as f: f.write(json.dumps([{name!r}, *sys.argv[1:]]) + '\\n')\n{then}")
        os.chmod(f"{self.home}/bin/{name}", 0o755)

    def fake_panes(self, name, mark):
        """A terminal whose panes nobody sees: it runs the words after `--` in a pretend terminal, and calls the pane `pane:N` in `mark`."""
        self.fake(name, f"""
if os.fork() == 0:
    for fd in (0, 1, 2): os.dup2(os.open(os.devnull, os.O_RDWR), fd)
    os.environ[{mark!r}] = "pane:%d" % len(open(f"{{HOME}}/ran").readlines())
    words = sys.argv[sys.argv.index("--") + 1:]
    pid, fd = pty.fork()
    if pid == 0: os.execv(words[0], words)
    with open(f"{{HOME}}/pids", "a") as f: f.write(str(pid) + "\\n")
    try:
        while os.read(fd, 65536): pass
    except OSError: pass
    os._exit(0)
""")
        self.addCleanup(self.end_panes)

    def end_panes(self):
        if os.path.exists(f"{self.home}/pids"):
            with open(f"{self.home}/pids") as f:
                for pid in f.read().split():
                    try:
                        os.kill(int(pid), signal.SIGKILL)
                    except ProcessLookupError:
                        pass

    def ran(self):
        if not os.path.exists(f"{self.home}/ran"):
            return []
        with open(f"{self.home}/ran") as f:
            return [json.loads(line) for line in f]

    def helper(self, lead, name):
        """One that works until `finish` is called with its name."""
        prompt = f"sh while [ ! -e {self.home}/{name} ]; do sleep 0.1; done"
        return self.call("POST", "/api/agents", {"name": name, "dir": "/tmp", "prompt": prompt, "parent": lead})["id"]

    def finish(self, name):
        with open(f"{self.home}/{name}", "w"):
            pass

    def test_the_helpers_of_a_chat_show_inside_it(self):
        with open(f"{self.home}/data/view.json", "w") as f:
            json.dump({"told": ["steps", "agents"]}, f)  # a tip would stand where the keys do, until the next key
        app = self.open(width=142, height=43)
        self.see(app, "No agents yet")
        lead = self.new("Lead", "step")
        self.see(app, "1 agent")
        self.chat(app, "Lead")
        ids = {name: self.helper(lead, name) for name in ("Baker", "Miller")}
        self.see(app, "Tab helpers")
        # The one that asks comes into the light, and the keys stay with the chat.
        self.call("POST", f"/api/agents/{ids['Baker']}/need", {"text": "Which bread?"})
        shown = self.see(app, "Which bread?")
        self.assertIn(squeeze("Baker  ?  Which bread?  asks you"), shown)
        self.assertIn("Testanswer", shown)  # the chat is still there
        app.keys("\t")
        self.see(app, "Answer Baker")
        app.keys("Rye", ENTER)
        # The arrow goes to the next one, and what is typed there is for that one.
        app.keys(DOWN)
        self.see(app, "› Miller")
        app.keys("More flour", ENTER)
        app.keys("\t")
        self.see(app, "Tab helpers")
        app.size = (24, 80)
        shown = self.see(app, "Miller")
        self.assertIn("Testanswer", shown)
        app.size = (43, 142)
        self.finish("Baker")
        self.finish("Miller")
        self.until(lambda: self.said(ids["Baker"])[-1] == "Rye" and self.said(ids["Miller"])[-1] == "More flour", 20)
        # The lead only hears from its helpers that they are done.
        self.assertFalse({"Rye", "More flour"} & set(self.said(lead)))
        # All are done: the team goes by itself, and one row with what they came to stays.
        self.see(app, "✓ Baker", 20)
        # What the lead was told has a row for each of them, without the words that are for the agent.
        shown = self.see(app, squeeze("▸ Baker   finished"), 20)
        self.assertNotIn("Your helpers are done", shown)
        self.assertNotIn(ids["Baker"], shown)
        app.keys("\t")
        self.see(app, "Enter open")

    def test_a_click_on_a_notification_brings_the_right_window_forward(self):
        # It only says which windows there are, and the lines that would move them are written down instead.
        self.fake("rex", """print(json.dumps({"windows": [{"window_id": f"w-{n}", "layers": [{"blocks": [{"block_id": f"block:{n}"}]}]} for n in ("one", "two")]}))""")
        windows = []
        for n in ("one", "two"):  # one after the other, so that only the first starts a daemon
            windows.append(self.open(env={"REX_BLOCK": f"block:{n}", "PATH": f"{self.home}/bin:{os.environ['PATH']}"}))
            self.see(windows[-1], "No agents yet")
        one, two = windows
        ids = {n: self.new(n, "step") for n in ("Shop", "Garden")}
        self.see(one, "2 agents"), self.see(two, "2 agents")
        self.chat(one, "Shop"), self.chat(two, "Garden")
        one.keys("/usage", ENTER)  # another page is before it
        for app, n, name in ((two, "two", "Garden"), (one, "one", "Shop")):
            open(f"{self.home}/data/silenced", "w").close()
            app.keys("\x1b[I")
            subprocess.run([f"{ROOT}/vitals", "show", ids[name], "--port", str(PORT)], env={**os.environ, "VITALS_HOME": f"{self.home}/data"}, timeout=20, check=True)
            lines = lambda: [json.loads(x) for x in open(f"{self.home}/data/silenced") if x.startswith("[")]
            self.until(lambda: one.read(0.1) is not None and two.read(0.1) is not None and len(lines()) == 3)
            self.assertEqual(lines(), [["/usr/bin/open", "-b", "com.superlogical.rex"], ["rex", "focus", f"w-{n}"], ["rex", "focus", f"block:{n}"]])
            self.see(app, f"Write to {name}")
            app.keys("\x1b[O")
        self.assertFalse(os.path.exists(f"{self.home}/data/open.command"))
        self.assertTrue(all(r == ["rex", "window", "ls", "--json"] for r in self.ran()))

    def test_a_terminal_that_opens_no_pane_is_no_failure_of_the_helper(self):
        self.fake("rex", "sys.exit('no window to split')")
        with open(f"{self.home}/data/vitals.lua", "a") as f:
            f.write('\nvitals.panes = "auto"\n')
        app = self.open(env={"REX_BLOCK": "block:me", "PATH": f"{self.home}/bin:{os.environ['PATH']}"})
        self.see(app, "No agents yet")
        lead = self.new("Lead", "step")
        self.see(app, "1 agent")
        self.chat(app, "Lead")
        self.helper(lead, "Baker")
        self.see(app, "Baker works on without a pane")
        app.read(4)
        self.assertEqual(len(self.ran()), 1)
        self.assertNotIn(squeeze("rex did not open a pane"), squeeze(app.out))
        # Asked for by hand it says why not.
        app.keys("/pane Baker", ENTER)
        self.see(app, "rex did not open a pane: no window to split")
        self.finish("Baker")

    def test_helpers_get_panes_beside_their_lead(self):
        self.fake_panes("rex", "REX_BLOCK")
        with open(f"{self.home}/data/vitals.lua", "a") as f:
            f.write('\nvitals.panes = "auto"\n')
        app = self.open(env={"REX_BLOCK": "block:me", "PATH": f"{self.home}/bin:{os.environ['PATH']}"})
        self.see(app, "No agents yet")
        lead = self.new("Lead", "step")
        self.see(app, "1 agent")
        self.chat(app, "Lead")
        ids = []
        for name in ("One", "Two", "Three"):
            ids.append(self.helper(lead, name))
            # Whoever works first gets the first pane, and that is not always who was started first.
            self.until(lambda: app.read(0.1) is not None and len(self.ran()) == min(len(ids), 2), 30)
        first, second = self.ran()
        self.assertEqual(first[:12], ["rex", "split", "-b", "block:me", "--split=right", "--ratio=60", "--focus=false", "--shell=none", "-c", os.path.realpath("/tmp"), "--", "/usr/bin/env"])
        self.assertIn(f"VITALS_HOME={os.path.realpath(self.home)}/data", first)
        self.assertEqual(first[-4:], ["resume", ids[0], "--port", str(PORT)])
        self.assertEqual((second[3], second[-3]), ("pane:1", ids[1]))  # beside the first pane
        # The third has no place, and nobody gets a second pane.
        app.keys("/pane One", ENTER)
        self.see(app, "One has a pane already")
        app.read(3)
        self.assertEqual(len(self.ran()), 2)
        self.finish("One")  # its pane closes by itself, which makes a place
        self.until(lambda: app.read(0.1) is not None and len(self.ran()) == 3, 40)
        self.assertEqual(self.ran()[2][-3], ids[2])

    def test_a_pane_by_hand_opens_in_the_innermost_terminal(self):
        self.fake_panes("rex", "REX_BLOCK")
        self.fake_panes("tmux", "TMUX_PANE")
        app = self.open(env={"REX_BLOCK": "block:me", "TMUX": "/tmp/none,1,0", "TMUX_PANE": "%7", "TERM_PROGRAM": "tmux", "PATH": f"{self.home}/bin:{os.environ['PATH']}"})
        self.see(app, "No agents yet")
        id = self.new("$(touch x); Baker", "step")
        self.see(app, "1 agent")
        app.keys("\x07")  # Ctrl+G
        self.see(app, "Your agents")
        app.keys(ESC, "P")
        self.see(app, "is beside this chat now", 20)
        (words,) = self.ran()
        self.assertEqual(words[:8], ["tmux", "split-window", "-d", "-h", "-l", "60%", "-t", "%7"])
        self.assertEqual(words[-4:], ["resume", id, "--port", str(PORT)])
        app.read(7)  # one that was asked for stays, also when its chat is done
        app.keys("P")
        self.see(app, "has a pane already")

    def test_tmux_is_installed_only_after_a_yes(self):
        self.fake("tmux")
        os.rename(f"{self.home}/bin/tmux", f"{self.home}/tmux")
        self.fake("brew", "os.rename(f'{HOME}/tmux', f'{HOME}/bin/tmux')\n")
        app = self.open(env={"PATH": f"{self.home}/bin"})
        self.see(app, "No agents yet")
        id = self.new("Baker", "step")
        self.see(app, "1 agent")
        self.chat(app, "Baker")
        app.keys("/pane", ENTER)
        self.see(app, "This terminal has no panes")
        self.see(app, "brew install tmux")
        app.keys("n")
        self.see(app, "Run brew install tmux, then start tmux")
        self.assertEqual(self.ran(), [])
        app.keys("/pane", ENTER)
        self.see(app, "y run it")
        app.keys("y")
        self.until(lambda: app.read(0.1) is not None and squeeze("tmux is installed. Go on in it") in squeeze(app.out), 15)
        self.assertIn(squeeze("Vitals runs: brew install tmux"), squeeze(app.out))
        self.assertEqual(self.ran(), [["brew", "install", "tmux"]])
        app.keys("\n")
        self.assertEqual(app.end(), 0)
        words = self.ran()[1]
        self.assertEqual(words[:5], ["tmux", "new-session", "-c", os.path.realpath("/tmp"), "--"])
        self.assertEqual(words[-8:], ["resume", id, "--port", str(PORT), ";", "set-option", "mouse", "on"])


if __name__ == "__main__":
    unittest.main()
