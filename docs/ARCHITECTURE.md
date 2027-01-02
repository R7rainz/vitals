# Architecture

## The idea in one paragraph

A small daemon owns the state. The terminal app is its client. Each agent turn runs in a separate short-lived
process, the **runner**, which prints one JSON event per line. The daemon appends every event to a
file and forwards it to open apps. Events are the only source of truth: the chat, statistics,
notifications and habit suggestions are all read from them.

```mermaid
flowchart LR
  UI[Terminal app] -->|HTTP| D[Daemon]
  CLI[vitals command] -->|HTTP| D
  D -->|live events| UI
  D -->|spawns per turn| R1[Runner: agent 1]
  D -->|spawns per turn| R2[Runner: agent 2]
  R1 -->|event lines| D
  R2 -->|event lines| D
  R1 --> E1[Engine: Claude Code]
  R2 --> E2[Engine: API over curl]
  E1 -->|harness tools over MCP| D
  D --> F[(events on disk)]
```

## Decisions, and the reason for each

| # | Decision | Reason |
|---|---|---|
| 1 | One runner process per agent turn | A Blood runtime trap ends the whole process. Isolation keeps one bad turn from killing the rest, and an idle agent uses no memory |
| 2 | Append-only JSON lines, one file per agent | Survives a crash, easy to read by eye, no database to migrate |
| 3 | All HTTPS goes through the system `curl` | Blood's TLS is unaudited and its authors say not to use it in production. Tokens must not travel over it |
| 4 | Secrets go to `curl` on stdin, never as arguments | Arguments are visible to every process on the machine |
| 5 | Subscription accounts run the user's own unmodified Claude Code, one config folder each | Vitals never reads, copies or sends a login token |
| 6 | Claude Code starts lean (no user plugins, connectors or skills) | Measured on 2026-12-29: 180,896 input tokens by default, 23,461 lean, same one-word answer |
| 7 | The daemon listens on 127.0.0.1 only and needs a token | It can run commands on this machine |
| 8 | Appearance and behaviour are set in `vitals.lua` | Blood ships a sandboxed Lua, so a config file cannot touch the system |
| 9 | The text of an answer is kept as the agent wrote it, and only drawn in another way | A new width, theme or look applies to old chats too, and copying gives back the original |
| 10 | Agents find the tools of the person's MCP servers through three of ours, and one small process of ours (`vitals keep`) for each running server is the only one that reads its passwords | Handing three servers with 20 tools each to Claude Code made each turn start 1.3 s later (0.5 to 1.8 s) with twice the text, and one that never answers held it up for 30 s. Measured on 2026-12-31 with stand-ins |

## From an answer to the screen

```mermaid
flowchart LR
  E[Event `say`: Markdown] --> M[markdown.blood: parts]
  M --> T[table.blood: columns or records]
  M --> C[code.blood: words of the language]
  T --> L[Lines with inks]
  C --> L
  M --> L
  L --> K[kept.blood: rows in sight]
  K --> P[panes.blood: margin, thin lines, selection]
  P --> S[Terminal]
```

