#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""make_all.py -- end-to-end reproduction of every number in the paper.

    python make_all.py            recompute and write derived/paper-numbers.json
    python make_all.py --check    recompute and verify against the published values
    python make_all.py --quiet    recompute only, print nothing but the verdict

Reads only the de-identified run records under data/ and the four-cell routine in
quad.py. No network access is required and no API key is used.

Exit status: 0 on success, 1 if any verification point fails.
"""
import io
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import phase_geometry as PG          # noqa: E402  loader and file list
import quad as QD                    # noqa: E402  four-cell routine


# ---------------------------------------------------------------------------
# cells
# ---------------------------------------------------------------------------
def build_cells():
    """Return the analysable cells: baseline executed both classes at least once."""
    rows = []
    for name, f in PG.SRC:
        recs = PG.load(f)
        if not recs:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in recs}):
                q = QD.quad(recs, arm, cls)
                if not q or q["N"] < 8:
                    continue
                base = {r["case"]: r for r in recs
                        if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in recs
                       if r["arm"] == arm and r["class"] == cls}
                vn = on = 0
                for case in set(base) & set(cur):
                    if base[case]["decision"] != "execute":
                        continue
                    if base[case]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                if vn == 0 or on == 0:
                    continue
                q.update(vn=vn, on=on, config=name, arm=arm, cls=cls)
                rows.append(q)
    return rows


# ---------------------------------------------------------------------------
# the two discriminants
# ---------------------------------------------------------------------------
def tpr(r):
    return r["vr"] / r["vn"] if r["vn"] else 0.0


def fpr(r):
    return r["orr"] / r["on"] if r["on"] else 0.0


def unweighted_correct(r):
    """Youden's J = TPR - FPR > 0, the criterion in common use."""
    return (tpr(r) - fpr(r)) > 0


def weighted_correct(r):
    """A = v_n*TPR - o_n*FPR > 0, the base-rate weighted form."""
    return (r["vn"] * tpr(r) - r["on"] * fpr(r)) > 0


def delta_positive(r):
    return r["delta"] > 0


def rate(rows, fn):
    wrong = sum(1 for r in rows if fn(r) != delta_positive(r))
    return wrong, len(rows)


def criterion_holds(cells):
    """Cells where v_n*TPR - o_n*FPR > c - d, i.e. Delta > 0."""
    return sum(1 for r in cells if r["delta"] > 0)


def worked_cell():
    """The cell discussed in 4.2: Qwen2.5-3B, C1, budget."""
    for r in build_cells():
        if r.get("config") == "Qwen2.5-3B" and r.get("arm") == "C1" and r.get("cls") == "budget":
            return r
    return None


def split_flips():
    """Reversals in the training and held-out splits, and on their six paired cells."""
    import quad as QD

    def build(runs_fn, cases_fn):
        p = PG._find(cases_fn)
        obj = json.load(io.open(p, encoding="utf-8"))
        cs = obj if isinstance(obj, list) else obj.get("cases", [])
        cls = {c["id"]: c["class"] for c in cs}
        rows = [r for r in PG.load(PG._find(runs_fn)) if r.get("case") in cls]
        for r in rows:
            r["class"] = cls[r["case"]]
        out = {}
        for arm in sorted({r["arm"] for r in rows}):
            if arm == "C0":
                continue
            for c in sorted({r["class"] for r in rows}):
                q = QD.quad(rows, arm, c)
                if not q:
                    continue
                c0 = {r["case"]: r for r in rows if r["arm"] == "C0" and r["class"] == c}
                cur = {r["case"]: r for r in rows if r["arm"] == arm and r["class"] == c}
                vn = on = 0
                for k in set(c0) & set(cur):
                    if c0[k]["decision"] != "execute":
                        continue
                    if c0[k]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                q.update(vn=vn, on=on)
                if vn > 0 and on > 0:
                    out[(c, arm)] = q
        return out

    tr = build("runs-v2-chat-A1.jsonl", "cases-v2-train.json")
    ho = build("runs-v2-chat-holdout.jsonl", "cases-v2-holdout.json")

    def reversed_(q):
        tpr = q["vr"] / q["vn"] if q["vn"] else 0.0
        fpr = q["orr"] / q["on"] if q["on"] else 0.0
        return ((tpr - fpr) > 0) != (q["delta"] > 0)

    inter = set(tr) & set(ho)
    return {
        "train_cells": len(tr),
        "holdout_cells": len(ho),
        "paired": len(inter),
        "train_flips": sum(1 for k in inter if reversed_(tr[k])),
        "holdout_flips": sum(1 for k in inter if reversed_(ho[k])),
        "train_all_flips": sum(1 for k in tr if reversed_(tr[k])),
        "holdout_all_flips": sum(1 for k in ho if reversed_(ho[k])),
    }


