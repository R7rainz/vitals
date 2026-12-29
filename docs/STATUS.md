# Status

What works, how it was checked, and what does not work yet. Update it with the change that alters it.

| Part | State | Checked by |
|---|---|---|
| Agents, history, restart recovery | works | `tests/daemon_test.py` |
| Claude Code login as an account | works, one account tried | `tests/real_claude.py`, 2026-12-29 |
| Moving to the next account | works with test accounts | `tests/daemon_test.py`. Not yet seen with a real expired login |
| API key accounts | not built | |
| Web page | placeholder | |
| Agents starting other agents | not built | |
| Web reading, browser | not built | |
| Prompt check, suggestions, notifications, Lua | not built | |
