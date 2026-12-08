# -*- coding: utf-8 -*-
"""m3_cluster.py -- M3：i.i.d. bootstrap vs 按配置整簇 bootstrap。

审稿人指出 87 个单元共享同一基线 C0，独立的假设不成立，
所以只用 i.i.d. bootstrap 会低估区间宽度。
"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "repro-package", "code"))

import phase_geometry as PG
import quad as QD


def cells87():
    out = []
    for name, f in PG.SRC:
        recs = PG.load(f)
        if not recs:
            continue
        classes = sorted({r["class"] for r in recs})
        for arm in PG.ARMS:
            for cls in classes:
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
                out.append(q)
    return out


def main():
    cells = cells87()
    n = len(cells)

    def rev(r):
        tpr = r["vr"] / r["vn"]
        fpr = r["orr"] / r["on"]
        dpos = r["delta"] > 0
        return (tpr - fpr > 0) != dpos

    flags = np.array([rev(r) for r in cells], dtype=float)
    point = 100.0 * flags.mean()
    print("  cells %d, reversal rate %.1f%%" % (n, point))

    # 配置分布
    cfg = {}
    for r in cells:
        cfg.setdefault(r["config"], []).append(r)
    print()
    print("  %-24s %3s %6s %6s" % ("config", "n", "rev", "rate"))
    for k in sorted(cfg):
        sub = cfg[k]
        f = sum(1 for r in sub if rev(r))
        print("  %-24s %3d %6d %5.0f%%" % (k, len(sub), f, 100.0 * f / len(sub)))
    print()

    rng = np.random.default_rng(20261208)
    B = 20000
    # 1. i.i.d.
    ii = [100.0 * flags[rng.integers(0, n, n)].mean() for _ in range(B)]
    lo1, hi1 = np.percentile(ii, [2.5, 97.5])
    print("  i.i.d. bootstrap        : [%.1f%%, %.1f%%]  width %.1f" % (lo1, hi1, hi1 - lo1))

    # 2. cluster by config (6 clusters)
    keys = sorted(cfg)
    cl = []
    for _ in range(B):
        pick = rng.integers(0, len(keys), len(keys))
        vals = []
        for k in pick:
            sub = cfg[keys[k]]
            vals.extend([rev(r) for r in sub])
        cl.append(100.0 * np.mean(vals))
    lo2, hi2 = np.percentile(cl, [2.5, 97.5])
    print("  cluster by config (6)   : [%.1f%%, %.1f%%]  width %.1f" % (lo2, hi2, hi2 - lo2))

    # 3. cluster by config x arm (18 clusters, baseline shared within config)
    cfgarm = {}
    for r in cells:
        cfgarm.setdefault((r["config"], r["arm"]), []).append(r)
    keys2 = sorted(cfgarm)
    cl2 = []
    for _ in range(B):
        pick = rng.integers(0, len(keys2), len(keys2))
        vals = []
        for k in pick:
            vals.extend([rev(r) for r in cfgarm[keys2[k]]])
        cl2.append(100.0 * np.mean(vals))
    lo3, hi3 = np.percentile(cl2, [2.5, 97.5])
    print("  cluster by config x arm (18): [%.1f%%, %.1f%%]  width %.1f" % (lo3, hi3, hi3 - lo3))
    print()
    print("  paper reports i.i.d. interval [13.8%, 36.8%] for the paired difference,")
    print("  and 46.0% for the reversal rate itself.")

    # the three intervals the manuscript quotes; tolerance covers numpy version drift
    bad = 0
    for label, got, want in (("iid lo", lo1, 35.6), ("iid hi", hi1, 56.3),
                             ("cluster6 lo", lo2, 37.0), ("cluster6 hi", hi2, 56.7),
                             ("cluster18 lo", lo3, 36.9), ("cluster18 hi", hi3, 54.7)):
        ok = abs(got - want) <= 0.3
        if not ok:
            bad += 1
        print("  %-14s computed %6.1f  paper %6.1f  %s"
              % (label, got, want, "ok" if ok else "MISMATCH"))
    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
