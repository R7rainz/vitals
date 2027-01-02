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
  in `rest` another one begins each time. Everywhere else one is measured after the other.
- **Middle, lowest and highest.** Ten runs at rest, three with a model. No run is left out: one that did not finish stands in the table as that.
- **Everything counts.** Each program gets a throwaway folder whose name is in its environment. By that name the script finds every process
  that belongs to it, also those that cut themselves loose, such as the background part of Vitals and of jcode.
- **Memory** is the footprint on a Mac, the number that Activity Monitor shows. On Linux it is the process' own memory and its share of what
  it has together with others (`Pss`). One and five windows are measured apart, each from a fresh
  start. Read after a minute of rest, because jcode gives half of it back after about 30 seconds.
- **Is a minute enough?** `settle` opens all programs once and reads the memory after 1, 2 and 3 minutes, with one and with five windows. It
  names every program that still fell by more than 5%, whoever that helps.
- **A long chat** is Vitals alone and no comparison: a chat of 6 MB whose last answer has 1 MB. `long` tells the most it ever took, as the
  system counts it, and what is left after 2 minutes.
- **First text** is when 20 letters are on the screen. **Ready for typing** is when a letter that is typed shows.
- **First start** means that nothing of the program runs yet. **Later** means that it was open before, so the background part of Vitals
  and jcode is running. Claude Code has none.
- **A typed letter** is timed from the key to its picture in the terminal's stream, 100 letters a run, each a different one.
- **At work** (`turns`) Vitals and jcode talk to the same made-up model with an API key each. It answers at once and in the same words, so what
  is left is the program's own time: from Enter to the first word, ten commands in a row, and 5, 12 and 50 windows with 20 commands each. With a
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

With a real task, Vitals and Claude Code use the same login, model and words. Three things to know:

- Vitals starts Claude Code for each turn, so its memory comes on top. That is counted here.
- Vitals' first page looks for old chats of Claude Code to go on with, and this login may have many. That memory is counted too.
- Vitals has one window open, as a person would. Claude Code runs as `claude -p`, without any window, which is the least it can use.

jcode is not in `work`, so nothing here compares it on a real task with a real model.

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
