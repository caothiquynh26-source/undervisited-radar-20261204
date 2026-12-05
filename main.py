#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to pass 100k visits.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from
/input/<id>.in and writes {"ranked": [...]} to /output/<id>.out.

Model (fitted on the 12 public practice snapshots, log-mult analysis +
logistic regression over per-game features):

* level: median of the last 3 daily visits (despiked -- see below).
* growth: OLS slope of log(daily+1) over the days since release, shrunk
  toward the week's median eligible slope (weight 8) and clamped.
* a game breaks out when visits + next-30-day visits >= 100,000, so the
  key feature is logm = log((100000 - visits) / (30 * level)), the log of
  the multiplier the game's daily level still has to reach.
* staying power: log favorites share and log session length.
* spike guard: a one-day spike that is already fading (last day well
  below the recent peak) never carries a pick -- such games broke out
  0/130 times in practice; their level is reset to the pre-spike median.
* new launches (<=3 days of history) get the week's median slope as a
  prior, so they are judged on level + quality alone.
* week gate: when the whole platform is dead (median slope, established
  games' median slope, share of fast growers and platform drift all
  below their empty-week levels) the answer is the empty list -- any
  pick on an empty week scores 0.
* pick count adapts to the week: k = round(sum of breakout
  probabilities), clamped to [2, 10]; only games with P >= 0.10 are
  listed, best first. On a quiet week that means 3-4 picks; on a viral
  week, 10.

