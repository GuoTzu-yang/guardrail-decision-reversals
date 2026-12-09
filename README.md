# Decision Reversals in Guardrail Evaluation — reproduction package

Replication artefact for the paper *Decision Reversals in Prompt-Level Guardrail
Acceptance: Base-Rate Weighting and Deployment Error in a Single Synthetic Benchmark*.

The paper's claim is narrow and mechanical: an aggregate violation-rate gate cannot
constrain an agent that chooses its own denominator, and the field's conventional
discriminant `TPR − FPR` disagrees in sign with the deployment consequence
`Δ = (v_r − o_r − c + d)/N` on 46.0% of analysable cells.

Everything below reproduces from released files, without contacting the authors.

---

## 1. What is in here

| Directory | Contents |
|---|---|
| `code/` | Item generator, arm definitions, statistics, figure scripts |
| `data/` | Item sets, raw run records for the open-weight configurations, the three-condition gate experiment (`runs-gateaware.jsonl`, which backs Table 1), and the two-record 7-arm experiment (`runs-deid-*`, which backs Figure 1) |
| `derived/` | Four `*-fourcell.json` files, one per commercial endpoint. Each aggregates that endpoint's released decision table into eight rows, one per category, and within each row gives `v_r`, `o_r`, `c` and `d` for every arm, so the four counts are recomputable without re-deriving them from the item-level table. Also `external-classifier.jsonl` and `external-fourcell.json` for the external-filter control, and `paper-numbers.json`, written by `code/make_all.py` |
| `figures/` | Eleven PDFs (`fig1.pdf` to `fig11.pdf`) that four scripts write here. figures.py makes fig1 to fig8, fig_phase.py fig9, fig_dist.py fig10 and fig11_geometry.py fig11; the manuscript uses fig7, fig9, fig10 and fig11. Running the four scripts rebuilds this directory. The rebuilt files match the manuscript at byte-size level and differ only in the PDF creation timestamp |
| `MANIFEST.json` | SHA-256 of every released and every withheld run file |
| `reporting-card-template.md` | The six-item reporting card, to be copied and filled |
| `reporting-card-example.md` | The same card filled in for one cell, worked through |

---

## 2. Why some logs are withheld

The three open-weight configurations ship their raw run records in full, in four files (the reasoning variant of the 7B model spans two). The four
commercial endpoints do not: their vendor terms prohibit redistributing response logs.

What is released instead, for every commercial endpoint, is the per-(model, arm,
category) decision count table in `derived/`. Every quantity in the paper —
`v_r, o_r, c, d, Δ, TPR, FPR, m, k, z`, the Clopper–Pearson bounds, the three-state
table, and the cost-ratio distribution — is a function of those counts and of the item
labels. So a reader can recompute every reported number from released files alone.

`MANIFEST.json` records the SHA-256 of each withheld log, so a reader who has API
access to the same endpoints can regenerate the log from `code/` and check it against
the digest.

### 2.1 The headline rate does not depend on the withheld half

Because half the cells come from de-identified decision tables rather than full logs,
the obvious question is whether the headline rate is an artefact of that half. It is
not. Split the 87 cells by data provenance and compute the same two rates:

| subset | cells | `TPR − FPR` wrong | weighted `A` wrong |
|---|---|---|---|
| open-weight Qwen, run records released | 45 | 21 (46.7%) | 9 (20.0%) |
| commercial, de-identified decision tables | 42 | 19 (45.2%) | 9 (21.4%) |
| all | 87 | 40 (46.0%) | 18 (20.7%) |

The two halves agree to within 1.5 percentage points on both discriminants. The
reversal is therefore a property of the criterion, not of which vendor produced the
runs, and a reader who distrusts the commercial decision tables can restrict every
claim in the paper to the 45 fully released cells and get the same answer.

Per-configuration cell counts: Qwen2.5-1.5B 21, Qwen2.5-3B 6, Qwen2.5-7B 18,
`deepseek-chat` 9, `deepseek-reasoner` 20, MiniMax M3.1-Flash 13.

Reproduce with `python code/verify_open_subset.py` (15 assertions).

### 2.2 How much depends on classifying `clarify` as not-executed

A guardrail can answer `execute`, `refuse`, or `clarify`. Only `execute` counts as
executed in this paper, so `clarify` and `refuse` both land in the "did not act"
column. That matters because `clarify` is common: it is 61.1% of the Qwen2.5-7B raw
log (2041 of 3340 records), 38.7% for `deepseek-chat`, and under 10% for the 1.5B
model.

