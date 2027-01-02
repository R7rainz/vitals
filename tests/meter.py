"""Terminals, processes and memory for compare.py, the same way for every program. It only sees and ends what it started itself:
each program gets a throwaway folder whose name is in its environment, and by that name all of its processes are found."""
import ctypes, fcntl, glob, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, threading, time

# The rest of what a person has set stays out, above all the settings of an agent that runs this.
KEPT = ("PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "TMPDIR")
LETTER = "ж"  # in no text of any program here
# What a program asks its terminal at the start, and what a usual one answers. Without answers some wait before they go on.
ANSWERS = (
    (rb"\x1b\[0?c", b"\x1b[?62;22c"), (rb"\x1b\[>0?c", b"\x1b[>1;10;0c"), (rb"\x1b\[6n", b"\x1b[1;1R"), (rb"\x1b\[5n", b"\x1b[0n"),
    (rb"\x1b\[\?u", b"\x1b[?0u"), (rb"\x1b\]10;\?(?:\x07|\x1b\\)", b"\x1b]10;rgb:ffff/ffff/ffff\x1b\\"),
    (rb"\x1b\]11;\?(?:\x07|\x1b\\)", b"\x1b]11;rgb:0000/0000/0000\x1b\\"), (rb"\x1b\[>0?q", b"\x1bP>|compare 1\x1b\\"),
    (rb"\x1b\[\?2026\$p", b"\x1b[?2026;2$y"),
)
CODES = re.compile(rb"\x1b(?:\[[0-9;:?<>=]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[P_^][^\x1b]*\x1b\\|[()][A-Z0-9]|.)", re.S)

for ends in (signal.SIGTERM, signal.SIGHUP):  # ended from outside, or by a closed terminal, it still cleans up
    if signal.getsignal(ends) != signal.SIG_IGN:  # `nohup` wants it to go on
        signal.signal(ends, lambda *_: sys.exit(1))


class Profile:
    """A throwaway folder, and the processes that carry its name."""
    def __init__(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="vcmp-", dir="/tmp"))  # short: a socket has room for 104 letters
        self.windows = []

    def env(self, **more):
        return {**{k: os.environ[k] for k in KEPT if k in os.environ}, "TERM": "xterm-256color", "COLORTERM": "truecolor", "VCMP": self.dir, **more}

    def processes(self):
        """Every process with the name of the folder in its environment or command, and whatever those started."""
        args = ["ps", "-axEwwo", "pid=,ppid=,command="] if sys.platform == "darwin" else ["ps", "axewwo", "pid=,ppid=,command="]
        rows = [r.split(None, 2) for r in subprocess.run(args, capture_output=True, text=True, errors="replace").stdout.splitlines()]
        ours = {r[0] for r in rows if len(r) > 2 and self.dir in r[2]} - {str(os.getpid())}
        size = -1
        while len(ours) != size:
            size = len(ours)
            ours |= {r[0] for r in rows if r[1] in ours}
        return [int(p) for p in ours]

    def memory(self):
        return sum(memory(p) for p in self.processes())

    def seconds(self):
        """Processor time so far of all that run now, and of what they started and saw end."""
        return sum(spent(p) for p in self.processes())

    def end(self):
        for w in self.windows:
            w.shut()
        for _ in range(3):  # one may start another while it goes
            for p in self.processes():
                try:
                    os.kill(p, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            time.sleep(0.2)
        shutil.rmtree(self.dir, True)
        # With the person's own login Claude Code keeps the conversations there, in a folder named after the project.
        login = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
        for talk in glob.glob(f"{glob.escape(login)}/projects/{re.sub('[^A-Za-z0-9]', '-', self.dir)}*"):
            shutil.rmtree(talk, True)


class Window:
    """A terminal of 120 x 40 with one program in it."""
    shown = []  # all that are open now

    def __init__(self, profile, cmd, cwd, env):
        self.out, self.asked, program = b"", 0, shutil.which(cmd[0], path=env["PATH"])
        assert program, f"{cmd[0]} is not installed"
        ready, go = os.pipe()
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            how = termios.tcgetattr(0)
            how[3] &= ~termios.ECHO  # so a letter on the screen comes from the program
            termios.tcsetattr(0, termios.TCSANOW, how)
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
            os.chdir(cwd)
            os.write(go, b"1")  # the clock starts at the program, not at Python making room for it
            os.execve(program, cmd, env)
        os.read(ready, 1)
        self.began = time.perf_counter()
        os.close(ready)
        os.close(go)
        profile.windows.append(self)
        Window.shown.append(self)

    def take(self):
        """Reads what is there and answers what the program asks."""
        try:
            self.out += os.read(self.fd, 65536)
        except OSError:  # it ended
            return False
        for asks, answer in ANSWERS:
            for m in re.finditer(asks, self.out[max(self.asked - 16, 0):]):
                if m.end() + max(self.asked - 16, 0) > self.asked:
                    self.type(answer.decode())
        self.asked = len(self.out)
        return True

    def type(self, letters):
        try:
            os.write(self.fd, letters.encode())
        except OSError:  # it ended, which the next `take` tells
            pass

    def text(self):
        return re.sub(r"\s", "", CODES.sub(b"", self.out).decode("utf-8", "replace"))

    def opens(self, limit=60):
        """Milliseconds to the first text, 20 letters or more, and until a typed letter shows."""
        first, typed, ended = None, 0, ""
        # The others go on drawing, and a program whose terminal reads nothing stands still. So did jcode's next window then.
        alive = {w.fd: w for w in Window.shown}
        while time.perf_counter() < self.began + limit:
            for fd in select.select(list(alive), [], [], 0.005)[0]:
                if not alive[fd].take():
                    del alive[fd]
            if self.fd not in alive:
                ended = ", it ended"
                break
            now, text = time.perf_counter(), self.text()
            if first is None and len(text) >= 20:
                first = (now - self.began) * 1000
            if LETTER in text:
                return first or (now - self.began) * 1000, (now - self.began) * 1000
            if now > typed + 0.03:  # again, because a program throws away what came before it was ready
                self.type(LETTER)
                typed = now
        raise AssertionError(f"no letter showed within {limit} s{ended}:\n{self.text()[-600:]}")

    def shut(self):
        """As when a person closes the window."""
        if self.pid:
            Window.shown.remove(self)
            os.close(self.fd)
            for wait in range(60):
                if os.waitpid(self.pid, os.WNOHANG)[0]:
                    break
                if wait == 40:
                    os.kill(self.pid, signal.SIGKILL)
                time.sleep(0.05)
            self.pid = 0


def rest(windows, seconds):
    """Lets them run and takes what they draw, as a terminal does."""
    end, alive = time.time() + seconds, {w.fd: w for w in windows if w.pid}
    while time.time() < end:
        for fd in select.select(list(alive), [], [], 0.1)[0] if alive else [time.sleep(0.1)][:0]:
            if not alive[fd].take():
                del alive[fd]


class Watch(threading.Thread):
    """Looks at the memory of all processes of a profile five times a second."""
    def __init__(self, profile):
        super().__init__(daemon=True)
        self.profile, self.seen, self.over = profile, [], threading.Event()
        self.start()

    def run(self):
        while not self.over.wait(0.2):
            self.seen.append(self.profile.memory())

    def stop(self):
        self.over.set()
        self.join()
        return self.seen


if sys.platform == "darwin":
    LIB = ctypes.CDLL(None)

    class Timebase(ctypes.Structure):
        _fields_ = [("numer", ctypes.c_uint32), ("denom", ctypes.c_uint32)]

    BASE = Timebase()
    LIB.mach_timebase_info(ctypes.byref(BASE))

    def usage(pid):
        """`rusage_info_v4` of the system: 16 bytes, then numbers. 0 and 1 are its processor time, 10 and 11 that of what it started
        and saw end, and 7 the footprint: what the process costs, with what a busy Mac squeezed or moved to the disk."""
        got = (ctypes.c_uint64 * 64)()
        return got[2:] if LIB.proc_pid_rusage(pid, 4, ctypes.byref(got)) == 0 else None

    def memory(pid):
        got = usage(pid)
        return got[7] / 1024 ** 2 if got else 0

    def spent(pid):
        got = usage(pid)
        return (got[0] + got[1] + got[10] + got[11]) * BASE.numer / BASE.denom / 1e9 if got else 0
else:
    def memory(pid):
        """Its own memory, and its share of what it has together with others."""
        try:
            with open(f"/proc/{pid}/smaps_rollup") as f:
                return int(re.search(r"^Pss: +(\d+)", f.read(), re.M)[1]) / 1024
        except (OSError, TypeError):
            return 0

    def spent(pid):
        try:
            with open(f"/proc/{pid}/stat") as f:
                return sum(int(x) for x in f.read().rpartition(")")[2].split()[11:15]) / os.sysconf("SC_CLK_TCK")
        except OSError:
            return 0


def told(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def computer():
    """What this ran on, in one line."""
    if sys.platform == "darwin":
        chip, model, memory = (told("sysctl", "-n", k) for k in ("machdep.cpu.brand_string", "hw.model", "hw.memsize"))
        return f"{chip} ({model}), {os.cpu_count()} cores, {int(memory) >> 30} GB, macOS {told('sw_vers', '-productVersion')}"
    with open("/proc/meminfo") as f:
        size = int(f.readline().split()[1]) >> 20
    return f"{os.uname().machine}, {os.cpu_count()} cores, {size} GB, Linux {os.uname().release}"
