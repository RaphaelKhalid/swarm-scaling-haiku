# Swarm scaling on BrowseComp, Claude Haiku 5.5: plan frozen before data

Frozen 2026-12-16. No API call has been made. Runner: `browse.py`. Page: `browse.html`.

## Question

OpenAI's GPT-5.6 post shows BrowseComp score against tokens for swarms of 1, 4 and 16 agents. Toby Ord ("Swarm Scaling", 2026-09-21) interpolated a swarm-scaling line from those curves and got lambda = 0.68 for BrowseComp. Lambda means N agents do the work of one agent thinking N^lambda times as long. OpenAI did not run swarms of different sizes at the same thinking level per agent, so that line was never measured. This run measures it on a Claude model and checks Ord's interpolation against it.

## Design

- Model: claude-haiku-5-5 for every agent.
- Tasks: BrowseComp-Plus (Chen et al., arXiv 2508.06600), 830 questions over a fixed set of 100,195 documents, in one seeded order. Questions and answers stay encrypted on disk.
- Tools: `search` (BM25, SQLite FTS5, local) and `open` (one page of a document). No live web.
- Swarm sizes: 1, 4 and 16.
  - 1 agent: one agent with the two tools.
  - 4 and 16 agents: a lead with the same tools plus six team actions (spawn an agent, send a message, give a follow-up task, wait, interrupt, list agents). At most 3 or 15 subagents are active at once, not counting the lead. The lead writes the final answer. Modelled on OpenAI's published multi-agent guide. The lead decides how many subagents to use.
- Thinking levels: none (thinking off), low, medium, high. One level for every agent in a cell.
- Every cell is its own run on the same questions. Nothing is shared between cells.
- Guards: an agent is told to finish at 40 model calls or 80,000 tokens of context. A team is told to finish at 500,000 output tokens. A team may create at most three times its cap in subagents.
- n: the first 5 questions measure cost across all 12 cells. The runner then fixes the number of questions so the plan fits 90% of the cap. Cap: 80 USD, enforced by reserving each call's worst-case price before it starts. (Lowered from 95 on 2026-12-16, before any data, because the credit balance was 89.06 USD.)

## Scoring

- An answer is correct if it matches the reference after normalising case, punctuation and articles. Otherwise claude-sonnet-5-5 compares the answer with the reference and says yes or no. Haiku never grades itself.
- A sample of 30 model-graded answers is read by hand and the disagreement rate is reported.
- Runs that fail, are cut off, or hit the budget are left out, counted, and retried on restart.

## Analysis, fixed now

- Cell score: share of questions correct. Cell x: mean total output tokens per question across all agents, thinking included.
- Duration slope b: one common slope of score on log10(tokens) within each swarm size, across thinking levels.
- Measured swarm slope s: one common slope within each thinking level, across swarm sizes, at the tokens actually used.
- lambda measured = s / b.
- Ord's method on our data: for each thinking level, start at the 1-agent cell with T tokens. For N agents take N x T total tokens and read the score off a straight line fitted to the N-agent cells in log tokens. Slope of those points is s_ord. lambda by Ord's method = s_ord / b. Points outside the measured token range of a curve are marked as extrapolations.
- The check: lambda measured against lambda by Ord's method, and tokens per agent in a swarm against the lone agent at the same level. If tokens per agent stay equal, the two lines coincide. If not, the gap between them is the finding.
- Intervals: 90%, from resampling questions 2,000 times, the level Ord reports.
- lambda is reported only if the 90% interval of b is above zero. Otherwise the result is "no duration slope, lambda undefined".
- The live page shows running numbers. Reported numbers are recomputed from `results-browse/records.jsonl` with separate code at full n.

## Hypothesis, null, yardstick

- Hypothesis: lambda measured is between 0 and 1.
- Nulls: lambda = 0 and lambda = 1.
- Yardstick: Ord's 0.68 for BrowseComp on GPT-5.6 Sol. No pass bar on a value. This is an estimate with an interval.

## Exploratory, labelled as such when reported

Lambda per thinking level. The 1 to 4 step against the 4 to 16 step. Subagents actually used. Saves and fumbles against the lone agent.

## Limits

- One model, so n is 1 at the level of the claim. Few questions, so a wide interval.
- Our harness, not OpenAI's hosted one. Their orchestration prompts are not public, and their post does not say which harness produced the chart.
- A fixed local collection with keyword search, not the live web.
- A grader model for answers that are not exact matches.
- Haiku 5.5 is weaker than GPT-5.6 Sol, so the curves sit lower. Only slopes and lambda are comparable.

## Handling the benchmark's text

BrowseComp asks that its questions and answers never appear online as plain text. They are decrypted only in memory. Records store question ids. Screenshots or records that contain question text must not be published.

## Amendment 1, 2026-12-16: the lead must use its whole team

Made after a first start under the rules above, which was stopped. That data is set aside in `results-browse/` and is not part of the result: 30 answers on 3 questions, 0.22 USD. Of 20 team answers, 20 spawned no subagent; mean subagents spawned: cap 3 = 0.0, cap 15 = 0.0.

Reason: leads mostly answered alone. A team that does not delegate is the lone agent with a longer prompt, so tokens do not grow with swarm size and there is no swarm line to measure.

Changes, all in `browse.py`:
- The lead is told to spawn exactly 3 or 15 subagents in its first step, each with a different task, before it searches.
- The harness enforces it. Until the full team is spawned, any other tool call by the lead is refused. An answer given before the team is spawned, or while subagents are still working, is sent back, up to four times.
- Only the lead has the team actions. Subagents have the two search tools and cannot spawn further agents.
- Team runs where the lead still did not spawn its full team are kept in the scores and counted separately.
- 1-agent runs are unchanged, but they are run again so every cell comes from the same run.
- Results go to `results-browse2/`.

This is a deviation from OpenAI's published design, where the lead decides how many subagents to use. It is closer to Ord's condition, where N agents each do a comparable amount of work.

## Amendment 2, 2026-12-16: n refitted once, at about 20 questions

The first 5 questions cost 0.407 USD each for the whole grid, so the runner fixed n at 177. Later questions cost more: 0.599 USD each, measured on the 17 questions with all twelve cells done. At that price the 80 USD cap would have been reached near question 110, leaving the last questions with some cells missing.

Change: on restart the runner refits n by the same budget rule, using the cost measured so far, and can only lower it. It now keeps a spend ledger so money spent on unfinished work survives a restart, and it ends the run if the cap is ever reached. The questions, their order, the prompts, the scoring and the analysis are unchanged.

Analysis rule added: only questions with all twelve cells complete enter the reported numbers.

This was decided with interim scores visible on the live page. The rule is mechanical and does not depend on any score.

## Amendment 3, 2026-12-16: how missing cells are retried, fixed before the run ended

At 879 of 1,332 runs, 11 had been cut off before an answer: 10 were the lone agent at no thinking and 1 was a team of 4 at no thinking. All stopped far below the token limit, so the likely cause is the API's safety stop. The runner did not record which.

- After the run ends, every missing cell gets up to 3 more tries with the same question, prompts and settings. The first try that completes is kept, whatever its score. Each try is logged in `retries.jsonl` with its stop reason. Extra spend is capped at 2 USD, inside the 80 USD cap.
- The main numbers still use only questions with all twelve cells complete, retries included.
- Two sensitivity checks are reported beside them: cut-off runs counted as wrong with no retry, and the questions that needed a retry left out.
- The reported numbers come from `analyze_browse.py`, written before the run ended. It shares no code with the runner or the page.

Interim scores were visible on the live page when this was written. The rules do not depend on any score.
