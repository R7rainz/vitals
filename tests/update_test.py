"""Checks how Vitals finds out about a new version and installs it, with a made-up release server on this machine. No network and no AI
account needed. The new version is this one with another number in it.
Usage: ./build.sh && python3 tests/update_test.py"""
import hashlib, http.server, json, os, shutil, subprocess, sys, tarfile, tempfile, threading, time, unittest, urllib.request, warnings

warnings.simplefilter("ignore", ResourceWarning)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/tools")
import changelog, install_test, tui_test
from tui_test import free_port


def section(version, text="- something"):
    return f"## {version} (2027-01-15)\n\n### New\n\n{text}\n\n"


class Updates(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="vitals-update-"))
        self.home, self.bin = f"{self.dir}/home", f"{self.dir}/bin"
        os.mkdir(self.home, 0o700)
        os.mkdir(self.bin)
        shutil.copy(f"{ROOT}/vitals", self.bin)  # away from the source files, as after an installation
        self.proc, self.asked, self.answer, test = None, [], (200, section("99.0.0")), self

        class Release(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                test.asked.append((self.path, dict(self.headers)))
                status, text = test.answer
                self.send_response(status)
                self.end_headers()
                self.wfile.write(text.encode())

            def log_message(self, *_):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Release)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.stop()
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.dir)

    def start(self):
        self.port = free_port()
        env = {**os.environ, "VITALS_HOME": self.home, "VITALS_RELEASE_URL": self.url}
        self.proc = subprocess.Popen([f"{self.bin}/vitals", "serve", "--port", str(self.port)], env=env, stderr=subprocess.DEVNULL)
        for _ in range(600):
            try:
                return urllib.request.urlopen(f"http://127.0.0.1:{self.port}", timeout=1).read()
            except OSError:
                time.sleep(0.05)
        self.fail("Vitals did not start")

    def stop(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait(20)
            self.proc = None

    def news(self):
        with open(f"{self.home}/key") as f:
            ask = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/updates", headers={"Authorization": f"Bearer {f.read()}"})
        with urllib.request.urlopen(ask, timeout=10) as r:
            return json.loads(r.read())

    def saved(self):
        """What it wrote down after a look, or nothing before the first one."""
        try:
            with open(f"{self.home}/updates.json") as f:
                return json.load(f)
        except FileNotFoundError:
            return None

    def after_a_look(self):
        """The versions it offers after it looked."""
        self.start()
        first = self.news()
        for _ in range(400):
            if self.saved():
                return [r["version"] for r in self.news()["releases"]]
            time.sleep(0.05)
        self.fail(f"it never looked: {first}")

    def test_new_versions_are_found_once_a_day_and_nothing_personal_is_sent(self):
        self.answer = 200, "# Changelog\n\n## Unreleased\n\n- later\n\n" + section("99.10.0") + section("99.9.0") + section("0.0.1")
        self.assertEqual(self.after_a_look(), ["99.10.0", "99.9.0"])
        self.assertEqual(self.news()["source"], "")
        self.stop()
        self.assertEqual(len(self.asked), 1)
        path, headers = self.asked[0]
        self.assertEqual(path, "/CHANGELOG.md")
        self.assertEqual(set(headers), {"Host", "User-Agent", "Accept"})
        self.assertRegex(headers["User-Agent"], r"^curl/[\d.]+$")
        # The next start knows it from the disk, and asks nobody on the same day.
        self.start()
        self.assertEqual([r["version"] for r in self.news()["releases"]], ["99.10.0", "99.9.0"])
        time.sleep(1)
        self.assertEqual(len(self.asked), 1)
        self.stop()
        # A day later it does. A version that was taken back is gone then.
        with open(f"{self.home}/updates.json", "w") as f:
            json.dump({"at": int(time.time() * 1000) - 25 * 3600 * 1000, "text": section("99.10.0")}, f)
        self.answer = 200, section("99.9.0")
        self.start()
        self.news()
        for _ in range(200):
            if [r["version"] for r in self.news()["releases"]] == ["99.9.0"]:
                break
            time.sleep(0.05)
        else:
            self.fail("it did not look again")
        self.assertEqual(len(self.asked), 2)

    def test_the_same_an_older_or_an_unfinished_version_is_not_offered(self):
        mine = subprocess.check_output([f"{self.bin}/vitals", "version"], text=True).split()[1]
        self.answer = 200, section("99.0.0-beta") + section(mine) + section("0.0.1")
        self.assertEqual(self.after_a_look(), [])

    def test_a_broken_answer_is_no_news_and_takes_nothing_away(self):
        self.assertEqual(self.after_a_look(), ["99.0.0"])
        for answer in ((200, "<html>Please log in to the hotel</html>"), (200, ""), (403, section("99.5.0")), (200, "\x1b[2J" * 100_000)):
            self.stop()
            with open(f"{self.home}/updates.json", "w") as f:
                json.dump({"at": 1, "text": section("99.0.0")}, f)
            self.answer = answer
            self.assertEqual(self.after_a_look(), ["99.0.0"], answer[1][:40])
            for _ in range(200):
                if self.saved()["at"] > 1:
                    break
                time.sleep(0.05)
            self.assertEqual([r["version"] for r in self.news()["releases"]], ["99.0.0"], answer[1][:40])

    def test_without_a_network_it_says_nothing(self):
        self.url = f"http://127.0.0.1:{free_port()}"
        self.assertEqual(self.after_a_look(), [])
        self.assertEqual(self.saved()["text"], "")

    def test_switched_off_it_asks_nobody(self):
        with open(f"{self.home}/vitals.lua", "w") as f:
            f.write('vitals.updates = "off"\n')
        with open(f"{self.home}/updates.json", "w") as f:
            json.dump({"at": 1, "text": section("99.0.0")}, f)
        self.start()
        self.news()
        time.sleep(1)
        self.assertEqual(self.asked, [])

    def test_a_copy_built_from_source_is_never_written_over(self):
        source = f"{self.dir}/source"
        os.mkdir(source)
        shutil.copy(f"{ROOT}/vitals", source)
        with open(f"{source}/package.blood", "w") as f:
            f.write("Package {}\n")
        os.symlink(f"{source}/vitals", f"{self.dir}/link")
        for program in (f"{source}/vitals", f"{self.dir}/link"):
            r = subprocess.run([program, "update"], env={**os.environ, "VITALS_HOME": self.home, "PATH": "/nowhere"}, capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 1)
            self.assertIn(f"built from source. Update it there: cd '{source}' && git pull && ./build.sh", r.stderr)
        self.assertEqual(sorted(os.listdir(source)), ["package.blood", "vitals"])


NEW = b"0.9.0"


@unittest.skipIf(install_test.TARGET is None, "there is no download for this computer")
class Install(unittest.TestCase):
    """The whole way in the real app."""
    see, call, until, said, daemon, kill_daemon, agent = (getattr(tui_test.Tui, name) for name in ("see", "call", "until", "said", "daemon", "kill_daemon", "agent"))

    @classmethod
    def setUpClass(cls):
        cls.new_one = f"{tempfile.mkdtemp(prefix='vitals-new-')}/vitals"
        cls.old = subprocess.check_output([f"{ROOT}/vitals", "version"], text=True).split()[1]
        with open(f"{ROOT}/vitals", "rb") as f:
            program = f.read()
        install_test.write(cls.new_one, "")
        with open(cls.new_one, "wb") as f:
            f.write(program.replace(cls.old.encode(), NEW))
        if sys.platform == "darwin":  # it runs no program that was changed after it was signed
            subprocess.run(["codesign", "-f", "-s", "-", cls.new_one], check=True, capture_output=True)
        assert subprocess.check_output([cls.new_one, "version"]).split()[1] == NEW

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(os.path.dirname(cls.new_one))

    def setUp(self):
        self.home = os.path.realpath(tempfile.mkdtemp(prefix="vitals-install-"))
        self.bin, release = f"{self.home}/bin", f"{self.home}/release"
        for folder in (self.bin, release, f"{self.home}/data"):
            os.mkdir(folder, 0o700)
        shutil.copy(f"{ROOT}/vitals", self.bin)
        shutil.copy(f"{ROOT}/install.sh", release)
        with open(f"{self.home}/data/accounts.json", "w") as f:
            json.dump([{"id": "one", "kind": "test"}], f)
        with open(f"{release}/CHANGELOG.md", "w") as f:
            f.write(section(NEW.decode(), "- Thing of the new one") + section("0.8.0", "- Thing between") + section(self.old, "- Old thing"))
        self.archive = f"{release}/vitals-{install_test.TARGET}.tar.gz"
        with tarfile.open(self.archive, "w:gz") as tar:
            tar.add(self.new_one, "vitals")
            tar.add(os.path.realpath("/bin/sh"), "bgrep")  # a link on Linux
        with open(self.archive, "rb") as f, open(f"{self.archive}.sha256", "w") as sums:
            sums.write(f"{hashlib.sha256(f.read()).hexdigest()}  {os.path.basename(self.archive)}\n")
        self.env = {"VITALS_RELEASE_URL": f"file://{release}"}
        self.root, tui_test.ROOT = tui_test.ROOT, self.bin  # the app that is opened
        self.app = None

    def tearDown(self):
        tui_test.ROOT = self.root
        if self.app:
            self.app.close()
        self.kill_daemon()
        shutil.rmtree(self.home)

    def version(self):
        return subprocess.check_output([f"{self.bin}/vitals", "version"], text=True).split()[1].encode()

    def ask_for_it(self):
        self.app.keys("/update", tui_test.ENTER)
        shown = self.see(self.app, f"Vitals {NEW.decode()} is out. You have {self.old}.")
        for text in ("Thing of the new one", "Thing between", "Enter install"):
            self.assertIn(tui_test.squeeze(text), shown)
        self.assertNotIn(tui_test.squeeze("Old thing"), shown)
        self.app.keys(tui_test.ENTER)

    def test_told_asked_installed_and_open_again(self):
        self.app = tui_test.App(self.home, width=100, env=self.env)
        self.see(self.app, f"Vitals {NEW.decode()} is out  /update", 15)
        self.app.keys("step say", tui_test.ENTER)
        self.see(self.app, "Test answer from one")
        before = self.daemon()
        self.ask_for_it()
        self.see(self.app, f"Install Vitals {NEW.decode()}?")
        self.assertEqual(self.version(), self.old.encode())
        self.app.keys("y")
        shown = self.see(self.app, f"Now on {NEW.decode()}  /changelog", 30)
        self.assertIn(tui_test.squeeze("Test answer from one"), shown)
        self.assertEqual(self.version(), NEW)
        self.assertNotEqual(self.daemon(), before)
        self.assertEqual(self.call("GET", "/api/updates")["now"], NEW.decode())
        self.app.keys("/changelog", tui_test.ENTER)
        self.see(self.app, changelog.sections(changelog.read(f"{ROOT}/CHANGELOG.md"))[0][1].splitlines()[0])
        self.app.keys(tui_test.ESC, "/quit", tui_test.ENTER)
        self.assertEqual(self.app.end(), 0)

    def test_it_waits_for_a_working_agent_and_keeps_what_is_typed(self):
        self.app = tui_test.App(self.home, width=100, env=self.env)
        self.see(self.app, "is out  /update", 15)
        self.app.keys("slow slow slow slow slow slow slow slow slow slow say", tui_test.ENTER)
        self.until(lambda: any(a["state"] == "working" for a in self.call("GET", "/api/state")["agents"]))
        self.ask_for_it()
        self.see(self.app, "when the agent is done?")
        self.app.keys("y")
        self.see(self.app, "Keep this app open")
        self.app.keys(tui_test.ESC, "half a sen")
        self.assertEqual(self.version(), self.old.encode())
        self.see(self.app, f"Now on {NEW.decode()}", 40)
        self.see(self.app, "half a sen")
        agent = self.call("GET", "/api/state")["agents"][0]
        self.assertEqual((agent["state"], agent["cut_off"]), ("idle", False))
        self.see(self.app, "Test answer from one")

    def another(self, **options):
        app = tui_test.App(self.home, width=100, **{**options, "env": {**self.env, **options.get("env", {})}})
        self.addCleanup(app.close)
        return app

    def test_every_open_window_follows_an_update_from_elsewhere_and_loses_nothing(self):
        self.app = tui_test.App(self.home, width=100, env=self.env)
        self.app.keys("step say", tui_test.ENTER)
        self.see(self.app, "Test answer from one")
        chat = self.call("GET", "/api/state")["agents"][0]["id"]
        pane = self.another(words=("resume", chat), env={"VITALS_PANE": "auto somewhere"})
        self.see(pane, "Test answer from one")
        pane.keys("mine", *["\x7f"] * 4)  # so the person uses this pane, and it stays
        busy = self.another(words=("new",))
        busy.keys("not yet", "\x06")
        self.see(busy, "Chats in")
        lines = "\n".join(f"line {n} of what was pasted" for n in range(12))
        self.app.keys("half a sentence ", f"\x1b[200~{lines}\x1b[201~")
        self.see(self.app, "[pasted 12 lines]")
        for app in (self.app, pane, busy):
            app.out = ""
        code, said = self.vitals("update")
        self.assertEqual((code, self.version()), (0, NEW), said)
        for app in (self.app, pane):
            self.until(lambda: app.read(0.2) is not None and "\x1b[?1049l" in app.out, 30)  # the old one gave the terminal back
            self.see(app, "Test answer from one", 15)
        self.see(self.app, "line 11 of what was pasted")  # all of it shows when it is sent
        self.see(pane, "Write to step say")  # what is typed in another window on this chat is not its own
        # Something is open in this one.
        busy.read(1)
        self.assertNotIn("\x1b[?1049l", busy.out)
        busy.keys(tui_test.ESC)
        self.until(lambda: busy.read(0.2) is not None and "\x1b[?1049l" in busy.out, 30)
        self.see(busy, "not yet", 15)
        self.app.keys(tui_test.ENTER)
        self.until(lambda: f"half a sentence {lines}" in self.said(chat), 10)
        self.see(pane, "half a sentence")
        for app in (self.app, pane, busy):
            app.keys("/quit", tui_test.ENTER)
        self.assertEqual([app.end() for app in (self.app, pane)], [0, 0])

    def test_windows_that_change_together_keep_each_their_own_text(self):
        self.app = tui_test.App(self.home, width=100, env=self.env)
        self.app.keys("step say", tui_test.ENTER)
        self.see(self.app, "Test answer from one")
        chat = self.call("GET", "/api/state")["agents"][0]["id"]
        # Two on one chat, and two new ones.
        windows = [self.app, self.another(words=("resume", chat)), self.another(words=("new",)), self.another(words=("new",))]
        texts = ["apples for one", "pears for two", "plums for three", "cherries for four"]
        for app, text in zip(windows, texts):
            app.screen()
            app.keys("\x15", text)
            self.see(app, text)
        for app in windows:
            app.read(0.1)
            app.out = ""
        code, said = self.vitals("update")
        self.assertEqual((code, self.version()), (0, NEW), said)
        for app in windows:
            self.until(lambda: app.read(0.2) is not None and "\x1b[?1049l" in app.out, 30)
        for app, text in zip(windows, texts):
            shown = self.see(app, text, 15)
            self.assertEqual([other for other in texts if other != text and tui_test.squeeze(other) in shown], [])
        self.assertEqual([f for f in os.listdir(f"{self.home}/data") if f.startswith("drafts-")], [])
        self.app.keys(tui_test.ENTER)
        self.until(lambda: texts[0] in self.said(chat), 10)

    def test_a_click_on_a_notification_finds_the_window_used_last_also_after_an_update(self):
        self.app = tui_test.App(self.home, width=100, env=self.env)
        self.see(self.app, "No agents yet", 15)
        self.app.keys("step say", tui_test.ENTER)
        self.see(self.app, "Test answer from one")
        chat = self.call("GET", "/api/state")["agents"][0]["id"]
        windows = [self.app, self.another(words=("new",)), self.another(words=("new",))]
        windows[0].keys("/new", tui_test.ENTER)  # none of them shows the chat, so only the last use decides
        for app in windows:
            self.see(app, "What should be done in")
        for app in (windows[0], windows[2], windows[1]):  # the one in the middle is neither the first nor the last to come back
            app.keys("x", "\x7f")
            time.sleep(0.3)
        for app in windows:
            app.read(0.1)
            app.out = ""
        code, said = self.vitals("update")
        self.assertEqual((code, self.version()), (0, NEW), said)
        for app in windows:
            self.until(lambda: app.read(0.2) is not None and "\x1b[?1049l" in app.out, 30)
        for app in windows:
            self.see(app, "What should be done in", 15)
        time.sleep(1.5)  # each has to tell the background part where it is
        self.assertEqual(self.call("POST", f"/api/agents/{chat}/show", {})["apps"], 1)
        self.see(windows[1], "Test answer from one")
        for app in (windows[0], windows[2]):
            app.read(1)
            self.assertNotIn(tui_test.squeeze("Test answer from one"), app.screen())

    def test_a_window_outlives_a_terminal_that_stands_still_while_it_changes(self):
        """The last codes of the old program wait in the terminal then, and the first ones of the new one do not fit beside them."""
        for _ in range(3):
            app = self.another(words=("new",))
            app.read(4)
            app.out = ""
            shutil.copy2(f"{self.bin}/vitals", f"{self.bin}/.vitals.new")  # the same program, as another file
            os.replace(f"{self.bin}/.vitals.new", f"{self.bin}/vitals")
            self.assertEqual(self.vitals("restart")[0], 0)  # nobody reads before this has ended
            self.until(lambda: app.read(0.2) is not None and "\x1b[?1049l" in app.out, 30)
            app.keys("still here")
            self.see(app, "still here")

    def test_a_window_stays_when_the_new_program_does_not_start(self):
        self.app = tui_test.App(self.home, width=120, env=self.env)
        self.app.keys("step say", tui_test.ENTER)
        self.see(self.app, "Test answer from one")
        self.app.keys("half a sen")
        with open(f"{self.bin}/.vitals.new", "wb") as f:
            f.write(b"no program")
        os.chmod(f"{self.bin}/.vitals.new", 0o755)
        os.replace(f"{self.bin}/.vitals.new", f"{self.bin}/vitals")
        broken, self.bin = self.bin, self.root
        code, said = self.vitals("restart")
        self.bin = broken
        self.assertEqual(code, 0, said)
        self.see(self.app, "The new Vitals does not start. This window goes on with the old one", 40)
        self.app.keys("tence", tui_test.ENTER)
        self.until(lambda: "half a sentence" in self.said(self.call("GET", "/api/state")["agents"][0]["id"]), 10)

    def test_a_damaged_download_changes_nothing_and_says_why(self):
        with open(self.archive, "ab") as f:
            f.write(b"x")
        self.app = tui_test.App(self.home, width=120, env=self.env)
        self.see(self.app, "is out  /update", 15)
        self.ask_for_it()
        self.app.keys("y")
        self.see(self.app, f"was not installed: the download is damaged (its checksum does not match). {self.old} goes on.", 20)
        self.assertEqual(self.version(), self.old.encode())
        self.assertEqual(self.call("GET", "/api/updates")["now"], self.old)

    def vitals(self, *words, **more):
        r = subprocess.run([f"{self.bin}/vitals", *words, "--port", str(tui_test.PORT)], env={**os.environ, "HOME": self.home, "VITALS_HOME": f"{self.home}/data", **self.env, **more}, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr

    def test_an_installer_that_arrives_empty_is_no_success(self):
        with open(f"{self.home}/release/install.sh", "w"):
            pass
        code, said = self.vitals("update")
        self.assertEqual(code, 1, said)
        self.assertIn(f"nothing new was installed. This is still Vitals {self.old}", said)
        self.app = tui_test.App(self.home, width=100, env=self.env)
        self.see(self.app, "is out  /update", 15)
        self.ask_for_it()
        self.app.keys("y")
        self.see(self.app, f"was not installed: nothing new arrived. {self.old} goes on.", 20)

    def test_an_app_that_an_agent_started_installs_nothing(self):
        self.app = tui_test.App(self.home, width=100, env={**self.env, "VITALS_AGENT": "1"})
        self.see(self.app, "is out  /update", 15)
        self.ask_for_it()
        self.app.keys("y")
        self.see(self.app, "was not installed: an agent started this app", 20)
        self.assertEqual(self.version(), self.old.encode())

    def test_in_a_terminal(self):
        vitals = self.vitals
        code, said = vitals("update", "--check")
        self.assertEqual(code, 3, said)
        self.assertIn("Thing between", said)
        self.assertNotIn("Old thing", said)
        code, said = vitals("update", "--check", VITALS_RELEASE_URL="file:///nowhere")
        self.assertEqual(code, 1, said)
        code, said = vitals("update", VITALS_AGENT="1")
        self.assertEqual((code, self.version()), (1, self.old.encode()), said)
        self.assertIn("an agent cannot update Vitals", said)
        code, said = vitals("update")
        self.assertEqual((code, self.version()), (0, NEW), said)
        code, said = vitals("update", "--check")
        self.assertEqual(code, 0, said)
        code, said = vitals("update")
        self.assertEqual((code, said), (0, f"Vitals {NEW.decode()} is the newest version.\n"))
        code, said = vitals("changelog")
        self.assertEqual(code, 0)
        self.assertIn("The first version", said)


class Changelog(unittest.TestCase):
    def test_the_program_has_the_changelog_and_the_version_has_a_section(self):
        text = changelog.read(f"{ROOT}/CHANGELOG.md")
        self.assertEqual(changelog.read(changelog.COPY), changelog.copy_of(text), "run python3 tools/changelog.py")
        version = subprocess.check_output([f"{ROOT}/vitals", "version"], text=True).split()[1]
        self.assertTrue(changelog.notes(text, version), f"CHANGELOG.md has no section for {version}")

    def test_the_notes_of_a_release_are_its_own_section(self):
        text = "# Changelog\n\n## Unreleased\n\n- later\n\n## 0.2.0 (2027-01-15)\n\n- two $1 \\n\n\n## 0.1.0 (2026-12-30)\n\n- one\n"
        self.assertEqual(changelog.notes(text, "0.2.0"), "- two $1 \\n")
        self.assertEqual([changelog.notes(text, v) for v in ("0.1", "Unreleased", "0.3.0")], ["", "", ""])
        self.assertIn("- two $$1 \\\\n", changelog.copy_of(text))
        self.assertNotIn("later", changelog.copy_of(text))


if __name__ == "__main__":
    unittest.main()
