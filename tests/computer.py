"""Stands in for the programs that tell how busy the computer is, so that a test decides it and not the machine it runs on."""
import os, subprocess, sys

BUSY, CALM = 99, 0

os.environ["VITALS_NOTIFY"] = "off"  # no test may show the person a notification


def pretend(folder, load=CALM, seconds=0):
    """Returns the PATH for `vitals serve`. Call it again to change what the computer says. A look takes `seconds`. A busy one is also hot and
    short of memory."""
    free, hot = (3, 2) if load == BUSY else (80, 0)
    bin = f"{folder}/system"
    os.makedirs(bin, exist_ok=True)
    says = {
        "sysctl": ("*vm.loadavg*", f"4\n{free}\n{{ {load}.00 1.00 1.00 }}"),
        "notifyutil": ("*thermalpressurelevel*", f"com.apple.system.thermalpressurelevel {hot}"),
    } if sys.platform == "darwin" else {
        "getconf": ("_NPROCESSORS_ONLN", "4"),
        "cat": ("/proc/loadavg*", f"{load}.00 1.00 1.00 1/100 4711\nMemTotal: 100 kB\nMemAvailable: {free} kB"),
    }
    for name, (asked, answer) in says.items():
        real = next(p for p in (f"/bin/{name}", f"/usr/bin/{name}", f"/usr/sbin/{name}") if os.path.exists(p))
        with open(f"{bin}/{name}.new", "w") as f:
            f.write(f"#!/bin/sh\ncase \"$*\" in {asked})\n/bin/sleep {seconds}\n/bin/cat <<'END'\n{answer}\nEND\nexit;; esac\nexec {real} \"$@\"\n")
        os.chmod(f"{bin}/{name}.new", 0o755)
        # A Mac checks a new program before it runs for the first time, for up to 0.5 s. Vitals would wait for that, as for no real one.
        subprocess.run([f"{bin}/{name}.new", "nothing"], capture_output=True)
        os.replace(f"{bin}/{name}.new", f"{bin}/{name}")
    return f"{bin}:{os.environ['PATH']}"
