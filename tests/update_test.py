"""Checks how Vitals finds out about a new version, with a made-up release server on this machine. No network and no AI account needed.
Usage: ./build.sh && python3 tests/update_test.py"""
import http.server, json, os, shutil, socket, subprocess, sys, tempfile, threading, time, unittest, urllib.request, warnings

warnings.simplefilter("ignore", ResourceWarning)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/tools")
import changelog


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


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
        self.assertFalse(self.news()["source"])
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
        self.assertEqual(self.news()["releases"], [])
        time.sleep(1)
        self.assertEqual((self.news()["releases"], self.asked), ([], []))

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
            self.assertIn(f"built from source. Update it there: cd {source} && git pull && ./build.sh", r.stderr)
        self.assertEqual(sorted(os.listdir(source)), ["package.blood", "vitals"])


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
