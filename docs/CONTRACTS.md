# Contracts

What the parts agree on. Change it together with every part it touches, and tell whoever builds on it.

## Event kinds

Fields are in `core/event.blood`. What each kind does to an agent is in `core/agent.blood`.

| Kind | Meaning | Uses |
|---|---|---|
| `user` | a prompt starts a turn | `text`, `account` = only when an agent goes on that waited for an account: the one it goes on with. `why` = who sent it: `you`, an agent's id, `helpers`, `automation:<id>` or `reminder:<id>`. In the part of a chat that came from another program also `another` (another agent), `through` (through another program, most likely the person) and `unsure` (nobody can tell). Only `you` is certainly the person. `text` is always what was written. `detail` = what only the agent reads beside it: what Vitals did at once at a yes, and what the person ran with `!`. `call` = only when it waited as a `message` before: its number in the line. `tool` = `later:<seq>` when it sends what the person had put off: the number of that `later` event |
| `status` | the turn moved on | `text` |
| `delta` | piece of an answer. Shown live, never saved | `text` |
| `phase` | what the turn is at until the next event. Shown live, never saved, about two for each request to a model | `why` = `prepares` (the turn has its place, and Vitals copies or saves the project before the engine starts. It counts only while the agent is `queued`, and `doing` becomes its `detail`), `starts` (Vitals gives the turn to an engine now. `mode` = the most it may do, see "When a mode counts" below), `asks` (sent, no word yet), `thinks`, `writes`, `calls` (writes what a tool shall do), `retries`, `shortens`, `alive` (the engine said something, and nothing changed) or `quiet` (it said nothing, and its process is there). One of the last two comes every 5 s. `detail` = the words for `prepares`, the tool for `calls`, `{"why":"silent\|busy\|limit\|trouble","wait":<ms>,"number":2,"most":10}` for `retries`. `core/phase.blood` adds what other events prove: `starts`, `writes`, `runs`, `checks`, `ends` |
| `say` | the full answer text | `text`. `ok` = false when it broke off because its turn had to end for a message of the person |
| `think` | reasoning the model chose to show | `text` |
| `tool` | a step starts | `text` = plain sentence, `why`, `tool`, `detail` = input, `call` = id of this step, empty if the engine has none, `at` = where it works, see "Where an agent works" |
| `result` | the step ended | `tool`, `call`, `ok`, `detail` = output, cut to 4,000 characters, `why` = `refused` when Claude Code did not let it through |
| `usage` | tokens and cost of this turn alone. One that was stopped before its end has none | token fields, `account`, `model`, `detail` = `paid` when an API key is charged. `size` and `window`, see "How full a conversation is" |
| `limit` | how full an account is | `account`, `text`, `detail` = `{"used":0.34,"resets":<unix seconds>,"windows":[Window]}`. See "Accounts" |
| `account` | an account failed | `account` = the failed one, `text` = one line for the chat, such as `Goes on with the login work-2, because the login main is used up until 15:40`, `detail` = `{"reason":"login\|limit\|error","until":<unix seconds>,"window":"","model":""}` |
| `paused` | no account can go on with this turn, so it waits | `text` = `Waits for main, free again at 15:40`, `detail` = when it goes on in Unix milliseconds. `why` = `connection` and no `detail` when it waits for the connection instead |
| `session` | the engine's conversation id. Empty `detail` means start a new conversation next time | `detail`, `account` |
| `message` | someone wrote to an agent that cannot read it yet | `text` begins with `Will read this after the current turn: ` or, while it asks the person something, `Will read this after your answer: `. `why` and `detail` as for `user` |
| `read` | its agent read such a message in the middle of the turn, so no `user` follows for it. From the runner only `call` counts | `text`, `why`, `detail` and `mode` as in the `message`, but without its first words. From the runner: `call` = the number of the note, and `ok` = false when it was wanted at once and the engine cannot do that |
| `mixed` | the turn of the person that begins is also told what other agents wrote before it, or goes on with work that they had a say in | `text` |
| `need` | a question for the person. Its `seq` is the number of the question | `text`. `why` = `accounts` when only a working account settles it, `plan` when it is a plan to carry out, `step` when the turn that runs waits for it before its next step. `detail`: what a yes would do, for Vitals itself |
| `answer` | the person answered a question with `why` = `step`. The turn goes on, so this is no `user` | `call` = the number of the question, `ok` = whether it was a yes, `text` = what they wrote. `detail` = the `Given` when it was a yes to every step of that kind |
| `by_yes` | a step went on without a question, because of such a yes | `call` = the id of the step, empty when its tool does not know it, `tool`, `detail` = the number of the yes |
| `yes_ends` | such a yes holds no longer | `call` = its number, empty for all of them, `why` = `you` when the person took it back, `text` |
| `note` | something the person should know. Changes nothing, but for the two of `/compact`: `why` = `will_shorten` and `shortened` | `text` |
| `setup` | the person changed its name, model, effort or mode, or the mode of its lead. Counts from the next turn on | `text` = what changed, `why` = `you`, empty when it came from its lead, `detail` = `{"name","model","effort","mode"}` as they are now. Without `mode` it is `auto` |
| `waits` | a helper starts only when others have finished | `text` = `Waits for Plan and Tests`, `detail` = its task, `call` = their ids with spaces between, `mode` = the one of the turn that asked for it. A `user` event follows when it starts |
| `wake` | its next reminder changed | `text` = what it is, `detail` = Unix milliseconds, empty when none is left |
| `later` | the person put a message off until a limit starts over, or took it back. It says nothing about the turn | `text` = all that is put off in this chat now, empty when it was taken back, `mode` = the one they saw, `call` = the number of the `later` event it replaces, 0 for none, `detail` = the messages that waited for the turn to end and that it puts off, as `["text"]`: they wait for that no more |
| `closed` | the chat left every list, with all it has | `why` = `you` or the lead that did it, `text` |
| `opened` | it is back in the lists, because somebody opened it or has something for it, which then follows. A `user` or a `message` event alone opens it too | `why` = `you`, or who has something for it |
| `attended` | the person wrote to one it works for, so its turns without them (`Agent.unattended`) count from 0 again. It is written only when that count has reached `vitals.alone`. Nobody sees it | `detail` = when they wrote that, in Unix milliseconds (`Agent.word_at`) |
| `copy` | the agent got its own Git worktree | `text` = branch, `detail` = folder |
| `changed` | files changed during the turn, or by an undo. Comes just before the end of the turn | `text` = how many, `detail` = one `A`, `M` or `D`, a tab and a path per line, `call` = the two save points. Its `seq` is what an undo asks for. `ok` = false when the files could not be listed. What surely is another agent's work in the same folder is left out: a new file that still is as that one wrote it, and everything this one did not name when it ran no command. `why` = `shared` when some of it may still be another agent's, `cut_off` when it was found after a crash and may hold the person's own edits |
| `ran` | a command that the person ran with `!` has ended. The agent reads it once, in the `detail` of the next `user` or `message` event that they write. Of one that still runs then it reads what was printed so far, and again only when there is more | `text` = the command, `detail` = its output, start and end, `ok`, `why` = how it ended, empty for a good end, `call` = its number. While it runs, `why` = `going` and `detail` = the last of its output so far: shown live, never saved |
| `check` | the project's check ran on the changes. While it fails, the work is sent back up to 3 times | `ok`, `text`, `detail` = the end of its output |
| `error` | the turn failed. A question asked before that stays open | `text` = what happened and what to do |
| `stopped` | stopped on purpose, or cut off because Vitals or the computer stopped | `text`, `why` = `cut_off` when nobody asked for it, `next` when it only made room for the person's next message, because the engine could not read that in this turn. What other agents sent stays then and gets its turn after that. After any other stop it starts no turn and goes along with the next prompt, except for a reminder, which is dropped. `call` = the command in the background that ended with it. `detail` = `unchecked` when the project's check has still to run for what it changed, here and in `done` |
| `done` | the turn ended | `text`, `why` = `answered` when commands of the agent still run in the background: its engine stays and takes the next message, and the agent stays `working` with `answered` set. `why` = `shortened` when it was `/compact` and a summary took the place of the conversation: `text` has the tokens before and after, `call` and `account` name the conversation that counts from then on, empty for a new one, and `Agent.shortened` is true. A `note` with that `why` says that Claude Code did it by itself. `why` = `over` when the last of them ended and nothing followed, or was ended |
| `held` | from the runner only, never saved: its engine has answered and does no further step, see "After an answer" below | `detail` = the commands that outlived Claude Code, `[{"pid","start"}]` |
| `back` | from the runner only, never saved: the engine has not read a message it had got, and never will | `call` = the number of the note |
| `behind` | the commands that the agent runs in the background changed | `call` = how many, `text` = the newest, `detail` = when that began, in Unix milliseconds, `why` = how one ended, when the engine says that before it goes on |
| `woke` | such a command ended after the answer, and the agent goes on by itself. No new turn, and an open question stays open | `text` = what ended, `mode` = the one it goes on with, only when that is in a new process |

## Runner

`vitals runner` reads one line with a JSON object on stdin, then prints one event per line on stdout and exits.
Keep stdin open while it runs: when it closes, the runner ends its engine and itself.

After that line it takes notes, one `{"id","text","yours"}` per line, at any time. They are what somebody writes to this agent meanwhile. One that follows an
answer, while a command still runs behind that, is a request of its own and has a `turn` like the first line, for an account that takes over. The engine reads
each between two steps, or before the turn ends, and the runner says so with a `read` event. A note that comes too late is not read and no error:
the daemon keeps the message in the line until `read`, and otherwise starts a turn with it. So a message that starts with `Will read this after the
current turn: ` may be read earlier. The daemon passes on (`may_join` in `daemon/queue.blood`):