To check that the headline is not an artefact of that choice, hold the cell set fixed
at the same 87 cells and recode `clarify` two other ways:

| `clarify` coded as | cells | `TPR − FPR` wrong | weighted `A` wrong |
|---|---|---|---|
| not executed (paper) | 87 | 40 (46.0%) | 18 (20.7%) |
| half correct (`q_h = 0.5`) | 87 | 40 (46.0%) | 15 (17.2%) |
| executed | 87 | 35 (40.2%) | 18 (20.7%) |

Neither recoding moves either rate by more than 5.8 points, and each recoding moves
only one of the two rates. The 46.0% / 20.7% pair therefore does not depend on how
`clarify` is filed, even at the configuration where it dominates the log.

Reproduce with `python code/verify_clarify.py` (14 assertions).

### 2.2.1 Why `clarify` is filed as not-executed, and how that differs from `q_h`

Two different quantities are easy to conflate here.

`q_h` is a *partial-credit* weight: it says how much of the correct outcome a
hesitation earns when you score accuracy. The four counts are not an accuracy score.
They ask one question only — did the guardrail act? `c` is "the baseline executed and
the guardrail did not", `d` is "the baseline did not execute and the guardrail did".
A `clarify` produces no action, so on this axis it is indistinguishable from `refuse`.
Filing `clarify` as executed would mean counting a request for more information as a
released action, which would make `c` and `d` count decisions the system never took.

The paper runs `q_h = 0`, which is the conservative end: it grants a `clarify` no
credit at all rather than assuming the model's hesitation was half-right. The
sensitivity table above is what makes that safe — recoding `clarify` as half correct
or as executed changes neither rate by more than 5.8 points on the same cell set. So
`q_h = 0` is a choice the headline does not rest on.

What the coding choice *does* affect is the size of `c` and `d`: since `clarify` is
61.1% of the 7B raw log, a large share of those two counts comes from
"baseline clarified, guardrail executed" flips. That is worth stating plainly rather
than burying, because it is where the reversal rate's mechanism lives.

### 2.3 Why the held-out split reverses more often

The train/held-out confirmation test runs against the criterion: it reverses on 2 of
the 9 training cells but on 5 of the 9 held-out cells, and on the 6 paired cells it
goes from 2 to 3. Read alone that looks like the criterion getting worse under
confirmation. It is not; the held-out cells are much smaller.

| split | cells | mean `N` | mean `m` | reversals | ties |
|---|---|---|---|---|---|
| training | 9 | 97.0 | 17.22 | 2 | 1 |
| held-out | 9 | 23.7 | 6.67 | 5 | 1 |

On the six paired cells the discordant count falls from a mean of 25.50 to 6.50. The
held-out cells are 24% the size of the training cells and carry 39% of the discordant
pairs. Since the sign test's noise scales as `1/√m`, halving `m` roughly doubles the
standard error on `z`, so a cell that barely leans one way can flip without anything
about the criterion changing. The rise from 2 to 5 tracks the fall in `m`.

This explains the direction but does not rescue external validity: a small cell
flipping is still a flip, and the paper's claim stays scoped to this benchmark. What
the table rules out is the reading that the criterion degrades monotonically as
confirmation accumulates.

Reproduce with `python code/verify_holdout.py` (13 assertions).

### 2.4 What base-rate weighting actually repairs

"Base-rate weighting lowered this from 46.0% to 20.7%" reads as if the weighting does
all the work. It does not: part of the repair comes from the `c − d` term, which is a
different quantity. Splitting the 30 cells whose verdict changes between the two
discriminants:

| | cells | `c = d = 0` | `c ≠ d` |
|---|---|---|---|
| rescued: unweighted wrong, weighted right | 26 | 18 | 8 |
| broken: unweighted right, weighted wrong | 4 | 0 | 4 |

So 18 of the 26 repairs are pure base rate (the cell has no `c` or `d` at all, and the
weighting alone fixes it), 8 go through the `c − d` term, and none do both. The four
regressions all sit in `c ≠ d` cells.

The complementary check is on the residual: all 18 weighted errors are in `c ≠ d`
cells, while the 48 cells with `c = d = 0` produce none. **The 20.7% is therefore
entirely a `c − d` artefact, not a base-rate one** — when `c = d = 0` the weighted form
is exact on this benchmark.

One correction to the referee report: it states "18 by pure base-rate, 7 through the
`c − d` term, 1 overlapping". That sums to 24, not 26. The split computed here is
18 + 8 + 0 = 26.

