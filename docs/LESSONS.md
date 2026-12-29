# Lessons

Mistakes and surprises met while building Vitals. Newest at the bottom of each section.

## Blood

- **`$` in a string interpolates.** A shell script inside a Blood string needs `$$i` for `$i`.
- **A runtime trap ends the process with status 101 and skips `defer`.** Never index untrusted data with `v[i]`.
- **`blood pkg add` prints missing grants and changes nothing.** Copy the printed `Dep` and `Grant` lines into
  `package.blood`, then run `blood pkg lock`.
- **The first `blood pkg` download of a package takes 30 to 60 seconds and prints nothing.** It is not stuck.

## Claude Code as an engine

- **A default start loads every plugin and connector.** Always pass `--strict-mcp-config`,
  `--setting-sources project` and `--disable-slash-commands`.
- **`--bare` looks ideal but ignores subscription logins.** It only accepts API keys.
- **`rate_limit_event` lines carry how full each limit window is.** Use them to switch account early.

## This Mac

- **Run builds and full test runs through `~/.jcode/scratch/bin/heavy`.** It queues them so the laptop stays cool.
