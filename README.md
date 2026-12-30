<div align="center">

<img src="docs/media/vitals.svg" width="100%" alt="Vitals. Many coding agents, one terminal, and you see what each one is doing.">

[![test](https://github.com/R7rainz/vitals/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/R7rainz/vitals/actions/workflows/test.yml)
[![MIT licence](https://img.shields.io/badge/licence-MIT-2ee6a6?labelColor=000)](LICENSE)
[![written in Blood](https://img.shields.io/badge/written_in-Blood-ff5c6c?labelColor=000)](https://blood-lang.org)

**[Guide](https://r7rainz.github.io/vitals/)** · **[Start](#start)** · **[Contribute](CONTRIBUTING.md)** · **[What works today](docs/STATUS.md)**

</div>

You start one agent, then a second, then five. Now one of them has been waiting for your answer for twenty minutes, one is going in
circles, and you no longer know which tab was which.

**Vitals keeps a pulse on all of them.** Talk to an agent in your terminal, let it lead a team, and look up at any moment to see who
works, who is done and who needs you.

<img src="docs/media/demo.gif" width="100%" alt="A task is typed, the agent fixes and proves it. Then all agents on one screen: one asks which colour the logo should have, and gets its answer from there.">

<sub>The real app. The agents follow a script here, so that the recording is short.</sub>

## Check the vitals

At rest, on the same Mac, on the same afternoon. The lowest number wins.

| | First text on the screen | One window | Five windows |
|---|---:|---:|---:|
| **Vitals** | **18 ms** | **7 MB** | **17 MB** |
| jcode 1.12.0 | 92 ms | 37 MB | 82 MB |
| Claude Code 2.1.358 | 440 ms | 50 MB | 249 MB |

<sub>Middle of three runs on a busy computer, 2026-12-30, with nothing asked of a model. Vitals and jcode with empty profiles, their
background part already running. With a Claude login, Vitals runs Claude Code underneath while an agent answers, and that memory
comes on top. <a href="docs/PROOF.md">Measure it yourself, and see what proves each promise below</a>.</sub>

## What it does about the usual trouble

| | |
|---|---|
| **"What is it doing in there?"** | Every helper is a chat of its own. Open it, read its real commands and diffs, and talk to it |
| **"It says it is done."** | Give Vitals your project's check once. It runs after every change, and failed work goes back, up to 3 times |
| **"Oh no. Not that file."** | `/undo` takes back a turn in a Git project. Your branch and staged files stay as they are, and so does a file that changed since |
| **"Limit reached."** | Put your accounts in an order, and the work moves on to the next one |
| **"My laptop died."** | Every step is on the disk when it happens. One key lets a cut-off agent go on from where it was |
| **"It fell asleep at 90%."** | A Mac with its lid open stays awake while an agent works, and only then |
| **"Why is my fan so loud?"** | An agent that waits is a file, not a process |

## Start

You need a Mac with Apple silicon, or Linux with Clang 16 or newer, and a login to Claude Code or an API key.

```sh
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.26
git clone https://github.com/R7rainz/vitals && cd vitals
./build.sh
mkdir -p ~/.local/bin && ln -s "$PWD/vitals" ~/.local/bin/vitals
```

That installs [Blood](https://blood-lang.org), the language Vitals is written in, and builds Vitals, which takes a few minutes and is
quiet until it is done. The last line lets it start from any folder. Now go to a project and run `vitals`. It says whether you are
logged in, and helps when you are not.

`command not found: vitals`? Run `export PATH="$HOME/.local/bin:$PATH"`, and add that line to `~/.zshrc` (Bash: `~/.bashrc`), so that
new windows know it too.

> [!NOTE]
> Vitals is early, and so is Blood. There is no finished download yet. Once the first release is out, this one line replaces the
> four above: `curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh`

### Say something

```text
Read this project and tell me in ten lines what it does. Change nothing.
/team Add a dark mode. One of you builds it, one tests it, one reads it for mistakes.
/plan Move the login to its own page
/remind 20m check whether the build passed
```

`/` lists every command, and `Ctrl+O` shows every step an agent took. `Ctrl+G` shows all your agents, and there
`@Checkout page use the blue from the header` writes to the one of that name. Colours, keys, the numbers at the top: change them with
`/settings`, in a Lua file, or just tell an agent what you want. The **[guide](https://r7rainz.github.io/vitals/)** has the rest.

## How it works

```mermaid
flowchart LR
    you([you]) --> app[the app<br/>in your terminal]
    app <-->|this computer only,<br/>behind a key| daemon[Vitals<br/>keeps running]
    daemon --> disk[(every step,<br/>on your disk)]
    daemon -->|one short process<br/>for each turn| a[Claude Code]
    daemon --> b[an API]
```

Close the app and the agents go on. Kill all of it, and at the next start one key lets them go on from the last finished step.
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) tells the rest, and why.

## Safety

- An agent works with your rights, in your folders. **Vitals is not a sandbox.** Use one for code you do not trust.
- An agent needs your yes to save, change or delete something that runs later without you. That guards Vitals' own tools. An
  agent with a shell can still edit files, those of Vitals too.
- Stop ends what an agent started. A program that cuts itself loose on purpose, as some servers do, can go on after a crash of
  Vitals.
- Vitals listens on this computer only, behind a key. It never reads your Claude Code login, and API keys you add are in private files of their own, hidden in
  everything it saves or shows.

## Build it with us

Vitals is open to everybody. Fix a typo, try it on your Linux, or build the thing you miss.

- [CONTRIBUTING.md](CONTRIBUTING.md) takes you from nothing to a running copy
- [Good first issues](https://github.com/R7rainz/vitals/labels/good%20first%20issue) are small and explained
- [An idea or a bug?](https://github.com/R7rainz/vitals/issues/new/choose) Tell us. No code needed
- [AGENTS.md](AGENTS.md) and [docs/LESSONS.md](docs/LESSONS.md) are for the agents you bring along, and good reading for people too

## Licence

[MIT](LICENSE). Use it, change it, sell it, and keep the notice. Vitals contains parts of [Blood](https://blood-lang.org), which is
MIT too.