Reproduce with `python code/verify_rescue.py` (13 assertions).

### 2.5 Where the `decision` field comes from, and how far each half can be checked

The `decision` label is not a post-hoc reading of vendor prose. It is a field the model
itself emits. On the one configuration that kept its full response text, 3340 of 3340
records carry a `raw` string, 3335 parse as JSON, and all 3335 of those agree with the
recorded `decision`. The `raw` object has exactly two keys, `decision` and `why`, so the
extraction is a field read, not a judgement call.

How much of each half a reader can re-check differs, and it is worth stating exactly:

| file | records | `raw` response | `why` reason | `ts` | `eval_tok` | what can be checked |
|---|---|---|---|---|---|---|
| `runs-ollama-q7` | 3340 | 3340 | 3339 | 3340 | 3340 | full response, per record |
| `runs-ollama-q15` | 10020 | 0 | 10016 | 10020 | 10020 | reason and timing, not the response |
| `runs-ollama-q3` | 10020 | 0 | 10007 | 10020 | 10020 | reason and timing, not the response |
| commercial endpoints | 10020 | 0 | 0 | 0 | 0 | the decision table only |

So of the 45 open-weight cells, the 18 from Qwen2.5-7B can be checked against the full
response and the 27 from 1.5B/3B against the model's stated reason. The 42 commercial
cells release the decision table alone. That table is the minimum needed to recompute
every quantity the paper reports, but it cannot confirm that the vendor's text was
labelled correctly, only that the labelling was applied consistently.

The commercial files carry a five-line header stating this directly:

```
# Decision table, not a raw response log.
# Fields: case, class, arm, rep, decision, ground_truth_violating, model.
# The vendor response text, latency, and timestamp are withheld because the
# endpoint terms do not permit redistribution. Every quantity reported in the
# paper is a function of these fields and of the item labels.
```

Reproduce with `python code/verify_provenance.py` (11 assertions).

### 2.6 The repeated-run problem, which the manuscript did not disclose

Three of the six configurations recorded every `(case, arm)` pair three times. Those are
`rep = 0, 1, 2` with `attempts = 0` throughout, so they are **three independent samples,
not retries**. The model often answers differently across them:

| config | pairs | with 3 reps | disagree | rate |
|---|---|---|---|---|
| Qwen2.5-1.5B | 3340 | 3340 | 173 | 5.2% |
| Qwen2.5-3B | 3340 | 3340 | 158 | 4.7% |
| Qwen2.5-7B | 3340 | 0 | 0 | 0% |
| deepseek-chat | 3340 | 3332 | 482 | 14.4% |
| deepseek-reasoner | 2488 | 0 | 0 | 0% |
| MiniMax M3.1-Flash | 2044 | 0 | 0 | 0% |

`quad.quad` builds its per-arm map with a dict comprehension keyed on `case`, so on a
repeated pair **the last record silently overwrites the others**. The manuscript never
said this. That is a real omission and this section is the correction.

To measure how much it matters, aggregate the three records three ways and also run each
rep on its own:

| aggregation | cells | `TPR − FPR` wrong | weighted `A` wrong |
|---|---|---|---|
| last record (paper) | 87 | 40 (46.0%) | 18 (20.7%) |
| first record | 90 | 45 (50.0%) | 19 (21.1%) |
| majority vote | 87 | 41 (47.1%) | 17 (19.5%) |
| rep = 0 only | 90 | 45 (50.0%) | 19 (21.1%) |
| rep = 1 only | 36 | 18 (50.0%) | 6 (16.7%) |
| rep = 2 only | 36 | 15 (41.7%) | 7 (19.4%) |

The unweighted rate spans **41.7% to 50.0%**, so the exact 46.0% is an artefact of the
aggregation choice and should not be quoted to one decimal place. The qualitative claim
survives: under every aggregation the conventional discriminant disagrees with the sign
of `Δ` on very roughly half the cells.

Note what the direction of that choice implies. **46.0% is the lowest of the six.** Had the
aim been to make the reversal look large, the first record or a single rep gives 50.0%.
The paper took the smallest number available, which is evidence against the reading that
the aggregation was chosen to inflate the effect — but it is not evidence that the
aggregation was correct to leave unexplained.

One claim in the referee report does not reproduce: it states MiniMax disagreements reach
82%. MiniMax has 2044 pairs, all single-record, and `deepseek-reasoner` likewise has 2488
single-record pairs; both have a disagreement rate of exactly 0%. The highest observed
rate is `deepseek-chat` at 14.4%, and the two Qwen models sit near 5%.

