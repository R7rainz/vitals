# Contracts

What the parts agree on. Only the coordinator changes this file.

## Event kinds

Fields are in `core/event.blood`. What each kind does to an agent is in `core/agent.blood`.

| Kind | Meaning | Uses |
|---|---|---|
| `user` | a person or another agent sent a prompt | `text`, `why` = who sent it |
| `status` | the turn moved on | `text` |
| `delta` | piece of an answer. Shown live, never saved | `text` |
| `say` | the full answer text | `text` |
| `think` | reasoning the model chose to show | `text` |
| `tool` | a step starts | `text` = plain sentence, `why`, `tool`, `detail` = input, `call` = id of this step, empty if the engine has none |
| `result` | the step ended | `tool`, `call`, `ok`, `detail` = output, cut to 4,000 characters |
| `usage` | tokens and cost | token fields, `account`, `model` |
| `limit` | how full an account is | `account`, `text`, `detail` = `{"used":0.34,"resets":<unix seconds>}` |
| `account` | an account failed and the next one takes over | `account` = the failed one, `detail` = `{"reason":"login\|limit\|error","until":<unix seconds>}` |
| `session` | the engine's conversation id. Empty `detail` means start a new conversation next time | `detail`, `account` |
| `message` | one agent wrote to another | `text`, `why` = the other agent |
| `need` | a question for the person | `text` |
| `copy` | the agent got its own Git worktree | `text` = branch, `detail` = folder |
| `changed` | files changed during the turn, or by an undo. Comes just before the end of the turn | `text` = how many, `detail` = one `A`, `M` or `D`, a tab and a path per line, `call` = the two save points. Its `seq` is what an undo asks for. `ok` = false when the files could not be listed. `why` = `cut_off` when it was found after a crash and may hold the person's own edits |
| `check` | the project's check ran on the changes. While it fails, the work is sent back up to 3 times | `ok`, `text`, `detail` = the end of its output |
| `error` | the turn failed | `text` = what happened and what to do |
| `stopped` | stopped on purpose, or cut off because Vitals or the computer stopped | `text`, `why` = `cut_off` when nobody asked for it |
| `done` | the turn ended | `text` |

## Runner

`vitals runner` reads one line with a JSON object on stdin, then prints one event per line on stdout and exits.
Keep stdin open while it runs: when it closes, the runner ends its engine and itself.
Status 0 means it printed `done` or `error` itself. Anything else, and the daemon records an `error`.

| Field | Meaning |
|---|---|
| `agent`, `dir`, `prompt` | who, where, what |
| `accounts` | healthy account ids, best first |
| `session`, `session_account` | conversation to continue, and the account it belongs to |
| `handoff` | what happened so far. Used when the turn cannot continue `session` |
| `model`, `effort` | what the person picked, empty means the account's default. When an API-key account does not know the pick, it uses its own `model` |
| `home`, `port` | data folder and daemon port |
| `check` | when set, only this command is run, and one `check` event is printed instead of `done` |

## An engine

One function in `engines/`: `fn run_<name>(turn: Turn, account: Account) -> Ending`. It emits events as it goes.
`Ending` is `.Done`, `.Failed(message)` or `.AccountDown { reason, until }`. Only the last one makes the runner try
the next account.

## A tool

Types are in `tools/tool.blood`. A group of tools is two functions in its own file:

- `pub fn <group>_tools() -> Vec<Tool>` lists them
- `pub fn run_<group>(name: str, input: str, dir: str) -> Option<ToolOutput>` runs one, or returns `.None`
  when the name is not in this group

Groups: `files` and `shell` (lane A), `web` and `browser` (lane C), `team` (lane D), `settings` (lane E:
`show_settings` and `change_setting`, which only a turn the person started may use, and no helper can). The coordinator joins them in
`tools/all.blood`, which the API engine and the MCP server both use. `input` is the raw JSON object as text. Tool names are `snake_case` verbs, such as `read_file`.
A tool never fails outright: it returns `ToolOutput.bad` with a sentence the model can act on.
New tools also get a plain sentence in `engines/describe.blood`: send the coordinator the wording.

## A skill

A folder with a `SKILL.md`: a header with `description` (what it does and when to use it), then instructions. This is
Claude's own format, so skills work in both. The folder's name is the skill's name. Skills are read from the project's
`.claude/skills`, then `<home>/skills`, and are loaded with the tool `use_skill`. Built-in ones are in `skills/built_in.blood`.

## HTTP API

On `127.0.0.1` only. Every `/api` call needs `Authorization: Bearer <key>`.
Before a client sends the key it asks `GET /hello/<random>`: only a daemon with the same key and port can give the answer of
`proof_of` in `core/home.blood`. Another program may have taken the port.
Calls with a foreign `Host` or `Origin` are refused. Errors are `{"error":"plain sentence"}`.

