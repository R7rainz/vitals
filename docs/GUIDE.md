# Vitals: the guide

Talk to coding agents in your terminal, see what each one does, and let them work in teams or by themselves.

Vitals is early. See [what works today](STATUS.md) and [how it is built](ARCHITECTURE.md).

**Use it**

- [Start](#start)
- [Prompts to start with](#prompts-to-start-with)
- [Talk to an agent](#talk-to-an-agent)
- [Many chats at once](#many-chats-at-once)
- [Teams of agents](#teams-of-agents)
- [Things that run later](#things-that-run-later)
- [Check, review, undo](#check-review-undo)
- [Your MCP servers](#your-mcp-servers)
- [Accounts](#accounts)
- [In scripts](#in-scripts)

**Look it up**

- [Commands in a chat](#commands-in-a-chat)
- [Commands in the terminal](#commands-in-the-terminal)
- [Keys](#keys)
- [Settings](#settings)
- [Safety](#safety)
- [When something is wrong](#when-something-is-wrong)

## Start

You need a Mac with Apple silicon and macOS 15 or newer, or Linux with glibc 2.34 or newer (such as Ubuntu 22.04 or Debian 12), `git`, and
one of these: Claude Code, installed and logged in, or an API key. Nobody has used it on Linux by hand yet.

```sh
curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh
```

It checks the download and puts two programs into `~/.local/bin`, nothing else. Would you rather build it yourself?
[CONTRIBUTING.md](../CONTRIBUTING.md) shows how.

If your terminal says `command not found: vitals`, run this, and add the same line to `~/.zshrc` (Bash: `~/.bashrc`), so that new windows
know it too:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

### Your first chat

```sh
cd your-project
vitals
```

The first start says whether you are logged in, and lets you log in or add a key right there. Then it offers three things to begin with: have
the project explained, find something to fix, or make Vitals yours. The arrows choose, Enter starts. Or just type.

The agent works in the folder you start in. Type what you want done and press Enter:

> The total on the invoice page is wrong with a discount. Fix it and show me that it works.

```text
  Invoice total

  The total on the invoice page is wrong with a discount. Fix it and show me that it works.    12:03


  The discount was taken off twice, in the list and again in the total. Now it counts once.

  Read 2 files, changed 1, ran 3 commands                                                        38s

  invoice.py                                                                                   +1 -1
  proved    npm test passed


  What next?
  ⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤

  auto   opus 5.6   shop   main                        / commands    Ctrl+L agents    Ctrl+O work
```

1. **Watch it.** The line under your text beats once for each step of the agent. Ctrl+O shows the steps: every command, every changed line.
2. **Say more.** Type while it works. Your message waits and starts right after.
3. **Take it back.** `/undo` puts the changed files back as they were.

### With an API key

Start `vitals`, type `/account` and press Enter twice, then press `n` and choose API key. More in [Add an API key](#add-an-api-key).

### Update

Vitals looks for a new version once a day while the app is open, and says so once: `Vitals 0.2.0 is out  /update`.

`/update` shows what is new since your version. Enter and then `y` installs it. Vitals takes no yes from an agent. But an agent works with
your rights, so this prevents an accident, not an agent that wants to get around it. While an agent works, Vitals waits until it is done,
as long as the app stays open. Then the app opens again in the same chat, with what you had typed. If the download fails, your version
goes on and Vitals says why. `/changelog` shows what changed in your version and before.

In a terminal, `vitals update` does the same and `vitals update --check` only looks. There, Vitals is not restarted while an agent works:
run `vitals restart` when it is done, then close the app and open it again.

Did you build Vitals from source? Then `/update` shows what is new and the line that updates it:
`git pull && ./build.sh && ./vitals restart` in the folder of Vitals.

## Prompts to start with

Copy one, change the names to yours and send it. Each says what should be different afterwards, where, and how to tell that it works.

### Get to know a project

> Read this project and tell me in ten lines what it does, how to start it, how to test it, and what I should know before I change anything. Change nothing.

> Show me the way of one order through this code, from the click to the database, with the file and line of each step. Change nothing.

### Fix something

> The total on the invoice page is wrong with a discount above 100. Find the cause, fix it there, add a test that fails without the fix, and leave the other pages as they are.

> The tests fail since yesterday. Find the commit that broke them and tell me why, before you fix it.

### Build something

`/plan` in front shows you a plan first, and nothing changes until you say yes.

> /plan Add an export button to the orders page. It saves the rows I see as a CSV file that opens in Excel. Add no new libraries.

> Make the start page look like the picture I attached. Keep the texts. It is done when it matches the picture on a computer and on a phone, and you have shown me both.

### Let a team do it

> /team Add search to the shop: one helper for the server, one for the page. Agree on the format first, and have it tested as a whole at the end.

> Check this project with three helpers: one for security, one for speed, one for missing tests. Change nothing. It is done when I have one list, the worst first, each point with its file, line and proof.

### Let it run by itself

You see each of these before it is saved, and say yes or no.

> /automate every weekday at 9: look at the issues that are new since yesterday, sort them by how urgent they are, and tell me the three to look at first.

> /automate every 2h, only when there are new commits: run all tests, and tell me only when something fails.

> /remind 30m check whether the release went through

### Make Vitals yours

**`/setup`** lets an agent look at your project and offer the three changes that would help you most. With a wish it makes just that change.

> /setup calmer colours that fit my terminal, and notifications only when an agent asks me something

> /setup a helper called tester with a small model, which runs the tests and reports only what fails

> /setup make a skill from what we just did, so that next time I only have to type its name

> /setup I want to spend less. Look at how I work and tell me what to change

Agents know how from a built-in skill called `setup`. You can also just ask for a change in your own words.

### What makes a prompt good

| Say | Instead of | Better |
|---|---|---|
| What should be different | "Improve the login" | "After three wrong passwords, wait a minute" |
| Where | "in the app" | "on the settings page" |
| How to tell that it works | "make sure it works" | "the login test passes, and show me a picture" |
| What must stay | nothing | "add no new libraries" |

One task for each message. For the next one, start another chat with `/new`. `/improve` in front of your text tells you what is
missing before you send it.

## Talk to an agent

### What is where

| Place | What you see |
|---|---|
| The first row | The name of the chat, and at the right how many agents ask you something |
| Under it | [The helpers of this chat](#watch-the-helpers-and-talk-to-them), while they work |
| The middle | What was said. Your messages are bold and in colour, with their time at the right |
| The text field | Where you type. The line under it beats while the agent works, and is flat when it rests |
| The last row | The mode, the model, how hard it thinks, the folder and the branch, and the keys that matter now. Once you know the commands, the login this chat uses and its limit stand there instead of the keys |
| The left side | [Your agents](#see-all-of-them), when you open the list with Ctrl+L |

### Send, wait, stop

| You want to | Do this |
|---|---|
| Send a message | Enter |
| Start a new line | Alt+Enter, or `\` at the end of the line and then Enter |
| Say more while it works | Type and send. It reads your message after its current step, does what you ask, and goes on where it was. A command that runs goes on in the background meanwhile |
| Name a file | [`@` and some letters](#name-a-file-of-the-project) |
| Run a command yourself | [`!` and the command](#run-a-command-yourself) |
| Stop it | Ctrl+C. What it did so far stays |
| Have it read your message now, also while it thinks for long | Send it, then Ctrl+C once. Only what it thinks at that moment is cut off. Then it goes on with its work, and so do the helpers |
| See what it did | Ctrl+O, or click the row that sums it up. The same closes it |
| Go on with work that stopped halfway | `/continue` |
| Close Vitals | Ctrl+C twice, or `/quit`. Agents keep working, and the chat is there when you come back |
| Use single keys instead of typing | Esc. Then Space shows every key that works right now |
| Go back to typing | `i` or Enter |

### Read what it did

What an agent did for one message is one quiet row, such as "Read 2 files, changed 1, ran 3 commands", with the time it took. While it works, the
row says what happens now. Ctrl+O opens the steps, each with a word that says what it was:

| The step | Words |
|---|---|
| looked at something | `read` `found` `opened` |
| changed a file | `changed` `wrote` |
| ran a command | `ran` |
| worked with other agents, or used another tool | `used` |
| went wrong | `failed`, in red |

```text
  Fix the discount.                                                                            12:20

  found     discount   in src                                                                     1s
  read      invoice.py
  changed   invoice.py                                                                         +1 -1
            -    return total - discount - discount
            +    return total - discount
  ran       Run the tests   npm test                                                              4s
            12 passed
```

Under the answer stand the files that changed, each with its new and gone lines, and what the [check](#check) of your project said.

The line under the text field is the agent's heartbeat: a beat for each step, the newest at the right, and higher when the step took longer. It moves
only when something happened. While an agent waits for its helpers, you see theirs.

While an agent works, the last row of the chat says what happens now: that it starts, waits for the model, thinks, writes, or which step runs, and for how
long. The wave before it rolls while something goes on, and lies flat while it only waits: for a free place, or for the next try. A small one also
stands beside every agent at work in the lists, and at the top while you scroll up. `/settings motion false` keeps it still.

When the model does not answer, it says so and when the next try comes. When it says nothing for two minutes and
is still there, the wave lies flat and the row says "Quiet for 2m 5s, still running". Only when nobody can tell any more whether it lives, the row says "No sign of
life". Ctrl+C stops the turn, and you can send your message again. It also stops the helpers at work, and the row says how many.

Questions and failures always stand open. If you would rather see every step all the time: `/settings work open`.

### When it needs you

The agent asks in the chat, and a Mac notification tells you. Click the notification to open that chat. Type your answer, or press Esc and
then `y` when a yes is enough.

Where a yes does something at once, such as saving an automation, the question shows all of it. When it is longer than the screen, the row over
the box says so, as in "↓ 24 more lines of this plan. Enter reads on". A yes counts only once you have seen the end. Whatever else you write
goes to the agent, and under the question stands "Nothing was changed".

In the first 0.7 seconds after such a question came up a yes does not count, because it was meant for something else. A key that you hold down
says yes once, and not to the next question too.

Afterwards such a question is one row, as in `You said yes: npm test`. Click it to see all of it again, or press Esc, go there with the arrow
keys and press Enter.

### Say it better

**`/improve make the page faster`** checks what you wrote, sets it out with places to fill in, and says what is missing. Nothing is sent until you
press Enter.

### Auto, plan or ask

A chat is in one of three modes. The first word in the last row says which, and Shift+Tab changes it. `/mode plan` does the same.

| Mode | What the agent does |
|---|---|
| `auto` | Works by itself |
| `plan` | Reads, searches and thinks, and changes nothing. A question gets an answer, and work gets a plan first |
| `ask` | Works, and asks you before each file it changes and each command it runs |

**`ask` is for a delicate place**, such as a live server or files you cannot get back. It asks several times even for a small task, so nobody would
want to work an hour like that. For everything else take `plan`, where you say yes once, or `auto`.

Under a plan the agent asks whether to carry it out. Type `yes`, or press Esc and then `y`: the chat goes back to `auto` and works with that
plan. Whatever else you write is what you want changed in it.

- **It counts from your next message.** A turn that runs now ends as it began. Until then the last row says `auto, then plan`. An agent that has answered and only waits for a
  command goes on after that in the new mode, when the new one allows less.
- **A message never gets more freedom than the mode you saw when you sent it.** That holds also when it waits for a running turn, for an account or
  for the connection, and when you pick another mode meanwhile. After a stop or a crash you start the work again yourself, with a message or with
  `o`. Then the mode of that moment counts, also for what the agent had not read yet.
- **Each chat has its own mode**, and its helpers work in the same one. New chats start as `/settings mode` says.
- **What one agent asks of another gets no more freedom than the agent that asks.** While a turn runs in `ask`, whoever it writes to asks you too.
  A reminder and the results of helpers wake a chat in the mode it has then.
- **In `plan` the tools that change something are taken away**: writing files, running commands, starting helpers, settings, automations and
  reminders. So the agent cannot run your tests or look into the history of Git either.
- **Only you change the mode.** No tool of an agent can. An agent in `auto` works with your rights though, so Vitals cannot stop one that
  goes around its tools.

In `ask` the question shows the command, or the file and the text that changes. Answer `yes`, or press Esc and then `y`, and the same turn goes
on. Anything else is a no: that step does not run, and the agent reads what you wrote. A message from before the question is read after your
answer, also when you press Ctrl+C.

A long text is cut in the question, and it says so. Ctrl+O shows the step above with more of it, up to about 32,000 characters. Of a change that is
longer it shows nothing. Say no to that one and ask for smaller steps.

**The question also says what you would not see from that**: that the text changes everywhere in the file, and in how many places. That a file
is there already and gets replaced as a whole, or emptied. That a link leads to another file, or that the file is outside the project. That a command goes on
in the background, or runs without the sandbox of Claude Code. And whatever else the step was given that Vitals does not know.

- **Every command asks**, also one that only looks, and also one that the project's own Claude Code settings allow.
- **Every command starts in the project's folder.** A `cd` counts only inside its own command, so an earlier one cannot move a later one elsewhere.
- **The settings that a company puts on your computer for Claude Code** (managed settings) count in every mode, also here. A hook in them could say yes
  in your place. Nobody has tried that yet.
- **Nothing that the project's Claude Code settings name runs in `ask`**, also when you trust the project. A hook could say yes in your place, and
  other settings there can start a program beside the command you saw. So a formatter that the project starts after each change does not run
  either. In `auto` and `plan` these settings count once you trust the project, and its hooks run by themselves.
- **You also miss what is useful in them**: the project's variables (`env`), its model and its style. The project's rules for single files and the
  `CLAUDE.md` of deeper folders do not arrive by themselves.
- **What the project forbids does not count either.** When its settings say that no agent may read `.env`, an agent in `ask` still can, and
  reading does not ask you.
- **After `/trust` the project's Git filters can run without a question**, when a helper gets a copy of its own. They belong to Git and not to
  the Claude Code settings. See [Safety](#safety).
- **The project's files still decide what a command means**, such as what `npm test` does. The question shows the command, not what is behind it.
- **Reading, searching and web pages do not ask**, and neither does starting a helper. The helper asks you itself.
- **While it waits for your answer other agents go on.** It does not count as one of the agents at work, unless more questions are open than
  `slots` allows agents. Its turn is still running, so the Mac stays awake for it, and Ctrl+C stops it.
- **After your answer it goes on at once**, also when 8 agents work already. The one place more for your own messages is taken then, so your next
  message may wait until an agent is done.

In `auto`, Claude Code itself may hold back a step that looks too risky. That step says `REFUSED`, with the reason.

**`/plan add a discount from 20 items on`** asks for one plan without another mode. There the agent is only told to change nothing.

### Model and effort

`/model` and `/effort` show what there is to choose. `/model opus xhigh` sets both. It counts from
your next message, for this chat only. For all new chats, use `/agent`.

| Choose | For |
|---|---|
| `opus` | The strongest, for hard work |
| `sonnet` | Strong and quick, for most work |
| `haiku` | The fastest, for small things |
| `low` | Quick and cheap |
| `medium` | Everyday work |
| `high` | Thinks longer, for hard problems |
| `xhigh` | Thinks much longer |
| `max` | As long as it takes. Costs the most |

### Find your way in a long chat

Your messages are bold and in colour, with the time at the right, or the day when it was not today. Point at the time to read when that was, the start of
the answer and what it took. Click it to bring that message to the top. A window under 64 columns has no times.

Without a mouse, `/timeline` lists all of your messages and searches them. After Esc, `{` and `}` go to the message before and after, `/`
searches this chat, and `g` searches every chat.

### Copy

Drag over the text with the mouse and let go. You get the text itself, without line breaks that only came from the width of the window. Two
clicks take a word, three a paragraph. Point at a block of code and click `copy` to get just that.

Without a mouse, `/copy` takes the last answer, `/copy code` its last block of code, `/copy chat` the whole chat. To select as your
terminal does it, hold Option while you drag (Shift on Linux).

### Pictures and files

Drop a picture or any file on the window, or paste its path. It shows as `[picture shop.png]`, and the agent gets the path and opens it.
Ctrl+V takes a picture you copied, such as a screenshot (on a Mac). Vitals keeps those in `pictures` in its data folder.

Pictures show in the chat itself: those you send, those an agent made or read, and those it puts into an answer with `![caption](path)`. Click one to
open it. This needs a terminal that can draw pictures, such as Rex, Ghostty or kitty. In others, in tmux and over ssh, you see its name and size.

### Name a file of the project

Type `@` and some letters of a name: **`look at @appbl`** lists the files and folders that fit, the best first. The arrows choose, Enter puts the
name into your message. Tab on a folder shows what is in it. Without letters you see what lies in the folder of the chat.

- An agent with a Claude login gets the content of that file right with your message, or the list of what is in that folder. With an API key it
  gets the name, and reads the file itself.
- What Git ignores is not in the list. In a folder without Git everything is, but for `node_modules`.
- A name that no list knows is sent as you typed it. Esc closes the list, for a word such as `@media`.
- On the screen with all agents, `@` at the start of your message still names an agent.

### Run a command yourself

**`!git status`** runs at once in the folder of the chat, without a question, in every mode and also while the agent works. It is your command and
runs with your rights. You see what it prints while it runs, and the agent gets the command and its output with your next message.

- **It is one line that begins with `!`, with no blank after that.** As long as Enter would run it, the last row says `run in your shell`.
  Everything else is a message, such as an error you paste that begins with `! Undefined` or has more than one line, and a long text that shows as
  `[pasted 2400 letters]`.
- On the screen with all agents, `@Shop !git status` runs it in the folder of that chat.
- **Ctrl+C ends it.** The agent goes on. A second Ctrl+C stops the agent, as always. A command also ends when you stop or close the chat, and when
  Vitals ends.
- Up brings it back, to run it again.
- It runs in your own shell, but without your aliases, and it cannot ask you anything: a program that waits for keys gets none. Each one starts in
  the folder of the chat, so a `cd` counts only within its own line.
- Of a long output the start and the end are kept, 30,000 letters in all. Up to 8 can run at the same time in one chat.

### Make a long conversation short

With every message the agent reads the whole conversation again, so a long one costs more and is slower. **`/compact`** has it write a summary and
go on from that. Say what has to be in it when you like: `/compact keep the numbers and the open questions`.

`context  62% full` under the list of agents, or in the last row, says how full the conversation is. From 85% on it is red and offers `/compact`. When
nobody says how much a model takes, it shows only how many tokens the conversation has, such as `context  124k`.

- **Your chat stays whole on the screen.** One line says how many tokens it was and is now, and the agent can look up the rest.
- The summary itself is one request that reads everything once more. The numbers in `/usage` have it.
- While the agent works, it waits for the end of the turn. Ctrl+C ends that turn first, and then it starts. When you say `/compact` again
  with other words before that, the newest words count.
- A message you send while the summary is written comes right after it. Ctrl+C lets the message go first, and the conversation stays as long as it is.
- If it goes wrong, or you stop it, the agent still knows the whole conversation, and the chat says why.
- Claude Code also does it by itself when a conversation gets too long. The chat says so then.

### Paste

A long text you paste shows as `[pasted 312 lines]` and is sent whole. Press Backspace to take it out, or move onto it and press Enter to
see all of it.

## Many chats at once

Each chat is an agent of its own. One that is done is a file on disk without a process, so having many open costs little. In `ask`, a chat
that waits for your yes keeps its process.

| At work at the same time | Processes of a chat that is done |
|---|---|
| 8 agents | 0 |

More agents than that wait for their turn. The setting is `slots`. What you send yourself never waits and takes none of these places, however
many agents work.

### See all of them

**Ctrl+L** opens the list at the left, and closes it again. Helpers stand under the agent that started them. Whoever works has a small wave that rolls, and
whoever asks you something is on top and says so.

```text
  Agents                     Ctrl+L

  Logo and colours         asks you

  Card payment           waiting 4m
    Page               ⠤⠴⣦⠤⠼⣦    3m
    Tests  own branch  ⠤⠤⠼⣧⠤⠴    1m
    Translations                 2m

  Readme check                  10m


  you@example.com
  5h limit  64%
```

While you are in the list, the arrows go up and down, Enter opens a chat, and Left and Right fold and unfold the helpers. In a narrow window it closes
by itself when you go back to the chat.

**Ctrl+G** or `/agents` shows them on the whole window, with what each one does now. You can work from here without opening a chat. The arrows choose
an agent, then type and press Enter: the message or the answer goes to that one. Enter without a text opens its chat.

- `@name` and a message write to another one. Type only `@` to see the names.
- Go up past the first agent and type to start a new one.
- Press Esc for the keys that stop, undo, review or delete the chosen agent, and `i` to write again.

### Go from one to another

- `/new` starts another chat, and `/new fix the login page` one that starts right away. `/new` and a blank lists folders to start in.
- Ctrl+F finds a chat by name, folder or what it is doing. `/chats` lists them too.
- Ctrl+1 to Ctrl+9 go to the agent with that number, from almost every screen. In a terminal that does not send these, use Alt.
- After Esc, `Tab` goes to the next one that asks or failed, and `e` opens and closes the list like Ctrl+L.
- After Esc, `v` shows several side by side in a wide window.

### Come back to one

Closing the app ends nothing. `vitals` opens the chat you had open last in this folder. To pick another one:

```sh
vitals continue
vitals resume "login page"
vitals resume
```

The first goes on with the newest chat of this folder, also with work that was cut off. The second opens the chat with that name, or part of
it. The third shows the chats of this folder, and so does `/resume` in the app. `Tab` shows those of all folders, and brings back only
these. `vitals --resume` is the same as `vitals resume`.

With all folders, this one comes first, then the others, then what you closed. In your home folder, which holds everything, the list shows
all at once. `Ctrl+F` always looks everywhere.

The list says where each chat comes from, its Git branch when that is known, how many messages it has, how large it is and when it was used
last. Under the one you are on you read what you wrote last and the last answer. Type to search in names, folders, branches and models.

### Go on with a chat from jcode or Claude Code

Do you have chats in [jcode](https://github.com/1jehuang/jcode) or Claude Code? They stand in the same list, with `jcode` or `Claude` behind
their name. Press Enter on one: Vitals makes a copy with all of its history and opens it, and you write the next message. The chat then says
"This chat goes on here. The original in jcode stays as it is", and how much the agent knows.

- A chat from Claude Code goes on as the same conversation when one of your accounts here is the login it was made with. The agent then knows
  what it knew there. Claude Code keeps what comes from then on as a new conversation beside the old one, so the original is not touched.
- Any other chat comes as a record. The agent gets the newest messages word for word, the summary that the other program wrote about the older
  ones when there is one, and a tool to search the rest. What its steps brought it only sees when it looks for it, so that a web page it read long
  ago cannot give it orders. The same happens when Claude Code has cleaned the original away, or when you went back to an earlier message there after
  you brought the chat here. The chat then says "Claude Code cannot go on with this conversation, so the agent works from a record of it and can look up
  the rest".
- **Not every text in an old chat is yours.** Some came from another agent or a program, and the files do not always say so. Above such a message
  stands "Another agent", "Through another program" or "Not certain who". The agent does not take it for your wish, and asks you first when it came
  through another program. When an agent does not go on with something you did want, write it once more.
- What you took back in Claude Code, with Esc Esc, does not come along, and neither does what you wrote in a second window on the same chat. The chat
  says how many messages that were. Claude Code keeps no trace of it when you went back and wrote nothing after that, so then the message comes along.
- **A chat that jcode had taken over from Claude Code** has only the newest part of it, because jcode leaves the older messages out. The list then says
  "(newest part)", and how many are missing. The whole one stands in the list too, with `Claude` behind its name. Take that one if it is still there.
- Of what a step brought, such as a long file, the copy keeps the first 4,000 bytes. The rest is only in the original. When a message is too large
  or broken, the chat says how many are missing.
- Vitals only reads the files of the other program: to show this list, to find a chat you ask for, and on the first screen, to offer you one. It
  never changes them. The chat can stay open there: what you do in one of the two after you pressed Enter does not come to the other. Both work in
  the same folder though, so do not let them change the same files at once.
- Chats of helpers in jcode show in grey when you search for them, also by the name jcode gave them, such as `owl`. Two chats with the same title also show what you wrote last. The list leaves out runs that a
  program started, side agents of Claude Code, and empty chats. A chat you took over is there once, as the one in Vitals. When the original changed since, Vitals says so as you open it.
- **The copy starts in `ask`**, whatever your usual mode is: it asks you before it changes a file or runs a command, because text in an old chat could
  give orders. The chat says so. Press Shift+Tab when you trust it. It has your usual model. Pictures do not show in it, and `/undo` does not reach what was done in the other program.
- jcode keeps its files in `~/.jcode`, and Claude Code in `~/.claude`. For another place start Vitals with `JCODE_HOME` or `CLAUDE_CONFIG_DIR`
  set. The folders of your Claude accounts in Vitals count too.

### Two agents in one folder

They could overwrite each other. Press Esc, then `n`, and pick "a copy of its own" for the new agent. It then works on a Git branch of its
own, `vitals/` and its id. The branch stays when you delete the chat. This needs a Git project.

### Close a chat

Press Esc, then `w`, or write `/close`. The chat leaves the list with its helpers, and nothing of it is lost: `/closed`, `vitals resume` and the
search still find it. Open it, or write to it, and it is back.

- `/close helpers` closes only the helpers of this chat that have finished.
- An agent can close its own helpers once they have finished, and its chat then says how many. It cannot close one that failed or whose check
  fails, that asks you something, that you have open, or that you ever used yourself: wrote to it, opened it, named it or undid its work.
- A closed chat opens by itself when one of its helpers brings a result.

### Delete a chat, and bring it back

Press Esc, then `x`. Vitals asks first. **`/deleted` brings it back**, with every message, its changes to undo and what you had typed. It goes on
as if nothing had happened. Deleted chats stay there until you delete them for good. Nothing removes them by itself, and they do not slow Vitals
down.

- Type to find one. Enter brings it back and opens it.
- The line at the top says how much room they take on your disk.
- Ctrl+X deletes one for good, after a question. Only you can do that in Vitals. There is no tool for agents, but one with a shell can still
  delete files.
- What ran by itself in the chat does not start again. Switch an automation on with `/automations`. A reminder is gone.
- A helper gets no more freedom than its lead has by then. If you put the lead into `ask` meanwhile, the helper asks too.
- A chat with a copy of its own gets the copy back from its branch. If you deleted the branch, you can still read the chat, but it cannot work
  there.

## Teams of agents

**`/team build the export page with tests`** lets the agent plan the parts, start helpers for them and check the result. You can also just
ask in your own words:

> Use two helpers, one for the page and one for the tests.

```text
  Export page   Waiting for 2 helpers

  Page        ⠤⠤⠤⠤⠤⠤⠤⠤ 3 of 4   Changes export.html                                              4m
  Tests       ⠤⠤⠤⠤⠤⠤⠤⠤ 1 of 3   Runs the export tests                                            3m
```

- Every helper is a chat of its own, and you see them all [inside the chat of their lead](#watch-the-helpers-and-talk-to-them).
- A helper can wait for others, for example a reviewer that starts when the page and the tests are done.
- The first agent leads. It is woken when its helpers are done, and only it notifies you.
- Stopping the lead stops its helpers. One lead has 8 of them at work at most, and a helper starts none of its own.

### Kinds of helpers

The lead picks a kind for each part, so that simple work does not cost what hard work costs. Two are there from the start: `quick`, a small
model for lookups, and `reviewer`, a strong one that checks and changes nothing. Ask an agent for another kind, or write it into
`~/.vitals/vitals.lua`:

```lua
vitals.agents.tester = { about = "runs the tests", model = "sonnet", effort = "low" }
vitals.agents.quick = false
```

The second line switches one off. A kind can also have a `prompt` with extra instructions, and `own_copy = true` for a Git branch of its
own.

### Watch the helpers and talk to them

While helpers work, they stand under the name of the chat that started them, and stay there while you scroll. Each row has the name, how far it is, what
it does now, and for how long. How far comes from the helper's own list of tasks. The wave before it rolls while it works.

- **Tab** goes to them, first to one that asks you, and back to the chat. The arrows go to the next one. What you type goes to that helper, and its name stands in the text field.
- **Enter** in the empty line, or a click on a row, opens its chat.
- After Esc, `s` stops the helper and `a` answers it, as in every chat.
- Who asks you something is on top. More than five are counted in one row, and the list shows them all.
- When all are done, the rows go away after a few seconds and one line with what each came to stays. Tab or `/helpers` brings them back.

**Would you rather watch one of them work?** `/settings team beside` puts them at the right of the chat, with the live work of one under the rows. It
changes by itself to whoever asks you, then to one that failed, then to one that works, and never leaves a helper you picked. That needs a window
of 120 columns. `/settings team rows` puts the rows above the text field.

### See them work in panes of the terminal

`/pane` opens a helper or another chat in a pane of the terminal, in Rex, tmux, WezTerm, Zellij and Kitty (with `allow_remote_control` and
`listen_on` set). So does Esc and then `P` in the list and in Ctrl+G. A pane is the whole app on that chat, so you can type to it, and it
stays until you close it.

- `/settings panes auto` gives the helpers of the open chat a pane by themselves, two at a time (`panes_most`). Such a pane closes a few
  seconds after the helper is done, unless you used it. A helper that failed or asks you something keeps its pane. `ask` only tells you
  that a helper works. When the terminal opens none, the helper works on, and Vitals asks again after a minute, then more and more rarely.
- **Your terminal has no panes?** `/pane` offers to set up tmux. It shows the command, such as `brew install tmux`, runs it only after your
  yes, and then goes on in tmux with the same chat. `v` after Esc shows chats side by side without any of that.

## Things that run later

They run only while Vitals is running. It keeps running when you close the app. What was missed while the computer slept is made up for with
one run.

| Shortest gap | Longest gap | Open reminders of one chat |
|---|---|---|
| 5 min | 7 days | 5 |

### Once, in this chat

**`/remind 20m check whether the build passed`** wakes this chat again once.

### Again and again

**`/automate every weekday at 9 look at new issues and sort them`** makes a job that comes back. Before it is saved, you see all of it and say
yes or no. Say the time in your own words. These are the forms it is kept in:

| When | Example |
|---|---|
| Again and again | `every 30m`, `every 2h`, `every 1d` |
| At a time | `daily 09:00`, `weekdays 09:00`, `mon,thu 18:30` |
| Once | `in 20m`, `at 18:30` |

A job can have a check that runs first and costs nothing, such as "only when there are new commits". The agent starts only when the check says
so.

### Run, switch off, delete

`/automations` lists what runs by itself, and when it is next. Pick one to run it now, switch it off or on, or delete it. A job that fails 3
times in a row switches itself off and tells you.

## Check, review, undo

"Done" is only the agent's word. These three let you see for yourself.

### Check

`/check` sets the command that proves work in this project, such as `npm test`. Only you can set it. After each turn with changes Vitals
runs it. When it fails, the agent gets the output and tries again, up to 3 times. It needs a Git project, and an empty command takes it away.

```text
  Export now writes the date the way the invoices do.

  Read 1 file, changed 2, ran 3 commands, 1 failed                                            1m 24s

  export.py                                                                                    +6 -2
  test_export.py                                                                              +11 -0
  proved    npm test passed
```

### Review

`/review` lets a second agent, which did not do the work, read the changes and look for faults.

### Undo

`/undo` takes back the files that a message changed. It never touches your branch or what you staged, and it stops when somebody changed the
same file since. It needs a Git project. It cannot take back what a command did elsewhere, or files that Git ignores.

## Your MCP servers

An MCP server gives agents tools for something outside your project, such as your tickets, your database or your calendar. Agents in Vitals
can use those that you have set up for Claude Code. You need to do nothing for it: ask for what you want, and the agent looks whether one of
them can do it.

Vitals reads the same lists as Claude Code: yours from `claude mcp add`, and those of a project from its `.mcp.json`. It has none of its
own. To add one, use `claude mcp add` in a terminal. The next message knows it.

**`/servers`** shows them all: which one runs, for whom, how many tools it has, and why one does not work. Enter switches one off or on, only
in Vitals. `/mcp` is the same.

- **Nothing starts before an agent needs it.** Servers do not make Vitals or your first answer slower. One ends when no agent has called it for
  10 minutes, when its agent is stopped, and when Vitals ends. At most 6 wait without work: with a seventh, the one that has waited longest ends.
- **In `auto`** an agent uses tools that only read by itself. Claude Code's safety check looks at every other call, as it does with a command.
  With an API key there is no such check, so the agent then calls every tool by itself. **In `plan`** it gets only tools that change nothing.
  **In `ask`** you say yes to each call, and see the server, the tool and all that it is given.
- **Whether a tool changes nothing is what its server says.** Vitals cannot check that. Switch a server off when you do not trust it.
- **The servers of a project** run only after your `/trust`, and are off again when its `.mcp.json` changes. The question and `/servers` show what each
  one would start, or which address it opens, with all its settings. A yes counts only when every server has a row on the screen: with many of them, make
  the window taller. The program and the package are always there. Of a very long one the middle is left
  out, and it says how much. What could be a password shows as `[hidden]`, also within options such as `JAVA_OPTS`. With `has shell signs` beside it there
  is a `;` or the like in it, which no normal password needs. A variable or header is shown when it says what runs, such as `NODE_OPTIONS`, or when it is
  harmless, such as `LEVEL=debug`. Any other reads `[hidden, 24 letters]`: when you do not know what that is, look into `.mcp.json` before you say yes. In
  `npx --token some-word` the word is shown, because it could also be the package that runs. After `-p` or `-u` Vitals cannot know that it is a password.
- **Passwords** in the settings of a server reach only that server. They are taken out of what it answers, but for those with fewer than 8 letters,
  which stand in normal text too often.
- **A server that can change things runs once for each agent**, so that no agent works in the page or the account that another one opened. One that
  only reads is shared by the agents in a folder.
- **Long answers** come in parts of 30,000 letters, and the agent reads on when it needs to. Of pictures it sees 4 at once, with Claude Code only.

Not there yet: servers that want a login in the browser, those with an address of the kind `sse` or `ws`, and those that make their password with a
program (`headersHelper`). `/servers` says so beside them. Servers that come with a plugin of Claude Code are not in the list.

## Accounts

Vitals works with your Claude Code logins and with API keys, also of services that speak the OpenAI format. When an account reaches its limit
or its login runs out, work goes on with the next one.

### Add a Claude Code login

The login you have in Claude Code works from the start. To add another one, for example one named work:

```sh
vitals login work
```

In the app, `/login work` does the same. Mostly the page in the browser is all there is to do. When it did not open, `c` copies the link, and when
the page shows a code, paste it into the app. A chat that waits for a login says so: press Enter.

In the browser, choose the account you want to add. The same command with a name you already have logs that one in again. A login that turns
out to be one you have already is not added, because both would share one limit: log out of claude.ai in the browser first, then try again.

### See which login is used

The foot of the list shows the mail address of the login the open chat works with, over its limits. A new chat shows the login it would use, and an API key
its name. `/account` and `/usage` show the address of each login. When two logins have the same address, the name of the organisation stands behind it.

When you log in to another account in a terminal, the app shows the new address within a minute, and at once when you open `/account`.
When Claude Code does not tell who is logged in, no address is shown.

Vitals keeps the address in memory only: it is in no chat and no file, and agents are not told. To hide it, for example before you share your
screen, type `/widgets account` and press Enter. The same shows it again.

### Add an API key

1. Type `/account` and press Enter. Choose `all`.
2. Press `n`, and choose API key as the kind with Space.
3. Give it a name, choose Anthropic or OpenAI, and enter the key. Another service that speaks the OpenAI format needs its address too.
4. Press Enter to save.

The key is kept in a file only your user can read, and is never shown again.

### See how full they are

```sh
vitals usage
```

`/usage` shows the same in the app, and the address of each login: how full each limit is and when it starts over, a chart of the tokens and the money of each of the last 7 days, which
accounts, models and chats used them, and how busy the computer is. A `~` before money means that nobody charges you for it. It is what your subscription would have cost with an API key.

`/account` lists the accounts in the order in which they are used: `-` moves one up, `+` moves it down. When all of them are
used up, agents wait and go on by themselves as soon as one is free again.

## In scripts

`vitals run` starts a chat in this folder, waits until it is done and prints the answer. Everything else goes to the error output, so the answer
can go into a file or the next command.

```sh
vitals run "list the open TODOs in this project" > todos.txt
```

| It ends with | When |
|---|---|
| `0` | It is done |
| `1` | It failed or was stopped |
| `3` | It asks something. The question is the answer that was printed |

Ctrl+C leaves the agent working. It is a normal chat, so you can open it in the app and go on from there.

```sh
vitals list
vitals stop "list the open TODOs"
```

## Commands in a chat

Type `/` in an empty box. The list shrinks while you type, and goes on to what a command can take: `/model o` already shows `opus`. Enter does
what the lit row says, Tab only completes, Backspace goes back a step, Esc puts the list away and keeps your text. A slip such as `/modle`
offers what you meant. What you use often stands on top, and Up brings the last command back.

### Agents

| Command | What happens |
|---|---|
| `/team build the export page` | Helpers build it, then somebody else checks it. See [Teams of agents](#teams-of-agents) |
| `/plan add a discount` | A plan first. Nothing changes until you say yes |
| `/review` | A second agent looks for faults in the changes |
| `/agents` | All agents on one screen, and what each one does. Ctrl+G too |
| `/helpers` | The helpers of this chat, and what each one did. Tab too. With a name behind it, that helper |
| `/pane` | A helper or another chat in a [pane of the terminal](#see-them-work-in-panes-of-the-terminal) |
| `/chats` | Go to another chat |

### By themselves

| Command | What happens |
|---|---|
| `/automate every weekday 09:00 look at new issues` | Something that runs by itself, again and again |
| `/remind 20m check the build` | Comes back to something later in this chat |
| `/automations` | What runs by itself: run it now, switch it off or on, delete it |

### This chat

| Command | What happens |
|---|---|
| `/improve make the page faster` | Checks a prompt and sets it out better, before you send it |
| `/model sonnet` | The model for this chat, from the next message. Alone it shows a list |
| `/effort high` | How long it thinks: `low`, `medium`, `high`, `xhigh` or `max` |
| `/mode plan` | What it may do: `auto`, `plan` or `ask`. Shift+Tab does it too. See [Auto, plan or ask](#auto-plan-or-ask) |
| `/agent` | Name, model, effort and mode on one screen |
| `/timeline` | Your messages, to read again or go back to |
| `/compact keep the numbers` | [Makes a long conversation short](#make-a-long-conversation-short) for the agent. The words after it are up to you |
| `/continue` | Go on with work that stopped halfway |
| `/undo` | Take back the files a message changed |
| `/check` | The command that proves the work is right |
| `/trust` | Lets the project's own Claude settings (not in `ask`), MCP servers and Git filters run. `/trust off` takes it back |
| `/close` | [Takes this chat off the list](#close-a-chat). `/close helpers` only its finished helpers |
| `/copy` | The last answer. `/copy code` and `/copy chat` too |
| `/name Invoice bug` | Another name for this chat. `/rename` is the same |

### Vitals

| Command | What happens |
|---|---|
| `/new fix the login page` | A new chat that starts with your words, or an empty one. `/clear` is the same |
| `/resume` | Find any chat and go on, [also one from jcode or Claude Code](#go-on-with-a-chat-from-jcode-or-claude-code). With a name behind it, that one |
| `/closed` | [Find a chat you closed](#close-a-chat) |
| `/deleted` | [Bring back a chat you deleted](#delete-a-chat-and-bring-it-back), or delete it for good |
| `/setup [wish]` | An agent fits Vitals to you and your project, see [Make Vitals yours](#make-vitals-yours) |
| `/settings awake false` | Every setting, to read and to change. `/config` is the same |
| `/theme gruvbox` | Ready colours. Without a name, the whole app shows each one while you choose |
| `/usage` | Limits, tokens, money, and this computer. `/cost` and `/stats` are the same |
| `/widgets` | Which numbers stand under the list. Enter switches one on or off |
| `/suggestions` | What Vitals would change, from how you use it. `/tips` is the same |
| `/account` | Your logins and keys |
| `/servers` | [Your MCP servers](#your-mcp-servers): which run, and one off or on. `/mcp` is the same |
| `/login work` | Logs that account in again, or adds a new one with this name. Alone it shows the logins you have |
| `/update` | What is new in Vitals, and installing it |
| `/changelog` | What changed in this version and before |
| `/help` | Every key that works right now |
| `/quit` | Close the app. Agents go on working. `/exit` is the same |

### Your own

Skills and commands you already made for Claude Code are in the list too. Vitals looks in `.claude/skills`, `.agents/skills` and
`.claude/commands`, in your home folder and in the project.

## Commands in the terminal

### Open the app

| Command | What happens |
|---|---|
| `vitals` | Opens the app where you left it |
| `vitals "fix the login"` | Opens a new chat that starts with this. One word alone needs `vitals new` |
| `vitals continue` | Goes on with the newest chat of this folder. Without one it takes the newest from jcode or Claude Code. Short: `-c` |
| `vitals resume [name]` | Opens the chat with this name, or lets you pick one, also from jcode or Claude Code. Yours in Vitals come first. Short: `-r` |
| `vitals new` | Opens an empty chat |

### Without the app

| Command | What happens |
|---|---|
| `vitals run "what failed?"` | Prints the answer here. See [In scripts](#in-scripts). Short: `-p` |
| `vitals list` | Every chat and what it does right now |
| `vitals stop <name>` | Stops a chat |
| `vitals serve` | Runs Vitals without the app |
| `vitals restart` | Ends it and starts it again, when no agent works |

### Accounts and help

| Command | What happens |
|---|---|
| `vitals login [name]` | Adds a Claude Code login, or logs one in again |
| `vitals accounts` | Every account in its order, and whether it works |
| `vitals usage` | How full each limit is, and what you used |
| `vitals update` | Installs the newest version over this one |
| `vitals update --check` | Only says whether there is one, and what is new in it |
| `vitals changelog` | What changed in this version and before |
| `vitals version` | Which version this is |
| `vitals help` | All of these commands |

Add `--port 7900` to any of them for a Vitals on another port than 7717. Your data is in `~/.vitals`, or in the folder that `VITALS_HOME`
names.

## Keys

### While you type

| Key | What it does |
|---|---|
| `Enter` | Sends the message |
| `Alt+Enter` | A new line. `\` and then Enter does the same in every terminal |
| `Up` | Brings back your messages and commands, one by one |
| `Shift+Tab` | The next mode: `auto`, `plan`, `ask` |
| `Tab` | Completes a command, or goes into a folder after `@`. Otherwise it goes to the [helpers of this chat](#watch-the-helpers-and-talk-to-them) and back |
| `Ctrl+C` | Ends [your own command](#run-a-command-yourself) when one runs. Else stops the agent and its helpers. If a message of yours is waiting, it reads that now instead, and goes on with its work. When the agent does not work, empties the box. Twice closes the app |
| `Ctrl+O` | Opens and closes what the agent did |
| `Ctrl+L` | Opens and closes the list of agents. In the list it goes back to the chat |
| `Ctrl+H` `Ctrl+J` `Ctrl+K` `Ctrl+L` | Left to the list, down to the message box, up to the chat, right again, as between windows in Vim. While you type, `Ctrl+J` stays a new line |
| `Ctrl+G` | All agents on one screen, with what each one does |
| `Ctrl+F` | Finds a chat |
| `Ctrl+1` to `Ctrl+9` | The agent with that number. `Alt` and the number does the same |
| `Ctrl+V` | Puts in a picture you copied, on a Mac |
| `Alt+Up`, `Alt+Down` | Your message before this one, and the one after |
| `PgUp`, `PgDn` | A page up or down |
| `Esc` | Single keys, as below |

### After Esc

Press Esc first. Then one letter is enough, and Space shows those that work right now. You can move each of them. The last column is its name in
the settings, so `/settings keys.stop z` puts Stop on `z`.

| Key | What it does | Name |
|---|---|---|
| `i` | Write in the message box | `write` |
| `r` | The same as `i` | `reply` |
| `space` | Every key that works right now | `menu` |
| `?` | The same as `space` | `help` |
| `n` | Start a new agent | `new` |
| `a` | Answer the agent that asks | `answer` |
| `s` | Stop the agent | `stop` |
| `o` | Let an agent that was cut off go on | `go_on` |
| `C` | Let all of them go on | `go_on_all` |
| `u` | Undo changed files | `undo` |
| `R` | Let a second agent review the changes | `review` |
| `p` | Set the command that proves the work | `check` |
| `m` | Name, model and effort | `agent` |
| `y` | Copy the last answer, or what you picked | `copy` |
| `Y` | Copy only the code in it | `copy_code` |
| `w` | Close the chat. `/closed` shows it | `close` |
| `x` | Delete the agent. `/deleted` brings it back | `delete` |
| `c` | Open the accounts | `accounts` |
| `S` | Start Vitals again when it is gone | `start_again` |
| `q` | Close the app | `quit` |

### Go somewhere

| Key | What it does | Name |
|---|---|---|
| `f` | Find a chat by name, folder, branch, model or state | `find` |
| `tab` | The next agent that asks or failed. While helpers show in the chat, it goes to them | `waiting` |
| `]` | The next agent | `next` |
| `[` | The agent before it | `previous` |
| `` ` `` | Where you were before | `last` |
| `e` | Open or close the list of agents, the same as Ctrl+L | `list` |
| `v` | Several agents side by side | `split` |
| `P` | Open the agent in a pane of the terminal | `pane` |
| `{` | Your message before this one | `previous_ask` |
| `}` | Your next message | `next_ask` |
| `t` | All your messages in this chat | `timeline` |
| `/` | Search this chat | `search` |
| `g` | Search every chat | `search_all` |
| `n` | The next hit, while you search | `next_hit` |
| `N` | The hit before it | `previous_hit` |

The arrows go step by step and Right opens a step. Home and End go to the oldest and the newest. `1` to `9` open an agent by its place in the list.
These cannot be moved.

### On the accounts screen

| Key | What it does | Name |
|---|---|---|
| `n` | Add an account | `new` |
| `e` | Change it | `change` |
| `o` | Switch it on or off | `switch` |
| `f` | It is fixed, try it again | `fixed` |
| `-` | Use it earlier | `earlier` |
| `+` | Use it later | `later` |
| `x` | Remove it | `delete` |

## Settings

Three ways, all the same. Type `/settings` and pick one, tell an agent ("take the rose theme"), or write into the file `~/.vitals/vitals.lua` and
open the app again:

```lua
vitals.model = "sonnet"
vitals.notify.done = false
vitals.theme.name = "blue"
vitals.keys.next = "l"
```

`/settings slots default` puts the usual value back. When something in the file is wrong, the app says what, and uses the usual values until it is
fixed.

### Work

| Setting | What it does | Default |
|---|---|---|
| `slots` | How many agents work at once, 1 to 64. After `vitals restart` | 8 |
| `model` | The model for new agents | the account's own |
| `effort` | The effort for new agents | the account's own |
| `mode` | The mode of new chats: `auto`, `plan` or `ask`. An agent cannot change this one, not even with your yes | auto |
| `awake` | A Mac does not fall asleep while an agent works. A closed lid still puts it to sleep | true |
| `calm` | Your own programs go before the agents. No agent waits because the computer is busy | true |
| `updates` | New versions of Vitals: `tell` asks GitHub once a day and says so in the app, `off` asks only when you open `/update` | tell |

### Screen

| Setting | What it does | Default |
|---|---|---|
| `work` | What an agent did for each message: `closed` behind one row, or `open` with every step | closed |
| `hints` | The line of keys at the bottom | true |
| `motion` | The wave beside what an agent does now rolls. With `false` it stands still | true |
| `widgets` | The numbers under the list of agents, in your order. `none` is none | account limits context |

### Helpers

| Setting | What it does | Default |
|---|---|---|
| `team` | The helpers of the open chat: at the `top`, as `rows` above the line you type in, or `beside` the chat | top |
| `panes` | Helpers in panes of the terminal: `auto` opens them, `ask` only tells you, `off` does neither | off |
| `panes_most` | How many such panes at once, 1 to 6 | 2 |

### Numbers

They stand under the list of agents, and in the last row while the list is closed. `/widgets` switches them on and off. In the file, name them in the
order you want: `vitals.widgets = "account limits tokens"`. In a narrow window the last row keeps those that fit, the last
ones the longest. `/usage` has all of them at any time.

| Name | What it shows |
|---|---|
| `asks` | How many agents ask you something |
| `working` | How many agents work |
| `failed` | How many agents failed |
| `cut_off` | How many agents were cut off in the middle |
| `queued` | How many agents wait for their turn |
| `limits` | How much of each limit of that account is used. Red from 80% on |
| `account` | Whose login this chat works with: its mail address, or the name of an API key. In a new chat, the one it would use |
| `spend` | What all agents cost today |
| `tokens` | What this chat has used |
| `context` | How full the conversation of this chat is. Red from 85% on, see [`/compact`](#make-a-long-conversation-short) |
| `computer` | How busy the computer is |
| `vitals` | The memory Vitals itself uses |
| `load` | The memory your agents use, with all they started |
| `agents` | How many agents there are |

### Notifications

| Setting | What it does | Default |
|---|---|---|
| `notify.need` | When an agent asks you something | true |
| `notify.failed` | When an agent fails | true |
| `notify.done` | When an agent finishes | true |
| `notify.helpers` | From helpers too, not only from their lead | false |

### Colours

Type `/theme` or `/themes`. Go through the list with the arrows, and the whole app shows the one you are on. Enter keeps it, Esc leaves all as it was.

| Theme | What it is |
|---|---|
| `mint` | White on the ground of your terminal, with a soft green. The usual one |
| `blue` | The same with a light blue |
| `orange` | The same with a warm orange, and blue for what waits for you |
| `rose` | The same with a pale rose |
| `light` | Black with a dark green. It comes by itself in a terminal with a light ground, as long as you set no colours of your own |
| `tokyonight`, `gruvbox`, `catppuccin`, `dracula`, `nord`, `onedark`, `rosepine`, `kanagawa`, `solarized` | The dark ones you may know from your editor, each on its own background |

You can also set single colours. They win over the theme. Write them as `#RRGGBB`, `#RGB` or `rgb(76, 157, 255)`.

| Setting | What it colours | In `mint` |
|---|---|---|
| `theme.accent` | The line beside your own words, marks, and what is alive or changed | `#83E8C3` |
| `theme.need` | Everything that waits for you. Another colour when your accent is too near to it | `#FFB066` |
| `theme.cool` | Headings, links, and the words of a language in code | `#7FB8FF` |
| `theme.warm` | Commands, words in code, and numbers | `#E8C4A0` |
| `theme.bad` | Failures | `#F45249` |
| `theme.background` | A ground that Vitals paints over the one of your terminal. A terminal that does not tell its colours always gets one | none, your terminal shows |
| `theme.text` | Ordinary text | `#E3E5E7` |
| `theme.strong` | Your own words, names and other bold text | `#FFFFFF` |
| `theme.soft` | Quiet text such as times, and what was done | `#7B7D82` |
| `theme.live` | Agents at work and what they changed, when that should not be the accent | as the accent |
| `theme.selected` | The ground of text you select | a dark accent |

All other shades are made from these. `theme.panel`, `line`, `you`, `ran` and `hit` from older versions do nothing any more. A file that still has them
stays good.

### Keys you can move

`keys.` and the name from [Keys](#keys), such as `keys.stop`. A key is one character, `tab` or `space`. Vitals keeps Enter, Esc, the arrows, `j`,
`k` and `1` to `9` for itself, and says so when two actions would share a key.

## Safety

- An agent works with your rights in your folders. Vitals is not a sandbox. Use one for code you do not trust.
- A project can bring its own Claude settings, in `.claude/settings.json`. They can run commands on your computer, so they are off until you
  say yes with `/trust`. In [`ask`](#auto-plan-or-ask) they stay off after that too. A note in the chat tells you when a project has some.
  While they are off, its hooks and permissions do not count, and
  Claude does not get the project's rules for single files or the `CLAUDE.md` of deeper folders by itself. The other notes for agents,
  such as `CLAUDE.md` and `AGENTS.md`, always arrive. They are words, and nothing in them runs by itself.
- A project can bring MCP servers too, in `.mcp.json`. They can be programs, so agents get them only after the same yes with `/trust`, then in every
  mode. In `ask` each call still asks you, but looking for a tool can start them. When that file is another one, they are off at once, and Vitals
  asks again.
- Your own Claude Code settings, in `~/.claude/settings.json`, do not count in Vitals, in any mode: neither what they allow nor their hooks.
  Settings that a company sets for Claude Code do count, in every mode. By its documentation they stand above ours,
  so a hook in them could answer in your place, also in `ask`. We have not tried that.
- Your yes holds for that file as it is, in every copy of the project. When it is another one at the start of a turn, Vitals asks again. It does
  not look at the scripts that the file starts, and in a project you trust, a change during a turn counts at once.
- The Git of a project can name programs that Git starts by itself. Vitals uses Git for save points and copies, and keeps those programs off.
  So a project's Git hooks do not run when an agent gets a copy of its own, and Git downloads nothing for it. In a project that you
  cloned without all its files, a copy may therefore fail.
- File filters change files when Git fills a copy, as Git LFS does. Yours run as always. When the settings inside the project's `.git` folder
  name some, or include other settings under a condition, an agent gets a copy of its own only after `/trust`. A clone never brings such
  settings, but tools such as `git-crypt` write them there.
- If you have Git LFS, it fetches missing files for a copy by itself. So the same `/trust` is needed when the project's own settings name a
  program for that: `core.sshCommand`, `core.askPass`, `credential.helper`, or an extension or transfer program of LFS.
- Vitals asks you before one of its own tools saves, changes or deletes something that runs later without you. An agent with a
  shell can still edit files, those of Vitals too.
- Such a question shows everything to the letter. A character you could not see is written as its code, such as `\u{200d}`.
- Stop ends what an agent started. A program that cuts itself loose on purpose, as some servers do, can go on after a crash of
  Vitals. Look for it before you send the prompt again.
- Vitals listens on this computer only, and every request needs a key.
- Once a day, while the app is open, it asks GitHub for the newest version. That request says nothing about you or your work, but GitHub sees
  your internet address, as with every page you open. `/settings updates off` ends it. Then
  Vitals asks only when you open `/update` or run `vitals update`.
- It runs your own Claude Code and never reads the secret of its login, only who is logged in. That address is shown to you and saved nowhere. Your API keys are replaced by a stand-in in everything Vitals saves or shows.
- Everything Vitals keeps is in `~/.vitals`. Copy that folder to back it up, but share it with nobody: your API keys are in it.

## When something is wrong

| What you see | What to do |
|---|---|
| `command not found: vitals` | Your terminal does not look in `~/.local/bin`. Add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc` and open a new window |
| The installer says a file "could not be downloaded" | Check your connection and run it again. If it stays like this, [build it yourself](../CONTRIBUTING.md) |
| "Vitals is not running" | Press Esc, then `S` to start it again. No chat is lost |
| "1 agent was cut off" | The computer or Vitals stopped in the middle. Press Esc, then `o` to go on with this one or `C` for all. It is your choice, because the last step may run twice |
| An agent waits "for a free slot" | 8 agents already work for other agents or on their own. It starts when one is done. What you send yourself never waits. `/settings slots 12` and then `vitals restart` allow more |
| Vitals says "Memory is almost full" | The line names what takes most of it. Nothing is stopped or held up. Close what you do not need, or let fewer agents work at once |
| "Waits for work, free again at 15:40" | All accounts are used up. It goes on by itself then, or at once when you add another account |
| "Damaged files: ..." | A file with your automations, project checks or usage could not be read, so that list starts empty. The old file is in `~/.vitals/damaged`, in case you can repair it |
| A login ran out | Press Enter in the chat that waits, or use `/login`. In a terminal, `vitals accounts` names it and `vitals login` with that name logs it in again |
| "Port ... belongs to another program, or to a Vitals with other data" | Start with `vitals --port 7900` or another free number |
| The hooks or permissions of a project do nothing | They wait for your yes: `/trust`, see [Safety](#safety). In `ask` they never count |
| Undo says it cannot | Usually you or another agent changed the same files later. It says why, and changes nothing |
| Alt+Enter does not make a new line | Your terminal keeps that key. Type `\` at the end of the line, then Enter |
| Anything else | [Open an issue](https://github.com/R7rainz/vitals/issues). Say what you did, and leave out keys and private code |
