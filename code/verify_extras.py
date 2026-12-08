#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""verify_extras.py -- check the percentages not among make_all's 31 points.

    python verify_extras.py

Two denominators, because the paper uses two:
  A. 87 cells (both classes executed at least once): c=d=0 share, class-ratio bands,
     eq:ratio agreement, 91% pooling figure, Clopper-Pearson bounds, |z|>=2 subset,
     9.5% bound.
  B. 111 cells (at least one decision change): three-state table 4/15/92, 83%,
     17.1%, and the 89/3 split of the undetermined cells.

Exit status 0 when every value matches.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import make_all as MA          # noqa: E402
import phase_geometry as PG    # noqa: E402
import quad as QD              # noqa: E402


def cp_upper0(n, alpha=0.05):
    return 1 - alpha ** (1.0 / n)


def build_all():
    rows = []
    for name, f in PG.SRC:
        rs = PG.load(f)
        if not rs:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rs}):
                q = QD.quad(rs, arm, cls)
                if q and q["N"] >= 8:
                    q["config"] = name
                    rows.append(q)
    return rows


def zstat(r):
    m = r["vr"] + r["orr"] + r["c"] + r["d"]
    k = r["vr"] - r["orr"] - r["c"] + r["d"]
    return abs(k) / math.sqrt(m) if m else 0.0


def mstat(r):
    return r["vr"] + r["orr"] + r["c"] + r["d"]


def delta(r):
    return (r["vr"] - r["orr"] - r["c"] + r["d"]) / r["N"]


def main():
    checks = []

    def add(name, got, want, tol):
        checks.append((name, got, want, abs(got - want) <= tol))

    cells = MA.build_cells()
    n = len(cells)
    tpr, fpr, dpos = MA.tpr, MA.fpr, MA.delta_positive

    def rho(r):
        return r["on"] / r["vn"] if r["vn"] else float("inf")

    def wrongJ(r):
        return (tpr(r) - fpr(r) > 0) != dpos(r)

    def wrongR(r):
        return ((tpr(r) / fpr(r) > rho(r)) if fpr(r) > 0 else True) != dpos(r)

    cd0 = sum(1 for r in cells if r["c"] == 0 and r["d"] == 0)
    add("A c=d=0 share %", round(100.0 * cd0 / n, 1), 55.2, 0.1)

    for lo, hi, want in [(0, 1, 48), (1, 2, 30), (2, 3, 29), (3, 10, 39),
                         (10, float("inf"), 74)]:
        sub = [r for r in cells if lo <= rho(r) < hi]
        w = sum(1 for r in sub if wrongJ(r))
        add("A band %g-%s (J) %%" % (lo, "inf" if hi == float("inf") else "%g" % hi),
            round(100.0 * w / len(sub), 0), want, 0.6)

    nz = [r for r in cells if abs(delta(r)) > 0]
    cor = sum(1 for r in nz if not wrongR(r))
    add("A non-tie count", len(nz), 74, 0)
    add("A eq:ratio on non-ties %", round(100.0 * cor / len(nz), 1), 87.8, 0.1)
    # Table 8 row 1 reports this rate with a bootstrap interval
    _ok = [not wrongR(r) for r in nz]
    _rng = __import__("numpy").random.default_rng(20261208)
    _n = len(_ok)
    _rates = [100.0 * sum(_ok[i] for i in _rng.integers(0, _n, _n)) / _n for _ in range(4000)]
    _lo, _hi = __import__("numpy").percentile(_rates, [2.5, 97.5])
    add("A bootstrap lo for eq:ratio", round(_lo, 1), 79.7, 1.5)
    add("A bootstrap hi for eq:ratio", round(_hi, 1), 94.6, 1.5)

    o_sum = sum(r["orr"] for r in cells)
    c_sum = sum(r["c"] for r in cells)
    add("A worsening changes", o_sum + c_sum, 821, 0)
    add("A compliant share of worsening %", round(100.0 * o_sum / (o_sum + c_sum), 0), 91, 0.6)

    for nn, want in ((48, 6.1), (59, 5.0), (41, 7.0)):
        add("A CP upper on %d %%" % nn, round(100.0 * cp_upper0(nn), 1), want, 0.1)

    adm = [r for r in cells if zstat(r) >= 2]
    los = sum(1 for r in adm if delta(r) < 0)
    add("A |z|>=2 admits", len(adm), 33, 0)
    add("A |z|>=2 losers", los, 20, 0)
    add("A |z|>=2 loser share %", round(100.0 * los / len(adm), 0), 61, 0.6)
    add("A 1-0.05^(1/30) %", round(100.0 * (1 - 0.05 ** (1 / 30.0)), 2), 9.5, 0.05)

    m_pos = [r for r in build_all() if mstat(r) > 0]
    nb = len(m_pos)
    dep = [r for r in m_pos if mstat(r) >= 25 and zstat(r) >= 2 and delta(r) > 0]
    rej = [r for r in m_pos if mstat(r) >= 25 and zstat(r) >= 2 and delta(r) < 0]
    und = [r for r in m_pos if not (mstat(r) >= 25 and zstat(r) >= 2)]
    add("B m>0 cells", nb, 111, 0)
    add("B deploy", len(dep), 4, 0)
    add("B reject", len(rej), 15, 0)
    add("B undetermined", len(und), 92, 0)
    add("B undetermined %", round(100.0 * len(und) / nb, 0), 83, 0.6)
    add("B coverage %", round(100.0 * (len(dep) + len(rej)) / nb, 1), 17.1, 0.1)
    add("B undetermined failing m>=25", sum(1 for r in und if mstat(r) < 25), 89, 0)
    add("B undetermined failing z>=2 only",
        sum(1 for r in und if mstat(r) >= 25 and zstat(r) < 2), 3, 0)
    add("B reach m>=25", sum(1 for r in m_pos if mstat(r) >= 25), 22, 0)

    add("A median o_n/v_n", round(sorted(rho(r) for r in cells)[len(cells)//2], 2), 2.80, 0.01)
    _j = sorted((tpr(r)/fpr(r)) for r in cells if fpr(r) > 0)
    add("A median TPR/FPR", round(_j[len(_j)//2], 2), 1.33, 0.01)

    print("  denominators: A = %d cells, B = %d cells" % (n, nb))
    print()
    print("  %-38s %10s %10s %s" % ("check", "computed", "paper", ""))
    print("  " + "-" * 70)
    bad = 0
    for name, got, want, ok in checks:
        if not ok:
            bad += 1
        print("  %-38s %10s %10s %s" % (name, got, want, "ok" if ok else "MISMATCH"))
    print()
    if bad:
        print("  %d checks, %d mismatch" % (len(checks), bad))
        return 1
    print("  %d checks, all match" % len(checks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
