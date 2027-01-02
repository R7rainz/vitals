<div align="center">

<img src="docs/media/vitals.svg" width="100%" alt="Vitals. Many coding agents, one terminal, and you see what each one is doing.">

[![test](https://github.com/R7rainz/vitals/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/R7rainz/vitals/actions/workflows/test.yml)
[![MIT licence](https://img.shields.io/badge/licence-MIT-83e8c3?labelColor=000)](LICENSE)
[![written in Blood](https://img.shields.io/badge/written_in-Blood-ff5c6c?labelColor=000)](https://blood-lang.org)

**[Website](https://r7rainz.github.io/vitals/)** · **[Guide](https://r7rainz.github.io/vitals/guide/)** · **[Start](#start)** · **[Contribute](CONTRIBUTING.md)** · **[What works today](docs/STATUS.md)**

</div>

You start one agent, then a second, then five. Now one of them has been waiting for your answer for twenty minutes, one is going in
circles, and you no longer know which tab was which.

**Vitals keeps a pulse on all of them.** Talk to an agent in your terminal, let it lead a team, and look up at any moment to see who
works, who is done and who needs you.

<img src="docs/media/demo.gif" width="100%" alt="One message is typed, and the agent starts four helpers. They stand at the top with what they do and how far they are, such as 2 of 5. One asks in orange whether it may change two old tests, gets a yes, and all go on.">

<sub>The real app. The agents follow a script here, so that the recording is short.</sub>

## Check the vitals

The same Mac, the same morning, little else running. The lowest number wins.

| At rest | First text on the screen | One window | Five windows |
|---|---:|---:|---:|
| **Vitals** | **18 ms** | **7 MB** | **19 MB** |
| jcode 1.12.2 | 31 ms | 41 MB | 75 MB |
| Claude Code 2.1.358, no add-ons | 103 ms | 55 MB | 279 MB |

| 50 agents at work, 20 commands each | Time | Most memory | Processor time | First word in an open chat, one agent |
|---|---:|---:|---:|---:|
| **Vitals** | 13.7 s | **432 MB** | **30 s** | 140 ms |
| jcode 1.12.2 | **13.0 s** | 533 MB | 77 s | **24 ms** |

<sub>An M5 with 16 GB, 2027-01-02. Middle of ten runs at rest and three at work, with a made-up model that answers at once. The
background part of Vitals and jcode runs already, the first start takes 33 and 988 ms. With a Claude login, Vitals runs Claude Code
underneath while an agent answers or waits for your yes, and that memory comes on top.
<a href="docs/PROOF.md#what-came-out">All numbers, also where Vitals is slower, and how to measure it yourself</a>.</sub>

## What it does about the usual trouble

| | |
|---|---|
| **"What is it doing in there?"** | Every helper is a chat of its own. Open it, read its real commands and diffs, and talk to it |
| **"It says it is done."** | Give Vitals your project's check once. It runs after every change, and failed work goes back, up to 3 times |
| **"Oh no. Not that file."** | `/undo` takes back a turn in a Git project. Your branch and staged files stay as they are, and so does a file that changed since |
| **"Limit reached."** | Put your accounts in an order, and the work moves on to the next one |
| **"My laptop died."** | Every step is on the disk when it happens. One key lets a cut-off agent go on from where it was |
| **"It fell asleep at 90%."** | A Mac with its lid open stays awake while an agent works |
| **"Why is my fan so loud?"** | An agent that is done is a file, not a process |

## Start

You need a Mac with Apple silicon and macOS 15 or newer, or Linux with glibc 2.34 or newer (such as Ubuntu 22.04 or Debian 12), and a
login to Claude Code or an API key.

```sh
curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh
```

Now go to a project and run `vitals`. It says whether you are logged in, and helps when you are not. The same line updates Vitals, and so
does `/update` in the app.

`command not found: vitals`? Run `export PATH="$HOME/.local/bin:$PATH"`, and add that line to `~/.zshrc` (Bash: `~/.bashrc`), so that
new windows know it too.

> [!NOTE]
> Vitals is early, and so is [Blood](https://blood-lang.org), the language it is written in. Would you rather build it yourself?
> [CONTRIBUTING.md](CONTRIBUTING.md) shows how.

### Say something

```text
Read this project and tell me in ten lines what it does. Change nothing.
/team Add a dark mode. One of you builds it, one tests it, one reads it for mistakes.
/plan Move the login to its own page
/remind 20m check whether the build passed
```

`/` lists every command, and `Ctrl+O` shows every step an agent took. `Ctrl+L` opens the list of your agents. `Ctrl+G` shows what
each one does, and there `@Checkout page use the blue from the header` writes to the one of that name. Themes, keys, numbers: change
them with `/settings`, in a Lua file, or just tell an agent what you want. The **[guide](https://r7rainz.github.io/vitals/guide/)** has the rest.

## How it works

```mermaid
flowchart LR
    you([you]) --> app[the app<br/>in your terminal]
    app <-->|this computer only,<br/>behind a key| daemon[Vitals<br/>keeps running]
    daemon --> disk[(every step,<br/>on your disk)]
    daemon -->|one process<br/>for each turn| a[Claude Code]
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

## Credits

Vitals is made by [R7rainz](https://github.com/R7rainz) with the help of AI agents, and written in [Blood](https://blood-lang.org). It runs
[Claude Code](https://claude.com/product/claude-code) with your login or key, and is a program you talk to, like Claude Code and
[jcode](https://github.com/1jehuang/jcode). It does not belong to Anthropic and is not endorsed by it. The website names whose
[work it uses](https://r7rainz.github.io/vitals/).

## Licence

[MIT](LICENSE). Use it, change it, sell it, and keep the notice. Vitals contains parts of [Blood](https://blood-lang.org), which is
MIT too. The website uses work of others under licences of their own, such as its fonts and GSAP:
[docs/site/web/THIRD-PARTY-NOTICES.md](docs/site/web/THIRD-PARTY-NOTICES.md).
