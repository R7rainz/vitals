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

## Claude Code as an engine

- **A default start loads every plugin and connector.** Always pass `--strict-mcp-config`,
  `--setting-sources project` and `--disable-slash-commands`.
- **`--bare` looks ideal but ignores subscription logins.** It only accepts API keys.
- **`rate_limit_event` lines carry how full each limit window is.** Use them to switch account early.

## This Mac

- **Run builds and full test runs through `~/.jcode/scratch/bin/heavy`.** It queues them so the laptop stays cool.
