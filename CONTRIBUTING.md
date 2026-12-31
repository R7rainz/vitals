# Contributing

You are welcome here, with a bug report, a better sentence in the guide, or a whole feature. Vitals is early, so for anything
larger than a fix, open an issue first. It saves you work on something that is about to change.

**Looking for a start?** Take a [good first issue](https://github.com/R7rainz/vitals/labels/good%20first%20issue) and say so there.
Trying Vitals on Linux, or in a terminal we do not have, and telling what you saw helps just as much.

## From nothing to a running copy

You need a Mac with Apple silicon or a Linux with Clang 16 or newer, `git`, `curl` and Python 3. No AI account.

```sh
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.26
git clone https://github.com/R7rainz/vitals && cd vitals
./build.sh && python3 tests/look.py
```

The last line shows the real app with made-up agents (it needs `tmux`). To start your build from any folder:
`mkdir -p ~/.local/bin && ln -s "$PWD/vitals" ~/.local/bin/vitals`. To use your own build beside an installed Vitals, give it a
home and a port of its own: `VITALS_HOME=/tmp/vitals-dev ./vitals --port 7900`.

New to Blood? So is everybody. `~/.blood/bin/blood guide` explains the language, and any file in `core/` is a fair example of it.

## Where things are

| Folder | What lives there |
|---|---|
| `tui/` | the app: everything you see |
| `daemon/` | the part that keeps running: agents, turns, undo, the local API |
| `engines/` | how a turn is run, with Claude Code or an API |
| `accounts/`, `automations/`, `skills/`, `tools/` | what their names say |
| `core/` | agents and their events on the disk |
| `docs/` | the guide, and [how it fits together](docs/ARCHITECTURE.md) |

## A pull request

`main` changes only through pull requests, and only when all tests pass on a Mac and on Linux. This holds for the maintainers too.

1. Fork the repository, or make a branch if you have write access.
2. Read [AGENTS.md](AGENTS.md) for the code rules and [docs/LESSONS.md](docs/LESSONS.md) for known traps. Both are short.
3. Keep it to one change. Add a test for new logic, and update `docs/STATUS.md` when something starts or stops working.
   When people who use Vitals will notice it, add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md), in their words.
   A new command, key or setting goes into `docs/GUIDE.md` too: `tests/site_test.py` names what is missing.
4. Run the checks. The first line lets your terminal find `blood`:

   ```sh
   export PATH="$HOME/.blood/bin:$PATH"
   blood check && blood test && ./build.sh
   python3 tests/daemon_test.py && python3 tests/tui_test.py && python3 tests/site_test.py
   ```

   The website is in `docs/site/web` and needs Node 22.12 or newer. Build and test it there with
   `npm ci --ignore-scripts && npm run check && npm run build && npm test`. It lands in `docs/site/public`.

5. Open the pull request. Say what changes for the person using Vitals, and what you did not test.

For people outside the project a maintainer starts the tests, because they run your code. A maintainer reviews and merges.

Code written with an AI agent is fine, much of Vitals is. You answer for it, so read it and run it before you send it.

What you send is under the [MIT licence](LICENSE) of the project, and stays yours.

Be kind: [how we treat each other](CODE_OF_CONDUCT.md). Found a security problem? [Write privately](SECURITY.md), please.