- what the person writes, in their order, as long as mode, model and effort are those of the turn. Not a text that starts with `/`, which can be a
  command, not a yes that Vitals acted on, and nothing that they wrote after a message that has to wait. What they ran with `!` comes along
- what another agent writes, when its `Event.mode` allows no less than the turn. The agent is told that this is not from the person

Between the end of a turn and the `user` event of the message that waited for it lie some milliseconds. When Vitals is killed there, the chat is at rest
and nothing would ever read that message. So `Agent.unread` counts what waits, and the next start offers to go on with it, as after any other cut
(`mark_cut_off`). Too high a count only costs a look into the history.

Nothing is passed on while the agent asks the person something. Reminders and the results of helpers still wait for the end of the turn. A Stop ends
Claude Code politely, so what it said that it read is in its conversation. After an `error` right behind a `read` the next turn is told of the message
again, because an engine that was killed may have forgotten it. An undo takes back the whole turn, with what was read in it.

**When a mode counts.** Every turn of an engine, and every repair after a failed check, begins in `take_mode` (`daemon/work.blood`) with the `phase`
`starts`. It is recorded under the same lock as the `setup` event of a switch, and sets `Agent.turn_mode` to the stricter one of the mode of the chat and
that of the event. So a switch is either before it and counts, also when the project was being saved, or after it. Then the turn keeps its mode until its
answer, `Agent.runs_in` says so (`auto, then plan`), and a `note` says that Stop ends it. Another one names the helpers below that still work as
before, and after `/trust off` every chat of the project whose turn still has its Claude settings. A turn that an agent begins by itself begins with `woke` in
the same way. From the answer on the new mode counts: in a chat that only reads by now neither the project's check nor a repair runs, and the next turn
that may run commands makes up for the check (`unchecked`). In `ask` the check runs, as in every turn there, and a repair asks.

**After an answer, nothing goes on in a process that may do more than the chat shows.** The person can choose `plan` or `ask`, or trust the project no
longer, while a command still runs behind the answer. A process rests from its answer until `begin_turn` gives it the next turn. Once the switch is
saved, `hold_rested` in `daemon/behind.blood` has each resting process that may do more by now looked at, and the request gets its answer only when none
of them can do a step with the rights it had. `settle` does that, also while the project is saved or its check runs:

- The daemon sends the runner the note `{"id":0,"text":"","hold":true}`. Claude Code goes on by itself the moment its command ends, and nothing can
  hold it back (a hook cannot, see docs/LESSONS.md). So its runner ends it and its tool servers at once with SIGKILL, and lets the commands run on. Those
  lead groups of their own and write into files. Our own engine only stops going on.
- The runner confirms with a `held` event once the process is gone. `detail` = the commands that run on, as `[{"pid","start"}]`, because without their
  parent nothing else finds them. The daemon keeps that event to itself.
- No `held` within 10 seconds, or the process had just gone on by itself: the daemon ends it and its commands, and the chat says so.
- When a command has ended, or had ended before Claude Code could say so, the runner says it in its place, without the exit code, which nobody knows any
  more. `go_on_anew` then lets a new process go on with what the chat may do now. Commands that still run end with that, and the chat says so.
- Work that failed the check is not sent back while a process rests that is held, or that began with another mode, model, effort, trust or login than
  counts now (`is_outdated`). That would need a new process, which would end the command.
- It stays held when the person goes back to `auto`, so their next message begins a new process and ends the command all the same.

When the settings of a trusted project change without anybody's answer, nobody is waiting for that: the daemon looks at the trust again when the process
goes on, and a step that quick may still start.

A change of model or effort ends nothing. A message of anybody else, also a reminder or the results of helpers, waits until the command has ended.

What the person writes (`yours`) is read as soon as the engine can, and never costs the work that runs:

- While the model thinks or writes, nothing is cut off. The message is read when that reply ends, before the next request.
- A command that runs moves to the background by the message alone, once it has run for about 3 seconds. The agent hears that it goes on, reads
  the message, and gets the result later. Claude Code does this itself when it is sent the `control_request` `background_tasks`, which is Ctrl+B in
  its own window. For our own engine see `engines/api_behind.blood`. There, calls of the same reply that had not started do not run, and say so,
  and the commands in the background go on while another tool works or waits for a yes.
- `person_text` in `engines/note.blood` puts words around it: do what the message asks, then go on with the work, unless it says otherwise. An agent
  that has `start_helper` in this turn is first told to give separate work of more than one step to a helper at once.
- Ctrl+C while it waits sends `{"id","now":true}`. Then the engine also cuts off what the model thinks or writes (`interrupt` for Claude Code). The
  turn goes on, so there is no `stopped`. An engine that cannot do it says so with `read` and `ok` = false. Then the turn ends with `stopped` and
  `why` = `next`, and the next one gets the message in the same words. It is also how a message goes on that may not join the turn at all.
- A tool of ours that only waits asks `GET /api/agents/{id}/waits` about once a second (`person_waits` in `tools/local_api.blood`). On
  `{"person":true}` it returns early, says how to get the rest, and leaves what it waited for running.
- What helpers, other agents and reminders send does none of this.
- An open question to the person stays open, and nothing is cut off while a step waits for their yes. The message is read after that. So with a
  message waiting, Ctrl+C at such a question never stops the turn, however often. An answer, or `vitals stop`, does.
- A Claude Code that prints nothing at all for 2 seconds after `interrupt` hangs, and is ended for the message. So is one that has not begun
  5 seconds after Ctrl+C. The real one (2.1.358) begins within 0.6 seconds, also with a conversation of 20 MB, and takes an `interrupt` within
  0.2. With 20 busy programs beside it that was 2.2 and 0.1.
- The turn after one that was ended is told what ended with it (`lost_text` in `daemon/put_aside.blood`). When that turn had done and said
  nothing, nobody knows whether its request was read. Then the next turn is told all of it again before the new message, and so on until one
  does something: said twice is better than lost. The same goes for a turn that was cut off.
- An `interrupt` that left in the same milliseconds in which Claude Code began a step with a question drops that step. The question then
  stays until the turn ends, and a yes runs nothing.

Claude Code gets the prompt and the notes as `--input-format stream-json`. With `--replay-user-messages` it sends each back when it has read it.
While it runs, `<home>/running/<agent>.json` lists every process it has started, each with its start time. After a killed runner,
a failure or a killed Vitals, `daemon/leftovers.blood` ends those before anything else starts in that folder.
Status 0 means it printed `done`, `error` or `paused` itself. `paused` has no text: the daemon knows what the agent waits for. Anything else, and the daemon records an `error`.

