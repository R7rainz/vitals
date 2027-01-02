# Lessons

Mistakes and surprises met while building Vitals. Newest at the bottom of each section.

## Blood

- **`$` in a string interpolates.** A shell script inside a Blood string needs `$$i` for `$i`.
- **A runtime trap ends the process with status 101 and skips `defer`.** Never index untrusted data with `v[i]`.
- **`blood pkg add` prints missing grants and changes nothing.** Copy the printed `Dep` and `Grant` lines into
  `package.blood`, then run `blood pkg lock`.
- **The first `blood pkg` download of a package takes 30 to 60 seconds and prints nothing.** It is not stuck.

- **A layer's `let` step may only be one plain call.** Build the value in a helper `fn` and call that.
- **File handles (`Fd`), tasks and `Shared` must be consumed on every path.** Write `defer close_quiet(move fd)` on
  the line after opening, before anything that can fail.
- **`@std.Json(omit_empty: true)` works on `str`, `Vec`, `Option` and `Map`, not on numbers or `bool`.**
- **When `blood test` says a definition is "refused", run `blood check`.** It shows the root error, not the echo.

- **No `?` after `with_mutex(...)`.** A failure inside the closure passes straight through to the enclosing function.

- **Lists and calls that keep a value need an owned one.** Write `.clone()` on borrowed parts, such as parameters, consts
  and the item of a `for` loop, or the check says `view_escapes` or `moved_read_param`.
- **`std.sys.Fs.stat` does not follow links.** `/tmp` is a link on a Mac. Call `std.sys.Fs.resolve` first.
- **Inside `provide { A.Live(..) }` a layer may fail to start.** Create anything that must be consumed (a server, a
  file) inside the block, not before it.
- **Service calls that cross threads need a `shareable` service.** `std.sys.Env` is not one. Read it before the `fork`.

- **`r#"..."#` ends at the first `"#`,** which a colour such as `"#0a7"` contains. Use `r##"..."##`.
- **Lua errors at run time carry no line number.** `config/load.blood` finds the line by running the start of the file.
- **`blood check` and `blood test` can pass while the build is refused.** `(if a { x } else { y }).try_send(..)` on two channels
  of `Queue.Live` failed only when it was lowered, and no test used that layer. Call each resource by its own name, and give
  every `.Live` layer a test that provides it.
- **`std.tasks.for_n_bounded(130, 130)` runs 64 at once.** The rest waits until one of those ends, and with threads that live as long as Vitals
  that is never. Give each its own `fork` and keep the tasks in a `Vec`. A function that forks itself passes `blood check` and is refused by the build.
- **A search to the end of the text inside a loop over the same text looks fast until somebody sends a long one.** A table of 8,000
  columns took 14 seconds a key, and a line of 1 MB more than 20. Do such work once before the loop, or go on from where the last
  search ended, and test with a text a thousand times longer than usual.

- **`let s = if here { a.columns[0].story } else { a.reader.story }` copies the whole chat.** `let s = a.reader.story` only looks at it, but an `if` or a `match`
  that hands out a place makes an owner. One such line ran three times for every picture and was a third of what a window with a long chat spent. Write
  `let s: view T = ...`, or call a small `fn` in each branch.

## Claude Code as an engine

- **A default start loads every plugin and connector.** Always pass `--strict-mcp-config`,
  `--disable-slash-commands` and `--setting-sources`, which is `project` only for a project the person trusts, and never in `ask`.
- **With `-p` Claude Code never asks whether a folder is trusted, and it takes settings that appear while it works.** We passed
  `--setting-sources project` for everybody. With 2.1.358 and our arguments only `.claude/settings.json` acted. `settings.local.json`,
  `.mcp.json`, agents, skills, commands, plugins, rules, styles and notes ran nothing. Run `tests/real_trust.py` for every new version.
- **A hook cannot hold Claude Code back for sure.** One that ends with 2 stops every step. When it cannot start, ends with 1, is killed or runs out of
  time, the step runs, and a trusted project switches it off with `disableAllHooks` or `CLAUDE_CODE_SHELL_PREFIX`. To take rights away, end the process:
  its commands lead groups of their own, so they run on and still write into their files (`cut_from_commands`). Tried with 2.1.358, and `tests/real_trust.py` tries it again.
