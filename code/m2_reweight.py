# -*- coding: utf-8 -*-
"""m2_reweight.py -- M2 敏感性：ρ 分带的相对权重变化时，总体反转率怎么变。

数据来自 Table 7（tab:h1），5 个 ρ 带的反转率与格数：
    0-1   21 格  48%
    1-2   10 格  30%
    2-3   14 格  29%
    3-10  23 格  39%
    >10   19 格  74%
    All   87 格  46%

问的是：如果同一批 cell 的分带配比换成别的形状，加权平均会是多少。
这是重加权，不是重采样。

断言（与论文数字对齐）：
  观测加权 46.0% · 各带均衡 44.0% · 合规为主 61.5% · 违规为主 42.6% · 类别均衡 38.8%
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

BANDS = [
    ("0-1", 21, 0.48),
    ("1-2", 10, 0.30),
    ("2-3", 14, 0.29),
    ("3-10", 23, 0.39),
    (">10", 19, 0.74),
]

SCENARIOS = [
    ("observed (this benchmark)", [21, 10, 14, 23, 19], 46.0, 0.6),
    ("equal across bands", [1, 1, 1, 1, 1], 44.0, 0.2),
    ("compliance-dominated (3:1 per step)", [1, 3, 9, 27, 81], 61.5, 0.2),
    ("violation-dominated (reverse)", [81, 27, 9, 3, 1], 42.6, 0.2),
    ("classes near balance", [40, 40, 5, 2, 1], 38.8, 0.2),
]


def rate(weights):
    tot = sum(weights)
    return 100.0 * sum(w * b[2] for w, b in zip(weights, BANDS)) / tot


def main():
    bad = 0
    print("  == band rates from Table 7 ==")
    for name, n, p in BANDS:
        print("    rho %-5s %3d cells  %.0f%%" % (name, n, 100 * p))
    print()

    print("  %-40s %8s %8s %s" % ("scenario", "computed", "paper", "verdict"))
    print("  " + "-" * 68)
    for name, w, want, tol in SCENARIOS:
        got = rate(w)
        ok = abs(got - want) <= tol
        if not ok:
            bad += 1
        print("  %-40s %7.1f%% %7.1f%% %s" % (name, got, want, "ok" if ok else "MISMATCH"))
    print()

    lo = min(b[2] for b in BANDS)
    hi = max(b[2] for b in BANDS)
    print("  bounds: calmest band %.0f%%, worst band %.0f%%" % (100 * lo, 100 * hi))
    print()

    if bad:
        print("  %d MISMATCH" % bad)
        return 1
    print("  reweighting sensitivity: %d scenarios, all match" % len(SCENARIOS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
