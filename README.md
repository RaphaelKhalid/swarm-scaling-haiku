# Swarm scaling, measured on Claude Haiku 5.5

Toby Ord ("Swarm Scaling", 2026) drew swarm-scaling lines by interpolating OpenAI's charts. This run measures those lines: 1, 4 and 16 agents at four thinking levels on BrowseComp-Plus.

![Predicted against measured](figures/swarm-predicted-vs-measured.png)

lambda is the swarm slope divided by the thinking slope. At 1, adding agents is as good as thinking longer. At 0, it adds nothing.

| | lambda | 90% interval |
|---|---|---|
| Measured, fixed thinking setting | 0.17 | -0.01 to 0.37 |
| Ord's method on the same data | 0.34 | 0.18 to 0.52 |
| Gap | -0.17 | -0.25 to -0.10 |

One model, one benchmark, 101 complete questions. Full results and limits: `RESULTS-browse.md`.

## Recompute the numbers, no API key needed

```
pip install -r requirements.txt
python analyze_browse.py results-browse2
python tools/plot_reference_styles.py
```

## Files

| File | What it is |
|---|---|
| `PREREG-browse.md` | Plan written before the data, plus three dated amendments |
| `RESULTS-browse.md` | Results, sensitivity checks, limits |
| `results-browse2/records.jsonl` | One row per run: score, tokens, cost, team size, thinking level |
| `results-browse2/analysis.json` | Every number in the results |
| `analyze_browse.py` | Analysis. Shares no code with the runner |
| `browse.py`, `browse.html` | Runner and live page |
| `bcp_fetch.py`, `bcp_index.py` | Download the benchmark (about 1.8 GB) and build the search index (about 4.4 GB) |
| `tools/` | Retries and charts |

## Run it again

The full run cost 72.37 USD. `python bcp_fetch.py`, then `python bcp_index.py`, set `ANTHROPIC_API_KEY`, then `start-browse.cmd`. Nothing is sent until Start is pressed. The cap is set in `browse.py`.

## What is left out

The answers, agent reports and reasoning text are removed from `records.jsonl`, because BrowseComp asks that its questions and answers stay out of plain text online. Do not commit them. The plan was frozen in an earlier local repo whose history holds that text, so this repo starts fresh and its commit dates do not show the freeze.