- **`--bare` looks ideal but ignores subscription logins.** It only accepts API keys.
- **`total_cost_usd` and `modelUsage` count from the start of the conversation,** also after `--resume`, `--fork-session` and in a copied file. We
  took them for those of the process, and seven turns were booked fourfold. The total before is the last `cost-state` line of the conversation's
  file, see `spent_before`. A turn that is killed leaves none. `usage` counts only the turn. Run `tests/real_cost.py` for every new version.
- **`rate_limit_event` lines carry how full each limit window is.** Use them to switch account early.
- **A failed turn has a code: `error` on its `assistant` line, `api_error_status` on `result`.** We looked for words such as
  "authentication" in the sentence instead, and a failure about `docs/authentication.md` stopped every chat.

- **`--permission-mode plan` alone does not keep an agent from changing files.** In a folder the person trusts, a command that the
  project's own settings allow still ran, and other commands went to the check of auto mode. So a chat that plans gets no shell and no
  editor (`READS_ONLY`). Its own `Grep` and `Glob` come when `--tools` names them.
- **`--permission-mode manual` does not ask about everything.** In a folder the person trusts, what the project's own settings allow runs without
  a question. `--settings` with `permissions.ask` for `Bash`, `Edit` and `Write` wins over that, and over a hook that says "allow". Only a project
  that switches the sandbox on still got commands through, until `sandbox.autoAllowBashIfSandboxed` was false too. Try each way with a control run.
- **A `PermissionRequest` hook answers beside `--permission-prompt-tool`, and the first answer counts** (2.1.358, 2026-12-30). A person is never the
  first. `disableAllHooks` in `--settings` ends that, also for a project that sets it to false. `tests/real_trust.py` tries it.
- **In Claude Code a `cd` moves the next command too**, so a question "Command: rm -r build" did not say where. `CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR`
  in the `env` of `--settings` starts each one in the project, and Claude Code tells the model so. Before a yes counts, list every field a tool can get.
- **A project's `env` works like a hook, and so does more in its settings.** We emptied `CLAUDE_CODE_SHELL_PREFIX` and `CLAUDE_ENV_FILE` in `ask`.
  Then `apiKeyHelper` and `DYLD_INSERT_LIBRARIES` still ran something at a no, and `SHELL`, `ZDOTDIR` and `BASH_ENV` at a yes. Do not go on with
  such a list: `ask` gets `--setting-sources ""`.
- **Claude Code gives up on a tool of ours that says nothing for long**, so a question to the person would have failed by itself. A `timeout` for the
  server in `--mcp-config` replaces that limit. To try it, set `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT` low: it looks only every half minute.
- **Any program can play the model:** `ANTHROPIC_BASE_URL` on a small local server showed all of this without a login or tokens. Only the
  safety check of auto mode is missing there.
- **Usage reports and update checks held every turn open for 0.9 s after its answer.**
  `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` ends that. It also drops five tools we do not use (plugins, push messages).
- **Claude Code 2.1.358 has no `TodoWrite` any more.** Its `TaskCreate` and `TaskUpdate` add 6,450 characters to every request and need one call for
  each task, and in one long try each Haiku and Sonnet used neither. `show_progress` of our own takes the whole list at once, for 173 tokens, also from API agents.
- **`"alwaysLoad": true` on our MCP server saves a round trip per turn** for 500 tokens. `ENABLE_TOOL_SEARCH=false` does the
  same for everything and costs 19,000 tokens, so it is not worth it.
- **Built-in tools are most of the start.** `--tools Bash,Read,Edit,Write,WebSearch` took the first request from 23,360 to
  8,831 tokens with our own tools included (Opus 5.6, 2026-12-30). A plain `claude` with many connectors took 42,472. The
  removed ones hid helpers from the person, or set wake-ups that never come because our turns end.
- **With both, two prompts that took 9.6 s took 4.8 s** (one run each, Haiku 5.5, 2026-12-29).
- **Claude Code keeps the login of each config folder apart.** The usual one is `Claude Code-credentials` in the keychain, one of
  its own folder `Claude Code-credentials-` and 8 letters (2.1.358). `claude auth status` in an empty folder says `loggedIn: false`.
  `ANTHROPIC_API_KEY` in the environment wins over all of them, so an account with a folder of its own does not get it.