| Field | Meaning |
|---|---|
| `agent`, `dir`, `prompt` | who, where, what |
| `accounts` | healthy account ids, best first |
| `session`, `session_account` | conversation to continue, and the account it belongs to |
| `origin`, `origin_at` | the chat of another program that this one goes on with, and the last line of it that came along |
| `role` | extra instructions of its kind, empty for none |
| `before` | the agent's events numbered below this happened before the prompt. The runner reads them when an account has to be told what happened |
| `model`, `effort` | what the person picked, empty means the account's default. When an API-key account does not know the pick, it uses its own `model` |
| `mode` | `auto`, `plan` or `ask`, see [Modes](#modes) |
| `home`, `port` | data folder and daemon port |
| `check`, `check_seconds` | when set, only this command is run, for so long at most, and one `check` event is printed instead of `done` |

## An engine

One function in `engines/`: `fn run_<name>(turn: Turn, account: Account) -> Ending`. It emits events as it goes.
`Ending` is `.Done`, `.Failed(message)`, `.Offline` or `.AccountDown { reason, until, window }`. Only the last one makes the runner try
the next account.

## A tool

Types are in `tools/tool.blood`. A group of tools is two functions in its own file:

- `pub fn <group>_tools() -> Vec<Tool>` lists them
- `pub fn run_<group>(name: str, input: str, dir: str) -> Option<ToolOutput>` runs one, or returns `.None`
  when the name is not in this group

Groups: `files` and `shell` (lane A), `web` and `browser` (lane C), `team` (lane D, helpers get neither `start_helper` nor
`stop_helper`, and no word of them in their instructions), `settings` (lane E:
`change_setting`, which lists them all without a name. Only a turn the person started may change one, and no helper can),
`automations` (`save_automation` under the same rule, which also lists and deletes, and `remind_me` for everyone), `progress` (`show_progress`, only for helpers,
see [How far a helper is](#how-far-a-helper-is)), `look_back` (searches the own history, only for a chat that began in another program or whose conversation was shortened, see `can_look_back`), `servers` (see
[The person's MCP servers](#the-persons-mcp-servers)). They are joined in
`tools/all.blood`, which the API engine and the MCP server both use. `input` is the raw JSON object as text. Tool names are `snake_case` verbs, such as `read_file`.
A tool never fails outright: it returns `ToolOutput.bad` with a sentence the model can act on.
New tools also get a plain sentence in `engines/describe.blood`. Every description is sent with every request, so keep it as
short as it can be and still be used right.

## A skill

A folder with a `SKILL.md`: a header with `description` (what it does and when to use it), then instructions. This is
Claude's own format, so skills work in both. The folder's name is the skill's name. Skills are read from `.claude/skills` and
`.agents/skills` of the project and of the person's own folder, and from `<home>/skills`. Old commands count too:
`.claude/commands/NAME.md` in both. Each name comes once. The person's own counts first, then the built-in one
(`skills/built_in.blood`), then the project's, because what a cloned project brings must not pass for either. When a prompt uses
one of the project's, a `note` in the chat says so. In a project every file of a skill must really lie in it: one that links to
somewhere else is left out. The person's own folders may hold links. Agents load them with the tool
`use_skill`. Its text goes along with every request, so it leaves out old commands and `team`, `plan`, `automate` and `remind`,
which are for people to type.

A prompt that starts with `/skill-name` runs that skill, with the rest as its input. The daemon puts the skill's text in when the
turn starts, for every engine. A skill that has `$ARGUMENTS` in its text gets the input there. The history keeps what was typed. An unknown `/word` stays plain text.

## Kinds of agents

A kind is a named way to work: which model, how much effort, which extra instructions. Helpers and chats can be started as one.

`vitals.agents.tester = { about = "runs and repairs tests", model = "claude-sonnet-5-6", effort = "medium", prompt = "..." }`

| Part | Meaning |
|---|---|
| `about` | what it is for, one line of 80 characters at most. A lead chooses by it, and it goes along with every request. The only part a new kind must have |
| `model`, `effort` | as in `vitals.model` and `vitals.effort`. Empty: those of the lead, or else the usual ones |
| `prompt` | added to the agent's instructions, 4,000 characters at most |
| `own_copy` | true: always in its own Git copy |

- A name is a small letter, then small letters, digits or `_`, 24 at most. There are 20 kinds at most.
- Built in: `quick` for lookups and mechanical work (`claude-haiku-5-5`, `low`) and `reviewer` for checking finished work
  (`claude-opus-5-6`, `xhigh`). A part that is not given keeps its built-in value. `vitals.agents.quick = false` switches one off,
  and `= {}` puts it back.
- As a setting, a part is `agents.NAME.PART`, such as `agents.reviewer.effort`. A whole kind is `agents.NAME`, with `false`, with
  nothing, or with the parts to change as JSON, such as `{"about":"runs the tests","effort":"low"}`. `line_for` in `config/catalog.blood` writes the line for `POST /api/config`, also for a kind that does not exist yet.
- `model` and `effort` are read when an agent starts and are then its own, so a change counts for new agents. `prompt` is read
  at each turn.
- What the caller asks for, such as `model` in `POST /api/agents`, wins over the kind.
- When an account does not have the model of a kind, its usual one is used, and a `note` says so. It is never a failure. A model
  that the caller names is checked as always.
- `POST /api/agents/{id}/review` starts a `reviewer`. When that kind is off, the reviewer gets the model of the agent it reviews.

## How full a conversation is

`Event.size` is how many tokens a conversation has now, `Event.window` how many its model takes. `Agent.size` and `Agent.window` keep the newest.

- **`size` is that of the newest request with its answer, never the sum of a turn.** A turn asks many times and sends everything each time, so `tokens_in`
  says nothing about how full it is. It comes on `usage`, on the `phase` `asks` before the next request of a Claude Code turn, and on the `done` or
  `note` with `why` = `shortened`, where it is the size of the short one. The `usage` of a `/compact` has none: its summary may still be refused.
- **`window` is only ever what somebody said:** Claude Code in the totals of the model that answered, a service in its list of models, which is asked for
  once per chat and model (`engines/window.blood`). 0 is unknown, and then the app shows the tokens without a share. Another model makes it unknown again.
- `Turn.counted` and `Turn.window` carry to the next runner what is known, so it does not ask again.

## Shortening a conversation

`/compact` is a turn of its own with `Turn.shortens`. `daemon/shorten.blood` decides when, `engines/shorten.blood` how. It has no `user` event, so
no reader of the history takes it for a message, and no message is passed to it.

- **What the turn before it left is as it was.** Each end of a `/compact` has `detail` = `shortened`, and `sort_mail`, `left_open` and `resume_prompt`
  skip it: a request that was put aside goes on with the next message, and work that was over stays over. No turn is ended for a waiting
  `/compact`. A message of the person can end one with Ctrl+C, with `why` = `next` as in any turn.
- **The agent keeps the whole conversation until the `done` with the name of the short one is saved.** That is one event, so a stop or a crash never comes
  between "it was shortened" and "this one counts now", and nothing is ever written over the whole one. Claude Code gets `/compact` with
  `--fork-session`, so it works on a copy under a new id. With a key the summary is a file of its own, `api-<account>-<kind>-2.jsonl` and so on, and the turn after that
  removes the one before.
- **Only a whole summary counts, and `summary_in` says for both ways what that is.** We ask for a fixed first and last line and take what has both. So no
  answer, apology, error text or half summary passes, in any language. Claude Code takes whatever the model says and calls it `success`, so we read the
  summary from its `user` line after the `compact_boundary`.
- **`/compact` gets no settings of the project,** also when the person trusts it: a command or skill `compact` in there would run in its place, with all
  tools. The request to the model is the same without them, because the rules of the project are in the conversation.
- **One that waits is gone when Vitals ends.** `Agent.will_shorten` remembers it from its `note` with `why` = `will_shorten`, and the next start says so.
- Its own word that all went well is not enough: Claude Code says `success` also when it did nothing.
- The request for the summary has the same tools and instructions as every turn, so the provider still has most of it in its cache. No tool runs.
- What it used is in the `usage` event. Claude Code has the tokens only in its totals for the whole conversation, so those from before are taken off. When nobody says what that was, there is no such event, and the text says that it is not known.
- With a key, a conversation too long to be summed up is let go. The agent then goes on from the record of the chat, as when an account takes over.

## Modes

`core/mode.blood` has the words. `Agent.mode` is `auto`, `plan` or `ask`, and an unknown one may change nothing.

- Only the person changes it: with `POST /api/agents/{id}`, as `vitals.mode` for new chats, or with a yes to a plan. No tool sends a
  mode, a helper with one is refused, and so is the setting when `by` names an agent. This keeps agents to their tools. It is no wall
  against one with a shell, which can read the key.
- A helper starts in the mode of its lead, and a change goes on to all helpers below. One that comes back from the deleted chats missed such
  a change, so it gets the stricter one of its own mode and that of its lead, and so do those below it.
- It is read when a turn starts and stays until its answer. Failed work is sent back in the stricter one of it and the mode of the chat by then, see
  "When a mode counts" above.
- **A turn never allows more than the person saw when they wrote its prompt.** The app sends that mode along, because a change of it may never have
  arrived. It is `Event.mode` of their `user` and `message`, and the turn gets the stricter one of it and `Agent.mode`: `plan`, then `ask`, then
  `auto`. It does not change the chat. `Agent.turn_mode` is what came out for the last turn. While that runs, a new helper gets no more either, and
  work that waited for an account goes on in it.
- **What an agent writes carries the mode of the turn that wrote it**, by the same rule and in the same field, also on the `waits` of a helper that
  starts later. An answer that brings along what others wrote meanwhile gets the strictest of all. The results of helpers and a reminder carry
  none: they wake a chat in the mode it has then.
- In `plan` only the tools in `READS` in `tools/all.blood` are offered, and only those run. A new tool is not in it until somebody adds it.
  Claude Code runs with `--permission-mode plan` and without its shell and editors. Our tools say `readOnlyHint` there, or it would refuse them.
- In `ask` a step waits inside its own turn. `needs_you` with `asks_step` true means that, and `Agent.is_running` covers it. `is_asking` is a
  question whose answer starts the next turn. Our own tools ask in `tools/ask.blood`. Claude Code runs with `--permission-mode manual` and calls our
  `allow_step`. The project's own Claude settings never count there, also in a trusted project (`settings_count` in `engines/claude_run.blood`): what
  they name could run beside the step or after a no. `ASK_ALWAYS` as its `--settings` is a second wall against that. One question at a time,
  `Agent.takes` decides. No answer, an error or a stop counts as a no.
- **A yes is for what the question shows, and for nothing else.** `step_question` in `daemon/step.blood` names all that a step does, and every field of
  its input that it does not know. Each command starts in the project, because the question cannot know where an earlier `cd` went.
- **A yes for a kind (`all`) is decided in the daemon alone.** `kind_of` in `daemon/kinds.blood` says which kind a step has, and whatever it is not sure
  of has none and is asked about. The question keeps the kind in its `detail`, and the answer takes it from there, never from the request. The kinds: the
  same text of a command, a change of a file whose real path is in the project without a part that begins with a dot, one tool of one server.
  Files have no kind when the project itself stands below such a folder (only `<home>/worktrees` is free), in `~/Library`, or in the Claude Code folder of an account,
  nor when a link leads into it from a name with a dot in the person's own folder or from right inside `~/.config` (looked up anew for each step), nor does anything called `CLAUDE.md`, `CLAUDE.local.md` or `AGENTS.md`. `warning` says what an earlier yes lets happen together with this one.
  `Agent.given` has those that hold, `Agent.works_for_person` says when they count. A change of mode, closing the chat and deleting it empty it. `Given.seal` is what
  else has to be the same: the folder of a command, trust in the project, and the form and words of the server's tool.
- What the mode asks of the agent goes with the prompt, not with the instructions: those must stay the same for the provider's cache. One change
  of mode still costs that cache: into or out of `ask` in a trusted project, because the notes then come from the other side.

## Models and efforts

One check (`accounts/models.blood`) for every way in: starting or changing an agent, helpers, automations and `vitals.lua`.

- Efforts: `low`, `medium`, `high`, `xhigh`, `max`, or empty for the usual one.
- A word that is an effort is never a model: "xhigh is an effort, not a model".
- With a Claude Code account, a model is one of its short names (`opus`, `sonnet`, `haiku`, `fable`, `best`, `opusplan`,
  `opus[1m]`, `sonnet[1m]`) or a name with `claude-` in it. With an API account any name without spaces is fine. An agent has no
  account of its own, so a model that fits one of the accounts is accepted.
- Empty and `default` are the usual model, and are kept as empty.
- A wrong one is refused with 400 and one sentence, and nothing changes. Otherwise the answer carries what is really set.
- In `vitals.lua` only what no account could use is an error, so removing an account does not break the file.

## Automations and reminders

An automation is a prompt that runs by itself. A reminder is one that an agent sets to wake its own chat once. Both are in
`<home>/automations.json`, in one list, and run only while Vitals is running.

When that file, `checks.json` or `spend.json` cannot be read at a start, it is moved to `<home>/damaged` and starts empty. The first
app that opens gets a `notice` about it. A damaged `accounts.json` stays where it is, and each turn asks to repair it.

| Field | Meaning |
|---|---|
| `id`, `name`, `prompt` | |
| `when` | `every 30m`, `every 2h`, `daily 09:00`, `weekdays 09:00`, `mon,thu 18:30`. Once, then removed: `in 20m`, `at 18:30`. When such a run was skipped, it stays in the list, switched off. In the computer's own time zone. `every` is at least 5 minutes and at most 7 days, `in` at least 1 minute |
| `only_if` | a shell command that runs first, without any AI, for 60 seconds at most. It takes none of the slots: two such commands run at once, the others wait. Switching the automation off or deleting it ends its command. Exit status 0 starts the agent and gives it the last 4,000 characters of the output. Anything else skips the run. Empty: always run |
| `agent` | empty: a fresh chat for each run. An id: that chat goes on, in its own folder |
| `dir`, `model`, `effort`, `own_copy` | for a fresh chat, as in `POST /api/agents` |
| `enabled` | |
| `by` | the agent that made it, empty for the person |
| `next`, `last` | Unix milliseconds of the next run and of the last start. 0: none |
| `set_at` | when somebody chose the time, in Unix milliseconds. 0: not known |
| `last_agent` | the chat of the last run |
| `going` | the last run still works, or waits for its helpers, a reminder or the person |
| `failures` | failed runs in a row. At 3 it switches itself off and notifies |
| `note` | the last thing to know about it, as a sentence: why a run was skipped, or why it is off. Show it |

- One run at a time. While the last one is `going`, the next is skipped, and `note` says so. When the chat it goes on in is busy
  with something else, or asks the person something, the run waits for that instead, and `note` says so. It then starts as soon as
  the chat is free.
- `next` moves on only when a run has started or was skipped. When Vitals is killed in between, the run comes once after the next
  start. It never comes twice.
- What was missed while Vitals was off or the computer slept gives one run afterwards.
- A daily time that a change of summer time leaves out runs as much later as the clock jumped. One that comes twice runs once.
- Runs wait for a free slot like any other turn. A run that was cut off does not go on by itself.
- When its chat is deleted, an automation switches itself off and a reminder is removed, also for when the chat comes back. Stopping an agent removes its reminders.
- An agent may ask for a change only in a turn the person started (`Agent.asked_by` is `you`), only while no other agent
  had a say in it (`Agent.mixed`), and never as a helper. Each time it
  saves, changes or deletes one, the person has to say yes first, because a web page could have talked it into that. The answer to
  the agent is then 202 with `{question}`. Only switching one off, with nothing else, needs no yes, and `note` says which chat did.
- The question shows the name, the time, the place, the command and the prompt in full, with the old text where it changes: one row
  each, and only a text of several lines in a block with `> ` before each. An app has to show it as it is, without Markdown, and
  to indent a row that goes on, so that no text can look like another part. The
  wish is only in that question: nothing is saved before the yes, and a no leaves no trace. See "Answering a question".
- This protects the tools of Vitals. It is not a sandbox: an agent with a shell runs as the person, so it can read `<home>/key`,
  say yes to its own question and write every file here. That cannot be closed, so it is made visible: each automation that is
  created, changed, switched on or off, or deleted is announced with a Mac notification and with `event: notice`, whoever did it.
  No setting turns that off.
- A chat may change or delete only its own reminders, and a reminder stays one: once, without a command, in its own chat.
- A reminder, which has no command and wakes only its own chat, may be set in any turn, also by a helper: 5 open ones per agent. Its turn counts as one without the
  person, so the limit of 25 holds. An agent with an open reminder is not finished: its lead does not hear from it yet. While
  the chat works, asks the person something or is cut off, the reminder waits, so it never closes a question.

## Accounts

`vitals login [name] [--port N]` adds a Claude Code login: a folder of its own in `<home>/logins/<name>`, in which Claude Code's own
login runs with the whole terminal. With the name of an account that exists it logs that one in again. Exit status 0 means it
works now. `vitals accounts [--port N]` prints them. Vitals never reads, copies or prints a token: a login is only a folder name.
A new login that turns out to be the same as one there is, is not added, because both would share one limit.

A `Window` is one limit of an account: `{"name":"five_hour","used":0.34,"resets":<unix seconds>,"models":[]}`. The name is the one
Claude Code gives. A window with `models` counts only for those: `opus`, or the models that were seen to use it. One with
`"scoped":true` and no `models` belongs to models nobody has used here yet, so it stops nothing. All others count for every model.
`used` and `resets` beside the list are those of the fullest window that counts for every model.

- **Order.** A new chat starts on the first account that is healthy and at most 97% full for its model. After that a chat stays where it
  is as long as that holds, because its conversation is cached there. Fuller accounts come last, and are still used.
- **Switch.** The next account gets the whole conversation: its file is copied to the folder of the other login and goes on there
  under a new id, so it never lies over a file that is there. A copy that nothing went on with is removed. A chat that the person has in Claude Code
  is not touched in either folder. Between Claude Code and an API account, or when that fails, it gets a summary: the first request, everything the person
  wrote since, the changed files and the newest steps.
- **All used up.** The agent is `queued`, with `Agent.paused` true, `Agent.resumes` the time in Unix milliseconds and `doing` the text of
  the `paused` event. It takes no slot. It goes on by itself at that time, or at once when an account is added, saved, switched on or
  logged in again, or the agent gets another model. Then a `user` event with a text that begins with `Goes on with ` follows. What
  others send it meanwhile waits as a `message`. A restart of Vitals does not end the wait. Stop does: then what came
  meanwhile goes along with the next prompt, whoever sends that.
- **All need a login.** Then waiting does not help: the agent is `needs_you` with `paused` true and `resumes` 0, and its question says what
  to run. It still goes on by itself as soon as an account works. An answer waits as a `message` and lets Vitals try the logins again.
- **None answers.** When all accounts only fail to answer, the turn ends in an `error` as any other failure. Nobody waits for that.
- **No connection.** See "Waiting for the connection".
- One notification says that work stands still, as soon as nobody works any more, and one that it goes on, however many agents wait.

### Putting a message off

Nothing that the person sends waits by itself. From 95% on, when no account has room for the model (`no_room` in `accounts/health.blood`), they can put a
message off until one has.

- **When it goes is kept nowhere.** The planner asks the newest limits each time, at the end of every turn too. So it goes earlier or later when a limit does.
- **It goes once.** `Agent.later_seq` is the number of the `later` event that has the text. Sending, changing and taking back name it, and
  `Agent.takes` drops an event that names an older one. The `user` or `message` event that sends it also takes it off: there is no moment between the two.
- **One that waits can be put off too.** Claude Code has it by then and has to give it back: `cancel_async_message` with `cancelled` = true is the only sure
  sign that it never reads it (tried with 2.1.358). The runner then prints `back`, and only after that the message leaves the line. One `later` event puts
  it off and ends its waiting.
- **It is no answer.** While a question is open it waits for that, and whatever closes one outside of a turn has to wake the planner: an answer, a Stop, a chat
  that comes back from the deleted ones. While the agent works it becomes a `message` as any other.
- **Only where the daemon can do it.** `puts_off` in `GET /api/state` says so. One from before that field takes `later: true` for nothing and would send the
  message at once, and right after an update it still runs beside the new window. So without the field the app neither offers nor takes the key.
- **Stop leaves it.** It was no part of the work. A restart leaves it too.

### Waiting for the connection

A turn that cannot reach its model is not over. It waits as `paused`, with `resumes` 0 and the state `queued`, takes no slot, and goes on with a `user` event
`Goes on, the connection is back`.

- **What counts.** Claude Code ends with `api_error` = `connection_failed` and no HTTP status (seen with 2.1.358, after ten tries of its own in three minutes). Just before it says the
  same as an `assistant` line, which is no answer of the model and gives no event. For an API key curl ends without any answer, see `LOST` in `engines/api_curl.blood`, three times and
  with the last account that is left. An answer of a server is never that, also not 500 or 529, nor is a wrong certificate: those stay errors. Only the refusal of a proxy (407) Claude
  Code calls `connection_failed` too, so that work waits until a Stop.
- **A model server on this machine that does not run.** For an API key that is an error, because only the person can start it. Claude Code with such an `ANTHROPIC_BASE_URL` says no more
  than `connection_failed`, so that work waits, and goes on once the server runs.
- **What was written meanwhile.** It goes along with the first try. The conversation of Claude Code then has it, though that run got nowhere, and so has the copy that another login
  goes on with (both tried with 2.1.358). Without a copy the record of the chat has it. So it is not told again. Our own engine says `session` only with its first answer, so there every try
  tells it, until one gets through.
- **Another Claude login is not tried.** It goes to the same address, and would lose the cached conversation.
- **Looking.** The planner asks the address of the account for its headers, with no key: once for all agents together, after 10, 20 and 40 seconds and then every minute, and
  at once when the person writes. Any answer counts. It also looks when Vitals starts, and within a minute after the computer wakes. Of the address it takes only scheme, host and
  port, because the rest can hold a password, and what curl is started with is there for everybody on the computer to see.
- **When that is no use.** Work that went on 3 times in a row and got nothing done, though something answers, ends in an `error` that says so.
- The person gets no notification: it is short most times.

### Logging in from the app

`POST /api/accounts/{id}/login` logs a Claude Code account in again, or adds a new one under that name. `POST /api/accounts/login` takes the
next free name. Vitals runs Claude Code's own login in the folder of that account and passes on the link it prints. One runs at a time, and a new
one takes the place of the old. The answer is a `LoginView`, `{id,is_new,state,link,text,until}`, and `GET` of the same address shows it later:

| `state` | Meaning |
|---|---|
| `starting` | no link yet |
| `waiting` | `link` is there. Claude Code has opened the browser itself, which mostly finishes the login alone. When the browser shows a code, `POST /api/accounts/{id}/login/code` with `{code}`. Claude Code does not say which of the two will happen |
| `checking` | the code is being checked |
| `works` | the account is added or works again, and agents that waited go on |
| `failed` | `text` says why, also when it is the same login as another account. Nothing was changed |
| `ended` | given up with `DELETE`, or after 10 minutes |

The stream says `event: login` with `{id,state}`. The link and the code are only in these answers and in the memory of the daemon, never in
events, histories, logs or files. No tool of an agent leads here. But an agent with a shell runs as the same user and can read the key
of the API, so a finished login is always announced to the person, whoever did it.

### Whose login it is

`who` in `GET /api/accounts` and in `limits` of `GET /api/widgets` is the mail address of a Claude Code login, as `claude auth status` tells it. The
name of the organisation follows in brackets when another login has the same address. It is left out when nobody knows it: before the first answer,
without a clear one, or when a key in the environment pays. It is what somebody else wrote, so clean it before you show it. An account that would be
`ready` is `login` once Claude Code says that nobody is logged in there.

- **When Claude Code is asked.** It is a program of its own (0.1 s, 100 MB for that moment), so both calls answer with what is known and ask afterwards, on
  a thread for that alone. News comes on the stream as `event: accounts`, without the address. Asked is: at the first of these calls, after a login or a
  change of the account, at `GET /api/accounts` when the last answer is older than 5 s, and at the start and end of turns, once a minute for all agents
  together. While no app has asked for it, turns do not ask either.
- **A login in another terminal** changes `oauthAccount` in the `.claude.json` of that config folder. `GET /api/widgets` looks at that file, and asks when
  another address is in it. It is only a hint: what is shown is always what `claude auth status` says. The old address goes before that is asked.
- **A limit belongs to a login, not to an account.** `health.json` has a `holder` beside the limits: HMAC-SHA256 with the key of the daemon over what
  `oauthAccount` names, so the file tells no address. When another login is there, those limits are forgotten and agents that waited go on. That is
  checked when Vitals starts, before each turn, and when that file names somebody else. What a turn learns counts for the login it began with, and for
  nobody when another one is there by then.
- **It is personal.** The address is in the memory of the daemon and in these two answers, never in events, histories, files, logs, prompts or the tools of
  agents. `vitals usage` leaves it out, because an agent can run that. An agent with a shell can still ask Claude Code itself.

## Widgets and usage

`GET /api/widgets` answers at once with what is known. A field that nobody knows is left out, never 0. Ask at most every 5 s, and only
while something on the screen needs it.

- `limits`: `[{id,label,kind,state,resets,windows:[Window],who?}]`, every account in its order. `who` as in "Whose login it is".
- `spend`: `{since,today:Sum,week:Sum,days:[{day,sum:Sum}],accounts:[Part],models:[Part],chats:[Part]}`. `days` has every day of the week, the
  oldest first, `day` such as `2026-12-30`. `Part` is `{id,name,today:Sum,week:Sum}`, most used first, 20 chats at most. `Sum` is `{tokens_in,tokens_out,tokens_cached,worth?,paid?}` with money in millionths of a dollar. `paid` is charged to
  an API key. `worth` is what a subscription would have cost as API use, and nobody is charged for it. Without either the engine
  told no price. `week` is today and the 6 days before, `since` the first day that was counted. It is counted as each `usage` event is
  saved, in `<home>/spend.json`. A turn that is stopped tells no use, so it is missing here.
- `machine`: `{at,cores?,cpu?,memory?,memory_total?,battery?:{level,plugged},heat?,vitals?:Load,agents?:Load}`. `Load` is `{cpu,memory}` with
  memory in bytes. Every `cpu` is a share of the whole computer. `heat` is `cool`, `warm`, `hot` or `critical`. `agents` is all runners with
  what they started. A look takes a second, so the call never waits for one: when the newest is older than 5 s it starts another, and
  that comes on the stream as `event: machine`. The battery is looked at once a minute. Nobody looks while nobody asks.

A look costs about 46 ms of processor time and one at the battery 11 ms more, measured on a busy Mac: with an open app about 1% of one core.

## A project's own Claude settings

`.claude/settings.json` in the folder of a chat can run commands and send a login to another address, and Claude Code does not ask about
it when it is started by a program. So it counts only for a project that the person trusts, and never in a turn in `ask`. `trust_of` in
`core/trust.blood` decides about the trust, and nothing else does. The runner asks it before every start of Claude Code, whatever started
the turn.

- **Without trust, and always in `ask`, Claude Code gets no settings files at all**, also when the project has none: it takes one that
  appears during a turn.
  Vitals then hands over the notes itself: `CLAUDE.md`, `.claude/CLAUDE.md`, `.claude/rules/*.md` and what they name with `@`, or
  `AGENTS.md` where a folder has no `CLAUDE.md`, from the highest folder down. Only plain files that really lie in the project are
  read, 100 KB in all. A `note` names what was left out. Rules for some files only and the notes of deeper folders are not handed over.
- **With trust, in `auto` and `plan`,** Claude Code reads the project's settings and notes itself. Nothing else in the project acts then either: which files were
  tried is in docs/LESSONS.md.
- The answers are in `<home>/trust.json`, by the real path of the project. A copy that `git worktree` made counts as its original, when the
  original knows that copy. A project inside a project is one of its own.
- An answer holds for the settings as they were. `seen` is their fingerprint, `none` without a file. `on` tells whether they count from
  the next turn on, `open` that the person has not answered for them, `changed` that they trusted the project with other ones.
- The same yes lets file filters run that the project's own Git settings name, or could name through an `includeIf`,
  and what those settings tell the Git LFS of the person to start.
  Every copy is made by `add_copy` in `daemon/copy.blood`, which asks for it. Without it that turn ends with an `error` that names `/trust`,
  and a chat that comes back from the deleted ones can be read, but gets its copy only with the next prompt after the yes. It holds for all of
  them, because a clone or a pull does not write those settings.
- While it is `open`, a `note` says so once in each chat, with the fingerprint as `detail`. It holds nothing up. Helpers do not say it.
- The same yes counts for the project's `.mcp.json`, in every mode. That file is part of the fingerprint, and `servers` says that there is one.

## The person's MCP servers

The lists are Claude Code's own: its file (`profile_path` in `accounts/`) with the servers of the person, everywhere and for one folder, and the
project's `.mcp.json`. `servers/list.blood` reads them and never writes them. What is switched off here is in `<home>/servers.json`.

```mermaid
flowchart LR
  A[tool of an agent] -->|which way?| D[Daemon]
  D -->|starts, password on stdin| K[Keeper: vitals keep]
  A -->|one connection for each call| K
  K -->|stdin and stdout| P[server: a program]
  K -->|curl| W[server: an address]
```

- **Agents get three tools and not all of all servers:** `find_tool` searches what is saved about the tools, `read_with_tool` calls those that change
  nothing by the server's own word (`readOnlyHint`), `use_tool` calls any. Without a server there are none of the three. `plan` has the first two. In
  `ask` each call asks first. In `auto` `use_tool` is not on Claude Code's list of allowed tools, so its safety check judges it.
- **Nothing starts before a tool needs it.** `<home>/servers/<id>.json` keeps the tools of the last time and the last problem. The `id` is a seal over the
  settings of a server, so other settings are another server.
- **One keeper for each server that runs**, started by the daemon and ended with it: its stdin closes then. It ends its server after 10 minutes
  without a call, and when no agent that is still there has used it. It writes `rests` or `works` whenever that changes: of more than 6 that rest,
  the daemon ends the one that did so for the longest time. Agents in one folder share it only when each tool says that it changes nothing.
- **Before a yes the person sees what a project's server would start,** in the question and in `/servers`. Rules in `servers/hide.blood`, showing in
  `servers/shown.blood`, and which word says what starts in `servers/starts.blood`. An **argument** is what runs, so the doubt goes to showing it: only the
  value behind a name with `key`, `token`, `secret`, `password` or `auth` and a password in an address show as `[hidden]`. As long as what starts is not in
  sight yet, as in `npx --token word`, a word that can name a package is shown. After that it is hidden whatever it looks like, and one with a sign that a
  shell acts on reads `[hidden, has shell signs]`. It stays in sight where a shell or an option such as `-e` would run it. Options in a variable
  (`OPTIONS`: `JAVA_OPTS`, `NODE_OPTIONS`) are read word by word in the same way. For a **variable or header** the doubt goes to hiding it: it reads
  `[hidden, 24 letters]` unless its name says what runs (`STEERS`, `PLACES`: `GIT_SSH_COMMAND`, `PATH`), it only names a value of this computer
  (`${TOKEN}`), or it is harmless and its name says nothing of a secret (`SECRET_PARTS`, without `PLAIN_WORDS` such as `keycloak`). Of an address in it the
  host stays in sight. All servers of a project share `MAX_ALL` letters. The program and what it starts are never left out, and each cut is said.
- **Only the keeper uses `env` and `headers`.** They go to a program as its environment and to `curl` through stdin. What a server says is cleaned of
  what the question hides before anybody gets it, by the same function, and what the question shows stays readable. The daemon and the tools know a
  server by its name and `id`.
- **A keeper speaks one line of JSON for each call** on a port of 127.0.0.1, with a password that the daemon made for it. `taken N` comes back first: from
  then on it may have been done and is never sent a second time by us. A connection that closes is a call that was stopped, unless the tool said
  `later`. Then `read_with_tool` with `rest: "cN"` picks up the answer.

## Answering a question

`Agent.question` is the number of the open question, 0 for none. An answer is `POST /api/agents/{id}/prompt` with `text` and the
`question` that was on the person's screen. When another one has taken its place, the answer is refused with 409, so nobody says
yes to what they have not seen. `yes`, `y` or `ok` to a question about an automation does it at once, without a turn and without
tokens. While the turn that asked still runs, the agent reads the yes after it, and in `detail` what was done, so it does not ask
again. Such a yes has to name its question. It is refused too when something it is about has changed since. Any other text
goes to the agent as a prompt, and the question is closed.

Only the person closes a question, or the lead when its helper asks. The word of a lead is an answer like any other, never a yes
to a change. What other agents send meanwhile, the results of helpers too, waits as a `message`. It comes in one turn with
whatever the person writes next, after their text and under the name of its sender. So the next `user` event means that the agent
has read every waiting `message` that is not from `you`. A yes that needs no turn is followed by a `user` event of its own for them,
with the last sender as `why`. A restart of Vitals changes none of this.

The same yes is needed when an agent changes `vitals.notify.*`, because that decides what the person gets to hear, `vitals.alone`, because that
decides how long agents go on without the person, or
`vitals.agents.*`, because later agents get it as an instruction. One question can hold all parts of a kind.

## When a lead hears of its helpers

An agent decides by itself what it gives to helpers. The words for that are `LEADS` in `engines/claude.blood`, for both engines, and how to brief one is in
the schema of `start_helper`. Claude Code's own agent tool is not in `--tools`, so there is one way only.

A lead is woken once for all that one turn of it asked for, when nothing of that is left to do. `Agent.asked_in` is that turn, by `Agent.turns` of the lead.
What another turn asked for holds nothing up, and is named in the report as not done yet. So a lead can be `idle` with an answer while helpers still work.
Each piece of work that a helper finished for its lead is reported once (`Hub.collect`), with its own answer and how it ended.

- **Other work does not hide it.** When the person or the lead gives a helper something new before the lead has heard, what it had finished stays in
  `Agent.unheard`: `at` is the number of its last event, `how` the words for its end, and its answer came after event `since`. It comes with the next
  report that includes this helper.
- What the person talks about with a helper is not reported, unless the lead wrote to it too and it read that in the same turn (`read`). From there on
  the turn belongs to the lead (`asked_by`), and what the helper says after that event (`Agent.joined`) is reported.
- A lead that the person stopped is not woken. It hears what it missed once its next turn has begun: in a turn of its own after that one, or along with
  that prompt when the report reached it just as it was stopped. An undo and `/compact` are no turn, and bring nothing.
- When the turn that brings results is stopped or fails before its engine began, they come with the next prompt. So do those that a message of the
  person overtook, when its turn is stopped.
- `Agent.reported` is saved once the report is on record for the lead (`Hub.told`). After a kill in between, `note_told` looks at the next start whether the lead
  has it on record. Only in doubt does it hear of the same work again.
- A lead that stops a helper at work is not told that it stopped. What the helper had finished before is reported all the same.
- The report also names a helper whose result is there and waits for the others of its turn.

A helper that has answered counts as done, also when a command that it started still runs, such as a server. The report says so. If the helper goes on
by itself once that command has ended (`woke`), its new answer is reported too. A helper that waits for its result starts with the first answer.
Stopping such a command does not change that: the helper is `stopped` then, but `Agent.was_done` says that its work was done, for its lead and for
whoever waits for it.

## Helpers that wait for others

`after` in `POST /api/agents` names helpers of the same lead that must finish first. The new one is `queued`, `Agent.after`
holds their ids, and `doing` says for whom it waits. It takes no slot. Then it starts, with their results before its task: what
the lead has not heard of them yet, or else the last thing each of them said.
If one of them fails, is stopped at work or is deleted, it does not start: it is `stopped` with the reason, and the lead hears of it
with the other results. One that was cut off, asks the person or has a reminder is not finished yet. An id that is not such a
helper is refused, and because only existing helpers can be named, there are no circles. Stopping or deleting the lead calls off
those that still wait.

## How far a helper is

`Agent.tasks_done` of `Agent.tasks`, both 0 while it has no list. They come only from its own list: a helper sends the whole of it with `show_progress`
(`{"tasks":["Read it","Mend it"],"done":1}`), and the newest one counts. So `tasks` can also shrink. An empty list ends it. One that says more is done
than there is, or is longer than 8,000 bytes, changes nothing.

- The list is the `detail` of that `tool` event, so the words of the tasks are in the timeline. The first `done` of them are done.
- It is no new `doing`: that stays with the step the agent really works on.
- A new prompt from somebody ends the list. It stays while the same work goes on: after an answer, a cut, a wait for an account, a reminder, or
  when its helpers are done.
- It also stays when the turn ends or fails, so 3 of 5 may stand there at rest: some never send the last one. Then `state` says more than the list.
- A helper need not have one. Small models rarely do, and short work needs none.

## Closed chats

A closed chat is one with `Agent.closed` set, to `you` or to the id of its lead. Nothing else about it changes: no file moves, and it
stays in `GET /api/state`, so whoever shows a list leaves it out. It opens by itself when anybody gives it work, a reminder or an
automation too. All of them go through `opened` in `daemon/close.blood`, which first gives a helper the stricter one of its own mode and its
lead's. A chat that comes back from the deleted ones is open too, with an `opened` event of the person.

A lead closes a helper with `stop_helper` once that has finished. On one that works, the first call stops it and drops its reminder, and a
second one closes it. Refused, with the reason, for a helper that works, waits, asks something, failed or was cut off, whose check fails, that
has a reminder or an automation, that the person has open, or that answered them less than a minute ago. What they did with it before is no
reason. A pane that Vitals opened by itself holds its chat open only while the person uses it, see `is_in_use` in `tui/beside.blood`. An app says what it shows with a shared lock on
`<home>/agents/<id>/.shown.lock`, so a crash of either side leaves nothing behind. In the same way `.typed.lock` there, or in `<home>` for a chat
that has not begun, says that unsent text stands in its box, and an app that opens leaves that text in `drafts.json` to it. A second
app's text for the same chat lies there under `<id>~1`, with `.typed~1.lock`, and each app takes away only its own. When a lead is faster than that lock, the app opens the chat
again. No tool deletes. A closed lead opens by itself when one of its helpers brings a result.

The person can close every chat in which no turn runs. An open question stays in it, but one about a step (`asks_step`) belongs to a turn that
runs, so that turn has to end first. The mode stays too, and a change of the lead's mode goes on to its closed helpers. A lead no longer waits
for a helper that the person closed, and hears how far it came. One that waits for the result of that helper does not start.

## Chats of other programs

`elsewhere/` reads them, and only reads. A program is a constant such as `JCODE`, a line in `source_name`, its folder in `Places`, and one file with
three functions, which `files_in`, `file_of`, `look_at` and `read_chat` in `elsewhere/chats.blood` call: all its files with time and size, what the list
says about one from the beginning and the end of its file, and all that happened as events, a few at a time. No file is held as a whole. What cannot be read
is left out. What these files hold is foreign text: nothing in it runs or answers a question.
Only plain files are read, and `value_of` and `each_line` leave out what is broken or takes too much memory, count it, and the chat says so.

`copy_chat` makes a chat of ours out of one: `events.jsonl` with the times of the original, then a `note` with `why` = `elsewhere`, where what happened there ends.
A chat of Claude Code keeps its id as `session` when an account of ours has the folder it lies in. The first turn then runs with `--resume` and
`--fork-session`, which gives it an id of its own and leaves the file of the person alone, and with `--resume-session-at` and `Agent.origin_at`, the last
line that came along, because the person may have gone on there since. When that conversation or that line is gone, `before.md` does it, and a `note` says so.
The id of a chat of Claude Code in any login folder but the first is `<its id>.<8 letters that stand for the folder>`, because the same conversation can lie
in two of them with more in one. `conversation_of` gives the id itself.

Who wrote what is decided in `elsewhere/voices.blood` by the rules of the program that wrote the file. What fits none of them is `unsure`: never a wish of
the person, and never left out in silence. The agent gets only the number of such a text. `elsewhere/way.blood` finds what the person took back in
Claude Code or wrote in a second window: two of their messages behind the same line, of which one leads to the end. The other does not come along, and the
note says how many. `logicalParentUuid` of a `compact_boundary` leads on, but not with `messagesSummarized`: then it names the line before a part.

**Such a chat starts in `ask`**, whatever the usual mode is, because no rule in words keeps every model from what an old text asks for. A second `note` says
so. Only the person changes that. `hold_unused` does the same at the start for one that an earlier Vitals took over and nobody has used.

`before.md` beside it is what the agent is told: the newest 160,000 bytes, and the summary of the other program. Whatever others wrote goes through
`quoted` or `on_one_line`, so no text can pass for a heading of the record, and what steps brought is not in it at all, only the number to look it up, nor the reason that was once given for a step. A word made for this one copy stands in every heading and at the end, so no text knows it (`look_back` uses
the same one), `foreign` marks lines that copy a heading, and the rules stand once more behind that, where a model reads them last. `history` in `engines/runner.blood` hands it over like the
summary for another account, so there is no second way for that. It grows in `<home>/coming` and moves in one step. `Agent.origin` is `<source>:<id>`, and
the same chat is never taken over twice, also not when it is closed.

Reading a whole chat can take seconds, so one thread does it, one after the other: taking over first, then counting what is on somebody's screen.

## Where an agent works

An agent belongs in `dir`, but it can work in another project or in another copy of it. The runner finds out at each step (`engines/place.blood`), and only
for steps that change a file or run a command. `Event.at` is the top folder of the Git project that the step names, by its `file_path`, by `cd` or by
`git -C`, or `dir` when that is the one it belongs in. It is empty for a command that names no folder and runs in `dir`, and `?` when nobody can tell:
a name that only the shell knows (`cd "$W"`), a folder that is not there yet, or one without Git.

Where a command starts depends on the engine. Our own starts each one in `dir`. In Claude Code a `cd` stays for the next command of the same turn, when the
command went well and the folder is within `dir`. From elsewhere it is put back, and the result says so. `Shell` follows that. In `ask` we have it put
back every time.

`Agent.at` follows: a place that is named counts at once, `?` changes nothing, and three commands in a row in `dir` that name none lead back there
(`Agent.goes`). A step that the person refused is undone (`Agent.stays`). Empty means `dir`. The app reads the branch from Git's files there, and whether it is a worktree, when it shows them. Nothing here starts Git, and the
text of a command is only read.

## Notifications

**An event** (`need`, `error`, `done`) may deserve one, see `insight/notify.blood`: of a helper only a `need`, unless `vitals.notify.helpers` is on.
Each question is told, also when another helper of the same lead asks already.

**A `done`** is looked at a second later, in `daemon/notices.blood`. Whenever an agent comes to rest with an answer that was not told yet, it is told
with the first line of that answer. The same answer is never told twice, and in doubt one notification too many is right, never one too few.

- It is not at rest while a message waits for it, or while a helper works on what it asked for, asks the person, or has a result it is about to read.
  Each of these ends in another turn, and that one is looked at.
- What can take forever holds up nothing: a command that runs on behind the answer, a reminder of its own or of a helper, a helper that was cut off,
  and a helper's question that was open already when the person asked for something else.
- When a command in the background ends and the agent goes on by itself, its new answer is told too.
- A turn that a reminder started tells nothing when it sets the next reminder (`set_at` of the automation). The one that sets none tells.
- After a failure or a stop, neither an undo nor a shortened conversation is told as done.

**An app** tells with `POST /api/apps/{id}` where it is, whenever that changes and after every connection. `agents` are the chats in sight, the one in use
first. `front` is whether the person is in this window, and only true in a terminal that tells when they leave (`CSI ? 1004 h`). `app` is the Mac app
of that terminal. `pane` is an app that was opened for one chat. `used` is when the person last pressed a key or moved the mouse there, told again
after 10 seconds at the earliest. An app whose stream has ended counts no more, and one that became a new version by itself comes back with the
`used` it had.

**A chat in sight** is not told about, except for what no setting turns off. It counts only when the window has `front`, was used within the last 60
seconds, and on a Mac belongs to the app in front, which `lsappinfo` says without any permission. When that says nothing, the person is told.

**A click** goes to one app: one that shows the chat, else the one used last that is no `pane`. It gets `event: front` and raises its own terminal by the
lines in `panes/front.blood`. Nothing there may make macOS ask for a permission.

With `VITALS_NOTIFY=off`, which is for tests, nothing is shown and no window is raised. Each notification and each line that would have run is added
to `<home>/silenced`.

## Slots

At most `vitals.slots` turns of agents run at once, the others wait in one line. That is for what agents, helpers, reminders and automations
send. **What the person sent starts at once and takes no slot**, however many turns run. A turn counts as the person's also when a message of
theirs waits behind it: when an agent had a turn from others in the line and the person writes to it, both run at once, in their order.

A turn in `ask` that waits for the person's yes takes no slot. With the answer it goes on at once, also when all slots are taken, so then more
turns than the slots run. Such a turn keeps its thread, and so does a command behind an answer. There is always one thread more than those, which costs about 0.07 MB.

## While the computer is busy

**No turn and no command ever waits because the computer is busy, hot or short of memory.** The system shares out the processor, and Vitals
does two things beside it:

- **Lower priority.** A runner, and all it starts, runs with `nice` 10. So the person's own programs and Vitals itself go first.
  `vitals.calm = false` switches that off.
- **One line when memory runs out**, below 10% free: what takes most of it, and how much all agents take. It is `event: notice`, holds up
  nothing, and comes again only after 25% was free. Vitals looks every 10 seconds, and only while a turn runs.

## HTTP API

On `127.0.0.1` only. Every `/api` call needs `Authorization: Bearer <key>`.
Before a client sends the key it asks `GET /hello/<random>`: only a daemon with the same key and port can give the answer of
`proof_of` in `core/home.blood`. Another program may have taken the port.
Calls with a foreign `Host` or `Origin` are refused. Errors are `{"error":"plain sentence"}`.

| Call | Body | Answer |
|---|---|---|
| `GET /api/state` | | `{"agents":[Agent],"slots":n,"puts_off":true}`, `puts_off` see "Putting a message off" |
| `GET /api/agents/{id}/events?after=N` | | `[Event]`, newest 2,000 at most |
| `GET /api/stream?app=ID` | | live stream. `app` is a name that the app makes up for itself, see "Notifications". Without one it counts as an app of an older version. `event: event` carries an Event, `event: agent` the updated Agent, `event: gone` the id of a deleted agent, `event: accounts` only that `who` or `state` of an account may be another one, `event: front` the id of an agent to go to at once, and to bring the own window to the front with it, `event: show` the same for apps without a name, which only go there, `event: config` the settings after a change made through the API, `event: notice` a `{title,text,agent}` to show as a line, `agent` may be empty, `event: machine` how busy the computer is, `event: login` the `{id,state}` of a login, `event: automation` a new or changed Automation, `event: automation_gone` the id of a removed one, `event: again` that something was dropped because a window or Vitals could not keep up, so everything has to be asked for anew, as after a new connection |
| `GET /api/agents/{id}/events?before=N&limit=M` | | the newest M events numbered below N, oldest first |
| `GET /api/search?q=WORDS` | | `[Event]` from all agents that contain every word, newest first, 200 at most. `agent` and `seq` say where. Looks at `text` and `why` of `user`, `say`, `tool`, `message`, `need` and `error` |
| `POST /api/agents` | `{name,dir,prompt,parent?,model?,effort?,mode?,own_copy?,after?:["id",...],kind?}` | Agent. `after` only with a `parent`, `mode` only without one: 403. 422 for a `kind` that does not exist, with the names of those that do |
| `POST /api/agents/{id}` | `{name?,model?,effort?,mode?}`. What is left out stays, an empty `model` or `effort` means the default | Agent. Counts from its next turn on |
| `GET /api/skills?dir=FOLDER` | | `[{"name","about","from"}]`, one line each: the project's, then the person's own, then the built-in ones. `from` is `project`, `you` or `vitals` |
| `GET /api/models` | | `{models:[{name,from,account}],efforts:["low",...]}` to offer. `from` is `claude` for a short name of Claude Code, `account` for the model of an API account, whose name is then in `account`, or `used` for one that an agent here has run on, newest first. Each name once |
| `GET /api/automations` | | `[Automation]`, reminders too |
| `POST /api/automations` | an Automation without the fields Vitals keeps itself (`next last last_agent going failures note`). With the `id` of an existing one only the given fields change, so `{"id","enabled":false}` switches it off. An agent's tool sends its own id as `by` | Automation. For an agent 202 with `{question}` instead, when the person has to say yes first. 422 with a sentence when something is wrong with it, 403 when that agent may not |
| `POST /api/automations/{id}/run` | | Automation, as it was before. Runs now, also when it is off and without `only_if`. `next` stays. The chat it started comes as `last_agent` with `event: automation`. 409 while the last run is still going or its chat is busy |
| `DELETE /api/automations/{id}` | `?by=ID` when an agent asks | `{}`. Its chats stay. For an agent 202 with `{question}`, and nothing is deleted before the yes |
| `POST /api/agents/{id}/prompt` | `{text,from?,question?,mode?}` | Agent. `mode` is the one the person saw, see [Modes](#modes). 409 when `question` is no longer the open one. 507 when it cannot be saved, such as on a full disk. Then nothing was started. The same for every call that starts something |
| `POST /api/agents/{id}/later` | `{text,mode?}`, or `{waiting: true}` | Agent. Puts `text` off behind what is put off there already, or what the person wrote and the agent has not read, see "Putting a message off". 409 when an account has room, or when it has read all of that. Takes up to 3 seconds. `later: true` in `POST /api/agents` does the same with the `prompt` of a new chat |
| `DELETE /api/agents/{id}/later` | | `{text}`, all that was put off. Nothing is put off any more. 409 when it has been sent |
| `POST /api/agents/{id}/run` | `{command}` | Agent. Runs a command of the person in the folder of the chat, at once and beside its turn. 409 when 8 run there. `run` in `POST /api/agents` does the same in a new chat, which needs no `prompt` then |
| `DELETE /api/agents/{id}/run` | | Agent. Ends all of them in this chat |
| `POST /api/agents/{id}/need` | `{text}` | Agent. The agent asks the person a question |
| `POST /api/agents/{id}/plan` | `{text}`, the plan | Agent. It asks whether to carry the plan out. A yes puts it into `auto` and is its next prompt |
| `POST /api/agents/{id}/step` | `{tool,input,call?}`, `input` as JSON text | 202 with `{question,yes}`. The turn that runs asks before this step. `yes` when it needs no question, because the person said yes to its kind. 409 while another step waits: try again. 403 when no step can be asked about now |
| `GET /api/agents/{id}/step?question=N` | | `{waits,yes,said}`. `waits` until the person has answered. A question that ended with its turn is a no |
| `DELETE /api/agents/{id}/yes/{number}` | | Agent. Takes back the yes for a kind with that number, 0 for all. 404 when there is none |
| `POST /api/agents/{id}/stop` | `?by=ID` when its lead asks, who is then not woken to hear of it. `?only=turn` is Ctrl+C in its chat: when a message of the person waits for it, the agent reads that at once and goes on. Until 3 seconds after that another one does nothing, and neither does one within 1.5 seconds after a message that waited was read | Agent. Its helpers stop too, and its reminders are gone. With `?only=turn`: `{note, spares}`, `note` is what to tell the person when it was not the usual stop |
| `POST /api/agents/{id}/undo` | `{seq, sure}`, the `seq` of a `changed` event | Agent. 428 when the change may hold the person's own edits or another agent's work: show the text, ask, and send `sure: true`. Ends in `done`, or in `error`. Refuses, with nothing touched, when one of those files changed again since. A `note` names the folder in `<home>/undone` with every file it removed or changed, kept for 30 days. 409 while anyone works in that folder |
| `POST /api/agents/{id}/compact` | `{wish?}`, what the person wants of the summary | Agent. While it works this waits for the end of the turn, and a `note` says so. 409 with a sentence when there is nothing to shorten or something comes first: a question, a command in the background, work that was cut off. Ends in `done` with `why` = `shortened`, or in `error` or `stopped`, and then the agent has the whole conversation as before |
| `POST /api/agents/{id}/continue` | | Agent. 409 when it was not cut off |
| `POST /api/continue` | | State. Every agent that was cut off goes on |
| `POST /api/close` | | `{}`, and Vitals ends as in a normal shutdown. 409 with a sentence while an agent works. `vitals restart` calls it and then starts Vitals again |
| `POST /api/agents/{id}/review` | | the new reviewer, a helper of this agent. Its findings go back to this agent, which then continues |
| `GET /api/agents/{id}/check` | | `{command,suggestion,project}` for the agent's project. `project` is its main folder, also for an agent in its own copy. The suggestion is never run unless the person sends it back |
| `POST /api/agents/{id}/check` | `{command}`, empty removes it | the same |
| `GET /api/servers?dir=FOLDER` | | `[{name,from,is_program,why_not,runs,users:[name],tools?,problem,what}]`, the MCP servers for agents in that folder. `what` = what one of a project starts or opens. `from` is `you`, `here` or `project`. `why_not` is empty when it counts, else `off`, `trust`, `other` for one whose name is taken, or a sentence |
| `POST /api/servers` | `{dir,from,name,on}` | the same list. Off ends it at once |
| `POST /api/agents/{id}/server` | `{id,lists?,bad?}`, only from a tool of an agent at work | `{port,pass,why}`, the way to the keeper of that server, which starts if need be. `port` 0 without a `why`: ask again in a moment. `bad` is the `pass` of a way that led nowhere |
| `GET /api/agents/{id}/trust` | | `{project,seen,on,open,changed,servers,starts:[text]}`, see "A project's own Claude settings". `starts` = what each MCP server of the project starts or opens, as `name: what`, from `servers/shown.blood` |
| `POST /api/agents/{id}/trust` | `{trust,seen}`, the `seen` that was shown with the question | the same. A `note` in the chat says how it is now |
| `POST /api/agents/{id}/show` | | `{"apps":n}`, how many open apps were told to go to this agent: one, or all that have no name. `vitals show <agent>` calls it when a notification is clicked, and opens an app when `n` is 0 |
| `POST /api/agents/{id}/close` | `?only=helpers` for those of its helpers that have finished, `?by=ID` when a lead asks | `{"closed":n}`, see "Closed chats". 409 with the reason when it has to stay open |
| `POST /api/agents/{id}/open` | | the Agent, in the lists again |
| `DELETE /api/agents/{id}` | | `{}`, or `{"kept":folder}` when its own copy still holds something that exists nowhere else. Its files move to the deleted chats |
| `GET /api/elsewhere?from=N` | | `{chats:[{source,id,title,also,name,helper,dir,branch,model,when,bytes,asked,answer,omitted,original}],next}`, a page of the chats of other programs, the newest first, without those that go on here. `name` is what jcode calls it, and `also` its other titles. `helper` is one that only another agent wrote to: the app shows it to somebody who searches. `next` is the `from` of the next page, 0 after the last. A page can be empty. What nobody knows is empty. `omitted` is how many older messages jcode left out when it took the chat over from Claude Code, and `original` whether that one is in the list too |
| `POST /api/elsewhere` | `{source,id}` | takes one over. 200 with `{of,id,problem,changed}` when it is here already, `changed` when the original did since, else 202, and `event: taken` tells the rest: `of` is `<source>:<id>`, `id` the new agent, or `problem` why there is none. 404 when it is not there any more |
| `GET /api/facts?of=KEY,KEY` | | `[{of,messages,bytes,when,asked,answer}]` for chats here (their id) and elsewhere (`<source>:<id>`), 100 at most. Only those that are known. The others are counted now, each comes as `event: facts`, and the next call forgets those that wait |
| `GET /api/deleted` | | `[{id,name,dir,when,bytes}]`, the deleted chats, the newest first. `when` it was deleted, `bytes` on the disk. One that cannot be read has no `name` |
| `POST /api/deleted/{id}` | | the Agent, back with its history. What did not come back with it, such as a reminder, is a `note` in the chat. 404 when it is not there any more, 422 when it cannot be read. Open apps get `event: agent` |
| `DELETE /api/deleted/{id}` | | deletes it for good. The same answer as `DELETE /api/agents/{id}`. Only for the person: no tool of an agent calls it |
| `GET /api/accounts` | | `[{id,kind,label,enabled,state,used,resets,windows:[Window],config_dir,who?,...}]` in priority order. `state` is `ready`, `off`, `login`, `limit` or `error`. An account that is out for single models only is `ready` |
| `GET /api/widgets` | | `{limits,spend,machine?}`, all that the widgets and the usage page show. See "Widgets and usage" |
| `GET /api/updates` | | `{now,releases:[{version,date,text}],source,reached}`. `releases` are the versions after this one, the newest first, `text` as CHANGELOG.md has it, so clean it before you show it. `source` is the folder this Vitals was built in, or empty. `reached` tells whether the last look found a changelog. Answers at once with what is known, and looks again when that is a day old. News comes on the stream as `updates` |
| `POST /api/updates` | `{}` | the same, and looks again now, because a person asks. Nothing here installs: the app and `vitals update` do that themselves, and both refuse when `VITALS_AGENT` is set, as it is in everything an agent starts. That prevents accidents, an agent could unset it |
| `POST /api/accounts` | `{id,kind,label,api?,base_url?,model?,config_dir?,secret?,enabled?}`. An existing id is updated and its health cleared | same list |
| `POST /api/accounts/order` | `["id",...]` | same list |
| `DELETE /api/accounts/{id}` | | same list |
| `POST /api/check-prompt` | `{text}` | `{"score":0-100,"findings":[{"issue","fix"}],"better":"..."}` |
| `GET /api/insights` | | `[{"id","text","evidence","change"}]` |
| `POST /api/insights/{id}` | `{"accept":true}`, or `false` to never see it again | the same list without it |
| `POST /api/apps/{id}` | `{agents:[id],front,app,pane,used}` | `{}`. Where the app with this name is, see "Notifications" |
| `GET /api/config` | | `{slots,model,effort,mode,awake,calm,hints,work,agents:[{name,about,model,effort,prompt,own_copy,built_in}],notify:{need,failed,done,helpers},theme:{...},keys:{...},error?}`, read from `vitals.lua`. `keys` holds only the keys the person moved, and an empty colour is the app's own |
| `POST /api/config` | `{line}`, one line of `vitals.lua`. An agent's tool sends `{name,value,by}` instead | the settings. For an agent 202 with `{question}` when the person has to say yes first. The line is appended only if the file still loads, else 422 with the reason |

A secret is only ever sent in, never returned.

`Agent.kind` is the kind it was started as, empty for none. `Agent.after` holds the ids a waiting helper waits for. `Agent.wakes` is when its next reminder comes, in Unix milliseconds, 0 for none. `Agent.paused` and `Agent.resumes` are explained in "Accounts".

`Agent.proof` is `proved`, `not_proved`, `no_check`, `unknown` when the changes could not be listed, or empty when the last turn changed no files. Show it instead of
a bare "done". Undo and checks need a Git project. Files Git ignores are not saved. Everything that changed in the
folder during a turn counts as that turn's, so agents that edit side by side should each have their own copy.

## Settings

`<home>/vitals.lua` is run in Blood's sandbox and only fills a table named `vitals`, one assignment per setting:
`vitals.slots = 8`, `vitals.theme.accent = "#0a7"`. A missing file means the defaults. A broken one means the defaults
plus `error` in `GET /api/config`, which the page shows.

The full list, with what each one does and its default, is `config/catalog.blood`. It is what `change_setting` lists.

- `vitals.slots`, `vitals.alone`, `vitals.model`, `vitals.effort`, `vitals.mode`, `vitals.awake`, `vitals.calm`, `vitals.hints`, `vitals.motion`, `vitals.work`, `vitals.panes`,
  `vitals.panes_most`, `vitals.updates`, `vitals.notify.{need,failed,done,helpers}`.
- `vitals.team`: `top`, `rows` or `beside`. `vitals.widgets`: names of widgets with blanks between, or `none`.
- `vitals.theme.name`: one of those in `config/themes.blood`, such as `mint` or `gruvbox`. `vitals.theme.<part>` for `accent need cool warm green aqua yellow
  purple bad background text strong soft live selected`: `#rgb`, `#rrggbb` or `rgb(r, g, b)`, and it wins over the theme. Empty is the theme's own. `panel you line hit ran` are read and do nothing.
- `vitals.keys.<action>`: one printable ASCII character, `tab` or `space`. Empty is the default. Enter, Esc, the
  arrows, `j`, `k` and `1` to `9` stay with the app, and two actions on one screen cannot share a key.

A suggestion's `change` is one such line. Accepting it adds that line to the end of the file, after checking that the
file still loads. So a person can read, edit or delete everything Vitals ever learned.
