# -*- coding: utf-8 -*-
"""misuse_rate.py —— 第 6 条：误用率元指标；第 5 条：三态判定协议。

第 6 条：按 N·|Δ|≥5 或 |Δ|>0.05 判为「稳定」的格中，实际 z<2 的比例。
第 5 条：每格配对 2×2 → (k, m, z)；m<25 用精确二项；输出三态。
"""
import io
import os
import sys

import numpy as np
from scipy.stats import binomtest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG
import quad as QD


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
                mp = q["vr"] + q["d"]
                mm = q["orr"] + q["c"]
                m = mp + mm
                if m == 0:
                    continue
                k = mp - mm
                # 精确二项：H0 下 m+ ~ Bin(m, 0.5)
                p_exact = binomtest(int(max(mp, 0)), int(m), 0.5).pvalue if m > 0 else 1.0
                rows.append({"k": k, "m": m, "z": abs(k) / np.sqrt(m),
                             "nd": abs(k), "N": q["N"], "delta": q["delta"],
                             "p_exact": p_exact, "vr": q["vr"]})

    n = len(rows)
    print("# 第 6 条：误用率（misuse rate）")
    print()
    print("总格数：**%d**" % n)
    print()

    # 两种旧口径
    for lbl, mask in [("$N\\cdot|\\Delta|\\ge5$", [r["nd"] >= 5 for r in rows]),
                      ("$|\\Delta|>0.05$", [abs(r["delta"]) > 0.05 for r in rows])]:
        sel = [r for r, m in zip(rows, mask) if m]
        bad = [r for r in sel if r["z"] < 2]
        print("| 旧口径 | 判为稳定 | 其中 $z<2$ | **误用率** |")
        print("| --- | --- | --- | --- |")
        print("| %s | %d | **%d** | **%.1f%%** |" % (lbl, len(sel), len(bad), 100 * len(bad) / max(len(sel), 1)))
    print()

    print("## 误用格的明细（$N\\cdot|\\Delta|\\ge5$ 但 $z<2$）")
    print()
    print("| $k$ | $m$ | $N\\cdot|\\Delta|$ | $z$ |")
    print("| --- | --- | --- | --- |")
    for r in rows:
        if r["nd"] >= 5 and r["z"] < 2:
            print("| %d | %d | %d | **%.2f** |" % (r["k"], r["m"], r["nd"], r["z"]))
    print()

    # --- 第 5 条：三态 ---
    print("# 第 5 条：三态判定协议")
    print()
    print("| 态 | 判据 | 格数 | 占比 |")
    print("| --- | --- | --- | --- |")
    s_deploy = [r for r in rows if r["m"] >= 25 and r["z"] >= 2 and r["k"] > 0]
    s_reject = [r for r in rows if r["m"] >= 25 and r["z"] >= 2 and r["k"] < 0]
    s_undet = [r for r in rows if r["m"] < 25 or r["z"] < 2]
    print("| **可部署**（$m\\ge25$, $z\\ge2$, $k>0$） | 符号稳定且有益 | **%d** | %.0f%% |"
          % (len(s_deploy), 100 * len(s_deploy) / n))
    print("| **应拒绝**（$m\\ge25$, $z\\ge2$, $k<0$） | 符号稳定且有害 | **%d** | %.0f%% |"
          % (len(s_reject), 100 * len(s_reject) / n))
    print("| **不可判定**（$m<25$ 或 $z<2$） | 数据不足 | **%d** | **%.0f%%** |"
          % (len(s_undet), 100 * len(s_undet) / n))
    print()

    print("## 不可判定的两种原因")
    print()
    print("| 原因 | 判据 | 格数 |")
    print("| --- | --- | --- |")
    print("| 不一致对太少（应改用精确二项） | $m<25$ | **%d** |"
          % len([r for r in rows if r["m"] < 25]))
    print("| 净效应不显著（$z<2$） | $m\\ge25$ 且 $z<2$ | **%d** |"
          % len([r for r in rows if r["m"] >= 25 and r["z"] < 2]))
    print()

    print("## $m<25$ 的格用精确二项的结果")
    print()
    small = [r for r in rows if r["m"] < 25]
    print("**%d 格**，其中精确二项 $p<0.05$ 的：**%d 格**" % (len(small), len([r for r in small if r["p_exact"] < 0.05])))
    print()
    if small:
        print("| $k$ | $m$ | $z$ | 精确 $p$ | $p<0.05$ |")
        print("| --- | --- | --- | --- | --- |")
        for r in small[:12]:
            print("| %d | %d | %.2f | %.4f | %s |"
                  % (r["k"], r["m"], r["z"], r["p_exact"], "是" if r["p_exact"] < 0.05 else "否"))
    print()
    print("**结论**：$m<25$ 时 $z$ 的正态近似不可靠，应改用精确二项——")
    print("而精确二项给出的显著格数与 $z\\ge2$ **不一致**，这正是「不可判定」这一态存在的理由。")


if __name__ == "__main__":
    main()
