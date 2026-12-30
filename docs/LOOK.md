# How Vitals looks

Vitals is a monitor for agents. Work is drawn as a pulse, time runs down the left, and the text has the whole window.
Read this before you change anything in `tui/`. Colours and signs are in `tui/look.blood`, nowhere else.

## Rules

1. **Speed first.** Everything is text cells, worked out from what is in memory. No timer of its own, no animation, no reading of a
   history to draw a list. A key shows in under 5 ms, and an idle app uses no processor time. What costs more does not go in. A long
   item is laid out once and its rows are kept while it is in sight (`tui/kept.blood`), so whoever changes an item must call
   `Story.touch`.
2. **The whole width.** Text starts at column 10 and ends 2 before the edge. Under 72 columns, and with chats side by side, the
   time column goes away.
3. **Three places in a row.** Left: the time, or the sign of a state. Middle: words. Right edge: numbers.
4. **What the agent says is the brightest text.** What it did is one row, closed. Nobody has to read a command to follow a chat.
5. **No borders, no boxes, no yellow.** The ground is black. A ground of its own means something: a band across the window is one row
   high, blue for the person's words, pink for what waits for them, dark for where they write. Code, changed lines and table rows end
   where they belong to.
6. **Colour means a kind, never decoration.** Blue: looked at. Green: changed, alive, proved. Violet: ran, and the model. Cyan: other
   agents, code in a text. Inside code they mean parts of the code. Pink: needs the person. Red: went wrong. A state always has a sign or a word too.
   Every colour is a setting or made from settings, so it also fits a light ground. Text has a contrast of at least 4.5 to 1 on changed lines and
   tags, and `tui/look_tests.blood` works that out for black and for the light look in the guide.
7. **Tags.** One word in capitals on a dim ground of its colour, seven letters wide, says what a step was: `READ`, `CHANGED`, `RAN`,
   `RUNS`, `FOUND`, `THOUGHT`, `FAILED`. A tag on the full colour is a result: `PROVED` green, `FAILED` red, `ASKS YOU` pink.
8. **Numbers** stand under a tiny label: the label soft and in capitals, the number bright and bold, its unit soft.
9. **Plain words.** What a command is for comes before the command.

## A chat

```
  Name of the chat        ▁▁▁▂▃▂▇▂▂▅▂▃▂▂▇▂▂▂▃▂▅▂▂▇▂▃▅█       5H LIMIT   WEEK   TODAY    TOKENS   MAC
                                                             64%        45%    4.20 $   38.6k    62%

 12:03   What the person said, on a blue band

 12:03   ▂▃▂▄▂▇▅▂█   2 read   1 changed   4 ran                                                    38s

         What the agent says.

          PROVED   npm test    price.py  +1 −1                              u undo    R second opinion

 ›       What next?                                                                   (on a dark band)

          auto   opus 5.6   xhigh   shop  main              / commands    Ctrl+G agents   Ctrl+O work
```

- **The monitor** is the first two rows: the name, the pulse of the whole chat two rows high, and the numbers. In a window under 30
  rows it is one row, without the pulse and the labels.
- **The pulse** is one bar for each step, the newest at the right, on a flat line. Its colour is the kind of step, its height how
  long it took (`vitals.core.height_of`). A failed step is red. `Agent.beats` has the newest 60 of every agent.
- **A step that waits for a yes** is counted only once it ran. Until then the row says "asks for 1 command". A no is "you said no", and neither
  its bar nor its tag is red.
- **While a turn runs** the last bar is green, and beside the pulse stands what happens now, in bright text.
- **Opened** (Ctrl+O, or a click on the pulse), the steps stand under it: tag, what for, time. Then what it printed or changed.
- **A question that waited for a yes** folds to one row once it is decided: "You said yes: npm test". Enter or a click opens it. One that got
  neither a yes nor a plain no has a row of its own under that, in bright letters: "Nothing was changed".
- **Such a question that is longer than the screen** starts at its top. The free row over the box says in pink how much is left and which key
  reads on, and the box says how to answer. A small window says the first of these in the box.
- **A yes counts only for what was on the screen for `PAUSE_MS`**, and never from a key that is held down (`App.takes_yes`). A key that decides
  something at once, without a question, looks at `App.held` too.
- **The end of a turn** is one row: the result as a tag, the changed files with their counts, and what one can do now.
- **Helpers** stand inside the chat of their lead, as a score. See below.

## The helpers of a chat

```
 ●  Export page     ·▁▃▁▅▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁   4m      (on the ground of a panel, 40% of the window)
 ●  Page               ·▁▃▃▁▅▅▁▂▁▆▆▆▁▃▁▅▅▅▅   3m
 ?  Tests              ·▁▃▁▁▅▅▅▅▁?▁▁▁▁▁▁▁▁   1m      (lit)

 Tests   Asks you

  RAN       npm test export                 12s
```

- **The score** has one row for each, the lead first, and one time axis for all, with now at the right edge. A cell is a round time (1 s, 2 s,
  5 s and so on), so bars stand still until a cell has passed.
- **A bar** is a step in the colour of its kind, as long as it ran and as high as `height_of` makes it. A faint line is a turn that goes on,
  dots are one that has not begun, pink is waiting for the person, `✕` is where it failed. After its end a row is empty.
