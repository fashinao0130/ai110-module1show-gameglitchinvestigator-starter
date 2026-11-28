# Reliability Report: Hint Coach

Seeded simulation: 200 games per difficulty x strategy, seed 0. Every hint is graded by a brute-force oracle that is independent of the coach.

## Overall

| Metric | Result | Meaning |
|---|---|---|
| Hints graded | 12854 | hints the player would have seen |
| Soundness | 100.0% | hint is true: secret inside stated range (target 100%) |
| Tightness | 100.0% | range equals the exact set of possible secrets |
| Consistency | 100.0% | same history gives the same hint (target 100%) |
| Fallback rate | 0.0% | coach gave up, plain hint shown |
| Retry rate | 0.0% | first draft rejected by the check |
| Win rate | 26.2% | across all strategies, incl. deliberately bad ones |

## By difficulty and strategy

| Difficulty | Strategy | Hints | Soundness | Tightness | Fallback | Win rate |
|---|---|---|---|---|---|---|
| Easy | random | 1001 | 100.0% | 100.0% | 0.0% | 27.5% |
| Easy | edges | 1068 | 100.0% | 100.0% | 0.0% | 12.0% |
| Easy | repeat | 1110 | 100.0% | 100.0% | 0.0% | 7.5% |
| Easy | follow_coach | 542 | 100.0% | 100.0% | 0.0% | 100.0% |
| Normal | random | 1428 | 100.0% | 100.0% | 0.0% | 18.0% |
| Normal | edges | 1533 | 100.0% | 100.0% | 0.0% | 4.5% |
| Normal | repeat | 1568 | 100.0% | 100.0% | 0.0% | 2.0% |
| Normal | follow_coach | 794 | 100.0% | 100.0% | 0.0% | 100.0% |
| Hard | random | 975 | 100.0% | 100.0% | 0.0% | 3.5% |
| Hard | edges | 981 | 100.0% | 100.0% | 0.0% | 2.0% |
| Hard | repeat | 1000 | 100.0% | 100.0% | 0.0% | 0.0% |
| Hard | follow_coach | 854 | 100.0% | 100.0% | 0.0% | 37.0% |

## Stress test: buggy drafter (30% of drafts corrupted)

A deliberately faulty drafter claims the wrong half of the range. This shows what the CHECK step buys: bad drafts are retried or replaced by the plain fallback instead of reaching the player.

| Metric | Result |
|---|---|
| Soundness of hints shown | 100.0% |
| Retry rate (check caught a bad draft) | 16.7% |
| Fallback rate | 1.6% |
| Tightness | 82.5% |

Known limit: the check can only catch a hint that is *false*. A corrupted draft that happens to still contain the secret (it narrowed further than the evidence supports) passes, which is why tightness drops while soundness stays at 100%.