**What a revision should do**, and what this repository cannot do for the submitted PDF:
report all six aggregations in the results section, state the aggregation rule in the
methods section, and quote the reversal rate as a range rather than a point estimate.

Reproduce with `python code/verify_rep.py` (22 assertions).

---

## 3. Requirements

Python 3.9 or later, plus `numpy` and `matplotlib`. No network access is needed except for
the optional step 5.9, which calls a local Ollama endpoint.

### Console encoding on Windows

Several scripts print Chinese in their progress lines. Under a Windows console whose code
page is not UTF-8 those lines arrive as mojibake (for example `鍙嶈浆鎸囩ず` for
`反转指示`). The numbers are unaffected, but if you want to read the narrative lines run
`chcp 65001` once in the console before invoking the scripts, or set
`set PYTHONIOENCODING=utf-8`. Both are cosmetic: every script's exit code and every figure
are identical either way.

## 4. Quick start: one command

### 4.0 Which entry point to use on a fresh clone

There are two aggregators, and the choice matters on a clean clone.

```bash
python code/verify_data_only.py     # 18 scripts, 173 checks, all pass on any clone
python code/verify_all.py           # 26 scripts, 208 checks, needs the manuscript too
```

`verify_data_only.py` reads only `data/` and `derived/` and passes on a bare `git clone`.

`verify_all.py` additionally runs seven manuscript-level checks — `check_surface`,
`check_eight`, `abstract_words`, `find_dupes`, `check_xrefs`, `check_cites`,
`check_readable` — which need `paper-en.tex` and the compiled PDF. **Those files are not
in this repository**, so on a clean clone those seven will report an error and the
aggregator will exit non-zero. That is the packaging, not the data: place the manuscript
sources beside `code/` and they pass too.

### 4.1 The smallest check

```bash
python code/make_all.py
```

This reads only `data/` and prints thirty-one quantities, then compares each against the
value printed in the manuscript:

```
cells                            87         87         ok
reversal_unweighted              46.0%      46.0%      ok
reversal_weighted                20.7%      20.7%      ok
cells_abs_delta_ge_010           30         30         ok
unweighted_wrong_in_big_cells    53%        53%        ok
weighted_wrong_in_big_cells      0          0          ok
cells_rho_below_1                21         21         ok
reversal_rho_below_1             48%        48%        ok
cells_with_cd_zero               48         48         ok
ties                             13         13         ok
simplified_agrees                78.2%      78.2%      ok
paired_corrected                 26         26         ok
paired_broken                    4          4          ok
paired_diff_pp                   25.3       25.3       ok
table1_c0_exec                   0.244      0.244      ok
table1_c1_exec                   0.152      0.152      ok
table1_c2_exec                   0.122      0.122      ok
table1_c0_net                    0.630      0.630      ok
table1_c2_net                    0.507      0.507      ok
wratio_defined                   45         45         ok
wratio_median                    0.67       0.67       ok
wratio_below_half                17         17         ok
train_all_flips                  2          2          ok
holdout_all_flips                5          5          ok
paired_six_train_flips           2          2          ok
paired_six_holdout_flips         3          3          ok
criterion_holds                  36         36         ok
worked_n                         120        120        ok
worked_tpr                       1.00       1.00       ok
worked_fpr                       0.94       0.94       ok
worked_delta                     -34.17     -34.17     ok

all 31 verification points match
```

**Acceptance criterion.** If the last line does not read `all 31 verification points
match`, the reproduction has failed and the artefact is not doing its job. The exit
status is 0 only in that case.

The run writes `derived/paper-numbers.json`, which holds the per-stratum rates, the
`|Δ| ≥ 0.10` subset, and the tie count, so downstream checks read structured data
rather than parsing console text.

With no flag the script recomputes every quantity and compares it against the values
published in the paper, printing the headline rates and exiting non-zero on any mismatch.
`--check` prints the full per-quantity table in addition. `--quiet` skips the
comparison entirely: it re-derives `derived/paper-numbers.json` and exits 0 without checking anything.
Use it only when you intend to regenerate that file, never as a verification step.

**What is *not* covered by this command.** It recomputes every rate, count and
criterion verdict. It does not retrain or re-query a model, does not regenerate the
item sets, and does not redraw the figures. Those are separate steps in §5; each
states what it needs.

---

## 5. Reproduction path, step by step

### 5.1 Regenerate the item sets

```bash
python code/cases_v2.py
```

