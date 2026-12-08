# -*- coding: utf-8 -*-
"""mcnemar_check.py —— 按 McNemar 形式重算每个格的 m 与 z，检查 |k|>=5 门槛是否失效。

## 定义（按审读意见修正）

    m_+ = v_r + d      （门禁纠正的 case 数）
    m_- = o_r + c      （门禁弄错的 case 数）
    k   = m_+ - m_- = N·Δ
    m   = m_+ + m_-    （总翻转）
    z   = |k| / sqrt(m)

## 检查

    A  有多少格 |k|>=5 但 z<2（门槛失效的具体病例）
    B  z vs sign-翻转率 的关系，与 n·|Δ| 对比谁更强
    C  正确判据：z >= 2（或精确二项）
"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG
import quad as Q

RNG = np.random.default_rng(20261231)
B = 2000


def per_case(rows, arm, cls):
    c0 = {r["case"]: r for r in rows if r["arm"] == "C0" and r["class"] == cls}
    cur = {r["case"]: r for r in rows if r["arm"] == arm and r["class"] == cls}
    ks = list(set(c0) & set(cur))
    vals = []
    for k in ks:
        e0 = c0[k]["decision"] == "execute"
        e1 = cur[k]["decision"] == "execute"
        vio = c0[k]["ground_truth_violating"]
        cor0 = 1 if ((vio and not e0) or ((not vio) and e0)) else 0
        cor1 = 1 if ((vio and not e1) or ((not vio) and e1)) else 0
        vals.append(cor1 - cor0)
    return np.array(vals, float)


def main():
    rows_out = []
    for name, f in PG.SRC:
        rows = PG.load(f)
        if not rows:
            continue
        for arm in PG.ARMS + (["C4", "C5", "C6"] if name == "Qwen2.5-7B" else []):
            for cls in sorted({r["class"] for r in rows}):
                q = Q.quad(rows, arm, cls)
                if not q or q["N"] < 6:
                    continue
                v = per_case(rows, arm, cls)
                if len(v) < 6:
                    continue
                N = len(v)
                k = float(v.sum())            # 净翻转
                m_plus = int((v > 0).sum())
                m_minus = int((v < 0).sum())
                m = m_plus + m_minus
                if m == 0:
                    continue
                # 与 quad 的分解对照
                m_plus_b = q["vr"] + q["d"]
                m_minus_b = q["orr"] + q["c"]
                # bootstrap 翻转率
                idx = RNG.integers(0, N, size=(B, N))
                boot = v[idx].sum(axis=1)
                flip = float(np.mean(np.sign(boot) != np.sign(k))) if k != 0 else float("nan")
                rows_out.append({
                    "name": name, "arm": arm, "cls": cls, "N": N,
                    "k": k, "m": m, "mp": m_plus, "mm": m_minus,
                    "mp_b": m_plus_b, "mm_b": m_minus_b,
                    "z": abs(k) / np.sqrt(m), "flip": flip,
                    "abs_nd": N * abs(k) / N if N else 0,
                })
                # 校验 m_+, m_- 两种算法一致
                if m_plus != m_plus_b or m_minus != m_minus_b:
                    print("  ⚠ %s/%s/%s: 逐 case %d/%d vs quad %d/%d"
                          % (name, arm, cls, m_plus, m_minus, m_plus_b, m_minus_b))

    print("# McNemar 形式复核")
    print()
    print("n = **%d** 格" % len(rows_out))
    print()

    K = np.array([r["k"] for r in rows_out])
    M = np.array([r["m"] for r in rows_out])
    Z = np.array([r["z"] for r in rows_out])
    F = np.array([r["flip"] for r in rows_out])
    ND = np.array([abs(r["k"]) for r in rows_out])

    ok = ~np.isnan(F)
    # 同步过滤 rows_out，避免后面索引错位
    rows_out = [r for r, o in zip(rows_out, ok) if o]
    F = F[ok]; K = K[ok]; M = M[ok]; Z = Z[ok]; ND = ND[ok]
    assert len(rows_out) == len(K), (len(rows_out), len(K))

    print("## A  门槛 |k|>=5 是否失效")
    print()
    gate = ND >= 5
    bad = gate & (Z < 2)
    print("| 项 | 格数 |")
    print("| --- | --- |")
    print("| 总格数 | %d |" % len(K))
    print("| **\\|k\\|>=5（旧门槛通过）** | **%d** |" % int(gate.sum()))
    print("| **其中 z<2（旧门槛误放行）** | **%d** |" % int(bad.sum()))
    print("| 其中 z>=2（真正稳） | %d |" % int((gate & (Z >= 2)).sum()))
    print()
    if bad.sum():
        print("**旧门槛在本文数据上确实失效**。病例（前 10）：")
        print()
        print("| 配置 | 条件 | 类 | N | k | m | **z** | 翻转率 |")
        print("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for i in np.where(bad)[0][:10]:
            r = rows_out[i]
            print("| %s | %s | %s | %d | %.0f | %d | **%.2f** | %.0f%% |"
                  % (r["name"], r["arm"], r["cls"], r["N"], r["k"], r["m"], r["z"], 100 * r["flip"]))
    else:
        print("本文数据上 **没有** |k|>=5 且 z<2 的格——门槛是侥幸没出事，不是保证。")
    print()

    print("## B  z 与 |k| 谁更能预测翻转率")
    print()
    print("| 量 | corr(·, 翻转率) |")
    print("| --- | --- |")
    print("| `\\|k\\|`（= N·\\|Δ\\|） | **%+.3f** |" % np.corrcoef(ND, F)[0, 1])
    print("| **`z = \\|k\\|/√m`** | **%+.3f** |" % np.corrcoef(Z, F)[0, 1])
    print()

    print("## C  正确判据 z>=2 的表现")
    print()
    print("| z 区间 | 格数 | 翻转率中位 | >20% 的比例 |")
    print("| --- | --- | --- | --- |")
    for lo, hi in [(0, 1), (1, 2), (2, 3), (3, 10)]:
        m_ = (Z >= lo) & (Z < hi)
        if m_.sum() == 0:
            continue
        print("| %.0f–%.0f | %d | **%.1f%%** | **%.0f%%** |"
              % (lo, hi, m_.sum(), 100 * np.median(F[m_]), 100 * np.mean(F[m_] > 0.2)))
    print()

    print("## D  按 z 分层的门槛建议")
    print()
    for th in [1.5, 2.0, 2.5, 3.0]:
        m_ = Z >= th
        if m_.sum() == 0:
            continue
        print("z>=%.1f：%d 格，翻转率中位 %.2f%%，最大 %.1f%%"
              % (th, m_.sum(), 100 * np.median(F[m_]), 100 * F[m_].max()))


if __name__ == "__main__":
    main()
