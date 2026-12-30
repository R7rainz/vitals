# How Vitals looks

Vitals is a monitor for agents. Work is drawn as a pulse, time runs down the left, and the text has the whole window.
Read this before you change anything in `tui/`. Colours and signs are in `tui/look.blood`, nowhere else.

## Rules

1. **The whole width.** Text starts at column 10 and ends 2 before the edge, however wide the window is. Nothing is centred.
   Under 60 columns the time column goes away and the margin is 1.
2. **Three places in a row.** Left: the time, or the sign of a state. Middle: words. Right edge: numbers (how long, how many).
3. **What the agent says is the brightest text.** What it did is one row, closed. Nobody has to read a command to follow a chat.
4. **No borders, no boxes, no yellow.** Ground is black. Only the person's own message, code, changed lines and every second row
   of a table have a ground of their own.
5. **Colour means a kind, never decoration.** Blue: looked at. Green: changed, alive, good. Violet: ran. Cyan: other agents, code in
   a text. Pink: needs the person. Red: went wrong. A state always has a sign or a word too.
6. **Plain verbs in the past**: looked at, changed, ran, searched, asked. What a command is for (`description`) comes before the
   command itself, which shows when the row is opened.

## Rows of a chat

```
 ▁▂▇▁    Name of the chat                                                         3 working    1 asks you    5 agents

 12:03   What the person said, on blue, as wide as the window

 12:03   ▂▃▂▄▂▇▅▂█   looked at 2 files   changed 1   ran 4 commands                                              38s

         What the agent says.

         price.py  +1 −1                                                                                38.6k tokens

 ›       Say what to do next, or / for commands

         opus 5.6  xhigh    shop main                                  5h ━━━━━━──── 64%    week ━━━━────── 45%
```

- **The pulse** is one bar for each step of a turn. Its colour is the kind of step, its height how long it took: up to 0.1 s,
  0.3 s, 1 s, 3 s, 10 s, 30 s, 100 s and longer. A failed step is red. With more steps than fit into 40 bars, neighbours share
  one: the longest gives the height, a failure gives the colour. It is made from the events, so it costs nothing to keep.
- **While a turn runs** the last bar is live, and beside the pulse stands what happens now, in bright text. The bar changes only
  when an event comes or with the clock of the open screen, never on a timer of its own.
- **Opened** (Ctrl+O, or a click on the pulse), the steps stand under it: verb, what for, time. Then what it printed or changed.
- **A helper** has one row in the chat of its lead: sign, name, its own pulse, what it does now, how long. Enter opens its chat.
- **The end of a turn** has the changed files with their counts, the proof if there is one, and the tokens.
- **Hints** show in an empty chat and while something waits for a key, and nowhere else.
- **Limits** show what the account has used of each window. From 80% on the bar is red. Unknown limits are left out.
