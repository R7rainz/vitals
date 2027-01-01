# Security

Please do not open an issue for a security problem. [Report it privately](https://github.com/R7rainz/vitals/security/advisories/new)
instead. Only the maintainers can read that. Say what an attacker needs, what they get, and how to see it.

Only the newest version gets fixes.

**What counts:** anything that lets somebody without the key in `~/.vitals/key` talk to Vitals, that shows a login or an API key,
that lets an agent say yes in the person's name, or that runs a command nobody asked for because of a name, a file or a web page.

**What is known and meant to be so:** an agent works with your rights in your folders. Vitals is not a sandbox. An agent with a shell can
read the key in `~/.vitals` and then do what you can do. See [Safety](README.md#safety).

## What was checked for 0.1.2

Agents can use MCP servers now, and a project can bring its own. Those start only after your `/trust`, and we attacked that question several
times, with made-up servers and settings: names that hide what really starts, passwords in odd places, lists too long for the window. What we
found is closed, but for two small gaps: a plain word after `--password` can stay readable with some launchers, such as `uvx`, and a yes also
counts when the lines of one very long server are cut in a low window. Real servers from the internet were not tried.

When you switch a chat to `plan` or `ask`, a turn that still runs ends in the old mode, and Ctrl+C ends it at once. After that the chat keeps
none of the wider rights, also when a command it left in the background ends later. That command itself may run on.

When the connection is lost, Vitals asks the address of your model whether it answers again. Only scheme, name and port go into that command, never a
password or token that stands in the address, because other programs of yours could read it there.

## What was checked for 0.1.1

Chats from jcode and Claude Code hold text that is not yours, such as a web page an agent once read. We attacked that part three times.
Before the repairs, a real Haiku tried to delete a file because an old page said so. Now a record of an old chat marks which words are
yours with a word that no page can know, and such a chat starts in `ask`, so it changes no file and runs no command without your yes. In
the same conversation of Claude Code there are no such marks, and only `ask` protects you. Other models than Haiku were hardly tried.

## What was checked before 0.1.0

We attacked Vitals ourselves in December 2026, on a Mac, with Claude Code 2.1.358. Nobody from outside has checked it yet. Every hole
we found is fixed in 0.1.0.

**Attacked with the running program, and it held or holds now:**

- The port: wrong keys, other web sites, forms, other names for this computer, odd addresses, two requests in one, wrong lengths, 60 MB at
  once and 1,500 open connections.
- Text that tries to steer your terminal, in names, answers, commands, results, branches and skills, in the app and on the command line.
- Projects that try to start something by themselves: with Claude settings, with Git settings, hooks and filters, and by saying that they
  belong to another project of yours. A project's Claude settings and Git filters count only after your
  `/trust`. In `ask` nothing that its Claude settings name runs, also after that. Vitals never starts its Git hooks. An agent that uses Git
  itself can start them.
- Who may open the data folder and the files in it.

**Only read, or covered by our usual tests:** which addresses the web tools may open, notifications, panes, undo and copies with links in
them, the way of an API key to its provider, the update, the installer, and what a project's Git settings can make Git LFS start.

**Not checked:**

- A computer with several users, with a real second account.
- Linux by hand. The tests run there.
- API keys with a real provider.
- The parts that Vitals builds on: Claude Code itself and its other versions, Blood, Git, `curl`, Chrome, and the picture reader of macOS, which
  opens pictures that an agent names.

## The download

The installer uses https only and compares a checksum. The checksum lies beside the download, so it finds a damaged file and **not a swapped
one**. Releases are not signed. Whoever can publish in this repository could publish a bad version. If that is too much trust for you,
[build it yourself](CONTRIBUTING.md).
