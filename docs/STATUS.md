# Status

What works, how it was checked, and what does not work yet. Update it with the change that alters it.

| Part | State | Checked by |
|---|---|---|
| Agents and their history | works | `tests/daemon_test.py` |
| Going on after a crash or shutdown | works for a killed Vitals and a normal shutdown. The power was never really cut | `tests/daemon_test.py`, `tests/real_claude.py cut`: a real agent finished the rest without repeating the first step |
| Claude Code login as an account | works, one account tried | `tests/real_claude.py`, 2026-12-29 |
| Moving to the next account | works with test accounts | `tests/daemon_test.py`. Not yet seen with a real expired login |
| Account list, order and health | works | unit tests, `tests/daemon_test.py` |
| Stop ends everything the turn started | works | `tests/daemon_test.py`, and a real Claude Code command |
| API key accounts | work against a fake server, both API styles, with file, shell and team tools | `tests/api_test.py`. Never tried with a real key or a real provider |
| Web page | paused, not served | |
| Agents starting other agents | works | `tests/real_claude.py team`: a real lead, two helpers, one report |
| An agent in its own Git copy | works with the test engine | `tests/daemon_test.py` |
| Work proved by the project's own check, sent back up to 3 times | works | `tests/daemon_test.py`, and `tests/real_claude.py proof`: a real agent broke a rule, was sent back and fixed it |
| Undo of any turn, and of an undo | works in Git projects. Not for files Git ignores. Refuses when a file was changed again since | `tests/daemon_test.py`, `tests/real_claude.py proof` |
| Review by a fresh agent | works with the test engine | `tests/daemon_test.py` |
| Web reading, browser | works. Small models may still skip a row when they filter by eye | unit tests, `tests/real_claude.py skill`: right in 3 of 4 runs with rows, the 4th skipped one of 8 |
| Prompt check, suggestions, Lua settings | works | unit tests, `tests/daemon_test.py` |
| Mac notifications | sent. Nobody has yet confirmed seeing the banner | unit tests |
