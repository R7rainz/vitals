# How Vitals looks

Quiet, with a heartbeat. The terminal's own ground, words and space, and one line that beats while an agent works.
Read this before you change anything in `tui/`. Colours and signs are in `tui/look.blood`, ready themes in `config/themes.blood`, nowhere else.

## Rules

1. **Speed first.** Everything is text cells, worked out from what is in memory. One small sign moves, see [What goes on now](#what-goes-on-now), and
   nothing else has a timer. No reading of a history to draw a list. A key shows in under 5 ms, and an idle app uses no processor time. What costs more does not go in. Every
   item in sight is laid out once and its rows are kept (`tui/kept.blood`), so whoever changes an item must call
   `Story.touch`. What folded steps far above printed is only on disk until somebody opens or searches them (`tui/spare.blood`).
2. **The terminal, words, space, and thin lines.** A thin line parts what does not belong together, see [Lines](#lines). None is double or thick, and there
   are no bands or tags in capitals. Nothing has a ground of its own but what is chosen or
   selected. Everywhere else the terminal shows, with its colour, its picture or what shines through it. Rank comes from three steps, white and
   bold, normal, soft, and from blank rows.
3. **Every colour means one thing.** The accent is the line beside the person's own words, and what is alive or changed. The other one is what needs the person, and nothing else
   has it. Red stays for what went wrong.
   Six more only sort what is on the screen, and each sorts the same thing everywhere. A row has two to four of them, and most of the
   screen stays in the colour of text. A colour never says something alone: a word, a sign or a number stands with it.

   | Colour | On the screen | In code and output |
   |---|---|---|
   | `cool` | headings, titles of menus, links, what an agent read | names of functions |
   | `warm` | what it ran, commands in a text | numbers |
   | `green` | what it changed, what went well, new lines | texts |
   | `aqua` | what it searched, files and folders, smaller headings | paths |
   | `yellow` | a warning that needs nobody, the branch, and in bold what a yes lets happen together with an earlier one | kinds of things |
   | `purple` | other agents, models | words of the language |
4. **One heartbeat in two sizes.** The line under the text field moves when a step comes. The small one beside the words of a turn beats while it goes on.
5. **What the agent says is the brightest text.** What it did is one sentence, closed, each part in the colour of its kind. Nobody has to read a command to follow a chat.
6. **Words at the left, numbers at the right edge.**
7. **Never made up.** What nobody knows is not drawn: no share without a list of tasks, no 0 for an unknown number.
8. **Plain words.** What a command is for comes before the command.

Every colour is one of the theme or a mix of two of them, and `tui/theme_tests.blood` looks at whole screens for that. What could not be read on its ground
goes towards the theme's own text (`readable`), never towards a fixed colour. Each one is also a setting. Text has a contrast of at least 4.5 to 1, and what needs the person has another hue than the accent.
When somebody sets an accent too near to it, it takes the one of another theme (`Look.of`), unless they set that too.
`tui/look_tests.blood` works both out for each theme on many grounds. Without colour bold, dim and underline take over, and without
the dots for it the heartbeat is drawn with lines.

## The ground

- The app asks the terminal for the colours of its ground and its text, and waits for the answer with its first picture, at most `ANSWER_MS`. It asks
  again when the terminal says that it turned light or dark. One that never answers, as inside `screen`, gets the ground of the theme painted: it
  could be white.
- Those two are only for the sums: what is mixed with the ground, such as the oldest beat, and how far a colour of a theme has to move to be read
  there (`readable`). Text takes the terminal's own colour when that is calm and stands out enough.
- On a light ground the `light` theme comes by itself. Who picked a theme keeps it: one for the other kind of ground paints its own, and so does
  `theme.background`. Only then does the caret get a colour.

## Lines

All of it is in `tui/edges.blood`, in the ink `Rule`, with round corners.

- **One line** goes down between the list and the chat, and between chats side by side, one across under the head of the chat, and one over the numbers at the foot of the list.
- **The message box** has an edge all around: in the accent while the person writes in it, and in the colour of a question while the agent asks. Its
  lower edge is the heartbeat.
- **What opens** (commands, keys, pickers, forms, questions) has an edge with its title in it (`App.window`). A question has the colour of one.
- **The window belongs to the chat.** The text begins 3 cells from the border and ends 3 before it (`AIR`), 2 without lines. One blank row stands above the
  title from 30 rows on, none under the last row, none around the message box, and one before each message. Blank cells that say nothing go to the answers of the agent.
- **They cost nothing** of the chat. The upper edge of the message box stands where a blank row parts it without lines, and holds the note that a question goes on. The others stand in cells that are blank without them. Only the commands and the
  menu of keys give a few cells of their width for their edge.
- **A window under 80 columns or 24 rows has none** (`App.has_lines`).

## A chat

```
      Card payment   Waiting for 3 of 4 helpers                                        1 asks you
      ~/Documents/shop   main

      Page          ⠤⠤⠤⠤⠤⠤⠤⠤ 3 of 4   Builds the card form                                    3m
      Tests         ⠤⠤⠤⠤⠤⠤⠤⠤ 1 of 3   Writes the test for a refused card                      1m
      Translations                    German and French are in                              done


      Build the card payment, and split the work.                                          12:03


      Three parts can go at the same time.

      Read 12 files, started 4 helpers                                                       38s


    ╭──────────────────────────────────────────────────────────────────────────────────────────────╮
    │ |Write to Card payment                                                                       │
    ╰⠤⠤⠤⠤⠤⠴⣦⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠼⣦⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠼⣧⠤⠴⠦⠤⠤⠤⠤⠤⠤⠤⠤⠴⣦⠤⠤⠤⠤⠤⠤⠤⠤⠤⠤⠼⣦⠤⠤⠤⠤⠤⠤⠤╯

      auto   opus 5.6                                      / commands    Ctrl+L agents    Ctrl+O work
```

- **The top row** has the name, for a helper its lead before it, what the chat itself does not show, and at the right who asks, unless the list shows
  every one of them. It is all there is above the chat, but for the team.
- **The person's words** are white beside a line in the accent, with their time at the right and room around them. A thin line parts each of
  them from the turn before, but not in a low window. They are shown as typed,
  and no answer can draw that line, so nobody else's words can pass for theirs. A task that another agent gave is
  soft, with the name of that one over it.
- **What a turn did** is one sentence after the words it belongs to: "Read 3 files, changed 1, ran 2 commands", how long at the right. While it runs,
  what happens now comes first, behind the sign. Ctrl+O or a click opens the steps: what it was, on what, how long, and what it printed or changed.
- **The end of a turn** has a row for each changed file with its count of new and gone lines, and what the project's own check said. After five files
  the rest is counted.
- **A question** is bold and in its own colour, and nothing stands below it. What Vitals adds about how to answer is soft.
- **A step that waits for a yes** is counted only once it ran. Until then the sentence says "asks for 1 command". A no is "you said no", and is not red.
- **A question that waited for a yes** folds to one row once it is decided: "You said yes: npm test". Enter or a click opens it. One that got
  neither a yes nor a plain no has a row of its own under that: "Nothing was changed".
- **Such a question that is longer than the screen** starts at its top. The free row over the box says how much is left and which key reads on. A small
  window says it in the box.
- **A yes counts only for what was on the screen for `PAUSE_MS`**, and never from a key that is held down (`App.takes_yes`). A key that decides
  something at once, without a question, looks at `App.held` too.
- **The place** is the folder from `~` on and the Git branch, in the inks of both. Where the agent works elsewhere it is `works in ~/shop-login   branch fix/login
  worktree`. It stands at the right of the name, or in a row of its own under it where both do not fit. What gives way first are the words `branch` and `works`,
  then the middle of the path. The last folder and the branch stay the longest (`place_pieces`). A low window cuts it beside the name. Never in the last row.
- **The last row** says what the next message goes to: mode, model, effort. While a turn runs on in another mode it says both, such as
  `auto, then plan` (`Agent.runs_in`). At its right stand the keys, until the person has used a
  command and writes. Then, with the list closed, the numbers stand there.

## What goes on now

One row, at the end of the chat: the sign, what happens, for how long, and what the turn did so far. The seconds go on without any news. Each says only what an event has
proved. `core/phase.blood` works it out, `tui/doing.blood` has the words, `tui/sign.blood` the sign.

| It says | True, because | The sign |
|---|---|---|
| Starting Vitals | The app has no connection yet. After 5 s it says in red what to do | Beats |
| Sent | The daemon has saved the message, and gives it a place. After a second it says what it waits for | Flat |
| Waits for main, free again at 15:40 | `paused`, or it is in the queue. The words are the daemon's | Flat |
| Starting | It has its place (`prepares`), or `status` with an account: the engine starts | Beats |
| Saving the state of the project first 14s, Making its own copy of the project first | `prepares` goes on for more than a second. The words are the daemon's. With very many files that takes long | Beats |
| Waiting for the model | The engine sent the request (`requesting`), or every step has its result | Beats |
| Thinking | The stream began a thought | Beats |
| Writing | Words for the person come in | Beats |
| Writing a command, a change, the next step | The stream began a call of that tool | Beats |
| The agent's words for a step | `tool` came and its `result` did not. Of several it is one that still runs | Beats |
| Quiet for 2m 5s, still running | The engine said nothing for two minutes (`QUIET_MS`), and the runner looked: its process is there. Never while a step runs, which may be quiet for hours, or while a wait goes on that was told before | Flat |
| No sign of life for 1m 5s | Not even the runner tells any more that the process is there. It does so every 5 s (`Event.alive`) | Flat |
| Not known while Vitals is away 12s | The app lost the daemon | None |
| No answer from the model. Next try in 6s, 2 of 10 | `api_retry`, or our own engine waits before it tries again | Flat |
| No answer from the model. Trying again 12s, 2 of 10 | That wait is over, so the request is out | Beats |
| Making the conversation shorter | The engine says so (`compacting`) | Beats |
| Checking the work with `make test` | `status` without an account. The words are the daemon's | Beats |
| Finishing | `usage` came: the model is through, and what changed is looked at | Beats |
| Answered. A command still runs in the background: Serve the page | It has answered (`done` with `answered`), and what it started goes on. It is the last line of the chat, and in the lists, and at the top while you scroll up, it has the time too. A next message is taken at once | None, and the line under the text field lies flat: the agent works on nothing |
| Waiting for 3 of 4 helpers | Its turn is over and theirs are not. It stands in the top row | Beats while one of them works. Flat when all of them only wait, for the person, an account or a place |

- **It beats while work goes on, and is a flat, dark line where nothing does for now**: in a wait for a place or for the next try, and when the engine
  says nothing. So the form tells the two apart, also without colour and in a still picture. What exactly goes on is in the words, never in the sign.
- A small heartbeat, as on the monitor beside a hospital bed: a bright point draws it from left to right once in 1.15 s, what it drew fades to about half of the
  accent behind it, and right before it a gap is empty (`tui/sign.blood`). Without true colour all of it has the accent, and the gap shows that it moves. Without
  dots it is made of `:` and `.`.
- **8 cells beside the words, 4 in lists, at the top and where text has under 50 cells.** The 4 have only the spike. Where the words would have no room it goes first.
- **A picture comes when the point moves on by one dot** (`App.frame_ms`), and only while a heart beats in sight (`App.is_moving`): every 72 ms for a wide one, every
  144 ms where only small ones are. When another window or pane has the keys, which many terminals tell, a wide one has half of them too: it is often still in sight there, and a sign that stands still looks as if the agent hangs. At rest nothing is drawn, but for one blank a second in Rex (`App.sign_of_life`), which can miss to show a pane where nothing changes. `vitals.motion = false` keeps it still.
- **The same sign stands in every list** for each agent at work, and in the top row, with the words, while the last row is out of sight.
- **The one of the open chat moves alone** while nothing else changes: only its cells go to the terminal (`tui/heart.blood`). With a list, a menu or the team in sight a whole picture is drawn.
- Who waits for nothing hears how to end it: while it is quiet or gives no sign of life, and while the engine tries again, `Ctrl+C stops it` stands behind the words, where all
  of it fits. The hint goes first, then the reason is cut, and when the next try comes always stays.
- **Nobody ends helpers without knowing it.** While some work, it says so all the time: `Ctrl+C stops it and 5 helpers`. What happens is cut for that, down to eight
  letters. Only where not even those fit the hint goes, in a window under about 75 columns.
  While a message waits it is not there, because the key only has that read then.
- **What a turn did is counted when it is done**, not when it begins: `Read 1 file` stands there once the file was read.
- **Beside an older Vitals** that goes on after an update, no silence is claimed: its records have no `heard`, so nobody waits for signs of life (`App.follow`).
- A question has no sign. The question itself is the last thing in the chat, in its own colour.

## The heartbeat

- One beat for each step, the newest at the right and the brightest. It goes up, falls a little below the line and comes back, and is higher when the
  step took longer (`vitals.core.height_of`). `Agent.beats` has the newest 60 of every agent, so no history is read for it.
- It is the one of the agent that gets the message. While that one waits for its helpers, their newest steps beat in its line (`App.team_beats`).
- Flat means rest. Flat in the colour of a question means that it asks. While Vitals is not running nothing beats, and no time goes on
  (`App.known_at`).
- Lists have the sign instead, see [What goes on now](#what-goes-on-now).
- The caret is a bar, so it hides nothing of the line.

## The team

- While a helper of the open chat has something going on, the rows of all stand under the name of the chat, and stay there while it scrolls.
- **A row:** name, how far it is, what it does now in its own words, how long. How far comes from its own list of tasks (`Agent.tasks_done` of
  `Agent.tasks`), and only while it works. Before both stands the sign while it works.
- **Order:** who asks, who failed, who works, who waits, who is done. The list has the same order.
- **Tab** goes to who asks at once, whoever is in the light. Once the person is there, the target of what they type never moves.
- **At most five**, three in a window under 30 rows. The rest is one soft row, "+3 more, 1 done". One alone gets that row itself.
- A name takes two fifths of the row at most. Where it is narrow the dotted line goes first.
- Once all are done the rows go after 5 s, unless the person is in them. One row with the results stays.
- `vitals.team` puts them elsewhere: `rows` above the message line, or `beside` the chat, from 120 columns on, with the live work of one under them.
  That one is in **the light**. It goes to who asks, then who failed, then who works, stays at least 4 s, and never leaves one the person picked. When
  it moves, the keys do not.

## The list of agents

```
    Agents                      Ctrl+L

    Logo and colours          asks you

    Card payment            waiting 4m
      Tests                   asks you
      Page           ⠤⠴⣦⠤⠤⠤         3m
      Receipts  own branch          2m

    Free shipping  +2      ⠤⠤⠤⠴⣦⠤   4s

    Readme check                   10m


    you@example.com
    5h limit  ▄▄▄▁▁ 64%
```

- Ctrl+L opens and closes it, also while typing, and its first row says so. It is remembered. Under 100 columns it is slim and closed by itself, and
  open only while the keys are in it. Under 77 it takes the window.
- One row for each: the sign of its state in the colour of that state (`state_ink`), name, branch of a copy of its own or of the place where it works instead, the small heartbeat while it works, how long.
  Who asks is in that colour and says "asks you". The name of the open chat has the accent. What is over is soft. Helpers stand two columns in under their lead.
- Left and Right fold a team. A folded lead says how many it hides, and "asks you" when one of those does.
- **Order:** `tui/tree.blood`. While the keys are in the list everybody keeps the place, so no row moves away under them.
- The login of the open chat and its limits stand at its foot, in line with the last row of the app.

## The list of all chats

`vitals resume` and `/resume`. A page of its own, at the edge of a chat, and the last row says what the keys do.

- Who goes on wants this folder, so only its chats show. Tab shows all, and what was typed stays. Ctrl+F looks everywhere from the start.
- One row for each: title, where it is from, branch, messages, size, how long ago. Only the title is not soft. The cursor and the state stand in the margin.
- Under the one the cursor is on stand the last words of the person, the last answer, and what no column says, then a blank row. The words have the
  accent only when they are certainly the person's.
- In an old chat a text that may be of somebody else is soft, with "Another agent", "Through another program" or "Not certain who" over it. What Vitals
  says about the copy is soft too, so nobody takes it for the agent's words.

## Colours around the chat

The same thing has the same colour on every screen, and its sign or word stands with it.

| What | Colour |
|---|---|
| State: works or done, waits, asks, cut off, failed, stopped | green, blue, that of a question, yellow, red, soft |
| Mode: `auto`, `plan`, `ask` | green, blue, orange (`mode_ink`) |
| Model, folder, branch | purple, aqua, yellow |
| What an agent does now | its first word has the colour of that kind of step while the step runs (`now_pieces`) |
| Keys, commands behind `/` | accent, blue. What they do is soft |
| Titles, groups in a list | blue, aqua |
| Times, tokens, sizes | soft |

## Your agents

Ctrl+G or `/agents` from everywhere. It is where the person runs the work from, without opening a chat.

- Two rows for each: name, beat, how long, and under that what it does now and the place where it works. With one row each only the last folder is left. Order and indents are those of the list, but who needs the person goes to
  the top at once.
- **The message line** writes to the lit agent, and its name stands before the text. The arrows light another one. `@name` picks one, or
  sends the whole line to it. Above the first agent nothing is lit, and a message starts a new chat. Every agent keeps its own draft.
- **Numbers** stand before the first nine rows, here and in the list. Ctrl or Alt with one goes there from every screen.
- **Esc** gives the letters back to the keys: stop, undo, review, delete, for the lit agent.
- **A bare yes** to something Vitals would do at once opens the chat first, because only the first words of the question are in sight.
- More than fit: first without the blank rows, then one row each.
- It draws from the agents' records alone. A thousand chats cost no more than a screen of them.

## Themes

- A theme names a few base colours, and `Look` makes every other one from them: `mint` (the usual one), `blue`, `orange`, `rose`, `light`.
- Well-known ones stand beside ours, because people have them in their editor already: they keep their makers' colours and their own ground.
- A colour the person set wins over the theme. While they go through the themes in `/theme` or `/settings`, the whole app wears the one that is lit.
- Not more than this: no editor, no downloads, no theme for each agent.
- `theme.panel`, `you`, `line`, `ran` and `hit` are of the look before this one. They are still read, so nobody's file breaks, and do nothing.

## Answers

A reader goes over an answer before reading it. So each kind of part has one look of its own, and none of them needs colour to be told apart.

| Part | How it looks |
|---|---|
| Heading, first level | bold, `Head`, a thin line goes on to the right edge, a blank row before it |
| Heading, second level | the same, with `Below` |
| Heading, deeper | bold, `Below`, a blank row before it |
| Point of a list | its bullet or number has `Num`. Bold words at its start say what it is about, so they have `Below` like a small heading |
| Task in a list | `✓` in `Good` or `☐` in place of the bullet |
| Table | a thin frame, the names in `Below` and one thin line under them, numbers in `Num` |
| Code | a thin frame with the name of its language in the upper edge |
| Quote | a thin line beside it, the words slanted and as bright as any other |
| Bold words elsewhere | bold and white, `Strong` |
| Leant words | slanted, without their marks |
| `code` in a sentence | `Code`, and `Path` where it can hardly be anything but a file or a folder (`is_path`) |
| Link | `Link`, also an address that stands alone |

- **Aqua and bold names what follows:** a part, a point, a column. The sentences keep the colour of the text, and they are most of an answer.

- The lines have the ink `Rule`, weaker than soft text. They are `mute`, or drawn by `panes.blood` beside the text, so what is copied never has them.
- **A frame never takes room from a line.** Code that needs the last two cells keeps them, and then the right side stays open. A table has a frame only where
  its columns are as wide as without one. Frames of code are as wide as text, so blocks below each other end alike.
- In a window of less than 80 cells or 30 rows, and in a quote, there are no frames: code has the thin line at its left, and a table the one under its names.
- A mark that means nothing stays as it was typed: `#12`, `2 * 3`, `*.ts`, `a_b_c`.

## Tables

- The names of the columns are bold and stand over their cells: right over numbers, left over text.
- Rows of one line have nothing between them, so they are easy to compare. As soon as one is taller, a blank row parts all of them.
- One line for each table. More of them make a grid, and then nothing stands out.
- No lines between columns. They would cost three cells each, and a space of three or four does the same.
- A long cell goes on inside its column. Columns that need little get all of it, the others share the rest. A column stands left, right or in
  the middle as the table says, and numbers stand right when it says nothing.
- Where a column would get less than 14 cells, each row stands under its first cell, in bold, as lines of `name: value`.
- It is a table from its first letters on, so nothing jumps from marks to columns while an agent writes.

## Graphics

Numbers that people compare are drawn, and the number itself always stands beside it. All of it is text cells, so it costs what text costs.

- **A share is a bar** on a thin flat line: half a row high, so bars below each other stay apart, and fine to half a cell. Green, yellow and red as
  the number beside it, see [Widgets](#widgets). Parts of a week are darker, without the line.
- **Days are columns**, fine to an eighth of a row: today in the full accent, the days before darker, a day without use a flat line. `/usage` has
  tokens in the accent and money in `Num` for each of the 7 days, side by side from about 140 columns on, else one under the other. Money has no darker days.
- **Changed lines** keep their sign. New ones are green, gone ones red. The words that differ are bold. Lines are compared word by word,
  and only when at least a third is the same. While heights are measured, and in lines that start folded, nothing gets a colour.
- **A step** has the colour of its kind on its first word: reading blue, changing green, commands orange, searching aqua, other agents purple, red when it
  failed. Files are aqua wherever they stand. In a command the programs are blue, options soft and texts green (`tui/shell.blood`).
- **What a command printed** is mostly quiet (`tui/printed.blood`). A line that says it went wrong is red, a warning yellow, and of what went well only the
  word is green. Files, numbers, texts, JSON, `git diff` and `git status` have their usual colours. A word alone is not enough: `0 failed` and `no errors`
  are not red, `ok: false` is not green, and in doubt there is no colour (`tui/outcome.blood`). Output that only shows files, as from `cat` or
  `grep`, never counts as gone wrong. When the program sent colours itself, those are used, each as the nearest one of the
  theme (`tui/tints.blood`). Its codes never reach the terminal. A thin line in the dimmed colour of the step stands beside it, and beside changed
  lines. It takes no room and is never copied.
- **Code** has the colours people know from their editor: words of the language `Word`, functions and names of values `Func`, types and tags `Kind`, texts `Str`,
  numbers and what never changes `Num`, comments soft, and all else plain. In a shell line the command is a function, an option a number and a variable a type.
  It goes by the name after the three backticks or the ending of the file. `tui/code.blood` knows fourteen families of languages. It looks at words, it does
  not parse: what it cannot tell stays plain. Without a language only text, numbers and comments have a colour.
- Without colour lit words are underlined.

## Pictures

A picture is drawn in the chat where the terminal can do it (kitty graphics, as in Rex, Ghostty and kitty), else its name and size stand there.

- **Which:** files the person sends, a picture a step read or made, and `![caption](path)` in an answer. Only files on this computer, never an
  address in the web, and never SVG, which can hold more than a picture.
- **How large:** its own size at most, in proportion, up to 16 rows and 100 columns. No frame, air above and below. A click or Enter opens it.
- **How:** the terminal gets the path once and reads the file itself. On the screen a picture is text: a letter no font has, whose marks say row and
  column and whose colour is the number of the picture. So it scrolls and is cut like any text, and no pixels pass through Vitals.
- **What it costs:** a file is looked at once it is less than a screen away, on a queue of its own. Twelve pictures stay in the terminal's memory,
  those of a chat that was left go. What is no PNG, or larger than 2000 pixels, becomes a copy in `pictures/shown`, at most 60 of them.
- **Safe:** the terminal's own answer decides whether it can. The path goes to it encoded, so no name can hold a code of its own. Only plain files up
  to 20 MB are opened.

## Widgets

The numbers are widgets. The person chooses which: with `/widgets` (Enter switches one on or off, and it shows at once), by asking an agent, or in
`vitals.lua`, where the order is theirs too:

```lua
vitals.widgets = "account limits tokens"
```

| Name | Shows |
|---|---|
| `asks`, `working`, `failed`, `cut_off`, `queued`, `agents` | how many agents are in which state, and how many there are |
| `account` | whose login this chat works with: the mail address, at most 32 cells, or the name of an API key. In a new chat, the one its first turn would take |
| `limits` | how much of each limit of that account is used: `5h limit  ▄▄▄▁▁ 64%`, and from 80% on until when. Where the last row is short, the bar goes first, then until when, and no limit before that |
| `spend` | today's cost over all agents. With a subscription nothing is charged for it, so it is `today, worth`, and `today` with an API key |
| `tokens` | what this chat has used |
| `context` | how full the conversation of this chat is: `context  ▄▄▄▁▁ 62%  76.0k left`. Where the last row is short, how much is left goes first. From 85% on it is red and names `/compact`. When nobody says how much the model takes, only the tokens: `context  124k` |
| `computer`, `vitals`, `load` | the processor of the whole computer, the memory of Vitals itself, and that of the agents with all they started |

- They stand at the foot of the list, one row each, two limits at most until the person picks some. With the list closed they stand in the last row, and
  where that is too narrow the last one stays the longest. An address loses its end first, and never what stands before the `@`. Who asks is always at the top instead.
- A widget has nothing to show when its number is unknown. It never shows a guess, and never 0 for unknown. `/usage` has all the numbers.
- A number is red from 90% on, a conversation from 85%, limits from 80%. It is yellow in the 30% before that, and green below (`ink_of_share`). Its label stays soft.
- What a widget needs is asked for only while it is on, at most every 15 s, and only when something is drawn anyway. There is no timer.
- The names and what they show are in `config/catalog.blood`. An unknown one is refused with the list of those there are.
