# Practice scores

Scored with the kit's official checker
(`node examples/reference/checker/pack/main.ts <input> <reference> <answer>`)
on all 13 dev cases, bar 0.4 for the practice snapshots (bar 1 for ex1).
The program was run exactly as the grader runs it: one case mounted at
`/input/<id>.in`, output written to `/output/<id>.out`.

## Per-snapshot results (submitted model)

| case | week kind | breakouts | picks | correct picks | missed breakouts | score | bar | verdict |
|------|-----------|-----------|-------|---------------|------------------|-------|-----|---------|
| ex1 | example | 1 | 1 | g114 | — | 1.0000 | 1 | pass |
| p01 | quiet | 2 | 4 | g45301 | g91975 | 0.1952 | 0.4 | **fail** |
| p02 | quiet | 2 | 4 | g59995, g245 | — | 0.6367 | 0.4 | pass |
| p03 | quiet | 3 | 4 | g60072, g33998 | g81621 | 0.6367 | 0.4 | pass |
| p04 | normal | 5 | 6 | g22937, g63740 | g11256, g18291, g93851 | 0.4329 | 0.4 | pass |
| p05 | normal | 4 | 5 | g70374, g53640, g75490 | g32722 | 0.6844 | 0.4 | pass |
| p06 | normal | 7 | 6 | g30221, g13643, g43886 | g24556, g22940, g29550, g75302 | 0.5462 | 0.4 | pass |
| p07 | viral | 15 | 10 | g44995, g34699, g20847, g62104, g88768, g81604 | g16897, g36353, g70714, g55002, g75162, g36267, g87333, g44898, g31266 | 0.6399 | 0.4 | pass |
| p08 | viral | 14 | 10 | g1831, g71577, g34519, g12557, g79002, g30685, g21666, g52528, g48516 | g15369, g32835, g92848, g9675, g14911 | 0.9337 | 0.4 | pass |
| p09 | viral | 16 | 10 | g74719, g71162, g27755, g93998, g65397, g21034 | g56885, g33681, g98416, g24939, g27782, g56002, g70938, g18718, g44225, g60654 | 0.7152 | 0.4 | pass |
| p10 | empty | 0 | 0 | — | — | 1.0000 | 0.4 | pass |
| p11 | empty | 0 | 0 | — | — | 1.0000 | 0.4 | pass |
| p12 | empty | 0 | 0 | — | — | 1.0000 | 0.4 | pass |

**Dev total: 92 / 100** (ex1 4 pts + 11 × 8 pts). Mean score 0.725.
Mean score by week kind: quiet 0.489, normal 0.554, viral 0.763, empty 1.000.

Full pick lists:

- ex1: `["g114"]`
- p01: `["g60941", "g61486", "g45301", "g52596"]`
- p02: `["g59995", "g245", "g80392", "g16504"]`
- p03: `["g60072", "g33998", "g34525", "g64686"]`
- p04: `["g22937", "g70198", "g12019", "g63740", "g93164", "g86814"]`
- p05: `["g70374", "g53640", "g40008", "g14578", "g75490"]`
- p06: `["g30221", "g13643", "g39778", "g18407", "g18287", "g43886"]`
- p07: `["g44995", "g28487", "g34699", "g20847", "g62104", "g21806", "g41812", "g84815", "g88768", "g81604"]`
- p08: `["g1831", "g71577", "g34519", "g12557", "g79002", "g30685", "g21666", "g52528", "g75936", "g48516"]`
- p09: `["g74719", "g71162", "g27755", "g93998", "g65397", "g38835", "g219", "g94327", "g21034", "g34892"]`
- p10–p12: `[]` (empty-week gate fired)

## Honest estimate (leave-one-snapshot-out)

The 92 above is in-sample: the weights were fitted on all 12 practice
snapshots. Refitting on 11 snapshots and testing on the held-out one,
for each snapshot in turn, gives **88 / 96** (11 of 12 pass; only p01
fails in every variant tried). Mean held-out DCG 0.712. So the expected
dev-grade is ~88–92, not an artefact of fitting.

## Empty-week gate accuracy

| week | med_all | med_est | frac05_all | plat | gate fired? | correct? |
|------|---------|---------|------------|------|-------------|----------|
| p01 quiet | -0.009 | -0.010 | 0.149 | 1.12 | no | yes |
| p02 quiet | -0.004 | -0.003 | 0.178 | 1.21 | no | yes |
| p03 quiet | -0.010 | -0.012 | 0.197 | 1.20 | no | yes |
| p04 normal | +0.006 | 0.000 | 0.242 | 1.21 | no | yes |
| p05 normal | +0.003 | -0.000 | 0.185 | 1.37 | no | yes |
| p06 normal | +0.001 | +0.003 | 0.202 | 1.09 | no | yes |
| p07 viral | +0.027 | +0.026 | 0.282 | 1.29 | no | yes |
| p08 viral | +0.031 | +0.026 | 0.341 | 1.70 | no | yes |
| p09 viral | +0.029 | +0.027 | 0.292 | 1.58 | no | yes |
| p10 empty | -0.018 | -0.022 | 0.130 | 0.98 | **yes** | yes |
| p11 empty | -0.021 | -0.023 | 0.103 | 1.03 | **yes** | yes |
| p12 empty | -0.021 | -0.025 | 0.082 | 1.06 | **yes** | yes |

Gate: med_all < -0.014 AND med_est < -0.017 AND frac05_all < 0.14 AND
plat < 1.09. Accuracy on practice: **12/12** (3/3 empty weeks gated,
0/9 breakout weeks gated). The closest calls are p03 (med_all -0.010 vs
threshold -0.014) and p10 (med_all -0.018 vs -0.014) — a hidden week
near the boundary could go either way; the gate is deliberately
conservative (all four conditions must hold).

## Naive baselines (same checker, same 12 snapshots, bar 0.4)

| baseline | dev points | notes |
|----------|-----------|-------|
| top-10 by last-day visits | 0 / 96 | scores 0.00–0.22 |
| top-10 by total visits | 0 / 96 | scores 0.00–0.22 |
| top-10 by recent level (median last 3 days) | 0 / 96 | scores 0.00–0.21 |
| top-10 by growth slope | 8 / 96 | one pass (p08, 0.475) |
| always output empty list | 24 / 96 | wins only the 3 empty weeks |

## Gate verdict

**MET, clearly.** The submitted model scores 92/100 in-sample and
88/96 held-out, against 24/96 for the best naive baseline
(always-empty) and 8/96 for the best ranking baseline (slope top-10).
The empty-week gate is 12/12 on practice. The one failure (p01) is a
genuinely hard quiet week that no variant tried could pass.
