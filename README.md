# Undervisited Radar

A spike-robust forecaster that ranks the Roblox games under 25,000 visits
most likely to pass 100,000 visits within the next 30 days.

## How to run

The grader runs it once per test case, with only that case mounted:

```
python3 main.py            # reads /input/<id>.in, writes /output/<id>.out
```

For local use it also takes paths, or stdin when no case is mounted:

```
python3 main.py examples/input/p01.in output/p01.out
cat snapshot.json | python3 main.py
```

Python 3.13, standard library only, no network, no randomness. Runtime is
about 0.05 s per case on the largest practice snapshot (337 games), far
inside the 2 s cap, and two runs write byte-identical output.

## What the model does

Each eligible game (visits < 25,000) gets a breakout probability from a
logistic regression fitted on the 12 public practice snapshots. Features:

- **logm** — log of the multiplier the game's daily level still has to
  reach: `(100000 - visits) / (30 * level)`. A game already near the
  target needs only modest growth; a small game needs a miracle.
- **slope** — OLS slope of `log(daily_visits + 1)` over the days since
  release, shrunk toward the week's median eligible slope (weight 8
  days) and clamped to [-0.05, 0.30] per day. A 14-day slope is a noisy
  estimate of a latent growth rate, so the shrinkage matters.
- **log favorites share** and **log session length** — staying power,
  which the simulation leaks noisily into both.
- **log age, history length, young flag** — new launches (<= 3 days of
  history) get the week's median slope as a prior and are judged on
  level + quality alone.
- **spike flag** — a one-day spike that is already fading (last day well
  below the recent peak) never carries a pick: in practice such games
  broke out 0 times out of 130. Their level is reset to the pre-spike
  median instead of the inflated last-3-days median.

Two week-level decisions sit on top of the per-game scores:

- **Empty-week gate (critical).** When the whole platform is dead —
  median log-slope over all games < -0.014, median slope of established
  games < -0.017, share of games growing faster than 0.05/day < 0.14,
  and platform drift (second-half vs first-half daily visits) < 1.09,
  all at once — the answer is the empty list. Any pick on an empty week
  scores 0; the empty list scores 1. The gate fired on all 3 empty
  practice weeks and on none of the 9 breakout weeks.
- **Adaptive pick count.** The number of picks is `round(sum of breakout
  probabilities)`, clamped to [2, 10], keeping only games with P >= 0.10.
  A quiet week (2-4 breakouts) gets 3-4 picks, because extra picks
  dilute a DCG whose denominator grows with the list; a viral week
  (11-18 breakouts) gets the full 10.

The fitted weights live in `main.py` (`W`, `B`, `MU`, `SD`). They were
fitted on the public practice data in the build session; the program
reads nothing outside its own repository at run time.

## Practice results (official kit checker, bar 0.4)

| case | week | breakouts | picks | hits | score | verdict |
|------|------|-----------|-------|------|-------|---------|
| ex1  | example | 1 | 1 | 1 | 1.0000 | pass |
| p01  | quiet | 2 | 4 | 1 | 0.1952 | **fail** |
| p02  | quiet | 2 | 4 | 2 | 0.6367 | pass |
| p03  | quiet | 3 | 4 | 2 | 0.6367 | pass |
| p04  | normal | 5 | 6 | 2 | 0.4329 | pass |
| p05  | normal | 4 | 5 | 3 | 0.6844 | pass |
| p06  | normal | 7 | 6 | 3 | 0.5462 | pass |
| p07  | viral | 15 | 10 | 6 | 0.6399 | pass |
| p08  | viral | 14 | 10 | 9 | 0.9337 | pass |
| p09  | viral | 16 | 10 | 6 | 0.7152 | pass |
| p10  | empty | 0 | 0 | 0 | 1.0000 | pass |
| p11  | empty | 0 | 0 | 0 | 1.0000 | pass |
| p12  | empty | 0 | 0 | 0 | 1.0000 | pass |

**92 / 100 dev points** (12 of 13 cases pass; mean score 0.725).
Leave-one-snapshot-out cross-validation of the same model (refit on 11
snapshots, tested on the held-out one) gives 88 / 96 on the practice
snapshots, so the 92 is not a fitting artefact — only p01 is genuinely
hard, and it fails in every variant tried.

Naive baselines on the same 12 practice snapshots (same checker, bar
0.4): top-10 by last-day visits 0/96, top-10 by total visits 0/96,
top-10 by recent level 0/96, top-10 by growth slope 8/96, always-empty
24/96. The model (88/96 LOSO) is clearly above all of them.

## Known weaknesses

- **p01 (quiet, 2 breakouts) fails.** One breakout is a 3-day-old launch
  whose growth is unknowable from its history; the other sits 3rd behind
  two near-misses. With only 2 breakouts, a 4-pick list cannot reach 0.4
  unless both breakouts sit at the very top.
- **Flat late-risers are unpredictable by design.** Several practice
  breakouts were flat at the snapshot and only started rising in the 30
  days after (the rules say to ignore them); the model ranks them low.
- **The empty-week gate is tuned on 3 empty + 9 breakout weeks.** Its
  four conditions all held with margin on every practice week, but a
  hidden quiet week sitting just across the boundary would be wrongly
  emptied (cost: one 6-point test) and a hidden empty week just across
  it would be missed (cost: one 5-point test). The gate is deliberately
  conservative — all four conditions must hold at once.
- **Compounding does not persist.** A naive 30-day exponential
  projection of the 14-day slope over-predicts by orders of magnitude;
  the fitted model instead treats the slope as a weak, noisy signal
  (realised 30-day multiplier ≈ exp(7.2 × slope), residual SD 0.71 in
  log space), which is why the ranking is probabilistic rather than a
  projection.
