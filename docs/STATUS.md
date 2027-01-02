# Status

What works, how it was checked, and what does not work yet. Update it with the change that alters it.

| Part | State | Checked by |
|---|---|---|
| Agents and their history | works, also on a full disk: what fitted is kept, nothing is counted twice, and what cannot be saved is not started | `core/hub_tests.blood`, `tests/daemon_test.py`, once by hand on a full 6 MB disk |
| Going on after a crash or shutdown | works for a killed Vitals and a normal shutdown. The power was never really cut | `tests/daemon_test.py`, `tests/real_claude.py cut`: a real agent finished the rest without repeating the first step |
| Claude Code login as an account | works, one account tried | `tests/real_claude.py`, 2026-12-29 |
| Moving to the next account | works with test accounts | `tests/daemon_test.py`. Not yet seen with a real expired login |
| Account list, order and health | works | unit tests, `tests/daemon_test.py` |
| Several Claude Code logins | adding, switching with the whole conversation, waiting until one is free, going on by itself. Not yet seen with two real logins | `accounts/*_tests.blood`, `tests/daemon_test.py` with stand-in logins |
| Whose login a chat uses, by its address | at the foot of the list, in the last row while the list is closed, in `/account` and `/usage`. A login in another terminal is noticed. Tried with stand-ins, and the answers of the real `claude auth status` (2.1.358) with a made-up login. Not yet seen with two real logins | `daemon/address_tests.blood`, `tests/daemon_test.py` |
| Login from inside the app | the link and the code line show in the chat, and waiting work goes on. No real login was made with it yet | unit tests, `tests/daemon_test.py` |
| Usage page and numbers under the list | limits, tokens, money and the computer, `/usage`, `vitals usage`, `/widgets`. API keys show tokens without a price | unit tests, `tests/daemon_test.py` |
| Going on with a chat from jcode or Claude Code | works. jcode: a real Haiku went on in a made-up long chat, knew the last answer and found what was said long before. Claude Code: the real program went on in the same conversation with a made-up model, which got all of it, also while the chat was open and at work in Claude Code itself. Copies of real chats, the largest with 251 MB, came over whole, with the originals unchanged. It starts in `ask`, so what an old text asks for cannot happen without a yes. Known gaps: a message in Claude Code that is wholly a `<task-notification>` is left out without a word, a chat file that is a link is not listed, a command that was run with `!` in Claude Code and what it printed do not come along, only the answer to it. A chat that was deleted here, taken over again and then brought back is there twice. The last line of a journal of jcode that a crash cut off before its line end is lost without a word. Not proven: orders hidden in an old chat with other models than Haiku, and memory on Linux | `elsewhere/*_tests.blood`, `tui/chats_tests.blood`, `tests/daemon_test.py` |
| Commands without the app | `continue`, `resume`, `run`, `list`, `stop`, `usage`, `update`, `restart` | unit tests, `tests/daemon_test.py`, tried by hand |
| All agents on one screen | works | `tui/agents_tests.blood`, `tests/tui_test.py` |
| Lean start | an agent's first request is 8,831 tokens on Opus 5.6, tools included. A plain Claude Code with many connectors: 42,472 on Haiku 5.5 | measured by hand, one run each, 2026-12-30 |
| Small and quick at rest | text on the screen after 18 ms, 7 MB with one window and 17 MB with five. jcode 1.12.0: 92 ms, 37 and 82 MB. Claude Code 2.1.358: 440 ms, 50 and 249 MB. While an agent with a Claude login answers, Claude Code runs underneath and its memory comes on top. That is not measured yet | by hand on a busy Mac (load 13), the middle of three runs, 2026-12-30, nothing sent to a model |
| Stop ends everything the turn started | works | `tests/daemon_test.py`, and a real Claude Code command |
| API key accounts | work against a fake server, both API styles, with file, shell and team tools | `tests/api_test.py`. Never tried with a real key or a real provider |
| Your MCP servers | work with stand-ins, as a program and at an address. No login in the browser, no `sse` or `ws`, no `headersHelper`, no servers of plugins, and pictures only with Claude Code. A real Haiku found and used the tools of a made-up one by itself after an ordinary request. The person's own servers were only counted, never called | `tests/servers_test.py`, `servers/*_tests.blood` |
| Files named with `@` | works. A short process of its own searches for each word: 0.06 s in 100,000 files, and the app stays at 3 MB (on a Mac). An agent with an API key gets only the name | `tui/named_files_tests.blood`, `tests/own_commands_test.py`. That Claude Code reads the file with the message was seen with the real program and a made-up model |
| Commands of your own with `!` | works, also beside a working agent. No aliases, and nothing that asks for keys | `daemon/own_commands_tests.blood`, `tests/own_commands_test.py` |
| `/compact` | works with stand-ins, for a Claude login and for a key. The real Claude Code was tried with a made-up model: the old conversation stayed the same file, and the next turn went on from the summary. Nobody has judged a real summary yet | `engines/shorten_tests.blood`, `daemon/shorten_tests.blood`, `tests/own_commands_test.py`, `tests/api_test.py` |
| Terminal app | works on a Mac: list, timeline, side by side, fuzzy find, search, undo, review, check, accounts | `tests/tui_test.py` drives the real program |
| One yes for every step of a kind in `ask` | works with stand-ins, for a Claude login and for a key: the same command, files in the project, one tool of a server. Nobody has worked with it for an hour yet | `daemon/kinds_tests.blood`, `core/agent_tests.blood`, `tests/yes_test.py` |
| Ask: a yes or no before each change and command | the real Claude Code with a scripted model asks about each of them, also in a trusted project. Nothing that the project's Claude settings name runs there, at a no or at a yes: tried with hooks, a login helper, a library, another shell and more. Our side of it was tried with a stand-in for Claude Code. Tried once by us, with Haiku on small tasks: about 4 questions for each, a yes let one step go, and after a no it did what was asked instead | `tests/real_trust.py`, `tools/all_tests.blood`, `tests/daemon_test.py`, `tests/api_test.py`, `tests/tui_test.py` |
| Auto and plan, and a yes that carries the plan out | the tools are really gone: tried with the real Claude Code and a scripted model, also in a trusted project that allows more. Tried once by us, with Haiku: it only read, showed a useful plan and carried it out after the yes. No real refusal in auto was seen yet | `tools/all_tests.blood`, `tests/daemon_test.py` with a stand-in for Claude Code, `tests/tui_test.py` |
| Settings changed by asking an agent | works, only in a turn the person started | `tests/daemon_test.py`, `tests/real_claude.py settings` |
| Installer, `/update`, `vitals update` and `vitals restart` | work with a made-up release. 0.1.0 is the first real one, so nobody has updated from one real release to the next yet | `tests/install_test.py`, `tests/update_test.py`, `tests/daemon_test.py` |
| Linux, on ARM and on Intel or AMD | the daemon, accounts, tools and installer pass the same tests as on a Mac. Nobody has used it by hand. It needs a system with glibc 2.34 or newer, such as Ubuntu 22.04 or Debian 12. Nothing keeps the computer awake there, and battery and heat stay unknown. Notifications go through `notify-send` and were never seen on a real desktop | GitHub, for every change |
| Agents starting other agents | works | `tests/real_claude.py team`: a real lead, two helpers, one report |
| Helpers inside the chat of their lead | works, tried with a real lead and three helpers on a Mac | `tui/team_tests.blood`, `tests/tui_test.py` |
| How far a helper is, by its own list of tasks | in the rows of the helpers, such as "2 of 5". Tried with the real Claude Code and a stand-in for our server: Sonnet kept its list up to date in long work, unasked. Haiku made none in 9 tries | `core/progress_tests.blood`, `core/store_tests.blood`, `tui/team_tests.blood` |
| Helpers in panes of the terminal | tried in Rex with a real lead and two helpers. tmux has only had its commands tried, WezTerm, Kitty and Zellij nothing yet | `panes/panes_tests.blood`, `tests/tui_test.py` with a pretend `rex` and `tmux` |
| Helpers that wait for other helpers | works with the test engine. Not yet tried with a real lead | `core/hub_tests.blood`, `tests/daemon_test.py` |
| Automations and reminders | work with the test engine, only while Vitals is running. Not yet seen over a real night with a sleeping Mac | `automations/*_tests.blood` with a set clock, `tests/daemon_test.py` |
| Skills run by name with `/name` | works | `skills/skill_tests.blood`, `tests/daemon_test.py` |
| An agent in its own Git copy | works with the test engine | `tests/daemon_test.py` |
| Work proved by the project's own check, sent back up to 3 times | works | `tests/daemon_test.py`, and `tests/real_claude.py proof`: a real agent broke a rule, was sent back and fixed it |
| Undo of any turn, and of an undo | works in Git projects. Not for files Git ignores. Refuses when a file was changed again since. With several agents at work it leaves out what surely is another agent's, and asks first about what two of them may have changed: a file one edited while the other ran a command, and anything while an agent was deleted. A command counts when it starts in this project, in another copy of it, or in a folder around or inside it, and from elsewhere when it names this project's folder. Not noticed: a command from elsewhere that gets here without that name, such as through a script, a variable or a link, and the command that runs before an automation. What the person edits during a turn, or what a program writes that an agent left running after its own turn, counts as the turn's, or as that of another agent that ran a command meanwhile. Survives a clean-up of the project's Git, except for a committed file whose commit is thrown away and cleaned up within one turn. The copies it makes are private and go after 30 days | `daemon/save_tests.blood`, `daemon/whose_tests.blood`, `tests/daemon_test.py`, `tests/real_claude.py proof` |
| Review by a fresh agent | works | `tests/daemon_test.py`, `tests/real_claude.py review` |
| Web reading, browser | works. Small models may still skip a row when they filter by eye | unit tests, `tests/real_claude.py skill`: right in 3 of 4 runs with rows, the 4th skipped one of 8 |
| Prompt check, suggestions, Lua settings | works | unit tests, `tests/daemon_test.py` |
| Giving way: agents run at a lower priority, and none ever waits because the computer is busy. One line says when memory runs out | works for Claude Code and for API keys | `daemon/memory_tests.blood`, `tests/api_test.py`, `tests/daemon_test.py` |
| Keeping the Mac awake while an agent works | works with the lid open. A closed lid still puts it to sleep | `tests/daemon_test.py` |
| Mac notifications | from the agent a person started, and for a helper's question in its lead's name. macOS asks once whether to allow them. A click opens the chat in one window and brings that to the front, but nobody has tried it with a real banner yet | unit tests, `tests/daemon_test.py` |

