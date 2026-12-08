# -*- coding: utf-8 -*-
"""cross_z15b.py —— 按论文的 102 格口径重算（排除 k=0）。"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase_geometry as PG
import quad as QD

RNG = np.random.default_rng(20261231)
B = 2000


def main():
    rows = []
    for name, f in PG.SRC:
        rs = PG.load(f)
        if not rs:
            continue
        for arm in PG.ARMS:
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
                if k == 0:          # 论文口径排除 k=0
                    continue
                rows.append({"nd": abs(k), "z": abs(k) / np.sqrt(m),
                             "k": k, "m": m})

    nd = np.array([r["nd"] for r in rows])
    z = np.array([r["z"] for r in rows])
    A = nd >= 5
    B_ = z >= 1.5

    print("# 102 格口径下的交叉表")
    print()
    print("格数：**%d**（排除 $k=0$）" % len(rows))
    print()
    print("| | $z\\ge1.5$ | $z<1.5$ | 合计 |")
    print("| --- | --- | --- | --- |")
    print("| **$N\\cdot|\\Delta|\\ge5$** | **%d** | %d | %d |"
          % ((A & B_).sum(), (A & ~B_).sum(), A.sum()))
    print("| $N\\cdot|\\Delta|<5$ | %d | %d | %d |"
          % ((~A & B_).sum(), (~A & ~B_).sum(), (~A).sum()))
    print("| 合计 | %d | %d | %d |" % (B_.sum(), (~B_).sum(), len(z)))
    print()
    print("**一致：%d / %d = %.1f%%**"
          % ((A & B_).sum() + (~A & ~B_).sum(), len(z),
             100 * ((A & B_).sum() + (~A & ~B_).sum()) / len(z)))
    print("**分歧：%d**（`N·|Δ|` 独有 %d，`z` 独有 %d）"
          % ((A & ~B_).sum() + (~A & B_).sum(), (A & ~B_).sum(), (~A & B_).sum()))
    print()
    print("## 分歧格的具体数值")
    print()
    print("| 类型 | k | m | N·\\|Δ\\| | z |")
    print("| --- | --- | --- | --- | --- |")
    for r in rows:
        a = r["nd"] >= 5
        b = r["z"] >= 1.5
        if a != b:
            print("| %s | %d | %d | %d | %.2f |"
                  % ("N·|Δ| 独有" if a else "z 独有", r["k"], r["m"], r["nd"], r["z"]))


if __name__ == "__main__":
    main()
