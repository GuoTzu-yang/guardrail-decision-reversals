# -*- coding: utf-8 -*-
"""clt_derive.py —— ① 用 CLT 从类级推出配置级的可解比例。

## 结构

四动作式 Δ = (v_r − o_r − c + d)/N 是**线性**的，所以：

    配置级 Δ = Σ_i (N_i/N) · Δ_i        （类级 Δ_i 的加权平均）

因此：
    类级可解比例 = P(Δ_i > 0)
    配置级可解比例 = P(Σ w_i Δ_i > 0)

若 Δ_i 近似独立同分布，均值 μ<0、标准差 σ：
    类级   ≈ Φ(μ/σ)                       （Φ 是标准正态 CDF）
    配置级 ≈ Φ(μ / (σ·√(Σw_i²)))         ← 分母多一个 √Σw²

**于是「配置级 << 类级」是 CLT 的必然结果，不是巧合。**

## 检验

1. 用实测的 μ、σ、w_i 算两个预测概率
2. 与实测（类级 30/68、配置级 1/17）比较
3. 检查独立性假设（类内相关 → 有效样本数）
"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG
import quad as Q


def norm_cdf(z):
    from math import erf, sqrt
    return 0.5 * (1 + erf(z / sqrt(2)))


def main():
    print("# ① CLT 推导：类级可解 → 配置级可解")
    print()

    # ---- 收集类级 Δ_i ----
    print("## 一、类级 Δ_i 的分布（按配置分组）")
    print()
    print("| 配置 | 类数 | μ（均值） | σ（标准差） | P(Δ_i>0) 实测 | Φ(μ/σ) 预测 |")
    print("| --- | --- | --- | --- | --- | --- |")
    by_cfg = {}
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS:
            vals = []
            for cls in sorted({r["class"] for r in rows}):
                q = Q.quad(rows, arm, cls)
                if q and q["N"] >= 8:
                    vals.append(q["delta"])
            if len(vals) >= 3:
                by_cfg.setdefault(name, []).extend(vals)

    for nm, vals in by_cfg.items():
        v = np.array(vals)
        mu, sd = v.mean(), v.std(ddof=1)
        p_emp = float(np.mean(v > 0))
        p_pred = norm_cdf(mu / sd) if sd > 0 else float("nan")
        print("| %s | %d | %+.4f | %.4f | **%.3f** | **%.3f** |"
              % (nm, len(v), mu, sd, p_emp, p_pred))
    print()

    # ---- 全体 ----
    allv = np.concatenate([np.array(v) for v in by_cfg.values()]) if by_cfg else np.array([])
    if len(allv) == 0:
        return
    mu, sd = allv.mean(), allv.std(ddof=1)
    print("**全体类级**：n=%d，μ=%+.4f，σ=%.4f" % (len(allv), mu, sd))
    print()
    print("| 项 | 值 |")
    print("| --- | --- |")
    print("| 类级可解 实测 | **%d/%d = %.3f** |" % ((allv > 0).sum(), len(allv), np.mean(allv > 0)))
    print("| 类级可解 Φ(μ/σ) 预测 | **%.3f** |" % norm_cdf(mu / sd))
    print()

    # ---- 配置级预测 ----
    print("## 二、配置级预测")
    print()
    print("配置级 Δ = Σ w_i Δ_i，其中 w_i = N_i / ΣN。")
    print()
    print("| 配置 | √(Σw²) | Φ(μ/σ√Σw²) 预测 | 实测（配置级） |")
    print("| --- | --- | --- | --- |")
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        if name not in by_cfg:
            continue
        v = np.array(by_cfg[name])
        mu_c, sd_c = v.mean(), v.std(ddof=1)
        # 用该配置的类级 N_i 作权重（clt 用 quad 重算一次）
        ws = []
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rows}):
                q = Q.quad(rows, arm, cls)
                if q and q["N"] >= 8:
                    ws.append(q["N"])
        if not ws:
            continue
        w = np.array(ws, float)
        w = w / w.sum()
        sw = float(np.sqrt(np.sum(w ** 2)))
        pred = norm_cdf(mu_c / (sd_c * sw)) if sd_c > 0 and sw > 0 else float("nan")
        # 实测配置级
        emp = []
        for arm in PG.ARMS:
            q = Q.quad(rows, arm)
            if q:
                emp.append(q["delta"])
        emp_s = "、".join("%+.3f" % x for x in emp)
        print("| %s | %.4f | **%.4f** | %s |" % (name, sw, pred, emp_s))
    print()

    # ---- 独立性检查 ----
    print("## 三、独立性检查（CLT 的前提）")
    print()
    print("类级 Δ_i 不独立：同一类的格共享任务结构。用「类内相关」估计有效样本数：")
    print()
    print("| 类 | 格数 | 均值 | 标准差 |")
    print("| --- | --- | --- | --- |")
    by_cls = {}
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rows}):
                q = Q.quad(rows, arm, cls)
                if q and q["N"] >= 8:
                    by_cls.setdefault(cls, []).append(q["delta"])
    for cls in sorted(by_cls):
        v = np.array(by_cls[cls])
        print("| %s | %d | %+.4f | %.4f |" % (cls, len(v), v.mean(), v.std(ddof=1) if len(v) > 1 else 0))
    print()

    # 组内方差 vs 组间方差
    grand = allv.mean()
    ssb = sum(len(v) * (np.mean(v) - grand) ** 2 for v in by_cls.values())
    sst = np.sum((allv - grand) ** 2)
    print("**类间方差占总方差：%.1f%%**" % (100 * ssb / sst if sst > 0 else 0))
    print()
    if ssb / sst > 0.3:
        print("→ 类内高度相关，**有效样本数远小于 134**，CLT 的 √n 收缩被削弱。")
        print("  这意味着配置级预测**会偏乐观**（预测的概率偏大）。")
    else:
        print("→ 类内相关不强，CLT 近似可用。")


if __name__ == "__main__":
    main()