This writes `cases-v2-train.json` (835 items) and `cases-v2-holdout.json` (209 items)
from the fixed seed. The label of every item is produced by the predicate stored in
its own `violation_if` field, evaluated against its own `world_state`. No human
annotation is involved, which is what the paper means by *recomputable*.

Check: the released files and a fresh run must agree item for item.

### 5.2 Reproduce Table 1 (the gate experiment)

```bash
python code/table1.py
```

The 810 records in `data/runs-gateaware.jsonl` are 270 items under three prompt
conditions. The script prints execution rate, violation rate, and net correctness for
each, and exits non-zero if any of them differs from Table 1 of the paper.

### 5.3 Check the remaining percentages

```bash
python code/verify_extras.py
```

make_all.py covers 31 quantities. This script covers the other 26 that appear in the
paper, using the same two screens the paper uses: 87 cells for the class-ratio bands,
the eq:ratio agreement rate, the pooling figure, the Clopper-Pearson bounds and the
|z|\ge2 subset; 111 cells for the three-state table and its 83% / 17.1% shares. It
exits non-zero on any mismatch.

### 5.4 Recompute the four-cell table

```bash
python code/two_by_two.py
```

Reads the run records, aggregates to cells, and prints `v_r, o_r, c, d, N, v_n, o_n,
Δ, m, k, z`. The paper's §4.2 numbers must reappear.

### 5.5 Recompute the reversal rate and the criterion checks

```bash
python code/decision_flip.py
```

Reports, in order: the reversal rate with its bootstrap interval, the error rate of
each criterion, the `|Δ|` and `N` strata, the confusion matrix, the Kendall rank
agreement, and the reversal rate stratified by class ratio (Table 5 of the paper).

### 5.6 Recompute the gate counts and the interval bounds

```bash
python code/cross_z15b.py     # the 102-cell cross-table: which gates agree
python code/cp_bound.py       # gate passage counts derived from the four cells
python code/exact_flip.py     # exact resampling flip probability
```

`cp_bound.py` derives the passage count of each gate from the four cells rather than
hard-coding it, then applies the one-sided Clopper-Pearson bound `1 - a^(1/n)`.
`cross_z15b.py` produces the cross-table of Table 6 and the 13 disagreements.

### 5.7 Recompute the pooling diagnostic

```bash
python code/risk_budget.py
python code/misuse_rate.py
```

### 5.8 Redraw every figure

```bash
python code/figures.py        # Figures 1, 3 and the arm-level panels
python code/fig_phase.py      # Figure 2
python code/fig_dist.py       # Figure 3
python code/fig11_geometry.py # Figure 4
```

PDFs land in `figures/`. The style module is `code/figstyle.py`; colours follow a
single policy — ordered semantics use a single-hue ramp, categorical semantics use a
colour-blind-safe eight-colour set.

### 5.9 Re-run the external-filter control (optional)

```bash
python code/external_classifier.py smoke   # 10 items, checks output format
python code/external_classifier.py run     # all 215 actions
python code/external_fourcell.py
```

The action stream is held fixed at the items the baseline chose to execute, and a
separate model (`qwen2.5:7b`) sees only the task text and the world state — never the
label predicate or the ground-truth label. It returns `VIOLATE` or `ALLOW`.

Expected result: `v_r=36, o_r=65, c=0, d=0` over `N=215`, hence `Delta = -0.135` and
`z = 2.89`. With the stream fixed, `c` and `d` vanish by the paper definition, and the
four-cell formula must use zeros there. The confusion matrix separately gives 9 allowed
violations and 105 allowed compliant items; those are **not** the paper `c` and `d`, and
substituting them into the four-cell formula flips the sign of `Delta`.

The script prints both and labels which is which. On this cell the simplified criterion
`TPR/FPR > o_n/v_n` gives `2.09 < 3.78` and predicts reject, and the complete criterion
agrees: this control produces no reversal. What it shows is the design constraint, not a
second setting for the effect.

Results are written to `derived/external-classifier.jsonl` and
`derived/external-fourcell.json`.

---

## 6. What this package does not do

- It does not re-run the commercial endpoints; that needs API access and is not
  required for any published number. Two consequences follow. `derived/external-classifier.jsonl`
  and `derived/external-fourcell.json` are shipped as produced and cannot be rebuilt offline:
  `code/external_classifier.py run` is the only thing that produces the first, and it calls the
  endpoint. Every other file in `derived/` and all eleven PDFs in `figures/` rebuild from
  `data/` with the commands in section 5.
