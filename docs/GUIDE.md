# Vitals: the guide

Talk to coding agents in your terminal, see what each one does, and let them work in teams or by themselves.

Vitals is early. See [what works today](STATUS.md) and [how it is built](ARCHITECTURE.md). The pictures show the real app. The agents in them follow a script, and waiting is cut short.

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

### Install it

```sh
curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh
```

You need a Mac with Apple silicon or Linux, `git`, and one of these: a Claude login, which needs Claude Code, or an API key, which does not.

<details><summary>Which systems, and what to do when vitals is not found</summary>

- A Mac needs macOS 15 or newer. Linux needs glibc 2.34 or newer (such as Ubuntu 22.04 or Debian 12), and nobody has used it there by hand yet.
- For a Claude login, Claude Code has to be installed and logged in. With an API key you do not need it.
- The line checks the download and puts two programs into `~/.local/bin`, nothing else.
- Would you rather build it yourself? [CONTRIBUTING.md](../CONTRIBUTING.md) shows how.
- If your terminal says `command not found: vitals`, run this, and add the same line to `~/.zshrc` (Bash: `~/.bashrc`), so that new windows know it too:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

</details>

### Give an agent something to do

```sh
cd your-project
vitals
```

![Somebody types: Fix the invoice total. Enter sends it. While a small heartbeat runs, the agent reads the file, changes one line and runs the test. Then it says what was wrong.](media/guide/ask.gif)

Type what you want done and press Enter. The agent works in this folder. It changes files and runs commands without asking you, and Shift+Tab changes that.

<details><summary>More about your first chat</summary>