- **`--resume` finds a conversation by its file** `projects/<folder>/<id>.jsonl`, also when it was copied from another config folder.
  Without it the turn ends with `No conversation found` in `errors`, and `result` is missing.
- **A PreToolUse hook can hold a command, and the `http` kind costs nothing we could measure** (2.1.358, 2026-12-30). A program
  as a hook cost each command 23 ms, a tool of an MCP server 10 ms. The wait does not count against the command's own time, the
  project's hooks still run, and any failure lets the command run. An MCP tool that answers without text refuses it.

- **An answered turn stayed open for an hour, and the person's messages waited.** With a command in the background Claude Code says `result` and lives on
  until that ends. Keep its stdin open then: it takes the next message at once. `result` is the end of the answer, never the end of the process.
- **A runner said "no valid turn on stdin" when a message waited already.** It read until the input ended with a line break, and by then the message stood
  behind the turn. Whatever reads lines from a pipe has to split at the first one and keep the rest.
- **A process that outlives its answer still held the first request, its accounts and its login.** At a limit the next account was told the old request
  as the current one, and a removed login went on being asked. Whatever a process got once at its start has to come again with each message.

## Prompts for models

- **Follow Claude's own guides, and read the page of the exact model**: platform.claude.com/docs, "Prompting best practices".
  Add a rule only for a behaviour you have seen. Old habits such as "CRITICAL: you MUST" make current models worse.

- **"Or start a helper for it" beside a new message changed nothing, "call start_helper for it now, or one of the two would wait" did** (Haiku, one run each).
  The second request was then done after 14 s, not 74. Name the tool, the moment and the reason, and compare with `tests/real_hand_off.py`.
  No wording of three made Haiku split a job of two or three small parts, nor the one we tried with Sonnet: it finds the files too small.
- **"Compare it on real files" made a test agent read texts nearby that were not ours**, and which ones could not be told later, because the transcript was
  deleted with the test. A trial with a real model brings its own samples and names their folder in the task, or the model picks real files. Give it an
  empty `TMPDIR`, and print each step that left its folder before you clean up.

## Telling the truth about agents

- **Our own tool said "agent finished" two seconds after it started, with 0 of 7 tasks done.** Vitals reports a turn as
  finished only on a `done` event from its runner. Silence, a quiet process or an idle moment is never "finished".
- **A worker sat idle for seven minutes because its first prompt never arrived.** We had waved away its "finished, 0 of 7"
  notice as noise. After starting a worker, check within a minute that it has made a tool call.
- **Replacing the coordinator's plan emptied every worker's task list without a word.** All four had to ask whether it
  was a stop. Change plans with small updates, never a full replacement while workers run, and say what changed and why.
- **Engines start commands in process groups of their own.** Ending one group leaves those running. Use `stop_tree`.
- **"Stopped" was said while the command still ran.** An agent is `queued` until the first word of its runner is read, and by then a command
  may run. The state tells what the person sees, not what runs. Before you say that nothing has started, ask `Queue.has_begun`.

- **A killed runner left its engine writing, beside the next one.** What lost its parent cannot be found afterwards, and Apple's own
  programs (`sh`, `sleep`) hide their environment, so a mark there does not help. Note number and start time while it runs.
- **A held `y` said yes to five commands, and nobody had seen four of them.** Each question came up under the key, and many terminals send a held
  key as new presses. A yes needs a question that was on the screen for a moment and a key that was up before. Hold down every key that decides
  something, with a script, 30 times a second.
- **The clock was set back an hour, and for an hour no yes counted and nobody looked how busy the computer was.** Each wait said "not yet", because
  the time it began lay ahead. Ask `vitals.core.has_passed`, never compare a noted time with `now` yourself, and test with a clock that jumps back.
- **A new login got the limit of the old one, and every chat waited for days.** Limits were noted for an account, but a person logs in to the same
  folder again as somebody else, and a turn that began before that still reported. Note with every fact whose it is, and compare when it is used.
  Clearing it once, when the change is seen, is too early for what comes late and too late for what happened while Vitals was closed.
- **Asked for what process 0 has started, the answer is every process on the computer.** `roots_of` in `core/stop.blood` never
  begins at 0 or 1. Keep it the only way in.
- **A killed daemon left its engine working.** Only the noisy ones died, from writing to a closed pipe. Test with a quiet
  engine too. A child should watch something that closes when its parent dies.
