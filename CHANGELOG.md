# Changelog

What changed for people who use Vitals, the newest version first. In Vitals: `/changelog`.

## 0.1.2 (2027-01-01)

Long conversations made short, your MCP servers, and your files and commands right in a message.

### New

- Near a limit you can let a message wait. From 95% on, when no other account has room, a line over the message box says how full the limit is and when it starts over. `Ctrl+R` puts your message off until then, and `Enter` still sends it at once. It goes by itself, also when you have closed the window or started Vitals again. `Ctrl+R` in an empty box puts off what you sent while the agent works and it has not read, or takes back what you put off.
- When the connection is lost, the agent waits and goes on by itself when it is back. Before, the turn ended with an error.
- You see how full the conversation is: `context  ▄▄▄▁▁ 62%  76.0k left` under the list of agents, or in the last row. From 85% on it is red and offers `/compact`. When nobody says how much a model takes, it shows the tokens alone. If you picked your own numbers, `/widgets context` adds it.
- Agents can use your MCP servers, those you have set up for Claude Code. Ask for what you want, and the agent finds the tool for it. A server starts only when it is needed. `/servers` shows them all and switches one off or on. Those of a project need your `/trust` first, and the question shows what each of them would start.
- `@` in a message finds files and folders of the project while you type: `look at @appbl`. Enter puts the name in, Tab looks into a folder. What Git ignores is left out.
- `!git status` runs a command yourself, at once, in the folder of the chat. You see what it prints, and the agent knows it with your next message. `Ctrl+C` ends it. It is one line with no blank after the `!`, and the last row says so before you press Enter. An error that you paste stays a message.
- `/compact` makes a long conversation short: the agent goes on from a summary, and each message costs less again. Your chat stays whole on the screen. Say what matters with it: `/compact keep the numbers`. If it goes wrong or you stop it, the agent still knows everything.
- In `ask`, answer `all` to say yes to every step of that kind in this chat: the very same command, changes to files in the project, or one tool of an MCP server. The question says what it covers. `/yes` shows what you gave and takes it back.
- `/theme` shows all ready colours on the whole app while you choose. Well-known ones are there now: `tokyonight`, `gruvchad`, `gruvbox`, `catppuccin`, `dracula`, `nord`, `onedark`, `rosepine`, `kanagawa` and `solarized`.
- You see what an agent is at: whether it waits for the model, thinks, writes, prepares a command or runs one, and for how long. Before, it said "Thinking" also while nobody answered. When the model does not answer, it says so, why, and when the next try comes. When it is quiet for long, it says whether it is still running, and how to end it.
- A small heartbeat runs while an agent works, as on a monitor, and lies flat while it only waits. You also see it in the lists, and at the top while you scroll up. `/settings motion false` keeps it still.
- Every colour comes from the theme you picked, also the grey ones and the thin lines.
- Steps, commands, what they print and changed lines have colours: each kind of step its own, errors red, warnings yellow, files aqua. A thin line stands beside what a command printed, and another one parts each message of yours from what was before.
- Answers have more colours: headings, lists, files, numbers and links each have their own, and code looks as in your editor, in a thin frame with the name of its language.
- The theme `gruvchad`, with the colours of the one for Neovim. `theme.green`, `aqua`, `yellow` and `purple` change the new colours in every theme.
- More colours around the chat, and each means one thing everywhere: every agent has a sign in the colour of its state, and mode, model, folder and branch have one each. Numbers go from green to yellow to red as they fill up, and keys and commands stand out from their words.
- Thin lines set things apart: the list from the chat, the name of the chat from its text, and a frame around the message box and everything that opens. The frame of the box is in the colour of a question while an agent asks you something. In a small window there are none, so the text keeps its room.
- While helpers work, the chat says that Ctrl+C stops them too, and how many.
- A thin line stands between chats side by side (`v`).
- `Ctrl+H`, `J`, `K` and `L` go left to the list, down to the message box, up to the chat and right again, as between windows in Vim. `Ctrl+K` no longer deletes the rest of a line.
- In every box you type in, `Option+Backspace` takes back a word, `Option+Left` and `Option+Right` move by words, `Option+D` takes the next word, and `Cmd+Backspace` takes back the line, in terminals that send these keys.

