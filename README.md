# Vitals

A fast, memory-light harness for coding agents, written in [Blood](https://blood-lang.org).
Talk to an agent in your terminal, let it lead a team of others, and keep many chats going at once on little memory.

> **Status: early.** Blood itself is pre-alpha. See [docs/STATUS.md](docs/STATUS.md) for what works today.

## What is different

| Common problem | What Vitals does |
|---|---|
| You cannot see into a subagent | Every helper is a chat of its own. Open it, read its real commands, diffs and output, and talk to it |
| Idle sessions eat memory | An idle agent is a file on disk. It has no process |
| One crash takes everything down | Each agent turn runs in its own short-lived process |
| Work is lost when the computer dies | Every step is on disk when it happens. A cut-off agent goes on from where it was |
| An account hits its limit mid-task | Accounts have an order, and work moves to the next healthy one |
| Hidden startup tokens | Agents start lean, and tokens are counted for each one |
| The laptop falls asleep in the middle of the work | A Mac stays awake while an agent works, and only then. `vitals.awake = false` turns it off |
| "Done" is only the agent's word | Vitals runs your project's own check and sends failed work back, up to 3 times |
| A bad attempt is hard to clean up | Any turn can be undone, without touching your branch or staged files (Git projects) |

## Start

On a Mac with Apple silicon, one command installs or updates it, without root:

```sh
curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh
vitals
```

This needs a published release: `./release.sh` builds its two files. From source you need a Mac or Linux, Blood 0.0.26,
`git` and `curl`: run `./build.sh && ./vitals`. Either way, log in to Claude Code or add an API key.

Press `n` to start a chat with an agent. `vitals help` lists the other commands. Colours, keys and notifications are yours to
change: tell an agent what you want, or edit `~/.vitals/vitals.lua`.

## Read next

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how it fits together, and why
- [docs/PLAN.md](docs/PLAN.md): what is being built, by whom, and the fallbacks
- [docs/DEVELOPER_LOOP.md](docs/DEVELOPER_LOOP.md): how good developers work with agents, and what Vitals does for each step
- [docs/CONTRACTS.md](docs/CONTRACTS.md): events, runner protocol, HTTP API
- [CONTRIBUTING.md](CONTRIBUTING.md): how to send a change
- [AGENTS.md](AGENTS.md): rules for anyone (human or agent) changing this code
- [docs/LESSONS.md](docs/LESSONS.md): mistakes already made, so nobody repeats them