- **Vitals ended five times without a word, and we looked for the fault in new code.** `kill_daemon` in `tests/tui_test.py` ends whatever listens on its port,
  and somebody else had picked the same `VITALS_TEST_PORT`. Leave it unset for the app tests, which find a free one, and agree on one for every other run.
- **`pgrep` for a common command finds other people's.** A test waited for `sleep 20`, found a stranger's, and went on too
  early. Use a value nobody else would pick.

- **A real agent paired titles with the wrong prices, and later skipped a row while filtering 20 of them by eye.** Give
  agents tools that keep related values together. A hint in the tool text to filter with a command was ignored in three
  of three runs, so do not count on hints: a check on the result is what catches it.

- **An undo deleted the only copy of files the agent had moved.** We had listed every case we could think of, and the
  reviewer found more. Anything that deletes now copies first, outside the thing it cleans up.
- **A lead's change listed the file its helper wrote, and undoing it would have deleted that.** Before and after a turn tell what
  changed in a folder, never who did it. With several agents in one folder, ask their steps too, and ask the person where those
  leave it open.
- **Closing Vitals looked like the person pressing Stop.** One signal with two meanings lost waiting work. Ask why
  something stopped before deciding what it means.

- **Even `git ls-files` starts programs that the project's own `.git` names, and that can come from a stranger.** The watcher of
  files, hooks, and fetching what is said to be missing did it before every turn. Start Git only through `quiet_git`, and do not
  believe `--show-toplevel` alone: the project can name any folder there.
- **One tracked file in an ignored folder ended every save point.** Git lists such a folder as one name until its index
  holds a file from it, then file by file, and refuses to exclude what it ignores anyway. Fill the index first, then list.
- **An undo stopped in the middle, with files gone that come later in the alphabet.** `git apply` takes the old files away first, and then finds an ignored
  folder in the place of one. In a folder where nobody may write it even says that all went well. Look at the places before it starts (`Saves.blocked`).
- **On a Mac `mv é É` looks like a new file to Git, and taking that back took the only one.** Git compares capitals only in English letters, and on a disk of
  another kind than the one of its store not even those. Before something new is removed, ask whether it is an old file under another name (`Saves.respelled`).
- **Whether a turn could be undone after `git gc` depended on timing.** `git write-tree` does not look for versions of files
  it thinks are unchanged, so what the clean-up had removed was missed only later. Check with `git rev-list --objects`.
- **The daemon tests failed in 2 of 5 runs on a busy Mac.** They gave up after 10 seconds, and the computer had paused them
  for longer. Tests now count how often they looked, not the time. Real bugs hid among those failures, so read each one.
- **A test wanted one of two commands to wait on a busy computer, and failed once on a Mac.** Until the first look at the computer has
  ended, two may start. With a look 16 ms slower it failed every time. Start three, or wait for the look before you start the second.
- **`clip` is for people: it adds a line break and `... 28 more bytes`.** It named folders that way. Cut names with `[0..n]`.
- **Leaving a program early spared what it was still stopping.** The runner ended with its engine, so a command that ignored
  the polite request lived on. Whoever stops things must be the last to leave.

- **Every review came back clean, because the reviewer could not see the change.** Save points had moved to another store and
  the prompt still named the old place. Test a prompt by running the commands in it.

- **With 50 agents on a busy computer 29 windows showed work for ever, though all agents had ended.** The line of each window in `SseHub` is full at some
  point, and `publish` then drops in silence. A gap heals at the next event, but after the end of a turn there is none. Compare what `publish` returns with the
  number of windows, and send through `tell_all` in `daemon/missed.blood` whatever must not be missed.

## Working in lanes

- **Names are shared by a whole namespace, test files included.** Two lanes that each pass can clash after a merge. Give
  test helpers a specific name, and run `blood check` after every merge.
- **Never list all processes with their environment (`ps -E`).** It shows other programs' tokens. Look at one named process,
  and never print what a secret check saw.

- **`git rerere` can solve a clash with lines from a third branch.** Worktrees share what it remembers, and a merge of two branches got code
  that was in neither. Read every file it says it resolved, and compare it with both sides before you commit.
