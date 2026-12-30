# Contributing

Bug reports, ideas and pull requests are welcome. Vitals is early, so for anything larger than a fix, open an issue
first: it saves you work on something that is about to change.

## Pull requests

`main` only changes through pull requests. This holds for everyone, the maintainers too.

1. Fork the repository, or make a branch if you have write access.
2. Read [AGENTS.md](AGENTS.md) for the code rules and [docs/LESSONS.md](docs/LESSONS.md) for known traps. Both are short.
3. Keep it to one change. Add a test for new logic, and update `docs/STATUS.md` when something starts or stops working.
   A new command, key or setting goes into `docs/GUIDE.md` too: `tests/site_test.py` names what is missing.
4. Run the checks:

   ```sh
   blood check && blood test && ./build.sh
   python3 tests/daemon_test.py && python3 tests/tui_test.py && python3 tests/site_test.py
   ```

5. Open the pull request. Say what changes for the person using Vitals, and what you did not test.

Tests run on every pull request. For people outside the project a maintainer starts them, because they run your code.
A maintainer reviews and merges.

Code written with an AI agent is fine. You answer for it, so read it and run it before you send it.

## Security problems

Do not open an issue. Use **Security > Report a vulnerability** on the repository page, which only the maintainers can read.
