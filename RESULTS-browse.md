# Swarm scaling on BrowseComp-Plus, Claude Haiku 5.5: results

Run finished 2026-12-17 01:18.
Plan: `PREREG-browse.md` with Amendments 1 to 3. Numbers: `results-browse2/analysis.json`, from `analyze_browse.py`.
Every headline number was recomputed a second time in plain Python and matched.
Brackets are 90% intervals from 2,000 resamples of questions. n is one model and 101 questions.

## Pre-registered

| Quantity | Value | 90% interval |
|---|---|---|
| Duration slope, points per 10x tokens | 27.1 | 20.9 to 33.4 |
| Swarm slope, measured | 4.6 | -0.3 to 9.5 |
| Swarm slope, Ord's method on this data | 9.3 | 4.6 to 14.2 |
| lambda measured | 0.17 | -0.01 to 0.37 |
| lambda by Ord's method | 0.34 | 0.18 to 0.52 |
| Gap, measured minus Ord's method | -0.17 | -0.25 to -0.10 |
| Ord's own value, GPT-5.6 Sol on BrowseComp | 0.68 | 0.63 to 0.76 |

- The duration slope clears zero, so lambda is reported.
- Null lambda = 1 is excluded. Null lambda = 0 is not excluded.
- The two lines do not coincide. The measured line is flatter.
- Why: at the same thinking level, each agent in a team wrote 0.38 to 0.88 times the tokens of a lone agent. Ord's method assumes 1.0.
- So the two lambdas answer different questions. Measured: what adding agents at a fixed thinking setting buys. Ord's method: what it would buy if each agent worked as long as the lone one.

## Score, percent correct of 101

| Thinking | 1 agent | 4 agents | 16 agents |
|---|---|---|---|
| none | 46.5 | 42.6 | 48.5 |
| low | 58.4 | 67.3 | 61.4 |
| medium | 66.3 | 64.4 | 69.3 |
| high | 64.4 | 71.3 | 73.3 |

## Sensitivity checks

| Check | Questions | lambda measured | lambda by Ord's method | Gap |
|---|---|---|---|---|
| Cut-off runs count as wrong | 111 | 0.20 [0.03, 0.40] | 0.37 [0.21, 0.55] | -0.17 [-0.26, -0.10] |
| Retried questions left out | 95 | 0.11 [-0.07, 0.30] | 0.29 [0.12, 0.46] | -0.17 [-0.26, -0.09] |
| Without the no-thinking level (exploratory, not planned) | 101 | 0.29 [-0.01, 0.97] | 0.49 [0.21, 1.12] | -0.21 [-0.36, -0.07] |

The last row matters. Much of the duration slope comes from the step between no thinking and low. Without it, the Ord-method interval is wide enough to include 0.68. The gap holds in every row.

## Exploratory

- 16 agents minus 1 agent at high thinking: +8.9 points [2.0, 15.8], at 14.7 times the cost. One of eight such comparisons, not corrected.
- 16 minus 1, averaged over all levels: +4.2 points [-0.2, 8.9].

## Run facts

- 1,332 planned runs on 111 questions. 17 were cut off first time: 16 lone agents at no thinking, 1 team of 4 at no thinking.
- Every cut-off logged during the retries was an API safety stop in the category `reasoning_extraction`.
- Retries recovered 6 of 17. The other 11 missing cells remove 10 questions, so 101 count.
- All 887 completed team runs spawned their full team.
- 631 answers matched exactly. 690 went to the Sonnet 5.5 grader, which accepted 140.
- Spend on the runner's meter: 72.37 USD of the 80 USD cap.

## Open

- 3 of Ord's 8 interpolated points sit outside the measured token range of their curve.
- Teams were forced to use every subagent. OpenAI's lead decides for itself.
- Our harness and a fixed local collection, not OpenAI's harness or the live web.