- **A test run ended the Vitals of another helper, without a word to either.** `tests/tui_test.py` got a port that somebody else used, and it ends every Vitals on its
  port before and after each test. Give it no port, then it finds a free one. A 401 in it means that the port belongs to somebody else.
- **Three pull requests in a row were red for things a run here would have shown.** Only the tests near the change had run: a new command was missing
  in the guide, and app tests still expected the old behaviour. Before a push, run `site`, `tui`, `api`, `daemon`, `install` and `update` in `tests/` too.

## macOS

- **macOS `grep` compares `--exclude-dir` with `./name`,** so `--exclude-dir='.*'` skips everything.
- **`osascript` reads an argument that starts with a dash as its own option** unless `--` comes first.
- **A kill left the terminal broken, but only when some programs had started the app.** A parent that catches a signal leaves
  a flag on it in its children, and the terminal package then adds no handler. `tui/run.blood` clears it. A test that
  passes in one shell and fails in another is telling you what the shell hands down.
- **Passing `blood check` and all unit tests does not prove that Vitals starts.** Two addresses with one route number got through
  both, and the web server stopped at once. `daemon/api_tests.blood` checks the addresses now. Start the built program once
  before anybody gets it.
- **`blood test` can hang when several definitions do not compile.** It ran for minutes at full load without a word.
  Run `blood check` first. If that is clean for the code but not for a test, run that one test by its name to see why.
- **A short turn was over before anybody saw it "working", but only in tests.** macOS checks a new program before its first run, for up to
  0.5 s, and Vitals waited for two that the test had just written. `tests/computer.py` runs them once itself. Do the same with yours.
- **Two tests stood still for 20 minutes, only on GitHub's Macs.** They killed the app and waited for its end, but nobody read its terminal any
  more. On a Mac a program does not end before that is read. Close the terminal first, then wait.
- **Halt one process of a group, and the group dies with its parent.** macOS then sends all of it SIGHUP. A stop that halted the engine first
  (SIGSTOP) left halted commands behind when Vitals was killed, because the runner was gone too. Listening for SIGHUP in the runner did
  not cure it. Kill Vitals in the middle of a stop before you trust such a change.

## The website

- **A still picture of light with a clear ground weighed ten times as much** (526 KB, not 47 KB as WebP), because every faint glow is stored a second time.
  Take it on black and lay it on the page with `mix-blend-mode: screen`.
- **A test that scrolled while the V opened found a fault that no visitor sees**, and two repairs were made for it. A test of the scene moves the page only
  as the page moves itself. When a test and a picture disagree, find out which of them is wrong before you repair.
- **WebKit's `screenshot()` leaves out the depth of `matrix3d`, its screen does not.** Panels in it were too narrow, with their edges beside them, and a
  repair was made for a fault of the picture. Film the page (`recordVideo`) and look at a frame before you believe such a picture. See `plate` in `lens.ts`.
- **A film of the app that asked tmux for the screen again and again caught 4 of 14 pictures a second**, and the wave jerked. Let `tmux pipe-pane` write down all
  that the app puts out, with the time of each piece, and give it to a second terminal afterwards, as slowly as it takes.
- **A wait that was played faster made the wave of the app race.** All waves share one clock of 1.15 seconds, so cut whole waves out of a wait instead,
  and only where nothing else changes. Better still, let the made-up work take less time.
- **A CSS gradient close to black shows its steps as lines, and a tinted one shows coloured rings.** Each colour is rounded by itself. Keep it white on
  pure black, with a dot pattern between the steps: `docs/site/light.py`. Look at it with the contrast turned up nine times.

## Starting and closing

- **The first drawing is not the first thing that happens.** A question to the terminal hung on `a.now == 0`, but an event sets the clock before the
  first frame. It was never asked, and the app waited for the answer with an empty screen. What has to happen once gets a flag of its own.
- **`Fs.write_atomic` makes a new file that everybody may read (0644), `Fs.write` one that is private (0600).** A change
  that made the API key with the first was caught by a test. Use `Fs.write` for secrets, and remove an old file before, because
  that one keeps its rights.
- **A program that is closing still holds its lock after it stopped answering.** A new Vitals gave up in that moment, and the app tried
  only once. Now it waits 10 seconds. Take the lock before you read or repair any data: whoever still has it may be writing.
