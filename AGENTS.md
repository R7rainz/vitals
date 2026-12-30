# Rules for working on Vitals

Read this, then [docs/LESSONS.md](docs/LESSONS.md), before your first edit. Both are short.
Working on a lane? Also read [docs/PLAN.md](docs/PLAN.md) and [docs/CONTRACTS.md](docs/CONTRACTS.md).

## Goal

Vitals is a harness people talk to, like Claude Code or jcode: chat with an agent, let it lead others, let prompts run by
themselves, on little memory. Show the agent's own words and its real commands, diffs and output. Never retell them.
When a choice is unclear, pick what serves that.

## Loop

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check          # types, about a second
blood test           # changed tests
blood lint           # once, before a commit
./build.sh           # native binary in ./vitals
python3 tests/daemon_test.py   # the real program, from outside
```

Use `blood guide`, `blood guide std` and `blood map --sig 'http.*'` for exact signatures. Do not guess
an API: Blood is new and your training does not contain it.

## Code

- Smallest change that fully solves the task. No options or layers nobody asked for.
- One file, one job. Past about 400 lines, split it.
- Start each file with a `///` note: what it owns and what it must not do.
- Comment the reason, not the action.
- `core/event.blood` is the contract between processes. Change it only with every reader and writer, and docs.
- Input from a model, a web page or HTTP is untrusted. Use calls that fail, never ones that trap
  (`v.get_view(i)`, not `v[i]`).
- Secrets never appear in arguments, events, logs or errors.
- New logic with a branch, a loop or a parser gets a test beside it in `*_tests.blood`.

## Mistakes

Lost more than a few minutes to something? Add it to `docs/LESSONS.md` in the same commit:
what happened, why, what to do instead. One entry, three lines at most.

## Commits

Small, in the imperative, each one passing `blood check` and `blood test`. Never commit secrets.
A change that people who use Vitals will notice adds a line under "Unreleased" in `CHANGELOG.md`, in their words.
`main` only takes pull requests: work on a branch. The repository is public, so keep personal names, machine paths and
session ids out of files and commit messages.
