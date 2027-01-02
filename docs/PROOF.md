# What we claim, and how to check it

Every number and every promise in the [README](../README.md), with the way to repeat it. If you get something else, open an issue: a
wrong number here is a bug like any other.

## Measure it yourself

```sh
./build.sh
python3 tests/compare.py                # starting, memory, processor time, typing. Needs no account
python3 tests/compare.py turns          # Vitals and jcode at work, with a made-up model on this computer. Needs no account
python3 tests/compare.py first work     # a real task, with your Claude Code login: 63 short conversations with Claude Haiku
python3 tests/compare.py settle long    # two more looks at memory, see below. Needs no account
```

Only `first` and `work` send anything to a real model. "Claude Code, as installed" opens with your login and your add-ons, though, and those may
go online by themselves.

It needs a Mac or Linux with Python 3.9. jcode and Claude Code are measured when they are installed. Close what you can, because a busy
computer makes every number worse. The script prints the load with each table, and says so when it is above 3 at the start. Every single
number, with the time and the load, is in `numbers-<date>-<time>.jsonl` afterwards.

No computer at hand? The workflow [`numbers`](https://github.com/R7rainz/vitals/actions/workflows/numbers.yml) does the first part on a Mac and a Linux
computer of GitHub, in your own fork too.

## How it is measured

- **In turns.** Each run measures all programs, then the next run begins. A slow minute hits all of them. In `rest` and `settle` all are open at the same time, and
  in `rest` another one begins each time. Everywhere else one is measured after the other, Vitals
  first.
- **Middle, lowest and highest.** Ten runs at rest, three with a model. One that did not finish stands in the table as that.
- **Everything counts.** Each program gets a throwaway folder whose name is in its environment. By that name the script finds every process
  that belongs to it, also those that cut themselves loose, such as the background part of Vitals and of jcode.
- **Memory** is the footprint on a Mac, the number that Activity Monitor shows. On Linux it is the process' own memory and its share of what
  it has together with others (`Pss`). One and five windows are measured apart, each from a fresh
  start. Read after a minute of rest, because jcode gives half of it back after about 30 seconds.
- **Is a minute enough?** `settle` opens all programs once and reads the memory after 1, 2 and 3 minutes, with one and with five windows. It
  names every program that still fell by more than 5%, whoever that helps.
- **A long chat** is Vitals alone and no comparison: a chat of 6 MB whose last answer has 1 MB. `long` tells the most it ever took, as the
  system counts it, and what is left after 2 minutes.
- **First text** is when 20 letters are on the screen. **Ready for typing** is when a letter that is typed shows. The script types one
  every 30 ms, so this can be up to 30 ms too high for a program that is not ready at once. Here that was jcode.
- **First start** means that nothing of the program runs yet. **Later** means that it was open before, so the background part of Vitals
  and jcode is running. Claude Code has none.
- **A typed letter** is timed from the key to its picture in the terminal's stream, 100 letters a run, each a different one.
- **At work** (`turns`) Vitals and jcode talk to the same made-up model with an API key each. It answers at once and in the same words. The last answer comes one
  word every 20 ms, which is about 1.2 s of each time with 5, 12 and 50 windows. What is left is the program's own time: from Enter to the first word, ten commands in a row, and 5, 12 and 50 windows with 20 commands each. With a
  Claude login Vitals runs Claude Code instead, which this does not show. Vitals saves the project before a turn, so that `/undo` works.
- **Processor time** is what all processes use in one minute with five windows open and nobody typing.

### Is it fair?

| | Starts with |
|---|---|
| Vitals | an empty home, no login, no old chats in reach |
| jcode | an empty home, a made-up key, because without one it stays at its login page. Usage reports off |
| Claude Code, no add-ons | an empty home, `--safe-mode`, first questions answered, no login |
| Claude Code, as installed | the setup of the person who runs the script, with all their add-ons. It is theirs, so it says nothing about yours |

Compare Vitals with "no add-ons". "As installed" is only there to show what add-ons cost.

With a real task, Vitals and Claude Code use the same login, model and words. Four things to know:

- Vitals starts Claude Code for each turn, so its memory comes on top. That is counted here.
- Vitals' first page looks for old chats of Claude Code to go on with, and this login may have many. That memory is counted too.
- Vitals tells Claude Code to leave out traffic it does not need (`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`). Claude Code alone runs as it comes, and the
  clock stops when it ends. That was about 0.9 s a turn when we measured it, as much as the whole lead with five agents.
- Vitals has one window open, as a person would. Claude Code runs as `claude -p`, without any window, which is the least it can use.

jcode is not in `work`, so nothing here compares it on a real task with a real model.

## What came out

2027-01-02, Apple M5 with 10 cores and 16 GB, macOS 27.3, on battery, load 1 to 2 before each part. Vitals 0.1.2 (`953045b`), jcode 1.12.2, Claude Code 2.1.358. The
middle of all runs, with the lowest and the highest behind it. **Bold** is the best of a column, without "as installed".

Ten runs at rest:

| | First text, first start | First text, later | Ready for typing, later | Memory, 1 window | Memory, 5 windows | Processor time in a minute, 5 windows |
|---|---:|---:|---:|---:|---:|---:|
| Vitals | **33 ms** (21 to 42) | **18 ms** (13 to 21) | **18 ms** (13 to 21) | **7.1 MB** (7.0 to 7.3) | **19.1 MB** (18.8 to 19.4) | **179 ms** (163 to 195) |
| jcode | 988 ms (961 to 1,000) | 31 ms (28 to 41) | 61 ms (59 to 74) | 41.1 MB (28.5 to 93.2) | 74.7 MB (60.1 to 84.6) | 507 ms (405 to 589) |
| Claude Code, no add-ons | 100 ms (68 to 113) | 103 ms (61 to 109) | 103 ms (61 to 109) | 54.5 MB (53.7 to 58.5) | 278.8 MB (275.2 to 371.4) | 284 ms (255 to 1,063) |
| Claude Code, as installed | 187 ms (148 to 192) | 175 ms (157 to 200) | 175 ms (157 to 200) | 196.9 MB (194.1 to 200.9) | 985.6 MB (979.8 to 992.3) | 525 ms (483 to 2,066) |

Is a minute enough? Not quite, above all for jcode. Memory after 1, 2 and 3 minutes of rest, one run of `settle`. Here the five windows came to the one that had rested:

| | 1 window | 5 windows |
|---|---:|---:|
| Vitals | **7.3, 7.3, 6.8 MB** | **19.1, 19.0, 19.0 MB** |
| jcode | 56.8, 48.0, 45.1 MB | 56.8, 56.4, 56.8 MB |
| Claude Code, no add-ons | 59.2, 59.1, 59.2 MB | 276.9, 274.4, 274.3 MB |
| Claude Code, as installed | 196.3, 195.6, 195.4 MB | 986.5, 986.1, 984.1 MB |

One agent and the made-up model, three runs. **Here jcode is faster**, most of all to the first word:

| | Enter to first word, new chat | Enter to first word, later | Last word shown after it was sent | 10 commands in a row |
|---|---:|---:|---:|---:|
| Vitals | 282 ms (277 to 289) | 140 ms (131 to 147) | **24 ms** (5 to 36) | 346 ms (344 to 350) |
| jcode | **43 ms** (42 to 43) | **24 ms** (20 to 25) | 76 ms (55 to 90) | **238 ms** (217 to 242) |

Many agents and the made-up model, 20 commands each, three runs. Less memory and less than half of the processor time. **jcode was faster in all nine
pairs**, by 2 to 7%:

| | Time | Memory, highest | Memory, middle | Processor time |
|---|---:|---:|---:|---:|
| 5, Vitals | 2.75 s (2.74 to 2.75) | **57 MB** (57 to 57) | **44 MB** (43 to 48) | **2.3 s** (2.2 to 2.3) |
| 5, jcode | **2.66 s** (2.66 to 2.67) | 81 MB (81 to 81) | 81 MB (81 to 81) | 5.6 s (5.5 to 5.7) |
| 12, Vitals | 4.1 s (4.1 to 4.2) | **137 MB** (136 to 137) | **93 MB** (93 to 98) | **6.0 s** (6.0 to 6.3) |
| 12, jcode | **4.0 s** (4.0 to 4.0) | 153 MB (151 to 153) | 149 MB (148 to 151) | 15.2 s (15.0 to 15.2) |
| 50, Vitals | 13.7 s (13.4 to 14.0) | **432 MB** (414 to 434) | **363 MB** (319 to 380) | **29.8 s** (27.6 to 30.2) |
| 50, jcode | **13.0 s** (13.0 to 13.0) | 533 MB (530 to 535) | 523 MB (523 to 523) | 76.6 s (75.3 to 79.3) |

One small fault repaired with Claude Haiku 5.5, three runs. All three programs got all of them right. **With one agent and with five Vitals takes more
memory** than Claude Code without add-ons, because that runs under it:

| | Time | Memory, highest | Tokens read | Price |
|---|---:|---:|---:|---:|
| 1 agent, Vitals | **8.7 s** (8.6 to 8.7) | 106 MB (106 to 106) | **48,117** (48,056 to 48,123) | **$0.0022** |
| 1 agent, Claude Code, no add-ons | 12.0 s (9.0 to 12.8) | **64 MB** (63 to 77) | 87,718 (65,103 to 88,559) | $0.0032 |
| 1 agent, Claude Code, as installed | 16.4 s (13.3 to 20.7) | 360 MB (347 to 363) | 175,620 (175,401 to 222,788) | $0.0091 |
| 5 agents, Vitals | **10.4 s** (8.9 to 19.8) | 363 MB (359 to 367) | **227,383** (214,891 to 240,237) | **$0.0105** |
| 5 agents, Claude Code, no add-ons | 11.3 s (11.1 to 12.6) | **320 MB** (316 to 321) | 372,201 (370,680 to 393,394) | $0.0148 |
| 5 agents, Claude Code, as installed | 21.3 s (19.8 to 29.7) | 1,670 MB (1,558 to 1,772) | 1,017,308 (1,016,891 to 1,044,346) | $0.0476 |

Before the first answer the agent reads 11,146 tokens with Vitals, 21,020 with Claude Code without add-ons, and 37,522 as installed.

A typed letter until it shows, 300 letters each. The slowest ones were slower in Vitals:

| | Middle | 19 of 20 within | Slowest |
|---|---:|---:|---:|
| Vitals, new chat | **0.3 ms** | **0.6 ms** | 8.3 ms |
| Vitals, after 250 requests | 1.0 ms | 1.3 ms | 9.9 ms |
| jcode, new chat | 1.0 ms | 1.5 ms | **2.5 ms** |
| Claude Code, no add-ons, new chat | 1.5 ms | 2.5 ms | 4.5 ms |

With a chat of 6 MB the app of Vitals took 64 MB at most and 11 MB two minutes later, and its background part 8 MB.

What did not go well: the part at rest. At first the four other windows came to the one that had rested, and a window of jcode often stayed blank when it
opened more than a minute after the first start in an empty home. Of 27 runs 19 broke off, 4 finished and 4 we stopped by hand. Two of these series ran at
the same time by mistake. We do not know why jcode's window stayed blank, and it says nothing about jcode in daily use. In those tries jcode took 107 MB with
one window (32 to 121), against 41 in the table, and we do not know why either. Vitals took 7.1 MB in both. Since then one and five windows are measured
apart, and only the ten runs after this change stand above. The long chat was measured again too, after a repair of the script. All the rest comes from the
run before, and what changed since touches only how windows open.

## What the README promises, and what proves it

Tests in `tests/daemon_test.py` and `tests/tui_test.py` drive the real program from outside. GitHub runs them on a Mac and on both kinds of
Linux for every change. `tests/real_claude.py` uses a real model and is started by hand.

| Promise | Proof | Not shown yet |
|---|---|---|
| Every helper is a chat of its own that you can read and talk to | `test_the_helpers_of_a_chat_show_inside_it`, `test_a_lead_hears_from_a_helper_after_the_person_answered_it`, `real_claude.py team` | |
| The check runs after every change, and failed work goes back up to 3 times | `test_failed_work_is_sent_back_until_the_check_passes`, `real_claude.py proof` | |
| `/undo` takes back a turn, leaves branch and staged files alone, and touches nothing when the file changed since | `test_a_turn_can_be_undone_and_the_undo_too`, `test_undo_never_loses_what_was_there_before` | files that Git ignores are not covered |
| At a limit the work moves on to the next account | `test_a_used_up_login_hands_its_conversation_to_the_next`, with stand-in logins | a real login at its real limit |
| Every step is on the disk when it happens, and one key goes on from there | `test_work_goes_on_after_everything_died`, which kills Vitals, and `real_claude.py cut` | the power was never really cut |
| A Mac with its lid open stays awake while an agent works, and only then | `test_the_mac_stays_awake_only_while_an_agent_works` | |
| An agent that waits is a file, not a process | `test_idle_memory_stays_small`: 12 waiting agents, and Vitals has no other process | |
| Close the app and the agents go on | `test_agents_keep_running_when_the_app_closes` | |
| An agent needs your yes for what runs later without you | `test_only_the_person_lets_an_agent_plan`, `test_a_yes_counts_only_for_the_question_it_names` | |
| Stop ends what an agent started | `test_stop_ends_everything_the_turn_started`, `real_claude.py stop` | |
| Vitals listens on this computer only, behind a key | `test_only_the_owner_gets_in`. The address is fixed in `daemon/serve.blood` | |
| Added API keys are in private files and hidden in what is shown | `test_accounts_are_managed_over_the_api_and_never_show_secrets` | |
