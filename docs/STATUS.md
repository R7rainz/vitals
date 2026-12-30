# Status

What works, how it was checked, and what does not work yet. Update it with the change that alters it.

| Part | State | Checked by |
|---|---|---|
| Agents and their history | works, also on a full disk: what fitted is kept and nothing is counted twice | `core/hub_tests.blood`, `tests/daemon_test.py`, once by hand on a full 6 MB disk |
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
| Undo of any turn, and of an undo | works in Git projects. Not for files Git ignores. Refuses when a file was changed again since. Survives a clean-up of the project's Git, except for a committed file whose commit is thrown away and cleaned up within one turn. The copies it makes are private and go after 30 days | `daemon/save_tests.blood`, `tests/daemon_test.py`, `tests/real_claude.py proof` |
| Review by a fresh agent | works | `tests/daemon_test.py`, `tests/real_claude.py review` |
| Web reading, browser | works. Small models may still skip a row when they filter by eye | unit tests, `tests/real_claude.py skill`: right in 3 of 4 runs with rows, the 4th skipped one of 8 |
| Prompt check, suggestions, Lua settings | works | unit tests, `tests/daemon_test.py` |
| Mac notifications | sent. Nobody has yet confirmed seeing the banner | unit tests |

## Next, in this order

Written at the end of 2026-12-29. Numbers like R5 are from `tests/review/REPORT.md` on the review branch.

1. **Finish the pull request from `terminal-app-and-settings`:** the terminal app, settings by asking an agent, the installer, the
   contribution rules and the test workflow. Before it can be opened: run `blood test` on it, merge the app branch and get
   `tests/tui_test.py` to pass (13 of 14 there, and the fix for the last one has not been run), and see the workflow pass on GitHub. It has never run. Then require it for `main`.
2. **A full disk while a turn ends:** the last event cannot be saved, so the agent shows as working until the next prompt or restart.
3. **Stop is slow** when Git hangs: up to a minute (R16).
4. **In the app:** undo, review and check are built on the app branch. Then split view, and memory and CPU with 0, 12 and 50 agents.
5. A second attack on the undo changes, the whole product on a quiet computer, a licence, then the first release.

Known limit for now: a command that detaches itself completely survives Stop (finding 17).
