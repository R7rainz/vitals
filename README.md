# Vitals

A fast, memory-light harness for coding agents, written in [Blood](https://blood-lang.org).
Run many agents at once and always see, in plain words, what each one is doing and why.

> **Status: early.** Blood itself is pre-alpha. See [docs/STATUS.md](docs/STATUS.md) for what works today.

## What is different

| Common problem | What Vitals does |
|---|---|
| You cannot tell what a subagent is doing | Every action becomes one plain sentence with a reason, on one shared timeline |
| Idle sessions eat memory | An idle agent is a file on disk. It has no process |
| One crash takes everything down | Each agent turn runs in its own short-lived process |
| An account hits its limit mid-task | Accounts have an order, and work moves to the next healthy one |
| Hidden startup tokens | Agents start lean, and the overhead is shown |

## Read next

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how it fits together, and why
- [docs/PLAN.md](docs/PLAN.md): what is being built, by whom, and the fallbacks
- [docs/CONTRACTS.md](docs/CONTRACTS.md): events, runner protocol, HTTP API
- [AGENTS.md](AGENTS.md): rules for anyone (human or agent) changing this code
- [docs/LESSONS.md](docs/LESSONS.md): mistakes already made, so nobody repeats them