## Next, in this order

1. **No message may get lost.** One sent while an agent waits for a login, followed by Stop, is never read (R4 in the last review).
2. **The team beside the chat**, and the faults found by trying hard situations.
3. **Real runs:** the same task with Vitals and with Claude Code, `/team` with a real lead, two real logins, an API key with a real
   provider, a night of automations.
4. **Memory and processor use** while agents work, with 0, 12 and 50 agents, on a quiet computer.
5. **A last independent attack** on the merged version, then the whole product by hand.

`main` takes only pull requests whose tests passed on a Mac and on both kinds of Linux.

Known limits for now:

- A command that detaches itself completely survives Stop (finding 17).
- A command that an agent starts in the very moment you stop it can go on running. The same goes for commands of a Vitals that is killed
  during a stop. In 112 stops with the real Claude Code nothing was left over, in 140 with a stand-in at least 2 commands were.
- A trusted project whose Claude settings have an `apiKeyHelper` pays with that key, while the app still names the login.
- Without the search tool `bgrep` beside the program, `@` also lists files that Git ignores. Enter does nothing while its list says `looking`.
- The question for `/trust` and `/servers` show a password that stands as a plain word of its own after an option, such as `--password hunter`, because it
  could be the program that runs. A plain short word in a variable is shown too when nothing in its name says that it is a secret.
- A `.claude.json` that is a link is not read. A login in another terminal is then seen only in `/account`, and one made while Vitals was closed or
  during a turn can still get the limit of the one before.
- With a `.claude.json` of 20 MB Vitals takes 100 MB of memory once it has read it.
- Several windows with the list of accounts open, and a Claude Code that is slow and answers differently each time: they keep each other asking.