Up to `Lines` everything is pure: text and width in, lines out. That is why a test can say how an answer looks. An ink says what a piece is, and
`look.blood` alone knows its colour. How each part looks and why is in [LOOK.md](LOOK.md#answers).

What others do, looked at in December 2026, and what we took from it:

| Where | What they do | Here |
|---|---|---|
| jcode (its code) | bold names, lines between columns and under the names, a frame for code | the same without lines between columns: they take room, and get in the way of copying |
| [Codex](https://www.vincentschmalbach.com/codex-cli-responsive-terminal-tables/), Claude Code | a grid while it fits, else each row on its own | the same, and the first cell is the title of the row |
| [Designing smarter data tables](https://uxdesign.cc/designing-smarter-data-tables-8cb15b5371a8) | numbers right, names over their data, lines across only where they help | taken over |
| [Command Line Interface Guidelines](https://clig.dev/) | long cells may break for people, scripts need something else | `vitals show` and the events stay plain |

## Event

One flat record. Empty fields are left out. Defined in `core/event.blood`, and that file is the contract.

| Field | Meaning |
|---|---|
| `seq` | position in this agent's file, starting at 1 |
| `ts` | Unix time in milliseconds |
| `agent` | agent id |
| `kind` | see below |
| `text` | the words of the person or the agent. For a tool call a short sentence, for search and notifications only |
| `why` | reason, when the agent gave one |
| `tool`, `detail` | real tool name and its input or output. This is what the chat shows |
| `call` | ties a `result` to its `tool` |
| `at` | on a `tool` that changes a file or runs a command: the top folder of the project where it does that, empty for its own folder, `?` when nobody can tell |
| `ok` | `false` when the step failed |
| `account`, `model` | who answered |
| `tokens_in`, `tokens_out`, `tokens_cached`, `cost_micros` | usage. One micro is a millionth of a dollar |
| `size`, `window` | how many tokens the conversation has now, and how many its model takes. 0 when nobody said |
| `mode` | on what the person wrote: the mode they saw then. Its turn never allows more |

The kinds, the runner protocol and the HTTP API are in [CONTRACTS.md](CONTRACTS.md).

## Agent states

```mermaid
stateDiagram-v2
  [*] --> idle
  idle --> working: prompt
  working --> idle: done
  working --> needs_you: question
  needs_you --> working: answer
  working --> failed: error, no account left
  working --> stopped: user stops it, or it was cut off
  failed --> working: prompt
  stopped --> working: prompt
```

## Account failover

Accounts have a priority. For each turn the first healthy account in priority order is used.
An account is unhealthy while it is logged out, or until its limit resets. On such a failure the
runner reports `account`, the daemon marks it, and the turn continues on the next one. If the failed
turn had already run tools, the next account is told what was done, so work is not repeated.

## Folders

| Folder | Job |
|---|---|
| `core/` | event type, storage, agent state. No network |
| `accounts/` | account list, order and health |
| `engines/` | turn a prompt into events. One file per backend |
| `tools/` | what an agent can do: files, shell, web, browser, other agents |
| `servers/` | the person's MCP servers: reads their lists, speaks with a server and keeps it running for the agents. Never writes the lists |
| `daemon/` | HTTP API, live stream, process supervision, save points and undo, the project's check, reviews |
| `insight/` | statistics, prompt check, habit suggestions |
| `tui/` | the terminal app, the main interface |
| `panes/` | which terminal the app runs in, and the words that open a pane there. Draws nothing |
| `elsewhere/` | reads the chats of other programs, one file per program, and makes a chat of ours out of one. Never writes to theirs |
| `skills/` | instructions an agent loads when a task needs them |
| `cli/` | command line entry points |
| `config/` | reads `vitals.lua` |
| `updates/` | the changelog as versions, the question to GitHub for a newer one, and installing it |

Dependencies point one way: `cli` and `daemon` may use everything, `engines` and `tools` may use
`core` and `accounts`, and `core` uses nothing of ours.

## The helpers of the open chat

`tui/team.blood` decides who is in it, who is in the light and what the keys do, `tui/helpers.blood` draws the rows. What a helper does and how far
it is comes from its record. What it said at the end comes from its timeline, one of the `columns` that `/split` uses too, with the lead's as the
first. Each one is loaded once, only for a helper that has a row, and then follows the live stream. `tui/pulse.blood` turns the newest steps of an
agent (`Agent.beats`) into the heartbeat and knows nothing of the screen. `core/phase.blood` keeps what a turn is at between two saved events.

## Panes

A pane of the terminal runs the whole app, `vitals resume <id>`, with the same data folder. While it runs it holds the lock of
`panes/<id>` in there, whose content says which pane it is and which app opened it. That is how an app knows what is open, also after a
crash of either side, and why an agent never has two. Nobody closes a pane from outside: the app in it ends, and the terminal takes it away.
Only the app opens panes. There is no tool and no HTTP call for it, so an agent cannot.

## Save points

Before and after each turn `daemon/save.blood` saves the files of the project in a Git store of our own, in the agent's folder. The person's
repository is only read. What the two differ in is the change of the turn, and an undo (`daemon/undo.blood`) touches nothing else.

To start Git costs more than to look at a thousand files. So `daemon/settled.blood` first compares names, permissions, sizes, inodes and times
with the last full save, and the rules, `HEAD`, index and object folders of the project's Git with those at its start. When all is the same, the
last save point still holds and no program starts. In doubt it is a full save: for anything changed less than two seconds before that save, for
links, other repositories inside, folders nobody can read, borrowed object stores, more than 30,000 files, and the first turn after Vitals starts.
A new case that cannot be told from outside belongs on that list.

## When Vitals or the computer dies

1. Every event is flushed to the disk before anyone sees it. The end of a turn, a prompt and other landmarks are pushed
   through the drive's own cache as well.
2. `agent.json` is saved at landmarks only. At the start, events after it are folded in from `events.jsonl`.
3. The runner holds its stdin open. When the daemon dies it closes, and the runner ends its engine and itself, so a
   continued agent never works beside its old self.
4. The start of the running turn is kept in `saves/turn`. At the next start, what that turn had changed goes on record,
   so it can be undone.
5. The agent is `stopped` with `cut_off: true`. `continue` sends it the request, its steps and the messages it had not
   read. The person decides when, because going on costs tokens and may repeat a half-finished step.
6. A deleted chat is its whole folder under `deleted/<when>-<id>`. Deleting and bringing back are one rename each, so it is always whole
   in one of the two places. Nothing reads that folder but `/deleted`.