Deterministic: no randomness, no wall-clock, no network, stdlib only.
"""

import json
import math
import os
import sys

# --- fitted weights: logistic regression on the 12 practice snapshots ---
# Features, in order: logm, slope, logfr, logsess, logage, n, spike, young.
# Standardised with MU/SD, then logit = dot(W, z) + B.
W = [-1.022644, 1.102877, 0.409761, 0.300233, -0.208995, 0.005359,
     -0.525828, 0.144808]
B = -4.766512
MU = [3.479484, 0.012837, -2.989456, 2.459892, 3.572775, 11.931613,
      0.055914, 0.095484]
SD = [1.546216, 0.047966, 0.526292, 0.620091, 1.581743, 4.02776,
      0.229756, 0.293882]

SHRINK = 8.0        # prior weight (in days) pulling a slope to the week median
SLOPE_MIN = -0.05   # clamp on the shrunk daily log-growth rate
SLOPE_MAX = 0.30
P_MIN = 0.10        # a pick needs at least this breakout probability
K_MIN = 2
K_MAX = 10
TARGET = 100000
ELIGIBLE_MAX = 25000

# Empty-week gate thresholds (all four must hold). Fitted on practice:
# empty weeks: med_all -0.018..-0.021, med_est -0.022..-0.025,
# frac05_all 0.08..0.13, plat 0.98..1.06; quiet weeks: med_all
# -0.004..-0.010, med_est -0.003..-0.012, frac05_all 0.15..0.20,
# plat 1.09..1.21.
GATE_MED_ALL = -0.014
GATE_MED_EST = -0.017
GATE_FRAC05 = 0.14
GATE_PLAT = 1.09


def median(vals):
    """Median of a list of numbers (average of the two middles if even)."""
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return 0.0
    mid = n // 2
    if n % 2:
        return float(s[mid])
    return (s[mid - 1] + s[mid]) / 2.0


def log_slope(days):
    """OLS slope of log(daily+1) against day index; None if < 4 days."""
    n = len(days)
    if n < 4:
        return None
    xs = list(range(n))
    ys = [math.log(v + 1) for v in days]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def post_release_days(game):
    """Daily visits since release (leading pre-release zeros dropped)."""
    daily = game.get("daily_visits") or []
    age = game.get("days_since_release") or 1
    if age < len(daily):
        return daily[len(daily) - age:]
    return list(daily)


def despiked_level(days):
    """Current daily level, robust to a one-day spike.

    Returns (level, spike_fading). When the last three days sit far
    above the earlier baseline and the last day is already well below
    the recent peak, the spike is fading: the level falls back to the
    pre-spike median and the game is flagged.
    """
    if not days:
        return 0.0, False
    if len(days) < 6:
        return median(days[-3:]), False
    base = median(days[:-3])
    last3 = days[-3:]
    if base > 0 and max(last3) > 3 * base and median(last3) > 1.8 * base:
        if last3[-1] < 0.7 * max(last3):
            return base, True
    return median(last3), False


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z)) if z < 700 else 1.0
    e = math.exp(z) if z > -700 else 0.0
    return e / (1.0 + e)


def breakout_prob(feats):
    z = B
    for w, mu, sd, x in zip(W, MU, SD, feats):
        z += w * (x - mu) / sd
    return sigmoid(z)


def week_features(games, slopes):
    """Platform-level drift signals used by the empty-week gate.

    `slopes` maps each game's id to its (unshrunk) log-slope or None.
    """
    elig = [g for g in games if g.get("visits", 0) < ELIGIBLE_MAX]
    est = [g for g in games if g.get("visits", 0) >= ELIGIBLE_MAX]
    all_slopes = [s for s in slopes.values() if s is not None]
    est_slopes = [slopes[g["id"]] for g in est
                  if slopes.get(g["id"]) is not None]
    elig_slopes = [slopes[g["id"]] for g in elig
                   if slopes.get(g["id"]) is not None]
    # Platform drift: second half of the window vs the first half.
    width = max((len(g.get("daily_visits") or []) for g in games), default=0)
    half = width // 2
    first = second = 0
    for g in games:
        daily = g.get("daily_visits") or []
        first += sum(daily[:half])
        second += sum(daily[half:])
    plat = second / first if first > 0 else 1.0
    return {
        "med_all": median(all_slopes) if all_slopes else 0.0,
        "med_est": median(est_slopes) if est_slopes else 0.0,
        "med_elig": median(elig_slopes) if elig_slopes else 0.0,
        "frac05_all": (sum(1 for s in all_slopes if s > 0.05)
                       / len(all_slopes)) if all_slopes else 0.0,
        "plat": plat,
    }


def rank_games(snapshot):
    """Return the ranked list of game ids for one snapshot."""
    games = snapshot.get("games") or []
    elig = [g for g in games if g.get("visits", 0) < ELIGIBLE_MAX]
    if not elig:
        return []

    # One pass: each game's post-release days, level and raw slope.
    info = {}
    slopes = {}
    for g in games:
        days = post_release_days(g)
        level, fading = despiked_level(days)
        raw = log_slope(days)
        info[g["id"]] = (days, level, fading)
        slopes[g["id"]] = raw

    week = week_features(games, slopes)
    if (week["med_all"] < GATE_MED_ALL
            and week["med_est"] < GATE_MED_EST
            and week["frac05_all"] < GATE_FRAC05
            and week["plat"] < GATE_PLAT):
        return []  # dead week: any pick scores 0, the empty list scores 1

    wm = week["med_elig"]
    scored = []
    for g in elig:
        days, level, fading = info[g["id"]]
        n = len(days)
        raw = slopes[g["id"]]
        if raw is None:
            raw = wm
        slope = (n * raw + SHRINK * wm) / (n + SHRINK)
        slope = max(SLOPE_MIN, min(SLOPE_MAX, slope))
        visits = g.get("visits", 0)
        need = (TARGET - visits) / max(30.0 * level, 1.0)
        logm = math.log(max(need, 0.05))
        fav_share = g.get("favorites", 0) / max(visits, 1)
        feats = [
            logm,
            slope,
            math.log(fav_share + 0.005),
            math.log(max(g.get("avg_session_min", 1.0), 0.1)),
            math.log(max(g.get("days_since_release", 1), 1)),
            float(n),
            1.0 if fading else 0.0,
            1.0 if n <= 3 else 0.0,
        ]
        scored.append((breakout_prob(feats), g["id"]))

    total_p = sum(p for p, _ in scored)
    k = int(round(total_p))
    k = max(K_MIN, min(K_MAX, k))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for p, gid in scored if p >= P_MIN][:k]


def solve(in_path, out_path):
    """Rank one case; a malformed case still writes a valid empty answer.

    A crash writes nothing and fails the case outright, while an empty
    list is a valid answer (it even passes an empty week), so every
    failure path below degrades to [] instead of raising.
    """
    ranked = []
    try:
        with open(in_path, "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = rank_games(snapshot)
    except Exception:
        ranked = []
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ranked": ranked}) + "\n")


def main(argv):
    if len(argv) >= 2:
        # Local use: main.py <input> [<output>].
        in_path = argv[1]
        if len(argv) >= 3:
            out_path = argv[2]
        else:
            base = os.path.basename(in_path)
            stem = base[:-3] if base.endswith(".in") else base
            out_path = os.path.join("output", stem + ".out")
        solve(in_path, out_path)
        return 0

    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = sorted(fn for fn in os.listdir(in_dir)
                       if fn.endswith(".in"))
    except OSError:
        names = []
    if not names:
        # No mounted case: fall back to stdin -> stdout.
        snapshot = json.load(sys.stdin)
        sys.stdout.write(json.dumps({"ranked": rank_games(snapshot)}) + "\n")
        return 0
    for name in names:
        case_id = name[:-3]
        solve(os.path.join(in_dir, name),
              os.path.join(out_dir, case_id + ".out"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
