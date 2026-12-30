# Changelog

What changed for people who use Vitals, the newest version first. In Vitals: `/changelog`.

## Unreleased

- Go on with a chat from jcode or Claude Code. `vitals resume` and `/resume` show those chats beside your own, with branch, messages and size. Enter brings a copy here, with all of its history, and the original stays as it is. Such a chat starts in `ask`: it asks you before it changes a file or runs a command, until you press `Shift+Tab`. One from Claude Code goes on as the same conversation when its login is an account here.
- The top of a chat shows the mail address of the login it works with, next to its limits. `/account` and `/usage` show it for each login. It is saved nowhere, and `/widgets account` hides it. If you chose your own numbers with `/widgets` before, switch `account` on there.
- Log in to another Claude account when yours is used up, and your chats go on with it, also when you did that in a terminal or while Vitals was closed. Before, the new login could be taken for used up as well, and everything waited for days.
- When work moves on to another account, the chat says that it is a login: "Goes on with the login work, because the login main is used up until 15:40".

## 0.1.0 (2026-12-30)

The first version, for Macs with Apple silicon and for Linux.

### What it does

- Talk to coding agents in your terminal, with a Claude Code login or an API key. You see their own words, commands, changes and output.
- Run many chats at once. `Ctrl+G` shows all of them: who works, who is done and who needs you.
- Choose how much an agent may do, with Shift+Tab or `/mode`. In `auto` it works by itself. In `plan` it reads, changes nothing and shows you a plan, and carries it out after your yes. In `ask` it waits for your yes before each file it changes and each command it runs.
- `/undo` takes back the files a message changed, in Git projects.
- Let Vitals run your project's own check after the work. Failed work goes back to the agent, up to 3 times. `/review` lets a second agent look for faults.
- `/team` lets an agent lead helpers. Each helper is a chat of its own that you can read and talk to.
- Put your accounts in an order, and the work moves on to the next one when a limit is reached.
- Every step is saved when it happens. After a crash an agent can go on from the last finished one.
- Your own programs go first. While the computer is busy, the agents take turns.
- A project's own Claude settings and Git filters count only after you say `/trust`. In `ask` those settings never count.
- `/close` takes a chat off the list and keeps everything in it. `/closed` finds it again. Agents can close helpers that have finished, but never one you used yourself.
- `/deleted` brings back a chat you deleted, with all of its history.
- `/automate` runs something again and again, and `/remind` comes back to it later. Both only while Vitals is running.
- Change colours, keys and the numbers at the top with `/settings`, or by asking an agent.
- Vitals says when a new version is out. `/update` shows what is new and installs it when you say yes.

### Before you start

- Vitals is early. So is Blood, the language it is written in, which calls itself pre-alpha. Expect faults, and keep your work in Git.
- Vitals was made with the help of AI agents.
- An agent works with your rights, in your folders. Vitals is not a sandbox.

### Not proven yet

- `plan` and `ask` in long work, and with other models than Haiku. We tried each of them once, on small tasks.
- Linux by hand. The tests pass there, but nobody has used it.
- API keys with a real provider. They work with a made-up one.
- Two real Claude Code logins, and a login made inside the app.
- Automations through a whole night, with a Mac that falls asleep.
- An update from one real release to the next.
- Its safety, by somebody from outside. So far only we have attacked it.

[What works and how it was checked](https://github.com/R7rainz/vitals/blob/main/docs/STATUS.md). [What we attacked and what we did not](https://github.com/R7rainz/vitals/blob/main/SECURITY.md).