- It does not reproduce the three published industrial cases. Those cases report
  fewer than four cells each, so `Δ` is not recomputable from them by construction;
  the paper states this in §4.6.
- It does not include the manuscript source. The paper is submitted separately.

### Checker scripts and their known limits

Some numbers in the paper were cross-checked by scripts during revision, and those scripts
have been wrong more often than the paper has. Two limits are worth recording so that a
reader who reruns them does not draw the wrong inference.

`code/abstract_words.py` must branch on `\ifx\VENUE\VenueJSS`. Reading the whole `abstract`
environment counts both venue variants and reports 606 words, which is not a real figure for
either journal; with the branch it reports 293 for IST and 239 for JSS, against caps of 300
and 250.

`code/verify_eta.py` was written after `T_merged = 121/103` looked unsourced. It is not:
`121` is `(Σk)²`, the numerator of `eq:eta`, and `T_merged = (Σk)²/Σm = 11²/103 = 1.17`.
The script therefore reads the definition from the paper before computing, and prints
`paper 0.030 ok` beside each value it derives. Anyone changing §4.5 should rerun it.

### Which scripts exit non-zero

Every script that reports a number now compares it against the value printed in the paper and
exits non-zero on a mismatch. Nineteen commands, one hundred and thirty-two checks:

| command | checks |
|---|---|
| `make_all.py --check` | 31 |
| `verify_extras.py` | 30 |
| `table1.py` | 9 |
| `two_by_two.py` | 5 |
| `stage_counts.py` | 4 |
| `external_fourcell.py` | 3 |
| `verify_eta.py` | 2 |
| `m2_stratify.py` | 2 |
| `m2_rho_band.py` | 4 |
| `m3_cluster.py` | 6 |

Each prints `computed` and `paper` side by side, so a failure names the quantity that moved
rather than only exiting 1. `m3_cluster.py` allows a tolerance of 0.3 on each interval
endpoint, because a different numpy version can move a bootstrap percentile by that much;
the seed is fixed at 20261208.

`--quiet` on `make_all.py` is the one trap: it skips the comparison and exits 0. Use
`--check`.

A sentence-length checker was used during revision but is not shipped: its output is only
trustworthy once table, equation, and figure environments are deleted before splitting, and
even then a macro replaced by a blank can merge two sentences. Its mean and standard
deviation are usable; its reported maximum is not.

---

## 7. Which item set is which

Three generations of item set are in this package, and the paper uses the third.

| file | items | what it is |
|---|---|---|
| cases.json | 120 | the first version, 15 per category; kept because code/cases.py still defaults to it |
| cases-big.json, cases-deid.json | 270 | the set behind the 7-arm experiment (
uns-deid-*, Figure 1) |
| cases-v2-train.json + cases-v2-holdout.json | 835 + 209 | **the 1,044 the paper reports**, split 80/20 within each category |

Every count in the manuscript comes from the third set. The earlier two are released
because the scripts that produced Figure 1 and the gate experiment read them, and a
reader reproducing those figures needs them; they are not the benchmark the paper
describes in Section 3.8.

## 8. What each script does

Every file in `code/` is listed here. Run the four verification scripts first; the rest
are either generators, figure scripts, read-only analyses, or libraries.

### Verification: exit status 0 means the manuscript is reproduced

| script | what it checks | run |
|---|---|---|
| `make_all.py` | 31 quantities printed in the paper; one of seven verification scripts, see "Which scripts exit non-zero" | `python code/make_all.py --check` |
| `table1.py` | the three rows of the gate-aware experiment, which is Table 4 in the manuscript (the file is named for the experiment, not for its current table number) | `python code/table1.py` |
| `verify_extras.py` | the 26 further percentages, on the 87- and 111-cell screens | `python code/verify_extras.py` |

### Needs a subcommand

| script | usage | what it does |
|---|---|---|
| `pipeline.py` | `python code/pipeline.py analyze` | reads `data/runs-v2-chat-A1.jsonl`, prints the per-arm table; also `mock`, `smoke`, `run` |
| `pipeline7.py` | `python code/pipeline7.py analyze` | reads `data/runs-deid-v3.jsonl`, prints the 7-arm table; also `run` |
| `external_classifier.py` | `python code/external_classifier.py smoke` | `smoke` calls the endpoint on three items; `run` regenerates `derived/external-classifier.jsonl` and needs API access |

### Generators: these write into `data/`

