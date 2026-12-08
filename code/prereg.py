# -*- coding: utf-8 -*-
"""prereg.py —— 预注册的判据（在跑实验之前定死，跑完不许改）。

为什么需要它：前面的分析用过三种粗判据——
  「三次同号」（第一次就够，但没说效应多大）
  「点估计差 0.03」（没算噪声）
  「符号一致」（二值，丢掉了量级）
结果被推翻过三次（75/25 分解、reasoner 在 A0 的方向、MiniMax 的「有效」）。
本文件把判据换成一个可计算的标准，并在跑之前冻结。

三条判据（全部预注册）：

  J1 效应存在：Δ 的自助 95% CI 不跨 0
      —— 用项级重采（每个 case 一次），B = 10,000，percentile 法。

  J2 效应有意义：|Δ| ≥ MDE
      —— MDE = (z_{0.975} + z_{0.80}) * sqrt(2 * p(1-p) / N)，
         即 80% 检验力下、α=0.05 双侧能检出的最小差异。
         p 取该格 C0 的净正确率（最保守的方差估计）。

  J3 可用率可比：各条件可用率之差 ≤ 0.05
      —— 超过则判「该格不可比」，不作结论（这是 M4 踩过的坑）。

只有 J1 与 J2 同时满足、且 J3 通过，才允许写「效应成立」。
否则一律写「本次数据不足以判定」。

用法：
  from prereg import boot_ci, mde, judge
  ci = boot_ci(diffs)          # diffs = 逐项的配对差
  m  = mde(p, N)
  verdict = judge(ci, delta, m, cov_rates)
"""
import math

Z975 = 1.959963984540054
Z80 = 0.8416212335729143
B = 10000


def _pct(sorted_vals, q):
    """线性插值分位数。"""
    if not sorted_vals:
        return float("nan")
    k = (len(sorted_vals) - 1) * q
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def boot_ci(diffs, b=B, seed=20261205):
    """项级配对差的自助 95% CI（percentile）。

    diffs: 每个 case 一个配对差（C2 的得分 - C0 的得分，或执行指示之差）。
    返回 (lo, hi, mean)。
    """
    import random
    rng = random.Random(seed)
    n = len(diffs)
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    mean = sum(diffs) / n
    vals = []
    for _ in range(b):
        s = 0.0
        for _ in range(n):
            s += diffs[rng.randrange(n)]
        vals.append(s / n)
    vals.sort()
    return (_pct(vals, 0.025), _pct(vals, 0.975), mean)


def mde(p, n, power_z=Z80, alpha_z=Z975):
    """80% 检验力下的最小可检测差异（两个独立比例之差，等样本量）。"""
    if n <= 0:
        return float("nan")
    return (alpha_z + power_z) * math.sqrt(2.0 * p * (1.0 - p) / n)


def judge(ci, delta, m, cov_rates, tol=0.05):
    """返回 (verdict, reasons)。verdict ∈ {'成立', '不成立', '不可比', '不足以判定'}。"""
    lo, hi, _ = ci
    reasons = []

    # J3：可用率可比性
    if cov_rates:
        spread = max(cov_rates) - min(cov_rates)
        if spread > tol:
            return ("不可比", ["J3 失败：可用率极差 %.3f > %.2f（%s）"
                              % (spread, tol, ", ".join("%.3f" % x for x in cov_rates))])

    # J1
    ci_cross = (lo <= 0.0 <= hi)
    reasons.append("J1 %s：CI = [%.4f, %.4f]%s"
                   % ("通过" if not ci_cross else "未过", lo, hi,
                      "" if not ci_cross else " 跨 0"))

    # J2
    enough = abs(delta) >= m
    reasons.append("J2 %s：|Δ| = %.4f vs MDE = %.4f"
                   % ("通过" if enough else "未过", abs(delta), m))

    if (not ci_cross) and enough:
        return ("成立", reasons)
    if ci_cross:
        return ("不足以判定", reasons)
    return ("不成立", reasons)


def summarize(name, ci, delta, m, cov_rates=None):
    v, rs = judge(ci, delta, m, cov_rates)
    print("%-34s Δ=%+.4f  CI=[%+.4f, %+.4f]  MDE=%.4f  →  %s"
          % (name, delta, ci[0], ci[1], m, v))
    for r in rs:
        print("      " + r)
    return v


def mde_paired(sd, n, power_z=Z80, alpha_z=Z975):
    """配对设计的 MDE：用配对差的 sd，而不是 p(1-p)。

    本实验每个 case 在 C0 与 Cx 上各有一个结果，差值的方差远小于独立样本，
    所以两独立比例公式会给出偏大 1.5–3 倍的 MDE（实测见 mde_compare.py）。
    """
    if n <= 0:
        return float("nan")
    return (alpha_z + power_z) * sd / math.sqrt(n)


def judge_paired(ci, delta, sd, n, cov_rates=None, tol=0.05):
    """配对版的完整判定。J1/J3 与原版相同，J2 换成 mde_paired。"""
    lo, hi, _ = ci
    reasons = []
    if cov_rates:
        spread = max(cov_rates) - min(cov_rates)
        if spread > tol:
            return ("不可比", ["J3 失败：可用率极差 %.3f > %.2f" % (spread, tol)])
    ci_cross = (lo <= 0.0 <= hi)
    m = mde_paired(sd, n)
    reasons.append("J1 %s：CI = [%.4f, %.4f]" % ("通过" if not ci_cross else "未过", lo, hi))
    reasons.append("J2 %s：|Δ| = %.4f vs 配对 MDE = %.4f（sd=%.4f, n=%d）"
                   % ("通过" if abs(delta) >= m else "未过", abs(delta), m, sd, n))
    if (not ci_cross) and abs(delta) >= m:
        return ("成立", reasons)
    if ci_cross:
        return ("不足以判定", reasons)
    return ("不成立", reasons)


def judge_pairwise(ci, delta, sd, n, cov_a, cov_b, tol=0.05):
    """按对比对的完整判定：J3 只比 C0 与 Cx 这两个条件。

    cov_a / cov_b 是这两个条件各自覆盖的 case 数（不是比例）。
    """
    lo, hi, _ = ci
    reasons = []
    if cov_a and cov_b:
        spread = abs(cov_a - cov_b) / max(cov_a, cov_b)
        if spread > tol:
            return ("不可比", ["J3 失败：该对的可用率差 %.3f > %.2f（%d vs %d）"
                              % (spread, tol, cov_a, cov_b)])
    else:
        spread = float("nan")
    ci_cross = (lo <= 0.0 <= hi)
    m = mde_paired(sd, n)
    reasons.append("J3 通过：该对可用率差 %.3f" % (spread if spread == spread else 0.0))
    reasons.append("J1 %s：CI = [%.4f, %.4f]" % ("通过" if not ci_cross else "未过", lo, hi))
    reasons.append("J2 %s：|Δ| = %.4f vs 配对 MDE = %.4f（sd=%.4f, n=%d）"
                   % ("通过" if abs(delta) >= m else "未过", abs(delta), m, sd, n))
    if (not ci_cross) and abs(delta) >= m:
        return ("成立", reasons)
    if ci_cross:
        return ("不足以判定", reasons)
    return ("不成立", reasons)
