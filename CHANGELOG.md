# Changelog

What changed for people who use Vitals, the newest version first. In Vitals: `/changelog`.

## Unreleased

- `/close` takes a chat off the list and keeps everything in it. `/closed` finds it again. Agents can close their helpers once they have finished.
- `/deleted` brings back a chat you deleted, with all of its history. Deleted chats stay on your disk until you delete them for good there.

## 0.1.0 (2026-12-30)

The first version.

### New

- Talk to coding agents in your terminal, with a Claude Code login or an API key. You see their own words, commands, changes and output.
- Many chats at once. `Ctrl+G` shows all of them: who works, who is done and who needs you.
- `/team` lets an agent lead helpers. Each helper is a chat of its own that you can read and talk to.
- Vitals can run your project's own check after the work, and sends failed work back up to 3 times. `/review` lets a second agent look for faults.
- `/undo` takes back the files a message changed, in Git projects.
- `/automate` runs something again and again, and `/remind` comes back to it later. Both only while Vitals is running.
- Put your accounts in an order, and the work moves on to the next one when a limit is reached.
- Every step is saved when it happens. After a crash an agent can go on from the last finished one.
- Change colours, keys and the numbers at the top with `/settings`, or by asking an agent.
- Vitals says when a new version is out. `/update` shows what is new and installs it when you say yes.

### Not proven yet

- Linux. All tests pass there, but nobody has used it by hand.
- API keys. They work with a made-up service, and were never tried with a real one.
- Two real Claude Code logins, and a login made inside the app.
- Automations through a whole night, with a Mac that falls asleep.

An agent works with your rights, in your folders. Vitals is not a sandbox.