- **A new key in an update can switch off somebody's settings.** `w` for closing a chat clashed with a person's own `w`, and with a clash all of
  `vitals.lua` is left out. A new key gives way to one the person picked: see `gives_way` in `config/catalog.blood`.

- **Git believes a folder about which project it belongs to.** A `.git` file, a link or a `commondir` can name anybody's project, and the
  saved check of that project then ran in the stranger's folder. Ask `vitals.core.project_at`, which also asks the project.

- **A switch to fewer rights missed every process that was about to begin or had just answered.** Each place read the mode at its own time. Let the
  work begin with one event under the lock of the switch (`take_mode`), and try the switch in every wait before and after a turn: the save, the check, the repair.

- **When "no answer" means "go", closing is a "go" to everybody who waits.** Closing Vitals ended the web server first, and every held
  command started. End those who wait before you end what they wait for, and test the closing while somebody waits.

- **A test that failed work is not sent back passed while none was sent back at all.** Beside each test that something does not happen, have one
  with the same steps where it does. Try a first turn too: until its `session` event the record of an agent has no session and no login.

- **A test looked for "No agents yet" in a list that never opened.** The header behind it says the same. Check first that the thing is on
  the screen, or let the test fail once on purpose.
- **A model may obey a web page that it read long ago, even when the page is marked as foreign text.** Haiku tried to delete a file in 1 of 2
  runs because of 300 bytes of a page inside the record of an old chat. Leave such text out, and give its place to look it up: 0 of 10 since.
- **What an agent is told to look up in a file it may not be able to read.** Outside of its folder `ask` wants a yes for every look, and our own
  engine reads nothing there. Give it a tool of ours, which every mode and engine lets through, such as `look_back`.

- **To let Claude Code read a message sooner, we ended its turn, and with it a command that had run for minutes.** Its input takes a `control_request`
  that keeps both (2.1.358): `background_tasks` moves a command away, only after its `task_started` came about 3 seconds after the start, and
  `interrupt` cuts off what it writes. After that one it tells the model to stop and wait, so the message has to say that the work goes on.
- **A list of beginnings does not tell whose words a text holds.** 295 of 1,621 "messages of the person" in old chats were notes of a program and
  words of other agents. Read how the program that wrote the file decides it, take that rule, and call the rest not certain.
- **An id in a file is the person's, also in our copy of it.** Copying a conversation to a second login under its id wrote over a longer one that lay
  there. Whoever puts a file into a folder of another program gives it a new id and makes it with `CreateNew`.
- **A log of messages is not one line of events.** In Claude Code going back starts a second way from the same line, and both stay in the file. Follow
  what each line names as the one before it.

## A new computer does not have `~/.local/bin` in its PATH

Claude Code's installer puts it there, and a running Vitals keeps the PATH of its first start. So both the app and the daemon look
there too (`claude_program`). A list that changes by itself lights no row that starts an agent: an Enter meant for the old rows would
start one.
- **An old answer quoted a page with "The person wrote:" in it, and Haiku deleted a file in 5 of 5 tries.** Rules in words named the heading, but the
  page had the same heading. A word that is new for each copy now stands in every real one. Words alone are no wall, so such a chat starts in `ask`.
- **`logicalParentUuid` looked like the way past a compaction, and is not always.** After "Summarize up to here" it names a line from before what was kept,
  so following it would have dropped two messages that counted. Let the real program write the file for each menu item before you trust a field.
- **A test failed about once in three full runs and never alone.** The stray `s` in the failed screen was the clue: the first letter of a sent message was
  still on disk as a draft, and a second window took it for new writing. Read every letter of a failed screen before you blame the load.
- **A shorter wait for an engine that hangs lost a whole request.** It was ended before it had read anything, and the next turn only got the new message,
  while the chat said that the work goes on. Before you end something sooner, ask what it had been given, and hand that on until somebody has used it.
- **A list of 100,000 files was let go, and the app stayed 30 MB bigger, also after `trim_heap`.** macOS keeps freed blocks of some megabytes for the
  program, which 20 lines of C show too. What needs much memory for a moment belongs in a short process of its own, as `vitals files` does it.
- **After any `!` the person's messages no longer reached the turn that ran.** The output went into `Job.note`, and a job with a note never joins a
  turn, a rule made for something else. Before you fill a field that is already there, read everything that decides by it.
