# The developer loop

What a person using coding agents should be doing, and what Vitals does to make each step easy.
Researched 2026-12-29. The plan to build it is lane G in [PLAN.md](PLAN.md).

## The loop

The person's job is deciding what "done" means and judging the evidence. The agent does the rest.

| Step | The person | Vitals today | Gap |
|---|---|---|---|
| 1. Say | Gives the goal, the limits and what done looks like, not the steps | Prompt check with a better version | Nothing records what "done" means |
| 2. Agree | For big or unclear work, settles the plan first | Agents can ask questions | No plan-first start |
| 3. Build | Runs independent work side by side, each in its own copy | Teams, own Git copies, live view | None |
| 4. Prove | Reads evidence, not claims | Runs the project's check itself and sends failed work back, up to 3 times | None |
| 5. Judge | Gets a fresh reviewer who did not write it | One action starts one, and its findings go back to the author | None |
| 6. Undo | Throws away a bad attempt and starts clean | Every turn can be undone, and so can the undo. The agent is told | None |
| 7. Learn | Turns a repeated correction into a lasting rule | Suggestions from daily use | Does not offer project rules |

## Where this comes from

| Source | What we took | Kind |
|---|---|---|
| [Claude Code best practices](https://code.claude.com/docs/en/best-practices.md) | A check that passes or fails, enforced by the harness. Limits on unattended runs. After two failed corrections, restart with a better prompt. Short project notes | Official, read in full |
| [Boris Cherny's 12 habits, December 2026](https://explainx.ai/blog/boris-cherny-how-i-use-claude-code-12-tips-december-2026) | Verification first. Goals over steps. Interrupt the person only for decisions | Second-hand summary |
| [YC: vibe coding](https://www.ycombinator.com/library/MN-how-to-get-the-most-out-of-vibe-coding) | Plan first, commit often, reset after a failed fix, test whole features | Official, search extract only. From 2025 |
| [Garry Tan's gstack](https://github.com/garrytan/gstack) | Work moves through stages, from thinking to review to shipping | Search extract only |
| [Simon Willison: red/green](https://simonwillison.net/guides/agentic-engineering-patterns/red-green-tdd/) | See the test fail before making it pass | First-hand, search extract only |

**Where they disagree.** Older advice says to plan nearly everything. Cherny's newest list hardly mentions planning.
We make planning a choice, never a required step. Steinberger is reported to ship code he has not read, relying on
tests. We show evidence and leave that decision to the person.

**Already outdated, so not built:** "think harder" phrases, capital-letter warnings, and describing the file layout to the agent.
