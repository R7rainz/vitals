# Vitals: the guide

For people who use Vitals. How it is built is in [ARCHITECTURE.md](ARCHITECTURE.md), and what works today in
[STATUS.md](STATUS.md).

- [Start](#start)
- [Talk to an agent](#talk-to-an-agent)
- [Commands](#commands)
- [Many chats at once](#many-chats-at-once)
- [Teams of agents](#teams-of-agents)
- [Things that run later](#things-that-run-later)
- [Check, review, undo](#check-review-undo)
- [Accounts](#accounts)
- [Settings](#settings)
- [Safety](#safety)
- [When something is wrong](#when-something-is-wrong)

## Start

You need a Mac with Apple silicon, `git`, and one of these (Linux on ARM is built too, but nobody has tested it yet): Claude Code, installed and logged in, or an API key.

```sh
curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh
cd your-project
vitals
```

The agent works in the folder you start in. Type what you want done and press Enter:

> The total on the invoice page is wrong when there is a discount. Fix it and show me that it works.

The same command updates Vitals later. To build it yourself instead, see the [README](../README.md#start).

## Talk to an agent

| You want to | Do this |
|---|---|
| Send a message | Enter |
| Start a new line | Alt+Enter |
| Say more while it works | Type and send. Your message waits and starts right after the turn |
| Stop it | Ctrl+C. What it did so far stays |
| See what it did | Ctrl+O, or click the row of bars. The same closes it |
| Close Vitals | Ctrl+C twice. Agents keep working, and the chat is there when you come back |
| Use single keys instead of typing | Esc. Then Space shows every key that works right now |
| Go back to typing | `i` or Enter |

Your messages have a ground of their own, so you can tell them from the agent's words. The time stands before them, or the day when it
was not today. Point at it to read when that was, the start of the answer and what it took, and click it to bring that message to
the top. Without a mouse: `{` and `}` go to the message before and after, and `/timeline` lists all of them and searches them. A window
under 72 columns has no times.

The top of the window is the monitor: the name of the chat, the pulse of all its work with the newest at the right, and the numbers: how
many agents ask you, work or failed, and the tokens this chat has used. A window under 30 rows has one row, without the pulse.

The last row says which model answers, how hard it thinks, and in which folder and branch, with the keys that matter now at the right.

Everything an agent does for one message is one row of bars, its pulse: a bar for each step, higher when it took longer. Blue looked at
something, green changed a file, violet ran a command, cyan is work with other agents, and red went wrong. Beside it stands what
happens now, and afterwards what it came to. Questions and failures always stand open. If you would rather see every step all the time:
`/settings work open`.

To copy, drag over the text with the mouse and let go. You get the text itself, without line breaks that only came from the width
of the window. Two clicks take a word, three a paragraph. Point at a block of code and click `copy` to get just that. Without a mouse:
`/copy` takes the last answer, `/copy code` its last block of code, `/copy chat` the whole chat. To select as your terminal does it, hold
Option while you drag (Shift on Linux).

A long text you paste shows as `[pasted 312 lines]` and is sent whole. Press Backspace to take it out, or move onto it and press Enter to
see all of it.

When the agent needs you, it asks in the chat, and a Mac notification tells you. Where a yes does something at once, such as
saving an automation, the question shows all of it. When it is longer than the screen, Enter reads on first and answers at the end. Answer `yes`, or press Esc and then `y`. Click the notification to open that chat.

## Commands

Type `/` in an empty box. The list shrinks while you type, and goes on to what a command can take: `/model o` already shows
`opus`. Enter does what the lit row says, Tab only completes, Backspace goes back a step, Esc puts the list away and keeps your text.
A slip such as `/modle` offers what you meant. What you use often stands on top, and Up brings the last command back. A click on the
model or the effort under the box opens the same list.

| Command | What happens |
|---|---|
| `/new fix the login page` | A new chat. With text, it starts right away. `/new` and a blank lists folders to start in |
| `/chats` | Go to another chat |
| `/model sonnet` | The model for this chat, from the next message. Alone it shows a list. `/model opus xhigh` sets both |
| `/effort high` | How hard it thinks: `low`, `medium`, `high`, `xhigh` or `max`. Shift+Tab goes through them |
| `/agent` | Name, model and effort of this chat on one screen, also for all new chats |
| `/helpers` | The helpers of this chat |
| `/pane` | A helper or another chat in a [pane of the terminal](#see-them-work-in-panes) |
| `/name Invoice bug` | Another name for this chat |
| `/timeline` | Your messages, to read again or go back to |
| `/team`, `/plan`, `/automate`, `/remind` | See below |
| `/copy` | Copies the last answer. `/copy code` and `/copy chat` too |
| `/automations` | What runs by itself: run it now, switch it off or on, delete it |
| `/review`, `/check`, `/undo` | See [Check, review, undo](#check-review-undo) |
| `/account` | Your accounts |
| `/settings awake false` | Every setting, to read and to change. `default` puts the usual value back |
| `/help` | Every key |

Skills and commands you already made for Claude Code are in the list too. Vitals looks in `.claude/skills`, `.agents/skills`
and `.claude/commands`, in your home folder and in the project.

**`/plan add a discount from 20 items on`** reads the code, writes a short plan with its risks, changes nothing and asks you to go
ahead.

## Many chats at once

Each chat is an agent of its own. One that waits for you is a file on disk without a process, so having many open costs little.

- `/new` starts another chat. `Ctrl+F` finds one by name, folder or what it is doing.
- After Esc, `e` opens and closes the list of chats, and `v` shows several side by side in a wide window.
- Up to 8 agents work at the same time, more wait for their turn. The setting is `slots`.
- Two agents in one folder could overwrite each other. Press Esc, then `n`, and pick "a copy of its own" for the new agent. It
  then works on its own Git branch. This needs a Git project.

## Teams of agents

**`/team build the export page with tests`** lets the agent plan the parts, start helpers for them and check the result. You can
also just ask in your own words: "use two helpers, one for the page and one for the tests".

- Every helper is a chat of its own. Open it, read what it does, and write to it.
- A helper can wait for others, for example a reviewer that starts when the page and the tests are done.
- The first agent leads. It is woken when its helpers are done, and only it notifies you.
- Stopping the lead stops its helpers.

### See them work, in panes

In Rex, tmux, WezTerm, Zellij and Kitty (with `allow_remote_control` and `listen_on` set), the helpers of the open chat get a pane of the
terminal beside it, two at a time. A pane is the whole app on that helper, so you can type to it. It closes a few seconds after the helper is
done, unless you used it. A helper that failed or asks you something keeps its pane.

- `/pane` opens a helper or another chat in a pane, and so does `P` in the list and in Ctrl+G. A pane you opened stays.
- `/settings panes ask` only tells you that a helper works, `off` does nothing by itself. `panes_most` is how many open at once.
- **Your terminal has no panes?** `/pane` offers to set up tmux. It shows the command, such as `brew install tmux`, runs it only after your
  yes, and then goes on in tmux with the same chat. `v` after Esc shows chats side by side without any of that.

## Things that run later

They run only while Vitals is running. It keeps running when you close the app. What was missed while the computer slept is
made up for with one run.

**`/remind 20m check whether the build passed`** wakes this chat again once. An agent may have 5 reminders open.

**`/automate every weekday at 9 look at new issues and sort them`** makes a job that comes back.

| When | Example |
|---|---|
| Again and again | `every 30m`, `every 2h`. From 5 minutes to 7 days |
| At a time | `daily 09:00`, `weekdays 09:00`, `mon,thu 18:30` |
| Once | `in 20m`, `at 18:30` |

A job can have a check that runs first and costs nothing, such as "only when there are new commits". The agent starts only when
the check says so. A job that fails 3 times in a row switches itself off and tells you.

## Check, review, undo

- **Check.** `/check` sets the command that proves work in this project, such as `npm test`. After each turn with changes Vitals
  runs it. When it fails, the agent gets the output and tries again, up to 3 times.
- **Review.** `/review` lets a second agent, which did not do the work, read the changes and look for faults.
- **Undo.** `/undo` takes back the files the last turn changed. It never touches your branch or what you staged, and it stops
  when you changed the same file since. It needs a Git project, and it cannot take back what a command did elsewhere.

## Accounts

Vitals works with your Claude Code logins and with API keys, also of services that speak the OpenAI format.

```sh
vitals login work      # adds a login with the name work, and opens the browser
vitals accounts        # lists them, and how full each one is
```

In the browser, choose the account you want to add. The same command with a name you already have logs that one in again. A login
that turns out to be one you have already is not added, because both would share one limit: log out of claude.ai in the browser
first, then try again.

`/account` shows the same list in the app, best first. When an account reaches its limit or its login runs out, work goes on with the
next one.

Vitals runs your own Claude Code and never reads its login. An API key you add is kept in a file only your user can read.

## Settings

Three ways, all the same: `/settings`, asking an agent ("make the accent pink"), or the file `~/.vitals/vitals.lua`:

```lua
vitals.model = "sonnet"
vitals.notify.done = false
vitals.theme.accent = "#7aa2f7"
vitals.keys.next = "l"
```

| Setting | What it does | Default |
|---|---|---|
| `slots` | How many agents work at once, 1 to 64. After a restart of Vitals | 8 |
| `model`, `effort` | For new agents | the account's own |
| `awake` | A Mac does not fall asleep while an agent works. A closed lid still puts it to sleep | true |
| `hints` | The line of keys at the bottom | true |
| `work` | What an agent did for each message: `closed` behind one row, or `open` with every step | closed |
| `panes` | Helpers in panes of the terminal: `auto` opens them, `ask` only tells you, `off` does neither | auto |
| `panes_most` | How many such panes at once, 1 to 6 | 2 |
| `notify.need`, `notify.failed`, `notify.done` | Notifications when an agent asks, fails or finishes | true |
| `notify.helpers` | Helpers notify too, not only their lead | false |
| `theme.*` | Colours, as `#RRGGBB` | see `/settings` |
| `keys.*` | Keys, one character, `tab` or `space` | see `/settings` |

## Safety

- An agent works with your rights in your folders. Vitals is not a sandbox. Use one for code you do not trust.
- Vitals asks you before one of its own tools saves, changes or deletes something that runs later without you. An agent with a
  shell can still edit files, those of Vitals too.
- Such a question shows everything to the letter. A character you could not see is written as its code, such as `\u{200d}`.
- Stop ends what an agent started. A program that cuts itself loose on purpose, as some servers do, can go on after a crash of
  Vitals. Look for it before you send the prompt again.
- Vitals listens on this computer only, and every request needs a key.
- Your API keys are replaced by a stand-in in everything Vitals saves or shows.

## When something is wrong

| What you see | What to do |
|---|---|
| "Vitals is not running" | Press Esc, then `S` to start it again. No chat is lost |
| "1 agent was cut off" | The computer or Vitals stopped in the middle. Press Esc, then `o` to go on with this one or `C` for all. It is your choice, because the last step may run twice |
| A login ran out | `vitals accounts` names it, and `vitals login` with that name logs it in again |
| "Port ... belongs to a Vitals with another data folder" | Start with `vitals --port 7900` or another free number |
| Undo says it cannot | Usually you or another agent changed the same files later. It says why, and changes nothing |
| Anything else | [Open an issue](https://github.com/R7rainz/vitals/issues). Say what you did, and leave out keys and private code |

Everything Vitals keeps is in `~/.vitals`. Copy that folder to back it up, but share it with nobody: your API keys are in it.