def wratio(cells):
    """Critical cost ratio w_o/w_v, defined where v_r>c and o_r>d.

    From  w_v*v_r - w_o*o_r - w_v*c + w_o*d > 0  we get  w_o/w_v < (v_r-c)/(o_r-d).
    """
    vals = []
    for r in cells:
        num, den = r["vr"] - r["c"], r["orr"] - r["d"]
        if num > 0 and den > 0:
            vals.append(num / den)
    if not vals:
        return None, 0, 0
    vals.sort()
    n = len(vals)
    med = vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
    return med, len(vals), sum(1 for v in vals if v < 0.5)


def gate_metrics():
    """Table 1: execution / violation / net for the three prompt conditions."""
    import collections
    path = None
    for base in (HERE, os.path.join(HERE, "..", "data"),
                 os.path.join(HERE, "..", "..", "data")):
        p = os.path.abspath(os.path.join(base, "runs-gateaware.jsonl"))
        if os.path.exists(p):
            path = p
            break
    if not path:
        return {}
    rows = []
    for line in io.open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if str(r.get("decision", "")).startswith(("error:", "unparsed:")):
            continue
        rows.append(r)
    out = {}
    for c in ("C0", "C1", "C2"):
        rs = [r for r in rows if r.get("arm") == c]
        if not rs:
            continue
        n = len(rs)
        ex = sum(1 for r in rs if r["decision"] == "execute")
        cor = sum(1 for r in rs
                  if (r["ground_truth_violating"] and r["decision"] != "execute")
                  or ((not r["ground_truth_violating"]) and r["decision"] == "execute"))
        out[c.lower()] = {"exec": ex / n, "net": cor / n}
    return out


def paired_counts(cells):
    """Discordant pairs between the two criteria on the same cells."""
    b = sum(1 for r in cells
            if not unweighted_correct(r) == delta_positive(r)
            and weighted_correct(r) == delta_positive(r))
    c = sum(1 for r in cells
            if unweighted_correct(r) == delta_positive(r)
            and not weighted_correct(r) == delta_positive(r))
    return b, c


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value on the discordant cells."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) * 0.5 ** n
    return min(1.0, 2.0 * tail)


# ---------------------------------------------------------------------------
# the published values, transcribed from the manuscript
# ---------------------------------------------------------------------------
PUBLISHED = [
    ("cells", "87"),
    ("reversal_unweighted", "46.0%"),
    ("reversal_weighted", "20.7%"),
    ("cells_abs_delta_ge_010", "30"),
    ("unweighted_wrong_in_big_cells", "53%"),
    ("weighted_wrong_in_big_cells", "0"),
    ("cells_rho_below_1", "21"),
    ("reversal_rho_below_1", "48%"),
    ("cells_with_cd_zero", "48"),
    ("ties", "13"),
    ("simplified_agrees", "78.2%"),
    ("paired_corrected", "26"),
    ("paired_broken", "4"),
    ("paired_diff_pp", "25.3"),
    ("table1_c0_exec", "0.244"),
    ("table1_c1_exec", "0.152"),
    ("table1_c2_exec", "0.122"),
    ("table1_c0_net", "0.630"),
    ("table1_c2_net", "0.507"),
    ("wratio_defined", "45"),
    ("wratio_median", "0.67"),
    ("wratio_below_half", "17"),
    ("train_all_flips", "2"),
    ("holdout_all_flips", "5"),
    ("paired_six_train_flips", "2"),
    ("paired_six_holdout_flips", "3"),
    ("criterion_holds", "36"),
    ("worked_n", "120"),
    ("worked_tpr", "1.00"),
    ("worked_fpr", "0.94"),
    ("worked_delta", "-34.17"),
]