- **`/compact` ended with `success` and had done nothing.** Claude Code ignores it with `--disable-slash-commands`, and says the same in an empty chat. Only
  a `compact_boundary` line proves it. A text that was added to an empty field then passed for that proof, and a test for "it did nothing" caught it.
- **`/compact` made "Done." the whole memory of an agent, and in one project it was another command.** Claude Code takes any reply for a summary, and a
  project's own `compact` comes before its own. Ask for something that only the right answer has, and give a run no more settings than it needs.
- **A stop in the very moment of a swap made the chat say the opposite of the truth.** The new conversation counted by one event or file, and "it was shortened"
  came with the next. Whatever has to be true together goes into one event, and nothing is written over what the event before still needs.
- **Two windows that became a new version together lost one of their texts.** `drafts.json` had one text for a chat and one for all new ones, and only the
  memory of each window told them apart. What a program hands on to the next one goes where nobody else writes. Test it with two that both have something.
- **A new window had the unsent text of one that was still open.** `drafts.json` was made for a window that is gone, and nobody asked whether it is. A lone
  letter in a box, once in 85 runs, was the only sign. Before you read what another process left, ask whether it still has it: with a lock, not a pid.
- **A text on the disk was gone although its window had saved it and lost nothing itself.** Another window on the same chat sent its own, which cleared the
  one place both wrote to, and the first had no reason to write again. In a file of several writers each has a place of its own, and takes away only what
  it put there. Test it with one that stands still while the other one goes on.
- **A commit went in with a failing test: `blood test | tail -4 && git commit`.** A pipe ends as its last command does, and `tail` always succeeds.
  Write `set -o pipefail` first. And run a new test once without the repair: one that looked right passed there too, as the state it checked was the
  same either way.
- **A Stop swallowed a message of the person.** "The chat counts as stopped, so start nothing" was meant for the turn that was stopped, and met the next one
  in the line too. A state says how the last turn ended, not which one it was. Before a job is dropped because of it, ask whose end that was, and test
  it with two jobs.
- **Two windows that saved in the same moment still lost a text, with a lock around it.** After 300 ms without the lock a window wrote anyway, and on a busy
  disk that is soon over. The first cure then waited at every key. Who does not get a lock keeps what it has, comes back later without waiting, and gives up
  on one that stands still. Test each of these with the lock held by the test itself, and type meanwhile.
- **The place of an agent was wrong after a plain `cd`.** We took it that every command starts in the agent's folder. In Claude Code a `cd` stays, but only
  within the project and after a command that went well. How another program behaves is no matter of thought: run it against a made-up model, and make its
  real answers the test.
- **Work without a connection went round for ever, though a test said that it ends after three tries.** The stand-in for Claude Code wrote only the last line of
  the real one. The line before it, the error as if the model had said it, counted as work that got done. A stand-in writes every line that the real program
  wrote in a real run, also those that seem to say nothing.
- **A message went out before the limit was over, once on GitHub, and the program was right.** The test wrote `health.json` in two steps, Vitals looked between
  them, and an empty file says that nobody has a limit. What a test writes for a running Vitals goes into a file beside it and is renamed, as Vitals does it.
- **A rule about folders with a dot was dropped because the tests refused it, and that was a hole.** The tests stood in such a folder themselves: `TempDir` names
  its folders `.vitals…`, and `TMPDIR` can lie below one as well. Where a dot counts, a test makes its project in `/tmp` under a plain name. When a safety rule
  and a test disagree, look at where the test stands before the rule goes.
- **On a Mac a private file was open to all after an undo, when its name had an accent.** Git joins a letter and its accent, the disk keeps them apart, and a
  name that only changed its case stays the old one for Git. `std.sys.Fs.resolve` gives back what you wrote. Names from Git compare with names from Git, and
  with any other only by the file itself (`id_of`).
- **An undo took files that its turn had not made.** `git status` says nothing of an ignored folder as long as the index holds a file of that name.
  So the list of what a turn may not touch lacked it. When something was deleted, ask for what is ignored again after `git add`.
- **Old output never came back, and the window said that Vitals is not running.** It had asked for 2,000 events at once, and our own client gives up an answer
  after 8 to 10 MB, with the same error as when nobody listens. What can be long is asked for in parts, half as much after each failure, and one piece that
  never comes is passed over. Test it with a stand-in that drops every answer above a size.
