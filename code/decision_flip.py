# -*- coding: utf-8 -*-
"""decision_flip.py —— 路径 A：决策反转研究。

对每格算三样：
  未加权 J = TPR − FPR        （等价 Youden's J，领域常用）
  加权   A = v_n·TPR − o_n·FPR （本文主张）
  真值   sign(Δ)

然后报：
  1 决策反转率：sign(J) ≠ sign(Δ) 的格比例
  2 决策错误率 + bootstrap 95% CI
  3 按 |Δ| 与 N 分层
  4 混淆矩阵
  5 Kendall τ（两种判据的排序一致性）
  6 Cohen's h（效应量）
  7 反转率是否随 o_n/v_n 单调上升（H1）
"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG
import quad as QD

RNG = np.random.default_rng(20261231)


def main():
    rows = []
    for name, f in PG.SRC:
        rs = PG.load(f)
        if not rs:
            continue
        arms = PG.ARMS + (["C4", "C5", "C6"] if name == "Qwen2.5-7B" else [])
        for arm in arms:
            for cls in sorted({r["class"] for r in rs}):
                q = QD.quad(rs, arm, cls)
                if not q or q["N"] < 8:
                    continue
                c0 = {r["case"]: r for r in rs if r["arm"] == "C0" and r["class"] == cls}
                cur = {r["case"]: r for r in rs if r["arm"] == arm and r["class"] == cls}
                vn = on = 0
                for k in set(c0) & set(cur):
                    if c0[k]["decision"] != "execute":
                        continue
                    if c0[k]["ground_truth_violating"]:
                        vn += 1
                    else:
                        on += 1
                if vn == 0 or on == 0:
                    continue
                TPR = q["vr"] / vn
                FPR = q["orr"] / on
                J = TPR - FPR                 # 未加权
                A = q["vr"] - q["orr"]        # 加权（整数形式）
                rows.append({"name": name, "arm": arm, "cls": cls,
                             "J": J, "A": A, "delta": q["delta"],
                             "ratio": on / vn, "N": q["N"],
                             "unw": J > 0, "wei": A > 0, "act": q["delta"] > 0})

    n = len(rows)
    print("# 路径 A：决策反转研究")
    print()
    print("格数：**%d**" % n)
    print()

    # 1 决策反转率
    flip = [r for r in rows if r["unw"] != r["act"]]
    agree = [r for r in rows if r["unw"] == r["act"]]
    print("## 1  未加权判别力的决策反转率")
    print()
    print("| 项 | 格数 | 占比 |")
    print("| --- | --- | --- |")
    print("| **决策反转**（$\\mathrm{sign}J\\ne\\mathrm{sign}\\Delta$） | **%d** | **%.1f%%** |"
          % (len(flip), 100 * len(flip) / n))
    print("| 决策一致 | %d | %.1f%% |" % (len(agree), 100 * len(agree) / n))
    print()

    # 2 两种判据的错误率
    print("## 2  两种判据的决策错误率")
    print()
    print("| 判据 | 错误格数 | 错误率 | bootstrap 95% CI |")
    print("| --- | --- | --- | --- |")
    for lbl, key in [("未加权 $J=\\mathrm{TPR}-\\mathrm{FPR}$", "unw"),
                     ("**加权 $A=v_n\\mathrm{TPR}-o_n\\mathrm{FPR}$**", "wei")]:
        err = np.array([r[key] != r["act"] for r in rows], float)
        boot = np.array([err[RNG.integers(0, n, size=n)].mean() for _ in range(2000)])
        lo, hi = np.percentile(boot, [2.5, 97.5])
        print("| %s | %d | **%.1f%%** | $[%.1f\\%%, %.1f\\%%]$ |"
              % (lbl, int(err.sum()), 100 * err.mean(), 100 * lo, 100 * hi))
    print()

    # 3 分层
    print("## 3  按 $|\\Delta|$ 分层")
    print()
    print("| $|\\Delta|$ 区间 | 格数 | 未加权错误率 | 加权错误率 |")
    print("| --- | --- | --- | --- |")
    for lo, hi in [(0, 0.02), (0.02, 0.05), (0.05, 0.10), (0.10, 1.0)]:
        g = [r for r in rows if lo <= abs(r["delta"]) < hi]
        if not g:
            continue
        eu = np.mean([r["unw"] != r["act"] for r in g])
        ew = np.mean([r["wei"] != r["act"] for r in g])
        print("| %.2f–%.2f | %d | **%.0f%%** | %.0f%% |" % (lo, hi, len(g), 100 * eu, 100 * ew))
    print()

    print("## 4  按 $N$ 分层")
    print()
    print("| $N$ 区间 | 格数 | 未加权错误率 | 加权错误率 |")
    print("| --- | --- | --- | --- |")
    for lo, hi in [(8, 20), (20, 50), (50, 120), (120, 10 ** 6)]:
        g = [r for r in rows if lo <= r["N"] < hi]
        if not g:
            continue
        eu = np.mean([r["unw"] != r["act"] for r in g])
        ew = np.mean([r["wei"] != r["act"] for r in g])
        print("| %d–%s | %d | **%.0f%%** | %.0f%% |"
              % (lo, "∞" if hi > 10 ** 5 else hi, len(g), 100 * eu, 100 * ew))
    print()

    # 5 混淆矩阵
    print("## 5  混淆矩阵（未加权判据）")
    print()
    print("| | $\\Delta>0$ | $\\Delta<0$ | 合计 |")
    print("| --- | --- | --- | --- |")
    pp = sum(1 for r in rows if r["unw"] and r["act"])
    pn = sum(1 for r in rows if r["unw"] and not r["act"])
    np_ = sum(1 for r in rows if not r["unw"] and r["act"])
    nn = sum(1 for r in rows if not r["unw"] and not r["act"])
    print("| 判据「部署」 | **%d** | **%d** | %d |" % (pp, pn, pp + pn))
    print("| 判据「不部署」 | **%d** | **%d** | %d |" % (np_, nn, np_ + nn))
    print("| 合计 | %d | %d | %d |" % (pp + np_, pn + nn, n))
    print()

    # 6 Kendall τ
    print("## 6  排序一致性（Kendall $\\tau$）")
    print()
    from scipy.stats import kendalltau
    J = np.array([r["J"] for r in rows])
    A = np.array([r["A"] for r in rows])
    D = np.array([r["delta"] for r in rows])
    print("| 对 | $\\tau$ | $p$ |")
    print("| --- | --- | --- |")
    for lbl, x in [("$J$ vs $\\Delta$", J), ("$A$ vs $\\Delta$", A)]:
        t, p = kendalltau(x, D)
        print("| %s | **%+.3f** | %.2e |" % (lbl, t, p))
    print()

    # 7 H1：反转率随 o_n/v_n 上升
    print("## 7  H1：反转率是否随 $o_n/v_n$ 单调上升")
    print()
    print("| $o_n/v_n$ 区间 | 格数 | 反转率 |")
    print("| --- | --- | --- |")
    for lo, hi in [(0, 1), (1, 2), (2, 3), (3, 10), (10, 10 ** 6)]:
        g = [r for r in rows if lo <= r["ratio"] < hi]
        if not g:
            continue
        f = np.mean([r["unw"] != r["act"] for r in g])
        print("| %.0f–%s | %d | **%.0f%%** |"
              % (lo, "∞" if hi > 10 ** 5 else hi, len(g), 100 * f))
    rr = np.array([r["ratio"] for r in rows])
    fl = np.array([r["unw"] != r["act"] for r in rows], float)
    print()
    print("corr($o_n/v_n$, 反转指示) = **%+.3f**" % np.corrcoef(rr, fl)[0, 1])


if __name__ == "__main__":
    main()
