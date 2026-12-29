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

## Claude Code as an engine

- **A default start loads every plugin and connector.** Always pass `--strict-mcp-config`,
  `--setting-sources project` and `--disable-slash-commands`.
- **`--bare` looks ideal but ignores subscription logins.** It only accepts API keys.
- **`rate_limit_event` lines carry how full each limit window is.** Use them to switch account early.

## Telling the truth about agents

- **Our own tool said "agent finished" two seconds after it started, with 0 of 7 tasks done.** Vitals reports a turn as
  finished only on a `done` event from its runner. Silence, a quiet process or an idle moment is never "finished".
- **A worker sat idle for seven minutes because its first prompt never arrived.** We had waved away its "finished, 0 of 7"
  notice as noise. After starting a worker, check within a minute that it has made a tool call.
- **Replacing the coordinator's plan emptied every worker's task list without a word.** All four had to ask whether it
  was a stop. Change plans with small updates, never a full replacement while workers run, and say what changed and why.
- **Engines start commands in process groups of their own.** Ending one group leaves those running. Use `stop_tree`.

## This Mac

- **`macwatch` can be switched off by another chat.** Check `macwatch status` before each worker, not once.

- **Run builds and full test runs through `~/.jcode/scratch/bin/heavy`.** It queues them so the laptop stays cool.
