# Plan

The coordinator owns this file. Workers read it before starting and never edit it: they message the
coordinator, who updates it so everyone sees one version.

## Goal

A harness people talk to, like Claude Code, jcode or Orca, on little memory. Work carries on when an account runs out.

**Changed by the owner on 2026-12-30:** the first app retold each step in plain sentences. He does not want that. The chat
comes first, with the agent's own words and its real commands, diffs and output.

**We are done when a person can:** type `vitals` in a folder and talk to an agent at once, let it plan and lead helpers that
wait for each other, save a prompt that runs by itself at set times, use skills and commands with `/`, move between many
chats, lose an account without losing the task, and change how it all looks from one Lua file.

**Not doing in the first release:** Windows, cloud or phone access, plugins, voice, a desktop app.

## Milestones

Each one has a gate. The next does not start until the gate passes on `main`.

| # | What | Who | Gate: proven by |
|---|---|---|---|
| M0 | Foundation: events, storage, daemon, runner, Claude Code engine, test engine | Coordinator | A real prompt answered through the daemon and seen live. Killing a runner leaves the daemon up. Idle memory measured |
| M1 | Four lanes in parallel, below | 3 workers and the coordinator | Each lane's own "done when", then all merged with every test passing |
| M2 | Insight and Lua settings | 1 worker | See lane E. Started before M1 closed, because it shares no folder with it |
| M3 | Whole-product test, independent review, first release | Coordinator and a fresh reviewer | A person's full path run on the real binary. No open serious findings |

**M0 passed on 2026-12-29.** Real Claude Code turn with a follow-up that remembered it. 12 outside tests pass:
crash isolation, restart, stop, failover, 20 agents on 8 slots. 12 idle agents: 4.2 MB. Program: 1.5 MB.

## Lanes

A lane may edit only the folders it owns. Everything between lanes is fixed in [CONTRACTS.md](CONTRACTS.md).

### A. Accounts and API engine
- **Owns:** `accounts/`, `engines/api*.blood`, `tools/files*`, `tools/shell*`
- **Achieves:** several accounts in a chosen order. When one is logged out or at its limit, the same task
  continues on the next. API-key accounts work without Claude Code, with file and shell tools
- **Done when:** a local fake server returns 401, then 429, then an answer, and one turn ends successfully
  on the third account with both switches shown as events. A test proves no key appears in arguments, events or errors
- **Fallback:** if streaming through `curl` is unreliable, use whole replies and show progress per step
- **Model:** Opus. It handles credentials

### B. Terminal app
The owner chose a terminal app as the main interface on 2026-12-29. There is no web page, and no JavaScript in this repository. An unfinished page was removed on 2026-12-30. It is in the history at commit `0cd0024`, folder `web/`.
- **Owns:** `tui/`
- **Achieves:** `vitals` opens a chat for this folder, with a message box, live answers, real tool calls with diffs and
  output, `/` commands, helpers inside their lead's chat, and a list that opens and closes
- **Done when:** a test drives the real program in a pseudo-terminal through start, follow, answer, stop and a daemon
  restart. Checked on real screens at 80x24 and large, with 0, 1, 12 and 50 agents, and without colour
