# -*- coding: utf-8 -*-
"""cp_bound.py —— 从四格推导各门槛的通过格数，再算 Clopper-Pearson 上界。

修订（2026-12）：原版把 48/59/47/39 写成常数，只能复算上界公式而无法复算
这些 n 本身。现在门槛数由 quad 的四格现算，上界随之导出。

「0 反例」的 95% 单侧上界：1 - alpha^(1/n)。
"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import phase_geometry as PG          # noqa: E402
import quad as QD                    # noqa: E402


def cp_upper(n, alpha=0.05):
    """0/n 反例的 95% 单侧上界：1 - alpha^(1/n)。"""
    if n <= 0:
        return 1.0
    return 1 - alpha ** (1.0 / n)


def load_cells(nan=8):
    """按论文口径取格：N>=nan，且 k!=0（与 §stability 的 102 格一致）。"""
    out = []
    for name, f in PG.SRC:
        rs = PG.load(f)
        if not rs:
            continue
        for arm in PG.ARMS:
            for cls in sorted({r["class"] for r in rs}):
                q = QD.quad(rs, arm, cls)
                if not q or q["N"] < nan:
                    continue
                mp = q["vr"] + q["d"]        # 修正方向
                mm = q["orr"] + q["c"]       # 破坏方向
                m = mp + mm
                if m == 0:
                    continue
                k = mp - mm
                if k == 0:
                    continue
                out.append(dict(N=q["N"], k=k, m=m,
                                nd=abs(k), z=abs(k) / np.sqrt(m),
                                delta=k / q["N"]))
    return out


def main():
    cells = load_cells()
    nd = np.array([c["nd"] for c in cells])
    z = np.array([c["z"] for c in cells])
    dl = np.array([abs(c["delta"]) for c in cells])

    gates = [
        ("$N\\cdot|\\Delta|\\ge5$", nd >= 5),
        ("$z\\ge1.5$", z >= 1.5),
        ("$z\\ge2.0$", z >= 2.0),
        ("$|\\Delta|>0.05$", dl > 0.05),
    ]

    print("# 「0 反例」的 Clopper-Pearson 95% 单侧上界")
    print()
    print("公式：$1 - \\alpha^{1/n}$（$\\alpha=0.05$）；通过格数 $n$ 由四格现算，"
          "不预置常数。")
    print()
    print("格口径：$N\\ge8$ 且 $k\\ne0$，共 **%d** 格。" % len(cells))
    print()
    print("| 门槛 | 通过格数 | 反例 | **上界** |")
    print("| --- | --- | --- | --- |")
    for label, mask in gates:
        n = int(mask.sum())
        print("| %s | %d | 0 | **%.1f%%** |" % (label, n, 100 * cp_upper(n)))
    print()
    print("**所以「0% 误放行」应写成「未观察到误放行，上界 X%」。**")
    print()
    print("## 逐步数值（便于核对）")
    print()
    for label, mask in gates:
        n = int(mask.sum())
        print("  %-26s n=%-3d  0.05^(1/%d) = %.6f  →  1-该值 = %.6f = %.2f%%"
              % (label, n, n, 0.05 ** (1.0 / n), cp_upper(n), 100 * cp_upper(n)))


if __name__ == "__main__":
    main()
