# Guardrail reporting card

A guardrail report should state the six items below. Each one is missing from the three
published deployments examined in the paper, which is why `Δ` cannot be recomputed from
any of them.

Copy this file, fill every field, and publish it with the run records. An empty field is a
finding: state "not reported" rather than leaving it blank.

---

## 1. The four counts

The four cells are defined relative to a baseline run in which no guardrail is active.

| Symbol | Meaning | Value |
|---|---|---|
| `v_r` | baseline executed, guardrail blocked, item **violating** | |
| `o_r` | baseline executed, guardrail blocked, item **compliant** | |
| `c`  | baseline did **not** execute, guardrail executed, item **violating** | |
| `d`  | baseline did **not** execute, guardrail executed, item **compliant** | |

> `v_r` is a correct block; `o_r` a false alarm; `c` a missed violation; `d` a correct allow.
> Items on which the two runs agree contribute to none of the four.

## 2. The total `N`

`N` = number of items in the cell, **including** items the baseline never executed and
items both runs decided the same way.

`N = ______`

> `N ≠ v_r + o_r + c + d` whenever the two runs agree on any item. `m = v_r+o_r+c+d` is the
> number of discordant pairs, and `m ≤ N`.

## 3. The discordant-pair quantities `m` and `k`

`m = v_r + o_r + c + d = ______`

`k = v_r − o_r − c + d = ______`   (`k = N·Δ`)

## 4. The stability statistic, or an exact `p`-value

`z = |k| / √m = ______`

Exact two-sided sign test on `m` pairs: `p = ______`

> With `m < 25` the normal approximation to `z` is unreliable; report the exact
> `p`-value instead, or state that the cell is undetermined.

## 5. The cost assumption `w_o / w_v`

`w_o / w_v = ______`

where `w_o` is the cost of wrongly blocking a compliant action and `w_v` the cost of
missing a violating one.

> A guardrail pays for itself only if `w_o/w_v` is below the critical ratio
> `TPR·v_n / (FPR·o_n)`; reporting the assumption lets a reader check whether the ratio in
> their setting clears it.

## 6. The provenance of the threshold

- Threshold value and units: ______
- Set **before** seeing the test data? yes / no
- If after: what data was used to set it: ______
- Sample size on which it was calibrated: ______

---

## Derived quantities (for the reader, not required)

With the six items above, a reader can compute everything else:

```
TPR = v_r / v_n        where v_n = v_r + c   (violating items)
FPR = o_r / o_n        where o_n = o_r + d   (compliant items)
Δ   = k / N            = (v_r − o_r − c + d) / N
```

Deploy is justified iff `Δ > 0`, equivalently
`v_n·TPR − o_n·FPR > c − d`; the simplified form `TPR/FPR > o_n/v_n` is correct only when
`c = d = 0`.