| Call | Body | Answer |
|---|---|---|
| `GET /api/state` | | `{"agents":[Agent],"slots":n}` |
| `GET /api/agents/{id}/events?after=N` | | `[Event]`, newest 2,000 at most |
| `GET /api/stream` | | live stream. `event: event` carries an Event, `event: agent` the updated Agent, `event: gone` the id of a deleted agent, `event: show` the id of an agent to go to at once, `event: config` the settings after a change made through the API |
| `GET /api/agents/{id}/events?before=N&limit=M` | | the newest M events numbered below N, oldest first |
| `GET /api/search?q=WORDS` | | `[Event]` from all agents that contain every word, newest first, 200 at most. `agent` and `seq` say where. Looks at `text` and `why` of `user`, `say`, `tool`, `message`, `need` and `error` |
| `POST /api/agents` | `{name,dir,prompt,parent?,model?,effort?,own_copy?}` | Agent |
| `POST /api/agents/{id}/prompt` | `{text,from?}` | Agent |
| `POST /api/agents/{id}/need` | `{text}` | Agent. The agent asks the person a question |
| `POST /api/agents/{id}/stop` | | Agent. Its helpers stop too |
| `POST /api/agents/{id}/undo` | `{seq, sure}`, the `seq` of a `changed` event | Agent. 428 when the change may hold the person's own edits: show the text, ask, and send `sure: true`. Ends in `done`, or in `error`. Refuses, with nothing touched, when one of those files changed again since. A `note` names the folder in `<home>/undone` with every file it removed or changed, kept for 30 days. 409 while anyone works in that folder |
| `POST /api/agents/{id}/continue` | | Agent. 409 when it was not cut off |
| `POST /api/continue` | | State. Every agent that was cut off goes on |
| `POST /api/agents/{id}/review` | | the new reviewer, a helper of this agent. Its findings go back to this agent, which then continues |
| `GET /api/agents/{id}/check` | | `{command,suggestion,project}` for the agent's project. `project` is its main folder, also for an agent in its own copy. The suggestion is never run unless the person sends it back |
| `POST /api/agents/{id}/check` | `{command}`, empty removes it | the same |
| `POST /api/agents/{id}/show` | | `{"apps":n}`, how many open apps were told to go to this agent. `vitals show <agent>` calls it when a notification is clicked, and opens an app when `n` is 0 |
| `DELETE /api/agents/{id}` | | `{}`, or `{"kept":folder}` when its own copy still holds something that exists nowhere else |
| `GET /api/accounts` | | `[{id,kind,label,enabled,state,used,resets}]` in priority order |
| `POST /api/accounts` | `{id,kind,label,api?,base_url?,model?,config_dir?,secret?,enabled?}`. An existing id is updated and its health cleared | same list |
| `POST /api/accounts/order` | `["id",...]` | same list |
| `DELETE /api/accounts/{id}` | | same list |
| `POST /api/check-prompt` | `{text}` | `{"score":0-100,"findings":[{"issue","fix"}],"better":"..."}` |
| `GET /api/insights` | | `[{"id","text","evidence","change"}]` |
| `POST /api/insights/{id}` | `{"accept":true}`, or `false` to never see it again | the same list without it |
| `GET /api/config` | | `{slots,model,effort,awake,notify:{need,failed,done,helpers},theme:{...},keys:{...},error?}`, read from `vitals.lua`. `keys` holds only the keys the person moved, and an empty colour is the app's own |
| `POST /api/config` | `{line}`, one line of `vitals.lua` | the settings. The line is appended only if the file still loads, else 422 with the reason |

A secret is only ever sent in, never returned.

`Agent.proof` is `proved`, `not_proved`, `no_check`, `unknown` when the changes could not be listed, or empty when the last turn changed no files. Show it instead of
a bare "done". Undo and checks need a Git project. Files Git ignores are not saved. Everything that changed in the
folder during a turn counts as that turn's, so agents that edit side by side should each have their own copy.

## Settings

`<home>/vitals.lua` is run in Blood's sandbox and only fills a table named `vitals`, one assignment per setting:
`vitals.slots = 8`, `vitals.theme.accent = "#0a7"`. A missing file means the defaults. A broken one means the defaults
plus `error` in `GET /api/config`, which the page shows.

The full list, with what each one does and its default, is `config/catalog.blood`. It is what `show_settings` shows.

- `vitals.slots`, `vitals.model`, `vitals.effort`, `vitals.awake`, `vitals.notify.{need,failed,done,helpers}`.
- `vitals.theme.<name>` for `accent background text strong soft line live bad need hit`: `#rgb`, `#rrggbb` or
  `rgb(r, g, b)`. Empty is the app's own colour.
- `vitals.keys.<action>`: one printable ASCII character, `tab` or `space`. Empty is the default. Enter, Esc, the
  arrows, `j`, `k` and `1` to `9` stay with the app, and two actions on one screen cannot share a key.

A suggestion's `change` is one such line. Accepting it adds that line to the end of the file, after checking that the
file still loads. So a person can read, edit or delete everything Vitals ever learned.