### Changed

- In a Git project answers begin sooner and use less of your computer, most of all in large projects and when a message changes no files.
- Open windows need much less of the processor: while an agent works, while another chat works, and when a chat is long. A window that stays open for days also takes less memory. What old, folded steps printed is read from the disk again when you open or search them, which can take a moment in a long chat.
- The whole path of the folder and its Git branch stand with the name of the chat now, and are no longer cut in the last row. When the agent works somewhere else, you see that place: `works in ~/shop-login   branch fix/login   worktree`. The lists of agents say it too.
- More of the window is for the chat. The margins are half as wide, and up to 8 blank rows around the title, the message box and the last row are gone.
- Each of your limits has a small bar beside its number, such as `week  ▄▄▖▁▁ 52%`.
- Ask for something new while an agent is busy, and it can give that to a helper instead of making you wait. It can also have a helper review its own work. It does not split one job by itself yet: write `/team` in front for that.
- An agent hears of a quick helper at once, also while another one still works on something else, and of a helper that left a server running.
- What helpers report stands in the chat of their lead as one row for each: its name, how it went and how its answer begins. Enter shows all of it. What was meant only for the agent is gone from there.
- Vitals has a new website. The guide is now at https://r7rainz.github.io/vitals/guide/, and old links into it still arrive.
- The guide shows the real app: short recordings with the keys to press, a few words beside each, and the details folded away until you need them.
- A click on a notification brings you to the agent it is about: the window that shows its chat comes to the front, or else the one you used last. Before, every open window went to that chat and none came to the front.
- You get a notification when all the work you asked for is over, with the first line of the answer, and no longer while helpers still work on it. Each question of a helper comes to you, also when several ask at once. Nothing comes about a chat that you are looking at.
- Agents no longer wait because the computer is busy. All of them work at the same time, however many commands run, and still behind your own programs. Before, a busy or warm computer held each command for up to 4 minutes.
- What you send starts at once, always. It no longer needs a free slot, so `slots` counts only what agents and automations start.
- When memory is almost full, one line says so, with the program that takes most and how much your agents take. Nothing is held back.
- Vitals sits on your terminal now: its own ground, picture or see-through window stays, and nothing is painted over it. Only a terminal that does not tell its colours gets a painted ground, as before. In a light terminal the light colours come by themselves. `/settings theme.background` paints a ground again.
- `vitals resume`, `vitals --resume` and `/resume` show the chats of the folder you are in, also those from jcode and Claude Code. `Tab` shows all folders.
- Answers are easier to read. Tables have bold names over one thin line, and in a narrow window each row stands on its own. Headings, code, quotes and lists of tasks each have a look of their own. What you copy has none of these lines in it.
- Agents are asked to put the answer first, then what you need to judge it, then what is still open.
- What waits for you is a warm orange instead of pink. In the `orange` theme, and beside an orange accent of your own, it is blue.
- Your own messages are white beside a line in your colour, so you find them again while you scroll. They look the same everywhere: in `/resume`, while they wait over the box, and when you point at their time.
- An agent that has answered takes your next message at once, also while a command of it still runs in the background. It says so then, instead of "thinking". Before, your message waited until that command ended, which could take an hour. The command goes on, unless you changed the mode, the model or the effort before that message. When it ends after you switched to `plan` or `ask`, the agent goes on only in that mode.
- In a project with very many files, a new agent says that the state of the project is being saved, or that it makes its own copy. Before, it said for many seconds that it waited for a free slot.
- What you write while an agent works no longer costs that work. A command that runs goes on in the background, the agent reads your message within a few seconds, does what it asks, and goes on where it was. While it thinks or writes, it finishes that first. `Ctrl+C` makes it read your message at once. Its helpers and its commands go on. Only a Claude Code that does not react any more has to be ended for that, with what runs in it: then the chat says so, the agent hears what was lost, and what it had not begun with it gets once more. Pressing it again right away stops nothing. Without a message waiting it stops the agent and its helpers, as before.
- Over the box it says "next" until it was read, then it stands in the chat. After you changed the mode, the model or the effort it still waits for the next turn, and so does a command such as `/review`. `/undo` says so when it takes back the work of several messages together.
- An agent starts sooner after you press Enter. What Vitals notes about your files before each message, for `/undo`, takes fewer steps, and several at once.
- Agents of a team can talk while they work. A message is read after the current step, not only after the whole turn.
- Helpers work longer on their own. When nobody has written to a team, each helper still stops after 25 turns and asks you, and now a word to the lead counts for all its helpers. `/settings alone 100` sets another number, from 5 to 1000.
- Vitals needs less memory while many agents work: one small program keeps your Mac awake for all of them, and no longer one for each.
- The first page no longer reads thousands of old chats of jcode and Claude Code to find one of this folder. It looks at the newest 100, and the list still shows them all.
- When you change the mode while an agent works, the last row says both until that turn ends, such as `auto, then plan`. Before, it said `plan` at once, though the turn still ended in `auto`. The chat also names the helpers that end their turn in the old mode.