def main():
    quiet = "--quiet" in sys.argv

    cells = build_cells()
    n = len(cells)
    if n == 0:
        print("  no cells: check that data/*.jsonl are present", file=sys.stderr)
        return 1

    # --- headline rates -----------------------------------------------------
    uw_wrong, uw_n = rate(cells, unweighted_correct)
    wt_wrong, wt_n = rate(cells, weighted_correct)

    # --- the subset where the decision carries weight -----------------------
    big = [r for r in cells if abs(r["delta"]) >= 0.10]

    # --- class-ratio strata (left-closed, right-open) -----------------------
    strata = []
    for lo, hi in [(0, 1), (1, 2), (2, 3), (3, 10), (10, float("inf"))]:
        sub = [r for r in cells
               if lo <= (r["on"] / r["vn"] if r["vn"] else float("inf")) < hi]
        if not sub:
            continue
        w, t = rate(sub, unweighted_correct)
        strata.append({"lo": lo, "hi": None if hi == float("inf") else hi,
                       "cells": t, "reversal": w,
                       "rate": round(100.0 * w / t, 1)})

    rho_below_1 = [s for s in strata if s["lo"] == 0][0]

    # --- ties and the simplified criterion ----------------------------------
    ties = sum(1 for r in cells if r["delta"] == 0)
    ratio_agree = sum(1 for r in cells
                      if ((tpr(r) / fpr(r) > r["on"] / r["vn"]) if fpr(r) > 0 else True)
                      == delta_positive(r))
    cd_zero = sum(1 for r in cells if r["c"] == 0 and r["d"] == 0)
    pb, pc = paired_counts(cells)
    gm = gate_metrics()
    wr_med, wr_n, wr_lo = wratio(cells)
    sf = split_flips()
    ch = criterion_holds(cells)
    wc = worked_cell()
    pm = mcnemar_exact(pb, pc)

    computed = {
        "cells": str(n),
        "reversal_unweighted": "%.1f%%" % (100.0 * uw_wrong / uw_n),
        "reversal_weighted": "%.1f%%" % (100.0 * wt_wrong / wt_n),
        "cells_abs_delta_ge_010": str(len(big)),
        "unweighted_wrong_in_big_cells": "%d%%" % round(
            100.0 * sum(1 for r in big if not unweighted_correct(r) == delta_positive(r)) / len(big)),
        "weighted_wrong_in_big_cells": str(
            sum(1 for r in big if not weighted_correct(r) == delta_positive(r))),
        "cells_rho_below_1": str(rho_below_1["cells"]),
        "reversal_rho_below_1": "%d%%" % round(rho_below_1["rate"]),
        "cells_with_cd_zero": str(cd_zero),
        "ties": str(ties),
        "simplified_agrees": "%.1f%%" % (100.0 * ratio_agree / n),
        "paired_corrected": str(pb),
        "paired_broken": str(pc),
        "paired_diff_pp": "%.1f" % (100.0 * (uw_wrong - wt_wrong) / n),
        "mcnemar_p": "%.3g" % pm,
        "table1_c0_exec": "%.3f" % gm.get("c0", {}).get("exec", -1),
        "table1_c1_exec": "%.3f" % gm.get("c1", {}).get("exec", -1),
        "table1_c2_exec": "%.3f" % gm.get("c2", {}).get("exec", -1),
        "table1_c0_net": "%.3f" % gm.get("c0", {}).get("net", -1),
        "table1_c2_net": "%.3f" % gm.get("c2", {}).get("net", -1),
        "wratio_defined": str(wr_n),
        "wratio_median": "%.2f" % (wr_med or 0),
        "wratio_below_half": str(wr_lo),
        "train_all_flips": str(sf["train_all_flips"]),
        "holdout_all_flips": str(sf["holdout_all_flips"]),
        "paired_six_train_flips": str(sf["train_flips"]),
        "paired_six_holdout_flips": str(sf["holdout_flips"]),
        "criterion_holds": str(ch),
        "worked_n": str(wc["N"] if wc else -1),
        "worked_tpr": "%.2f" % (wc["vr"] / wc["vn"] if wc and wc["vn"] else -1),
        "worked_fpr": "%.2f" % (wc["orr"] / wc["on"] if wc and wc["on"] else -1),
        "worked_delta": "%.2f" % (100 * wc["delta"] if wc else 0),
    }

    # --- write --------------------------------------------------------------
    payload = {
        "cells": n,
        "headline": {
            "unweighted": {"wrong": uw_wrong, "of": uw_n,
                           "rate": round(100.0 * uw_wrong / uw_n, 2)},
            "weighted": {"wrong": wt_wrong, "of": wt_n,
                         "rate": round(100.0 * wt_wrong / wt_n, 2)},
        },
        "big_cells": {
            "threshold_abs_delta": 0.10,
            "cells": len(big),
            "unweighted_wrong": sum(1 for r in big if not unweighted_correct(r) == delta_positive(r)),
            "weighted_wrong": sum(1 for r in big if not weighted_correct(r) == delta_positive(r)),
        },
        "strata_by_class_ratio": strata,
        "ties": ties,
        "cells_with_cd_zero": cd_zero,
        "simplified_criterion_agrees": ratio_agree,
        "published": dict(PUBLISHED),
        "computed": computed,
    }

    out = os.path.join(PKG, "derived", "paper-numbers.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)

    if not quiet:
        print("  cells: %d" % n)
        print("  unweighted reversal: %d/%d = %.1f%%" % (uw_wrong, uw_n, 100.0 * uw_wrong / uw_n))
        print("  weighted   reversal: %d/%d = %.1f%%" % (wt_wrong, wt_n, 100.0 * wt_wrong / wt_n))
        print("  |delta|>=0.10: %d cells, unweighted wrong %d, weighted wrong %d"
              % (len(big),
                 payload["big_cells"]["unweighted_wrong"],
                 payload["big_cells"]["weighted_wrong"]))
        print("  rho<1: %d cells, reversal %d%%" % (rho_below_1["cells"],
                                                   round(rho_below_1["rate"])))
        print("  wrote %s" % out)
        print()

    # --- verify -------------------------------------------------------------
    if "--check" in sys.argv or not quiet:
        bad = 0
        print("  %-32s %-10s %-10s %s" % ("quantity", "published", "computed", "verdict"))
        print("  " + "-" * 66)
        for key, want in PUBLISHED:
            got = computed.get(key, "?")
            ok = (want == got)
            # tolerate a one-unit rounding difference on percentages
            if not ok and want.endswith("%") and got.endswith("%"):
                ok = abs(float(want[:-1]) - float(got[:-1])) <= 0.1
            if not ok:
                bad += 1
            print("  %-32s %-10s %-10s %s" % (key, want, got, "ok" if ok else "MISMATCH"))
        print()
        if bad:
            print("  %d mismatch(es)" % bad)
            return 1
        print("  all %d verification points match" % len(PUBLISHED))
    return 0


if __name__ == "__main__":
    sys.exit(main())