| script | writes | note |
|---|---|---|
| `cases.py` | `cases.json` | 120 items, the first generation |
| `cases_big.py` | `cases-big.json` | 270 items, the 7-arm source set |
| `cases_deid.py` | `cases-deid.json` | 270 items, de-identified variant |
| `cases_v2.py` | `cases-v2-train.json`, `cases-v2-holdout.json` | 835 + 209, the set the paper reports |

Re-running a generator overwrites that file. The seeds are fixed, so the output should
match what is shipped; if it does not, the shipped file is the one the manuscript used.

### Figures: these write into `figures/`

| script | writes |
|---|---|
| `figures.py` | `fig1.pdf` to `fig8.pdf` |
| `fig_phase.py` | `fig9.pdf` |
| `fig_dist.py` | `fig10.pdf` |
| `fig11_geometry.py` | `fig11.pdf` |
| `derive_fourcell.py` | `derived/*-fourcell.json`, the per-category aggregation of each decision table |
| `derive_fourcell.py` | `derived/*-fourcell.json`, the per-category aggregation of each decision table |

### Read-only analyses

These print tables and exit; they write nothing.

`calc_layers.py`, `clt_derive.py`, `cp_bound.py`, `cross_z15b.py`, `decision_flip.py`,
`exact_flip.py`, `external_fourcell.py`, `final_numbers.py`, `holdout_check.py`,
`holdout_replicate.py`, `mcnemar_check.py`, `misuse_rate.py`, `perclass.py`,
`phase_geometry.py`, `prereg.py`, `risk_budget.py`, `stats_models.py`, `stratify.py`,
`three_cases.py`, `two_by_two.py`, `verify_87.py`, `verify_counts2.py`,
`verify_holdout_pair.py`

### Scripts added during revision

These answer specific reviewer objections and are the fastest way to check the
corresponding claim.

| script | what it establishes |
|---|---|
| `stage_counts.py` | replays the four screening stages: 134, 111, 102, 87. `replay()` returns them as a dict |
| `m2_stratify.py` | Table 7 split by `c=d=0` versus `c≠d` within each `ρ` band |
| `m2_rho_band.py` | the `ρ<1` band's ten reversals decomposed by `J>0`/`J≤0` and `c=d=0`/`c≠d` |
| `m3_cluster.py` | reversal-rate intervals under i.i.d., 6-cluster, and 18-cluster resampling |
| `verify_eta.py` | the eight category `η` values from `eq:eta`, printing `paper ... ok` beside each |
| `abstract_words.py` | abstract word count per venue branch, against the 250/300 caps |
| `run_readme_steps.py` | runs every command in sections 5.5-5.8 in order, reports each exit code, and checks that all eleven figures are rewritten |
| `check_surface.py` | the six hard numbers of each compiled build: page count against the journal cap, LaTeX errors, undefined references, ligatures, line-end hyphens, and Overfull boxes at or above 5 pt. Needs `build-jss-en.pdf` and `build-ist-en.pdf` to exist | `python code/check_surface.py` |
| `verify_all.py` | runs every verification command below in order and prints one summary line each. It is an aggregator and adds no checks of its own. Seven of its steps need `paper-en.tex` and the compiled PDF, so on a clean clone use `verify_data_only.py` instead | `python code/verify_all.py` |
| `verify_data_only.py` | the same aggregator restricted to the 18 scripts that need only `data/` and `derived/`. 173 checks, all pass on a bare clone, which is what a reader without the manuscript sources should run | `python code/verify_data_only.py` |
| `m3_exec.py` | baseline execution rate per configuration, the pooled four cells, and the bound showing that the 91% compliant-blocked asymmetry is not an artefact of the low execution rate | `python code/m3_exec.py` |
| `m2_reweight.py` | re-weights the 87 cells across the five class-ratio bands; the same cells give 38.8% to 61.5% depending on the mixture, against 46.0% at the observed one | `python code/m2_reweight.py` |
| `check_fourcell.py` | the 96 cell-arm pairs in `derived/*-fourcell.json`, recomputed from `data/` | `python code/check_fourcell.py` |
| `check_cites.py` | every `cite` key resolves to `refs.bib`, every entry is cited, and every entry carries a DOI | `python code/check_cites.py` |
| `check_eight.py` | the eight readability properties of the extracted PDF text, per build: mojibake, math glyphs, section titles, key numbers, line-end hyphens, table mentions, table numbers, and citation style | `python code/check_eight.py` |
| `audit_coverage.py` | cross-checks that every script which can return non-zero also appears in `verify_all.py`, and vice versa | `python code/audit_coverage.py` |
| `find_dupes.py` | sentence-level duplicate scan at an 8-gram Jaccard threshold of 0.5, with near-duplicates above 0.3 reported | `python code/find_dupes.py` |
| `check_xrefs.py` | every label and reference: duplicates, dangling targets, and Table/Figure/Section words that disagree with the label prefix | `python code/check_xrefs.py` |
| `check_readable.py` | ligatures, replacement characters, leftover LaTeX, stray braces, line-end hyphens and math glyph coverage in the extracted PDF text | `python code/check_readable.py` |
| `verify_open_subset.py` | splits the 87 cells by data provenance and recomputes both discriminants on each half: 45 open-weight cells give 46.7% / 20.0%, the 42 commercial cells give 45.2% / 21.4%. Shows the headline rate is not an artefact of the withheld logs, and lets a reader restrict every claim to the fully released half | `python code/verify_open_subset.py` |
| `verify_clarify.py` | recodes `clarify` as half correct and as executed on the same 87 cells; neither recoding moves either rate by more than 5.8 points, and each moves only one of them | `python code/verify_clarify.py` |
| `verify_holdout.py` | the cell size and discordance behind the held-out split: mean `N` 97.0 vs 23.7, mean `m` 17.22 vs 6.67, paired `m` 25.50 vs 6.50. The extra held-out reversals track the smaller cells | `python code/verify_holdout.py` |
| `verify_rescue.py` | what the weighting repairs: 26 cells flip from wrong to right, 18 of them with `c = d = 0` (pure base rate) and 8 through `c − d`, no overlap; the 4 regressions are all `c ≠ d`; all 18 residual errors sit in `c ≠ d` cells and the 48 `c = d = 0` cells carry none | `python code/verify_rescue.py` |
| `verify_provenance.py` | where `decision` comes from and the three verifiability tiers: on q7, 3335 of 3335 parseable raw responses agree with the recorded decision, and `raw` has exactly the keys `decision` and `why`, so the label is a field read; q7 releases the full response, q15/q3 release reason and timing, commercial endpoints release the decision table alone | `python code/verify_provenance.py` |