- The first start says whether you are logged in, and lets you log in or add a key right there. Then it offers three things to begin with: have the project explained, find something to fix, or make Vitals yours. The arrows choose, Enter starts.
- No Claude Code? Type `/account` and press Enter twice, then press `n` and choose API key. More in [Add an API key](#add-an-api-key).
- `/undo` puts the changed files back as they were.

</details>

### Get the newest version

`/update` shows what is new. Enter and then `y` installs it.

<details><summary>More about updates</summary>

- Vitals looks for a new version once a day while the app is open, and says so once: `Vitals 0.2.0 is out  /update`.
- Vitals takes no yes from an agent. But an agent works with your rights, so this prevents an accident, not an agent that wants to get around it.
- While an agent works, Vitals waits until it is done, as long as the app stays open. Then the app opens again in the same chat, with what you had typed. If the download fails, your version goes on and Vitals says why.
- `/changelog` shows what changed in your version and before.
- In a terminal, `vitals update` does the same and `vitals update --check` only looks. There, Vitals is not restarted while an agent works: run `vitals restart` when it is done.
- Windows that are open meanwhile become the new version by themselves, in the same chat and with what you had typed. One in which something is open, such as a list or a form, waits until you close that. So does one that shows several chats, or where you read further up. If the new version does not start, the window goes on with the old one and says so.
- Did you build Vitals from source? Then `/update` shows what is new and the line that updates it: `git pull && ./build.sh && ./vitals restart` in the folder of Vitals.

</details>

## Prompts to start with

Copy one, change the names to yours and send it.

### Get to know a project

> Read this project and tell me in ten lines what it does, how to start it, how to test it, and what I should know before I change anything. Change nothing.

<details><summary>Another one</summary>

> Show me the way of one order through this code, from the click to the database, with the file and line of each step. Change nothing.

</details>

### Fix something

> The total on the invoice page is wrong with a discount above 100. Find the cause, fix it there, add a test that fails without the fix, and leave the other pages as they are.

<details><summary>Another one</summary>

> The tests fail since yesterday. Find the commit that broke them and tell me why, before you fix it.

</details>

### Build something

> /plan Add an export button to the orders page. It saves the rows I see as a CSV file that opens in Excel. Add no new libraries.

<details><summary>Another one, and what /plan does</summary>

`/plan` in front shows you a plan first, and nothing changes until you say yes.

> Make the start page look like the picture I attached. Keep the texts. It is done when it matches the picture on a computer and on a phone, and you have shown me both.

</details>

### Let a team do it

> /team Add search to the shop: one helper for the server, one for the page. Agree on the format first, and have it tested as a whole at the end.

<details><summary>Another one</summary>

> Check this project with three helpers: one for security, one for speed, one for missing tests. Change nothing. It is done when I have one list, the worst first, each point with its file, line and proof.

</details>

### Let it run by itself

> /automate every weekday at 9: look at the issues that are new since yesterday, sort them by how urgent they are, and tell me the three to look at first.

<details><summary>Two more</summary>

You see each of these before it is saved, and say yes or no.

> /automate every 2h, only when there are new commits: run all tests, and tell me only when something fails.

> /remind 30m check whether the release went through

</details>

### Make Vitals yours

> /setup calmer colours that fit my terminal, and notifications only when an agent asks me something

<details><summary>Three more, and what /setup does</summary>

`/setup` alone lets an agent look at your project and offer the three changes that would help you most. With a wish it makes just that change.

> /setup a helper called tester with a small model, which runs the tests and reports only what fails

> /setup make a skill from what we just did, so that next time I only have to type its name

> /setup I want to spend less. Look at how I work and tell me what to change

Agents know how from a built-in skill called `setup`. You can also just ask for a change in your own words.

</details>

### What makes a prompt good

| Say | Instead of | Better |
|---|---|---|
| What should be different | "Improve the login" | "After three wrong passwords, wait a minute" |
| Where | "in the app" | "on the settings page" |
| How to tell that it works | "make sure it works" | "the login test passes, and show me a picture" |
| What must stay | nothing | "add no new libraries" |

One task for each message. For the next one, start another chat with `/new`.

## Talk to an agent

### Read the screen

![A chat in Vitals with six numbered rows: your message beside a coloured line, with its time, the answer, one row that sums up the work, the changed file, the line you type in, and the last row with mode and model.](media/guide/screen.png)

1. Your message
2. The answer
3. What the agent did for it
4. The files that changed
5. Where you type. The line beats while the agent works
6. Mode and model

<details><summary>More about the screen</summary>

- The first row has the name of the chat, and at the right how many agents ask you something. Beside the name or under it stands [where it works](#see-where-an-agent-works). Under it stand [the helpers of this chat](#answer-a-helper), while they work.
- What the agent did is one quiet row with the time it took. Under it stand the files that changed, each with its new and gone lines, and the result of your [check](#prove-that-it-works).
- The last row also says how hard the agent thinks, and which keys matter now. Once you know the commands, the login this chat uses and its limit stand there instead of the keys.
- [Your agents](#see-all-your-chats) come up at the left side with Ctrl+L.
- The line under the text field is the agent's heartbeat, and flat when it rests: a beat for each step, the newest at the right, and higher when the step took longer. It moves only when something happened. While an agent waits for its helpers, you see theirs.

</details>

### See every step

![Ctrl+O opens the steps of an agent: it found the word discount, read invoice.py, changed one line and ran the tests. Ctrl+O closes them again.](media/guide/steps.gif)

Ctrl+O shows each file, each changed line and each command.

<details><summary>What the words mean</summary>

| The step | Words |
|---|---|
| looked at something | `read` `found` `opened` |
| changed a file | `changed` `wrote` |
| ran a command | `ran` |
| worked with other agents, or used another tool | `used` |
| went wrong | `failed`, in red |

- A click on the row that sums up the work opens it too. While the agent works, that row says what happens now.
- Questions and failures always stand open. `/settings work open` shows every step all the time.

</details>

<details><summary>What happens right now, and when it is quiet</summary>

- While an agent works, the last row of the chat says what happens and for how long: it starts, waits for the model, thinks, writes, or runs a step.
- The small heartbeat before it runs while something goes on. It lies flat while the agent only waits, for a free place or for the next try. A small one stands beside every agent at work in the lists, and at the top while you scroll up. `/settings motion false` keeps it still.
- When the model does not answer, the row says so, and when the next try comes.
- After two minutes without a word from an agent that is still there, the small heartbeat lies flat and the row says "Quiet for 2m 5s, still running". "No sign of life" stands there only when nobody can tell any more whether it lives.
- Ctrl+C stops the turn, and the helpers at work with it. Then you can send your message again.

</details>

### Say yes or no

![The agent wants to run the command rm -r build and asks. Esc and then y says yes, the command runs, and the agent says that the old build is gone.](media/guide/yes.gif)

Press Esc, then `y` for yes. To say no, write what it should do instead.

<details><summary>When a yes counts</summary>

- The agent asks in the chat, and a Mac notification tells you. Click it to open that chat. You can also type `yes` and press Enter.
- Where a yes does something at once, such as saving an automation, the question shows all of it. When it is longer than the screen, a row says so, as in "↓ 24 more lines. Enter reads on". A yes counts only once you have seen the end.
- In the first 0.7 seconds after such a question came up a yes does not count, because it was meant for something else. A key that you hold down says yes once, and not to the next question too.
- Whatever else you write goes to the agent, and under the question stands "Nothing was changed".
- Afterwards the question is one row, as in `You said yes: npm test`. Click it to see all of it again, or press Esc, go there with the arrow keys and press Enter.

</details>

### Choose what it may do

Shift+Tab changes the mode. The last row begins with it.

| Mode | What the agent does |
|---|---|
| `auto` | Works by itself |
| `plan` | Changes nothing, and shows you a plan first |
| `ask` | Asks before each change and each command |

**In `auto` an agent works with your rights and does not ask.** Vitals is not a sandbox. Take `ask` for a live server or files you cannot get back. More in [Safety](#safety).

<details><summary>More about the three modes</summary>

- **It counts from the next turn on.** One that runs now goes on as it began until its answer. The last row says `auto, then plan` until then, and the chat says it too when the new mode allows less. Stop ends that turn at once.
- **After that answer the new mode counts for everything.** An agent that only waits for a command goes on in the new mode when that allows less. In `plan` the project's check does not run either. The next turn in `auto` or `ask` makes up for it.
- **A message never gets more freedom than the mode you saw when you sent it.** That holds also when it waits for a running turn, for an account or for the connection, and when you pick another mode meanwhile. After a stop or a crash you start the work again yourself, with a message or with `o`. Then the mode of that moment counts, also for what the agent had not read yet.
- **Each chat has its own mode**, and its helpers work in the same one. New chats start as `/settings mode` says. `/mode plan` does the same as Shift+Tab.
- **What one agent asks of another gets no more freedom than the agent that asks.** While a turn runs in `ask`, whoever it writes to asks you too. A reminder and the results of helpers wake a chat in the mode it has then.
- **Only you change the mode.** No tool of an agent can. An agent in `auto` works with your rights though, so Vitals cannot stop one that goes around its tools.
- In `auto`, Claude Code itself may hold back a step that looks too risky. That step says `REFUSED`, with the reason.

</details>

<details><summary>More about ask</summary>

In `ask` the agent asks you before each file it changes and each command it runs. That is several times even for a small task, so nobody would want to work an hour like that. For everything else take `plan`, where you say yes once, or `auto`.

The question shows the command, or the file and the text that changes. After a yes the same turn goes on. Anything else is a no: that step does not run, and the agent reads what you wrote. A message you sent before the question is read after your answer, also when you press Ctrl+C.

**Answer `all` to say yes to every step of that kind**, so that you are not asked about the same thing again and again. The question says when that is possible, and what it covers:

- **A command**: only this very command, letter for letter, in this folder. `npm test` does not cover `npm test && rm x`, nor `npm test` in the background.
- **Files**: every change to a file inside the project. Never one outside, also not through a link, and never one whose name or folder begins with a dot, such as `.env`, `.git` or `.claude`: such files can hold secrets or make programs run by themselves. For the same reason a chat that itself works in such a folder, as in `~/.ssh` or `~/.config`, always asks, and so does one in `~/Library` on a Mac. A project that your settings are links into asks as well, for example when `~/.zshrc` or `~/.config/fish` leads to your `dotfiles`. Vitals does not find links that lie deeper, such as `~/.config/nvim/init.lua` or `~/.local/bin/tool`, so do not answer `all` for files in a project that those lead to. `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md` always ask too, because every later agent takes what stands there as an instruction. A file that `CLAUDE.md` pulls in with `@` is covered by the yes, though.
- **A tool of an MCP server**: this one tool of this one server, whatever the agent gives it.

It holds in this chat only, also after a restart, until you take it back, change the mode, or close or delete the chat. Helpers do not get it, and it does not count while the agent works on what another agent or an automation wrote. For files it also ends when your trust in the project changes, for a tool when its server describes it in another way. The last row says how many you gave, and `/yes` shows them: Enter takes one back. A step that went on this way says `by your yes`.

**Take care with a command and files together.** After both, the agent can change what `npm test` does and then run it. So it can run anything on your computer without asking you. The same goes for the check of your project and for a command in the background, such as `npm run dev`, which both run without a question, and perhaps for a tool of an MCP server, which may write files. The question warns you, in yellow.

A long text is cut in the question, and it says so. Ctrl+O shows the step above with more of it, up to about 32,000 characters. Of a change that is longer it shows nothing. Say no to that one and ask for smaller steps.

**The question also says what you would not see from that:**

- The text changes everywhere in the file, and in how many places.
- A file is there already and gets replaced as a whole, or emptied.
- A link leads to another file, or the file is outside the project.
- A command goes on in the background, or runs without the sandbox of Claude Code.
- Whatever else the step was given that Vitals does not know.

**What asks, and what does not:**

- **Every command asks**, also one that only looks, and also one that the project's own Claude Code settings allow.
- **Every command starts in the project's folder.** A `cd` counts only inside its own command, so an earlier one cannot move a later one elsewhere.
- **Reading, searching and web pages do not ask**, and neither does starting a helper. The helper asks you itself.
- **The project's files still decide what a command means**, such as what `npm test` does. The question shows the command, not what is behind it.

**The project's own Claude Code settings:**

- **Nothing that they name runs in `ask`**, also when you trust the project. A hook could say yes in your place, and other settings there can start a program beside the command you saw. So a formatter that the project starts after each change does not run either. In `auto` and `plan` these settings count once you trust the project, and its hooks run by themselves.
- **You also miss what is useful in them**: the project's variables (`env`), its model and its style. The project's rules for single files and the `CLAUDE.md` of deeper folders do not arrive by themselves.
- **What the project forbids does not count either.** When its settings say that no agent may read `.env`, an agent in `ask` still can, and reading does not ask you.
- **After `/trust` the project's Git filters can run without a question**, when a helper gets a copy of its own. They belong to Git and not to the Claude Code settings. See [Safety](#safety).
- **The settings that a company puts on your computer for Claude Code** (managed settings) count in every mode, also here. A hook in them could say yes in your place. Nobody has tried that yet.

**While it waits:**

- **Other agents go on.** It does not count as one of the agents at work, unless more questions are open than `slots` allows agents. Its turn is still running, so the Mac stays awake for it, and Ctrl+C stops it.
- **After your answer it goes on at once**, also when 8 agents work already.

</details>

### Get a plan first

![Shift+Tab changes the chat to plan. The agent answers with a plan of three steps and asks whether to carry it out. Esc and then y starts the work.](media/guide/plan.gif)

Esc and then `y` carries the plan out in `auto`. Anything else you write changes the plan.

<details><summary>More about plans</summary>

- In `plan` the agent still reads, searches and thinks. The tools that change something are taken away: writing files, running commands, starting helpers, settings, automations and reminders. So the agent cannot run your tests or look into the history of Git either.
- A question gets an answer, and only work gets a plan. You can also type `yes` and press Enter.
- `/plan add a discount from 20 items on` asks for one plan without another mode. There the agent is only told to change nothing.

</details>

### Stop it, or say more

| You want to | Do this |
|---|---|
| Say more while it works | Type and press Enter. It reads that soon, also while a command runs |
| Have it read that at once, also while it thinks for long | Send it, then Ctrl+C once |
| Stop it | Ctrl+C |
| Go on after a stop | `/continue` |
| Start a new line | Alt+Enter |
| Close Vitals | Ctrl+C twice. Agents keep working |

<details><summary>More about stopping</summary>

- What the agent did so far stays. `/continue` also goes on with work that a crash cut off.
- Your message costs no work. A command that runs goes on in the background, and the agent does what you ask and then goes on where it was. While it thinks or writes, it finishes that first.
- Over the text field stands `next` until the agent has read your message. After you changed the mode, the model or the effort it waits for the next turn, and so does a command such as `/review`.
- Ctrl+C while your message waits cuts off only what the agent thinks at that moment. It reads your message and goes on with its work, and its helpers and commands go on too. Only a Claude Code that does not react any more is ended for that, with what runs in it, and the chat says so.
- Without a message waiting Ctrl+C stops the helpers at work too, and the chat says how many.
- An agent that has answered takes your next message at once, also while a command of it still runs in the background. The command goes on, unless you changed the mode, the model or the effort: then it ends.
- The chat is there when you come back. `/quit` closes Vitals too.
- Alt+Enter does nothing in your terminal? Type `\` at the end of the line and then Enter.

</details>

### Choose the model

**`/model opus xhigh`** sets the model and how long it thinks, for this chat.

<details><summary>Which one for what</summary>

It counts from your next message. `/agent` sets both for all new chats. `/model` and `/effort` alone show what there is to choose.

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

</details>

### Find, copy, paste, show

| You want to | Do this |
|---|---|
| Know what your text lacks | `/improve` in front of it |
| Find an older message | `/timeline` |
| Copy | Drag over the text, or `/copy` for the last answer |
| Show it a picture | Drop the file on the window |

<details><summary>More about your messages</summary>

- Your messages are white beside a line in your colour, with the time at the right, or the day when it was not today. Point at the time to read when that was, the start of the answer and what it took. Click it to bring that message to the top. A window under 64 columns has no times.
- `/timeline` lists all of your messages and searches them. After Esc, `{` and `}` go to the message before and after, `/` searches this chat, and `g` searches every chat.
- `/improve make the page faster` checks what you wrote, sets it out with places to fill in, and says what is missing. Nothing is sent until you press Enter.

</details>

<details><summary>More about copying</summary>

- You get the text itself, without line breaks that only came from the width of the window. Two clicks take a word, three a paragraph. Point at a block of code and click `copy` to get just that.
- `/copy code` takes the last block of code, `/copy chat` the whole chat.
- To select as your terminal does it, hold Option while you drag (Shift on Linux).

</details>

<details><summary>More about pictures and long texts</summary>

- You can also paste the path of a file. Ctrl+V takes a picture you copied, such as a screenshot (on a Mac). It shows as `[picture shop.png]`, and the agent gets the path and opens it. Vitals keeps pictures you paste in `pictures` in its data folder.
- Any file can be dropped on the window. Pasting its path does the same.
- Pictures show in the chat itself: those you send, those an agent made or read, and those it puts into an answer with `![caption](path)`. Click one to open it. This needs a terminal that can draw pictures, such as Rex, Ghostty or kitty. In others, in tmux and over ssh, you see its name and size.
- A long text you paste shows as `[pasted 312 lines]` and is sent whole. Press Backspace to take it out, or move onto it and press Enter to see all of it.

</details>

### Name a file of the project

![Somebody types: Explain @inv. A list shows the files that fit, Enter puts invoice.py into the message, and a second Enter sends it. The agent says what the file does.](media/guide/file.gif)

Type `@` and some letters of its name. Enter puts the name into your message.

<details><summary>More about naming files</summary>

- `look at @appbl` lists the files and folders that fit, the best first. The arrows choose, and Tab on a folder shows what is in it. Without letters you see what lies in the folder of the chat.
- An agent with a Claude login gets the content of that file right with your message, or the list of what is in that folder. With an API key it gets the name, and reads the file itself.
- What Git ignores is not in the list. In a folder without Git everything is, but for `node_modules`.
- A name that no list knows is sent as you typed it. Esc closes the list, for a word such as `@media`.
- On the screen with all agents, `@` at the start of your message still names an agent.

</details>

### Run a command yourself

![Somebody types !git status and presses Enter. The command runs at once, and what it prints stands in the chat: invoice.py is changed.](media/guide/command.gif)

`!git status` runs at once in the folder of the chat, without a question. The agent gets it with your next message, and what it printed too.

<details><summary>More about your own commands</summary>

- It works in every mode, also while the agent works. It is your command and runs with your rights, and you see what it prints while it runs.
- It is one line that begins with `!`, with no blank after that. As long as Enter would run it, the last row says `run in your shell`. Everything else is a message, such as an error you paste that begins with `! Undefined` or has more than one line, and a long text that shows as `[pasted 2400 letters]`.
- On the screen with all agents, `@Shop !git status` runs it in the folder of that chat.
- Ctrl+C ends it, and the agent goes on. A second Ctrl+C stops the agent, as always. A command also ends when you stop or close the chat, and when Vitals ends.
- Up brings it back, to run it again.
- It runs in your own shell, but without your aliases, and it cannot ask you anything: a program that waits for keys gets none. Each one starts in the folder of the chat, so a `cd` counts only within its own line.
- Of a long output the start and the end are kept, 30,000 letters in all. Up to 8 can run at the same time in one chat.

</details>

### Make a long conversation short

With every message the agent reads the whole conversation again, so a long one costs more and is slower. `/compact` has it write a summary and go on from that.

`context  ▄▄▄▁▁ 62%  76.0k left` under the list of agents, or in the last row, says how full the conversation is and how many tokens still fit. From 85% on it is red and offers `/compact`.

<details><summary>More about long conversations</summary>

- **Your chat stays whole on the screen.** One line says how many tokens it was and is now, and the agent can look up the rest.
- Say what has to be in the summary when you like: `/compact keep the numbers and the open questions`.
- The summary itself is one request that reads everything once more. The numbers in `/usage` have it.
- While the agent works, `/compact` waits for the end of the turn. Ctrl+C ends that turn first, and then it starts. When you say `/compact` again with other words before that, the newest words count.
- A message you send while the summary is written comes right after it. Ctrl+C lets the message go first, and the conversation stays as long as it is.
- If it goes wrong, or you stop it, the agent still knows the whole conversation, and the chat says why. With an API key, a conversation that is already too long to sum up goes on from the record of the chat, and the chat says so.
- Claude Code also does it by itself when a conversation gets too long. The chat says so then.
- When nobody says how much a model takes, you see only how many tokens the conversation has, such as `context  124k`.

</details>

## Many chats at once

Each chat is an agent of its own. What you send starts at once, however many agents work.

<details><summary>What many chats cost</summary>

- A chat that is done is a file on disk without a process, so having many open costs little. In `ask`, a chat that waits for your yes keeps its process.
- Of the agents that other agents and automations start, 8 work at once, and more wait for their turn. The setting is `slots`. What you send yourself takes none of these places.
- No agent waits because the computer is busy. All of them run behind your own programs.

</details>

### See all your chats

![Ctrl+L opens the list of chats at the left. The one called Logo asks something and stands on top. The up arrow goes to it, and Enter opens it.](media/guide/list.gif)

Ctrl+L opens the list. Whoever asks you something is on top.

<details><summary>More about the list</summary>

- Ctrl+L closes it again. In a narrow window it closes by itself when you go back to the chat.
- Helpers stand under the agent that started them. Left and Right fold and unfold them.
- Whoever works has a small heartbeat that runs.

</details>

### See what everyone does

![All agents on one screen. Under the name of each one stands what it does now, and at the right for how long. In a wide window a small heartbeat marks those at work. The one called Logo asks a question and is chosen, and the line at the bottom holds the answer for it.](media/guide/agents.png)

Ctrl+G shows them all. What you type goes to the one you chose.

<details><summary>More about this screen</summary>

- `/agents` opens it too. Enter without a text opens the chat of the chosen agent.
- `@name` and a message write to another one. Type only `@` to see the names.
- Go up past the first agent and type to start a new one.
- Press Esc for the keys that stop, undo, review or delete the chosen agent, and `i` to write again.

</details>

### Start another chat, or find one

| You want to | Do this |
|---|---|
| Start another chat | `/new fix the login page` |
| Find one | Ctrl+F, then a part of its name |
| Go to one by its number | Ctrl+1 to Ctrl+9 |
| Go to the next one that asks | Esc, then Tab |
| See several side by side | Esc, then `v`, in a wide window |

<details><summary>More ways</summary>

- `/new` alone opens an empty chat. `/new` and a blank lists folders to start in.
- Esc and then Tab also goes to one that failed.
- Ctrl+F finds a chat by name, folder or what it is doing. `/chats` lists them too.
- Ctrl+1 to Ctrl+9 work from almost every screen. In a terminal that does not send these, use Alt.
- After Esc, `e` opens and closes the list like Ctrl+L.

</details>

### Come back later

Closing the app ends nothing. `vitals` opens your last chat in this folder. To pick another one:

```sh
vitals continue
vitals resume "login page"
vitals resume
```

<details><summary>More about coming back</summary>

- The first takes the newest chat of this folder, also with work that was cut off. The second opens the chat with that name, or part of it. The third shows the chats of this folder, and so does `/resume` in the app. Tab shows those of all folders, and brings back only these. `vitals --resume` is the same as `vitals resume`.
- With all folders, this one comes first, then the others, then what you closed. In your home folder, which holds everything, the list shows all at once. Ctrl+F always looks everywhere.
- The list says where each chat comes from, its Git branch when that is known, how many messages it has, how large it is and when it was used last. Under the one you are on you read what you wrote last and the last answer.
- Type to search in names, folders, branches and models.

</details>

### Go on with a chat from jcode or Claude Code

![/resume lists the chats of this folder, also those from jcode and Claude Code. Enter on one from Claude Code opens a copy of it, and the chat says that the original stays as it is.](media/guide/old.gif)

`/resume` lists your chats of this folder, also those from [jcode](https://github.com/1jehuang/jcode) and Claude Code. Tab shows all folders. Enter opens a copy with all of its history. The original stays as it is.

**The copy starts in `ask`**, because text in an old chat could give orders. Press Shift+Tab when you trust it. Do not let both programs change the same files at once.

<details><summary>More about chats from other programs</summary>

**What the agent knows**

- The chat says "This chat goes on here. The original in jcode stays as it is", and how much the agent knows.
- A chat from Claude Code goes on as the same conversation when one of your accounts here is the login it was made with. The agent then knows what it knew there. Claude Code keeps what comes from then on as a new conversation beside the old one, so the original is not touched.
- Any other chat comes as a record. The agent gets the newest messages word for word, the summary that the other program wrote about the older ones when there is one, and a tool to search the rest. What its steps brought it only sees when it looks for it, so that a web page it read long ago cannot give it orders.
- The same happens when Claude Code has cleaned the original away, or when you went back to an earlier message there after you brought the chat here. The chat then says "Claude Code cannot go on with this conversation, so the agent works from a record of it and can look up the rest".
- The copy has your usual model. Pictures do not show in it, and `/undo` does not reach what was done in the other program.

**Whose words they are**

- Not every text in an old chat is yours. Some came from another agent or a program, and the files do not always say so. Above such a message stands "Another agent", "Through another program" or "Not certain who". The agent does not take it for your wish, and asks you first when it came through another program. When an agent does not go on with something you did want, write it once more.

**What does not come along**

- What you took back in Claude Code, with Esc Esc, does not come along, and neither does what you wrote in a second window on the same chat. The chat says how many messages that were. Claude Code keeps no trace of it when you went back and wrote nothing after that, so then the message comes along.
- A chat that jcode had taken over from Claude Code has only the newest part of it, because jcode leaves the older messages out. The list then says "(newest part)", and how many are missing. The whole one stands in the list too, with `Claude` behind its name. Take that one if it is still there.
- Of what a step brought, such as a long file, the copy keeps the first 4,000 bytes. The rest is only in the original. When a message is too large or broken, the chat says how many are missing.

**The list and the files**

- Vitals only reads the files of the other program: to show this list, to find a chat you ask for, and on the first screen, to offer you one. It never changes them. What you do in one of the two after you pressed Enter does not come to the other.
- Chats of helpers in jcode show in grey when you search for them, also by the name jcode gave them, such as `owl`. Two chats with the same title also show what you wrote last. The list leaves out runs that a program started, side agents of Claude Code, and empty chats.
- A chat you took over is there once, as the one in Vitals. When the original changed since, Vitals says so as you open it.
- jcode keeps its files in `~/.jcode`, and Claude Code in `~/.claude`. For another place start Vitals with `JCODE_HOME` or `CLAUDE_CONFIG_DIR` set. The folders of your Claude accounts in Vitals count too.

</details>

### See where an agent works

Beside the name of a chat, or under it where there is no room, you see its folder and its Git branch: `~/shop   main`. Agents sometimes go to another project, or to another copy of yours. Then you see that place instead:

```
works in ~/shop-login   branch fix/login   worktree
```

<details><summary>More about the place</summary>

- **`worktree`** means a second folder of the same Git project, on a branch of its own. What changes there does not change your first folder. [A copy that Vitals made](#keep-two-agents-apart) says so too.
- Vitals goes by what the agent does, not by what it says: a file that it changes there, or a command that starts there. Reading a file is no move.
- It is back in its own folder when it changes a file there, or after three commands in a row that run there. When the other folder is gone, too.
- Only folders with Git count, so a note in a temporary folder changes nothing. When Vitals cannot tell where a command runs, the last place stays.
- The list of agents shows the branch of those that work elsewhere, and `/agents` shows folder and branch of each.

</details>

### Keep two agents apart

**Two agents in one folder could overwrite each other.** Press Esc, then `n`, and pick "a copy of its own" for the new one.

<details><summary>More about its branch</summary>

The new agent then works on a Git branch of its own. It is called `vitals/` and the id of the agent. It stays when you delete the chat. This needs a Git project.

</details>

### Close or delete a chat

| You want to | Do this |
|---|---|
| Close it | Esc, then `w` |
| Open a closed one | `/closed`, then Enter |
| Delete it | Esc, then `x` |
| Bring a deleted one back | `/deleted`, then Enter |
| Delete it for good | Ctrl+X in `/deleted`. **Then it is gone** |

<details><summary>More about closing</summary>

- `/close` does the same. The chat leaves the list with its helpers, and nothing of it is lost. `/closed`, `vitals resume` and the search still find it. Open it, or write to it, and it is back.
- `/close helpers` closes only the helpers of this chat that have finished.
- An agent can close its own helpers once they have finished, and its chat then says how many. It cannot close one that failed or whose check fails, that asks you something, that you have open, or that answered you less than a minute ago.
- A closed chat opens by itself when one of its helpers brings a result.

</details>

<details><summary>More about deleting</summary>

- Vitals asks first, both times. `/deleted` brings a chat back with every message, its changes to undo and what you had typed. It goes on as if nothing had happened. Type to find one. The line at the top says how much room they take on your disk.
- Deleted chats stay there until you delete them for good. Nothing removes them by itself, and they do not slow Vitals down.
- Only you can delete one for good in Vitals. There is no tool for agents, but one with a shell can still delete files.
- What ran by itself in the chat does not start again. Switch an automation on with `/automations`. A reminder is gone.
- A helper gets no more freedom than its lead has by then. If you put the lead into `ask` meanwhile, the helper asks too.
- A chat with a copy of its own gets the copy back from its branch. If you deleted the branch, you can still read the chat, but it cannot work there.

</details>

## Teams of agents

### Let helpers share the work

![Somebody types /team build card payment and presses Enter. Three helpers called Page, Tests and Receipts start, and each row shows how far that helper is and what it does now. A small heartbeat runs while they work.](media/guide/team.gif)

An agent gives work to a helper by itself when you ask for something new while it is busy, and when its own changes need a review. Small things it does alone. It does not yet split a job by itself: in our trials it did the parts one after the other. For that write `/team` in front. Then it plans the parts, starts a helper for each and checks the result.

<details><summary>More about teams</summary>

You can also just ask in your own words:

> Use two helpers, one for the page and one for the tests.

- Every helper is a chat of its own, and you see them all inside the chat of their lead.
- A helper can wait for others, for example a reviewer that starts when the page and the tests are done.
- You can write to the first agent while its helpers work.
- The first agent leads. It is woken when the helpers it started together are done, also while others still work, and only it notifies you.
- Stopping the lead stops its helpers. One lead has 8 of them at work at most, and a helper starts none of its own.
- Work with helpers uses clearly more of your plan: in two small trials 2.4 and 3.5 times the tokens.

</details>

### Answer a helper

![One of three helpers asks whether it may change two old tests. Tab goes to it, the answer yes is typed and sent with Enter, and the helper goes on.](media/guide/helper.gif)

Tab goes to the helper that asks. Tab again leads back to the chat.

<details><summary>More about the rows of helpers</summary>

- While helpers work, they stand under the name of the chat that started them, and stay there while you scroll. Each row has the name, how far it is, what it does now, and for how long. How far comes from the helper's own list of tasks. The small heartbeat before it runs while it works.
- The arrows go to the next one. What you type goes to that helper, and its name stands in the text field.
- Enter in the empty line, or a click on a row, opens its chat.
- After Esc, `s` stops the helper and `a` answers it, as in every chat.
- Who asks you something is on top. More than five are counted in one row, and the list shows them all.
- When all are done, the rows go away after a few seconds and one line with what each came to stays. Tab or `/helpers` brings them back.
- **`/settings team beside`** puts them at the right of the chat, with the live work of one under the rows. It changes by itself to whoever asks you, then to one that failed, then to one that works, and never leaves a helper you picked. That needs a window of 120 columns. `/settings team rows` puts the rows above the text field.

</details>

### Give each part the right helper

The lead picks a kind for each part: `quick`, small and cheap, for lookups, or `reviewer`, strong, which checks and changes nothing.

<details><summary>Make a kind of your own</summary>

This way simple work does not cost what hard work costs. Ask an agent for another kind, or write it into `~/.vitals/vitals.lua`:

```lua
vitals.agents.tester = { about = "runs the tests", model = "sonnet", effort = "low" }
vitals.agents.quick = false
```

The second line switches one off. A kind can also have a `prompt` with extra instructions, and `own_copy = true` for a Git branch of its own.

</details>

### Watch one in a pane beside you

**`/pane`** opens a helper or another chat in a pane of the terminal.

<details><summary>More about panes</summary>

- A pane is the whole app on that chat, so you can type to it, and it stays until you close it.
- It works in Rex, tmux, WezTerm, Zellij and Kitty (with `allow_remote_control` and `listen_on` set). Esc and then `P` does the same, in the list and in Ctrl+G too.
- `/settings panes auto` gives the helpers of the open chat a pane by themselves, two at a time (`panes_most`). Such a pane closes a few seconds after the helper is done. One that you used stays a minute longer, and as long as words of yours are not sent, something is open in it, or you look at another chat in it. A helper that failed or asks you something keeps its pane. `ask` only tells you that a helper works. When the terminal opens none, the helper works on, and Vitals asks again after a minute, then more and more rarely.
- **Your terminal has no panes?** `/pane` offers to set up tmux. It shows the command, such as `brew install tmux`, runs it only after your yes, and then goes on in tmux with the same chat. `v` after Esc shows chats side by side without any of that.

</details>

## Things that run later

**They run only while Vitals is running.** It keeps running when you close the app.

### Let something run every morning

![Somebody types /automate weekdays at 9 look at new issues. The question shows the whole job, Esc and then y saves it, and the chat says when it runs next.](media/guide/automate.gif)

Say when and what in your own words. You see the whole job before you save it.

<details><summary>More about when it runs</summary>

These are the forms it is kept in:

| When | Example |
|---|---|
| Again and again | `every 30m`, `every 2h`, `every 1d` |
| At a time | `daily 09:00`, `weekdays 09:00`, `mon,thu 18:30` |
| Once | `in 20m`, `at 18:30` |

- `/automations` also says when each is next.
- The shortest gap is 5 minutes, the longest 7 days.
- A job can have a check that runs first and costs nothing, such as "only when there are new commits". The agent starts only when the check says so.
- `/remind` wakes a chat once. One chat can have 5 open reminders.
- What was missed while the computer slept is made up for with one run.

</details>

### Come back to something once

**`/remind 20m check whether the build passed`** wakes this chat again once.

### Run, switch off or delete it

`/automations` lists what runs by itself. Pick one to run it now, switch it off or on, or delete it. After 3 failures in a row a job switches itself off and tells you.

## Check, review, undo

"Done" is only the agent's word. See for yourself.

### Prove that it works

![The agent changes a file and Vitals runs npm test. It fails, the agent gets the output and corrects its work, and the last row says: proved, npm test passed.](media/guide/check.gif)

`/check` sets the command that proves work here, such as `npm test`. When it fails, the agent gets the output and tries again, up to 3 times.

<details><summary>More about the check</summary>

Vitals runs it after each turn with changes. Only you can set it. It needs a Git project, and an empty command takes it away.

</details>

### Let a second agent look

`/review` lets a second agent, which did not do the work, read the changes and look for faults.

### Take changes back

![Somebody types /undo and picks the message that changed a file. Vitals asks, y says yes, and the chat says that it is undone.](media/guide/undo.gif)

`/undo` lists your messages that changed files. Enter takes one, and `y` puts its files back as they were. **It cannot take back what a command did elsewhere, or files that Git ignores.** It needs a Git project.

<details><summary>More about undo</summary>

It never touches your branch or what you staged. It changes nothing when somebody changed the same file since, or when something it has no copy of stands in the place of a file. Then it says what. When it takes back the work of several messages together, it says so.

</details>

## Your MCP servers

An MCP server gives agents tools for something outside your project, such as your tickets, your database or your calendar. Agents can use those that you have set up for Claude Code. Ask for what you want, and the agent looks whether one of them can do it.

### See them, and switch one off

![Somebody types /servers. The list shows tickets and calendar, which are the person's own, and orders, which comes with the project. The arrow goes to one, Enter switches it off, and the list says so.](media/guide/servers.gif)

`/servers` shows them all. Enter switches one off or on, only in Vitals.

**With an API key an agent in `auto` calls every tool by itself.** The safety check of Claude Code is not there then.

<details><summary>When they run</summary>

- The list says which one runs, for whom, how many tools it has, and why one does not work. `/mcp` is the same.
- Nothing starts before an agent needs it, so servers do not make Vitals or your first answer slower. One ends when no agent has called it for 10 minutes, when its agent is stopped, and when Vitals ends. At most 6 wait without work: with a seventh, the one that has waited longest ends.
- A server that can change things runs once for each agent, so that no agent works in the page or the account that another one opened. One that only reads is shared by the agents in a folder.
- Long answers come in parts of 30,000 letters, and the agent reads on when it needs to. Of pictures it sees 4 at once, with Claude Code only.

</details>

<details><summary>What an agent may do with them</summary>

| Mode | What it may do |
|---|---|
| `auto` | It uses tools that only read by itself. Claude Code's safety check looks at every other call, as it does with a command. With an API key there is no such check |
| `plan` | It gets only tools that change nothing |
| `ask` | You say yes to each call, or once for all calls of one tool, and see the server, the tool and all that it is given |

- Whether a tool changes nothing is what its server says. Vitals cannot check that. Switch a server off when you do not trust it.
- The servers of a project run only after your `/trust`, and are off again when its `.mcp.json` changes. The question and `/servers` show what each one would start, or which address it opens, with all its settings. A yes counts only when every server has a row on the screen: with many of them, make the window taller. The program and the package are always there. Of a very long one the middle is left out, and it says how much.
- What could be a password shows as `[hidden]`, also within options such as `JAVA_OPTS`. With `has shell signs` beside it there is a `;` or the like in it, which no normal password needs. A variable or header is shown when it says what runs, such as `NODE_OPTIONS`, or when it is harmless, such as `LEVEL=debug`. Any other reads `[hidden, 24 letters]`: when you do not know what that is, look into `.mcp.json` before you say yes. In `npx --token some-word` the word is shown, because it could also be the package that runs. After `-p` or `-u` Vitals cannot know that it is a password.
- Passwords in the settings of a server reach only that server. They are taken out of what it answers, but for those with fewer than 8 letters, which stand in normal text too often.

</details>

### Add one

```sh
claude mcp add
```

The next message knows it.

<details><summary>Where they come from, and what does not work yet</summary>

- Vitals reads the same lists as Claude Code: yours from `claude mcp add`, and those of a project from its `.mcp.json`. It has none of its own.
- Not there yet: servers that want a login in the browser, those with an address of the kind `sse` or `ws`, and those that make their password with a program (`headersHelper`). `/servers` says so beside them.
- Servers that come with a plugin of Claude Code are not in the list.

</details>

## Accounts

Vitals works with your Claude Code logins and with API keys. When one reaches its limit, work goes on with the next.

### See how much is left

![The page /usage shows two logins with how full each limit is and when it starts over, and a chart of the tokens of the last seven days.](media/guide/limits.png)

`/usage` shows how full each limit is and when it starts over.

<details><summary>More about the numbers</summary>

- In a terminal, `vitals usage` shows the same. The page has the address of each login, a chart of the tokens and the money of each of the last 7 days, which accounts, models and chats used them, and how busy the computer is.
- A `~` before money means that nobody charges you for it. It is what your subscription would have cost with an API key.

</details>

### Add a Claude Code login

The one you have works from the start. This adds another and calls it work:

```sh
vitals login work
```

In the browser, choose the account you want to add.

<details><summary>More about logins</summary>

- In the app, `/login work` does the same. Mostly the page in the browser is all there is to do. When it did not open, `c` copies the link, and when the page shows a code, paste it into the app. A chat that waits for a login says so: press Enter.
- The same command with a name you already have logs that one in again.
- A login that turns out to be one you have already is not added, because both would share one limit: log out of claude.ai in the browser first, then try again.

</details>

### Add an API key

1. Type `/account` and press Enter. Choose `all`.
2. Press `n`, and choose API key as the kind with Space.
3. Give it a name, choose Anthropic or OpenAI, and enter the key.
4. Press Enter to save.

<details><summary>More about keys</summary>

- The key is kept in a file only your user can read, and is never shown again.
- Another service that speaks the OpenAI format works too. It needs its address.

</details>

### Let a message wait for the limit

From 95% of a limit on, when no other account has room, a line over the message box says so: `week 96% used, starts over 3 Jan 21:30`.

| You want to | Do this |
|---|---|
| Send your message anyway | Enter, as always |
| Send it when the limit starts over | Ctrl+R |
| Put off what you sent, while the agent works and has not read it | Ctrl+R in the empty box |
| Take back what you put off | Ctrl+R in the empty box |

<details><summary>More about waiting</summary>

- Until then the chat shows `sends 3 Jan 21:30:` and your message. It is sent once, in the mode you saw. It goes earlier when there is room earlier.
- You can close the window, put the computer to sleep or start Vitals again. If the time has passed by then, it is sent soon after.
- What you put off later in the same chat is added to it. Ctrl+C stops the agent and leaves it alone.
- While the agent asks you something, it waits for your answer first.
- After an update, agents that still work keep the Vitals from before running. Ctrl+R puts messages off once the new one runs.

</details>

### Choose which one goes first

`/account` lists them in their order. `-` moves one up, `+` moves it down.

<details><summary>What happens when one is used up</summary>

- The next one takes over when an account reaches its limit or its login runs out.
- When all of them are used up, agents wait and go on by themselves as soon as one is free again.
- When the connection is lost, agents wait for it and go on by themselves too. Vitals looks again after 10 seconds, then more and more rarely, at most once a minute. Write in the chat and it looks at once.

</details>

### See or hide your address

Your mail address stands under the list of chats. **Before you share your screen**, `/widgets account` hides it. The same shows it again.

<details><summary>More about the address</summary>

- It is the address of the login this chat works with, over the limits at the foot of the list (Ctrl+L). A new chat shows the login it would use, and an API key its name. `/account` and `/usage` show the address of each login. When two logins have the same address, the name of the organisation stands behind it.
- When you log in to another account in a terminal, the app shows the new address within a minute, and at once when you open `/account`. When Claude Code does not tell who is logged in, no address is shown.
- Vitals keeps the address in memory only: it is in no chat and no file, and agents are not told.

</details>

## In scripts

`vitals run` starts a chat in this folder, waits until it is done and prints the answer:

```sh
vitals run "list the open TODOs in this project" > todos.txt
```

| It ends with | When |
|---|---|
| `0` | It is done |
| `1` | It failed or was stopped |
| `3` | It asks something. The question is the answer that was printed |

<details><summary>More about scripts</summary>

- Everything but the answer goes to the error output, so the answer can go into a file or the next command.
- Ctrl+C leaves the agent working. It is a normal chat, so you can open it in the app and go on from there. These list all chats and stop one:

```sh
vitals list
vitals stop "list the open TODOs"
```

</details>

## Commands in a chat

Type `/` in an empty box and choose. Enter does what the lit row says.

<details><summary>More about the list of commands</summary>

- It shrinks while you type, and goes on to what a command can take: `/model o` already shows `opus`.
- Tab only completes, Backspace goes back a step, Esc puts the list away and keeps your text.
- A slip such as `/modle` offers what you meant.
- What you use often stands on top, and Up brings the last command back.

</details>

### Agents

| Command | What happens |
|---|---|
| `/team build the export page` | Helpers build it, then somebody else checks it. See [Teams of agents](#teams-of-agents) |
| `/plan add a discount` | A plan first. Nothing changes until you say yes |
| `/review` | A second agent looks for faults in the changes |
| `/agents` | All agents on one screen, and what each one does. Ctrl+G too |
| `/helpers` | The helpers of this chat, and what each one did. Tab too. With a name behind it, that helper |
| `/pane` | A helper or another chat in a [pane of the terminal](#watch-one-in-a-pane-beside-you) |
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
| `/mode plan` | What it may do: `auto`, `plan` or `ask`. Shift+Tab does it too. See [Choose what it may do](#choose-what-it-may-do) |
| `/agent` | Name, model, effort and mode on one screen |
| `/timeline` | Your messages, to read again or go back to |
| `/compact keep the numbers` | [Makes a long conversation short](#make-a-long-conversation-short) for the agent. The words after it are up to you |
| `/continue` | Go on with work that stopped halfway |
| `/undo` | Take back the files a message changed |
| `/check` | The command that proves the work is right |
| `/yes` | What you said yes to for good in this chat, and takes it back. See [Choose what it may do](#choose-what-it-may-do) |
| `/trust` | Lets the project's own Claude settings (not in `ask`), MCP servers and Git filters run. `/trust off` takes it back |
| `/close` | [Takes this chat off the list](#close-or-delete-a-chat). `/close helpers` only its finished helpers |
| `/copy` | The last answer. `/copy code` and `/copy chat` too |
| `/name Invoice bug` | Another name for this chat. `/rename` is the same |

### Vitals

| Command | What happens |
|---|---|
| `/new fix the login page` | A new chat that starts with your words, or an empty one. `/clear` is the same |
| `/resume` | Find a chat of this folder and go on, or with Tab one of any folder, [also one from jcode or Claude Code](#go-on-with-a-chat-from-jcode-or-claude-code). With a name behind it, that one |
| `/closed` | [Find a chat you closed](#close-or-delete-a-chat) |
| `/deleted` | [Bring back a chat you deleted](#close-or-delete-a-chat), or delete it for good |
| `/setup [wish]` | An agent fits Vitals to you and your project, see [Make Vitals yours](#make-vitals-yours) |
| `/settings awake false` | Every setting, to read and to change. `/config` is the same |
| `/theme gruvbox` | Ready colours. Without a name, the whole app shows each one while you choose. `/themes` is the same |
| `/servers` | [Your MCP servers](#your-mcp-servers): which run, and one off or on. `/mcp` is the same |
| `/usage` | Limits, tokens, money, and this computer. `/cost` and `/stats` are the same |
| `/widgets` | Which numbers stand under the list. Enter switches one on or off |
| `/suggestions` | What Vitals would change, from how you use it. `/tips` is the same |
| `/account` | Your logins and keys |
| `/login work` | Logs that account in again, or adds a new one with this name. Alone it shows the logins you have |
| `/update` | What is new in Vitals, and installing it |
| `/changelog` | What changed in this version and before |
| `/help` | Every key that works right now |
| `/quit` | Close the app. Agents go on working. `/exit` is the same |

### Your own

Skills and commands you already made for Claude Code are in the list too. Vitals looks in `.claude/skills`, `.agents/skills` and `.claude/commands`, in your home folder and in the project.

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

- `--port 7900` behind any of them is for a Vitals on another port than 7717.
- Your data is in `~/.vitals`, or in the folder that `VITALS_HOME` names.

## Keys

### While you type

| Key | What it does |
|---|---|
| `Enter` | Sends the message |
| `Alt+Enter` | A new line. `\` and then Enter does the same in every terminal |
| `Up` | Brings back your messages and commands, one by one |
| `Shift+Tab` | The next mode: `auto`, `plan`, `ask` |
| `Tab` | Completes a command, or goes into a folder after `@`. Otherwise it goes to the [helpers of this chat](#answer-a-helper) and back |
| `Ctrl+C` | Ends [your own command](#run-a-command-yourself) when one runs. Else stops the agent and its helpers. When a message of yours waits, the agent reads that now instead, and goes on with its work. When no agent works, it empties the box. Twice closes the app |
| `Ctrl+O` | Opens and closes what the agent did |
| `Ctrl+R` | Near a limit: puts your message off until the limit starts over, or takes it back |
| `Ctrl+L` | Opens and closes the list of agents. In the list it goes back to the chat |
| `Ctrl+H` `Ctrl+J` `Ctrl+K` `Ctrl+L` | Left to the list, down to the message box, up to the chat, right again, as between windows in Vim. While you type, `Ctrl+J` stays a new line |
| `Ctrl+G` | All agents on one screen, with what each one does |
| `Ctrl+F` | Finds a chat |
| `Ctrl+1` to `Ctrl+9` | The agent with that number. `Alt` and the number does the same |
| `Ctrl+V` | Puts in a picture you copied, on a Mac |
| `Alt+Up`, `Alt+Down` | Your message before this one, and the one after |
| `Alt+Backspace` | Takes back a word. `Alt+Left` and `Alt+Right` move by words, `Alt+D` takes the next one, `Cmd+Backspace` the line, in terminals that send these. On a Mac, Alt is Option |
| `PgUp`, `PgDn` | A page up or down |
| `Esc` | Single keys, as below |

### After Esc

![After Esc and Space the app lists every key that works right now, in groups: go to, this agent, work, search, view and Vitals, each with its key in front.](media/guide/keys.png)

Press Esc first. Then one letter is enough, and Space shows those that work right now. `i` or Enter leads back to typing.

You can move each of them. The last column is its name in the settings, so `/settings keys.stop z` puts Stop on `z`.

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

These cannot be moved:

- The arrows go step by step, and Right opens a step.
- Home and End go to the oldest and the newest.
- `1` to `9` open an agent by its place in the list.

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

Three ways, all the same:

1. Type `/settings` and pick one.
2. Tell an agent: "take the rose theme".
3. Write into the file `~/.vitals/vitals.lua` and open the app again:

```lua
vitals.model = "sonnet"
vitals.notify.done = false
vitals.theme.name = "blue"
vitals.keys.next = "l"
```

`/settings slots default` puts the usual value back. When something in the file is wrong, the app says what, and uses the usual values until it is fixed.

### Work

| Setting | What it does | Default |
|---|---|---|
| `slots` | How many of the agents that other agents and automations start work at once, 1 to 64. After `vitals restart` | 8 |
| `alone` | How many turns in a row an agent works for other agents before it waits for a word from you, 5 to 1000. What you write to a lead counts for its helpers too. An agent can change it only with your yes | 25 |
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
| `motion` | The small heartbeat beside what an agent does now moves. With `false` it stands still | true |
| `widgets` | The numbers under the list of agents, in your order. `none` is none | account limits context |

### Helpers

| Setting | What it does | Default |
|---|---|---|
| `team` | The helpers of the open chat: at the `top`, as `rows` above the line you type in, or `beside` the chat | top |
| `panes` | Helpers in panes of the terminal: `auto` opens them, `ask` only tells you, `off` does neither | off |
| `panes_most` | How many such panes at once, 1 to 6 | 2 |

### Numbers

They stand under the list of agents, and in the last row while the list is closed. `/widgets` switches them on and off. `/usage` has all of them at any time.

In the file, name them in the order you want: `vitals.widgets = "account limits tokens"`. In a narrow window the last row keeps those that fit, the last ones the longest.

| Name | What it shows |
|---|---|
| `asks` | How many agents ask you something |
| `working` | How many agents work |
| `failed` | How many agents failed |
| `cut_off` | How many agents were cut off in the middle |
| `queued` | How many agents wait for their turn |
| `limits` | How much of each limit of that account is used, with a small bar where there is room. Red from 80% on |
| `account` | Whose login this chat works with: its mail address, or the name of an API key. In a new chat, the one it would use |
| `spend` | What all agents cost today |
| `tokens` | What this chat has used |
| `context` | How full the conversation of this chat is. Red from 85% on, see [`/compact`](#make-a-long-conversation-short) |
| `computer` | How busy the whole computer is, by all programs and not only Vitals |
| `vitals` | The memory Vitals itself uses |
| `load` | The memory your agents use, with all they started |
| `agents` | How many agents there are |

### Notifications

You hear from Vitals when the work you asked for is over, when it failed, or when an agent needs you. Click the notification: the window that shows this chat comes to the front, or else the one you used last. With no window open, a new one opens.

| Setting | What it does | Default |
|---|---|---|
| `notify.need` | When an agent asks you something | true |
| `notify.failed` | When an agent fails | true |
| `notify.done` | When an agent has finished, with all that its helpers do | true |
| `notify.helpers` | Also when a helper finishes or fails. A helper that asks you something always tells you | false |

<details><summary>When it stays quiet, and what a click can do</summary>

- Nothing comes while helpers still work on it, or while a message of yours waits. You hear it when all of that is over.
- A command that runs on in the background after the answer holds nothing up. When it ends and the agent has something new to say, you hear that too.
- An agent that looks at something again and again, with a reminder it sets itself, tells you when it stops looking.
- Nothing comes about a chat that you are looking at: its window is in front, and you pressed a key or moved the mouse there in the last minute. Your terminal has to tell Vitals when you leave its window. Most do, tmux only with `set -g focus-events on`.
- In Rex, WezTerm, tmux, and kitty with remote control, a click goes to the very pane. Other terminals come to the front with the window they had there last.

</details>

### Colours

![Somebody types /theme and goes with the arrow key from mint to blue and orange. The whole app takes the colours of each, and Enter keeps orange.](media/guide/themes.gif)

`/theme` has fifteen ready looks. The arrows show each one on the whole app. Enter keeps it, Esc leaves all as it was.

| Theme | What it is |
|---|---|
| `mint` | White on the ground of your terminal, with a soft green. The usual one |
| `blue` | The same with a light blue |
| `orange` | The same with a warm orange, and blue for what waits for you |
| `rose` | The same with a pale rose |
| `light` | Black with a dark green. It comes by itself in a terminal with a light ground, as long as you set no colours of your own |
| `tokyonight`, `gruvchad`, `gruvbox`, `catppuccin`, `dracula`, `nord`, `onedark`, `rosepine`, `kanagawa`, `solarized` | The dark ones you may know from your editor, each on its own ground |

You can also set single colours. They win over the theme. Write them as `#RRGGBB`, `#RGB` or `rgb(76, 157, 255)`:

| Setting | What it colours | In `mint` |
|---|---|---|
| `theme.accent` | The line beside your own words, marks, and what is alive or changed | `#83E8C3` |
| `theme.need` | Everything that waits for you. Another colour when your accent is too near to it | `#FFB066` |
| `theme.cool` | Headings, titles of menus, links, what an agent read, and functions in code | `#7FB8FF` |
| `theme.warm` | What it ran, commands, and numbers | `#E8C4A0` |
| `theme.green` | What it changed, what went well, and texts in code | `#83E8C3` |
| `theme.aqua` | What it searched, files and folders, and smaller headings | `#7ADCE6` |
| `theme.yellow` | Warnings, and the branch | `#F0D68A` |
| `theme.purple` | Other agents, models, and the words of a language in code | `#B9BEFF` |
| `theme.bad` | Failures | `#F45249` |
| `theme.background` | A ground that Vitals paints over the one of your terminal. A terminal that does not tell its colours always gets one | none, your terminal shows |
| `theme.text` | Ordinary text | `#E3E5E7` |
| `theme.strong` | Your own words, names and other bold text | `#FFFFFF` |
| `theme.soft` | Quiet text such as times, and what was done | `#7B7D82` |
| `theme.live` | Agents at work and what they changed, when that should not be the accent | as the accent |
| `theme.selected` | The ground of text you select | a dark accent |

All other shades are made from these. `theme.panel`, `line`, `you`, `ran` and `hit` from older versions do nothing any more. A file that still has them stays good.

### Keys you can move

`keys.` and the name from [Keys](#keys), such as `keys.stop`. A key is one character, `tab` or `space`. Vitals keeps Enter, Esc, the arrows, `j`, `k` and `1` to `9` for itself, and says so when two actions would share a key.

## Safety

**An agent works with your rights in your folders. Vitals is not a sandbox.** Use one for code you do not trust.

### What an agent can do

- Vitals asks you before one of its own tools saves, changes or deletes something that runs later without you. An agent with a shell can still edit files, those of Vitals too.
- Such a question shows everything to the letter. A character you could not see is written as its code, such as `\u{200d}`.
- Stop ends what an agent started. A program that cuts itself loose on purpose, as some servers do, can go on after a crash of Vitals. Look for it before you send the prompt again.

### What a project can do

A project can bring its own Claude settings, in `.claude/settings.json`. They can run commands on your computer, so **they are off until you say yes with `/trust`**. A note in the chat tells you when a project has some.

- In [`ask`](#choose-what-it-may-do) they stay off after that too.
- While they are off, its hooks and permissions do not count, and Claude does not get the project's rules for single files or the `CLAUDE.md` of deeper folders by itself.
- A project can bring MCP servers too, in `.mcp.json`. They can be programs, so agents get them only after the same yes with `/trust`, then in every mode. In `ask` each call still asks you, but looking for a tool can start them. When that file is another one, they are off at once, and Vitals asks again.
- The other notes for agents, such as `CLAUDE.md` and `AGENTS.md`, always arrive. They are words, and nothing in them runs by itself.
- Your yes holds for that file as it is, in every copy of the project. When it is another one at the start of a turn, Vitals asks again.
- Vitals does not look at the scripts that the file starts, and in a project you trust, a change during a turn counts at once.

### Your own Claude settings, and those of a company

- Yours, in `~/.claude/settings.json`, do not count in Vitals, in any mode: neither what they allow nor their hooks.
- Those that a company sets for Claude Code do count, in every mode. By its documentation they stand above ours, so a hook in them could answer in your place, also in `ask`. We have not tried that.

### Programs that Git starts

- The Git of a project can name programs that Git starts by itself. Vitals uses Git for save points and copies, and keeps those programs off.
- So a project's Git hooks do not run when an agent gets a copy of its own, and Git downloads nothing for it. In a project that you cloned without all its files, a copy may therefore fail.
- File filters change files when Git fills a copy, as Git LFS does. Yours run as always. When the settings inside the project's `.git` folder name some, or include other settings under a condition, an agent gets a copy of its own only after `/trust`. A clone never brings such settings, but tools such as `git-crypt` write them there.
- If you have Git LFS, it fetches missing files for a copy by itself. So the same `/trust` is needed when the project's own settings name a program for that: `core.sshCommand`, `core.askPass`, `credential.helper`, or an extension or transfer program of LFS.

### What leaves your computer

- Vitals listens on this computer only, and every request needs a key.
- Once a day, while the app is open, it asks GitHub for the newest version. That request says nothing about you or your work, but GitHub sees your internet address, as with every page you open.
- `/settings updates off` ends it. Then Vitals asks only when you open `/update` or run `vitals update`.

### Your logins, keys and data

- Everything Vitals keeps is in `~/.vitals`. Copy that folder to back it up, but **share it with nobody: your API keys are in it.**
- It runs your own Claude Code and never reads the secret of its login, only who is logged in. That address is shown to you and saved nowhere.
- Your API keys are replaced by a stand-in in everything Vitals saves or shows.

## When something is wrong

| What you see | What to do |
|---|---|
| `command not found: vitals` | Your terminal does not look in `~/.local/bin`. Add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc` and open a new window |
| The installer says a file "could not be downloaded" | Check your connection and run it again. If it stays like this, [build it yourself](../CONTRIBUTING.md) |
| An agent does not find a program that you have | Vitals takes the `PATH` of your login shell, as `.zprofile`, `.zshenv` or `.bash_profile` set it. What only `.zshrc` or `.bashrc` adds is there when you start Vitals in a terminal |
| "Vitals is not running" | Press Esc, then `S` to start it again. No chat is lost |
| "1 agent was cut off" | The computer or Vitals stopped in the middle. Press Esc, then `o` to go on with this one or `C` for all. It is your choice, because the last step may run twice |
| An agent waits "for a free slot" | 8 agents already work for other agents or on their own. It starts when one is done. What you send yourself never waits. `/settings slots 12` and then `vitals restart` allow more |
| "It has worked 25 turns in a row without you" | Agents woke each other that often with no word from you, so Vitals stops it before it uses up your limit. Write to it, or tell its lead to go on with it. `/settings alone 100` allows more, such as for a night |
| Vitals says "Memory is almost full" | The line names what takes most of it. Nothing is stopped or held up. Close what you do not need, or let fewer agents work at once |
| "Waits for work, free again at 15:40" | All accounts are used up. It goes on by itself then, or at once when you add another account |
| "Waits for the connection" | The model cannot be reached. The agent goes on by itself when the connection is back. Ctrl+C ends the wait |
| "The model cannot be reached, though there is a connection" | Something stands between Vitals and the model, such as a firewall, a VPN or a proxy. Change that, then send your message again |
| "Damaged files: ..." | A file with your automations, project checks or usage could not be read, so that list starts empty. The old file is in `~/.vitals/damaged`, in case you can repair it |
| A login ran out | Press Enter in the chat that waits, or use `/login`. In a terminal, `vitals accounts` names it and `vitals login` with that name logs it in again |
| "Port ... belongs to another program, or to a Vitals with other data" | Start with `vitals --port 7900` or another free number |
| The hooks or permissions of a project do nothing | They wait for your yes: `/trust`, see [Safety](#safety). In `ask` they never count |
| Undo says it cannot | Usually you or another agent changed the same files later. It says why, and changes nothing |
| Alt+Enter does not make a new line | Your terminal keeps that key. Type `\` at the end of the line, then Enter |
| Anything else | [Open an issue](https://github.com/R7rainz/vitals/issues). Say what you did, and leave out keys and private code |