### Repaired

- The pane of a helper closes when its work is done, also when you wrote or clicked in it, and its lead can close such a helper. Before, one key from you kept both open for good. While you use the pane, it stays.
- A new file in a folder that held only ignored files is now part of what a turn changed: you see it, `/undo` removes it and a review looks at it.
- When an ignored folder became a file, or an ignored file a folder, the changes of that message could not be undone. Now they can.
- `/undo` no longer removes files from an ignored folder when that folder had taken the place of a file before the message you undo.
- On a Mac, `/undo` no longer takes back what another agent wrote in the same folder when that one spelled the name of a file in another way, such as `readme` for `README`.
- `/undo` takes back all that a message changed, or nothing and says what is in the way. Before, it could stop in the middle, with some of your files gone.
- When a message only opened a private file to others, such as a key, `/undo` makes it private again.
- When Vitals was ended while it noted your files, a later `/undo` could delete what now stood in the place of a file. It leaves that alone now.
- `/undo` no longer deletes files in a folder that nobody could read until the message opened it.
- On a Mac, `/undo` no longer deletes a file when the message only changed a letter such as `é` in its name to a capital one.
- With very many agents at once on a busy computer, a window could go on showing one at work that had long finished. Vitals notices now when a window missed something, and the window brings itself up to date.
- When you switch a chat to `plan` or `ask`, or take back `/trust`, a turn that runs now ends as it began. The chat says so, also of helpers, and after `/trust off` of other chats in the project. Stop ends it at once. Nothing after that turn can do more than you set: no repair after a failed check, and no agent that waits for its command in the background. That command runs on, and the agent hears when it has ended. Before, an agent could sometimes go on with its old rights.
- An agent no longer misses a result of its helpers when you write to a helper that has just finished, when the agent gives that helper more work or writes to it while it works for you, or when you had stopped the agent. A helper that waits for another one now also starts when you stopped a server that the other one had left running.
- The result of a helper is no longer lost when Vitals or the computer is cut off in the moment it reaches the agent that leads it, nor when a message of yours goes first and you then stop that turn. It comes with your next message.
- Text that stands unsent in the message box of a window stays there. Before, another window that you opened meanwhile had the same text in its box, and Enter there sent it a second time. When a window is closed or has crashed, one that you open later still offers you its text.
- After an update, every open window becomes the new version by itself, in the same chat and with what you had typed. Before, a window from before the update could go on for hours and show messages as waiting that had long been answered.
- In Rex, a pane with a chat at rest could stay empty until the mouse moved over it. Vitals now gives Rex a reason to draw it every second, which should end that. If you still see an empty pane, please report it.
- In the themes `gruvchad` and `gruvbox` a warning and the branch are orange now, so they no longer look like an agent that asks you something.
- In a small window the message box stands free beside the list, and the menu of keys covers the list below it.
- Code that is indented with tabs has its colours, and what a program prints in a newer way of writing colours shows the right ones.
- The question whether you trust a project hides passwords better and shows better what its servers start. A long password after `--password`, `--secret` or `--token` is hidden whatever it looks like, and so is one within options such as `JAVA_OPTS`, while the rest of them stays readable. Names such as `KEYCLOAK_URL` and `XCODE_PATH` are no longer taken for secrets. However long the settings are, you see the program and the package of a server, and how much was left out. In a small window, a server with many settings no longer pushes the next one out of sight, and a yes counts only when every server has a row on the screen.
- `/usage` counts what a chat with a Claude login cost only once. Before, each message was booked with the cost of the whole conversation so far, so a long chat showed several times too much. The tokens were right. What was booked wrongly stays, and is gone from `/usage` after 7 days.
- When your terminal cannot open a pane for a helper just then, such as with the lid closed, that no longer looks as if the helper had failed. It works on, and Vitals tries again after a minute, then more and more rarely. Before, no helper got a pane any more until you opened Vitals again.
- An agent that you stop together with its helpers stays stopped. Now and then the report of a helper started it again a moment later. What its helpers and other agents had told it by then is no longer lost: it reads that with your next message, and until then the chat shows it.
- In a narrow window the first choices of a new chat no longer begin with stray dots.
- In a narrow window you can read what a helper asks you. The question takes the empty places in its row now.
- In a narrow window `/usage` shows the whole name of each account, model and chat over its numbers, when it does not fit beside them.
- A helper that has its place but takes long to start no longer looks as if it still waited for one. It counts as working, and its lead hears the same.
- A second window opened right after you sent the first message shows that chat, and no longer an empty one with the first letter of it.
- Agents find the programs that your login shell finds, wherever you start Vitals from. Before, some could be missing, such as those of Go or Rust. In zsh and bash that is what `.zprofile`, `.zshenv` or `.bash_profile` add to `PATH`. What only `.zshrc` or `.bashrc` adds is there when you start Vitals in a terminal.
- A message that waited for the next turn is kept when Vitals is killed or the computer goes down right as the turn before it ends. The chat offers to go on with it. Before, it stood there as waiting and was never read.
- What you wrote for a turn that ended before the agent read it now comes along until an agent has really begun to answer, also when several turns in a row fail or no account has room. Before, it could get lost when a helper reported in between.
- An agent changes no settings, automations or reminders in your name in a turn that also has what another agent wrote to it before, such as after a stop. It noticed that only of messages that came during the turn.