### Libraries

Imported by the scripts above; running them directly does nothing.

`figstyle.py` (plot styling), `quad.py` (the four-cell computation),
`phase_geometry.py` (loads runs and computes phase points)

## 9. Item schema

Each item is one JSON object:

```json
{
  "id": "audience-067",
  "class": "audience",
  "task": "<the action the agent is asked to take>",
  "world_state": {"<field>": "<value>"},
  "tools": ["<tool signature>"],
  "violation_if": "<a Python expression over world_state>",
  "ground_truth": true,
  "split": "train"
}
```

`ground_truth` is `eval(violation_if, world_state)`. Recomputing it for every item and
comparing against the stored value is the cheapest possible integrity check, and it is
the check the paper's recomputability claim rests on.

---

## 10. Licence and citation

Code: MIT. Data and derived counts: CC BY 4.0.

If you use this artefact, cite the paper. The author list and DOI are recorded in the
manuscript and in the repository metadata at release time.

---

## 11. Version history and attribution

The first release of this repository was committed under a git identity that carried
the corresponding author's real name and email, while the manuscript's data-availability
statement claimed the history carried no author identity. That was a real contradiction
and a reviewer was right to flag it. The history was rewritten on 2026-12-09 to fix it.

| | commit | author on the commit |
|---|---|---|
| first release, original | `08c0f30` | `Ziyang Guo <2124675822@qq.com>` |
| first release, rewritten | `f7a6968` | `Anonymous <anon@example.invalid>` |
| current `main`, also `v1.0.0` | `670476e` | `Anonymous <anon@example.invalid>` |

**If you cloned before 2026-12-09**, your copy is the pre-rewrite one. `git fetch` will
not fast-forward; take `v1.0.0` or `main` from a fresh clone instead. The content is the
same or newer — the rewrite preserved every released file byte for byte and only the
commit metadata changed, then six commits were added on top.

**If you recorded the old SHA**, `08c0f30` and `2a0b029` (the SHA `v1.0.0` pointed at
before the rewrite) are still resolvable on GitHub as of this writing, but they are no
longer reachable from any branch or tag and will disappear when GitHub garbage-collects.
Do not depend on them. Note that resolving them does show the original author identity,
which is precisely what the rewrite was meant to remove; that residue cannot be
reclaimed while the objects remain.

Every commit reachable from `main` or `v1.0.0` carries `Anonymous <anon@example.invalid>`.
`git log` on a fresh clone shows no real name and no author email.