- **Look, set by the owner:** pure black (#000000), no yellow or orange. Accents from his Ghostty theme, Karasu Night
- **Fuzzy finding, set by the owner:** as in his Neovim: Space is the leader, `Space f f` finds an agent
- **Model:** Opus. It is design judgement

### F. Automations and orchestration
- **Owns:** `daemon/`, `tools/team.blood`, `skills/`
- **Achieves:** a person says "every weekday at 9 check the open pull requests" and it happens. Helpers can wait for other
  helpers. A saved way of working as a team is a skill
- **Done when:** tests with a set clock cover missed times, overlaps and summer time, only the person can create an
  automation, and a real agent leads three helpers of which one waits for the others
- **Fallback:** if waiting helpers prove fragile, the lead starts them itself when it is woken

### C. Web reading and browser
- **Owns:** `tools/web*`, `tools/browser*`
- **Achieves:** fetch a page as clean text, pull out links and chosen parts, and use real Chrome for pages that need it
- **Done when:** tests pass on saved pages, a live page is read both ways, and private network addresses are refused
- **Fallback:** without Chrome, plain fetching still works and the agent is told why the browser is missing
- **Model:** Sonnet

### D. Agents working together
- **Owns:** `daemon/`, `core/`, `cli/`, `tools/team*`
- **Achieves:** an agent can start others, message them, wait for them, and give one its own Git worktree
- **Done when:** a real lead agent splits a task in two, both helpers finish, the lead reports, and the page
  shows who asked whom for what
- **Fallback:** if the tool connection to Claude Code fails, the same actions exist as `vitals` commands it can run
- **Who:** the coordinator, because it touches the core

### F. Skills and speed
- **Owns:** `skills/`, `tools/skills*`, `tools/search*`
- **Achieves:** agents load short instructions only when a task needs them, starting with web reading and scraping.
  File search uses Blood's own `bgrep`. Slow parts of a turn are measured, then removed
- **Done when:** a real agent picks the web skill by itself and scrapes a live page. Search speed is measured against `grep`
- **Fallback:** without `bgrep`, search uses `rg`, then `grep`
- **Who:** the coordinator

### E. Insight and settings (M2)
- **Owns:** `insight/`, `config/`
- **Achieves:** prompt check with a better version offered, suggestions learned from daily use, notifications, `vitals.lua`
- **Done when:** rules are tested on example prompts and event files. A broken Lua file shows its error and
  the defaults are used. Every suggestion names the evidence behind it and changes nothing until accepted
- **Fallback:** if Lua cannot do it, a JSON settings file with the same names
- **Model:** Sonnet

### G. Developer loop
Why: [DEVELOPER_LOOP.md](DEVELOPER_LOOP.md). Built in this order, each part useful alone.
- **Owns:** `daemon/save*`, `daemon/check*`, `daemon/review*`, plus small changes in `daemon/` and `core/`
- **Achieves:**
  1. **Proof:** a project names its check command. Vitals runs it when a turn that changed files ends. If it fails, the agent
     gets the output and continues, at most 3 times. The person sees `proved`, `not proved` or `no check`, never a bare "done"
  2. **Save points:** the project's files are saved before each turn, and one action restores them
  3. **Review:** one action starts a fresh agent that sees the request and the diff, not the conversation
  4. **Limits** (after the first release): a cap on tokens per agent. Already there: 25 turns without the person (`alone`), 3 times sent back
  5. **Learn** (after the first release): a correction made twice is offered as a line for the project's notes, added only when accepted
  6. **Plan first** (after the first release): an optional start where the agent proposes a plan and changes nothing until the person agrees
- **Done when:** a real agent breaks a test, is sent back by Vitals and fixes it. A restore returns every file exactly,
  including untracked ones, and leaves the person's own branch, index and stash untouched. A check that never passes stops after 3
- **Fallback:** no check command: say `no check` and offer to find one. Not a Git folder: no save points, and say so
  before the turn. Check hangs: stop it after its time limit and report `not proved`
- **Backup:** a restore first saves the current files, so a restore can itself be undone
- **Safety:** a check command is code. One found in a project runs only after the person accepts it once
- **Who:** the coordinator, because it touches the core

## If something goes wrong

| If | Then | Backup |
|---|---|---|
| Blood has a bug that blocks us | Work around it in one file, note it in LESSONS, report upstream only with the owner's yes | Compiler pinned to 0.0.26 |
| Many waiting agents need more threads than Blood allows | One loop that polls every runner | Measured in M0, before anything depends on it |
| The live stream is unreliable | The page asks every 2 seconds | Events are on disk, nothing is lost |
| Claude Code changes its output | Unknown lines are ignored, and the turn still ends with a clear message | Saved sample output is a test |
| The daemon crashes | It restarts, marks running turns `stopped`, and offers to continue | Event files are append only |
| An account cannot be tested here | Test against a fake server and say so in STATUS | Never described as working |
| The computer gets hot or low on memory | Heavy jobs wait in a queue, and no new worker starts | The coordinator carries on alone |
| A worker is stuck or off course | It asks after 2 failed attempts. The coordinator takes over from its branch | Every worker commits as it goes |
| A merge breaks `main` | Undo that merge, fix on the branch | A tag at every gate: `m0`, `m1`, ... |

## Staying in sync

1. A worker starts by reading AGENTS.md, LESSONS.md, this plan, CONTRACTS.md, and loading the
   `karpathy-guidelines` skill: state assumptions, simplest solution, touch only what you must, define the check first.
2. Its first message is a short plan: steps, the check for each, and its assumptions. It starts once the coordinator agrees.
3. Each worker has its own branch and worktree. It commits after every step that passes `blood check` and `blood test`.
4. A contract is wrong or missing something: stop, message the coordinator. Never change it alone.
5. A mistake that cost time goes to the coordinator at once, who adds it to LESSONS and tells the others.
6. Finished means the "done when" was run and its output is in the final message. Anything not tested is named.