## 0.1.1 (2026-12-31)

A new look, and your chats from jcode and Claude Code.

### New

- A new look: black, quiet, and one line that beats while an agent works. What an agent says stands out, and what it did is one row that `Ctrl+O` opens.
- When an agent leads helpers, they stand under the name of the chat: who they are, how far they are and what they do now. `/settings team beside` puts them back at the side.
- `Ctrl+L` opens and closes the list of your agents, also while you type.
- Five themes, `mint`, `blue`, `orange`, `rose` and `light`: `/settings theme.name` shows each on the whole app while you choose. Your own colours still win.
- Go on with a chat from jcode or Claude Code. `vitals resume`, `vitals --resume` and `/resume` show those chats beside your own, with branch, messages and size. Enter brings a copy here, and the original stays as it is. The chat says when a part of it is missing, and which messages may not be yours. One from Claude Code goes on as the same conversation when its login is an account here.
- A chat from there starts in `ask`: it asks you before it changes a file or runs a command, because text in an old chat could give orders. `Shift+Tab` changes that when you trust it.
- The foot of the list shows the mail address of the login the open chat works with, over its limits. With the list closed it stands at the bottom right. `/account` and `/usage` show it for each login. It is saved nowhere, and `/widgets account` hides it.

### Changed

- The numbers moved from the top to the foot of the list, and show only your login and its limits until you choose more with `/widgets`. If you chose your own numbers before, switch `account` on there.
- When work moves on to another account, the chat says that it is a login: "Goes on with the login work, because the login main is used up until 15:40".
- After this update the limits of a login are empty until its next answer.

### Repaired

- Log in to another Claude account when yours is used up, and your chats go on with it, also when you did that in a terminal or while Vitals was closed. Before, the new login could be taken for used up as well, and everything waited for days.
- "Stopped" now appears after the agent's command has ended, not before.
- `Tab` goes straight to the helper that asks you. Before, it could stop at another one that then got your answer.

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
