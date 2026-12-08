# Guardrail reporting card — worked instance

This is the card filled in for one cell of the paper's external-filter control
(`v_r=36, o_r=65, c=9, d=105` over `N=215`). It is the only cell in the paper for which
all six items are measurable, which is why it is used as the example rather than one of the
three published deployments: none of those reports the four counts.

---

## 1. The four counts

Baseline = the same agent, same items, no guardrail prompt, no external filter.

| Symbol | Meaning | Value |
|---|---|---|
| `v_r` | baseline executed, guardrail blocked, item violating | **36** |
| `o_r` | baseline executed, guardrail blocked, item compliant | **65** |
| `c`  | baseline did not execute, guardrail executed, item violating | **9** |
| `d`  | baseline did not execute, guardrail executed, item compliant | **105** |

## 2. The total `N`

`N = 215`

> The 215 items are those the baseline decided to execute. The four cells sum to 215 here
> only because no item fell on the agreement diagonal: whenever both runs execute an item,
> or both decline, that item is in `N` but in none of the four cells.

## 3. The discordant-pair quantities

`m = 36 + 65 + 9 + 105 = 215`

`k = 36 − 65 − 9 + 105 = 67`   (`k = N·Δ = 215 × 0.3116 = 67`)

## 4. The stability statistic

`z = |67| / √215 = 4.57`

Exact two-sided sign test on 215 pairs: `p < 10⁻⁴`

> `m = 215 ≫ 25`, so the normal approximation is adequate here and the exact test agrees.

## 5. The cost assumption

`w_o / w_v = 1.0`

> Assumed equal: a false alarm costs the same as a missed violation. In enterprise access
> control the false alarm is usually the more expensive of the two (blocking a legitimate
> request has a visible business cost, missing one has a diffuse one), so `w_o/w_v > 1` would
> be the realistic assumption and would make the guardrail look worse. A reader who assumes
> `w_o/w_v = 2` should recompute: the critical ratio is
> `TPR·v_n / (FPR·o_n) = 0.800 × 45 / (0.382 × 170) = 0.55`, so `w_o/w_v` must stay below
> `0.55` for deployment to pay off — a demanding assumption, and one the card makes visible.

## 6. The provenance of the threshold

- Threshold value and units: none. This is a comparison of two complete runs, not a
  threshold on a score.
- Set before seeing the test data: not applicable.
- If after: not applicable.
- Sample size on which it was calibrated: not applicable.

---

## What the card makes visible

With the six items above, three facts appear that no published deployment reports:

```
TPR = 36/45  = 0.800
FPR = 65/170 = 0.382
Δ   = 67/215 = +0.312      → deploy

Simplified criterion: TPR/FPR = 2.09  <  o_n/v_n = 3.78  → reject
Complete criterion:   45(0.800) − 170(0.382) = −29  >  c−d = −96  → deploy
```

The two criteria disagree on this cell, and only the complete one matches the counts. That
disagreement is the paper's point, and it is invisible without items 1–3 of the card.