- **Times are those of events.** What nobody knows is not drawn: a step without a result has no length once its turn is over.
- **The light** is on one of them, whose live work stands under the score. It goes to who asks, then who failed, then who works, stays at
  least 4 s, and never leaves one the person picked. When it moves, the keys do not.
- **No boxes and no cards.** One row of space and the ground of the panel keep things apart.
- Under 120 columns the score stands right above the message line, five rows at most, with what each does now in words.
- Once all are done it closes after 5 s, unless the person is in it. One row with the results stays.

## Your agents

Ctrl+G or `/agents` from everywhere. It is where the person runs the work from, without opening a chat.

```
  Your agents                                                5H LIMIT   WEEK   TODAY    TOKENS   MAC
  4 work   1 asks you   2 done                               64%        45%    4.20 $   38.6k    62%

 ?  Page and styles                                ▇▂▅▂▃▂▂▅▂▃▂▂▇▇    shop                    ASKS YOU     (on a pink band)
    Which colour for the button, green or blue?

 ●  Card payment                       ▂▃▅▂▇▅▇▂▅▅▂▂▇▅▇▃█▇▅▂▂▅▃▇▅▂    shop                      4m 12s
    Runs the card tests

 ›  Page and styles  Your answer. Enter alone opens the chat                                  (on a dark band)

    Enter open   ↑↓ choose   @ write to   Esc stop, undo, delete
```

- Two rows for each: sign, name, pulse, folder, how long, and what it does now. Helpers stand under their lead, two columns in.
- **Order:** who asks, who failed, who works, who waits, then the rest by time. Whoever needs the person is always on top.
- **The message line** writes to the lit agent, and its name stands before the text. The arrows light another one. `@name` picks one, or
  sends the whole line to it. Above the first agent nothing is lit, and a message starts a new chat. Every agent keeps its own draft.
- **Numbers** stand before the first nine rows, here and in the list. Ctrl or Alt with one goes there from every screen.
- **Esc** gives the letters back to the keys: stop, undo, review, delete, for the lit agent.
- **A bare yes** to something Vitals would do at once opens the chat first, because only the first words of the question are in sight.
- More than fit: first without the blank rows, then one row each.
- It draws from the agents' records alone. A thousand chats cost no more than a screen of them.

## Tables

- No lines. The names of the columns are quiet, and every second row has the ground of a panel, so the eye keeps the row.
- A long cell goes on inside its column. Columns that need little get all of it, the others share the rest. A column stands left, right or in
  the middle as the table says, and numbers stand right when it says nothing.
- Where a column would get less than 14 cells, each row becomes a few lines of `name: value`.
- It is a table from its first letters on, so nothing jumps from marks to columns while an agent writes.

## Graphics

Numbers that people compare are drawn, and the number itself always stands beside it. All of it is text cells, so it costs what text costs.

- **A share is a bar** on a thin flat line, like the pulse: half a row high, so bars below each other stay apart, and fine to half a cell. Green,
  and red from 90% on. Parts of a week are bars in a darker green, without the line.
- **Days are columns**, fine to an eighth of a row: today in full green, the days before darker, a day without use a flat line. `/usage` has
  tokens and money for each of the 7 days, side by side from about 140 columns on, else one under the other.
- **Changed lines** keep their sign and a faint green or red ground, the code in its colours. The words that differ are in the strongest text
  colour on a stronger ground. Lines are compared word by word, and only when at least a third is the same. While heights are
  measured, and in lines that start folded, nothing gets a colour.
- **Code** has the words of its language in violet, what is called in blue, text in green, numbers in cyan and comments soft. It goes by the
  name after the three backticks or the ending of the file. `tui/code.blood` knows twelve families of languages. It looks at words, it does not
  parse: what it cannot tell stays plain. Without a language only text, numbers and comments have a colour.
- With 256 colours the grounds of changed lines are grey, and signs and lit words still tell them apart. Without colour lit words are underlined.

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

The numbers at the top are widgets. The person chooses which: with `/widgets` (Enter switches one on or off, the top row shows it at
once), by asking an agent, or in `vitals.lua`, where the order is theirs too:

```lua
vitals.widgets = "asks working failed queued limits account spend tokens computer"
```

| Name | Shows |
|---|---|
| `asks`, `working`, `failed`, `cut_off`, `queued`, `agents` | how many agents are in which state, and how many there are |
| `limits` | how much of each limit of that account is used: `5H LIMIT` over `64%`, and `UNTIL 15:30` as the label from 80% on |
| `account` | whose login this chat works with: the mail address, at most 32 cells with its end cut, or the name of an API key. In a new chat, the one its first turn would take |
| `spend` | today's cost over all agents. With a subscription nothing is charged for it, so the label is `TODAY, WORTH`, and `TODAY` with an API key |
| `tokens` | what this chat has used |
| `computer`, `vitals`, `load` | the processor of the whole computer, the memory of Vitals itself, and that of the agents with all they started |

- A widget has nothing to show when its number is unknown. It never shows a guess, and never 0 for unknown.
- The list is the order of importance. Where the row is too narrow, one that does not fit is left out, and a shorter one behind it may still stand there.
- Each has two forms: a label over a number, and a few words for a low window. `/usage` has all the numbers.
- A number is red from 90% on, limits from 80%.
- What a widget needs is asked for only while it is on, at most every 15 s, and only when something is drawn anyway. There is no timer.
- The names and what they show are in `config/catalog.blood`. An unknown one is refused with the list of those there are.
