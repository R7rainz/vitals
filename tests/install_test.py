"""Checks install.sh against a made-up release in a temporary folder, with a temporary HOME, and what release.sh packs. No network
and no build.
Usage: python3 tests/install_test.py"""
import hashlib, os, platform, shutil, subprocess, tarfile, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = {("Darwin", "arm64"): "macos-arm64", ("Linux", "aarch64"): "linux-arm64", ("Linux", "x86_64"): "linux-x64"}.get((platform.system(), platform.machine()))


def write(path, text):
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, 0o755)


@unittest.skipIf(TARGET is None, "there is no download for this computer")
class Install(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="vitals-install-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.home, self.release = f"{self.dir}/home", f"{self.dir}/release"
        os.mkdir(self.home)
        os.mkdir(self.release)
        self.archive = f"{self.release}/vitals-{TARGET}.tar.gz"
        self.publish("one")

    def publish(self, version, ends=0):
        with tarfile.open(self.archive, "w:gz") as tar:
            for name in ("vitals", "bgrep"):
                write(f"{self.dir}/{name}", f"#!/bin/sh\n# VITALS_HOME\necho {name} {version}\nexit {ends}\n")
                tar.add(f"{self.dir}/{name}", name)
        with open(self.archive, "rb") as f:
            write(self.archive + ".sha256", f"{hashlib.sha256(f.read()).hexdigest()}  {os.path.basename(self.archive)}\n")

    def install(self, path=""):
        env = {"HOME": self.home, "PATH": f"{path}/usr/bin:/bin", "VITALS_RELEASE_URL": f"file://{self.release}"}
        return subprocess.run(["sh", f"{ROOT}/install.sh"], env=env, capture_output=True, text=True, timeout=30)

    def installed(self):
        return {os.path.relpath(os.path.join(at, f), self.home) for at, _, files in os.walk(self.home) for f in files}

    def says(self, program):
        return subprocess.check_output([f"{self.home}/{program}"], text=True).strip()

    def test_installs_then_updates_and_changes_nothing_else(self):
        first = self.install()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("is not on your PATH", first.stdout)
        self.assertEqual(self.installed(), {".local/bin/vitals", ".local/bin/bgrep"})
        self.publish("two")
        second = self.install(path=f"{self.home}/.local/bin:")
        self.assertIn("Start it with: vitals", second.stdout)
        self.assertEqual(self.says(".local/bin/vitals"), "vitals two")
        self.assertEqual(self.installed(), {".local/bin/vitals", ".local/bin/bgrep"})

    def test_a_damaged_download_changes_nothing(self):
        self.install()
        self.publish("two")
        with open(self.archive, "ab") as f:
            f.write(b"x")
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("checksum", r.stderr)
        self.assertEqual(self.says(".local/bin/vitals"), "vitals one")

    def test_a_program_that_does_not_run_here_changes_nothing(self):
        self.install()
        self.publish("two", ends=1)
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("does not run on this computer", r.stderr)
        self.assertEqual(self.says(".local/bin/vitals"), "vitals one")

    def test_a_missing_release_is_explained(self):
        os.remove(self.archive)
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("could not be downloaded. Nothing was installed.", r.stderr)
        self.assertEqual(self.installed(), set())

    def test_only_https_is_used_without_a_mirror(self):
        os.mkdir(f"{self.dir}/fake")
        write(f"{self.dir}/fake/curl", f'#!/bin/sh\necho "$*" >>{self.dir}/asked\nexit 1\n')
        env = {"HOME": self.home, "PATH": f"{self.dir}/fake:/usr/bin:/bin"}
        r = subprocess.run(["sh", f"{ROOT}/install.sh"], env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual((r.returncode, self.installed()), (1, set()))
        with open(f"{self.dir}/asked") as f:
            self.assertRegex(f.read(), r"^-fsSL --proto =https https://github.com/")

    def test_another_programs_bgrep_is_left_alone(self):
        os.makedirs(f"{self.home}/.local/bin")
        write(f"{self.home}/.local/bin/bgrep", "#!/bin/sh\necho someone else\n")
        for _ in range(2):
            self.assertEqual(self.install().returncode, 0)
        self.assertEqual(self.says(".local/bin/bgrep"), "someone else")
        self.assertEqual(self.says(".vitals/bin/vitals"), "vitals one")
        self.assertEqual(self.says(".vitals/bin/bgrep"), "bgrep one")

    def test_another_program_or_folder_called_vitals_is_left_alone(self):
        bin = f"{self.home}/.local/bin"
        os.makedirs(bin)
        write(f"{bin}/vitals", "#!/bin/sh\necho someone else\n")
        write(f"{bin}/bgrep", "#!/bin/sh\necho someone else\n")
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("something else with the same name", r.stderr)
        self.assertEqual((self.says(".local/bin/vitals"), self.says(".local/bin/bgrep")), ("someone else", "someone else"))
        os.remove(f"{bin}/vitals")
        os.mkdir(f"{bin}/vitals")
        r = self.install()
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("is installed", r.stdout)
        self.assertEqual(os.listdir(f"{bin}/vitals"), [])

    def test_a_folder_it_cannot_write_to_is_explained(self):
        os.makedirs(f"{self.home}/.local/bin")
        os.chmod(f"{self.home}/.local/bin", 0o555)
        r = self.install()
        os.chmod(f"{self.home}/.local/bin", 0o755)
        self.assertEqual(r.returncode, 1)
        self.assertIn("could not be written to. Nothing was installed.", r.stderr)
        self.assertEqual(self.installed(), set())


@unittest.skipIf(TARGET is None, "there is no download for this computer")
class Release(unittest.TestCase):
    """release.sh in a copy of the project, with a pretend Blood that is there in two versions."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="vitals-release-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        os.mkdir(f"{self.dir}/tools")
        for name in ("release.sh", "build.sh", "tools/get_bgrep.sh", "LICENSE"):
            shutil.copy(f"{ROOT}/{name}", f"{self.dir}/{name}")
        write(f"{self.dir}/package.blood", 'Package {\n    toolchain: "1.0.0"\n}\n')
        write(f"{self.dir}/bgrep", "a program")
        write(f"{self.dir}/bgrep-LICENSE.txt", "its licence")
        self.blood = f"{self.dir}/home/.blood"
        for version in ("1.0.0", "2.0.0"):
            os.makedirs(f"{self.blood}/toolchains/v{version}")
            write(f"{self.blood}/toolchains/v{version}/blood", "#!/bin/sh\necho program >vitals\n")
            for name in ("LICENSE", "UNICODE-LICENSE.txt", "THIRD-PARTY-NOTICES.md"):
                write(f"{self.blood}/toolchains/v{version}/{name}", f"{name} of {version}\n")
        os.symlink("toolchains/v2.0.0", f"{self.blood}/default")
        os.mkdir(f"{self.blood}/bin")
        os.symlink("../default/blood", f"{self.blood}/bin/blood")
        self.archive = f"{self.dir}/dist/vitals-{TARGET}.tar.gz"

    def release(self):
        return subprocess.run(["sh", f"{self.dir}/release.sh"], env={"HOME": f"{self.dir}/home", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True, timeout=30)

    def test_the_notices_of_the_blood_that_builds_travel_with_it(self):
        r = self.release()
        self.assertEqual(r.returncode, 0, r.stderr)
        with tarfile.open(self.archive) as tar:
            self.assertEqual(set(tar.getnames()), {"vitals", "LICENSE", "bgrep", "bgrep-LICENSE.txt", "THIRD-PARTY-NOTICES.md"})
            notices = tar.extractfile("THIRD-PARTY-NOTICES.md").read().decode()
        self.assertEqual(notices, "LICENSE of 1.0.0\nUNICODE-LICENSE.txt of 1.0.0\nTHIRD-PARTY-NOTICES.md of 1.0.0\n")

    def test_there_is_no_release_without_them(self):
        for name in ("LICENSE", "UNICODE-LICENSE.txt", "THIRD-PARTY-NOTICES.md"):
            file = f"{self.blood}/toolchains/v1.0.0/{name}"
            os.rename(file, file + ".away")
            r = self.release()
            os.rename(file + ".away", file)
            self.assertEqual(r.returncode, 1, name)
            self.assertIn("the notices of Blood are missing", r.stderr)
            self.assertFalse(os.path.exists(self.archive), name)


if __name__ == "__main__":
    unittest.main()
